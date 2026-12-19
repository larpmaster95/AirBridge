"""AirBridge J71 desktop tasks. No connected-device operations."""
import argparse
import json
from pathlib import Path
import sys
import zipfile
from inputs14 import stage,verify_workspace,inspect_ipsw
from graphics14 import compare_files

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    p=sub.add_parser("prepare",help="copy the two original OS volumes into a new offline workspace")
    p.add_argument("ios12_ipsw",type=Path)
    p.add_argument("ipados13_ipsw",type=Path)
    p.add_argument("destination",type=Path)
    p=sub.add_parser("verify",help="check local volume hashes")
    p.add_argument("destination",type=Path)
    p=sub.add_parser("graphics",help="read two plain ARM64 dyld caches directly")
    p.add_argument("ios12_cache",type=Path)
    p.add_argument("ipados13_cache",type=Path)
    p=sub.add_parser("inspect",help="check the pinned firmware archive and its board identity")
    p.add_argument("role",choices=["target","donor"])
    p.add_argument("archive",type=Path)
    args=parser.parse_args()
    try:
        if args.command=="prepare":
            out=stage(args.ios12_ipsw,args.ipados13_ipsw,args.destination)
        elif args.command=="graphics":
            out=compare_files(args.ios12_cache,args.ipados13_cache)
        elif args.command=="inspect":
            out=inspect_ipsw(args.archive,args.role)
        else:
            out=verify_workspace(args.destination)
        print(json.dumps(out,indent=2,sort_keys=True))
    except (KeyError,ValueError,OSError,zipfile.BadZipFile,RuntimeError) as e:
        print("AirBridge stopped:",e,file=sys.stderr)
        return 1
    return 0
if __name__=="__main__":
    sys.exit(main())
