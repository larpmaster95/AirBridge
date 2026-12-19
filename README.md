# AirBridge R3 — native runtime compatibility probe

Target: iPad4,1 (J71AP, A7), iOS 12.5.8 / 16H88, Darwin 18.7.0.
Donor: iPad5,3, iPadOS 13.1 / 17A844.

This release is based on the real R2 firmware metadata. It is not a firmware, jailbreak, system patch, or bootable port. No proprietary firmware binaries are included. It does not replace or inject into any system process.

## R2 findings
- Target cache: 1413 image paths. Donor cache: 1730.
- 1310 shared paths; 420 donor-only; 103 target-only.
- 15 compared libraries: 15348 shared export names, 1689 donor-only, 403 target-only (counts of library/name pairs).
- 61 donor-only names in libsystem_kernel.dylib. These are exported functions, not a measured count of new kernel syscalls.
- Many are private Mach interfaces, networking or process/memory-management interfaces. Do not implement them as unconditional success or substitute guessed ABI.
- UIKit had no direct export trie in both reports, and one IOKit alias was absent. Neither is evidence of incompatibility.
- Candidate library set: kernel, libc, pthread, platform, dyld, dispatch and objc. 133 donor-only lookups plus 9 shared positive controls.

## Build the native probe
1. Copy the files and the hidden .github directory to the root of your existing AirBridge GitHub repository, preserving older workflows if wanted.
2. Select Actions > AirBridge R3 native probe > Run workflow.
3. Download the airbridge-r3-arm64 artifact and extract it.

The workflow builds a plain ARM64 Mach-O with iOS 12.0 minimum deployment, checks the minimum OS and architecture, and applies an ordinary ad-hoc signature without special entitlements. This is not an App Store package. An existing jailbroken environment may or may not permit executing it. If your environment rejects it, stop and send the exact error; do not change device trust or security settings solely for this probe.

## Run on the iPad
Transfer only the airbridge-r3 executable from the build artifact to a normal user-writable directory on your iPad, using your usual transfer method. Do not put it in /System, /usr or other system directories. Open your terminal in that directory:
```sh
chmod +x airbridge-r3
./airbridge-r3 --self-test
./airbridge-r3 > airbridge-r3-result.txt
```
The first run verifies the app-local time fallback. The second reports runtime symbol lookup results from the *existing* libraries, without calling the unknown/private interfaces. It uses dlopen/dlsym and positive controls, and distinguishes an unavailable library from a missing symbol. Shared controls may still fail when symbol resolution or re-exports differ. It never prints memory addresses, device identifiers, account data, or personal files. Running it as the ordinary terminal user is sufficient. Review the output and send it back. The optional --verbose flag lists each symbol lookup.

## First compatibility implementation
compat.c contains ab_timespec_get: an app-local UTC C11-style clock helper using clock_gettime(CLOCK_REALTIME), already present in the iOS 12 cache. It returns the requested supported base on success and zero on unsupported base or failure. This is a genuine small fallback for one donor-only libc export; it is deliberately namespaced rather than overriding Apple's libc. The host self-test checks valid time/nanoseconds and invalid inputs. It cannot fix arbitrary iOS 13 apps yet, and it does not claim to implement any new kernel syscall.

## Reproducibility and limitations
candidates.h was generated from the supplied R2 artifact. To regenerate from your own original report:
```sh
python3 generate_candidates.py path/to/airbridge-r2-metadata.zip
```
The generator validates the exact device/build pair, matching caches, and consistency between the per-cache and comparison reports. An ordinary Linux host compile with strict warnings passed, as did the fallback self-test and unavailable-library reporting. The macOS iOS cross-build and A7 execution have not yet been run here. Dlsym visibility is not proof of behavioral compatibility. No iOS 13 donor binaries have been executed. We still need donor import/ABI and private IPC analysis before attempting a hybrid boot.
