"""Git worktree change lifecycle. No merge, push or force deletion."""
import hashlib
import re
import subprocess
from pathlib import Path
from common import git, safe, load, save

PREFIX=".ai-toolkit/state/workspaces/"
MAX_PATCH=120000

def ident(name):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,47}",name):
        raise ValueError("Invalid workspace name")
    return name

def state_path(name): return PREFIX+ident(name)+".json"
def tree_path(root,name): return safe(root,PREFIX+ident(name)+"/tree")

def state(root,name):
    data=load(root,state_path(name),None)
    if not data: raise ValueError("Unknown workspace")
    return data

def command(root,*args):
    return git(root,"-c","core.hooksPath=/dev/null",*args)

def clean(tree):
    return not command(tree,"status","--porcelain=v1","--untracked-files=all").strip()

def checked_tree(root,name):
    data=state(root,name)
    tree=tree_path(root,name)
    if not tree.is_dir(): raise ValueError("Workspace missing")
    if Path(command(tree,"rev-parse","--show-toplevel").decode().strip()).resolve()!=tree.resolve():
        raise ValueError("Workspace is not its own Git root")
    if command(tree,"symbolic-ref","--short","HEAD").decode().strip()!=data["branch"]:
        raise ValueError("Workspace branch changed")
    return data,tree

def create(root,name,base="HEAD",apply=False):
    name=ident(name)
    if Path(command(root,"rev-parse","--show-toplevel").decode().strip()).resolve()!=root.resolve():
        raise ValueError("Run from project Git root")
    sha=command(root,"rev-parse","--verify","--end-of-options",base+"^{commit}").decode().strip()
    path=tree_path(root,name)
    if path.exists() or safe(root,state_path(name)).exists(): raise ValueError("Workspace exists")
    branch="ai-toolkit/"+name
    data={"name":name,"branch":branch,"base":sha,"status":"preview","path":str(path)}
    if apply:
        path.parent.mkdir(parents=True,exist_ok=True)
        command(root,"worktree","add","-b",branch,str(path),sha)
        data["status"]="created"
        save(root,state_path(name),data)
    return data

def patch_bytes(root,source):
    p=safe(root,source)
    if not p.is_file() or p.stat().st_size>MAX_PATCH: raise ValueError("Missing or oversized patch (120 KB)")
    raw=p.read_bytes()
    if not raw or len(raw)>MAX_PATCH or b"\0" in raw: raise ValueError("Invalid patch")
    return raw

def allowed_paths(tree,paths):
    if not paths or len(paths)>50: raise ValueError("Patch must affect 1–50 files")
    blocked=(".git",".env",".terraform","vendor","node_modules",".ai-toolkit",".github",".claude",".codex",".agents","hooks","agents","runtime","scripts","memory","integrations","standards","profiles","skills")
    for path in paths:
        parts=Path(path).parts
        if not parts or any(part.lower() in blocked or part.lower().startswith(".env.") for part in parts):
            raise ValueError("Protected path: "+path)
        if Path(path).name.lower() in ("agents.md","claude.md"):
            raise ValueError("Protected agent instructions: "+path)
        if Path(path).suffix.lower() not in (".php",".phtml",".twig",".md",".py",".js",".mjs",".cjs",".jsx",".ts",".tsx",".mts",".cts",".vue",".tf") and Path(path).name not in ("Dockerfile","compose.yml","compose.yaml","docker-compose.yml","docker-compose.yaml"):
            raise ValueError("Unsupported patch extension: "+path)
        if any(word in path.lower() for word in ("secret","credential","private_key","id_rsa","token","password")):
            raise ValueError("Potentially sensitive path: "+path)
        p=safe(tree,path)
        if p.exists() and not p.is_file(): raise ValueError("Not a regular file: "+path)

def patch_info(tree,raw):
    if b"GIT binary patch" in raw or b"Binary files " in raw or re.search(rb"(?m)^(?:new|old|deleted file|new file) mode (?:120000|160000)",raw):
        raise ValueError("Binary, symlink or submodule patch refused")
    if re.search(rb"(?m)^(?:rename|copy) (?:from|to) ",raw):
        raise ValueError("Renames and copies require manual review")
    args=["git","-C",str(tree),"-c","core.hooksPath=/dev/null","apply","--numstat","-z","-"]
    result=subprocess.run(args,input=raw,capture_output=True,check=True,timeout=30)
    paths=[]
    for row in result.stdout.split(b"\0"):
        if not row: continue
        fields=row.split(b"\t",2)
        if len(fields)!=3 or not fields[2] or fields[0]==b"-": raise ValueError("Unsupported patch")
        paths.append(fields[2].decode("utf-8"))
    allowed_paths(tree,paths)
    subprocess.run(["git","-C",str(tree),"apply","--check","--index","-"],input=raw,capture_output=True,check=True,timeout=30)
    return sorted(set(paths))

def apply_patch(root,name,source,apply=False,expected=None):
    data,tree=checked_tree(root,name)
    if data["status"]!="created" or not clean(tree): raise ValueError("A clean, newly created workspace is required")
    if command(tree,"rev-parse","HEAD").decode().strip()!=data["base"]: raise ValueError("Base moved")
    raw=patch_bytes(root,source)
    paths=patch_info(tree,raw)
    sha=hashlib.sha256(raw).hexdigest()
    result={"sha256":sha,"paths":paths,"status":"preview"}
    if apply:
        if sha!=expected: raise ValueError("Confirm reviewed patch SHA-256")
        subprocess.run(["git","-C",str(tree),"apply","--index","-"],input=raw,capture_output=True,check=True,timeout=30)
        data.update(status="applied",patch_sha=sha,paths=paths,index_tree=command(tree,"write-tree").decode().strip())
        save(root,state_path(name),data)
        result["status"]="applied"
    return result

def verify_snapshot(tree,data):
    if command(tree,"rev-parse","HEAD").decode().strip()!=data["base"]: raise ValueError("Base moved")
    if command(tree,"write-tree").decode().strip()!=data.get("index_tree"): raise ValueError("Staged changes differ from approved patch")
    if command(tree,"diff","--name-only","-z") or command(tree,"ls-files","--others","--exclude-standard","-z"):
        raise ValueError("Unstaged or untracked changes require manual review")

def gate(root,name,checks,execute=False,network=False,php_selection=None,scope="all",optional=()):
    import quality_runner
    data,tree=checked_tree(root,name)
    if data["status"] not in ("applied","validated","failed"): raise ValueError("Apply patch first")
    verify_snapshot(tree,data)
    result=quality_runner.run(tree,checks,execute,network,php_selection=php_selection,scope=scope,optional=optional)
    if execute:
        verify_snapshot(tree,data)
        data["quality"]=result
        data["status"]="validated" if result["passed"] else "failed"
        save(root,state_path(name),data)
    return result

def commit(root,name,message,approve=False):
    data,tree=checked_tree(root,name)
    if not approve or data["status"]!="validated" or not data.get("quality",{}).get("passed"):
        raise ValueError("Successful quality gate and explicit --approve required")
    if not message.strip() or len(message)>200: raise ValueError("Provide concise commit message")
    verify_snapshot(tree,data)
    command(tree,"-c","commit.gpgsign=false","commit","-m",message)
    data.update(status="committed",commit=command(tree,"rev-parse","HEAD").decode().strip())
    save(root,state_path(name),data)
    return data

def rollback(root,name,approve=False):
    data,tree=checked_tree(root,name)
    if not approve: return {"status":"preview","action":"reverse exact staged patch; retain workspace and branch"}
    if data["status"] not in ("applied","failed","validated"): raise ValueError("Only uncommitted toolkit patch can be rolled back")
    verify_snapshot(tree,data)
    command(tree,"restore","--source=HEAD","--staged","--worktree","--",*data["paths"])
    if not clean(tree): raise ValueError("Rollback left changes; inspect workspace")
    data={k:v for k,v in data.items() if k not in ("quality","patch_sha","paths","index_tree")}
    data["status"]="created"
    save(root,state_path(name),data)
    return data

def remove(root,name,approve=False):
    data,tree=checked_tree(root,name)
    if not clean(tree): raise ValueError("Dirty workspace; refuse removal")
    if approve:
        command(root,"worktree","remove",str(tree))
        data["status"]="removed"
        save(root,state_path(name),data)
    return {"status":"removed" if approve else "preview","branch_retained":data["branch"]}

def listing(root):
    folder=safe(root,PREFIX)
    return [load(root,PREFIX+p.name,{}) for p in sorted(folder.glob("*.json")) if not p.is_symlink()] if folder.is_dir() else []
