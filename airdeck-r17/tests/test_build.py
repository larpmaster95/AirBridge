import io,struct,subprocess,tarfile,tempfile,unittest,plistlib,zipfile,shutil,hashlib
from pathlib import Path
from xml.etree import ElementTree
from tools import pack, verify, windows

def sample(kind=2,signed=False,platform=2,minimum=0xc0000,cpu=0x100000c):
    commands=struct.pack("<6I",50,24,platform,minimum,0,0)
    if signed:commands+=struct.pack("<4I",29,16,72,4)
    return struct.pack("<8I",0xfeedfacf,cpu,0,kind,1+signed,len(commands),0,0)+commands+b"data"
def members(archive):
    assert archive[:8]==b"!<arch>\n"
    offset=8;out={}
    while offset<len(archive):
        header=archive[offset:offset+60];offset+=60
        assert header[58:]==b"`\n"
        length=int(header[48:58])
        out[header[:16].strip().rstrip(b"/").decode()]=archive[offset:offset+length]
        offset+=length+(length%2)
    return out
class BuildTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.tmp=Path(d.name);self.app=self.tmp/"Payload/AirDeck.app"
    def test_arm64(self):
        verify.check(sample(),2,False);verify.check(sample(6,True),6,True)
    def test_wrong_target(self):
        for kw in [dict(cpu=0x1000007),dict(platform=7),dict(minimum=0xd0100),dict(kind=6),dict(signed=True)]:
            with self.assertRaises(ValueError):verify.check(sample(**kw),2,False)
    def test_broken_header(self):
        with self.assertRaises(ValueError):verify.check(sample()[:-9],2,False)
    def test_only_iPad(self):
        pack.prepare(self.app)
        p=plistlib.loads((self.app/"Info.plist").read_bytes())
        self.assertEqual(p["UIDeviceFamily"],[2]);self.assertEqual(p["MinimumOSVersion"],"12.0")
        self.assertNotIn("NSPhotoLibraryAddUsageDescription",p)
        self.assertNotIn("NSAppTransportSecurity",p)
        self.assertNotIn("UIBackgroundModes",p)
        self.assertEqual(len(list(self.app.glob("*.png"))),3)
    def test_dylib_locations(self):
        for name,(_,bundles,desc) in pack.PACKAGES.items():
            d=pack.deb(name,sample(6,True));m=members(d)
            self.assertEqual(set(m),{"debian-binary","control.tar.gz","data.tar.gz"})
            with tarfile.open(fileobj=io.BytesIO(m["control.tar.gz"])) as tf:
                self.assertEqual(tf.getnames(),["./control"])
                self.assertIn(b"Architecture: iphoneos-arm",tf.extractfile("./control").read())
            with tarfile.open(fileobj=io.BytesIO(m["data.tar.gz"])) as tf:
                prefix="./Library/MobileSubstrate/DynamicLibraries/"+name
                self.assertEqual(tf.getnames(),[prefix+".dylib",prefix+".plist"])
                self.assertEqual(plistlib.loads(tf.extractfile(prefix+".plist").read())["Filter"]["Bundles"],bundles)
            if shutil.which("dpkg-deb"):
                path=self.tmp/"fake.deb";path.write_bytes(d)
                subprocess.run(["dpkg-deb","-c",str(path)],check=True,stdout=subprocess.DEVNULL)
                self.assertEqual(subprocess.check_output(["dpkg-deb","-f",str(path),"Architecture"]).strip(),b"iphoneos-arm")
    def test_deck_archives(self):
        pack.prepare(self.app)
        (self.app/"AirDeck").write_bytes(sample())
        (self.app/"LaunchScreen.storyboardc").mkdir()
        (self.app/"LaunchScreen.storyboardc"/"Info.plist").write_bytes(plistlib.dumps({}))
        for name in pack.PACKAGES:(self.tmp/(name+".dylib")).write_bytes(sample(6,True))
        out=self.tmp/"out";pack.pack(self.app,self.tmp,out)
        with zipfile.ZipFile(out/"AirDeck-R17-unsigned.ipa") as z:
            self.assertIsNone(z.testzip())
            self.assertTrue(all(f.startswith("Payload/AirDeck.app/") for f in z.namelist()))
            self.assertIn("Payload/AirDeck.app/AirDeck",z.namelist())
        entries=(out/"SHA256SUMS.txt").read_text().splitlines()
        self.assertEqual(len(entries),3)
        for line in entries:
            digest,name=line.split()
            self.assertEqual(hashlib.sha256((out/name).read_bytes()).hexdigest(),digest)
    def test_launcher_files(self):
        windows.stage(self.tmp)
        self.assertEqual({p.relative_to(self.tmp).as_posix() for p in self.tmp.rglob("*") if p.is_file()},
            {"airdeck-r17/"+name for name in windows.FILES}|{windows.WORKFLOW.as_posix()})
        with self.assertRaises(RuntimeError):windows.stage(self.tmp)
    def test_nested_layout(self):
        first=self.tmp/"one"
        second=self.tmp/"two"
        first.mkdir()
        second.mkdir()
        windows.stage(first)
        windows.stage(second,first/"airdeck-r17")
        self.assertEqual((first/windows.WORKFLOW).read_bytes(),(second/windows.WORKFLOW).read_bytes())
    def test_guard_existing_workflow(self):
        f=self.tmp/windows.WORKFLOW;f.parent.mkdir(parents=True);f.write_text("keep")
        with self.assertRaises(RuntimeError):windows.stage(self.tmp)
        self.assertEqual(f.read_text(),"keep")
    def test_launch_screen(self):
        self.assertEqual(ElementTree.parse(pack.ROOT/"src/LaunchScreen.storyboard").getroot().get("launchScreen"),"YES")
    def test_bounds(self):
        dest=self.tmp/"rules"
        subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror",str(pack.ROOT/"tests/rules.c"),"-o",str(dest)],check=True)
        subprocess.run([str(dest)],check=True)
    def test_injection_scope(self):
        self.assertEqual(pack.PACKAGES["AirDeckShell"][1],["com.apple.springboard"])
        self.assertNotIn("com.apple.springboard",pack.PACKAGES["AirDeckNight"][1])
        self.assertNotIn("com.apple.UIKit",str(pack.PACKAGES))
