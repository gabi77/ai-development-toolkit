import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
import privacy, privacy_audit as audit, privacy_gateway as gateway

class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        privacy.configure(self.root,"internal",["claude"],True)
        gateway.configure(self.root,"claude","claude-fixture",True)

    def test_metadata_only_bounded_and_no_preview_write(self):
        gateway.prepare(self.root,"claude","synthetic fixture")
        self.assertFalse((self.root/audit.PATH).exists())
        with patch.object(audit,"MAX_EVENTS",3):
            for _ in range(5): audit.record(self.root,"api","claude","blocked")
            out=audit.summary(self.root)
            self.assertEqual(out["events"],3)
            self.assertEqual(out["counts"],{"blocked":3})
            self.assertEqual(set(out["recent"][0]),{"at","action","provider","state","classification"})

    def test_api_denial_and_success_never_store_input_or_reply(self):
        gateway.invoke(self.root,"claude","DB_PASSWORD=synthetic-secret")
        response={"status":"ok","data":{"stop_reason":"end_turn","content":[{"type":"text","text":"private reply fixture"}]}}
        with patch.dict(os.environ,{"ANTHROPIC_API_KEY":"fixture-key"}),patch("privacy_network.send",return_value=response):
            self.assertEqual(gateway.invoke(self.root,"claude","safe fixture")["status"],"ok")
        raw=(self.root/audit.PATH).read_text()
        for value in ("synthetic-secret","private reply fixture","safe fixture","fixture-key","claude-fixture"):
            self.assertNotIn(value,raw)
        self.assertEqual(audit.summary(self.root)["counts"],{"blocked":1,"authorized":1,"completed":1})

    def test_corrupt_or_linked_audit_refuses_to_send(self):
        path=self.root/audit.PATH
        path.write_text("corrupt")
        with patch.dict(os.environ,{"ANTHROPIC_API_KEY":"fixture-key"}),patch("privacy_network.send") as send:
            with self.assertRaises(ValueError): gateway.invoke(self.root,"claude","safe fixture")
            path.unlink()
            path.symlink_to(self.root/gateway.CONFIG)
            with self.assertRaises((ValueError,OSError)): gateway.invoke(self.root,"claude","safe fixture")
            send.assert_not_called()

    def test_audit_failure_after_send_is_not_labelled_blocked(self):
        response={"status":"ok","data":{"stop_reason":"end_turn","content":[{"type":"text","text":"reply"}]}}
        with patch.dict(os.environ,{"ANTHROPIC_API_KEY":"fixture-key"}),patch("privacy_network.send",return_value=response),patch("privacy_audit.record",side_effect=[None,ValueError("fail")]):
            result=gateway.invoke(self.root,"claude","safe fixture")
        self.assertEqual(result["status"],"audit-incomplete")
        self.assertIn("may have been transmitted",result["note"])
