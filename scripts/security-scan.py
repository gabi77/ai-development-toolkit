#!/usr/bin/env python3
"""Run the optional static security scanner on a toolkit checkout."""
import argparse
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import skill_security
from common import emit

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute",action="store_true")
    parser.add_argument("--osv-db")
    parser.add_argument("--allow-network",action="store_true")
    args=parser.parse_args()
    try:
        result=skill_security.scan(ROOT,args.execute,args.osv_db,args.allow_network,require_all=True)
        emit(result)
        return int(args.execute and not result["passed"])
    except (OSError,ValueError,TypeError) as exc:
        print("Security scan refused:",exc,file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
