"""Create an offline, non-installing Windows results directory from R19 evidence."""
import argparse,csv,html,json,shutil,sys
from pathlib import Path
from r19 import FILES,HERE,ROOTS,NAMES,CHOICES,XNU,digest,check_files,losses,require,read,totals,validate,summary,all_cases

def union(v):
    return set().union(*(losses(r) for r in v["clients"].values()))

def metrics(v):
    combined,unknown,extra=totals(v)
    names=union(v)
    return [v["case"],v["launch_version"], ", ".join(v["older"]) or "none",
            *[v["clients"][c]["unique_lost_names"] for c in ROOTS], combined,
            len(names & set(NAMES)),len(names-set(NAMES)),unknown,extra]

HEAD=["Case","launchd version","Additional older libraries","launchd","SpringBoard","Distinct names","Original 12","Other losses","Unknown nodes*","Uncertain imports*"]
def table(header,rows):
    def cells(tag,row):
        return "".join("<"+tag+">"+html.escape(str(x))+"</"+tag+">" for x in row)
    return '<div class="scroll"><table><thead><tr>'+cells("th",header)+'</tr></thead><tbody>'+''.join("<tr>"+cells("td",r)+"</tr>" for r in rows)+'</tbody></table></div>'

def report(doc,source,variants,run):
    retained=doc['results']['legacy_base']
    variants=list(all_cases(variants,retained))
    first=variants[0]
    best=min(variants,key=lambda v:(*totals(v),len(v["older"])))
    absent=sum(totals(v)[0]>0 for v in variants)
    h=html.escape
    lines=['''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AirBridge R19 | iPad Air firmware comparison</title>
<style>
*{box-sizing:border-box}body{font:16px/1.53 "Segoe UI",Arial,sans-serif;color:#17283f;background:#f4f7fa;margin:0}
main,.in{width:92%;max-width:1120px;margin:auto}header{background:#10273d;color:white;padding:36px 0}
header small{color:#65e4cc;letter-spacing:.14em;font-weight:700}h1{font-size:2.1em;margin:.3em 0;line-height:1.2}
h2{font-size:1.36em;margin:1.5em 0 .4em}p{max-width:52em;margin:.5em 0 1em}.scroll{overflow:auto;border:1px solid #cad7e5;border-radius:10px}
table{border-collapse:collapse;text-align:left;width:100%;font-size:14px;background:white}
td,th{padding:9px 12px;border-bottom:1px solid #e5ebf2}th{background:#20415c;color:white}
tbody tr:nth-child(even){background:#ebf2f7}td:first-child{font-weight:600}a{color:#066860}
article,details{background:white;border:1px solid #d5dee8;border-radius:10px;padding:16px 20px;margin:12px 0}
article{border-left:5px solid #ce7013}article p{margin:.3em 0}summary{cursor:pointer;font-weight:600}
code{font-size:.9em;overflow-wrap:anywhere;word-break:break-word}footer{margin:1.5em 0 3em;font-size:.92em}
@media(max-width:580px){h1{font-size:1.7em}td,th{padding:8px}article,details{padding:13px}}
</style></head><body><header><div class="in"><small>AIRBRIDGE &nbsp; / &nbsp; R19 &nbsp; · &nbsp; J71AP</small>
<h1>Can the iPad Air use these iPadOS 13.1 libraries?</h1>
<div>iPad4,1 &nbsp; · &nbsp; A7 &nbsp; · &nbsp; iOS 12.5.8 (16H88) &nbsp; / &nbsp; iPadOS 13.1 (17A844)</div></div></header><main>''']
    lines.append(f'<article><strong>{absent} of {len(variants)} combinations lost at least one required name.</strong><p>Case {best["case"]} had the fewest known losses ({totals(best)[0]} distinct names). Several cases can tie. The comparison used original files read-only. No device, kernel, GPU or boot path was exercised.</p></article>')
    lines.append('<h2>Windows and the restore archive</h2><p>The 13.1 archive has no identity for J71AP. Using iTunes Restore would erase the iPad. Keep the existing installation. No IPSW or tethered boot image is included.</p>')
    lines.append(table(["Build","Supported models in this file","J71 identities"],[[v["build"],", ".join(v["supported"]),v["j71_identities"]] for v in (doc['manifest']['volumes'][k] for k in ["target","donor"])]))
    lines.append('<h2>The initial library substitution</h2><p>Case D00 keeps the 13.1 clients together and substitutes only the iOS 12.5.8 user-space kernel interface library. The kernel itself is outside this test. These are dependencies of each executable, including its required libraries.</p>')
    lines.append(table(["Root","Images","Required records matched","Lost records","Distinct lost names","Native unconfirmed","Weak skipped"],
        [[key,r["nodes"],r["counts"].get("matched",0),r["counts"].get("lost",0),r["unique_lost_names"],r["counts"].get("native_unconfirmed",0),r["counts"].get("optional",0)] for key,r in first["clients"].items()]))
    lines.append('<h2>Keeping the existing startup service</h2><p>Each case below uses iPadOS 13.1 SpringBoard. Compare the 13.1 startup service (D00), the 12.5.8 executable alone (T00), and the 12.5.8 executable plus its full set of required providers (T-full). A library can serve both processes, so keeping older providers may break links in SpringBoard.</p>')
    lines.append(table(["Case","launchd version","launchd losses","SpringBoard losses","Distinct across both"],[[v["case"],v["launch_version"],v["clients"]["launchd"]["unique_lost_names"],v["clients"]["SpringBoard"]["unique_lost_names"],totals(v)[0]] for v in (first,variants[32],variants[-1])]))
    older=variants[32]
    lost_direct={n for _,n in first["clients"]["launchd"]["lost"].get(ROOTS["launchd"],[])}
    added_direct={n for _,n in older["clients"]["launchd"]["lost"].get(ROOTS["launchd"],[])}
    lines.append('<article><strong>What changed with the original launchd</strong><p>Case T00 drops the '+str(len(lost_direct))+' direct losses from the 13.1 executable. The older executable instead requires '+str(len(added_direct))+' missing XPC names, <code>'+h(", ".join(sorted(added_direct)))+'</code>. The original SpringBoard gaps remain. Keeping all '+str(len(retained["paths"]))+' images from the original launchd dependency tree fixes the measured launchd name losses but leaves '+str(variants[-1]["clients"]["SpringBoard"]["unique_lost_names"])+' in the new SpringBoard tree.</p></article>')
    lines.append('<h2>Source check for the initial losses</h2><p>Each column shows whether the model lost the name under that executable. XNU columns count source files mentioning the exact identifier in two public Darwin releases. These snapshots differ from the device build. A text match cannot prove an implementation works or even ships on iPad.</p>')
    rows=[]
    for n in sorted(union(first)):
        rows.append([n[1:],", ".join(x.rsplit("/",1)[-1] for x in NAMES.get(n,["launchd"]))]+[("Lost" if n in losses(first["clients"][root]) else "No loss recorded") for root in ROOTS]+[len(source[v]["paths"][n]) for v in XNU])
    lines.append(table(["Name","Clients",*ROOTS,*XNU],rows))
    lines.append('<details><summary>Public source references</summary>')
    for ver,sha in XNU.items():
        lines.append('<h3>XNU '+ver+'</h3>')
        for n,refs in source[ver]["paths"].items():
            if not refs:continue
            links=[f'<a href="https://github.com/apple-oss-distributions/xnu/blob/{sha}/{h(path)}#L{num[0]}">{h(path)}</a>' for path,num in sorted(refs.items())]
            lines.append('<p><code>'+h(n[1:])+'</code><br>'+', '.join(links)+'</p>')
    lines.append('</details>')
    lines.append('<h2>All 65 comparisons</h2><p>All rows keep the older kernel interface library. Rows D00 to D31 retain 13.1 launchd and rows T00 to T31 use 12.5.8 launchd. Each pair tests the same subset of the five R18 libraries from 12.5.8. T-full retains the entire original launchd dependency set. A matched name says nothing about structure layout, shared state or runtime behavior. A gap counts only if the name resolved in the client’s original libraries.</p>')
    lines.append('<details><summary>Library key</summary>'+table(["Short name","Library path"],CHOICES.items())+'</details>')
    lines.append(table(HEAD,[metrics(v) for v in variants]))
    lines.append('<p>* Unknown nodes and uncertain import records are summed across two overlapping trees. The distinct names column counts each missing name once across both trees. The other losses column shows any missing names outside the R18 list.</p>')
    lines.append('<h2>Input controls and coverage</h2>')
    controls=doc['results']['controls']
    lines.append(table(["Build","Root","Nodes","Records","Lost records","Unconfirmed in native set","Empty tables"],[[ver,key,row["nodes"],row["records"],row["counts"].get("lost",0),row["counts"].get("native_unconfirmed",0),len(row["empty_tables"])] for ver in controls for key,row in controls[ver].items()]))
    lines.append('<p>Native controls establish a baseline for each client. The reader follows whole-library and named re-exports. It skips optional imports, reports unlisted providers separately, and cannot establish behavior from empty tables, optimized bindings or code loaded at runtime. The loader itself has no useful classic import comparison here. The JSON retains the full counts and paths.</p>')
    lines.append('<details><summary>Missing names in each case</summary>')
    for v in variants:
        lines.append('<p><b>Case '+str(v["case"])+'</b><br><code>'+h(", ".join(sorted(union(v))) or "No loss recorded")+'</code></p>')
    lines.append('</details>')
    lines.append(f'<footer><a href="https://github.com/larpmaster95/AirBridge/actions/runs/{run}">macOS evidence run</a> &nbsp; · &nbsp; <a href="https://support.apple.com/en-us/118107">Apple restore documentation</a> &nbsp; · &nbsp; <a href="https://support.apple.com/guide/security/secf683e0b36/web">Apple software authorization</a></footer></main></body></html>')
    return "\n".join(lines)

def package(inputs,dest,run):
    require(run.isdecimal(),"Expected a numeric run identifier")
    doc=read(inputs/"comparison.json")
    source=read(inputs/"xnu.json")
    vs=validate(doc,source)
    retained=doc["results"]["legacy_base"]
    summary(vs,retained)
    dest.mkdir(exist_ok=False)
    for n in FILES:
        if n in ["comparison.json","xnu.json"]:shutil.copyfile(inputs/n,dest/n)
        elif n in ["R19-results.html","matrix.csv"]:continue
        elif n=="README.txt":shutil.copyfile(HERE/"README-R19.txt",dest/n)
        else:shutil.copyfile(HERE/n,dest/n)
    with (dest/"matrix.csv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f)
        w.writerow(HEAD)
        w.writerows(metrics(v) for v in all_cases(vs,retained))
    (dest/"R19-results.html").write_text(report(doc,source,vs,run),encoding="utf8")
    (dest/"SHA256SUMS.txt").write_text("".join(digest(dest/n)+"  "+n+"\n" for n in sorted(FILES)),encoding="ascii")
    check_files(dest)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("run")
    args=parser.parse_args()
    package(args.input,args.dest,args.run)
