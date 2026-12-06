import tempfile,unittest,sys,subprocess,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import languages,js_tools,quality_runner,workspace
from common import git

class JsSupportTests(unittest.TestCase):
    def test_framework_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"package.json").write_text(json.dumps({"dependencies":{"next":"1","vue":"3"},"devDependencies":{"typescript":"5"}}))
            self.assertEqual(languages.detect(root),["javascript-core","typescript","vue","react","nextjs"])
    def test_inventory_and_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            subprocess.run(["git","init","-q",str(root)],check=True)
            (root/"app.js").write_text("const x = 1;\n")
            (root/"app.ts").write_text("const x: number = 1;\n")
            git(root,"add","app.js","app.ts")
            self.assertEqual(js_tools.inventory(root)["total"],2)
            workspace.allowed_paths(root,["app.ts","app.js"])
            if shutil.which("node"):
                self.assertTrue(quality_runner.run(root,["node-syntax"],True)["passed"])
                (root/"app.js").write_text("const = ;\n")
                self.assertFalse(quality_runner.run(root,["node-syntax"],True)["passed"])
    def test_no_download_and_explicit_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.assertIsNone(js_tools.command(root,"eslint"))
            with self.assertRaises(ValueError): js_tools.command(root,"npm-audit")
