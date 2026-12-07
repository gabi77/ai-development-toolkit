"""Explicit local quality execution with version evidence."""
import json
import shutil
import subprocess
import time
from common import safe, git
from pathlib import Path
import os
import quality
import python_tools
import js_tools
import infra_tools
import quality_selection
import environments
import php_runtime
import languages

FIXER_CONFIGS=(".php-cs-fixer.php",".php-cs-fixer.dist.php")

CHECKS=("lint","phpunit","phpstan","php-cs-fixer","composer-audit","composer-platform")+python_tools.CHECKS+js_tools.CHECKS+infra_tools.CHECKS

def plan(root,checks,network=False,environment=None,backend=None):
    selected=quality_selection.expand(root,checks)
    if not selected or any(c not in CHECKS for c in selected): raise ValueError("Unknown quality check")
    backend=backend if backend is not None else php_runtime.select(root)
    environment=environment if environment is not None else environments.inspect(root,environments.relevant(selected),backend)
    php=shutil.which("php")
    items=[]
    for name in selected:
        cmd=None
        if name in php_runtime.PHP_CHECKS and backend["mode"]!="local":
            if name=="composer-audit" and not network:raise ValueError("Composer audit requires explicit --allow-network")
            if backend["status"]=="ready":cmd=php_runtime.tool_command(backend,name)
        elif name in python_tools.CHECKS:
            cmd=python_tools.command(name,network)
        elif name in js_tools.CHECKS:
            cmd=js_tools.command(root,name,network)
        elif name in infra_tools.CHECKS:
            cmd=infra_tools.command(root,name)
        elif name=="lint":
            cmd=[php,"-n","-l","<tracked PHP files>"] if php else None
        elif name=="composer-platform":
            composer=shutil.which("composer")
            if composer: cmd=[composer,"--no-plugins","--no-scripts","check-platform-reqs","--no-interaction"]
        elif name=="composer-audit":
            if not network: raise ValueError("Composer audit requires explicit --allow-network")
            composer=shutil.which("composer")
            if composer: cmd=[composer,"--no-plugins","--no-scripts","audit","--format=json","--no-interaction"]
        else:
            tool=safe(root,"vendor/bin/"+name)
            if php and tool.is_file():
                cmd=[php,str(tool)]
                if name=="phpstan": cmd+=["analyse","--no-progress","--error-format=json","--memory-limit="+backend.get("memory","512M")]
                if name=="php-cs-fixer": cmd+=["fix","--dry-run","--diff","--using-cache=no","--format=json"]
        conflicts=environments.blockers(environment,name)
        package=languages.PHP_TOOLS.get(name)
        tool_conflict=bool(package and environment["languages"].get("php",{}).get("locked_php_results",{}).get(package)=="mismatch")
        status="blocked-version-mismatch" if conflicts else "blocked-tool-version-mismatch" if tool_conflict else "ready" if cmd else "probe-required" if name in php_runtime.PHP_CHECKS and backend["status"]=="probe-required" else "unavailable"
        items.append({"check":name,"command":cmd,"status":status,"version_conflicts":conflicts,"locked_tool_conflict":package if tool_conflict else None})
    return items

def process_result(name,proc):
    out={"status":"passed" if proc.returncode==0 else "failed","exit":proc.returncode,
         "stdout_bytes":len(proc.stdout),"stderr_bytes":len(proc.stderr)}
    # Keep diagnostics bounded; never persist raw stderr, diffs or environment.
    if name not in ("phpstan","php-cs-fixer"):return out
    stderr=proc.stderr[:65536].decode("utf-8",errors="replace").lower()
    if name=="php-cs-fixer":
        # Report recognized compatibility warnings without storing arbitrary stderr.
        if ("minimum php version" in stderr or "minimum version of php" in stderr or
            "minimum php" in stderr or "php version" in stderr and "composer.json" in stderr):
            out["warnings"]=[{"code":"php-runtime-compatibility","message":"PHP-CS-Fixer reported a PHP version compatibility warning; compare runtime and Composer PHP constraints."}]
    if proc.returncode and any(x in stderr for x in ("allowed memory size","out of memory","memory limit exhausted","memory limit of")):
        out["status"]="memory-limit"
        return out
    if len(proc.stdout)>4*1024*1024:
        if proc.returncode:out["status"]="tool-error"
        return out
    try:
        data=json.loads(proc.stdout)
        if not isinstance(data,dict):raise ValueError("Invalid diagnostics")
        details=[]
        if name=="phpstan":
            files=data.get("files",{})
            errors=data.get("errors",[])
            if not isinstance(files,dict) or not isinstance(errors,list):raise ValueError("Invalid PHPStan report")
            for path,info in files.items():
                for msg in info.get("messages",[]):
                    if len(details)>=10:break
                    details.append({"file":str(path)[:500],"line":msg.get("line"),"message":str(msg.get("message",""))[:500]})
                if len(details)>=10:break
            if proc.returncode and (errors or not details):out["status"]="tool-error"
        else:
            files=data.get("files",[])
            if not isinstance(files,list):raise ValueError("Invalid fixer report")
            details=[{"file":str(item["name"])[:500]} for item in files[:10] if isinstance(item,dict) and "name" in item]
            if proc.returncode and proc.returncode not in (4,8,12):out["status"]="tool-error"
        out["diagnostics"]=details
    except (ValueError,TypeError,AttributeError):
        if proc.returncode:out["status"]="tool-error"
    return out

def fixer_source(name):
    path=Path(name)
    return (name not in FIXER_CONFIGS and path.suffix.lower() in (".php",".phtml")
            and not set(path.parts).intersection({"vendor","generated","var","node_modules",".ai-toolkit"}))

def fixer_config(root):
    for name in FIXER_CONFIGS:
        path=safe(root,name)
        if path.is_file():return name
    return None

def fixer_scope(root,scope):
    if scope not in ("all","clean","changed"):raise ValueError("Invalid fixer scope")
    # Include staged and unstaged modifications, plus untracked files.
    def paths(*args):
        return {os.fsdecode(p) for p in git(root,*args).split(b"\0") if p}
    tracked=paths("ls-files","-z")
    dirty=paths("diff","--name-only","-z","--no-renames","--") | paths("diff","--cached","--name-only","-z","--no-renames","--") | paths("ls-files","--others","--exclude-standard","-z")
    candidates=tracked-dirty if scope=="clean" else dirty if scope=="changed" else set()
    selected=[]
    for name in sorted(candidates):
        if not fixer_source(name):continue
        path=safe(root,name)
        if path.is_file():selected.append("./"+name)
    if len(selected)>1000 or sum(len(os.fsencode(p))+1 for p in selected)>65536:
        raise ValueError("Fixer scope exceeds safe argument budget; narrow the project")
    return {"scope":scope,"paths":selected,"dirty":sorted(dirty)}

def summarize(items,preview=False):
    counts={}
    blocking=[]
    warnings=[]
    for item in items:
        status=item["status"]
        counts[status]=counts.get(status,0)+1
        # Optional means only absence is tolerated; actual findings still fail.
        blocks=status not in ("passed","skipped-empty-scope","not-applicable") and not (status=="unavailable" and not item["required"])
        item["blocks_gate"]=None if preview else blocks
        if not preview and blocks:blocking.append(item["check"])
        if status=="unavailable" and not item["required"]:warnings.append(item["check"])
    executed=sum(counts.get(s,0) for s in ("passed","failed","tool-error","memory-limit","timeout"))
    return {"counts":counts,"blocking_checks":blocking,"optional_unavailable":warnings,
            "executed_checks":executed,"coverage":"partial" if warnings else "selected-scope",
            "passed":False if preview else not blocking and executed>0}

def run(root,checks,execute=False,network=False,timeout=180,php_selection=None,scope="all",optional=()):
    selected=quality_selection.expand(root,checks)
    if not selected or any(c not in CHECKS for c in selected):raise ValueError("Unknown quality check")
    if any(c in ("composer-audit","pip-audit","npm-audit") for c in selected) and not network:raise ValueError("Dependency audit requires explicit --allow-network")
    if isinstance(optional,str):raise ValueError("Optional checks must be a sequence")
    if set(optional)-set(selected):raise ValueError("Optional checks must be selected checks")
    backend=php_runtime.select(root,php_selection,execute and any(c in php_runtime.PHP_CHECKS for c in selected))
    environment=environments.inspect(root,environments.relevant(selected),backend)
    items=plan(root,selected,network,environment,backend)
    if scope!="all" and "php-cs-fixer" not in selected:raise ValueError("--scope applies to php-cs-fixer only")
    fixer_dirty=None
    for item in items:
        name=item["check"]
        item["required"]=name not in optional
        # Only skip infrastructure checks when the corresponding input is absent.
        if name=="hadolint" and not safe(root,"Dockerfile").is_file():
            item.update(status="not-applicable",required=False,reason="No root Dockerfile")
        elif name=="compose-config" and not any(safe(root,p).is_file() for p in infra_tools.COMPOSE):
            item.update(status="not-applicable",required=False,reason="No root Compose file")
        if item["status"]=="unavailable":
            item["reason"]="Required tool or runtime unavailable" if item["required"] else "Optional tool or runtime unavailable"
        if name!="php-cs-fixer":continue
        try:
            selection=fixer_scope(root,scope)
        except subprocess.CalledProcessError:
            if scope!="all":raise ValueError("Git repository required for restricted fixer scope")
            selection={"scope":"all","paths":[],"dirty":[]}
        else:
            fixer_dirty=set(selection["dirty"])
        item["git_status_available"]=fixer_dirty is not None
        item["scope"]=scope
        modified_php=[name for name in selection["dirty"] if fixer_source(name)]
        item["modified_files"]=modified_php[:100]
        item["modified_count"]=len(selection["dirty"])
        item["modified_php_count"]=len(modified_php)
        if scope!="all":
            item["selected_count"]=len(selection["paths"])
            if item["status"]=="ready" and not selection["paths"]:
                item["status"]="skipped-empty-scope"
            elif selection["paths"]:
                try:
                    config=fixer_config(root)
                except ValueError:
                    config=None
                item["config"]=config
                if config is None and item["status"] in ("ready","probe-required"):
                    item.update(status="blocked-missing-fixer-config",command=None,
                                reason="Restricted PHP-CS-Fixer scope requires a safe project .php-cs-fixer.php or .php-cs-fixer.dist.php")
                elif item["command"] and config is not None:
                    item["command"]+=["--config="+config,"--path-mode=intersection","--",*selection["paths"]]
    if not execute: return {"status":"preview","checks":items,"environment":environment,"summary":summarize(items,True),"passed":False}
    results=[]
    for item in items:
        start=time.monotonic()
        entry=dict(item)
        if item["status"]!="ready":
            results.append(entry)
            continue
        try:
            if item["check"] in php_runtime.PHP_CHECKS and backend["mode"]!="local":
                if item["check"]=="lint":
                    report=php_runtime.lint(root,backend,timeout)
                    ok=report["available"] and report["total"]>0 and not(report["failed"] or report["skipped"] or report["truncated"])
                    entry.update(status="passed" if ok else "failed",report=report)
                else:
                    proc=php_runtime.run_tool(root,backend,item["check"],timeout,command_override=item["command"])
                    if proc is None:entry.update(status="unavailable",reason="Tool missing in selected container")
                    else:entry.update(process_result(item["check"],proc))
            elif item["check"]=="python-syntax":
                report=python_tools.scan(root,feature_version=environments.python_floor(environment))
                ok=report["total"]>0 and not(report["failed"] or report["skipped"] or report["truncated"])
                entry.update(status="passed" if ok else "failed",report=report)
            elif item["check"]=="node-syntax":
                report=js_tools.syntax(root)
                ok=report["available"] and report["total"]>0 and not(report["failed"] or report["skipped"] or report["truncated"])
                entry.update(status="passed" if ok else "failed",report=report)
            elif item["check"]=="lint":
                report=quality.report(root,limit=1000)
                ok=report["available"] and report["total"]>0 and not(report["failed"] or report["skipped"] or report["truncated"])
                entry.update(status="passed" if ok else "failed",report=report)
            else:
                proc=subprocess.run(item["command"],cwd=root,capture_output=True,timeout=min(max(timeout,10),600))
                entry.update(process_result(item["check"],proc))
        except subprocess.TimeoutExpired:
            entry["status"]="timeout"
        except (OSError,ValueError):
            entry["status"]="tool-error"
        if item["check"]=="php-cs-fixer":
            dirty=fixer_dirty
            for diagnostic in entry.get("diagnostics",[]):
                path=diagnostic.get("file","")
                if path.startswith("./"):path=path[2:]
                if path.startswith("/"):
                    prefix=(str(root.resolve()) if backend["mode"]=="local" else backend["workdir"]).rstrip("/")+"/"
                    path=path[len(prefix):] if path.startswith(prefix) else path
                diagnostic["modified"]=None if dirty is None else path in dirty
        entry["seconds"]=round(time.monotonic()-start,3)
        results.append(entry)
    summary=summarize(results)
    return {"status":"completed","checks":results,"environment":environment,"summary":summary,"passed":summary["passed"]}
