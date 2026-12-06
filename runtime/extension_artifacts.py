"""Read-only local bridges for authorized Understand Anything and DTCG artifacts."""
import hashlib
import json
import re
import stat
from collections import Counter, defaultdict
from pathlib import Path
from common import safe,save,load

MAX_BYTES=16*1024*1024
MAX_NODES=20000
MAX_EDGES=100000
MAX_TOKENS=20000
MAX_DEPTH=32
STATE=".ai-toolkit/state/extension-artifacts.json"
KINDS=("graph","design-tokens")

def unique_pairs(items):
    result={}
    for key,value in items:
        if key in result:raise ValueError("Duplicate JSON key")
        result[key]=value
    return result

def reject_constant(_):
    raise ValueError("Non-finite JSON value")

def read(root,relative):
    if not relative or Path(relative).suffix.lower()!=".json":
        raise ValueError("A local JSON file is required")
    path=safe(root,relative)
    if not path.is_file() or not stat.S_ISREG(path.stat().st_mode) or path.stat().st_size>MAX_BYTES:
        raise ValueError("Missing or oversized local artifact")
    with path.open("rb") as stream: raw=stream.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("Artifact exceeds size limit")
    try:
        data=json.loads(raw,object_pairs_hook=unique_pairs,parse_constant=reject_constant)
    except (RecursionError,UnicodeError) as exc:raise ValueError("Invalid or too deeply nested JSON") from exc
    if not isinstance(data,dict):raise ValueError("Expected a JSON object")
    return data,hashlib.sha256(raw).hexdigest()

def string(value,maxlen=512):
    return isinstance(value,str) and 0<len(value)<=maxlen and all(ord(c)>=32 and ord(c)!=127 for c in value)

def graph(data):
    nodes,edges=data.get("nodes"),data.get("edges")
    if not isinstance(nodes,list) or not isinstance(edges,list) or not nodes or len(nodes)>MAX_NODES or len(edges)>MAX_EDGES:
        raise ValueError("Unsupported or oversized graph; expected nodes and edges arrays")
    index={}
    for row in nodes:
        if not isinstance(row,dict) or not string(row.get("id")):raise ValueError("Invalid graph node")
        id_=row["id"]
        if id_ in index:raise ValueError("Duplicate node identifier")
        name=row.get("name",id_)
        kind=row.get("type","unknown")
        if not string(name) or not string(kind,80):raise ValueError("Invalid node label")
        index[id_]={"id":id_,"name":name,"type":kind}
    links=[]
    for row in edges:
        if not isinstance(row,dict):raise ValueError("Invalid graph edge")
        source,target=row.get("source"),row.get("target")
        if not string(source) or not string(target) or source not in index or target not in index:
            raise ValueError("Graph edge references an unknown node")
        kind=row.get("type","unknown")
        if not string(kind,80):raise ValueError("Invalid edge type")
        links.append((source,target,kind))
    return index,links

def graph_summary(data):
    nodes,edges=graph(data)
    # Do not expose arbitrary node identifiers, names, descriptions or code in a saved summary.
    return {"nodes":len(nodes),"edges":len(edges),"node_types":safe_counts(n["type"] for n in nodes.values()),
            "edge_types":safe_counts(e[2] for e in edges)}

def safe_counts(values):
    return dict(Counter(v if isinstance(v,str) and re.fullmatch(r"[A-Za-z0-9_-]{1,60}",v) else "other" for v in values))

def token_map(data):
    tokens={}
    def walk(group,path=(),inherited=None,depth=0):
        if depth>MAX_DEPTH:raise ValueError("Token hierarchy too deep")
        if not isinstance(group,dict):raise ValueError("Invalid DTCG group")
        kind=group.get("$type",inherited)
        if kind is not None and not string(kind,80):raise ValueError("Invalid DTCG type")
        if "$value" in group:
            if not path or len(tokens)>=MAX_TOKENS:raise ValueError("Invalid or oversized token collection")
            try:
                raw=json.dumps({"type":kind,"value":group["$value"]},sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode()
            except (RecursionError,ValueError) as exc:raise ValueError("Invalid token value") from exc
            tokens[path]={"type":kind or "unspecified","hash":hashlib.sha256(raw).hexdigest()}
            return
        for key,value in group.items():
            if key.startswith("$"):continue
            if not string(key,128):raise ValueError("Invalid token name")
            walk(value,path+(key,),kind,depth+1)
    walk(data)
    if not tokens:raise ValueError("No DTCG $value tokens found; legacy flat files are unsupported")
    return tokens

def token_summary(data):
    values=token_map(data)
    return {"tokens":len(values),"types":safe_counts(v["type"] for v in values.values()),
            "note":"Token inventory only; not a DTCG conformance or accessibility audit."}

def import_artifact(root,kind,relative,apply=False):
    if kind not in KINDS:raise ValueError("Unknown artifact kind")
    data,digest=read(root,relative)
    summary=graph_summary(data) if kind=="graph" else token_summary(data)
    record={"kind":kind,"path":Path(relative).as_posix(),"sha256":digest,"summary":summary,
            "source_verified":False,"note":"Imported local evidence, not proof of upstream execution or correctness."}
    if apply:
        records=load(root,STATE,{})
        if not isinstance(records,dict):raise ValueError("Invalid artifact state")
        records[kind]=record
        save(root,STATE,records)
    return {"applied":apply,**record}

def status(root):
    records=load(root,STATE,{})
    if not isinstance(records,dict):raise ValueError("Invalid artifact state")
    result={}
    for kind in KINDS:
        record=records.get(kind)
        if not isinstance(record,dict):
            result[kind]={"status":"not-imported"}
            continue
        try:
            if record.get("kind")!=kind:raise ValueError("Invalid artifact kind")
            data,digest=read(root,record["path"])
            if digest!=record.get("sha256"):
                result[kind]={"status":"stale","source_verified":False}
            else:
                summary=graph_summary(data) if kind=="graph" else token_summary(data)
                result[kind]={"status":"current","sha256":digest,"summary":summary,"source_verified":False}
        except (KeyError,ValueError,OSError,TypeError):
            result[kind]={"status":"unavailable-or-invalid","source_verified":False}
    return result

def architecture_query(root,query,limit=20):
    if not string(query,200) or not query.strip():raise ValueError("A bounded search query is required")
    limit=min(max(limit,1),50)
    records=load(root,STATE,{})
    record=records.get("graph") if isinstance(records,dict) else None
    if not isinstance(record,dict):raise ValueError("Import a graph first")
    data,digest=read(root,record["path"])
    if digest!=record.get("sha256"):raise ValueError("Graph changed; re-import before querying")
    nodes,edges=graph(data)
    matches=[n for n in nodes.values() if query.casefold() in (n["id"]+" "+n["name"]).casefold()]
    selected=matches[:limit]
    ids={n["id"] for n in selected}
    connected=[{"source":s,"target":t,"type":k} for s,t,k in edges if s in ids or t in ids]
    return {"matches":selected,"total_matches":len(matches),"connections":connected[:100],
            "connections_truncated":len(connected)>100,"sha256":digest,
            "note":"Untrusted graph labels only; verify against actual code. No provider calls."}

def design_diff(root,baseline,candidate):
    a,ha=read(root,baseline);b,hb=read(root,candidate)
    x,y=token_map(a),token_map(b)
    common=x.keys()&y.keys()
    return {"baseline_sha256":ha,"candidate_sha256":hb,"baseline_tokens":len(x),"candidate_tokens":len(y),
            "added":len(y.keys()-x.keys()),"removed":len(x.keys()-y.keys()),
            "changed":sum(x[k]!=y[k] for k in common),"unchanged":sum(x[k]==y[k] for k in common),
            "note":"Compares explicit token type/value hashes; aliases are not resolved and no visual or accessibility claim is made."}
