# Elephant Goldfish (optional)

Upstream: https://github.com/google/elephant-goldfish-model

Optional independent design critique. Compare a bounded synthetic specification with code references and review findings without sharing prior conversation or private material. Use the existing architect and cross-review processes first. No additional providers, automatic delegation, external install or separate native EGM execution are included.

```bash
python3 .ai-toolkit/runtime/cli.py extension-plan elephant-goldfish
python3 .ai-toolkit/runtime/cli.py plugin-lock elephant-goldfish REVIEWED_40_CHAR_COMMIT
```

Replace the placeholder with a reviewed immutable revision. Add --apply to record metadata only; this does not install or verify the source. Audit candidate skills, review dependencies, hooks and permissions, and obtain explicit approval before enabling the upstream plugin.
