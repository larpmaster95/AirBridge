from pathlib import Path
import sys,struct,zlib,plistlib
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
def prepare(app,sim):
    app.mkdir(exist_ok=False,parents=True)
    for n,label in [(76,"Icon76"),(152,"Icon76@2x"),(167,"Icon83@2x")]:
        (app/(label+".png")).write_bytes(png(n))
    primary={"CFBundlePrimaryIcon":{"CFBundleIconFiles":["Icon76","Icon83"]}}
    info=dict(CFBundleName="AirBridge",CFBundleDisplayName="AirBridge",CFBundleIdentifier="net.airbridge.port18",
              CFBundlePackageType="APPL",CFBundleExecutable="AirBridge",CFBundleInfoDictionaryVersion="6.0",
              CFBundleShortVersionString="1.0.0",CFBundleVersion="18",MinimumOSVersion="12.0",
              UIDeviceFamily=[2],CFBundleSupportedPlatforms=["iPhoneOS"],LSRequiresIPhoneOS=True,
              UILaunchStoryboardName="LaunchScreen",UIRequiredDeviceCapabilities=["arm64"],
              UIFileSharingEnabled=True,LSSupportsOpeningDocumentsInPlace=True,
              UISupportedInterfaceOrientations=["UIInterfaceOrientation"+s for s in ["Portrait","PortraitUpsideDown","LandscapeLeft","LandscapeRight"]])
    if sim:
        info.update(CFBundleSupportedPlatforms=["iPhoneSimulator"],MinimumOSVersion="15.0")
        del info['UIRequiredDeviceCapabilities']
    info["CFBundleIcons~ipad"]=primary
    (app/"Info.plist").write_bytes(plistlib.dumps(info))

if __name__=="__main__":prepare(Path(sys.argv[1]),sys.argv[2]=="iphonesimulator")
