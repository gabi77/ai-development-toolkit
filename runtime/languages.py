"""Root metadata detection shared by installer and runtime. No project execution."""
import json
import tomllib
import re
from pathlib import Path

PROFILES=("php-core","symfony","magento","laravel","api-rest","aws","seo-geo","python-core","javascript-core","django","fastapi","flask","typescript","react","vue","nextjs","docker","terraform")
CORE={"symfony":"php-core","magento":"php-core","laravel":"php-core","django":"python-core","fastapi":"python-core","flask":"python-core","typescript":"javascript-core","react":"javascript-core","vue":"javascript-core","nextjs":"javascript-core"}
MAX_METADATA=1024*1024

def local(root,name):
    path=root/name
    if path.is_symlink() or not path.is_file(): return None
    if not path.resolve().is_relative_to(root.resolve()): raise ValueError(f"Metadata escapes project: {name}")
    return path

def metadata(root,name,parser):
    p=local(root,name)
    if p is None: return {}
    if p.stat().st_size>MAX_METADATA: raise ValueError(f"Metadata too large: {name}")
    data=parser(p.read_text(encoding="utf-8"))
    if not isinstance(data,dict): raise ValueError(f"Invalid metadata: {name}")
    return data

def expand(selected):
    result=[]
    for p in selected:
        if p not in PROFILES: raise ValueError("Unknown profile: "+p)
        core=CORE.get(p)
        if core and core not in result: result.append(core)
        if p not in result: result.append(p)
    return result or ["php-core"]

def detect(root):
    root=Path(root)
    found=[]
    if local(root,"composer.json"):
        data=metadata(root,"composer.json",json.loads)
        packages=set()
        for key in ("require","require-dev"):
            section=data.get(key,{})
            if not isinstance(section,dict): raise ValueError("Invalid composer.json: "+key)
            packages.update(section)
        found.append("php-core")
        if any(p.startswith("magento/") for p in packages): found.append("magento")
        if packages.intersection(("symfony/framework-bundle","symfony/symfony")): found.append("symfony")
        if "laravel/framework" in packages: found.append("laravel")
    if any(local(root,p) for p in ("pyproject.toml","requirements.txt","setup.py","setup.cfg","Pipfile")):
        found.append("python-core")
        data=metadata(root,"pyproject.toml",tomllib.loads)
        project=data.get("project",{})
        deps=list(project.get("dependencies",[]))
        for group in project.get("optional-dependencies",{}).values():
            deps.extend(group)
        deps.extend(data.get("tool",{}).get("poetry",{}).get("dependencies",{}))
        req=local(root,"requirements.txt")
        if req and req.stat().st_size<=MAX_METADATA: deps.extend(req.read_text(encoding="utf-8").splitlines())
        names={m.group(0).lower() for d in deps if isinstance(d,str) and (m:=re.match(r"[A-Za-z0-9_.-]+",d.strip()))}
        found.extend(p for p in ("django","fastapi","flask") if p in names)
    if any(local(root,p) for p in ("package.json","tsconfig.json")):
        found.append("javascript-core")
        data=metadata(root,"package.json",json.loads)
        deps=set()
        for key in ("dependencies","devDependencies","peerDependencies"):
            section=data.get(key,{})
            if not isinstance(section,dict): raise ValueError("Invalid package.json: "+key)
            deps.update(section)
        if "typescript" in deps or local(root,"tsconfig.json"): found.append("typescript")
        if "react" in deps: found.append("react")
        if "vue" in deps: found.append("vue")
        if "next" in deps: found.extend(["react","nextjs"])
    if any(local(root,p) for p in ("Dockerfile","compose.yml","compose.yaml","docker-compose.yml","docker-compose.yaml")):
        found.append("docker")
    if any(local(root,p.name) for p in root.glob("*.tf")):
        found.append("terraform")
    return expand(found)

def describe(root):
    return {"profiles":detect(root),"method":"root project metadata; no recursive monorepo discovery","fallback":"php-core for projects without recognized metadata"}
