#!/usr/bin/env python3
"""Inventory the donor SpringBoard dependency closure in a legacy cache."""
import argparse
import collections
import json
import mmap
import struct
import sys
from cacheabi import Cache,require
from importaudit import commands,deps,string

ROOT='/System/Library/PrivateFrameworks/SpringBoard.framework/SpringBoard'
class FrameworkCache(Cache):
    def libraries(self,path):
        if path not in self.images:return None
        va=self.images[path]; off=self.offset(va,32)
        sz,=struct.unpack_from('<I',self.d,off+20)
        self.offset(va,sz+32)
        _,cmds=commands(self.d,off,off+32+sz)
        return deps(self.d,cmds)

    def imports(self,path):
        """Best-effort classic undefined symbol table in a cache image."""
        va=self.images[path]; off=self.offset(va,32)
        sz,=struct.unpack_from('<I',self.d,off+20)
        self.offset(va,32+sz)
        flags,cmds=commands(self.d,off,off+sz+32)
        dl=deps(self.d,cmds); sym=None; undef=None; link=None
        for cmd,p,n in cmds:
            if cmd==2 and n>=24:sym=struct.unpack_from('<4I',self.d,p+8)
            elif cmd==0xb and n>=80:undef=struct.unpack_from('<2I',self.d,p+24)
            elif cmd==0x19 and n>=72 and self.d[p+8:p+24].rstrip(b'\0')==b'__LINKEDIT':
                link=struct.unpack_from('<4Q',self.d,p+24)
        if sym is None or link is None:return {'status':'no_symbol_table','imports':[]}
        if undef is None:return {'status':'no_undefined_range','imports':[]}
        vm,vms,fo,fs=link
        so,count,st,ss=sym; low,n=undef
        require(low+n<=count and n<=1000000,'Malformed undefined range')
        if not n:return {'status':'empty_undefined_range','imports':[]}
        def file_at(offset,size):
            require(fo<=offset and offset-fo+size<=min(vms,fs),'Outside __LINKEDIT')
            return self.offset(vm+offset-fo,size)
        base=file_at(so+16*low,16*n); strings=file_at(st,ss)
        result=[]
        for i in range(n):
            strx,typ,_,desc,value=struct.unpack_from('<IBBHQ',self.d,base+16*i)
            if typ&0xe0 or typ&0x0e or not typ&1 or not strx or value:continue
            require(strx<ss,'Bad strx')
            ordinal=(desc>>8)&255
            provider=dl[ordinal-1]['path'] if flags&0x80 and 0<ordinal<=len(dl) and ordinal<254 else None
            result.append({'name':string(self.d,strings+strx,strings+ss),'provider':provider,'weak':bool(desc&0x40)})
        return {'status':'ok','imports':result}

def inventory(cache,target_paths):
    data={}
    pending=collections.deque([(ROOT,0)])
    while pending and len(data)<3000:
        path,depth=pending.popleft()
        if path in data:continue
        target=path in target_paths
        try: dependencies=cache.libraries(path)
        except (ValueError,struct.error):
            data[path]={'depth':depth,'target_cache_listed':target,'status':'parse_error','dependencies':[]};continue
        if dependencies is None:
            data[path]={'depth':depth,'target_cache_listed':target,'status':'not_listed_in_donor_cache','dependencies':[]};continue
        data[path]={'depth':depth,'target_cache_listed':target,'status':'ok','dependencies':dependencies}
        for d in dependencies:
            # Weak dependencies are retained as edges, not traversed as required roots.
            if not d['weak']:pending.append((d['path'],depth+1))
    try: root_imports=cache.imports(ROOT) if ROOT in cache.images else {'status':'root_not_listed','imports':[]}
    except (ValueError,struct.error) as e:root_imports={'status':'parse_error','reason':str(e),'imports':[]}
    missing=[k for k,v in data.items() if not v['target_cache_listed']]
    return {'root':ROOT,'root_classic_imports':root_imports,'nodes':data,'node_count':len(data),
            'not_listed_in_target_cache':sorted(missing),'truncated':bool(pending),
            'warning':'Cache inventory and classic undefined symbol metadata only. Re-export/weak linkage, separate files, optimized cache binding, and actual ABI compatibility remain unresolved.'}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cache');p.add_argument('target_paths')
    a=p.parse_args()
    with open(a.target_paths,encoding='utf-8') as f:target=set(json.load(f)['image_paths'])
    with open(a.cache,'rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as d:
        print(json.dumps(inventory(FrameworkCache(d),target),indent=2,sort_keys=True))
if __name__=='__main__':main()
