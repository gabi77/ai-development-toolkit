"""Explicit local quality execution with version evidence."""
import shutil
import subprocess
import time
from common import safe
import quality
import python_tools
import js_tools
import infra_tools
import quality_selection
import environments
import php_runtime
import languages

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
                if name=="phpstan": cmd+=["analyse","--no-progress","--error-format=json"]
                if name=="php-cs-fixer": cmd+=["fix","--dry-run","--diff","--using-cache=no","--format=json"]
        conflicts=environments.blockers(environment,name)
        package=languages.PHP_TOOLS.get(name)
        tool_conflict=bool(package and environment["languages"].get("php",{}).get("locked_php_results",{}).get(package)=="mismatch")
        status="blocked-version-mismatch" if conflicts else "blocked-tool-version-mismatch" if tool_conflict else "ready" if cmd else "probe-required" if name in php_runtime.PHP_CHECKS and backend["status"]=="probe-required" else "unavailable"
        items.append({"check":name,"command":cmd,"status":status,"version_conflicts":conflicts,"locked_tool_conflict":package if tool_conflict else None})
    return items

def run(root,checks,execute=False,network=False,timeout=180,php_selection=None):
    selected=quality_selection.expand(root,checks)
    if not selected or any(c not in CHECKS for c in selected):raise ValueError("Unknown quality check")
    if any(c in ("composer-audit","pip-audit","npm-audit") for c in selected) and not network:raise ValueError("Dependency audit requires explicit --allow-network")
    backend=php_runtime.select(root,php_selection,execute and any(c in php_runtime.PHP_CHECKS for c in selected))
    environment=environments.inspect(root,environments.relevant(selected),backend)
    items=plan(root,selected,network,environment,backend)
    if not execute: return {"status":"preview","checks":items,"environment":environment,"passed":False}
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
                    proc=php_runtime.run_tool(root,backend,item["check"],timeout)
                    if proc is None:entry.update(status="unavailable")
                    else:entry.update(status="passed" if proc.returncode==0 else "failed",exit=proc.returncode,stdout_bytes=len(proc.stdout),stderr_bytes=len(proc.stderr))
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
                entry.update(status="passed" if proc.returncode==0 else "failed",exit=proc.returncode,
                             stdout_bytes=len(proc.stdout),stderr_bytes=len(proc.stderr))
        except (OSError,ValueError,subprocess.TimeoutExpired):
            entry["status"]="error"
        entry["seconds"]=round(time.monotonic()-start,3)
        results.append(entry)
    return {"status":"completed","checks":results,"environment":environment,"passed":all(r["status"]=="passed" for r in results)}
