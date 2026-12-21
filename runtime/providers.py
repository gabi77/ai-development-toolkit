"""Opt-in headless provider adapters and reported usage; no automatic credentials."""
import json
import os
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from uuid import uuid4
from common import load, save
import privacy

PATH=".ai-toolkit/state/usage.json"
KEYS=("input_tokens","output_tokens","cached_input_tokens","cache_creation_input_tokens","cache_read_input_tokens","reasoning_output_tokens")
MAX_PROMPT=120000

def extract_usage(provider, data):
    if not isinstance(data,dict):
        return {}
    return {k:v for k,v in data.items() if k in KEYS and type(v) is int and v>=0}

def parse(provider, raw):
    if provider=="claude":
        obj=json.loads(raw)
        if not isinstance(obj,dict) or obj.get("is_error") or not isinstance(obj.get("result"),str):
            raise ValueError("Invalid or failed Claude result")
        return obj["result"],extract_usage(provider,obj.get("usage"))
    text=[]
    usage={}
    complete=False
    for line in raw.splitlines():
        if not line.strip(): continue
        event=json.loads(line)
        if event.get("type")=="turn.failed":
            raise ValueError("Codex turn failed")
        if event.get("type")=="item.completed":
            item=event.get("item",{})
            if item.get("type")=="agent_message" and isinstance(item.get("text"),str):
                text.append(item["text"])
        if event.get("type")=="turn.completed":
            complete=True
            usage=extract_usage(provider,event.get("usage"))
    if not complete or not text:
        raise ValueError("Incomplete Codex output")
    return "\n".join(text),usage

def record(root, provider, usage, label, elapsed):
    rows=load(root,PATH,[])
    if not isinstance(rows,list): raise ValueError("Invalid usage store")
    rows.append({"id":str(uuid4()),"provider":provider,"label":label,"at":datetime.now(timezone.utc).isoformat(),"seconds":round(elapsed,3),"usage":usage})
    save(root,PATH,rows)

def totals(root):
    rows=load(root,PATH,[])
    result={}
    for row in rows:
        p=row["provider"]
        a=result.setdefault(p,{"calls":0,"reported_calls":0,"fields":{},"seconds":0})
        a["calls"]+=1
        a["seconds"]+=row["seconds"]
        if row["usage"]: a["reported_calls"]+=1
        for key,value in row["usage"].items():
            a["fields"][key]=a["fields"].get(key,0)+value
    return {"providers":result,"note":"Provider-reported fields; cache semantics differ. No estimated or missing values substituted; no billing estimate."}

def invoke(root,provider,prompt,label="probe",timeout=120):
    if provider not in ("claude","codex"): raise ValueError("Unknown provider")
    if len(prompt.encode())>MAX_PROMPT: raise ValueError("Prompt exceeds 120 KB")
    binary=shutil.which(provider)
    if not binary: return {"status":"unavailable","provider":provider}
    # A read-only Codex sandbox is not a confidentiality boundary.
    # Do not submit any prompt until a tool-free or isolated adapter exists.
    if provider=="codex":
        return {"status":"blocked-security","provider":provider,
                "reason":"Codex execution requires verified tool isolation"}
    # Inspect the exact prompt (including diff, role contracts and prior advice)
    # before starting any client. Never echo the prompt or matched values.
    preflight=privacy.check(root,provider,prompt)
    if not preflight["passed"]:
        return {"status":"blocked-security","provider":provider,
                "reason":"Privacy policy or local data preflight refused transmission",
                "preflight":preflight}
    args=[binary,"-p","--output-format","json","--tools","",
          "--permission-mode","plan","--max-turns","1",
          "--strict-mcp-config","--mcp-config",'{"mcpServers":{}}',
          "--setting-sources","","--disable-slash-commands"]
    # Preserve basic runtime and local authentication discovery, not arbitrary
    # project credentials or client configuration overrides.
    env={key:os.environ[key] for key in
         ("PATH","HOME","USERPROFILE","SYSTEMROOT","WINDIR","LANG","LC_ALL",
          "TMPDIR","TMP","TEMP") if key in os.environ}
    start=time.monotonic()
    try:
        # Temporary working directory; managed client policies may still apply.
        with tempfile.TemporaryDirectory() as tmp:
            proc=subprocess.run(args,input=prompt,text=True,cwd=tmp,env=env,capture_output=True,timeout=min(max(timeout,10),300))
        if proc.returncode:
            return {"status":"error","provider":provider,"exit":proc.returncode}
        if len(proc.stdout.encode())>4*1024*1024:
            return {"status":"oversize","provider":provider}
        text,usage=parse(provider,proc.stdout)
        record(root,provider,usage,label,time.monotonic()-start)
        return {"status":"ok","provider":provider,"report":text[:24000],"usage":usage}
    except (OSError,ValueError,subprocess.TimeoutExpired):
        return {"status":"failed-or-invalid-output","provider":provider}

def health(root,execute=False):
    results={}
    for name in ("claude","codex","npx","php","composer"):
        binary=shutil.which(name)
        entry={"installed":bool(binary)}
        if binary:
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    p=subprocess.run([binary,"--version"],cwd=tmp,capture_output=True,text=True,timeout=10)
                entry["version"]=(p.stdout.strip() or p.stderr.strip())[:250] if p.returncode==0 else None
            except (OSError,subprocess.TimeoutExpired): entry["version"]=None
        results[name]=entry
    if execute:
        for name in ("claude","codex"):
            result=invoke(root,name,"Respond with exactly TOOLKIT_OK. Do not call tools.",label="synthetic-probe",timeout=60)
            results[name]["live_probe"]=result["status"]=="ok" and result.get("report","").strip()=="TOOLKIT_OK"
    return {"tools":results,"live_requested":execute,"mcp":"Not tested: local config is not evidence of remote connectivity."}
