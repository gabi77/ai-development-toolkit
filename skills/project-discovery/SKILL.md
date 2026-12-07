---
name: project-discovery
description: Discover project stack, runtime, commands and constraints.
---

# project-discovery

Read AGENTS.md and relevant active profiles. Inspect composer.json, pyproject.toml, requirements.txt, package.json, tsconfig.json, IaC metadata, lockfiles, CI and existing instructions when applicable. Identify language/framework version evidence and mismatches. Output a short inventory with commands that actually exist. Never run install or migrations automatically.

Return evidence, verification status and unresolved decisions.

## Runtime and version evidence

When installed, run `python3 .ai-toolkit/runtime/cli.py environment` before choosing a language standard or toolchain. Distinguish observed local versions, project constraints, pinned versions, CI/Docker hints and locked packages. Use `compatibility --language LANG --target VERSION` to screen a numeric candidate, not to certify compatibility. Check the appropriate official support/migration documentation; preserve existing minimums and configurations. Report unresolved expressions, inherited configuration and unobserved deployment versions. Use native package managers and tests to validate the supported range.

For PHP, distinguish direct full-framework declarations from isolated components and development-only requirements. Use the applicable standards listed by php-detect and the active profile; confirm against the project.
