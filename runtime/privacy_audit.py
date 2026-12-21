"""Bounded local metadata-only audit with serialized updates; never store payloads."""
from collections import Counter
from datetime import datetime,timezone
import json
import os
import re
import stat

from common import safe,save
import privacy

PATH=".ai-toolkit/state/privacy-audit.json"
LOCK=".ai-toolkit/state/privacy-audit.lock"
ACTIONS=("api","sandbox","local")
PROVIDERS=("claude","codex","local","none")
STATES=("authorized","blocked","completed","failed")
CLASSES=(*privacy.CLASSIFICATIONS,"unclassified","invalid")
MAX_EVENTS=500
LIMIT=128*1024


def read(root):
    try:
        raw=privacy.read_regular(root,PATH,LIMIT)
    except FileNotFoundError:
        return []
    obj=json.loads(raw,object_pairs_hook=privacy.unique_object)
    if not isinstance(obj,list) or len(obj)>MAX_EVENTS:
        raise ValueError("Invalid security audit")
    for row in obj:
        if (not isinstance(row,dict) or set(row)!={"at","action","provider","state","classification"} or
                row["action"] not in ACTIONS or row["provider"] not in PROVIDERS or
                row["state"] not in STATES or row["classification"] not in CLASSES or
                not isinstance(row["at"],str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00",row["at"])):
            raise ValueError("Invalid security audit")
    return obj


def record(root,action,provider,state):
    if action not in ACTIONS or provider not in PROVIDERS or state not in STATES:
        raise ValueError("Unknown security audit metadata")
    # POSIX-only security boundary. Do not silently drop pre-execution events.
    import fcntl
    lock=safe(root,LOCK)
    lock.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
    try:
        info=os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_nlink!=1 or info.st_mode&0o077:
            raise ValueError("Unsafe security audit lock")
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        rows=read(root)
        rows.append({"at":datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     "action":action,"provider":provider,"state":state,
                     "classification":privacy.policy(root)["classification"]})
        save(root,PATH,rows[-MAX_EVENTS:])
    finally:
        os.close(fd)


def summary(root):
    rows=read(root)
    return {"events":len(rows),"max_events":MAX_EVENTS,"counts":dict(Counter(r["state"] for r in rows)),
            "recent":rows[-20:],"note":"Local metadata only; not tamper-proof or a complete system activity log."}
