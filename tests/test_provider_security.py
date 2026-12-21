"""Offline regression tests for provider execution boundaries."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
import providers, privacy

class ProviderSecurityTests(unittest.TestCase):
    def test_codex_never_executes_prompt(self):
        for label in ("cross-review","synthetic-probe","probe"):
            with patch("providers.shutil.which",return_value="/fake/codex"), patch("providers.subprocess.run") as run:
                result=providers.invoke(Path("."),"codex","Untrusted patch",label=label)
                self.assertEqual(result["status"],"blocked-security")
                run.assert_not_called()

    def test_claude_restricted_arguments_and_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            privacy.configure(Path(tmp),"public",["claude"],True)
            with patch.dict(os.environ,{"TOOLKIT_TEST_SECRET":"fixture-only","ANTHROPIC_API_KEY":"fixture-only"}), patch("providers.shutil.which",return_value="/fake/claude"), patch("providers.subprocess.run",return_value=subprocess.CompletedProcess([],0,json.dumps({"result":"ok"}),"")) as run:
                result=providers.invoke(Path(tmp),"claude","Untrusted patch")
                self.assertEqual(result["status"],"ok")
                args=run.call_args.args[0]
                self.assertEqual(args[args.index("--tools")+1],"")
                self.assertIn("--strict-mcp-config",args)
                self.assertEqual(json.loads(args[args.index("--mcp-config")+1]),{"mcpServers":{}})
                self.assertEqual(args[args.index("--setting-sources")+1],"")
                self.assertIn("--disable-slash-commands",args)
                self.assertNotIn("TOOLKIT_TEST_SECRET",run.call_args.kwargs["env"])
                self.assertNotIn("ANTHROPIC_API_KEY",run.call_args.kwargs["env"])
                self.assertNotEqual(run.call_args.kwargs["cwd"],tmp)

    def test_no_permissive_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            privacy.configure(Path(tmp),"public",["claude"],True)
            with patch("providers.shutil.which",return_value="/fake/claude"), patch("providers.subprocess.run",return_value=subprocess.CompletedProcess([],2,"","unsupported option")) as run:
                self.assertEqual(providers.invoke(Path(tmp),"claude","patch")["status"],"error")
                run.assert_called_once()

    def test_missing_client(self):
        with patch("providers.shutil.which",return_value=None), patch("providers.subprocess.run") as run:
            self.assertEqual(providers.invoke(Path("."),"codex","patch")["status"],"unavailable")
            run.assert_not_called()
