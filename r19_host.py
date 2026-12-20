"""Collect compatibility evidence from unchanged Apple archives in ephemeral storage."""
from contextlib import ExitStack
from pathlib import Path
import json, mmap, os, re, subprocess, tempfile
from airbridge import read_manifest
from inputs14 import stage,verify_workspace,SLOTS
from r15 import mounted
from bundle15 import verify_volume
from r19_model import Volume,experiments
from r19_config import XNU,NAMES,PROFILES

def sources(root,names):
    """Record paths and line numbers, without copying Apple source into the output."""
    folder=root/"xnu"
    subprocess.run(["git","init","--quiet",str(folder)],check=True)
    def git(*args):
        return subprocess.check_output(["git","-C",str(folder),*args],text=True,errors="replace",timeout=240)
    wanted={name[1:]:name for name in names}
    controls=("mach_absolute_time","task_info")
    tokens="("+"|".join(re.escape(n) for n in [*wanted,*controls])+")"
    pattern=r"\b"+tokens+r"\b"
    results={}
    for version,sha in XNU.items():
        print("R19: Inspecting public XNU",version,flush=True)
        git("fetch","--quiet","--depth=1","https://github.com/apple-oss-distributions/xnu.git",sha)
        if git("rev-parse","FETCH_HEAD").strip()!=sha:raise ValueError("Unexpected Git revision")
        hits={n:{} for n in names}
        # Positive controls distinguish an empty historical result from an invalid search.
        present={s:0 for s in controls}
        for l in git("grep","-n","-I","-w","-E",tokens,sha,"--","bsd","osfmk","libsyscall").splitlines():
            key,path,number,line=l.split(":",3)
            if key!=sha:raise ValueError("Unexpected source revision")
            for symbol in set(re.findall(pattern,line)):
                if symbol in present:
                    present[symbol]+=1
                else:
                    hits[wanted[symbol]].setdefault(path,[]).append(int(number))
        if min(present.values())<1:raise ValueError("Failed XNU identifier search control")
        results[version]={"commit":sha,"paths":hits,"controls":present}
    return results

def collect(root):
    fw={}
    for role,profile in PROFILES.items():
        fw[role]=root/(role+".ipsw")
        print("R19: Reading",profile["build"],flush=True)
        subprocess.run(["curl","-fsSL","--retry","3","--proto","=https","--proto-redir","=https",
                        "--max-time","900","-o",str(fw[role]),profile['ipsw_url']],check=True)
    work=root/"volumes"
    manifest=stage(fw['target'],fw['donor'],work)
    verify_workspace(work)
    for k,path in fw.items():
        m=read_manifest(path)
        manifest["volumes"][k].update(
            supported=sorted(m["supported_products"]),
            boards=sorted(set(row["board"] for row in m["identities"])),
            j71_identities=sum(1 for row in m["identities"] if row["board"]=="j71ap" and
                            row["chip_id"]=="0x8960" and row["board_id"]=="0x10"))
        path.unlink()
    with ExitStack() as s:
        def volume(role):
            tree=s.enter_context(mounted(work/SLOTS[role]))
            fp=s.enter_context(verify_volume(tree,role).open("rb"))
            return Volume(tree,s.enter_context(mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ)),role)
        result=experiments(volume("target"),volume("donor"))
    return dict(revision=19,mode="static",manifest=manifest,results=result)

def main():
    target=Path("r19-out")
    target.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=os.environ.get("RUNNER_TEMP")) as td:
        root=Path(td)
        report=collect(root)
        (target/"comparison.json").write_text(json.dumps(report,sort_keys=True,indent=1)+"\n",encoding="utf8")
        case=report["results"]["variants"][0]["clients"]
        direct={n for _,n in case["launchd"]["lost"].get("/sbin/launchd",[])}
        if not direct:raise ValueError("No direct launchd records found")
        data=sources(root,sorted(set(NAMES)|direct))
        (target/"xnu.json").write_text(json.dumps(data,sort_keys=True,indent=1)+"\n",encoding="utf8")
        print("R19: Source matches",[(k,sum(bool(x) for x in v['paths'].values())) for k,v in data.items()])

if __name__=="__main__":main()
