# AirBridge R12 — public application framework inventory

Input: previous R2 iOS 12.5.8 cache inventory and R5 iPadOS 13.1 framework graph.
13 selected public framework roots, 682 donor graph nodes and 1,413 target cache paths.
This is an offline report, not a system compatibility layer or a bootable image.

| Framework | Root listed | Strong reachable (including root) | Strong paths not listed | Weak-only paths not listed |
|---|---|---:|---:|---:|
| CFNetwork | Yes | 61 | 1 | 0 |
| CoreFoundation | Yes | 39 | 1 | 0 |
| CoreGraphics | Yes | 76 | 1 | 1 |
| Foundation | Yes | 61 | 1 | 0 |
| Metal | Yes | 65 | 1 | 0 |
| CoreText | Yes | 115 | 5 | 1 |
| CoreImage | Yes | 162 | 13 | 2 |
| CoreHaptics | No | 159 | 14 | 3 |
| AVFoundation | Yes | 188 | 16 | 2 |
| LinkPresentation | No | 331 | 23 | 2 |
| UIKit | Yes | 331 | 23 | 2 |
| WebKit | Yes | 331 | 23 | 2 |
| PencilKit | No | 367 | 25 | 3 |

## Interpretation

Prioritize ordinary original apps using existing Foundation/CoreFoundation and CoreGraphics APIs before large UIKit/WebKit-dependent workloads. Counts are not evidence of runtime compatibility and are not repair instructions. A path not listed in a cache might be present separately. A matching path might expose different symbols or behavior. The strong closure is finite and includes the root; weak-only paths are reported separately. Counts overlap across roots. No system services are modified or loaded.

## Device evidence

R9 and R11 execution on iPad4,1: user-reported PASS for both deployment targets. R11 host comparison: 81 PASS from the supplied macOS log. R10 ISO verification: user-reported integrity PASS, not a bootable OS. No alternative OS boot verified.

## Recompute on Windows

Python 3.9+; no third-party requirements. Use the R5 framework metadata archive and R2 metadata archive from earlier builds. This archive includes the generated report, so no new firmware download is necessary.

```cmd
python framework_report.py --graph airbridge-r5-framework.zip --target airbridge-r2-metadata.zip > framework-report.json
python -m unittest -v
```

The script accepts both original metadata ZIPs and standalone JSON files. It checks consistency of path inventories and reports exact input JSON SHA-256 digests. It never extracts executables, contacts an iPad, modifies firmware, or changes device settings.
