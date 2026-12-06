"""Reviewed extension catalogue; planning only, never installs plugins."""
import re
from common import load
from collections import Counter

# Source: Plugins_Claude_Code_25.xlsx, catalogue dated 2026-12-05.
# Scores reproduce the workbook's subjective interest estimates, not security ratings.
# Status describes toolkit coverage, not upstream installation or validation.
ROWS = (
    ("ponytail","Ponytail",5,"native-overlap","https://github.com/DietrichGebert/ponytail","clean-code and refactorer; compare simplicity and tests before adding another skill."),
    ("unslop","Unslop",3,"identity-unconfirmed","https://github.com/heydamir/unslop/","Confirm the exact repository; design review remains optional."),
    ("context7","Context7",5,"configuration-example","https://github.com/upstash/context7","Existing HTTP MCP example; approve the provider and data sharing."),
    ("claude-code-setup","Claude Code Setup",5,"optional-review","https://github.com/anthropics/claude-plugins-official/tree/main/plugins/claude-code-setup","Review automation recommendations against project-discovery, doctor and hook policies; do not apply automatically."),
    ("playwright","Playwright",5,"configuration-example","https://github.com/microsoft/playwright-mcp","Existing MCP example; use an isolated browser and synthetic data."),
    ("claude-mem","Claude-Mem",5,"native-overlap","https://github.com/thedotmack/claude-mem","Native approved notes, SQLite search and optional session hook cover part of the need; capture is deliberately not automatic."),
    ("understand-anything","Understand Anything",5,"artifact-bridge","https://github.com/Egonex-AI/Understand-Anything","Import an authorized local knowledge-graph.json, then query its nodes and edges. Upstream generation and viewer remain separate."),
    ("career-ops","Career Ops",1,"out-of-scope","https://github.com/career-ops-hq/career-ops","Career and CV workflows do not belong in the development toolkit."),
    ("marketing-skills","Marketing Skills",4,"optional-review","https://github.com/coreyhaines31/marketingskills","Consider separately for marketing; native SEO/GEO guidance is not marketing automation."),
    ("i-have-adhd","I Have ADHD",3,"optional-review","https://github.com/ayghri/i-have-adhd","Writing preference; avoid installing a separate dependency merely to shorten responses."),
    ("obsidian-skills","Obsidian Skills",4,"optional-review","https://github.com/obsidianmd/obsidian-skills","Native Markdown notes are portable; Obsidian-specific features are optional and not implemented."),
    ("codex","Codex",5,"native-overlap",None,"Existing optional Claude/Codex cross-review and providers; the workbook's exact external plugin is unconfirmed."),
    ("context-mode","Context Mode",5,"optional-host-plugin","https://github.com/mksglu/context-mode","Host-native plugin with MCP, hooks and skills. Evaluate tool-output compression separately from approved project memory."),
    ("claude-hud","Claude HUD",5,"optional-host-plugin","https://github.com/jarrodwatts/claude-hud","Live session/context status complements the offline dashboard. Review status-line and data access."),
    ("pm-skills","PM Skills",4,"identity-unconfirmed","https://github.com/phuryn/pm-skills","Confirm source; planning, technical specifications and tickets already cover part of the need."),
    ("planning-with-files","Planning with Files",5,"native-overlap","https://github.com/OthmanAdi/planning-with-files","Native task plan, findings, progress and approved notes cover the core workflow."),
    ("compound-engineering","Compound Engineering",5,"native-overlap","https://github.com/EveryInc/compound-engineering-plugin","Native planning, approval, worktree, quality, review, documentation and memory cover a related cycle."),
    ("elephant-goldfish","Elephant Goldfish",5,"optional-review","https://github.com/google/elephant-goldfish-model","Independent document-only critique complements architect and cross-review; avoid automatic delegation or provider calls."),
    ("video-shotcraft","Video Shotcraft",2,"out-of-scope","https://github.com/Vincentwei1021/video-shotcraft","Media generation is outside the core development toolkit."),
    ("brag","Brag",3,"out-of-scope","https://github.com/latent-spaces/brag","Release videos are optional media work outside the core toolkit."),
    ("replica","Replica",3,"optional-review","https://github.com/Jakeschincariol/replica-skill","Only consider authorized reference interfaces; no automatic cloning."),
    ("open-seo","Open SEO",5,"optional-review","https://github.com/every-app/open-seo","Existing recommended external MCP; verify provider, credentials, data scope, costs and exact interface."),
    ("social-media-research","Social Media Research",2,"out-of-scope","https://github.com/ScrapeAtlas/social-media-agent-skills","Social media research is not part of the core software development cycle."),
    ("floorplan","Floorplan",5,"optional-host-plugin","https://github.com/haydenschmitty/floorplan","Alternative to Understand Anything for visual component maps. Evaluate on the same small repository; do not duplicate both by default."),
    ("design-extract","Design Extract",4,"artifact-bridge","https://github.com/Manavarya09/design-extract","Import authorized local DTCG tokens; compare changes and generate an opt-in MCP configuration preview for a reviewed local designlang executable."),
)
REGISTRY={key:{"name":name,"interest":score,"coverage":coverage,"source":source,"decision":decision}
          for key,name,score,coverage,source,decision in ROWS}

def listing(root):
    return {"source":"Plugins_Claude_Code_25.xlsx (2026-12-05)",
            "total":len(REGISTRY),"coverage_counts":dict(Counter(v["coverage"] for v in REGISTRY.values())),
            "extensions":REGISTRY,"note":"Workbook ratings are subjective. No external plugin installed or validated by this catalogue."}

def plan(root,name):
    if name not in REGISTRY:raise ValueError("Unknown extension")
    item=REGISTRY[name]
    return {"id":name,**item,"lock":load(root,".ai-toolkit/state/plugin-lock.json",{}).get(name),
            "installed":None,"verified":False,"automatic_install":False,
            "review_checklist":["Confirm repository, license and immutable revision or exact package version",
                                "Review dependencies, permissions, hooks, MCP configuration and data handling",
                                "Audit each candidate skill in quarantine using SkillSpector; scan coverage is not a full plugin audit",
                                "Test on a synthetic repository without production credentials",
                                "Obtain explicit approval before enabling the external extension"]}
