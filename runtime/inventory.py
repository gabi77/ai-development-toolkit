"""Bounded source inventory; no execution of application code."""
import json
import python_tools
import js_tools
import infra_tools
import re
from collections import Counter
from common import safe, tracked, emit

SKIP = ("vendor/","node_modules/","var/","generated/","pub/media/","storage/","memory/",".ai-toolkit/")

def map_project(root, max_files=1500):
    max_files=min(max(max_files,1),5000)
    composer=safe(root,"composer.json")
    data=json.loads(composer.read_text()) if composer.is_file() else {}
    packages=data.get("require",{})
    candidates=[p for p in tracked(root) if p.endswith(".php") and not p.startswith(SKIP)]
    rows=[]
    skipped=0
    for name in candidates[:max_files]:
        try:
            path=safe(root,name)
            if not path.is_file() or path.stat().st_size>512*1024:
                skipped+=1
                continue
            text=path.read_text(encoding="utf-8",errors="replace")
        except (ValueError,OSError):
            skipped+=1
            continue
        ns=re.search(r"(?m)^\s*namespace\s+([\\\w]+)\s*[;{]",text)
        classes=re.findall(r"(?m)^\s*(?:(?:abstract|final|readonly)\s+)*(?:class|interface|trait|enum)\s+(\w+)",text)
        imports=re.findall(r"(?m)^\s*use\s+([\\\w]+)(?:\s+as\s+\w+)?\s*;",text)
        rows.append({"path":name,"namespace":ns.group(1) if ns else "","types":classes,"imports":imports[:100]})
    result={"php_constraint":packages.get("php"),"dependencies":packages,"autoload":data.get("autoload",{}),"tracked_php":len(candidates),"scanned":len(rows),"skipped":skipped,"truncated":len(candidates)>max_files,"method":"heuristic regex; not an AST or complete dependency graph","namespaces":dict(Counter(r["namespace"] for r in rows)),"files":rows}
    result["python"]=python_tools.scan(root,max_files)
    result["javascript"]=js_tools.inventory(root,max_files)
    result["infrastructure"]=infra_tools.inventory(root,max_files)
    return result
