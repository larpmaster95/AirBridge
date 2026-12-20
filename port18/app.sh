#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
cp -R ./*.m ./*.mm ./*.storyboard ./*.md out/rebuild/
for platform in iphoneos iphonesimulator; do
    base=work/$platform
    app="$base/Payload/AirBridge.app"
    sdk="$(xcrun --sdk "$platform" --show-sdk-path)"
    target="arm64-apple-ios12.0"
    if [ "$platform" = iphonesimulator ];then target="$(uname -m)-apple-ios15.0-simulator";fi
    python3 bundle.py "$app" "$platform"
    xcrun ibtool --compile "$app/LaunchScreen.storyboardc" LaunchScreen.storyboard --target-device ipad --minimum-deployment-target 12.0 --errors --warnings
    common=(-isysroot "$sdk" -target "$target" -O2 -Wall -fobjc-arc -Wno-deprecated-declarations -Werror=unguarded-availability-new)
    xcrun --sdk "$platform" clang++ "${common[@]}" -fblocks -std=c++17 -fvisibility=hidden -Iwork/include -Iwork/web -c Appearance.mm -o "$base/appearance.o"
    xcrun --sdk "$platform" clang "${common[@]}" -fblocks App.m Graphics.m "$base/appearance.o" "$base/libAirBridge13.a" -lc++ -framework UIKit -framework QuartzCore -framework CoreGraphics -framework Metal -framework Foundation -framework CoreFoundation -o "$app/AirBridge"
    if [ "$platform" = iphoneos ]; then
        if codesign -d "$app/AirBridge" >/dev/null 2>&1;then codesign --remove-signature "$app/AirBridge";fi
        xcrun --sdk iphoneos clang -isysroot "$sdk" -target "$target" -O2 main.c "$base/libAirBridge13.a" -lc++ -o out/airbridge-r18
        if codesign -d out/airbridge-r18 >/dev/null 2>&1;then codesign --remove-signature out/airbridge-r18;fi
        python3 verify.py
        xcrun nm "$app/AirBridge" > work/names.txt
        grep -E ' [Tt] _ab13_iconv_open$' work/names.txt
        grep -E ' [Tt] .*HTMLEntitySearch.*advance' work/names.txt
        grep -E ' [Tt] .*LocalCurrentTraitCollection' work/names.txt
        xcrun otool -L "$app/AirBridge" > out/device-libraries.txt
        if grep -q libiconv out/device-libraries.txt; then echo "Unexpected dynamic iconv dependency"; exit 1; fi
        (cd "$base" && /usr/bin/zip -qr ../../out/AirBridge-R18-unsigned.ipa Payload)
    else
        codesign --force --sign - --timestamp=none "$app"
    fi
done
