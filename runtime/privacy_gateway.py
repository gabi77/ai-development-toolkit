"""Operator-configured, text-only API broker. No listener, native CLI, tools or fallback."""
import hashlib
import json
import os
import re

from common import save
import privacy
import privacy_network
import privacy_audit

CONFIG=".ai-toolkit/state/privacy-models.json"
KEY_ENV={"claude":"ANTHROPIC_API_KEY","codex":"OPENAI_API_KEY"}
MAX_PROMPT=120000
MAX_TOKENS=2048


def valid_model(provider,model):
    return isinstance(model,str) and bool(re.fullmatch(
        r"claude-[a-zA-Z0-9._-]{1,100}" if provider=="claude" else
        r"(?:gpt-|o[1-9])[-a-zA-Z0-9._]{0,100}",model))


def models(root):
    try:
        raw=privacy.read_regular(root,CONFIG,4096)
        obj=json.loads(raw,object_pairs_hook=privacy.unique_object)
        if (not isinstance(obj,dict) or set(obj)!={"schema","models"} or type(obj["schema"]) is not int or
                obj["schema"]!=1 or not isinstance(obj["models"],dict) or
                any(k not in KEY_ENV or not valid_model(k,v) for k,v in obj["models"].items())):
            raise ValueError("Invalid API gateway configuration")
        return {"configured":True,"models":obj["models"]}
    except FileNotFoundError:
        return {"configured":False,"models":{}}
    except (OSError,ValueError,TypeError):
        return {"configured":False,"models":{}}


def configure(root,provider=None,model=None,apply=False):
    old=models(root)
    if provider is None:
        if model is not None or apply:
            raise ValueError("Specify provider and model")
        return old
    if provider not in KEY_ENV or not valid_model(provider,model):
        raise ValueError("Specify a reviewed exact provider model ID")
    data={**old["models"],provider:model}
    if apply:
        save(root,CONFIG,{"schema":1,"models":data})
    return {"status":"applied" if apply else "preview","models":data,
            "note":"API credentials remain in the operator environment only"}


def payload(provider,model,prompt):
    if provider not in KEY_ENV or not valid_model(provider,model):
        raise ValueError("Invalid API model selection")
    if not isinstance(prompt,str) or not prompt.strip() or len(prompt.encode())>MAX_PROMPT:
        raise ValueError("Prompt must be nonempty and bounded")
    if provider=="claude":
        return {"model":model,"max_tokens":MAX_TOKENS,
                "messages":[{"role":"user","content":prompt}]}
    return {"model":model,"max_output_tokens":MAX_TOKENS,"input":prompt,"store":False}


def prepare(root,provider,prompt):
    if provider not in KEY_ENV:
        raise ValueError("Unknown provider")
    model=models(root)["models"].get(provider)
    preflight=privacy.check(root,provider,prompt)
    if not model or not preflight["passed"]:
        return {"status":"blocked-security","provider":provider,
                "reason":"Missing model configuration or privacy preflight refused transmission",
                "preflight":preflight}
    body=payload(provider,model,prompt)
    raw=json.dumps(body,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()
    return {"status":"preview","provider":provider,"model":model,"sha256":hashlib.sha256(raw).hexdigest(),
            "bytes":len(raw),"preflight":preflight}


def parse(provider,obj):
    pieces=[]
    if provider=="claude":
        if obj.get("stop_reason") not in ("end_turn","stop_sequence") or not isinstance(obj.get("content"),list):
            raise ValueError("Incomplete or unexpected response")
        for item in obj["content"]:
            if not isinstance(item,dict) or item.get("type")!="text" or not isinstance(item.get("text"),str):
                raise ValueError("Non-text response refused")
            pieces.append(item["text"])
    else:
        if obj.get("status")!="completed" or not isinstance(obj.get("output"),list):
            raise ValueError("Incomplete or unexpected response")
        for item in obj["output"]:
            if not isinstance(item,dict):
                raise ValueError("Invalid response item")
            if item.get("type")=="reasoning":
                continue
            if (item.get("type")!="message" or item.get("role")!="assistant" or
                    not isinstance(item.get("content"),list)):
                raise ValueError("Non-text response refused")
            for part in item["content"]:
                if not isinstance(part,dict) or part.get("type")!="output_text" or not isinstance(part.get("text"),str):
                    raise ValueError("Non-text response refused")
                pieces.append(part["text"])
    text="\n".join(pieces)
    if not text.strip():
        raise ValueError("No textual output")
    usage=obj.get("usage")
    keys=("input_tokens","output_tokens","cache_creation_input_tokens","cache_read_input_tokens")
    return text[:24000],{k:v for k,v in usage.items() if k in keys and type(v) is int and v>=0} if isinstance(usage,dict) else {}


def invoke(root,provider,prompt,timeout=120,expected=None):
    preview=prepare(root,provider,prompt)
    if preview["status"]!="preview" or (expected is not None and preview["sha256"]!=expected):
        privacy_audit.record(root,"api",provider,"blocked")
        return preview if preview["status"]!="preview" else {
            "status":"blocked-security","reason":"Request differs from approved preview","provider":provider}
    # Use the model bound to this preview, never reread a potentially changed one.
    body=payload(provider,preview["model"],prompt)
    key=os.environ.get(KEY_ENV[provider])
    if not key:
        privacy_audit.record(root,"api",provider,"blocked")
        return {"status":"missing-auth","provider":provider}
    # If audit is unavailable, the request must not be sent.
    privacy_audit.record(root,"api",provider,"authorized")
    try:
        result=privacy_network.send(root,provider,body,key,timeout=min(120,max(10,timeout)))
        if result["status"]!="ok":
            out={**result,"provider":provider}
        else:
            try:
                text,usage=parse(provider,result["data"])
                out={"status":"ok","provider":provider,"report":text,"usage":usage}
            except (ValueError,TypeError):
                out={"status":"invalid-response","provider":provider}
    except (ValueError,OSError):
        out={"status":"transport-failed","provider":provider}
    try:
        privacy_audit.record(root,"api",provider,"completed" if out["status"]=="ok" else "failed")
    except (ValueError,OSError):
        return {"status":"audit-incomplete","provider":provider,
                "note":"Request may have been transmitted; audit completion could not be recorded."}
    return out

def file_request(root,name,provider,expected=None):
    if not privacy.allowed_path(name):
        return {"status":"blocked-security","reason":"Protected path","provider":provider}
    prompt=privacy.read_regular(root,name,MAX_PROMPT).decode("utf-8")
    if expected is None:
        return prepare(root,provider,prompt)
    return invoke(root,provider,prompt,expected=expected)
