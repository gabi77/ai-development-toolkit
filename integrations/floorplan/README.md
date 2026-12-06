# Floorplan (optional)

Upstream: https://github.com/haydenschmitty/floorplan

Alternative to Understand Anything, not a second default graph dependency. Use the same synthetic project and compare the maps, source references and retained data. Review host configuration and any proposed CLAUDE.local.md changes. The upstream viewer and query commands stay external; no Floorplan-specific artifact parser is included.

```bash
python3 .ai-toolkit/runtime/cli.py extension-plan floorplan
python3 .ai-toolkit/runtime/cli.py plugin-lock floorplan REVIEWED_40_CHAR_COMMIT
```

Replace the placeholder with a reviewed immutable revision. Add --apply to record metadata only; this does not install or verify the source. Audit candidate skills, review dependencies, hooks and permissions, and obtain explicit approval before enabling the upstream plugin.
