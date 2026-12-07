import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import memory_audit as audit

class MemoryAuditTests(unittest.TestCase):
    def fixture(self,root):
        state=root/".ai-toolkit"
        state.mkdir()
        (state/"manifest.json").write_text(json.dumps({"layout":"central","components":[],"memory_mode":"native","files":{}}))
        folder=state/"memory"
        folder.mkdir()
        return folder/"PROJECT.md"
    def test_retained_notes_redacted_and_saved_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            note=self.fixture(root)
            note.write_text("password: synthetic-fixture-value\ncontact: fixture@example.invalid\n")
            result=audit.audit(root)
            self.assertEqual(result["counts"],{"high":1,"review":1})
            self.assertFalse(result["gate_passed"])
            self.assertNotIn("synthetic-fixture-value",json.dumps(result))
            self.assertNotIn("fixture@example.invalid",json.dumps(result))
            self.assertFalse((root/audit.REPORT).exists())
            audit.audit(root,persist=True)
            self.assertNotIn("synthetic-fixture-value",(root/audit.REPORT).read_text())
            self.assertEqual(audit.dashboard_status(root)["status"],"saved-snapshot")
    def test_git_index_and_working_tree_are_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            note=self.fixture(root)
            subprocess.run(["git","init","-q",str(root)],check=True)
            note.write_text("password: staged-fixture\n")
            subprocess.run(["git","-C",str(root),"add","--",str(note)],check=True)
            note.write_text("Reviewed public project decision.\n")
            self.assertTrue(audit.audit(root)["gate_passed"])
            self.assertFalse(audit.audit(root,index=True)["gate_passed"])
            self.assertNotIn("staged-fixture",json.dumps(audit.audit(root,index=True)))
    def test_unsafe_files_fail_closed_and_duplicate_hints(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            note=self.fixture(root)
            text="The application uses a shared service for project configuration and validation."
            note.write_text(text)
            other=note.with_name("DECISIONS.md")
            other.write_text(text)
            result=audit.audit(root)
            self.assertEqual(result["duplicate_hints"][0]["kind"],"exact-paragraph")
            other.unlink()
            other.symlink_to(note)
            self.assertFalse(audit.audit(root)["gate_passed"])
    def test_cli_review_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            note=self.fixture(root)
            note.write_text("Contact fixture@example.invalid")
            args=[sys.executable,str(ROOT/"runtime/cli.py"),"--project",str(root),"memory-audit"]
            p=subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            p=subprocess.run(args+["--fail-on-review"],capture_output=True,text=True)
            self.assertEqual(p.returncode,1,p.stdout+p.stderr)

    def test_exact_template_not_manifest_alone_and_multiline_secret(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            note=self.fixture(root)
            note.write_bytes((ROOT/"memory/PROJECT.md").read_bytes())
            self.assertEqual(audit.audit(root)["unused_templates"],1)
            note.write_text("A custom project note")
            manifest=root/".ai-toolkit/manifest.json"
            record=json.loads(manifest.read_text())
            record["files"]={".ai-toolkit/memory/PROJECT.md":hashlib.sha256(note.read_bytes()).hexdigest()}
            manifest.write_text(json.dumps(record))
            report=audit.audit(root)
            self.assertEqual(report["unchanged_managed_notes"],1)
            self.assertEqual(report["unused_templates"],0)
            note.write_text("password:\n  synthetic-fixture")
            self.assertFalse(audit.audit(root)["gate_passed"])

    def test_template_boilerplate_is_not_a_duplicate_hint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            note=self.fixture(root)
            for name in ("PROJECT","DECISIONS"):
                (note.parent/(name+".md")).write_bytes((ROOT/"memory"/(name+".md")).read_bytes())
            result=audit.audit(root)
            self.assertEqual(result["unused_templates"],2)
            self.assertEqual(result["duplicate_hints"],[])
