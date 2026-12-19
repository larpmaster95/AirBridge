# AirBridge R15 • J71 graphics bundle locations

The iPad Air Wi-Fi (iPad4,1, J71AP) runs iOS 12.5.8, build 16H88. AirBridge is investigating compatibility with iPadOS 13.1, build 17A844. This release examines the original operating system volumes without installing or loading anything on the iPad.

## R14 results from this device project

The supplied JSON and summary agree on every component. The recorded IPSW digests and device identifiers agree with the two original profiles. The provider totals for each component add up to its recorded imports.

| Original client | Import records with a matching declaration | Resolved to Metal | Missing names | Original path listed in donor cache |
| --- | ---: | ---: | ---: | --- |
| AGXMetalA7 | 283 | 112 | 0 | No |
| AGXGLDriver | 183 | 0 | 0 | No |
| AGXGLTelemetry | 177 | 0 | 0 | No |

These 643 records may repeat names between clients. Matching library names and symbol declarations do not establish working GPU acceleration. The JSON in baseline.json records the source digest, counts and number of dependencies from the uploaded run.

## Run from Windows using the existing GitHub repository

1. Extract this archive. Put the contents of AirBridge-R15 at the repository root, including .github/workflows/airbridge-r15.yml. Keep any existing files that are unrelated to this release.
2. Select **Actions → AirBridge R15 J71 bundles → Run workflow**. The runner downloads both original builds again, using several GB of transfer and macOS runner time.
3. Download **airbridge-r15-j71**. The summary gives the location of each component. The file **j71-bundles.json** contains the detailed result.

The workflow verifies the IPSWs, prepares byte-checked copies of their OS volumes and mounts those copies read-only on the macOS runner. Only JSON and Markdown are uploaded. The original firmware stays outside the repository and is discarded from temporary storage. No device connection, new entitlements or firmware restore is involved.

## What the output means

| Location | Evidence |
| --- | --- |
| file_and_cache | An ARM64 dylib or bundle header was found in a separate file and the canonical path is listed in the cache. |
| standalone_file_candidate | There is an ARM64 file candidate at the checked path but no matching canonical cache entry. |
| cache_only_observed | The canonical cache entry exists. The bundle, its executable or nonempty file content was absent at the checked location. |
| absent_at_checked_paths | Both checks found no usable entry there. Other locations remain possible. |
| unknown | There was a parsing problem, a link, an unexpected file type or another ambiguity. |

Read the disk field for the underlying finding. R15 reads the declared executable name in Info.plist when available and otherwise checks the conventional filename. The A8 and A8X components serve as comparisons. A separate ARM64 file may still have load-time dependencies, format differences or incompatible interfaces. The presence of a cache entry alone cannot demonstrate that copying a bundle folder would provide its code.

The metal_check section compares the 10 Metal exports listed only on 16H88 with actual recorded import strings for each client. It checks the count against R14. A zero result covers only the classic import names the reader observed. Dynamic lookups, method dispatch, object layout, driver interfaces and kernel behavior remain untested. No component is modified. Device boot is untested.

## Optional local use

If you already have an R14 workspace containing the two verified DMG files on a Mac, run the following from the source folder with Python 3.9 or newer.

```sh
python3 r15.py workspace /path/to/workspace > j71-bundles.json
```

On a computer with both original OS filesystems already mounted and readable, supply the root paths containing System/Library in the order 12.5.8 followed by 13.1.

```sh
python3 r15.py trees /path/to/16H88 /path/to/17A844 > j71-bundles.json
```

The version plist, extensions directory and plain ARM64 cache inventory are required. The trees command does not verify the full IPSW digests. To run unit tests use python3 -m unittest -q. Development tests ran on Linux with simulated volumes and caches. The hosted macOS mount and full firmware check have yet to run for R15.
