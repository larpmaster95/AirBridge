import json
import pathlib
import sys
from airbridge import inspect_macho
from importaudit import parse_imports
from verify_r6 import BRIDGES
from verify_r8 import verify as verify_r8
ROOT=pathlib.Path(__file__).resolve().parent
def verify(root):
    bridges=BRIDGES|{"_xpc_type_get_name"}
    candidates={r["name"] for r in json.loads((ROOT/"audit_candidates.json").read_text())["rows"]}
    for name,min_os in (("airbridge-r9-ios12","12.0.0"),("airbridge-r9-ios13","13.1.0")):
        p=root/name
        m=inspect_macho(p)
        if len(m)!=1 or m[0]["cpu"]!="0x100000c" or m[0]["arm64e"] or m[0]["minimum_os"]!=min_os:
            raise ValueError(f"{name}: bad architecture or minimum")
        imports={r["name"] for r in parse_imports(p.read_bytes())["imports"]}
        defs={line.split()[-1] for line in (root/(name+".symbols.txt")).read_text().splitlines() if line.split()}
        if imports&(candidates|bridges):raise ValueError(f"{name}: unresolved audited imports")
        if not bridges<=defs:raise ValueError(f"{name}: missing static bridge labels")
        if defs&(candidates-bridges):raise ValueError(f"{name}: unexpected private candidate definition")
        if any("AirBridge" in d for d in m[0]["dependencies"]):raise ValueError("Unexpected external bridge")
        print(name,"ARM64",min_os,"seven local definitions verified")
    verify_r8(root/"regression-r8")
if __name__=="__main__": verify(pathlib.Path(sys.argv[1]))
