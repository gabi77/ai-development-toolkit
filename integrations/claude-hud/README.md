# Claude HUD (optional)

Upstream: https://github.com/jarrodwatts/claude-hud

Useful for live context and session visibility rather than the offline dashboard. Review status-line setup and local data access before installing on a supported Claude host. Check that existing status-line settings are preserved and that token indicators are not treated as actual billing. The toolkit does not alter status-line configuration.

```bash
python3 .ai-toolkit/runtime/cli.py extension-plan claude-hud
python3 .ai-toolkit/runtime/cli.py plugin-lock claude-hud REVIEWED_40_CHAR_COMMIT
```

Replace the placeholder with a reviewed immutable revision. Add --apply to record metadata only; this does not install or verify the source. Audit candidate skills, review dependencies, hooks and permissions, and obtain explicit approval before enabling the upstream plugin.
