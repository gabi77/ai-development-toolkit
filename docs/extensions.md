# Extension coverage / Couverture des extensions

Source: the evaluation workbook Plugins_Claude_Code_25.xlsx (2026-12-05). The ratings express estimated usefulness, not security, compatibility or successful installation. The local catalogue is available with `extension-list` and individual decisions with `extension-plan NAME`.

| Candidate | Workbook interest | Toolkit decision |
| --- | --- | --- |
| Ponytail | 5/5 | Native overlap: clean-code/refactorer |
| Unslop | 3/5 | Exact identity to confirm |
| Context7 | 5/5 | Existing optional HTTP MCP example |
| Claude Code Setup | 5/5 | Optional recommendations; native discovery/doctor/hooks overlap |
| Playwright | 5/5 | Existing optional MCP example |
| Claude-Mem | 5/5 | Native approved memory and session summaries; no automatic capture |
| Understand Anything | 5/5 | Local graph bridge and query; external generation/viewer |
| Career Ops | 1/5 | Outside development toolkit |
| Marketing Skills | 4/5 | Optional marketing review, not core |
| I Have ADHD | 3/5 | Optional communication preference |
| Obsidian Skills | 4/5 | Optional; native Markdown notes overlap |
| Codex | 5/5 | Native optional provider/cross-review; exact external plugin unconfirmed |
| Context Mode | 5/5 | Optional host plugin; tool-output context distinct from project memory |
| Claude HUD | 5/5 | Optional host plugin; live metrics complement offline dashboard |
| PM Skills | 4/5 | Identity to confirm; planning/specifications overlap |
| Planning with Files | 5/5 | Native task plans, findings and progress |
| Compound Engineering | 5/5 | Native workflow, review and approved memory overlap |
| Elephant Goldfish | 5/5 | Optional independent specification review |
| Video Shotcraft | 2/5 | Outside core development toolkit |
| Brag | 3/5 | Outside core development toolkit |
| Replica | 3/5 | Optional authorized reference-interface evaluation |
| Open SEO | 5/5 | Recommended external MCP; provider review pending |
| Social Media Research | 2/5 | Outside core development toolkit |
| Floorplan | 5/5 | Alternative architecture host plugin; compare before adoption |
| Design Extract | 4/5 | Local DTCG token bridge and MCP configuration preview |

## Local adapters / Ponts locaux

The graph bridge accepts a bounded subset of Understand Anything JSON (nodes with identifiers, names, types; edges with known source/target identifiers). Design accepts nested DTCG groups with explicit $value tokens, optionally inherited $type. It does not resolve aliases or validate complete DTCG conformance. Only relative JSON files inside the project are accepted, no symlinks or URLs, maximum 16 MiB per artifact. Limits: 20,000 nodes, 100,000 edges, 20,000 tokens and token depth 32. Imports preview by default and write only the summary, relative path and digest with --apply. Graph queries require the same imported bytes; changes must be re-imported. Imported summaries are not proof of correct or complete upstream analysis. The graph query displays bounded labels and connections as untrusted data; verify against the source. Dashboard reports omit raw node descriptions and token values.

## Optional adoption / Adoption facultative

Select optional documentation/configuration examples through the installer, for instance:

```bash
python3 scripts/install.py /path/to/project --profile auto --integrations understand-anything,design-extract,context-mode,claude-hud,floorplan,elephant-goldfish
```

Add --apply after reviewing the preview. For an existing installation, use update.py and include any previously selected integration names in the comma-separated list. This copies managed guides only, not upstream code. Existing Context7 and Playwright examples work as before.

Use `plugin-lock NAME VERSION --apply` to record an exact reviewed Git commit for Understand Anything, Context Mode, Claude HUD, Floorplan and Elephant Goldfish, or exact X.Y.Z for Design Extract. These metadata locks do not verify a package, install it, enforce a runtime version or certify security. Confirm the repository and license independently. Review hooks, permissions, dependencies, data transfers and every external skill before activation. A complete SkillSpector scan of a candidate skill is not a full plugin audit. Keep data local or use approved providers, use only authorized test projects and websites, and avoid real credentials. Do not copy graph summaries or design extracts into public repositories by default.

No upstream plugins are installed or executed by this release. Host-plugin lifecycle, live graph generation/viewer and live design extraction remain upstream responsibilities; end-to-end testing remains required. Context Mode and Floorplan have separate official host setup procedures. The current native release security gate remains mandatory.
