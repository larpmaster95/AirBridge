import pathlib,sys
from airbridge import inspect_macho
from importaudit import parse_imports
root=pathlib.Path(sys.argv[1])
for filename,minimum in [('airbridge-r51-ios12','12.0.0'),('airbridge-r51-ios13','13.1.0')]:
 p=root/filename
 m=inspect_macho(p)
 if len(m)!=1 or m[0]['cpu']!='0x100000c' or m[0]['arm64e'] or m[0]['minimum_os']!=minimum:
  raise SystemExit(f'{filename}: incorrect architecture/deployment')
 if any('AirBridgeCompat' in x for x in m[0]['dependencies']):
  raise SystemExit(f'{filename}: unexpected dynamic dependency')
 if any(x['name'] in {'_timespec_get','_objc_opt_class'} for x in parse_imports(p.read_bytes())['imports']):
  raise SystemExit(f'{filename}: bridge was not statically linked')
 print(filename,'plain ARM64',minimum,'no AirBridge dylib or undefined bridge symbols')
