"""Inspect original bundle locations and legacy cache metadata without loading drivers."""
import json
import mmap
import plistlib
import stat
import struct
from contextlib import ExitStack
from airbridge import inspect_macho
from inputs14 import HERE, ROLES, hash_file
from graphics14 import PLUGINS, image, fingerprint
from frameworkgraph import FrameworkCache

CONTROLS=("AGXMetalA8","AGXMetalA8X")
METAL="/System/Library/Frameworks/Metal.framework/Metal"
VERSION="System/Library/CoreServices/SystemVersion.plist"
EXTENSIONS="System/Library/Extensions"
CACHE="System/Library/Caches/com.apple.dyld/dyld_shared_cache_arm64"
BASE=json.loads((HERE/"baseline.json").read_text(encoding="utf8"))
PREVIOUS=set(json.loads((HERE/"observed.json").read_text(encoding="utf8"))["framework_export_changes"]["Metal"]["only_in_12"])

def safe(root,location):
    p=root
    for part in location.split("/"):
        if part in ("",".","..") or "\\" in part or ":" in part:
            raise ValueError("Invalid path")
        p=p/part
        if p.is_symlink() or (getattr(p,"is_junction",lambda:False)()):
            raise ValueError("Link encountered in input path")
    if not p.resolve().is_relative_to(root.resolve()):
        raise ValueError("Path escaped input tree")
    return p

def read_plist(path):
    if not path.is_file() or path.stat().st_size>4*1024*1024:
        raise ValueError("Missing or oversized property list")
    d=plistlib.loads(path.read_bytes())
    if not isinstance(d,dict):
        raise ValueError("Invalid property list")
    return d

def verify_volume(root,role):
    v=read_plist(safe(root,VERSION))
    p=ROLES[role]
    if (v.get("ProductVersion"),v.get("ProductBuildVersion")) != (p["version"],p["build"]):
        raise ValueError("Wrong SystemVersion for "+role)
    ext=safe(root,EXTENSIONS)
    if not ext.is_dir():
        raise ValueError("Missing Extensions directory")
    matches=[p for p in (safe(root,CACHE), safe(root,"System/Library/dyld/dyld_shared_cache_arm64")) if p.is_file()]
    if len(matches)!=1:
        raise ValueError("Expected one plain ARM64 cache in "+role+" volume")
    return matches[0]

def disk_bundle(root,name):
    path=EXTENSIONS+"/"+name+".bundle"
    row={"bundle":"/"+path}
    try:
        folder=safe(root,path)
        try:
            mode=folder.stat().st_mode
        except FileNotFoundError:
            return dict(row,disk="bundle_absent")
        if not stat.S_ISDIR(mode):
            return dict(row,disk="unexpected_entry")
        listing=sorted(p.name for p in folder.iterdir())
        row["top_level_entries"]=listing[:80]
        row["entry_count"]=len(listing)
        info=safe(root,path+"/Info.plist")
        if not info.is_file():
            info=safe(root,path+"/Resources/Info.plist")
        meta=read_plist(info) if info.is_file() else {}
        executable=meta.get("CFBundleExecutable",name)
        if not isinstance(executable,str) or not executable or any(c in executable for c in "/\\:\0"):
            raise ValueError("Invalid CFBundleExecutable")
        row.update(bundle_id=meta.get("CFBundleIdentifier"),declared_executable=meta.get("CFBundleExecutable"),
                   info_present=bool(meta),expected_filename=executable)
        if not all(isinstance(k,(str,type(None))) for k in (row["bundle_id"],row["declared_executable"])):
            raise ValueError("Invalid bundle metadata")
        binary=safe(root,path+"/"+executable)
        try:
            st=binary.stat()
        except FileNotFoundError:
            return dict(row,disk="executable_absent")
        if not stat.S_ISREG(st.st_mode):
            return dict(row,disk="unexpected_entry")
        row["bytes"]=st.st_size
        if not st.st_size:
            return dict(row,disk="empty_placeholder")
        if st.st_size>1024*1024*1024:
            return dict(row,disk="unexpected_size")
        row["sha256"]=hash_file(binary)
        slices=inspect_macho(binary)
        row["mach_o"]=[{k:v for k,v in s.items() if k in ("cpu","arm64e","file_type","minimum_os","platform","encrypted")} for s in slices]
        # Only an ordinary ARM64 dylib or bundle is a standalone-file candidate.
        candidate=any(s["cpu"]=="0x100000c" and not s["arm64e"] and s["file_type"] in (6,8) for s in slices)
        return dict(row,disk="arm64_file_candidate" if candidate else "other_mach_o")
    except (OSError,ValueError,OverflowError,struct.error,plistlib.InvalidFileException) as exc:
        return {"bundle":"/"+path,"disk":"unknown","reason":type(exc).__name__}

def classify(disk,listed):
    if disk=="arm64_file_candidate":
        return "file_and_cache" if listed else "standalone_file_candidate"
    if disk in ("bundle_absent","executable_absent","empty_placeholder"):
        return "cache_only_observed" if listed else "absent_at_checked_paths"
    return "unknown"

def inspect_tree(root,cache):
    report={}
    for name in PLUGINS+CONTROLS:
        row=disk_bundle(root,name)
        listed=image(name) in cache.images
        row["cache_path_listed"]=listed
        row["location"]=classify(row["disk"],listed)
        report[name]=row
    return report

def metadata(native,donor):
    a=native.image(METAL)
    b=donor.image(METAL)
    if a["status"]!="ok" or b["status"]!="ok":
        raise ValueError("Metal export inventory unavailable")
    ten=set(a["exports"])-set(b["exports"])
    if ten!=PREVIOUS:
        raise ValueError("Metal exports differ from the R2 evidence")
    drivers={}
    for name in PLUGINS:
        raw=native.imports(image(name))
        if raw["status"]!="ok" or not raw["imports"]:
            drivers[name]={"status":"unknown","reason":raw["status"]}
            continue
        rows=raw["imports"]
        found=[{"name":i["name"],"provider":i["provider"],"weak":i["weak"]} for i in rows if i["name"] in ten]
        direct=[i["name"] for i in rows if i["provider"]==METAL]
        good=len(rows)==BASE["clients"][name]["import_records"]
        drivers[name]={"status":"count_matches_r14" if good else "count_changed",
                       "import_records":len(rows),"matching_12_only_names":found,
                       "direct_metal_import_records":len(direct)}
    return {"metal_12_only":sorted(ten),"drivers":drivers}

def analyze(target,donor):
    out={"device_boot_tested":False,"r14_baseline":BASE,"volumes":{}}
    with ExitStack() as stack:
        cache={}
        for role,root in (("target",target),("donor",donor)):
            path=verify_volume(root,role)
            fp=stack.enter_context(path.open("rb"))
            data=stack.enter_context(mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ))
            cache[role]=FrameworkCache(data)
            c=cache[role]
            if c.magic.split()!=["dyld_v1","arm64"] or fingerprint(c.images)!=ROLES[role]["paths_sha256"]:
                raise ValueError("Unexpected cache for "+role)
            out["volumes"][role]={"build":ROLES[role]["build"],"bundles":inspect_tree(root,c)}
        out["metal_check"]=metadata(cache["target"],cache["donor"])
    out["limitations"]=["Only inspected paths and classic import names are covered.",
        "A standalone file candidate has a matching Mach-O header. Loading and compatibility are unverified.",
        "Cache presence does not establish a standalone executable. No image was loaded or installed."]
    return out
