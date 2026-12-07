# PHP core

Read standards/php.md when this profile is relevant. The detected profile is guidance, not proof of installed dependencies.

PHP 8.4+ is the recommended baseline for new projects. Prefer a newer stable, maintained PHP release (8.5, 8.6 or later) when the framework, locked dependencies, extensions, tooling and deployment environment support it. Check the [official PHP support schedule](https://www.php.net/supported-versions.php) before recommending an upgrade.

For existing projects, respect the minimum PHP version and runtime constraints declared by the project. Compare Composer platform, CI and production runtime; report inconsistencies. Do not silently raise the minimum or introduce syntax incompatible with it. Upgrades require separate approval and tests on the intended versions.

Follow PSR-1/4/12, explicit typing, dependency injection, narrow responsibilities, composer audit, PHPStan and project tests when present. Apply only when selected in .ai-toolkit/profile.md; project-specific constraints override this guidance.
