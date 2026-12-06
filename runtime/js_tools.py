"""Local JavaScript checks. No package installation or npm lifecycle execution."""
import shutil
import subprocess
from pathlib import Path
from common import safe,tracked

CHECKS=("node-syntax","eslint","prettier","tsc","vitest","jest","npm-audit")
TOOLS={"eslint":["."],"prettier":["--check","."],"tsc":["--noEmit"],"vitest":["run"],"jest":["--runInBand"]}
EXTENSIONS={".js",".mjs",".cjs",".jsx",".ts",".tsx",".mts",".cts",".vue"}
EXCLUDED={"node_modules","vendor",".ai-toolkit","dist","build",".next",".venv"}

def paths(root,extensions=EXTENSIONS):
    return [p for p in tracked(root) if Path(p).suffix.lower() in extensions and not EXCLUDED.intersection(Path(p).parts)]

def command(root,name,network=False):
    if name=="node-syntax":
        node=shutil.which("node")
        return [node,"--check","<tracked JS files>"] if node else None
    if name=="npm-audit":
        if not network: raise ValueError("npm-audit requires --allow-network")
        npm=shutil.which("npm")
        return [npm,"audit","--json","--ignore-scripts"] if npm else None
    base=safe(root,"node_modules")
    tool=base/".bin"/name
    if not tool.is_file() or not tool.resolve().is_relative_to(base.resolve()): return None
    return [str(tool),*TOOLS[name]]

def syntax(root,limit=1000):
    files=paths(root,{".js",".mjs",".cjs"})
    node=shutil.which("node")
    result={"total":len(files),"checked":0,"failed":[],"skipped":[],"truncated":len(files)>limit,"available":bool(node)}
    if not node: return result
    for name in files[:limit]:
        try:
            path=safe(root,name)
            if not path.is_file() or path.stat().st_size>512*1024: result["skipped"].append(name);continue
            p=subprocess.run([node,"--check",str(path)],cwd=root,capture_output=True,timeout=10)
            result["checked"]+=1
            if p.returncode: result["failed"].append({"path":name,"exit":p.returncode})
        except (OSError,ValueError,subprocess.TimeoutExpired): result["skipped"].append(name)
    return result

def inventory(root,limit=1500):
    files=paths(root)
    return {"total":len(files),"files":files[:limit],"truncated":len(files)>limit,"method":"tracked source file inventory; not an AST"}
