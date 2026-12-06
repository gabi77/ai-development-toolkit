# Optional extensions and MCP integrations

[English README](../README.md) · [README français](../README.fr.md)

The toolkit works without third-party extensions. The [coverage catalogue](../docs/extensions.md) lists all 25 workbook entries and their estimated interest. Use extension-list and extension-plan to inspect decisions and review requirements.

| Integration | Toolkit support |
| --- | --- |
| [Context7](context7/) | Existing optional HTTP MCP configuration |
| [Playwright](playwright/) | Existing optional isolated browser MCP example |
| [Understand Anything](understand-anything/) | Local graph import and query; upstream generator/viewer |
| [Design Extract](design-extract/) | Local token import/diff and preview-only MCP configuration |
| [Context Mode](context-mode/) | Optional host-plugin adoption guide and commit metadata |
| [Claude HUD](claude-hud/) | Optional live session status guide and commit metadata |
| [Floorplan](floorplan/) | Alternative map plugin guide and commit metadata |
| [Elephant Goldfish](elephant-goldfish/) | Optional independent specification review guide and commit metadata |
| [OpenSEO](https://github.com/every-app/open-seo) | Recommendation only; credentials, provider scope and costs to evaluate |

Installer --integrations selects guides/examples, never third-party packages. Use --apply only after preview. Native clients still require separate installation. The copied README can reference guide directories not selected in a particular target; use the complete toolkit checkout for the full catalogue. External plugins and MCP require separate review, version confirmation and approval. No real credentials or payments in test environments. No live third-party execution is validated here.

Client references: [Claude Code MCP](https://code.claude.com/docs/en/mcp), [Codex MCP](https://developers.openai.com/codex/mcp).
