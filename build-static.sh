#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out-static
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cc=(xcrun --sdk iphoneos clang -arch arm64 -O1 -Wall -Wextra -fno-objc-arc)
"${cc[@]}" -miphoneos-version-min=12.0 -c compat_time.c -o "$work/time.o"
"${cc[@]}" -miphoneos-version-min=12.0 -c compat_objc.m -o "$work/objc.o"
for spec in '12 12.0' '13 13.1'; do
 read -r name min <<< "$spec"
 bin="out-static/airbridge-r51-ios$name"
 "${cc[@]}" -miphoneos-version-min="$min" consumer.m "$work/time.o" "$work/objc.o" \
    -framework Foundation -lobjc -Wl,-no_fixup_chains -o "$bin"
 xcrun nm -gU "$bin" > "$bin.symbols.txt"
 grep -E '[[:space:]]_timespec_get$' "$bin.symbols.txt"
 grep -E '[[:space:]]_objc_opt_class$' "$bin.symbols.txt"
 codesign --force --sign - "$bin"
 codesign --verify "$bin"
done
python3 verify_static.py out-static
(cd out-static; shasum -a 256 airbridge-r51-ios12 airbridge-r51-ios13 > SHA256SUMS.txt)
