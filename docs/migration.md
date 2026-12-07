# Migrate a legacy installation to the central layout

[Version française](migration.fr.md) · [Modular layout](modular-layout.md) · [Safe installation](safe-install.md)

This is a manual, reviewed migration procedure, not an automated migration command. V5.0.1 retains both layouts. An existing installation can continue receiving updates in its current layout; migration is optional. The installer deliberately refuses a layout change on an existing manifest.

## 1. Inventory and prerequisites

Use a separate checkout of the toolkit, a non-production project and a dedicated migration branch. Stop concurrent edits, agent sessions and toolkit operations. Preserve a verified independent backup of the complete original project, including untracked files, private notes, ignored state, the manifest, client settings and existing Git hook configuration. A Git commit alone is not a backup of ignored or untracked data. Keep backups private, outside the web root and outside client discovery paths.

From the toolkit checkout, with the original project path substituted:

```bash
python3 scripts/doctor.py /path/to/original-project
python3 scripts/update.py /path/to/original-project
```

The second command is a preview, not a migration. Review differences against .ai-toolkit/manifest.json, including the files map of recorded SHA-256 values, selected profiles, engines, integrations, and newer agent/skill/module selections if present. A missing manifest (including V1) or an invalid/inconsistent manifest requires manual ownership reconciliation before proceeding. Matching a checksum is evidence of recorded content, not permission to move an unrelated file. A file absent from the manifest is not automatically disposable: edited memory and project-owned instructions may deliberately be excluded.

Classify each relevant file: unchanged managed, customized managed, project-owned, third-party, missing, or unknown. Include native client discovery directories, old retained files, hidden files inside skills, and personal/plugin settings that the toolkit does not inventory. Record original and intended paths, checksums, and the proposed action. Stop for unresolved ownership, unsafe paths, symlinks, unknown customizations or occupied destinations.

## 2. Path mapping

| Legacy path | Central destination | Recommendation |
| --- | --- | --- |
| agents/ | .ai-toolkit/agents/ | Recreate stock roles; reconcile custom contracts |
| skills/ | .ai-toolkit/skills/ | Recreate selected stock skills; separately review custom content and native mirrors |
| standards/, profiles/, workflows/ | Corresponding directories inside .ai-toolkit/ | Recreate stock guidance; review local additions |
| memory/ | .ai-toolkit/memory/ | Preserve every authorized note, including modified or untracked notes |
| templates/ | .ai-toolkit/templates/ | Only toolkit-owned templates; never move application templates |
| hooks/ | .ai-toolkit/hooks/ | Recreate optional files; review active Git hook paths separately |
| integrations/ | .ai-toolkit/integrations/ | Recreate selected guides; preserve project-specific configuration separately |
| AGENTS.md, CLAUDE.md | Same root paths | Preserve project documentation; review imports and legacy references |
| .claude/agents/, .claude/skills/, .codex/agents/, .agents/skills/ | Same native paths | Recreate selected managed copies; preserve unrelated client files |
| .ai-toolkit/runtime/, profile.md, manifest.json | Same locations inside .ai-toolkit/ | Let the fresh installer generate the new runtime, selection and manifest |
| .ai-toolkit/state/ | Same logical location | Archive old state privately; regenerate reports; do not treat old audits as current |

The mapping is file-by-file, not permission to move whole directories. Do not copy the old manifest into a fresh central installation. Do not edit its layout field, delete it to bypass the layout guard, or use --force to resolve an ownership conflict.

## 3. Prepare a separate candidate

Prefer a separate clean checkout or reconstructed application-only candidate that does not contain a previous toolkit installation. Keep the original unchanged. If a clean application-only baseline is unavailable, reconstruct the candidate on a separate copy using the reviewed ownership inventory: preserve project files, archive the complete old installation, and exclude only explicitly identified toolkit-managed stock files from the candidate. Resolve customized managed files and unknown ownership individually. Do not remove the original manifest or overwrite the original project. Do not simply copy an old installation into another folder and remove its manifest.

Preserve customized AGENTS.md and CLAUDE.md in the candidate. Review their references to legacy paths; the installer appends missing imports but does not rewrite project-owned prose. Native client settings may refer to old paths and must be reconciled separately. Keep third-party agents and skills in their proper discovery paths only after reviewing name conflicts; quarantine uncertain content outside discovery paths.

## 4. Preview and install the new layout

The following example is a review-oriented Claude-only setup. Adapt the profile, roles, skills and modules to the previously reviewed inventory. This is a new installation in the prepared candidate, not an update of the original project.

```bash
python3 scripts/install.py /path/to/candidate --layout central --profile auto --engines claude --agents reviewer,security-auditor,performance-auditor --skills project-discovery,dependency-audit,unit-testing --components none
```

Review all proposed additions, merges, conflicts and exclusions. Select memory explicitly with --components memory if you need to restore notes; select other modules and integration guides as needed. When the plan is accepted, repeat the same command with --apply. If a reviewed SkillSpector installation is available and the selection is nonempty, also use --require-skill-audit. A failed or unavailable mandatory audit blocks the installation; do not bypass it just to complete migration.

After installation, reconcile customized material one file at a time. Preserve original bytes in the independent backup and retain user-authored text. Do not overwrite managed native mirrors with unreviewed content. A customized managed contract or skill may cause doctor/update conflicts; review and resolve ownership explicitly rather than editing manifest hashes to hide changes. Restore authorized memory notes in the selected central memory directory; edited notes are intentionally preserved by updates. Rebuild the memory index if memory is enabled. Review any existing hooks, MCP configuration and client settings manually before activation; no new activation is part of migration.

## 5. Verify the candidate

```bash
python3 scripts/doctor.py /path/to/candidate
python3 /path/to/candidate/.ai-toolkit/runtime/cli.py --project /path/to/candidate installation-status
python3 /path/to/candidate/.ai-toolkit/runtime/cli.py --project /path/to/candidate skill-inventory
python3 /path/to/candidate/.ai-toolkit/runtime/cli.py --project /path/to/candidate quality-run --checks auto
```

Review the reported layout, selected roles/modules, unresolved collisions and differences. A doctor warning about a preserved customization is not proof of failure or safety; reconcile it before acceptance. The quality command shown is a preview. Execute selected project checks separately in the authorized test runtime. For PHP in Docker, follow [the PHP runtime guide](php-runtime.md).

If memory is enabled, run memory-index and verify that the expected notes remain available. Audit the selected nonempty toolkit skill collection with security-scan --execute when the reviewed scanner is available, then security-status. Audit external skills separately; do not claim a complete plugin audit. With no selected skills, record the audit as not applicable, not passed. Open a test client session to check native discovery, imports and role availability. Verify that application templates, routes, source files and configuration are unchanged and that private state is not served by the web server. Compare the candidate against the original inventory; review Git differences including separately inventoried ignored files. Keep reports private.

## 6. Accept or restore

Only adopt the candidate after human review of the inventory, test evidence, preserved content, ownership decisions and security findings. Until then, keep the original installation usable. If validation fails, discard or quarantine the candidate and continue with the original verified backup/checkout. If changes have already been adopted, restore the separately verified backup with a reviewed file-by-file recovery plan, including client configuration and hooks. Do not run blanket deletion commands, reset an unrelated working tree, or restore stale security reports as current evidence. Re-run the diagnostics after restoration.

This procedure does not provide automatic moves, a migration journal, crash-safe recovery or a rollback command. The proposed V5.1.0 migration engine is not available in V5.0.1.
