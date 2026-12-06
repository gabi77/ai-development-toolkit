# Context Mode (optional)

Upstream: https://github.com/mksglu/context-mode

Use its documented host-native installation after reviewing the exact release, routing hooks, sandbox behavior, persisted output, local search and data exposure. Do not combine independent manual MCP setup with native host installation. Official host documentation: https://github.com/mksglu/context-mode/tree/main/docs/install . Compare bounded synthetic logs against native context-management; verify important error lines remain available. No automatic compression or hook changes by the toolkit.

```bash
python3 .ai-toolkit/runtime/cli.py extension-plan context-mode
python3 .ai-toolkit/runtime/cli.py plugin-lock context-mode REVIEWED_40_CHAR_COMMIT
```

Replace the placeholder with a reviewed immutable revision. Add --apply to record metadata only; this does not install or verify the source. Audit candidate skills, review dependencies, hooks and permissions, and obtain explicit approval before enabling the upstream plugin.
