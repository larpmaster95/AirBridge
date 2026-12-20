#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ -e build || -e dist ]]; then echo 'Please use a clean checkout.' >&2; exit 1; fi
if [[ -d /Applications/Xcode_16.4.app ]]; then
  export DEVELOPER_DIR=/Applications/Xcode_16.4.app/Contents/Developer
fi
xcodebuild -version
sdk="$(xcrun --sdk iphoneos --show-sdk-path)"
flags=(-isysroot "$sdk" -target arm64-apple-ios12.0 -Oz -fobjc-arc -fblocks -fvisibility=hidden -Wall -Werror=return-type -Werror=unguarded-availability-new -Wno-deprecated-declarations -Wl,-dead_strip)
base=(-framework UIKit -framework Foundation -framework QuartzCore -framework CoreFoundation -framework CoreGraphics)
python3 tools/pack.py prepare
app=build/Payload/AirDeck.app
xcrun ibtool --compile "$app/LaunchScreen.storyboardc" src/LaunchScreen.storyboard --target-device ipad --minimum-deployment-target 12.0 --errors --warnings
xcrun --sdk iphoneos clang "${flags[@]}" src/App.m src/Maps.m src/Files.m src/Photos.m src/Web.m "${base[@]}" -framework MapKit -framework CoreLocation -framework Photos -framework QuickLook -framework WebKit -o "$app/AirDeck"
if codesign --display "$app/AirDeck" >/dev/null 2>&1; then
  codesign --remove-signature "$app/AirDeck"
fi
plutil -lint "$app/Info.plist"
for feature in Shell Night; do
  src=src/Spring.m
  if [[ "$feature" == Night ]]; then src=src/Night.m; fi
  name="AirDeck$feature.dylib"
  xcrun --sdk iphoneos clang "${flags[@]}" -dynamiclib "$src" "${base[@]}" -install_name "/Library/MobileSubstrate/DynamicLibraries/$name" -o "build/$name"
  codesign --force --sign - --timestamp=none "build/$name"
  codesign --verify "build/$name"
done
python3 tools/verify.py
python3 tools/pack.py pack
(cd dist && shasum -a 256 -c SHA256SUMS.txt)
cp README.md dist/
