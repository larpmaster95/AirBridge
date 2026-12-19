"""Generate a bounded symbol lookup table from an AirBridge R2 metadata ZIP."""
import argparse
import json
import hashlib
from pathlib import Path
from zipfile import ZipFile

LIBS = {
    '/usr/lib/system/libsystem_kernel.dylib': ['_mach_absolute_time','_getpid'],
    '/usr/lib/system/libsystem_c.dylib': ['_printf','_clock_gettime'],
    '/usr/lib/system/libsystem_pthread.dylib': ['_pthread_create'],
    '/usr/lib/system/libsystem_platform.dylib': ['_os_unfair_lock_lock'],
    '/usr/lib/system/libdyld.dylib': [],
    '/usr/lib/system/libdispatch.dylib': ['_dispatch_async'],
    '/usr/lib/libobjc.A.dylib': ['_objc_getClass'],
}
def extract(path):
    with ZipFile(path) as z:
        def read(name):
            if z.getinfo(name).file_size > 10_000_000: raise ValueError('Unexpected report size')
            return json.loads(z.read(name))
        target=read('target-manifest.json'); donor=read('donor-manifest.json')
        if (target['build'],donor['build'])!=('16H88','17A844'): raise ValueError('Wrong firmware builds')
        if 'iPad4,1' not in target['supported_products'] or 'iPad5,3' not in donor['supported_products']: raise ValueError('Wrong devices')
        a=read('target-cache.json'); b=read('donor-cache.json'); comp=read('compatibility.json')
        if a['magic'].strip()!='dyld_v1   arm64' or b['magic'].strip()!='dyld_v1   arm64': raise ValueError('Wrong cache format')
        rows=[]
        for lib,control in LIBS.items():
            x=a['libraries'][lib]; y=b['libraries'][lib]
            if x['status']!= 'ok' or y['status']!='ok': raise ValueError('Unusable library: '+lib)
            xs=set(x['exports']); ys=set(y['exports'])
            new=sorted(ys-xs); common=xs&ys
            if new!=comp['libraries'][lib]['donor_only']: raise ValueError('Inconsistent report: '+lib)
            if not control: control=sorted(s for s in common if '$' not in s and s.startswith('_'))[:1]
            if not control or any(s not in common for s in control): raise ValueError('Missing shared controls')
            for status, names in [('candidate',new),('control',control)]:
                for s in names:
                    if not s.startswith('_') or len(s)>1024 or any(ord(c)<32 or ord(c)>126 for c in s): raise ValueError('Unsupported symbol')
                    # Mach-O symbol names have a leading underscore; dlsym doesn't.
                    rows.append((lib,s[1:],status))
        return rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('report'); p.add_argument('--output',default='candidates.h')
    a=p.parse_args(); rows=extract(a.report)
    lines=['/* Generated from the real iOS 12.5.8 vs 13.1 cache report. */',
           'static const struct candidate candidates[] = {']
    for lib,s,status in rows:
        lines.append('    {'+json.dumps(lib)+', '+json.dumps(s)+', '+str(int(status=='control'))+'},')
    lines.append('};\n')
    Path(a.output).write_text('\n'.join(lines),encoding='utf-8')
    print(f'Generated {sum(x[2]=="candidate" for x in rows)} candidate and {sum(x[2]=="control" for x in rows)} control lookups.')
if __name__=='__main__': main()
