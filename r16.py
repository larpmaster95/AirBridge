"""Host-only inspection of temporary graphics image exports. Emits metadata only."""
from contextlib import ExitStack
import json
import mmap
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from inputs14 import HERE,SLOTS,verify_workspace,hash_file
from bundle15 import verify_volume,safe,BASE,PLUGINS,ROLES,FrameworkCache,fingerprint,image
from r15 import mounted
import compare18
from linkage16 import inspect_file,source_record

REF=json.loads((HERE/"r15-reference.json").read_text(encoding="utf8"))
MAX=256*1024*1024

def examine(path,source=None):
    if not path.is_file() or path.is_symlink() or not 0<path.stat().st_size<=MAX:
        raise ValueError("Expected bounded regular image file")
    output={"file_bytes":path.stat().st_size,"sha256":hash_file(path)}
    try:
        output.update(inspect_file(path.read_bytes(),source))
    except (ValueError,struct.error) as e:
        output.update(status="unreadable_export",reason=str(e))
    return output

def inspect_export(cachepath,cache,name,temp):
    src=source_record(cache,image(name))
    if len(src[2])!=BASE["clients"][name]["import_records"]:
        raise ValueError("Import count differs from R14/R15")
    if [p for p in cache.images if p.rsplit("/",1)[-1]==name]!=[image(name)]:
        raise ValueError("Ambiguous source name")
    out=temp/name
    out.mkdir()
    proc=subprocess.run(["ipsw","dyld","extract",str(cachepath.resolve()),name,
                         "--output",str(out),"--cache",str(temp/"names.a2s")],
                        cwd=out,stdin=subprocess.DEVNULL,capture_output=True,
                        text=True,errors="replace",timeout=240)
    if proc.returncode:
        print(name,"export failed:",proc.stderr[-700:],file=sys.stderr)
        return {"status":"export_failed","returncode":proc.returncode,"source_header":src[0]}
    found=[p for p in out.rglob(name) if p.is_file() and not p.is_symlink() and
           p.resolve().is_relative_to(out.resolve())]
    if len(found)!=1:
        return {"status":"ambiguous_export","file_count":len(found),"source_header":src[0]}
    result=examine(found[0],src)
    # Independent read by Xcode. Do not run the analyzed image.
    import re
    try:
        query=subprocess.run(["xcrun","dyld_info","-imports",str(found[0])],cwd=out,capture_output=True,
                             text=True,errors="replace",timeout=25)
        tokens=set(re.findall(r"[^\s(),]+",query.stdout))
        reference={row["name"] for row in src[2]}
        result["xcode_check"]={"exit":query.returncode,"reference_tokens":len(reference & tokens),
                               "error":query.stderr[-240:] if query.returncode else None}
    except (OSError,subprocess.TimeoutExpired):
        result["xcode_check"]={"status":"unavailable"}
    return result

def analyze(target,donor):
    native=verify_volume(target,"target")
    verify_volume(donor,"donor")
    control=safe(donor,image("AGXGLDriver").lstrip("/"))
    if hash_file(control)!=REF["r15_control_sha256"]:
        raise ValueError("Donor OpenGL file does not match the R15 digest")
    ref=examine(control)
    findings={}
    with native.open("rb") as fp,mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ) as data:
        cache=FrameworkCache(data)
        if cache.magic.split()!=["dyld_v1","arm64"] or fingerprint(cache.images)!=ROLES["target"]["paths_sha256"]:
            raise ValueError("Unexpected 16H88 graphics cache")
        with tempfile.TemporaryDirectory(prefix="airbridge-analysis-") as work:
            for name in PLUGINS:
                print("Inspecting",name,file=sys.stderr,flush=True)
                try:
                    findings[name]=inspect_export(native,cache,name,Path(work).resolve())
                except (ValueError,KeyError,OSError,struct.error,subprocess.TimeoutExpired) as exc:
                    findings[name]={"status":"unknown","detail":str(exc)[:400]}
    return {"project":"AirBridge R18","donor_against_ios12":compare18.analyze(target,donor),"target":"iPad4,1","reference":REF,
            "control_17A844_AGXGLDriver":ref,"clients_16H88":findings,
            "driver_loaded":False,"device_boot_tested":False,
            "scope":["Mach-O file structure and distinct names at classic normal/lazy bind operations only.",
                     "Symbol names may repeat. Provider identity and semantic compatibility are not inferred.",
                     "Weak coalescing, threaded and chained fixups are outside the name comparison.",
                     "An export can depend on cache-specific state even if every recorded name is covered.",
                     "The OpenGL file is a parser control. It does not establish A7 hardware support."]}

def inspect_workspace(folder):
    verify_workspace(folder)
    with ExitStack() as stack:
        roots=[stack.enter_context(mounted(folder/SLOTS[k])) for k in ("target","donor")]
        return analyze(*roots)

def summary(report):
    ref=report["control_17A844_AGXGLDriver"]
    rows=["# A7 loader metadata","", "The 17A844 standalone OpenGL control returned `"+ref["status"]+"`.","",
          "| 16H88 component | Result | Distinct reference names | Seen at bind sites | Cache flag |",
          "| --- | --- | ---: | ---: | --- |"]
    for name,r in report["clients_16H88"].items():
        rows.append("| "+" | ".join(str(x) for x in (name,r["status"],r.get("reference_distinct_names","?"),
                     r.get("reference_names_seen","?"), r.get("header",{}).get("cache_flag","?")))+" |")
    rows.extend(["","A tool failure or an unassessed format gives no conclusion about the driver. No images were loaded on a device."])
    rows+=["","## iPadOS 13.1 clients against the installed iOS 12 libraries","",
           "| Framework and strong dependencies | Nodes | Unassessed nodes | Imports | Strong name gaps | Strong imports from unlisted providers | Unique strong pairs |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for root,r in report["donor_against_ios12"].items():
        c=r["counts"]
        rows.append("| "+" | ".join(map(str,[root.split("/")[-1],r["strong_nodes"],len(r["unassessed_nodes"]),r["compared_records"],c.get("missing_name",0),c.get("missing_provider",0),r["distinct_strong_gaps"]]))+" |")
    rows+=["","Rows overlap. These are symbol names from classic import tables. A provider outside a shared cache may also exist on disk. These differences concern running newer clients against older libraries. They do not directly measure boot compatibility of a full 13.1 system."]
    rows+=["", "## Focused comparison against the iOS 12 kernel library", "",
           "This counts imports attributed to libsystem_kernel in each 13.1 dependency closure and looks for the same names in the 12.5.8 kernel library. Other 13.1 providers stay together in this model. The counts omit unresolved provider attribution. They do not test system call behavior, the kernel itself, or boot.",""]
    for root,r in report["donor_against_ios12"].items():
        boundary=r["kernel_library_only"]
        rows.append("- "+root.split("/")[-1]+" — "+str(sum(boundary["counts"].values()))+" attributed import records, "+str(len(boundary["strong_missing_clients"]))+" distinct missing strong names.")
    rows+=["","A row marked names_seen_without_explicit_end ended at the declared byte limit after a complete binding operation. That result remains qualified. Xcode import token counts are reported separately in the JSON."]
    return "\n".join(rows)+"\n"

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace",type=Path)
    args=parser.parse_args()
    print(json.dumps(inspect_workspace(args.workspace),indent=2))
