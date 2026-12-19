import sys
from airbridge import inspect_macho
r=inspect_macho(sys.argv[1])
if len(r)!=1 or r[0]['cpu']!='0x100000c' or r[0]['arm64e']:
    raise SystemExit('Not plain ARM64')
minimum=r[0]['minimum_os']
if minimum is None or tuple(map(int,minimum.split('.')))>(12,5,8):
    raise SystemExit('Deployment target exceeds installed iOS: '+str(minimum))
print('Verified',r[0]['cpu'], 'minimum OS',minimum)
