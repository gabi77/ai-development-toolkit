"""Metadata-only integration catalogue with explicit version locks."""
import re
from common import load,save

PATH=".ai-toolkit/state/plugin-lock.json"
BUILTINS={
"context7":{"type":"mcp-http","source":"https://github.com/upstash/context7","dependencies":[],"version_policy":"remote-unpinned"},
"playwright":{"type":"mcp-npm","source":"https://github.com/microsoft/playwright-mcp","dependencies":["node","npx"],"version_policy":"exact-semver"},
"memory":{"type":"native","dependencies":["python","sqlite-fts5"],"version_policy":"toolkit"},
"quality":{"type":"native","dependencies":["php","git"],"version_policy":"toolkit"},
"dual-review":{"type":"native","dependencies":["claude","codex"],"version_policy":"toolkit"},
"understand-anything":{"type":"host-plugin","source":"https://github.com/Egonex-AI/Understand-Anything","dependencies":["reviewed agent host"],"version_policy":"exact-commit"},
"design-extract":{"type":"mcp-local","source":"https://github.com/Manavarya09/design-extract","dependencies":["node","designlang"],"version_policy":"exact-semver"},
"context-mode":{"type":"host-plugin","source":"https://github.com/mksglu/context-mode","dependencies":["reviewed agent host"],"version_policy":"exact-commit"},
"claude-hud":{"type":"host-plugin","source":"https://github.com/jarrodwatts/claude-hud","dependencies":["claude"],"version_policy":"exact-commit"},
"floorplan":{"type":"host-plugin","source":"https://github.com/haydenschmitty/floorplan","dependencies":["reviewed agent host"],"version_policy":"exact-commit"},
"elephant-goldfish":{"type":"host-plugin","source":"https://github.com/google/elephant-goldfish-model","dependencies":["reviewed agent host"],"version_policy":"exact-commit"}
}

def listing(root):
    return {"catalogue":BUILTINS,"locks":load(root,PATH,{}),"note":"Metadata only; does not install, execute or verify upstream packages."}

def lock(root,name,version,apply=False):
    if name not in BUILTINS: raise ValueError("Unknown catalogue entry")
    policy=BUILTINS[name]["version_policy"]
    if policy=="exact-semver":
        if not re.fullmatch(r"\d+\.\d+\.\d+",version):raise ValueError("Exact semantic version required")
    elif policy=="exact-commit":
        if not re.fullmatch(r"[a-f0-9]{40}",version):raise ValueError("Exact 40-character Git commit required")
    else:raise ValueError("Only exact-version third-party entries can be locked")
    record={"name":name,"version":version,"source":BUILTINS[name]["source"],"verified":False}
    if apply:
        locks=load(root,PATH,{})
        locks[name]=record
        save(root,PATH,locks)
    return {"applied":apply,"lock":record}
