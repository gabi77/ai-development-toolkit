# Security policy

Report suspected vulnerabilities privately to the repository maintainer using GitHub private vulnerability reporting if enabled. If unavailable, request a private reporting channel without posting the vulnerability details publicly. Include affected versions, a concise description, safe reproduction conditions and suggested remediation. Do not include production credentials, personal data or proprietary logs.

The toolkit provides local structural validation, application review guidance and NVIDIA SkillSpector static scanning for skills (required in repository release CI, optional in local installations). It does not provide a security certification or execution sandbox. Keep dependencies and clients updated, use least privilege and review external extensions before adoption. See [agent security standards](standards/agent-security.md) and [scanner guide](docs/skill-security.md).
