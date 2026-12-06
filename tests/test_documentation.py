import re
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]

class DocumentationTests(unittest.TestCase):
    def test_readme_links_and_diagrams(self):
        for name in ("README.md", "README.fr.md"):
            path = ROOT / name
            text = path.read_text(encoding="utf-8")
            for target in re.findall(r"\]\(([^)]+)\)", text):
                if target.startswith(("https://", "http://", "#")):
                    continue
                self.assertTrue((path.parent / target.split("#", 1)[0]).exists(), f"{name}: {target}")
            for role in (ROOT / "agents").glob("*.md"):
                self.assertIn(f"(agents/{role.name})", text)
            for skill in (ROOT / "skills").glob("*/SKILL.md"):
                self.assertIn(f"(skills/{skill.parent.name}/SKILL.md)", text)
            for profile in (ROOT / "profiles").glob("*.md"):
                self.assertIn(f"(profiles/{profile.name})", text)
        for name in ("cycle-v3.svg", "cycle-v4.en.svg"):
            ET.parse(ROOT / "docs/diagrams" / name)

    def test_cli_references_cover_commands(self):
        cli = (ROOT / "runtime/cli.py").read_text()
        names = re.findall(r's\.add_parser\("([^"]+)"\)', cli)
        self.assertEqual(len(names), 40)
        for path in ("docs/cli-reference.md", "docs/cli-reference.fr.md"):
            text = (ROOT / path).read_text(encoding="utf-8")
            for name in names:
                self.assertRegex(text, r"\| \x60" + re.escape(name) + r"[\x60 ]")

if __name__ == "__main__":
    unittest.main()
