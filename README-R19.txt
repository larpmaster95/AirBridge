AirBridge R19    |    iPad Air Wi-Fi, iPad4,1 (J71AP)
=====================================================

Open R19-results.html in your Windows browser for the offline report.
The CSV has all 65 comparisons. The JSON files contain the row-level
evidence and public source references. No iPad connection is needed.

This archive contains no firmware, installer, iPad app, boot utility or
Apple signing material. It cannot be restored or booted. Do not erase the
iPad or use iTunes Restore to try it. A tethered connection provides no
evidence that the operating systems are compatible.

Optional verification on Windows
--------------------------------
Extract the whole ZIP into a folder. In Command Prompt in that folder,
use Python 3.9 or newer. These commands only read files.

    R19-Check.cmd
    python -B r19.py cases
    python -B r19.py inspect "C:\path to\original.ipsw"

The first command checks archive contents against a local checksum list
and validates the result structure. The second prints the alternatives.
The third recognizes the two exact original inputs in profiles.json. It
also identifies the earlier R10 research ISO by its digest. Unknown files
yield no compatibility conclusion. A hash match establishes file identity
against this reference. It cannot tell whether Apple still authorizes a
restore. A checksum file alongside the package cannot prove provenance.

Scope
-----
The macOS workflow reads original iOS 12.5.8 and iPadOS 13.1 firmware
archives. It checks their SHA-256 values and board identities, opens the
volumes read-only and inspects static ARM64 import and export metadata.
It compares the client against its own native providers before counting a
loss. The native controls are a consistency check, not successful boots.

D00 and T00 use the older libsystem_kernel interface library with the
13.1 libraries. D00 uses 13.1 launchd and T00 uses 12.5.8 launchd.
Their other numbered variants additionally use subsets of the five
12.5.8 libraries named in the report. T-full retains the old launchd
executable and its complete set of required dependencies. A distinct
missing name counts only once across the two overlapping dependency trees.

The XNU references use two public source snapshots. They are distinct
from the iPad's installed XNU 4903.272.5. Search results refer to exact
tokens in bsd, osfmk and libsyscall. The test verifies two positive
controls in each snapshot. A token can appear in comments or code for a
different platform. An absent token is not proof of absent kernel behavior.

No check here executes a foreign library, tests the A7 hardware, compares
kernel behavior, verifies signed boot, boots a virtual iPad, writes to
device storage or evaluates any dual-boot mechanism. The model assumes
a shared choice of libraries across both processes. It cannot account for
every alias, optimized binding, runtime-loaded module or binary interface.

Project code and CI workflows
https://github.com/larpmaster95/AirBridge/tree/airbridge-r19-j71
