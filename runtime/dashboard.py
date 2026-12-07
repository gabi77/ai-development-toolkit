"""Offline static HTML dashboard. No server, scripts, external resources."""
import html
import sqlite3
import observability
import memory_audit
import json
from common import atomic,safe,load
import providers,reports,automation,pipeline,session_capture,workspace,catalog,skill_security,extension_artifacts,layout,config_security

def history_data(root,history_limit=20):
    if not 1<=history_limit<=observability.MAX_RUNS:raise ValueError("History limit must be 1–200")
    try: history=observability.summary(root,history_limit)
    except (OSError,ValueError,sqlite3.Error): history={"status":"unavailable","reason":"Local quality history cannot be read safely"}
    return history

def data(root,history_limit=20):
    return {"memory_governance":memory_audit.dashboard_status(root),"quality_history":history_data(root,history_limit),"configuration_security":config_security.status(root),"installation":layout.describe(root),"workflow":pipeline.describe(pipeline.status(root)),"automation":automation.status(root).get("status"),"usage":providers.totals(root),"skill_security":{"current":skill_security.status(root),"report":load(root,skill_security.REPORT,None)},"environment":load(root,".ai-toolkit/state/environment.json",None),"quality":load(root,".ai-toolkit/state/quality.json",None),"imported_quality":load(root,reports.PATH,{}),"workspaces":workspace.listing(root),"executed_quality":load(root,".ai-toolkit/state/executed-quality.json",None),"extension_artifacts":extension_artifacts.status(root),"plugin_locks":catalog.listing(root)["locks"],"pending_summaries":sum(r["status"]=="pending" for r in session_capture.listing(root).values())}

def render(root,history_limit=20):
    d=data(root,history_limit)
    esc=lambda x:html.escape(str(x),quote=True)
    sections=[]
    for title,value in d.items():
        # Never render executable report content or raw candidate summaries.
        sections.append("<section><details open><summary>"+esc(title.replace("_"," ").title())+"</summary><pre>"+esc(json.dumps(value,ensure_ascii=False,indent=2))+"</pre></details></section>")
    history=d["quality_history"]
    headline="<p>Quality history unavailable or empty.</p>"
    if history.get("window_runs"):
        headline="<p>Recorded quality runs: "+esc(history["window_runs"])+" • Passed: "+esc(history["passed_runs"])+"</p>"
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>AI Toolkit</title><style>body{font:16px system-ui;background:#111827;color:#e5e7eb;margin:0;padding:24px}main{max-width:1200px;margin:auto}h1{font-size:30px}summary{font-size:18px;color:#93c5fd;cursor:pointer;font-weight:600}article{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:16px}section{background:#1f2937;border:1px solid #374151;padding:16px;border-radius:12px;min-width:0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}</style><main><h1>AI Development Toolkit</h1><p>Local snapshot • provider-reported usage • imported reports are not proof of execution</p>'''+headline+'''<article>'''+ "".join(sections)+"</article></main></html>"
    path=safe(root,".ai-toolkit/state/dashboard.html")
    atomic(path,page)
    return {"path":str(path),"format":"offline-html"}
