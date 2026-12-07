# PHP guidance / Standards PHP adaptatifs (v4.5.0)

The installer keeps the common AGENTS.md contract concise and routes the agents through the applicable standards in .ai-toolkit/profile.md. Existing project-owned AGENTS.md and CLAUDE.md keep the non-destructive merge policy from 4.3.1. The files are still installed in the existing layout; modular component selection and a centralized layout are separate work.

## Routing

| Evidence | Selected standards |
| --- | --- |
| Plain PHP or only PHP libraries | standards/common.md, standards/php.md |
| Direct production Symfony framework dependency | Common PHP plus standards/symfony.md |
| Direct production Magento edition/base/cloud dependency | Common PHP plus standards/magento.md |
| Direct production Laravel framework dependency | Common PHP plus standards/laravel.md |
| Mixed stack | Applicable language standards and relevant framework standards |

Automatic detection uses recognized direct production Composer requirements, not arbitrary package prefixes. It records isolated components and development-only framework dependencies separately. An unknown or transitive framework is not proof of plain PHP: verify architecture and select a profile manually when necessary. PHP evidence without Composer includes a .php-version file, conventional entry points, bounded directory hints or tracked PHP sources. Monorepo discovery remains scoped to the selected project.

```bash
python3 scripts/install.py /path/to/project --profile php-core --engines claude
python3 scripts/update.py /path/to/project --profile auto
python3 .ai-toolkit/runtime/cli.py php-detect
python3 .ai-toolkit/runtime/cli.py quality-run --checks auto
```

Preview before apply or execute. An update without explicit profile selection retains the prior manifest selection; use --profile auto to recalculate it. The installer does not remove obsolete files or frameworks automatically. Only relevant guidance should be loaded. The old standards/php-symfony.md path is retained as a compatibility pointer.

## Runtime and dependencies

The report includes the observed host or explicitly selected container PHP version, Composer minimum candidate, optional platform emulation, version pins, selected locked package versions, framework evidence and locked PHP requirement evaluations. Use the existing [PHP runtime guide](php-runtime.md) for Docker. Declared and locked versions are not observations of installed packages. A supported framework declared in composer.json may not actually be installed.

Example: require.php >=8.2 with observed PHP 8.5.1 matches the declared range; the minimum candidate is 8.2.0. Minimum coverage is still not verified. Do not silently raise the requirement to 8.5, or introduce incompatible syntax. A known mismatch with require.php blocks PHP checks. A known mismatch in the locked PHP requirement of a selected PHPStan, PHPUnit or PHP-CS-Fixer tool blocks that specific tool. Other locked package conflicts are reported for review; Composer platform checks remain the native dependency validation. Complex constraints, unknown dependencies, actual installed versions and production runtime require separate verification.

The adapter does not install or upgrade packages, change PHPStan/CS-Fixer configuration, resolve the full Composer dependency graph, or prove compatibility with every supported PHP release. Test the declared minimum and target separately with trusted runtimes. Native PHPCompatibility/Rector execution is not provided in this release.

## En français

Les consignes communes sont raccourcies ; le profil actif route les agents vers les standards de langage et de framework effectivement pertinents. PHP natif n'impose ni ORM, ni conteneur de services, ni architecture Symfony. Les composants isolés et dépendances de développement sont distingués des frameworks déclarés en production. La détection reste indicative, notamment pour les frameworks non reconnus ou transitifs. Les versions verrouillées ne prouvent pas l'installation ni la production. Tester séparément le minimum déclaré et la version cible ; une exécution réussie sous PHP 8.5 ne certifie pas PHP 8.2. Aucun changement de version ou configuration n'est automatique. Les choix modulaires et le rangement des fichiers sont réservés aux versions suivantes.
