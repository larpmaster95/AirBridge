#!/usr/bin/env python3
"""Read-only Mach-O undefined imports and legacy cache re-export visibility audit."""
import argparse
import functools
import json
import mmap
import pathlib
import struct
import sys
from cacheabi import Cache, require

ARM64=0x100000c
LOAD={0xc,0x18,0x1f,0x20,0x23}

def string(d, a, b):
    require(0<=a<b<=len(d),'String outside mapped region')
    e=d.find(b'\0',a,b)
    require(e>=a,'Unterminated string')
    return d[a:e].decode('utf-8','replace')

def commands(d, off, limit):
    require(off+32<=limit<=len(d) and d[off:off+4]==b'\xcf\xfa\xed\xfe','Unsupported Mach-O magic')
    _,cpu,sub,typ,n,sz,flags,_=struct.unpack_from('<8I',d,off)
    require(cpu==ARM64 and (sub&0xffffff)!=2,'Expected plain ARM64')
    end=off+32+sz
    require(end<=limit and n<=sz//8,'Invalid load commands')
    p=off+32; commands=[]
    for _ in range(n):
        require(p+8<=end,'Truncated load command')
        cmd,size=struct.unpack_from('<II',d,p)
        require(size>=8 and p+size<=end,'Invalid command size')
        commands.append((cmd&0x7fffffff,p,size))
        p+=size
    return flags,commands

def deps(d,cmds):
    result=[]
    for cmd,p,n in cmds:
        if cmd not in LOAD: continue
        require(n>=24,'Truncated dylib load')
        offset,=struct.unpack_from('<I',d,p+8)
        require(24<=offset<n,'Invalid dylib string offset')
        result.append({'path':string(d,p+offset,p+n),'reexport':cmd==0x1f,'weak':cmd==0x18})
    return result

def choose_slice(d):
    if d[:4]==b'\xcf\xfa\xed\xfe': return 0,len(d)
    options={b'\xca\xfe\xba\xbe':('>','IIIII'), b'\xca\xfe\xba\xbf':('>','IIQQII'),
             b'\xbe\xba\xfe\xca':('<','IIIII'), b'\xbf\xba\xfe\xca':('<','IIQQII')}
    require(d[:4] in options and len(d)>=8,'Unrecognized file')
    order,fmt=options[d[:4]]; length=struct.calcsize(order+fmt)
    count,=struct.unpack_from(order+'I',d,4)
    require(0<count<=128 and 8+count*length<=len(d),'Invalid fat table')
    choices=[]
    for i in range(count):
        cpu,sub,off,sz,*_=struct.unpack_from(order+fmt,d,8+i*length)
        if cpu==ARM64 and (sub&0xffffff)!=2:
            require(0<=off<off+sz<=len(d),'Invalid slice')
            choices.append((off,off+sz))
    require(len(choices)==1,'Expected one compatible plain ARM64 slice')
    return choices[0]

def parse_imports(d):
    start,end=choose_slice(d)
    flags,cmds=commands(d,start,end)
    dependencies=deps(d,cmds)
    symtab=None; undef=None
    for cmd,p,n in cmds:
        if cmd==2 and n>=24: symtab=struct.unpack_from('<4I',d,p+8)
        elif cmd==0xb and n>=80: undef=struct.unpack_from('<2I',d,p+24)
    if symtab is None: return {'status':'no_symbol_table','dependencies':dependencies,'imports':[]}
    symoff,nsyms,stroff,strsize=symtab
    require(nsyms<=5000000 and start+symoff+16*nsyms<=end and start+stroff+strsize<=end,'Bad symbol table')
    low,count=undef if undef is not None else (0,nsyms)
    require(low+count<=nsyms,'Bad undefined-symbol range')
    rows=set()
    for i in range(low,low+count):
        strx,typ,section,desc,value=struct.unpack_from('<IBBHQ',d,start+symoff+i*16)
        # External N_UNDF, excluding stabs and tentative/common declarations.
        if typ&0xe0 or (typ&0x0e)!=0 or not typ&1 or value or not strx: continue
        require(strx<strsize,'Bad symbol name offset')
        name=string(d,start+stroff+strx,start+stroff+strsize)
        ordinal=(desc>>8)&255
        provider=dependencies[ordinal-1]['path'] if flags&0x80 and 0<ordinal<=len(dependencies) and ordinal<254 else None
        rows.add((name,provider,ordinal,bool(desc&0x40)))
    return {'status':'ok','dependencies':dependencies,'imports':[
        {'name':n,'provider':p,'ordinal':o,'weak':w} for n,p,o,w in sorted(rows,key=lambda r:(r[0],r[1] or '',r[2],r[3]))]}

class Graph(Cache):
    def __init__(self,d):
        super().__init__(d); self._nodes={}
    def node(self,path):
        if path in self._nodes:return self._nodes[path]
        if path not in self.images:
            result=('provider_not_listed',frozenset(),[])
        else:
            try:
                address=self.images[path]; index=self.offset(address,32)
                size,=struct.unpack_from('<I',self.d,index+20)
                self.offset(address,32+size)
                _,cmds=commands(self.d,index,index+32+size)
                reexports=[v['path'] for v in deps(self.d,cmds) if v['reexport']]
                image=self.image(path)
                result=(image['status'],frozenset(image.get('exports',[])),reexports)
            except (ValueError,struct.error):
                result=('parse_error',frozenset(),[])
        self._nodes[path]=result
        return result
    @functools.lru_cache(maxsize=100000)
    def resolve(self,path,name):
        if not path: return 'special_or_flat_ordinal',None
        visited=set(); pending=[path]; unknown=False
        while pending and len(visited)<3000:
            node=pending.pop()
            if node in visited: continue
            visited.add(node)
            status,declared,children=self.node(node)
            if name in declared:
                return ('declared_direct' if node==path else 'declared_via_reexport'),node
            if status!='ok': unknown=True
            pending.extend(children)
        if unknown or pending:
            return ('provider_not_listed' if path not in self.images else 'incomplete_graph'),None
        return 'not_declared',None

def read_binaries(root):
    names={'dyld':'/usr/lib/dyld','launchd':'/sbin/launchd','SpringBoard':'/System/Library/CoreServices/SpringBoard.app/SpringBoard'}
    result={}
    for name,label in names.items():
        files=[p for p in pathlib.Path(root).rglob(name) if p.is_file()]
        if len(files)!=1:
            result[label]={'status':'missing_or_ambiguous','matches':len(files),'imports':[],'dependencies':[]}; continue
        try:
            with files[0].open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as d: result[label]=parse_imports(d)
        except (ValueError,struct.error,OSError) as e:
            result[label]={'status':'error','reason':str(e),'imports':[],'dependencies':[]}
    return result

def resolve_all(cache,imports):
    with open(cache,'rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as d:
        g=Graph(d); result={}
        for binary,r in imports.items():
            out=[]
            for i in r['imports']:
                state,via=g.resolve(i['provider'],i['name'])
                out.append(dict(i,status=state,declared_in=via))
            result[binary]={'binary_status':r['status'],'dependencies':[
                dict(dep,listed=dep['path'] in g.images) for dep in r['dependencies']],'imports':out}
        g.resolve.cache_clear()
        return result

def compare(a,b):
    good={'declared_direct','declared_via_reexport'}
    out={}
    for name,donor in a.items(): # donor first, target second
        target=b[name]
        rows={(r['name'],r['provider'],r['ordinal'],r['weak']):r for r in target['imports']}
        stats={}
        findings=[]
        for x in donor['imports']:
            y=rows[(x['name'],x['provider'],x['ordinal'],x['weak'])]
            if x['status'] not in good: state='donor_unverified'
            elif y['status'] in good: state='shared_declaration'
            elif y['status']=='not_declared': state='weak_missing' if x['weak'] else 'strong_missing_candidate'
            elif y['status']=='provider_not_listed': state='target_provider_not_listed'
            else: state='target_unknown'
            stats[state]=stats.get(state,0)+1
            if state!='shared_declaration':
                findings.append({'name':x['name'],'provider':x['provider'],'weak':x['weak'],'state':state,
                                 'donor_status':x['status'],'target_status':y['status']})
        out[name]={'binary_status':donor['binary_status'],'import_count':len(donor['imports']),
                   'counts':stats,'findings':findings,'dependencies_not_listed_in_target_cache':[
                    x for x in target['dependencies'] if not x['listed']]}
    return {'binaries':out,'limitations':'Classic nlist imports only; no bind opcode coverage, no runtime verification, no re-export terminal resolution or ABI semantics. Missing provider in cache may exist on disk.'}

def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest='cmd',required=True)
    x=s.add_parser('imports'); x.add_argument('root')
    x=s.add_parser('resolve'); x.add_argument('cache'); x.add_argument('imports')
    x=s.add_parser('compare'); x.add_argument('donor'); x.add_argument('target')
    a=p.parse_args()
    try:
        def load(p):
            with open(p,encoding='utf-8') as f: return json.load(f)
        r=read_binaries(a.root) if a.cmd=='imports' else resolve_all(a.cache,load(a.imports)) if a.cmd=='resolve' else compare(load(a.donor),load(a.target))
        print(json.dumps(r,indent=2,sort_keys=True)); return 0
    except (ValueError,KeyError,OSError,struct.error) as e:
        print('Import audit:',e,file=sys.stderr); return 2
if __name__=='__main__':sys.exit(main())
