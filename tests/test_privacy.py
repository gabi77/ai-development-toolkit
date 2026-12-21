"""Offline regression tests; never contact an actual model or run untrusted code."""
import io
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
import privacy
import providers
import session_start
import review
import privacy_gateway


class PrivacyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name)
        self.root = self.parent / "project"
        self.root.mkdir()
        self.output = self.parent / "exports"
        self.output.mkdir(mode=0o700)

    def test_policy_defaults_to_no_cloud_and_preview_does_not_write(self):
        self.assertFalse(privacy.check(self.root, "claude", "safe text")["passed"])
        self.assertEqual(privacy.policy(self.root)["classification"], "unclassified")
        self.assertEqual(privacy.configure(self.root, "public", ["claude"])["status"], "preview")
        self.assertFalse((self.root / privacy.POLICY_PATH).exists())
        privacy.configure(self.root, "internal", ["claude"], True)
        self.assertTrue(privacy.check(self.root, "claude", "safe text")["passed"])
        self.assertFalse(privacy.check(self.root, "codex", "safe text")["passed"])
        privacy.configure(self.root, "critical", [], True)
        self.assertFalse(privacy.check(self.root, "claude", "safe text")["passed"])
        with self.assertRaises(ValueError):
            privacy.configure(self.root, "confidential", ["claude"], True)

    def test_invalid_or_duplicate_policy_never_authorizes(self):
        privacy.configure(self.root, "public", ["claude"], True)
        path = self.root / privacy.POLICY_PATH
        for raw in ('{"schema": true, "classification": "public", "providers":["claude"]}',
                    '{"schema": 1, "classification": "critical", "providers":["claude"]}',
                    '{"schema": 1, "classification": "critical", "classification": "public", "providers":["claude"]}',
                    '{"schema": 1, "classification": "public", "providers":[{}]}',
                    '{"schema": 1, "classification": "public", "providers":["claude"], "extra":true}',
                    'broken'):
            path.write_text(raw)
            self.assertEqual(privacy.policy(self.root)["classification"], "invalid")
            self.assertFalse(privacy.check(self.root, "claude", "safe text")["passed"])

    def test_final_prompt_is_checked_before_client_execution(self):
        payload = "DB_PASSWORD=" + "synthetic-only-fixture"
        with patch("providers.shutil.which", return_value="/fake/claude"), \
                patch("providers.subprocess.run") as run:
            self.assertEqual(providers.invoke(self.root, "claude", "hello")["status"], "blocked-security")
            privacy.configure(self.root, "public", ["claude"], True)
            privacy_gateway.configure(self.root,"claude","claude-fixture",True)
            result = providers.invoke(self.root, "claude", payload, label="cross-review")
            self.assertEqual(result["status"], "blocked-security")
            self.assertNotIn("synthetic-only-fixture", json.dumps(result))
            self.assertIn("credential-variable", result["preflight"]["rules"])
            run.assert_not_called()

    def test_content_patterns_and_safe_summary(self):
        samples = ["Authorization: Bearer " + "fixturevalue1234567",
                   "mysql://fake:fixture@localhost",
                   "Contact person@example.invalid",
                   "-----BEGIN " + "PRIVATE KEY-----",
                   "sample\x00data"]
        for sample in samples:
            with self.subTest(sample=sample[:10]):
                result = privacy.scan(sample)
                self.assertFalse(result["passed"])
                self.assertNotIn(sample, json.dumps(result))
        self.assertTrue(privacy.scan("class Example {}\n")["passed"])

    def test_sensitive_paths_and_traversal(self):
        paths = [".git/config", ".aws/credentials", ".env", "app/etc/env.php", "AUTH.JSON",
                 "db.sql.gz", "private_key.txt", "memory/PROJECT.md", ".ai-toolkit/state/x",
                 "config/ENV-prod.php", "foo.env", "a/../file.py", "/etc/passwd", "a\\b",
                 "node_modules/foo.js", "a//b", "foo\nbar", "AGENTS.md", ".mcp.json"]
        for path in paths:
            with self.subTest(path=path):
                self.assertFalse(privacy.allowed_path(path))
        (self.root / ".env").write_text("no real secrets")
        self.assertFalse(privacy.inspect_file(self.root, ".env", "claude")["passed"])
        self.assertTrue(privacy.allowed_path("src/Example.php"))

    def test_snapshot_is_explicit_private_and_exact(self):
        (self.root / "src").mkdir()
        file = self.root / "src" / "Example.php"
        file.write_text("<?php class Example {}")
        (self.root / ".env").write_text("private fixture")
        (self.root / "other.php").write_text("unselected")
        args = ["src/Example.php"]
        preview = privacy.snapshot(self.root, args)
        self.assertTrue(preview["passed"])
        self.assertEqual(list(self.output.iterdir()), [])
        with self.assertRaises(ValueError):
            privacy.snapshot(self.root, args, self.output, "incorrect")
        result = privacy.snapshot(self.root, args, self.output, preview["sha256"])
        target = Path(result["destination"])
        self.assertEqual((target / "src/Example.php").read_bytes(), file.read_bytes())
        self.assertEqual(sorted(p.relative_to(target).as_posix() for p in target.rglob("*")),
                         ["src", "src/Example.php"])
        self.assertEqual(target.stat().st_mode & 0o777, 0o700)
        self.assertEqual((target / "src/Example.php").stat().st_mode & 0o777, 0o600)
        file.write_text("changed after review")
        with self.assertRaises(ValueError):
            privacy.snapshot(self.root, args, self.output, preview["sha256"])

    def test_snapshot_blocks_entire_export_if_any_file_is_unsafe(self):
        (self.root / "good.txt").write_text("ordinary text")
        (self.root / "bad.txt").write_text("DB_PASSWORD=synthetic-fixture")
        preview = privacy.snapshot(self.root, ["good.txt", "bad.txt"])
        self.assertFalse(preview["passed"])
        with self.assertRaises(ValueError):
            privacy.snapshot(self.root, ["good.txt", "bad.txt"], self.output, preview["sha256"])
        self.assertFalse(list(self.output.iterdir()))

    def test_links_binary_oversize_and_special_files(self):
        source = self.parent / "outside.txt"
        source.write_text("outside")
        (self.root / "link.txt").symlink_to(source)
        (self.root / "linked-dir").symlink_to(self.parent, target_is_directory=True)
        os.link(source, self.root / "hard.txt")
        (self.root / "binary.txt").write_bytes(b"\xff\xfe")
        (self.root / "large.txt").write_bytes(b"x" * (privacy.MAX_FILE + 1))
        os.mkfifo(self.root / "pipe.txt")
        paths = ["link.txt", "linked-dir/outside.txt", "hard.txt", "binary.txt", "large.txt", "pipe.txt"]
        self.assertFalse(privacy.snapshot(self.root, paths)["passed"])
        self.assertTrue(all(r["status"] == "blocked" for r in privacy.snapshot(self.root, paths)["files"]))

    def test_refuse_shared_or_inside_destination(self):
        (self.root / "ok.txt").write_text("safe")
        preview = privacy.snapshot(self.root, ["ok.txt"])
        with self.assertRaises(ValueError):
            privacy.snapshot(self.root, ["ok.txt"], self.root, preview["sha256"])
        self.output.chmod(0o755)
        with self.assertRaises(ValueError):
            privacy.snapshot(self.root, ["ok.txt"], self.output, preview["sha256"])

    def test_cli_preview_blocked_exit_and_explicit_apply(self):
        cli = Path(privacy.__file__).with_name("cli.py")
        def run(*args):
            return subprocess.run([sys.executable, str(cli), "--project", str(self.root), *args],
                                  capture_output=True, text=True, timeout=20)
        (self.root / "brief.md").write_text("local fixture")
        self.assertEqual(run("privacy-check", "brief.md", "--provider", "claude").returncode, 1)
        self.assertEqual(run("privacy-policy", "--classification", "public",
                             "--allow-provider", "claude", "--apply").returncode, 0)
        self.assertEqual(run("privacy-check", "brief.md", "--provider", "claude").returncode, 0)
        self.assertEqual(run("privacy-snapshot", "--include", "brief.md").returncode, 0)

    def test_session_hook_does_not_inject_context_without_policy_or_if_secret(self):
        # The path is derived from the installed script location, not the cwd.
        location = self.root / ".ai-toolkit/runtime/session_start.py"
        with patch.object(session_start, "__file__", str(location)), \
                patch("session_start.layout.enabled", return_value=True), \
                patch("session_start.memory.resume") as resume, redirect_stdout(io.StringIO()) as output:
            self.assertEqual(session_start.main(), 0)
            self.assertEqual(output.getvalue(), "")
            resume.assert_not_called()
            privacy.configure(self.root, "internal", ["claude"], True)
            resume.return_value = {"context": "DB_PASSWORD=synthetic-fixture"}
            self.assertEqual(session_start.main(), 0)
            self.assertEqual(output.getvalue(), "")
            resume.return_value = {"context": "Approved local notes"}
            self.assertEqual(session_start.main(), 0)
            self.assertEqual(json.loads(output.getvalue())["hookSpecificOutput"]["additionalContext"],
                             "Approved local notes")

    def test_review_renamed_sensitive_path_is_blocked(self):
        def git(*args):
            return subprocess.check_output(["git", "-C", str(self.root), *args], stderr=subprocess.PIPE)
        git("init", "-q")
        git("config", "user.name", "Fixture")
        git("config", "user.email", "fixture@example.invalid")
        (self.root / ".env").write_text("only synthetic fixture")
        git("add", ".env")
        git("commit", "-qm", "first")
        first = git("rev-parse", "HEAD").decode().strip()
        git("mv", ".env", "normal.txt")
        git("commit", "-qm", "rename")
        with self.assertRaises(ValueError):
            review.prepare(self.root, first, "HEAD")
