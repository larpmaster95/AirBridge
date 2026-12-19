#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out-r6
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cc=(xcrun --sdk iphoneos clang -arch arm64 -O1 -Wall -Wextra -fno-objc-arc)
python3 generate_audit.py
"${cc[@]}" -miphoneos-version-min=12.0 -c compat_time.c -o "$work/time.o"
"${cc[@]}" -miphoneos-version-min=12.0 -c compat_objc.m -o "$work/objc.o"
for spec in '12 12.0' '13 13.1'; do
 read -r name min <<< "$spec"
 bin="out-r6/airbridge-r6-ios$name"
 "${cc[@]}" -miphoneos-version-min="$min" -c consumer.m -o "$work/consumer.o"
 xcrun nm -u "$work/consumer.o" > "$bin.consumer-imports.txt"
 "${cc[@]}" -miphoneos-version-min="$min" "$work/consumer.o" "$work/time.o" "$work/objc.o" \
    -framework Foundation -lobjc -Wl,-no_fixup_chains -o "$bin"
done
"${cc[@]}" -miphoneos-version-min=12.0 audit.c -Wl,-no_fixup_chains -o out-r6/airbridge-r6-audit
for bin in out-r6/airbridge-r6-ios12 out-r6/airbridge-r6-ios13 out-r6/airbridge-r6-audit; do
 xcrun nm -gU "$bin" > "$bin.symbols.txt"
 codesign --force --sign - "$bin"
 codesign --verify "$bin"
done
python3 verify_r6.py out-r6
cp audit_candidates.json out-r6/
(cd out-r6; shasum -a 256 airbridge-r6-ios12 airbridge-r6-ios13 airbridge-r6-audit > SHA256SUMS.txt)
