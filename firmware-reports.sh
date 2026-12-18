#!/usr/bin/env bash
# Run only on a computer/macOS runner. Outputs metadata, never donor binaries.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p reports
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
one() {
  local role="$1" url="$2" sha="$3"
  local dir="$work/$role"
  mkdir -p "$dir/extracted"
  curl --fail --location --retry 3 --output "$dir/firmware.ipsw" "$url"
  printf '%s  %s\n' "$sha" "$dir/firmware.ipsw" | shasum -a 256 -c -
  python3 airbridge.py ipsw "$dir/firmware.ipsw" > "reports/$role-manifest.json"
  ipsw extract --dyld --dyld-arch arm64 -o "$dir/extracted" "$dir/firmware.ipsw"
  python3 - "$dir/extracted" <<'PY2' > "$dir/cache-path"
import pathlib, sys
p = [f for f in pathlib.Path(sys.argv[1]).rglob('dyld_shared_cache_arm64') if f.is_file()]
if len(p)!=1: raise SystemExit(f'Expected one arm64 cache, got {len(p)}')
print(p[0])
PY2
  python3 cacheabi.py scan "$(cat "$dir/cache-path")" > "reports/$role-cache.json"
  rm -rf "$dir"
}
one target 'https://updates.cdn-apple.com/2026WinterFCS/fullrestores/047-28446/9ED122D9-755C-403E-B95E-7C36998B9838/iPad_64bit_12.5.8_16H88_Restore.ipsw' '8d0c6a232e720246d8b699bfe2240833560221e8a4bf10fcb707b73be412b5f3'
one donor 'https://updates.cdn-apple.com/2019FallFCS/fullrestores/091-99503/DCBD0A9C-D986-11E9-BB0A-9520DCDBD6A3/iPad_64bit_TouchID_13.1_17A844_Restore.ipsw' '5e5eda01f7711db23e9c8f0924e3abdd3627ce7e13e77b885b135bae5ce0ac3b'
python3 cacheabi.py compare reports/target-cache.json reports/donor-cache.json > reports/compatibility.json
