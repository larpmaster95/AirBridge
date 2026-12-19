# AirBridge R5 — two-symbol ABI bridge and SpringBoard dependency audit

Target remains original iPad Air (iPad4,1), Apple A7, iOS 12.5.8 (16H88).
Donor remains iPad Air 2 Wi-Fi, iPadOS 13.1 (17A844).

## Evidence from R4
* launchd: 469 classic direct imports; 445 declared in both caches; 24 strong missing-declaration candidates.
* SpringBoard executable: two imports; one is SBSystemAppMain from a framework not listed in the target cache.
* dyld: no classic nlist imports found. This is not evidence that it can run on the older kernel.
* objc_opt_class is an actual donor-only launchd import. R5 tests ordinary class-message semantics using the older objc_msgSend interface.
* Most other launchd candidates involve spawn attributes, Mach ports, XPC, memory accounting or stack probing. They must not be replaced with guessed values or unconditional success.

## Experiment A — app-local compatibility library
Builds an original libAirBridgeCompat.dylib exporting exactly the requested Mach-O names _timespec_get and _objc_opt_class. The clock implementation uses the existing POSIX wall clock. The Objective-C implementation sends the ordinary class message with the original runtime, rather than trying to duplicate optimized private object layouts. It is a limited semantic fallback, not a complete Objective-C runtime backport.

Two original test consumers explicitly link to the local library:
- airbridge-r5-ios12 (minimum iOS 12.0)
- airbridge-r5-ios13 (minimum iOS 13.1)

The build verifies plain ARM64, exact minimum versions and that both imported symbols are actually attributed to the local dylib, not the SDK's newer system libraries. The binaries use an executable-relative rpath, and the link requests legacy non-chained fixups. The iOS 13.1 executable is our own test code, **not** an Apple donor executable or genuine iPadOS 13. Passing the test would demonstrate a limited app-local ABI bridge, not compatibility of arbitrary iOS 13 binaries.

### Build
Extract the files into the root of your existing GitHub repository, including .github.
Run **AirBridge R5 app-local ABI bridge**. Download the airbridge-r5-native artifact. Extract all three binaries to the same new writable directory on the iPad, e.g. ~/Documents/AirBridge-R5. Keep them together and don't install a library into any system location.

### Test with your existing Chimera setup
Reuse the ent.plist previously used with the successful R3 executable (located at ~/Documents/ent.plist). From the directory containing the three new test binaries:
```sh
ldid -S libAirBridgeCompat.dylib
ldid -S"$HOME/Documents/ent.plist" airbridge-r5-ios12
ldid -S"$HOME/Documents/ent.plist" airbridge-r5-ios13
chmod +x airbridge-r5-ios12 airbridge-r5-ios13
./airbridge-r5-ios12
./airbridge-r5-ios13
```
Only sign these locally built research files. The executable entitlement configuration permits broader access than a normal application; don't use it on unrelated files. No sudo, library injection, system settings or firmware modification is required. If a binary is rejected, record the output and stop; do not make further security changes. If both run, the output tests UTC time, unsupported time base, nil/class/instance Objective-C receivers, and overridden class behavior.

## Experiment B — actual SpringBoard framework graph
Run **AirBridge R5 SpringBoard framework audit** separately. It downloads just the original donor IPSW, verifies its SHA-256, extracts the ARM64 cache, and maps the strong/re-export dependency closure rooted in SpringBoard.framework. Weak dependencies are preserved as edges without being treated as required. The comparison uses the 1413 target cache paths from your R2 report, so it does not download the target again. The root's classic undefined symbols are inspected if the cache retains them. It reports paths and symbol metadata only, not firmware binaries.

Download **airbridge-r5-framework** and send it back. A cache path not listed is not proof that the library is absent from the filesystem. The graph does not resolve platform/dylib ABI semantics, Objective-C metadata, or actual runtime binding.

## Tests and limitations
31 Python unit tests and the portable C UTC fallback test passed locally. The iOS cross-build, Objective-C behavior, native library loading, and live donor framework graph have not been tested yet. No iOS system binaries have been run on the iPad.
