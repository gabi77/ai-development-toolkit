"""Durable, explicit stage transitions. No automatic application edits."""
from datetime import datetime, timezone
from common import load, save

PATH = ".ai-toolkit/state/workflow.json"
STAGES = ("discovery","planning","architecture","implementation","tests","review","documentation","approval")
ROLES = ("architect","planner","architect","implementer","test-engineer","reviewer","documentation-engineer","human")

def status(root):
    return load(root,PATH,{"status":"not-started"})

def start(root, task):
    old = status(root)
    if old.get("status") == "active":
        raise ValueError("An active workflow already exists")
    if not task.strip() or len(task)>8000:
        raise ValueError("Task must contain 1–8000 characters")
    state={"status":"active","task":task,"stage":0,"history":[]}
    save(root,PATH,state)
    return describe(state)

def describe(state):
    if state.get("status")!="active":
        return state
    i=state["stage"]
    return {**state,"current":STAGES[i],"agent":ROLES[i],"next_action":"Use assigned agent; inspect evidence and explicitly advance."}

def advance(root, stage, evidence, approved=False):
    state=status(root)
    if state.get("status")!="active" or STAGES[state["stage"]]!=stage:
        raise ValueError("Stage mismatch; inspect workflow status")
    if not evidence.strip() or len(evidence)>8000:
        raise ValueError("Provide concise actual evidence")
    if stage in ("architecture","approval") and not approved:
        raise ValueError("Explicit --approve required at this gate")
    state["history"].append({"stage":stage,"evidence":evidence,"at":datetime.now(timezone.utc).isoformat(),"approved":approved})
    state["stage"]+=1
    if state["stage"]==len(STAGES):
        state["status"]="complete"
    save(root,PATH,state)
    return describe(state)
