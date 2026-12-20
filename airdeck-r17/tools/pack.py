"""Build regular IPA and rootful Debian archives without a device or dpkg."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib, io, plistlib, struct, sys, tarfile, zlib

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/"build"
APP=WORK/"Payload"/"AirDeck.app"
OUT=ROOT/"dist"
PACKAGES={
    "AirDeckShell":("net.airbridge.shell",["com.apple.springboard"],"Optional Home and volume controls for iPad on iOS 12"),
    "AirDeckNight":("net.airbridge.night",["com.apple.Preferences","com.apple.MobileAddressBook","com.apple.reminders","com.apple.DocumentsApp"],"Limited dark table styling in four Apple apps on iOS 12")
}
def png(n):
    def chunk(kind,b):
        return struct.pack(">I",len(b))+kind+b+struct.pack(">I",zlib.crc32(kind+b))
    buf=bytearray()
    for j in range(n):
        buf.append(0)
        for i in range(n):
            x,y=(i+.5)/n,(j+.5)/n
            color=(16+int(16*x),26+int(42*y),69+int(52*y))
            for k,c in ((2,(61,133,243)),(1,(95,217,221)),(0,(245,251,255))):
                if abs(x-.5)/.35+abs(y-.345-.153*k)/.17<1:color=c
            buf.extend(color)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",n,n,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(bytes(buf)))+chunk(b"IEND",b"")
def prepare(app):
    app.mkdir(exist_ok=False,parents=True)
    for n,label in [(76,"Icon76"),(152,"Icon76@2x"),(167,"Icon83@2x")]:
        (app/(label+".png")).write_bytes(png(n))
    primary={"CFBundlePrimaryIcon":{"CFBundleIconFiles":["Icon76","Icon83"]}}
    info=dict(CFBundleName="AirDeck",CFBundleDisplayName="AirDeck",CFBundleIdentifier="net.airbridge.airdeck",
              CFBundlePackageType="APPL",CFBundleExecutable="AirDeck",CFBundleInfoDictionaryVersion="6.0",
              CFBundleShortVersionString="1.0.0",CFBundleVersion="17",MinimumOSVersion="12.0",
              UIDeviceFamily=[2],CFBundleSupportedPlatforms=["iPhoneOS"],LSRequiresIPhoneOS=True,
              UILaunchStoryboardName="LaunchScreen",UIRequiredDeviceCapabilities=["arm64"],
              NSPhotoLibraryUsageDescription="Browse your photo library and share only the pictures you choose.",
              UISupportedInterfaceOrientations=["UIInterfaceOrientation"+s for s in ["Portrait","PortraitUpsideDown","LandscapeLeft","LandscapeRight"]])
    info["CFBundleIcons~ipad"]=primary
    (app/"Info.plist").write_bytes(plistlib.dumps(info))
def tar(entries):
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode="w:gz",format=tarfile.USTAR_FORMAT) as t:
        for path,data,mode in entries:
            rec=tarfile.TarInfo("./"+path)
            rec.size=len(data);rec.mode=mode;rec.uname="root";rec.gname="wheel"
            t.addfile(rec,io.BytesIO(data))
    return buf.getvalue()
def deb(name,binary):
    ident,bundles,description=PACKAGES[name]
    control=("Package: "+ident+"\nName: "+name+"\nVersion: 1.0.0-17\nArchitecture: iphoneos-arm\n"
             "Depends: mobilesubstrate, firmware (>= 12.0), firmware (<< 13.0)\nSection: Tweaks\n"
             "Author: AirBridge\nMaintainer: AirBridge <build@example.invalid>\nDescription: "+description+"\n").encode()
    location="Library/MobileSubstrate/DynamicLibraries/"+name
    data=tar([(location+".dylib",binary,0o755),(location+".plist",plistlib.dumps({"Filter":{"Bundles":bundles}}),0o644)])
    result=bytearray(b"!<arch>\n")
    for n,b in [("debian-binary",b"2.0\n"),("control.tar.gz",tar([("control",control,0o644)])),("data.tar.gz",data)]:
        h=f"{n+'/':<16}{0:<12}{0:<6}{0:<6}{'100644':<8}{len(b):<10}"+"\x60\n"
        assert len(h)==60
        result.extend(h.encode()+b+(b"\n" if len(b)%2 else b""))
    return bytes(result)
def pack(app,work,out):
    out.mkdir(exist_ok=True)
    assert (app/"AirDeck").is_file()
    assert (app/"LaunchScreen.storyboardc").is_dir()
    with ZipFile(out/"AirDeck-R17-unsigned.ipa","w",compression=ZIP_DEFLATED) as z:
        for f in sorted(app.rglob("*")):
            if f.is_file():z.write(f,f.relative_to(work).as_posix())
    for name in PACKAGES:
        dylib=(work/(name+".dylib")).read_bytes()
        (out/(name+"-R17.deb")).write_bytes(deb(name,dylib))
    with (out/"SHA256SUMS.txt").open("w") as s:
        for f in sorted(out.iterdir()):
            if f.suffix in {".ipa",".deb"}:print(hashlib.sha256(f.read_bytes()).hexdigest(),f.name,sep="  ",file=s)
if __name__=="__main__":
    if sys.argv[1:]==["prepare"]:prepare(APP)
    elif sys.argv[1:]==["pack"]:pack(APP,WORK,OUT)
    else: raise SystemExit("Specify prepare or pack")
