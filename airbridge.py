#!/usr/bin/env python3
"""Read-only original AirBridge R1 offline inspector (Python 3.9+)."""
import argparse
import json
import mmap
import pathlib
import plistlib
import struct
import sys
import zipfile

ARM64 = 0x0100000C
MAX_PLIST = 32 * 1024 * 1024
DYLIB_CMDS = {0xc, 0x18, 0x1f, 0x20, 0x23}

def read_manifest(path):
    with zipfile.ZipFile(path) as z:
        entry = z.getinfo('BuildManifest.plist')
        if entry.file_size > MAX_PLIST:
            raise ValueError('Manifest too large')
        m = plistlib.loads(z.read(entry))
        identities = []
        for i in m.get('BuildIdentities', []):
            info = i.get('Info', {})
            components = {}
            for name, v in i.get('Manifest', {}).items():
                p = v.get('Info', {}).get('Path')
                if isinstance(p, str):
                    components[name] = p
            identities.append({'board': info.get('DeviceClass'), 'variant': info.get('Variant'),
                               'chip_id': i.get('ApChipID'), 'board_id': i.get('ApBoardID'),
                               'components': components})
        return {'filename': pathlib.Path(path).name, 'version': m.get('ProductVersion'),
                'build': m.get('ProductBuildVersion'), 'supported_products': m.get('SupportedProductTypes', []),
                'identities': identities}


def version(n):
    return f'{n >> 16}.{(n >> 8) & 255}.{n & 255}'


def cstr(data, start, end):
    if not 0 <= start < end <= len(data):
        raise ValueError('Invalid string offset')
    stop = data.find(b'\0', start, end)
    if stop == -1:
        raise ValueError('Unterminated string')
    return data[start:stop].decode('utf-8', errors='replace')


def macho_slice(data, offset=0, size=None):
    size = len(data) - offset if size is None else size
    if size < 32 or offset < 0 or offset + size > len(data):
        raise ValueError('Invalid Mach-O slice')
    if data[offset:offset+4] != b'\xcf\xfa\xed\xfe':
        raise ValueError('Expected little-endian 64-bit Mach-O')
    _, cpu, sub, typ, ncmd, cmdsize, flags, _ = struct.unpack_from('<8I', data, offset)
    stop = offset + 32 + cmdsize
    if stop > offset + size or ncmd > cmdsize // 8:
        raise ValueError('Invalid load-command table')
    pos = offset + 32
    result = {'cpu': hex(cpu), 'subtype': sub & 0xffffff, 'arm64e': cpu == ARM64 and (sub & 0xffffff) == 2,
              'file_type': typ, 'minimum_os': None, 'sdk': None, 'dependencies': [], 'load_commands': [], 'encrypted': None}
    for _ in range(ncmd):
        if pos + 8 > stop:
            raise ValueError('Truncated load command')
        cmd, n = struct.unpack_from('<II', data, pos)
        if n < 8 or pos + n > stop:
            raise ValueError('Invalid load-command length')
        base = cmd & 0x7fffffff
        result['load_commands'].append(hex(cmd))
        if base in DYLIB_CMDS:
            if n < 24:
                raise ValueError('Truncated dylib command')
            name_offset, = struct.unpack_from('<I', data, pos+8)
            if name_offset < 24:
                raise ValueError('Invalid dylib name offset')
            result['dependencies'].append(cstr(data, pos+name_offset, pos+n))
        elif base == 0x25 and n >= 16:
            v, sdk = struct.unpack_from('<II', data, pos+8)
            result.update(minimum_os=version(v), sdk=version(sdk))
        elif base == 0x32 and n >= 24:
            platform, v, sdk = struct.unpack_from('<III', data, pos+8)
            result.update(platform=platform, minimum_os=version(v), sdk=version(sdk))
        elif base in (0x21, 0x2c) and n >= 20:
            cryptid, = struct.unpack_from('<I', data, pos+16)
            result['encrypted'] = bool(cryptid)
        pos += n
    return result


def inspect_macho(path):
    with open(path, 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as d:
        magic = d[:4]
        if magic == b'\xcf\xfa\xed\xfe':
            return [macho_slice(d)]
        formats = {b'\xca\xfe\xba\xbe': ('>', 'IIIII'), b'\xca\xfe\xba\xbf': ('>', 'IIQQII'),
                   b'\xbe\xba\xfe\xca': ('<', 'IIIII'), b'\xbf\xba\xfe\xca': ('<', 'IIQQII')}
        if magic not in formats or len(d) < 8:
            raise ValueError('Not a supported 64-bit Mach-O or universal binary')
        endian, fmt = formats[magic]
        count, = struct.unpack_from(endian+'I', d, 4)
        n = struct.calcsize(endian+fmt)
        if count > 128 or 8 + count*n > len(d):
            raise ValueError('Invalid universal table')
        slices = []
        for i in range(count):
            cpu, sub, off, size, *_ = struct.unpack_from(endian+fmt, d, 8+i*n)
            if cpu == ARM64:
                slices.append(macho_slice(d, off, size))
        if not slices:
            raise ValueError('Universal binary contains no ARM64 slice')
        return slices


def inspect_cache(path):
    # Legacy (iOS 12/13) image table only; no executable extraction.
    with open(path, 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as d:
        if len(d) < 32 or not d[:16].startswith(b'dyld_v1'):
            raise ValueError('Unsupported dyld cache header')
        offset, count = struct.unpack_from('<II', d, 24)
        if not count or offset < 32 or count > 100000 or offset + count*32 > len(d):
            raise ValueError('Legacy image table unavailable or invalid; no list inferred')
        images = []
        for i in range(count):
            _, _, _, p, _ = struct.unpack_from('<QQQII', d, offset + i*32)
            images.append(cstr(d, p, min(len(d), p+8192)))
        return {'filename': pathlib.Path(path).name, 'magic': d[:16].rstrip(b'\0').decode('ascii', 'replace'),
                'count': count, 'images': sorted(set(images))}


def compare_manifests(a, b):
    x, y = read_manifest(a), read_manifest(b)
    xc = {c for i in x['identities'] for c in i['components']}
    yc = {c for i in y['identities'] for c in i['components']}
    return {'target': x, 'donor': y, 'shared_component_names': sorted(xc & yc),
            'target_only_component_names': sorted(xc-yc), 'donor_only_component_names': sorted(yc-xc),
            'warning': 'Shared component names do not imply hardware or binary compatibility.'}


def compare_caches(a, b):
    x, y = inspect_cache(a), inspect_cache(b)
    xs, ys = set(x['images']), set(y['images'])
    return {'target': {k:v for k,v in x.items() if k!='images'}, 'donor': {k:v for k,v in y.items() if k!='images'},
            'shared_paths': sorted(xs&ys), 'target_only_paths': sorted(xs-ys), 'donor_only_paths': sorted(ys-xs),
            'warning': 'Path presence does not prove API or ABI compatibility; symbols and dependencies still require analysis.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest='command', required=True)
    for name, helptext, nargs in [('ipsw','Read IPSW BuildManifest',1),('compare','Compare target and donor IPSWs',2),
                                  ('macho','Inspect ARM64 load commands',1),('cache','List legacy dyld cache images',1),
                                  ('compare-caches','Compare target and donor cache paths',2)]:
        a = s.add_parser(name, help=helptext)
        a.add_argument('paths', nargs=nargs)
    args = p.parse_args()
    funcs = {'ipsw':read_manifest,'compare':compare_manifests,'macho':inspect_macho,'cache':inspect_cache,'compare-caches':compare_caches}
    try:
        print(json.dumps(funcs[args.command](*args.paths), indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError, struct.error, zipfile.BadZipFile, plistlib.InvalidFileException) as e:
        print(f'AirBridge: {e}', file=sys.stderr)
        return 2
    return 0

if __name__ == '__main__':
    sys.exit(main())
