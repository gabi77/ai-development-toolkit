"""Explicit opt-in setup; preserve existing configuration."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from common import safe, atomic, git
import layout

def mcp(root, client, integration, version=None, apply=False, binary=None):
    if binary and integration!="design-extract":raise ValueError("--binary is only for design-extract")
    if integration=="design-extract":
        if apply:raise ValueError("Design Extract MCP is preview-only; review and merge manually")
        if not version or not re.fullmatch(r"\d+\.\d+\.\d+",version):raise ValueError("Specify the reviewed exact designlang version")
        if not binary or not Path(binary).expanduser().is_absolute():raise ValueError("Supply an absolute path to the reviewed local designlang executable")
        path=Path(binary).expanduser().resolve(strict=True)
        if not path.is_file() or not os.access(path,os.X_OK):raise ValueError("Executable not available")
        cfg={"command":str(path),"args":["mcp"]}
        result={"client":client,"integration":integration,"applied":False,"declared_version":version,"version_verified":False,"note":"Preview only. No package installation, execution or network call. MCP exposes live URL extraction; enable only with reviewed permissions and authorized test targets."}
        if client=="claude":return {**result,"configuration":{"mcpServers":{"designlang":cfg}}}
        if client=="codex":return {**result,"snippet":"[mcp_servers.designlang]\ncommand = "+json.dumps(str(path))+"\nargs = [\"mcp\"]"}
        raise ValueError("Unknown client")
    if integration=="context7":
        config={"type":"http","url":"https://mcp.context7.com/mcp"}
        toml='url = "https://mcp.context7.com/mcp"'
    elif integration=="playwright":
        if not version or not re.fullmatch(r"\d+\.\d+\.\d+",version):
            raise ValueError("Specify a reviewed exact --version X.Y.Z")
        args=["-y",f"@playwright/mcp@{version}","--isolated","--headless"]
        config={"command":"npx","args":args}
        toml='command = "npx"\nargs = '+json.dumps(args)
    else:
        raise ValueError("Unknown integration")
    if client=="claude":
        path=safe(root,".mcp.json")
        data=json.loads(path.read_text()) if path.is_file() else {}
        servers=data.setdefault("mcpServers",{})
        if integration in servers and servers[integration]!=config:
            raise ValueError("Existing MCP configuration differs; reconcile manually")
        servers[integration]=config
        output=json.dumps(data,indent=2)+"\n"
    elif client=="codex":
        # Do not rewrite TOML: export an exact snippet for manual merge.
        return {"client":client,"integration":integration,"applied":False,"snippet":f"[mcp_servers.{integration}]\n{toml}","note":"Merge into .codex/config.toml manually; --apply not supported"}
    else:
        raise ValueError("Unknown client")
    if apply:
        atomic(path,output)
    return {"client":client,"integration":integration,"applied":apply,"configuration":config}

def hook(root,apply=False):
    layout.require(root,"hooks")
    # Only conventional, local .git/hooks; never change core.hooksPath or overwrite.
    if not (root/".git").is_dir():
        raise ValueError("Conventional Git repository required; worktrees require manual setup")
    result=subprocess.run(["git","-C",str(root),"config","--get","core.hooksPath"],capture_output=True,timeout=10)
    if result.returncode==0:
        raise ValueError("Custom core.hooksPath; merge manually")
    if result.returncode!=1:
        raise ValueError("Unable to read Git hook configuration")
    path=safe(root,".git/hooks/pre-commit")
    hook_file=layout.path("hooks/check.py",layout.name(layout.record(root)))
    script='#!/bin/sh\nexec python3 '+hook_file+'\n'
    if path.exists() and path.read_text()!=script:
        raise ValueError("Existing pre-commit hook; merge manually")
    if not safe(root,hook_file).is_file():
        raise ValueError("Install toolkit first")
    if apply:
        atomic(path,script)
        path.chmod(0o755)
    return {"path":str(path.relative_to(root)),"applied":apply}

def session_hook(root, apply=False):
    """Add an opt-in Claude SessionStart hook without replacing existing hooks."""
    layout.require(root,"memory")
    path=safe(root,".claude/settings.local.json")
    data=json.loads(path.read_text()) if path.is_file() else {}
    if not isinstance(data,dict):
        raise ValueError("Invalid Claude settings")
    if not safe(root,".ai-toolkit/runtime/session_start.py").is_file():
        raise ValueError("Install toolkit first")
    hooks=data.setdefault("hooks",{}).setdefault("SessionStart",[])
    entry={"hooks":[{"type":"command","command":'python3 "$CLAUDE_PROJECT_DIR/.ai-toolkit/runtime/session_start.py"'}]}
    if entry not in hooks:
        hooks.append(entry)
    if apply:
        atomic(path,json.dumps(data,indent=2)+"\n")
    return {"applied":apply,"path":".claude/settings.local.json","hook":entry,"warning":"Loads project notes into Claude context only after privacy policy and local preflight pass; review notes and local settings before activation."}
