"""Local version evidence, without importing application modules or reading secrets."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path
from common import safe
import languages
import version_constraints as vc

FAMILIES=("php","python","node","typescript","terraform","docker")
CHECK_FAMILY={
    "lint":"php","phpunit":"php","phpstan":"php","php-cs-fixer":"php",
    "composer-audit":"php","composer-platform":"php",
    "python-syntax":"python","pytest":"python","ruff":"python","ruff-format":"python","mypy":"python","bandit":"python","pip-audit":"python",
    "node-syntax":"node","eslint":"node","prettier":"node","vitest":"node","jest":"node","npm-audit":"node","tsc":"typescript",
    "terraform-fmt":"terraform","terraform-validate":"terraform","hadolint":"docker","compose-config":"docker"}
SOURCES={
    "php":["https://www.php.net/supported-versions.php","https://www.php.net/manual/en/appendices.php","https://www.php-fig.org/psr/"],
    "python":["https://devguide.python.org/versions/","https://peps.python.org/pep-0008/","https://docs.astral.sh/ruff/configuration/"],
    "node":["https://nodejs.org/en/about/previous-releases"],
    "typescript":["https://www.typescriptlang.org/tsconfig/"],
    "terraform":["https://developer.hashicorp.com/terraform/language/expressions/version-constraints","https://developer.hashicorp.com/terraform/language/style"],
    "docker":["https://docs.docker.com/build/building/best-practices/"]}
FRAMEWORKS=tuple(dict.fromkeys([p for group in languages.PHP_FRAMEWORKS.values() for p in group]+list(languages.PHP_COMPONENTS)+list(languages.PHP_TOOLS.values())+["squizlabs/php_codesniffer","phpcompatibility/php-compatibility"]))
VERSION_VALUE=re.compile(r"[vV]?\d+(?:\.\d+){0,2}(?:[-+][A-Za-z0-9.-]+)?")
CONSTRAINT_VALUE=re.compile(r"[A-Za-z0-9 .,*<>=!~^|+-]{1,160}")

def clean(value,pattern=CONSTRAINT_VALUE):
    return value.strip() if isinstance(value,str) and pattern.fullmatch(value.strip()) else None

def read(root,name,limit=1024*1024):
    try:
        path=safe(root,name)
        if path.is_file() and path.stat().st_size<=limit:
            return path.read_text(encoding="utf-8")
    except (OSError,ValueError,UnicodeError):
        pass
    return None

def data(root,name,parser=json.loads,limit=1024*1024):
    raw=read(root,name,limit)
    if raw is None: return {},False
    try:
        obj=parser(raw)
        return (obj,True) if isinstance(obj,dict) else ({},False)
    except (ValueError,TypeError):
        return {},False

def mapping(value):
    return value if isinstance(value,dict) else {}

def probe(name):
    """Only fixed local version commands in an empty directory."""
    if name=="python":
        value=".".join(map(str,sys.version_info[:3]))
        return value if sys.version_info.releaselevel=="final" else value+"-"+sys.version_info.releaselevel+str(sys.version_info.serial)
    commands={"php":["php","-n","-r","echo PHP_VERSION;"],"node":["node","--version"],"terraform":["terraform","version","-json"],"docker":["docker","--version"]}
    if name not in commands: return None
    cmd=commands[name];binary=shutil.which(cmd[0])
    if not binary:return None
    try:
        with tempfile.TemporaryDirectory() as tmp:
            env=dict(os.environ);env["CHECKPOINT_DISABLE"]="1";env.pop("NODE_OPTIONS",None)
            p=subprocess.run([binary,*cmd[1:]],cwd=tmp,env=env,capture_output=True,text=True,timeout=5)
        if p.returncode or len(p.stdout)>16384:return None
        raw=p.stdout.strip()
        if name=="terraform": raw=mapping(json.loads(raw)).get("terraform_version","")
        if name=="docker":
            m=re.search(r"Docker version ([0-9]+\.[0-9]+\.[0-9]+)",raw)
            raw=m.group(1) if m else ""
        return clean(raw,VERSION_VALUE)
    except (OSError,ValueError,UnicodeError,subprocess.SubprocessError):
        return None

def pin(root,names):
    return {n:v for n in names if (v:=clean(read(root,n,4096),VERSION_VALUE))}

def row(name,actual,declared,pins,extra):
    clauses={k:v for k,v in declared.items() if v}
    evaluations={k:vc.evaluate(v,actual,name) for k,v in clauses.items()}
    minima=[vc.minimum(v,name) for v in clauses.values()]
    floor=max(minima,key=vc.version) if minima and all(minima) else None
    if floor and any(vc.evaluate(v,floor,name)!="matches" for v in clauses.values()): floor=None
    warnings=[]
    if not actual: warnings.append("Local runtime not observed.")
    if not clauses: warnings.append("No supported-version constraint declared.")
    if any(v=="unresolved" for v in evaluations.values()):warnings.append("Constraint unresolved; use the native package manager or review manually.")
    if any(v=="mismatch" for v in evaluations.values()):warnings.append("Observed runtime conflicts with a declared constraint.")
    for source,value in pins.items():
        a,b=vc.version(actual),vc.version(value)
        if a and b:
            precision=len(value.lstrip("v").split("."))
            if a[:precision]!=b[:precision]:warnings.append("Local runtime differs from "+source+".")
    if floor and actual and vc.version(actual) and vc.version(floor)[:2]!=vc.version(actual)[:2]:
        warnings.append("Local runtime is not the declared lower-bound minor version; test that version separately.")
    status="mismatch" if "mismatch" in evaluations.values() else "unresolved" if not actual or "unresolved" in evaluations.values() else "observed"
    return {"runtime":actual,"constraints":clauses,"constraint_results":evaluations,"minimum_candidate":floor,"pins":pins,"status":status,"warnings":warnings,"references":SOURCES[name],**extra}

def inspect(root,families=None,php_backend=None):
    """Evidence from root files. Production and inherited CI are not observed."""
    root=Path(root)
    if families is None:
        import quality_selection
        profiles=quality_selection.evidence(root)["profiles"]
        families=[]
        for p,n in (("php-core","php"),("python-core","python"),("javascript-core","node"),("typescript","typescript"),("terraform","terraform"),("docker","docker")):
            if p in profiles:families.append(n)
    out={}
    for name in dict.fromkeys(families):
        if name=="php":
            obj,_=data(root,"composer.json");lock,_=data(root,"composer.lock",limit=8*1024*1024)
            requires=mapping(obj.get("require"));config=mapping(obj.get("config"))
            versions={}
            for key in ("packages","packages-dev"):
                for entry in lock.get(key,[]) if isinstance(lock.get(key),list) else []:
                    entry=mapping(entry)
                    if entry.get("name") in FRAMEWORKS:
                        versions[entry["name"]]={"version":clean(entry.get("version"),VERSION_VALUE),"php":clean(mapping(entry.get("require")).get("php"))}
            platform=clean(mapping(config.get("platform")).get("php"),VERSION_VALUE)
            actual=probe(name) if php_backend is None or php_backend["mode"]=="local" else php_backend.get("version")
            out[name]=row(name,actual,{"composer.json require.php":clean(requires.get("php"))},pin(root,(".php-version",)),{"composer_platform":platform,"locked_packages":versions,"profile_context":languages.php_profile_context(root,obj,lock),"guidance":"Respect the declared minimum; read only applicable PHP/framework guidance and native tool configuration. Do not infer production from CLI."})
        elif name=="python":
            obj,_=data(root,"pyproject.toml",tomllib.loads)
            project=mapping(obj.get("project"));tool=mapping(obj.get("tool"));poetry=mapping(mapping(tool.get("poetry")).get("dependencies"))
            poetry_php=poetry.get("python")
            ruff=mapping(tool.get("ruff"));mypy=mapping(tool.get("mypy"))
            out[name]=row(name,probe(name),{"pyproject.toml requires-python":clean(project.get("requires-python")),"poetry python":clean(poetry_php)},pin(root,(".python-version",)),{"ruff_target":clean(ruff.get("target-version")),"mypy_python_version":clean(mypy.get("python_version"),VERSION_VALUE),"standards":["standards/python.md"],"guidance":"Use project Ruff/Mypy configuration; AST minimum check is best effort, not proof of API compatibility."})
        elif name in ("node","typescript"):
            obj,_=data(root,"package.json");deps={**mapping(obj.get("dependencies")),**mapping(obj.get("devDependencies"))}
            if name=="node":
                out[name]=row(name,probe(name),{"package.json engines.node":clean(mapping(obj.get("engines")).get("node"))},pin(root,(".nvmrc",".node-version")),{"declared_frameworks":{k:clean(deps[k]) for k in ("react","vue","next") if k in deps},"standards":["standards/javascript.md"],"guidance":"Preserve engine range, module system and configured ESLint/test tools; test on actual supported Node versions."})
            else:
                installed,_=data(root,"node_modules/typescript/package.json")
                cfg,parsed=data(root,"tsconfig.json")
                compiler=mapping(cfg.get("compilerOptions"))
                out[name]=row(name,clean(installed.get("version"),VERSION_VALUE),{"package.json typescript":clean(deps.get("typescript"))},{},{"tsconfig_parsed_as_json":parsed,"tsconfig_extends":bool(cfg.get("extends")),"target":clean(compiler.get("target")),"module":clean(compiler.get("module")),"standards":["standards/javascript.md"],"guidance":"Compiler version is not ECMAScript target. Use tsc with project tsconfig; JSONC and inherited config need native resolution."})
        elif name=="terraform":
            found={}
            for path in sorted(root.glob("*.tf"))[:100]:
                raw=read(root,path.name,256*1024)
                if raw:
                    # HCL is not parsed here. Treat matches as hints only, not evaluated constraints.
                    values=re.findall(r'(?m)^\s*required_version\s*=\s*"([^"\n]{1,160})"\s*(?:#.*)?$',raw)
                    if values:found[path.name]=[clean(v) for v in values if clean(v)]
            out[name]=row(name,probe(name),{},pin(root,(".terraform-version",)),{"required_version_hints":found,"standards":["standards/infrastructure.md"],"guidance":"Use native terraform validate on an initialized test directory; HCL hints are not a resolved constraint. No init, plan or apply."})
        elif name=="docker":
            raw=read(root,"Dockerfile",256*1024) or ""
            images=[]
            for value in re.findall(r"(?mi)^\s*FROM\s+(?:--platform=\S+\s+)?([^\s]+)",raw)[:20]:
                if re.fullmatch(r"[A-Za-z0-9._/:@-]{1,150}",value):images.append(value)
            out[name]=row(name,probe(name),{}, {},{"base_image_hints":images,"standards":["standards/infrastructure.md"],"guidance":"Image tags are declarations, not observed container runtime; no daemon, pull or build."})
    php=out.get("php")
    if php:
        php["standards"]=php["profile_context"]["standards"]
        php["locked_php_results"]={k:vc.evaluate(v["php"],php["runtime"],"php") for k,v in php["locked_packages"].items() if v.get("php")}
        if "mismatch" in php["locked_php_results"].values():php["warnings"].append("Selected locked package PHP requirements conflict with observed runtime; inspect the package-specific results and run Composer platform checks.")
        php["minimum_coverage_verified"]=False
        php["minimum_coverage_note"]="A newer runtime satisfying require.php is not evidence that the lower bound is tested; do not raise that bound without separate approval."
    if php and php_backend is not None:
        php["backend"]={k:v for k,v in php_backend.items() if k not in ("binary","id")}
        if php_backend["mode"]!="local":
            php["guidance"]="Selected container runtime; compare declared minimum separately. No production observation."
            if php_backend.get("status")!="ready":php["warnings"].append("Container PHP not observed; no fallback to host.")
    if php and php["composer_platform"] and php["runtime"] and vc.version(php["composer_platform"]) and vc.version(php["runtime"]) and vc.version(php["composer_platform"])!=vc.version(php["runtime"]):
        php["warnings"].append("Composer platform differs from the observed CLI; platform emulation is not the actual runtime.")
    return {"languages":out,"ci_hints":ci_hints(root),"scope":"local runtime and root declarations only; no production, CI, transitive solver or network verification","compatibility_verified":False}

def relevant(checks):
    families=[]
    for check in checks:
        family=CHECK_FAMILY.get(check)
        if family and family not in families:families.append(family)
        if family=="typescript" and "node" not in families:families.append("node")
    return families

def blockers(report,check):
    family=CHECK_FAMILY.get(check)
    names=[family,"node"] if family=="typescript" else [family]
    return [n for n in names if report["languages"].get(n,{}).get("status")=="mismatch"]

def python_floor(report):
    floor=report["languages"].get("python",{}).get("minimum_candidate")
    v=vc.version(floor)
    return v[:2] if v and v[0]==3 and v[1]>=4 else None

def ci_hints(root):
    """Literal setup fields only; not YAML evaluation or effective CI runtime."""
    names=["bitbucket-pipelines.yml",".gitlab-ci.yml","azure-pipelines.yml"]
    try:
        folder=safe(root,".github/workflows")
        if folder.is_dir():
            names.extend(p.relative_to(root).as_posix() for p in sorted(folder.iterdir())[:50] if p.suffix in (".yaml",".yml"))
    except (OSError,ValueError):
        pass
    out={}
    pattern=r'''(?m)^\s*(php-version|python-version|node-version|terraform_version|terraform-version)\s*:\s*["']?(v?\d+(?:\.\d+){0,2})["']?\s*(?:#.*)?$'''
    for name in names:
        raw=read(root,name,256*1024)
        if raw:
            matches=[{"field":k,"version":v} for k,v in re.findall(pattern,raw)[:30]]
            if matches:out[name]=matches
    return out

def compatibility(root,family,target=None):
    if family not in FAMILIES: raise ValueError("Unknown language")
    report=inspect(root,[family])
    evidence=report["languages"][family]
    if target is None:
        return report
    if not vc.version(target):raise ValueError("Target must be a numeric stable version (major.minor[.patch])")
    candidate=".".join(map(str,vc.version(target)))
    results={k:vc.evaluate(v,candidate,family) for k,v in evidence["constraints"].items()}
    # A PHP lock is informative, not a complete dependency resolution.
    locked={k:vc.evaluate(v["php"],candidate,"php") for k,v in evidence.get("locked_packages",{}).items() if v.get("php")}
    statuses=list(results.values())+list(locked.values())
    status="conflict" if "mismatch" in statuses else "unresolved" if not results or "unresolved" in statuses else "declared-constraints-match"
    report["candidate"]={"language":family,"version":candidate,"status":status,"constraint_results":results,"selected_locked_package_results":locked,"tested":False,"note":"A numeric target without a patch is evaluated at patch zero. This is not a dependency resolution, deployment or compatibility certification."}
    return report
