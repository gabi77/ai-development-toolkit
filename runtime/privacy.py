"""Local, fail-closed data preflight and explicitly selected, detached snapshots."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
import shutil

from common import save
from memory_audit import findings

POLICY_PATH = ".ai-toolkit/state/privacy-policy.json"
CLASSIFICATIONS = ("public", "internal", "confidential", "critical")
PROVIDERS = ("claude", "codex")
MAX_FILE = 512 * 1024
MAX_SNAPSHOT = 8 * 1024 * 1024
MAX_FILES = 200
EXCLUDED_DIRS = {"memory", "vendor", "node_modules", "logs", "log", "backups",
                 "backup", "dumps", "sessions", "secrets", "credentials", "var",
                 "storage", "dist", "build", "cache"}
EXCLUDED_NAMES = {"env.php", "local.xml", "auth.json", "credentials.json",
                  "credentials", "id_rsa", "id_ed25519", "id_ecdsa", "known_hosts",
                  "settings.local.json", "mcp.json", "claude.md", "agents.md"}
EXCLUDED_SUFFIXES = {".sql", ".sqlite", ".sqlite3", ".db", ".dump", ".bak", ".log",
                     ".pem", ".key", ".p12", ".pfx", ".jks", ".kdbx", ".crt", ".cer",
                     ".env", ".csv", ".tsv", ".zip", ".gz", ".7z", ".tar", ".bz2", ".xz"}
EXTRA_RULES = (
    ("credential-variable", re.compile(
        r'\b[A-Z0-9_]*(?:PASSWORD|PASSWD|API_?KEY|SECRET_?KEY|PRIVATE_?KEY|'
        r'ACCESS_?TOKEN|AUTH_?TOKEN|REFRESH_?TOKEN|CLIENT_?SECRET)\b["\']?\s*[:=]\s*["\']?[^\s"\']+', re.I)),
    ("additional-token-prefix", re.compile(
        r'\b(?:ASIA[A-Z0-9]{16}|gho_[A-Za-z0-9]{20,}|ghs_[A-Za-z0-9]{20,}|'
        r'xox[baprs]-[A-Za-z0-9-]{12,}|npm_[A-Za-z0-9]{20,})\b')),
    ("jwt", re.compile(r'\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b')),
)


def allowed_path(name):
    """Only explicit portable relative paths; no metadata, credentials or dumps."""
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        return False
    parts = name.split("/")
    if any(not p or p.startswith(".") or p.endswith((" ", ".")) or
           any(ord(c) < 32 or ord(c) == 127 for c in p) for p in parts):
        return False
    lowered = [part.casefold() for part in parts]
    if any(p in EXCLUDED_DIRS for p in lowered):
        return False
    leaf = lowered[-1]
    return not (leaf in EXCLUDED_NAMES or leaf.startswith(("env.", "env-", "env_")) or
                PurePosixPath(leaf).suffix in EXCLUDED_SUFFIXES or
                any(word in p for p in lowered for word in
                    ("credential", "secret", "private_key", "private-key", "dump", "token", "backup")))


def read_regular(root, name, limit):
    """Read via directory descriptors: refuse symlinks, hardlinks and special files."""
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW") or os.open not in os.supports_dir_fd:
        raise ValueError("Secure file reads require POSIX openat and O_NOFOLLOW")
    parts = name.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise ValueError("Unsafe relative path")
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = child
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > limit:
                raise ValueError("Unsafe or oversized file")
            with os.fdopen(fd, "rb", closefd=False) as handle:
                raw = handle.read(limit + 1)
            after = os.fstat(fd)
            if (len(raw) > limit or len(raw) != before.st_size or after.st_nlink != 1 or
                    (before.st_mtime_ns, before.st_ctime_ns, before.st_size) !=
                    (after.st_mtime_ns, after.st_ctime_ns, after.st_size)):
                raise ValueError("File changed during read")
            return raw
        finally:
            os.close(fd)
    finally:
        os.close(directory)


def policy(root):
    """Missing/invalid policy blocks all provider calls; no implied cloud consent."""
    try:
        raw = read_regular(root, POLICY_PATH, 4096)
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
        return {"configured": True, **validate_policy(data)}
    except FileNotFoundError:
        return {"configured": False, "classification": "unclassified", "providers": []}
    except (OSError, ValueError, TypeError):
        return {"configured": False, "classification": "invalid", "providers": []}


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate policy field")
        result[key] = value
    return result


def validate_policy(data):
    if (not isinstance(data, dict) or set(data) != {"schema", "classification", "providers"} or
            type(data["schema"]) is not int or data["schema"] != 1 or
            data["classification"] not in CLASSIFICATIONS or not isinstance(data["providers"], list) or
            any(not isinstance(p, str) or p not in PROVIDERS for p in data["providers"])):
        raise ValueError("Invalid privacy policy")
    if len(set(data["providers"])) != len(data["providers"]):
        raise ValueError("Duplicate provider")
    if data["classification"] in ("confidential", "critical") and data["providers"]:
        raise ValueError("Confidential and critical projects cannot allow external providers")
    return data


def configure(root, classification=None, providers=None, apply=False):
    if classification is None:
        if apply or providers:
            raise ValueError("Specify a classification to change policy")
        return {"policy": policy(root), "note": "Policy applies only to toolkit provider adapters"}
    data = validate_policy({"schema": 1, "classification": classification,
                            "providers": sorted(providers or [])})
    if apply:
        # Project-local state is ignored by installed toolkit. Only an operator may change it.
        save(root, POLICY_PATH, data)
    return {"status": "applied" if apply else "preview", "policy": data}


def scan(text):
    """Heuristic rules only, never return matched values or excerpts."""
    if any(ord(c) < 32 and c not in "\t\r\n" for c in text) or "\x7f" in text:
        return {"passed": False, "rules": ["non-text"], "complete": False}
    hits, truncated = findings(text)
    rules = {hit["rule"] for hit in hits}
    rules.update(name for name, pattern in EXTRA_RULES if pattern.search(text))
    return {"passed": not rules and not truncated, "rules": sorted(rules),
            "complete": not truncated}


def check(root, provider, prompt):
    data = policy(root)
    result = scan(prompt)
    authorized = (data["classification"] in ("public", "internal") and
                  provider in data["providers"])
    return {**result, "passed": authorized and result["passed"],
            "classification": data["classification"], "provider_allowed": authorized,
            "provider": provider}


def inspect_file(root, name, provider):
    if not allowed_path(name):
        return {"passed": False, "rules": ["protected-path"], "complete": False,
                "provider": provider}
    raw = read_regular(root, name, MAX_FILE)
    return check(root, provider, raw.decode("utf-8"))


def snapshot(root, names, destination_parent=None, expected=None):
    """Preview exact file bytes; create a private detached directory only on confirmation."""
    if not 1 <= len(names) <= MAX_FILES or len(set(names)) != len(names):
        raise ValueError("Select 1–200 distinct files explicitly")
    if (destination_parent is None) != (expected is None):
        raise ValueError("Destination and confirmation digest must be supplied together")
    rows, payload, total = [], {}, 0
    for name in sorted(names):
        if not allowed_path(name):
            rows.append({"path": name, "status": "blocked", "rules": ["protected-path"]})
            continue
        try:
            raw = read_regular(root, name, MAX_FILE)
            total += len(raw)
            if total > MAX_SNAPSHOT:
                raise ValueError("Snapshot limit exceeded")
            result = scan(raw.decode("utf-8"))
        except (OSError, ValueError):
            rows.append({"path": name, "status": "blocked", "rules": ["unreadable-or-oversized"]})
            continue
        row = {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
               "status": "ready" if result["passed"] else "blocked", "rules": result["rules"]}
        rows.append(row)
        if result["passed"]:
            payload[name] = raw
    # Bind approval to policy version and exact names/content of the complete selection.
    digest = hashlib.sha256(json.dumps({"schema": 1, "files": rows}, sort_keys=True,
                                       ensure_ascii=True).encode()).hexdigest()
    result = {"status": "preview", "passed": len(payload) == len(names), "sha256": digest,
              "bytes": total, "files": rows, "note": "Not a sandbox or proof of non-disclosure"}
    if destination_parent is None:
        return result
    if not result["passed"] or expected != digest:
        raise ValueError("Snapshot blocked or changed; review a fresh preview")
    parent = Path(destination_parent).resolve(strict=True)
    if not parent.is_dir() or parent.is_relative_to(root.resolve()):
        raise ValueError("Snapshot destination must be outside the project")
    # Require private parent, not a shared directory in which another user can replace paths.
    info = parent.stat()
    if info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("Destination parent must be owned by you and private (0700)")
    target = Path(tempfile.mkdtemp(prefix="ai-snapshot-", dir=parent))
    try:
        for name, raw in payload.items():
            dest = target / name
            dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with os.fdopen(os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as handle:
                handle.write(raw)
    except BaseException:
        shutil.rmtree(target)
        raise
    return {**result, "status": "created", "destination": str(target)}
