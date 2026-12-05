import json
from pathlib import Path
import tempfile
import sys
import subprocess
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import common,workspace,quality_runner,catalog,patch_agent,mcp_probe

class V3Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        subprocess.run(["git","init","-q",str(self.root)],check=True)
        common.git(self.root,"config","user.name","Test")
        common.git(self.root,"config","user.email","test@example.invalid")
        (self.root/".gitignore").write_text(".ai-toolkit/state/\n")
        (self.root/"A.php").write_text("<?php\nclass A {}\n")
        common.git(self.root,"add",".")
        common.git(self.root,"commit","-qm","fixture")
        (self.root/"A.php").write_text("<?php\nclass A { public int $n; }\n")
        raw=common.git(self.root,"diff","--","A.php")
        common.git(self.root,"restore","A.php")
        folder=self.root/".ai-toolkit/state"
        folder.mkdir(parents=True)
        (folder/"candidate.patch").write_bytes(raw)
        self.source=".ai-toolkit/state/candidate.patch"

    def test_patch_rollback_and_isolation(self):
        workspace.create(self.root,"demo",apply=True)
        preview=workspace.apply_patch(self.root,"demo",self.source)
        with self.assertRaises(ValueError):workspace.apply_patch(self.root,"demo",self.source,True,"bad")
        workspace.apply_patch(self.root,"demo",self.source,True,preview["sha256"])
        tree=workspace.tree_path(self.root,"demo")
        self.assertIn("public int", (tree/"A.php").read_text())
        self.assertNotIn("public int",(self.root/"A.php").read_text())
        with self.assertRaises(ValueError):workspace.commit(self.root,"demo","change",True)
        workspace.rollback(self.root,"demo",True)
        self.assertTrue(workspace.clean(tree))
        self.assertEqual(workspace.remove(self.root,"demo",True)["status"],"removed")

    def test_quality_gate_commit(self):
        workspace.create(self.root,"gate",apply=True)
        p=workspace.apply_patch(self.root,"gate",self.source)
        workspace.apply_patch(self.root,"gate",self.source,True,p["sha256"])
        with patch("quality_runner.run",return_value={"passed":False}):
            workspace.gate(self.root,"gate",["lint"],True)
        with self.assertRaises(ValueError):workspace.commit(self.root,"gate","change",True)
        with patch("quality_runner.run",return_value={"passed":True}):
            workspace.gate(self.root,"gate",["lint"],True)
        result=workspace.commit(self.root,"gate","change",True)
        self.assertEqual(result["status"],"committed")
        self.assertNotEqual(result["base"],result["commit"])
        workspace.remove(self.root,"gate",True)

    def test_protected_paths(self):
        with self.assertRaises(ValueError):workspace.allowed_paths(self.root,[".github/x.md"])
        with self.assertRaises(ValueError):workspace.allowed_paths(self.root,["../A.php"])
        with self.assertRaises(ValueError):workspace.allowed_paths(self.root,["config.env"])

    def test_quality_preview_and_missing(self):
        result=quality_runner.run(self.root,["phpunit"])
        self.assertFalse(result["passed"])
        self.assertEqual(result["checks"][0]["status"],"unavailable")
        result=quality_runner.run(self.root,["phpunit"],True)
        self.assertFalse(result["passed"])
        with self.assertRaises(ValueError):quality_runner.run(self.root,["composer-audit"])

    def test_catalogue(self):
        with self.assertRaises(ValueError):catalog.lock(self.root,"playwright","latest",True)
        catalog.lock(self.root,"playwright","1.2.3",True)
        self.assertEqual(catalog.listing(self.root)["locks"]["playwright"]["version"],"1.2.3")
        self.assertFalse(catalog.listing(self.root)["locks"]["playwright"]["verified"])

    def test_patch_proposal_preview(self):
        (self.root/"brief.md").write_text("Change A.php")
        r=patch_agent.propose(self.root,"brief.md","claude")
        with self.assertRaises(ValueError):patch_agent.propose(self.root,"brief.md","claude",True,"invalid")
        with patch("patch_agent.invoke",return_value={"status":"ok","report":"NEEDS_CONTEXT"}):
            self.assertEqual(patch_agent.propose(self.root,"brief.md","claude",True,r["sha256"])["status"],"needs-review")

    def test_mcp_no_network_by_default(self):
        self.assertEqual(mcp_probe.probe()["status"],"preview")

if __name__=="__main__":unittest.main()
