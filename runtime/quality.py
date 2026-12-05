"""Read-only local syntax report for tracked PHP; no project scripts."""
import subprocess
import shutil
import tempfile
from pathlib import Path
from common import safe, tracked, save

def report(root, limit=100):
    paths=[p for p in tracked(root) if p.endswith(".php") and not p.startswith(("vendor/","generated/","var/","node_modules/","pub/media/"))]
    limit=min(max(limit,1),1000)
    binary=shutil.which("php")
    result={"check":"php -n -l","available":bool(binary),"total":len(paths),"checked":0,"failed":[],"skipped":[],"truncated":len(paths)>limit}
    if not binary:
        return result
    for name in paths[:limit]:
        try:
            p=safe(root,name)
            if not p.is_file() or p.stat().st_size>2*1024*1024:
                result["skipped"].append(name)
                continue
            with tempfile.TemporaryDirectory() as tmp:
                snapshot=Path(tmp)/"source.php"
                snapshot.write_bytes(p.read_bytes())
                proc=subprocess.run([binary,"-n","-l",str(snapshot)],cwd=tmp,capture_output=True,timeout=10)
            result["checked"]+=1
            if proc.returncode:
                result["failed"].append({"path":name,"exit":proc.returncode})
        except (OSError,ValueError,subprocess.TimeoutExpired):
            result["skipped"].append(name)
    return result
