# AirBridge R7.1 — XPC identity experiment and offline preflight

R7.1 hotfix: normalize the staging root before checking path containment.
Adds a regression test for aliased temporary directories and outside-root links.
The R7 native executable names and behavior are unchanged.

Target: iPad Air 1 (iPad4,1, A7), iOS 12.5.8 / Darwin 18.7.0.
Donor analysis: iPadOS 13.1. R7 is an original standalone compatibility
experiment, **not** an iPadOS installer, kernel port, or alternate boot image.

## Confirmed baseline

Your physical-device R6 screenshots showed both deployment targets passing
30/30 assertions (60 total). The independent audit found none of the 28
donor candidates in the tested provider/default namespaces, and both
controls passed. Five of those candidates have R6 app-local fallbacks; the
sixth working fallback, timespec_get, is outside that particular 28-symbol
audit. See r6-observation.json, a transcription of your results.

## New in R7

### XPC type-name experiment

The audited donor launchd imports xpc_type_get_name. Apple's documented
identity API uses opaque type pointers; the name API returns an immutable
type description. R7 compares actual type identities without reading
private XPC object structures. It covers eleven ordinary XPC types:
null, bool, int64, uint64, double, date, data, string, UUID, array,
dictionary.

The GitHub Actions macOS host first measures the native labels from its
existing XPC runtime. The generated header is validated, then a separate
host test constructs real objects and compares each name against the
native reference. Only after that succeeds is the same mapping compiled
into the independent iOS 12.0 and iOS 13.1 executables. Those executables
export the local Mach-O label _xpc_type_get_name and test it with real local
objects. No service connections or outgoing IPC messages are created.
Unknown types return NULL as an intentionally limited local behavior;
native behavior for unknown types is not claimed. Device tests do not
establish exact iPadOS 13.1 labels or coverage of other XPC types.

References:
- https://developer.apple.com/documentation/xpc/xpc_type_get_name(_:)?language=objc
- https://developer.apple.com/documentation/xpc/xpc_get_type(_:)?language=objc

### Compiler stack-probe investigation

Both deployment targets compile the same original small and large stack
frame functions into objects. CI records their undefined symbols, assembly
and disassembly (stack/). No object is linked into a target executable.
No dummy __chkstk_darwin implementation is supplied: stack probing is
compiler-ABI-sensitive and a false success could compromise correctness.

Reference: upstream LLVM discussion, "AArch64 Accept __chkstk_darwin stack
probes on Darwin" (https://lists.llvm.org/pipermail/llvm-commits/Week-of-Mon-20260720/1984589.html).

### Offline image preflight

The 28 actual previous candidates are classified into:
- 5 Objective-C fast-message helpers (R6 app-local tests passed)
- 1 XPC type-name helper (R7 experiment, target tests pending)
- 1 compiler stack ABI (compile-only investigation)
- 5 launch metadata names
- 2 environment variant names
- 9 process/kernel interface names
- 5 other XPC names

The last four categories remain unresolved: names alone do not establish
function signatures, data semantics or behavior. The preflight incorporates
actual R5 graph metadata (682 paths, 63 absent from target cache inventory,
16 direct strong dependency paths absent from that inventory).

Run locally with Python 3.9+:
```sh
python3 preflight.py
python3 preflight.py --json
```

For a separate, existing offline staging directory, optionally inspect path
inventory and selected Mach-O headers without executing its files:
```sh
python3 preflight.py --staging-root ./offline-root
```
It never writes to the tree, runs donor executables, or follows symlinks
outside the supplied tree. A framework not separately found may be cached;
a separate file is not proof of compatibility. The command returns 0 when
the report was produced, not when boot readiness was reached. Add
`--require-ready` to explicitly fail the build gate (currently always
BLOCKED). It cannot establish that a real device will boot or verify any
firmware trust state.

## Build and test

Copy this source archive into the AirBridge repository root and run the
**AirBridge R7 XPC and image preflight** manual GitHub Actions workflow.
Use the `airbridge-r7-arm64` artifact ONLY when the workflow is successful.
If it fails, download diagnostic text artifact instead and preserve logs.

Two new standalone native test executables:
- airbridge-r7-ios12
- airbridge-r7-ios13

Use the same known-working local test-binary preparation as R6. Run the
two from your existing experiment directory:
```sh
./airbridge-r7-ios12
./airbridge-r7-ios13
```
Expected successful target test output: RESULT PASS tests=35 failures=0.
The artifact also includes the unchanged R6 regression tests in regression/.
The reference log contains 46 assertions (35 local plus 11 native matches).
Check reference-types.tsv for the names actually measured by CI. Preserve
complete device output even if a setup step fails. Optionally record both
transcripts to a host and run:
```sh
python3 preflight.py --ios12-log ios12.txt --ios13-log ios13.txt
```
This recognizes complete transcripts, not cryptographic attestation. Even two
passing transcripts do not release the boot gate.

## Road to a future image builder

R8/R9 should investigate remaining ABI and dependency gaps, preserve the
verified tests, and develop isolated compatibility checks. R10 is a proposed
offline experimental image/staging builder, not a promised working firmware.
Test before installing: verify source manifests, target architecture,
dependency completeness, API and ABI behavior, and run the standalone
components without changing system files. A hardware boot of a complete
userspace is a separate unsolved milestone; no unsigned boot path or safe
temporary full-system boot procedure has been established. Do not use any
R7 files to replace launchd, dyld, the kernel, or system frameworks.

## Local checks performed

53 Python unit tests pass (including R6 regressions, candidate accounting,
reference labels and preflight), portable C identity-map tests pass with
default and generated synthetic labels, previous C UTC regression passes,
C sources compile with strict warnings on Linux, shell syntax passes.
Current macOS and iPad tests remain pending; no Apple native binaries or
donor firmware files are packaged in this source archive.
