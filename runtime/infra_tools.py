"""Local read-only infrastructure checks; no deploy/init/build/apply."""
import shutil
import subprocess
from common import safe,tracked

CHECKS=("hadolint","compose-config","terraform-fmt","terraform-validate")
COMPOSE=("compose.yml","compose.yaml","docker-compose.yml","docker-compose.yaml")

def command(root,name):
    if name=="hadolint":
        tool=shutil.which("hadolint")
        path=safe(root,"Dockerfile")
        return [tool,str(path)] if tool and path.is_file() else None
    if name=="compose-config":
        tool=shutil.which("docker")
        path=next((safe(root,p) for p in COMPOSE if safe(root,p).is_file()),None)
        return [tool,"compose","-f",str(path),"config","--quiet"] if tool and path else None
    tool=shutil.which("terraform")
    if not tool or not any(p.is_file() and not p.is_symlink() for p in root.glob("*.tf")): return None
    return [tool,"fmt","-check","-recursive"] if name=="terraform-fmt" else [tool,"validate","-no-color"]

def inventory(root,limit=1500):
    paths=[p for p in tracked(root) if not any(x in p.split("/") for x in (".terraform",".ai-toolkit","vendor","node_modules")) and (p.endswith(".tf") or p.rsplit("/",1)[-1] in ("Dockerfile",*COMPOSE))]
    return {"total":len(paths),"files":paths[:limit],"truncated":len(paths)>limit,"method":"tracked infrastructure files; no state or variables read"}
