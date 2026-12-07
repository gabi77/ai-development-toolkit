"""Shared, dependency-free install/upgrade/diagnostic logic."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'runtime'))
from languages import PROFILES, detect, expand
import skill_security

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "VERSION").read_text().strip()

INTEGRATIONS = ("context7", "playwright", "understand-anything", "design-extract", "context-mode", "claude-hud", "floorplan", "elephant-goldfish")
MANIFEST = ".ai-toolkit/manifest.json"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def safe_path(root, relative):
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise ValueError(f"Unsafe path: {relative}")
    path = root
    for part in rel.parts:
        path = path / part
        if path.is_symlink():
            raise ValueError(f"Symlink not supported: {path}")
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"Path escapes project: {path}")
    return path

def read_json(path):
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return value

def choices(value, allowed):
    result = list(dict.fromkeys(x.strip() for x in value.split(",") if x.strip()))
    unknown = set(result) - set(allowed)
    if unknown:
        raise ValueError("Unknown selection: " + ", ".join(sorted(unknown)))
    return result

def manifest(root):
    path = safe_path(root, MANIFEST)
    if not path.exists():
        return {}
    data = read_json(path)
    if not isinstance(data.get("files"), dict):
        raise ValueError("Invalid managed-file manifest")
    for name, checksum in data["files"].items():
        safe_path(root, name)
        if not isinstance(checksum, str) or len(checksum) != 64:
            raise ValueError(f"Invalid checksum: {name}")
    return data

def payload(profiles, integrations, engines):
    out = {}
    def include(relative):
        p = safe_path(ROOT, relative)
        paths = sorted(p.rglob("*")) if p.is_dir() else [p]
        for f in paths:
            if f.is_symlink():
                raise ValueError(f"Source symlink: {f}")
            if f.is_file() and "__pycache__" not in f.parts and f.suffix != ".pyc":
                out[f.relative_to(ROOT).as_posix()] = f.read_bytes()
    for name in ("AGENTS.md", "agents", "standards", "workflows", "skills", "templates", "hooks", "memory"):
        include(name)
    for file in sorted((ROOT / "runtime").glob("*.py")):
        out[".ai-toolkit/runtime/" + file.name] = file.read_bytes()
    out[".ai-toolkit/state/.gitignore"] = b"*\n!.gitignore\n"
    if "claude" in engines:
        for name in ("CLAUDE.md", ".claude/agents", ".claude/skills"):
            include(name)
    if "codex" in engines:
        for name in (".codex", ".agents/skills"):
            include(name)
    for profile in profiles:
        include(f"profiles/{profile}.md")
    if integrations:
        include("integrations/README.md")
    for name in integrations:
        include(f"integrations/{name}")
    out[".ai-toolkit/profile.md"] = ("# Active profiles\n\n" + "".join(f"- {p}: profiles/{p}.md\n" for p in profiles)).encode()
    return out

def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".toolkit-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def main(mode="install", argv=None):
    parser = argparse.ArgumentParser(description=f"{mode} AI toolkit {VERSION}; preview by default")
    parser.add_argument("target", type=Path)
    parser.add_argument("--profile", default=None, help="auto or comma-separated profile names")
    parser.add_argument("--integrations", default=None, help="comma-separated opt-in configuration examples")
    parser.add_argument("--engines", default=None, help="claude,codex")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--require-skill-audit",action="store_true",help="Require a complete static audit of the proposed managed skills before writing")
    parser.add_argument("--osv-db",help="Local OSV snapshot directory for the optional audit")
    parser.add_argument("--allow-audit-network",action="store_true",help="Allow dependency coordinates to be sent to OSV during the optional audit")
    parser.add_argument("--force", action="store_true", help="overwrite conflicts except memory; requires --apply")
    args = parser.parse_args(argv)
    try:
        root = args.target.expanduser().resolve(strict=True)
        if not root.is_dir() or root == ROOT or ROOT in root.parents or root in ROOT.parents:
            raise ValueError("Target must be a separate existing directory")
        if (args.osv_db or args.allow_audit_network) and not args.require_skill_audit:
            raise ValueError("Audit settings require --require-skill-audit")
        if args.osv_db and args.allow_audit_network:
            raise ValueError("Choose local OSV or explicitly authorized live OSV")
        if args.force and not args.apply:
            raise ValueError("--force requires --apply")
        old = manifest(root)
        if mode == "update" and not old:
            raise ValueError("No V2 manifest; review v1 collisions and install manually first")
        if args.profile == "auto" or (args.profile is None and not old):
            selected = detect(root)
        else:
            selected = choices(args.profile if args.profile is not None else ",".join(old.get("profiles", ["php-core"])), PROFILES)
        profiles = expand(selected)
        integrations = choices(args.integrations if args.integrations is not None else ",".join(old.get("integrations", [])), INTEGRATIONS)
        engines = choices(args.engines if args.engines is not None else ",".join(old.get("engines", ["claude", "codex"])), ("claude", "codex"))
        if not engines:
            raise ValueError("Select at least one engine")
        data = payload(profiles, integrations, engines)
        previous = old.get("files", {})
        planned, conflicts, managed = [], [], {}
        for rel, content in sorted(data.items()):
            dest = safe_path(root, rel)
            expected = digest(content)
            if dest.exists() and not dest.is_file():
                raise ValueError(f"Not a regular file: {rel}")
            if not dest.exists():
                print("ADD      ", rel)
                planned.append((rel, content))
            else:
                actual = digest(dest.read_bytes())
                if actual == expected:
                    print("UNCHANGED", rel)
                elif rel == "CLAUDE.md" and content == b"@AGENTS.md\n":
                    original = dest.read_bytes()
                    # Never replace project-specific Claude instructions, even with --force.
                    original.decode("utf-8")
                    if b"@AGENTS.md" in original.splitlines():
                        print("PRESERVE ", rel)
                        continue
                    newline = b"\r\n" if b"\r\n" in original else b"\n"
                    merged = original + (newline if original and not original.endswith(b"\n") else b"") + newline + b"@AGENTS.md" + newline
                    backup = ".ai-toolkit/state/backups/CLAUDE.md." + actual
                    backup_path = safe_path(root, backup)
                    if backup_path.exists():
                        if not backup_path.is_file() or backup_path.read_bytes() != original:
                            raise ValueError("Invalid existing CLAUDE.md backup")
                    else:
                        planned.append((backup, original))
                    print("MERGE    ", rel)
                    planned.append((rel, merged))
                    # The merged document belongs to the project, not the toolkit.
                    continue
                elif rel.startswith("memory/"):
                    print("PRESERVE ", rel)
                    continue
                elif actual == previous.get(rel) and mode == "update":
                    print("UPDATE   ", rel)
                    planned.append((rel, content))
                else:
                    print("CONFLICT ", rel)
                    conflicts.append((rel, content))
            managed[rel] = expected
        for rel in sorted(set(previous) - set(data)):
            print("RETAIN   ", rel, "(not removed; review manually)")
        if not args.apply:
            print("PREVIEW ONLY. No files were changed.")
            return 0
        if conflicts and not args.force:
            print("ABORTED: resolve conflicts before applying.")
            return 2
        # Resolve all paths and parent directories before making any change.
        for rel, _ in planned + conflicts + [(MANIFEST, b"")]:
            dest = safe_path(root, rel)
            for p in dest.parents:
                if p == root:
                    break
                if p.exists() and not p.is_dir():
                    raise ValueError(f"Parent is not a directory: {p}")
        if args.require_skill_audit:
            audit=skill_security.audit_payload(data,args.osv_db,args.allow_audit_network)
            print("SKILL AUDIT:",json.dumps(audit,ensure_ascii=True))
            if not audit["passed"]:
                print("ABORTED: proposed managed skill audit failed or was incomplete.")
                return 2
        for rel, content in planned + (conflicts if args.force else []):
            write_atomic(safe_path(root, rel), content)
        record = {"version": VERSION, "profiles": profiles, "integrations": integrations, "engines": engines, "files": managed}
        write_atomic(safe_path(root, MANIFEST), (json.dumps(record, indent=2, sort_keys=True) + "\n").encode())
        print(f"INSTALLED {VERSION}: {len(planned)} changed; {len(conflicts)} overwritten.")
        return 0
    except (OSError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}")
        return 2
