# Référence CLI

[English](cli-reference.md)

Depuis le projet cible équipé du toolkit, préfixer les commandes par `python3 .ai-toolkit/runtime/cli.py`. Consulter `--help` pour les arguments exacts. Remplacer les paramètres en majuscules par des valeurs réelles. Examiner les prévisualisations avant application ou exécution. Ne pas transmettre de données sensibles aux fournisseurs.

| Commande | Fonction |
| --- | --- |
| `memory-index` | Indexer les notes SQLite |
| `memory-search QUERY` | Rechercher dans les notes |
| `resume` | Récupérer le contexte |
| `memory-add NOTE TEXT --apply` | Ajouter une note approuvée |
| `memory-import FILE --note NOTE` | Prévisualiser un Markdown préparé ; appliquer avec le SHA exact |
| `session-submit NOTE TEXT` | Proposer un résumé |
| `session-list` | Lister les propositions |
| `session-decide ID --approve` | Accepter un résumé ; --reject pour refuser |
| `workflow-start TASK` | Démarrer une tâche suivie |
| `workflow-status` | Afficher l’étape active |
| `workflow-advance STAGE --evidence TEXT` | Consigner la preuve d’une étape |
| `automate BRIEF` | Préparer la chaîne de conseil |
| `automation-status` | Afficher les résultats de la chaîne |
| `review --base main --head HEAD` | Préparer la revue croisée |
| `patch-propose BRIEF` | Préparer la génération de patch |
| `workspace-create NAME` | Préparer le worktree |
| `workspace-list` | Lister les worktrees |
| `workspace-patch NAME PATCH` | Contrôler et prévisualiser le patch |
| `workspace-quality NAME --checks auto` | Préparer les contrôles du worktree |
| `workspace-commit NAME --message MSG --approve` | Commiter après validation |
| `workspace-rollback NAME` | Prévisualiser le retour arrière du patch non commité |
| `workspace-remove NAME` | Préparer le retrait du worktree propre |
| `stack` | Détecter profils et contrôles |
| `environment --save` | Examiner et éventuellement enregistrer les versions locales |
| `compatibility --language LANG --target VERSION` | Examiner une version candidate |
| `php-detect` | Diagnostic des versions PHP |
| `php-compatibility --target VERSION` | Étude d'une version PHP candidate |
| `installation-status` | Consulter la disposition, les rôles, skills et modules sélectionnés |
| `skill-inventory` | Inventaire en lecture seule et collisions ; options --skills, --exclude-skills et --known-skill-names |
| `config-audit` | Audit statique des configurations locales ; options --save ou --fail-on-review |
| `config-audit-status` | Recalculer les constats et comparer le rapport enregistré |
| `privacy-policy` | Consulter ou prévisualiser/appliquer une classification et les fournisseurs autorisés |
| `privacy-check FILE --provider PROVIDER` | Contrôle local de confidentialité avant envoi |
| `privacy-snapshot --include FILE` | Prévisualiser une copie détachée privée, confirmer son SHA avant création |
| `security-doctor` | Vérifier la disponibilité et la version attendue du scanner |
| `security-scan --execute` | Analyser les skills sélectionnés du toolkit et vérifier les copies natives |
| `skill-audit --path DIRECTORY --execute` | Auditer un skill local sans l'installer |
| `security-report` | Consulter le dernier rapport synthétique |
| `security-status` | Vérifier la concordance du contenu avec le dernier audit |
| `map` | Inventorier les sources |
| `quality` | Rapport syntaxique PHP historique |
| `quality-run --checks auto` | Préparer les contrôles par langage |
| `quality-import KIND FILE` | Préparer l’import de rapport |
| `health` | Examiner les outils disponibles |
| `usage` | Afficher les tokens déclarés |
| `dashboard` | Consulter l’état JSON |
| `dashboard-html` | Générer le rapport HTML |
| `mcp CLIENT INTEGRATION` | Préparer la configuration MCP |
| `mcp-probe` | Préparer la sonde Context7 |
| `hook` | Préparer le hook Git |
| `session-hook` | Préparer le hook Claude |
| `extension-list` | Lister la couverture des 25 candidats |
| `extension-plan NAME` | Examiner la procédure d’adoption et le verrou |
| `artifact-import KIND FILE --apply` | Importer la synthèse d’un graphe ou de tokens DTCG (prévisualisation sans --apply) |
| `artifact-status` | Vérifier les empreintes des fichiers importés |
| `architecture-query QUERY` | Rechercher les nœuds et connexions du graphe actuel |
| `design-diff --baseline FILE --candidate FILE` | Comparer les types et valeurs explicites des tokens |
| `plugin-list` | Lister les intégrations |
| `plugin-lock NAME VERSION` | Préparer le verrou de version ou de commit Git |

Voir le [guide des worktrees](v3.md) et le [guide du runtime](runtime.md) pour les confirmations, autorisations réseau et prérequis de test.

Options PHP pour `quality-run`, `workspace-quality`, `environment` et `php-detect` : `--php-runtime auto|local|docker|compose`, `--php-container`, `--php-service`, `--php-workdir` et `--compose-file`. Les commandes de diagnostic acceptent `--probe`. Voir le [guide des runtimes PHP](php-runtime.md).

Options de l'installateur (hors runtime) : `--layout central|legacy`, `--agents all|none|LIST`, `--components all|none|LIST`. Un changement de disposition d'une installation existante nécessite une migration distincte. Voir [architecture modulaire](modular-layout.md).

## Commandes de migration depuis la copie source (distinctes du runtime installé)

Voir [le guide de migration](migration.fr.md). Préfixer chaque sous-commande par `python3 scripts/migrate.py /path/to/project`.

| Commande | Fonction |
| --- | --- |
| `migration-doctor` | Diagnostic d’éligibilité et de propriété en lecture seule |
| `migration-plan` | Plan déterministe en lecture seule et empreinte SHA-256 |
| `migration-backup` | Sauvegarde privée explicite des fichiers concernés |
| `migration-apply` | Appliquer le plan approuvé après sauvegarde et audit obligatoire des skills |
| `migration-verify` | Vérifier l’intégrité des fichiers inventoriés |
| `migration-rollback` | Restaurer les fichiers sauvegardés si les octets migrés correspondent encore |
| `migration-status` | Consulter les journaux locaux |

`quality-run`, `workspace-quality` : `--record-history` exige `--execute`. `dashboard`, `dashboard-html` : `--history-limit` (1–200, 20 par défaut).

Installation/mise à jour : `--memory-mode none|native|shared|hybrid`, `--enable-components`, `--disable-components`, `--prune-unused-memory`. `installation-status` affiche la politique déclarée et la recommandation indicative. Voir la [politique mémoire](memory-policy.md).

| `memory-audit [--staged] [--save] [--fail-on-review]` | Audit local shared notes / Audit local des notes partagées |

Voir [confidentialité IA](privacy-security.fr.md) : les appels externes exigent une politique explicite ; `review --execute` exige aussi `--confirm-sha`.

| `privacy-sandbox --include FILE --image ID --command COMMAND` | Preview an offline, detached rootless container / Prévisualiser un conteneur rootless isolé hors ligne |

| `privacy-network` | Describe the fixed outbound transport policy / Afficher la politique réseau sortante |

| `privacy-api-config` | Preview/apply exact API model selection / Configurer le modèle API |
| `privacy-api FILE --provider PROVIDER` | Preview reviewed API request / Prévisualiser une requête API |

| `privacy-local FILE --image ID --model PATH --model-sha SHA` | Preview offline GGUF inference / Prévisualiser une inférence locale GGUF |

| `privacy-audit` | Read bounded security metadata / Lire le journal de sécurité borné |
