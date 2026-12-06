---
name: unit-testing
description: Create focused language-appropriate regression tests.
---

# unit-testing

Read AGENTS.md and relevant active profiles. Find existing PHPUnit/Pest, pytest, Vitest/Jest or another configured test runner, reproduce expected behavior, write boundary and failure cases, run relevant tests if available. Report command, exit result and untested paths; do not claim success without execution.

Return evidence, verification status and unresolved decisions.

For each affected language, inspect `environment` and `quality-run --checks auto` before executing. A detected mismatch blocks the associated checks; a passing check on a recent runtime does not validate older supported versions. Use actual CI/interpreter matrices to cover the minimum and target. Keep project-specific Ruff, MyPy, PHPStan, ESLint, TypeScript and Terraform configuration; do not silently override it.
