"""Offline workspace for inspecting two unchanged OS volumes on a desktop."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from zipfile import ZipFile
from airbridge import read_manifest

HERE = Path(__file__).resolve().parent
ROLES = json.loads((HERE / "profiles.json").read_text(encoding="utf8"))
SLOTS = {"target":"J71-iOS12-reference.dmg","donor":"iPadOS13-userspace-source.dmg"}
BLOCK = 4 * 1024 * 1024

def hash_file(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(BLOCK), b""):
            h.update(b)
    return h.hexdigest()

def unique(z, name):
    matches = [x for x in z.infolist() if x.filename == name]
    if len(matches) != 1 or matches[0].is_dir():
        raise ValueError("Expected exactly one file for " + name)
    return matches[0]

def check_manifest(doc, role):
    p = ROLES[role]
    if (doc["build"], doc["version"]) != (p["build"],p["version"]) or p["product"] not in doc["supported_products"]:
        raise ValueError(role+" firmware product or version mismatch")
    rows = [r for r in doc["identities"] if r["board"] == p["board"]]
    if not rows or any((r["chip_id"],r["board_id"],r["components"].get("OS")) !=
                       (p["chip"],p["board_id"],p["dmg"]) for r in rows):
        raise ValueError(role+" identity or OS volume mismatch")
    return {key:p[key] for key in ("board","product","chip","build","version","dmg")}

def inspect_ipsw(path, role):
    p = ROLES[role]
    if hash_file(path) != p["ipsw_sha256"]:
        raise ValueError(role+" IPSW SHA-256 mismatch for build "+p["build"])
    with ZipFile(path) as z:
        unique(z,"BuildManifest.plist")
        member=unique(z,p["dmg"])
        if not 0 < member.file_size <= 16*1024**3:
            raise ValueError("Unexpected OS volume size")
    result=check_manifest(read_manifest(path),role)
    result.update(bytes=member.file_size, ipsw_sha256=p["ipsw_sha256"])
    return result

def stage(target, donor, dest):
    if os.path.lexists(dest):
        raise ValueError("Choose a new directory. Destination exists.")
    files={"target":target,"donor":donor}
    rows={k:inspect_ipsw(p,k) for k,p in files.items()}
    need=sum(x["bytes"] for x in rows.values())+128*1024**2
    dest.parent.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(dest.parent).free < need:
        raise ValueError("Additional space needed. Reserve %d bytes for extraction."%need)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix=".airbridge-stage-") as scratch:
        root=Path(scratch)/"volumes"
        root.mkdir()
        for role,path in files.items():
            out=root/SLOTS[role]
            print("Reading "+role+" OS volume",file=sys.stderr,flush=True)
            h=hashlib.sha256()
            with ZipFile(path) as z, z.open(unique(z,rows[role]["dmg"])) as src, out.open("xb") as f:
                for chunk in iter(lambda:src.read(BLOCK),b""):
                    f.write(chunk)
                    h.update(chunk)
            if out.stat().st_size!=rows[role]["bytes"] or hash_file(out)!=h.hexdigest():
                raise ValueError("Output verification failed for "+role)
            rows[role].update(local=out.name, volume_sha256=h.hexdigest())
        report={"purpose":"Two unmodified OS volumes for offline inspection",
                "combined":False,"device_boot_tested":False,"volumes":rows}
        (root/"workspace.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
        if os.path.lexists(dest):
            raise ValueError("Destination appeared during extraction")
        root.rename(dest)
    return report

def verify_workspace(dest):
    r=json.loads((dest/"workspace.json").read_text(encoding="utf8"))
    if r.get("combined") is not False or r.get("device_boot_tested") is not False:
        raise ValueError("Unexpected workspace claims")
    for role,name in SLOTS.items():
        m=r["volumes"][role]
        f=dest/name
        if any(m[key]!=ROLES[role][key] for key in ("board","product","chip","build","version","dmg","ipsw_sha256")):
            raise ValueError("Metadata mismatch")
        if m["local"]!=name or f.is_symlink() or not f.is_file() or f.stat().st_size!=m["bytes"] or hash_file(f)!=m["volume_sha256"]:
            raise ValueError("Volume mismatch for "+role)
    return {"integrity":"matches local workspace manifest","combined":False,"device_boot_tested":False}
