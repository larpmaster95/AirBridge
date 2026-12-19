#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out-r11
host=(xcrun --sdk macosx clang -std=c11 -O2 -Wall -Wextra)
ios=(xcrun --sdk iphoneos clang -arch arm64 -std=c11 -O1 -Wall -Wextra)
"${host[@]}" compat_rpmatch.c r11_locale_test.c -o out-r11/host-reference
out-r11/host-reference --reference | tee out-r11/host-reference.txt
rm out-r11/host-reference
# Local fallback compiled for the old OS and linked only into these original tests.
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
"${ios[@]}" -miphoneos-version-min=12.0 -DAB_EXPORT_RPMATCH -c compat_rpmatch.c -o "$work/rpmatch.o"
for spec in '12 12.0' '13 13.1'; do
  read -r label min <<< "$spec"
  bin="out-r11/airbridge-r11-ios$label"
  "${ios[@]}" -miphoneos-version-min="$min" -DAB_EXPORT_RPMATCH -c r11_locale_test.c -o "$work/test.o"
  "${ios[@]}" -miphoneos-version-min="$min" -Wl,-no_fixup_chains "$work/test.o" "$work/rpmatch.o" -o "$bin"
  codesign --force --sign - "$bin"
  codesign --verify "$bin"
  xcrun nm -gU "$bin" > "$bin.symbols.txt"
done
python3 verify_r11.py out-r11
(cd out-r11; shasum -a 256 airbridge-r11-ios12 airbridge-r11-ios13 > SHA256SUMS.txt)
