"""Bounded project-local static configuration audit; never executes inspected content."""
import hashlib
import json
import re
import stat
import tomllib
from pathlib import Path
from urllib.parse import urlsplit
from common import safe,save

POLICY="project-config-v2"
REPORT=".ai-toolkit/state/config-security.json"
MAX_FILE=512*1024
MAX_BYTES=8*1024*1024
MAX_ENTRIES=512
READ_ONLY={"reviewer","security-auditor","performance-auditor","architect","planner"}
READ_TOOLS={"Read","Grep","Glob"}
FIXED=(".claude/settings.json",".claude/settings.local.json",".mcp.json",".codex/config.toml",".codex/hooks.json")
SECRET=re.compile(r"(?i)(?:api[_-]?key|token|password|secret|authorization|credential|private[_-]?key)")
PACKAGE=re.compile(r"(?:@[a-zA-Z0-9._-]+/)?[a-zA-Z0-9._-]+@\d+\.\d+\.\d+")
GIT_HOOKS={"applypatch-msg","pre-applypatch","post-applypatch","pre-commit","pre-merge-commit","prepare-commit-msg","commit-msg","post-commit","pre-rebase","post-checkout","post-merge","pre-push","pre-receive","update","post-receive","post-update","push-to-checkout","pre-auto-gc","post-rewrite","sendemail-validate","fsmonitor-watchman","reference-transaction","proc-receive","post-index-change","pre-integration"}
LEVELS=("high","review","info")

def pairs(items):
    result={}
    for k,v in items:
        if k in result:raise ValueError("Duplicate JSON key")
        result[k]=v
    return result

def parse(raw,kind):
    text=raw.decode("utf-8-sig")
    value=json.loads(text,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite JSON"))) if kind=="json" else tomllib.loads(text)
    if not isinstance(value,dict):raise ValueError("Expected object")
    pending=[(value,0)]
    count=0
    while pending:
        item,depth=pending.pop()
        count+=1
        if depth>32 or count>20000:raise ValueError("Structure limit")
        if isinstance(item,dict):pending.extend((v,depth+1) for v in item.values())
        elif isinstance(item,list):pending.extend((v,depth+1) for v in item)
    return value

def dict_value(value):
    if not isinstance(value,dict):raise ValueError("Expected mapping")
    return value

def list_value(value):
    if not isinstance(value,list):raise ValueError("Expected list")
    return value

def strings(value):
    if isinstance(value,str):return [value]
    if isinstance(value,list) and all(isinstance(v,str) for v in value):return value
    raise ValueError("Expected string list")

def credential_literal(value):
    return isinstance(value,str) and bool(value.strip()) and not re.fullmatch(r"(?:Bearer\s+)?(?:\$\{[A-Za-z_][A-Za-z0-9_]*\}|\$[A-Za-z_][A-Za-z0-9_]*)",value.strip(),re.I)

class Audit:
    def __init__(self,root):
        self.root=Path(root).resolve(strict=True)
        if not self.root.is_dir():raise ValueError("Project must be a directory")
        self.findings=[]
        self.files=[]
        self.observed={}
        self.total=0
        self.entries=0
        self.complete=True
        self.counts={"claude_agents":0,"codex_agents":0,"mcp_servers":0,"client_hooks":0,"git_hooks":0}

    def add(self,source,rule,severity):
        self.findings.append({"source":source,"rule":rule,"severity":severity})

    def incomplete(self,source,rule):
        self.complete=False
        self.add(source,rule,"high")

    def read(self,relative,source):
        """Raw bytes and actual paths stay local; output labels are fixed or ordinal."""
        try:
            path=safe(self.root,relative)
            if not path.exists():
                self.observed[relative]=None
                return None
            info=path.stat()
            if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>MAX_FILE:
                raise ValueError("Unsafe file")
            with path.open("rb") as f:raw=f.read(MAX_FILE+1)
            self.total+=len(raw)
            if len(raw)>MAX_FILE or self.total>MAX_BYTES:raise ValueError("Byte limit")
            self.observed[relative]=[hashlib.sha256(raw).hexdigest(),stat.S_IMODE(info.st_mode)]
            self.files.append(source)
            if info.st_mode & stat.S_IWOTH:
                self.add(source,"world-writable-config","high")
            elif info.st_mode & stat.S_IWGRP:
                # A private user group is common with umask 002, but group names
                # alone cannot establish that all members are trusted.
                self.add(source,"group-writable-config-review","review")
            return raw
        except (OSError,ValueError,TypeError):
            self.incomplete(source,"unsafe-unreadable-or-oversized-file")
            return None

    def entries_in(self,relative):
        try:
            path=safe(self.root,relative)
            if not path.exists():
                self.observed[relative]=None
                return []
            if not path.is_dir():raise ValueError("Expected directory")
            names=[]
            for entry in path.iterdir():
                self.entries+=1
                if self.entries>MAX_ENTRIES:raise ValueError("Entry limit")
                names.append(entry.name)
            names.sort()
            self.observed[relative]=names
            return names
        except (OSError,ValueError,TypeError):
            self.incomplete(relative,"unsafe-directory-or-entry-limit")
            return []

    def credentials(self,value,source):
        # Flag credential-bearing fields, never echo keys, values, URL, command or args.
        pending=[value]
        while pending:
            item=pending.pop()
            if isinstance(item,dict):
                for key,val in item.items():
                    if key in ("env_http_headers","bearer_token_env_var","env_vars"):
                        # These Codex fields name environment variables, not literal values.
                        continue
                    if SECRET.search(key) and credential_literal(val):
                        self.add(source,"literal-credential-field","high")
                    if isinstance(val,(dict,list)):pending.append(val)
            elif isinstance(item,list):
                pending.extend(v for v in item if isinstance(v,(dict,list)))

    def permissions(self,settings,source):
        p=dict_value(settings.get("permissions",{}))
        mode=p.get("defaultMode")
        if mode in ("bypassPermissions","dontAsk"):
            self.add(source,"claude-permissive-mode-declaration","high")
        elif mode=="auto":self.add(source,"claude-auto-mode-review","review")
        for rule in strings(p.get("allow",[])):
            normalized=rule.strip()
            if normalized in ("*","Bash","Bash(*)","Edit","Write","mcp__*") or re.fullmatch(r"mcp__[A-Za-z0-9_-]+__\*",normalized):
                self.add(source,"broad-allow-rule","high")
            elif normalized.startswith(("Bash(","Edit(","Write(","mcp__")):
                self.add(source,"sensitive-allow-rule-review","review")
        if settings.get("enableAllProjectMcpServers") is True:self.add(source,"all-project-mcp-enabled","high")
        sandbox=dict_value(settings.get("sandbox",{}))
        if sandbox.get("enabled") is False:self.add(source,"claude-sandbox-disabled-declaration","review")
        if sandbox.get("allowUnsandboxedCommands") is True:self.add(source,"unsandboxed-command-option","review")

    def codex(self,config,source,role=None):
        mode=config.get("sandbox_mode")
        if mode=="danger-full-access":self.add(source,"codex-unrestricted-sandbox-declaration","high")
        if config.get("approval_policy")=="never":self.add(source,"codex-no-approval-declaration","review")
        if mode=="danger-full-access" and config.get("approval_policy")=="never":
            self.add(source,"unrestricted-without-approval","high")
        if dict_value(config.get("sandbox_workspace_write",{})).get("network_access") is True:
            self.add(source,"workspace-network-enabled","review")
        if role in READ_ONLY:
            if mode not in (None,"read-only"):self.add(source,"read-only-role-writable-sandbox","high")
            if mode is None:self.add(source,"read-only-role-inherits-session-permissions","review")
        if "permissions" in config:self.add(source,"codex-permission-profile-review","review")

    def mcp(self,servers,source):
        for i,(_,server) in enumerate(sorted(dict_value(servers).items()),1):
            label=source+"#server-"+str(i)
            cfg=dict_value(server)
            self.counts["mcp_servers"]+=1
            self.credentials(cfg,label)
            if cfg.get("enabled") is False:self.add(label,"declared-disabled-server","info")
            if "command" in cfg:
                command=cfg["command"]
                if not isinstance(command,str) or not command:raise ValueError("Invalid MCP command")
                args=strings(cfg.get("args",[]))
                self.add(label,"local-mcp-executable-review","review")
                executable=Path(command).name.lower().removesuffix(".cmd").removesuffix(".exe")
                if executable in ("npx","npm","pnpm","bunx","uvx"):
                    # Recognize simple exact npm-style package tokens; not dependency verification.
                    if not any(PACKAGE.fullmatch(arg) for arg in args):
                        self.add(label,"package-launch-without-recognized-exact-version","high")
                if executable in ("sh","bash","zsh","cmd","powershell","pwsh"):
                    self.add(label,"shell-wrapper-for-mcp","high")
                if "env" in cfg:self.add(label,"mcp-environment-review","review")
            if "url" in cfg:
                url=cfg["url"]
                if not isinstance(url,str):raise ValueError("Invalid MCP URL")
                u=urlsplit(url)
                if u.username is not None or u.password is not None or u.query or u.fragment:
                    self.add(label,"mcp-url-embedded-data-review","high")
                if u.scheme!="https" or not u.hostname:
                    self.add(label,"mcp-non-https-or-unresolved-url","high")
                self.add(label,"remote-mcp-destination-review","review")
            if "command" not in cfg and "url" not in cfg:
                self.incomplete(label,"unrecognized-mcp-transport")
            if not cfg.get("enabled_tools"):
                self.add(label,"no-explicit-tool-allowlist-review","review")
            if "headers" in cfg or "http_headers" in cfg:self.add(label,"mcp-header-review","review")

    def hooks(self,value,source):
        for event,groups in dict_value(value).items():
            for i,group in enumerate(list_value(groups),1):
                group=dict_value(group)
                for j,hook in enumerate(list_value(group.get("hooks",[])),1):
                    cfg=dict_value(hook)
                    label=source+"#hook-"+str(self.counts["client_hooks"]+1)
                    self.counts["client_hooks"]+=1
                    self.add(label,"automatic-client-hook-review","review")
                    self.credentials(cfg,label)
                    kind=cfg.get("type")
                    if kind=="command":
                        cmd=cfg.get("command")
                        if not isinstance(cmd,str) or not cmd:raise ValueError("Invalid hook")
                        if re.search(r"\b(?:curl|wget)\b",cmd):self.add(label,"hook-network-command-review","high")
                    elif kind=="http":
                        url=cfg.get("url")
                        if not isinstance(url,str):raise ValueError("Invalid HTTP hook")
                        u=urlsplit(url)
                        self.add(label,"http-hook-destination-review","review")
                        if u.scheme!="https" or not u.hostname or u.username is not None or u.password is not None or u.query or u.fragment:
                            self.add(label,"http-hook-unsafe-or-unresolved-url","high")
                    elif kind not in ("prompt","agent"):
                        self.incomplete(label,"unrecognized-hook-type")

    def config(self,relative):
        raw=self.read(relative,relative)
        if raw is None:return
        try:
            cfg=parse(raw,"toml" if relative.endswith(".toml") else "json")
            self.credentials(cfg,relative)
            if relative.startswith(".claude/settings"):
                self.permissions(cfg,relative)
                self.hooks(cfg.get("hooks",{}),relative)
                if "mcpServers" in cfg:self.mcp(cfg["mcpServers"],relative)
            elif relative==".mcp.json":self.mcp(cfg.get("mcpServers",{}),relative)
            elif relative==".codex/config.toml":
                self.codex(cfg,relative)
                self.mcp(cfg.get("mcp_servers",{}),relative)
                if "hooks" in cfg:self.add(relative,"inline-codex-hooks-review","review")
            elif relative==".codex/hooks.json":
                self.hooks(cfg.get("hooks",{}),relative)
        except (ValueError,TypeError,KeyError,RecursionError,OverflowError):
            self.incomplete(relative,"invalid-or-unsupported-configuration")

    def agents(self,prefix,kind):
        for i,name in enumerate(self.entries_in(prefix),1):
            source=prefix+"#entry-"+str(i)
            if not name.endswith(".md" if kind=="claude" else ".toml"):
                self.add(source,"uninspected-agent-directory-entry","review")
                continue
            raw=self.read(prefix+"/"+name,source)
            if raw is None:continue
            self.counts[kind+"_agents"]+=1
            try:
                if kind=="codex":
                    cfg=parse(raw,"toml")
                    role=cfg.get("name")
                    if not isinstance(role,str):raise ValueError("Missing role")
                    self.credentials(cfg,source)
                    self.codex(cfg,source,role)
                    self.mcp(cfg.get("mcp_servers",{}),source)
                else:
                    # Deliberately limited simple top-level frontmatter subset.
                    lines=raw.decode("utf-8-sig").splitlines()
                    if not lines or lines[0]!="---" or "---" not in lines[1:]:raise ValueError("Missing frontmatter")
                    header=lines[1:lines[1:].index("---")+1]
                    fields={}
                    for line in header:
                        match=re.fullmatch(r"([A-Za-z][A-Za-z0-9_-]*):\s*(.*)",line)
                        if not match:
                            if line.strip() and not line.startswith("#"):
                                raise ValueError("Unsupported frontmatter")
                            continue
                        k,v=match.groups()
                        if k in fields:raise ValueError("Duplicate field")
                        fields[k]=v.strip()
                    role=fields.get("name","").strip("'\"")
                    if not role:raise ValueError("Missing role")
                    if fields.get("permissionMode","").strip("'\"") in ("bypassPermissions","dontAsk"):
                        self.add(source,"claude-agent-permissive-mode","high")
                    if "hooks" in fields or "mcpServers" in fields:self.add(source,"agent-embedded-integration-review","review")
                    if role in READ_ONLY and ("hooks" in fields or "mcpServers" in fields):self.add(source,"read-only-role-embedded-integration","high")
                    if role in READ_ONLY:
                        tools=fields.get("tools")
                        if not tools:self.add(source,"read-only-role-inherits-tools","high")
                        elif not {x.strip() for x in tools.split(",")}<=READ_TOOLS:self.add(source,"read-only-role-has-other-tools","high")
            except (ValueError,TypeError,KeyError,RecursionError):
                self.incomplete(source,"invalid-or-unsupported-agent-metadata")

    def git_hooks(self):
        try:
            gitdir=safe(self.root,".git")
            if not gitdir.exists():
                self.observed[".git"]=None
                return
            if not gitdir.is_dir():
                self.read(".git",".git")
                self.add(".git","worktree-or-external-git-directory-review","review")
                return
            raw=self.read(".git/config",".git/config")
            if raw is not None:
                # Not a Git config resolver. Includes/global config intentionally not read.
                if re.search(rb"(?im)^\s*(?:hooksPath|include(?:If)?)\s*(?:=|\s)|^\s*\[\s*include",raw):
                    self.add(".git/config","git-custom-hook-path-or-include-review","review")
            for name in self.entries_in(".git/hooks"):
                if name not in GIT_HOOKS:continue
                source=".git/hooks/"+name
                raw=self.read(source,source)
                if raw is not None:
                    self.counts["git_hooks"]+=1
                    self.add(source,"git-hook-script-review","review")
                    if re.search(rb"\b(?:curl|wget)\b",raw):self.add(source,"git-hook-network-command-review","high")
        except (OSError,ValueError):
            self.incomplete(".git","unsafe-git-metadata")

    def run(self):
        for path in FIXED:self.config(path)
        self.agents(".claude/agents","claude")
        self.agents(".codex/agents","codex")
        self.git_hooks()
        # Stable fingerprint includes file bytes, permissions, absent paths and discovery names.
        raw=json.dumps(self.observed,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()
        findings=sorted({(f["source"],f["rule"],f["severity"]) for f in self.findings})
        rows=[{"source":s,"rule":r,"severity":v} for s,r,v in findings]
        counts={v:sum(r["severity"]==v for r in rows) for v in LEVELS}
        return {"policy":POLICY,"sha256":hashlib.sha256(raw).hexdigest(),"complete":self.complete,
                "status":"blocked" if not self.complete or counts["high"] else "review-needed" if counts["review"] else "no-findings-in-scope",
                "gate_passed":self.complete and not counts["high"],"findings":rows,
                "counts":counts,"inventory":self.counts,"files_examined":len(self.files),
                "scope":"project-local declarations and conventional Git hooks only",
                "effective_permissions_verified":False,
                "limitations":["No personal/global/managed settings, plugins, external hook paths or runtime precedence resolved.",
                               "No server or hook executed; no network; no actual tool permissions verified.",
                               "Heuristics are incomplete and do not certify safety. Review findings even when the high-risk gate passes."]}

def scan(root,write=False):
    report=Audit(root).run()
    if write:save(root,REPORT,report)
    return report

def status(root):
    current=scan(root)
    try:
        # Never echo saved content; recompute results rather than trusting a local report.
        a=Audit(root)
        raw=a.read(REPORT,REPORT)
        previous=parse(raw,"json") if raw is not None else None
        if not a.complete:raise ValueError("Invalid report")
        if previous is None:return {"status":"not-scanned","current":current}
        match=previous==current
        return {"status":"current" if match else "stale","current":current}
    except (OSError,ValueError,TypeError,RecursionError):
        return {"status":"invalid-report","current":current}
