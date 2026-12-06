import json
from pathlib import Path
import tempfile
import sys
import subprocess
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import languages

class LanguageTests(unittest.TestCase):
    def test_hybrid_and_core_expansion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"composer.json").write_text(json.dumps({"require":{"magento/product-community-edition":"2.4.8"}}))
            (root/"pyproject.toml").write_text("[project]\nname='fixture'\n")
            (root/"package.json").write_text("{}")
            self.assertEqual(languages.detect(root),["php-core","magento","python-core","javascript-core"])
            self.assertEqual(languages.expand(["symfony"]),["php-core","symfony"])

    def test_python_only_install_no_php_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"requirements.txt").write_text("pytest\n")
            proc=subprocess.run([sys.executable,str(ROOT/"scripts/install.py"),str(root),"--apply"],capture_output=True,text=True)
            self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
            manifest=json.loads((root/".ai-toolkit/manifest.json").read_text())
            self.assertEqual(manifest["profiles"],["python-core"])
            self.assertFalse((root/"profiles/php-core.md").exists())
            self.assertTrue((root/"standards/common.md").exists())

    def test_legacy_empty_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(languages.detect(Path(tmp)),["php-core"])
