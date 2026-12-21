# CLI reference

[Français](cli-reference.fr.md)

Run commands from the installed target project, prefixed with `python3 .ai-toolkit/runtime/cli.py`. Use `--help` on each command for exact arguments. Placeholders are not literal values. Most configuration or external actions require explicit flags; inspect the preview before applying or executing. Do not send sensitive code to providers.

| Command | Purpose |
| --- | --- |
| `memory-index` | Index notes in SQLite |
| `memory-search QUERY` | Search indexed notes |
| `resume` | Recover bounded context |
| `memory-add NOTE TEXT --apply` | Append an approved note |
| `memory-import FILE --note NOTE` | Preview a manually staged Markdown import; apply with exact SHA |
| `session-submit NOTE TEXT` | Queue a summary |
| `session-list` | List summary candidates |
| `session-decide ID --approve` | Accept a summary; --reject to decline |
| `workflow-start TASK` | Start a tracked task |
| `workflow-status` | Show current stage |
| `workflow-advance STAGE --evidence TEXT` | Record stage evidence |
| `automate BRIEF` | Preview advisory chain |
| `automation-status` | Show chain results |
| `review --base main --head HEAD` | Preview cross-review |
| `patch-propose BRIEF` | Preview patch generation |
| `workspace-create NAME` | Preview worktree creation |
| `workspace-list` | List managed worktrees |
| `workspace-patch NAME PATCH` | Check and preview patch |
| `workspace-quality NAME --checks auto` | Preview worktree checks |
| `workspace-commit NAME --message MSG --approve` | Commit after successful gate |
| `workspace-rollback NAME` | Preview rollback of uncommitted patch |
| `workspace-remove NAME` | Preview clean worktree removal |
| `stack` | Detect profiles and checks |
| `environment --save` | Inspect and optionally save local version evidence |
| `compatibility --language LANG --target VERSION` | Screen a numeric version candidate |
| `php-detect` | PHP version evidence only |
| `php-compatibility --target VERSION` | PHP candidate diagnostic |
| `installation-status` | Read the installed layout, selected roles, skills and optional modules |
| `skill-inventory` | Read-only skill inventory and collision preview; optional --skills, --exclude-skills and --known-skill-names |
| `config-audit` | Static project configuration audit; optional --save or --fail-on-review |
| `config-audit-status` | Recompute findings and compare saved configuration report |
| `privacy-policy` | Inspect or explicitly preview/apply a project classification and provider allowlist |
| `privacy-check FILE --provider PROVIDER` | Local privacy preflight before sharing |
| `privacy-snapshot --include FILE` | Preview a detached private snapshot; confirm SHA before creation |
| `security-doctor` | Check scanner availability and expected version |
| `security-scan --execute` | Scan the selected toolkit collection and verify native mirrors |
| `skill-audit --path DIRECTORY --execute` | Audit a local candidate skill without installing it |
| `security-report` | Read the last summarized security report |
| `security-status` | Check current content against the last audit |
| `map` | Inventory source files |
| `quality` | PHP syntax report (legacy command) |
| `quality-run --checks auto` | Preview language-specific checks |
| `quality-import KIND FILE` | Preview existing report import |
| `health` | Inspect available tools |
| `usage` | Show reported token usage |
| `dashboard` | Read local status in JSON |
| `dashboard-html` | Write offline HTML report |
| `mcp CLIENT INTEGRATION` | Preview integration configuration |
| `mcp-probe` | Preview Context7 handshake |
| `hook` | Preview Git pre-commit setup |
| `session-hook` | Preview Claude SessionStart setup |
| `extension-list` | List coverage of all 25 evaluated candidates |
| `extension-plan NAME` | Show review checklist and local lock for a candidate |
| `artifact-import KIND FILE --apply` | Import local graph or DTCG token summary (preview without --apply) |
| `artifact-status` | Check imported summaries against current file fingerprints |
| `architecture-query QUERY` | Search nodes and connections in an imported current graph |
| `design-diff --baseline FILE --candidate FILE` | Compare explicit token type/value changes |
| `plugin-list` | List integration catalogue |
| `plugin-lock NAME VERSION` | Preview exact version or Git commit metadata |

See the [worktree guide](v3.md) and [runtime guide](runtime.md) for confirmation flags, network authorization and test-environment requirements.

PHP runtime options for `quality-run`, `workspace-quality`, `environment` and `php-detect`: `--php-runtime auto|local|docker|compose`, `--php-container`, `--php-service`, `--php-workdir` and `--compose-file`. Diagnostic commands support explicit `--probe`. See [PHP runtime guide](php-runtime.md).

Installer options (not runtime commands): `--layout central|legacy`, `--agents all|none|LIST`, `--components all|none|LIST`. Existing manifest layout changes require a separate reviewed migration. See [modular layout](modular-layout.md).

## Source-checkout migration commands (separate from installed runtime)

See [migration guide](migration.md). Prefix each subcommand with `python3 scripts/migrate.py /path/to/project`.

| Command | Purpose |
| --- | --- |
| `migration-doctor` | Read-only eligibility and ownership diagnosis |
| `migration-plan` | Read-only deterministic plan and SHA-256 |
| `migration-backup` | Explicit private backup of changed files |
| `migration-apply` | Apply approved plan after backup and mandatory skill audit |
| `migration-verify` | Verify recorded file integrity |
| `migration-rollback` | Restore backed-up files if the migrated bytes still match |
| `migration-status` | Inspect local journals |

`quality-run`, `workspace-quality`: `--record-history` requires `--execute`. `dashboard`, `dashboard-html`: `--history-limit` (1–200, default 20).

Installer/updater: `--memory-mode none|native|shared|hybrid`, `--enable-components`, `--disable-components`, `--prune-unused-memory`. `installation-status` reports the declared policy and advisory recommendation. See [memory policy](memory-policy.md).

| `memory-audit [--staged] [--save] [--fail-on-review]` | Audit local shared notes / Audit local des notes partagées |

See [AI privacy](privacy-security.md): external calls require explicit policy; `review --execute` also requires `--confirm-sha`.

| `privacy-sandbox --include FILE --image ID --command COMMAND` | Preview an offline, detached rootless container / Prévisualiser un conteneur rootless isolé hors ligne |

| `privacy-network` | Describe the fixed outbound transport policy / Afficher la politique réseau sortante |

| `privacy-api-config` | Preview/apply exact API model selection / Configurer le modèle API |
| `privacy-api FILE --provider PROVIDER` | Preview reviewed API request / Prévisualiser une requête API |

| `privacy-local FILE --image ID --model PATH --model-sha SHA` | Preview offline GGUF inference / Prévisualiser une inférence locale GGUF |

| `privacy-audit` | Read bounded security metadata / Lire le journal de sécurité borné |
