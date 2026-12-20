"""Check final Apple files on the runner, independent of Xcode defaults."""
import struct
from pathlib import Path

def check(data,kind,signed):
    def ensure(ok):
        if not ok:raise ValueError("Unexpected architecture, file type, load commands, platform, OS minimum or signature")
    magic,cpu,sub,typ,num,size,_,_=struct.unpack_from("<8I",data)
    ensure(magic==0xfeedfacf and cpu==0x0100000c and (sub & 0xffffff)==0 and typ==kind and size<=len(data)-32)
    p=32
    versions=[]
    signature=False
    for i in range(num):
        cmd,n=struct.unpack_from("<II",data,p)
        ensure(8<=n<=32+size-p)
        if cmd==0x25:
            ensure(n>=16)
            versions.append(struct.unpack_from("<I",data,p+8)[0])
        if cmd==0x32:
            ensure(n>=24)
            platform,version=struct.unpack_from("<II",data,p+8)
            ensure(platform==2)
            versions.append(version)
        if cmd==0x1d:
            ensure(n>=16)
            off,length=struct.unpack_from("<II",data,p+8)
            ensure(off+length<=len(data) and length>0)
            signature=True
        p+=n
    ensure(p==32+size and versions==[0x000c0000] and signed==signature)
if __name__=="__main__":
    for name,k,cs in [("Payload/AirDeck.app/AirDeck",2,False),("AirDeckShell.dylib",6,True),("AirDeckNight.dylib",6,True)]:
        check((Path("build")/name).read_bytes(),k,cs)
        print(name,"arm64, iOS 12.0 and signature layout checked")
