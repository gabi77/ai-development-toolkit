#!/usr/bin/env python3
"""Install agent configuration into another repository. Safe by default."""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

SOURCES = ("AGENTS.md", "CLAUDE.md", "agents", "standards", "workflows", ".claude/agents", ".codex")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="Destination project repository")
    parser.add_argument("--apply", action="store_true", help="Copy files (default: preview only)")
    parser.add_argument("--force", action="store_true", help="Overwrite existing divergent files (requires --apply)")
    args = parser.parse_args()
    if args.force and not args.apply:
        parser.error("--force requires --apply")
    source_root = Path(__file__).resolve().parents[1]
    target = args.target.expanduser().resolve()
    if not target.is_dir():
        parser.error(f"Target directory does not exist: {target}")
    if target == source_root:
        parser.error("Source and destination are identical")
    if source_root in target.parents or target in source_root.parents:
        parser.error("Destination must not be a parent/child of the agent pack")

    planned = []
    collisions = []
    unchanged = []
    for source_rel in SOURCES:
        src = source_root / source_rel
        files = (p for p in src.rglob("*") if p.is_file()) if src.is_dir() else (src,)
        for file in files:
            if file.is_symlink():
                parser.error(f"Symlinks are not supported: {file}")
            rel = file.relative_to(source_root)
            dest = target / rel
            if dest.exists():
                if not dest.is_file() or file.read_bytes() != dest.read_bytes():
                    collisions.append((file, dest, rel))
                else:
                    unchanged.append(rel)
            else:
                planned.append((file, dest, rel))

    for _, _, rel in planned:
        print(f"ADD       {rel}")
    for _, _, rel in collisions:
        print(f"CONFLICT  {rel}")
    for rel in unchanged:
        print(f"UNCHANGED {rel}")
    if not args.apply:
        print("PREVIEW ONLY. Add --apply to copy files. No files were changed.")
        return 0
    if collisions and not args.force:
        print("ABORTED: conflicting files would be overwritten. Merge manually, or add --force only after review.")
        return 2
    for file, dest, _ in planned + (collisions if args.force else []):
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file, dest)
    print(f"INSTALLED: {len(planned)} new file(s), {len(collisions) if args.force else 0} overwritten, {len(unchanged)} unchanged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
