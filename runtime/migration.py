"""Conservative, explicit legacy-to-central migration using a trusted source checkout.

The source installer is injected by scripts/migrate.py; installed runtime commands do
not synthesize a fresh toolkit payload from an incomplete installed catalogue.
"""
import hashlib
import json
import os
import re
import stat
from pathlib import Path
from common import safe
import layout
import memory_policy
import skill_inventory

STATE=".ai-toolkit/state/migrations"
DIGEST=re.compile(r"[a-f0-9]{64}")
MEMORY_NAMES=("PROJECT","ARCHITECTURE","DECISIONS","LESSONS_LEARNED","KNOWN_ISSUES","PROGRESS","TASK_PLAN","FINDINGS")
MAX_FILE=8*1024*1024
MAX_TOTAL=64*1024*1024
MAX_FILES=1024
SUPPORTED=("5.0.0","5.0.1","5.1.0","5.2.0","5.2.1","5.2.2","5.2.3","5.3.0","5.3.1","5.4.0","5.4.1","5.5.0","5.5.1","5.6.0","5.7.0","6.0.0","6.1.0","6.2.0","6.3.0","6.3.1","6.4.0","6.5.0","6.6.0","6.7.0","6.8.0","6.9.0")

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def encode(value):
    return (json.dumps(value,sort_keys=True,ensure_ascii=True,indent=2)+"\n").encode()

def snapshot(root,rel):
    path=safe(root,rel)
    if not path.exists():return None
    info=path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>MAX_FILE or stat.S_IMODE(info.st_mode)&0o7000:
        raise ValueError("Unsafe, linked or oversized file: "+rel)
    with path.open("rb") as f:raw=f.read(MAX_FILE+1)
    if len(raw)>MAX_FILE:raise ValueError("Oversized file: "+rel)
    return raw,stat.S_IMODE(info.st_mode)

def evidence(value):
    return None if value is None else {"sha256":sha(value[0]),"mode":value[1],"bytes":len(value[0])}

def check_parents(root,rel):
    for p in safe(root,rel).parents:
        if p==root:break
        if p.exists() and not p.is_dir():raise ValueError("Occupied parent: "+str(p.relative_to(root)))

def read_record(root):
    snap=snapshot(root,layout.MANIFEST)
    if not snap:raise ValueError("No installation manifest; reconcile manually")
    data=json.loads(snap[0])
    if not isinstance(data,dict) or not isinstance(data.get("files"),dict):raise ValueError("Invalid manifest")
    if len(data["files"])>MAX_FILES:raise ValueError("Manifest too large")
    if layout.name(data)!="legacy":raise ValueError("Only legacy installations can migrate")
    if data.get("version") not in SUPPORTED:raise ValueError("Update the legacy installation to a supported version first")
    for p,h in data["files"].items():
        if not isinstance(p,str) or not isinstance(h,str) or not DIGEST.fullmatch(h):raise ValueError("Invalid manifest entry")
    return data,snap

def make_plan(root,kit):
    root=root.resolve(strict=True)
    if not root.is_dir():raise ValueError("Project must be a directory")
    record,manifest_before=read_record(root)
    profiles=record.get("profiles")
    engines=record.get("engines")
    integrations=record.get("integrations",[])
    for values,allowed in ((profiles,kit.PROFILES),(engines,("claude","codex")),(integrations,kit.INTEGRATIONS)):
        if not isinstance(values,list) or any(not isinstance(x,str) or x not in allowed for x in values) or len(set(values))!=len(values):
            raise ValueError("Invalid manifest selection")
    if not profiles or not engines:raise ValueError("Missing profile/engine selection")
    agents=layout.selected(record,"agents",layout.ROLES)
    modules=layout.selected(record,"components",layout.COMPONENTS)
    skills=skill_inventory.selected_from_manifest(record)
    if skills is None:raise ValueError("Missing skill selection")
    known=record.get("known_skill_names",[])
    if not isinstance(known,list) or any(not isinstance(x,str) or not skill_inventory.NAME.fullmatch(x) for x in known):
        raise ValueError("Invalid known skill names")
    old=kit.payload(profiles,integrations,engines,skills,agents,modules,"legacy")
    new=kit.payload(profiles,integrations,engines,skills,agents,modules,"central")
    new[".ai-toolkit/profile.md"]+=("\n## Installation selection\n\nLayout: central\nAgents: "+(", ".join(agents) or "none")+"\nSkills: "+(", ".join(skills) or "none")+"\nOptional modules: "+(", ".join(modules) or "none")+"\nMemory mode: "+memory_policy.current(record,modules)+"\nUse only installed modules and roles.\n").encode()
    owned=record["files"]
    allowed=set(old)|{".ai-toolkit/AGENTS.md"}
    blockers=[]
    preserved=[]
    before={}
    after={}
    def block(rel,reason):
        blockers.append({"path":rel,"reason":reason})
    def observe(rel):
        if rel not in before:
            check_parents(root,rel)
            before[rel]=snapshot(root,rel)
        return before[rel]
    # Reject unexpected manifest paths rather than moving arbitrary project files.
    for rel in sorted(set(owned)-allowed):block(rel,"unknown-managed-path; reconcile before migrating")
    inv=skill_inventory.inventory(root,engines,skills,owned,known,"legacy")
    for item in inv["collisions"]:block(item["path"],item["reason"])
    for item in inv["unresolved"]:block(item["path"],item["reason"])
    # Do not silently ignore files nested in a selected central skill directory.
    for n in skills:
        dest=safe(root,".ai-toolkit/skills/"+n)
        if dest.exists():block(".ai-toolkit/skills/"+n,"destination-skill-directory-exists")
    managed={}
    note_paths={"memory/"+name+".md" for name in MEMORY_NAMES} if "memory" in modules else set()
    for rel in sorted(old):
        current=observe(rel)
        if rel in ("AGENTS.md","CLAUDE.md"):continue
        if current is None:
            if rel in owned:block(rel,"missing-managed-file")
            continue
        if rel in note_paths:
            if rel not in owned or sha(current[0])!=owned[rel]:
                preserved.append(rel)
            continue
        if rel not in owned:
            block(rel,"expected-file-not-owned")
        elif sha(current[0])!=owned[rel]:
            block(rel,"customized-managed-file")
    # Never leave a known legacy pre-commit hook pointing to a removed file.
    if "hooks" in modules:
        gitdir=safe(root,".git")
        if gitdir.is_dir():
            hook=observe(".git/hooks/pre-commit")
            if hook and re.search(rb"(?<![A-Za-z0-9_./-])hooks/check\.py\b",hook[0]):
                block(".git/hooks/pre-commit","legacy-hook-reference; reconcile separately")
    # Old standalone guidance is sometimes managed by a legacy installer.
    guide=".ai-toolkit/AGENTS.md"
    if guide in owned:
        current=observe(guide)
        if current is None or sha(current[0])!=owned[guide]:block(guide,"missing-or-customized-guidance")
    for rel,raw in sorted(new.items()):
        current=observe(rel)
        if rel in ("AGENTS.md","CLAUDE.md"):
            if current is not None and sha(current[0])!=owned.get(rel):
                # Preserve project instructions; legacy-looking references require human review.
                if layout.rewrite(current[0])!=current[0]:block(rel,"review-legacy-path-references")
                directive=b"@.ai-toolkit/AGENTS.md" if rel=="AGENTS.md" else b"@AGENTS.md"
                raw=kit.append_import(current[0],directive)
                preserved.append(rel)
                after[rel]=(raw,current[1])
                continue
        legacy=rel.removeprefix(".ai-toolkit/")
        if legacy in note_paths and rel.startswith(".ai-toolkit/"):
            original=observe(legacy)
            if original is not None:raw=original[0]
            if current is not None:block(rel,"occupied-destination")
            after[rel]=(raw,original[1] if original else 0o600)
            # Modified/unowned notes remain user-owned, consistent with update behavior.
            if original is None or legacy in owned and sha(original[0])==owned[legacy]:
                managed[rel]=sha(raw)
            continue
        if current is not None and rel not in owned:
            block(rel,"occupied-unmanaged-destination")
        elif current is not None and sha(current[0])!=owned.get(rel):
            block(rel,"customized-destination")
        after[rel]=(raw,current[1] if current else 0o600)
        managed[rel]=sha(raw)
    for rel in sorted(old):
        if layout.path(rel,"central")==rel:continue
        current=observe(rel)
        if current is not None:
            if rel not in owned:
                if rel in note_paths:
                    # Copy an explicitly previewed note, but never delete an unowned file.
                    continue
                block(rel,"unowned-legacy-file")
            after[rel]=None
    # Retain unmanaged project files, including unrelated templates and memory notes.
    # Known note names omitted from the manifest are preserved only when memory is selected.
    result={**record,"version":kit.VERSION,"layout":"central","agents":agents,"components":modules,
            "skills":skills,"memory_mode":memory_policy.current(record,modules),"known_skill_names":known,"files":managed}
    before[layout.MANIFEST]=manifest_before
    after[layout.MANIFEST]=(encode(result),manifest_before[1])
    changes={p:v for p,v in after.items() if v!=before[p]}
    if len(before)>MAX_FILES or sum(len(v[0]) for v in before.values() if v)+sum(len(v[0]) for v in changes.values() if v)>MAX_TOTAL:
        raise ValueError("Migration snapshot exceeds limits")
    report={"schema":1,"project":str(root),"source_version":record["version"],"target_version":kit.VERSION,
            "from":"legacy","to":"central","eligible":not blockers,"blockers":blockers,
            "preserved":sorted(set(preserved)),"unowned_notes_copied_not_removed":sorted(p for p in note_paths if p not in owned and before.get(p) is not None),"skills":skills,
            "observed":{p:evidence(v) for p,v in sorted(before.items())},
            "changes":[{"path":p,"before":evidence(before[p]),"after":evidence(v)} for p,v in sorted(changes.items())],
            "note":"Review client settings, active Git hooks, external skills and untracked notes separately. No directory moves, no hook/MCP changes."}
    report["sha256"]=sha(encode(report))
    return report,before,changes,new

def plan(root,kit):
    return make_plan(root,kit)[0]

def approved(root,kit,expected):
    if not isinstance(expected,str) or not DIGEST.fullmatch(expected):raise ValueError("Exact plan SHA-256 required")
    report,before,changes,payload=make_plan(root,kit)
    if report["sha256"]!=expected:raise ValueError("Plan changed; review a new plan")
    if not report["eligible"]:raise ValueError("Plan contains blockers")
    return report,before,changes,payload

def journal_path(root,expected):
    if not isinstance(expected,str) or not DIGEST.fullmatch(expected):raise ValueError("Invalid migration identifier")
    return safe(root,STATE+"/"+expected)

def private_dir(path):
    if not path.is_dir() or path.is_symlink() or stat.S_IMODE(path.stat().st_mode)&0o077:
        raise ValueError("Migration journal directory must be private")

def put(path,raw,mode,kit):
    kit.write_atomic(path,raw,mode)

def read_journal(root,expected):
    directory=journal_path(root,expected)
    private_dir(directory)
    data=snapshot(root,str((directory/"journal.json").relative_to(root)))
    if data is None or data[1]&0o077:raise ValueError("Missing or non-private journal")
    journal=json.loads(data[0])
    report=journal.get("plan") if isinstance(journal,dict) else None
    if not isinstance(report,dict) or report.get("sha256")!=expected or report.get("project")!=str(root.resolve()):
        raise ValueError("Journal identity mismatch")
    if sha(encode({k:v for k,v in report.items() if k!="sha256"}))!=expected:raise ValueError("Journal plan checksum mismatch")
    rows=report.get("changes")
    if not isinstance(rows,list) or len(rows)>MAX_FILES:raise ValueError("Invalid journal changes")
    seen=set()
    for row in rows:
        rel=row.get("path")
        if not isinstance(rel,str) or rel in seen:raise ValueError("Invalid journal path")
        safe(root,rel)
        # Backups only apply to paths originally approved by a locally generated plan.
        if not (rel in ("AGENTS.md","CLAUDE.md") or rel.startswith(tuple(p+"/" for p in (*layout.DIRECTORIES,".claude/agents",".claude/skills",".codex/agents",".agents/skills"))) or rel==".codex/config.toml" or rel.startswith(".ai-toolkit/") and not rel.startswith(STATE+"/")):
            raise ValueError("Unsupported journal path")
        seen.add(rel)
    return directory,journal

def write_journal(directory,journal,kit):
    put(directory/"journal.json",encode(journal),0o600,kit)

def backup(root,kit,expected):
    report,before,changes,_=approved(root,kit,expected)
    directory=journal_path(root,expected)
    if directory.exists():raise ValueError("Journal already exists; inspect migration-status")
    directory.parent.mkdir(parents=True,exist_ok=True)
    directory=journal_path(root,expected)
    directory.mkdir(mode=0o700)
    try:
        blobs=directory/"before"
        blobs.mkdir(mode=0o700)
        for rel in sorted(changes):
            value=before[rel]
            if value is not None:put(blobs/sha(rel.encode()),value[0],0o600,kit)
        journal={"plan":report,"status":"backed-up"}
        write_journal(directory,journal,kit)
        verify_backup(root,directory,journal)
    except (OSError,ValueError,TypeError):
        # Keep any partial backup for diagnosis; never touch project files here.
        raise
    return {"status":"backed-up","sha256":expected,"files":len(changes)}

def verify_backup(root,directory,journal):
    private_dir(directory/"before")
    originals={}
    total=0
    for row in journal["plan"]["changes"]:
        rel=row["path"]
        meta=row["before"]
        if meta is None:originals[rel]=None;continue
        blob=directory/"before"/sha(rel.encode())
        value=snapshot(root,str(blob.relative_to(root)))
        if value is None or value[1]&0o077 or sha(value[0])!=meta["sha256"] or len(value[0])!=meta["bytes"]:
            raise ValueError("Backup integrity failure: "+rel)
        mode=meta["mode"]
        if type(mode) is not int or not 0<=mode<=0o7777:raise ValueError("Invalid backup mode")
        originals[rel]=(value[0],mode)
        total+=len(value[0])
        if total>MAX_TOTAL:raise ValueError("Backup too large")
    return originals

def order(paths):
    # Manifest last; create new destinations before removing legacy files.
    return sorted(paths,key=lambda p:(p==layout.MANIFEST,p))

def transition(root,kit,changes,expected):
    for rel,value in expected.items():
        check_parents(root,rel)
        if snapshot(root,rel)!=value:raise ValueError("File changed before operation: "+rel)
    done=[]
    try:
        for rel in order(changes):
            value=changes[rel]
            if snapshot(root,rel)!=expected[rel]:raise ValueError("File changed during operation: "+rel)
            path=safe(root,rel)
            if value is None:path.unlink()
            else:put(path,value[0],value[1],kit)
            done.append(rel)
    except (OSError,ValueError,TypeError,KeyboardInterrupt) as exc:
        failed=[]
        for rel in reversed(done):
            try:
                if snapshot(root,rel)!=changes[rel]:raise ValueError("Concurrent change")
                original=expected[rel]
                path=safe(root,rel)
                if original is None:path.unlink()
                else:put(path,original[0],original[1],kit)
            except (OSError,ValueError,TypeError):failed.append(rel)
        if failed:raise OSError("Operation failed; rollback incomplete: "+", ".join(failed)) from exc
        raise OSError("Operation failed; completed writes restored") from exc

def verify(root,expected):
    directory,journal=read_journal(root,expected)
    verify_backup(root,directory,journal)
    target="before" if journal["status"] in ("backed-up","rolled-back") else "after"
    expected_files=dict(journal["plan"]["observed"])
    expected_files.update({r["path"]:r[target] for r in journal["plan"]["changes"]})
    differences=[p for p,meta in expected_files.items() if evidence(snapshot(root,p))!=meta]
    return {"sha256":expected,"status":journal["status"],"passed":not differences and journal["status"] in ("backed-up","applied","rolled-back"),
            "differences":differences,"scope":target,"note":"File integrity only; run doctor, project checks and client review separately."}

def apply(root,kit,expected,reviewed=False,osv_db=None):
    if not reviewed:raise ValueError("Confirm review of client settings, hooks and external skills with --reviewed")
    report,before,changes,payload=approved(root,kit,expected)
    directory,journal=read_journal(root,expected)
    if journal["status"]!="backed-up" or journal["plan"]!=report:raise ValueError("Matching fresh backup required")
    originals=verify_backup(root,directory,journal)
    if originals!={p:before[p] for p in changes}:raise ValueError("Backup does not match approved plan")
    if report["skills"]:
        audit=kit.skill_security.audit_payload(payload,osv_db,False)
        if audit.get("passed") is not True:raise ValueError("Mandatory central skill audit failed or incomplete")
    # Recheck after the audit, including unchanged observations.
    report_after,before_after,changes_after,_=approved(root,kit,expected)
    if report_after!=report or before_after!=before or changes_after!=changes:raise ValueError("Plan changed during audit")
    journal["status"]="applying";write_journal(directory,journal,kit)
    try:
        transition(root,kit,changes,{p:before[p] for p in changes})
        journal["status"]="applied";write_journal(directory,journal,kit)
    except (OSError,ValueError,TypeError):
        # An interrupted or uncertain transaction requires manual recovery.
        journal["status"]="recovery-required";write_journal(directory,journal,kit)
        raise
    return verify(root,expected)

def rollback(root,kit,expected):
    directory,journal=read_journal(root,expected)
    if journal["status"]!="applied":raise ValueError("Only a completed migration can be rolled back automatically")
    originals=verify_backup(root,directory,journal)
    current={r["path"]:snapshot(root,r["path"]) for r in journal["plan"]["changes"]}
    if any(evidence(current[r["path"]])!=r["after"] for r in journal["plan"]["changes"]):
        raise ValueError("Files changed since migration; review recovery manually")
    journal["status"]="rolling-back";write_journal(directory,journal,kit)
    try:
        transition(root,kit,originals,current)
        journal["status"]="rolled-back";write_journal(directory,journal,kit)
    except (OSError,ValueError,TypeError):
        journal["status"]="recovery-required";write_journal(directory,journal,kit)
        raise
    return verify(root,expected)

def status(root,expected=None):
    if expected:return verify(root,expected)
    directory=safe(root,STATE)
    if not directory.exists():return {"migrations":[]}
    if not directory.is_dir():raise ValueError("Invalid migration journal root")
    records=[]
    for i,entry in enumerate(sorted(directory.iterdir())):
        if i>=100:raise ValueError("Too many migration journals; specify an identifier")
        if DIGEST.fullmatch(entry.name):
            try:records.append(verify(root,entry.name))
            except (OSError,ValueError,TypeError):records.append({"sha256":entry.name,"status":"invalid-or-incomplete"})
    return {"migrations":records}
