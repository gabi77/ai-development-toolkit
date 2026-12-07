"""Bounded local skill discovery and explicit selection. Never execute skill content."""
import re
import os
import stat
from pathlib import Path
from common import safe,load
import layout

NAMES=("api-design","architecture-mapping","browser-testing","clean-code","context-management",
       "cross-review","dependency-audit","jira-ticket","php-upgrade","project-discovery",
       "project-memory","release-management","security-review","seo-geo-audit","sql-optimization",
       "task-planning","technical-specification","unit-testing")
ROOTS=("skills",".claude/skills",".agents/skills")
MANIFEST=".ai-toolkit/manifest.json"
NAME=re.compile(r"[a-z0-9][a-z0-9_-]{0,79}")
MAX_ENTRIES=1024
MAX_HEADER=16384
# Indicative, version-dependent host commands; never treated as installed evidence.
CLAUDE_COMMAND_HINTS=("security-review","code-review","simplify","review")
# Hints, not a live list of installed commands or proof of semantic equivalence.
OVERLAPS={"seo-geo-audit":("claude-seo","seo","open-seo"),
          "cross-review":("code-review",),
          "security-review":("security-audit",),
          "project-memory":("claude-mem","memory"),
          "architecture-mapping":("understand-anything","floorplan"),
          "task-planning":("planning-with-files",),
          "clean-code":("ponytail",)}

def parse_names(value,allowed=None):
    if not isinstance(value,str):raise ValueError("Expected comma-separated names")
    items=list(dict.fromkeys(x.strip() for x in value.split(",") if x.strip()))
    if len(items)>128 or any(not NAME.fullmatch(x) for x in items):
        raise ValueError("Invalid skill name selection")
    if allowed is not None and set(items)-set(allowed):
        raise ValueError("Unknown toolkit skills: "+", ".join(sorted(set(items)-set(allowed))))
    return items

def selection(value=None,exclude=None,old=None):
    if value=="none":selected=[]
    elif value is None:selected=list(NAMES if old is None else old)
    elif value=="all":selected=list(NAMES)
    else:
        selected=parse_names(value,NAMES)
        if not selected:raise ValueError("Use none to explicitly select zero skills")
    if any(n not in NAMES for n in selected):raise ValueError("Invalid prior skill selection")
    excluded=parse_names(exclude or "",NAMES)
    return [n for n in NAMES if n in selected and n not in excluded]

def roots(engines,installation_layout="legacy"):
    return [layout.path("skills",installation_layout)]+[p for e,p in (("claude",".claude/skills"),("codex",".agents/skills")) if e in engines]

def header(path):
    if path.is_symlink() or not path.is_file() or not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("Unsafe skill manifest")
    with path.open("rb") as f:raw=f.read(MAX_HEADER+1)
    # Inspect only the bounded YAML header; never parse or execute the instruction body.
    if not raw.startswith((b"---\n",b"---\r\n")):raise ValueError("Missing skill frontmatter")
    lines=raw.splitlines()
    stop=next((i for i,l in enumerate(lines[1:],1) if l==b"---"),None)
    if stop is None:raise ValueError("Missing or oversized skill frontmatter")
    names=[l for l in lines[1:stop] if re.match(rb"^name\s*:",l)]
    if len(names)!=1:raise ValueError("Ambiguous skill name")
    match=re.fullmatch(rb'name\s*:\s*([a-z0-9][a-z0-9_-]{0,79})\s*',names[0])
    if not match:
        match=re.fullmatch(rb"""name\s*:\s*(['"])([a-z0-9][a-z0-9_-]{0,79})\1\s*""",names[0])
        if not match:raise ValueError("Unsupported skill name syntax")
        return match.group(2).decode()
    return match.group(1).decode()

def selected_from_manifest(record):
    if "skills" in record:
        items=record["skills"]
        if not isinstance(items,list) or any(not isinstance(n,str) or n not in NAMES for n in items) or len(set(items))!=len(items):
            raise ValueError("Invalid manifest skill selection")
        return items
    if not record:return None
    return [n for n in NAMES if "skills/"+n+"/SKILL.md" in record.get("files",{})]

def inventory(root,engines,selected,previous,known=(),installation_layout="legacy"):
    """Project roots only. Personal/plugin/built-in names can be supplied explicitly."""
    selected=set(selected)
    entries=[]
    unknown=[]
    blockers=[]
    hints=[]
    active=roots(engines,installation_layout)
    limit=0
    for prefix in active:
        path=safe(root,prefix)
        if not path.exists():continue
        if not path.is_dir():raise ValueError("Skill root is not a directory: "+prefix)
        for directory in path.iterdir():
            limit+=1
            if limit>MAX_ENTRIES:raise ValueError("Skill inventory entry limit exceeded")
            name=directory.name
            relative=prefix+"/"+name
            if directory.is_symlink():
                unknown.append({"path":relative,"reason":"symlink-refused"})
                if name in selected:blockers.append({"skill":name,"path":relative,"reason":"occupied-symlink"})
                continue
            if not directory.is_dir():
                if name in selected:blockers.append({"skill":name,"path":relative,"reason":"occupied-path"})
                continue
            manifest=directory/"SKILL.md"
            owned=relative+"/SKILL.md" in previous
            if not manifest.exists() and not manifest.is_symlink():
                if name in selected:blockers.append({"skill":name,"path":relative,"reason":"occupied-directory-without-manifest"})
                continue
            try:declared=header(manifest)
            except (OSError,ValueError):
                unknown.append({"path":relative,"reason":"unreadable-or-unsupported-header"})
                if name in selected:blockers.append({"skill":name,"path":relative,"reason":"unresolved-name"})
                continue
            if owned and name in selected:
                for folder,dirs,files in os.walk(directory,followlinks=False):
                    for part in dirs+files:
                        limit+=1
                        if limit>MAX_ENTRIES:raise ValueError("Skill inventory entry limit exceeded")
                        entry=Path(folder)/part
                        rel=entry.relative_to(root).as_posix()
                        if entry.is_symlink() or (not entry.is_dir() and (not entry.is_file() or rel not in previous)):
                            blockers.append({"skill":name,"path":rel,"reason":"unmanaged-or-unsafe-skill-content"})
            entries.append({"name":declared,"folder":name,"path":relative,"ownership":"managed" if owned else "external"})
            collisions=selected.intersection((name,declared))
            for n in sorted(collisions):
                if not owned or name!=n or declared!=n:
                    blockers.append({"skill":n,"path":relative,"reason":"name-collision"})
    if "claude" in engines:
        path=safe(root,".claude/commands")
        if path.exists():
            if not path.is_dir():raise ValueError("Claude commands root is not a directory")
            # A flat command can collide with an unqualified skill; nested command namespaces
            # depend on host rules and are not assumed to be equivalent.
            for entry in path.iterdir():
                limit+=1
                if limit>MAX_ENTRIES:raise ValueError("Skill inventory entry limit exceeded")
                if entry.suffix==".md" and entry.stem in selected:
                    blockers.append({"skill":entry.stem,"path":".claude/commands/"+entry.name,"reason":"legacy-command-name"})
    for n in sorted(selected.intersection(known)):
        blockers.append({"skill":n,"path":"user-declared-name","reason":"external-name"})
    observed={e["name"] for e in entries if e["ownership"]=="external"}|set(known)
    for name in sorted(selected):
        matches=sorted(observed.intersection(OVERLAPS.get(name,())))
        if matches:hints.append({"skill":name,"possible_overlap":matches,"action":"review or exclude; not a proven duplicate"})
    native_hints=list(CLAUDE_COMMAND_HINTS) if "claude" in engines else []
    native_overlaps={"security-review":("security-review",),"cross-review":("code-review","review"),"clean-code":("simplify",)}
    for name in sorted(selected):
        matches=sorted(set(native_hints).intersection(native_overlaps.get(name,())))
        if matches:hints.append({"skill":name,"possible_overlap":["Claude Code /"+n for n in matches],
                                 "action":"check installed host command; consider exclusion",
                                 "evidence":"indicative-host-catalogue"})
    return {"selected":sorted(selected),"entries":sorted(entries,key=lambda r:r["path"]),
            "collisions":blockers,"possible_overlaps":hints,"unresolved":unknown,
            "native_command_hints":native_hints,"native_commands_verified":False,
            "passed":not blockers,"scope":"selected project roots, flat Claude commands, user-declared names",
            "note":"No personal home, plugin cache, nested commands or host runtime inspected. Names and overlaps are indicative; no host precedence or security guarantee."}

def report(root,requested=None,exclude=None,known=None):
    record=load(root,MANIFEST,{})
    if not isinstance(record,dict) or not isinstance(record.get("files",{}),dict):
        raise ValueError("Invalid toolkit manifest")
    engines=record.get("engines",["claude","codex"])
    if not isinstance(engines,list) or not engines or any(e not in ("claude","codex") for e in engines):raise ValueError("Invalid engines")
    selected=selection(requested,exclude,selected_from_manifest(record))
    saved=record.get("known_skill_names",[])
    if not isinstance(saved,list) or any(not isinstance(n,str) or not NAME.fullmatch(n) for n in saved):raise ValueError("Invalid manifest external skill names")
    return inventory(root,engines,selected,record.get("files",{}),parse_names(known if known is not None else ",".join(saved)),layout.name(record))
