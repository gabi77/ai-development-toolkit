import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import environments,version_constraints as vc,quality_runner,quality_selection,python_tools
from common import git

class AdaptiveTests(unittest.TestCase):
    def test_constraint_subset_and_ambiguity(self):
        for family,expr,v,result in (
            ("php","^8.4","8.5.1","matches"),
            ("php","^8.4","9.0.0","mismatch"),
            ("php","^8.3 || ^9.0","8.5.1","unresolved"),
            ("python",">=3.10,<3.14","3.13.2","matches"),
            ("python",">=3.10,<3.14","3.14.0","mismatch"),
            ("node","20","20.19.0","matches"),
            ("node",">=20 <24","24.0.0","mismatch"),
            ("typescript","~5.7.0","5.8.0","mismatch"),
            ("terraform","~>1.5.0","1.6.0","mismatch"),
            ("python","~=3.10.1","3.11.0","mismatch"),
            ("node",">=20 - 24","22.0.0","unresolved")):
            with self.subTest(family=family,expr=expr,v=v):
                self.assertEqual(vc.evaluate(expr,v,family),result)
        self.assertEqual(vc.minimum(">=3.9,<4","python"),"3.9.0")

    def test_php_observed_vs_platform_and_locked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"composer.json").write_text(json.dumps({"require":{"php":"^8.4"},"config":{"platform":{"php":"8.4.0"}}}))
            (root/"composer.lock").write_text(json.dumps({"packages":[{"name":"magento/product-community-edition","version":"2.4.8","require":{"php":"~8.4.0"}}]}))
            (root/".php-version").write_text("8.4\n")
            with patch("environments.probe",return_value="8.5.1"):
                row=environments.inspect(root,["php"])["languages"]["php"]
                self.assertEqual(row["runtime"],"8.5.1")
                self.assertEqual(row["composer_platform"],"8.4.0")
                self.assertEqual(row["minimum_candidate"],"8.4.0")
                self.assertTrue(any("platform differs" in w for w in row["warnings"]))
                report=environments.compatibility(root,"php","8.5")
                self.assertEqual(report["candidate"]["status"],"conflict")
                self.assertFalse(report["compatibility_verified"])
                self.assertIn("composer-platform",quality_selection.recommend(root)["checks"])

    def test_python_grammar_lower_bound(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            subprocess.run(["git","init","-q",str(root)],check=True)
            (root/"pyproject.toml").write_text('[project]\nrequires-python=">=3.9"\n')
            (root/"app.py").write_text("match 1:\n    case 1: pass\n")
            git(root,"add","app.py","pyproject.toml")
            r=quality_runner.run(root,["python-syntax"],True)
            self.assertFalse(r["passed"])
            self.assertEqual(r["checks"][0]["report"]["grammar_target"],"3.9")
            self.assertTrue(r["checks"][0]["report"]["failed"])

    def test_known_node_mismatch_blocks_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"package.json").write_text('{"engines":{"node":">=22"}}')
            with patch("environments.probe",return_value="20.0.0"),patch("quality_runner.js_tools.command",return_value=["node","--check"]),patch("quality_runner.js_tools.syntax") as run:
                r=quality_runner.run(root,["node-syntax"],True)
                self.assertFalse(r["passed"])
                self.assertEqual(r["checks"][0]["status"],"blocked-version-mismatch")
                run.assert_not_called()

    def test_typescript_config_and_terraform_hints(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"package.json").write_text('{"devDependencies":{"typescript":"^5.6.0"}}')
            (root/"tsconfig.json").write_text('{"compilerOptions":{"target":"ES2022","module":"NodeNext"}}')
            d=root/"node_modules/typescript";d.mkdir(parents=True)
            (d/"package.json").write_text('{"version":"5.7.0"}')
            (root/"main.tf").write_text('terraform {\n required_version = "~> 1.8"\n}\n')
            (root/"Dockerfile").write_text("FROM php:8.4-cli\n")
            (root/"bitbucket-pipelines.yml").write_text("node-version: '22'\n")
            with patch("environments.probe",return_value="1.8.2"):
                r=environments.inspect(root,["typescript","terraform","docker"])
            self.assertEqual(r["languages"]["typescript"]["target"],"ES2022")
            self.assertEqual(r["languages"]["typescript"]["runtime"],"5.7.0")
            self.assertEqual(r["languages"]["terraform"]["required_version_hints"],{"main.tf":["~> 1.8"]})
            self.assertEqual(r["languages"]["docker"]["base_image_hints"],["php:8.4-cli"])
            self.assertTrue(r["ci_hints"])
            self.assertFalse(r["compatibility_verified"])

    def test_unknown_constraint_not_certified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"composer.json").write_text('{"require":{"php":"^8.4 || ^9.0"}}')
            with patch("environments.probe",return_value="8.5.1"):
                r=environments.compatibility(root,"php","8.5")
            self.assertEqual(r["candidate"]["status"],"unresolved")
            self.assertFalse(r["candidate"]["tested"])
