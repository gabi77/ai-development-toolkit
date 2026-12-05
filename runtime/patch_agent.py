"""Generate a candidate unified patch from a reviewed brief. Never applies it."""
import hashlib
from common import safe, atomic
from automation import prepare
from providers import invoke

def propose(root,source,provider,execute=False,expected=None):
    brief,sha=prepare(root,source)
    if not execute:
        return {"status":"preview","sha256":sha,"provider":provider,"source":source}
    if expected!=sha: raise ValueError("Confirm reviewed brief SHA-256")
    result=invoke(root,provider,"Produce only a unified Git diff suitable for git apply --index, based solely on the following reviewed brief. No shell commands, no tools, no secrets. If insufficient context, respond NEEDS_CONTEXT. No claims of testing.\n"+brief,label="patch-proposal")
    if result["status"]!="ok": return result
    text=result["report"].strip()
    fence=chr(96)*3
    if text.startswith(fence):
        lines=text.splitlines()
        if len(lines)>2 and lines[-1]==fence: text="\n".join(lines[1:-1])
    if not text.startswith("diff --git "):
        return {"status":"needs-review","report":text}
    data=text+"\n"
    if len(data.encode())>24000: raise ValueError("Candidate too large")
    path=".ai-toolkit/state/candidate-"+hashlib.sha256(data.encode()).hexdigest()[:16]+".patch"
    atomic(safe(root,path),data)
    return {"status":"candidate","path":path,"sha256":hashlib.sha256(data.encode()).hexdigest(),"note":"Review all lines before workspace-patch"}
