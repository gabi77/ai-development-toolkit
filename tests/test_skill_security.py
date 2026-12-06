import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import skill_security as security

def clean_report():
    return {"execution_successful":True,"analysis_completeness":{"is_complete":True},
            "risk_assessment":{"recommendation":"SAFE"},"issues":[],
            "metadata":{"llm_requested":False,"skillspector_version":security.VERSION}}

class SkillSecurityTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for prefix in security.ROOTS:
            p=self.root/prefix/"sample"
            p.mkdir(parents=True)
            (p/"SKILL.md").write_text("---\nname: sample\ndescription: Example\n---\nReview documentation.\n")

    def test_strict_report(self):
        self.assertTrue(security.summarize(clean_report(),0)["passed"])
        for key,value in (("execution_successful",False),("analysis_completeness",{"is_complete":False}),("risk_assessment",{"recommendation":"CAUTION"}),("issues",[{"severity":"LOW","rule_id":"TEST"}]),("metadata",{"llm_requested":True,"skillspector_version":security.VERSION}),("metadata",{"llm_requested":False,"skillspector_version":"0.0.0"})):
            r=clean_report();r[key]=value
            self.assertFalse(security.summarize(r,0)["passed"])
        self.assertFalse(security.summarize(clean_report(),1)["passed"])
        with self.assertRaises(ValueError):security.summarize({},0)

    def test_native_finding_identifier_and_line(self):
        report=clean_report()
        report["issues"]=[{"id":"TEST-RULE","severity":"HIGH","location":{"file":"SKILL.md","start_line":7},"code_snippet":"private sample"}]
        summary=security.summarize(report,1)
        self.assertFalse(summary["passed"])
        self.assertEqual(summary["rules"],["TEST-RULE"])
        self.assertEqual(summary["locations"],[{"rule":"TEST-RULE","severity":"HIGH","line":7}])
        self.assertNotIn("private sample",json.dumps(summary))

    def test_full_mirrors_and_symlink(self):
        security.collection(self.root,True)
        p=self.root/".claude/skills/sample/.hidden"
        p.write_text("extra file")
        with self.assertRaises(ValueError):security.collection(self.root,True)
        p.unlink()
        p.symlink_to(self.root/"skills/sample/SKILL.md")
        with self.assertRaises(ValueError):security.collection(self.root,True)

    def test_preview_no_execution(self):
        with patch("skill_security.subprocess.run") as proc:
            self.assertEqual(security.scan(self.root)["status"],"preview")
            proc.assert_not_called()
        self.assertFalse((self.root/security.REPORT).exists())

    def test_real_adapter_contract_with_mock(self):
        def fake(cmd,**kwargs):
            self.assertIn("--no-llm",cmd)
            self.assertIn("--fail-on-incomplete",cmd)
            self.assertIn("--fail-on-findings",cmd)
            self.assertIn("SKILLSPECTOR_OSV_DB_PATH",kwargs["env"])
            self.assertNotIn("OPENAI_API_KEY",kwargs["env"])
            self.assertNotIn(str(self.root),cmd[2])
            Path(cmd[-1]).write_text(json.dumps(clean_report()))
            return subprocess.CompletedProcess(cmd,0)
        with patch("skill_security.shutil.which",return_value="/trusted/skillspector"),patch("skill_security.subprocess.run",side_effect=fake):
            r=security.scan(self.root,True)
        self.assertTrue(r["passed"])
        self.assertTrue(security.status(self.root)["passed"])
        for prefix in security.ROOTS:
            (self.root/prefix/"sample/SKILL.md").write_text("changed")
        self.assertEqual(security.status(self.root)["status"],"stale")

    def test_missing_and_failed_scanner(self):
        with patch("skill_security.shutil.which",return_value=None):
            self.assertEqual(security.scan(self.root,True)["status"],"scanner-unavailable")
        with patch("skill_security.shutil.which",return_value="/trusted/skillspector"),patch("skill_security.subprocess.run",return_value=subprocess.CompletedProcess([],2)):
            self.assertFalse(security.scan(self.root,True)["passed"])

    def test_candidate_does_not_replace_collection_report(self):
        p=self.root/"candidate";p.mkdir()
        (p/"SKILL.md").write_text("example")
        r=security.candidate(self.root,"candidate")
        self.assertEqual(r["scope"],"candidate-only")
        self.assertFalse((self.root/security.REPORT).exists())
        with self.assertRaises(ValueError):security.candidate(self.root,"../candidate")

    def test_payload_gate_and_network_choice(self):
        payload={"skills/sample/SKILL.md":b"example",".agents/skills/sample/SKILL.md":b"example"}
        with patch("skill_security.shutil.which",return_value=None):
            self.assertFalse(security.audit_payload(payload)["passed"])
        payload[".agents/skills/sample/SKILL.md"]=b"different"
        with self.assertRaises(ValueError):security.audit_payload(payload)
        with self.assertRaises(ValueError):security.scan(self.root,False,"/tmp",True)

    def test_installer_gate_no_writes_when_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            import os
            env=dict(os.environ);env["PATH"]=""
            p=subprocess.run([sys.executable,str(ROOT/"scripts/install.py"),tmp,"--apply","--require-skill-audit"],env=env,capture_output=True,text=True)
            self.assertEqual(p.returncode,2,p.stdout+p.stderr)
            self.assertFalse((Path(tmp)/"AGENTS.md").exists())
