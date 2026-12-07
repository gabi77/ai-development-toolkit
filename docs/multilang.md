# V4 — AI Development Toolkit multilangage

Le dépôt se nomme désormais ai-development-toolkit. Les profils actifs et les métadonnées du projet déterminent les conventions. PHP 8.4+ est le socle recommandé pour les nouveaux projets PHP ; proposer 8.5, 8.6 ou une version stable ultérieure selon les compatibilités. Les contraintes des projets existants restent prioritaires.

| Famille | Profils | Contrôles |
| --- | --- | --- |
| PHP | php-core, symfony, magento, laravel | lint, phpunit, phpstan, php-cs-fixer, composer-audit |
| Python | python-core, django, fastapi, flask | python-syntax, pytest, ruff, ruff-format, mypy, bandit, pip-audit |
| JS/TS | javascript-core, typescript, react, vue, nextjs | node-syntax, eslint, prettier, tsc, vitest, jest, npm-audit |
| Infrastructure | docker, terraform, aws | hadolint, compose-config, terraform-fmt, terraform-validate ; AWS documentaire |
| Transverse | api-rest, seo-geo | Standards et skills, pas de contrôles réseau automatiques |

## Projet hybride

Installer avec --profile auto, ou sélectionner explicitement plusieurs profils. La détection des frameworks s'appuie sur les métadonnées racine et, pour PHP, les dépendances directes de production reconnues ; les composants isolés ne déclenchent pas de profil complet. Voir [standards PHP adaptatifs](php-guidance.md). Pour les sous-projets, les monorepos nécessitent une installation ou sélection par sous-projet. La commande stack expose la détection et les contrôles recommandés. Le mode auto choisit des contrôles de syntaxe et ceux dont les configurations ou dépendances indiquent la pertinence. Les outils absents sont bloquants, les audits réseau sont opt-in ; aucune installation ni exécution de scripts automatiques.

`quality-run --checks auto` est une prévisualisation. Ajouter `--execute` uniquement après inspection des outils et dans un environnement de test de confiance. Pour ajouter un audit, utiliser par exemple `--checks auto,pip-audit --allow-network --execute`. Les résultats portent seulement sur les contrôles réellement choisis et exécutés. Une sélection automatique ne prouve pas une couverture complète.

Les worktrees permettent les extensions prises en charge, après confirmation du patch. Les instructions d'agents et fichiers sensibles restent protégés. Aucun push, merge, déploiement ou installation automatique.

## Validation

Tests de détection, compatibilité PHP, AST, syntaxe, plans de contrôle et worktrees sur fixtures. Les clients IA authentifiés, services MCP, outils externes et applications réelles nécessitent encore des tests d'intégration ciblés. Voir [Python](python.md), [JavaScript](javascript.md), [Infrastructure](infrastructure.md) et [cycle V3](v3.md).
