#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p work out
if [[ "${1:-}" == "--offline" ]]; then
    test -f work/libiconv/libiconv/lib/iconv.c
    python3 prepare.py work --offline
else
    python3 prepare.py work
fi
# Separate symbol names keep all comparisons in the app and avoid changing
# how any system library resolves its own iconv calls.
defs=(-Diconv=ab13_iconv -Diconv_open=ab13_iconv_open -Diconv_close=ab13_iconv_close
      -Diconvctl=ab13_iconvctl -Diconvlist=ab13_iconvlist -Dlocale_charset=ab13_locale_charset
      -Diconv_canonicalize=ab13_iconv_canonicalize -D_libiconv_version=ab13_version)
for platform in host iphoneos iphonesimulator; do
  sdk=macosx
  args=()
  case "$platform" in
    iphoneos) sdk=iphoneos; args=(-target arm64-apple-ios12.0);;
    iphonesimulator) sdk=iphonesimulator; args=(-target "$(uname -m)-apple-ios15.0-simulator");;
  esac
  args+=(-isysroot "$(xcrun --sdk "$sdk" --show-sdk-path)" -O2 -fvisibility=hidden)
  obj=work/$platform
  mkdir -p "$obj"
  cc=(xcrun --sdk "$sdk" clang "${args[@]}" -std=gnu11 -Iwork/libiconv/libiconv/include "${defs[@]}")
  cpp=(xcrun --sdk "$sdk" clang++ "${args[@]}" -std=c++17 -Iwork/include -Iwork/web -fno-exceptions -fno-rtti)
  "${cc[@]}" -Wno-deprecated-declarations -Wno-incompatible-pointer-types -c work/libiconv/libiconv/lib/iconv.c -o "$obj/iconv.o"
  "${cc[@]}" -c Convert.c -o "$obj/convert.o"
  "${cpp[@]}" -c work/web/HTMLEntitySearch.cpp -o "$obj/web.o"
  "${cpp[@]}" -c work/table.cpp -o "$obj/table.o"
  "${cpp[@]}" -c Search.cpp -o "$obj/search.o"
  xcrun --sdk "$sdk" libtool -static -o "$obj/libAirBridge13.a" "$obj"/{iconv,convert,web,table,search}.o
  if [ "$platform" = host ]; then
      "${cc[@]}" -c main.c -o "$obj/main.o"
      "${cpp[@]}" "$obj/main.o" "$obj/libAirBridge13.a" -o "$obj/run"
      python3 check.py "$obj/run" work/web | tee out/macos-results.json
      # Test the converter with an independent set of byte-level expectations.
      "${cc[@]}" -fvisibility=default -dynamiclib Convert.c "$obj/iconv.o" -o "$obj/check_host.dylib"
      python3 check_encoding.py "$obj/check_host.dylib" | tee out/encoding-results.json
  fi
done
cp work/iphoneos/libAirBridge13.a Port.h sources.json out/
# Supply the exact library source, its notices, and the complete relinking inputs.
if [[ "${1:-}" == "--offline" ]]; then
    tar -czf out/libiconv-59-source.tar.gz -C work libiconv
else
    git -C work/libiconv archive --format=tar.gz --prefix=libiconv/ -o "$PWD/out/libiconv-59-source.tar.gz" HEAD
fi
cp work/libiconv/libiconv/COPYING.LIB out/COPYING.LIB
cp -R work/web out/WebCore-source
mkdir -p out/rebuild
cp ./*.py ./*.sh ./*.c ./*.cpp ./*.h ./*.json out/rebuild/
