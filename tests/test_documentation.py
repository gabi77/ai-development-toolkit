import re
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]

class DocumentationTests(unittest.TestCase):
    def test_canonical_version_validator(self):
        import subprocess
        import sys
        result = subprocess.run([sys.executable, str(ROOT / "scripts/validate.py")],
                                cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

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
        for name in ("cycle-v3.svg", "cycle-v4.en.svg", "cycle-v4.2.en.svg",
                     "cycle-v4.2.fr.svg", "release-v4.2.en.svg", "release-v4.2.fr.svg"):
            ET.parse(ROOT / "docs/diagrams" / name)

    def test_badges_match_inventory_and_versions(self):
        version = (ROOT / "VERSION").read_text().strip()
        scanner = (ROOT / "runtime/skill_security.py").read_text()
        scanner_version = re.search(r'^VERSION="([^"]+)"', scanner, re.M).group(1)
        cli = (ROOT / "runtime/cli.py").read_text()
        count = len(re.findall(r's\.add_parser\("([^"]+)"\)', cli))
        required = {"node", "typescript", "docker", "terraform", "adaptive",
                    "skillspector", "security-gate", "php-matrix", "bitbucket", "mcp",
                    "version", "cli", "agents", "skills", "profiles", "extensions", "graph", "design", "php-runtime", "php-guidance", "skill-selection", "modular-layout", "migration", "config-audit"}
        expected = {"version": version, "skillspector": scanner_version, "extensions": "25",
                    "cli": str(count), "agents": str(len(list((ROOT / "agents").glob("*.md")))),
                    "skills": str(len(list((ROOT / "skills").glob("*/SKILL.md")))),
                    "profiles": str(len(list((ROOT / "profiles").glob("*.md"))))}
        for path in (ROOT / "docs/badges").glob("*.svg"):
            ET.parse(path)
        for path in ("README.md", "README.fr.md"):
            content = (ROOT / path).read_text(encoding="utf-8")
            self.assertIn("Version " + version, content)
            self.assertIn(str(count) + " CLI commands", content)
            for name in required:
                self.assertIn("docs/badges/" + name + ".svg", content)
            for name, value in expected.items():
                self.assertIn(value, ET.parse(ROOT / "docs/badges" / (name + ".svg")).getroot().get("aria-label", ""))
            for key in ("docs/adaptive-quality.md", "docs/skill-security.md", "docs/releases.md", "SECURITY.md"):
                self.assertIn(key, content)
            lang = "fr" if path.endswith(".fr.md") else "en"
            for kind in ("cycle", "release"):
                for suffix in ("svg", "mmd"):
                    self.assertIn("docs/diagrams/" + kind + "-v4.2." + lang + "." + suffix, content)

    def test_bilingual_migration_guides(self):
        for readme, guide in (("README.md", "migration.md"), ("README.fr.md", "migration.fr.md")):
            content = (ROOT / readme).read_text(encoding="utf-8")
            self.assertIn("docs/" + guide, content)
            self.assertIn("V5.1.0", content)
            self.assertIn("migration-plan", content)
            text = (ROOT / "docs" / guide).read_text(encoding="utf-8")
            for key in ("--layout central", "--require-skill-audit", "migration-plan", "migration-backup", "migration-apply", "migration-verify", "migration-rollback", "migration-status", "migration-doctor", "manifest.json", "installation-status", "skill-inventory", "quality-run", "security-scan", "security-status", "CLAUDE.md", "AGENTS.md", "templates/"):
                self.assertIn(key, text)
            for target in re.findall(r"\]\(([^)]+)\)", text):
                if not target.startswith(("https://", "http://", "#")):
                    self.assertTrue((ROOT / "docs" / target.split("#", 1)[0]).exists(), target)
        self.assertIn("migration.fr.md", (ROOT / "docs/migration.md").read_text())
        self.assertIn("migration.md", (ROOT / "docs/migration.fr.md").read_text())

    def test_bilingual_configuration_audit(self):
        for readme, guide in (("README.md", "config-security.md"), ("README.fr.md", "config-security.fr.md")):
            text = (ROOT / readme).read_text(encoding="utf-8")
            self.assertIn("docs/" + guide, text)
            self.assertIn("config-audit-status", text)
            content = (ROOT / "docs" / guide).read_text(encoding="utf-8")
            for key in ("config-audit", "config-audit-status", "--fail-on-review", "--save", "blocked", "review-needed", "no-findings-in-scope"):
                self.assertIn(key, content)
        validation=(ROOT / ".github/workflows/validate.yml").read_text()
        self.assertIn("python3 runtime/cli.py --project . config-audit", validation)
        self.assertIn("config-audit", (ROOT / ".github/workflows/skill-security.yml").read_text())

    def test_cli_references_cover_commands(self):
        cli = (ROOT / "runtime/cli.py").read_text()
        names = re.findall(r's\.add_parser\("([^"]+)"\)', cli)
        self.assertEqual(len(names), 57)
        for path in ("docs/cli-reference.md", "docs/cli-reference.fr.md"):
            text = (ROOT / path).read_text(encoding="utf-8")
            for name in names:
                self.assertRegex(text, r"\| \x60" + re.escape(name) + r"[\x60 ]")

if __name__ == "__main__":
    unittest.main()
