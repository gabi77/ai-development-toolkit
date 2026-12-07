"""Real PHPStan and Compose tests enabled explicitly by CI."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
import quality_runner
import php_runtime

class PhpIntegrationTests(unittest.TestCase):
    def fixture(self,root):
        (root/"src").mkdir()
        (root/"vendor/bin").mkdir(parents=True)
        for name in ("phpstan","php-cs-fixer"):
            tool=shutil.which(name)
            self.assertIsNotNone(tool,name+" unavailable")
            shutil.copyfile(tool,root/"vendor/bin"/name)
        (root/"composer.json").write_text('{"require":{"php":">=8.2"}}')
        (root/"phpstan.neon").write_text("parameters:\n    level: 5\n    paths:\n        - src\n    tmpDir: /tmp/toolkit-phpstan-cache\n")
        (root/".php-cs-fixer.php").write_text("<?php\nreturn (new PhpCsFixer\\Config())->setRules(['no_trailing_whitespace' => true])->setFinder(PhpCsFixer\\Finder::create()->in(__DIR__.'/src'));\n")
        (root/"src/fixture.php").write_bytes(b"<?php\nfunction fixture(): int { return 'wrong'; }   \n")
        (root/"outside.php").write_bytes(b"<?php\necho 1;   \n")
        for args in (("init","-q"),("config","user.name","Fixture"),("config","user.email","fixture@example.invalid"),("add","composer.json","phpstan.neon",".php-cs-fixer.php","src","outside.php"),("commit","-qm","fixture")):
            subprocess.run(["git","-C",str(root),*args],check=True,capture_output=True)

    def verify_phpstan(self,root,selection):
        result=quality_runner.run(root,["phpstan"],True,php_selection=selection)
        item=result["checks"][0]
        self.assertEqual(item["status"],"failed",result)
        self.assertIn("--memory-limit=256M",item["command"])
        self.assertTrue(any(d["file"].endswith("src/fixture.php") for d in item["diagnostics"]),result)
        self.assertFalse(result["passed"])
        (root/"src/fixture.php").write_text("<?php\nfunction fixture(): int { return 1; }\n")
        result=quality_runner.run(root,["phpstan"],True,php_selection=selection)
        self.assertTrue(result["passed"],result)

    @unittest.skipUnless(os.environ.get("TOOLKIT_REAL_PHPSTAN")=="1","Real PHPStan not requested")
    def test_real_phpstan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            self.fixture(root)
            self.verify_phpstan(root,{"mode":"local","memory":"256M"})

    @unittest.skipUnless(os.environ.get("TOOLKIT_REAL_COMPOSE")=="1","Real Compose not requested")
    def test_real_compose(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            self.fixture(root)
            (root/"compose.yaml").write_text("services:\n  php:\n    image: php:8.5-cli\n    working_dir: /app\n    command: ['sleep', '600']\n    network_mode: none\n    volumes:\n      - .:/app:ro\n")
            compose=["docker","--host","unix:///var/run/docker.sock","compose","-f",str(root/"compose.yaml")]
            try:
                subprocess.run(compose+["up","-d"],cwd=root,check=True,timeout=180)
                selection={"mode":"compose","service":"php","memory":"256M"}
                backend=php_runtime.select(root,selection,True)
                self.assertEqual(backend["status"],"ready",backend)
                self.assertEqual(backend["workdir"],"/app")
                self.assertTrue(backend["mount_verified"])
                before=(root/"src/fixture.php").read_bytes()
                report=quality_runner.run(root,["php-cs-fixer"],True,php_selection=selection,scope="clean")
                item=report["checks"][0]
                self.assertEqual(item["status"],"failed",report)
                self.assertEqual(item["exit"],8,report)
                self.assertEqual({d["file"].removeprefix("./").removeprefix("/app/") for d in item["diagnostics"]},{"src/fixture.php"},report)
                self.assertEqual((root/"src/fixture.php").read_bytes(),before)
                self.verify_phpstan(root,selection)
            finally:
                subprocess.run(compose+["down","--volumes","--remove-orphans"],cwd=root,check=True,timeout=90)
