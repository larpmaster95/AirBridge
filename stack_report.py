"""Summarize compiler-emitted references, not a stack helper implementation."""
import pathlib
import json
import sys
SIZES=(512,4096,8192,16384,32768,65536)
TARGETS=("12","13")
HELPER="___chkstk_darwin"
def analyze_nm(text):
    imports=sorted({line.split()[-1] for line in text.splitlines() if line.strip()})
    if "_ab_frame_observe" not in imports: raise ValueError("Missing observer: invalid frame experiment")
    return {"imports":imports,"stack_helper_referenced":HELPER in imports}
def collect(root):
    rows=[]
    for target in TARGETS:
        for size in SIZES:
            name=f"ios{target}-{size}"
            info=analyze_nm((root/(name+"-imports.txt")).read_text())
            rows.append({"target":target,"frame_bytes":size,**info})
    return {"rows":rows,"compiler":(root/"compiler.txt").read_text().strip(),
            "limit":"Compile-only output. No proof of donor call ABI or on-device stack behavior."}
if __name__=="__main__":
    print(json.dumps(collect(pathlib.Path(sys.argv[1])),indent=2))
