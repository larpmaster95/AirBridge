"""Read only the R8 observed stack experiment and retain limitations."""
import json
from pathlib import Path
from stack_report import SIZES,TARGETS,HELPER
ROOT=Path(__file__).resolve().parent
def analyze(data):
    rows=data["rows"]
    pairs={(r["target"],r["frame_bytes"]) for r in rows}
    if len(rows)!=12 or pairs!={(t,n) for t in TARGETS for n in SIZES}: raise ValueError("Incomplete matrix")
    for row in rows:
        imports=row["imports"]
        if "_ab_frame_observe" not in imports or (HELPER in imports)!=row["stack_helper_referenced"]:
            raise ValueError("Inconsistent compiler evidence")
    return {t:[r["frame_bytes"] for r in rows if r["target"]==t and r["stack_helper_referenced"]] for t in TARGETS}
def summary():
    obs=json.loads((ROOT/"r8-observation.json").read_text())
    matrix=json.loads((ROOT/"observed-stack-report.json").read_text())
    return {"device":obs["device"],"r8_observation":obs,
            "stack_helper_referenced_at_tested_sizes":analyze(matrix),
            "compiler":matrix["compiler"],"boot_gate":"BLOCKED",
            "limit":"Bounded original C stack tests are not a replacement for the donor helper or proof of a bootable system."}
if __name__=="__main__": print(json.dumps(summary(),indent=2))
