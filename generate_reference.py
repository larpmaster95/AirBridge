"""Generate the experimental mapping from a current macOS runtime.
No assumption that its strings match 2019 iPadOS exactly."""
import json
import pathlib
import sys
from preflight import XPC_LABELS

def generate(text):
    values={}
    for line in text.splitlines():
        key,sep,label=line.partition("\t")
        if not sep or key not in XPC_LABELS or key in values:
            raise ValueError("Malformed reference row: "+line)
        if not label or len(label)>120 or any(not 32<=ord(c)<=126 for c in label):
            raise ValueError("Unexpected reference label")
        values[key]=label
    if set(values)!=set(XPC_LABELS): raise ValueError("Incomplete reference mapping")
    if len(set(values.values()))!=len(values): raise ValueError("Duplicate reference labels")
    # Independently documented examples, not inferred from type symbol names.
    if values["string"]!="string" or values["int64"]!="int64":
        raise ValueError("Reference disagrees with documented core examples")
    return "// Generated from macOS CI reference. Not verified on iPadOS 13.1.\n"+"".join(
        f"#define AB_LABEL_{key} {json.dumps(values[key])}\n" for key in XPC_LABELS)

if __name__=="__main__":
    pathlib.Path(sys.argv[2]).write_text(generate(pathlib.Path(sys.argv[1]).read_text()))
