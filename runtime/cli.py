#!/usr/bin/env python3
"""Portable local multi-language AI toolkit commands."""
import argparse
from pathlib import Path
import sqlite3
import subprocess
import sys
sys.dont_write_bytecode = True
import common, memory, pipeline, inventory, quality, review, configure, memory_import, memory_audit
import privacy, privacy_sandbox, privacy_network, privacy_gateway, privacy_local, privacy_audit, providers, automation, session_capture, reports, dashboard, observability
import workspace, quality_runner, patch_agent, catalog, mcp_probe, languages, quality_selection, environments, skill_security, extensions, extension_artifacts, php_runtime, skill_inventory, layout, config_security

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project",type=Path,default=Path.cwd())
    s=p.add_subparsers(dest="command",required=True)
    s.add_parser("memory-index")
    q=s.add_parser("memory-search"); q.add_argument("query")
    q=s.add_parser("resume"); q.add_argument("--query",default=""); q.add_argument("--budget",type=int,default=12000)
    q=s.add_parser("memory-add"); q.add_argument("note",choices=memory.NAMES); q.add_argument("text"); q.add_argument("--apply",action="store_true")
    q=s.add_parser("workflow-start"); q.add_argument("task")
    s.add_parser("workflow-status")
    q=s.add_parser("workflow-advance"); q.add_argument("stage",choices=pipeline.STAGES); q.add_argument("--evidence",required=True); q.add_argument("--approve",action="store_true")
    q=s.add_parser("map"); q.add_argument("--limit",type=int,default=1500)
    q=s.add_parser("quality"); q.add_argument("--limit",type=int,default=100); q.add_argument("--save",action="store_true")
    q=s.add_parser("review"); q.add_argument("--base",default="main"); q.add_argument("--head",default="HEAD"); q.add_argument("--execute",action="store_true",help="Send diff to both configured providers; review sensitive content first"); q.add_argument("--timeout",type=int,default=180); q.add_argument("--confirm-sha"); q.add_argument("--save",action="store_true")
    q=s.add_parser("mcp"); q.add_argument("client",choices=("claude","codex")); q.add_argument("integration",choices=("context7","playwright","design-extract")); q.add_argument("--version"); q.add_argument("--binary",help="Reviewed absolute designlang executable for preview only"); q.add_argument("--apply",action="store_true")
    q=s.add_parser("hook"); q.add_argument("--apply",action="store_true")
    q=s.add_parser("session-hook"); q.add_argument("--apply",action="store_true")
    q=s.add_parser("dashboard"); q.add_argument("--history-limit",type=int,default=20)
    q=s.add_parser("dashboard-html"); q.add_argument("--history-limit",type=int,default=20)
    s.add_parser("usage")
    q=s.add_parser("health"); q.add_argument("--execute",action="store_true")
    q=s.add_parser("automate"); q.add_argument("brief"); q.add_argument("--provider",choices=("claude","codex"),default="claude"); q.add_argument("--execute",action="store_true"); q.add_argument("--confirm-sha"); q.add_argument("--timeout",type=int,default=90)
    s.add_parser("automation-status")
    q=s.add_parser("memory-audit"); q.add_argument("--staged",action="store_true"); q.add_argument("--save",action="store_true"); q.add_argument("--fail-on-review",action="store_true")
    q=s.add_parser("memory-import"); q.add_argument("source"); q.add_argument("--note",choices=memory.NAMES,required=True); q.add_argument("--apply",action="store_true"); q.add_argument("--confirm-sha")
    q=s.add_parser("session-submit"); q.add_argument("note",choices=memory.NAMES); q.add_argument("text")
    s.add_parser("session-list")
    q=s.add_parser("session-decide"); q.add_argument("id"); g=q.add_mutually_exclusive_group(required=True); g.add_argument("--approve",action="store_true"); g.add_argument("--reject",action="store_true")
    q=s.add_parser("quality-import"); q.add_argument("kind",choices=("phpunit","phpstan","composer")); q.add_argument("source"); q.add_argument("--apply",action="store_true")
    q=s.add_parser("workspace-create"); q.add_argument("name"); q.add_argument("--base",default="HEAD"); q.add_argument("--apply",action="store_true")
    s.add_parser("installation-status")
    q=s.add_parser("skill-inventory"); q.add_argument("--skills"); q.add_argument("--exclude-skills"); q.add_argument("--known-skill-names",default=None)
    q=s.add_parser("config-audit"); q.add_argument("--save",action="store_true"); q.add_argument("--fail-on-review",action="store_true")
    s.add_parser("config-audit-status")
    q=s.add_parser("privacy-policy"); q.add_argument("--classification",choices=privacy.CLASSIFICATIONS); q.add_argument("--allow-provider",choices=privacy.PROVIDERS,action="append"); q.add_argument("--apply",action="store_true")
    q=s.add_parser("privacy-check"); q.add_argument("file"); q.add_argument("--provider",choices=privacy.PROVIDERS,required=True)
    q=s.add_parser("privacy-snapshot"); q.add_argument("--include",action="append",required=True); q.add_argument("--destination-parent",type=Path); q.add_argument("--confirm-sha")
    q=s.add_parser("privacy-sandbox"); q.add_argument("--include",action="append",required=True); q.add_argument("--image",required=True); q.add_argument("--memory",type=int,default=1024); q.add_argument("--cpus",type=int,default=1); q.add_argument("--timeout",type=int,default=120); q.add_argument("--confirm-sha"); q.add_argument("--command",nargs=argparse.REMAINDER,required=True)
    s.add_parser("privacy-network")
    q=s.add_parser("privacy-api-config"); q.add_argument("--provider",choices=privacy.PROVIDERS); q.add_argument("--model"); q.add_argument("--apply",action="store_true")
    q=s.add_parser("privacy-api"); q.add_argument("file"); q.add_argument("--provider",choices=privacy.PROVIDERS,required=True); q.add_argument("--confirm-sha")
    q=s.add_parser("privacy-local"); q.add_argument("file"); q.add_argument("--image",required=True); q.add_argument("--model",type=Path,required=True); q.add_argument("--model-sha",required=True); q.add_argument("--executable",default="/app/llama-cli"); q.add_argument("--tokens",type=int,default=512); q.add_argument("--memory",type=int,default=8192); q.add_argument("--cpus",type=int,default=4); q.add_argument("--timeout",type=int,default=300); q.add_argument("--confirm-sha")
    s.add_parser("privacy-audit")
    s.add_parser("security-doctor")
    q=s.add_parser("security-scan"); q.add_argument("--execute",action="store_true"); q.add_argument("--osv-db"); q.add_argument("--allow-network",action="store_true")
    q=s.add_parser("skill-audit"); q.add_argument("--path",required=True); q.add_argument("--execute",action="store_true"); q.add_argument("--osv-db"); q.add_argument("--allow-network",action="store_true")
    s.add_parser("security-report")
    s.add_parser("security-status")
    s.add_parser("workspace-list")
    s.add_parser("stack")
    q=s.add_parser("environment"); q.add_argument("--save",action="store_true"); php_runtime.arguments(q,probe=True)
    q=s.add_parser("compatibility"); q.add_argument("--language",required=True,choices=environments.FAMILIES); q.add_argument("--target")
    q=s.add_parser("php-detect"); q.add_argument("--save",action="store_true"); php_runtime.arguments(q,probe=True)
    q=s.add_parser("php-compatibility"); q.add_argument("--target")
    q=s.add_parser("workspace-patch"); q.add_argument("name"); q.add_argument("patch"); q.add_argument("--apply",action="store_true"); q.add_argument("--confirm-sha")
    q=s.add_parser("workspace-quality"); q.add_argument("name"); q.add_argument("--checks",default="auto"); q.add_argument("--execute",action="store_true"); q.add_argument("--allow-network",action="store_true"); q.add_argument("--scope",choices=("all","clean","changed"),default="all"); q.add_argument("--optional-checks",default="",help="Comma-separated selected checks whose absence is non-blocking"); q.add_argument("--record-history",action="store_true",help="Store bounded local quality metrics; no raw output"); php_runtime.arguments(q)
    q=s.add_parser("workspace-commit"); q.add_argument("name"); q.add_argument("--message",required=True); q.add_argument("--approve",action="store_true")
    q=s.add_parser("workspace-rollback"); q.add_argument("name"); q.add_argument("--approve",action="store_true")
    q=s.add_parser("workspace-remove"); q.add_argument("name"); q.add_argument("--approve",action="store_true")
    q=s.add_parser("quality-run"); q.add_argument("--checks",default="auto"); q.add_argument("--execute",action="store_true"); q.add_argument("--allow-network",action="store_true"); q.add_argument("--scope",choices=("all","clean","changed"),default="all"); q.add_argument("--optional-checks",default="",help="Comma-separated selected checks whose absence is non-blocking"); q.add_argument("--record-history",action="store_true",help="Store bounded local quality metrics; no raw output"); php_runtime.arguments(q)
    q=s.add_parser("patch-propose"); q.add_argument("brief"); q.add_argument("--provider",choices=("claude","codex"),default="claude"); q.add_argument("--execute",action="store_true"); q.add_argument("--confirm-sha")
    s.add_parser("extension-list")
    q=s.add_parser("extension-plan"); q.add_argument("name",choices=tuple(extensions.REGISTRY))
    q=s.add_parser("artifact-import"); q.add_argument("kind",choices=extension_artifacts.KINDS); q.add_argument("source"); q.add_argument("--apply",action="store_true")
    s.add_parser("artifact-status")
    q=s.add_parser("architecture-query"); q.add_argument("query"); q.add_argument("--limit",type=int,default=20)
    q=s.add_parser("design-diff"); q.add_argument("--baseline",required=True); q.add_argument("--candidate",required=True)
    s.add_parser("plugin-list")
    q=s.add_parser("plugin-lock"); q.add_argument("name"); q.add_argument("version"); q.add_argument("--apply",action="store_true")
    q=s.add_parser("mcp-probe"); q.add_argument("--execute",action="store_true")
    a=p.parse_args(argv)
    try:
        root=a.project.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("Project must be a directory")
        c=a.command
        if c in ("memory-index","memory-search","resume","memory-add","memory-import","session-submit","session-hook"):
            layout.require(root,"memory")
        if c=="memory-index": out={"indexed":memory.index(root)}
        elif c=="memory-search": out=memory.search(root,a.query)
        elif c=="resume": out=memory.resume(root,a.query,a.budget)
        elif c=="memory-add": out=memory.append(root,a.note,a.text) if a.apply else {"preview":True,"note":a.note}
        elif c=="memory-audit": out=memory_audit.audit(root,a.staged,a.save)
        elif c=="memory-import": out=memory_import.run(root,a.source,a.note,a.apply,a.confirm_sha)
        elif c=="workflow-start": out=pipeline.start(root,a.task)
        elif c=="workflow-status": out=pipeline.describe(pipeline.status(root))
        elif c=="workflow-advance": out=pipeline.advance(root,a.stage,a.evidence,a.approve)
        elif c=="map": out=inventory.map_project(root,a.limit)
        elif c=="quality":
            out=quality.report(root,a.limit)
            if a.save: common.save(root,".ai-toolkit/state/quality.json",out)
        elif c=="review":
            out=review.run(root,a.base,a.head,a.execute,a.timeout,a.confirm_sha)
            if a.save: common.save(root,".ai-toolkit/state/review.json",out)
        elif c=="mcp": out=configure.mcp(root,a.client,a.integration,a.version,a.apply,a.binary)
        elif c=="hook": out=configure.hook(root,a.apply)
        elif c=="session-hook": out=configure.session_hook(root,a.apply)
        elif c=="dashboard-html": out=dashboard.render(root,a.history_limit)
        elif c=="usage": out=providers.totals(root)
        elif c=="health": out=providers.health(root,a.execute)
        elif c=="automate": out=automation.run(root,a.brief,a.provider,a.execute,a.timeout,a.confirm_sha)
        elif c=="automation-status": out=automation.status(root)
        elif c=="session-submit": out=session_capture.submit(root,a.note,a.text)
        elif c=="session-list": out=session_capture.listing(root)
        elif c=="session-decide": out=session_capture.decide(root,a.id,a.approve)
        elif c=="quality-import": out=reports.import_report(root,a.kind,a.source,a.apply)
        elif c=="workspace-create": out=workspace.create(root,a.name,a.base,a.apply)
        elif c=="stack": out={**languages.describe(root),"quality_selection":quality_selection.recommend(root),"environment":environments.inspect(root)}
        elif c in ("environment","php-detect"):
            backend=php_runtime.select(root,php_runtime.options(a),a.probe)
            families=["php"] if c=="php-detect" or backend["mode"]!="local" else None
            out=environments.inspect(root,families,backend)
            if c=="environment" and families is not None:
                other=environments.inspect(root)
                other["languages"].update(out["languages"]);out=other
            if a.save: common.save(root,".ai-toolkit/state/environment.json",out)
        elif c in ("compatibility","php-compatibility"):
            out=environments.compatibility(root,"php" if c=="php-compatibility" else a.language,a.target)
        elif c=="installation-status": out=layout.describe(root)
        elif c=="skill-inventory": out=skill_inventory.report(root,a.skills,a.exclude_skills,a.known_skill_names)
        elif c=="config-audit": out=config_security.scan(root,a.save)
        elif c=="config-audit-status": out=config_security.status(root)
        elif c=="privacy-policy": out=privacy.configure(root,a.classification,a.allow_provider,a.apply)
        elif c=="privacy-check": out=privacy.inspect_file(root,a.file,a.provider)
        elif c=="privacy-snapshot": out=privacy.snapshot(root,a.include,a.destination_parent,a.confirm_sha)
        elif c=="privacy-sandbox": out=privacy_sandbox.run(root,a.include,a.image,a.command,a.memory,a.cpus,a.timeout,a.confirm_sha)
        elif c=="privacy-network": out=privacy_network.describe()
        elif c=="privacy-api-config": out=privacy_gateway.configure(root,a.provider,a.model,a.apply)
        elif c=="privacy-api": out=privacy_gateway.file_request(root,a.file,a.provider,a.confirm_sha)
        elif c=="privacy-local": out=privacy_local.run(root,a.file,a.image,a.model,a.model_sha,a.executable,a.tokens,a.memory,a.cpus,a.timeout,a.confirm_sha)
        elif c=="privacy-audit": out=privacy_audit.summary(root)
        elif c=="security-doctor": out=skill_security.doctor()
        elif c=="security-scan": out=skill_security.scan(root,a.execute,a.osv_db,a.allow_network)
        elif c=="skill-audit": out=skill_security.candidate(root,a.path,a.execute,a.osv_db,a.allow_network)
        elif c=="security-report": out={"current":skill_security.status(root),"report":common.load(root,skill_security.REPORT,None)}
        elif c=="security-status": out=skill_security.status(root)
        elif c=="workspace-list": out=workspace.listing(root)
        elif c=="workspace-patch": out=workspace.apply_patch(root,a.name,a.patch,a.apply,a.confirm_sha)
        elif c=="workspace-quality":
            if a.record_history and not a.execute:raise ValueError("--record-history requires --execute")
            out=workspace.gate(root,a.name,a.checks.split(","),a.execute,a.allow_network,php_selection=php_runtime.options(a),scope=a.scope,optional=[x.strip() for x in a.optional_checks.split(",") if x.strip()])
            if a.record_history:observability.record(root,out,"workspace")
        elif c=="workspace-commit": out=workspace.commit(root,a.name,a.message,a.approve)
        elif c=="workspace-rollback": out=workspace.rollback(root,a.name,a.approve)
        elif c=="workspace-remove": out=workspace.remove(root,a.name,a.approve)
        elif c=="quality-run":
            if a.record_history and not a.execute:raise ValueError("--record-history requires --execute")
            out=quality_runner.run(root,a.checks.split(","),a.execute,a.allow_network,php_selection=php_runtime.options(a),scope=a.scope,optional=[x.strip() for x in a.optional_checks.split(",") if x.strip()])
            if a.execute: common.save(root,".ai-toolkit/state/executed-quality.json",out)
            if a.record_history:observability.record(root,out)
        elif c=="patch-propose": out=patch_agent.propose(root,a.brief,a.provider,a.execute,a.confirm_sha)
        elif c=="extension-list": out=extensions.listing(root)
        elif c=="extension-plan": out=extensions.plan(root,a.name)
        elif c=="artifact-import": out=extension_artifacts.import_artifact(root,a.kind,a.source,a.apply)
        elif c=="artifact-status": out=extension_artifacts.status(root)
        elif c=="architecture-query": out=extension_artifacts.architecture_query(root,a.query,a.limit)
        elif c=="design-diff": out=extension_artifacts.design_diff(root,a.baseline,a.candidate)
        elif c=="plugin-list": out=catalog.listing(root)
        elif c=="plugin-lock": out=catalog.lock(root,a.name,a.version,a.apply)
        elif c=="mcp-probe": out=mcp_probe.probe(a.execute)
        elif c=="dashboard":
            out={"memory_governance":memory_audit.dashboard_status(root),"quality_history":dashboard.history_data(root,a.history_limit),"workflow":pipeline.describe(pipeline.status(root)),"memory_notes":[name for name,_ in memory.notes(root)],"quality":common.load(root,".ai-toolkit/state/quality.json",None),"review":common.load(root,".ai-toolkit/state/review.json",None)}
        common.emit(out)
        if c=="quality" and (not out["available"] or out["failed"] or out["skipped"] or out["truncated"]):
            return 1
        if c=="review" and a.execute and any(x["status"]!="ok" for x in out["providers"].values()):
            return 1
        if c=="automate" and out.get("status")=="stopped":
            return 1
        if c=="health" and a.execute and not all(out["tools"][p].get("live_probe") for p in ("claude","codex")):
            return 1
        if c in ("quality-run","workspace-quality") and a.execute and not out["passed"]:
            return 1
        if c in ("compatibility","php-compatibility") and out.get("candidate",{}).get("status")=="conflict": return 1
        if c in ("security-scan","skill-audit") and a.execute and not out["passed"]: return 1
        if c in ("php-detect","environment") and a.probe and backend["status"]!="ready": return 1
        if c=="skill-inventory" and not out["passed"]: return 1
        if c=="memory-audit" and (not out["gate_passed"] or a.fail_on_review and out["counts"]["review"]): return 1
        if c=="config-audit" and (not out["gate_passed"] or a.fail_on_review and out["counts"]["review"]): return 1
        if c=="privacy-api" and out.get("status") not in ("preview","ok"): return 1
        if c=="privacy-local" and out.get("status") not in ("preview","ok"): return 1
        if c=="privacy-sandbox" and (out.get("passed") is False or out.get("status")=="failed"): return 1
        if c in ("privacy-check","privacy-snapshot") and not out["passed"]: return 1
        if c=="patch-propose" and a.execute and out.get("status") in ("blocked-security","error","unavailable","oversize","failed-or-invalid-output","missing-auth","invalid-response","transport-failed","upstream-refused","oversize-response","audit-incomplete"): return 1
        if c=="config-audit-status" and (out["status"]!="current" or not out["current"]["gate_passed"]): return 1
        if c=="security-status" and not out["passed"]: return 1
        if c=="mcp-probe" and a.execute and out["status"]!="initialized":
            return 1
        return 0
    except (ValueError,OSError,sqlite3.Error,subprocess.SubprocessError,TypeError,TimeoutError) as exc:
        print(f"ERROR: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
