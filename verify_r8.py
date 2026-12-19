import pathlib
import sys
import json
from airbridge import inspect_macho
from importaudit import parse_imports
from provider_audit import ROOT
from verify_r7 import verify as verify_r7

def verify(root):
    candidates={r["name"] for r in json.loads((ROOT/"audit_candidates.json").read_text())["rows"]}
    for name,minimum in (("airbridge-r8-ios12","12.0.0"),("airbridge-r8-ios13","13.1.0"),("airbridge-r8-audit","12.0.0")):
        p=root/name
        slices=inspect_macho(p)
        if len(slices)!=1 or slices[0]["cpu"]!="0x100000c" or slices[0]["arm64e"] or slices[0]["minimum_os"]!=minimum:
            raise ValueError(f"{name}: wrong architecture or minimum")
        imports={i["name"] for i in parse_imports(p.read_bytes())["imports"]}
        defs={line.split()[-1] for line in (root/(name+".symbols.txt")).read_text().splitlines() if line.split()}
        if (imports|defs)&candidates: raise ValueError(f"{name}: candidate imported or defined unexpectedly")
        if any("AirBridge" in d for d in slices[0]["dependencies"]): raise ValueError("Unexpected local dylib")
        print(name,"ARM64",minimum,"independent diagnostic verified")
    verify_r7(root/"regression-r7")
if __name__=="__main__":
    verify(pathlib.Path(sys.argv[1]))
