# Audit statique de sécurité des configurations (V5.2.1)

[English version](config-security.md) · [Guide SkillSpector](skill-security.md) · [Politique de sécurité](../SECURITY.md)

Cet audit complète l'analyse des skills. Il lit un ensemble borné de fichiers locaux au projet et applique des règles prudentes aux déclarations. Il ne détermine pas les permissions effectives, ne prouve pas l'isolation, n'exécute aucun hook, n'initialise aucun MCP, ne résout pas les dépendances, ne contacte pas le réseau et ne modifie aucune configuration.

## Utilisation

Depuis le projet cible après installation :

```bash
python3 .ai-toolkit/runtime/cli.py config-audit
python3 .ai-toolkit/runtime/cli.py config-audit --save
python3 .ai-toolkit/runtime/cli.py config-audit-status
python3 .ai-toolkit/runtime/cli.py config-audit --fail-on-review
```

Depuis la copie source de confiance du toolkit, les mêmes commandes sont disponibles via python3 runtime/cli.py --project /path/to/project. Le premier audit ne nécessite pas de manifeste installé. --save enregistre un rapport local expurgé dans .ai-toolkit/state/config-security.json. Ne pas publier ce rapport. Les règles d'ignorance Git et l'isolation du webroot restent sous la responsabilité de l'utilisateur.

```bash
python3 scripts/doctor.py /path/to/project --config-audit
```

L'option de doctor ajoute l'audit et bloque en cas de constat élevé ou d'analyse incomplète. Le tableau de bord HTML présente un audit recalculé et la comparaison avec le rapport sauvegardé. Il s'agit d'un rapport hors ligne, pas d'une surveillance continue.

## Périmètre

| Source | Contrôles statiques sélectionnés |
| --- | --- |
| .claude/settings.json et .claude/settings.local.json | Modes de permission déclarés, autorisations larges, sandbox, activation globale des MCP du projet, hooks |
| .claude/agents/*.md | Frontmatter simple ; restriction des outils des rôles en lecture seule ; mode de permission et intégrations embarquées |
| .codex/config.toml et .codex/agents/*.toml | Sandbox, approbation, accès réseau, héritage des rôles en lecture seule, MCP |
| .mcp.json et tables MCP des configurations clients | Transport, exécutable local, indice de version exacte, HTTPS/données dans les URL, champs sensibles et listes d'outils |
| Hooks des réglages Claude et .codex/hooks.json | Structure déclarative, revue des exécutions automatiques et commandes réseau reconnaissables |
| .git/config et .git/hooks/ conventionnels | Indices de chemins personnalisés, includes et scripts de hooks connus, sans les exécuter ni suivre les chemins externes |

Les cinq rôles du toolkit déclarés en lecture seule sont reviewer, security-auditor, performance-auditor, architect et planner. Pour Claude, ils doivent limiter explicitement leurs outils aux outils de lecture reconnus Read, Grep et Glob. Pour Codex, un rôle sans sandbox read-only explicite est signalé pour revue, non considéré comme isolé. Les autres rôles et agents personnalisés exigent également une revue des permissions.

Les agents sont identifiés par leur rang dans les entrées triées du dossier ; les serveurs MCP, par leur rang dans la table triée concernée. Cela évite de restituer des noms arbitraires ou des chaînes contenant des secrets. Retrouver ces entrées dans les fichiers locaux sans les transmettre à un service externe.

Le parseur prend en charge JSON et TOML avec des limites de taille, ainsi qu'un sous-ensemble volontairement simple du frontmatter Claude sur une ligne par champ. Un frontmatter imbriqué ou multiligne non pris en charge entraîne une analyse incomplète. Les liens symboliques, fichiers non réguliers, liens physiques et tailles excessives sont refusés. L'empreinte SHA-256 lie les octets inspectés, permissions et preuves de découverte. Elle ne couvre pas l'ensemble du projet ni les réglages externes. Le rapport enregistré est comparé à un nouvel audit, et non considéré comme une attestation.

## Interpréter le résultat

| Statut | Signification |
| --- | --- |
| blocked | Déclaration à risque élevé ou analyse incomplète ; code de sortie 1 |
| review-needed | Pas de constat bloquant, mais revue humaine nécessaire ; code 0 par défaut, code 1 avec --fail-on-review |
| no-findings-in-scope | Aucun constat dans les contrôles pris en charge ; aucune certification de sécurité |

config-audit-status renvoie un code non nul si le rapport sauvegardé est absent, périmé, invalide ou si le contrôle actuel échoue. Les constats sont toujours recalculés. Une erreur empêchant le fonctionnement de la commande entraîne le code 2. L'absence de configuration ne prouve pas que le client est restreint.

## Permissions POSIX des fichiers (V5.2.1)

| Exemple de mode | Constat | Contrôle par défaut |
| --- | --- | --- |
| 0600, 0640, 0644 | Aucun constat lié aux droits d’écriture | Réussi, sauf échec d’une autre règle |
| 0660, 0664, 0775 | group-writable-config-review (review) | Réussi ; le mode strict bloque |
| 0666, 0777 ou tout bit d’écriture pour les autres | world-writable-config (high) | Bloqué |

Sous Linux, un projet utilisant umask 002 peut légitimement créer des fichiers de configuration en 0664, notamment .git/config. L’écriture par le groupe n’est plus bloquante à elle seule. Elle n’est pas ignorée : un groupe partagé peut contenir des membres non fiables. L’audit ne déduit pas le caractère privé d’un groupe de la concordance des noms de compte et de groupe, ne résout ni ses membres ni les ACL et accès effectifs, et ne modifie aucune permission. Un autre constat élevé reste bloquant, quel que soit le mode du fichier. La politique de configuration devient project-config-v2 ; les anciens rapports deviennent périmés et doivent être régénérés avec config-audit --save. La suite complète de tests est exécutée avec umask 022 et 002 pour chaque version PHP de la CI.

## Recommandations

- Limiter les permissions et conserver des approbations adaptées à la tâche. Éviter les autorisations globales. Vérifier les capacités des agents en lecture seule dans le client réellement utilisé ; le texte du rôle ne suffit pas.
- Examiner les hooks comme du code exécutable, y compris les scripts et dépendances indirects. Appliquer le moindre privilège et ne pas activer de hook non revu.
- Vérifier la provenance de chaque MCP, sa version exacte ou son binaire vérifié, sa destination réseau, ses outils, les données exposées et les permissions. Un indice de version exacte ne verrouille pas la chaîne d'approvisionnement.
- Garder les secrets hors des configurations et du dépôt ; utiliser les références de variables d'environnement prises en charge ou le coffre du client. Révoquer et renouveler les identifiants exposés. L'heuristique de noms de champs ne remplace pas un scanner complet de secrets.
- Relancer l'audit après modification des configurations. Examiner les réglages personnels, globaux ou administrés et les permissions effectives du client. Certaines déclarations de modes peuvent être ignorées dans les paramètres de projet Claude ; les constats ne prouvent pas qu'elles s'appliquent.

## CI et limites

La matrice GitHub obligatoire lance config-audit sur le dépôt source. Le workflow SkillSpector obligatoire audite également son installation centralisée fictive. Les constats élevés et analyses incomplètes bloquent ces contrôles ; les points à revoir restent indicatifs et visibles. Les audits de skills et le test aller-retour de migration demeurent obligatoires. L'exemple Bitbucket n'a pas été actualisé pour imposer ce contrôle supplémentaire.

Les réglages personnels, globaux et administrés, caches de plugins, arbres d'agents imbriqués, capacités distantes des MCP, chemins de hooks externes, includes Git, priorités de configuration des clients, isolation système, règles réseau et analyse exhaustive des secrets ou dépendances ne sont pas résolus. Les configurations inconnues ou absentes et constats de revue nécessitent un jugement humain. Aucun score ni certificat de sécurité n'est fourni.

Références officielles : [réglages Claude Code](https://code.claude.com/docs/en/settings), [référence de configuration Codex](https://developers.openai.com/codex/config-reference).
