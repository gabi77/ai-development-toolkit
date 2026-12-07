# Modular layout / Architecture modulaire (v5.0.0)

## New installation

The source repository retains its full canonical catalogue. Explicitly select central layout for a new installation. The default CLI layout remains legacy for compatibility, and existing manifests retain their original layout.

```bash
python3 scripts/install.py /path/to/project --layout central --profile auto --engines claude --agents reviewer,security-auditor,performance-auditor --skills project-discovery,dependency-audit,unit-testing --components none
```

Preview first; add --apply after review. The command keeps root project-owned AGENTS.md and CLAUDE.md and appends the required imports without replacing existing documentation. Native client discovery files remain in their normal locations. Existing application directories (including templates/) are not used by central installation.

| Item | Central location | Policy |
| --- | --- | --- |
| Root AGENTS.md | AGENTS.md | Existing content preserved; refers to toolkit guidance |
| Claude instructions | CLAUDE.md | Only when Claude selected; preserves project content |
| Common toolkit guidance | .ai-toolkit/AGENTS.md | Managed |
| Canonical agents, skills | .ai-toolkit/agents/, .ai-toolkit/skills/ | Selected names only |
| Standards, workflows, profiles | .ai-toolkit/standards/, workflows/, profiles/ | Core guidance and active profiles |
| Runtime | .ai-toolkit/runtime/ | Core runtime modules |
| Optional memory, templates, hooks | .ai-toolkit/memory/, templates/, hooks/ | Selected optional modules |
| Optional integration guides | .ai-toolkit/integrations/ | Selected separately via --integrations |
| Native Claude | .claude/agents/, .claude/skills/ | Selected names only |
| Native Codex | .codex/agents/, .agents/skills/ | Selected names only |
| Local state | .ai-toolkit/state/ | Ignored reports and backups; not a webroot security guarantee |

All source Markdown and TOML references to known toolkit root paths are rewritten consistently in the managed central payload. External project instructions are not rewritten. Existing application files and native client configuration remain subject to non-destructive conflict rules.

## Selection

--agents all, none or comma-separated canonical role names selects role contracts and native copies. --skills and --exclude-skills retain the v4.6 behavior. --components all, none or comma-separated memory,templates,hooks selects optional file modules; all are included by default. The core runtime, standards, profiles and workflow guidance remain installed. Optional modules are not separate package dependencies. Selection is recorded in the manifest and active profile. The native clients determine actual agent discovery and precedence; the toolkit does not guarantee their runtime isolation.

A disabled memory module refuses memory operations and session capture/activation instead of creating a new memory directory. The explicit Git hook setup resolves the installed hook path and refuses disabled hooks; hooks are never installed automatically. Advisory automation requires its complete role chain; it refuses execution if a required installed role is missing. Manual review and local quality commands remain available independently of native agent selection. Some independent runtime operations, including cross-provider review and workflow state, are still part of the core runtime. A manual workflow may suggest a role that was not selected; arrange an authorized human review instead.

Inspect current choices:

```bash
python3 .ai-toolkit/runtime/cli.py installation-status
python3 scripts/doctor.py /path/to/project
```

## Upgrade and migration boundary

Existing legacy and central installations can be updated in place; the selected layout and modules are retained. The installer refuses a layout switch on an existing manifest, including with --force. The separate V5.1.0 [assisted migration guide](migration.md) ([French version](migration.fr.md)) covers supported legacy manifests, approved plans, backups and guarded restoration. The manual candidate workflow remains available for unsupported or customized installations. Do not remove the manifest simply to bypass this safeguard. Use a separate clean checkout/branch, inventory all previously managed files and project changes, preserve customized instructions and memory outside discovery paths, and plan a reviewed migration separately. Do not automatically delete files or replace a project's directories. Existing hooks and client settings require separate manual reconciliation.

On deselection of an already-installed role, skill or optional module, still-present previously managed files block application until reviewed and moved or removed manually. Other previously retained or customized files may require additional review. Unrelated application files are never removed. Preview remains read-only. The ordinary rollback policy from v4.3.1 applies; it is not crash-atomic.

## Security validation

GitHub CI retains the mandatory full-source SkillSpector scan and adds a real static scan of the complete central installation payload before installation writes. The existing release gate requires both and the PHP matrix. Project scans use selected canonical and native copies, including the rewritten bytes; external skills remain outside that audit. Bitbucket's existing example still checks the complete source collection; adapt it separately for central payload coverage. No live Claude/Codex sessions or third-party plugins are exercised by these tests.

## En français

L'installation centralisée est recommandée pour un nouveau projet, avec --layout central. Les dossiers applicatifs restent intacts ; seuls les fichiers de découverte requis par les clients demeurent hors de .ai-toolkit. Les trois modules facultatifs (mémoire, modèles, hooks) et les agents sont sélectionnables. Le runtime de qualité reste disponible indépendamment. Les choix sont conservés aux mises à jour. La migration assistée V5.1.0 est une opération distincte, revue et sauvegardée : voir [le guide de migration](migration.fr.md). Aucun effacement de fichiers ni activation de hook ou MCP automatique.
