"""Inspect Refract profiles as data, without running any code from the archive."""
from pathlib import Path
import ast
import json
import re
import sys
from zipfile import ZipFile
from graphics14 import PLUGINS,image,fingerprint
from inputs14 import check_manifest,unique,ROLES

def read(z, name):
    member=unique(z,name)
    if member.file_size>8*1024*1024:
        raise ValueError("Source file too large")
    return z.read(member)

def mapping(z, path, name):
    tree=ast.parse(read(z,path),filename=path)
    for statement in tree.body:
        if isinstance(statement,ast.Assign) and len(statement.targets)==1 and getattr(statement.targets[0],"id","")==name:
            if isinstance(statement.value,ast.Dict):
                return pairs(statement.value)
    raise ValueError("Expected a literal top-level mapping for "+name)

def pairs(d):
    if not isinstance(d,ast.Dict):
        raise ValueError("Unrecognized profile format")
    result={}
    for key,value in zip(d.keys,d.values):
        if not isinstance(key,ast.Constant) or not isinstance(key.value,str) or key.value in result:
            raise ValueError("Ambiguous profile keys")
        result[key.value]=value
    return result

def text(row,key):
    value=row[key]
    if not isinstance(value,ast.Constant) or not isinstance(value.value,str):
        raise ValueError("Expected a string for "+key)
    return value.value

def refract(z):
    roots=[s[:-len("systems/ios13.py")] for s in z.namelist() if re.fullmatch(r"(?:[^/]+/)?systems/ios13\.py",s)]
    if len(roots)!=1:
        raise ValueError("Expected one Refract iOS 13 profile")
    root=roots[0]
    system=mapping(z,root+"systems/ios13.py","SYSTEM")
    devices={}
    for path in sorted(z.namelist()):
        match=re.fullmatch(re.escape(root)+r"devices/([a-z][a-z0-9]*)\.py",path)
        if not match:
            continue
        device=match.group(1)
        dev=mapping(z,path,"DEVICE")
        ports=mapping(z,root+"ports/"+device+".py","PORTS")
        row={k:text(dev,k) for k in ("model","product","soc")}
        row["systems"]=sorted(ports)
        for key in ports:
            options=pairs(ports[key])
            if "gpu_source" in options:
                row.setdefault("graphics_sources",{})[key]=text(options,"gpu_source")
        devices[device]=row
    if not devices:
        raise ValueError("No device profiles")
    lines=read(z,root+"core/kcversion.py").decode().splitlines()
    return {"zip_comment":z.comment.decode(errors="replace")[:64],
            "ios13_version":text(system,"os_version"),"ios13_build":text(system,"build"),
            "devices":devices,
            "j71_ios13_profile":any(r["model"]=="j71ap" and r["product"]=="iPad4,1" and "ios13" in r["systems"] for r in devices.values()),
            "kcversion_j72_mentions":[i for i,line in enumerate(lines,1) if re.search(r"(?i)\bj72(?:ap)?\b",line)]}

def evidence(archive,metadata):
    with ZipFile(archive) as z:
        source=refract(z)
    firmware={}
    with ZipFile(metadata) as z:
        for role in ("target","donor"):
            row=check_manifest(json.loads(read(z,role+"-manifest.json")),role)
            cache=json.loads(read(z,role+"-cache.json"))
            if fingerprint(cache["image_paths"])!=ROLES[role]["paths_sha256"]:
                raise ValueError("R2 inventory mismatch")
            row["graphics_cache_paths"]=[p for p in cache["image_paths"] if p.startswith("/System/Library/Extensions/AGX")]
            row["graphics_imports_available"]=any(cache["libraries"].get(image(n),{}).get("imports") for n in PLUGINS)
            firmware[role]=row
        data=json.loads(read(z,"compatibility.json"))
    frameworks={}
    for key in ("Metal","IOSurface","QuartzCore"):
        path=f"/System/Library/Frameworks/{key}.framework/{key}"
        d=data["libraries"][path]
        frameworks[key]={"shared_exports":d["common"],"only_in_12":d["target_only"],
                         "only_in_13_count":len(d["donor_only"])}
    return {"refract":source,"firmware":firmware,"framework_export_changes":frameworks,
            "limitation":"These export changes are candidates. The R2 reports contain no per-driver import tables.",
            "native_driver_import_comparison":"pending raw caches","device_boot_tested":False}
if __name__=="__main__":
    print(json.dumps(evidence(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
