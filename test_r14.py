import hashlib
import io
from contextlib import redirect_stdout
import json
from pathlib import Path
import plistlib
import struct
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from inputs14 import ROLES, SLOTS, stage, verify_workspace, inspect_ipsw
from graphics14 import PLUGINS, fingerprint, compare_files, classify, image
from compare_sources import refract
import ci_graphics

def synthetic_ipsw(root, role, wrong_board=False, bad_copy=False):
    path=root/(role+".ipsw")
    settings=ROLES[role]
    identity={"Info":{"DeviceClass":"other" if wrong_board else settings["board"]},
              "ApChipID":settings["chip"],"ApBoardID":settings["board_id"],
              "Manifest":{"OS":{"Info":{"Path":settings["dmg"]}}}}
    doc={"ProductBuildVersion":settings["build"],"ProductVersion":settings["version"],
         "SupportedProductTypes":[settings["product"]],"BuildIdentities":[identity]}
    if bad_copy:
        other=dict(identity,ApChipID="0x0")
        doc["BuildIdentities"].append(other)
    with ZipFile(path,"w") as z:
        z.writestr("BuildManifest.plist",plistlib.dumps(doc))
        z.writestr(settings["dmg"],role.encode()*2000)
        z.writestr("../../ignore.me",b"never extracted")
    return path

def archive_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.out=self.root/"workspace"
        self.t=synthetic_ipsw(self.root,"target")
        self.d=synthetic_ipsw(self.root,"donor")
        for role,p in (("target",self.t),("donor",self.d)):
            m=patch.dict(ROLES[role],{"ipsw_sha256":archive_hash(p)})
            m.start()
            self.addCleanup(m.stop)
    def prepare(self):
        return stage(self.t,self.d,self.out)
    def test_volume_copy(self):
        h=archive_hash(self.t),archive_hash(self.d)
        data=self.prepare()
        self.assertFalse(data["combined"])
        self.assertEqual(h,(archive_hash(self.t),archive_hash(self.d)))
        self.assertEqual(set(x.name for x in self.out.iterdir()),{*SLOTS.values(),"workspace.json"})
        for role,name in SLOTS.items():
            self.assertEqual((self.out/name).read_bytes(),role.encode()*2000)
        self.assertFalse(verify_workspace(self.out)["device_boot_tested"])
    def test_corruption(self):
        self.prepare()
        (self.out/SLOTS["donor"]).write_bytes(b"x"*10000)
        with self.assertRaises(ValueError): verify_workspace(self.out)
    def test_existing_directory(self):
        self.out.mkdir()
        with self.assertRaises(ValueError): self.prepare()
    def test_swapped(self):
        with self.assertRaises(ValueError): stage(self.d,self.t,self.out)
        self.assertFalse(self.out.exists())
    def test_unexpected_build(self):
        with patch.dict(ROLES["target"],build="other"):
            with self.assertRaises(ValueError): self.prepare()
    def test_board_mismatch(self):
        synthetic_ipsw(self.root,"target",wrong_board=True)
        with patch.dict(ROLES["target"],ipsw_sha256=archive_hash(self.t)):
            with self.assertRaises(ValueError): inspect_ipsw(self.t,"target")
    def test_inconsistent_variants(self):
        synthetic_ipsw(self.root,"target",bad_copy=True)
        with patch.dict(ROLES["target"],ipsw_sha256=archive_hash(self.t)):
            with self.assertRaises(ValueError): inspect_ipsw(self.t,"target")
    def test_modified_input(self):
        self.d.write_bytes(b"bad")
        with self.assertRaises(ValueError): self.prepare()
        self.assertFalse(self.out.exists())
    def test_partial_failure(self):
        with patch("inputs14.shutil.disk_usage") as disk:
            disk.return_value.free=1
            with self.assertRaises(ValueError): self.prepare()
        self.assertFalse(self.out.exists())

def cache_file(dest,client=True,mode="same"):
    # A linear one-mapping synthetic dyld cache with real Mach-O load commands.
    provider="/example/Graphics"
    other="/example/Support"
    clients=[image(n) for n in PLUGINS] if client else []
    paths=clients+([] if mode=="absent" else [provider])
    if mode=="reexport": paths.append(other)
    base=0x180000000
    buf=bytearray(0x8000)
    buf[:16]=b"dyld_v1   arm64".ljust(16,b"\0")
    struct.pack_into("<4I",buf,16,32,1,64,len(paths))
    struct.pack_into("<QQQII",buf,32,base,len(buf),0,7,5)
    def load(path,cmd=12):
        s=(path+"\0").encode()
        s=s.ljust((len(s)+7)//8*8,b"\0")
        return struct.pack("<6I",cmd,24+len(s),24,0,0,0)+s
    for idx,name in enumerate(paths):
        offset=0x1000*(1+idx)
        p=256+128*idx
        buf[p:p+len(name)+1]=(name+"\0").encode()
        struct.pack_into("<QQQII",buf,64+32*idx,base+offset,0,0,p,0)
        link=offset+0x800
        cmds=[struct.pack("<II16sQQQQIIII",25,72,b"__LINKEDIT",base+link,0x800,link,0x800,7,1,0,0)]
        if name in clients:
            cmds.extend([load(provider),struct.pack("<6I",2,24,link,1,link+16,6),
                         struct.pack("<20I",11,80,0,0,0,0,0,1,*([0]*12))])
            struct.pack_into("<IBBHQ",buf,link,1,1,0,0x100,0)
            buf[link+16:link+22]=b"\0_foo\0"
        else:
            symbol=b"_bar" if mode=="gap" or (mode=="reexport" and name==provider) else b"_foo"
            trie=b"\0\1"+symbol+b"\0\x08\x02\0\0\0"
            cmds.append(struct.pack("<4I",0x80000033,16,link,len(trie)))
            buf[link:link+len(trie)]=trie
            if name==provider and mode=="reexport":
                cmds.append(load(other,0x8000001f))
        allcmds=b"".join(cmds)
        struct.pack_into("<8I",buf,offset,0xfeedfacf,0x0100000c,0,6,len(cmds),len(allcmds),0x80,0)
        buf[offset+32:offset+32+len(allcmds)]=allcmds
    dest.write_bytes(buf)
    return fingerprint(paths)

class CompareTests(unittest.TestCase):
    def compare(self,mode="same"):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=Path(tmp)/"a",Path(tmp)/"b"
            native=cache_file(a)
            donor=cache_file(b,False,mode)
            with patch.dict(ROLES["target"],paths_sha256=native),patch.dict(ROLES["donor"],paths_sha256=donor):
                return compare_files(a,b)
    def test_found(self):
        result=self.compare()
        self.assertEqual(len(result["plugins"]),3)
        for row in result["plugins"].values():
            self.assertEqual(row["counts"],{"name_declared":1})
    def test_reexport(self):
        row=self.compare("reexport")["plugins"][PLUGINS[0]]
        self.assertEqual(row["provider_matches"][0]["donor"],"/example/Support")
    def test_gap(self):
        row=self.compare("gap")["plugins"][PLUGINS[0]]
        self.assertEqual(row["counts"],{"strong_name_gap":1})
        self.assertEqual(row["findings"][0]["symbol"],"_foo")
    def test_wrong_roles(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"a"
            cache_file(a)
            with self.assertRaises(ValueError):compare_files(a,a)
    def test_weak(self):
        self.assertEqual(classify("declared_direct","not_declared",True),"weak_name_gap")
    def test_unknown_kept(self):
        self.assertEqual(classify("incomplete_graph","not_declared",False),"unknown_native_reference")
        self.assertEqual(classify("declared_direct","incomplete_graph",False),"unknown_donor_reference")
    def test_static_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"test.zip"
            with ZipFile(path,"w") as z:
                z.writestr("x/devices/test.py","raise AssertionError()\nDEVICE={'model':'abc','product':'one','soc':'two'}")
                z.writestr("x/systems/ios13.py","SYSTEM={'os_version':'13.7','build':'example'}")
                z.writestr("x/ports/test.py","PORTS={'ios13':{}}")
                z.writestr("x/core/kcversion.py","# J72")
            with ZipFile(path) as z:
                result=refract(z)
            self.assertEqual(result["kcversion_j72_mentions"],[1])
            self.assertFalse(result["j71_ios13_profile"])

class WorkflowTests(unittest.TestCase):
    def test_end_to_end_synthetic(self):
        import os
        target=ROLES["target"]
        donor=ROLES["donor"]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def fake_command(args,check):
                self.assertTrue(check)
                if args[0]=="curl":
                    dest=Path(args[args.index("--output")+1])
                    role=dest.parent.name
                    p=synthetic_ipsw(dest.parent,role)
                    ROLES[role]["ipsw_sha256"]=archive_hash(p)
                    p.rename(dest)
                elif args[0]=="ipsw":
                    dest=Path(args[args.index("-o")+1])
                    role=dest.parent.name
                    ROLES[role]["paths_sha256"]=cache_file(dest/"dyld_shared_cache_arm64",role=="target","same" if role=="target" else "gap")
                else:
                    self.fail("Unexpected external command")
            with patch.dict(target),patch.dict(donor),patch.dict(os.environ,RUNNER_TEMP=str(root),GITHUB_STEP_SUMMARY=str(root/"job.md")):
                before=Path.cwd()
                try:
                    os.chdir(root)
                    with patch("ci_graphics.subprocess.run",side_effect=fake_command), redirect_stdout(io.StringIO()):
                        ci_graphics.main()
                    result=json.loads((root/"r14-result"/"j71-graphics.json").read_text())
                    self.assertEqual(result["plugins"]["AGXMetalA7"]["counts"],{"strong_name_gap":1})
                    self.assertEqual({p.name for p in (root/"r14-result").iterdir()},{"j71-graphics.json","summary.md"})
                    self.assertFalse(list(root.rglob("*.ipsw")))
                    self.assertFalse(list(root.rglob("dyld_shared_cache_arm64")))
                finally:
                    os.chdir(before)

    def test_unknown_vs_unlisted(self):
        self.assertEqual(classify("declared_direct","provider_not_listed",False),"strong_provider_unlisted")
        self.assertEqual(classify("declared_direct","provider_not_listed",True),"weak_provider_unlisted")
        self.assertEqual(classify("declared_direct","special_or_flat_ordinal",False),"unknown_donor_reference")
