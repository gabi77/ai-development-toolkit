#!/usr/bin/env python3
"""Validate native agent files against their canonical role contracts."""
from __future__ import annotations

import sys
import re
import tomllib
from toolkit import PROFILES
import skill_security
import skill_inventory, layout, migration
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROLES = ("implementer", "refactorer", "naming-psr", "reviewer", "security-auditor", "test-engineer", "architect", "planner", "performance-auditor", "documentation-engineer")


def check(root: Path = ROOT) -> list[str]:
    errors = []
    if set(layout.ROLES) != set(ROLES):errors.append("Installer role catalogue differs from validation catalogue")
    for path in ["AGENTS.md", "CLAUDE.md", "standards/php.md", "standards/php-symfony.md", "standards/symfony.md", "standards/magento.md", "standards/laravel.md", "workflows/delivery.md"]:
        if not (root / path).is_file():
            errors.append(f"Missing required file: {path}")
    try:
        config = tomllib.loads((root / ".codex/config.toml").read_text("utf-8"))
        if config.get("agents", {}).get("enabled") is not True:
            errors.append(".codex/config.toml: [agents].enabled must be true")
    except (OSError, ValueError) as exc:
        errors.append(f"Invalid .codex/config.toml: {exc}")

    for role in ROLES:
        base = root / "agents" / f"{role}.md"
        claude = root / ".claude/agents" / f"{role}.md"
        codex = root / ".codex/agents" / f"{role}.toml"
        if not base.is_file() or not base.read_text('utf-8').strip():
            errors.append(f"Missing canonical contract: {base}")
        if not claude.is_file():
            errors.append(f"Missing Claude agent: {claude}")
        else:
            text = claude.read_text('utf-8')
            if not text.startswith("---\n"):
                errors.append(f"Claude frontmatter missing: {claude}")
            else:
                parts = text.split("\n---\n", 1)
                if len(parts) != 2:
                    errors.append(f"Claude frontmatter not closed: {claude}")
                else:
                    header = parts[0]
                    if f"\nname: {role}\n" not in header:
                        errors.append(f"Claude agent name mismatch: {claude}")
                    if "\ndescription: " not in header:
                        errors.append(f"Claude agent missing description: {claude}")
                    if f"agents/{role}.md" not in parts[1]:
                        errors.append(f"Claude agent lacks canonical reference: {claude}")
        try:
            cfg = tomllib.loads(codex.read_text('utf-8'))
            if cfg.get("name") != role or not cfg.get("description"):
                errors.append(f"Codex agent name/description invalid: {codex}")
            if f"agents/{role}.md" not in cfg.get("developer_instructions", ""):
                errors.append(f"Codex agent lacks canonical reference: {codex}")
        except (OSError, ValueError) as exc:
            errors.append(f"Invalid Codex agent {codex}: {exc}")
    if (root / "CLAUDE.md").is_file() and "@AGENTS.md" not in (root / "CLAUDE.md").read_text("utf-8"):
        errors.append("CLAUDE.md must import AGENTS.md")
    try:
        skill_security.collection(root,require_all=True)
    except (OSError,ValueError) as exc:
        errors.append("Full skill mirror validation: "+str(exc))
    skills = sorted((root / "skills").glob("*/SKILL.md"))
    if {s.parent.name for s in skills} != set(skill_inventory.NAMES):errors.append("Installer skill catalogue differs from canonical skills")
    if len(skills) != 18:
        errors.append("Expected 18 canonical skills")
    for skill in skills:
        name = skill.parent.name
        content = skill.read_bytes()
        if not content.startswith(b"---\n") or ("name: " + name + "\n").encode() not in content:
            errors.append(f"Invalid skill metadata: {skill}")
        for prefix in (".claude/skills", ".agents/skills"):
            native = root / prefix / name / "SKILL.md"
            if not native.is_file() or native.read_bytes() != content:
                errors.append(f"Skill mirror mismatch: {native}")
    for profile in PROFILES:
        if not (root / "profiles" / (profile + ".md")).is_file():
            errors.append(f"Missing profile: {profile}")
    for name in ("PROJECT", "ARCHITECTURE", "DECISIONS", "LESSONS_LEARNED", "KNOWN_ISSUES", "PROGRESS", "TASK_PLAN", "FINDINGS"):
        if not (root / "memory" / (name + ".md")).is_file():
            errors.append(f"Missing memory template: {name}")
    version_path=root / "VERSION"
    version=version_path.read_text().strip() if version_path.is_file() else ""
    if not re.fullmatch(r"(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)",version):
        errors.append("Missing or invalid VERSION")
    else:
        if version not in migration.SUPPORTED:errors.append("VERSION missing from migration compatibility")
        if not re.search(r"^## (?:v)?"+re.escape(version)+r"(?:\\s|$)",(root/"CHANGELOG.md").read_text(),re.M):
            errors.append("VERSION missing from CHANGELOG")
        for name in ("README.md","README.fr.md"):
            if "Version "+version not in (root/name).read_text():errors.append("VERSION missing from "+name)
    return errors


if __name__ == "__main__":
    issues = check()
    for item in issues:
        print('ERROR:',item)
    print(f"{'FAIL' if issues else 'OK'}: {len(ROLES)} roles verified, {len(issues)} error(s)")
    sys.exit(1 if issues else 0)
