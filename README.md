# IA-agent-project-php — V2

**PHP AI Development Toolkit 3.0.0** — un socle réutilisable pour Claude Code et OpenAI Codex. Référence PHP 8.4, sans imposer cette version aux projets existants ni dépendance à Symfony.

## Démarrage rapide

Prérequis : Python 3.11+, dépôt cible existant, Claude Code et/ou Codex installés séparément.

```bash
git clone https://github.com/gabi77/IA-agent-project-php.git
cd IA-agent-project-php
# Prévisualisation, puis installation
python3 scripts/install.py /chemin/vers/projet --profile auto
python3 scripts/install.py /chemin/vers/projet --profile auto --apply
# Diagnostic et mise à jour
python3 scripts/doctor.py /chemin/vers/projet
python3 scripts/update.py /chemin/vers/projet
python3 scripts/update.py /chemin/vers/projet --apply
```

La détection automatique s'appuie sur les dépendances Composer. Les profils API, AWS et SEO/GEO sont sélectionnés explicitement. Exemple : `--profile magento,api-rest,aws`. Pour n'installer qu'un client, utiliser `--engines claude` ou `--engines codex`.

## Les dix agents

| Agent | Mission |
|---|---|
| implementer | Implémentation, correction |
| refactorer | Simplification à comportement constant |
| naming-psr | Nommage, PSR et compatibilité |
| reviewer | Revue fonctionnelle indépendante |
| security-auditor | Audit de sécurité applicative |
| test-engineer | Tests et analyse CI |
| architect | Architecture et impacts |
| planner | Plan et critères d'acceptation |
| performance-auditor | Performances PHP, SQL, cache, API |
| documentation-engineer | Documentation et décisions |

Les agents de revue, planification et architecture ne modifient pas le code. Les droits effectifs dépendent de la session cliente. Les six agents V1 sont conservés.

## Skills et profils

18 skills canoniques dans `skills/`, copiés pour Claude dans `.claude/skills/` et Codex dans `.agents/skills/`. Les skills sont des instructions, pas des exécutables autonomes. Choisir seulement les compétences utiles à la tâche.

Sept profils : PHP Core, Symfony, Magento, Laravel, API REST, AWS, SEO/GEO. Les profils actifs sont listés dans `.ai-toolkit/profile.md`. Les notes de mémoire sont propres à chaque projet, sans secrets ni données personnelles.

## Processus

Découverte → planification et architecture si nécessaire → implémentation → tests effectivement exécutés → revue indépendante → documentation/mémoire → décision humaine.

La double revue Claude/Codex est facultative ; le runtime permet une exécution explicite sur un diff figé. Le contrôle `python3 hooks/check.py` vérifie la syntaxe des fichiers PHP indexés dans Git. Aucun hook n'est installé automatiquement ; le runtime propose une activation contrôlée. Les tests applicatifs restent à configurer dans la CI du projet cible.

## Intégrations facultatives

`--integrations context7,playwright` copie uniquement des exemples de configuration MCP. Vérifier les versions, les données transmises et les permissions, puis fusionner manuellement les exemples avec la configuration du client. Aucun paquet tiers n'est téléchargé ni exécuté par l'installateur. Voir [intégrations](integrations/README.md) et [correspondance des plugins](docs/plugin-mapping.md).

## Mise à jour et migration V1

- Par défaut, installation et mise à jour sont des prévisualisations.
- Le manifeste `.ai-toolkit/manifest.json` suit les empreintes des fichiers gérés.
- Une mise à jour remplace les fichiers gérés inchangés, signale les modifications locales et conserve les fichiers devenus obsolètes pour examen manuel.
- Les notes de mémoire divergentes restent intactes, même avec --force.
- Les installations V1 sans manifeste exigent une réconciliation manuelle : prévisualiser, fusionner les fichiers existants, puis installer. --force --apply écrase les conflits hors mémoire ; ne l'utiliser qu'après revue et sauvegarde Git.
- L'écriture d'un fichier est atomique mais l'installation multi-fichier n'est pas transactionnelle.

## Runtime opérationnel (phases 2–4)

Après installation, depuis le projet cible :

```bash
python3 .ai-toolkit/runtime/cli.py memory-index
python3 .ai-toolkit/runtime/cli.py memory-search "cache"
python3 .ai-toolkit/runtime/cli.py resume --budget 12000
python3 .ai-toolkit/runtime/cli.py workflow-start "Nouvelle fonctionnalité"
python3 .ai-toolkit/runtime/cli.py workflow-status
python3 .ai-toolkit/runtime/cli.py map
python3 .ai-toolkit/runtime/cli.py quality --save
python3 .ai-toolkit/runtime/cli.py review --base main --head HEAD
python3 .ai-toolkit/runtime/cli.py dashboard
```

La commande review est une prévisualisation par défaut ; --execute transmet le diff aux deux fournisseurs et nécessite un accord explicite. Le workflow conserve les étapes et approbations, mais ne déclenche pas les modifications de code automatiquement. Consulter [le guide du runtime](docs/runtime.md) pour les commandes, les limites et la confidentialité.

## Industrialisation V2.2

Le runtime propose une chaîne autonome de sept rôles en mode conseil, sur un brief expurgé explicitement approuvé, sans modification automatique du code. Les métriques de tokens proviennent des réponses JSON des fournisseurs lorsque disponibles. Les résumés de session passent par une file de validation avant d'alimenter la mémoire. Importer les rapports JUnit, PHPStan et Composer Audit et générer un tableau de bord HTML hors ligne. Voir [guide V2.2](docs/industrialisation.md).

## V3 — développement isolé et contrôles qualité

Le runtime V3 crée des worktrees Git indépendants, applique uniquement des patches prévisualisés et approuvés par empreinte SHA-256, exécute les contrôles qualité choisis dans un environnement de test de confiance et permet un commit local après validation. Aucun push ni merge automatique. Voir [guide V3](docs/v3.md) pour le cycle complet, les limites, le catalogue, le workflow CI réutilisable et le diagnostic MCP.

## Validation du pack

```bash
python3 scripts/validate.py
python3 -m unittest discover -s tests -v
```

GitHub Actions valide le pack, pas le comportement d'une application cible. Exécuter les contrôles réellement disponibles (PHPUnit/Pest, PHPStan, style, Composer Audit, lint du framework) selon le projet.

Voir [CHANGELOG](CHANGELOG.md), [workflow](workflows/delivery.md), [documentation V1 historique](docs/v1-reference.md) et [licence MIT](LICENSE).

Sources de configuration : https://code.claude.com/docs/en/skills ; https://developers.openai.com/codex/skills ; https://github.com/upstash/context7 ; https://github.com/microsoft/playwright-mcp
