#!/bin/sh
# Runs existing read-only tools, no donor code or root.
export LC_ALL=C
PATH=/usr/bin:/bin:/usr/sbin:/sbin:$PATH
export PATH
printf '%s\n' 'AirBridge R2 — target metadata'
uname -srvm
for k in hw.machine hw.model hw.cputype hw.cpusubtype hw.pagesize kern.osversion; do sysctl "$k" 2>/dev/null || true; done
for p in /usr/lib/dyld /sbin/launchd /System/Library/CoreServices/SpringBoard.app/SpringBoard; do
  printf '\n=== %s ===\n' "$p"
  if [ ! -r "$p" ]; then printf '%s\n' 'Unavailable'; continue; fi
  printf '%s\n' '-- Mach-O header --'; otool -hv "$p" 2>&1 || true
  printf '%s\n' '-- dependencies --'; otool -L "$p" 2>&1 || true
  printf '%s\n' '-- undefined symbols --'; nm -u "$p" 2>&1 || true
done
printf '\n%s\n' '=== End ==='
