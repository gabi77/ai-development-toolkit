"""Central layout end-to-end installation and explicit component selection."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import layout, memory, session_capture, configure, skill_inventory, skill_security, automation, dashboard

class ModularLayoutTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
    def tool(self,mode,*args):
        return subprocess.run([sys.executable,str(ROOT/"scripts"/(mode+".py")),str(self.root),*args],capture_output=True,text=True)
    def cli(self,*args):
        return subprocess.run([sys.executable,str(self.root/".ai-toolkit/runtime/cli.py"),"--project",str(self.root),*args],capture_output=True,text=True)
    def apply(self,*args):
        p=self.tool("install","--layout","central",*args,"--apply")
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
    def test_compact_install_preview_preserves_application_paths(self):
        (self.root/"templates").mkdir()
        (self.root/"templates/page.php").write_text("<?php echo 1;")
        (self.root/"CLAUDE.md").write_text("# Application documentation\n")
        (self.root/"AGENTS.md").write_text("# Application constraints\n")
        args=("--layout","central","--engines","claude","--agents","reviewer,security-auditor,performance-auditor",
              "--skills","project-discovery,unit-testing","--components","none")
        p=self.tool("install",*args)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertFalse((self.root/".ai-toolkit").exists())
        self.assertEqual((self.root/"CLAUDE.md").read_text(),"# Application documentation\n")
        p=self.tool("install",*args,"--apply")
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertEqual(sorted(x.name for x in (self.root/"templates").iterdir()),["page.php"])
        for name in ("agents","skills","standards","profiles","workflows","memory","hooks","integrations",".agents",".codex"):
            self.assertFalse((self.root/name).exists(),name)
        self.assertTrue((self.root/"AGENTS.md").read_text().startswith("# Application constraints\n"))
        self.assertEqual((self.root/"AGENTS.md").read_text().count("@.ai-toolkit/AGENTS.md"),1)
        self.assertEqual((self.root/"CLAUDE.md").read_text().count("@AGENTS.md"),1)
        central=self.root/".ai-toolkit"
        self.assertTrue((central/"standards/php.md").exists())
        self.assertIn(".ai-toolkit/standards/php.md",(central/"profile.md").read_text())
        self.assertIn(".ai-toolkit/agents/reviewer.md",(self.root/".claude/agents/reviewer.md").read_text())
        self.assertEqual(len(list((self.root/".claude/agents").glob("*.md"))),3)
        self.assertEqual(len(list((central/"skills").glob("*/SKILL.md"))),2)
        self.assertFalse((central/"memory").exists())
        self.assertFalse((central/"templates").exists())
        self.assertFalse((central/"hooks").exists())
        self.assertFalse((self.root/".claude/settings.local.json").exists())
        self.assertFalse((self.root/".mcp.json").exists())
        self.assertEqual(self.tool("doctor").returncode,0)
        self.assertEqual(self.tool("update","--apply").returncode,0)
        p=self.cli("installation-status")
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        status=json.loads(p.stdout)
        self.assertEqual(status["layout"],"central")
        self.assertEqual(len(status["agents"]),3)
        self.assertEqual(status["components"],[])
    def test_selected_central_skills_and_audit_scope(self):
        self.apply("--engines","claude,codex","--skills","project-memory,task-planning")
        canonical=self.root/".ai-toolkit/skills/project-memory/SKILL.md"
        raw=canonical.read_bytes()
        self.assertIn(b".ai-toolkit/memory/PROJECT.md",raw)
        self.assertEqual((self.root/".claude/skills/project-memory/SKILL.md").read_bytes(),raw)
        self.assertEqual((self.root/".agents/skills/project-memory/SKILL.md").read_bytes(),raw)
        canonical_files,copies,names=skill_security.collection(self.root)
        self.assertEqual(names,["project-memory","task-planning"])
        self.assertEqual(set(copies),{".ai-toolkit/skills",".claude/skills",".agents/skills"})
        self.assertTrue(skill_inventory.report(self.root)["passed"])
        self.assertEqual(skill_security.scan(self.root)["scope"],"selected toolkit skills only")
        (self.root/".claude/skills/project-memory/.unexpected").write_text("unmanaged")
        with self.assertRaises(ValueError):skill_security.collection(self.root)
        self.assertEqual(len(skill_security.collection(ROOT,True)[2]),18)
    def test_memory_module_uses_central_notes_and_preserves_updates(self):
        self.apply("--components","memory","--agents","none","--skills","none")
        memory.append(self.root,"PROJECT","Local architecture note")
        candidate=session_capture.submit(self.root,"DECISIONS","Reviewed choice")
        session_capture.decide(self.root,candidate["id"],True)
        path=self.root/".ai-toolkit/memory/PROJECT.md"
        self.assertIn("Local architecture note",path.read_text())
        self.assertIn("Reviewed choice",(self.root/".ai-toolkit/memory/DECISIONS.md").read_text())
        self.assertFalse((self.root/"memory").exists())
        self.assertTrue(memory.search(self.root,"architecture"))
        self.assertEqual(self.tool("update","--apply").returncode,0)
        self.assertIn("Local architecture note",path.read_text())
        self.assertEqual(self.cli("dashboard-html").returncode,0)
        self.assertIn("central",(self.root/".ai-toolkit/state/dashboard.html").read_text())
    def test_disabled_modules_and_roles_do_not_execute_or_recreate(self):
        self.apply("--components","none","--agents","reviewer","--skills","none")
        for command in (("memory-index",),("resume",),("memory-add","PROJECT","test"),("session-submit","PROJECT","test"),("session-hook",),("hook",)):
            result=self.cli(*command)
            self.assertNotEqual(result.returncode,0,command)
        self.assertFalse((self.root/".ai-toolkit/memory").exists())
        self.assertFalse((self.root/"memory").exists())
        self.assertFalse((self.root/".ai-toolkit/state/session-candidates.json").exists())
        (self.root/"brief.md").write_text("Synthetic review")
        plan=automation.run(self.root,"brief.md","claude")
        self.assertIn("planner",plan["missing_roles"])
        with patch("automation.invoke") as invoke:
            with self.assertRaises(ValueError):automation.run(self.root,"brief.md","claude",True,expected=plan["sha256"])
            invoke.assert_not_called()
    def test_hook_preview_resolves_central_file(self):
        self.apply("--components","hooks","--agents","none","--skills","none")
        subprocess.run(["git","init","-q",str(self.root)],check=True)
        result=configure.hook(self.root)
        self.assertFalse(result["applied"])
        self.assertFalse((self.root/".git/hooks/pre-commit").exists())
        configure.hook(self.root,True)
        self.assertIn(".ai-toolkit/hooks/check.py",(self.root/".git/hooks/pre-commit").read_text())
        self.assertFalse((self.root/"hooks").exists())
    def test_layout_switch_refused_without_writes(self):
        p=self.tool("install","--apply")
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        before=(self.root/layout.MANIFEST).read_bytes()
        for args in (("--layout","central"),("--layout","central","--apply","--force")):
            p=self.tool("update",*args)
            self.assertEqual(p.returncode,2,p.stdout+p.stderr)
        self.assertEqual((self.root/layout.MANIFEST).read_bytes(),before)
        self.assertTrue((self.root/"agents/reviewer.md").exists())
        self.assertFalse((self.root/".ai-toolkit/agents").exists())
    def test_deselection_requires_review_and_existing_files_untouched(self):
        self.apply("--agents","reviewer","--components","templates","--skills","none")
        original=(self.root/".claude/agents/reviewer.md").read_bytes()
        before=(self.root/layout.MANIFEST).read_bytes()
        p=self.tool("update","--agents","none","--components","none","--apply","--force")
        self.assertEqual(p.returncode,2,p.stdout+p.stderr)
        self.assertIn("REVIEW REQUIRED",p.stdout)
        self.assertEqual((self.root/".claude/agents/reviewer.md").read_bytes(),original)
        self.assertEqual((self.root/layout.MANIFEST).read_bytes(),before)
    def test_central_payload_optional_audit_has_same_mirrors(self):
        sys.path.insert(0,str(ROOT/"scripts"))
        import toolkit
        payload=toolkit.payload(["php-core"],[],["claude"],["project-memory"],["reviewer"],["memory"],"central")
        with patch("skill_security.run_snapshot",return_value={"passed":True}) as run:
            report=skill_security.audit_payload(payload)
            self.assertTrue(report["passed"])
            self.assertEqual(run.call_args.args[1],["project-memory"])
            self.assertEqual(run.call_args.args[0]["project-memory/SKILL.md"],payload[".claude/skills/project-memory/SKILL.md"])
        payload[".claude/skills/project-memory/SKILL.md"]=b"different"
        with self.assertRaises(ValueError):skill_security.audit_payload(payload)
