"""Root metadata detection shared by installer and runtime. No project execution."""
import json
import tomllib
import re
import subprocess
from pathlib import Path

PROFILES=("php-core","symfony","magento","laravel","api-rest","aws","seo-geo","python-core","javascript-core","django","fastapi","flask","typescript","react","vue","nextjs","docker","terraform")
CORE={"symfony":"php-core","magento":"php-core","laravel":"php-core","django":"python-core","fastapi":"python-core","flask":"python-core","typescript":"javascript-core","react":"javascript-core","vue":"javascript-core","nextjs":"javascript-core"}
MAX_METADATA=1024*1024
PHP_FRAMEWORKS={
    "magento":("magento/product-community-edition","magento/product-enterprise-edition","magento/magento-cloud-metapackage","magento/magento2-base"),
    "symfony":("symfony/framework-bundle","symfony/symfony"),
    "laravel":("laravel/framework",),
}
PHP_COMPONENTS=("symfony/console","symfony/http-foundation","symfony/routing","symfony/dependency-injection",
                "symfony/validator","symfony/security-bundle","symfony/messenger","symfony/serializer",
                "doctrine/orm","doctrine/dbal","twig/twig","magento/framework","illuminate/database")
PHP_TOOLS={"phpunit":"phpunit/phpunit","phpstan":"phpstan/phpstan","php-cs-fixer":"friendsofphp/php-cs-fixer"}
PROFILE_STANDARDS={"php-core":"standards/php.md","symfony":"standards/symfony.md",
                   "magento":"standards/magento.md","laravel":"standards/laravel.md",
                   "python-core":"standards/python.md","javascript-core":"standards/javascript.md",
                   "docker":"standards/infrastructure.md","terraform":"standards/infrastructure.md"}

def php_packages(composer):
    """Only direct runtime requirements identify a supported full framework."""
    runtime=composer.get("require",{})
    development=composer.get("require-dev",{})
    if not isinstance(runtime,dict) or not isinstance(development,dict):
        raise ValueError("Invalid composer.json require or require-dev")
    return runtime,development

def php_framework_evidence(composer):
    runtime,development=php_packages(composer)
    frameworks={name:[p for p in packages if p in runtime] for name,packages in PHP_FRAMEWORKS.items()}
    return {name:packages for name,packages in frameworks.items() if packages}

def php_source_hint(root):
    # Bounded conventional entry-point hints, or tracked PHP sources; no code execution.
    for name in ("index.php","public/index.php","src/index.php","app/index.php","bin/console"):
        if name.endswith(".php") and local(root,name):
            return True
    for folder in (root,root/"src",root/"app",root/"public",root/"lib"):
        if folder.is_symlink() or not folder.is_dir():
            continue
        for i,path in enumerate(folder.iterdir()):
            if i>=256:break
            if path.suffix.lower() in (".php",".phtml") and not path.is_symlink() and path.is_file():
                return True
    try:
        from common import tracked
        excluded={"vendor","node_modules",".ai-toolkit","generated","var","dist","build"}
        return any(Path(p).suffix.lower() in (".php",".phtml") and
                   not excluded.intersection(Path(p).parts) for p in tracked(root))
    except (OSError,ValueError,subprocess.SubprocessError):
        return False

def standard_paths(profiles):
    return list(dict.fromkeys(["standards/common.md"]+[PROFILE_STANDARDS[p] for p in expand(profiles) if p in PROFILE_STANDARDS]))

def php_profile_context(root,composer=None,lock=None):
    """Metadata evidence, never a claim that packages or production are installed."""
    if composer is None:composer=metadata(root,"composer.json",json.loads)
    runtime,development=php_packages(composer)
    frameworks=php_framework_evidence(composer)
    lock=lock or {}
    wanted=set(runtime)|set(development)
    relevant={p for packages in PHP_FRAMEWORKS.values() for p in packages}|set(PHP_COMPONENTS)|set(PHP_TOOLS.values())
    def clean(value):
        return value if isinstance(value,str) and re.fullmatch(r"[A-Za-z0-9 .,*<>=!~^|+_-]{1,160}",value) else None
    locked={}
    for section in ("packages","packages-dev"):
        entries=lock.get(section,[])
        if not isinstance(entries,list):continue
        for item in entries:
            if not isinstance(item,dict) or not isinstance(item.get("name"),str) or item["name"] not in relevant:continue
            requires=item.get("require",{})
            locked[item["name"]]={"version":clean(item.get("version")),"php":clean(requires.get("php")) if isinstance(requires,dict) else None,"section":section}
    evidence={name:[{"package":p,"declared":clean(runtime[p]),"locked":locked.get(p)} for p in packages] for name,packages in frameworks.items()}
    return {"framework_status":"supported-framework-declared" if frameworks else "no-supported-framework-detected",
            "frameworks":evidence,"components":{p:{"declared":clean(runtime.get(p,development.get(p))),"locked":locked.get(p)} for p in PHP_COMPONENTS if p in wanted or p in locked},
            "development_framework_hints":[p for packages in PHP_FRAMEWORKS.values() for p in packages if p in development and p not in runtime],
            "standards":standard_paths(["php-core",*frameworks]),
            "note":"Direct production requirements select supported frameworks; isolated components or dev-only dependencies do not. Other frameworks and installed/production versions may be unknown."}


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
        found.append("php-core")
        found.extend(php_framework_evidence(data))
    elif local(root,".php-version") or php_source_hint(root):
        found.append("php-core")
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
    return {"profiles":detect(root),"method":"root project metadata and bounded PHP source hints; no recursive monorepo discovery","fallback":"php-core for projects without recognized metadata"}
