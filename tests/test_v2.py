import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class V2Tests(unittest.TestCase):
    def run_tool(self, name, target, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts" / (name + ".py")), str(target), *args], capture_output=True, text=True)

    def test_auto_profile_and_optional_integrations(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / "composer.json").write_text(json.dumps({"require":{"magento/product-community-edition":"2.4.8"}}))
            self.assertEqual(self.run_tool("install", target, "--profile", "auto", "--integrations", "context7", "--apply").returncode, 0)
            data = json.loads((target / ".ai-toolkit/manifest.json").read_text())
            self.assertEqual(data["profiles"], ["php-core", "magento"])
            self.assertTrue((target / ".agents/skills/project-discovery/SKILL.md").is_file())
            self.assertTrue((target / "integrations/context7/claude.mcp.json.example").is_file())
            self.assertFalse((target / ".mcp.json").exists())
            self.assertFalse((target / "profiles/symfony.md").exists())
            self.assertEqual(self.run_tool("doctor", target).returncode, 0)

    def test_memory_preserved_and_local_edits_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.assertEqual(self.run_tool("install", target, "--apply").returncode, 0)
            note = target / "memory/PROJECT.md"
            note.write_text("Local notes")
            self.assertEqual(self.run_tool("update", target, "--apply").returncode, 0)
            self.assertEqual(note.read_text(), "Local notes")
            (target / "agents/reviewer.md").write_text("Local rules")
            self.assertEqual(self.run_tool("update", target, "--apply").returncode, 2)
            self.assertEqual((target / "agents/reviewer.md").read_text(), "Local rules")

    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            target = Path(tmp)
            (target / "agents").symlink_to(outside, target_is_directory=True)
            self.assertEqual(self.run_tool("install", target, "--apply").returncode, 2)
            self.assertEqual(list(Path(outside).iterdir()), [])

    def test_upgrade_unchanged_managed_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.assertEqual(self.run_tool("install", target, "--apply").returncode, 0)
            import hashlib
            p = target / "AGENTS.md"
            p.write_text("Old managed content")
            m = target / ".ai-toolkit/manifest.json"
            data = json.loads(m.read_text())
            data["files"]["AGENTS.md"] = hashlib.sha256(p.read_bytes()).hexdigest()
            m.write_text(json.dumps(data))
            self.assertEqual(self.run_tool("update", target, "--apply").returncode, 0)
            self.assertEqual(p.read_bytes(), (ROOT / "AGENTS.md").read_bytes())

    def test_invalid_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.assertEqual(self.run_tool("install", target, "--profile", "../bad", "--apply").returncode, 2)
            self.assertFalse((target / "AGENTS.md").exists())

if __name__ == "__main__":
    unittest.main()
