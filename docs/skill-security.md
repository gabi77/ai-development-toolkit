# Skill security / Sécurité des skills

SkillSpector is an optional static security scanner for the toolkit, not an MCP dependency and not an execution sandbox. The supported upstream source is [NVIDIA SkillSpector v2.13.9](https://github.com/NVIDIA/SkillSpector/releases/tag/v2.13.9), commit `9af01233e8f77a83c230829787e243e56d5c24e7`. The upstream release is Apache-2.0. Its source revision is pinned; transitive package installation is not fully hash-locked. Review the dependency graph before provisioning a trusted toolchain.

## Provision a separate scanner

The toolkit itself retains Python 3.11+. NVIDIA's scanner requires a newer interpreter; use Python 3.13 in a separate environment. Run the following in a disposable, trusted test environment with no production credentials.

```bash
python3.13 -m venv "$HOME/.local/venvs/skillspector"
"$HOME/.local/venvs/skillspector/bin/python" -m pip install \
  "git+https://github.com/NVIDIA/SkillSpector.git@9af01233e8f77a83c230829787e243e56d5c24e7"
export PATH="$HOME/.local/venvs/skillspector/bin:$PATH"
```

Installing the toolkit does not install or activate this scanner. The adapter requires an explicitly trusted executable on PATH and verifies its reported version, not its binary signature.

## Audit

From the toolkit checkout:

```bash
python3 scripts/security-scan.py
python3 scripts/security-scan.py --execute
```

From an installed project:

```bash
python3 .ai-toolkit/runtime/cli.py security-doctor
python3 .ai-toolkit/runtime/cli.py security-scan
python3 .ai-toolkit/runtime/cli.py security-scan --execute
python3 .ai-toolkit/runtime/cli.py security-status
python3 .ai-toolkit/runtime/cli.py security-report
python3 .ai-toolkit/runtime/cli.py dashboard-html
```

Use a candidate directory inside the project, not a URL or an archive:

```bash
python3 .ai-toolkit/runtime/cli.py skill-audit --path candidate-skill --execute
```

This does not install the candidate. Keep third-party instructions and files quarantined outside the agent's discovery paths. Review the source and permissions separately.

To audit the exact proposed managed payload before install/update writes any files:

```bash
python3 scripts/install.py /path/to/project --profile auto --apply --require-skill-audit
python3 scripts/update.py /path/to/project --apply --require-skill-audit
```

The optional installation gate covers the toolkit payload, not all unrelated existing project skills. From v4.6.0, an installed project with a selection-aware manifest scans only selected toolkit directories and selected engine mirrors, rejecting missing or extra files inside that scope. Unrelated external skills are not audited. An empty selection cannot pass a required audit. Repository CI retains the complete strict collection scope; since v5.0.0 it also audits the complete transformed central installation payload. See [skill selection](skill-selection.md) and [modular layout](modular-layout.md). A failed or unavailable scanner aborts a required audit, even with --force.

## Policy and confidentiality

The adapter scans each canonical skill directory separately, checks all regular files including hidden files, rejects symlinks, requires byte-identical native copies when present, and binds the summary to a SHA-256 fingerprint. Repository scans require both native copies. The scanner receives a temporary snapshot with no inherited provider tokens. No raw scanner findings or source excerpts are retained by the adapter. Reports contain skill names, severity counts, rule identifiers and completion status. The latest collection summary is stored locally in the ignored state directory; it is not a signed attestation. Changes to content invalidate the summary. Re-scan after changes to the scanner, threat data or policy.

Passing requires exit code zero, successful execution, complete analysis, the expected version, static-only mode, SAFE recommendation and no active findings. Any finding, missing report, CAUTION or incomplete analysis fails this strict check. There are no automatic suppressions or baseline exceptions in V4.2.0.

By default, the adapter sets SKILLSPECTOR_OSV_DB_PATH to a private empty directory unless you supply snapshots via --osv-db /path/to/osv. Missing vulnerability data for declared dependencies may cause incomplete coverage and block the scan. Use reviewed, refreshed local snapshots (PyPI/all.zip, npm/all.zip as applicable). Alternatively, --allow-network explicitly permits live OSV dependency-coordinate lookups; the installer equivalent is --allow-audit-network. These modes are mutually exclusive. The adapter always disables LLM analysis. It is not a network sandbox; enforce OS-level egress restrictions when offline operation is required. Do not pass real secrets to the scanner or its subprocess environment.

## CI / Publication

The [validation workflow](../.github/workflows/validate.yml) calls the [reusable scanner workflow](../.github/workflows/skill-security.yml) from the same commit, in parallel with the PHP 8.4/8.5/8.6 matrix. The required release gate succeeds only if both jobs report success. A failed, skipped or cancelled job blocks the gate; scanner installation failures and incomplete or non-compliant scans also block it. The publisher independently verifies the named gate's success for the exact workflow run attempt and main commit before creating a release. No report from an earlier revision can satisfy this check.

The scanner can also be started manually for diagnosis. A standalone diagnostic does not authorize publication. CI uses the pinned scanner, no LLM, and local OSV mode; it is not an OS-level network sandbox. Transitive scanner dependencies remain unpinned.

For GitHub merge protection, configure a repository ruleset or branch protection to require the status check named **Required release gate**. This repository setting is separate from automatic release gating and must be configured by a maintainer. The [Bitbucket example](../templates/bitbucket/bitbucket-pipelines.yml.example) requires both test and scan steps; Bitbucket merge restrictions and publishing must be configured separately. The Bitbucket example has not been executed on Bitbucket.

## Scope

This is defense in depth. Use the separate [static configuration audit](config-security.md) ([French](config-security.fr.md)) to review local agent permissions, MCP configuration and hooks. Dependency provenance, effective permissions and runtime isolation still require separate review. A passed scan is not proof of safety. See the [upstream trust model and CLI documentation](https://github.com/NVIDIA/SkillSpector#readme) and [security policy](../SECURITY.md).
