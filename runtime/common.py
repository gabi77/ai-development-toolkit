"""Local runtime utilities; Python standard library only."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

def safe(root, rel):
    root = root.resolve()
    p = root
    relative = Path(rel)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Unsafe path")
    for part in relative.parts:
        p = p / part
        if p.is_symlink():
            raise ValueError(f"Symlink refused: {p}")
    if not p.resolve().is_relative_to(root):
        raise ValueError("Path outside project")
    return p

def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".ai-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def save(root, rel, data):
    atomic(safe(root, rel), json.dumps(data, ensure_ascii=False, indent=2) + "\n")

def load(root, rel, default):
    path = safe(root, rel)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default

def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.PIPE, timeout=30)

def tracked(root):
    return [os.fsdecode(p) for p in git(root, "ls-files", "-z").split(b"\0") if p]

def emit(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))
