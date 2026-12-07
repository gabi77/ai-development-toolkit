# Adaptive quality engine / Moteur qualité adaptatif

The toolkit reports version evidence before running selected quality checks. It does not update project constraints, dependencies, configuration or CI.

## Commands

```bash
python3 .ai-toolkit/runtime/cli.py environment
python3 .ai-toolkit/runtime/cli.py environment --save
python3 .ai-toolkit/runtime/cli.py compatibility --language node --target 22.0.0
python3 .ai-toolkit/runtime/cli.py compatibility --language typescript --target 5.9.0
python3 .ai-toolkit/runtime/cli.py php-detect
python3 .ai-toolkit/runtime/cli.py php-compatibility --target 8.5.0
python3 .ai-toolkit/runtime/cli.py quality-run --checks auto
```

A saved environment report is displayed by dashboard-html. The quality-run report includes the evidence used by that run. Use --execute only after reviewing the plan and in a trusted test environment.

| Family | Evidence sources | Behaviour |
| --- | --- | --- |
| PHP | PHP CLI, composer.json require.php and config.platform.php, selected composer.lock packages, .php-version | Explicit constraint mismatch blocks checks; known locked PHP tool requirements block affected tools. Composer-platform uses Composer check-platform-reqs when selected. See [framework guidance](php-guidance.md). |
| Python | Toolkit interpreter, requires-python, Poetry Python declaration, .python-version, Ruff/Mypy settings | Known mismatch blocks checks. When a minimum can be inferred, AST uses that grammar in addition to the interpreter grammar. |
| Node | Node CLI, engines.node, .nvmrc, .node-version, declared framework dependencies | Known mismatch blocks Node tools and tsc. |
| TypeScript | Installed package metadata, package.json, JSON tsconfig target/module | Known compiler mismatch blocks tsc; use native configuration for JSONC and inherited settings. |
| Terraform | CLI version, .terraform-version, literal required_version hints | Native fmt/validate remain the source of validation; HCL hints are not a parser or compatibility verdict. |
| Docker | Docker CLI, literal FROM images | Image hints by default; PHP container runtime can be explicitly probed with the separate [PHP runtime adapter](php-runtime.md). |

The scanner also extracts a small subset of literal CI version fields. It does not evaluate CI YAML, matrix expressions, Docker build arguments, inherited monorepo config or production runtime. The local version probes use fixed commands in a temporary directory, not arbitrary scripts. Only use trusted local toolchains. Missing or unparsed version data is reported as unknown or unresolved, not certified. A candidate of 8.5 is evaluated as 8.5.0, not as every 8.5 patch.

The parser accepts a conservative subset of numeric conjunctions and version operators. Alternatives, prereleases, complex package-manager expressions and transitive resolution require Composer, pip/packaging, npm or Terraform itself. Selected locked PHP packages are evidence, not a complete solver. Pins and Composer platform emulation are reported separately from the supported version range.

The controls respect native PHPStan, PHP-CS-Fixer, Ruff, Mypy, ESLint and TypeScript configurations. No automatic rewriting of their target-version settings. No PHPCompatibility or Rector execution adapter yet. No dependency installation, remote version lookup, deployment or cloud access.

## Références et validation

Pour une migration, consulter les sources officielles correspondant à la version et au framework :

- [PHP supported versions](https://www.php.net/supported-versions.php), [PHP migration guides](https://www.php.net/manual/en/appendices.php), [PSR](https://www.php-fig.org/psr/).
- [Python versions](https://devguide.python.org/versions/), [AST grammar](https://docs.python.org/3/library/ast.html), [Ruff target version](https://docs.astral.sh/ruff/configuration/).
- [Node.js releases](https://nodejs.org/en/about/previous-releases), [TSConfig](https://www.typescriptlang.org/tsconfig/).
- [Terraform constraints](https://developer.hashicorp.com/terraform/language/expressions/version-constraints), [Terraform style](https://developer.hashicorp.com/terraform/language/style).

Un résultat positif ne prouve pas la compatibilité avec toutes les versions supportées, notamment les versions inférieures au runtime local. Tester la version minimale et les cibles réelles dans la CI. Le contrôle AST Python de la grammaire est un effort approximatif ; il ne valide pas les API de la bibliothèque standard. Ne pas imposer de version plus récente ni modifier la configuration sans accord.
