import tempfile,unittest,sys,subprocess
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import languages,infra_tools,quality_runner,workspace
from common import git

class InfraSupportTests(unittest.TestCase):
    def test_infrastructure_only_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"Dockerfile").write_text("FROM scratch\n")
            (root/"main.tf").write_text("terraform {}\n")
            self.assertEqual(languages.detect(root),["docker","terraform"])
    def test_read_only_plans(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"Dockerfile").write_text("FROM scratch\n")
            (root/"compose.yml").write_text("services: {}\n")
            (root/"main.tf").write_text("terraform {}\n")
            with patch("infra_tools.shutil.which",side_effect=lambda n:"/fake/"+n):
                plan=quality_runner.plan(root,list(infra_tools.CHECKS))
                self.assertEqual(plan[2]["command"],["/fake/terraform","fmt","-check","-recursive"])
                self.assertEqual(plan[3]["command"],["/fake/terraform","validate","-no-color"])
                self.assertEqual(plan[1]["command"][-2:],["config","--quiet"])
            workspace.allowed_paths(root,["Dockerfile","main.tf","compose.yml"])
            with self.assertRaises(ValueError):workspace.allowed_paths(root,["secret.tfvars"])
            with self.assertRaises(ValueError):workspace.allowed_paths(root,["terraform.tfstate"])
    def test_inventory_excludes_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            subprocess.run(["git","init","-q",str(root)],check=True)
            (root/"main.tf").write_text("terraform {}\n")
            (root/"terraform.tfstate").write_text("{}")
            git(root,"add","main.tf","terraform.tfstate")
            self.assertEqual(infra_tools.inventory(root)["files"],["main.tf"])
