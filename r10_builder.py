"""Build/verify a nonbootable, original AirBridge evidence ISO.
No Apple OS binaries, firmware patches, signatures, or bootloader modifications."""
import argparse
import hashlib
import json
import pathlib
import re
import struct
import sys
from airbridge import macho_slice,read_manifest
from importaudit import parse_imports,commands,string
from verify_r6 import BRIDGES
from research_iso import make_iso,read_iso
ROOT=pathlib.Path(__file__).resolve().parent
EXPECTED={"airbridge-r9-ios12":("ABR9_12.BIN","12.0.0"),"airbridge-r9-ios13":("ABR9_13.BIN","13.1.0")}
BRIDGE=BRIDGES|{"_xpc_type_get_name"}
def sha(data):return hashlib.sha256(data).hexdigest()
def jbytes(data):return (json.dumps(data,indent=2,sort_keys=True)+"\n").encode()
def load(name):return json.loads((ROOT/name).read_text())
def defined_symbols(data):
    _,cmds=commands(data,0,len(data))
    tables=[struct.unpack_from("<4I",data,p+8) for cmd,p,n in cmds if cmd==2 and n>=24]
    if len(tables)!=1:raise ValueError("Need exactly one symbol table")
    symoff,count,stroff,size=tables[0]
    if count>100000 or symoff+16*count>len(data) or stroff+size>len(data):raise ValueError("Invalid symbol table")
    result=set()
    for i in range(count):
        strx,typ,section,desc,value=struct.unpack_from("<IBBHQ",data,symoff+16*i)
        if typ&0xe0 or not typ&1 or (typ&0x0e)!=0x0e or not section or not strx:continue
        if strx>=size:raise ValueError("Invalid symbol string")
        result.add(string(data,stroff+strx,stroff+size))
    return result
def inspect_binary(data,min_os):
    if len(data)>8*1024*1024:raise ValueError("Unexpectedly large diagnostic")
    m=macho_slice(data)
    if m["cpu"]!="0x100000c" or m["arm64e"] or m["file_type"]!=2 or m["minimum_os"]!=min_os:
        raise ValueError("Wrong diagnostic CPU/file type/target")
    cand={r["name"] for r in load("audit_candidates.json")["rows"]}
    imp=parse_imports(data)
    if imp["status"]!="ok":raise ValueError("Missing classic import table")
    imports={r["name"] for r in imp["imports"]}
    defs=defined_symbols(data)
    if not BRIDGE<=defs or defs&(cand-BRIDGE) or imports&(BRIDGE|cand):
        raise ValueError("Diagnostic bridge definitions/imports mismatch")
    if not {"_main","_ab_r6_component","_ab_r7_component","_ab_r8_component","_ab_stack_frame_test"}<=defs:
        raise ValueError("Missing original R9 component entry points")
    return {"cpu":"arm64","minimum_os":min_os,"bytes":len(data),"sha256":sha(data),
            "bridge_definitions":sorted(BRIDGE),"audited_candidate_undefined_imports":[],
            "dependencies":m["dependencies"],"verification":"classic Mach-O metadata only"}
def parse_checksums(text):
    result={}
    for line in text.splitlines():
        m=re.fullmatch(r"([0-9a-fA-F]{64})\s+([A-Za-z0-9.-]+)",line.strip())
        if not m or m[2] in result:raise ValueError("Malformed checksum")
        result[m[2]]=m[1].lower()
    if set(result)!=set(EXPECTED):raise ValueError("Checksum names must be the two original R9 diagnostics")
    return result
def make_payload(artifact):
    artifact=pathlib.Path(artifact)
    hashes=parse_checksums((artifact/"SHA256SUMS.txt").read_text())
    payload={}
    checks={}
    for name,(iso,min_os) in EXPECTED.items():
        data=(artifact/name).read_bytes()
        if sha(data)!=hashes[name]:raise ValueError("Checksum mismatch: "+name)
        result=inspect_binary(data,min_os)
        payload[iso]=data;checks[iso]=result
    deps=load("dependency_gaps.json")
    summary={"format":"airbridge-research-r10-v1","target":"iPad4,1","host_os":"iOS 12.5.8","reference":"iPadOS 13.1",
             "image_kind":"nonbootable diagnostic ISO, not an IPSW or iOS filesystem",
             "boot_gate":"BLOCKED","native_R9_device_result":"not_provided",
             "local_candidate_behaviors_tested_prior":6,"audited_candidates_unresolved":22,
             "framework_paths_not_listed":len(deps["not_listed_in_target_cache"]),
             "direct_strong_paths_not_listed":len(deps["direct_strong_not_listed"]),
             "diagnostics":checks}
    payload["STATUS.JSN"]=jbytes(summary)
    payload["STACK.JSN"]=jbytes(load("observed-stack-report.json"))
    payload["AUDIT.JSN"]=jbytes(load("provider_map.json"))
    payload["DEPS.JSN"]=jbytes(deps)
    payload["README.TXT"]=b"AIRBRIDGE R10 RESEARCH\r\nNON-BOOTABLE. NOT AN IOS RESTORE IMAGE.\r\nOriginal R9 test executables only; no Apple OS files.\r\nInspect STATUS.JSN and MANIFEST.JSN. R9 device tests pending.\r\nDo not flash this image or replace any system files.\r\n"
    manifest={name:{"bytes":len(body),"sha256":sha(body)} for name,body in sorted(payload.items())}
    payload["MANIFEST.JSN"]=jbytes({"format":"airbridge-research-r10-v1","files":manifest})
    return payload
def verify(image):
    files=read_iso(image)
    doc=json.loads(files["MANIFEST.JSN"])
    expected=doc["files"]
    if doc["format"]!="airbridge-research-r10-v1":raise ValueError("Manifest version")
    actual={n:{"bytes":len(b),"sha256":sha(b)} for n,b in files.items() if n!="MANIFEST.JSN"}
    if expected!=actual:raise ValueError("Image manifest mismatch")
    allowed={n for n,_ in EXPECTED.values()}|{"STATUS.JSN","STACK.JSN","AUDIT.JSN","DEPS.JSN","README.TXT"}
    if set(actual)!=allowed:raise ValueError("Unexpected payload")
    status=json.loads(files["STATUS.JSN"])
    if status["boot_gate"]!="BLOCKED" or status["native_R9_device_result"]!="not_provided":raise ValueError("Unexpected readiness claim")
    verified={iso:inspect_binary(files[iso],min_os) for iso,min_os in EXPECTED.values()}
    if status["diagnostics"]!=verified:raise ValueError("Diagnostic metadata mismatch")
    return {"integrity":"PASS","files":len(files),"size":len(image),"sha256":sha(image),
            "boot_gate":"BLOCKED","diagnostics":verified}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("build");a.add_argument("--artifact-dir",required=True);a.add_argument("--output",required=True)
    v=sub.add_parser("verify");v.add_argument("image")
    i=sub.add_parser("inspect-ipsw");i.add_argument("ipsw")
    a=p.parse_args()
    if a.command=="inspect-ipsw":
        m=read_manifest(a.ipsw)
        print(json.dumps({"version":m["version"],"build":m["build"],"supported_products":m["supported_products"],
                          "target_listed":"iPad4,1" in m["supported_products"],"boot_gate":"BLOCKED"},indent=2));return 0
    if a.command=="build":
        data=make_iso(make_payload(a.artifact_dir))
        report=verify(data)
        with pathlib.Path(a.output).open("xb") as f:f.write(data)
    else:report=verify(pathlib.Path(a.image).read_bytes())
    print(json.dumps(report,indent=2));return 0
if __name__=="__main__":
    try:raise SystemExit(main())
    except (OSError,ValueError,KeyError,struct.error) as e:
        print("ERROR",e,file=sys.stderr);raise SystemExit(2)
