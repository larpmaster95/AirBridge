# AirBridge R14 for iPad Air Wi-Fi

This package prepares source volumes and checks the user-space side of an A7 graphics port. The target remains iPad4,1 (J71AP) with its own iOS 12.5.8 kernel and drivers. The intended userspace comes from iPadOS 13.1. An operational port has yet to be built. Keep the iPad on its existing installation. Nothing here should be restored or flashed to it.

## First run from Windows

Use the same AirBridge GitHub repository as before. Place the contents of this folder at its root, including the hidden .github directory. Run the manual **AirBridge R14 J71 graphics** workflow from Actions. It runs Windows tests and uses a macOS runner for the full firmware comparison. No iPad steps or local firmware downloads are needed for this route. It downloads several GB on the runner and uses GitHub Actions minutes.

The result archive **airbridge-r14-j71** contains only **j71-graphics.json** and **summary.md**. Check the three results, especially AGXMetalA7. Keep the JSON for the actual provider and import names. If the extraction step fails, the workflow log will identify the failure. A green workflow means the comparison ran. Only physical tests could establish whether graphics work.

The analysis takes the client image from iOS 12.5.8, compares imports against that baseline first, then checks the same names in the iPadOS 13.1 provider tree. The two source archives are checked by whole-file SHA-256, build, product, chip, board ID and OS volume name. The cache path lists must match the earlier R2 inventories. The standalone graphics command only checks the inventory fingerprints.

| Result | Interpretation |
|---|---|
| strong_differences | At least one strong name or dependency path was absent from the compared inventory. |
| incomplete or unknown_* | Missing or partial input limits the comparison. |
| weak_differences | Only optional differences were found in the recorded names and paths. |
| observed_names_declared | Each observed name has a declaration. Structures, message behavior, layouts and driver interfaces remain untested. |

The reader handles classic undefined symbols and follows library re-exports. Optimized binding tables, symbol aliases and standalone on-disk libraries can change the result. A symbol name match alone does not demonstrate binary compatibility.

## Findings from your archives

The included observed.json was generated from the uploaded Refract source snapshot and existing AirBridge R2 metadata. The snapshot has ZIP comment cec737a2014805283a64b85cde1135b9ac66b6f9. Its devices directory contains n56, n61 and j81. Its iOS 13 profile is 13.7 (17H35). The J81 port uses its own GPU components for a different userspace. R14 applies that source separation to the J71 compatibility check. It imports no Refract boot code. The J72 mention at core/kcversion.py line 2 is descriptive and does not define a J71 port.

The iOS 12.5.8 inventory lists AGXMetalA7, AGXGLDriver and AGXGLTelemetry. The 13.1 inventory lists AGXMetalA8 and AGXMetalA8X. Ten Metal names are listed only on 12.5.8. The R2 metadata does not record whether any of those ten are needed by the A7 clients. The full comparison requires the raw caches.

## Local commands, optional

Use 64-bit Python 3.9 or later. No third-party Python packages are required. These examples use Windows Command Prompt. Substitute the actual paths to your own inputs. The firmware files themselves are excluded from this source package.

To prepare a private local workspace from the two original IPSWs, choose a new output folder on a volume with enough room for both uncompressed DMGs. The tool copies the original OS volumes separately, checks their bytes and writes workspace.json. It leaves each OS volume unchanged. The verify command checks for subsequent changes relative to the local manifest. You may skip this step when using the workflow.

```cmd
python r14.py prepare "D:\firmware\ios12.ipsw" "D:\firmware\ipados13.ipsw" "D:\AirBridge-J71"
python r14.py verify "D:\AirBridge-J71"
```

The two expected builds are 16H88 and 17A844. Their exact original archive filenames are in profiles.json. The local workspace contains the original reference images. Neither volume is a combined installation for J71.

To compare two already available legacy ARM64 caches directly, run the following command. Use a new output filename.

```cmd
python r14.py graphics "D:\12\dyld_shared_cache_arm64" "D:\13\dyld_shared_cache_arm64" > j71-graphics.json
```

To reproduce the included source evidence or run the desktop tests, use the commands below.

```cmd
python compare_sources.py refract-master.zip airbridge-r2-metadata.zip
python -m unittest -q
```

## Validation and remaining work

The Refract profiles and earlier firmware metadata were read directly. The Linux tests use artificial IPSWs and caches for volume copying, corruption checks, per-driver comparisons and a simulated workflow. No full IPSW or raw cache was available in the build workspace. GitHub Actions, live extraction, Windows execution and hardware testing remain unverified.

This does not implement a combined filesystem, kernel compatibility layer, graphics driver port or device boot. Neither iOS 13 launchd nor SpringBoard has been run on the J71 here. There are no device writes or changes to trust settings.
