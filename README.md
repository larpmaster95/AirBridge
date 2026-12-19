# AirBridge R11 — local C library compatibility

Target: iPad Air 1 (iPad4,1), stock iOS 12.5.8 kernel and userland.
R9 physical test result is user-reported PASS for both targets. R10 ISO
integrity also passed on Windows; that ISO is not a bootable OS.

R11 adds an original application-local implementation of rpmatch, reported
as a donor-only export in the earlier C-library inventory. It uses the
current locale's regular expressions for affirmative/negative responses.
Return values are 1, 0 or -1. NULL returns -1 as a local extension; no
global locale is modified by the fallback. Concurrent global locale changes
are outside the tested contract. The host reference test keeps the fallback
under a different symbol name to ensure real independent comparisons.

## Build and test

Run manual GitHub Actions workflow **AirBridge R11 locale compatibility**.
It checks previous Python tests, runs host native comparisons, and builds
two original ARM64 executables, one targeted for iOS 12.0 and one for 13.1.
It verifies the minimum OS, CPU and local rpmatch definition.

From the artifact, run the original standalone executables using an
existing compatible development environment:

    ./airbridge-r11-ios12 --self-test
    ./airbridge-r11-ios13 --self-test

Expected on each: R11_RESULT PASS tests=21 failures=0.
Optional application demonstration:

    ./airbridge-r11-ios12 --classify yes

The host --reference test compares four locales if installed. Missing
locales are reported as SKIP, never silently counted as tests.

This does not replace or patch any system library. No real iPadOS 13
userspace, firmware, bootloader, or boot procedure is included. The 22
remaining selected launchd/SpringBoard dependencies remain unresolved.
The earlier 63 absent framework paths include 16 direct strong paths.
R11 is not a bootability milestone.
