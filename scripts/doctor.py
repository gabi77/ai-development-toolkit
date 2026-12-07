#!/usr/bin/env python3
"""Read-only diagnosis of a target installation."""
import argparse
from pathlib import Path
import shutil
from toolkit import manifest, detect, safe_path, digest, VERSION
import environments, php_runtime, skill_inventory, layout, config_security
import json

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    php_runtime.arguments(parser,probe=True)
    parser.add_argument("--config-audit",action="store_true",help="Include static local configuration audit")
    args = parser.parse_args()
    try:
        root = args.target.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("Target must be a directory")
        print("Toolkit available:", VERSION)
        print("Detected profiles:", ", ".join(detect(root)))
        for command in ("php", "composer", "python3", "node", "npm", "npx", "docker", "terraform", "hadolint", "claude", "codex"):
            print(command + ":", shutil.which(command) or "not found (optional depending on usage)")
        print("Version evidence:")
        backend=php_runtime.select(root,php_runtime.options(args),args.probe)
        evidence=environments.inspect(root,php_backend=backend)
        if backend["mode"]!="local" and "php" not in evidence["languages"]:
            evidence["languages"].update(environments.inspect(root,["php"],backend)["languages"])
        print(json.dumps(evidence,indent=2))
        if args.probe and backend["status"]!="ready":return 1
        data = manifest(root)
        if not data:
            print("No toolkit manifest")
            return 1
        print("Installed version:", data.get("version"))
        print("Installation selection:",json.dumps(layout.describe(root),ensure_ascii=True))
        problems = 0
        for name, expected in sorted(data["files"].items()):
            path = safe_path(root, name)
            if not path.is_file():
                print("MISSING", name)
                problems += 1
            elif digest(path.read_bytes()) != expected:
                print("LOCAL CHANGE", name)
                problems += 1
        print("Managed file differences:", problems)
        if "skills" in data:
            skills=skill_inventory.report(root)
            print("Skill inventory:",json.dumps(skills,ensure_ascii=True))
            problems+=len(skills["collisions"])
        if args.config_audit:
            audit=config_security.scan(root)
            print("Configuration audit:",json.dumps(audit,ensure_ascii=True))
            if not audit["gate_passed"]:problems+=1
        return int(bool(problems))
    except (OSError, ValueError, TypeError) as exc:
        print("ERROR:", exc)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
