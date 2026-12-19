import pathlib,sys
from airbridge import inspect_macho
from importaudit import parse_imports

BRIDGES={"_timespec_get","_objc_opt_class","_objc_opt_isKindOfClass",
         "_objc_opt_new","_objc_opt_respondsToSelector","_objc_opt_self"}

def verify(root):
    for name,minimum in [('airbridge-r6-ios12','12.0.0'),
                         ('airbridge-r6-ios13','13.1.0'),
                         ('airbridge-r6-audit','12.0.0')]:
        p=root/name
        m=inspect_macho(p)
        if len(m)!=1 or m[0]['cpu']!='0x100000c' or m[0]['arm64e'] or m[0]['minimum_os']!=minimum:
            raise ValueError(f'{name}: incorrect architecture/deployment')
        if any('AirBridgeCompat' in x for x in m[0]['dependencies']):
            raise ValueError(f'{name}: unexpected dynamic dependency')
        imports={x['name'] for x in parse_imports(p.read_bytes())['imports']}
        exports={line.split()[-1] for line in (root/(name+'.symbols.txt')).read_text().splitlines() if line.split()}
        if BRIDGES & imports:
            raise ValueError(f'{name}: unexpected undefined bridge symbols {BRIDGES & imports}')
        if name.endswith('audit'):
            if BRIDGES & exports:
                raise ValueError('Audit contaminated by bridge implementations')
        elif not BRIDGES <= exports:
            raise ValueError(f'{name}: missing definitions {BRIDGES-exports}')
        print(name,'plain ARM64',minimum,'bridge definitions verified' if not name.endswith('audit') else 'independent audit')
if __name__=='__main__':
    verify(pathlib.Path(sys.argv[1]))
