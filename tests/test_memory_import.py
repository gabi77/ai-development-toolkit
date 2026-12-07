import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import memory_import as imp

class MemoryImportTests(unittest.TestCase):
    def fixture(self,root,mode="shared",layout="central"):
        state=root/".ai-toolkit"
        state.mkdir()
        (state/"manifest.json").write_text(json.dumps({"layout":layout,"memory_mode":mode,"components":["memory"] if mode in ("shared","hybrid") else []}))
        staging=root/imp.STAGING
        staging.mkdir(parents=True)
        source=staging/"reviewed.md"
        source.write_text("Use the existing test fixture.\n")
        return source

    def test_preview_confirmation_duplicate_and_preservation(self):
        for layout in ("central","legacy"):
            with self.subTest(layout=layout),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                source=self.fixture(root,layout=layout)
                destination=root/(".ai-toolkit/memory/DECISIONS.md" if layout=="central" else "memory/DECISIONS.md")
                destination.parent.mkdir(parents=True)
                destination.write_bytes(b"# Original note\r\n")
                before=destination.read_bytes()
                plan=imp.run(root,source.name,"DECISIONS")
                self.assertEqual(plan["status"],"preview")
                self.assertNotIn("Use the existing",json.dumps(plan))
                self.assertEqual(destination.read_bytes(),before)
                with self.assertRaises(ValueError):imp.run(root,source.name,"DECISIONS",True)
                source.write_text("Changed note")
                with self.assertRaises(ValueError):imp.run(root,source.name,"DECISIONS",True,plan["sha256"])
                source.write_text("Use the existing test fixture.\n")
                destination.write_bytes(before+b"New content\n")
                with self.assertRaises(ValueError):imp.run(root,source.name,"DECISIONS",True,plan["sha256"])
                destination.write_bytes(before)
                self.assertEqual(imp.run(root,source.name,"DECISIONS",True,plan["sha256"])["status"],"imported")
                self.assertTrue(destination.read_bytes().startswith(before))
                self.assertIn(b"Use the existing test fixture.",destination.read_bytes())
                self.assertEqual(source.read_text(),"Use the existing test fixture.\n")
                self.assertEqual(imp.run(root,source.name,"PROJECT")["duplicate_notes"],["DECISIONS"])

    def test_refuses_paths_links_secrets_and_oversized_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=self.fixture(root)
            for name in ("../reviewed.md","/tmp/reviewed.md","sub/reviewed.md"):
                with self.assertRaises(ValueError):imp.run(root,name,"PROJECT")
            link=source.with_name("link.md")
            link.symlink_to(source)
            with self.assertRaises(ValueError):imp.run(root,link.name,"PROJECT")
            link.unlink()
            os.link(source,link)
            with self.assertRaises(ValueError):imp.run(root,source.name,"PROJECT")
            link.unlink()
            for value in ("password: fixture-value","x"*(imp.MAX_SOURCE+1)):
                source.write_text(value)
                with self.assertRaises(ValueError):imp.run(root,source.name,"PROJECT")
            self.assertFalse((root/".ai-toolkit/memory").exists())

    def test_disabled_and_cli_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=self.fixture(root,mode="native")
            with self.assertRaises(ValueError):imp.run(root,source.name,"PROJECT")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=self.fixture(root)
            args=[sys.executable,str(ROOT/"runtime/cli.py"),"--project",str(root),"memory-import",source.name,"--note","PROJECT"]
            p=subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            plan=json.loads(p.stdout)
            p=subprocess.run(args+["--apply","--confirm-sha",plan["sha256"]],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertEqual(json.loads(p.stdout)["status"],"imported")
