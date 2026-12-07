# Migration assistée (V5.1.0)

[English version](migration.md) · [Architecture modulaire](modular-layout.md)

## Périmètre et précautions

Exécuter scripts/migrate.py depuis une copie source de confiance, distincte du projet cible. Les manifestes historiques 5.0.0, 5.0.1, 5.1.0, 5.2.0, 5.2.1, 5.2.2, 5.2.3, 5.3.0, 5.3.1, 5.4.0, 5.4.1, 5.5.0, 5.5.1 et 5.6.0 sont pris en charge ; les versions antérieures doivent d'abord être vérifiées et mises à jour dans leur disposition actuelle. L'installateur classique refuse toujours un changement de disposition. Les moteurs, profils, agents, skills, intégrations et modules sélectionnés sont conservés.

Utiliser un projet hors production et une branche dédiée, arrêter les écritures concurrentes et conserver une sauvegarde indépendante, complète et privée, y compris les fichiers non suivis, réglages clients et hooks. Le journal de migration ne sauvegarde que les fichiers modifiés par le plan, pas le projet entier. Ne pas l'exposer via Git ni le serveur web.

| Commande | Fonction |
| --- | --- |
| migration-doctor | Diagnostic d’éligibilité et de propriété en lecture seule |
| migration-plan | Plan déterministe en lecture seule et empreinte SHA-256 |
| migration-backup | Sauvegarde privée explicite des fichiers concernés |
| migration-apply | Appliquer le plan approuvé après sauvegarde et audit obligatoire des skills |
| migration-verify | Vérifier l’intégrité des fichiers inventoriés |
| migration-rollback | Restaurer les fichiers sauvegardés si les octets migrés correspondent encore |
| migration-status | Consulter les journaux locaux |

### Préparer, approuver et migrer

```bash
python3 scripts/migrate.py /path/to/project migration-doctor
python3 scripts/migrate.py /path/to/project migration-plan
python3 scripts/migrate.py /path/to/project migration-backup --confirm-sha PLAN_SHA --apply
python3 scripts/migrate.py /path/to/project migration-apply --confirm-sha PLAN_SHA --reviewed --apply
python3 scripts/migrate.py /path/to/project migration-verify --confirm-sha PLAN_SHA
```

Remplacer PLAN_SHA par l'empreinte exacte retournée. Les deux premières commandes sont en lecture seule ; un blocage entraîne un code de sortie non nul. Examiner les preuves avant/après et les blocages fichier par fichier. Le plan lie le chemin du projet, la sélection, les versions source/cible, les empreintes, tailles et permissions, y compris les observations inchangées. Sauvegarde et application recalculent le plan ; toute modification exige un nouveau plan et une nouvelle sauvegarde. --apply et --confirm-sha sont obligatoires pour les écritures. --reviewed confirme la revue séparée des réglages clients, hooks actifs (y compris hooksPath personnalisé et worktrees), anciennes références et skills externes. Aucune configuration hook/MCP n'est modifiée automatiquement ; une référence historique détectée dans le pre-commit par défaut bloque la migration.

Seuls les fichiers standards reconnus, gérés et inchangés sont remplacés ou retirés. Les personnalisations gérées hors mémoire, entrées inconnues du manifeste, inventaires de skills non résolus, fichiers gérés manquants et destinations non gérées occupées bloquent l'opération. Les documents racine AGENTS.md et CLAUDE.md appartenant au projet sont préservés, complétés des imports manquants ; les références ressemblant aux anciens chemins exigent une revue manuelle, même lorsqu'elles concernent légitimement l'application. Les huit noms de notes de mémoire reconnus sont conservés à l'identique ; une note absente du manifeste est copiée en laissant son original intact. Les autres notes non suivies et fichiers applicatifs ne sont pas déplacés. Des dossiers vides peuvent subsister. Aucune suppression automatique de répertoires, données personnalisées ou fichiers sans rapport.

Si des skills sont sélectionnés, le contenu central généré exact doit réussir l'audit SkillSpector épinglé avant l'application. Utiliser --osv-db /path/to/reviewed-snapshot si nécessaire. Aucun accès OSV distant n'est activé par cette commande. Une sélection vide rend l'audit non applicable, pas réussi. Le plan est recalculé après l'audit. La revue des skills externes et permissions clients reste distincte.

### Vérifier et restaurer

```bash
python3 scripts/migrate.py /path/to/project migration-status
python3 scripts/migrate.py /path/to/project migration-verify --confirm-sha PLAN_SHA
python3 scripts/doctor.py /path/to/project
python3 scripts/migrate.py /path/to/project migration-rollback --confirm-sha PLAN_SHA --apply
```

La restauration est une alternative à la conservation de la migration validée, non une étape finale obligatoire. Journaux et octets originaux sont conservés dans .ai-toolkit/state/migrations/PLAN_SHA/ avec des permissions privées. La vérification contrôle les preuves de fichiers et l'intégrité de la sauvegarde, non le comportement applicatif. La restauration n'est autorisée que pour une migration terminée dont les fichiers concernés correspondent encore à l'état enregistré après application ; elle refuse d'écraser les modifications ultérieures. Les sauvegardes sont conservées. Exécuter les tests du projet, contrôler la découverte native, reconstruire memory-index si activé et régénérer les rapports de sécurité. Les anciens rapports ne constituent pas une preuve pour la nouvelle disposition.

Les écritures individuelles sont atomiques. En cas d'erreur ordinaire, le moteur tente de restaurer les écritures effectuées. Une interruption brutale, écriture concurrente, défaillance du journal, coupure électrique ou restauration incomplète peut laisser un journal recovery-required/applying/rolling-back. Examiner les sauvegardes conservées et utiliser la sauvegarde indépendante avec un plan de récupération revu ; la restauration automatique est volontairement indisponible pour les migrations partielles incertaines. Aucune garantie transactionnelle après interruption brutale. Le moteur n'inspecte pas tous les chemins applicatifs ou de plugins, et la confirmation explicite ne constitue pas une signature cryptographique.

La CI de sécurité obligatoire vérifie également le plan, la sauvegarde, l'application avec le scanner réel, la vérification et la restauration sur une installation fictive avec un skill. Ce test ne certifie pas tous les projets historiques.

## Solution manuelle : copie candidate distincte


[English version](migration.md) · [Architecture modulaire](modular-layout.md) · [Installation non destructive](safe-install.md)

La procédure manuelle sur une copie candidate reste disponible hors du périmètre de migration assistée. Les deux dispositions restent prises en charge : une installation existante peut continuer à recevoir les mises à jour sans migrer. L'installateur refuse volontairement tout changement de disposition sur un manifeste existant.

## 1. Diagnostic et préparation

Utiliser une copie distincte du toolkit, un projet hors production et une branche dédiée. Arrêter les modifications concurrentes, les sessions d'agents et les opérations du toolkit. Constituer une sauvegarde indépendante et vérifiée de l'intégralité du projet d'origine : fichiers non suivis, notes privées, état ignoré par Git, manifeste, paramètres des clients et configuration des hooks Git. Un commit seul ne sauvegarde pas les fichiers ignorés ou non suivis. Garder la sauvegarde privée, hors du webroot et des chemins de découverte des clients.

Depuis la copie du toolkit, adapter le chemin du projet d'origine :

```bash
python3 scripts/doctor.py /path/to/original-project
python3 scripts/update.py /path/to/original-project
```

La deuxième commande prévisualise une mise à jour, pas une migration. Examiner .ai-toolkit/manifest.json : empreintes SHA-256 de la section files, profils, moteurs, intégrations, ainsi que les sélections d'agents, de skills et de modules lorsqu'elles existent. Un manifeste absent (notamment V1), invalide ou incohérent exige une réconciliation manuelle des responsabilités. Une empreinte identique atteste du contenu enregistré ; elle ne suffit pas à autoriser le déplacement d'un fichier applicatif. Un fichier absent du manifeste n'est pas nécessairement jetable : les notes modifiées et les documents propres au projet peuvent en être volontairement exclus.

Classer les fichiers : géré inchangé, géré personnalisé, applicatif, tiers, manquant ou inconnu. Inclure les chemins de découverte natifs, fichiers historiques conservés, fichiers cachés dans les skills et paramètres personnels ou de plugins non inventoriés par le toolkit. Noter les chemins d'origine et de destination, empreintes et actions proposées. Interrompre la procédure si la propriété est incertaine, si un chemin est dangereux, si un lien symbolique est rencontré ou si une personnalisation ou collision n'est pas résolue.

## 2. Correspondance des chemins

| Chemin historique | Destination centralisée | Recommandation |
| --- | --- | --- |
| agents/ | .ai-toolkit/agents/ | Régénérer les rôles standards ; rapprocher les contrats personnalisés |
| skills/ | .ai-toolkit/skills/ | Régénérer les skills sélectionnés ; revoir séparément le contenu personnalisé et les copies natives |
| standards/, profiles/, workflows/ | Dossiers correspondants dans .ai-toolkit/ | Régénérer les consignes standards ; examiner les ajouts locaux |
| memory/ | .ai-toolkit/memory/ | Préserver toutes les notes autorisées, même modifiées ou non suivies |
| templates/ | .ai-toolkit/templates/ | Uniquement les modèles du toolkit, jamais les templates applicatifs |
| hooks/ | .ai-toolkit/hooks/ | Régénérer les fichiers facultatifs ; examiner séparément les chemins des hooks Git actifs |
| integrations/ | .ai-toolkit/integrations/ | Régénérer les guides sélectionnés ; préserver les réglages propres au projet |
| AGENTS.md, CLAUDE.md | Mêmes chemins à la racine | Conserver la documentation du projet ; revoir imports et anciennes références |
| .claude/agents/, .claude/skills/, .codex/agents/, .agents/skills/ | Mêmes chemins natifs | Régénérer les copies gérées sélectionnées ; préserver les fichiers tiers |
| .ai-toolkit/runtime/, profile.md, manifest.json | Mêmes chemins dans .ai-toolkit/ | Laisser l'installateur régénérer runtime, sélection et manifeste |
| .ai-toolkit/state/ | Même emplacement logique | Archiver l'ancien état en privé ; régénérer les rapports ; invalider les anciens audits |

La correspondance s'applique fichier par fichier, jamais à un dossier entier. Ne pas recopier l'ancien manifeste dans l'installation centralisée neuve. Ne pas modifier artificiellement son champ layout, le supprimer pour contourner la protection, ni utiliser --force pour résoudre un conflit de propriété.

## 3. Préparer une copie candidate

Privilégier une copie propre du projet applicatif, reconstruite sans installation antérieure du toolkit. Conserver l'original intact. Si aucune base applicative propre n'est disponible, reconstruire une copie séparée à partir de l'inventaire validé : préserver les fichiers applicatifs, archiver l'ancienne installation complète et écarter de la copie candidate seulement les fichiers standards identifiés comme gérés et dont le retrait a été approuvé. Réconcilier individuellement les fichiers personnalisés ou de propriété incertaine. Ne pas supprimer le manifeste original, ni écraser le projet d'origine. Copier une installation existante puis retirer simplement son manifeste n'est pas une migration acceptable.

Préserver les documents AGENTS.md et CLAUDE.md personnalisés dans la copie candidate. Examiner leurs références aux anciens chemins : l'installateur ajoute les imports manquants, mais ne réécrit pas le texte appartenant au projet. Réconcilier séparément les paramètres des clients qui référencent les anciens chemins. Conserver les agents et skills tiers dans leurs chemins de découverte seulement après examen des conflits de noms ; isoler les contenus incertains hors de ces chemins.

## 4. Prévisualiser puis installer

Cet exemple correspond à une installation minimale, orientée revue, réservée à Claude. Adapter profils, rôles, skills et modules à l'inventaire validé. Il s'agit d'une installation neuve dans la copie candidate préparée, non d'une mise à jour du projet d'origine.

```bash
python3 scripts/install.py /path/to/candidate --layout central --profile auto --engines claude --agents reviewer,security-auditor,performance-auditor --skills project-discovery,dependency-audit,unit-testing --components none
```

Examiner les ajouts, fusions, conflits et exclusions proposés. Si des notes doivent être restaurées, sélectionner explicitement le module mémoire avec --components memory ; ajouter les autres modules et guides d'intégration selon les besoins. Une fois le plan accepté, reprendre la même commande avec --apply. Si SkillSpector est installé et a été revu, et que la sélection de skills n'est pas vide, ajouter --require-skill-audit. Un audit obligatoire incomplet, en échec ou indisponible bloque l'installation ; ne pas le contourner pour terminer la migration.

Après installation, rapprocher les personnalisations fichier par fichier. Conserver les octets originaux dans la sauvegarde indépendante et préserver le texte rédigé par l'utilisateur. Ne pas écraser les copies natives gérées par du contenu non revu. Un contrat ou skill géré personnalisé peut provoquer un écart signalé par doctor ou un conflit à la mise à jour : résoudre explicitement la propriété et le contenu, sans modifier les empreintes du manifeste pour masquer les changements. Restaurer les notes autorisées dans le dossier central de mémoire si le module a été sélectionné. Les notes modifiées sont préservées aux mises à jour. Reconstruire l'index de mémoire. Examiner séparément les hooks actifs, les configurations MCP et les réglages clients avant toute activation ; aucune activation nouvelle ne fait partie de la migration.

## 5. Valider la copie candidate

```bash
python3 scripts/doctor.py /path/to/candidate
python3 /path/to/candidate/.ai-toolkit/runtime/cli.py --project /path/to/candidate installation-status
python3 /path/to/candidate/.ai-toolkit/runtime/cli.py --project /path/to/candidate skill-inventory
python3 /path/to/candidate/.ai-toolkit/runtime/cli.py --project /path/to/candidate quality-run --checks auto
```

Contrôler la disposition, les rôles, modules, collisions non résolues et différences signalées. Un avertissement de doctor sur une personnalisation préservée ne prouve ni l'échec ni la conformité : le rapprocher avant acceptation. La commande qualité ci-dessus est une prévisualisation. Exécuter séparément les contrôles sélectionnés dans le runtime de test autorisé. Pour PHP sous Docker, voir le [guide des runtimes PHP](php-runtime.md).

Si la mémoire est activée, exécuter memory-index et vérifier que les notes attendues restent accessibles. Auditer la sélection non vide des skills du toolkit avec security-scan --execute si le scanner revu est disponible, puis security-status. Auditer les skills externes séparément : cela ne constitue pas un audit complet des plugins. Une sélection vide est non applicable à l'audit et non une réussite. Tester la découverte des agents, les imports et les rôles dans une session client de test. Vérifier l'intégrité des templates, routes, sources et configurations applicatives ainsi que l'absence d'exposition de l'état privé par le serveur web. Comparer à l'inventaire d'origine ; examiner les différences Git et les fichiers ignorés inventoriés séparément. Garder les rapports privés.

## 6. Accepter ou revenir en arrière

Adopter la copie candidate uniquement après revue humaine de l'inventaire, des résultats des contrôles, des contenus préservés, des décisions de propriété et des constats de sécurité. Conserver l'installation d'origine utilisable jusqu'à cette acceptation. En cas d'échec, abandonner ou isoler la copie candidate et continuer avec l'installation d'origine vérifiée. Si des changements ont déjà été adoptés, restaurer la sauvegarde indépendante selon un plan de récupération revu fichier par fichier, y compris les configurations clients et les hooks. Ne pas lancer de suppression globale, ni réinitialiser une autre copie de travail, ni réutiliser d'anciens rapports de sécurité comme preuve actuelle. Relancer les diagnostics après restauration.

Cette solution manuelle ne garantit pas la récupération après interruption brutale. Pour les installations éligibles, utiliser la procédure assistée ci-dessus.
