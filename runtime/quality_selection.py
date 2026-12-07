"""Conservative quality selection from source paths and project configuration."""
import json
import tomllib
import subprocess
from pathlib import Path
from common import tracked
import languages

def evidence(root):
    root=Path(root)
    detected=languages.detect(root)
    try: paths=tracked(root)
    except (OSError,ValueError,subprocess.SubprocessError): paths=[]
    excluded={"vendor","node_modules",".ai-toolkit",".venv","venv",".terraform","generated","var","dist","build"}
    # One traversal, one Path per entry, no second list of filtered paths.
    exts=set()
    count=0
    for name in paths:
        path=Path(name)
        if excluded.intersection(path.parts):continue
        count+=1
        exts.add(path.suffix.lower())
    result=list(detected)
    for profile,extensions in (
        ("php-core",{".php",".phtml"}),
        ("python-core",{".py"}),
        ("javascript-core",{".js",".mjs",".cjs",".jsx",".ts",".tsx",".mts",".cts",".vue"}),
        ("typescript",{".ts",".tsx",".mts",".cts"}),
        ("terraform",{".tf"})):
        if exts.intersection(extensions) and profile not in result: result.append(profile)
    # The installer fallback is historical, not evidence of PHP.
    if detected==["php-core"] and not languages.local(root,"composer.json") and not exts.intersection({".php",".phtml"}) and len(result)>1:
        result.remove("php-core")
    return {"profiles":languages.expand(result),"extensions":sorted(exts),"tracked_files":count}

def recommend(root):
    ev=evidence(root);profiles=ev["profiles"];exts=set(ev["extensions"]);checks=[]
    def has(*names): return any(languages.local(root,n) for n in names)
    if "php-core" in profiles:
        checks.append("lint")
        composer=languages.metadata(root,"composer.json",json.loads)
        if has("composer.lock"): checks.append("composer-platform")
        deps=set(composer.get("require",{}))|set(composer.get("require-dev",{}))
        if "phpunit/phpunit" in deps or has("phpunit.xml","phpunit.xml.dist"): checks.append("phpunit")
        if "phpstan/phpstan" in deps or has("phpstan.neon","phpstan.neon.dist"): checks.append("phpstan")
        if "friendsofphp/php-cs-fixer" in deps or has(".php-cs-fixer.php",".php-cs-fixer.dist.php"): checks.append("php-cs-fixer")
    if "python-core" in profiles:
        checks.append("python-syntax")
        data=languages.metadata(root,"pyproject.toml",tomllib.loads)
        tool=data.get("tool",{})
        if "pytest" in tool or has("pytest.ini") or any(p in ev["profiles"] for p in ("django","fastapi","flask")) or (root/"tests").is_dir():
            checks.append("pytest")
        if "ruff" in tool or has("ruff.toml",".ruff.toml"): checks.extend(["ruff","ruff-format"])
        if "mypy" in tool or has("mypy.ini",".mypy.ini"): checks.append("mypy")
        if "bandit" in tool or has(".bandit"): checks.append("bandit")
    if "javascript-core" in profiles:
        data=languages.metadata(root,"package.json",json.loads)
        deps=set(data.get("dependencies",{}))|set(data.get("devDependencies",{}))
        if exts.intersection({".js",".mjs",".cjs"}): checks.append("node-syntax")
        if "typescript" in profiles: checks.append("tsc")
        if "eslint" in deps or has("eslint.config.js","eslint.config.mjs","eslint.config.cjs",".eslintrc.json"): checks.append("eslint")
        if "prettier" in deps or has(".prettierrc",".prettierrc.json","prettier.config.js"): checks.append("prettier")
        if "vitest" in deps: checks.append("vitest")
        if "jest" in deps: checks.append("jest")
        if not any(c in checks for c in ("node-syntax","tsc","eslint","prettier","vitest","jest")):
            # Missing JS evidence must not turn a mixed quality gate green.
            checks.append("node-syntax")
    if "docker" in profiles:
        if has("Dockerfile"): checks.append("hadolint")
        if has("compose.yml","compose.yaml","docker-compose.yml","docker-compose.yaml"): checks.append("compose-config")
    if "terraform" in profiles: checks.extend(["terraform-fmt","terraform-validate"])
    return {"profiles":profiles,"checks":list(dict.fromkeys(checks)),"note":"Auto selects conservative local checks from metadata and tracked source. Network audits never auto-selected. Missing selected tools fail by default; optional absence requires explicit selection. Review coverage before executing."}

def expand(root,checks):
    if "auto" not in checks: return list(dict.fromkeys(checks))
    return list(dict.fromkeys(recommend(root)["checks"]+[c for c in checks if c!="auto"]))
