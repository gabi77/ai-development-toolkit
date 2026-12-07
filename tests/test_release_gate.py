"""Regression checks for the fail-closed release gate; no network access."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHA = "a" * 40

def shell_block(text):
    return "\n".join(line[10:] for line in text.split("        run: |\n")[-1].splitlines()) + "\n"

@unittest.skipUnless(shutil.which("bash"), "bash required")
class ReleaseGateTests(unittest.TestCase):
    def test_workflow_wiring(self):
        validation = (ROOT / ".github/workflows/validate.yml").read_text()
        scanner = (ROOT / ".github/workflows/skill-security.yml").read_text()
        release = (ROOT / ".github/workflows/release.yml").read_text()
        self.assertIn("uses: ./.github/workflows/skill-security.yml", validation)
        self.assertIn("needs: [validate, skill-audit, python-compatibility]", validation)
        self.assertIn("if: ${{ always() }}", validation)
        self.assertIn("  workflow_call:", scanner)
        self.assertIn("python scripts/security-scan.py --execute", scanner)
        self.assertNotIn("continue-on-error", scanner)
        self.assertNotIn("continue-on-error", validation)
        self.assertIn('workflows: ["Validate agents pack"]', release)
        self.assertIn("actions: read", release)
        self.assertIn("github.event.workflow_run.conclusion == 'success'", release)
        self.assertIn("github.event.workflow_run.event == 'push'", release)
        self.assertIn("github.event.workflow_run.head_branch == 'main'", release)

    def test_aggregate_gate_fails_closed(self):
        text = (ROOT / ".github/workflows/validate.yml").read_text()
        script = shell_block(text)
        for validation in ("success", "failure", "skipped", "cancelled", ""):
            for audit in ("success", "failure", "skipped", "cancelled", ""):
                for python in ("success", "failure", "skipped", "cancelled", ""):
                    env = dict(os.environ, VALIDATION_RESULT=validation, SKILL_AUDIT_RESULT=audit, PYTHON_RESULT=python)
                    p = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True)
                    self.assertEqual(p.returncode == 0, validation == audit == python == "success", p.stdout + p.stderr)

    def test_release_refuses_missing_failed_or_wrong_commit_gate(self):
        script = shell_block((ROOT / ".github/workflows/release.yml").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gh = root / "gh"
            gh.write_text("""#!/bin/bash
set -e
if [ "$1" = api ]; then
  if [ "$2" = --method ]; then
    touch "$MOCK_TAG"
    exit 0
  fi
  case "$2" in
    */actions/runs/123/attempts/2/jobs?per_page=100)
      printf '%s\\n' "$MOCK_GATE"; exit 0 ;;
    */git/ref/heads/main)
      printf '%s\\n' "$TARGET_SHA"; exit 0 ;;
    */contents/VERSION*)
      printf 'NC4yLjEK\\n'; exit 0 ;;
    */git/ref/tags/*)
      test -f "$MOCK_TAG" || exit 1
      printf 'commit:%s\\n' "$TARGET_SHA"; exit 0 ;;
    */tarball/*)
      printf 'fixture' | gzip -n; exit 0 ;;
  esac
elif [ "$1" = release ]; then
  case "$2" in
    view)
      test -f "$MOCK_STABLE" || exit 1
      printf 'v4.2.1:false:false\\n'; exit 0 ;;
    create)
      printf '%s\\n' "$*" > "$MOCK_PUBLISHED"
      for arg in "$@"; do
        if [ -f "$arg" ]; then cp "$arg" "$MOCK_ASSETS/"; fi
      done
      exit 0 ;;
    download)
      while [ "$#" -gt 0 ]; do
        if [ "$1" = --dir ]; then shift; cp "$MOCK_ASSETS/"* "$1/"; exit 0; fi
        shift
      done ;;
    edit)
      touch "$MOCK_STABLE"; exit 0 ;;
  esac
fi
exit 9
""")
            gh.chmod(0o755)
            marker = root / "published"
            assets=root/"assets"
            assets.mkdir()
            tag=root/"tag"
            stable=root/"stable"
            for value in ("missing-or-ambiguous", SHA+":completed:failure",
                          SHA+":completed:skipped", SHA+":in_progress:",
                          "b"*40+":completed:success", SHA+":completed:success"):
                marker.unlink(missing_ok=True)
                tag.unlink(missing_ok=True)
                stable.unlink(missing_ok=True)
                env = dict(os.environ, PATH=str(root)+os.pathsep+os.environ.get("PATH",""),
                           TARGET_SHA=SHA, VALIDATION_RUN_ID="123", VALIDATION_ATTEMPT="2",
                           GITHUB_REPOSITORY="fixture/toolkit", MOCK_GATE=value,
                           MOCK_PUBLISHED=str(marker), MOCK_TAG=str(tag), MOCK_STABLE=str(stable), MOCK_ASSETS=str(assets))
                p = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True)
                expected = value == SHA+":completed:success"
                self.assertEqual(p.returncode == 0, expected, p.stdout+p.stderr)
                self.assertEqual(marker.exists(), expected)
                if expected:
                    self.assertIn("v4.2.1", marker.read_text())
                    self.assertTrue(stable.exists())
                    self.assertIn(SHA, (assets/"release-provenance.json").read_text())
                    self.assertIn("ai-development-toolkit-v4.2.1.tar.gz",(assets/"SHA256SUMS").read_text())
