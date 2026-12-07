"""Opt-in PHP execution against a trusted existing local Docker container."""
import json
import os
import re
import shutil
import stat
import subprocess
import time
from pathlib import Path, PurePosixPath
from common import safe, tracked

MODES=("auto","local","docker","compose")
COMPOSE_FILES=("compose.yaml","compose.yml","docker-compose.yaml","docker-compose.yml")
PHP_CHECKS=("lint","phpunit","phpstan","php-cs-fixer","composer-audit","composer-platform")
SOCKET="/var/run/docker.sock"
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
CID=re.compile(r"[a-f0-9]{12,64}")
VERSION=re.compile(r"\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?")
WORKDIR=re.compile(r"/[A-Za-z0-9_. /-]{1,250}")

def arguments(parser,probe=False):
    parser.add_argument("--php-runtime",choices=MODES,default="auto")
    parser.add_argument("--php-container")
    parser.add_argument("--php-service")
    parser.add_argument("--php-workdir")
    parser.add_argument("--compose-file")
    parser.add_argument("--php-memory-limit",type=memory_limit,default="512M",help="PHPStan memory limit (e.g. 512M or 1G)")
    if probe:
        parser.add_argument("--probe",action="store_true",help="Explicitly query the selected existing local container")

def options(args):
    return {"mode":args.php_runtime,"container":args.php_container,"service":args.php_service,
            "workdir":args.php_workdir,"compose_file":args.compose_file,"memory":args.php_memory_limit}

def hints(root):
    return [name for name in COMPOSE_FILES if safe(root,name).is_file()]

def memory_limit(value):
    if not isinstance(value,str) or not re.fullmatch(r"[1-9][0-9]{0,4}[MG]",value):
        raise ValueError("PHP memory limit must be a positive M or G value")
    return value

def valid_workdir(workdir):
    return isinstance(workdir,str) and WORKDIR.fullmatch(workdir) and str(PurePosixPath(workdir))==workdir and ".." not in PurePosixPath(workdir).parts

def _result(root,mode,container=None,service=None,workdir=None,compose_file=None,memory="512M"):
    memory=memory_limit(memory)
    if mode not in MODES:raise ValueError("Unknown PHP runtime")
    choices=hints(root)
    if mode in ("auto","local"):
        if any(v is not None for v in (container,service,workdir,compose_file)):
            raise ValueError("Container options require --php-runtime docker or compose")
        local=shutil.which("php")
        return {"mode":"local","requested":mode,"status":"ready" if local else "unavailable",
                "binary":local,"memory":memory,"compose_files":choices,"docker_cli_available":bool(shutil.which("docker")),
                "note":"Auto uses host PHP only; select a trusted container explicitly when host PHP is absent."}
    if (mode=="docker" or workdir is not None) and not valid_workdir(workdir):
        raise ValueError("Supply a normalized absolute --php-workdir inside the container")
    if mode=="docker":
        if not container or not NAME.fullmatch(container) or service is not None or compose_file is not None:
            raise ValueError("Docker requires --php-container and --php-workdir only")
    else:
        if not service or not NAME.fullmatch(service) or container is not None:
            raise ValueError("Compose requires --php-service")
        if compose_file is None:
            if len(choices)!=1:raise ValueError("Select exactly one --compose-file")
            compose_file=choices[0]
        if not safe(root,compose_file).is_file() or Path(compose_file).suffix.lower() not in (".yaml",".yml"):
            raise ValueError("Compose file must be a local YAML file")
    return {"mode":mode,"requested":mode,"status":"probe-required","binary":shutil.which("docker"),
            "container":container,"service":service,"workdir":workdir,"compose_file":compose_file,"memory":memory,
            "compose_files":choices,"note":"Explicit local Linux Docker socket; only an existing running container; no automatic start or fallback."}

def docker_env():
    env=dict(os.environ)
    for k in ("DOCKER_HOST","DOCKER_CONTEXT","DOCKER_TLS_VERIFY","DOCKER_CERT_PATH","DOCKER_API_VERSION",
              "COMPOSE_FILE","COMPOSE_PROJECT_NAME","COMPOSE_ENV_FILES","COMPOSE_PROFILES"):
        env.pop(k,None)
    return env

def docker_prefix(runtime):
    return [runtime["binary"],"--host","unix://"+SOCKET]

def _call(root,cmd,timeout=10,input_data=None):
    return subprocess.run(cmd,cwd=root,env=docker_env(),input=input_data,capture_output=True,timeout=timeout,check=False)

def _output(root,cmd,timeout=10):
    p=_call(root,cmd,timeout)
    if p.returncode or len(p.stdout)>1024*1024:raise ValueError("Docker probe failed")
    return p.stdout.decode("utf-8").strip()

def _socket_available():
    try:return stat.S_ISSOCK(Path(SOCKET).stat().st_mode)
    except OSError:return False

def verify_mounts(root,workdir,mounts):
    if not isinstance(mounts,list):raise ValueError("Invalid container mounts")
    matching=[]
    destination=PurePosixPath(workdir)
    for mount in mounts:
        if not isinstance(mount,dict) or not isinstance(mount.get("Destination"),str):
            raise ValueError("Invalid mount metadata")
        target=PurePosixPath(mount["Destination"])
        if target==destination:
            matching.append(mount)
        elif destination in target.parents:
            # Allow a dependency volume only; nested source/config mounts could test a different project.
            if target!=destination/"vendor":raise ValueError("Nested mount shadows project sources or configuration")
    if len(matching)!=1 or matching[0].get("Type")!="bind" or not isinstance(matching[0].get("Source"),str):
        raise ValueError("Container workdir must be an exact project bind mount")
    if Path(matching[0]["Source"]).resolve()!=root.resolve():
        raise ValueError("Container bind mount points at a different project")

def command(runtime,args,stdin=False):
    return docker_prefix(runtime)+["container","exec"]+(["-i"] if stdin else [])+[
        "--workdir",runtime["workdir"],runtime["id"],*args]

def select(root,selection=None,execute=False):
    root=Path(root).resolve()
    result=_result(root,**(selection or {"mode":"auto"}))
    if result["mode"]=="local" or not execute:
        return result
    if not result["binary"] or not _socket_available():
        return {**result,"status":"unavailable","reason":"Local Docker CLI or system socket unavailable"}
    try:
        prefix=docker_prefix(result)
        if result["mode"]=="compose":
            ids=_output(root,prefix+["compose","--project-directory",str(root),"-f",str(safe(root,result["compose_file"])),
                                      "ps","--status","running","--quiet",result["service"]]).splitlines()
            if len(ids)!=1 or not CID.fullmatch(ids[0]):
                raise ValueError("Compose service must have exactly one running container")
            target=ids[0]
        else:
            target=result["container"]
        # Read only selected inspection fields, never container environment or credentials.
        raw=_output(root,prefix+["container","inspect","--format",
            '{{json .Id}} {{json .State.Running}} {{json .Mounts}}',target])
        decoder=json.JSONDecoder()
        cid,end=decoder.raw_decode(raw)
        raw=raw[end:].lstrip()
        running,end=decoder.raw_decode(raw)
        mounts=json.loads(raw[end:].lstrip())
        if not isinstance(cid,str) or not CID.fullmatch(cid) or running is not True:
            raise ValueError("Container is not running")
        if result["workdir"] is None:
            # Read the effective working directory of the selected running service.
            # Do not parse full Compose configuration or expose container environment.
            workdir=json.loads(_output(root,prefix+["container","inspect","--format","{{json .Config.WorkingDir}}",cid]))
            if not valid_workdir(workdir):raise ValueError("Container working directory missing or invalid; specify --php-workdir")
            result["workdir"]=workdir
        verify_mounts(root,result["workdir"],mounts)
        result["id"]=cid
        version=_output(root,command(result,["php","-n","-r","echo PHP_VERSION;"]))
        if not VERSION.fullmatch(version):raise ValueError("PHP runtime unavailable or invalid")
        return {**result,"status":"ready","version":version,"mount_verified":True}
    except (OSError,ValueError,TypeError,UnicodeError,subprocess.SubprocessError) as exc:
        # Keep raw daemon output out of saved reports.
        return {**result,"status":"unavailable","reason":str(exc) if isinstance(exc,ValueError) else "Container probe failed"}

def tool_command(runtime,name):
    if name=="lint":
        return command(runtime,["php","-n","-l"],True)
    if name=="composer-platform":
        return command(runtime,["composer","--no-plugins","--no-scripts","check-platform-reqs","--no-interaction"])
    if name=="composer-audit":
        return command(runtime,["composer","--no-plugins","--no-scripts","audit","--format=json","--no-interaction"])
    args=["php","vendor/bin/"+name]
    if name=="phpstan":args+=["analyse","--no-progress","--error-format=json","--memory-limit="+runtime.get("memory","512M")]
    if name=="php-cs-fixer":args+=["fix","--dry-run","--diff","--using-cache=no","--format=json"]
    return command(runtime,args)

def lint(root,runtime,timeout=180,limit=1000):
    paths=[p for p in tracked(root) if Path(p).suffix.lower() in (".php",".phtml") and
           not set(Path(p).parts).intersection({"vendor","generated","var","node_modules",".ai-toolkit"}) and not p.startswith("pub/media/")]
    result={"check":"container php -n -l (stdin snapshot)","available":True,"total":len(paths),
            "checked":0,"failed":[],"skipped":[],"truncated":len(paths)>limit}
    deadline=time.monotonic()+min(max(timeout,10),600)
    for name in paths[:limit]:
        try:
            remaining=deadline-time.monotonic()
            if remaining<=0:raise ValueError("Lint budget exhausted")
            path=safe(root,name)
            if not path.is_file() or path.stat().st_size>2*1024*1024:raise ValueError("Invalid source file")
            with path.open("rb") as f:raw=f.read(2*1024*1024+1)
            if len(raw)>2*1024*1024:raise ValueError("Source file too large")
            p=_call(root,tool_command(runtime,"lint"),min(10,remaining),raw)
            result["checked"]+=1
            if p.returncode:result["failed"].append({"path":name,"exit":p.returncode})
        except (OSError,ValueError,subprocess.SubprocessError):
            result["skipped"].append(name)
    return result

def run_tool(root,runtime,name,timeout=180,command_override=None):
    # PHP vendor/bin may live exclusively inside the container, not on the host.
    if name in ("phpunit","phpstan","php-cs-fixer"):
        probe=_call(root,command(runtime,["php","-n","-r","exit(is_file($argv[1]) ? 0 : 1);","vendor/bin/"+name]),10)
        if probe.returncode:return None
    return _call(root,command_override if command_override is not None else tool_command(runtime,name),min(max(timeout,10),600))
