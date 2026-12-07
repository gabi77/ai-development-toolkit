"""Non-destructive install/update and rollback regression tests."""
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import toolkit

class SafeInstallTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
    def run_tool(self,name,*args):
        return subprocess.run([sys.executable,str(ROOT/"scripts"/(name+".py")),str(self.root),*args],capture_output=True,text=True)
    def manifest(self):
        return json.loads((self.root/toolkit.MANIFEST).read_text())
    def test_existing_instruction_files_preview_merge_backup_and_update(self):
        claude=b"# Existing Claude project\r\nProject documentation.\r\n"
        agents=b"# Project rules\nPHP without a framework.\n"
        (self.root/"CLAUDE.md").write_bytes(claude)
        (self.root/"AGENTS.md").write_bytes(agents)
        (self.root/"CLAUDE.md").chmod(0o640)
        preview=self.run_tool("install","--engines","claude")
        self.assertEqual(preview.returncode,0,preview.stdout+preview.stderr)
        self.assertEqual((self.root/"CLAUDE.md").read_bytes(),claude)
        self.assertFalse((self.root/".ai-toolkit").exists())
        self.assertIn("MERGE",preview.stdout)
        p=self.run_tool("install","--engines","claude","--apply","--force")
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        c=(self.root/"CLAUDE.md").read_bytes()
        a=(self.root/"AGENTS.md").read_bytes()
        self.assertTrue(c.startswith(claude));self.assertTrue(a.startswith(agents))
        self.assertEqual(c.count(b"@AGENTS.md"),1)
        self.assertEqual(a.count(b"@.ai-toolkit/AGENTS.md"),1)
        self.assertEqual(stat.S_IMODE((self.root/"CLAUDE.md").stat().st_mode),0o640)
        self.assertEqual((self.root/".ai-toolkit/AGENTS.md").read_bytes(),(ROOT/"AGENTS.md").read_bytes())
        for name,original in (("CLAUDE.md",claude),("AGENTS.md",agents)):
            backup=self.root/(".ai-toolkit/state/backups/"+name+"."+toolkit.digest(original))
            self.assertEqual(backup.read_bytes(),original)
            self.assertEqual(stat.S_IMODE(backup.stat().st_mode),0o600)
            self.assertNotIn(name,self.manifest()["files"])
        self.assertFalse((self.root/".codex").exists())
        self.assertFalse((self.root/".agents").exists())
        self.assertEqual(self.run_tool("update","--apply").returncode,0)
        self.assertEqual((self.root/"CLAUDE.md").read_bytes(),c)
        self.assertEqual((self.root/"AGENTS.md").read_bytes(),a)
        self.assertEqual(self.run_tool("doctor").returncode,0)
    def test_runtime_cache_is_ignored_in_both_layouts(self):
        for layout in ("legacy","central"):
            with self.subTest(layout=layout), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                p=subprocess.run([sys.executable,str(ROOT/"scripts/install.py"),str(root),"--layout",layout,"--apply"],capture_output=True,text=True)
                self.assertEqual(p.returncode,0,p.stdout+p.stderr)
                subprocess.run(["git","init","-q",str(root)],check=True)
                runtime=root/".ai-toolkit/runtime"
                cache=runtime/"__pycache__"
                cache.mkdir(exist_ok=True)
                (cache/"fixture.pyc").write_bytes(b"fixture")
                p=subprocess.run(["git","-C",str(root),"check-ignore",".ai-toolkit/runtime/__pycache__/fixture.pyc"],capture_output=True)
                self.assertEqual(p.returncode,0)
                p=subprocess.run([sys.executable,str(runtime/"cli.py"),"--project",str(root),"dashboard"],capture_output=True,text=True)
                self.assertEqual(p.returncode,0,p.stderr)
                self.assertEqual(sorted(x.name for x in cache.iterdir()),["fixture.pyc"])

    def test_existing_imports_are_not_duplicated(self):
        c=b"# Local\n @AGENTS.md \n"
        a=b"# Local agents\n@.ai-toolkit/AGENTS.md\n"
        (self.root/"CLAUDE.md").write_bytes(c)
        (self.root/"AGENTS.md").write_bytes(a)
        p=self.run_tool("install","--apply")
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertEqual((self.root/"CLAUDE.md").read_bytes(),c)
        self.assertEqual((self.root/"AGENTS.md").read_bytes(),a)
    def test_force_refuses_unmanaged_application_file(self):
        path=self.root/"agents/reviewer.md";path.parent.mkdir()
        path.write_text("Application-owned file")
        p=self.run_tool("install","--apply","--force")
        self.assertEqual(p.returncode,2)
        self.assertEqual(path.read_text(),"Application-owned file")
        self.assertFalse((self.root/"CLAUDE.md").exists())
        self.assertFalse((self.root/toolkit.MANIFEST).exists())
    def test_modified_managed_instructions_become_project_owned(self):
        self.assertEqual(self.run_tool("install","--apply").returncode,0)
        (self.root/"CLAUDE.md").write_bytes(b"# Project override\n")
        (self.root/"AGENTS.md").write_bytes(b"# Project constraints\n")
        p=self.run_tool("update","--apply","--force")
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertTrue((self.root/"AGENTS.md").read_bytes().startswith(b"# Project constraints\n"))
        self.assertTrue((self.root/"CLAUDE.md").read_bytes().startswith(b"# Project override\n"))
        self.assertNotIn("AGENTS.md",self.manifest()["files"])
        self.assertNotIn("CLAUDE.md",self.manifest()["files"])
    def test_rollback_restores_existing_bytes_and_removes_added_files(self):
        (self.root/"CLAUDE.md").write_bytes(b"original")
        (self.root/"CLAUDE.md").chmod(0o640)
        real=toolkit.write_atomic
        def fail_manifest(path,data,mode=None):
            if path==self.root/toolkit.MANIFEST:
                raise OSError("injected final manifest write failure")
            return real(path,data,mode)
        with patch.object(toolkit,"write_atomic",side_effect=fail_manifest):
            self.assertEqual(toolkit.main("install",[str(self.root),"--apply"]),2)
        self.assertEqual((self.root/"CLAUDE.md").read_bytes(),b"original")
        self.assertEqual(stat.S_IMODE((self.root/"CLAUDE.md").stat().st_mode),0o640)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()),["CLAUDE.md"])
    def test_import_in_code_fence_is_not_active(self):
        original=b"Example:\n\x60\x60\x60\n@AGENTS.md\n\x60\x60\x60\n"
        result=toolkit.append_import(original,b"@AGENTS.md")
        self.assertTrue(result.startswith(original))
        self.assertTrue(result.endswith(b"\n@AGENTS.md\n"))
        self.assertEqual(toolkit.append_import(result,b"@AGENTS.md"),result)
        with self.assertRaises(ValueError):
            toolkit.append_import(b"\x60\x60\x60\nexample\n",b"@AGENTS.md")
