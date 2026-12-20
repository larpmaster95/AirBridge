#!/usr/bin/env python3
"""Inspect selected exported-symbol tries in legacy single-file dyld caches."""
import argparse
import json
import mmap
import struct
import sys

CORE = (
    '/usr/lib/libSystem.B.dylib',
    '/usr/lib/system/libsystem_kernel.dylib',
    '/usr/lib/system/libsystem_pthread.dylib',
    '/usr/lib/system/libsystem_c.dylib',
    '/usr/lib/system/libsystem_platform.dylib',
    '/usr/lib/system/libdispatch.dylib',
    '/usr/lib/system/libdyld.dylib',
    '/usr/lib/libobjc.A.dylib',
    '/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation',
    '/System/Library/Frameworks/Foundation.framework/Foundation',
    '/System/Library/Frameworks/UIKit.framework/UIKit',
    '/System/Library/PrivateFrameworks/UIKitCore.framework/UIKitCore',
    '/System/Library/Frameworks/IOSurface.framework/IOSurface',
    '/System/Library/Frameworks/Metal.framework/Metal',
    '/System/Library/Frameworks/IOKit.framework/Versions/A/IOKit',
    '/System/Library/Frameworks/IOKit.framework/IOKit',
    '/System/Library/Frameworks/QuartzCore.framework/QuartzCore',
)

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def uleb(data, p):
    v = 0
    for n in range(10):
        require(p < len(data), 'Truncated ULEB128')
        b = data[p]; p += 1
        if n == 9:
            require(b <= 1, 'ULEB128 overflow')
        v |= (b & 127) << (7*n)
        if b < 128:
            return v, p
    raise ValueError('ULEB128 overflow')

def exports(data, aliases=None):
    require(0 < len(data) <= 64*1024*1024, 'Invalid trie size')
    result = set()
    # Explicit traversal; verify bounds and detect cycles on each path.
    stack = [(0, b'', frozenset())]
    steps = 0
    while stack:
        p, name, visited = stack.pop()
        steps += 1
        require(steps <= 2000000 and len(name) <= 8192 and len(visited) <= 1024,
                'Export trie traversal limit')
        require(p not in visited and p < len(data), 'Invalid/cyclic trie node')
        visited = visited | {p}
        n, p = uleb(data, p)
        end = p + n
        require(end < len(data), 'Truncated terminal')
        if n:
            symbol = name.decode('utf-8','replace')
            result.add(symbol)
            if aliases is not None:
                flags, at = uleb(data, p)
                require(at <= end, "Invalid export flags")
                if flags & 8:  # EXPORT_SYMBOL_FLAGS_REEXPORT
                    ordinal, at = uleb(data, at)
                    stop = data.find(b'\0', at, end)
                    require(ordinal > 0 and at <= stop < end, "Invalid re-export")
                    aliases[symbol] = (ordinal, data[at:stop].decode("utf-8", "replace") or symbol)
        p = end
        child_count = data[p]; p += 1
        for _ in range(child_count):
            end = data.find(b'\0', p)
            require(end > p and end-p <= 8192, 'Invalid trie edge')
            edge = data[p:end]
            child, p = uleb(data,end+1)
            require(child < len(data), 'Invalid trie child')
            stack.append((child, name+edge, visited))
    return sorted(result)

class Cache:
    def __init__(self, data):
        self.d = data
        require(len(data) >= 32 and data[:16].startswith(b'dyld_v1'), 'Not a legacy dyld cache')
        mo, mc, io, ic = struct.unpack_from('<4I', data,16)
        require(32 <= mo <= len(data) and 0 < mc <= 64 and mo+32*mc <= len(data), 'Bad mapping table')
        require(32 <= io <= len(data) and 0 < ic <= 100000 and io+32*ic <= len(data), 'Bad legacy image table')
        self.magic = data[:16].rstrip(b'\0').decode('ascii','replace')
        self.mappings = []
        for i in range(mc):
            va,n,off,_,_ = struct.unpack_from('<QQQII',data,mo+32*i)
            require(n>0 and off+n<=len(data), 'Bad mapping range')
            self.mappings.append((va,n,off))
        self.images = {}
        for i in range(ic):
            va,_,_,po,_ = struct.unpack_from('<QQQII',data,io+32*i)
            require(po < len(data), 'Bad image path offset')
            e = data.find(b'\0',po,min(po+8192,len(data)))
            require(e>po,'Bad image path')
            self.images[data[po:e].decode('utf-8','replace')] = va

    def offset(self, va, size):
        for base,n,off in self.mappings:
            if base <= va and va-base+size<=n:
                return off+va-base
        raise ValueError('VM range not mapped in this cache')

    def image(self,path,aliases=None):
        if path not in self.images:
            return {'status':'absent'}
        d=self.d
        address=self.images[path]
        off=self.offset(address,32)
        require(d[off:off+4]==b'\xcf\xfa\xed\xfe','Unsupported Mach-O format')
        _,cpu,sub,_,nc,cs,_,_=struct.unpack_from('<8I',d,off)
        require(cpu==0x0100000c, 'Non-ARM64 image')
        require(nc<=cs//8 and cs<=16*1024*1024,'Invalid load command table')
        self.offset(address,32+cs)
        p=off+32; end=p+cs
        linkedit=None; trie=None
        for _ in range(nc):
            require(p+8<=end,'Truncated command')
            cmd,n=struct.unpack_from('<II',d,p)
            require(n>=8 and p+n<=end,'Invalid command length')
            cmd &= 0x7fffffff
            if cmd==0x19 and n>=72 and d[p+8:p+24].rstrip(b'\0')==b'__LINKEDIT':
                vm,vms,fo,fs=struct.unpack_from('<4Q',d,p+24)
                linkedit=(vm,vms,fo,fs)
            elif cmd==0x22 and n>=48:
                eo,es=struct.unpack_from('<II',d,p+40)
                if es and trie is None: trie=(eo,es)
            elif cmd==0x33 and n>=16:
                eo,es=struct.unpack_from('<II',d,p+8)
                if es: trie=(eo,es)
            p+=n
        if not trie:
            return {'status':'no_export_trie','cpu_subtype':sub&0xffffff}
        require(linkedit is not None,'Missing __LINKEDIT')
        vm,vms,fo,fs=linkedit; eo,es=trie
        require(0<es<=64*1024*1024 and fo<=eo and eo-fo+es<=min(vms,fs),'Export trie outside linkedit')
        at=self.offset(vm+eo-fo,es)
        return {'status':'ok','cpu_subtype':sub&0xffffff,'exports':exports(d[at:at+es],aliases)}

def scan(path):
    with open(path,'rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as d:
        c=Cache(d); r={}
        for p in CORE:
            try: r[p]=c.image(p)
            except (ValueError,struct.error) as e: r[p]={'status':'error','reason':str(e)}
        return {'magic':c.magic,'image_count':len(c.images),'image_paths':sorted(c.images),'libraries':r}

def compare(a,b):
    result={}
    for p in sorted(set(a['libraries'])|set(b['libraries'])):
        x,y=a['libraries'].get(p,{}),b['libraries'].get(p,{})
        z={'target_status':x.get('status','unknown'),'donor_status':y.get('status','unknown')}
        if x.get('status')==y.get('status')=='ok':
            xs,ys=set(x['exports']),set(y['exports'])
            z.update(target_exports=len(xs),donor_exports=len(ys),
                     donor_only=sorted(ys-xs),target_only=sorted(xs-ys),common=len(xs&ys))
        result[p]=z
    return {'target_magic':a['magic'],'donor_magic':b['magic'],
            'donor_only_images':sorted(set(b['image_paths'])-set(a['image_paths'])),
            'target_only_images':sorted(set(a['image_paths'])-set(b['image_paths'])),
            'libraries':result,
            'warning':'Export-name differences are not proof of missing kernel syscalls or a required shim. Re-exports, weak imports, type signatures, and runtime semantics are not resolved.'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    s=sub.add_parser('scan'); s.add_argument('cache')
    s=sub.add_parser('compare'); s.add_argument('target'); s.add_argument('donor')
    a=p.parse_args()
    try:
        if a.cmd=='scan': out=scan(a.cache)
        else:
            with open(a.target,encoding='utf-8') as f: x=json.load(f)
            with open(a.donor,encoding='utf-8') as f: y=json.load(f)
            out=compare(x,y)
        print(json.dumps(out,indent=2,sort_keys=True))
        return 0
    except (ValueError, OSError, struct.error, KeyError) as e:
        print(f'AirBridge cache scan: {e}',file=sys.stderr)
        return 2
if __name__=='__main__': sys.exit(main())
