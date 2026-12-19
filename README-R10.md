# AirBridge R10 — offline research image builder

R10 target: iPad Air 1 (iPad4,1, Apple A7), iOS 12.5.8 kernel,
iPadOS 13.1 reference. **The resulting ISO is not an iOS system image,
IPSW, APFS root filesystem, or bootable firmware.** It is a real
read-only ISO9660 evidence disk containing only original AirBridge
diagnostics and metadata.

The planned full iPadOS 13 userspace image is blocked by unresolved
dependencies: 22 of the 28 selected missing symbols lack tested local
behavior; the six tested candidates plus timespec_get are application-local
only. The prior graph also has 63 paths absent from the target cache
inventory, including 16 direct strong dependency paths. R9 build artifacts
were statically verified but no R9 physical device run was provided.

## Image contents

- ABR9_12.BIN, ABR9_13.BIN: original integrated R9 test binaries,
  unchanged from the supplied GitHub build.
- STATUS.JSN: build verification, dependency and boot-gate status.
- STACK.JSN, AUDIT.JSN, DEPS.JSN: prior compatibility evidence.
- README.TXT, MANIFEST.JSN: warning and SHA-256 file inventory.

No Apple OS binary, kernel, bootloader, signature bypass, or proprietary
firmware image is packaged. No flash, restore, jailbreak, or boot command
is implemented. The filesystem system area is empty and there is no boot
record. Do not flash this ISO to any device.

## Windows use

The included builder and verifier use Python 3.9+ standard library only.
If you have a local R9 artifact folder, containing the original
airbridge-r9-ios12, airbridge-r9-ios13 and SHA256SUMS.txt, run:

```powershell
python r10_builder.py build --artifact-dir .\airbridge-r9-arm64 --output .\AirBridge-R10-research.iso
python r10_builder.py verify .\AirBridge-R10-research.iso
```

If using the ready-made research ISO, only the second command is necessary.
The installer-free image can be mounted in Windows for inspecting files
(read-only). It is not intended to execute on Windows or boot an iPad.
All test binaries remain ARM64 iOS command-line programs. Keep your
existing device unchanged.

The optional read-only manifest inspector examines a local IPSW's
BuildManifest.plist only, without extracting or altering firmware:
```powershell
python r10_builder.py inspect-ipsw .\reference.ipsw
```
It reports whether iPad4,1 is listed, but does not establish bootability.
The earlier stagecheck.py tool remains available for offline directory
integrity and dependency-path checks.

## CI

Manual workflow **AirBridge R10 offline research image** runs portable
tests on Windows, rebuilds R9 on macOS and assembles a nonbootable research
ISO; a separate Windows job verifies the artifact. Do not mistake CI
success for an on-device boot test.

## Verification and limits

The builder checks both provided SHA256SUMS entries, parses Mach-O headers,
independently reads their symbol tables for seven actual implemented bridge
definitions and component entry points, and checks the audited missing
classic imports. It validates ISO structure and per-file digests.
The manifest is an integrity inventory, not cryptographic attestation
or a digital signature. It does not establish that a binary runs or that
any unsupported firmware can boot.

Local results: 85 Python tests passed; the real output ISO was recognized
by file(1), independently read with libarchive ISO9660 support and all
eight files matched byte-for-byte. A corrupted payload was rejected.
The physical R9 test and actual Windows CI run remain unverified.

Standards/platform reference:
- ECMA-119 / ISO9660: https://ecma-international.org/publications-and-standards/standards/ecma-119/
- Windows disk-image mounting: https://learn.microsoft.com/en-us/powershell/module/storage/mount-diskimage
