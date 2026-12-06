import tempfile,unittest,sys,subprocess,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import quality_selection,quality_runner,workspace
from common import git

class UnifiedTests(unittest.TestCase):
    def repo(self,root):
        subprocess.run(["git","init","-q",str(root)],check=True)
    def test_auto_python_does_not_run_php(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.repo(root)
            (root/"pyproject.toml").write_text("[project]\nname='fixture'\n[tool.ruff]\n")
            (root/"app.py").write_text("print('hello')\n")
            git(root,"add","app.py","pyproject.toml")
            chosen=quality_selection.recommend(root)["checks"]
            self.assertEqual(chosen,["python-syntax","ruff","ruff-format"])
            self.assertNotIn("lint",chosen)
            self.assertNotIn("pip-audit",chosen)
    def test_hybrid_selects_each_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.repo(root)
            (root/"composer.json").write_text('{"require-dev":{"phpunit/phpunit":"*"}}')
            (root/"package.json").write_text('{"devDependencies":{"typescript":"*","vitest":"*"}}')
            (root/"app.php").write_text("<?php echo 1;\n")
            (root/"app.ts").write_text("const x: number = 1;\n")
            git(root,"add",".")
            chosen=quality_selection.recommend(root)["checks"]
            self.assertEqual(chosen,["lint","phpunit","tsc","vitest"])
    def test_no_metadata_python_detected_from_tracked_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.repo(root)
            (root/"hello.py").write_text("x=1\n")
            git(root,"add","hello.py")
            self.assertEqual(quality_selection.recommend(root)["checks"],["python-syntax"])
            self.assertTrue(quality_runner.run(root,["auto"],True)["passed"])
    def test_protected_agent_instructions(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("AGENTS.md","CLAUDE.md","profiles/python-core.md"):
                with self.assertRaises(ValueError):workspace.allowed_paths(Path(tmp),[name])
    def test_auto_network_audits_never_implicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"composer.json").write_text("{}")
            self.assertEqual(quality_selection.expand(root,["auto","composer-audit"]),["lint","composer-audit"])
            with self.assertRaises(ValueError):quality_runner.plan(root,["auto","composer-audit"])
