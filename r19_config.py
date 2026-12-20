"""Target configurations for AirBridge R19. All paths are metadata identifiers."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
PROFILES = json.loads((HERE / "profiles.json").read_text(encoding="utf8"))
KERNEL = "/usr/lib/system/libsystem_kernel.dylib"
LAUNCH = "/sbin/launchd"
SPRING = "/System/Library/CoreServices/SpringBoard.app/SpringBoard"
DYLD = "/usr/lib/dyld"
ROOTS = {"launchd": LAUNCH, "SpringBoard": SPRING}
CHOICES = {
    "objc": "/usr/lib/libobjc.A.dylib",
    "network": "/usr/lib/libnetwork.dylib",
    "trace": "/usr/lib/system/libsystem_trace.dylib",
    "containers": "/usr/lib/system/libsystem_containermanager.dylib",
    "users": "/System/Library/PrivateFrameworks/UserManagement.framework/UserManagement",
}
XNU = {
    "4903.270.47": "494ffe1c29d37ca720c37328feb83069c9641b67",
    "6153.11.26": "a5e7219620fa69943647714baaf632196f37249e",
}
NAMES = json.loads((HERE / "r19_names.json").read_text(encoding="utf8"))

def selected(mask):
    if type(mask) is not int or not 0 <= mask < (1 << len(CHOICES)):
        raise ValueError("Invalid library selection")
    return [k for i,k in enumerate(CHOICES) if mask & (1 << i)]
