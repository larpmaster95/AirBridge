#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out-r9/regression-r8
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
host=(xcrun --sdk macosx clang -std=c11 -O1 -Wall -Wextra)
ios=(xcrun --sdk iphoneos clang -arch arm64 -O1 -Wall -Wextra -fno-objc-arc)
python3 r9_status.py > out-r9/observed-status.json
"${host[@]}" stack_runtime.c test_stack_runtime.c -o "$work/host-stack"
"$work/host-stack" | tee out-r9/host-stack.txt
bash build-r8.sh
cp -R out-r8/. out-r9/regression-r8/
ref="$PWD/out-r8/regression-r7"
test -f "$ref/xpc_reference_labels.h"
python3 prepare_components.py "$work/components"
"${ios[@]}" -miphoneos-version-min=12.0 -c compat_time.c -o "$work/time.o"
"${ios[@]}" -miphoneos-version-min=12.0 -c compat_objc.m -o "$work/objc.o"
"${ios[@]}" -miphoneos-version-min=12.0 -I"$ref" -DAB_USE_REFERENCE_LABELS -DAB_EXPORT_XPC -c xpc_map.c -o "$work/map.o"
"${ios[@]}" -miphoneos-version-min=12.0 -DAB_EXPORT_XPC -c xpc_runtime.c -o "$work/runtime.o"
# The ordinary stack-test functions use the iOS 12 target. Preserve normal
# compiler stack protection; never provide a dummy stack-probing helper.
"${ios[@]}" -miphoneos-version-min=12.0 -c stack_runtime.c -o "$work/stack.o"
xcrun nm -u "$work/stack.o" > out-r9/stack-runtime-imports.txt
if grep -Eq '[[:space:]]___chkstk_darwin$' out-r9/stack-runtime-imports.txt; then
 echo "Unsupported stack helper reference in original stack tests"; exit 1
fi
for spec in '12 12.0' '13 13.1'; do
 read -r label min <<< "$spec"
 bin="out-r9/airbridge-r9-ios$label"
 for unit in consumer.m xpc_test.c kernel_baseline.c; do
  "${ios[@]}" -miphoneos-version-min="$min" -I"$PWD" -DAB_EXPORT_XPC -c "$work/components/$unit" -o "$work/$unit.o"
 done
 "${ios[@]}" -miphoneos-version-min="$min" -DAB_EXPORT_XPC -c integrated.m -o "$work/integrated.o"
 "${ios[@]}" -miphoneos-version-min="$min" -Wl,-no_fixup_chains \
   "$work/integrated.o" "$work/consumer.m.o" "$work/xpc_test.c.o" "$work/kernel_baseline.c.o" \
   "$work/time.o" "$work/objc.o" "$work/map.o" "$work/runtime.o" "$work/stack.o" \
    -framework Foundation -lobjc -o "$bin"
 xcrun nm -gU "$bin" > "$bin.symbols.txt"
 codesign --force --sign - "$bin"
 codesign --verify "$bin"
done
python3 verify_r9.py out-r9
cp observed-stack-report.json r8-observation.json out-r9/
(cd out-r9; shasum -a 256 airbridge-r9-ios12 airbridge-r9-ios13 > SHA256SUMS.txt)
