"""GitHub-hosted macOS job. Keep all large inputs under a temporary directory."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
from inputs14 import ROLES, inspect_ipsw
from graphics14 import compare_files

def obtain(root,role):
    data=ROLES[role]
    folder=root/role
    folder.mkdir()
    fw=folder/"original.ipsw"
    caches=folder/"cache"
    caches.mkdir()
    print("Reading Apple archive",data["build"],flush=True)
    subprocess.run(["curl","--fail","--location","--silent","--show-error","--retry","3",
                    "--proto","=https","--proto-redir","=https","--output",str(fw),data["ipsw_url"]],check=True)
    manifest=inspect_ipsw(fw,role)
    subprocess.run(["ipsw","extract","--dyld","--dyld-arch","arm64","-o",str(caches),str(fw)],check=True)
    found=[p for p in caches.rglob("dyld_shared_cache_arm64") if p.is_file()]
    if len(found)!=1:
        raise ValueError("Expected exactly one plain ARM64 cache for "+role)
    fw.unlink()
    return manifest,found[0]

def main():
    dest=Path("r14-result")
    dest.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory(dir=os.environ.get("RUNNER_TEMP")) as tmp:
        target,a=obtain(Path(tmp),"target")
        donor,b=obtain(Path(tmp),"donor")
        report=compare_files(a,b)
        report.update(inputs={"target":target,"donor":donor})
        (dest/"j71-graphics.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
        summary=["# J71 native graphics clients against 17A844","",
                 "| Image | Status | Recorded imports | Strong name gaps | Unlisted strong providers |",
                 "| --- | --- | ---: | ---: | ---: |"]
        for k,row in report["plugins"].items():
            counts=row.get("counts")
            values=[row.get("classic_import_count","unknown"),
                    counts.get("strong_name_gap",0) if counts else "unknown",
                    counts.get("strong_provider_unlisted",0) if counts else "unknown"]
            summary.append("| "+" | ".join(map(str,[k,row["status"]]+values))+" |")
        summary.extend(["","Workflow completion indicates the comparison ran. Boot and hardware behavior remain untested."])
        text="\n".join(summary)+"\n"
        (dest/"summary.md").write_text(text,encoding="utf8")
        print(text)
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"],"a",encoding="utf8") as f:
                f.write(text)
if __name__=="__main__": main()
