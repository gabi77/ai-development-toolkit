"""Offline regression tests for default-deny and API-only provider execution."""
import os
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
import providers, privacy, privacy_gateway as gateway

class ProviderSecurityTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def test_native_cli_never_runs(self):
        with patch("providers.subprocess.run") as run:
            for name in ("claude","codex"):
                self.assertEqual(providers.invoke(self.root,name,"Untrusted patch")["status"],"blocked-security")
            run.assert_not_called()

    def test_gateway_requires_approved_model_and_policy(self):
        with patch("privacy_network.send") as send:
            privacy.configure(self.root,"public",["claude"],True)
            self.assertEqual(providers.invoke(self.root,"claude","Safe fixture")["status"],"blocked-security")
            gateway.configure(self.root,"claude","claude-fixture",True)
            self.assertEqual(providers.invoke(self.root,"claude","DB_PASSWORD=synthetic-fixture")["status"],"blocked-security")
            send.assert_not_called()

    def test_missing_auth_no_network(self):
        privacy.configure(self.root,"internal",["codex"],True)
        gateway.configure(self.root,"codex","gpt-fixture",True)
        with patch.dict(os.environ,{},clear=True),patch("privacy_network.send") as send:
            self.assertEqual(providers.invoke(self.root,"codex","Safe fixture")["status"],"missing-auth")
            send.assert_not_called()

    def test_openai_text_only_no_cli_or_fallback(self):
        privacy.configure(self.root,"public",["codex"],True)
        gateway.configure(self.root,"codex","gpt-fixture",True)
        response={"status":"ok","data":{"status":"completed","output":[{"type":"message","role":"assistant",
                  "content":[{"type":"output_text","text":"ok"}]}],"usage":{"input_tokens":2}}}
        with patch.dict(os.environ,{"OPENAI_API_KEY":"fixture-key"}),patch("privacy_network.send",return_value=response) as send,patch("providers.subprocess.run") as run:
            self.assertEqual(providers.invoke(self.root,"codex","Safe fixture")["status"],"ok")
            body=send.call_args.args[2]
            self.assertFalse(body["store"])
            self.assertNotIn("tools",body)
            run.assert_not_called()
