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
                preview=self.invoke(root,"update.py","--memory-mode","native","--prune-unused-memory")
                self.assertEqual(self.summary(preview)["templates_planned"],7)
                self.assertEqual(self.summary(preview)["notes_preserved"],1)
                self.assertFalse(any(line.startswith("PRUNED ") for line in preview.stdout.splitlines()))
                self.assertEqual(self.manifest(root),before)
                self.assertTrue((notes/"DECISIONS.md").is_file())
                applied=self.invoke(root,"update.py","--memory-mode","native","--prune-unused-memory","--apply")
                self.assertEqual(self.summary(applied)["templates_removed"],7)
                self.assertEqual(self.summary(applied)["notes_preserved"],1)
                self.assertTrue(notes.is_dir())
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

    def summary(self,result):
        lines=[line for line in result.stdout.splitlines() if line.startswith("MEMORY SUMMARY: ")]
        self.assertEqual(len(lines),1,result.stdout)
        return json.loads(lines[0].split(": ",1)[1])

    def test_prune_reports_exclusive_status_and_removes_empty_directories(self):
        for mode in ("central","legacy"):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                self.invoke(root,"install.py","--layout",mode,"--engines","claude","--memory-mode","shared","--apply")
                notes=root/(".ai-toolkit/memory" if mode=="central" else "memory")
                skill=root/(".ai-toolkit/skills/project-memory" if mode=="central" else "skills/project-memory")
                native_mirror=root/".claude/skills/project-memory"
                before=self.manifest(root)
                args=("update.py","--memory-mode","native","--prune-unused-memory")
                preview=self.invoke(root,*args)
                expected={p for p in before["files"] if p in memory_policy.note_paths(mode)|memory_policy.skill_paths(mode)}
                self.assertEqual(len(expected),10)
                lines=preview.stdout.splitlines()
                self.assertEqual({line.removeprefix("PRUNE PLANNED ") for line in lines if line.startswith("PRUNE PLANNED ")},expected)
                for rel in expected:
                    self.assertFalse(any(line.startswith("RETAIN") and rel in line for line in lines))
                    self.assertTrue((root/rel).is_file())
                self.assertFalse(any(line.startswith(("PRUNED ","REMOVED EMPTY DIRECTORY ")) for line in lines))
                self.assertEqual(self.summary(preview),{"status":"preview","mode":"native","templates_planned":8,"skill_files_planned":2,"notes_preserved":0,"empty_directories_removed":0})
                self.assertEqual(self.manifest(root),before)
                applied=self.invoke(root,*args,"--apply")
                lines=applied.stdout.splitlines()
                self.assertEqual({line.removeprefix("PRUNED ") for line in lines if line.startswith("PRUNED ")},expected)
                self.assertFalse(any(line.startswith("RETAIN") and any(rel in line for rel in expected) for line in lines))
                self.assertEqual(self.summary(applied),{"status":"applied","mode":"native","templates_removed":8,"skill_files_removed":2,"notes_preserved":0,"empty_directories_removed":3})
                for folder in (notes,skill,native_mirror):
                    self.assertFalse(folder.exists())
                self.assertTrue((root/".ai-toolkit/state").is_dir())
                self.assertTrue((root/".claude/skills").is_dir())
                repeated=self.invoke(root,*args,"--apply")
                self.assertEqual(self.summary(repeated)["templates_removed"],0)
                self.assertEqual(self.summary(repeated)["empty_directories_removed"],0)

    def test_prune_keeps_unmanaged_files_and_subdirectories(self):
        for mode in ("central","legacy"):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                self.invoke(root,"install.py","--layout",mode,"--engines","claude","--memory-mode","shared","--apply")
                notes=root/(".ai-toolkit/memory" if mode=="central" else "memory")
                extra=notes/"personal.md"
                extra.write_text("Unmanaged note")
                (notes/"private").mkdir()
                applied=self.invoke(root,"update.py","--memory-mode","native","--prune-unused-memory","--apply")
                self.assertEqual(extra.read_text(),"Unmanaged note")
                self.assertTrue((notes/"private").is_dir())
                self.assertIn("KEEP DIRECTORY "+notes.relative_to(root).as_posix(),applied.stdout)
                self.assertEqual(self.summary(applied)["empty_directories_removed"],2)

    def test_blocked_apply_does_not_report_successful_pruning(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.invoke(root,"install.py","--engines","claude","--memory-mode","shared","--apply")
            skill=root/"skills/project-memory/SKILL.md"
            skill.write_text(skill.read_text()+"\nCustom guidance")
            before=self.manifest(root)
            result=self.invoke(root,"update.py","--memory-mode","native","--prune-unused-memory","--apply",ok=False)
            self.assertIn("PRUNE PLANNED",result.stdout)
            self.assertFalse(any(line.startswith(("PRUNED ","REMOVED EMPTY DIRECTORY ","MEMORY SUMMARY: ")) for line in result.stdout.splitlines()))
            self.assertEqual(self.manifest(root),before)
            self.assertTrue((root/"memory/PROJECT.md").is_file())
