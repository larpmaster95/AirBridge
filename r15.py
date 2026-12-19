"""Inspect two existing OS trees or verified OS images in read-only mode."""
import argparse
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from bundle15 import analyze,PLUGINS
from inputs14 import verify_workspace, SLOTS

@contextmanager
def mounted(volume):
    if sys.platform!="darwin":
        raise RuntimeError("Mounting original DMGs here requires macOS. Use the GitHub workflow or the trees option.")
    # Keep mountpoints out of the image scratch directory. Never recurse into a mount.
    point=Path(tempfile.mkdtemp(prefix="airbridge-ro-")).resolve()
    try:
        subprocess.run(["/usr/bin/hdiutil","attach","-readonly","-nobrowse","-mountpoint",str(point),str(volume.resolve())],
                        check=True,stdin=subprocess.DEVNULL,stdout=sys.stderr)
        try:
            if not os.path.ismount(point) or not (os.statvfs(point).f_flag & os.ST_RDONLY):
                raise RuntimeError("Read-only volume mount was not confirmed")
            yield point
        finally:
            subprocess.run(["/usr/bin/hdiutil","detach",str(point)],check=True,stdout=sys.stderr)
    finally:
        if point.is_dir() and not os.path.ismount(point):
            point.rmdir()

def inspect_workspace(folder):
    verify_workspace(folder)
    with ExitStack() as s:
        roots=[s.enter_context(mounted(folder/SLOTS[k])) for k in ("target","donor")]
        return analyze(*roots)

def summary(report):
    lines=["# A7 graphics bundle locations","","| Component | 16H88 | 17A844 |","|---|---|---|"]
    t,d=[report["volumes"][role]["bundles"] for role in ("target","donor")]
    for name in t:
        lines.append(f"| {name} | {t[name]['location']} | {d[name]['location']} |")
    lines+=["","## Metal exports only seen in iOS 12",""]
    for name in PLUGINS:
        row=report["metal_check"]["drivers"][name]
        if row["status"]!="count_matches_r14":
            lines.append(f"- {name} — incomplete comparison ({row['status']})")
        else:
            m=len(row["matching_12_only_names"])
            lines.append(f"- {name} — {m} matching records out of {row['import_records']}")
    lines+=["","The bundle paths, headers and symbol names were inspected offline. Driver loading and device boot remain untested."]
    return "\n".join(lines)+"\n"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest="action",required=True)
    x=s.add_parser("trees",help="Use already mounted complete target and donor OS roots")
    x.add_argument("native",type=Path)
    x.add_argument("donor",type=Path)
    x=s.add_parser("workspace",help="Inspect R14 original images on macOS")
    x.add_argument("root",type=Path)
    a=p.parse_args()
    report=analyze(a.native,a.donor) if a.action=="trees" else inspect_workspace(a.root)
    print(json.dumps(report,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
