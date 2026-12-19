"""Generate direct-provider lookup diagnostics from prior metadata."""
import collections
import json
import pathlib
import re
ROOT=pathlib.Path(__file__).resolve().parent
PROVIDERS={
 "/usr/lib/libobjc.A.dylib":5,
 "/usr/lib/system/libcompiler_rt.dylib":1,
 "/usr/lib/system/libsystem_darwin.dylib":2,
 "/usr/lib/system/libsystem_kernel.dylib":9,
 "/usr/lib/system/libxpc.dylib":11,
}
def validate(data):
    baseline={r["name"]:r for r in json.loads((ROOT/"audit_candidates.json").read_text())["rows"]}
    rows=data["rows"]
    controls=data["controls"]
    names={r["name"] for r in rows}
    if len(rows)!=28 or names!=set(baseline): raise ValueError("Candidate mismatch")
    if set(controls)!=set(PROVIDERS): raise ValueError("Provider controls mismatch")
    if collections.Counter(r["donor_declared_in"] for r in rows)!=PROVIDERS: raise ValueError("Provider inventory mismatch")
    for r in rows:
        b=baseline[r["name"]]
        if r["provider"]!=b["provider"] or r["origins"]!=b["origins"]: raise ValueError("Origin mismatch")
    for n in list(names)+list(controls.values()):
        if not re.fullmatch(r"_[A-Za-z0-9_]+",n): raise ValueError("Invalid symbol")
    if names.intersection(controls.values()): raise ValueError("Candidate used as control")
    return rows,controls

def render(data):
    rows,controls=validate(data)
    lines=["/* Generated from prior metadata. */","static const struct provider_group groups[] = {"]
    for p,c in sorted(controls.items()):
        lines.append(f'    {{"{p}", "{c[1:]}", {{')
        for row in sorted((r for r in rows if r["donor_declared_in"]==p),key=lambda x:x["name"]):
            lines.append(f'        "{row["name"][1:]}",')
        lines.append("        NULL}},")
    return "\n".join(lines+["};",""])

def report(data):
    rows,_=validate(data)
    return {"source":data["source"],"unique_candidates":len(rows),
            "donor_declaration_provider_counts":dict(PROVIDERS),
            "status":"declaration_mapping_only",
            "limitations":"Presence of a declaration or a dynamic lookup is not proof of ABI compatibility or terminal binding."}

if __name__=="__main__":
    data=json.loads((ROOT/"provider_map.json").read_text())
    (ROOT/"provider_groups.h").write_text(render(data))
    print(json.dumps(report(data),indent=2))
