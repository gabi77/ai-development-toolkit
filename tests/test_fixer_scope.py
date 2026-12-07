import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
import quality_runner

class FixerScopeTests(unittest.TestCase):
    def test_scopes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def git(*args):
                subprocess.run(["git","-C",tmp,*args],check=True,capture_output=True)
            git("init","-q")
            git("config","user.name","Fixture")
            git("config","user.email","fixture@example.invalid")
            for name in ("clean.php","staged.php","dirty.php","deleted.php"):
                (root/name).write_text("<?php echo 1;")
            git("add",".")
            git("commit","-qm","fixture")
            (root/"staged.php").write_text("<?php echo 2;")
            git("add","staged.php")
            (root/"dirty.php").write_text("<?php echo 3;")
            (root/"deleted.php").unlink()
            (root/"new.php").write_text("<?php echo 4;")
            self.assertEqual(quality_runner.fixer_scope(root,"clean")["paths"],["./clean.php"])
            self.assertEqual(quality_runner.fixer_scope(root,"changed")["paths"],["./dirty.php","./new.php","./staged.php"])

    def test_scoped_command_with_explicit_config_local_and_container(self):
        for mode in ("local","docker","compose"):
            for scope in ("clean","changed"):
                with self.subTest(mode=mode,scope=scope), tempfile.TemporaryDirectory() as tmp:
                    root=Path(tmp)
                    (root/".php-cs-fixer.php").write_text("<?php // Finder fixture")
                    (root/".php-cs-fixer.dist.php").write_text("<?php")
                    (root/"src").mkdir()
                    for name in ("src/a.php","outside.php"):
                        (root/name).write_text("<?php")
                    backend={"mode":mode,"status":"ready","workdir":"/app"}
                    cmd=["php","vendor/bin/php-cs-fixer","fix","--dry-run"] if mode=="local" else ["docker","exec","php","php","vendor/bin/php-cs-fixer","fix","--dry-run"]
                    item={"check":"php-cs-fixer","status":"ready","command":cmd}
                    selection={"dirty":["src/a.php","image.png",".ai-toolkit/runtime/cli.py",".php-cs-fixer.php"],"paths":["./src/a.php","./outside.php"]}
                    def response(command):
                        ok="--config=.php-cs-fixer.php" in command and "--path-mode=intersection" in command and command.index("--config=.php-cs-fixer.php")<command.index("--")
                        return subprocess.CompletedProcess(command,0 if ok else 16,b'{"files":[]}' if ok else b"",b"")
                    with patch("quality_runner.php_runtime.select",return_value=backend),patch("quality_runner.environments.inspect",return_value={}),patch("quality_runner.plan",return_value=[item]),patch("quality_runner.fixer_scope",return_value=selection),patch("quality_runner.subprocess.run",side_effect=lambda command,**kw:response(command)) as local,patch("quality_runner.php_runtime.run_tool",side_effect=lambda *a,**kw:response(kw["command_override"])) as container:
                        result=quality_runner.run(root,["php-cs-fixer"],True,scope=scope)
                    self.assertTrue(result["passed"],result)
                    self.assertEqual(result["checks"][0]["modified_files"],["src/a.php"])
                    self.assertEqual(result["checks"][0]["modified_count"],4)
                    self.assertEqual(result["checks"][0]["modified_php_count"],1)
                    self.assertEqual(local.call_count,1 if mode=="local" else 0)
                    self.assertEqual(container.call_count,0 if mode=="local" else 1)

    def test_config_selection_and_missing_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.assertIsNone(quality_runner.fixer_config(root))
            dist=root/".php-cs-fixer.dist.php"
            dist.write_text("<?php")
            self.assertEqual(quality_runner.fixer_config(root),dist.name)
            (root/".php-cs-fixer.php").write_text("<?php")
            self.assertEqual(quality_runner.fixer_config(root),".php-cs-fixer.php")
            self.assertFalse(quality_runner.fixer_source(dist.name))
            self.assertFalse(quality_runner.fixer_source(".php-cs-fixer.php"))
            self.assertFalse(quality_runner.fixer_source(".ai-toolkit/a.php"))
            self.assertTrue(quality_runner.fixer_source("src/a.php"))
            dist.unlink()
            (root/".php-cs-fixer.php").unlink()
            backend={"mode":"local","status":"ready"}
            item={"check":"php-cs-fixer","status":"ready","command":["php","fix","--dry-run"]}
            with patch("quality_runner.php_runtime.select",return_value=backend),patch("quality_runner.environments.inspect",return_value={}),patch("quality_runner.plan",return_value=[item]),patch("quality_runner.fixer_scope",return_value={"dirty":[],"paths":["./src/a.php"]}),patch("quality_runner.subprocess.run") as run:
                result=quality_runner.run(root,["php-cs-fixer"],True,scope="clean")
                self.assertFalse(result["passed"])
                self.assertEqual(result["checks"][0]["status"],"blocked-missing-fixer-config")
                run.assert_not_called()

    def test_version_warning_is_bounded_and_nonblocking(self):
        p=subprocess.CompletedProcess([],0,b'{"files":[]}',b"Warning: PHP version 8.5 exceeds minimum PHP version in composer.json\nprivate fixture")
        result=quality_runner.process_result("php-cs-fixer",p)
        self.assertEqual(result["status"],"passed")
        self.assertEqual(result["warnings"][0]["code"],"php-runtime-compatibility")
        self.assertNotIn("private fixture",json.dumps(result))
