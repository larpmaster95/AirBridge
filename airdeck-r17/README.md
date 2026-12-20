# AirDeck R17 · iPad Air on iOS 12

This experimental release keeps the installed OS and kernel. The app works independently of the two optional tweaks. No restore, filesystem image, patched Apple files, firmware or signing credentials are involved. No physical iPad test is implied by a successful build.

## Start with the app

1. Make a current [encrypted Windows backup](https://support.apple.com/en-us/108967) and keep the password. Check its completion time. Screenshot your Home layout. Avoid experimenting on a device you cannot recover.
2. In the GitHub Actions run, download **AirDeck-R17-iPad4-1**. Extract the ZIP. The IPA requires a valid iOS signing and provisioning process before installation. Compare the SHA-256 entries with the files before signing.
3. Try the app first. In Today, toggle the appearance and tap Trackpad. Drag on the dark pad to move the pointer and tap it to activate supported buttons, table rows and tiles inside AirDeck. Close the pad before using controls behind it. The reading on Today measures app startup from main to activation, excluding work before main. Reduce transitions affects selected animations.
4. In Photos, allow library access if desired. Use Days, Months or Years to jump to a representative picture. In All, tap thumbnails or drag with two fingers to select up to eight. Sharing requests local 1280-pixel previews. Originals stay in Photos. No editing or deletion is included.
5. Maps uses Apple MapKit search and hybrid/standard layers. Remember saves a query on this iPad and searches for it on next launch of the map. Clear the search box and tap Remember to forget it. Map searches use Apple's network service.
6. In Files, Browse opens the iOS document picker. Pick copies, tap a row for Quick Look or drag with two fingers to select and share. Temporary copies may disappear. Only the providers already available on the device can supply SMB or attached storage. There is no raw USB mount or built-in SMB server.
7. In Web, enter an HTTPS URL and press Go. Desktop changes the requested site layout using a user agent. The engine remains iOS 12 WebKit. For Blinker Fluid, choose Open in… and Copy link, then paste it in the separate browser within 90 seconds. Use Safari for participating websites' own sign-in flow. No native Sign in with Apple framework is added.

The second web view is an in-app sheet. The Mac shortcut opens a user-specified host in a separately installed VNC client on a trusted network. The app does not implement a Sidecar display, a system mouse driver, additional system-wide Slide Over sessions or faster OS launches.

## Test optional tweaks individually

Both Debian packages are for rootful iOS 12 with compatible tweak support. They include ad hoc signed arm64 libraries and narrow process filters. No install or removal scripts run. Independent packages allow one to be removed without the other. Private interfaces vary across devices. A selector may be missing or behave differently, and a tweak can crash SpringBoard. Keep a working recovery path. Do not restore or flash these packages.

* **AirDeckShell** loads in SpringBoard. The feature switches default off on first use. After a respring, double-tap with two fingers on empty space on the unlocked Home Screen. If the panel does not appear, leave the grid unchanged and remove Shell. Test just the clock first, then the slim volume bar and Control Center shortcut separately. The Blinker shortcut tries to open the already installed iOS 12 build by bundle ID. Dim controls indicate missing hooks. The extra row takes effect after a respring and can rearrange icons. Try it last. Reset and respring to restore the standard count. Previously saved icon positions may still differ.
* **AirDeckNight** is a limited theme for standard table views in Settings, Contacts, Reminders and Files. It takes effect when those apps restart. Custom screens can remain light or have poor contrast. Skip this package if you only want AirDeck's own night theme.
* For rollback, use Reset before removing Shell when possible. Remove the affected package in the package manager and restart the affected app or respring. If SpringBoard is unstable, use your existing jailbreak's no-tweak mode to remove the package. Removing AirDeck itself does not remove either tweak. Avoid reinstallation if the device is unstable.

## Rebuild

The workflow runs on pushes to an airdeck-r17-* branch with changes to the package directory or workflow. It has read-only repo permissions. A manual dispatch is also defined for repositories that have the workflow on their default branch. A macOS runner builds the IPA and both separate tweaks, checks their platform, minimum version and signature layout, and writes checksums. No signing account is passed to the job. The output expires after seven days.

For a clean source ZIP on Windows with Python 3.9+ and Git installed, Build-Windows.cmd offers to publish the listed files to a new branch of the original project using your Git credentials. It prompts before publishing and stops if the destination already has R17. A workflow push can consume Actions minutes. If an existing run has succeeded, use its artifact directly.

For local tests run `python3 -m unittest discover -s tests -v` with a C compiler. On a Mac with Xcode 16.4 and an iOS SDK run `bash build.sh` from a fresh source directory. Tests use synthetic package entries. Test device behavior separately.
