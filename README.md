# AirBridge R4 — Boot-component import audit

## Milestone: R3 ran on the actual device
- iPad4,1 / Darwin 18.7.0 / 16 KB userspace pages.
- APP_LOCAL_TIMESPEC_GET PASS, code 0.
- Seven library handles inspected, nine positive controls present.
- 133 donor-only lookups missing, zero unresolved, zero failed controls.
- Chimera-specific signing entitlements resolved the earlier SIGKILL; this does not make the donor OS bootable.

## What R4 does
R4 reads the original iPadOS 13.1 launchd, dyld and SpringBoard Mach-O metadata offline. It never launches those executables, flashes firmware, changes device settings, or copies Apple binaries into an artifact. It compares their classic undefined symbol tables against both the original donor and target ARM64 dyld caches, following LC_REEXPORT_DYLIB links. It differentiates weak imports, strong missing-declaration candidates, missing provider paths and uncertain results. The donor cache is used as a positive baseline to avoid labeling unresolved imports as blockers without evidence.

This is a more relevant prioritization than counting all newly introduced library symbols. It is not a full transitive import loader, and it does not implement Mach messages, system calls, hardware drivers, or private APIs. A missing or shared export name alone does not establish runtime compatibility. Export trie terminal re-exports are counted as declarations; aliases and runtime resolution are not fully checked. The parser currently reads classic nlist imports only, not dyld bind opcodes, chained fixups, or Objective-C runtime usage. A missing image in the cache might exist as a separate file. A stripped/no-symbol-table image cannot be audited using this method.

## GitHub Actions
1. Extract the archive and put its contents (including the hidden .github folder) at the root of your existing AirBridge repository. Keep old workflows if desired.
2. Actions > AirBridge R4 boot-component import audit > Run workflow.
3. Download the metadata-only artifact named airbridge-r4-import-metadata and return it for analysis. If extraction fails, send the log and any partial metadata artifact.

The workflow downloads the same exact verified iPad4,1 (16H88) and iPad5,3 (17A844) Apple IPSWs used in R2, one at a time, and deletes all intermediate firmware after inspection. It uses the documented ipsw CLI to extract the caches and selected donor files. Several gigabytes of downloads occur on the runner, not the iPad. Do not flash the donor IPSW. The exact R4 extraction command has not yet been exercised on a real runner.

## Local execution, for already extracted firmware
Python 3.9 or newer. No third-party Python packages.
```sh
python3 importaudit.py imports donor-extracted-root > donor-imports.json
python3 importaudit.py resolve donor/dyld_shared_cache_arm64 donor-imports.json > donor-resolution.json
python3 importaudit.py resolve target/dyld_shared_cache_arm64 donor-imports.json > target-resolution.json
python3 importaudit.py compare donor-resolution.json target-resolution.json > import-compatibility.json
```
Do not use donor files on the iPad. Only the JSON metadata is needed.

## Verification
30 synthetic unit tests passed locally; shell syntax passed. The complete live firmware extraction/import scan remains unverified. Earlier R2 cache extraction succeeded using the same downloads and cache command.

References:
- https://blacktop.github.io/ipsw/docs/cli/ipsw/extract/
- https://github.com/apple-oss-distributions/xnu/blob/main/EXTERNAL_HEADERS/mach-o/nlist.h
- https://github.com/apple-oss-distributions/dyld/blob/main/include/mach-o/dyld_cache_format.h
