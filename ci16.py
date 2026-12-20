"""Obtain and inspect the two original filesystem images on an ephemeral macOS runner."""
from pathlib import Path
import json
import os
import subprocess
import tempfile
from inputs14 import ROLES,stage
from r16 import inspect_workspace,summary

def main():
    out=Path("r18-analysis")
    out.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory(dir=os.environ.get("RUNNER_TEMP")) as tmp:
        tmp=Path(tmp)
        fw={}
        for role in ("target","donor"):
            profile=ROLES[role]
            fw[role]=tmp/(role+".ipsw")
            print("Downloading verified-profile input",profile["build"],flush=True)
            subprocess.run(["curl","--fail","--location","--silent","--show-error","--retry","3",
                            "--proto","=https","--proto-redir","=https","--output",str(fw[role]),
                            profile["ipsw_url"]],check=True)
        root=tmp/"workspace"
        stage(fw["target"],fw["donor"],root)
        for path in fw.values():
            path.unlink()
        report=inspect_workspace(root)
    md=summary(report)
    (out/"j71-loader.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    (out/"summary.md").write_text(md,encoding="utf8")
    print(md)
    if all(r["status"] in {"export_failed","ambiguous_export","unknown"} for r in report["clients_16H88"].values()):
        raise RuntimeError("No driver export could be examined. See job log and JSON.")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"],"a",encoding="utf8") as f:
            f.write(md)

if __name__=="__main__": main()
