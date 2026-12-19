#!/usr/bin/env python3
"""Read-only R7 compatibility status and optional staging-tree inventory.
Never loads or runs donor files; an inventory is not a boot test."""
import argparse
import collections
import json
import pathlib
import re
import stat
from airbridge import inspect_macho

ROOT=pathlib.Path(__file__).resolve().parent
XPC_SYMBOL="_xpc_type_get_name"
XPC_LABELS=("null","bool","int64","uint64","double","date","data","string","uuid","array","dictionary")
CORE=("/sbin/launchd","/usr/lib/dyld","/System/Library/CoreServices/SpringBoard.app/SpringBoard",
      "/System/Library/PrivateFrameworks/SpringBoard.framework/SpringBoard")

def read_json(name):
    return json.loads((ROOT/name).read_text())

def category(name):
    if name.startswith("_objc_opt_"): return "objc_message"
    if name==XPC_SYMBOL: return "xpc_type_identity"
    if name=="___chkstk_darwin": return "compiler_stack_abi"
    if name.startswith("_launch_perfcheck_"): return "launch_metadata"
    if name.startswith("_os_variant_"): return "environment_variant"
    if name.startswith(("_posix_spawn","_coalition_","_kpersona_")): return "process_kernel_interface"
    if name.startswith(("_xpc_","__xpc_")): return "xpc_other"
    raise ValueError(f"Unclassified candidate: {name}")

def verify_xpc_log(text, minimum):
    """Recognize a complete R7 test transcript; not cryptographic attestation."""
    lines=[line.strip() for line in text.splitlines()]
    required=["AirBridge R7 XPC Darwin 18.7.0 iPad4,1",
              f"COMPILED_MIN_IOS {minimum}",
              "RESULT PASS tests=35 failures=0",
              "UNKNOWN null type PASS","UNKNOWN unrecognized token PASS"]
    required += [f"{check} {label} PASS" for label in XPC_LABELS for check in ("TYPE","LABEL","STABLE")]
    if any(lines.count(line)!=1 for line in required):
        return False
    if any(re.search(r'\bFAIL(?:URES)?\b|\bAPI_SETUP_MISSING\b',line) for line in lines):
        return False
    return True

def staged_entry(root, name):
    # Canonicalize both operands before checking containment. On macOS
    # temporary directories may be exposed through /var -> /private/var.
    # Never open a file whose resolved path lies outside the offline root.
    try:
        root=pathlib.Path(root).resolve(strict=True)
        path=root/name.lstrip("/")
        resolved=path.resolve(strict=True)
    except (OSError,RuntimeError):
        return {"path":name,"state":"not_separately_found"}
    if root not in resolved.parents:
        return {"path":name,"state":"outside_staging_root"}
    try:
        s=resolved.stat()
        if not stat.S_ISREG(s.st_mode):
            return {"path":name,"state":"not_regular_file"}
        result={"path":name,"state":"separate_file","size":s.st_size}
        if name in CORE:
            # Read-only metadata; preserve errors as unresolved, never execute.
            try:
                result["arm64_slices"]=[{"cpu":m["cpu"],"arm64e":m["arm64e"],"minimum_os":m["minimum_os"]}
                    for m in inspect_macho(resolved)]
            except (ValueError,OSError) as e:
                result["inspection_error"]=str(e)
        return result
    except OSError:
        return {"path":name,"state":"unreadable"}

def build_report(staging_root=None,ios12_text=None,ios13_text=None):
    rows=read_json("audit_candidates.json")["rows"]
    observation=read_json("r6-observation.json")
    deps=read_json("dependency_gaps.json")
    names={r["name"] for r in rows}
    if len(rows)!=28 or len(names)!=28 or names!=set(observation["observed_not_found"]):
        raise ValueError("Invalid R6 candidate inventory")
    if len(deps["not_listed_in_target_cache"])!=63 or len(deps["direct_strong_not_listed"])!=16:
        raise ValueError("Invalid framework inventory")
    log12=verify_xpc_log(ios12_text,120000) if ios12_text else False
    log13=verify_xpc_log(ios13_text,130100) if ios13_text else False
    findings=[]
    for row in rows:
        name=row["name"]
        cat=category(name)
        status="unresolved"
        if cat=="objc_message": status="r6_local_device_tests_passed"
        elif cat=="xpc_type_identity":
            status="r7_local_device_tests_passed" if log12 and log13 else "r7_partial_candidate_pending_device"
        elif cat=="compiler_stack_abi": status="compile_only_investigation"
        findings.append({**row,"category":cat,"status":status})
    report={
        "device":observation["device"],"darwin":observation["darwin"],
        "baseline_source":observation["source"],"audit":observation["audit"],
        "categories":dict(collections.Counter(x["category"] for x in findings)),
        "candidate_status":dict(collections.Counter(x["status"] for x in findings)),
        "candidates":findings,"xpc_transcript_checks":{"ios12":log12,"ios13":log13},
        "framework_graph":{"paths":deps["node_count"],"target_cache_not_listed":len(deps["not_listed_in_target_cache"]),
                           "direct_strong_not_listed":deps["direct_strong_not_listed"]},
        "boot_gate":"BLOCKED",
        "reasons":["App-local symbols do not satisfy another executable's runtime linkage.",
                   "Private process, IPC, compiler ABI and service dependencies remain unresolved.",
                   "Cache inventory does not establish on-disk availability or compatibility.",
                   "No donor boot, driver, kernel ABI or recovery test has been demonstrated."]
    }
    if staging_root is not None:
        root=pathlib.Path(staging_root).resolve(strict=True)
        if not root.is_dir() or root==pathlib.Path(root.anchor):
            raise ValueError("Expected a separate offline staging directory, not the host root")
        report["staging_inventory"]=[staged_entry(root,p) for p in sorted(set(CORE)|set(deps["direct_strong_not_listed"]))]
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--staging-root",type=pathlib.Path)
    p.add_argument("--ios12-log",type=pathlib.Path)
    p.add_argument("--ios13-log",type=pathlib.Path)
    p.add_argument("--json",action="store_true")
    p.add_argument("--require-ready",action="store_true",help="Exit 2 while boot readiness is blocked")
    a=p.parse_args()
    r=build_report(a.staging_root,a.ios12_log.read_text() if a.ios12_log else None,
                   a.ios13_log.read_text() if a.ios13_log else None)
    if a.json: print(json.dumps(r,indent=2))
    else:
        print("AirBridge R7 read-only preflight",r["device"],"Darwin",r["darwin"])
        for k,v in sorted(r["candidate_status"].items()): print(k,v)
        for k,v in sorted(r["categories"].items()): print("CATEGORY",k,v)
        print("FRAMEWORKS",r["framework_graph"]["paths"],"target_cache_not_listed",r["framework_graph"]["target_cache_not_listed"],
              "direct_strong_not_listed",len(r["framework_graph"]["direct_strong_not_listed"]))
        for item in r.get("staging_inventory",[]): print("STAGING",item["state"],item["path"])
        print("BOOT_GATE",r["boot_gate"])
        for reason in r["reasons"]: print("-",reason)
    return 2 if a.require_ready and r["boot_gate"]!="READY" else 0
if __name__=="__main__":
    raise SystemExit(main())
