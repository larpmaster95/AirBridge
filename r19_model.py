"""Compare required import names across alternative library sets. Never load an image."""
import struct
from collections import Counter, deque, defaultdict
from functools import lru_cache
from pathlib import Path
from bundle15 import safe
from frameworkgraph import FrameworkCache
from graphics14 import fingerprint
from importaudit import parse_imports
from r19_config import KERNEL, CHOICES, NAMES, PROFILES, ROOTS, LAUNCH, DYLD, selected


class Volume:
    def __init__(self, root, data, role):
        self.cache = FrameworkCache(data)
        if (self.cache.magic.split() != ["dyld_v1","arm64"] or
                fingerprint(self.cache.images) != PROFILES[role]["paths_sha256"]):
            raise ValueError("Cache identity differs from the expected profile")
        self.special = {}
        self.tables = {}
        self.nodes = {}
        self.issues = {}
        for key in [*ROOTS.values(), DYLD]:
            path = safe(root, key.lstrip("/"))
            if not path.is_file() or not 0 < path.stat().st_size < 100*1024*1024:
                raise ValueError("Unexpected executable at "+key)
            rec = parse_imports(path.read_bytes())
            if rec["status"] != "ok":
                raise ValueError("No classic symbols for "+key)
            self.special[key] = rec

    def node(self, path):
        if path in self.nodes:
            return self.nodes[path]
        if path in self.special:
            result = ("executable", self.special[path]["dependencies"], set(), {})
        elif path not in self.cache.images:
            result = ("unlisted", [], set(), {})
        else:
            try:
                deps = self.cache.libraries(path)
                forwarded = {}
                image = self.cache.image(path,forwarded)
                aliases = {}
                for name,(ordinal,new) in forwarded.items():
                    if ordinal > len(deps):
                        raise ValueError("Re-export ordinal outside library list")
                    aliases[name] = (deps[ordinal-1]['path'],new)
                result = (image['status'],deps,set(image.get("exports",[])),aliases)
            except (ValueError,struct.error) as exc:
                self.issues[path]=str(exc)
                result = ("unreadable",[],set(),{})
        self.nodes[path]=result
        return result

    def table(self,path):
        if path in self.tables:
            return self.tables[path]
        try:
            rec = self.special.get(path) or self.cache.imports(path)
        except (ValueError,struct.error,KeyError) as exc:
            self.issues[path]=str(exc)
            rec = {"status":"unreadable","imports":[]}
        deps = self.node(path)[1]
        weak = {x['path'] for x in deps if x['weak']} - {x['path'] for x in deps if not x['weak']}
        rows = [(i['provider'], i['name'], bool(i['weak'] or i['provider'] in weak)) for i in rec["imports"]]
        item = (rec["status"],rows)
        self.tables[path]=item
        return item


class World:
    def __init__(self, default, old=None, replaced=()):
        self.default = default
        self.old = old
        self.replaced = frozenset(replaced)
        self.lookup = lru_cache(maxsize=140000)(self._lookup)

    def origin(self,path):
        return self.old if path in self.replaced else self.default

    def _lookup(self,provider,symbol):
        if not provider:
            return "unknown",None
        queue=deque([(provider,symbol)])
        seen=set()
        incomplete=False
        while queue:
            lib,name=queue.popleft()
            if (lib,name) in seen:continue
            if len(seen)>3000:return "unknown",None
            seen.add((lib,name))
            state,deps,declared,forward=self.origin(lib).node(lib)
            if name in forward:
                queue.appendleft(forward[name])
                continue
            if name in declared:
                return "found",lib
            if state != 'ok':
                incomplete=True
            queue.extend((d["path"],name) for d in deps if d['reexport'])
        return ("unknown" if incomplete else "absent"),None

    def closure(self,root):
        todo=deque([root])
        reached=set()
        unseen={}
        while todo:
            path=todo.popleft()
            if path in reached:continue
            if len(reached)>=3000:raise ValueError("Excessive dependency graph")
            reached.add(path)
            state,deps,_,_=self.origin(path).node(path)
            if state in ("unreadable","unlisted"):
                unseen[path]=state
            todo.extend(d["path"] for d in deps if not d["weak"])
        return reached,unseen

    def report(self, root, native):
        reached,unknown = self.closure(root)
        counts=Counter()
        gaps=defaultdict(set)
        extra=defaultdict(set)
        tracked=defaultdict(set)
        unassessed={}
        empty=[]
        for client in sorted(reached):
            if client in unknown:continue
            origin=self.origin(client)
            state,rows=origin.table(client)
            if state=="empty_undefined_range" or (state=="ok" and not rows):
                empty.append(client)
            elif state!="ok":
                unassessed[client]=state
                continue
            # Compare every client with the same client's own unmodified build.
            for provider,name,weak in rows:
                if weak:
                    counts["optional"]+=1
                    continue
                baseline,_=native[origin].lookup(provider,name)
                result,leaf=self.lookup(provider,name)
                if name in NAMES:
                    tracked[name].add((client,provider or "",result,leaf or ""))
                if baseline!="found":
                    counts["native_unconfirmed"]+=1
                elif result=="found":
                    counts["matched"]+=1
                elif result=="absent":
                    counts["lost"]+=1
                    gaps[client].add((provider,name))
                else:
                    counts["inconclusive"]+=1
                    extra[client].add((provider,name))
        def items(d):
            return {k:sorted(v) for k,v in sorted(d.items())}
        return dict(nodes=len(reached), records=sum(counts.values()),counts=dict(counts),
                    unique_lost_names=len({name for values in gaps.values() for _,name in values}),
                    lost=items(gaps),unconfirmed=items(extra),tracked=items(tracked),
                    missing_images=unknown,unreadable_tables=unassessed,empty_tables=empty)

def experiments(old,new):
    native={old:World(old),new:World(new)}
    def run(world):
        return {k:world.report(root,native) for k,root in ROOTS.items()}
    result={"controls":{"16H88":run(native[old]),"17A844":run(native[new])},"variants":[]}
    for mask in range(1<<len(CHOICES)):
        options=selected(mask)
        world=World(new,old,[KERNEL]+[CHOICES[k] for k in options])
        rows=run(world)
        # One store, same libraries. Change only the launchd root to its original version.
        alt=World(new,old,[KERNEL,LAUNCH]+[CHOICES[k] for k in options])
        native_launch=alt.report(LAUNCH,native)
        alt.lookup.cache_clear()
        result["variants"].append(dict(mask=mask,older=options,clients=rows,launch12=native_launch))
        print("R19: mask",mask,[(k,v["unique_lost_names"]) for k,v in rows.items()],flush=True)
        world.lookup.cache_clear()
    # A separate control keeps launchd and ALL its required 12.5.8 dependencies.
    retained,unseen=native[old].closure(LAUNCH)
    if unseen or KERNEL not in retained:raise ValueError("Incomplete old launchd closure")
    legacy=World(new,old,retained)
    result["legacy_base"]={"paths":sorted(retained),"clients":run(legacy)}
    legacy.lookup.cache_clear()
    for v in native.values():v.lookup.cache_clear()
    result['read_errors']={"target":old.issues,"donor":new.issues}
    result['dynamic_loader']={k:{"imports":len(v.special[DYLD]["imports"]),
        "dependencies":len(v.special[DYLD]["dependencies"])} for k,v in (("16H88",old),("17A844",new))}
    return result
