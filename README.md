# AirBridge R5.1 — static compatibility experiment

R5's native executables reached dyld on iPad4,1 / iOS 12.5.8. Both failed because dyld located the app-local libAirBridgeCompat.dylib but reported an invalid code signature. That does not establish whether the compatibility functions or iOS 13.1 deployment metadata will work.

R5.1 removes our dynamic library dependency. The original compatibility functions for timespec_get and objc_opt_class are compiled directly into both executable files; no additional dylib or global security changes are required. Their implementations and test cases are identical to R5. They still use the target's existing Foundation, libobjc, and libSystem libraries. The two test binaries target iOS 12.0 and 13.1. The build checks architecture, minimum deployment, defined bridge symbols and absence of the custom dylib. This tests a narrower property than R5 (not dynamic library loading) and does not imply an Apple iPadOS 13 port.

## Build
Upload the archive contents, including .github, into your existing AirBridge repository. In Actions run **AirBridge R5.1 static ABI bridge**. Download **airbridge-r51-static**.

## Device test
Copy only the two new executables into your writable iPad Documents directory. Use the existing, previously tested R3 entitlement file for these two trusted original executables only.
```sh
cd ~/Documents
ldid -Sent.plist airbridge-r51-ios12
ldid -Sent.plist airbridge-r51-ios13
chmod +x airbridge-r51-ios12 airbridge-r51-ios13
./airbridge-r51-ios12
./airbridge-r51-ios13
```
No sudo, custom dylib, installation, firmware replacement, or changes to authentication or system trust settings. If either is rejected, stop and send the exact error. The existing entitlement file provides broader process privileges than a normal app; don't apply it to unrelated executables.

The R5 SpringBoard graph audit is already complete and does not need repeating.

## Verification
30 inherited synthetic parser tests and portable C time fallback self-test passed locally; shell syntax passed. The new Xcode cross-build and actual iPad execution have not been tested yet.
