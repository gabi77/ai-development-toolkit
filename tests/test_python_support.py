import tempfile,unittest,sys,subprocess
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import languages,python_tools,quality_runner,workspace
from common import git

class PythonSupportTests(unittest.TestCase):
    def test_framework_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"pyproject.toml").write_text('[project]\ndependencies=["Django>=5","fastapi[standard]"]\n')
            (root/"requirements.txt").write_text("Flask==3.1.0\n")
            self.assertEqual(languages.detect(root),["python-core","django","fastapi","flask"])
    def test_real_ast_and_syntax_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            subprocess.run(["git","init","-q",str(root)],check=True)
            p=root/"app.py";p.write_text("import json\nclass A: pass\n")
            git(root,"add","app.py")
            self.assertEqual(python_tools.scan(root)["files"][0]["types"],["A"])
            self.assertTrue(quality_runner.run(root,["python-syntax"],True)["passed"])
            p.write_text("def broken(:\n")
            self.assertFalse(quality_runner.run(root,["python-syntax"],True)["passed"])
            workspace.allowed_paths(root,["app.py"])
    def test_audit_explicit_network(self):
        with self.assertRaises(ValueError):python_tools.command("pip-audit")
