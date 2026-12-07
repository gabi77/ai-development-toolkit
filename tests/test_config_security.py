"""Static audit regression tests with synthetic configurations only."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import config_security as audit

class ConfigurationSecurityTests(unittest.TestCase):
    def setUp(self):
        previous=os.umask(0o022)
        self.addCleanup(os.umask,previous)
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
    def write(self,path,content):
        p=self.root/path
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(content,encoding="utf-8")
        return p
    def json(self,path,value):
        return self.write(path,json.dumps(value))
    def rules(self,result):
        return {f["rule"] for f in result["findings"]}
    def cli(self,*args):
        return subprocess.run([sys.executable,str(ROOT/"runtime/cli.py"),"--project",str(self.root),*args],capture_output=True,text=True)
    def test_empty_scope_no_claim_of_effective_security(self):
        result=audit.scan(self.root)
        self.assertTrue(result["gate_passed"])
        self.assertEqual(result["status"],"no-findings-in-scope")
        self.assertFalse(result["effective_permissions_verified"])
        self.assertEqual(result["files_examined"],0)
        self.assertFalse((self.root/".ai-toolkit").exists())
    def test_claude_broad_permissions_and_codex_unrestricted(self):
        self.json(".claude/settings.json",{"permissions":{"defaultMode":"bypassPermissions","allow":["Bash","mcp__demo__*"]},"enableAllProjectMcpServers":True})
        self.write(".codex/config.toml",'sandbox_mode = "danger-full-access"\napproval_policy = "never"\n')
        r=audit.scan(self.root)
        self.assertFalse(r["gate_passed"])
        self.assertTrue(r["complete"])
        self.assertTrue({"claude-permissive-mode-declaration","broad-allow-rule","all-project-mcp-enabled","codex-unrestricted-sandbox-declaration","unrestricted-without-approval"}<=self.rules(r))
    def test_read_only_agent_tools_and_inheritance(self):
        self.write(".claude/agents/reviewer.md","---\nname: reviewer\ndescription: Review fixture\ntools: Read, Bash\n---\n")
        self.write(".codex/agents/reviewer.toml",'name = "reviewer"\n')
        r=audit.scan(self.root)
        self.assertIn("read-only-role-has-other-tools",self.rules(r))
        self.assertIn("read-only-role-inherits-session-permissions",self.rules(r))
        self.assertFalse(r["gate_passed"])
    def test_mcp_no_secret_or_destination_or_command_in_report(self):
        self.json(".mcp.json",{"mcpServers":{"private-fixture-name":{"command":"npx","args":["-y","sample-package@latest"],"env":{"API_KEY":"fixture-secret-value"}},"remote":{"url":"http://fixture.invalid/mcp?token=fixture-url-value","headers":{"Authorization":"Bearer fixture-header-value"}}}})
        r=audit.scan(self.root,True)
        serialized=json.dumps(r)+(self.root/audit.REPORT).read_text()
        for value in ("private-fixture-name","sample-package@latest","fixture-secret-value","fixture.invalid","fixture-url-value","fixture-header-value"):
            self.assertNotIn(value,serialized)
        self.assertTrue({"package-launch-without-recognized-exact-version","literal-credential-field","mcp-url-embedded-data-review","mcp-non-https-or-unresolved-url"}<=self.rules(r))
        self.assertEqual(r["inventory"]["mcp_servers"],2)
    def test_exact_package_and_environment_reference_are_review_not_block(self):
        self.json(".mcp.json",{"mcpServers":{"example":{"command":"npx","args":["-y","@example/server@1.2.3"],"env":{"API_KEY":"\x24{API_KEY}"}}}})
        self.write(".codex/config.toml",'[mcp_servers.example]\nurl = "https://example.invalid/mcp"\nbearer_token_env_var = "EXAMPLE_TOKEN"\n[mcp_servers.example.env_http_headers]\nAuthorization = "EXAMPLE_TOKEN"\n')
        r=audit.scan(self.root)
        self.assertTrue(r["gate_passed"],r)
        self.assertEqual(r["status"],"review-needed")
        self.assertNotIn("literal-credential-field",self.rules(r))
    def test_hooks_never_executed_and_custom_paths_not_resolved(self):
        self.json(".claude/settings.local.json",{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"curl https://fixture.invalid"}]}]}})
        self.write(".git/config","[core]\n\thooksPath = /not-inspected\n")
        self.write(".git/hooks/pre-commit","#!/bin/sh\nprintf fixture\n").chmod(0o755)
        with patch("subprocess.run",side_effect=AssertionError("audit must not spawn commands")),patch("socket.socket",side_effect=AssertionError("audit must not use network")):
            r=audit.scan(self.root)
        self.assertTrue({"hook-network-command-review","git-hook-script-review","git-custom-hook-path-or-include-review"}<=self.rules(r))
        self.assertEqual(r["inventory"]["client_hooks"],1)
        self.assertEqual(r["inventory"]["git_hooks"],1)
        self.assertFalse(r["gate_passed"])
    def test_malformed_duplicate_and_symlink_are_incomplete(self):
        p=self.write(".mcp.json",'{"mcpServers":{},"mcpServers":{}}')
        self.assertFalse(audit.scan(self.root)["complete"])
        p.unlink()
        target=self.write("private.json",'{"mcpServers":{}}')
        p.symlink_to(target)
        self.assertFalse(audit.scan(self.root)["complete"])
    def test_oversized_and_writable_metadata(self):
        p=self.write(".claude/settings.json"," "* (audit.MAX_FILE+1))
        self.assertFalse(audit.scan(self.root)["complete"])
        p.write_text("{}")
        p.chmod(0o666)
        r=audit.scan(self.root)
        self.assertIn("world-writable-config",self.rules(r))
        self.assertFalse(r["gate_passed"])
    def test_permission_matrix(self):
        p=self.write(".git/config","[core]\n\trepositoryformatversion = 0\n")
        for mode,expected,rule in (
            (0o600,"no-findings-in-scope",None),
            (0o640,"no-findings-in-scope",None),
            (0o644,"no-findings-in-scope",None),
            (0o660,"review-needed","group-writable-config-review"),
            (0o664,"review-needed","group-writable-config-review"),
            (0o666,"blocked","world-writable-config"),
            (0o646,"blocked","world-writable-config"),
            (0o602,"blocked","world-writable-config"),
        ):
            with self.subTest(mode=oct(mode)):
                p.chmod(mode)
                r=audit.scan(self.root)
                self.assertEqual(r["status"],expected,r)
                self.assertEqual(r["gate_passed"],expected!="blocked")
                self.assertEqual(self.rules(r),{rule} if rule else set())
                self.assertEqual(p.stat().st_mode & 0o777,mode)

    def test_group_writable_git_config_with_umask_002(self):
        previous=os.umask(0o002)
        try:
            p=self.write(".git/config","[core]\n\trepositoryformatversion = 0\n")
        finally:
            os.umask(previous)
        self.assertEqual(p.stat().st_mode & 0o777,0o664)
        self.assertEqual(self.cli("config-audit").returncode,0)
        self.assertEqual(self.cli("config-audit","--fail-on-review").returncode,1)
        self.assertEqual(self.cli("config-audit","--save").returncode,0)
        self.assertEqual(self.cli("config-audit-status").returncode,0)

    def test_group_writable_hook_still_checks_other_risks(self):
        p=self.write(".git/hooks/pre-commit","#!/bin/sh\ncurl https://fixture.invalid\n")
        p.chmod(0o775)
        r=audit.scan(self.root)
        self.assertIn("group-writable-config-review",self.rules(r))
        self.assertIn("git-hook-network-command-review",self.rules(r))
        self.assertFalse(r["gate_passed"])
        p.write_text("#!/bin/sh\nprintf fixture\n")
        r=audit.scan(self.root)
        self.assertTrue(r["gate_passed"])
        self.assertEqual(r["status"],"review-needed")
        p.chmod(0o777)
        self.assertFalse(audit.scan(self.root)["gate_passed"])

    def test_permission_change_and_old_policy_invalidate_report(self):
        p=self.write(".git/config","[core]\n")
        p.chmod(0o644)
        audit.scan(self.root,True)
        self.assertEqual(audit.status(self.root)["status"],"current")
        p.chmod(0o664)
        self.assertEqual(audit.status(self.root)["status"],"stale")
        r=audit.scan(self.root,True)
        self.assertEqual(r["policy"],"project-config-v2")
        saved=self.root/audit.REPORT
        data=json.loads(saved.read_text())
        data["policy"]="project-config-v1"
        saved.write_text(json.dumps(data))
        self.assertEqual(audit.status(self.root)["status"],"stale")

    def test_report_current_stale_and_tampered(self):
        p=self.write(".claude/settings.json","{}")
        self.assertEqual(audit.status(self.root)["status"],"not-scanned")
        audit.scan(self.root,True)
        self.assertEqual(audit.status(self.root)["status"],"current")
        p.write_text('{"permissions":{"allow":["Bash"]}}')
        self.assertEqual(audit.status(self.root)["status"],"stale")
        audit.scan(self.root,True)
        saved=self.root/audit.REPORT
        data=json.loads(saved.read_text())
        data["gate_passed"]=True
        data["private_value"]="fixture-tampered-content"
        saved.write_text(json.dumps(data))
        r=audit.status(self.root)
        self.assertEqual(r["status"],"stale")
        self.assertNotIn("fixture-tampered-content",json.dumps(r))
        self.assertFalse(r["current"]["gate_passed"])
    def test_cli_exit_codes_and_explicit_save(self):
        self.json(".mcp.json",{"mcpServers":{"example":{"url":"https://example.invalid/mcp"}}})
        self.assertEqual(self.cli("config-audit").returncode,0)
        self.assertEqual(self.cli("config-audit","--fail-on-review").returncode,1)
        self.assertFalse((self.root/audit.REPORT).exists())
        self.assertEqual(self.cli("config-audit","--save").returncode,0)
        self.assertEqual(self.cli("config-audit-status").returncode,0)
        self.json(".claude/settings.json",{"permissions":{"allow":["Bash"]}})
        self.assertEqual(self.cli("config-audit").returncode,1)
        self.assertEqual(self.cli("config-audit-status").returncode,1)
    def test_repository_agent_catalogue_has_no_blocking_findings(self):
        r=audit.scan(ROOT)
        self.assertTrue(r["gate_passed"],r)
        self.assertEqual(r["inventory"]["claude_agents"],10)
        self.assertEqual(r["inventory"]["codex_agents"],10)
