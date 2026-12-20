"""Verify Apple's public source revision, then provide the minimal WebCore table interface."""
import hashlib,json,re,sys,subprocess
from pathlib import Path
PINS=json.loads(Path(__file__).with_name("sources.json").read_text())
def fetch(root):
    icon=root/"libiconv"
    if not icon.exists():
        icon.mkdir()
        subprocess.run(["git","init","-q",str(icon)],check=True)
        subprocess.run(["git","-C",str(icon),"fetch","--quiet","--depth=1",
                        "https://github.com/apple-oss-distributions/libiconv.git",PINS["libiconv"]],check=True)
        subprocess.run(["git","-C",str(icon),"checkout","--detach","-q","FETCH_HEAD"],check=True)
    head=subprocess.check_output(["git","-C",str(icon),"rev-parse","HEAD"],text=True).strip()
    clean=subprocess.check_output(["git","-C",str(icon),"status","--porcelain"],text=True)
    if head!=PINS["libiconv"] or clean:raise ValueError("Unexpected library checkout")
    web=root/"web"
    web.mkdir(exist_ok=True)
    folders={**dict.fromkeys(PINS["WebCore_files"],"html/parser"), **dict.fromkeys(PINS["WebCore_iOS_files"],"platform/ios")}
    for name,folder in folders.items():
        url="https://raw.githubusercontent.com/apple-oss-distributions/WebCore/"+PINS["WebCore"]+"/"+folder+"/"+name
        subprocess.run(["curl","--proto","=https","-fsSL","--retry","3",url,"-o",str(web/name)],check=True)
def generate(root):
    web=root/"web"
    for name,expected in {**PINS["WebCore_files"],**PINS["WebCore_iOS_files"]}.items():
        data=(web/name).read_bytes()
        if hashlib.sha1(b'blob %d\0'%len(data)+data).hexdigest()!=expected:raise ValueError("Unexpected WebCore input "+name)
    rows={}
    for line in (web/"HTMLEntityNames.in").read_text().splitlines():
        m=re.fullmatch(r'"([A-Za-z0-9]+;?)","U\+([0-9A-F]+)(?: U\+([0-9A-F]+))?"',line)
        if not m or m[1] in rows:raise ValueError("Invalid WebCore input")
        rows[m[1]]=(int(m[2],16),int(m[3] or "0",16))
    if len(rows)!=2231:raise ValueError("Unexpected entity count")
    shim=root/"include"/"wtf"/"text"
    shim.mkdir(exist_ok=True,parents=True)
    (shim/"WTFString.h").write_text("#pragma once\n#include <stdint.h>\nusing LChar=uint8_t; using UChar=uint16_t; using UChar32=int32_t;\n")
    (root/"include"/"config.h").write_text("#pragma once\n#include <assert.h>\n#define ASSERT(x) assert(x)\n")
    for header in ("wtf/Noncopyable.h","wtf/RetainPtr.h","pal/ios/UIKitSoftLink.h"):
        path=root/"include"/header
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text("#pragma once\n// Compatibility declarations are in Appearance.mm.\n")
    ordered=sorted(rows)
    with (root/"table.cpp").open("w") as f:
        print('#include "HTMLEntityTable.h"\nnamespace WebCore {\nstatic const HTMLEntityTableEntry entries[]={',file=f)
        for name in ordered:
            a,b=rows[name]
            print('  {(const LChar*)"%s",%d,%d,%d},'%(name,len(name),a,b),file=f)
        print('};',file=f)
        prefix='const HTMLEntityTableEntry* HTMLEntityTable::'
        for word,idx in [('first',0),('last',len(ordered)-1)]:
            print(prefix+word+'Entry(){return entries+'+str(idx)+';}',file=f)
            print(prefix+word+'EntryStartingWith(UChar ch){switch(ch){',file=f)
            for ch in sorted(set(n[0] for n in ordered)):
                ix=[i for i,n in enumerate(ordered) if n.startswith(ch)]
                print("case %d: return entries+%d;"%(ord(ch),ix[0 if not idx else -1]),file=f)
            print("default:return nullptr;}}",file=f)
        print("}",file=f)
if __name__=="__main__":
    root=Path(sys.argv[1])
    root.mkdir(parents=True,exist_ok=True)
    if "--offline" not in sys.argv:fetch(root)
    generate(root)
