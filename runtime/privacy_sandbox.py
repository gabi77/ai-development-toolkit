"""Offline, rootless Docker runner. Never mount the live project or credentials."""
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import stat
import subprocess
import tempfile
import time
import uuid

import privacy
import privacy_audit

IMAGE = re.compile(r"sha256:[a-f0-9]{64}\Z")
OUTPUT_LIMIT = 256 * 1024
PATH = "/usr/local/bin:/usr/bin:/bin"


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def limits(memory=1024, cpus=1, timeout=120):
    if not (type(memory) is int and 256 <= memory <= 32768 and
            type(cpus) is int and 1 <= cpus <= 8 and
            type(timeout) is int and 1 <= timeout <= 600):
        raise ValueError("Invalid sandbox resource limits")
    return {"memory_mib": memory, "cpus": cpus, "timeout": timeout}


def plan(root, names, image, command, memory=1024, cpus=1, timeout=120):
    if not IMAGE.fullmatch(image):
        raise ValueError("Use a reviewed, locally installed image ID (sha256:...)")
    if not command or len(command) > 64 or not command[0].startswith("/") or any(
            not isinstance(arg, str) or "\0" in arg or len(arg) > 4096 for arg in command):
        raise ValueError("Specify an absolute container executable and bounded arguments")
    snapshot = privacy.snapshot(root, names)
    data = {"image": image, "command_sha256": digest(command), "snapshot_sha256": snapshot["sha256"],
            "limits": limits(memory, cpus, timeout), "network": "none", "schema": 1}
    return {**data, "sha256": digest(data), "passed": snapshot["passed"], "files": snapshot["files"],
            "status": "preview", "note": "No container or network operation during preview"}


def docker_context(private):
    if not sys_linux() or os.getuid() == 0:
        raise ValueError("Runner requires Linux and a non-root operator")
    runtime = Path("/run/user") / str(os.getuid())
    sock = runtime / "docker.sock"
    if runtime.is_symlink() or sock.is_symlink():
        raise ValueError("Rootless Docker socket must not be a symlink")
    info, socket_info = runtime.stat(), sock.stat()
    if (info.st_uid != os.getuid() or info.st_mode & 0o077 or
            not stat.S_ISSOCK(socket_info.st_mode) or socket_info.st_uid != os.getuid()):
        raise ValueError("A private user-owned rootless Docker daemon is required")
    docker = shutil.which("docker", path=PATH)
    if not docker:
        raise ValueError("Docker CLI unavailable")
    return [docker, "--config", str(private), "--host", "unix://" + str(sock)], {
        "PATH": PATH, "HOME": str(private), "LANG": "C.UTF-8"}


def sys_linux():
    import sys
    return sys.platform.startswith("linux")


def control(base, env, args, timeout=15):
    result = subprocess.run([*base, *args], env=env, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=timeout)
    if result.returncode or len(result.stdout) > 1024 * 1024:
        raise ValueError("Rootless Docker control operation failed")
    return result.stdout


def verify_engine(base, env, image):
    info = json.loads(control(base, env, ["info", "--format", "{{json .}}"]))
    security=info.get("SecurityOptions") or []
    if ("name=rootless" not in security or
            not any(x.startswith("name=seccomp,profile=") and "unconfined" not in x for x in security) or
            str(info.get("CgroupVersion")) != "2" or
            any(info.get(k) is not True for k in ("MemoryLimit", "CpuCfsQuota", "PidsLimit"))):
        raise ValueError("Rootless Docker with enforced cgroup v2 resource limits required")
    inspected = json.loads(control(base, env, ["image", "inspect", image]))
    if (not isinstance(inspected, list) or len(inspected) != 1 or
            inspected[0].get("Id") != image or inspected[0].get("Config", {}).get("Volumes")):
        raise ValueError("Reviewed local image not found or declares writable volumes")


def mount(source, target):
    value = str(source)
    if not Path(value).is_absolute() or any(c in value for c in ",\r\n"):
        raise ValueError("Unsafe mount source")
    return "type=bind,source=" + value + ",target=" + target + ",readonly"


def create_args(name, image, command, source, resource, extra=()):
    args = ["create", "--name", name, "--pull", "never", "--network", "none",
            "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--pids-limit", "128", "--memory", str(resource["memory_mib"])+"m",
            "--memory-swap", str(resource["memory_mib"])+"m", "--cpus", str(resource["cpus"]),
            "--log-driver", "none", "--no-healthcheck", "--user", "0:0", "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=128m",
            "--env", "HOME=/tmp", "--workdir", "/workspace",
            "--mount", mount(source, "/workspace")]
    for path, target in extra:
        args += ["--mount", mount(path, target)]
    return args + ["--entrypoint", command[0], image, *command[1:]]


def verify_created(base, env, name, source, resource, extra=()):
    inspected = json.loads(control(base, env, ["container", "inspect", name]))
    obj = inspected[0]
    h = obj["HostConfig"]
    expected = {"/workspace": str(source), **{target: str(path) for path,target in extra}}
    actual = {m["Destination"]: m["Source"] for m in obj.get("Mounts", [])
              if m.get("Type") == "bind" and m.get("RW") is False}
    if (h.get("NetworkMode") != "none" or h.get("ReadonlyRootfs") is not True or
            h.get("LogConfig",{}).get("Type")!="none" or h.get("Devices") or h.get("DeviceRequests") or
            h.get("PortBindings") or h.get("PublishAllPorts") or h.get("PidMode") not in ("",None) or
            h.get("IpcMode") not in ("private","",None) or h.get("Privileged") is not False or "ALL" not in (h.get("CapDrop") or []) or
            not any(x in ("no-new-privileges", "no-new-privileges:true") for x in (h.get("SecurityOpt") or [])) or
            h.get("Memory") != resource["memory_mib"] * 1024**2 or h.get("MemorySwap") != h.get("Memory") or
            h.get("NanoCpus") != resource["cpus"] * 10**9 or h.get("PidsLimit") != 128 or
            obj.get("Config", {}).get("User") != "0:0" or actual != expected or
            any(m.get("Type") != "bind" and not (m.get("Type") == "tmpfs" and m.get("Destination") == "/tmp")
                for m in obj.get("Mounts", [])) or
            set((h.get("Tmpfs") or {}).get("/tmp", "").split(",")) != {"rw","noexec","nosuid","nodev","size=128m"}):
        raise ValueError("Container inspection did not confirm required isolation")


def bounded_start(base, env, name, timeout):
    deadline = time.monotonic() + timeout
    output = bytearray()
    with subprocess.Popen([*base, "start", "-a", name], env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as proc:
        try:
            with selectors.DefaultSelector() as sel:
                sel.register(proc.stdout, selectors.EVENT_READ)
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0 or not sel.select(remaining):
                        raise TimeoutError("Sandbox timed out")
                    chunk = os.read(proc.stdout.fileno(), min(65536, OUTPUT_LIMIT+1-len(output)))
                    if not chunk:
                        break
                    output.extend(chunk)
                    if len(output) > OUTPUT_LIMIT:
                        raise ValueError("Sandbox output exceeded bound")
            code = proc.wait(timeout=max(0.1, deadline-time.monotonic()))
            return {"status": "ok" if code == 0 else "failed", "exit": code,
                    "output": output.decode("utf-8", errors="replace")}
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def execute_container(source, private, image, command, resource, extra=()):
    base, env = docker_context(private)
    verify_engine(base, env, image)
    name = "toolkit-privacy-" + uuid.uuid4().hex
    # Always attempt cleanup, even if create returns a partial failure.
    try:
        control(base, env, create_args(name, image, command, source, resource, extra))
        verify_created(base, env, name, source, resource, extra)
        return bounded_start(base, env, name, resource["timeout"])
    finally:
        try:
            control(base, env, ["rm", "-f", "-v", name])
        except (ValueError, OSError, subprocess.SubprocessError):
            raise ValueError("Container cleanup unverified; inspect " + name) from None


def run(root, names, image, command, memory=1024, cpus=1, timeout=120, expected=None):
    preview = plan(root, names, image, command, memory, cpus, timeout)
    if expected is None:
        return preview
    if not preview["passed"] or preview["sha256"] != expected:
        privacy_audit.record(root,"sandbox","none","blocked")
        raise ValueError("Sandbox approval missing, blocked or stale")
    privacy_audit.record(root,"sandbox","none","authorized")
    try:
        with tempfile.TemporaryDirectory(prefix="toolkit-isolated-") as tmp:
            private = Path(tmp)
            snap = privacy.snapshot(root, names, private, preview["snapshot_sha256"])
            result = execute_container(Path(snap["destination"]), private, image, command, preview["limits"])
    except (OSError,ValueError,subprocess.SubprocessError):
        privacy_audit.record(root,"sandbox","none","failed")
        raise
    privacy_audit.record(root,"sandbox","none","completed" if result["status"]=="ok" else "failed")
    return {**result, "network": "none", "sha256": expected,
            "note": "Output is untrusted; no changes synced to source"}
