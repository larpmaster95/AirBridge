#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out-r8/stack out-r8/regression-r7
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
host=(xcrun --sdk macosx clang -std=c11 -O1 -Wall -Wextra)
ios=(xcrun --sdk iphoneos clang -std=c11 -arch arm64 -O1 -Wall -Wextra)
python3 provider_audit.py > out-r8/provider-report.json
python3 r8_summary.py > out-r8/r8-summary.json
"${host[@]}" kernel_baseline.c -o "$work/host-baseline"
"$work/host-baseline" | tee out-r8/host-baseline.txt
"${ios[@]}" --version > out-r8/stack/compiler.txt
for spec in '12 12.0' '13 13.1'; do
 read -r label min <<< "$spec"
 bin="out-r8/airbridge-r8-ios$label"
 "${ios[@]}" -miphoneos-version-min="$min" -Wl,-no_fixup_chains kernel_baseline.c -o "$bin"
 for n in 512 4096 8192 16384 32768 65536; do
  prefix="out-r8/stack/ios$label-$n"
  "${ios[@]}" -miphoneos-version-min="$min" -DAB_FRAME_BYTES="$n" -c stack_matrix.c -o "$work/frame.o"
  xcrun nm -u "$work/frame.o" > "$prefix-imports.txt"
  "${ios[@]}" -miphoneos-version-min="$min" -DAB_FRAME_BYTES="$n" -S stack_matrix.c -o "$prefix.s"
  xcrun otool -tvV "$work/frame.o" > "$prefix-disassembly.txt"
 done
done
"${ios[@]}" -miphoneos-version-min=12.0 -Wl,-no_fixup_chains direct_audit.c -o out-r8/airbridge-r8-audit
for bin in out-r8/airbridge-r8-ios12 out-r8/airbridge-r8-ios13 out-r8/airbridge-r8-audit; do
 xcrun nm -gU "$bin" > "$bin.symbols.txt"
 codesign --force --sign - "$bin"
 codesign --verify "$bin"
done
python3 stack_report.py out-r8/stack > out-r8/stack-report.json
# Preserve existing R6/R7 tests unchanged and rebuild reference artifacts.
bash build-r7.sh
cp -R out-r7/. out-r8/regression-r7/
python3 verify_r8.py out-r8
cp provider_map.json r6-observation.json r7-observation.json dependency_gaps.json out-r8/
(cd out-r8; shasum -a 256 airbridge-r8-ios12 airbridge-r8-ios13 airbridge-r8-audit > SHA256SUMS.txt)
