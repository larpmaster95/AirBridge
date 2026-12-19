import pathlib,sys
from airbridge import inspect_macho
from importaudit import parse_imports
root=pathlib.Path(sys.argv[1])
for fname,minimum in [('libAirBridgeCompat.dylib','12.0.0'),('airbridge-r5-ios12','12.0.0'),('airbridge-r5-ios13','13.1.0')]:
 p=root/fname
 arch=inspect_macho(p)
 if len(arch)!=1 or arch[0]['cpu']!='0x100000c' or arch[0]['arm64e'] or arch[0]['minimum_os']!=minimum:
  raise SystemExit(f'Incorrect deployment or architecture for {fname}: {arch}')
 if fname.startswith('airbridge'):
  r=parse_imports(p.read_bytes())
  for name in ('_timespec_get','_objc_opt_class'):
   found=[x for x in r['imports'] if x['name']==name]
   if len(found)!=1 or found[0]['provider']!='@rpath/libAirBridgeCompat.dylib':
    raise SystemExit(f'{fname}: {name} did not bind to our dylib: {found}')
 print(f'{fname}: ARM64 minimum {minimum} verified')
