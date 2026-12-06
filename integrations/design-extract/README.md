# Design Extract (optional)

Upstream: https://github.com/Manavarya09/design-extract

The upstream designlang package can generate DTCG token files from authorized websites. Review a specific release, dependencies, browser requirements, permissions and network behavior; use a synthetic local/staging target without production credentials. Avoid third-party design copying. The toolkit does not download the package, browse websites, execute browser sessions or activate the MCP server.

After independently generating an approved local *-design-tokens.json export:

```bash
python3 .ai-toolkit/runtime/cli.py extension-plan design-extract
python3 .ai-toolkit/runtime/cli.py artifact-import design-tokens examples/design-tokens.json
python3 .ai-toolkit/runtime/cli.py artifact-import design-tokens examples/design-tokens.json --apply
python3 .ai-toolkit/runtime/cli.py design-diff --baseline examples/baseline.json --candidate examples/design-tokens.json
```

Example paths must exist. DTCG nested groups and explicit $value tokens are supported; legacy flat files, alias resolution and full conformance checking are not. The diff counts explicit type/value changes, not visual or WCAG compliance.

Optional MCP preview, using a previously reviewed installed executable and version (replace placeholders):

```bash
python3 .ai-toolkit/runtime/cli.py mcp claude design-extract --version X.Y.Z --binary /absolute/path/to/designlang
python3 .ai-toolkit/runtime/cli.py mcp codex design-extract --version X.Y.Z --binary /absolute/path/to/designlang
```

Both commands are preview-only. Review the returned configuration/snippet; merge manually only after approval. The declared version is not independently verified. The MCP can make live URL requests, so it is not an offline-only service. Never enable it as a side effect of toolkit installation. No unreviewed downloads, scraping, provider API keys, or network access are needed for the local JSON bridge.
