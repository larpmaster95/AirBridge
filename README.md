# AirBridge R6 — application-local ABI compatibility experiment

Target: iPad Air 1 (iPad4,1, Apple A7), iOS 12.5.8 / Darwin 18.7.0.
Reference donor: iPadOS 13.1. This is **not** a firmware installer, a kernel port
or a replacement userspace. All tests are standalone programs compiled from
original source. Nothing is installed into system directories.

## What changed from R5.1

R5.1 was observed completing all six tests in both deployment configurations
on the target device. R6 retains its original UTC fallback and expands the
ordinary Objective-C message fallback from one to five helpers.

| Mach-O symbol | Application-local behavior |
| --- | --- |
| _timespec_get | C11 UTC time via clock_gettime |
| _objc_opt_class | ordinary class message |
| _objc_opt_isKindOfClass | ordinary isKindOfClass: message |
| _objc_opt_new | ordinary +new message, retained result under MRC |
| _objc_opt_respondsToSelector | ordinary respondsToSelector: message |
| _objc_opt_self | ordinary self message |

The five Objective-C names are actual direct imports in the previously
audited donor SpringBoard framework. The implementation is a semantic
fallback hypothesis, not a byte-for-byte reimplementation of the proprietary
runtime. It does not implement private fast paths or guarantee equivalence for
every receiver or compiler/ARC convention.

## Build

Use a fresh repository or place these files at the root of the AirBridge
repository. The included GitHub Actions workflow **AirBridge R6 native bridge**
is manually dispatched on macos-15. Use Run workflow. Download the
`airbridge-r6-arm64` artifact after successful build.

Outputs:
- `airbridge-r6-ios12`: standalone ARM64 test, deployment target 12.0.
- `airbridge-r6-ios13`: same test, deployment target 13.1.
- `airbridge-r6-audit`: independent, read-only runtime symbol audit.
- Symbol listings, consumer object imports, SHA256SUMS.txt and JSON metadata.

The build uses static link-time definitions, not a separate compatibility
dylib. It validates the Mach-O CPU and minimum OS, checks six defined bridge
symbols and verifies no matching undefined bridge names. The audit executable
must contain none of those definitions. Build-time ad-hoc signature checks are
not proof of on-device acceptance.

## Test on the iPad

Copy only the three executables to the usual experiment directory. Use the
same known-working local test-binary preparation as R5.1; no new entitlements
or changes to device trust settings are needed for this experiment design.

Run from that directory:
```sh
./airbridge-r6-ios12
./airbridge-r6-ios13
./airbridge-r6-audit
```

The two native tests have 30 assertions each: UTC handling; nil, class and
instance behavior; inheritance; deliberate overrides; retained +new results;
and ordinary compiler-generated messages. An actual successful run must end
with `RESULT PASS tests=30 failures=0`. Read the reported OS and deployment
version, not just the final line. If a test fails, preserve its full output.

The separate audit checks 28 distinct provider/symbol pairs (24 actual R4
launchd strong-missing candidates and 5 R5 SpringBoard Objective-C imports,
with one overlap), plus two controls. The candidates are looked up, never
executed. The results distinguish provider visibility, default namespace
visibility, non-detection, and unavailable provider. The audit is independent
of the compatibility executables, preventing their local definitions from
contaminating the result. It does not modify system libraries.

A missing name is not a failed audit; the controls must work. A name present
does not establish correct ABI or behavior. A provider not listed in a cache
can still exist as a separate file. Both original reports were based on
classic nlist metadata, not exhaustive bind/closure resolution.

## Validation and limits

Local Linux validation: 36 Python tests pass; portable UTC C test passes;
audit C file builds with strict compiler warnings; shell syntax checks pass.
Apple-specific build and physical-device results are still pending. No
native ARM64 binary is included in this source archive.

R4 found 24 strong missing import candidates in launchd. R5 found 63 of
682 paths in the donor SpringBoard framework dependency graph absent from
the target cache inventory, including 16 direct strong dependency paths.
This release supplies only the six application-local behaviors above.
It neither resolves the rest of the imports nor implements missing kernel,
Mach IPC, XPC, device drivers, shared cache, or SpringBoard services.
Never replace boot components or system files using the output.
