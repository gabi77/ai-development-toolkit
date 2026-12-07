"""Explicit project memory policy; never inspect or modify native assistant memory."""
from common import safe
import layout
import hashlib

MODES=("none","native","shared","hybrid")
SHARED=("shared","hybrid")
NOTES=("PROJECT","ARCHITECTURE","DECISIONS","LESSONS_LEARNED","KNOWN_ISSUES","PROGRESS","TASK_PLAN","FINDINGS")

def recommend(engines):
    return "native" if len(engines)==1 else "shared"

def current(record,components):
    mode=record.get("memory_mode","shared" if "memory" in components else "none")
    if mode not in MODES or (mode in SHARED)!=("memory" in components):
        raise ValueError("Invalid memory policy in manifest")
    return mode

def select(record,components,requested=None):
    if requested is not None:
        if requested not in MODES:raise ValueError("Unknown memory mode")
        mode=requested
        components=[n for n in layout.COMPONENTS if (n in components if n!="memory" else mode in SHARED)]
    else:
        prior=record.get("memory_mode")
        mode=prior if prior in MODES and (prior in SHARED)==("memory" in components) else ("shared" if "memory" in components else "none")
    return mode,components

def note_paths(mode):
    return {layout.path("memory/"+n+".md",mode) for n in NOTES}

def skill_paths(mode):
    return {layout.path("skills/project-memory/SKILL.md",mode),".claude/skills/project-memory/SKILL.md",".agents/skills/project-memory/SKILL.md"}

def pristine(root,rel,previous,canonical):
    """Only exact toolkit-owned templates, no custom content or hardlinks."""
    path=safe(root,rel)
    if rel not in previous or rel not in canonical or not path.is_file():return False
    if path.stat().st_nlink!=1 or path.stat().st_size>128*1024:return False
    if rel in skill_paths("central")|skill_paths("legacy"):
        if any(p!=path for p in path.parent.iterdir()):return False
    raw=path.read_bytes()
    return raw==canonical[rel] and hashlib.sha256(raw).hexdigest()==previous[rel]

def status(root,record):
    components=layout.selected(record,"components",layout.COMPONENTS)
    mode=current(record,components)
    engines=record.get("engines") or ["claude","codex"]
    return {"mode":mode,"recommended_mode":recommend(engines),"shared_enabled":mode in SHARED,
            "native_memory_managed":False,"project_memory_skill_selected":"project-memory" in (record.get("skills") or []),
            "note":"Recommendation is indicative; native memory settings and contents are not inspected."}
