"""Import a manually reviewed, project-local Markdown note, never native memory directories."""
import hashlib
import json
import re
import stat
from common import safe, atomic
import layout
import memory
import memory_policy
import memory_audit

STAGING=".ai-toolkit/state/memory-import"
MAX_SOURCE=15000
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}\.md")
MARKER=re.compile(r"<!-- toolkit-memory-import:[0-9a-f]{64} -->")
# Deliberately narrow guard, not a secret scanner or a substitute for review.
SENSITIVE=re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:password|passwd|api[_-]?key|access[_-]?token|client[_-]?secret)\s*[:=]\s*\S+",re.I)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def read_bounded(path,limit):
    info=path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>limit:
        raise ValueError("Unsafe or oversized memory file")
    with path.open("rb") as handle: raw=handle.read(limit+1)
    if len(raw)>limit:raise ValueError("Memory file exceeds size limit")
    return raw

def prepare(root,source,note):
    record=layout.record(root)
    if not record:raise ValueError("Installed toolkit required")
    components=layout.selected(record,"components",layout.COMPONENTS)
    if memory_policy.current(record,components) not in memory_policy.SHARED:
        raise ValueError("Shared memory must be enabled")
    if note not in memory.NAMES or not NAME.fullmatch(source):
        raise ValueError("Choose a known note and a staged Markdown filename")
    path=safe(root,STAGING+"/"+source)
    raw=read_bounded(path,MAX_SOURCE)
    try:body=raw.decode("utf-8").replace("\r\n","\n").strip()
    except UnicodeError:raise ValueError("Use UTF-8 Markdown") from None
    if not body or any(ord(ch)<32 and ch not in "\n\t" for ch in body):
        raise ValueError("Empty or invalid Markdown")
    if MARKER.search(body) or SENSITIVE.search(body) or memory_audit.high_risk(body):
        raise ValueError("Import contains a potential credential or reserved marker; review the staged note")
    identity=digest(body.encode("utf-8"))
    marker="<!-- toolkit-memory-import:"+identity+" -->"
    destination=layout.path("memory/"+note+".md",layout.name(record))
    states={}
    duplicates=[]
    for name in memory.NAMES:
        rel=layout.path("memory/"+name+".md",layout.name(record))
        p=safe(root,rel)
        value=read_bounded(p,memory.MAX_NOTE) if p.exists() else None
        states[rel]=value
        if value is not None:
            try: text=value.decode("utf-8")
            except UnicodeError:raise ValueError("Existing shared note is not UTF-8") from None
            if marker in text or body==text.strip():duplicates.append(name)
    old=states[destination]
    original=old.decode("utf-8") if old is not None else "# "+note+"\n"
    separator="\n" if original.endswith("\n") else "\n\n"
    candidate=original+separator+marker+"\n"+body+"\n"
    if not duplicates and len(candidate.encode("utf-8"))>memory.MAX_NOTE:
        raise ValueError("Destination exceeds note size limit")
    evidence={"source":source,"source_sha256":digest(raw),"destination":destination,
              "destination_sha256":digest(old) if old is not None else None,
              "note":note,"content_sha256":identity,"bytes":len(raw),"duplicate_notes":duplicates,
              "memory_mode":memory_policy.current(record,components)}
    binding={"project":str(root.resolve()),"plan":evidence,"notes":{k:digest(v) if v is not None else None for k,v in states.items()}}
    evidence["sha256"]=digest(json.dumps(binding,sort_keys=True,separators=(",",":")).encode())
    evidence["status"]="duplicate" if duplicates else "preview"
    evidence["note_to_reviewer"]="Review the staged Markdown locally; no automatic native access or complete secret detection."
    return evidence,candidate

def run(root,source,note,apply=False,expected=None):
    if expected is not None and not apply:raise ValueError("--confirm-sha requires --apply")
    report,candidate=prepare(root,source,note)
    if not apply:return report
    if expected!=report["sha256"]:raise ValueError("Confirm the exact preview SHA-256; plan changed or confirmation missing")
    if report["status"]=="duplicate":return report
    again,content=prepare(root,source,note)
    if again!=report or content!=candidate:raise ValueError("Import plan changed")
    atomic(safe(root,report["destination"]),candidate)
    return {**report,"status":"imported"}
