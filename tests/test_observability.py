import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import observability as obs

class ObservabilityTests(unittest.TestCase):
    def result(self,passed=True):
        return {"status":"completed","passed":passed,"checks":[{"check":"phpstan","status":"passed" if passed else "failed","seconds":1.25,"blocks_gate":not passed,"command":["secret"],"diagnostics":[{"message":"private fixture"}]}]}
    def test_no_history_without_record_and_bounded_retention(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            self.assertEqual(obs.summary(root)["recorded_runs"],0)
            self.assertFalse((root/obs.PATH).exists())
            with patch.object(obs,"MAX_RUNS",3):
                for passed in (True,False,True,False):obs.record(root,self.result(passed))
                result=obs.summary(root,2)
                self.assertEqual(result["recorded_runs"],3)
                self.assertEqual(result["window_runs"],2)
                self.assertEqual(result["passed_runs"],1)
                self.assertEqual(result["checks"][0]["blocking_runs"],1)
                self.assertEqual(result["checks"][0]["mean_seconds"],1.25)
                self.assertNotIn(b"secret",(root/obs.PATH).read_bytes())
                self.assertNotIn(b"private fixture",(root/obs.PATH).read_bytes())
    def test_preview_and_unknown_check_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with self.assertRaises(ValueError):obs.record(root,{"status":"preview"})
            result=self.result()
            result["checks"][0]["check"]="untrusted string"
            with self.assertRaises(ValueError):obs.record(root,result)
            self.assertFalse((root/obs.PATH).exists())

    def test_cli_json_dashboard_and_preview_refusal(self):
        import json
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            cli=[sys.executable,str(ROOT/"runtime/cli.py"),"--project",str(root)]
            result=subprocess.run(cli+["quality-run","--checks","hadolint","--record-history"],capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertFalse((root/obs.PATH).exists())
            obs.record(root,self.result())
            result=subprocess.run(cli+["dashboard","--history-limit","1"],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(json.loads(result.stdout)["quality_history"]["passed_runs"],1)
