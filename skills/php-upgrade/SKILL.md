---
name: php-upgrade
description: Prepare a compatible PHP or framework upgrade.
---

# php-upgrade

Read AGENTS.md and relevant active profiles. Inspect composer constraints, runtime and CI; inventory deprecated features and incompatible dependencies against versioned official documentation. For new projects recommend PHP 8.4 or newer; compare currently maintained stable releases using https://www.php.net/supported-versions.php and the official migration guides. Recommend the newest appropriate version only after checking Composer constraints, locked dependencies, framework, PHP extensions, CI and hosting. For existing projects preserve the declared minimum until a migration is approved. Propose staged upgrades, tests on both minimum and target versions, and rollback. Distinguish verified compatibility from candidates. Never apply dependency updates or migrations without permission.

Return evidence, verification status and unresolved decisions.

Use the common PHP standard and only the applicable framework standard. The declared minimum remains the compatibility target even when the observed runtime is newer.
