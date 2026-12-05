"""Metadata-only integration catalogue with explicit version locks."""
import re
from common import load,save

PATH=".ai-toolkit/state/plugin-lock.json"
BUILTINS={
"context7":{"type":"mcp-http","source":"https://github.com/upstash/context7","dependencies":[],"version_policy":"remote-unpinned"},
"playwright":{"type":"mcp-npm","source":"https://github.com/microsoft/playwright-mcp","dependencies":["node","npx"],"version_policy":"exact-semver"},
"memory":{"type":"native","dependencies":["python","sqlite-fts5"],"version_policy":"toolkit"},
"quality":{"type":"native","dependencies":["php","git"],"version_policy":"toolkit"},
"dual-review":{"type":"native","dependencies":["claude","codex"],"version_policy":"toolkit"}
}

def listing(root):
    return {"catalogue":BUILTINS,"locks":load(root,PATH,{}),"note":"Metadata only; does not install, execute or verify upstream packages."}

def lock(root,name,version,apply=False):
    if name not in BUILTINS: raise ValueError("Unknown catalogue entry")
    if BUILTINS[name]["version_policy"]!="exact-semver": raise ValueError("Only exact-version third-party packages can be locked")
    if not re.fullmatch(r"\d+\.\d+\.\d+",version): raise ValueError("Exact semantic version required")
    record={"name":name,"version":version,"source":BUILTINS[name]["source"],"verified":False}
    if apply:
        locks=load(root,PATH,{})
        locks[name]=record
        save(root,PATH,locks)
    return {"applied":apply,"lock":record}
