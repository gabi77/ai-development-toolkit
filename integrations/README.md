# Optional MCP integrations

[English README](../README.md#recommended-mcp-servers) · [README français](../README.fr.md#serveurs-mcp-recommandés)

The toolkit works without MCP. The following selection comes from an evaluation of development extensions; project documentation confirms the four MCP interfaces, not their suitability for every project.

| Server | When to use | Evaluation before adoption |
| --- | --- | --- |
| [Context7](https://github.com/upstash/context7) | PHP, Python, JS/TS and other libraries | Ask for a documented API in a specific version; verify the source and version coverage. |
| [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Local or staging web UI | Reproduce a browser regression with fictional data; review isolation and permissions. |
| [Context Mode](https://github.com/mksglu/context-mode) | Large synthetic logs and test outputs | Compare actual context consumption and accuracy; check hooks, local storage and overlap with native SQLite memory. |
| [OpenSEO](https://github.com/every-app/open-seo) | SEO/GEO projects | Compare a test-site audit with Lighthouse; review credentials, data scope, provider coverage and charges. |

## Included examples: Context7 and Playwright

The installer option `--integrations context7,playwright` copies examples, not executable packages. Review and activate them in the appropriate client. [Context7 examples](context7/) and [Playwright examples](playwright/) are available.

From the toolkit checkout:

```bash
python3 scripts/install.py /path/to/project --profile auto --integrations context7,playwright
```

Add `--apply` after inspecting the preview. For an existing installation, use `scripts/update.py` instead. The examples must be merged with existing client configuration. Replace Playwright's VERSION placeholder with a reviewed exact version. Context7 may receive queries and library names; do not send confidential code or secrets. Use a separate browser profile and synthetic test data for Playwright. No real payments or production credentials.

## External candidates

Context Mode and OpenSEO are not installed or configured by the toolkit. Follow their upstream documentation only after reviewing the package, version, license, permissions, data retention and potential charges. No integration tests have been run.

## Other extensions

Claude-Mem, Claude HUD, Ponytail, Understand Anything, Floorplan, Compound Engineering, Elephant Goldfish and Planning with Files are separate plugin or skill candidates, not required MCP integrations. Some overlap with the toolkit's native memory, workflow, planning or analysis functions. Their suitability and feature parity have not been established. Codex/Claude cross-review is already available through optional CLI adapters; no extra Codex plugin is required.

Client references: [Claude Code MCP](https://code.claude.com/docs/en/mcp), [Codex MCP](https://developers.openai.com/codex/mcp).
