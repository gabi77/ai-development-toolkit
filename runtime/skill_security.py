"""Static SkillSpector adapter. Never executes scanned skills."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
import time
from common import safe,save,load
import skill_inventory
import layout

VERSION="2.13.9"
UPSTREAM="9af01233e8f77a83c230829787e243e56d5c24e7"
REPORT=".ai-toolkit/state/skill-security.json"
POLICY="strict-static-v1"
ROOTS=("skills",".claude/skills",".agents/skills")
MAX_FILES=512
MAX_BYTES=16*1024*1024
MAX_FILE=1024*1024
MAX_REPORT=8*1024*1024
NAME=re.compile(r"[a-z0-9][a-z0-9-]{0,79}")
RULE=re.compile(r"[A-Za-z0-9_.-]{1,80}")

def read_tree(path):
    if path.is_symlink() or not path.is_dir():raise ValueError("Skill directory missing or symlinked")
    result={};total=0
    for folder,dirs,files in os.walk(path,followlinks=False):
        for name in sorted(dirs+files):
            entry=Path(folder)/name
            if entry.is_symlink():raise ValueError("Symlink in skill tree")
            mode=entry.stat().st_mode
            if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):raise ValueError("Non-regular skill entry")
            if stat.S_ISDIR(mode):continue
            if len(result)>=MAX_FILES or entry.stat().st_size>MAX_FILE:raise ValueError("Skill input limit exceeded")
            with entry.open("rb") as stream: raw=stream.read(MAX_FILE+1)
            total+=len(raw)
            if len(raw)>MAX_FILE or total>MAX_BYTES:raise ValueError("Skill byte limit exceeded")
            result[entry.relative_to(path).as_posix()]=raw
    return result

def collection(root,require_all=False):
    """All regular files, including hidden files, must match across installed mirrors."""
    root=Path(root).resolve()
    record=load(root,skill_inventory.MANIFEST,{}) if not require_all else {}
    if isinstance(record,dict) and "skills" in record:
        return managed_collection(root,record)
    canonical=read_tree(safe(root,"skills"))
    names={p.split("/")[0] for p in canonical if p.endswith("/SKILL.md") and p.count("/")==1}
    if not names or len(names)>32 or any(not NAME.fullmatch(n) for n in names):
        raise ValueError("Invalid skill collection")
    if any("/" not in p or p.split("/")[0] not in names for p in canonical):
        raise ValueError("Unexpected file outside canonical skill directories")
    copies={"skills":canonical}
    for prefix in ROOTS[1:]:
        path=safe(root,prefix)
        if path.exists() or require_all:
            mirror=read_tree(path)
            if mirror!=canonical:raise ValueError("Skill mirror differs: "+prefix)
            copies[prefix]=mirror
    return canonical,copies,sorted(names)

def managed_collection(root,record):
    """Scan selected managed skill directories, not unrelated project/plugin skills."""
    names=skill_inventory.selected_from_manifest(record)
    engines=record.get("engines")
    owned=record.get("files")
    if not names or not isinstance(engines,list) or not engines or any(e not in ("claude","codex") for e in engines) or not isinstance(owned,dict):
        raise ValueError("No valid selected toolkit skill scope")
    copies={}
    canonical_prefix=layout.path("skills",layout.name(record))
    for prefix in skill_inventory.roots(engines,layout.name(record)):
        files={}
        for name in names:
            relative=prefix+"/"+name
            actual=read_tree(safe(root,relative))
            if "SKILL.md" not in actual or any(relative+"/"+p not in owned for p in actual):
                raise ValueError("Unmanaged or missing file inside selected skill: "+relative)
            expected={p[len(relative)+1:] for p in owned if p.startswith(relative+"/")}
            if set(actual)!=expected:raise ValueError("Missing managed skill file: "+relative)
            files.update({name+"/"+p:v for p,v in actual.items()})
        if len(files)>MAX_FILES or sum(map(len,files.values()))>MAX_BYTES:raise ValueError("Skill collection limit exceeded")
        copies[prefix]=files
    canonical=copies[canonical_prefix]
    if any(v!=canonical for v in copies.values()):raise ValueError("Selected skill mirrors differ")
    return canonical,copies,sorted(names)

def fingerprint(copies):
    h=hashlib.sha256()
    for prefix,files in sorted(copies.items()):
        for path,raw in sorted(files.items()):
            h.update(json.dumps([prefix,path,len(raw),hashlib.sha256(raw).hexdigest()],ensure_ascii=True).encode()+b"\n")
    return h.hexdigest()

def doctor():
    return {"scanner":"NVIDIA SkillSpector","expected_version":VERSION,"upstream_commit":UPSTREAM,"available":bool(shutil.which("skillspector")),"version_verified":False,"note":"The version is verified against each executed JSON report; PATH must contain a trusted scanner."}

def summarize(report,exit_code):
    if not isinstance(report,dict):raise ValueError("Invalid scanner report")
    metadata=report.get("metadata",{});coverage=report.get("analysis_completeness",{});risk=report.get("risk_assessment",{});issues=report.get("issues")
    if not all(isinstance(v,dict) for v in (metadata,coverage,risk)) or not isinstance(issues,list) or any(not isinstance(i,dict) for i in issues):
        raise ValueError("Unexpected scanner report schema")
    recommendation=risk.get("recommendation")
    complete=coverage.get("is_complete") is True
    verified=metadata.get("skillspector_version")==VERSION
    static=metadata.get("llm_requested") is False
    executed=report.get("execution_successful") is True
    counts={s:0 for s in ("LOW","MEDIUM","HIGH","CRITICAL","UNKNOWN")}
    rules=set()
    locations=[]
    for i in issues:
        level=i.get("severity")
        counts[level if isinstance(level,str) and level in counts else "UNKNOWN"]+=1
        rule=i.get("id",i.get("rule_id"))
        if isinstance(rule,str) and RULE.fullmatch(rule):
            rules.add(rule)
            loc=i.get("location")
            line=loc.get("start_line") if isinstance(loc,dict) else None
            locations.append({"rule":rule,"severity":level if isinstance(level,str) and level in counts else "UNKNOWN","line":line if type(line) is int and 1<=line<=1000000 else None})
    passed=exit_code==0 and executed and complete and verified and static and recommendation=="SAFE" and not issues
    return {"passed":passed,"exit_code":exit_code,"complete":complete,"execution_successful":executed,"version_verified":verified,"static_only":static,"recommendation":recommendation if recommendation in ("SAFE","CAUTION","DO_NOT_INSTALL") else "UNKNOWN","issue_count":len(issues),"severity_counts":counts,"rules":sorted(rules)[:100],"locations":locations[:100]}

def run_snapshot(files,names,execute=False,osv_db=None,allow_network=False):
    if osv_db and allow_network:raise ValueError("Choose local OSV or explicitly authorized live OSV")
    binary=shutil.which("skillspector")
    result={"policy":POLICY,"scanner_version":VERSION,"skills":len(names),"network":"live OSV authorized" if allow_network else "local OSV only; not an OS sandbox","status":"preview","passed":False,"results":[]}
    if not execute:return result
    if not binary:return {**result,"status":"scanner-unavailable"}
    if osv_db:
        db=Path(osv_db).expanduser().resolve(strict=True)
        if not db.is_dir():raise ValueError("OSV database must be a directory")
    deadline=time.monotonic()+900
    with tempfile.TemporaryDirectory(prefix="toolkit-skill-audit-") as tmp:
        base=Path(tmp);source=base/"input";source.mkdir()
        for path,raw in files.items():
            dest=source/path
            dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        home=base/"home";home.mkdir()
        offline=base/"osv";offline.mkdir()
        # Do not inherit tokens, provider configuration, Python path or proxy settings.
        env={"PATH":os.environ.get("PATH",os.defpath),"HOME":str(home),"TMPDIR":str(base),"LANG":"C.UTF-8","PYTHONNOUSERSITE":"1"}
        if not allow_network:env["SKILLSPECTOR_OSV_DB_PATH"]=str(db if osv_db else offline)
        for index,name in enumerate(names):
            remaining=deadline-time.monotonic()
            if remaining<=0:
                result["results"].append({"skill":name,"passed":False,"status":"deadline"});continue
            out=base/f"report-{index}.json"
            target=source/name
            try:
                # The scanner receives a private copy, not the live project. No baselines or exclusions.
                with (base/"stdout").open("wb") as stdout,(base/"stderr").open("wb") as stderr:
                    p=subprocess.run([binary,"scan",str(target),"--no-llm","--fail-on-incomplete","--fail-on-findings","--format","json","--output",str(out)],cwd=home,env=env,stdout=stdout,stderr=stderr,timeout=min(90,remaining),check=False)
                if out.is_symlink() or not out.is_file() or out.stat().st_size>MAX_REPORT:
                    raise ValueError("Missing or oversized scanner report")
                with out.open("rb") as f:raw=f.read(MAX_REPORT+1)
                if len(raw)>MAX_REPORT:raise ValueError("Report limit exceeded")
                summary=summarize(json.loads(raw),p.returncode)
                result["results"].append({"skill":name,**summary})
            except (OSError,ValueError,TypeError,subprocess.SubprocessError):
                result["results"].append({"skill":name,"passed":False,"status":"scanner-error"})
        # Raw scanner evidence is deliberately not retained or emitted: it may contain source/secrets.
    result["passed"]=len(result["results"])==len(names) and all(r["passed"] for r in result["results"])
    result["status"]="passed" if result["passed"] else "blocked"
    return result

def scan(root,execute=False,osv_db=None,allow_network=False,require_all=False):
    canonical,copies,names=collection(root,require_all)
    digest=fingerprint(copies)
    result=run_snapshot(canonical,names,execute,osv_db,allow_network)
    record=load(root,skill_inventory.MANIFEST,{}) if not require_all else {}
    scope="selected toolkit skills only" if isinstance(record,dict) and "skills" in record else "full collection"
    result.update(sha256=digest,mirrors=list(copies),scope=scope,external_skills_audited=False)
    if execute:
        try: unchanged=fingerprint(collection(root,require_all)[1])==digest
        except (OSError,ValueError):unchanged=False
        if not unchanged:result.update(status="stale",passed=False)
        save(root,REPORT,result)
    return result

def candidate(root,path,execute=False,osv_db=None,allow_network=False):
    directory=safe(root,path)
    files=read_tree(directory)
    if "SKILL.md" not in files:raise ValueError("Candidate must have SKILL.md at its root")
    if any(p.endswith("/SKILL.md") for p in files):raise ValueError("Nested skill manifests require separate review")
    name="candidate"
    digest=fingerprint({name:files})
    result=run_snapshot({name+"/"+k:v for k,v in files.items()},[name],execute,osv_db,allow_network)
    result.update(sha256=digest,scope="candidate-only")
    if execute and fingerprint({name:read_tree(directory)})!=digest:result.update(status="stale",passed=False)
    return result

def status(root):
    try:
        report=load(root,REPORT,None)
        current=fingerprint(collection(root)[1])
    except (OSError,ValueError,TypeError):
        return {"status":"invalid-scope-or-report","passed":False}
    if not isinstance(report,dict):return {"status":"not-scanned","passed":False,"sha256":current}
    if report.get("sha256")!=current or report.get("policy")!=POLICY or report.get("scanner_version")!=VERSION:
        return {"status":"stale","passed":False,"sha256":current}
    return {"status":report.get("status","unknown"),"passed":report.get("passed") is True,"sha256":current,"scope":report.get("scope","legacy collection"),"external_skills_audited":False,"note":"Local report, not a signed attestation."}

def audit_payload(payload,osv_db=None,allow_network=False):
    # Scan exactly the bytes to be installed, including matching native mirrors.
    copies={}
    canonical_prefix=".ai-toolkit/skills" if any(p.startswith(".ai-toolkit/skills/") for p in payload) else "skills"
    if canonical_prefix!="skills" and any(p.startswith("skills/") for p in payload):raise ValueError("Mixed canonical skill layouts")
    for prefix in (canonical_prefix,*ROOTS[1:]):
        files={p[len(prefix)+1:]:v for p,v in payload.items() if p.startswith(prefix+"/")}
        if files:copies[prefix]=files
    canonical=copies.get(canonical_prefix,{})
    names=sorted({p.split("/")[0] for p in canonical if p.count("/")==1 and p.endswith("/SKILL.md")})
    if not names or len(names)>32 or any(not NAME.fullmatch(n) for n in names) or any("/" not in p or p.split("/")[0] not in names for p in canonical) or any(v!=canonical for v in copies.values()):
        raise ValueError("Invalid proposed skill payload")
    if len(canonical)>MAX_FILES or sum(map(len,canonical.values()))>MAX_BYTES or any(len(v)>MAX_FILE for v in canonical.values()):raise ValueError("Skill payload exceeds limits")
    result=run_snapshot(canonical,names,True,osv_db,allow_network)
    return {**result,"sha256":fingerprint(copies),"scope":"proposed managed payload"}
