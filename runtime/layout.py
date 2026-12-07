"""Installation layout and module selection; no automatic migration."""
import re
from common import load,safe

MANIFEST=".ai-toolkit/manifest.json"
LAYOUTS=("legacy","central")
COMPONENTS=("memory","templates","hooks")
ROLES=("implementer","refactorer","naming-psr","reviewer","security-auditor","test-engineer","architect","planner","performance-auditor","documentation-engineer")
DIRECTORIES=("agents","skills","standards","workflows","profiles","templates","hooks","memory","integrations")
PATHS=re.compile(rb"(?<![A-Za-z0-9_./-])("+b"|".join(s.encode() for s in DIRECTORIES)+rb")/")

def choose(value,allowed,prior=None):
    if value is None:items=list(allowed if prior is None else prior)
    elif value=="all":items=list(allowed)
    elif value=="none":items=[]
    else:
        items=list(dict.fromkeys(x.strip() for x in value.split(",") if x.strip()))
        if not items:raise ValueError("Use none to explicitly select an empty set")
    if any(not isinstance(x,str) or x not in allowed for x in items):
        raise ValueError("Unknown or invalid component/agent selection")
    return [x for x in allowed if x in items]

def record(root):
    data=load(root,MANIFEST,{})
    if not isinstance(data,dict):raise ValueError("Invalid toolkit manifest")
    return data

def name(data):
    value=data.get("layout","legacy")
    if value not in LAYOUTS:raise ValueError("Invalid toolkit layout")
    return value

def selected(data,key,allowed):
    items=data.get(key)
    if items is not None and not isinstance(items,list):raise ValueError("Invalid installation selection")
    return choose(None,allowed,items)

def path(relative,mode):
    if mode not in LAYOUTS:raise ValueError("Unknown layout")
    if mode=="central" and relative.split("/",1)[0] in DIRECTORIES:
        return ".ai-toolkit/"+relative
    return relative

def local(root,relative):
    return safe(root,path(relative,name(record(root))))

def enabled(root,component):
    if component not in COMPONENTS:raise ValueError("Unknown optional component")
    return component in selected(record(root),"components",COMPONENTS)

def require(root,component):
    if not enabled(root,component):raise ValueError("Optional component not installed: "+component)

def rewrite(raw):
    # Only known toolkit path prefixes in its own trusted source documents.
    # Native discovery paths (.claude/agents etc.) are not rewritten.
    return PATHS.sub(rb".ai-toolkit/\1/",raw)

def describe(root):
    data=record(root)
    import memory_policy
    return {"memory":memory_policy.status(root,data),"layout":name(data),"installed":bool(data),"agents":selected(data,"agents",ROLES),
            "components":selected(data,"components",COMPONENTS),
            "engines":data.get("engines"),"skills":data.get("skills"),
            "canonical_root":".ai-toolkit/" if name(data)=="central" else "./",
            "note":"Manifest selection, not evidence that every file exists. Use doctor.py for integrity."}
