import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
import quality_runner as q
import skill_inventory as skills

class QualitySummaryTests(unittest.TestCase):
    def test_optional_absence_but_not_findings(self):
        for status,passed in (("unavailable",True),("failed",False),("tool-error",False)):
            items=[{"check":"lint","status":"passed","required":True},{"check":"hadolint","status":status,"required":False}]
            summary=q.summarize(items)
            self.assertEqual(summary["passed"],passed)
            self.assertEqual(items[1]["blocks_gate"],not passed)
        self.assertFalse(q.summarize([{"check":"hadolint","status":"unavailable","required":False}])["passed"])

    def test_required_absence_blocks(self):
        items=[{"check":"lint","status":"passed","required":True},{"check":"hadolint","status":"unavailable","required":True}]
        self.assertEqual(q.summarize(items)["blocking_checks"],["hadolint"])
        self.assertFalse(q.summarize(items)["passed"])

    def test_infrastructure_not_applicable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            result=q.run(root,["hadolint"],True)
            self.assertEqual(result["checks"][0]["status"],"not-applicable")
            self.assertFalse(result["passed"])
            with self.assertRaises(ValueError):q.run(root,["hadolint"],optional=["lint"])

    def test_native_hints_are_not_collisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            result=skills.inventory(root,["claude"],["security-review","cross-review","clean-code"],{})
            self.assertTrue(result["passed"])
            self.assertFalse(result["native_commands_verified"])
            self.assertEqual(set(result["native_command_hints"]),{"security-review","code-review","simplify","review"})
            self.assertEqual({x["skill"] for x in result["possible_overlaps"]},{"security-review","cross-review","clean-code"})
            self.assertFalse(skills.inventory(root,["claude"],["security-review"],{},["security-review"])["passed"])
            self.assertEqual(skills.inventory(root,["codex"],["security-review"],{})["native_command_hints"],[])
