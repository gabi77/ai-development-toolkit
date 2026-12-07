# Documentation historique V1

Ne pas utiliser les instructions d'installation historiques pour la V2.

# IA-agent-project-php

**Pack de six agents spécialisés pour PHP 8.4 / Symfony**, utilisable avec **Claude Code** et **OpenAI Codex**, sans imposer de framework d'orchestration, de clé API ni de dépendance au projet cible.

> **Important :** les agents sont des **instructions et configurations**, pas des vérificateurs qui tournent seuls. Ils sont invoqués dans Claude Code ou Codex. Les contrôles bloquants restent ceux de votre CI (PHPUnit, PHPStan, PHP-CS-Fixer, Composer Audit, etc.). Aucun code applicatif n'est livré avec ce dépôt.

## Pourquoi six agents ?

| Agent | Mission exclusive | Peut modifier le code cible ? |
| --- | --- | --- |
| `implementer` | Implémenter des fonctionnalités et corriger des bugs avec qualité | Oui, sur demande |
| `refactorer` | Simplifier le code **sans changer son comportement observable** | Oui, sur demande |
| `naming-psr` | Auditer PSR et conventions de nommage ; renommer les identifiants en français avec validation des impacts | Oui, sur demande |
| `reviewer` | Examiner un diff pour repérer défauts fonctionnels, régressions et dette | Non |
| `security-auditor` | Vérifier les risques de sécurité applicative PHP/Symfony | Non |
| `test-engineer` | Écrire/améliorer les tests, exécuter les contrôles, analyser les échecs | Oui, sur demande |

**Pourquoi pas un 7e agent « qualité » ?** La qualité est transversale : l'implémenteur la respecte, le reviewer la contrôle, le test engineer la mesure. Cela évite les diagnostics en double. Le spécialiste naming-psr est distinct parce que les changements de noms demandent un audit de compatibilité.

## Cible PHP 8.4

**PHP 8.4 est la version de référence** des instructions, audits et exemples de code. Les agents prennent en compte les dépréciations et les évolutions de PHP 8.4, ainsi que la compatibilité des versions de Symfony et des outils Composer présents dans le projet. Les fonctionnalités nouvelles (par exemple les property hooks ou la visibilité asymétrique) ne sont employées que si elles sont adaptées au code existant et prises en charge par les outils du projet.

Avant toute modification, les agents vérifient la version PHP réellement déclarée/exécutée (`composer.json`, plateforme Composer, CLI et CI) et celle de Symfony. En cas de divergence avec PHP 8.4, ils la signalent et respectent les contraintes du dépôt cible plutôt que d'introduire du code incompatible.

## Installation dans un projet Symfony

Prérequis : PHP, Composer et dépendances métier du projet cible. Ce pack est indépendant de ces dépendances. Pour l'installateur, Python 3.11+.

```bash
git clone https://github.com/gabi77/ai-development-toolkit.git
python3 IA-agent-project-php/scripts/install.py /chemin/vers/mon-projet-symfony
# Prévisualiser seulement ; aucun fichier écrasé.
python3 IA-agent-project-php/scripts/install.py /chemin/vers/mon-projet-symfony --apply
```

**Ne pas lancer `--force` sans avoir revu les fichiers préexistants.** Par défaut, `--apply` refuse d'écraser le moindre fichier existant avec un contenu différent. Les fichiers identiques sont ignorés. L'installateur copie `AGENTS.md`, `CLAUDE.md`, `agents/`, `standards/`, `workflows/`, `.claude/agents/` et `.codex/` uniquement.

Installation manuelle : copier les répertoires précédents à la racine du dépôt Symfony, vérifier les collisions, adapter `AGENTS.md` aux commandes de votre projet, puis versionner les fichiers.

### Claude Code

Depuis le projet Symfony :

```bash
claude
```

Exemples :

```text
Utilise l'agent reviewer pour examiner le diff de cette branche contre main. Ne modifie rien.
Utilise l'agent naming-psr pour inventorier les noms français, fournir le plan d'impact, sans appliquer encore.
Utilise l'agent security-auditor pour analyser la sécurité des contrôleurs API.
```

Claude charge `.claude/agents/*.md`. `CLAUDE.md` importe `AGENTS.md` pour une source de règles commune.

### OpenAI Codex

Depuis le projet Symfony :

```bash
codex
```

Exemples :

```text
Utilise l'agent reviewer sur le diff entre HEAD et main, sans écrire.
Délègue aux agents reviewer et security-auditor deux audits indépendants du diff ; consolide les observations.
Utilise l'agent test-engineer pour créer les tests de non-régression du service modifié.
```

Codex charge `.codex/agents/*.toml` et les règles `AGENTS.md`. La configuration `.codex/config.toml` active les sous-agents et borne la concurrence. Leur invocation peut varier selon votre version et votre environnement. L'accès aux outils et les droits sont ceux de la session parente.

## Workflow de référence

`implementer` ou `refactorer` ou `naming-psr` → `test-engineer` → `reviewer` + `security-auditor` (si surface sensible) → décision humaine.

Pour une PR complexe, le reviewer et l'auditeur sécurité peuvent inspecter **en parallèle**, en lecture seule. Deux agents **modificateurs** ne doivent jamais éditer les mêmes fichiers simultanément. Les séquences, points d'arrêt et critères de sortie sont documentés dans [`workflows/delivery.md`](workflows/delivery.md).

## Politique d'anglais, PSR et compatibilité

Les noms de classes, méthodes, propriétés, variables, événements et services **nouveaux** doivent être en anglais. Les commentaires destinés aux utilisateurs peuvent être en français. **Les normes PSR n'imposent pas l'anglais** : c'est une convention **de ce pack**, distincte de PSR-1, PSR-4 et PSR-12.

Un renommage qui touche une API, une route, un nom de champ JSON, une colonne Doctrine, un paramètre de configuration, une traduction, un événement, un message Messenger, une commande CLI ou un contrat partagé nécessite **un plan d'impact et une validation explicite**. Pas de remplacement global aveugle. Voir [`standards/php-symfony.md`](standards/php-symfony.md).

## Contrôles conseillés dans le projet cible

| Vérification | Commande typique (si installée) |
| --- | --- |
| Analyse syntaxique PHP | `php -l fichier.php` |
| Tests | `vendor/bin/phpunit` (ou `vendor/bin/pest`) |
| Typage statique | `vendor/bin/phpstan analyse` |
| Style | `vendor/bin/php-cs-fixer fix --dry-run --diff` |
| Dépendances vulnérables | `composer audit` |
| Métadonnées Symfony | `php bin/console lint:container`, `lint:twig templates`, `lint:yaml config` si disponibles |

**Ne pas exécuter `fix`, de migrations, de commandes réseau ou de traitements destructeurs sans autorisation.** La CI de ce dépôt vérifie uniquement la **structure du pack** ; elle ne constitue pas une CI complète de votre application Symfony.

## Structure du pack

```text
AGENTS.md                       Règles communes, consommées par Codex et importées par Claude
CLAUDE.md                       Pont vers AGENTS.md
agents/*.md                     Contrats métiers détaillés des six rôles
.claude/agents/*.md             Déclaration native des six sous-agents Claude
.codex/config.toml              Configuration des sous-agents Codex
.codex/agents/*.toml            Déclaration native des six sous-agents Codex
standards/php-symfony.md         Référentiel de qualité et de sécurité
workflows/delivery.md           Orchestration, validations, critères d'arrêt
scripts/install.py              Installateur non destructif
scripts/validate.py             Vérification structurelle du pack
tests/test_pack.py              Tests du pack
.github/workflows/validate.yml  CI du pack (pas du projet Symfony)
```

## Adaptation à vos projets

Ajuster dans `AGENTS.md` la version de PHP/Symfony, les outils réellement installés, les chemins métier, le niveau PHPStan et les commandes de tests. Conserver les intégrations spécifiques à un dépôt dans ses propres fichiers, **ne pas pousser de secrets** dans les consignes d'agents.

## Documentation officielle

- Claude Code, sous-agents : https://code.claude.com/docs/en/sub-agents
- Claude Code, instructions du projet : https://code.claude.com/docs/en/memory
- OpenAI Codex, sous-agents : https://developers.openai.com/codex/multi-agent
- OpenAI Codex, AGENTS.md : https://developers.openai.com/codex/guides/agents-md
- PHP-FIG : https://www.php-fig.org/psr/
- Symfony, bonnes pratiques : https://symfony.com/doc/current/best_practices.html
- OWASP, aide-mémoire : https://cheatsheetseries.owasp.org/

Licence MIT. Voir `LICENSE`.
