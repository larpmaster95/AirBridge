#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p reports
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
one() {
    local role="$1" url="$2" sha="$3"
    local dir="$work/$role"
    mkdir -p "$dir/cache" "$dir/binaries"
    curl --fail --location --retry 3 --output "$dir/firmware.ipsw" "$url"
    printf '%s  %s\n' "$sha" "$dir/firmware.ipsw" | shasum -a 256 -c -
    python3 airbridge.py ipsw "$dir/firmware.ipsw" > "reports/$role-manifest.json"
    ipsw extract --dyld --dyld-arch arm64 -o "$dir/cache" "$dir/firmware.ipsw"
    python3 - "$dir/cache" <<'PY2' > "$dir/cache-path"
import pathlib,sys
paths=[p for p in pathlib.Path(sys.argv[1]).rglob('dyld_shared_cache_arm64') if p.is_file()]
if len(paths)!=1: raise SystemExit(f'Expected one cache, got {len(paths)}')
print(paths[0])
PY2
    if [ "$role" = donor ]; then
        ipsw extract --files --pattern '(^|/)(sbin/launchd|usr/lib/dyld|System/Library/CoreServices/SpringBoard\.app/SpringBoard)$' -o "$dir/binaries" "$dir/firmware.ipsw"
        python3 importaudit.py imports "$dir/binaries" > reports/donor-imports.json
        python3 - <<'PY2'
import json
r=json.load(open('reports/donor-imports.json'))
for k,v in r.items(): print(k,v['status'],len(v['imports']))
if not any(v['status']=='ok' and v['imports'] for v in r.values()): raise SystemExit('No usable donor imports extracted')
PY2
    fi
    python3 importaudit.py resolve "$(cat "$dir/cache-path")" reports/donor-imports.json > "reports/$role-resolution.json"
    rm -rf "$dir"
}
one donor 'https://updates.cdn-apple.com/2019FallFCS/fullrestores/091-99503/DCBD0A9C-D986-11E9-BB0A-9520DCDBD6A3/iPad_64bit_TouchID_13.1_17A844_Restore.ipsw' '5e5eda01f7711db23e9c8f0924e3abdd3627ce7e13e77b885b135bae5ce0ac3b'
one target 'https://updates.cdn-apple.com/2026WinterFCS/fullrestores/047-28446/9ED122D9-755C-403E-B95E-7C36998B9838/iPad_64bit_12.5.8_16H88_Restore.ipsw' '8d0c6a232e720246d8b699bfe2240833560221e8a4bf10fcb707b73be412b5f3'
python3 importaudit.py compare reports/donor-resolution.json reports/target-resolution.json > reports/import-compatibility.json
