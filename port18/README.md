# AirBridge R18 · iPad Air (J71)

R18 adapts open-source WebCore appearance and text code and libiconv from Apple's iOS 13.1 release into an application that targets iOS 12. It also checks whether Metal on the host can render an integer pattern identically to a CPU implementation. It uses the installed OS and drivers. It cannot start another OS, replace system libraries, install firmware, repartition storage or enable dual boot. Leave the original installation in place.

## What to run

The unsigned IPA is an iPad app. It needs ordinary development signing and provisioning. Once launched it runs automatically. Light and Dark change this app's palette. The selection persists on the device. The illustration displays Metal output only if all 73,728 pixels agree. Otherwise it displays the CPU reference and gives a separate status. The text field accepts complete named references with a semicolon, including names that map to two Unicode scalars. Switch character sets to see which round trips preserve the resulting text. No data leaves the device automatically. Share report exports the OS version, hardware type and test counts, excluding the text field.

The unsigned console executable airbridge-r18 runs the text checks only in a compatible development setup. The static archive libAirBridge13.a and Port.h allow the same code to be linked into another ARM64 app. Keep the provided source and license files with the binaries.

## What came from iOS 13.1

The release manifest at [Apple's iOS 13.1 revision](https://github.com/apple-oss-distributions/distribution-iOS/tree/e4eaabb321a22230de10ab34bb8b4642478bca8d) pins WebCore 7608.2.11.0.1 and libiconv 59. The library includes Apple's actual WebCore HTMLEntitySearch implementation and the release's libiconv conversion code. The four WebCore entity source files and libiconv files also appear in Apple's iOS 12.4 source. They serve as compatibility checks. R18 provides a generated table interface, minimal character types, namespaced symbols, an explicit UTF-8 locale fallback, and a new UIKit harness. It does not implement the entire WebKit parser or any newer system service. No proprietary firmware is distributed.

WebCore's LocalCurrentTraitCollection implementation under platform/ios is present in the 13.1 tree and absent in the [12.4 snapshot](https://github.com/apple-oss-distributions/WebCore/tree/5bd49752c7ecd40549679b196ddb5662397c6fed/platform/ios). The build checks its original source and header against the recorded blob IDs before compilation. Appearance.mm supplies the minimal types, object ownership and trait store for this app. The original WebCore constructors and destructor scope light, dark and elevated appearances while the app sets the colors of its controls. The palette is ours. The adapter operates only on the main thread and leaves UIKit's global traits unchanged. This has no effect on other apps or Safari.

## Verification and relinking

Use a clean checkout with Xcode 16.4 and Python 3. From port18 or the supplied rebuild directory run bash core.sh, then bash app.sh. Use python3 simulate.py for a simulator check. The scripts verify pinned public upstream inputs, compare all 2,231 entity names plus invalid variants, test six text encodings and verify the device file headers. The simulator is a separate build for its installed runtime. Host results do not establish physical iPad compatibility.

The wrapper validates Unicode scalars even when the converter is asked to keep UTF-8 unchanged. The Shift JIS option follows the original JIS Roman mapping. Byte 0x5C represents a yen sign and 0x7E represents an overline. A backslash or plain tilde in UTF-8 cannot be represented by this option. The macOS tests document these two cases separately in encoding-results.json. The simulator also sends editing and selection events for all six encodings, an unrepresentable character and an empty field.

The library source is supplied in libiconv-59-source.tar.gz under the terms in COPYING.LIB. WebCore-source contains the source files with their copyright and license notices. The original application and integration files in rebuild are provided under the MIT license in LICENSE.md. To relink offline, extract libiconv-59-source.tar.gz inside a new work directory in rebuild, copy WebCore-source there as web, and run bash core.sh --offline and then bash app.sh. The archive contains the unmodified upstream files. Change the library in that local working copy and rerun both builds from a clean output directory. No reverse engineering restriction is imposed on debugging modifications to the library.


## iOS 12 library check

After building in the repository, run python3 ios12_imports.py on macOS. This optional comparison needs the AirBridge readers in the parent directory and several gigabytes of temporary space. It verifies the original iPad4,1 firmware against profiles.json, checks the board and build, opens the OS volume read-only and compares the packaged app and console imports with that ARM64 shared cache. Only the JSON results are archived. An unresolved required name, missing required dependency or unreadable reference fails the check. Weak imports are listed separately. A name match cannot prove behavior, API semantics or successful execution.
