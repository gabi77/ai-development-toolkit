"""Lint the staged PHP snapshots without executing application code."""
import os
import ast
import subprocess
import sys
import tempfile
from pathlib import Path

def main():
    root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
    paths = subprocess.check_output(["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"], cwd=root).split(b"\0")
    for raw in paths:
        if not raw or not raw.endswith((b".php",b".py")):
            continue
        path = os.fsdecode(raw)
        blob = subprocess.check_output(["git", "show", ":" + path], cwd=root)
        if raw.endswith(b".py"):
            try:
                ast.parse(blob,filename=path)
            except (SyntaxError,ValueError,UnicodeError) as exc:
                print("Python syntax error:",path,getattr(exc,"lineno",None),file=sys.stderr)
                return 1
            continue
        with tempfile.TemporaryDirectory() as tmp:
            snapshot = Path(tmp) / "staged.php"
            snapshot.write_bytes(blob)
            print("Lint:", path, flush=True)
            result = subprocess.run(["php", "-l", str(snapshot)], cwd=root)
            if result.returncode:
                return result.returncode
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.SubprocessError) as exc:
        print("Validation unavailable:", exc, file=sys.stderr)
        sys.exit(2)
