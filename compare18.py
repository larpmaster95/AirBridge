"""Compare iPadOS 13.1 application dependencies against two unchanged caches."""
from collections import Counter, deque
from contextlib import ExitStack
import mmap
import struct
from bundle15 import verify_volume
from frameworkgraph import FrameworkCache, ROOT
from graphics14 import fingerprint,FOUND
from inputs14 import ROLES
from importaudit import Graph

KERNEL="/usr/lib/system/libsystem_kernel.dylib"
SYSTEM="/usr/lib/libSystem.B.dylib"
ROOTS=(ROOT, "/System/Library/PrivateFrameworks/UIKitCore.framework/UIKitCore",
       "/System/Library/Frameworks/Metal.framework/Metal",
       "/System/Library/Frameworks/Foundation.framework/Foundation")

def classify(donor, old, weak):
    if donor not in FOUND: return "unverified_donor"
    if old in FOUND: return "shared_name"
    if weak: return "weak_difference"
    if old=="not_declared":return "missing_name"
    if old=="provider_not_listed":return "missing_provider"
    return "unknown"

def walk(reader,path):
    todo=deque([path])
    done={}
    while todo:
        key=todo.popleft()
        if key in done: continue
        if len(done)>=3000: raise ValueError('Unexpectedly large closure')
        try:
            deps=reader.libraries(key)
        except (ValueError,struct.error):
            deps=None
        done[key]=deps
        if deps is not None:
            todo.extend(x["path"] for x in deps if not x["weak"])
    return done

def survey(reader,new,old,roots=ROOTS):
    report={}
    for root in roots:
        nodes=walk(reader,root)
        if not nodes.get(root): raise ValueError("Missing donor framework "+root)
        totals=Counter()
        by_provider=Counter()
        clients={}
        unavailable=[]
        pairs=set()
        boundary=Counter()
        gap_clients={}
        candidates=set()
        native_names=new.node(KERNEL)[1]
        old_names=old.node(KERNEL)[1]
        for client,libs in nodes.items():
            if libs is None:
                unavailable.append(client)
                continue
            try:
                info=reader.imports(client)
            except (ValueError,struct.error):
                info={"status":"unreadable"}
            if info["status"]!="ok" or not info.get("imports"):
                unavailable.append(client)
                continue
            weak={x["path"] for x in libs if x["weak"]}-{x["path"] for x in libs if not x["weak"]}
            counts=Counter()
            for i in info["imports"]:
                lib,name=i["provider"],i["name"]
                new_status,leaf=new.resolve(lib,name)
                is_weak=i["weak"] or lib in weak
                key=classify(new_status,old.resolve(lib,name)[0],is_weak)
                # A declaration on the umbrella library may hide its re-export provider.
                # Include name-only overlaps separately, never as direct edges.
                if lib==SYSTEM and name in native_names and name not in old_names and not is_weak:
                    candidates.add(name)
                if client!=KERNEL and (lib==KERNEL or leaf==KERNEL):
                    status=classify(new_status,old.resolve(KERNEL,name)[0],is_weak)
                    boundary[status]+=1
                    if status=="missing_name":
                        gap_clients.setdefault(name,set()).add(client)
                counts[key]+=1
                if key in ("missing_name","missing_provider"):
                    pairs.add((lib,name))
                    by_provider[lib]+=1
            totals.update(counts)
            if client==root or counts["missing_name"] or counts["missing_provider"]:
                clients[client]=dict(counts)
        report[root]=dict(strong_nodes=len(nodes),unassessed_nodes=sorted(unavailable),
            compared_records=sum(totals.values()),counts=dict(totals),distinct_strong_gaps=len(pairs),
            provider_records=dict(by_provider.most_common(25)),clients=clients,
            kernel_library_only=dict(counts=dict(boundary),
              strong_missing_clients={k:sorted(v) for k,v in sorted(gap_clients.items())},
              umbrella_name_overlap=sorted(candidates)),
            direct_root_counts=clients.get(root))
    return report

def analyze(target,donor):
    with ExitStack() as guard:
        def read(root,role):
            f=guard.enter_context(verify_volume(root,role).open("rb"))
            d=guard.enter_context(mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ))
            g=Graph(d)
            if fingerprint(g.images)!=ROLES[role]["paths_sha256"]:raise ValueError("Unrecognized cache")
            return g
        old=read(target,"target")
        new=read(donor,"donor")
        try:return survey(FrameworkCache(new.d),new,old)
        finally: Graph.resolve.cache_clear()
