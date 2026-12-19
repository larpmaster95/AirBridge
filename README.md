# AirBridge R8 — ABI investigation

Target: iPad Air 1, iPad4,1 / A7, iOS 12.5.8 / Darwin 18.7.0.
Reference donor: iPadOS 13.1. This is an original diagnostic suite, not a
firmware installer or a full userspace compatibility layer.

## Previous results

R6: 60 native assertions passed (30 per deployment target).
R7: both visible result lines report 35/35 assertions passed, including the
complete iOS 13.1-target run. The first run's command header is cropped.
The seven app-local candidate implementations remain unchanged, covering
six of the 28 audit candidates plus timespec_get outside that set. None
of these definitions are installed in Apple's system libraries.

## R8 direct provider map

R4 donor-resolution metadata and R5 SpringBoard imports, cross-checked
against R2 library exports for the extra ObjC names, identify declarations
for 28 unique candidates:

| Declaring library | Candidate count |
| --- | ---: |
| libxpc.dylib | 11 |
| libsystem_kernel.dylib | 9 |
| libobjc.A.dylib | 5 |
| libsystem_darwin.dylib | 2 |
| libcompiler_rt.dylib | 1 |

The controls are actual target declaration names from the earlier R4 report.
R8 tests the direct provider using RTLD_FIRST, with independent default
namespace lookup. It does not call any of those symbols. A failed control
makes that provider's absence results indeterminate; it is not treated as
proof of absence. The declaring library is not necessarily the terminal
definition in every re-export chain. See provider_map.json for provenance.

## R8 baseline

36 assertions in each standalone native executable:
- page size and private anonymous mappings, read-only and writable state,
  content preservation, unmapping;
- ordinary nonblocking pipe behavior, poll, read, write and EOF;
- local unnamed UNIX-domain socket pair with a short in-process message;
- thread creation and join;
- public spawn attribute and file-action initialization and destruction
  (no process spawned and no identity changed);
- monotonic clock behavior.

All resources are temporary and owned by the current process. No external
network service is contacted. These are baseline tests for public APIs.
They do not implement or establish private kernel/IPC compatibility.

## ARM64 compiler matrix

For iOS 12.0 and 13.1 deployment targets the same compile-only source is
built at six stack-frame sizes (512, 4096, 8192, 16384, 32768, 65536 bytes).
The workflow inspects undefined symbol names and saves assembly/disassembly
and the compiler version. The original observer is intentionally unresolved
and these objects are never linked or executed. No stack-probing helper
is supplied. The matrix measures compiler output, not the donor's actual
helper ABI or the hardware's stack behavior.

## Build

Copy source to the existing repository root. Run manual GitHub Actions
workflow **AirBridge R8 ABI investigation**. Only use the success artifact
`airbridge-r8-arm64`. Failure artifacts contain diagnostics, not executables.

The workflow builds the previous R6/R7 regression programs as well as R8.
Their source and behavior are preserved; R8 executables are checked for
plain ARM64, expected minimum OS, no missing candidate imports or local
candidate definitions, and no separate AirBridge dylib.

## Run on iPad

Prepare the three standalone test binaries using the same known-working
process as R6/R7. Run:
```sh
./airbridge-r8-ios12
./airbridge-r8-ios13
./airbridge-r8-audit
```

Expected baseline ending (each):
```text
RESULT PASS tests=36 failures=0
```
The direct audit has 28 unique candidates and five provider controls.
Preserve the actual counts and all CONTROL lines, including partial audit
results. Missing candidates are expected; the report must distinguish
not found from indeterminate. Do not expect the baseline to remove the
private import gaps.

Please retain stack-report.json from the build artifact; it contains the
12 compiler observations. It is required to interpret compiler behavior
in the next stage. Do not copy stack/ assembly files onto the iPad.

## Status and limits

Local Linux: 65 Python tests pass; 36/36 public-interface baseline tests
pass; direct audit C and all six frame sources compile with strict warnings;
shell syntax and archive checked. Mac and iPad R8 tests remain pending.
The physical R7 results are recorded separately as observations, not
cryptographic attestation. Six audited candidates are locally tested;
22 remain unresolved outside this narrow test environment. R8 supplies no
new missing-symbol implementations.

The future R9 component-test and R10 offline image-staging plan depends on
real dependencies and ABI evidence. A complete boot of an iPadOS 13 userspace
on the iOS 12 kernel is still unverified. The preflight boot gate remains
BLOCKED. No system files, firmware trust state, or boot chain are modified.
