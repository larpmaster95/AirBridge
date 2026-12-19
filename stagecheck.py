"""Windows/POSIX read-only tree snapshot and verification.
No image mounting, booting, extraction, or modifications of the input tree."""
import argparse
import hashlib
import json
import os
import pathlib
import stat
import sys
import unicodedata
from preflight import CORE,read_json

FORMAT="airbridge-stage-v1"
REPARSE=getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0x400)
def root_path(value):
    root=pathlib.Path(value).resolve(strict=True)
    if not root.is_dir() or root==pathlib.Path(root.anchor):
        raise ValueError("Use a separate offline staging directory, not a drive/system root")
    return root
def is_reparse(s):
    return bool(getattr(s,"st_file_attributes",0)&REPARSE)
def identity(s):
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
def hash_file(path,initial):
    h=hashlib.sha256()
    with path.open("rb") as f:
        if identity(os.fstat(f.fileno()))!=identity(initial):
            raise ValueError(f"File changed before scan: {path}")
        for block in iter(lambda:f.read(1024*1024),b""): h.update(block)
        if identity(os.fstat(f.fileno()))!=identity(initial):
            raise ValueError(f"File changed during scan: {path}")
    return h.hexdigest()
def portability_key(path):
    return unicodedata.normalize("NFC",path).casefold()
def snapshot(value):
    root=root_path(value)
    rows=[]
    flags=[]
    stack=[root]
    seen={}
    while stack:
        folder=stack.pop()
        for p in sorted(folder.iterdir(),key=lambda p:p.name):
            rel=p.relative_to(root).as_posix()
            key=portability_key(rel)
            if key in seen and seen[key]!=rel: flags.append({"case_or_unicode_collision":[seen[key],rel]})
            seen[key]=rel
            s=p.lstat()
            if stat.S_ISLNK(s.st_mode):
                rows.append({"path":rel,"kind":"symlink","target":os.readlink(p)})
            elif is_reparse(s):
                rows.append({"path":rel,"kind":"unsupported_reparse"})
                flags.append({"unsupported_reparse":rel})
            elif stat.S_ISDIR(s.st_mode):
                rows.append({"path":rel,"kind":"directory"})
                stack.append(p)
            elif stat.S_ISREG(s.st_mode):
                rows.append({"path":rel,"kind":"file","bytes":s.st_size,"sha256":hash_file(p,s)})
            else:
                rows.append({"path":rel,"kind":"unsupported_special"})
                flags.append({"unsupported_special":rel})
    rows.sort(key=lambda r:r["path"])
    flags.sort(key=lambda f:json.dumps(f,sort_keys=True))
    deps=read_json("dependency_gaps.json")
    expected=sorted(set(CORE)|set(deps["direct_strong_not_listed"]))
    indexed={r["path"]:r["kind"] for r in rows}
    paths={name:indexed.get(name.lstrip("/"),"not_separately_listed") for name in expected}
    return {"format":FORMAT,"entries":rows,"portability_flags":flags,"required_path_inventory":paths,
            "boot_gate":"BLOCKED","limitations":"File identities only. No permissions, trust, file-owner, cache, or ABI verification."}
def compare(old,new):
    if old.get("format")!=FORMAT or new.get("format")!=FORMAT: raise ValueError("Unknown manifest format")
    def index(doc):
        rows=doc["entries"]
        result={r["path"]:r for r in rows}
        if len(result)!=len(rows): raise ValueError("Duplicate manifest paths")
        return result
    a=index(old);b=index(new)
    added=sorted(set(b)-set(a));removed=sorted(set(a)-set(b))
    changed=sorted(p for p in set(a)&set(b) if a[p]!=b[p])
    flags=old.get("portability_flags")!=new.get("portability_flags")
    return {"snapshot_matches":not(added or removed or changed or flags),"added":added,"removed":removed,
            "changed":changed,"portability_flags_changed":flags,"boot_gate":"BLOCKED"}
def output_path(root,value):
    p=pathlib.Path(value).resolve()
    if p==root or root in p.parents: raise ValueError("Manifest must be outside the input tree")
    return p
def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    s=sub.add_parser("scan");s.add_argument("root");s.add_argument("--output",required=True)
    v=sub.add_parser("verify");v.add_argument("root");v.add_argument("--manifest",required=True)
    a=p.parse_args()
    root=root_path(a.root)
    if a.command=="scan":
        out=output_path(root,a.output);data=snapshot(root)
        with out.open("x",encoding="utf-8") as f: json.dump(data,f,indent=2,ensure_ascii=True);f.write("\n")
        print(f"SNAPSHOT entries={len(data['entries'])} flags={len(data['portability_flags'])} BOOT_GATE=BLOCKED")
        return 0
    manifest=output_path(root,a.manifest)
    r=compare(json.loads(manifest.read_text(encoding="utf-8")),snapshot(root))
    print(json.dumps(r,indent=2))
    return 0 if r["snapshot_matches"] else 2
if __name__=="__main__":
    try: raise SystemExit(main())
    except (OSError,ValueError,KeyError) as e:
        print("ERROR",e,file=sys.stderr)
        raise SystemExit(2)
