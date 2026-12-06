"""Explicit local execution of trusted, installed PHP quality tools."""
import shutil
import subprocess
import time
from common import safe
import quality
import python_tools
import js_tools
import infra_tools
import quality_selection

CHECKS=("lint","phpunit","phpstan","php-cs-fixer","composer-audit")+python_tools.CHECKS+js_tools.CHECKS+infra_tools.CHECKS

def plan(root,checks,network=False):
    selected=quality_selection.expand(root,checks)
    if not selected or any(c not in CHECKS for c in selected): raise ValueError("Unknown quality check")
    php=shutil.which("php")
    items=[]
    for name in selected:
        cmd=None
        if name in python_tools.CHECKS:
            cmd=python_tools.command(name,network)
        elif name in js_tools.CHECKS:
            cmd=js_tools.command(root,name,network)
        elif name in infra_tools.CHECKS:
            cmd=infra_tools.command(root,name)
        elif name=="lint":
            cmd=[php,"-n","-l","<tracked PHP files>"] if php else None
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
        items.append({"check":name,"command":cmd,"status":"ready" if cmd else "unavailable"})
    return items

def run(root,checks,execute=False,network=False,timeout=180):
    items=plan(root,checks,network)
    if not execute: return {"status":"preview","checks":items,"passed":False}
    results=[]
    for item in items:
        start=time.monotonic()
        entry=dict(item)
        if item["status"]=="unavailable":
            results.append(entry)
            continue
        try:
            if item["check"]=="python-syntax":
                report=python_tools.scan(root)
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
        except (OSError,subprocess.TimeoutExpired):
            entry["status"]="error"
        entry["seconds"]=round(time.monotonic()-start,3)
        results.append(entry)
    return {"status":"completed","checks":results,"passed":all(r["status"]=="passed" for r in results)}
