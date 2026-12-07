"""Bounded local audit of known shared Markdown notes; reports never include text."""
import datetime
import hashlib
import itertools
import re
import stat
import subprocess
from common import safe,save,load,git
import layout
import memory_policy

REPORT=".ai-toolkit/state/memory-audit.json"
POLICY="memory-governance-v1"
LIMIT=128*1024
MAX_CHUNKS=128
RULES=(
    ("high","private-key",re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----",re.I)),
    ("high","credential-assignment",re.compile(r'\b(?:password|passwd|api[_-]?key|access[_-]?token|client[_-]?secret|secret[_-]?key)\b["\x27]?\s*[:=]\s*["\x27]?[^\s"\x27]+',re.I)),
    ("high","bearer-token",re.compile(r"\bBearer\s+[A-Za-z0-9._~+/\-=]{12,}",re.I)),
    ("high","credential-url",re.compile(r"\b(?:https?|ssh|mysql|postgres(?:ql)?|redis)://[^/\s:@]+:[^/\s@]+@",re.I)),
    ("high","token-prefix",re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{20,})\b")),
    ("review","email-address",re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("review","remote-access-reference",re.compile(r"\b(?:ssh|scp|sftp)\s+\S+",re.I)),
)
def findings(text):
    result=[]
    for number,line in enumerate(text.splitlines(),1):
        for level,rule,pattern in RULES:
            if pattern.search(line):
                result.append({"level":level,"rule":rule,"line":number})
                if len(result)>=100:return result,True
    return result,False

def high_risk(text):
    return any(pattern.search(text) for level,_,pattern in RULES if level=="high")

def paths():
    return sorted(memory_policy.note_paths("central")|memory_policy.note_paths("legacy"))

def working(root,rel):
    path=safe(root,rel)
    if not path.exists():return None
    info=path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>LIMIT:
        raise ValueError("Unsafe note")
    with path.open("rb") as handle: raw=handle.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError("Oversized note")
    return raw

def staged_entries(root):
    from pathlib import Path
    if Path(git(root,"rev-parse","--show-toplevel").decode().strip()).resolve()!=root.resolve():
        raise ValueError("Run from project Git root")
    records=git(root,"ls-files","--stage","-z","--",*paths())
    entries={}
    for row in records.split(b"\0"):
        if not row:continue
        header,rel=row.split(b"\t",1)
        mode,oid,stage=header.decode("ascii").split()
        name=rel.decode("utf-8")
        if name not in paths():raise ValueError("Unexpected Git index entry")
        if name in entries or stage!="0" or mode not in ("100644","100755") or not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}",oid):
            entries[name]=None
        else:entries[name]=oid
    return entries

def staged(root,entries,rel):
    if rel not in entries:return None
    oid=entries[rel]
    if oid is None:raise ValueError("Unmerged or unsafe index entry")
    if git(root,"cat-file","-t",oid).strip()!=b"blob":raise ValueError("Non-blob index entry")
    if int(git(root,"cat-file","-s",oid))>LIMIT:raise ValueError("Oversized index blob")
    raw=git(root,"cat-file","blob",oid)
    if len(raw)>LIMIT:raise ValueError("Oversized index blob")
    return raw

def chunks(text):
    # Lexical hints, not semantic equivalence. Ignore headings and import markers.
    for block in re.split(r"\n\s*\n",text):
        lines=[l for l in block.splitlines() if not l.lstrip().startswith(("#","<!--"))]
        tokens=re.findall(r"\w+"," ".join(lines).casefold())
        if len(tokens)>=8:yield tuple(tokens)

def duplicates(items):
    result=[]
    for (p,a),(q,b) in itertools.combinations(items,2):
        if p==q:continue
        sa,sb=set(a),set(b)
        if not sa or not sb:continue
        similarity=len(sa&sb)/len(sa|sb)
        if a==b or (len(sa)>=6 and len(sb)>=6 and similarity>=0.85):
            result.append({"notes":[p,q],"kind":"exact-paragraph" if a==b else "lexical-overlap","similarity":round(similarity,3)})
            if len(result)>=100:return result,True
    return result,False

def audit(root,index=False,persist=False):
    record=layout.record(root)
    if not record:raise ValueError("Installed toolkit required")
    components=layout.selected(record,"components",layout.COMPONENTS)
    mode=memory_policy.current(record,components)
    entries=staged_entries(root) if index else None
    rows=[]
    blocks=[]
    incomplete=False
    owned=record.get("files",{})
    for rel in paths():
        try:
            raw=staged(root,entries,rel) if index else working(root,rel)
            if raw is None:continue
            text=raw.decode("utf-8")
            if "\x00" in text:raise ValueError("Invalid text")
            hits,truncated=findings(text)
            incomplete|=truncated
            # Matching a manifest proves unchanged ownership, not that a note is empty.
            unchanged=isinstance(owned,dict) and owned.get(rel)==hashlib.sha256(raw).hexdigest()
            rows.append({"path":rel,"status":"scanned","unchanged_managed":unchanged,"findings":hits})
            for chunk in chunks(text):
                if len(blocks)>=MAX_CHUNKS:
                    incomplete=True
                    break
                blocks.append((rel,chunk))
        except (OSError,ValueError,TypeError,subprocess.SubprocessError):
            rows.append({"path":rel,"status":"unreadable","unchanged_managed":False,"findings":[]})
            incomplete=True
    pairs,truncated=duplicates(blocks)
    incomplete|=truncated
    counts={level:sum(hit["level"]==level for row in rows for hit in row["findings"]) for level in ("high","review")}
    result={"schema":1,"policy":POLICY,"scope":"git-index" if index else "working-tree","memory_mode":mode,
            "created":datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "scanned":sum(row["status"]=="scanned" for row in rows),"counts":counts,
            "unchanged_managed_notes":sum(row["unchanged_managed"] for row in rows),
            "complete":not incomplete,"gate_passed":not incomplete and counts["high"]==0,
            "notes":rows,"duplicate_hints":pairs,
            "warning":"Known shared note paths only, including retained disabled notes. No native memory, arbitrary files or Git history scanned. Heuristic findings and lexical hints require human review."}
    if persist:save(root,REPORT,result)
    return result

def dashboard_status(root):
    # Saved historical summary, not a new scan or current security attestation.
    try:
        report=load(root,REPORT,None)
        if report is None:return {"status":"not-run"}
        if not isinstance(report,dict) or report.get("policy")!=POLICY:raise ValueError("Invalid report")
        scope=report.get("scope")
        if scope not in ("git-index","working-tree"):raise ValueError("Invalid scope")
        counts=report.get("counts",{})
        if not isinstance(counts,dict):raise ValueError("Invalid counts")
        values={k:counts.get(k) for k in ("high","review")}
        if any(type(v)!=int or not 0<=v<=1600 for v in values.values()):raise ValueError("Invalid counts")
        return {"status":"saved-snapshot","scope":scope,"counts":values,"complete":report.get("complete") is True,
                "gate_passed":report.get("gate_passed") is True and report.get("complete") is True and values["high"]==0,
                "note":"Historical snapshot; rerun memory-audit before sharing."}
    except (OSError,ValueError,TypeError):return {"status":"unavailable"}
