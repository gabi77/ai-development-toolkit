import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import common, memory, pipeline, inventory, review, configure, quality

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def test_memory_search_resume(self):
        memory.append(self.root,"PROJECT","Redis cache architecture")
        memory.append(self.root,"DECISIONS","Use Redis in staging")
        self.assertEqual(memory.index(self.root),2)
        self.assertEqual(len(memory.search(self.root,"Redis")),2)
        self.assertIn("Redis",memory.resume(self.root,"Redis")["context"])
        self.assertLessEqual(memory.resume(self.root,budget=1000)["characters"],1000)

    def test_pipeline_gates(self):
        pipeline.start(self.root,"New feature")
        with self.assertRaises(ValueError): pipeline.start(self.root,"Other feature")
        pipeline.advance(self.root,"discovery","Verified")
        pipeline.advance(self.root,"planning","Plan exists")
        with self.assertRaises(ValueError): pipeline.advance(self.root,"architecture","Impact checked")
        pipeline.advance(self.root,"architecture","Approved",True)
        self.assertEqual(pipeline.describe(pipeline.status(self.root))["current"],"implementation")

    def test_mcp_no_overwrite(self):
        (self.root/".mcp.json").write_text(json.dumps({"mcpServers":{"existing":{"command":"local"}}}))
        configure.mcp(self.root,"claude","context7",apply=True)
        data=json.loads((self.root/".mcp.json").read_text())
        self.assertIn("existing",data["mcpServers"])
        self.assertIn("context7",data["mcpServers"])
        with self.assertRaises(ValueError): configure.mcp(self.root,"claude","playwright")

    def repo(self):
        subprocess.run(["git","init","-q",str(self.root)],check=True)
        subprocess.run(["git","-C",str(self.root),"config","user.name","Test"],check=True)
        subprocess.run(["git","-C",str(self.root),"config","user.email","test@example.invalid"],check=True)
        (self.root/"A.php").write_text("<?php\nnamespace App;\nuse Other\\Thing;\nclass A {}")
        subprocess.run(["git","-C",str(self.root),"add","A.php"],check=True)
        subprocess.run(["git","-C",str(self.root),"commit","-qm","first"],check=True)
        first=common.git(self.root,"rev-parse","HEAD").decode().strip()
        (self.root/"A.php").write_text("<?php\nnamespace App;\nclass A { public int $n; }")
        subprocess.run(["git","-C",str(self.root),"commit","-qam","second"],check=True)
        return first

    def test_inventory_and_review(self):
        first=self.repo()
        mapped=inventory.map_project(self.root)
        self.assertEqual(mapped["files"][0]["types"],["A"])
        preview=review.run(self.root,first,"HEAD")
        self.assertFalse(preview["executed"])
        self.assertGreater(preview["bytes"],0)
        prepared=review.prepare(self.root,first,"HEAD")
        with patch("review.prepare",return_value=prepared), patch("review.invoke",return_value={"status":"ok","report":"report"}) as runner:
            with self.assertRaises(ValueError):
                review.run(self.root,first,"HEAD",True)
            with self.assertRaises(ValueError):
                review.run(self.root,first,"HEAD",True,expected="stale")
            runner.assert_not_called()
            result=review.run(self.root,first,"HEAD",True,expected=preview["sha256"])
            self.assertEqual(result["providers"]["claude"]["status"],"ok")
            self.assertEqual(result["providers"]["codex"]["status"],"ok")
            self.assertEqual(runner.call_args_list[0].args[2],runner.call_args_list[1].args[2])

    def test_hook_refuses_existing(self):
        self.repo()
        (self.root/"hooks").mkdir()
        (self.root/"hooks/check.py").write_text("pass")
        path=self.root/".git/hooks/pre-commit"
        path.write_text("custom")
        with self.assertRaises(ValueError): configure.hook(self.root,True)
        self.assertEqual(path.read_text(),"custom")

    def test_session_hook_preserves_settings(self):
        (self.root/".claude").mkdir()
        settings=self.root/".claude/settings.local.json"
        settings.write_text(json.dumps({"permissions":{"defaultMode":"plan"},"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"echo existing"}]}]}}))
        (self.root/".ai-toolkit/runtime").mkdir(parents=True)
        (self.root/".ai-toolkit/runtime/session_start.py").write_text("pass")
        configure.session_hook(self.root,True)
        configure.session_hook(self.root,True)
        data=json.loads(settings.read_text())
        self.assertEqual(data["permissions"]["defaultMode"],"plan")
        self.assertEqual(len(data["hooks"]["SessionStart"]),2)

    def test_install_runtime(self):
        result=subprocess.run([sys.executable,str(ROOT/"scripts/install.py"),str(self.root),"--apply"],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        cli=self.root/".ai-toolkit/runtime/cli.py"
        self.assertTrue(cli.is_file())
        result=subprocess.run([sys.executable,str(cli),"--project",str(self.root),"dashboard"],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)["workflow"]["status"],"not-started")

if __name__=="__main__": unittest.main()
