# Changelog

## 6.9.0

- Add bounded metadata-only pre-execution audit and failure handling, tighten container inspection and add optional real rootless Docker isolation probes.

## 6.8.0

- Add explicitly approved GGUF inference via the offline runner, verified model SHA-256, read-only prompt/model mounts and no cloud fallback.

## 6.7.0

- Replace native headless subprocesses with a default-deny text-only Anthropic/OpenAI API broker, fixed models, host-only keys and exact request confirmation.

## 6.6.0

- Add fixed-destination TLS transport with project privacy checks, public IP validation, no redirect or proxy and response bounds.

## 6.5.0

- Add an explicitly approved detached offline rootless Docker runner with verified mounts, network and resource constraints; no automatic image pulls or synchronization.

## 6.4.0

- Add default-deny project privacy policy and local preflight of the exact assembled provider prompt, with no matched values in reports.
- Gate the toolkit Claude SessionStart context and require explicit SHA-256 confirmation before cross-review. Codex remains blocked pending verified isolation.
- Add explicit file-only, bounded private snapshot previews with digest confirmation, strict path and link handling, and offline regression tests.
- Document the intentional external-call opt-in change, remaining sandbox/egress limitations, and bilingual CLI guidance.

## 6.3.1

- Separate planned pruning from completed deletions and avoid contradictory retained-file messages.
- Clean up only empty direct parent directories of successfully pruned memory templates and skill mirrors.
- Report scoped memory cleanup counts and test preview, apply, blocked operations and nonempty directories in both layouts.

## 6.3.0

- Add redacted local memory audits of working-tree and Git-index shared notes, including retained disabled notes.
- Detect high-risk credential markers, review signals and indicative lexical duplicate paragraphs; fail closed on incomplete scans.
- Distinguish exact unused canonical templates from unchanged managed notes.
- Expose optional saved historical summaries in dashboards and reuse high-risk rules in selective imports.

## 6.2.0

- Add explicit reviewed Markdown memory imports with a bounded ignored staging directory, metadata preview and exact SHA-256 confirmation.
- Detect exact imported duplicates across shared notes and preserve originals; reject unsafe paths and obvious credential markers.
- Document manual interoperability without accessing native assistant memory.

## 6.1.0

- Add explicit memory policy and incremental optional component selection.
- Allow opt-in pruning of exact owned unused memory templates and skill mirrors while preserving custom notes.
- Report memory policy in installation status; disable context injection when shared memory is disabled.
- Add preview and preservation regression tests and bilingual guidance.

## 6.0.0

- Add historical update integration checks from pinned 5.5.0 and 5.7.0 sources in both layouts.
- Compare full synthetic benchmarks against a fixed reference on the same runner, with optional explicit regression thresholds.
- Document stability criteria and known coverage limits.

## 5.7.0

- Add opt-in bounded local quality history with SQLite retention and aggregated check durations.
- Expose history in JSON and offline HTML dashboards without external telemetry.
- Keep previews, raw diagnostics and commands out of history.

## 5.6.0

- Add isolated synthetic Git repository benchmarks at 1k, 10k and 50k files with timing and memory metrics.
- Require benchmark smoke coverage in PHP 8.5 CI and retain full reports from a manual workflow.
- Reduce quality inventory traversal allocations without changing file exclusions or extension semantics.

## 5.5.1

- Publish commit-specific source archives, SHA-256 checksums and validation provenance through a draft release.
- Verify uploaded assets before publication and check stable tag consistency without rewriting prior releases.
- Preserve fail-closed validation and add simulated publication regression coverage.

## 5.5.0

- Require real PHPStan and Docker Compose integration checks in CI.
- Extend required Python compatibility checks to 3.12, 3.13 and 3.14 alongside 3.11.
- Validate canonical VERSION format and consistency rather than hardcoding the release number in the validator.

## 5.4.1

- Fix restricted PHP-CS-Fixer scopes by passing explicit relative project configuration in local and container runtimes.
- Exclude fixer configuration from source candidates and filter dirty PHP paths while retaining total count.
- Summarize recognized PHP compatibility warnings without persisting raw stderr.
- Add regression tests for local, Docker and Compose command construction and missing configuration.

## 5.4.0

- Add advisory native Claude command catalogue and overlap hints without changing explicit collision gates.
- Expose per-check blocking status, coverage and aggregated quality diagnostics; allow explicit optional-tool absence only.
- Distinguish missing infrastructure inputs from unavailable tools; no empty gate success.

## 5.3.1

- Add Git-aware PHP-CS-Fixer dry-run scopes and modified-file reporting.
- Preserve configured finder intersection, including container execution; never apply fixes.

## 5.3.0

- Configure PHPStan memory limit for local and Docker execution.
- Infer Compose workdir from the selected running container, retaining mount verification.
- Add bounded PHPStan and PHP-CS-Fixer diagnostics and classify tool, memory and timeout failures.

## 5.2.3

- Ignore installed runtime bytecode in both layouts and disable bytecode generation in the runtime CLI.
- Stabilize configuration audit fixture permissions independently of the caller umask; retain conservative group-write review.
- Extend migration compatibility and add cache regression tests.

## 5.2.2

- Fail closed for Codex headless execution until verified tool isolation is available; preserve previews and version detection.
- Harden Claude headless calls with strict empty MCP configuration, restricted settings sources and a minimal environment. No permissive fallback.
- Add offline provider security regression tests and document compatibility limits.

## 5.2.1
- Fix false blocking findings for group-writable configurations (including .git/config mode 0664 under Linux umask 002). Group write is now review-only by default; world write remains high-risk and blocking. Strict review mode still fails for group write. Do not infer group trust from its name.
- Bump the audit policy to project-config-v2 so older saved reports become stale. No automatic permission changes or weakening of unrelated checks.
- Add four regression tests covering POSIX modes, real umask 002 creation, independent hook risks and report invalidation. Run the entire test suite under both umask 022 and 002 across the existing PHP CI matrix.
- Synchronize EN/FR READMEs and audit guides, version badge and migration compatibility. No new CLI commands.

## 5.2.0
- Add a bounded, read-only-by-default static audit of project-local Claude/Codex settings, native agents, MCP declarations and conventional Git/client hooks. Flag broad permissions, known read-only role violations, recognizable launcher/transport risks and credential-bearing fields; do not execute or connect to anything.
- Add config-audit and config-audit-status, optional sanitized report, current fingerprint comparison, --fail-on-review, doctor integration and offline dashboard diagnostics.
- Require the high-risk configuration gate on source and synthetic central installations in GitHub CI, preserving the existing SkillSpector and migration checks. Review-only findings remain advisory; effective permissions and external settings are not resolved.
- Add eleven regression tests, synchronize English/French README, 55-command badge, configuration audit guide and security documentation; allow reviewed migration of legacy v5.2.0 manifests. No automatic permission changes, hook/MCP activation, or certification.

## 5.1.0
- Add a separate source-checkout assisted migration engine for legacy 5.0.x/5.1.0 manifests; earlier installs require a reviewed legacy update first.
- Seven migration subcommands: diagnosis, deterministic checksum-bound plan, private backup, explicit application, verification, guarded rollback and status. Retain the normal layout guard.
- Preserve project instructions and recognized memory notes; refuse unknown managed paths, changed plans, customized managed files and occupied destinations. Copy unowned recognized notes without deleting their originals. Require a successful static central skill audit for nonempty selections.
- Add regression tests for stale plans, backup tampering, conflict detection, ordinary write failures and rollback; update English/French README, guides, CLI reference and badges. Add a required CI migration round-trip using real SkillSpector on a synthetic single-skill project. No crash-safe transaction, automatic hook/MCP rewrite or full project backup.

## 5.0.1
- Add complete English and French manual migration guides: ownership inventory, private backup, path mapping, separate central installation candidate, review, verification and recovery boundaries.
- Link both guides from the bilingual READMEs and installation/layout documentation; add a manual migration badge and documentation consistency tests.
- No runtime migration, automatic deletion or layout guard change. The assisted migration engine remains planned for V5.1.0.

## 5.0.0
- Add an explicit central layout for new projects, keeping source catalogue and native discovery paths unchanged. Legacy installations retain their layout; no automatic migration.
- Select native/canonical agents and optional memory, templates and hooks modules. Persist selections, refuse destructive deselection, route memory and hooks through installed paths and block incomplete advisory role chains.
- Add installation-status CLI and dashboard/doctor diagnostics, eight modular-layout regression tests and real central payload audit in the existing mandatory release workflow.
- Refresh bilingual README examples, 53-command badge, layout badge, CLI reference and migration boundaries. No automatic external plugin, hook or MCP activation.

## 4.6.0
- Add bounded project skill inventory, explicit allowlist/exclusions and user-declared external names. Refuse collisions and extra unmanaged skill content even with --force.
- Preserve selection in the manifest; refuse deselection of still-present managed skill files rather than automatically deleting or renaming them.
- Scope installed-project audits to selected managed skills and mirrors while keeping strict full-repository CI unchanged. External skills require separate review.
- Add skill-inventory CLI, doctor diagnostics, nine regression tests, bilingual docs and selection badge. Layout and other component selection remain separate work.

## 4.5.0
- Shorten common AGENTS.md and separate framework-neutral PHP from Symfony, Magento and Laravel guidance. Keep the legacy standard path as a compatibility pointer.
- Detect recognized direct production framework requirements; distinguish components and dev-only frameworks; recognize bounded PHP source hints without Composer.
- Report locked framework and selected tool requirements, applicable standards, declared lower bound and observed PHP separately. Block a known incompatible locked PHP tool without rewriting target configuration.
- Route canonical, Claude and Codex agents and active profile through applicable standards. Add eight regression tests and bilingual documentation/badge. No native PHPCompatibility/Rector execution or modular filesystem migration in this release.

## 4.4.0
- Add an explicit PHP backend for existing local Docker containers and Docker Compose services; no host PHP required in container mode.
- Verify exact project bind mount, single running container and observed PHP version before checks. Keep default host execution and reject silent fallback.
- Support PHP lint, PHPUnit, PHPStan, PHP-CS-Fixer and Composer controls; expose runtime selection in quality, worktree and diagnostic commands.
- Add eight adapter regression tests, bilingual documentation and runtime badge. Live project-container validation is still required.

## 4.3.1
- Preserve existing and locally modified CLAUDE.md and AGENTS.md; append missing imports, keep project ownership and back up original bytes locally.
- Keep toolkit guidance separate when AGENTS.md belongs to the project. Reject unmanaged conflicts even with --force; do not silently claim identical pre-existing files.
- Preserve existing file permission bits, write private backups and attempt rollback of completed writes on ordinary failures. Not crash-atomic or safe for concurrent writers.
- Add regression tests for preview, merges, repeat updates, Claude-only installation, unmanaged conflicts and simulated final-write failure. Update repository links after the rename.

## 4.3.0
- Add coverage decisions for all 25 workbook candidates; six new local CLI commands and optional extension setup guides.
- Import and query bounded Understand Anything graph JSON; import and compare explicit DTCG design-token types and values. Bind local summaries to SHA-256 and expose current summaries in the offline dashboard.
- Add preview-only Design Extract MCP configuration for a reviewed installed local executable, and declarative version/commit locks for selected host plugins. No external installation or execution by default.
- Update both READMEs, badges, CLI reference and regression fixtures. Existing mandatory release gate remains unchanged.

## 4.2.2
- Refresh both README files with technology, adaptive quality, SkillSpector, release gate and portability badges.
- Add bilingual static development and release diagrams, capability overview and security/dashboard documentation.
- Check version, inventory, scanner badge, diagram and link consistency in documentation tests. Runtime and security policy unchanged.

## 4.2.1
- Require the pinned SkillSpector static audit and PHP matrix in the same validation workflow.
- Fail closed on missing, failed, skipped or cancelled checks; independently verify the release gate against the exact run attempt and main commit.
- Update Bitbucket pipeline examples, bilingual documentation and release-gate regression tests. Local install/update audits remain opt-in.

## 4.2.0
- Add an optional NVIDIA SkillSpector static scanner adapter, five CLI commands, full skill-mirror comparison and content-bound summaries.
- Add opt-in install/update audit gate, security standards, dashboard, bilingual guides and tests.
- Run a separate initial GitHub Actions scanner evaluation and supply a Bitbucket example. Mandatory release gating remains deferred until the initial results are reviewed.

## 4.1.0
- Inspect local PHP, Python, Node.js, TypeScript, Terraform and Docker version evidence and declared constraints.
- Screen candidate versions with a conservative numeric constraint subset; block known local version mismatches in quality gates.
- Add Composer platform check and minimum Python AST grammar check; preserve native configuration and report unknowns.
- Add environment, compatibility, php-detect and php-compatibility commands, local reports, dashboard/doctor evidence, bilingual documentation and fixtures.

## 4.0.3
- Recommend PHP 8.4+ for new projects, with newer maintained stable releases selected according to compatibility.
- Validate the toolkit on a PHP 8.4/8.5/8.6 CI matrix; retain project-specific minimum versions and require approval for upgrades.
- Align bilingual README, PHP profile, standards and native upgrade skills.

## 4.0.2
- Document recommended MCP servers in both README files: Context7, Playwright, Context Mode and OpenSEO.
- Distinguish bundled configuration examples from external candidates; add evaluation and privacy guidance. No new dependencies or automatic activation.

## 4.0.1
- Rewrite the README in English and French, with matching stack, agent and skill tables.
- Move the 36-command reference to dedicated bilingual guides; retain static workflow diagrams.
- Document Git-host portability and add a Bitbucket Cloud validation pipeline example (not tested on Bitbucket).

## 4.0.0
- Unified multi-language toolkit, automatic quality selection with explicit override, tracked-source detection, protected agent instructions, updated dashboard branding.
- PHP compatibility preserved; default quality selection now auto. No network audit selected automatically.

## 3.4.0
- Docker and Terraform profiles, root detection, infrastructure inventory, local validation adapters and reviewed patch support. No deploy or init.

## 3.3.0
- JavaScript/TypeScript, React, Vue and Next.js profiles, local Node and npm-tool adapters, file inventory and patches.

## 3.2.0
- Python AST inventory and syntax gate, Python quality adapters, .py patches and staged syntax hook.
- Django, FastAPI, Flask profiles and root dependency detection.

## 3.1.0
- Introduce language profile registry, root metadata detection, hybrid projects and stack command.
- Separate shared standards from PHP-specific rules. Python and JavaScript documentation profiles; executable adapters in later versions.

## 3.0.1
- Replace inline Mermaid with a mobile-friendly static SVG; retain Mermaid source.
- Point CI badge at main.

## 3.0.0 (proposed)
- Isolated Git worktree lifecycle, reviewed patch application, quality gates, local commit and bounded rollback.
- Optional AI patch proposals, quality tool execution, reusable PHP CI workflow.
- Metadata catalogue and exact version locks, explicit synthetic Context7 MCP initialization probe.
- Dashboard workspace status, quality execution and collapsible panels; regression tests.

## 2.2.0 (proposed)
- Autonomous bounded advisory chain, explicit brief hash confirmation, no automatic code changes.
- Structured Claude/Codex results and provider-reported token metrics, synthetic live probes.
- Session summary approval queue, offline HTML dashboard, import JUnit/PHPStan/Composer Audit reports.
- Regression tests using fixtures and mocked providers. Live CLI/MCP validation still required.

## 2.1.0 (proposed)
- SQLite FTS5 sur notes projet, recherche et reprise de contexte bornée.
- Workflow persistant avec étapes et approbations, inventaire PHP/Composer et rapport qualité.
- Double revue CLI opt-in d'un diff figé, configuration MCP et hook Git contrôlés, tableau de bord JSON.
- Tests locaux et simulations des fournisseurs. Validation en conditions réelles des CLI/MCP à réaliser.

- Optional Claude SessionStart hook to load bounded notes; manual Codex resume.

## 2.0.0
- Retain the six original agents; add architect, planner, performance-auditor and documentation-engineer.
- Add 18 portable skills, seven technical profiles, project-scoped memory templates and delivery workflows.
- Add profile detection, optional MCP configuration examples, managed-file manifest, safe upgrades and doctor.
- Add opt-in local validation hook and regression tests.
- No third-party plugin installation or remote execution by default. Existing v1 installations without a manifest require manual reconciliation.
