import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import memory_policy

class MemoryPolicyTests(unittest.TestCase):
    def invoke(self,root,script,*args,ok=True):
        p=subprocess.run([sys.executable,str(ROOT/"scripts"/script),str(root),*args],capture_output=True,text=True)
        self.assertEqual(p.returncode==0,ok,p.stdout+p.stderr)
        return p
    def manifest(self,root):
        return json.loads((root/".ai-toolkit/manifest.json").read_text())
    def test_native_install_and_incremental_components(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.invoke(root,"install.py","--layout","central","--engines","claude","--memory-mode","native","--apply")
            data=self.manifest(root)
            self.assertEqual(data["memory_mode"],"native")
            self.assertEqual(data["components"],["templates","hooks"])
            self.assertNotIn("project-memory",data["skills"])
            self.assertFalse((root/".ai-toolkit/memory").exists())
            self.invoke(root,"update.py","--enable-components","memory","--apply")
            self.assertEqual(self.manifest(root)["components"],["memory","templates","hooks"])
            self.assertEqual(self.manifest(root)["memory_mode"],"shared")
            self.invoke(root,"update.py","--memory-mode","hybrid","--apply")
            self.assertEqual(self.manifest(root)["memory_mode"],"hybrid")
    def test_prune_preserves_custom_notes_and_preview(self):
        for mode in ("central","legacy"):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                self.invoke(root,"install.py","--layout",mode,"--engines","claude,codex","--memory-mode","shared","--apply")
                notes=root/(".ai-toolkit/memory" if mode=="central" else "memory")
                custom=notes/"PROJECT.md"
                custom.write_text("# Project-specific note")
                before=self.manifest(root)
                self.invoke(root,"update.py","--memory-mode","native","--prune-unused-memory")
                self.assertEqual(self.manifest(root),before)
                self.assertTrue((notes/"DECISIONS.md").is_file())
                self.invoke(root,"update.py","--memory-mode","native","--prune-unused-memory","--apply")
                self.assertEqual(custom.read_text(),"# Project-specific note")
                self.assertFalse((notes/"DECISIONS.md").exists())
                self.assertNotIn("project-memory",self.manifest(root)["skills"])
                self.assertEqual(self.manifest(root)["components"],["templates","hooks"])
                self.invoke(root,"update.py","--memory-mode","shared","--skills","all","--apply")
                self.assertEqual(custom.read_text(),"# Project-specific note")
                self.assertIn("project-memory",self.manifest(root)["skills"])
    def test_custom_skill_refuses_prune_and_conflicting_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.invoke(root,"install.py","--engines","claude","--memory-mode","shared","--apply")
            skill=root/"skills/project-memory/SKILL.md"
            skill.write_text(skill.read_text()+"\nCustom guidance")
            before=self.manifest(root)
            self.invoke(root,"update.py","--memory-mode","native","--prune-unused-memory","--apply",ok=False)
            self.assertEqual(self.manifest(root),before)
            self.assertTrue((root/"memory/PROJECT.md").exists())
            self.invoke(root,"update.py","--memory-mode","native","--enable-components","memory","--apply",ok=False)

    def test_existing_hook_inactive_and_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.invoke(root,"install.py","--layout","central","--memory-mode","native","--apply")
            status=subprocess.run([sys.executable,str(root/".ai-toolkit/runtime/cli.py"),"--project",str(root),"installation-status"],capture_output=True,text=True)
            self.assertEqual(status.returncode,0,status.stdout+status.stderr)
            self.assertEqual(json.loads(status.stdout)["memory"]["mode"],"native")
            hook=subprocess.run([sys.executable,str(root/".ai-toolkit/runtime/session_start.py")],capture_output=True,text=True)
            self.assertEqual(hook.returncode,0,hook.stderr)
            self.assertEqual(hook.stdout,"")
    def test_prune_does_not_remove_skill_with_extra_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.invoke(root,"install.py","--memory-mode","shared","--apply")
            extra=root/"skills/project-memory/custom.md"
            extra.write_text("custom")
            self.invoke(root,"update.py","--memory-mode","native","--prune-unused-memory","--apply",ok=False)
            self.assertEqual(extra.read_text(),"custom")
            self.assertTrue((root/"skills/project-memory/SKILL.md").exists())
