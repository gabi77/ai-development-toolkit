# Security policy

Report suspected vulnerabilities privately to the repository maintainer using GitHub private vulnerability reporting if enabled. If unavailable, request a private reporting channel without posting the vulnerability details publicly. Include affected versions, a concise description, safe reproduction conditions and suggested remediation. Do not include production credentials, personal data or proprietary logs.

The toolkit provides local structural validation, application review guidance and NVIDIA SkillSpector static scanning for skills (required in repository release CI, optional in local installations). V5.2.0 adds a [project-local static configuration audit](docs/config-security.md) ([French](docs/config-security.fr.md)) for selected permission declarations, hooks and MCP settings. It does not provide a security certification or execution sandbox. Keep dependencies and clients updated, use least privilege and review external extensions before adoption. See [agent security standards](standards/agent-security.md) and [scanner guide](docs/skill-security.md).

## Headless provider calls

From 5.2.2, Codex prompt execution is blocked pending verified isolation. Claude calls request no built-in tools and an empty strict MCP configuration, exclude ordinary settings sources and restrict inherited environment variables. Managed policies and local client authentication remain trusted; no OS-level isolation is claimed. Never submit diffs containing secrets. Report unexpected tool access privately.

The [AI privacy preflight](docs/privacy-security.md) ([French](docs/privacy-security.fr.md)) adds default-deny project classification, local heuristic scanning of the exact headless prompt and detached file snapshots. It does not intercept direct agent sessions, replace OS-level isolation or guarantee that sensitive content is detected.

From 6.7.0, automated providers use the restricted text-only API broker rather than native CLI subprocesses. OpenAI/Claude API model configuration, explicit privacy authorization and host-only keys are required. No fallback or native session interception.
