#!/usr/bin/env python3
"""Test actual historical installers against the current updater in disposable projects."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def invoke(source,script,target,*args):
    p=subprocess.run([sys.executable,"-B",str(source/"scripts"/script),str(target),*args],
                     capture_output=True,text=True,timeout=120)
    if p.returncode:raise RuntimeError(script+" failed: "+p.stdout[-2000:]+p.stderr[-2000:])

def manifest(root):
    return json.loads((root/".ai-toolkit/manifest.json").read_text())

def verify(source,mode):
    version=(source/"VERSION").read_text().strip()
    with tempfile.TemporaryDirectory(prefix="toolkit-upgrade-") as tmp:
        target=Path(tmp).resolve()
        (target/"CLAUDE.md").write_text("# Project rules\n")
        (target/"AGENTS.md").write_text("# Project requirements\n")
        (target/"composer.json").write_text('{"require":{"php":">=8.4"}}')
        (target/"templates").mkdir()
        (target/"templates/application.php").write_bytes(b"<?php echo 1;\n")
        invoke(source,"install.py",target,"--layout",mode,"--engines","claude","--agents","reviewer","--skills","none","--components","memory","--apply")
        old=manifest(target)
        if old["version"]!=version or old["layout"]!=mode:raise RuntimeError("Historical install mismatch")
        note=target/(".ai-toolkit/memory/PROJECT.md" if mode=="central" else "memory/PROJECT.md")
        note.write_text("# User-owned note\n")
        state=target/".ai-toolkit/state/user-state.txt"
        state.write_bytes(b"state fixture")
        paths=[target/"CLAUDE.md",target/"AGENTS.md",target/"composer.json",target/"templates/application.php",note,state]
        snapshots={p:p.read_bytes() for p in paths}
        manifest_path=target/".ai-toolkit/manifest.json"
        before=manifest_path.read_bytes()
        invoke(ROOT,"update.py",target)
        if manifest_path.read_bytes()!=before or any(p.read_bytes()!=v for p,v in snapshots.items()):
            raise RuntimeError("Preview modified protected content")
        invoke(ROOT,"update.py",target,"--apply")
        updated=manifest(target)
        if updated["version"]!=(ROOT/"VERSION").read_text().strip():raise RuntimeError("Version not updated")
        for key in ("layout","engines","agents","skills","components"):
            if updated[key]!=old[key]:raise RuntimeError("Selection changed: "+key)
        if any(p.read_bytes()!=v for p,v in snapshots.items()):raise RuntimeError("Protected content changed")
        return {"source_version":version,"layout":mode,"target_version":updated["version"],"passed":True}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("sources",nargs="+",type=Path)
    args=p.parse_args(argv)
    print(json.dumps([verify(s.resolve(),mode) for s in args.sources for mode in ("central","legacy")],indent=2))
    return 0

if __name__=="__main__":
    sys.exit(main())
