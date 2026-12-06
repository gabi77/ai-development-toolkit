"""Python source parsing and optional installed-tool adapters."""
import ast
import importlib.metadata
import sys
from pathlib import Path
from common import safe,tracked

CHECKS=("python-syntax","pytest","ruff","ruff-format","mypy","bandit","pip-audit")
TOOLS={"pytest":("pytest",["-q"]),"ruff":("ruff",["check","."]),"ruff-format":("ruff",["format","--check","."]),"mypy":("mypy",["."]),"bandit":("bandit",["-r",".","-x",".venv,venv,.ai-toolkit,vendor,node_modules"]),"pip-audit":("pip_audit",[])}
EXCLUDED={".venv","venv","vendor","node_modules",".ai-toolkit","__pycache__"}
def candidates(root):
    return [p for p in tracked(root) if p.endswith(".py") and not EXCLUDED.intersection(Path(p).parts)]
def command(name,network=False):
    if name=="python-syntax": return [sys.executable,"<parse tracked Python via AST>"]
    if name=="pip-audit" and not network: raise ValueError("pip-audit requires --allow-network")
    module,args=TOOLS[name]
    try:
        importlib.metadata.version("pip-audit" if name=="pip-audit" else module)
    except importlib.metadata.PackageNotFoundError:
        return None
    return [sys.executable,"-m",module,*args]
def scan(root,limit=1000,feature_version=None):
    if feature_version and feature_version>sys.version_info[:2]:
        raise ValueError("Run the Python syntax check with the declared minimum interpreter or newer")
    paths=candidates(root)
    rows=[]; failed=[]; skipped=[]
    for name in paths[:limit]:
        try:
            path=safe(root,name)
            if not path.is_file() or path.stat().st_size>512*1024:
                skipped.append(name); continue
            source=path.read_bytes()
            tree=ast.parse(source,filename=name)
            if feature_version and feature_version!=sys.version_info[:2]:
                ast.parse(source,filename=name,feature_version=feature_version)
            imports=[]
            for n in ast.walk(tree):
                if isinstance(n,ast.Import): imports.extend(a.name for a in n.names)
                elif isinstance(n,ast.ImportFrom): imports.append("."*n.level+(n.module or ""))
            rows.append({"path":name,"types":[n.name for n in tree.body if isinstance(n,ast.ClassDef)],"functions":[n.name for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))],"imports":imports[:100]})
        except (SyntaxError,ValueError,UnicodeError) as exc: failed.append({"path":name,"line":getattr(exc,"lineno",None)})
        except OSError: skipped.append(name)
    return {"total":len(paths),"checked":len(rows)+len(failed),"files":rows,"failed":failed,"skipped":skipped,"truncated":len(paths)>limit,"method":"Python AST; optional best-effort grammar check, not runtime/API compatibility","grammar_target":".".join(map(str,feature_version)) if feature_version else None,"runtime":".".join(map(str,sys.version_info[:3]))}
