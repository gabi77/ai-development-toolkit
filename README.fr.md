# AI Development Toolkit

[English](README.md) | Français

[![Version 6.9.0](docs/badges/version.svg)](VERSION) [![PHP 8.4+](docs/badges/php.svg)](profiles/php-core.md) [![Python 3.11+](docs/badges/python.svg)](scripts/install.py) [![MIT](docs/badges/license.svg)](LICENSE)

[![Claude Code](docs/badges/claude.svg)](docs/industrialisation.md) [![Codex](docs/badges/codex.svg)](docs/industrialisation.md) [![10 agents](docs/badges/agents.svg)](agents/) [![18 skills](docs/badges/skills.svg)](skills/) [![18 profiles](docs/badges/profiles.svg)](profiles/) [![66 CLI commands](docs/badges/cli.svg)](runtime/cli.py)

[![Node.js: supported](docs/badges/node.svg)](standards/javascript.md) [![TypeScript: supported](docs/badges/typescript.svg)](profiles/typescript.md) [![Docker: supported](docs/badges/docker.svg)](profiles/docker.md) [![Terraform: supported](docs/badges/terraform.svg)](profiles/terraform.md)

[![Quality engine: adaptive](docs/badges/adaptive.svg)](docs/adaptive-quality.md) [![SkillSpector: 2.13.9](docs/badges/skillspector.svg)](docs/skill-security.md) [![Release gate: required](docs/badges/security-gate.svg)](docs/releases.md) [![PHP CI: 8.4 / 8.5 / 8.6](docs/badges/php-matrix.svg)](.github/workflows/validate.yml)

[![Bitbucket: example](docs/badges/bitbucket.svg)](templates/bitbucket/bitbucket-pipelines.yml.example) [![MCP: optional](docs/badges/mcp.svg)](integrations/README.md)

[![Extension catalogue: 25](docs/badges/extensions.svg)](docs/extensions.md) [![Architecture graph: import](docs/badges/graph.svg)](integrations/understand-anything/README.md) [![Design tokens: import / diff](docs/badges/design.svg)](integrations/design-extract/README.md)

[![PHP runtime: local / Docker](docs/badges/php-runtime.svg)](docs/php-runtime.md)

[![PHP guidance: framework-aware](docs/badges/php-guidance.svg)](docs/php-guidance.md)

[![Skills: selectable](docs/badges/skill-selection.svg)](docs/skill-selection.md)

[![Layout: modular / central](docs/badges/modular-layout.svg)](docs/modular-layout.md)

[![Migration: assisted](docs/badges/migration.svg)](docs/migration.fr.md)

[![Config audit: static](docs/badges/config-audit.svg)](docs/config-security.fr.md)

[![CI](https://github.com/gabi77/ai-development-toolkit/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/gabi77/ai-development-toolkit/actions/workflows/validate.yml) · [Versions publiées](https://github.com/gabi77/ai-development-toolkit/releases) · [Changelog](CHANGELOG.md)

Agents, skills et outils locaux de développement pour Claude Code et OpenAI Codex. Le projet est né autour de PHP/Symfony ; il prend aussi en charge Python, JavaScript/TypeScript et les projets d’infrastructure. Une seule installation suffit pour un projet hybride.

Le toolkit s’installe dans le dépôt cible. Il ne remplace ni le framework, ni les tests, ni la CI existante. Les outils tiers restent à installer séparément.

## Le toolkit en un coup d’œil

| Fonctionnalité | Contenu |
| --- | --- |
| Agents et skills | 10 contrats d’agents, 18 skills canoniques et 36 copies natives identiques pour Claude Code et Codex |
| Découverte du projet | 18 profils, détection des versions PHP/Python/Node.js/TypeScript/Terraform/Docker et diagnostic des contraintes |
| Qualité | Sélection automatique des contrôles, respect des configurations, blocage des incompatibilités avérées et rapports locaux |
| Modifications contrôlées | Proposition facultative de patch, validation humaine, worktrees Git isolés, commits locaux et retour arrière |
| Mémoire locale | Huit modèles de notes Markdown, recherche SQLite, résumés approuvés et tableau de bord hors ligne |
| Sécurité des skills | SkillSpector 2.13.9 épinglé, audit statique, intégrité des copies, rapport lié au SHA-256 et contrôle facultatif à l’installation |
| Publication | Matrice PHP et audit obligatoires sur le même commit ; vérification exacte de l’exécution CI |
| Intégrations | Catalogue de 25 extensions, ponts locaux Understand Anything et Design Extract, guides MCP et plugins facultatifs |
| Portabilité | 66 commandes CLI, GitHub Actions, exemple Bitbucket, Git local et CI des autres hébergeurs |

## Installation

Prérequis : Git et Python 3.11+ (avec SQLite FTS5 pour la recherche dans la mémoire). Installer séparément le client IA et les outils du projet. Pour figer la version, sélectionner un tag publié avant l’installation.

```bash
git clone https://github.com/gabi77/ai-development-toolkit.git ai-development-toolkit
cd ai-development-toolkit
python3 scripts/install.py /path/to/project --layout central --profile auto
python3 scripts/install.py /path/to/project --layout central --profile auto --apply
```

La première commande prévisualise les changements, la seconde les applique. Lancer ensuite le client IA depuis le projet cible. Les profils actifs sont consignés dans `.ai-toolkit/profile.md`.

### Installation compacte et modulaire

Pour un nouveau projet, utiliser `--layout central`. Les installations existantes conservent leur disposition ; le mode historique reste le défaut de la CLI pour préserver la compatibilité. Le dépôt contient toujours le catalogue complet, mais l'installateur permet de sélectionner individuellement les agents, skills et modules optionnels.

```bash
python3 scripts/install.py /path/to/project \
  --layout central --profile auto --engines claude \
  --agents reviewer,security-auditor,performance-auditor \
  --skills project-discovery,dependency-audit,unit-testing \
  --components none
```

Cette commande prévisualise une installation compacte orientée revue, sans mémoire, modèles documentaires ni fichiers de hooks. Ajouter `--apply` après examen. Sélectionner éventuellement les modules avec `--components memory,templates,hooks` ; ils sont tous sélectionnés par défaut. Utiliser `--agents all` ou `--agents none` pour retenir tous les rôles ou aucun agent natif.

```text
project/
├── AGENTS.md                   # Consignes du projet / référence
├── CLAUDE.md                   # Uniquement pour Claude
├── .claude/agents/             # Agents Claude sélectionnés
├── .claude/skills/             # Skills Claude sélectionnés
├── .ai-toolkit/
│   ├── AGENTS.md               # Consignes du toolkit
│   ├── agents/                 # Contrats sélectionnés
│   ├── skills/                 # Skills canoniques sélectionnés
│   ├── standards/
│   ├── profiles/
│   ├── workflows/
│   ├── runtime/
│   ├── profile.md
│   ├── manifest.json
│   └── state/                  # Rapports et sauvegardes ignorés par Git
└── templates/                  # Dossier applicatif existant, intact
```

Avec Codex, les fichiers natifs sélectionnés restent dans `.codex/agents/` et `.agents/skills/`. Les modules facultatifs et les guides d'intégration choisis résident dans `.ai-toolkit/` en mode central. Aucun hook ni MCP n'est activé automatiquement. Vérifier la sélection avec `installation-status` ou `doctor.py`. Un changement de disposition sur un manifeste existant est refusé pour éviter toute migration destructive. Voir le [guide de disposition modulaire](docs/modular-layout.md).

## Technologies prises en charge

| Projet | Profils | Contrôles disponibles |
| --- | --- | --- |
| PHP | [php-core](profiles/php-core.md), [symfony](profiles/symfony.md), [magento](profiles/magento.md), [laravel](profiles/laravel.md) | `lint`, `phpunit`, `phpstan`, `php-cs-fixer`, `composer-platform`, `composer-audit` |
| Python | [python-core](profiles/python-core.md), [django](profiles/django.md), [fastapi](profiles/fastapi.md), [flask](profiles/flask.md) | `python-syntax`, `pytest`, `ruff`, `ruff-format`, `mypy`, `bandit`, `pip-audit` |
| JavaScript / TypeScript | [javascript-core](profiles/javascript-core.md), [typescript](profiles/typescript.md), [react](profiles/react.md), [vue](profiles/vue.md), [nextjs](profiles/nextjs.md) | `node-syntax`, `eslint`, `prettier`, `tsc`, `vitest`, `jest`, `npm-audit` |
| Infrastructure | [docker](profiles/docker.md), [terraform](profiles/terraform.md) | `hadolint`, `compose-config`, `terraform-fmt`, `terraform-validate` |
| Transverse | [aws](profiles/aws.md), [api-rest](profiles/api-rest.md), [seo-geo](profiles/seo-geo.md) | — |

La détection repose sur les métadonnées racine, les dépendances et des indices bornés de sources PHP. Pour un monorepo imbriqué, choisir les profils explicitement ou installer le toolkit par sous-projet. AWS, API REST et SEO/GEO sont des profils documentaires, sans audit cloud ou réseau automatique. Pour les nouveaux projets PHP, le socle recommandé est **PHP 8.4+**. PHP 8.5, 8.6 et les versions stables ultérieures peuvent être proposées selon les compatibilités. Les projets existants conservent leur version minimale déclarée jusqu’à validation d’une migration. Voir le [calendrier officiel PHP](https://www.php.net/supported-versions.php). La matrice CI du toolkit cible PHP 8.4, 8.5 et 8.6 ; elle ne certifie pas toutes les applications ni tous les frameworks.

Exemples :

```bash
python3 scripts/install.py /path/to/project --profile python-core,fastapi --apply
python3 scripts/install.py /path/to/project --profile magento,typescript,aws --apply
python3 scripts/install.py /path/to/project --layout central --profile auto --engines codex --apply
```

### Standards PHP adaptés au framework

`AGENTS.md` devient un contrat commun concis. Les projets PHP utilisent [le standard PHP commun](standards/php.md) ; les règles de framework sont séparées : [Symfony](standards/symfony.md), [Magento](standards/magento.md), [Laravel](standards/laravel.md). Le profil actif installé indique les standards pertinents. Une bibliothèque Symfony ou Magento isolée, ou un framework déclaré uniquement en dépendance de développement, ne déclenche pas automatiquement un profil d'application complet.

```bash
python3 .ai-toolkit/runtime/cli.py php-detect
python3 .ai-toolkit/runtime/cli.py php-compatibility --target 8.5.0
```

Le diagnostic distingue les contraintes déclarées, PHP observé, les versions verrouillées des frameworks/composants et les exigences PHP des outils sélectionnés. PHP 8.5 observé avec un minimum déclaré de 8.2 n'est pas une incompatibilité en soi ; le support du minimum doit encore être testé. Une incompatibilité avérée avec les exigences verrouillées de PHPStan, PHPUnit ou PHP-CS-Fixer bloque l'outil concerné, sans bloquer le lint indépendant. Aucune réécriture des versions cibles ni installation de framework. Voir le [guide des standards PHP adaptatifs](docs/php-guidance.md).

## Agents

| Agent | Rôle | Périmètre prévu |
| --- | --- | --- |
| [implementer](agents/implementer.md) | Fonctionnalités et corrections | Code |
| [refactorer](agents/refactorer.md) | Refactoring à comportement constant | Code |
| [naming-psr](agents/naming-psr.md) | Conventions de nommage et de style ; PSR pour PHP | Code |
| [reviewer](agents/reviewer.md) | Revue indépendante du diff | Lecture seule |
| [security-auditor](agents/security-auditor.md) | Audit de sécurité applicative | Lecture seule |
| [test-engineer](agents/test-engineer.md) | Tests et analyse des échecs | Tests |
| [architect](agents/architect.md) | Architecture, interfaces, dépendances | Lecture seule |
| [planner](agents/planner.md) | Découpage des tâches et critères d’acceptation | Lecture seule |
| [performance-auditor](agents/performance-auditor.md) | Analyse des performances et ressources | Lecture seule |
| [documentation-engineer](agents/documentation-engineer.md) | Documentation, décisions et notes de version | Docs |

Les modifications sont soumises aux autorisations prévues par chaque rôle. Les permissions effectives dépendent du client IA ; les instructions des agents ne constituent pas une sandbox. Le nom historique `naming-psr` est conservé pour la compatibilité.

## Skills

| Skill | Fonction |
| --- | --- |
| [project-discovery](skills/project-discovery/SKILL.md) | Examiner les métadonnées et outils du projet |
| [architecture-mapping](skills/architecture-mapping/SKILL.md) | Cartographier les composants et dépendances |
| [task-planning](skills/task-planning/SKILL.md) | Définir les tâches et critères d’acceptation |
| [technical-specification](skills/technical-specification/SKILL.md) | Formaliser les exigences et contraintes |
| [jira-ticket](skills/jira-ticket/SKILL.md) | Préparer des tickets exploitables |
| [clean-code](skills/clean-code/SKILL.md) | Réduire la complexité inutile |
| [php-upgrade](skills/php-upgrade/SKILL.md) | Vérifier la compatibilité des mises à niveau PHP |
| [dependency-audit](skills/dependency-audit/SKILL.md) | Examiner les dépendances |
| [sql-optimization](skills/sql-optimization/SKILL.md) | Analyser les requêtes et accès aux données |
| [api-design](skills/api-design/SKILL.md) | Concevoir et préserver les contrats d’API |
| [security-review](skills/security-review/SKILL.md) | Examiner la sécurité applicative |
| [unit-testing](skills/unit-testing/SKILL.md) | Écrire des tests de non-régression ciblés |
| [browser-testing](skills/browser-testing/SKILL.md) | Préparer les tests navigateur |
| [context-management](skills/context-management/SKILL.md) | Limiter le contexte aux informations utiles |
| [project-memory](skills/project-memory/SKILL.md) | Retrouver et consigner les notes approuvées |
| [cross-review](skills/cross-review/SKILL.md) | Comparer des revues indépendantes |
| [release-management](skills/release-management/SKILL.md) | Préparer les versions et vérifications |
| [seo-geo-audit](skills/seo-geo-audit/SKILL.md) | Vérifier l’indexabilité et les données structurées |

Dans ce dépôt, les fichiers de référence sont dans `skills/`. En mode central, les skills canoniques sélectionnés sont installés dans `.ai-toolkit/skills/` ; les copies natives restent dans les chemins de découverte des clients. Un skill est une procédure, pas un programme exécutable.

### Sélection des skills et coexistence avec les extensions

Les 18 skills canoniques restent disponibles, mais tu peux choisir uniquement ceux adaptés au projet. L'installateur affiche les noms détectés, les noms externes déclarés et les recouvrements fonctionnels possibles. Une collision bloque l'installation, même avec --force.

```bash
python3 scripts/install.py /path/to/project --engines claude --exclude-skills security-review,seo-geo-audit,cross-review
python3 scripts/install.py /path/to/project --engines claude --skills project-discovery,unit-testing,dependency-audit
python3 .ai-toolkit/runtime/cli.py skill-inventory
```

Ajouter --apply après examen de la prévisualisation. La sélection est enregistrée dans le manifeste et conservée lors des mises à jour. Les skills tiers restent intacts. L'option --known-skill-names permet de déclarer les noms issus des profils personnels ou plugins sans lire ces répertoires. Dans une installation existante, déplacer ou retirer manuellement les fichiers gérés désélectionnés après vérification : aucune suppression automatique. Voir le [guide des sélections et collisions](docs/skill-selection.md). L'audit de publication du dépôt couvre toujours les 18 skills sources et vérifie aussi le contenu complet de l'installation centralisée.

## Contrôles qualité

```bash
cd /path/to/project
python3 .ai-toolkit/runtime/cli.py stack
python3 .ai-toolkit/runtime/cli.py quality-run --checks auto
python3 .ai-toolkit/runtime/cli.py quality-run --checks auto --execute
```

Le mode `auto` sélectionne les contrôles à partir des métadonnées racine et des sources suivies par Git. Vérifier la sélection avant de lancer les commandes. Un outil sélectionné mais absent bloque le contrôle. Les audits réseau (`composer-audit`, `pip-audit`, `npm-audit`) doivent être demandés explicitement avec `--allow-network`. Utiliser un environnement de test fiable : les tests et configurations peuvent exécuter du code. Un contrôle réussi ne couvre que les vérifications sélectionnées.

### PHP dans Docker ou Docker Compose

PHP n'a plus besoin d'être installé sur l'hôte si le conteneur de développement local dispose des outils nécessaires. PHP local reste le choix par défaut ; l'exécution dans un conteneur est explicite.

```bash
python3 .ai-toolkit/runtime/cli.py php-detect --php-runtime compose --php-service php --php-workdir /app --probe
python3 .ai-toolkit/runtime/cli.py quality-run --checks lint,phpstan,php-cs-fixer --php-runtime compose --php-service php --php-workdir /app
python3 .ai-toolkit/runtime/cli.py quality-run --checks lint,phpstan,php-cs-fixer --php-runtime compose --php-service php --php-workdir /app --execute
```

Adapter le service et le répertoire au conteneur local de développement. La prévisualisation ne contacte pas le démon Docker. Le toolkit vérifie le conteneur actif, le montage exact du projet et la version PHP réellement observée. Il ne crée ni ne démarre de conteneur, ne télécharge pas d'image et n'installe aucune dépendance. Voir le [guide des runtimes PHP](docs/php-runtime.md).

## Contrôles adaptés aux versions

Le runtime relève les versions locales et les contraintes déclarées avant les contrôles qualité. Il conserve les configurations existantes plutôt que d'imposer les règles de la dernière version installée.

| Technologie | Informations analysées | Adaptation |
| --- | --- | --- |
| PHP | CLI, contraintes et plateforme Composer, dépendances verrouillées sélectionnées, version épinglée | Vérification locale des contraintes, plateforme Composer, règles PHPStan et style existantes |
| Python | Interpréteur, requires-python, contrainte Poetry, réglages Ruff/Mypy | Vérification des contraintes et grammaire AST au minimum connu, dans la mesure du possible |
| Node.js | Version locale, engines.node, versions épinglées, frameworks déclarés | Blocage des incompatibilités avérées ; respect de l'outillage |
| TypeScript | Métadonnées du compilateur installé, dépendance déclarée, target/module tsconfig | Vérification de la contrainte du compilateur ; tsc et configuration du projet |
| Terraform / Docker | CLI locale, indices required_version et images | Validation native en environnement fiable ; les déclarations ne prouvent pas le runtime |

```bash
python3 .ai-toolkit/runtime/cli.py environment
python3 .ai-toolkit/runtime/cli.py compatibility --language php --target 8.5
python3 .ai-toolkit/runtime/cli.py compatibility --language python --target 3.13
python3 .ai-toolkit/runtime/cli.py quality-run --checks auto
```

Une incompatibilité avérée bloque les contrôles concernés. Les expressions complexes, configurations héritées et versions de déploiement non observées restent à vérifier. Le diagnostic n'est pas un solveur de dépendances. Voir le [guide du moteur adaptatif](docs/adaptive-quality.md).

## Cycle de développement

![Cycle de développement : détection, planification, patch approuvé, worktree, contrôles adaptatifs et commit local](docs/diagrams/cycle-v4.2.fr.svg)

[Source du diagramme](docs/diagrams/cycle-v4.2.fr.mmd) · [Guide des worktrees](docs/v3.md)

Les agents peuvent proposer un patch. Son application exige une revue du diff et la confirmation de son empreinte SHA-256. Un worktree sépare les fichiers de travail, pas les permissions d’exécution. Aucun push, merge ni déploiement automatique. Les dépendances de test du worktree doivent être installées séparément.

## Mémoire et rapports

Les huit fichiers Markdown de `memory/` conservent le contexte, l’architecture, les décisions, les enseignements, les anomalies, l’avancement, le plan et les constats. SQLite indexe ces notes, sans collecter les transcriptions brutes des conversations. Les résumés sont soumis à approbation. Un hook Claude SessionStart facultatif charge un contexte limité ; la reprise Codex reste manuelle.

Le tableau de bord hors ligne réunit l’avancement, les tokens déclarés, les diagnostics d’environnement enregistrés, les résultats qualité et le dernier rapport de sécurité des skills avec son état de validité et les synthèses des artefacts d’architecture et de design importés, ainsi que l'état de l'audit des configurations. Pour le générer :

```bash
python3 .ai-toolkit/runtime/cli.py dashboard-html
```

Ouvrir `.ai-toolkit/state/dashboard.html` dans un navigateur. Les notes et rapports privés ne doivent pas être publiés.

## Serveurs MCP recommandés

Inutile d'activer tous les MCP sur chaque projet. Choisir les serveurs en fonction du travail à réaliser ; le toolkit local n'en dépend pas.

| Serveur | Usage | Prise en charge |
| --- | --- | --- |
| [Context7](https://github.com/upstash/context7) | Documentation des bibliothèques et frameworks ; vérifier la version cible avant de coder | Recommandé pour la plupart des stacks ; exemples de configuration fournis |
| [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Vérifications interactives dans le navigateur, tests web et reproduction de régressions | Recommandé pour les projets web ; exemples de configuration fournis |
| [Context Mode](https://github.com/mksglu/context-mode) | Limiter les sorties volumineuses des tests, logs et explorations du code | Facultatif ; à comparer aux fonctions natives de contexte et de mémoire |
| [OpenSEO](https://github.com/every-app/open-seo) | Données SEO et recherche de mots-clés en complément des audits techniques | Facultatif pour les projets SEO/GEO ; configuration externe et coûts des données à examiner |

L’option `--integrations context7,playwright` copie les exemples de configuration. Design Extract propose une prévisualisation MCP pour un exécutable local vérifié par le mainteneur ; Context Mode utilise son propre mécanisme de plugin. Aucun paquet tiers n’est installé automatiquement. Voir le [guide des intégrations](integrations/README.md).

Avant activation, vérifier les versions, licences, permissions, données transmises et coûts. Pour les tests web, utiliser un navigateur isolé et des données fictives, sans identifiants de production ni paiement réel. Aucun de ces serveurs n'a encore fait l'objet d'un test d'intégration par le toolkit.

## Ponts vers les extensions facultatives

Le [catalogue des 25 extensions](docs/extensions.md) distingue les fonctionnalités natives, les ponts locaux, les plugins facultatifs et les candidats différés.

```bash
python3 .ai-toolkit/runtime/cli.py extension-list
python3 .ai-toolkit/runtime/cli.py extension-plan understand-anything
python3 .ai-toolkit/runtime/cli.py artifact-import graph .ua/knowledge-graph.json
python3 .ai-toolkit/runtime/cli.py artifact-import graph .ua/knowledge-graph.json --apply
python3 .ai-toolkit/runtime/cli.py architecture-query Payment
python3 .ai-toolkit/runtime/cli.py artifact-import design-tokens examples/design-tokens.json --apply
python3 .ai-toolkit/runtime/cli.py design-diff --baseline examples/baseline.json --candidate examples/design-tokens.json
python3 .ai-toolkit/runtime/cli.py artifact-status
```

Les chemins sont des exemples : les exports JSON locaux doivent déjà exister et être autorisés. Le toolkit ne génère pas les graphes externes et ne visite pas les sites web. Il vérifie un sous-ensemble borné des structures, enregistre leur SHA-256 et conserve les synthèses dans le dashboard local. Toute modification du graphe exige un nouvel import. Le comparateur de design compte les changements de valeurs et types explicites, sans certifier le rendu ni l’accessibilité.

Guides facultatifs : [Understand Anything](integrations/understand-anything/README.md), [Design Extract](integrations/design-extract/README.md), [Context Mode](integrations/context-mode/README.md), [Claude HUD](integrations/claude-hud/README.md), [Floorplan](integrations/floorplan/README.md) et [Elephant Goldfish](integrations/elephant-goldfish/README.md). Privilégier un seul outil de cartographie au départ. Le verrou de version reste déclaratif ; toute activation externe nécessite une revue et un accord distincts.

## Sécurité des skills

[NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector) est un scanner statique facultatif, indépendant des agents. L'adaptateur vérifie tous les fichiers des skills canoniques et l'identité des copies natives installées. L'analyse porte sur une copie temporaire, sans exécuter les skills ni solliciter de LLM.

```bash
python3 scripts/security-scan.py
python3 scripts/security-scan.py --execute
```

Installer séparément la version épinglée du scanner avec Python 3.13 ; consulter le [guide de sécurité](docs/skill-security.md). Par défaut, les recherches OSV sont dirigées vers des snapshots locaux plutôt que vers le service distant. Dans un projet équipé du toolkit, utiliser `security-scan --execute` et `security-status` via la CLI. Ajouter `--require-skill-audit` à l'installation ou à la mise à jour pour exiger un audit réussi avant l'écriture des fichiers gérés.

Depuis la v4.2.1, la CI du dépôt exige un audit SkillSpector réussi et la réussite des tests sur toute la matrice PHP avant de valider la publication. Le workflow de release vérifie également le résultat du contrôle pour le commit et la tentative de CI concernés. L'audit à l'installation locale reste facultatif. Le scanner ne constitue pas un audit complet des permissions, hooks, serveurs MCP et dépendances applicatives. Voir [SECURITY.md](SECURITY.md).

### Contrôle de sécurité des releases

![Publication : matrice PHP et SkillSpector sur le même commit, contrôle obligatoire, publication ou blocage](docs/diagrams/release-v4.2.fr.svg)

[Source du diagramme](docs/diagrams/release-v4.2.fr.mmd) · [Guide de publication](docs/releases.md)

Ce contrôle concerne les releases du dépôt du toolkit. Un audit en échec, incomplet, ignoré ou annulé bloque la publication automatique. La protection des fusions manuelles nécessite une règle de dépôt distincte.

### Audit des permissions, hooks et configurations MCP

La V5.2.0 ajoute un audit statique distinct. Il examine les déclarations locales Claude et Codex, les agents natifs, les transports MCP et indices de versions de paquets, les champs sensibles, les hooks clients et les hooks Git conventionnels. Il n'exécute pas le code inspecté et ne se connecte à aucun serveur MCP.

```bash
python3 .ai-toolkit/runtime/cli.py config-audit
python3 .ai-toolkit/runtime/cli.py config-audit --save
python3 .ai-toolkit/runtime/cli.py config-audit-status
python3 .ai-toolkit/runtime/cli.py config-audit --fail-on-review
```

L'audit est en lecture seule par défaut. Le rapport facultatif contient les identifiants de règles, gravités, sources ordinales et une empreinte de contenu, sans valeurs de configuration, commandes ni URL de serveurs. Un constat élevé ou une analyse incomplète bloque le contrôle ; les points à revoir restent visibles et peuvent également bloquer avec `--fail-on-review`. La CI GitHub obligatoire audite désormais le catalogue source et l'installation centralisée générée. Cet audit complète SkillSpector sans le remplacer. Les permissions effectives, réglages personnels ou administrés, plugins, hooks externes et comportements d'exécution ne sont pas résolus. Voir le [guide d'audit des configurations](docs/config-security.fr.md) ([version anglaise](docs/config-security.md)).

### Confidentialité IA (6.4.0)

Les appels automatisés externes sont bloqués par défaut. Définir une classification explicite par projet avec `privacy-policy`, contrôler les fichiers avec `privacy-check`, puis créer une copie détachée de fichiers sélectionnés via `privacy-snapshot`. La revue croisée exige désormais la confirmation de son SHA-256. Ces contrôles s'appliquent au runtime et à son hook SessionStart, pas aux sessions natives hors toolkit. Voir le [guide de confidentialité](docs/privacy-security.fr.md).


Depuis la V5.2.1, les fichiers modifiables par le groupe (par exemple 0664 sous Linux avec umask 002) donnent lieu à un constat de revue, sans bloquer le contrôle par défaut. Les fichiers modifiables par tous restent bloquants. Le mode strict bloque également l’écriture par le groupe ; vérifier séparément la composition et la confiance accordée au groupe. Régénérer les rapports de configuration V5.2.0 avec la nouvelle politique.

## Hébergement Git et CI

| Hébergeur Git | Toolkit local | CI |
| --- | --- | --- |
| GitHub | Oui | [GitHub Actions](.github/workflows/php-quality-reusable.yml) |
| Bitbucket Cloud | Oui | [Exemple de pipeline](templates/bitbucket/bitbucket-pipelines.yml.example) |
| GitLab | Oui | Job GitLab CI à configurer |
| Azure Repos / Git local | Oui | CI existante ou exécution locale |

Les fonctionnalités locales utilisent Git, pas les API des hébergeurs. La publication automatique des releases du toolkit reste propre à GitHub. L’exemple Bitbucket valide le toolkit lui-même ; l’adapter aux dépendances et aux contrôles de l’application cible. Aucun pipeline Bitbucket ni connexion réelle n’a été vérifié ici.

## Mise à jour

```bash
python3 scripts/doctor.py /path/to/project
python3 scripts/update.py /path/to/project
python3 scripts/update.py /path/to/project --apply
```

La mise à jour remplace les fichiers gérés restés inchangés, conserve les notes de mémoire modifiées et signale les conflits. Les documents d’instructions propres au projet sont préservés, complétés par les imports manquants et sauvegardés dans l’état local privé. `--force` ne peut pas écraser un fichier applicatif non géré. En cas d’erreur d’écriture ordinaire, le retour arrière restaure les écritures effectuées dans la mesure du possible ; un arrêt brutal, des modifications concurrentes ou un échec de restauration exigent une intervention manuelle. Examiner la prévisualisation. Les installations V1 sans manifeste exigent une fusion manuelle. Voir le [guide d’installation et de restauration](docs/safe-install.md).

### Migrer une installation historique

La migration est facultative. Les installations existantes peuvent continuer à recevoir les mises à jour en mode historique. La V5.1.0 ajoute une commande de migration assistée distincte, depuis la copie source du toolkit, pour les manifestes historiques 5.0.0, 5.0.1, 5.1.0, 5.2.0, 5.2.1, 5.2.2, 5.2.3, 5.3.0, 5.3.1, 5.4.0, 5.4.1, 5.5.0, 5.5.1 ou 5.6.0. Les versions antérieures doivent d'abord être vérifiées et mises à jour sur place. La protection de l'installateur classique reste inchangée.

```bash
python3 scripts/migrate.py /path/to/project migration-doctor
python3 scripts/migrate.py /path/to/project migration-plan
```

Examiner le plan et son empreinte SHA-256 exacte. Arrêter les sessions d'agents et écritures concurrentes, conserver une sauvegarde indépendante et réconcilier les réglages clients, hooks et skills externes. Ensuite, remplacer PLAN_SHA par l'empreinte approuvée :

```bash
python3 scripts/migrate.py /path/to/project migration-backup --confirm-sha PLAN_SHA --apply
python3 scripts/migrate.py /path/to/project migration-apply --confirm-sha PLAN_SHA --reviewed --apply
python3 scripts/migrate.py /path/to/project migration-verify --confirm-sha PLAN_SHA
```

La migration préserve les consignes appartenant au projet, copie les notes de mémoire identifiées mais non gérées sans supprimer les originaux, et bloque les personnalisations gérées ambiguës, fichiers gérés manquants et conflits de destination. Les skills sélectionnés, si présents, doivent réussir l'audit SkillSpector avant les écritures applicatives. Les hooks et réglages MCP ne sont pas modifiés automatiquement. La restauration explicite refuse d'écraser les changements ultérieurs. Voir le [guide de migration assistée](docs/migration.fr.md) ([version anglaise](docs/migration.md)) pour le périmètre, les prérequis et les limites de récupération. Les sept sous-commandes de migration, exécutées depuis la copie source, s'ajoutent aux 66 commandes du runtime installé.

## Documentation

| Guide | Contenu |
| --- | --- |
| [Référence CLI](docs/cli-reference.fr.md) | Les 66 commandes du runtime |
| [Standards PHP adaptatifs](docs/php-guidance.md) | PHP natif, standards des frameworks et diagnostic de versions |
| [Runtimes PHP](docs/php-runtime.md) | Exécution locale, Docker et Compose |
| [Qualité adaptative](docs/adaptive-quality.md) | Détection des versions, contraintes et contrôles |
| [Migration assistée](docs/migration.fr.md) | Plan lié au SHA-256, sauvegarde, application, vérification et restauration |
| [Architecture modulaire](docs/modular-layout.md) | Chemins centralisés, agents/modules et limites de migration |
| [Sélection des skills](docs/skill-selection.md) | Inventaire local, exclusions et règles de collision |
| [Sécurité des configurations](docs/config-security.fr.md) | Audit statique des agents, hooks et MCP |
| [Confidentialité IA](docs/privacy-security.fr.md) | Classification, contrôle des prompts et copie détachée |
| [Sécurité des skills](docs/skill-security.md) | Installation du scanner, audit, politique et CI |
| [Politique de sécurité](SECURITY.md) | Signalement des vulnérabilités |
| [Multilangage](docs/multilang.md) | Détection et contrôles automatiques |
| [Python](docs/python.md) · [JS/TS](docs/javascript.md) · [Infrastructure](docs/infrastructure.md) | Outils spécifiques aux langages |
| [Matrice des agents](docs/agent-language-matrix.md) | Responsabilités par langage |
| [Runtime](docs/runtime.md) · [Automatisation](docs/industrialisation.md) | Mémoire, revues, métriques et rapports |
| [Catalogue et ponts d’intégration](docs/extensions.md) | Couverture des 25 candidats, imports et procédure d’adoption |
| [Configuration MCP](integrations/README.md) | Exemples et extensions facultatives |
| [Publication](docs/releases.md) | Gestion des versions GitHub |
| [Changelog](CHANGELOG.md) | Historique des versions |

## Tests et limites

```bash
python3 scripts/validate.py
python3 -m unittest discover -s tests -v
```

La CI du dépôt vérifie les configurations, l’installation, les scénarios locaux du runtime, l’audit statique réel SkillSpector et le contrôle de publication. Les nouveaux ponts sont testés sur des fixtures JSON. L’exécution réelle des plugins externes, les sessions Claude/Codex authentifiées, les serveurs MCP réels, Bitbucket Pipelines et les suites qualité applicatives restent à valider. L’inventaire Python utilise l’AST ; l’inventaire JS/TS liste les fichiers sans construire un graphe de dépendances. Le toolkit fonctionne localement, ce n’est pas un service d’agents hébergé.

## Licence

[MIT](LICENSE).

### Sécurité des providers (5.2.2)

**Mise à jour 6.7.0 :** les appels automatisés passent désormais par la passerelle API textuelle et non les CLI natifs. Le paragraphe suivant décrit le comportement historique 5.2.2. Voir [confidentialité IA](docs/privacy-security.fr.md).

L'exécution headless de Codex (sondes comprises) est temporairement bloquée avec `blocked-security` lorsque le client est installé : la lecture seule ne protège pas la confidentialité des fichiers. Les prévisualisations, la détection de version et l'analyse des métriques restent disponibles. Claude utilise une liste vide d'outils, une configuration MCP stricte et vide, aucune source de paramètres ordinaire et une liste minimale de variables d'environnement. L'authentification locale via le dossier personnel reste possible ; celle fondée exclusivement sur les variables d'environnement peut ne plus fonctionner. Les politiques administrées et le client lui-même restent de confiance : ce n'est pas un sandbox système. Une option CLI non prise en charge entraîne un échec sans repli permissif. Vérifier également que le diff lui-même ne contient aucun secret avant son envoi.

Depuis la 5.2.3, le runtime installé ignore le bytecode Python dans Git et son CLI désactive sa génération. Les caches déjà suivis ne sont pas supprimés automatiquement. Les configurations modifiables par le groupe restent signalées pour revue : le GID seul ne garantit pas un groupe privé.

### Diagnostics qualité PHP (5.3.0)

PHPStan utilise `--php-memory-limit 512M` par défaut (modifiable, par exemple `1G`). Compose peut déduire le répertoire de travail effectif du conteneur actif si `--php-workdir` est omis ; le montage exact du projet reste vérifié. PHPStan et PHP-CS-Fixer retournent jusqu'à dix diagnostics structurés. Les rapports peuvent contenir des chemins et messages de code : les vérifier avant partage. Les erreurs mémoire, erreurs d'outil et délais dépassés sont distingués des constats. Aucun conteneur n'est démarré automatiquement.

PHP-CS-Fixer accepte `quality-run --checks php-cs-fixer --scope clean|changed|all --execute` (5.3.1). Clean sélectionne les fichiers PHP suivis et non modifiés ; changed inclut les modifications indexées, non indexées et les nouveaux fichiers non ignorés. Les périmètres restreints respectent le finder configuré et ignorent les sélections vides. Le contrôle reste en simulation. L'état Git est observé sans verrouillage : éviter les modifications concurrentes.

### Contrôle qualité et commandes natives (5.4.0)

L'inventaire indique les commandes Claude dépendantes de la version (`security-review`, `code-review`, `simplify`, `review`) sans prétendre qu'elles sont installées. `--known-skill-names` identifie toujours les collisions bloquantes déclarées. Les rapports détaillent les compteurs, contrôles bloquants, outils facultatifs indisponibles et `blocks_gate`. Les contrôles sélectionnés restent obligatoires par défaut ; `--optional-checks hadolint` tolère seulement l'absence de l'outil, jamais ses constats. L'absence de Dockerfile ou de fichier Compose à la racine donne `not-applicable` ; aucun contrôle exécuté ne signifie pas une validation réussie. Les rapports sont accessibles dans le dashboard existant.

Depuis la 5.4.1, les scopes PHP-CS-Fixer restreints utilisent explicitement la configuration du projet (.php-cs-fixer.php, puis .php-cs-fixer.dist.php), relative au répertoire de travail vérifié. Une configuration absente ou non sûre bloque un scope restreint non vide. Les fichiers de configuration sont exclus des candidats sources. modified_count compte toutes les modifications Git ; modified_php_count et modified_files décrivent les candidats PHP, sans garantir leur appartenance au Finder. Les avertissements de compatibilité PHP reconnus sont synthétisés sans conserver stderr brut.

### Fiabilité et assurance qualité (5.5.0)

La CI exige Python 3.11 à 3.14 (PHP 8.5 pour les jobs Python supplémentaires), des contrôles réels PHPStan 2.1.32 et PHP-CS-Fixer 3.93.0, et une fixture Compose isolée avec montage du projet en lecture seule. Le banc de test crée et supprime explicitement son propre conteneur ; le toolkit ne démarre toujours aucun conteneur. VERSION est la référence canonique ; le validateur vérifie son format et sa cohérence avec la migration, le changelog et les README.

### Intégrité des publications (5.5.1)

Les nouvelles releases stables comprennent une archive du commit, SHA256SUMS et release-provenance.json. Les assets sont téléchargés et vérifiés avant publication du brouillon. Les anciennes releases ne sont pas réécrites ; un brouillon incomplet nécessite une intervention. Voir la [documentation](docs/releases.md).

### Benchmarks de performance (5.6.0)

Lancer `python3 scripts/benchmark.py --sizes 1000 10000 50000` sous Linux pour mesurer des projets Git synthétiques isolés. Le JSON contient le temps médian et le pic d'allocations Python de l'inventaire, les temps d'installation/mise à jour et le pic RSS des processus enfants. La CI exécute un smoke test à 1000 fichiers ; le workflow manuel conserve les rapports complets. Aucun seuil de temps arbitraire n'est imposé pour l'instant. L'inventaire effectue un seul parcours et évite une seconde liste filtrée.

### Observabilité locale (5.7.0)

Activer explicitement `quality-run --checks auto --execute --record-history` ou la commande workspace correspondante. SQLite conserve au plus 200 exécutions terminées, échecs compris, avec uniquement le contrôle, statut, durée et caractère bloquant. `dashboard --history-limit 20` et `dashboard-html --history-limit 20` affichent les résultats récents et les durées par contrôle. Aucune télémétrie externe ; la prévisualisation ne conserve rien. Les rapports existants restent inchangés. L'historique local n'est pas une preuve d'audit infalsifiable.

### 6.0.0 — Industrialisation

Le release gate comprend des tests réels de mise à jour depuis les commits figés 5.5.0 et 5.7.0, dans les deux layouts. Le workflow manuel compare la révision actuelle à la 5.7.0 sur le même runner, avec des fixtures de 1 000, 10 000 et 50 000 fichiers et trois répétitions. Utiliser `python3 scripts/compare_benchmarks.py baseline.json benchmark.json` pour une comparaison indicative, ou ajouter `--max-regression-percent 25` pour imposer explicitement une tolérance choisie. Aucun seuil par défaut n'est présenté comme calibré. Voir les [critères de stabilité 6.0](docs/stability-6.md).

### Mémoire adaptative (6.1.0)

Choisir `--memory-mode none|native|shared|hybrid`. Les installations existantes conservent leur sélection sans changement explicite. `--enable-components` et `--disable-components` modifient la sélection sans la remplacer. Lors de la désactivation explicite de la mémoire partagée, `--prune-unused-memory` retire uniquement les modèles et skills gérés strictement inchangés ; les notes personnalisées sont conservées et les skills personnalisés nécessitent une revue manuelle. Aucune mémoire native n'est inspectée ni modifiée. Voir la [politique mémoire](docs/memory-policy.md).

### Import de mémoire relu (6.2.0)

En mode shared ou hybrid, déposer manuellement un Markdown UTF-8 expurgé dans `.ai-toolkit/state/memory-import/`. Lancer `memory-import reviewed.md --note DECISIONS` pour prévisualiser les métadonnées, puis `--apply --confirm-sha SHA` après relecture locale. La source reste intacte, les imports de contenu identique sont détectés entre rubriques, et tout changement de source ou des notes invalide la confirmation. Aucune découverte de mémoire native ni synchronisation automatique. Voir la [politique mémoire](docs/memory-policy.md).

### Gouvernance mémoire (6.3.0)

`memory-audit` examine localement les notes partagées connues, y compris les notes conservées après désactivation ; `--staged` examine l'index Git, `--fail-on-review` rend les alertes de revue bloquantes, `--save` conserve un rapport historique expurgé pour le dashboard. Les risques élevés et audits incomplets bloquent le contrôle. Les doublons lexicaux ne prouvent pas une équivalence sémantique. Aucune mémoire native ni historique Git n'est parcouru. Voir la [politique mémoire](docs/memory-policy.md).

Exact canonical template matches are reported separately from manifest ownership; no automatic deletion. / Les modèles canoniques strictement identiques sont distingués des notes inchangées selon le manifeste ; aucune suppression automatique.

### Nettoyage mémoire (6.3.1)

La purge distingue les suppressions prévues et effectuées, exclut ces fichiers des messages de conservation et résume les modèles retirés, les copies de skills et les notes connues conservées. Seuls les répertoires parents directs devenus vides après une suppression réussie sont retirés ; les dossiers non vides et l'état local sont préservés. La prévisualisation ne supprime rien.
