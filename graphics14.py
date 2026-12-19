"""Compare actual A7 user-mode graphics imports to the two shared caches.

The test direction is deliberate: keep A7 clients and change their libraries.
Only classic nlist declarations and whole-library re-exports are inspected.
"""
from collections import Counter
from contextlib import ExitStack
import hashlib
import mmap
import struct
from frameworkgraph import FrameworkCache
from importaudit import Graph
from inputs14 import ROLES

PLUGINS = ("AGXMetalA7","AGXGLDriver","AGXGLTelemetry")
FOUND = {"declared_direct","declared_via_reexport"}
LIMITS = [
    "A declaration establishes a matching name only. Method layouts and behavior remain untested.",
    "Missing cache paths may exist as separate files. A7 bundle executable extraction is outside scope.",
    "Classic undefined names may be incomplete after cache optimization. No bind stream or individual re-export alias validation.",
    "No kernel, graphics hardware or system boot is exercised."
]

def image(name):
    return f"/System/Library/Extensions/{name}.bundle/{name}"

def fingerprint(paths):
    return hashlib.sha256(("\n".join(sorted(paths))+"\n").encode()).hexdigest()

def classify(base, other, weak):
    if base not in FOUND:
        return "unknown_native_reference"
    if other in FOUND:
        return "name_declared"
    if other=="not_declared":
        return ("weak" if weak else "strong")+"_name_gap"
    if other=="provider_not_listed":
        return ("weak" if weak else "strong")+"_provider_unlisted"
    return "unknown_donor_reference"

def compare_one(name, reader, native, donor):
    path=image(name)
    result={"path":path,"donor_lists_original_path":path in donor.images}
    if path not in reader.images:
        return dict(result,status="unknown_native_image")
    try:
        raw=reader.imports(path)
        deps=reader.libraries(path)
    except (ValueError,IndexError,struct.error) as exc:
        return dict(result,status="unknown_native_parse",reason=str(exc))
    if not deps or raw["status"]!="ok" or not raw["imports"]:
        return dict(result,status="unknown_import_coverage",detail=raw["status"])
    # A weak load command also makes a dependency optional. A strong load
    # takes precedence if the same install name occurs more than once.
    strong={d["path"] for d in deps if not d["weak"]}
    optional={d["path"] for d in deps if d["weak"]}-strong
    result["strong_paths_unlisted"]=sorted(strong-set(donor.images))
    result["weak_paths_unlisted"]=sorted(optional-set(donor.images))
    result["dependency_count"]=len(deps)
    findings=[]
    pairs=Counter()
    totals=Counter()
    for imp in raw["imports"]:
        provider=imp["provider"]
        weak=imp["weak"] or provider in optional
        s1,owner1=native.resolve(provider,imp["name"])
        s2,owner2=donor.resolve(provider,imp["name"])
        state=classify(s1,s2,weak)
        totals[state]+=1
        if state!="name_declared":
            findings.append({"symbol":imp["name"],"provider":provider,"weak":weak,
                             "classification":state,"native_status":s1,"native_library":owner1,
                             "donor_status":s2,"donor_library":owner2})
        else:
            pairs[owner1,owner2]+=1
    if any(k.startswith("strong_") for k in totals) or result["strong_paths_unlisted"]:
        status="strong_differences"
    elif any(k.startswith("unknown_") for k in totals):
        status="incomplete"
    elif findings or result["weak_paths_unlisted"]:
        status="weak_differences"
    else:
        status="observed_names_declared"
    result.update(status=status, classic_import_count=len(raw["imports"]),
                  counts=dict(totals), findings=findings,
                  provider_matches=[{"native":a,"donor":b,"names":count}
                                    for (a,b),count in sorted(pairs.items())])
    return result

def compare_files(target, donor):
    with ExitStack() as stack:
        maps=[]
        for role,f in (("target",target),("donor",donor)):
            fp=stack.enter_context(f.open("rb"))
            mm=stack.enter_context(mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ))
            graph=Graph(mm)
            if graph.magic.split()!=["dyld_v1","arm64"] or fingerprint(graph.images)!=ROLES[role]["paths_sha256"]:
                raise ValueError("Cache inventory does not match the R2 "+role+" inventory")
            maps.append(graph)
        native,other=maps
        reader=FrameworkCache(native.d)
        try:
            results={name:compare_one(name,reader,native,other) for name in PLUGINS}
        finally:
            Graph.resolve.cache_clear()
    return {"direction":"iOS 12.5.8 A7 driver clients against iPadOS 13.1 providers",
            "plugins":results,"limitations":LIMITS,"boot_tested":False}
