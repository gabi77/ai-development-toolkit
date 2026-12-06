# IA-agent-project-php — AI Development Toolkit

[![version: 4.0.0](docs/badges/version.svg)](VERSION) [![PHP: 8.4 ref.](docs/badges/php.svg)](profiles/php-core.md) [![Python: 3.11+](docs/badges/python.svg)](scripts/install.py) [![licence: MIT](docs/badges/license.svg)](LICENSE)

[![Claude Code: configuration](docs/badges/claude.svg)](docs/industrialisation.md) [![OpenAI Codex: configuration](docs/badges/codex.svg)](docs/industrialisation.md)

[![agents: 10](docs/badges/agents.svg)](agents/) [![skills: 18](docs/badges/skills.svg)](skills/) [![profils: 18](docs/badges/profiles.svg)](profiles/) [![CLI: 36 commandes](docs/badges/cli.svg)](runtime/cli.py)

[![Validation GitHub Actions](https://github.com/gabi77/IA-agent-project-php/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/gabi77/IA-agent-project-php/actions/workflows/validate.yml) · [Releases GitHub](https://github.com/gabi77/IA-agent-project-php/releases) · [Changelog](CHANGELOG.md)

> **Version du code : 4.0.0.** PHP 8.4 reste la référence du profil PHP. Python, Node.js et IaC respectent les versions déclarées par chaque projet. Les badges locaux décrivent le contenu du dépôt ; le badge CI est fourni par GitHub et peut être inaccessible hors session authentifiée dans ce dépôt privé. Les configurations Claude/Codex existent, mais leur authentification et les connexions MCP réelles restent à tester.

## Objectif

Un socle réutilisable de développement multilangage assisté par IA, indépendant d'un framework et des fournisseurs. Il associe des agents spécialisés, des skills, des profils métier, une mémoire locale, un runtime Python et un cycle Git contrôlé. Aucun code applicatif, ni service externe obligatoire.

## Sommaire

[Vue d’ensemble](#vue-densemble) · [Installation](#installation) · [Agents](#agents) · [Skills](#skills) · [Profils](#profils) · [Mémoire](#mémoire) · [Cycle V3](#cycle-v3) · [Commandes](#commandes) · [Intégrations](#intégrations) · [Validation](#validation) · [Versions](#versions)

## Vue d’ensemble

| Brique | Ce qu'elle apporte | Résultat |
| --- | --- | --- |
| 10 agents | Responsabilités distinctes : développement, architecture, revue, tests | Interventions spécialisées |
| 18 skills | Procédures réutilisables, chargées selon la tâche | Règles ciblées, contexte limité |
| 18 profils | Adaptation au framework et au domaine | Respect du projet cible |
| 8 notes + SQLite FTS5 | Mémoire approuvée et recherche plein texte | Reprise des décisions et des travaux |
| 35 commandes runtime | CLI locale, workflow et diagnostic | Automatisation contrôlée |
| Git worktrees | Patches approuvés, quality gates, commits locaux | Branche principale préservée |
| Rapports et dashboard | Qualité, usage déclaré, historique | Vue centralisée |
| MCP facultatifs | Context7 et Playwright | Documentation et tests navigateur |

## Installation

Prérequis : Python 3.11+ avec SQLite FTS5, Git, projet existant. Les interpréteurs, gestionnaires de paquets, outils qualité et clients IA sont installés séparément selon les besoins. Utiliser la version publiée dans [Releases](https://github.com/gabi77/IA-agent-project-php/releases). Pour tester une version en développement avant fusion, sélectionner explicitement sa branche.

```bash
git clone https://github.com/gabi77/IA-agent-project-php.git
cd IA-agent-project-php
python3 scripts/install.py /chemin/vers/projet --profile auto
python3 scripts/install.py /chemin/vers/projet --profile auto --apply
```

| Besoin | Option installateur |
| --- | --- |
| Détection PHP, Python, JS/TS et IaC | `--profile auto` |
| Magento + AWS + API | `--profile magento,aws,api-rest` |
| Symfony uniquement | `--profile symfony` |
| Claude uniquement | `--engines claude` |
| Codex uniquement | `--engines codex` |
| Exemples MCP | `--integrations context7,playwright` |
| Appliquer | `--apply` |
| Écraser des conflits après sauvegarde et revue | `--force --apply` |

### Mise à jour et diagnostic

```bash
python3 scripts/doctor.py /chemin/vers/projet
python3 scripts/update.py /chemin/vers/projet
python3 scripts/update.py /chemin/vers/projet --apply
```

L'installateur prévisualise par défaut, suit les fichiers gérés par SHA-256, préserve les notes modifiées et bloque les conflits hors mémoire. Une mise à jour conserve les fichiers devenus obsolètes pour examen. Les installations V1 sans manifeste exigent une fusion manuelle. L'installation multi-fichier n'est pas transactionnelle.

## Agents

[Consulter la matrice des agents par langage](docs/agent-language-matrix.md). Les identifiants historiques sont conservés pour compatibilité.

| Agent | Mission | Permissions prévues | Exemple d'utilisation |
| --- | --- | --- | --- |
| [implementer](agents/implementer.md) | Développer une fonctionnalité, corriger une anomalie | Code sur demande | Nouvelle règle métier, correction de bug |
| [refactorer](agents/refactorer.md) | Simplifier sans modifier le comportement observable | Code sur demande | Réduction de complexité, suppression de duplication |
| [naming-psr](agents/naming-psr.md) | Auditer les conventions de nommage et de style du langage | Code sur demande | Renommage interne, conformité PSR |
| [reviewer](agents/reviewer.md) | Revue fonctionnelle indépendante d'un diff | Lecture seule | Régressions, contrats, cas limites |
| [security-auditor](agents/security-auditor.md) | Audit de sécurité applicative | Lecture seule | Contrôles d'accès, données, dépendances |
| [test-engineer](agents/test-engineer.md) | Écrire et exécuter des tests | Tests sur demande | Non-régression, échecs CI |
| [architect](agents/architect.md) | Cartographier l'architecture et évaluer les impacts | Lecture seule | ADR, dépendances, interfaces |
| [planner](agents/planner.md) | Décomposer les tâches et définir les critères d'acceptation | Lecture seule du code | Spécification, risques, plan de travail |
| [performance-auditor](agents/performance-auditor.md) | Analyser les performances applicatives, SQL, cache et API | Lecture seule | N+1, latence, consommation mémoire |
| [documentation-engineer](agents/documentation-engineer.md) | Documenter les décisions, interfaces et versions | Documentation sur demande | README, changelog, ADR |

Les permissions réelles dépendent du client et de son environnement ; les contrats d'agents ne constituent pas une sandbox.

## Skills

| Skill | Fonction | Agent typique |
| --- | --- | --- |
| [project-discovery](skills/project-discovery/SKILL.md) | Découvrir l'environnement et les commandes disponibles | architect |
| [architecture-mapping](skills/architecture-mapping/SKILL.md) | Cartographier composants, flux et dépendances | architect |
| [task-planning](skills/task-planning/SKILL.md) | Définir étapes, critères de réussite et retour arrière | planner |
| [technical-specification](skills/technical-specification/SKILL.md) | Formaliser exigences et contraintes | planner |
| [jira-ticket](skills/jira-ticket/SKILL.md) | Préparer un ticket reproductible et exploitable | planner |
| [clean-code](skills/clean-code/SKILL.md) | Appliquer KISS, YAGNI, DRY et SOLID | refactorer |
| [php-upgrade](skills/php-upgrade/SKILL.md) | Analyser la compatibilité des versions PHP | implementer |
| [dependency-audit](skills/dependency-audit/SKILL.md) | Auditer les dépendances du projet | security-auditor |
| [sql-optimization](skills/sql-optimization/SKILL.md) | Analyser les requêtes et les accès aux données | performance-auditor |
| [api-design](skills/api-design/SKILL.md) | Définir et préserver les contrats REST | architect |
| [security-review](skills/security-review/SKILL.md) | Contrôler les risques applicatifs | security-auditor |
| [unit-testing](skills/unit-testing/SKILL.md) | Écrire des tests ciblés selon le langage | test-engineer |
| [browser-testing](skills/browser-testing/SKILL.md) | Préparer des tests navigateur, Playwright si disponible | test-engineer |
| [context-management](skills/context-management/SKILL.md) | Limiter le contexte aux informations pertinentes | Tous |
| [project-memory](skills/project-memory/SKILL.md) | Rechercher et capitaliser les connaissances validées | Tous |
| [cross-review](skills/cross-review/SKILL.md) | Comparer des revues indépendantes Claude/Codex | reviewer |
| [release-management](skills/release-management/SKILL.md) | Préparer versions, changelog et vérifications | documentation-engineer |
| [seo-geo-audit](skills/seo-geo-audit/SKILL.md) | Contrôler l'indexabilité et les données structurées | reviewer |

Source commune : `skills/` ; miroirs natifs : `.claude/skills/` et `.agents/skills/`. Un skill est une procédure, pas un programme autonome.

## Profils

Python et JavaScript/TypeScript disposent de profils et de contrôles exécutables. La cartographie Python utilise AST ; celle de JavaScript est un inventaire de fichiers. Les contrôles PHP restent inchangés.

| Profil | Spécificités | Activation |
| --- | --- | --- |
| [php-core](profiles/php-core.md) | PHP natif, Composer, PSR, typage | Automatique pour PHP ou fallback historique |
| [symfony](profiles/symfony.md) | DI, Doctrine, Twig, Messenger, sécurité | Auto via Composer ou explicite |
| [magento](profiles/magento.md) | Modules, service contracts, plugins, observers, cache, indexeurs | Auto via Composer ou explicite |
| [laravel](profiles/laravel.md) | Eloquent, queues, middleware, Artisan | Auto via Composer ou explicite |
| [api-rest](profiles/api-rest.md) | OpenAPI, autorisations, idempotence, contrats | Explicite |
| [aws](profiles/aws.md) | IAM, observabilité, IaC, cache et déploiement | Explicite |
| [python-core](profiles/python-core.md) | Python, PEP 8, AST, tests et analyse | Auto ou explicite |
| [django](profiles/django.md) | ORM, migrations, sécurité | Auto selon dépendances ou explicite |
| [fastapi](profiles/fastapi.md) | API, Pydantic, async, OpenAPI | Auto selon dépendances ou explicite |
| [flask](profiles/flask.md) | Blueprints, extensions, sessions | Auto selon dépendances ou explicite |
| [javascript-core](profiles/javascript-core.md) | Node.js, modules, lint et tests | Auto ou explicite |
| [typescript](profiles/typescript.md) | Types et tsconfig | Auto ou explicite |
| [react](profiles/react.md) | Composants et hooks | Auto ou explicite |
| [vue](profiles/vue.md) | Composants et réactivité | Auto ou explicite |
| [nextjs](profiles/nextjs.md) | Routage, rendu et cache | Auto ou explicite |
| [docker](profiles/docker.md) | Dockerfile, Compose, isolation | Auto selon fichiers racine ou explicite |
| [terraform](profiles/terraform.md) | IaC, modules, état, IAM | Auto selon fichiers .tf racine ou explicite |
| [seo-geo](profiles/seo-geo.md) | Robots, sitemap, canonical, JSON-LD, rendu | Explicite |

Les profils actifs sont listés dans `.ai-toolkit/profile.md`. Respecter les versions et frameworks réellement déclarés par le projet. Le nom historique du dépôt est conservé pour ne pas casser les URLs existantes.

## Mémoire

| Note | Contenu |
| --- | --- |
| [PROJECT.md](memory/PROJECT.md) | Contexte, versions et commandes |
| [ARCHITECTURE.md](memory/ARCHITECTURE.md) | Composants et contrats |
| [DECISIONS.md](memory/DECISIONS.md) | Décisions proposées et acceptées |
| [LESSONS_LEARNED.md](memory/LESSONS_LEARNED.md) | Causes et solutions vérifiées |
| [KNOWN_ISSUES.md](memory/KNOWN_ISSUES.md) | Anomalies et état |
| [PROGRESS.md](memory/PROGRESS.md) | Avancement et validations |
| [TASK_PLAN.md](memory/TASK_PLAN.md) | Plan et critères |
| [FINDINGS.md](memory/FINDINGS.md) | Preuves et incertitudes |

Les notes sont indexées localement. Les résumés proposés exigent une approbation ; le hook SessionStart Claude est facultatif. Codex utilise la reprise manuelle. Aucun transcript brut n'est collecté.

## Cycle V3

![Cycle de développement V3 : du brief au commit validé, ou correction et rollback](docs/diagrams/cycle-v3.svg)

[Source Mermaid modifiable](docs/diagrams/cycle-v3.mmd).

Le modèle peut proposer un patch ; il ne l'applique pas sans validation. Un worktree n'est pas une sandbox. Utiliser uniquement un environnement de test fiable, avec dépendances de test disponibles, sans accès ni données de production. Les contrôles sélectionnés bloquent le commit lorsqu'ils échouent ou sont incomplets. Aucun push ni merge automatique.

### Exemple pratique (V3)

```bash
# Depuis le projet cible équipé du toolkit
python3 .ai-toolkit/runtime/cli.py workspace-create feature-x --apply
python3 .ai-toolkit/runtime/cli.py workspace-patch feature-x patch.diff
# Relire le patch et utiliser l'empreinte affichée.
python3 .ai-toolkit/runtime/cli.py workspace-patch feature-x patch.diff --apply --confirm-sha SHA
# Provisionner les outils de test dans le worktree, puis prévisualiser et contrôler.
python3 .ai-toolkit/runtime/cli.py workspace-quality feature-x --checks auto
python3 .ai-toolkit/runtime/cli.py workspace-quality feature-x --checks auto --execute
python3 .ai-toolkit/runtime/cli.py workspace-commit feature-x --message "feat: change" --approve
```

Consulter le [guide V3](docs/v3.md) avant exécution. Le rollback concerne seulement un patch non commité.

## Commandes

**V4 : sélection automatique** — `quality-run --checks auto` ou `workspace-quality NOM --checks auto` prévisualise les contrôles selon les métadonnées et fichiers suivis ; `--execute` les lance. C'est le nouveau défaut. `stack` détaille la sélection. Les audits réseau sont exclus du mode auto et doivent être demandés explicitement avec `--allow-network`. Une sélection automatique ne constitue pas une garantie de couverture complète. Voir [guide multilangage](docs/multilang.md).

**Infrastructure :** `quality-run --checks hadolint,compose-config,terraform-fmt,terraform-validate --execute` selon les outils et fichiers disponibles. Aucun build, déploiement, init ou apply automatique. Voir [Infrastructure](docs/infrastructure.md).

**JavaScript/TypeScript :** `quality-run --checks eslint,prettier,tsc,vitest --execute` si ces outils sont installés et pertinents. `node-syntax` vérifie les fichiers JS ; `npm-audit` exige `--allow-network`. Voir [JavaScript](docs/javascript.md).

**Python :** `quality-run --checks python-syntax,pytest,ruff,ruff-format,mypy,bandit --execute`. Utiliser l'interpréteur de l'environnement virtuel contenant les outils. `pip-audit` exige aussi `--allow-network`. Les outils absents bloquent le gate. Voir [Python](docs/python.md).

Toutes les commandes ci-dessous sont préfixées par `python3 .ai-toolkit/runtime/cli.py`, depuis le projet cible. Utiliser `--help` pour les options. Les exemples de confirmation (`ID`, `SHA`, `X.Y.Z`) sont à remplacer par des valeurs vérifiées.

### Mémoire et contexte

| Commande | Utilité | Effet |
| --- | --- | --- |
| `memory-index` | Indexer les huit notes Markdown dans SQLite FTS5 | Écrit l'index local |
| `memory-search "cache Redis"` | Rechercher dans les notes | Reconstruit l'index |
| `resume --query "cache" --budget 12000` | Récupérer un contexte borné | Local ; index si recherche |
| `memory-add DECISIONS "Décision" --apply` | Ajouter une note | Écriture explicite |
| `session-submit DECISIONS "Résumé"` | Soumettre un résumé à validation | Écrit un candidat |
| `session-list` | Afficher les candidats | Lecture |
| `session-decide ID --approve` | Accepter un résumé ; --reject pour refuser | Écriture explicite |

### Workflow et IA

| Commande | Utilité | Effet |
| --- | --- | --- |
| `workflow-start "Fonctionnalité"` | Démarrer un workflow | Écrit l'état |
| `workflow-status` | Consulter l'étape active | Lecture |
| `workflow-advance discovery --evidence "Inventaire"` | Valider une étape ; --approve pour les jalons protégés | Écrit l'état |
| `automate brief.md --provider claude` | Préparer la chaîne de sept rôles ; --execute et --confirm-sha pour lancer | Réseau si exécution |
| `automation-status` | Consulter les résultats de la chaîne | Lecture |
| `review --base main --head HEAD` | Préparer une revue croisée ; --execute pour lancer | Réseau si exécution |
| `patch-propose brief.md --provider codex` | Préparer la génération d'un patch ; --execute et --confirm-sha pour lancer | Réseau si exécution |

### Git et worktrees

| Commande | Utilité | Effet |
| --- | --- | --- |
| `workspace-create feature-x` | Préparer la branche isolée ; --apply pour créer | Git local sur accord |
| `workspace-list` | Lister les worktrees gérés | Lecture |
| `workspace-patch feature-x patch.diff` | Contrôler le patch ; --apply et --confirm-sha pour appliquer | Git local sur accord |
| `workspace-quality feature-x --checks lint` | Préparer les contrôles ; --execute pour lancer | Exécute sur accord |
| `workspace-commit feature-x --message "feat: change" --approve` | Créer un commit après contrôle réussi | Git local sur accord |
| `workspace-rollback feature-x --approve` | Annuler le patch non commité vérifié | Git local sur accord |
| `workspace-remove feature-x --approve` | Retirer le worktree propre, conserver la branche | Git local sur accord |

### Qualité et diagnostic

| Commande | Utilité | Effet |
| --- | --- | --- |
| `stack` | Détecter les profils selon les métadonnées du projet | Lecture |
| `map` | Inventorier PHP, Python (AST), JS/TS et IaC | Lecture statique |
| `quality --save` | Contrôler la syntaxe des PHP suivis et sauvegarder le rapport | Exécution de lint |
| `quality-run --checks lint,phpunit,phpstan,php-cs-fixer` | Préparer les contrôles ; --execute pour lancer | Exécute sur accord |
| `quality-import phpunit build/junit.xml --apply` | Importer JUnit, PHPStan ou Composer Audit | Écriture explicite |
| `health` | Inspecter les outils ; --execute pour sondes IA | Réseau si exécution |
| `usage` | Afficher les tokens déclarés par les CLI | Lecture |
| `dashboard` | Afficher l'état du projet en JSON | Lecture |
| `dashboard-html` | Générer le rapport HTML hors ligne | Écrit un fichier local |

### Intégrations

| Commande | Utilité | Effet |
| --- | --- | --- |
| `mcp claude context7` | Préparer une configuration ; --apply pour Claude | Configuration sur accord |
| `mcp-probe` | Préparer la sonde Context7 ; --execute pour envoyer | Réseau si exécution |
| `hook` | Préparer un hook pre-commit ; --apply pour activer | Configuration sur accord |
| `session-hook` | Préparer la reprise Claude ; --apply pour activer | Configuration sur accord |
| `plugin-list` | Lister le catalogue et les versions enregistrées | Lecture |
| `plugin-lock playwright X.Y.Z` | Préparer un verrou de version ; --apply pour enregistrer | Métadonnées sur accord |

## Intégrations

| Intégration | Usage | État |
| --- | --- | --- |
| [Context7](https://github.com/upstash/context7) | Documentation versionnée, exemple MCP HTTP | Configuration facultative ; sonde disponible, non testée en réel |
| [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Tests navigateur | Version exacte à approuver ; configuration facultative |
| Claude Code | Agents, skills, propositions, session hook | Configuration présente ; authentification à tester |
| OpenAI Codex | Agents, skills, propositions, revue | Configuration présente ; authentification à tester |
| PHPUnit / PHPStan / PHP-CS-Fixer | Contrôles locaux et CI | Exécution si outils installés ; rapports PHPUnit et PHPStan importables |
| Composer Audit | Dépendances vulnérables et abandonnées | Exécution avec autorisation réseau ; import JSON |

[Correspondance des plugins d'origine](docs/plugin-mapping.md) · [Configuration MCP](integrations/README.md) · [Catalogue runtime](runtime/catalog.py). Aucun plugin tiers n'est automatiquement téléchargé ni exécuté par l'installateur.

## Structure

```text
agents/                 # Contrats des agents
skills/                 # Compétences canoniques
profiles/               # Règles des technologies
memory/                 # Modèles de notes
.claude/                # Agents et skills Claude
.codex/                 # Agents et configuration Codex
.agents/skills/         # Skills natifs Codex
runtime/                # CLI et moteurs Python
scripts/                # Installateur, mise à jour, diagnostic
workflows/              # Processus de livraison
standards/              # Référentiels multilangages
integrations/           # Exemples MCP
hooks/                  # Contrôle PHP local
templates/              # ADR, tickets, CI
tests/                  # Tests automatisés
docs/                   # Guides et badges
.github/workflows/      # CI et workflow qualité réutilisable
VERSION                 # Version du code
CHANGELOG.md            # Historique
```

## Validation

```bash
python3 scripts/validate.py
python3 -m unittest discover -s tests -v
```

La CI du toolkit valide les fichiers, l'installation, la logique locale, les fixtures Git et les simulations de fournisseurs. Elle ne démontre pas une session authentifiée Claude/Codex, une connexion MCP ou une exécution qualité complète sur une application réelle. Le [workflow PHP réutilisable](.github/workflows/php-quality-reusable.yml) et son [exemple](templates/github/php-quality.yml.example) sont à adapter au projet.

## Versions

| Version | Fonctionnalité principale | Statut |
| --- | --- | --- |
| V1 | Six agents PHP/Symfony | Historique |
| 2.0.0 | Agents, skills et profils | Fusionnée |
| 2.1.0 | Mémoire, runtime, workflows | Inclus dans V2.2 |
| 2.2.0 | Orchestration conseil, tokens, rapports, dashboard | Fusionnée dans main |
| 3.0.0 | Worktrees, patches, quality gates et catalogue | [PR #3](https://github.com/gabi77/IA-agent-project-php/pull/3) · [Releases](https://github.com/gabi77/IA-agent-project-php/releases) |
| 3.0.1 | Diagramme SVG compatible mobile | Correctif documentaire |
| 3.1.0 | Socle multilangage et détection de projets hybrides | Évolution |
| 3.2.0 | Python, Django, FastAPI, Flask, qualité et AST | Évolution |
| 3.3.0 | Node.js, TypeScript, React, Vue, Next.js | Évolution |
| 3.4.0 | Docker, Terraform et contrôles IaC | Évolution |
| 4.0.0 | Socle multilangage unifié et quality gate auto | Évolution majeure |

La version du fichier `VERSION` décrit le code de la branche. Seuls les tags et les releases publiés apparaissent dans [Releases GitHub](https://github.com/gabi77/IA-agent-project-php/releases).

## Documentation

- [Guide multilangage V4](docs/multilang.md) · [Python](docs/python.md) · [JavaScript/TypeScript](docs/javascript.md) · [Infrastructure](docs/infrastructure.md) · [Publication des releases](docs/releases.md).

| Guide | Contenu |
| --- | --- |
| [Runtime](docs/runtime.md) | Mémoire, workflows et commandes locales |
| [Industrialisation V2.2](docs/industrialisation.md) | Orchestration, tokens, rapports |
| [V3](docs/v3.md) | Worktrees, quality gates et intégrations |
| [Plugins](docs/plugin-mapping.md) | Origine et adaptation des extensions |
| [Delivery](workflows/delivery.md) | Règles de livraison |
| [Changelog](CHANGELOG.md) | Évolutions par version |
| [Documentation V1](docs/v1-reference.md) | Référence historique |

## Licence

[MIT](LICENSE). Documentation officielle : [Claude Code](https://code.claude.com/docs/en/skills), [Codex](https://developers.openai.com/codex/skills), [PHP-FIG](https://www.php-fig.org/psr/).
