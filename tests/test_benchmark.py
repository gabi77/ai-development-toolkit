import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
import quality_selection

class BenchmarkContracts(unittest.TestCase):
    def test_inventory_preserves_exclusions_and_extensions(self):
        names=["src/a.PHP","src/b.phtml","src/.hidden","vendor/a.php","x/node_modules/a.js","var/a.py","composer.json"]
        with tempfile.TemporaryDirectory() as tmp,patch("quality_selection.tracked",return_value=names):
            result=quality_selection.evidence(Path(tmp))
            self.assertEqual(result["tracked_files"],4)
            self.assertEqual(result["extensions"],["",".json",".php",".phtml"])
