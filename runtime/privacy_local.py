"""One-shot offline GGUF inference in the hardened runner; no cloud fallback."""
import hashlib
import os
from pathlib import Path
import re
import stat
import tempfile
import subprocess
import privacy_audit

import privacy
import privacy_sandbox as sandbox

MAX_PROMPT=120000
MAX_MODEL=64*1024**3


def model_file(path):
    path=Path(path).absolute()
    if path.resolve(strict=True)!=path or path.is_symlink():
        raise ValueError("Model path must be canonical, without links")
    return path


def model_info(path,hash_contents=False):
    # The operator owns the file and must not modify/replace it while running.
    descriptor=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        info=os.fstat(descriptor)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_uid!=os.getuid() or
                info.st_mode&0o022 or not 4<=info.st_size<=MAX_MODEL):
            raise ValueError("Unsafe local model file")
        with os.fdopen(descriptor,"rb",closefd=False) as handle:
            if handle.read(4)!=b"GGUF":
                raise ValueError("Model must be a local GGUF file")
            digest=None
            if hash_contents:
                handle.seek(0)
                h=hashlib.sha256()
                for chunk in iter(lambda:handle.read(1024*1024),b""):
                    h.update(chunk)
                digest=h.hexdigest()
        after=os.fstat(descriptor)
        if (info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns):
            raise ValueError("Model changed during inspection")
        return {"bytes":info.st_size,"sha256":digest}
    finally:
        os.close(descriptor)


def prepare(root,name,image,model,model_sha,executable,tokens,memory,cpus,timeout):
    if (not sandbox.IMAGE.fullmatch(image) or not re.fullmatch(r"[a-f0-9]{64}",model_sha) or
            not executable.startswith("/") or "\0" in executable or len(executable)>256 or
            type(tokens) is not int or not 1<=tokens<=4096):
        raise ValueError("Reviewed image/model digests, absolute executable and bounded token limit required")
    if not privacy.allowed_path(name):
        raise ValueError("Protected prompt path")
    prompt=privacy.read_regular(root,name,MAX_PROMPT)
    if not prompt or "\x00" in prompt.decode("utf-8"):
        raise ValueError("Prompt must be nonempty UTF-8 text")
    path=model_file(model)
    info=model_info(path)
    metadata={"schema":1,"image":image,"prompt_sha256":hashlib.sha256(prompt).hexdigest(),
              "model_sha256":model_sha,"model_path_sha256":sandbox.digest(str(path)),
              "model_bytes":info["bytes"],"executable":executable,"tokens":tokens,
              "limits":sandbox.limits(memory,cpus,timeout),"network":"none"}
    return {**metadata,"sha256":sandbox.digest(metadata),"status":"preview",
            "note":"Model checksum verified before execution; no cloud fallback"},prompt,path


def run(root,name,image,model,model_sha,executable="/app/llama-cli",tokens=512,memory=8192,cpus=4,timeout=300,expected=None):
    preview,prompt,path=prepare(root,name,image,model,model_sha,executable,tokens,memory,cpus,timeout)
    if expected is None:
        return preview
    if expected!=preview["sha256"]:
        privacy_audit.record(root,"local","local","blocked")
        raise ValueError("Local inference approval is stale")
    if model_info(path,True)["sha256"]!=model_sha:
        privacy_audit.record(root,"local","local","blocked")
        raise ValueError("Local model checksum mismatch")
    privacy_audit.record(root,"local","local","authorized")
    try:
        with tempfile.TemporaryDirectory(prefix="toolkit-local-") as tmp:
            private=Path(tmp)
            source=private/"input"
            source.mkdir(mode=0o700)
            with os.fdopen(os.open(source/"prompt.txt",os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as handle:
                handle.write(prompt)
            command=[executable,"-m","/models/model.gguf","-f","/workspace/prompt.txt",
                     "-n",str(tokens),"--single-turn","--no-display-prompt","--color","off"]
            result=sandbox.execute_container(source,private,image,command,preview["limits"],
                                             extra=((path,"/models/model.gguf"),))
    except (OSError,ValueError,subprocess.SubprocessError):
        privacy_audit.record(root,"local","local","failed")
        raise
    privacy_audit.record(root,"local","local","completed" if result["status"]=="ok" else "failed")
    return {**result,"network":"none","sha256":expected,"provider":"local",
            "note":"Local untrusted model output; never forwarded or executed automatically"}
