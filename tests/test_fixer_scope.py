import subprocess
import sys
import tempfile
import unittest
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
