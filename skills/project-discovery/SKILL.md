---
name: project-discovery
description: Discover project stack, runtime, commands and constraints.
---

# project-discovery

Read AGENTS.md and relevant active profiles. Inspect composer.json, pyproject.toml, requirements.txt, package.json, tsconfig.json, IaC metadata, lockfiles, CI and existing instructions when applicable. Identify language/framework version evidence and mismatches. Output a short inventory with commands that actually exist. Never run install or migrations automatically.

Return evidence, verification status and unresolved decisions.
