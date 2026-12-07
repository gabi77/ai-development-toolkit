"""Regression tests for plain PHP and framework-specific guidance."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import languages
import environments
import quality_runner

class PhpGuidanceTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
    def composer(self,requires,dev=None,lock=None):
        (self.root/"composer.json").write_text(json.dumps({"require":requires,"require-dev":dev or {}}))
        if lock is not None:
            (self.root/"composer.lock").write_text(json.dumps(lock))
    def test_components_and_dev_framework_not_full_framework(self):
        self.composer({"php":">=8.2","symfony/console":"^7.0","magento/framework":"^103.0","twig/twig":"^3.0"},
                      {"symfony/framework-bundle":"^7.0"})
        self.assertEqual(languages.detect(self.root),["php-core"])
        row=languages.php_profile_context(self.root)
        self.assertEqual(row["framework_status"],"no-supported-framework-detected")
        self.assertEqual(row["frameworks"],{})
        self.assertIn("symfony/console",row["components"])
        self.assertIn("magento/framework",row["components"])
        self.assertIn("symfony/framework-bundle",row["development_framework_hints"])
        self.assertEqual(row["standards"],["standards/common.md","standards/php.md"])
    def test_supported_frameworks_are_independent(self):
        for name,package in (("symfony","symfony/framework-bundle"),
                             ("magento","magento/product-community-edition"),
                             ("laravel","laravel/framework")):
            with self.subTest(name=name):
                self.composer({"php":">=8.4",package:"*"})
                self.assertEqual(languages.detect(self.root),["php-core",name])
                row=languages.php_profile_context(self.root)
                self.assertEqual(list(row["frameworks"]),[name])
                self.assertEqual(row["standards"],["standards/common.md","standards/php.md","standards/"+name+".md"])
    def test_plain_php_with_docker_and_no_composer(self):
        (self.root/"public").mkdir()
        (self.root/"public/index.php").write_text("<?php echo 1;")
        (self.root/"compose.yaml").write_text("services: {}\n")
        self.assertEqual(languages.detect(self.root),["php-core","docker"])
    def test_tracked_php_in_nested_folder(self):
        subprocess.run(["git","init","-q",str(self.root)],check=True)
        (self.root/"nested/code").mkdir(parents=True)
        (self.root/"nested/code/test.php").write_text("<?php")
        subprocess.run(["git","-C",str(self.root),"add","nested/code/test.php"],check=True)
        (self.root/"package.json").write_text("{}")
        self.assertEqual(languages.detect(self.root),["php-core","javascript-core"])
    def test_minimum_and_newer_runtime_are_not_a_conflict(self):
        self.composer({"php":">=8.2"})
        with patch("environments.probe",return_value="8.5.1"):
            row=environments.inspect(self.root,["php"])["languages"]["php"]
        self.assertEqual(row["runtime"],"8.5.1")
        self.assertEqual(row["minimum_candidate"],"8.2.0")
        self.assertEqual(row["status"],"observed")
        self.assertFalse(row["minimum_coverage_verified"])
        self.assertEqual(row["constraint_results"]["composer.json require.php"],"matches")
    def test_locked_framework_and_tool_constraints(self):
        self.composer({"php":">=8.2","symfony/framework-bundle":"^7.0"},
                      {"phpstan/phpstan":"^2.0"},
                      {"packages":[{"name":"symfony/framework-bundle","version":"7.2.0","require":{"php":">=8.2"}}],
                       "packages-dev":[{"name":"phpstan/phpstan","version":"2.1.0","require":{"php":"~8.4.0"}}]})
        with patch("environments.probe",return_value="8.5.1"):
            env=environments.inspect(self.root,["php"])
            result=quality_runner.plan(self.root,["phpstan","lint"],environment=env)
        row=env["languages"]["php"]
        self.assertEqual(row["profile_context"]["frameworks"]["symfony"][0]["locked"]["version"],"7.2.0")
        self.assertEqual(row["locked_php_results"]["phpstan/phpstan"],"mismatch")
        self.assertEqual(result[0]["status"],"blocked-tool-version-mismatch")
        self.assertNotEqual(result[1]["status"],"blocked-tool-version-mismatch")
    def test_install_profile_routes_only_applicable_standards(self):
        self.composer({"php":">=8.2","symfony/console":"^7.0"})
        p=subprocess.run([sys.executable,str(ROOT/"scripts/install.py"),str(self.root),"--profile","auto","--engines","claude","--apply"],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        profile=(self.root/".ai-toolkit/profile.md").read_text()
        self.assertIn("standards/php.md",profile)
        self.assertNotIn("standards/symfony.md",profile)
        self.assertNotIn("standards/magento.md",profile)
        self.assertNotIn("standards/laravel.md",profile)
        self.assertFalse((self.root/"profiles/symfony.md").exists())
    def test_root_instructions_and_native_agent_routing(self):
        root=(ROOT/"AGENTS.md").read_text()
        self.assertLessEqual(len(root.splitlines()),30)
        self.assertNotIn("Doctrine",root)
        self.assertNotIn("php-symfony.md",root)
        for directory in (ROOT/".claude/agents",ROOT/".codex/agents"):
            for path in directory.iterdir():
                self.assertIn("standards/php.md",path.read_text())
                self.assertNotIn("standards/php-symfony.md",path.read_text())
