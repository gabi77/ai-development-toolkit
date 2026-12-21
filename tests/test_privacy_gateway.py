import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
import privacy, privacy_gateway as gw

class GatewayTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        privacy.configure(self.root,"public",["claude","codex"],True)
        gw.configure(self.root,"claude","claude-fixture",True)
        gw.configure(self.root,"codex","gpt-fixture",True)
        (self.root/"brief.md").write_text("ordinary text")

    def test_preview_stale_bytes_and_model(self):
        with patch("privacy_network.send") as send:
            p=gw.file_request(self.root,"brief.md","claude")
            self.assertEqual(p["status"],"preview")
            (self.root/"brief.md").write_text("changed")
            self.assertEqual(gw.file_request(self.root,"brief.md","claude",p["sha256"])["status"],"blocked-security")
            p=gw.file_request(self.root,"brief.md","claude")
            gw.configure(self.root,"claude","claude-other",True)
            self.assertEqual(gw.file_request(self.root,"brief.md","claude",p["sha256"])["status"],"blocked-security")
            send.assert_not_called()

    def test_no_tools_no_stream_and_no_raw_keys(self):
        p=gw.file_request(self.root,"brief.md","claude")
        fixture={"status":"ok","data":{"stop_reason":"end_turn","content":[{"type":"text","text":"reply"}]}}
        with patch.dict(os.environ,{"ANTHROPIC_API_KEY":"fixture-secret"}),patch("privacy_network.send",return_value=fixture) as send:
            out=gw.file_request(self.root,"brief.md","claude",p["sha256"])
            self.assertEqual(out["report"],"reply")
            self.assertEqual(set(send.call_args.args[2]),{"model","max_tokens","messages"})
            self.assertNotIn("fixture-secret",str(out))

    def test_tool_response_and_incomplete_never_ok(self):
        with self.assertRaises(ValueError):
            gw.parse("claude",{"stop_reason":"tool_use","content":[{"type":"tool_use"}]})
        with self.assertRaises(ValueError):
            gw.parse("codex",{"status":"completed","output":[{"type":"function_call"}]})
        with self.assertRaises(ValueError):
            gw.parse("codex",{"status":"incomplete","output":[]})

    def test_strict_model_and_corrupt_config(self):
        with self.assertRaises(ValueError): gw.configure(self.root,"claude","http://example.com",True)
        (self.root/gw.CONFIG).write_text('{"schema":1,"models":{"claude":"claude-a","claude":"claude-b"}}')
        self.assertEqual(gw.models(self.root)["models"],{})
