# AI Development Toolkit

English | [Français](README.fr.md)

[![Version 6.9.0](docs/badges/version.svg)](VERSION) [![PHP 8.4+](docs/badges/php.svg)](profiles/php-core.md) [![Python 3.11+](docs/badges/python.svg)](scripts/install.py) [![MIT](docs/badges/license.svg)](LICENSE)

[![Claude Code](docs/badges/claude.svg)](docs/industrialisation.md) [![Codex](docs/badges/codex.svg)](docs/industrialisation.md) [![10 agents](docs/badges/agents.svg)](agents/) [![18 skills](docs/badges/skills.svg)](skills/) [![18 profiles](docs/badges/profiles.svg)](profiles/) [![66 CLI commands](docs/badges/cli.svg)](runtime/cli.py)

[![Node.js: supported](docs/badges/node.svg)](standards/javascript.md) [![TypeScript: supported](docs/badges/typescript.svg)](profiles/typescript.md) [![Docker: supported](docs/badges/docker.svg)](profiles/docker.md) [![Terraform: supported](docs/badges/terraform.svg)](profiles/terraform.md)

[![Quality engine: adaptive](docs/badges/adaptive.svg)](docs/adaptive-quality.md) [![SkillSpector: 2.13.9](docs/badges/skillspector.svg)](docs/skill-security.md) [![Release gate: required](docs/badges/security-gate.svg)](docs/releases.md) [![PHP CI: 8.4 / 8.5 / 8.6](docs/badges/php-matrix.svg)](.github/workflows/validate.yml)

[![Bitbucket: example](docs/badges/bitbucket.svg)](templates/bitbucket/bitbucket-pipelines.yml.example) [![MCP: optional](docs/badges/mcp.svg)](integrations/README.md)

[![Extension catalogue: 25](docs/badges/extensions.svg)](docs/extensions.md) [![Architecture graph: import](docs/badges/graph.svg)](integrations/understand-anything/README.md) [![Design tokens: import / diff](docs/badges/design.svg)](integrations/design-extract/README.md)

[![PHP runtime: local / Docker](docs/badges/php-runtime.svg)](docs/php-runtime.md)

[![PHP guidance: framework-aware](docs/badges/php-guidance.svg)](docs/php-guidance.md)

[![Skills: selectable](docs/badges/skill-selection.svg)](docs/skill-selection.md)

[![Layout: modular / central](docs/badges/modular-layout.svg)](docs/modular-layout.md)

[![Migration: assisted](docs/badges/migration.svg)](docs/migration.md)

[![Config audit: static](docs/badges/config-audit.svg)](docs/config-security.md)

[![CI](https://github.com/gabi77/ai-development-toolkit/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/gabi77/ai-development-toolkit/actions/workflows/validate.yml) · [Releases](https://github.com/gabi77/ai-development-toolkit/releases) · [Changelog](CHANGELOG.md)

Reusable agents, skills and local development tools for Claude Code and OpenAI Codex. The project started with PHP/Symfony; it now supports Python, JavaScript/TypeScript and infrastructure projects as well. The same installation works for mixed stacks.

The toolkit lives in the target repository. It does not replace your framework, tests or CI, and does not install third-party tools.

## What the toolkit does

| Capability | What is included |
| --- | --- |
| Agents and skills | 10 role contracts, 18 canonical skills and 36 matching native copies for Claude Code and Codex |
| Project discovery | 18 profiles, PHP/Python/Node.js/TypeScript/Terraform/Docker version evidence and constraint diagnostics |
| Quality | Automatic check selection, existing tool configuration, known version mismatch blockers, local test reports |
| Controlled changes | Optional patch proposals, human approval, isolated Git worktrees, local commits and rollback |
| Local memory | Eight Markdown note templates, SQLite search, approved session summaries and offline dashboard |
| Skill security | Pinned SkillSpector 2.13.9, static audit, mirror integrity, SHA-256 report binding and optional install/update gate |
| Release automation | Required PHP matrix and skill audit on the same commit; exact-run release verification |
| Integrations | 25-extension catalogue, local Understand Anything graph and Design Extract token bridges, optional MCP and host-plugin setup guides |
| Portability | 66 CLI commands, GitHub Actions, Bitbucket example, local Git and other hosts with their own CI |

## Quick start

Requires Git and Python 3.11+ (with SQLite FTS5 for memory search). Install your AI client and project-specific tools separately. A released tag can be checked out before installation if you need a pinned version.

```bash
git clone https://github.com/gabi77/ai-development-toolkit.git ai-development-toolkit
cd ai-development-toolkit
python3 scripts/install.py /path/to/project --layout central --profile auto
python3 scripts/install.py /path/to/project --layout central --profile auto --apply
```

The first command previews the changes; the second writes them. Existing project-owned `CLAUDE.md` and `AGENTS.md` are merged non-destructively; use `--engines claude` for a Claude-only project. See [safe installation](docs/safe-install.md). Run the desired AI client from the target project. The installed agents read the active profiles from `.ai-toolkit/profile.md`.

### Compact and modular installation

For a new project, use `--layout central`. Existing installations keep their layout; the historical layout remains the CLI default for backward compatibility. The repository still contains the full catalogue, but the installer can select individual agents, skills and optional modules.

```bash
python3 scripts/install.py /path/to/project \
  --layout central --profile auto --engines claude \
  --agents reviewer,security-auditor,performance-auditor \
  --skills project-discovery,dependency-audit,unit-testing \
  --components none
```

This previews a compact review-oriented installation without memory, template or hook files. Add `--apply` after inspecting the plan. Use `--components memory,templates,hooks` to choose optional modules; all are selected by default. Use `--agents all` or `--agents none` for the whole role catalogue or no native agents.

```text
project/
├── AGENTS.md                   # Root guidance / project instructions
├── CLAUDE.md                   # Only for Claude
├── .claude/agents/             # Selected Claude agents
├── .claude/skills/             # Selected Claude skills
├── .ai-toolkit/
│   ├── AGENTS.md               # Toolkit-specific guidance
│   ├── agents/                 # Selected canonical contracts
│   ├── skills/                 # Selected canonical skills
│   ├── standards/
│   ├── profiles/
│   ├── workflows/
│   ├── runtime/
│   ├── profile.md
│   ├── manifest.json
│   └── state/                  # Local ignored reports / backups
└── templates/                  # Existing application directory, untouched
```

Codex installations additionally use the selected native `.codex/agents/` and `.agents/skills/` paths. The optional module directories and selected integration guides live under `.ai-toolkit/` in central mode. No hook or MCP activation is automatic. Check the selection with `installation-status` or `doctor.py`. Layout changes on an existing manifest are refused rather than silently moving project files. See [central layout and migration boundaries](docs/modular-layout.md).

## Supported stacks

| Project | Profiles | Available checks |
| --- | --- | --- |
| PHP | [php-core](profiles/php-core.md), [symfony](profiles/symfony.md), [magento](profiles/magento.md), [laravel](profiles/laravel.md) | `lint`, `phpunit`, `phpstan`, `php-cs-fixer`, `composer-platform`, `composer-audit` |
| Python | [python-core](profiles/python-core.md), [django](profiles/django.md), [fastapi](profiles/fastapi.md), [flask](profiles/flask.md) | `python-syntax`, `pytest`, `ruff`, `ruff-format`, `mypy`, `bandit`, `pip-audit` |
| JavaScript / TypeScript | [javascript-core](profiles/javascript-core.md), [typescript](profiles/typescript.md), [react](profiles/react.md), [vue](profiles/vue.md), [nextjs](profiles/nextjs.md) | `node-syntax`, `eslint`, `prettier`, `tsc`, `vitest`, `jest`, `npm-audit` |
| Infrastructure | [docker](profiles/docker.md), [terraform](profiles/terraform.md) | `hadolint`, `compose-config`, `terraform-fmt`, `terraform-validate` |
| Cross-cutting | [aws](profiles/aws.md), [api-rest](profiles/api-rest.md), [seo-geo](profiles/seo-geo.md) | — |

Detection reads root-level project metadata, dependencies and bounded PHP source hints. For nested monorepos, select profiles explicitly or install per subproject. AWS, REST and SEO/GEO are guidance profiles, not automated cloud or network audits. For new PHP projects, use **PHP 8.4+** as the baseline. PHP 8.5, 8.6 and later stable releases can be recommended when supported by the project. Existing projects keep their declared minimum until an upgrade is approved. See [PHP support policy](https://www.php.net/supported-versions.php). The toolkit CI matrix targets PHP 8.4, 8.5 and 8.6; this does not certify every application or framework.

Examples:

```bash
python3 scripts/install.py /path/to/project --profile python-core,fastapi --apply
python3 scripts/install.py /path/to/project --profile magento,typescript,aws --apply
python3 scripts/install.py /path/to/project --layout central --profile auto --engines codex --apply
```

### Framework-aware PHP guidance

`AGENTS.md` is now a short shared contract. PHP projects use [the common PHP standard](standards/php.md); framework rules are separate: [Symfony](standards/symfony.md), [Magento](standards/magento.md), [Laravel](standards/laravel.md). The installed active profile lists relevant standards. A standalone Symfony or Magento library, or a framework used only in development dependencies, does not automatically select a full application framework.

```bash
python3 .ai-toolkit/runtime/cli.py php-detect
python3 .ai-toolkit/runtime/cli.py php-compatibility --target 8.5.0
```

The diagnostic distinguishes declared constraints, observed PHP, locked framework/component versions and selected tool PHP requirements. An observed PHP 8.5 runtime with a declared minimum of 8.2 is not itself a conflict; support for the lower bound still needs testing. Known incompatibilities with locked PHPStan, PHPUnit or PHP-CS-Fixer requirements block the affected tool, not unrelated syntax checks. No target-version rewriting or framework installation. See [PHP guidance and version evidence](docs/php-guidance.md).

## Agents

| Agent | Role | Intended access |
| --- | --- | --- |
| [implementer](agents/implementer.md) | Features and bug fixes | Code |
| [refactorer](agents/refactorer.md) | Behaviour-preserving refactoring | Code |
| [naming-psr](agents/naming-psr.md) | Naming and style conventions; PSR for PHP | Code |
| [reviewer](agents/reviewer.md) | Independent review of changes | Read-only |
| [security-auditor](agents/security-auditor.md) | Application security review | Read-only |
| [test-engineer](agents/test-engineer.md) | Tests and failure analysis | Tests |
| [architect](agents/architect.md) | Architecture, interfaces, dependencies | Read-only |
| [planner](agents/planner.md) | Work breakdown and acceptance criteria | Read-only |
| [performance-auditor](agents/performance-auditor.md) | Performance and resource analysis | Read-only |
| [documentation-engineer](agents/documentation-engineer.md) | Technical docs, decisions and release notes | Docs |

Writes require approval where specified by the role. Actual permissions depend on the AI client; role instructions are not a security sandbox. `naming-psr` retains its historical name for compatibility.

## Skills

| Skill | Purpose |
| --- | --- |
| [project-discovery](skills/project-discovery/SKILL.md) | Inspect project metadata and tooling |
| [architecture-mapping](skills/architecture-mapping/SKILL.md) | Map components and dependencies |
| [task-planning](skills/task-planning/SKILL.md) | Define tasks and acceptance criteria |
| [technical-specification](skills/technical-specification/SKILL.md) | Write requirements and constraints |
| [jira-ticket](skills/jira-ticket/SKILL.md) | Prepare actionable issue reports |
| [clean-code](skills/clean-code/SKILL.md) | Reduce unnecessary complexity |
| [php-upgrade](skills/php-upgrade/SKILL.md) | Check PHP upgrade compatibility |
| [dependency-audit](skills/dependency-audit/SKILL.md) | Review project dependencies |
| [sql-optimization](skills/sql-optimization/SKILL.md) | Review queries and access patterns |
| [api-design](skills/api-design/SKILL.md) | Design and preserve API contracts |
| [security-review](skills/security-review/SKILL.md) | Review application security |
| [unit-testing](skills/unit-testing/SKILL.md) | Write focused regression tests |
| [browser-testing](skills/browser-testing/SKILL.md) | Prepare browser tests |
| [context-management](skills/context-management/SKILL.md) | Keep relevant context |
| [project-memory](skills/project-memory/SKILL.md) | Retrieve and record approved notes |
| [cross-review](skills/cross-review/SKILL.md) | Compare independent reviews |
| [release-management](skills/release-management/SKILL.md) | Prepare versions and release checks |
| [seo-geo-audit](skills/seo-geo-audit/SKILL.md) | Review indexability and structured data |

Canonical source files are in `skills/` in this repository. Central installations place selected canonical skills in `.ai-toolkit/skills/`; native client copies stay in their required discovery paths. The skills are instructions, not executable programs.

### Select skills and preserve existing extensions

The 18 canonical skills remain available, but you can select only those relevant to your project. The installer previews project skill names, declared external names and possible functional overlap. A collision blocks application even with --force.

```bash
python3 scripts/install.py /path/to/project --engines claude --exclude-skills security-review,seo-geo-audit,cross-review
python3 scripts/install.py /path/to/project --engines claude --skills project-discovery,unit-testing,dependency-audit
python3 .ai-toolkit/runtime/cli.py skill-inventory
```

Add --apply after reviewing the preview. The selection is recorded in the manifest and retained by updates. Existing third-party skills remain untouched. Use --known-skill-names to declare names from personal or plugin scopes without reading those directories. For an existing installation, move or remove deselected managed skill files yourself after review; nothing is automatically deleted. See [skill selection and collisions](docs/skill-selection.md). The repository release audit still scans all 18 source skills and additionally audits the complete transformed central installation payload.

## Run checks

```bash
cd /path/to/project
python3 .ai-toolkit/runtime/cli.py stack
python3 .ai-toolkit/runtime/cli.py quality-run --checks auto
python3 .ai-toolkit/runtime/cli.py quality-run --checks auto --execute
```

`auto` chooses checks from root metadata and tracked sources. Inspect the selection before execution. Missing selected tools fail the gate. Network audits (`composer-audit`, `pip-audit`, `npm-audit`) require explicit selection and `--allow-network`. Run checks in a trusted test environment; test runners and project configuration may execute code. A passed gate only covers the selected checks.

### PHP in Docker or Docker Compose

PHP no longer needs to be installed on the host when the existing local development container provides the required tools. Host PHP remains the default; container execution is explicit.

```bash
python3 .ai-toolkit/runtime/cli.py php-detect --php-runtime compose --php-service php --php-workdir /app --probe
python3 .ai-toolkit/runtime/cli.py quality-run --checks lint,phpstan,php-cs-fixer --php-runtime compose --php-service php --php-workdir /app
python3 .ai-toolkit/runtime/cli.py quality-run --checks lint,phpstan,php-cs-fixer --php-runtime compose --php-service php --php-workdir /app --execute
```

Replace the service and workdir with those of your trusted local test environment. Preview does not contact the daemon. The adapter verifies the running container, exact project bind mount and observed PHP version; no container is created or started, no image is pulled, and no package is installed. See [PHP runtime guide](docs/php-runtime.md) for limitations and Docker-only projects.

## Version-aware checks

The runtime inspects the local toolchain and declared constraints before quality checks. It keeps existing project configuration rather than selecting rules from the newest installed version alone.

| Technology | Evidence | Adaptation |
| --- | --- | --- |
| PHP | CLI, Composer requirement/platform, selected locked packages, version pin | Local constraint check, Composer platform requirements, existing PHPStan/style rules |
| Python | Interpreter, requires-python, Poetry constraint, Ruff/Mypy settings | Local constraint check and best-effort AST grammar check against a known minimum |
| Node.js | Local Node, engines.node, version pins, framework declarations | Block known engine mismatches; respect project tooling |
| TypeScript | Installed package metadata, declared dependency, tsconfig target/module | Check compiler constraint; use native tsc and project config |
| Terraform / Docker | Local CLI, literal required_version and image hints | Native validation in a trusted test environment; declarations are not runtime proof |

```bash
python3 .ai-toolkit/runtime/cli.py environment
python3 .ai-toolkit/runtime/cli.py compatibility --language php --target 8.5
python3 .ai-toolkit/runtime/cli.py compatibility --language python --target 3.13
python3 .ai-toolkit/runtime/cli.py quality-run --checks auto
```

Known mismatches block the relevant checks. Complex constraints, inherited configuration and unobserved deployment versions remain unresolved; the diagnostic is not a dependency solver. Read the [adaptive quality guide](docs/adaptive-quality.md) for scope and examples.

## Workflow

![Development workflow: environment detection, planning, approved patch, worktree, adaptive checks and local commit](docs/diagrams/cycle-v4.2.en.svg)

[Diagram source](docs/diagrams/cycle-v4.2.en.mmd) · [Worktree guide](docs/v3.md)

Agents can propose patches, but applying them requires reviewing the diff and confirming its SHA-256. A Git worktree isolates working files, not execution permissions. The toolkit does not push, merge or deploy. Provision the worktree's test dependencies separately.

## Memory and reporting

The eight Markdown files in `memory/` store project context, architecture, decisions, lessons, known issues, progress, plans and findings. SQLite indexes these notes; it does not collect raw chat transcripts. Session summaries require approval. An optional Claude SessionStart hook loads bounded notes; Codex resume is manual.

The offline dashboard combines workflow state, provider-reported token usage, saved environment diagnostics, quality results and the latest skill-security summary with its current fingerprint status, and imported architecture/design artifact summaries, plus the current configuration security audit. Generate it with:

```bash
python3 .ai-toolkit/runtime/cli.py dashboard-html
```

Open `.ai-toolkit/state/dashboard.html` in a browser. Keep private notes and reports out of public repositories.

## Recommended MCP servers

Start with the tools your project actually needs. MCP servers are optional; the local toolkit does not depend on them.

| Server | Use case | Toolkit status |
| --- | --- | --- |
| [Context7](https://github.com/upstash/context7) | Library and framework documentation; check the target version before coding | Recommended for most stacks; configuration examples included |
| [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Interactive browser checks for web applications, APIs with a UI and regression reproduction | Recommended for web projects; configuration examples included |
| [Context Mode](https://github.com/mksglu/context-mode) | Reduce large tool outputs from tests, logs and code exploration | Optional; evaluate alongside the built-in context and memory tools |
| [OpenSEO](https://github.com/every-app/open-seo) | SEO data and keyword research to complement technical audits | Optional for SEO/GEO projects; external setup and data-provider costs to review |

Context7 and Playwright configuration examples remain available via `--integrations context7,playwright`. Design Extract adds a preview-only MCP configuration for an explicitly reviewed local executable; Context Mode uses its own host plugin setup. No external package is installed automatically. See [MCP and extension integration](integrations/README.md).

Review versions, licenses, permissions, data sharing and costs before enabling any server. Use synthetic data and an isolated browser for web tests; never use production credentials or real payments. None of these servers has been integration-tested by this toolkit.

## Optional extension bridges

The [25-extension inventory](docs/extensions.md) maps the original evaluation catalogue to native overlap, local bridges, optional host plugins and deferred candidates.

```bash
python3 .ai-toolkit/runtime/cli.py extension-list
python3 .ai-toolkit/runtime/cli.py extension-plan understand-anything
python3 .ai-toolkit/runtime/cli.py artifact-import graph .ua/knowledge-graph.json
python3 .ai-toolkit/runtime/cli.py artifact-import graph .ua/knowledge-graph.json --apply
python3 .ai-toolkit/runtime/cli.py architecture-query Payment
python3 .ai-toolkit/runtime/cli.py artifact-import design-tokens examples/design-tokens.json --apply
python3 .ai-toolkit/runtime/cli.py design-diff --baseline examples/baseline.json --candidate examples/design-tokens.json
python3 .ai-toolkit/runtime/cli.py artifact-status
```

These example paths must refer to existing authorized local JSON exports. The toolkit does not generate upstream graphs or scrape sites. It validates a bounded subset of the graph/token structures, records SHA-256 fingerprints, and keeps dashboard summaries local. A changed graph requires re-import. Design diff counts changes in explicit token values and types, not visual or accessibility conformance.

Optional setup guides: [Understand Anything](integrations/understand-anything/README.md), [Design Extract](integrations/design-extract/README.md), [Context Mode](integrations/context-mode/README.md), [Claude HUD](integrations/claude-hud/README.md), [Floorplan](integrations/floorplan/README.md) and [Elephant Goldfish](integrations/elephant-goldfish/README.md). Use one architecture visualization tool first. Exact-version metadata locks are not installation or provenance verification. External plugins require independent review and approval.

## Skill security

[NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector) is an optional, independent static scanner for agent skills. The adapter checks every file in the canonical skill collection and verifies that the installed native copies match. It scans a temporary snapshot, never executes a skill and does not request LLM analysis.

```bash
python3 scripts/security-scan.py
python3 scripts/security-scan.py --execute
```

Install the pinned scanner separately with Python 3.13; see the [security guide](docs/skill-security.md). The default mode directs OSV lookups to local snapshots rather than live OSV. For an existing installation, use `security-scan --execute` and `security-status` through the local CLI. To require a successful audit before writing managed files, add `--require-skill-audit` to install or update.

Since v4.2.1, the repository validation workflow requires a successful SkillSpector audit and all PHP matrix tests before the release gate passes. The publisher independently checks the gate result for the exact commit and workflow attempt. Local installation audits remain opt-in. The scanner is not an audit of every agent permission, hook, MCP server or application dependency. See [SECURITY.md](SECURITY.md).

### Release security gate

![Mandatory release workflow: PHP matrix and SkillSpector on the same commit, aggregate gate, publication or block](docs/diagrams/release-v4.2.en.svg)

[Diagram source](docs/diagrams/release-v4.2.en.mmd) · [Release guide](docs/releases.md)

The release gate applies to this toolkit repository. A failed, incomplete, skipped or cancelled audit blocks automatic publication. A repository ruleset requiring the gate is a separate setting for preventing manual merges.

### Agent permissions, hooks and MCP configuration

V5.2.0 adds a separate static configuration audit. It checks project-local Claude and Codex declarations, native agents, MCP transports and package-version hints, credential-bearing fields, client hooks and conventional Git hooks. It never executes inspected code or connects to an MCP server.

```bash
python3 .ai-toolkit/runtime/cli.py config-audit
python3 .ai-toolkit/runtime/cli.py config-audit --save
python3 .ai-toolkit/runtime/cli.py config-audit-status
python3 .ai-toolkit/runtime/cli.py config-audit --fail-on-review
```

By default, the audit is read-only. The optional saved report contains rule IDs, severity, ordinal source labels and a content fingerprint, not configuration values, command lines or server URLs. A high-risk finding or incomplete parse fails the gate; review findings remain visible and can also fail with `--fail-on-review`. The required GitHub validation now runs this audit on the source catalogue and the generated central installation. It complements SkillSpector, not replaces it. Effective permissions, personal/managed settings, plugins, external hook locations and runtime behavior are not resolved. See [configuration audit guide](docs/config-security.md) ([French version](docs/config-security.fr.md)).

### AI privacy (6.4.0)

External automated calls are denied by default. Declare explicit project classification with `privacy-policy`, check files with `privacy-check`, and create a detached selection using `privacy-snapshot`. Cross-review now requires SHA-256 confirmation. These controls cover the toolkit runtime and its SessionStart hook, not direct native sessions. See the [privacy guide](docs/privacy-security.md).


Since V5.2.1, group-writable files (such as mode 0664 on Linux with umask 002) produce a review finding rather than blocking the default configuration gate. World-writable files still block. Strict review mode also fails on group write; group ownership and trust must be reviewed separately. Regenerate saved V5.2.0 configuration reports with the new policy.

## Git hosting and CI

| Git host | Local toolkit | CI |
| --- | --- | --- |
| GitHub | Yes | [GitHub Actions](.github/workflows/php-quality-reusable.yml) |
| Bitbucket Cloud | Yes | [Pipeline example](templates/bitbucket/bitbucket-pipelines.yml.example) |
| GitLab | Yes | Configure a GitLab CI job |
| Azure Repos / local Git | Yes | Use your existing CI or run locally |

Local features use Git, not hosting-provider APIs. The toolkit's own release automation is GitHub-specific. The Bitbucket example validates the toolkit itself; adapt it to application-specific dependencies and checks. No Bitbucket pipeline or live connection has been verified here.

## Update an installation

```bash
python3 scripts/doctor.py /path/to/project
python3 scripts/update.py /path/to/project
python3 scripts/update.py /path/to/project --apply
```

Updates replace unchanged managed files, preserve edited memory notes and report conflicts. Existing project-owned instruction documents are preserved; the installer adds missing imports and stores private backups. `--force` cannot overwrite unrelated project files. Ordinary write errors trigger best-effort rollback; a crash, concurrent edits or rollback failures still require manual recovery. Review the preview first. V1 installations without a manifest require manual reconciliation. See [safe installation and recovery](docs/safe-install.md).

### Migrate a legacy installation

Migration is optional. Existing installations can keep receiving updates in legacy layout. V5.1.0 adds a separate assisted migration command in the toolkit source checkout for legacy manifests at 5.0.0, 5.0.1, 5.1.0, 5.2.0, 5.2.1, 5.2.2, 5.2.3, 5.3.0, 5.3.1, 5.4.0, 5.4.1, 5.5.0, 5.5.1 or 5.6.0. Earlier installations must first be reviewed and updated in place. The normal install/update layout guard remains unchanged.

```bash
python3 scripts/migrate.py /path/to/project migration-doctor
python3 scripts/migrate.py /path/to/project migration-plan
```

Review the returned plan and its exact SHA-256. Stop agent sessions and concurrent writes, keep an independent backup and reconcile client settings, hooks and external skills. Then, replacing PLAN_SHA with the reviewed digest:

```bash
python3 scripts/migrate.py /path/to/project migration-backup --confirm-sha PLAN_SHA --apply
python3 scripts/migrate.py /path/to/project migration-apply --confirm-sha PLAN_SHA --reviewed --apply
python3 scripts/migrate.py /path/to/project migration-verify --confirm-sha PLAN_SHA
```

The migration preserves project-owned root instructions, copies identified unowned memory notes without deleting their originals, and blocks ambiguous managed customizations, missing managed files and destination conflicts. A nonempty selected skill payload must pass SkillSpector before project writes. Hooks and MCP settings are not automatically changed. Rollback is explicit and refuses to overwrite subsequent changes. See the [assisted migration guide](docs/migration.md) ([French version](docs/migration.fr.md)) for scope, prerequisites and recovery limits. The seven source-checkout migration commands are separate from the 66 installed runtime CLI commands.

## Documentation

| Guide | Scope |
| --- | --- |
| [CLI reference](docs/cli-reference.md) | All 66 runtime commands |
| [PHP guidance](docs/php-guidance.md) | Plain PHP, framework standards and version evidence |
| [PHP runtimes](docs/php-runtime.md) | Explicit local, Docker and Compose execution |
| [Adaptive quality](docs/adaptive-quality.md) | Version evidence, constraints and quality checks |
| [Assisted migration](docs/migration.md) | SHA-bound plan, backup, application, verification and rollback |
| [Modular layout](docs/modular-layout.md) | Central paths, selected agents/modules and migration limits |
| [Skill selection](docs/skill-selection.md) | Local inventory, exclusions and collision rules |
| [Configuration security](docs/config-security.md) | Static agent permissions, hooks and MCP audit |
| [AI privacy](docs/privacy-security.md) | Classification, prompt preflight and detached snapshot |
| [Skill security](docs/skill-security.md) | Scanner setup, audit, policy and CI |
| [Security policy](SECURITY.md) | Vulnerability reporting |
| [Multilanguage](docs/multilang.md) | Detection and automatic checks (FR) |
| [Python](docs/python.md) · [JS/TS](docs/javascript.md) · [Infrastructure](docs/infrastructure.md) | Language-specific tools (FR) |
| [Agent matrix](docs/agent-language-matrix.md) | Role responsibilities (FR) |
| [Runtime](docs/runtime.md) · [Automation](docs/industrialisation.md) | Memory, reviews, metrics and reports (FR) |
| [Extension catalogue and bridges](docs/extensions.md) | Coverage decisions for all 25 candidates, artifact imports and safe setup |
| [MCP configuration](integrations/README.md) | Optional configuration and external candidates |
| [Release process](docs/releases.md) | GitHub version publication (FR) |
| [Changelog](CHANGELOG.md) | Version history |

## Tests and limitations

```bash
python3 scripts/validate.py
python3 -m unittest discover -s tests -v
```

The repository CI checks configuration, installation, local runtime fixtures, the real static SkillSpector audit and the release gate. The new bridges are checked with synthetic JSON fixtures. Actual upstream plugin execution, authenticated Claude/Codex sessions, live MCP servers, Bitbucket Pipelines and full application-specific quality runs still need integration testing. Python inventory uses AST; JS/TS inventory lists files rather than parsing a dependency graph. This is a local toolkit, not a hosted agent service.

## License

[MIT](LICENSE).

### Provider execution safety (5.2.2)

**6.7.0 update:** automated calls now use the text-only API broker rather than native CLIs. The paragraph below describes the historical 5.2.2 behavior. See [AI privacy](docs/privacy-security.md).

Codex headless execution (including live probes) is temporarily blocked with `blocked-security` when installed: read-only mode does not isolate confidential files. Review previews, Codex installation/version detection and usage parsing remain available. Claude requests no built-in tools, uses an empty strict MCP configuration, excludes ordinary settings sources and passes only basic runtime environment variables. Local authentication may still be discovered through the home directory; environment-only authentication may no longer work. Managed policies and the client itself remain trusted; this is not an OS sandbox. Unsupported CLI flags cause the invocation to fail; no permissive retry is performed. Review diffs may themselves contain secrets; inspect them before sending.

Since 5.2.3, the installed runtime ignores Python bytecode in Git and its CLI disables bytecode generation. Existing tracked cache files are not removed automatically. Group-writable configurations remain review findings because group ownership alone does not establish exclusive membership.

### PHP quality diagnostics (5.3.0)

PHPStan defaults to `--php-memory-limit 512M` (override with e.g. `1G`). Compose can infer the effective working directory from the running container when `--php-workdir` is omitted; exact project bind mount verification still applies. PHPStan and PHP-CS-Fixer return up to ten structured diagnostics. Reports may contain source paths and error messages; review before sharing. Memory exhaustion, tool errors and timeouts are distinguished from findings. No container is started automatically.

PHP-CS-Fixer supports `quality-run --checks php-cs-fixer --scope clean|changed|all --execute` (5.3.1). Clean selects unchanged tracked PHP files; changed includes staged, unstaged and untracked nonignored PHP files. Restricted scopes intersect the configured finder and skip empty selections. The check remains dry-run only. Git state is observed at planning time, not locked; avoid concurrent edits.

### Quality gate and native command hints (5.4.0)

The inventory includes version-dependent Claude command hints (`security-review`, `code-review`, `simplify`, `review`) without claiming they are installed. Explicit `--known-skill-names` still identifies blocking name conflicts. Quality reports include counts, blocking checks, optional unavailable checks and per-check `blocks_gate`. Selected checks are required by default; `--optional-checks hadolint` tolerates absence only, never actual findings. A missing root Dockerfile or Compose file yields `not-applicable`; a gate with no executed checks is not successful. Reports are available through the existing dashboard.

Since 5.4.1, restricted PHP-CS-Fixer scopes use the explicit project config (.php-cs-fixer.php, then .php-cs-fixer.dist.php), relative to the verified workdir. Missing or unsafe config blocks nonempty restricted scopes. Config files are excluded from source candidates. modified_count counts all dirty Git paths; modified_php_count and modified_files describe PHP candidates, not verified Finder membership. Recognized PHP compatibility warnings are summarized without saving raw stderr.

### Reliability & Quality Assurance (5.5.0)

CI requires Python 3.11–3.14 compatibility (PHP 8.5 for the additional Python jobs), real PHPStan 2.1.32 and PHP-CS-Fixer 3.93.0 checks, and an isolated Compose fixture with a read-only project bind mount. The test harness explicitly provisions and removes its own container; the toolkit still never starts containers. VERSION is the canonical version; validation checks its format and consistency with migration support, changelog and READMEs.

### Release integrity (5.5.1)

New stable releases include a commit-specific source archive, SHA256SUMS and release-provenance.json. Assets are downloaded and checked before a draft is published. Existing releases are not rewritten; an incomplete draft requires operator review. See [release documentation](docs/releases.md).

### Performance benchmarks (5.6.0)

Run `python3 scripts/benchmark.py --sizes 1000 10000 50000` on Linux to measure isolated synthetic Git projects. JSON reports inventory median time and Python allocation peak, install/update wall time and child peak RSS. CI runs a 1000-file smoke test; the manual performance workflow retains full reports. No arbitrary timing threshold is enforced yet. The inventory now uses one pass and avoids a second filtered list.

### Local quality observability (5.7.0)

Opt in with `quality-run --checks auto --execute --record-history` or the corresponding workspace command. SQLite retains at most 200 completed runs, including failures, with check/status/duration/blocking metrics only. `dashboard --history-limit 20` and `dashboard-html --history-limit 20` show recent outcomes and per-check timing. No telemetry leaves the project; preview never records history. Existing latest-run reports remain unchanged. History is local evidence, not tamper-proof audit proof.

### 6.0.0 — Industrialization

The release gate includes real update tests from pinned 5.5.0 and 5.7.0 commits in both layouts. The manual benchmark workflow compares the current revision with fixed 5.7.0 on the same runner, using 1k/10k/50k fixtures and three repeats. Use `python3 scripts/compare_benchmarks.py baseline.json benchmark.json` for an advisory comparison or add `--max-regression-percent 25` to explicitly fail on a chosen tolerance. No default threshold is claimed to be calibrated. See [6.0 release criteria](docs/stability-6.md).

### Adaptive memory (6.1.0)

Choose `--memory-mode none|native|shared|hybrid`. Existing installations keep their selection unless explicitly changed. `--enable-components` and `--disable-components` amend the selection without replacing it. When explicitly disabling shared memory, `--prune-unused-memory` removes only unchanged owned templates and skill mirrors; custom notes are preserved and custom managed skills require manual review. Native assistant memory is never inspected or changed. See [memory policy](docs/memory-policy.md).

### Reviewed memory imports (6.2.0)

In shared or hybrid mode, manually stage a sanitized UTF-8 Markdown file in `.ai-toolkit/state/memory-import/`. Use `memory-import reviewed.md --note DECISIONS` for a metadata-only preview, then `--apply --confirm-sha SHA` after reviewing the file locally. The source remains untouched, exact imported content is deduplicated across shared notes, and changed source or destination invalidates confirmation. No native memory discovery, no automatic synchronization. See [memory policy](docs/memory-policy.md).

### Memory governance (6.3.0)

`memory-audit` inspects known shared notes locally, including retained disabled notes; `--staged` inspects Git index blobs, `--fail-on-review` makes review findings blocking, and `--save` stores a redacted historical report for the dashboard. High-risk findings and incomplete scans fail the gate. Lexical duplicate hints are not semantic equivalence. No native assistant memory or Git history is scanned. See [memory policy](docs/memory-policy.md).

Exact canonical template matches are reported separately from manifest ownership; no automatic deletion. / Les modèles canoniques strictement identiques sont distingués des notes inchangées selon le manifeste ; aucune suppression automatique.

### Memory cleanup (6.3.1)

Pruning distinguishes planned and completed deletions, excludes those files from retained-file messages, and summarizes removed templates, skill mirrors and preserved known notes. Only direct empty parent directories of successfully pruned files are removed; nonempty directories and existing local state are preserved. Preview never deletes anything.
