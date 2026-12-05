"""Import existing quality reports without executing project scripts."""
import json
import xml.etree.ElementTree as ET
from common import safe,load,save

PATH=".ai-toolkit/state/imported-quality.json"
MAX=8*1024*1024

def count(value):
    if type(value) is int and value>=0: return value
    if isinstance(value,str) and value.isdigit(): return int(value)
    raise ValueError("Invalid report count")

def parse(kind,raw):
    if kind=="phpunit":
        # No DTD or entity declarations; only bounded XML from trusted CI.
        if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper(): raise ValueError("DTD/entity declarations refused")
        root=ET.fromstring(raw)
        if root.tag not in ("testsuite","testsuites"): raise ValueError("Expected JUnit XML")
        # Count actual test cases, not nested duplicate suite totals.
        cases=list(root.iter("testcase"))
        return {"tests":len(cases),"failures":sum(c.find("failure") is not None for c in cases),"errors":sum(c.find("error") is not None for c in cases),"skipped":sum(c.find("skipped") is not None for c in cases),"status":"parsed" if cases else "empty"}
    data=json.loads(raw)
    if not isinstance(data,dict): raise ValueError("Expected JSON object")
    if kind=="phpstan":
        totals=data["totals"]
        return {"errors":count(totals["errors"]),"file_errors":count(totals["file_errors"]),"status":"parsed"}
    if kind=="composer":
        advisories=data["advisories"]
        abandoned=data.get("abandoned",{})
        if not isinstance(advisories,(dict,list)) or not isinstance(abandoned,(dict,list)):
            raise ValueError("Invalid Composer audit data")
        return {"advisories":sum(len(v) for v in advisories.values()) if isinstance(advisories,dict) else len(advisories),"abandoned_packages":len(abandoned),"status":"parsed"}
    raise ValueError("Unknown report kind")

def import_report(root,kind,source,apply=False):
    p=safe(root,source)
    if not p.is_file() or p.stat().st_size>MAX: raise ValueError("Report missing or exceeds 8 MiB")
    try:
        raw=p.read_bytes()
        if len(raw)>MAX: raise ValueError("Report exceeds 8 MiB")
        data=parse(kind,raw)
    except (ET.ParseError,KeyError,TypeError) as exc: raise ValueError("Invalid report schema") from exc
    from hashlib import sha256
    from datetime import datetime,timezone
    result={**data,"source":source,"sha256":sha256(raw).hexdigest(),"imported_at":datetime.now(timezone.utc).isoformat(),"verified_execution":False}
    if apply:
        records=load(root,PATH,{})
        records[kind]=result
        save(root,PATH,records)
    return result
