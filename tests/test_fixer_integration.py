"""Opt-in real PHP-CS-Fixer integration; CI enables it on PHP 8.5."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
import quality_runner

@unittest.skipUnless(os.environ.get("TOOLKIT_REAL_FIXER")=="1","Real PHP-CS-Fixer integration not requested")
class RealFixerTests(unittest.TestCase):
    def test_scopes_preserve_finder_and_source_bytes(self):
        fixer=shutil.which("php-cs-fixer")
        self.assertIsNotNone(fixer,"Required PHP-CS-Fixer executable missing")
        version=subprocess.check_output([fixer,"--version"],text=True,stderr=subprocess.STDOUT)
        self.assertIn("3.93.0",version)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def git(*args):
                subprocess.run(["git","-C",tmp,*args],check=True,capture_output=True)
            git("init","-q")
            git("config","user.name","Fixture")
            git("config","user.email","fixture@example.invalid")
            (root/"src").mkdir()
            (root/"vendor/bin").mkdir(parents=True)
            # Copy the pinned standalone executable so the actual runtime discovers it.
            shutil.copyfile(fixer,root/"vendor/bin/php-cs-fixer")
            (root/"composer.json").write_text(json.dumps({"require":{"php":">=8.2"}}))
            (root/".php-cs-fixer.php").write_text("<?php\nreturn (new PhpCsFixer\\Config())->setRules(['no_trailing_whitespace' => true])->setFinder(PhpCsFixer\\Finder::create()->in(__DIR__.'/src'));\n")
            paths=("src/clean.php","src/changed.php","outside.php")
            for name in paths:
                (root/name).write_bytes(b"<?php\necho 1;   \n")
            git("add","composer.json",".php-cs-fixer.php",*paths)
            git("commit","-qm","fixture")
            (root/"src/changed.php").write_bytes(b"<?php\necho 2;   \n")
            (root/"outside.php").write_bytes(b"<?php\necho 3;   \n")
            before={name:(root/name).read_bytes() for name in paths}
            for scope,expected in (("clean",{"src/clean.php"}),("changed",{"src/changed.php"}),("all",{"src/clean.php","src/changed.php"})):
                with self.subTest(scope=scope):
                    result=quality_runner.run(root,["php-cs-fixer"],True,scope=scope)
                    check=result["checks"][0]
                    self.assertEqual(check["status"],"failed",result)
                    self.assertEqual(check["exit"],8,result)
                    self.assertEqual({d["file"].removeprefix("./") for d in check["diagnostics"]},expected)
                    self.assertEqual({name:(root/name).read_bytes() for name in paths},before)
