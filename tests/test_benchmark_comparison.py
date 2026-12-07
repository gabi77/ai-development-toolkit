import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import compare_benchmarks as cmp

def report():
    return {"schema":1,"version":"5.7.0","python":"3.14.0","platform":"linux","rss_unit":"KiB","results":[
        {"source_files":1000,"evidence":{"tracked_files":1001,"median_seconds":1.0,"peak_python_bytes":100},
         **{name:{"seconds":1.0,"peak_rss_native_units":100} for name in ("install","update_preview","update_apply")}}]}

class BenchmarkComparisonTests(unittest.TestCase):
    def test_explicit_threshold_and_advisory(self):
        old=report()
        new=copy.deepcopy(old)
        new["results"][0]["install"]["seconds"]=1.5
        self.assertIsNone(cmp.compare(old,new)["passed"])
        self.assertFalse(cmp.compare(old,new,25)["passed"])
        self.assertTrue(cmp.compare(old,new,50)["passed"])
        self.assertEqual(cmp.compare(old,new,25)["regressions"],1)
    def test_incompatible_and_invalid_inputs(self):
        old=report()
        for field in ("python","platform","rss_unit"):
            new=copy.deepcopy(old)
            new[field]="different"
            with self.assertRaises(ValueError):cmp.compare(old,new)
        new=copy.deepcopy(old)
        new["results"][0]["evidence"]["median_seconds"]=float("nan")
        with self.assertRaises(ValueError):cmp.compare(old,new)
        new=copy.deepcopy(old)
        new["results"].append(new["results"][0])
        with self.assertRaises(ValueError):cmp.compare(old,new)
    def test_zero_baseline_never_false_green(self):
        old=report()
        old["results"][0]["install"]["seconds"]=0
        self.assertFalse(cmp.compare(old,report(),25)["passed"])
        self.assertEqual(cmp.compare(old,report())["incomparable_metrics"],1)
