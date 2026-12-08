"""Shared, dependency-free install/upgrade/diagnostic logic."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
from pathlib import Path
import tempfile
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'runtime'))
from languages import PROFILES, detect, expand, standard_paths
import skill_security
import skill_inventory
import layout
import memory_policy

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

def payload(profiles, integrations, engines, skills=None, agents=None, components=None, installation_layout="legacy"):
    out = {}
    selected = set(skill_inventory.NAMES if skills is None else skills)
    roles=set(layout.ROLES if agents is None else agents)
    modules=set(layout.COMPONENTS if components is None else components)
    def include(relative):
        p = safe_path(ROOT, relative)
        paths = sorted(p.rglob("*")) if p.is_dir() else [p]
        for f in paths:
            if f.is_symlink():
                raise ValueError(f"Source symlink: {f}")
            if f.is_file() and "__pycache__" not in f.parts and f.suffix != ".pyc":
                rel=f.relative_to(ROOT).as_posix()
                if any(rel.startswith(p+"/") and rel[len(p)+1:].split("/")[0] not in selected for p in skill_inventory.ROOTS):
                    continue
                if any(rel.startswith(p+"/") and Path(rel).stem not in roles for p in ("agents",".claude/agents",".codex/agents")):
                    continue
                if rel.split("/")[0] in layout.COMPONENTS and rel.split("/")[0] not in modules:
                    continue
                if rel==".codex/config.toml" and not roles:
                    continue
                out[rel] = f.read_bytes()
    for name in ("AGENTS.md", "agents", "standards", "workflows", "skills", "templates", "hooks", "memory"):
        include(name)
    for file in sorted((ROOT / "runtime").glob("*.py")):
        out[".ai-toolkit/runtime/" + file.name] = file.read_bytes()
    out[".ai-toolkit/runtime/.gitignore"] = b"__pycache__/\n*.py[cod]\n"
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
    out[".ai-toolkit/profile.md"] = ("# Active profiles\n\n" + "".join(f"- {p}: profiles/{p}.md\n" for p in profiles) + "\n## Applicable standards\n\n" + "".join(f"- {p}\n" for p in standard_paths(profiles)) + "\nRead only relevant profiles and standards. Confirm the current runtime and dependency evidence before edits; the installed profile selection is a routing hint, not proof of framework presence. Project constraints prevail.\n").encode()
    if installation_layout=="central":
        out={layout.path(rel,installation_layout):layout.rewrite(raw) if Path(rel).suffix in (".md",".toml") else raw for rel,raw in out.items()}
        out[".ai-toolkit/AGENTS.md"]=out["AGENTS.md"]+b"\nOptional modules and agents may be absent. Read the installed profile and select only available roles. Do not create disabled toolkit directories or substitute an uninstalled role.\n"
        out["AGENTS.md"]=b"# Toolkit guidance\n\nRead `.ai-toolkit/AGENTS.md` when relevant. Project constraints take precedence.\n\n@.ai-toolkit/AGENTS.md\n"
    return out

def write_atomic(path, data, mode=None):
    """Replace bytes atomically; preserve existing permission bits when requested."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".toolkit-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
            if mode is not None:
                os.fchmod(file.fileno(), mode)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def snapshot(path):
    if not path.exists():
        return None
    if not path.is_file() or not stat.S_ISREG(path.stat().st_mode):
        raise ValueError(f"Not a regular file: {path}")
    return path.read_bytes(), stat.S_IMODE(path.stat().st_mode)


def has_import(original, directive):
    """Recognize standalone Markdown imports outside fenced code blocks."""
    original.decode("utf-8-sig")
    fence = None
    for line in original.splitlines():
        stripped = line.strip()
        if stripped.startswith(b"\x60\x60\x60") or stripped.startswith(b"~~~"):
            char = stripped[:1]
            length = len(stripped) - len(stripped.lstrip(char))
            if fence is None:
                fence = (char, length)
            elif char == fence[0] and length >= fence[1] and not stripped[length:].strip():
                fence = None
            continue
        if fence is None and stripped == directive:
            return True
    if fence is not None:
        raise ValueError("Unclosed Markdown code fence; reconcile instruction file manually")
    return False


def append_import(original, directive, guidance=b""):
    if has_import(original, directive):
        return original
    newline = b"\r\n" if b"\r\n" in original else b"\n"
    prefix = original
    if prefix and not prefix.endswith(b"\n"):
        prefix += newline
    if prefix:
        prefix += newline
    if guidance:
        prefix += guidance + newline + newline
    return prefix + directive + newline


def plan_backup(root, rel, original, planned, expected):
    backup = ".ai-toolkit/state/backups/" + rel + "." + digest(original)
    path = safe_path(root, backup)
    if path.exists():
        if not path.is_file() or path.read_bytes() != original:
            raise ValueError("Invalid existing instruction backup: " + rel)
        if stat.S_IMODE(path.stat().st_mode) & 0o077:
            raise ValueError("Instruction backup is not private: " + rel)
    else:
        planned.append((backup, original))
        expected[backup] = None


def apply_transaction(root, writes, expected):
    """Best-effort rollback on ordinary write errors; not crash-atomic or concurrent-safe."""
    before = {}
    created_dirs = set()
    for rel, content in writes:
        path = safe_path(root, rel)
        before[rel] = snapshot(path)
        if before[rel] != expected[rel]:
            raise ValueError("File changed during planning: " + rel)
        for parent in path.parents:
            if parent == root:
                break
            if parent.exists() and not parent.is_dir():
                raise ValueError(f"Parent is not a directory: {parent}")
            if not parent.exists():
                created_dirs.add(parent)
    applied = []
    try:
        for rel, content in writes:
            path = safe_path(root, rel)
            previous = before[rel]
            if snapshot(path) != previous:
                raise ValueError("File changed during installation: " + rel)
            mode = previous[1] if previous is not None else 0o600
            if content is None:
                if previous is None:raise ValueError("Removal target missing: "+rel)
                path.unlink()
            else:write_atomic(path, content, mode)
            applied.append((rel, content, mode))
    except (OSError, ValueError, TypeError, KeyboardInterrupt) as exc:
        failures = []
        for rel, content, mode in reversed(applied):
            try:
                path = safe_path(root, rel)
                if snapshot(path) != (None if content is None else (content, mode)):
                    raise ValueError("File changed after installation write")
                previous = before[rel]
                if previous is None:
                    path.unlink()
                else:
                    write_atomic(path, previous[0], previous[1])
            except (OSError, ValueError, TypeError) as rollback_error:
                failures.append(rel + ": " + str(rollback_error))
        for path in sorted(created_dirs, key=lambda p: len(p.parts), reverse=True):
            try:
                path.rmdir()
            except OSError:
                pass
        if failures:
            raise OSError("Installation failed; rollback incomplete: " + "; ".join(failures)) from exc
        raise OSError("Installation failed; completed writes rolled back: " + str(exc)) from exc


def main(mode="install", argv=None):
    parser = argparse.ArgumentParser(description=f"{mode} AI toolkit {VERSION}; preview by default")
    parser.add_argument("target", type=Path)
    parser.add_argument("--profile", default=None, help="auto or comma-separated profile names")
    parser.add_argument("--integrations", default=None, help="comma-separated opt-in configuration examples")
    parser.add_argument("--engines", default=None, help="claude,codex")
    parser.add_argument("--layout",choices=layout.LAYOUTS,default=None,help="central for a new compact installation; legacy for historical paths")
    parser.add_argument("--agents",default=None,help="all, none, or comma-separated role names")
    parser.add_argument("--components",default=None,help="all, none, or optional memory,templates,hooks modules")
    parser.add_argument("--memory-mode",choices=memory_policy.MODES,help="Explicit project memory policy; native assistant memory is never modified")
    parser.add_argument("--enable-components",help="Add comma-separated optional components")
    parser.add_argument("--disable-components",help="Remove comma-separated optional components from selection")
    parser.add_argument("--prune-unused-memory",action="store_true",help="Remove only exact managed memory templates and project-memory skill mirrors when disabling shared memory")
    parser.add_argument("--skills",default=None,help="all, none, or comma-separated canonical skill names")
    parser.add_argument("--exclude-skills",default=None,help="comma-separated toolkit skills to omit")
    parser.add_argument("--known-skill-names",default=None,help="external personal/plugin/built-in skill names to check without reading home directories")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--require-skill-audit",action="store_true",help="Require a complete static audit of the proposed managed skills before writing")
    parser.add_argument("--osv-db",help="Local OSV snapshot directory for the optional audit")
    parser.add_argument("--allow-audit-network",action="store_true",help="Allow dependency coordinates to be sent to OSV during the optional audit")
    parser.add_argument("--force", action="store_true", help="overwrite only previously managed conflicts; never project instructions or memory; requires --apply")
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
        manifest_before = snapshot(safe_path(root, MANIFEST))
        old = manifest(root)
        if snapshot(safe_path(root, MANIFEST)) != manifest_before:
            raise ValueError("Manifest changed during planning")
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
        previous = old.get("files", {})
        installation_layout=args.layout or layout.name(old)
        if old and installation_layout!=layout.name(old):
            raise ValueError("Layout changes require a separate reviewed migration; existing installation unchanged")
        selected_agents=layout.choose(args.agents,layout.ROLES,layout.selected(old,"agents",layout.ROLES))
        components=layout.choose(args.components,layout.COMPONENTS,layout.selected(old,"components",layout.COMPONENTS))
        if args.components is not None and (args.enable_components or args.disable_components):
            raise ValueError("Choose --components or incremental component options")
        enabled=choices(args.enable_components or "",layout.COMPONENTS)
        disabled=choices(args.disable_components or "",layout.COMPONENTS)
        if set(enabled)&set(disabled):raise ValueError("Conflicting component selections")
        if args.memory_mode is not None and ("memory" in enabled or "memory" in disabled or args.components is not None):
            raise ValueError("Choose --memory-mode or explicit memory component selection")
        components=[n for n in layout.COMPONENTS if n in (set(components)|set(enabled))-set(disabled)]
        if old:memory_policy.current(old,layout.selected(old,"components",layout.COMPONENTS))
        memory_mode,components=memory_policy.select(old,components,args.memory_mode)
        explicit_disable=args.memory_mode in ("none","native") or "memory" in disabled or (args.components is not None and "memory" not in components)
        if args.prune_unused_memory and ("memory" in components or not explicit_disable):
            raise ValueError("--prune-unused-memory requires explicit disabled shared memory")
        selected_skills=skill_inventory.selection(args.skills,args.exclude_skills,skill_inventory.selected_from_manifest(old))
        if explicit_disable and "project-memory" in selected_skills:
            selected_skills.remove("project-memory")
            print("MEMORY POLICY: project-memory excluded; shared memory disabled.")
        elif "memory" not in components and "project-memory" in selected_skills:
            print("MEMORY POLICY WARNING: project-memory selected without shared memory; choose an explicit memory mode.")
        print("MEMORY POLICY:",memory_mode,"recommended:",memory_policy.recommend(engines))
        saved_names=old.get("known_skill_names",[])
        if not isinstance(saved_names,list) or any(not isinstance(n,str) or not skill_inventory.NAME.fullmatch(n) for n in saved_names):
            raise ValueError("Invalid manifest external skill names")
        known=skill_inventory.parse_names(args.known_skill_names if args.known_skill_names is not None else ",".join(saved_names))
        inventory=skill_inventory.inventory(root,engines,selected_skills,previous,known,installation_layout)
        print("SKILL INVENTORY:",json.dumps(inventory,ensure_ascii=True))
        data = payload(profiles, integrations, engines, selected_skills, selected_agents, components, installation_layout)
        data[".ai-toolkit/profile.md"] += ("\n## Installation selection\n\nLayout: "+installation_layout+"\nAgents: "+(", ".join(selected_agents) or "none")+"\nSkills: "+(", ".join(selected_skills) or "none")+"\nOptional modules: "+(", ".join(components) or "none")+"\nMemory mode: "+memory_mode+"\nUse only installed modules and roles.\n").encode()
        retained_skills=[rel for rel in previous if any(rel.startswith(p+"/") for p in (*skill_inventory.ROOTS,".ai-toolkit/skills")) and rel not in data and safe_path(root,rel).exists()]

        retained_modules=[rel for rel in previous if rel not in data and safe_path(root,rel).exists() and any(rel.startswith(p+"/") for p in ("agents",".claude/agents",".codex/agents",".ai-toolkit/agents","memory","templates","hooks",".ai-toolkit/memory",".ai-toolkit/templates",".ai-toolkit/hooks"))]
        planned, conflicts, managed = [], [], {}
        expected = {MANIFEST: manifest_before}
        memory_notes=memory_policy.note_paths(installation_layout)
        memory_skills=memory_policy.skill_paths(installation_layout)
        preserved_notes=set()
        if explicit_disable:
            canonical=payload(profiles, integrations, ["claude","codex"], ["project-memory"], [], ["memory"], installation_layout)
            for rel in sorted(memory_notes|memory_skills):
                path=safe_path(root,rel)
                if not path.exists():continue
                if args.prune_unused_memory and memory_policy.pristine(root,rel,previous,canonical):
                    observed=snapshot(path)
                    if observed is None or observed[0]!=canonical[rel] or digest(observed[0])!=previous[rel]:
                        raise ValueError("Memory file changed during planning: "+rel)
                    expected[rel]=observed
                    planned.append((rel,None))
                    print("PRUNE PLANNED",rel)
                    if rel in retained_skills:retained_skills.remove(rel)
                    if rel in retained_modules:retained_modules.remove(rel)
                elif rel in memory_notes:
                    preserved_notes.add(rel)
                    print("PRESERVE DISABLED NOTE",rel)
                    if rel in retained_modules:retained_modules.remove(rel)
                elif rel not in previous:
                    print("REVIEW EXTERNAL MEMORY SKILL",rel)
        if retained_skills:
            print("REVIEW REQUIRED: move or remove deselected managed skill files manually before applying:",json.dumps(retained_skills))
        if retained_modules:
            print("REVIEW REQUIRED: move or remove deselected managed agent/module files manually before applying:",json.dumps(retained_modules))
        # Separate project-owned AGENTS.md from updatable toolkit guidance.
        root_agents = safe_path(root, "AGENTS.md")
        agents_before = snapshot(root_agents)
        if agents_before is not None and digest(agents_before[0]) != previous.get("AGENTS.md"):
            if agents_before[0] != data["AGENTS.md"] or has_import(agents_before[0], b"@.ai-toolkit/AGENTS.md"):
                if installation_layout=="legacy":
                    data[".ai-toolkit/AGENTS.md"] = data["AGENTS.md"]
        for rel, content in sorted(data.items()):
            dest = safe_path(root, rel)
            observed = snapshot(dest)
            expected[rel] = observed
            checksum = digest(content)
            if observed is None:
                print("ADD      ", rel)
                planned.append((rel, content))
            else:
                original = observed[0]
                actual = digest(original)
                if rel in ("AGENTS.md", "CLAUDE.md") and actual != previous.get(rel):
                    # An edited managed document or a pre-existing project document is project-owned.
                    if rel == "CLAUDE.md":
                        merged = append_import(original, b"@AGENTS.md")
                    elif ".ai-toolkit/AGENTS.md" in data:
                        merged = append_import(original, b"@.ai-toolkit/AGENTS.md",
                            b"Read the referenced toolkit guidance when relevant. Project-specific constraints take precedence over generic recommendations.")
                    else:
                        merged = original
                    if merged != original:
                        plan_backup(root, rel, original, planned, expected)
                        print("MERGE    ", rel)
                        planned.append((rel, merged))
                    else:
                        print("PRESERVE ", rel)
                    # No managed checksum for project-owned root instruction files.
                    continue
                elif actual == checksum:
                    print("UNCHANGED", rel)
                    if rel not in previous:
                        # Identical pre-existing files are not silently claimed.
                        continue
                elif rel.startswith(("memory/",".ai-toolkit/memory/")):
                    print("PRESERVE ", rel)
                    continue
                elif actual == previous.get(rel) and (mode == "update" or rel in ("AGENTS.md", "CLAUDE.md")):
                    print("UPDATE   ", rel)
                    planned.append((rel, content))
                else:
                    print("CONFLICT ", rel)
                    conflicts.append((rel, content))
            managed[rel] = checksum
        pruned={rel for rel,content in planned if content is None}
        for rel in sorted(set(previous) - set(data) - pruned - preserved_notes):
            if explicit_disable and rel in memory_notes|memory_skills and not safe_path(root,rel).exists():
                print("ALREADY ABSENT",rel)
            else:
                print("RETAIN   ", rel, "(not removed; review manually)")
        def memory_summary(applied,removed_directories=0):
            if not explicit_disable:return
            print("MEMORY SUMMARY:",json.dumps({
                "status":"applied" if applied else "preview",
                "mode":memory_mode,
                "templates_removed" if applied else "templates_planned":len(pruned&memory_notes),
                "skill_files_removed" if applied else "skill_files_planned":len(pruned&memory_skills),
                "notes_preserved":len(preserved_notes),
                "empty_directories_removed":removed_directories,
            },sort_keys=True))
        if not args.apply:
            memory_summary(False)
            print("PREVIEW ONLY. No files were changed.")
            return 0
        if not inventory["passed"] or retained_skills or retained_modules:
            print("ABORTED: resolve skill collisions or retained deselected files before applying; --force cannot bypass this check.")
            return 2
        if conflicts and (not args.force or any(rel not in previous for rel, _ in conflicts)):
            print("ABORTED: resolve conflicts before applying; --force cannot overwrite unmanaged files.")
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
        record = {"version": VERSION, "profiles": profiles, "integrations": integrations, "engines": engines, "layout": installation_layout, "agents": selected_agents, "components": components, "memory_mode": memory_mode, "skills": selected_skills, "known_skill_names": known, "files": managed}
        writes = planned + (conflicts if args.force else [])
        # Establish the ignored state directory before writing private backups,
        # and write backups before merging root instruction files.
        writes.sort(key=lambda item: (0 if item[0] == ".ai-toolkit/state/.gitignore" else
                                     1 if item[0].startswith(".ai-toolkit/state/backups/") else
                                     3 if item[0] in ("AGENTS.md", "CLAUDE.md") else 2, item[0]))
        writes.append((MANIFEST, (json.dumps(record, indent=2, sort_keys=True) + "\n").encode()))
        for rel, _ in writes:
            if rel not in expected:
                expected[rel] = snapshot(safe_path(root, rel))
        apply_transaction(root, writes, expected)
        # Report completed file deletions only after the transaction succeeds.
        # Directory cleanup is best effort, restricted to direct parents of
        # pruned files. Never recursively remove directories or user content.
        removed_directories=0
        parents={str(Path(rel).parent) for rel in pruned&(memory_notes|memory_skills)}
        for rel in sorted(pruned):
            print("PRUNED",rel)
        for rel in sorted(parents):
            try:
                directory=safe_path(root,rel)
                directory.rmdir()
            except FileNotFoundError:
                continue
            except (OSError,ValueError):
                print("KEEP DIRECTORY",rel,"(non-empty or cleanup unavailable)")
            else:
                removed_directories+=1
                print("REMOVED EMPTY DIRECTORY",rel)
        memory_summary(True,removed_directories)
        print(f"INSTALLED {VERSION}: {len(planned)-len(pruned)} changed; {len(conflicts)} overwritten; {len(pruned)} pruned.")
        return 0
    except (OSError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}")
        return 2
