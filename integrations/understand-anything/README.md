# Understand Anything (optional)

Upstream: https://github.com/Egonex-AI/Understand-Anything

The upstream tool generates an interactive knowledge graph; the toolkit reads an existing local graph export. Verify the source revision, agent host, license, model-provider settings, token costs, exclusions and generated files before use. Review external skills and hooks in quarantine; do not enable automatic updates. Prefer a small synthetic project. Follow the upstream documentation for your host after review, including the /understand workflow. The toolkit does not install or run the plugin or its viewer.

```bash
python3 .ai-toolkit/runtime/cli.py extension-plan understand-anything
python3 .ai-toolkit/runtime/cli.py plugin-lock understand-anything REVIEWED_40_CHAR_COMMIT
python3 .ai-toolkit/runtime/cli.py artifact-import graph .ua/knowledge-graph.json
python3 .ai-toolkit/runtime/cli.py artifact-import graph .ua/knowledge-graph.json --apply
python3 .ai-toolkit/runtime/cli.py architecture-query Payment
```

Legacy exports may be in .understand-anything/knowledge-graph.json. The importer validates nodes and edge references, not graph accuracy. The native map command continues to work independently. External graph generation may send project material to a configured AI provider. Explicit approval and provider/data review are required. No graph descriptions or source code are copied to the dashboard. For an interactive viewer, use the reviewed upstream tool separately.
