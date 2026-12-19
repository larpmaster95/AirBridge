#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
cc=(xcrun --sdk iphoneos clang -arch arm64 -O1 -fno-objc-arc -Wall -Wextra -Wl,-no_fixup_chains)
"${cc[@]}" -miphoneos-version-min=12.0 -dynamiclib -fvisibility=hidden compat_time.c compat_objc.m \
  -lobjc -Wl,-install_name,@rpath/libAirBridgeCompat.dylib -o out/libAirBridgeCompat.dylib
for spec in '12 12.0' '13 13.1'; do
 read -r name min <<< "$spec"
 "${cc[@]}" -miphoneos-version-min="$min" consumer.m -Lout -lAirBridgeCompat -framework Foundation -lobjc \
    -Wl,-rpath,@executable_path -o "out/airbridge-r5-ios$name"
done
python3 verify_r5.py out
for f in out/libAirBridgeCompat.dylib out/airbridge-r5-ios12 out/airbridge-r5-ios13; do
 codesign --force --sign - "$f"
 codesign --verify "$f"
done
(cd out; shasum -a 256 libAirBridgeCompat.dylib airbridge-r5-ios12 airbridge-r5-ios13 > SHA256SUMS.txt)
