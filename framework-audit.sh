#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p reports "$work/caches"
curl --fail --location --retry 3 -o "$work/donor.ipsw" 'https://updates.cdn-apple.com/2019FallFCS/fullrestores/091-99503/DCBD0A9C-D986-11E9-BB0A-9520DCDBD6A3/iPad_64bit_TouchID_13.1_17A844_Restore.ipsw'
printf '%s  %s\n' '5e5eda01f7711db23e9c8f0924e3abdd3627ce7e13e77b885b135bae5ce0ac3b' "$work/donor.ipsw" | shasum -a 256 -c -
ipsw extract --dyld --dyld-arch arm64 -o "$work/caches" "$work/donor.ipsw"
python3 - "$work/caches" <<'PY2' > "$work/path"
import pathlib,sys
paths=[p for p in pathlib.Path(sys.argv[1]).rglob('dyld_shared_cache_arm64') if p.is_file()]
if len(paths)!=1:raise SystemExit(f'Expected one cache, got {len(paths)}')
print(paths[0])
PY2
python3 frameworkgraph.py "$(cat "$work/path")" target-images-16H88.json > reports/springboard-framework-graph.json
