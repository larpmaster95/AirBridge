"""Windows and desktop, read only. Inspect existing results or identify an original input."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import plistlib
import re
import sys
from zipfile import ZipFile, BadZipFile
from r19_config import CHOICES, HERE, NAMES, PROFILES, ROOTS, XNU, KERNEL, LAUNCH, selected

R10="8e00e99eafe94a5d0133e9a76f2c6756a89d568a7d4aca02e03742ed9d121110"
FILES=("r19.py","r19_config.py","r19_names.json","profiles.json","R19-Check.cmd",
       "comparison.json","xnu.json","R19-results.html","README.txt","matrix.csv")

def require(ok,reason):
    if not ok: raise ValueError(reason)

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(4*1024**2),b""):h.update(chunk)
    return h.hexdigest()

def read(filepath):
    def pairs(items):
        result=dict(items)
        require(len(result)==len(items),"Duplicate JSON keys")
        return result
    return json.loads(filepath.read_text(encoding="utf8"),object_pairs_hook=pairs)

def inspect(path):
    require(path.is_file(),"Expected an existing file")
    tag=digest(path)
    if tag==R10:
        return "R10 research ISO detected. It contains diagnostics and cannot restore or boot an iPad."
    match=next((k for k,p in PROFILES.items() if tag==p["ipsw_sha256"]),None)
    if not match:
        return "Unrecognized SHA-256. This file is outside the two verified firmware inputs. No compatibility conclusion."
    with ZipFile(path) as z:
        entries=[i for i in z.infolist() if i.filename=="BuildManifest.plist"]
        require(len(entries)==1 and entries[0].file_size <= 32*1024**2,"Unexpected manifest")
        m=plistlib.loads(z.read(entries[0]))
    return describe(m,match)

def describe(m,match):
    p=PROFILES[match]
    require((m["ProductVersion"],m["ProductBuildVersion"])==(p["version"],p["build"]),"Wrong version or build")
    ids={(r.get("Info",{}).get("DeviceClass"),r.get("ApChipID"),r.get("ApBoardID")) for r in m["BuildIdentities"]}
    products=set(m["SupportedProductTypes"])
    def supports(profile):
        return (profile["product"] in products and (profile["board"],profile["chip"],profile["board_id"]) in ids)
    require(supports(p),"Unexpected hardware profile")
    require(supports(PROFILES["target"])==(match=="target"),"Unexpected iPad4,1 identity")
    suffix=("The iPad4,1 board identity is present. Signing status is untested." if match=="target"
            else "No iPad4,1 board identity. This donor does not target your iPad.")
    return "Verified original "+p["version"]+" ("+p["build"]+"). "+suffix

def check_files(root):
    entries={}
    for line in (root/"SHA256SUMS.txt").read_text(encoding="ascii").splitlines():
        h,sep,n=line.partition("  ")
        require(sep and n in FILES and n not in entries and re.fullmatch("[0-9a-f]{64}",h),"Bad checksum list")
        entries[n]=h
    require(set(entries)==set(FILES),"Incomplete checksum list")
    for name,h in entries.items():
        require(digest(root/name)==h,"Checksum mismatch for "+name)

def losses(row):
    return {n for entries in row["lost"].values() for _,n in entries}

def check_row(row):
    require(type(row["nodes"]) is int and row["nodes"]>0,"Empty client graph")
    counts=row["counts"]
    require(set(counts)<={"lost","inconclusive","matched","optional","native_unconfirmed"},"Unknown record type")
    require(all(type(n) is int and n>=0 for n in counts.values()),"Invalid import counts")
    require(sum(counts.values())==row["records"] and counts.get('matched',0)>0,"Import totals differ")
    for label,key in (("lost","lost"),("unconfirmed","inconclusive")):
        entries=row[label]
        for client,group in entries.items():
            require(client.startswith("/") and group,"Invalid import group")
            require(all(len(i)==2 and i[0].startswith("/") and i[1] for i in group),"Invalid provider")
            require(len(set(map(tuple,group)))==len(group),"Duplicated import")
        n=sum(map(len,entries.values()))
        require((counts.get(key,0)>0)==(n>0) and n<=counts.get(key,0),"Evidence disagrees with totals")
    require(len(losses(row))==row["unique_lost_names"],"Wrong number of missing names")
    require(set(row["tracked"])<=set(NAMES),"Unknown R18 name")
    for symbol,instances in row["tracked"].items():
        for client,path,state,leaf in instances:
            require(state in ("found","absent","unknown") and (state=="found")==bool(leaf),"Bad resolution")

def validate(doc,sources):
    require(doc["revision"]==19 and doc["mode"]=="static","Unexpected model")
    manifest=doc["manifest"]
    require(manifest["combined"] is False and manifest["device_boot_tested"] is False,"Unexpected boot claim")
    for role,p in PROFILES.items():
        item=manifest["volumes"][role]
        require(all(item[k]==p[k] for k in ("product","board","build","version","chip","ipsw_sha256","dmg")),"Input identity mismatch")
        if "board_id" in item:require(item["board_id"]==p["board_id"],"Incorrect board identifier")
        require(p["product"] in item["supported"] and p["board"] in item["boards"],"Expected board is missing")
        require(all(b==(role=="target") for b in ("iPad4,1" in item["supported"],"j71ap" in item["boards"],item["j71_identities"]>0)),"Wrong J71 identity")
        require(re.fullmatch("[0-9a-f]{64}",item["volume_sha256"]),"Missing OS volume digest")
    results=doc["results"]
    require(set(results["controls"])=={"16H88","17A844"},"Missing controls")
    for clients in results["controls"].values():
        require(set(clients)==set(ROOTS),"Missing control client")
        for row in clients.values():
            check_row(row)
            require(not row["lost"] and not row["unconfirmed"],"A native control lost a known import")
    variants=results["variants"]
    require(len(variants)==32 and [row["mask"] for row in variants]==list(range(32)),"Incomplete variant set")
    for v in variants:
        require(v["older"]==selected(v["mask"]),"Inconsistent variant selection")
        require(set(v["clients"])==set(ROOTS),"Missing startup client")
        for row in v["clients"].values():check_row(row)
        check_row(v["launch12"])
    retained=results["legacy_base"]
    require(set(retained["clients"])==set(ROOTS),"Missing base comparison")
    require({LAUNCH,KERNEL}<=set(retained["paths"]) and len(set(retained['paths']))==results["controls"]["16H88"]["launchd"]["nodes"],"Wrong retained library set")
    for row in retained['clients'].values():check_row(row)
    require(retained["clients"]["launchd"]==results["controls"]["16H88"]["launchd"],"Retained launchd diverged from control")
    direct={name for _,name in variants[0]['clients']['launchd']['lost'].get(LAUNCH,[])}
    require(direct and set(NAMES)==losses(variants[0]['clients']['SpringBoard']),"R18 baseline could not be reproduced")
    require(set(sources)==set(XNU),"Incomplete source references")
    for version,sha in XNU.items():
        record=sources[version]
        require(record["commit"]==sha and set(record["paths"])==(set(NAMES)|direct),"Source references differ")
        require(set(record["controls"])=={"mach_absolute_time","task_info"} and min(record["controls"].values())>0,"Search controls failed")
        for paths in record["paths"].values():
            for p,lines in paths.items():
                require(p.startswith(("osfmk/","bsd/","libsyscall/")) and ".." not in p.split("/"),"Invalid source path")
                require(lines and all(type(i) is int and i>=1 for i in lines),"Invalid reference line")
    return variants

def totals(v):
    groups=v["clients"]
    return (len(set().union(*(losses(r) for r in groups.values()))),
            sum(len(r["missing_images"])+len(r["unreadable_tables"]) for r in groups.values()),
            sum(r["counts"].get("inconclusive",0) for r in groups.values()))

def all_cases(variants,retained):
    for v in variants:
        yield dict(v,launch_version="13.1",case="D%02d"%v['mask'])
    for v in variants:
        yield dict(v,launch_version="12.5.8",case="T%02d"%v['mask'],
                   clients={"launchd":v["launch12"],"SpringBoard":v["clients"]["SpringBoard"]})
    yield dict(older=["full native launchd closure"],launch_version="12.5.8",
               case="T-full",clients=retained["clients"])

def summary(variants,retained):
    first=variants[0]
    print("AirBridge R19   iPad4,1 / J71AP   12.5.8 (16H88) and 13.1 (17A844)")
    print("Evidence checks passed. This is a read-only comparison of name declarations.")
    print("13.1 restore identity for iPad4,1       ABSENT")
    print("Physical device and tethered boot      UNTESTED")
    print("12.5.8 kernel library with other 13.1 libraries")
    for client,r in first["clients"].items():
        print("  %-12s %d distinct required names lost"%(client,r["unique_lost_names"]))
    cases=list(all_cases(variants,retained))
    print("Cases with a confirmed name loss       %d / %d"%(sum(totals(v)[0]>0 for v in cases),len(cases)))
    for v in [cases[0],cases[32],cases[-1]]:
        print("  %-8s %d distinct names across both trees"%(v["case"],totals(v)[0]))
    print("See R19-results.html for missing names, source references and limitations.")

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=["verify","cases","inspect"],nargs="?",default="verify")
    p.add_argument("file",nargs="?",type=Path)
    a=p.parse_args(argv)
    if bool(a.file)!=(a.command=="inspect"):p.error("Use inspect with one local file")
    try:
        check_files(HERE)
        doc=read(HERE/"comparison.json")
        variants=validate(doc,read(HERE/"xnu.json"))
        retained=doc["results"]["legacy_base"]
        if a.file:
            print(inspect(a.file))
        else:
            summary(variants,retained)
            if a.command=="cases":
                print("ID    Launch    Spring    Union    Additional iOS 12 choices")
                for v in all_cases(variants,retained):
                    l,s=[v["clients"][c]["unique_lost_names"] for c in ROOTS]
                    print("%-6s%6d    %6d    %5d    %s"%(v['case'],l,s,totals(v)[0],",".join(v["older"]) or "-"))
        return 0
    except (ValueError,KeyError,AttributeError,TypeError,OSError,IndexError,BadZipFile) as exc:
        print("Evidence could not be verified.",str(exc),file=sys.stderr)
        return 1

if __name__=="__main__":sys.exit(main())
