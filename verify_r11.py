"""Read-only checks of original R11 test executables."""
from pathlib import Path
import sys
from airbridge import inspect_macho
from importaudit import parse_imports

def verify(root):
    for version, minimum in (("12","12.0.0"),("13","13.1.0")):
        p = root / ("airbridge-r11-ios"+version)
        metadata=inspect_macho(p)
        if len(metadata)!=1 or metadata[0]["cpu"]!="0x100000c" or metadata[0]["arm64e"] or metadata[0]["minimum_os"]!=minimum:
            raise ValueError(f"{p.name}: incorrect Mach-O target")
        imports={row["name"] for row in parse_imports(p.read_bytes())["imports"]}
        definitions={line.split()[-1] for line in Path(str(p)+".symbols.txt").read_text().splitlines() if line.split()}
        if "_rpmatch" in imports or "_rpmatch" not in definitions:
            raise ValueError(f"{p.name}: missing local rpmatch definition")
        if any("AirBridge" in dep for dep in metadata[0]["dependencies"]):
            raise ValueError(f"{p.name}: unexpected external AirBridge library")
        print(p.name, "ARM64", minimum, "local rpmatch defined; metadata PASS")

if __name__=="__main__":
    verify(Path(sys.argv[1]))
