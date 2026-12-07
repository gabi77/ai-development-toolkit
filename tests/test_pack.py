import tempfile
import unittest
from pathlib import Path
import sys
import subprocess
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate import ROOT, ROLES, check


class PackTests(unittest.TestCase):
    def test_pack_structure(self):
        self.assertEqual([], check())

    def test_ten_distinct_agents(self):
        self.assertEqual(10, len(set(ROLES)))
        self.assertEqual(10, len(list((ROOT / '.claude/agents').glob('*.md'))))
        self.assertEqual(10, len(list((ROOT / '.codex/agents').glob('*.toml'))))

    def test_php_84_plus_policy_is_consistent(self):
        readme = (ROOT / 'README.md').read_text('utf-8')
        common = (ROOT / 'AGENTS.md').read_text('utf-8')
        standards = (ROOT / 'standards/php-symfony.md').read_text('utf-8')
        ci = (ROOT / '.github/workflows/validate.yml').read_text('utf-8')
        self.assertIn('PHP 8.4', readme)
        self.assertIn('PHP 8.4 minimum (8.4+)', common)
        self.assertIn('version minimale effective', common)
        self.assertIn('PHP 8.4', standards)
        self.assertIn("php: ['8.4', '8.5', '8.6']", ci)
        self.assertIn('php-version: ${{ matrix.php }}', ci)
        self.assertIn('PHP_MAJOR_VERSION', ci)
        self.assertIn('PHP_MINOR_VERSION', ci)

    def test_read_only_reviewers_are_explicit(self):
        for role in ('reviewer', 'security-auditor'):
            claude = (ROOT / '.claude/agents' / f'{role}.md').read_text('utf-8')
            codex = (ROOT / '.codex/agents' / f'{role}.toml').read_text('utf-8')
            self.assertIn('tools: Read, Grep, Glob', claude)
            self.assertIn('Do not modify files', codex)

    def test_install_preview_and_apply_are_safe(self):
        installer = ROOT / 'scripts/install.py'
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            preview = subprocess.run([sys.executable, str(installer), str(target)], capture_output=True, text=True)
            self.assertEqual(0, preview.returncode, preview.stderr)
            self.assertFalse((target / 'AGENTS.md').exists())
            apply = subprocess.run([sys.executable, str(installer), str(target), '--apply'], capture_output=True, text=True)
            self.assertEqual(0, apply.returncode, apply.stderr)
            self.assertTrue((target / '.claude/agents/reviewer.md').exists())
            self.assertTrue((target / '.codex/agents/reviewer.toml').exists())
            again = subprocess.run([sys.executable, str(installer), str(target), '--apply'], capture_output=True, text=True)
            self.assertEqual(0, again.returncode, again.stderr)
            self.assertIn('UNCHANGED', again.stdout)
            (target / 'agents/reviewer.md').write_text('Local project settings\n', encoding='utf-8')
            conflict = subprocess.run([sys.executable, str(installer), str(target), '--apply'], capture_output=True, text=True)
            self.assertEqual(2, conflict.returncode)
            self.assertEqual('Local project settings\n', (target / 'agents/reviewer.md').read_text('utf-8'))

    def test_missing_files_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(check(Path(tmp)))


if __name__ == '__main__':
    unittest.main()
