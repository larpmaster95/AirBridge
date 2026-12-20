"""Compare the two actual device executables to the iPad4,1 iOS 12.5.8 cache."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import mmap
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

from verify import check
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from inputs14 import ROLES, inspect_ipsw, unique
from bundle15 import verify_volume
from graphics14 import FOUND, fingerprint
from importaudit import Graph, parse_imports
from r15 import mounted


def report(graph,table):
    if table['status']!='ok' or not table['imports']:
        raise ValueError("No imports to compare")
    dependencies=table['dependencies']
    optional={i['path'] for i in dependencies if i['weak']} - {
        i['path'] for i in dependencies if not i['weak']}
    missing=[i['path'] for i in dependencies if not i['weak'] and i['path'] not in graph.images]
    rows=[]
    for record in table['imports']:
        provider=record['provider']
        state,leaf=graph.resolve(provider,record['name'])
        rows.append(dict(record,state=state,exporter=leaf,
                         required=not record['weak'] and provider not in optional))
    gaps=[r['name'] for r in rows if r['required'] and r['state'] not in FOUND]
    required=sum(r['required'] for r in rows)
    if required==0:
        raise ValueError("No required imports")
    return dict(required=required,matched=required-len(gaps),states=dict(Counter(r['state'] for r in rows)),
                missing_required_libraries=missing,unconfirmed_required_symbols=gaps,imports=rows)


def compare(cache,executables):
    with cache.open("rb") as fp, mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ) as data:
        g=Graph(data)
        if g.magic.split()!=["dyld_v1","arm64"] or fingerprint(g.images)!=ROLES["target"]["paths_sha256"]:
            raise ValueError("Wrong reference cache")
        results={}
        for name,binary in executables.items():
            check(binary,2,False)
            row=report(g,parse_imports(binary))
            row["sha256"]=hashlib.sha256(binary).hexdigest()
            results[name]=row
        Graph.resolve.cache_clear()
        return results


def main():
    dest=Path("out")
    with zipfile.ZipFile(dest/"AirBridge-R18-unsigned.ipa") as ipa:
        app=ipa.read(unique(ipa,"Payload/AirBridge.app/AirBridge"))
    bits={"app":app,"console":(dest/"airbridge-r18").read_bytes()}
    with tempfile.TemporaryDirectory(dir=os.environ.get("RUNNER_TEMP")) as tmp:
        fw=Path(tmp)/"target.ipsw"
        dmg=Path(tmp)/"target.dmg"
        subprocess.run(["curl","--fail","--location","--silent","--show-error","--retry","3",
                        "--proto","=https","--proto-redir","=https","-o",str(fw),ROLES["target"]["ipsw_url"]],check=True)
        manifest=inspect_ipsw(fw,"target")
        with zipfile.ZipFile(fw) as z,z.open(unique(z,manifest["dmg"])) as f,dmg.open("xb") as w:
            shutil.copyfileobj(f,w,length=4*1024*1024)
        fw.unlink()
        with mounted(dmg) as volume:
            results=compare(verify_volume(volume,"target"),bits)
    summary=dict(target=manifest,executables=results,scope="Required classic imports and whole-library re-exports. No runtime, method availability or boot assertion.")
    (dest/"ios12-imports.json").write_text(json.dumps(summary,indent=2)+"\n")
    for name,r in results.items():
        print(name,r['matched'],'of',r['required'],'required names matched',r['states'],
              r['unconfirmed_required_symbols'],r['missing_required_libraries'])
    if any(r['unconfirmed_required_symbols'] or r['missing_required_libraries'] for r in results.values()):
        raise SystemExit("Inconclusive linkage against 16H88")

if __name__=="__main__":main()
