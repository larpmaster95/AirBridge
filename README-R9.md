# AirBridge R9 — integrated component validation

Target: iPad Air 1 (iPad4,1/A7), iOS 12.5.8, Darwin 18.7.0.
Reference donor: iPadOS 13.1. This is an original standalone test suite
and offline staging verifier, not a firmware installer.

## Physical evidence retained

- R6: 30 assertions passed on each deployment target.
- R7: 35 assertions passed per visible result, including the complete
  iOS 13.1-target transcript.
- R8: one 36/36 baseline result is visible; the deployment header is
  cropped. The independent direct audit shows 5/5 controls passed and
  28/28 candidate lookups not found, no indeterminate results.
- The supplied stack report (observed-stack-report.json) records Apple
  Clang 17.0.0. The iOS 12 target imports no stack helper for the six
  sampled frame sizes. The iOS 13.1 target references it for the sampled
  4096, 8192, 16384, 32768, 65536-byte frames, not 512 bytes.

None of these observations establishes a working full donor userspace.

## R9 single-process runtime test

Each executable statically links the seven app-local functions from R6/R7
and runs the three earlier test components in the same process:
- R6: 30 Objective-C and time assertions
- R7: 35 XPC assertions
- R8: 36 public-interface baseline assertions
- R9: 11 additional cross-component assertions: UTC timestamp, Foundation
  object identity and data, local XPC object and type, byte roundtrip.
- R9: 6 bounded original C stack-frame assertions.

118 assertions per successful native run; 236 across both builds if both
pass. The old assertion bodies are unchanged. A build-time adapter renames
the component entry points and removes their individual stdout-buffer
configuration; the new main controls buffering. It runs each once.

The bounded stack functions are compiled for iOS 12.0 with normal compiler
protections. This design follows the reported matrix for original source
code only, not the helper ABI for donor binaries. The workflow refuses
an unresolved stack-helper import; R9 does not implement the private
stack helper, modify a kernel, or disable any stack protection.

## Build and iPad testing

Place the source in your existing repository root. Run the manual
**AirBridge R9 integrated component tests** workflow.
It has a Windows offline-check job and macOS ARM64 build job.
Only use the native artifact after both jobs report success.
Download `airbridge-r9-arm64`. Prepare the two standalone original
test executables using the same preparation as the previous milestones.

```sh
./airbridge-r9-ios12
./airbridge-r9-ios13
```

Each successful run ends with:
```text
R9_RESULT PASS stages=3/3 integration_tests=17 failures=0
```

There are also three earlier per-stage RESULT lines. Preserve the full
output if a stage fails. The old R6/R7/R8 standalone regressions are
rebuilt and included in the artifact, plus observations and symbol lists.
No need to rerun those separate executables if the integrated tests pass.

## Windows-friendly offline stage check

Python 3.9+; standard library only. Run on a separate existing offline
staging directory (not the host OS root or the iPad's active system).
The tool inventories paths and hashes regular files using SHA-256, records
symlink targets without opening them, flags case/Unicode collisions and
unsupported reparse/special entries, and tracks expected separate paths.

In PowerShell:
```powershell
python stagecheck.py scan .\offline-root --output .\stage-manifest.json
python stagecheck.py verify .\offline-root --manifest .\stage-manifest.json
```

The manifest must be outside the input tree; scan does not overwrite an
existing manifest. Verification reports added, removed and changed entries
and exits 2 on differences. Use a stable, trusted offline tree; this is
not a concurrent or adversarial-filesystem scanner. It does not preserve
or verify Unix ownership, permissions, extended attributes, APFS metadata,
hard-link identity, code signatures, cache binding or hardware compatibility.
The snapshot is not a bootability test, and the boot gate remains BLOCKED.
The Windows CI job runs the new offline Python tests; symlink or case
collision tests may be skipped where the underlying filesystem lacks them.

## R10 direction

R9 prepares existing original components and offline verification for a
future experimental staging-image builder. It deliberately does not
build or install an unsigned boot image or establish an alternate boot
procedure. 22 of the 28 runtime import candidates remain unresolved
even after six candidate behaviors were tested locally, plus other
framework and kernel dependencies. No system libraries need replacement.

## Local validation

74 Python tests pass on Linux, portable bounded C stack-frame tests pass,
previous C sources compile, the Windows-oriented snapshot CLI was locally
exercised (match and changed-content rejection), shell syntax and ZIP
integrity pass. Apple-specific compilation, Windows CI, and actual
integrated iPad results remain pending.
