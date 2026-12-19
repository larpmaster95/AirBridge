#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out-r7/stack out-r7/regression
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
host=(xcrun --sdk macosx clang -std=c11 -O1 -Wall -Wextra)
ios=(xcrun --sdk iphoneos clang -std=c11 -arch arm64 -O1 -Wall -Wextra)
"${host[@]}" xpc_map.c test_xpc_map.c -o "$work/test-map"
"$work/test-map"
"${host[@]}" xpc_map.c xpc_runtime.c xpc_reference_probe.c -o "$work/reference-probe"
"$work/reference-probe" | tee out-r7/reference-types.tsv
python3 generate_reference.py out-r7/reference-types.tsv "$work/xpc_reference_labels.h"
cp "$work/xpc_reference_labels.h" out-r7/
"${host[@]}" -I"$work" -DAB_USE_REFERENCE_LABELS -DAB_HOST_REFERENCE \
    xpc_map.c xpc_runtime.c xpc_test.c -o "$work/reference-test"
"$work/reference-test" | tee out-r7/reference-test.txt
# Independently compile and retain the exact R6 regression binaries.
bash build-r6.sh
cp out-r6/* out-r7/regression/
for spec in '12 12.0' '13 13.1'; do
 read -r name min <<< "$spec"
 bin="out-r7/airbridge-r7-ios$name"
 # Compile shared local implementation with old deployment target.
 "${ios[@]}" -I"$work" -DAB_USE_REFERENCE_LABELS -DAB_EXPORT_XPC \
    -miphoneos-version-min=12.0 -c xpc_map.c -o "$work/map.o"
 "${ios[@]}" -I"$work" -DAB_EXPORT_XPC -miphoneos-version-min=12.0 \
    -c xpc_runtime.c -o "$work/runtime.o"
 "${ios[@]}" -DAB_EXPORT_XPC -miphoneos-version-min="$min" \
    -c xpc_test.c -o "$work/test.o"
 "${ios[@]}" -miphoneos-version-min="$min" -Wl,-no_fixup_chains \
    "$work/map.o" "$work/runtime.o" "$work/test.o" -o "$bin"
 xcrun nm -gU "$bin" > "$bin.symbols.txt"
 codesign --force --sign - "$bin"
 codesign --verify "$bin"
 # Compile-only ARM64 stack-frame experiment, no linking or device execution.
 "${ios[@]}" -miphoneos-version-min="$min" -c stack_probe.c -o "$work/stack.o"
 xcrun nm -u "$work/stack.o" > "out-r7/stack/ios$name-imports.txt"
 xcrun otool -tvV "$work/stack.o" > "out-r7/stack/ios$name-disassembly.txt"
 "${ios[@]}" -miphoneos-version-min="$min" -S stack_probe.c -o "out-r7/stack/ios$name.s"
done
python3 verify_r7.py out-r7
python3 preflight.py --json > out-r7/preflight.json
python3 preflight.py > out-r7/preflight.txt
cp r6-observation.json dependency_gaps.json audit_candidates.json out-r7/
(cd out-r7; shasum -a 256 airbridge-r7-ios12 airbridge-r7-ios13 > SHA256SUMS.txt)
