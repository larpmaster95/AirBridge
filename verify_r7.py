import pathlib
import sys
from airbridge import inspect_macho
from importaudit import parse_imports
from verify_r6 import verify as verify_r6

SYMBOL="_xpc_type_get_name"
def verify(root):
    for name,minimum in [("airbridge-r7-ios12","12.0.0"),("airbridge-r7-ios13","13.1.0")]:
        p=root/name
        m=inspect_macho(p)
        if len(m)!=1 or m[0]["cpu"]!="0x100000c" or m[0]["arm64e"] or m[0]["minimum_os"]!=minimum:
            raise ValueError(f"{name}: wrong architecture or deployment")
        imports={i["name"] for i in parse_imports(p.read_bytes())["imports"]}
        if SYMBOL in imports or "___chkstk_darwin" in imports:
            raise ValueError(f"{name}: unsupported unresolved import")
        symbols={line.split()[-1] for line in (root/(name+".symbols.txt")).read_text().splitlines() if line.split()}
        if SYMBOL not in symbols:
            raise ValueError(f"{name}: experimental local label not defined")
        if any("AirBridge" in i for i in m[0]["dependencies"]):
            raise ValueError(f"{name}: unexpected local dylib")
        print(name,"ARM64",minimum,"local XPC name label verified")
    verify_r6(root/"regression")
if __name__=="__main__":
    verify(pathlib.Path(sys.argv[1]))
