# AirBridge R2 — firmware ABI audit
An experimental research tool for the original iPad Air. **Not a port, kernel patch, jailbreak, or installer.** No system files on your iPad are modified. No Apple firmware binaries are included.

## Confirmed from the R1 report
- iPad4,1 / J71AP; ARM64 Apple A7; iOS 12.5.8 (16H88).
- Darwin 18.7.0; XNU 4903.272.5; ARM64_S5L8960X.
- 1021313024 bytes RAM (reported by OS), 16384-byte userspace pages.
- 1267187712-byte plain ARM64 dyld cache; ARM64e cache not present.
- otool and nm installed; Python and clang absent on the iPad.

Initial donor candidate: iPad Air 2 Wi-Fi, iPad5,3, iPadOS 13.1 (17A844). The donor is archive-only, never flash it. Apple documents 16 KB virtual pages on A7 and A8 in later releases, but the physical page size and kernel ABI must not be inferred from this alone.

## Recommended: run the GitHub Actions comparison
1. Extract this archive. Put the *contents* of AirBridge-R2 into a new private GitHub repository (including hidden .github directory).
2. In Actions, select **AirBridge R2 firmware audit**, then Run workflow.
3. After it finishes, download **airbridge-r2-metadata**. Send the metadata ZIP back for analysis. No Apple firmware is uploaded.
4. If it fails, send the exact Actions log. Extraction depends on the current ipsw utility, the Apple CDN, free runner disk space and firmware DMG handling. This workflow is not yet live-tested.

The workflow downloads the two public Apple IPSWs sequentially, verifies known SHA-256 digests, extracts plain ARM64 dyld caches with the documented ipsw CLI, scans 17 core library paths and saves JSON only. It deletes each temporary firmware/cache after use. Downloads total several GB on the runner, not on your iPad. The tool uses current Homebrew ipsw; this dependency may change.

## Optional: target-side metadata
Copy ipad_r2.sh to your iPad and, from its directory in your terminal, run:
```sh
sh ipad_r2.sh > airbridge-target.txt
```
Review the file and share it if desired. This reads headers, dependencies and undefined symbol names from dyld, launchd and SpringBoard using existing otool/nm, without executing any of those binaries or requiring root/clang/Python. Missing or stripped symbols may be normal. The report may be long; send the text file rather than photos.

## Local offline mode (Python 3.9+)
If you already have extracted and legally obtained legacy plain ARM64 cache files on your computer:
```sh
python3 cacheabi.py scan /path/to/target/dyld_shared_cache_arm64 > target.json
python3 cacheabi.py scan /path/to/donor/dyld_shared_cache_arm64 > donor.json
python3 cacheabi.py compare target.json donor.json > compatibility.json
```
The parser checks legacy mappings, LC_DYLD_INFO(_ONLY) or LC_DYLD_EXPORTS_TRIE and export-trie nodes. Each library result records whether it was found, parsed or unsupported. Exports include terminal names, not re-export resolution or signatures. A donor-only symbol is a candidate for investigation, not a confirmed missing syscall or required compatibility shim. Only matching successfully parsed paths are compared. ABI changes, private IPC, Mach messages, hardware driver interactions and ARM64 instruction compatibility remain unresolved.

Older R1 IPSW/Mach-O/cache inventory commands remain available in airbridge.py. Run `python3 -m unittest -v` on the computer.

## Sources
- https://ipsw.me/download/iPad4,1/16H88/
- https://www.ipsw.io/download/iPad5,3/17A844
- https://developer.apple.com/library/archive/documentation/Performance/Conceptual/ManagingMemory/Articles/AboutMemory.html
- https://blacktop.github.io/ipsw/docs/guides/extract/
- https://github.com/apple-oss-distributions/dyld/blob/main/include/mach-o/dyld_cache_format.h
