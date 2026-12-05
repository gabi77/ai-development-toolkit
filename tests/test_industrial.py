import json
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import providers, automation, session_capture, reports, dashboard

class IndustrialTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def test_usage_parse(self):
        text,usage=providers.parse("claude",json.dumps({"result":"ok","usage":{"input_tokens":10,"output_tokens":4,"cache_read_input_tokens":9}}))
        self.assertEqual(text,"ok")
        providers.record(self.root,"claude",usage,"test",1)
        self.assertEqual(providers.totals(self.root)["providers"]["claude"]["fields"]["output_tokens"],4)
        lines=[{"type":"item.completed","item":{"type":"agent_message","text":"ok"}},{"type":"turn.completed","usage":{"input_tokens":20,"cached_input_tokens":3,"output_tokens":5}}]
        _,usage=providers.parse("codex","\n".join(map(json.dumps,lines)))
        self.assertEqual(usage["cached_input_tokens"],3)
        with self.assertRaises(ValueError): providers.parse("codex",json.dumps(lines[0]))

    def test_automation_requires_exact_approval(self):
        (self.root/"brief.md").write_text("Build a local test fixture")
        preview=automation.run(self.root,"brief.md","claude")
        self.assertEqual(preview["status"],"preview")
        with self.assertRaises(ValueError): automation.run(self.root,"brief.md","claude",True)
        with patch("automation.invoke",return_value={"status":"ok","report":"proposal"}) as call:
            result=automation.run(self.root,"brief.md","claude",True,expected=preview["sha256"])
            self.assertEqual(result["status"],"awaiting-human")
            self.assertEqual(call.call_count,7)
        with patch("automation.invoke",return_value={"status":"error"}) as call:
            result=automation.run(self.root,"brief.md","claude",True,expected=preview["sha256"])
            self.assertEqual(result["status"],"stopped")
            self.assertEqual(call.call_count,1)

    def test_session_review(self):
        result=session_capture.submit(self.root,"DECISIONS","Use cache in local tests")
        key=result["id"]
        self.assertFalse((self.root/"memory/DECISIONS.md").exists())
        session_capture.decide(self.root,key,True)
        self.assertIn("Use cache",(self.root/"memory/DECISIONS.md").read_text())
        self.assertNotIn("text",session_capture.listing(self.root)[key])
        with self.assertRaises(ValueError): session_capture.decide(self.root,key,True)

    def test_quality_imports(self):
        (self.root/"junit.xml").write_text('<testsuites><testsuite><testcase name="a"/><testcase name="b"><failure/></testcase></testsuite></testsuites>')
        r=reports.import_report(self.root,"phpunit","junit.xml",True)
        self.assertEqual(r["tests"],2)
        self.assertEqual(r["failures"],1)
        self.assertFalse(r["verified_execution"])
        (self.root/"phpstan.json").write_text('{"totals":{"errors":1,"file_errors":2}}')
        self.assertEqual(reports.import_report(self.root,"phpstan","phpstan.json")["file_errors"],2)
        (self.root/"audit.json").write_text('{"advisories":{"lib/x":[{},{}]},"abandoned":{}}')
        self.assertEqual(reports.import_report(self.root,"composer","audit.json")["advisories"],2)
        with self.assertRaises(ValueError): reports.parse("phpunit",b'<!DOCTYPE x><testsuites/>')

    def test_dashboard_escapes(self):
        import pipeline
        pipeline.start(self.root,"<script>alert(1)</script>")
        result=dashboard.render(self.root)
        html=Path(result["path"]).read_text()
        self.assertNotIn("<script>",html)
        self.assertIn("&lt;script&gt;",html)
        self.assertIn("Content-Security-Policy",html)

if __name__=="__main__": unittest.main()
