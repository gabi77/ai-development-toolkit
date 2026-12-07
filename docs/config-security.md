# Static configuration security audit (V5.2.1)

[Version française](config-security.fr.md) · [SkillSpector guide](skill-security.md) · [Security policy](../SECURITY.md)

This audit complements skill scanning. It reads a bounded set of project-local files and checks declarations using conservative rules. It does not evaluate effective client permissions, prove isolation, execute hooks, initialize MCP, resolve dependencies, contact a network, or change configuration.

## Usage

From the target project after installation:

```bash
python3 .ai-toolkit/runtime/cli.py config-audit
python3 .ai-toolkit/runtime/cli.py config-audit --save
python3 .ai-toolkit/runtime/cli.py config-audit-status
python3 .ai-toolkit/runtime/cli.py config-audit --fail-on-review
```

From a trusted toolkit checkout, the same commands can be invoked with python3 runtime/cli.py --project /path/to/project. The first audit requires no installed manifest. The optional --save writes a sanitized local report to .ai-toolkit/state/config-security.json. Do not publish that report. Existing ignore rules and webroot isolation remain the user's responsibility.

```bash
python3 scripts/doctor.py /path/to/project --config-audit
```

The optional doctor flag includes the audit and fails on high-risk findings or incomplete analysis. Dashboard HTML shows a fresh configuration audit and saved-report comparison. It is an offline report, not a live security monitor.

## Scope

| Source | Selected static checks |
| --- | --- |
| .claude/settings.json and .claude/settings.local.json | Declared permission modes, broad allow rules, sandbox settings, project MCP enablement, hooks |
| .claude/agents/*.md | Simple top-level frontmatter; declared read-only role tool restrictions; permission mode and embedded integration hints |
| .codex/config.toml and .codex/agents/*.toml | Declared sandbox/approval options, network access, read-only role inheritance, MCP configuration |
| .mcp.json, MCP tables in client configs | Transport shape, local command launcher, recognized exact package token, HTTPS/embedded URL data, sensitive fields and tool allowlist hints |
| Claude settings hooks and .codex/hooks.json | Hook declaration shape, automatic execution review and recognizable network commands |
| Conventional .git/config and .git/hooks/ | Local hook-path/include hints and known hook scripts, without executing or following external paths |

The five named read-only toolkit roles are reviewer, security-auditor, performance-auditor, architect and planner. A Claude role must explicitly restrict tools to the recognized read tools Read, Grep and Glob. A Codex role without an explicit read-only sandbox declaration is marked for review, not assumed isolated. Other roles and custom agents still require permission review.

Agent labels use their sorted directory entry ordinal; MCP labels use their sorted server entry ordinal in the relevant table. This avoids returning arbitrary names or secret-bearing configuration strings. Resolve the labels in the original local files without sending them to external services.

The parser accepts JSON and TOML with bounded input and a deliberately narrow single-line Claude frontmatter subset; unsupported multiline/nested frontmatter produces an incomplete finding rather than being silently accepted. It refuses symlinks, nonregular files, hard links and oversized inputs. A report's SHA-256 binds inspected bytes, permission bits and discovery evidence. It does not bind the whole project or external settings. A saved report is compared to a fresh recomputation, not treated as an attestation.

## Interpret results

| Status | Meaning |
| --- | --- |
| blocked | High-risk declaration or incomplete in-scope analysis; exit 1 |
| review-needed | No blocking finding, but manual review is required; exit 0 by default, exit 1 with --fail-on-review |
| no-findings-in-scope | No finding in the supported checks, not a safety certification |

config-audit-status returns nonzero for missing, stale or invalid saved reports or a failed current high-risk gate. It always recomputes findings. Errors that prevent the command from operating return exit 2. Absence of configuration is not evidence that the actual client is restricted.

## POSIX file permissions (V5.2.1)

| Example mode | Finding | Default gate |
| --- | --- | --- |
| 0600, 0640, 0644 | No write-permission finding | Pass, unless another rule fails |
| 0660, 0664, 0775 | group-writable-config-review (review) | Pass; strict review mode fails |
| 0666, 0777 or any other-write bit | world-writable-config (high) | Block |

Linux projects using umask 002 can legitimately create 0664 configuration files, including .git/config. Group write is no longer a blocking finding by itself. It is not ignored: a shared group may contain untrusted members. The auditor does not infer a private group from matching account/group names, resolve group membership, ACLs or effective filesystem access, or change permissions. A separate high-risk finding remains blocking regardless of the file mode. The configuration policy identifier is now project-config-v2; old saved reports become stale and must be regenerated with config-audit --save. The full test suite is executed with umask 022 and 002 on every PHP CI runtime.

## Recommended actions

- Keep approval and sandbox settings appropriate to the task. Avoid blanket permission grants. Review read-only role capabilities in the actual client; do not rely on role prose alone.
- Review hooks as executable code, including scripts and dependencies referenced indirectly. Prefer the least privilege needed; do not activate unreviewed hooks.
- Review each MCP server's provenance, exact version or verified executable, network destination, tools, data exposure and permissions. An exact package token is only a heuristic, not a supply-chain lock.
- Keep secrets out of configuration and source control. Use supported environment-variable references or the client's credential store. Rotate credentials if exposed. The field-name heuristic is not a comprehensive secret scanner.
- Re-run the audit after configuration changes. Review personal/global/managed settings and effective permissions in the host client. Claude project settings may ignore certain permission modes; findings refer to declarations, not proof they are effective.

## CI and limitations

The required GitHub matrix now invokes config-audit on the source checkout. The required SkillSpector workflow also audits its synthetic central installation. High-risk findings or incomplete in-scope analysis fail these checks; review findings are advisory and remain reported. The previous skill audits and migration round-trip remain mandatory. The Bitbucket example has not been updated to require this additional check.

No personal or global settings, administrator settings, plugin caches, nested agent trees, remote MCP capabilities, external hook paths, Git config includes, client precedence, operating-system isolation, network policies or complete secret/dependency scanning are resolved. Unknown or absent configurations and review-only findings require human judgment. No security score or certification is produced.

Official references: [Claude Code settings](https://code.claude.com/docs/en/settings), [Codex configuration reference](https://developers.openai.com/codex/config-reference).
