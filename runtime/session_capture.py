"""Capture explicit summaries, never raw chat or tool transcripts."""
import hashlib
from datetime import datetime,timezone
from common import safe,load,save
from memory import append,NAMES
import layout

PATH=".ai-toolkit/state/session-candidates.json"

def submit(root, note, text):
    layout.require(root,"memory")
    if note not in NAMES or not text.strip() or len(text.encode())>4000:
        raise ValueError("Use a known note and a concise summary (1–4000 bytes)")
    # This is not a DLP guarantee. Keep raw transcripts and secrets out of summaries.
    key=hashlib.sha256((note+"\0"+text).encode()).hexdigest()
    rows=load(root,PATH,{})
    if key not in rows:
        rows[key]={"note":note,"text":text,"status":"pending","at":datetime.now(timezone.utc).isoformat()}
        save(root,PATH,rows)
    return {"id":key,"status":rows[key]["status"]}

def listing(root):
    return load(root,PATH,{})

def decide(root,key,approve):
    rows=listing(root)
    if key not in rows or rows[key]["status"]!="pending": raise ValueError("Unknown or resolved summary")
    row=rows[key]
    if approve:
        layout.require(root,"memory")
        marker=f"[session-summary:{key}]"
        path=layout.local(root,"memory/"+row["note"]+".md")
        if not path.is_file() or marker not in path.read_text(encoding="utf-8"):
            append(root,row["note"],marker+"\n"+row["text"])
    row["status"]="accepted" if approve else "rejected"
    row.pop("text",None)
    save(root,PATH,rows)
    return {"id":key,"status":row["status"]}
