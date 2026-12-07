"""Migration plan, backup, preservation and rollback tests; scanner mocked here."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import toolkit
import migration
import layout

class MigrationTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
    def install(self,*args):
        p=subprocess.run([sys.executable,str(ROOT/"scripts/install.py"),str(self.root),
                          "--layout","legacy","--engines","claude","--agents","reviewer",
                          "--skills","unit-testing","--components","memory,templates",*args,"--apply"],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
    def plan(self):
        return migration.plan(self.root,toolkit)
    def audit(self):
        return patch("skill_security.audit_payload",return_value={"passed":True})
    def apply(self,p):
        migration.backup(self.root,toolkit,p["sha256"])
        with self.audit() as audit:
            r=migration.apply(self.root,toolkit,p["sha256"],True)
            audit.assert_called_once()
        self.assertTrue(r["passed"],r)
        return r
    def test_roundtrip_preserves_application_and_project_instructions(self):
        (self.root/"templates").mkdir()
        (self.root/"templates/page.php").write_bytes(b"<?php echo 1;")
        (self.root/"CLAUDE.md").write_bytes(b"# Personal rules\n")
        (self.root/"AGENTS.md").write_bytes(b"# Project requirements\n")
        self.install()
        note=self.root/"memory/PROJECT.md"
        note.write_bytes(b"# My notes\nProject constraints\n")
        note.chmod(0o640)
        before=(self.root/layout.MANIFEST).read_bytes()
        p=self.plan()
        self.assertTrue(p["eligible"],p["blockers"])
        self.assertEqual(p,self.plan())
        self.assertFalse((self.root/migration.STATE).exists())
        self.apply(p)
        self.assertEqual(layout.name(layout.record(self.root)),"central")
        self.assertEqual((self.root/".ai-toolkit/memory/PROJECT.md").read_bytes(),b"# My notes\nProject constraints\n")
        self.assertEqual((self.root/".ai-toolkit/memory/PROJECT.md").stat().st_mode&0o777,0o640)
        self.assertFalse(note.exists())
        self.assertTrue((self.root/"CLAUDE.md").read_bytes().startswith(b"# Personal rules\n"))
        self.assertTrue((self.root/"AGENTS.md").read_bytes().startswith(b"# Project requirements\n"))
        self.assertEqual((self.root/"templates/page.php").read_bytes(),b"<?php echo 1;")
        self.assertEqual(toolkit.skill_security.collection(self.root)[2],["unit-testing"])
        self.assertTrue(migration.rollback(self.root,toolkit,p["sha256"])["passed"])
        self.assertEqual((self.root/layout.MANIFEST).read_bytes(),before)
        self.assertEqual(note.read_bytes(),b"# My notes\nProject constraints\n")
        self.assertFalse((self.root/".ai-toolkit/memory/PROJECT.md").exists())
    def test_older_manifest_and_unowned_note_are_supported(self):
        self.install()
        manifest=layout.record(self.root)
        manifest["version"]="5.0.1"
        manifest["files"].pop(".ai-toolkit/runtime/migration.py")
        (self.root/".ai-toolkit/runtime/migration.py").unlink()
        manifest["files"].pop("memory/PROJECT.md")
        (self.root/layout.MANIFEST).write_text(json.dumps(manifest))
        note=self.root/"memory/PROJECT.md"
        note.write_bytes(b"user-owned memory")
        p=self.plan()
        self.assertTrue(p["eligible"],p["blockers"])
        self.assertIn("memory/PROJECT.md",p["unowned_notes_copied_not_removed"])
        self.apply(p)
        self.assertEqual(note.read_bytes(),b"user-owned memory")
        self.assertEqual((self.root/".ai-toolkit/memory/PROJECT.md").read_bytes(),note.read_bytes())
        self.assertNotIn(".ai-toolkit/memory/PROJECT.md",layout.record(self.root)["files"])
    def test_changed_plan_refused_before_backup_or_apply(self):
        self.install()
        p=self.plan()
        migration.backup(self.root,toolkit,p["sha256"])
        (self.root/"memory/PROJECT.md").write_text("New note")
        with self.audit() as audit:
            with self.assertRaisesRegex(ValueError,"Plan changed"):
                migration.apply(self.root,toolkit,p["sha256"],True)
            audit.assert_not_called()
        self.assertEqual(layout.name(layout.record(self.root)),"legacy")
    def test_customized_skill_and_occupied_destination_block(self):
        self.install()
        (self.root/"skills/unit-testing/SKILL.md").write_text("Custom skill")
        dest=self.root/".ai-toolkit/templates"
        dest.mkdir()
        relative=next(p for p in toolkit.payload(["php-core"],[],["claude"]) if p.startswith("templates/"))
        p=self.root/".ai-toolkit"/relative
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text("Application data")
        report=self.plan()
        self.assertFalse(report["eligible"])
        self.assertIn("customized-managed-file",{x["reason"] for x in report["blockers"]})
        self.assertIn("occupied-unmanaged-destination",{x["reason"] for x in report["blockers"]})
        with self.assertRaises(ValueError):migration.backup(self.root,toolkit,report["sha256"])
        self.assertEqual(p.read_text(),"Application data")
    def test_unknown_manifest_path_blocked(self):
        self.install()
        p=self.root/"templates/application.php"
        p.write_bytes(b"<?php")
        manifest=layout.record(self.root)
        manifest["files"]["templates/application.php"]=migration.sha(p.read_bytes())
        (self.root/layout.MANIFEST).write_text(json.dumps(manifest))
        report=self.plan()
        self.assertFalse(report["eligible"])
        self.assertIn("unknown-managed-path; reconcile before migrating",{x["reason"] for x in report["blockers"]})
        self.assertEqual(p.read_bytes(),b"<?php")
    def test_backup_tamper_and_failed_audit_refuse(self):
        self.install()
        p=self.plan()
        migration.backup(self.root,toolkit,p["sha256"])
        with patch("skill_security.audit_payload",return_value={"passed":False}):
            with self.assertRaisesRegex(ValueError,"audit failed"):migration.apply(self.root,toolkit,p["sha256"],True)
        directory=migration.journal_path(self.root,p["sha256"])
        blob=next((directory/"before").iterdir())
        blob.write_bytes(b"tamper")
        with self.audit() as audit:
            with self.assertRaisesRegex(ValueError,"Backup integrity"):
                migration.apply(self.root,toolkit,p["sha256"],True)
            audit.assert_not_called()
        self.assertEqual(layout.name(layout.record(self.root)),"legacy")
    def test_rollback_refuses_post_migration_changes(self):
        self.install()
        p=self.plan()
        self.apply(p)
        path=self.root/".ai-toolkit/memory/PROJECT.md"
        path.write_text("New post-migration note")
        with self.assertRaisesRegex(ValueError,"changed since migration"):
            migration.rollback(self.root,toolkit,p["sha256"])
        self.assertEqual(path.read_text(),"New post-migration note")
        self.assertEqual(layout.name(layout.record(self.root)),"central")
    def test_write_failure_restores_completed_operations(self):
        self.install()
        p=self.plan()
        migration.backup(self.root,toolkit,p["sha256"])
        before=(self.root/layout.MANIFEST).read_bytes()
        real=toolkit.write_atomic
        def fail(path,data,mode=None):
            if path==self.root/layout.MANIFEST:raise OSError("injected final write failure")
            return real(path,data,mode)
        with self.audit(),patch.object(toolkit,"write_atomic",side_effect=fail):
            with self.assertRaisesRegex(OSError,"completed writes restored"):
                migration.apply(self.root,toolkit,p["sha256"],True)
        self.assertEqual((self.root/layout.MANIFEST).read_bytes(),before)
        self.assertTrue((self.root/"skills/unit-testing/SKILL.md").exists())
        self.assertFalse((self.root/".ai-toolkit/skills/unit-testing/SKILL.md").exists())
        self.assertEqual(migration.verify(self.root,p["sha256"])["status"],"recovery-required")
    def test_symlink_and_hardlink_rejected(self):
        self.install()
        path=self.root/"memory/PROJECT.md"
        outside=self.root/"other"
        outside.write_bytes(b"outside")
        path.unlink()
        path.symlink_to(outside)
        with self.assertRaises(ValueError):self.plan()
        path.unlink()
        import os
        os.link(outside,path)
        with self.assertRaises(ValueError):self.plan()
    def test_cli_write_requires_explicit_flag(self):
        self.install()
        script=str(ROOT/"scripts/migrate.py")
        p=subprocess.run([sys.executable,script,str(self.root),"migration-plan"],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        sha=json.loads(p.stdout)["sha256"]
        result=subprocess.run([sys.executable,script,str(self.root),"migration-backup","--confirm-sha",sha],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertFalse((self.root/migration.STATE).exists())
