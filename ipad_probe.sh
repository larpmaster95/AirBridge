#!/bin/sh
# AirBridge R1: read-only diagnostic report. No root required.
export LC_ALL=C
PATH=/usr/bin:/bin:/usr/sbin:/sbin:/var/jb/usr/bin:/var/jb/bin:$PATH
export PATH
printf '%s\n' 'AirBridge R1 device inventory' '--- OS ---'
uname -srvm 2>/dev/null || true
if command -v sw_vers >/dev/null 2>&1; then sw_vers; fi
p=/System/Library/CoreServices/SystemVersion.plist
if [ -r "$p" ]; then
  if command -v plutil >/dev/null 2>&1; then plutil -p "$p" 2>/dev/null || true; fi
fi
printf '\n%s\n' '--- Hardware (non-unique properties only) ---'
for k in hw.machine hw.model hw.cputype hw.cpusubtype hw.memsize hw.pagesize kern.osrelease kern.osversion; do
  if command -v sysctl >/dev/null 2>&1; then sysctl "$k" 2>/dev/null || true; fi
done
printf '\n%s\n' '--- Runtime and cache files ---'
for p in /usr/lib/dyld /sbin/launchd /usr/lib/system/libsystem_kernel.dylib /System/Library/Caches/com.apple.dyld/dyld_shared_cache_arm64 /System/Library/Caches/com.apple.dyld/dyld_shared_cache_arm64e; do
  if [ -e "$p" ]; then ls -ld "$p"; else printf 'Not separately present: %s\n' "$p"; fi
done
printf '\n%s\n' '--- Available tools ---'
for t in sysctl plutil file otool nm python3 clang; do
  command -v "$t" 2>/dev/null || printf '%s unavailable\n' "$t"
done
printf '\n%s\n' '--- End of read-only report ---'
