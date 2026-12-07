#!/usr/bin/env python3
"""Run the assisted migration from a trusted toolkit source checkout."""
import argparse
import sys
from pathlib import Path
import toolkit
import migration
from common import emit

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("target",type=Path)
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("migration-doctor")
    sub.add_parser("migration-plan")
    for name in ("migration-backup","migration-apply","migration-rollback"):
        q=sub.add_parser(name);q.add_argument("--confirm-sha",required=True);q.add_argument("--apply",action="store_true",required=True)
        if name=="migration-apply":
            q.add_argument("--reviewed",action="store_true",required=True)
            q.add_argument("--osv-db")
    q=sub.add_parser("migration-verify");q.add_argument("--confirm-sha",required=True)
    q=sub.add_parser("migration-status");q.add_argument("--confirm-sha")
    a=p.parse_args(argv)
    try:
        root=a.target.expanduser().resolve(strict=True)
        if not root.is_dir() or root==toolkit.ROOT or toolkit.ROOT in root.parents or root in toolkit.ROOT.parents:
            raise ValueError("Target must be a separate existing project")
        c=a.command
        if c in ("migration-doctor","migration-plan"):out=migration.plan(root,toolkit)
        elif c=="migration-backup":out=migration.backup(root,toolkit,a.confirm_sha)
        elif c=="migration-apply":out=migration.apply(root,toolkit,a.confirm_sha,a.reviewed,a.osv_db)
        elif c=="migration-rollback":out=migration.rollback(root,toolkit,a.confirm_sha)
        elif c=="migration-verify":out=migration.verify(root,a.confirm_sha)
        else:out=migration.status(root,a.confirm_sha)
        emit(out)
        return 1 if out.get("eligible") is False or out.get("passed") is False else 0
    except (OSError,ValueError,TypeError,KeyError) as exc:
        print("ERROR:",exc,file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
