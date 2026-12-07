"""Selective installation, collisions, and strict audit scope regression tests."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import skill_inventory as inventory
import skill_security as security

class SkillInventoryTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
    def run_tool(self,mode,*args):
        return subprocess.run([sys.executable,str(ROOT/"scripts"/(mode+".py")),str(self.root),*args],capture_output=True,text=True)
    def manifest(self):
        return json.loads((self.root/inventory.MANIFEST).read_text())
    def skill(self,prefix,folder,name):
        p=self.root/prefix/folder/"SKILL.md"
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text("---\nname: "+name+"\ndescription: External fixture.\n---\nLocal instructions.\n")
        return p
    def test_external_same_name_in_other_folder_blocks_even_force(self):
        p=self.skill(".claude/skills","other","security-review")
        original=p.read_bytes()
        preview=self.run_tool("install","--engines","claude")
        self.assertEqual(preview.returncode,0,preview.stdout)
        self.assertIn("name-collision",preview.stdout)
        self.assertEqual(self.run_tool("install","--engines","claude","--apply","--force").returncode,2)
        self.assertEqual(p.read_bytes(),original)
        self.assertFalse((self.root/inventory.MANIFEST).exists())
        self.assertFalse((self.root/"AGENTS.md").exists())
    def test_exclusion_preserves_foreign_skill_and_scope(self):
        p=self.skill(".claude/skills","security-review","security-review")
        original=p.read_bytes()
        q=self.run_tool("install","--engines","claude","--exclude-skills","security-review","--apply")
        self.assertEqual(q.returncode,0,q.stdout+q.stderr)
        self.assertEqual(p.read_bytes(),original)
        self.assertNotIn("security-review",self.manifest()["skills"])
        self.assertFalse((self.root/"skills/security-review").exists())
        self.assertFalse((self.root/".agents").exists())
        names=security.collection(self.root)[2]
        self.assertEqual(len(names),17)
        self.assertNotIn("security-review",names)
        self.assertEqual(security.scan(self.root)["scope"],"selected toolkit skills only")
        self.assertFalse(security.scan(self.root)["external_skills_audited"])
        self.assertEqual(self.run_tool("update","--apply").returncode,0)
        self.assertEqual(p.read_bytes(),original)
    def test_allowlist_and_none(self):
        q=self.run_tool("install","--skills","project-discovery,unit-testing","--apply")
        self.assertEqual(q.returncode,0,q.stdout+q.stderr)
        self.assertEqual(security.collection(self.root)[2],["project-discovery","unit-testing"])
        self.assertEqual(len(list((self.root/".agents/skills").glob("*/SKILL.md"))),2)
        self.assertEqual(self.run_tool("update","--skills","none","--apply").returncode,2)
        self.assertTrue((self.root/"skills/unit-testing/SKILL.md").exists())
        self.assertEqual(self.manifest()["skills"],["project-discovery","unit-testing"])
    def test_no_skills_is_explicit_not_successful_audit(self):
        p=self.run_tool("install","--skills","none","--engines","claude","--apply")
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertEqual(self.manifest()["skills"],[])
        self.assertFalse((self.root/"skills").exists())
        self.assertFalse(security.status(self.root)["passed"])
        self.assertFalse(security.status(self.root)["status"]=="passed")
    def test_known_names_and_semantic_hints(self):
        self.skill(".claude/skills","claude-seo","claude-seo")
        r=inventory.report(self.root,known="code-review,security-review")
        self.assertIn("security-review",{x["skill"] for x in r["collisions"]})
        self.assertIn("seo-geo-audit",{x["skill"] for x in r["possible_overlaps"]})
        self.assertIn("cross-review",{x["skill"] for x in r["possible_overlaps"]})
        p=self.run_tool("install","--engines","claude","--exclude-skills","security-review","--known-skill-names","security-review,code-review","--apply")
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertEqual(self.manifest()["known_skill_names"],["security-review","code-review"])
        self.assertIn("cross-review",{x["skill"] for x in inventory.report(self.root)["possible_overlaps"]})
    def test_legacy_command_collision_and_unmanaged_folder(self):
        p=self.root/".claude/commands/unit-testing.md";p.parent.mkdir(parents=True)
        p.write_text("Existing command")
        (self.root/"skills/project-discovery").mkdir(parents=True)
        r=inventory.report(self.root)
        self.assertEqual({x["reason"] for x in r["collisions"]},{"legacy-command-name","occupied-directory-without-manifest"})
        self.assertEqual(self.run_tool("install","--apply").returncode,2)
        self.assertEqual(p.read_text(),"Existing command")
    def test_extra_file_in_selected_managed_skill_blocks_install_and_audit(self):
        p=self.run_tool("install","--skills","unit-testing","--apply")
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        extra=self.root/".claude/skills/unit-testing/.extra"
        extra.write_text("unmanaged")
        self.assertEqual(self.run_tool("update","--force","--apply").returncode,2)
        self.assertEqual(extra.read_text(),"unmanaged")
        with self.assertRaises(ValueError):security.collection(self.root)
    def test_unrelated_native_skill_is_not_audited_and_full_repository_strict(self):
        p=self.run_tool("install","--skills","unit-testing","--apply")
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.skill(".agents/skills","unrelated","unrelated")
        self.assertEqual(security.collection(self.root)[2],["unit-testing"])
        with self.assertRaises(ValueError):security.collection(self.root,require_all=True)
        self.assertEqual(len(security.collection(ROOT,require_all=True)[2]),18)
    def test_inventory_is_read_only_and_refuses_unsafe_names(self):
        self.skill(".claude/skills","foo","'unit-testing'")
        with patch("subprocess.run") as run:
            r=inventory.report(self.root,requested="unit-testing")
            self.assertFalse(r["passed"])
            run.assert_not_called()
        self.assertFalse((self.root/inventory.MANIFEST).exists())
        with self.assertRaises(ValueError):inventory.selection("../bad")
        with self.assertRaises(ValueError):inventory.selection("")
