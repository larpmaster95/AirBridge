"""Offline comparison of public application framework dependencies.
Reads existing AirBridge JSON inventories, not firmware executables.
"""
import argparse
import hashlib
import json
from collections import deque
from pathlib import Path
from zipfile import ZipFile

ROOTS = ("CoreFoundation", "Foundation", "CoreGraphics", "CoreText",
         "CFNetwork", "CoreImage", "UIKit", "WebKit", "AVFoundation",
         "Metal", "CoreHaptics", "LinkPresentation", "PencilKit")
LIMIT = 32 * 1024 * 1024

def framework(name):
    return f"/System/Library/Frameworks/{name}.framework/{name}"

def load(path, member):
    path = Path(path)
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as z:
            members = [i for i in z.infolist() if i.filename == member]
            if len(members) != 1 or members[0].file_size > LIMIT:
                raise ValueError(f"Expected one bounded {member}")
            raw = z.read(members[0])
    else:
        with path.open("rb") as f:
            raw = f.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("Metadata too large")
    return json.loads(raw), hashlib.sha256(raw).hexdigest()

def validate(graph, cache):
    nodes = graph["nodes"]
    if not isinstance(nodes, dict) or graph["node_count"] != len(nodes):
        raise ValueError("Invalid graph node count")
    paths = cache["image_paths"]
    if not isinstance(paths, list) or any(not isinstance(p,str) for p in paths):
        raise ValueError("Invalid target paths")
    target = set(paths)
    if len(target) != len(paths) or cache["image_count"] != len(target):
        raise ValueError("Inconsistent target inventory")
    for path, node in nodes.items():
        if not isinstance(path,str) or type(node["target_cache_listed"]) is not bool:
            raise ValueError("Invalid graph entry")
        if node["target_cache_listed"] != (path in target):
            raise ValueError("Graph and target inventory disagree")
        if not isinstance(node["dependencies"],list):
            raise ValueError("Invalid dependencies")
        for edge in node["dependencies"]:
            if not isinstance(edge["path"],str) or type(edge["weak"]) is not bool or type(edge["reexport"]) is not bool:
                raise ValueError("Invalid dependency edge")
    expected = sorted(set(nodes) - target)
    if sorted(graph["not_listed_in_target_cache"]) != expected:
        raise ValueError("Inconsistent graph gap inventory")
    return nodes, target

def traverse(nodes, root, strong_only):
    """Follow edges through known nodes. Unknown nodes are retained as leaves."""
    seen = {root}
    pending = deque([root])
    while pending:
        path = pending.popleft()
        node = nodes.get(path)
        if not node or node["status"] != "ok":
            continue
        for edge in node["dependencies"]:
            if strong_only and edge["weak"]:
                continue
            child = edge["path"]
            if child not in seen:
                seen.add(child)
                pending.append(child)
    return seen

def summarize(nodes, target, root):
    strong = traverse(nodes, root, True)
    all_paths = traverse(nodes, root, False)
    weak_only = all_paths - strong
    missing = strong - target
    uncertain = {p for p in strong if p not in nodes or nodes[p]["status"] != "ok"}
    node = nodes.get(root)
    direct = {e["path"] for e in node["dependencies"] if not e["weak"]} if node and node["status"] == "ok" else set()
    public = sorted(p for p in missing if p.startswith("/System/Library/Frameworks/"))
    return {
        "target_cache_listed": root in target,
        "donor_graph_node_available": bool(node and node["status"] == "ok"),
        "direct_strong_dependency_count": len(direct),
        "direct_strong_not_listed": len(direct - target),
        "strong_reachable_including_root": len(strong),
        "strong_not_listed": len(missing),
        "strong_graph_unknown": len(uncertain),
        "weak_only_reachable": len(weak_only),
        "weak_only_not_listed": len(weak_only - target),
        "strong_public_frameworks_not_listed": public,
        "strong_other_paths_not_listed_count": len(missing) - len(public)
    }

def analyze(graph, cache):
    nodes, target = validate(graph, cache)
    return {
        "scope": "Public application frameworks; exact-path cache inventory, not ABI verification",
        "source_graph_truncated": graph["truncated"],
        "graph_nodes": len(nodes),
        "target_paths": len(target),
        "frameworks": {name: summarize(nodes,target,framework(name)) for name in ROOTS},
        "bootability": "not_assessed",
        "limitations": [
            "Absent in target cache does not prove absent from disk or missing at runtime.",
            "A cache match does not prove symbol, signature, behavior or hardware compatibility.",
            "Only dependencies in the supplied graph are known; unexpanded nodes remain unknown.",
            "Weak-only means all known paths include at least one weak edge, not that omission is safe.",
            "Counts overlap across framework roots; do not add them together."
        ]
    }

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--graph",required=True)
    p.add_argument("--target",required=True)
    args=p.parse_args()
    graph,g_hash=load(args.graph,"springboard-framework-graph.json")
    target,t_hash=load(args.target,"target-cache.json")
    r=analyze(graph,target)
    r["input_sha256"]={"graph_json":g_hash,"target_json":t_hash}
    print(json.dumps(r,indent=2,sort_keys=True))
if __name__ == "__main__":
    main()
