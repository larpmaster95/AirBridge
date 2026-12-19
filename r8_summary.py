"""Combine previous physical-test observations with donor declaration mapping."""
import collections
import json
from provider_audit import validate,ROOT
from preflight import category,build_report
def make_summary():
    data=json.loads((ROOT/"provider_map.json").read_text())
    obs=json.loads((ROOT/"r7-observation.json").read_text())
    rows,_=validate(data)
    if obs["device"]!="iPad4,1" or obs["darwin"]!="18.7.0": raise ValueError("Unexpected observation target")
    if any(obs[k]["tests"]!=35 or obs[k]["failures"]!=0 for k in ("ios12","ios13")): raise ValueError("Unexpected R7 result")
    for row in rows:
        r=category(row["name"])
        row["local_status"]="previous_local_tests_passed" if r in {"objc_message","xpc_type_identity"} else "unresolved"
        row["direct_provider_status"]="pending_R8_device_audit"
    return {"previous_R6_native_assertions":60,"previous_R7_native_assertions":70,
            "previous_observation":obs,"candidate_status":dict(collections.Counter(r["local_status"] for r in rows)),
            "candidates":rows,"dependency_graph":build_report()["framework_graph"],
            "boot_gate":"BLOCKED","limit":"No private kernel/IPC compatibility or donor boot has been established."}
if __name__=="__main__":
    print(json.dumps(make_summary(),indent=2))
