# Runtime V2 — mémoire et automatisation

Après installation, depuis la racine du projet, utiliser `python3 .ai-toolkit/runtime/cli.py` (abrégé ci-dessous en toolkit). Python 3.11+ avec SQLite FTS5, Git et PHP pour les contrôles correspondants.

| Commande | Fonction |
|---|---|
| toolkit memory-index | Index SQLite FTS5 des huit notes Markdown |
| toolkit memory-search "cache Redis" | Recherche plein texte, extraits |
| toolkit resume --query "cache" --budget 12000 | Contexte borné, estimation approximative des tokens |
| toolkit memory-add DECISIONS "Décision validée..." --apply | Ajout explicite dans une note |
| toolkit workflow-start "Fonctionnalité" | Crée un workflow persistant |
| toolkit workflow-status | Étape et rôle à solliciter |
| toolkit workflow-advance discovery --evidence "Inventaire vérifié" | Transition explicite |
| toolkit map | Inventaire PHP et Composer, imports heuristiques |
| toolkit quality --limit 100 --save | Rapport syntaxique des PHP suivis |
| toolkit review --base main --head HEAD | Prévisualisation du diff (empreinte et taille) |
| toolkit review --base main --head HEAD --execute --save | Revue externe par les deux CLI |
| toolkit hook | Prévisualisation du hook Git |
| toolkit hook --apply | Activation si aucun hook existant |
| toolkit mcp claude context7 --apply | Configuration explicite de Context7 |
| toolkit mcp codex playwright --version X.Y.Z | Extrait TOML à fusionner |
| toolkit dashboard | Tableau de bord JSON local |
| toolkit session-hook --apply | Activation explicite du chargement des notes à l'ouverture de Claude |

## Garanties et limites

- La mémoire indexe les notes volontairement maintenues, pas les conversations ni les journaux d'exécution. La reprise est lancée par commande ou consigne AGENTS.md ; aucun hook de session n'est activé automatiquement. La commande session-hook active facultativement un hook Claude SessionStart dans settings.local.json, qui fournit au modèle des notes bornées ; pour Codex, la reprise reste manuelle. Vérifier la confidentialité des notes avant activation.
- Le workflow conserve les transitions et exige une approbation explicite aux étapes architecture et approval. Il ne lance pas automatiquement les agents d'édition ni les migrations ; l'utilisateur sollicite le rôle indiqué. La preuve reste déclarative et ne constitue pas un contrôle CI.
- La double revue envoie le même diff Git borné à deux CLI, depuis des répertoires temporaires, sans outils Claude et avec sandbox Codex en lecture seule. La détection des chemins sensibles est heuristique : inspecter le diff intégral et les paramètres des clients avant --execute. Les fournisseurs peuvent facturer et traiter le contenu. Aucun identifiant n'est stocké par le toolkit. Les sorties restent des avis à vérifier. Les configurations globales des clients et leurs versions peuvent affecter l'isolation effective ; utiliser un environnement dédié et sans accès aux secrets.
- Le rapport qualité ne remplace ni PHPUnit ni PHPStan. Il n'exécute pas le code PHP ni les scripts Composer. L'inventaire est lexical, pas un parseur PHP.
- L'estimation tokens = caractères / 4 n'est pas une mesure de facturation. Comparer les compteurs réels des clients pour évaluer un gain.
- L'activation MCP Claude préserve les autres serveurs ; Codex fournit un extrait TOML pour fusion manuelle. L'installation du hook refuse les chemins personnalisés et les conflits. Les extensions tierces ne sont pas téléchargées par cette commande.
- Les états locaux sont sous .ai-toolkit/state/ et ignorés par Git. Les notes Markdown sont à gérer selon la politique du projet. Ne pas y stocker de données sensibles. Le dossier SQLite peut être supprimé localement pour reconstruire l'index.
- Les tests automatisés couvrent la logique locale et des fournisseurs simulés, pas une authentification réelle Claude/Codex ni un serveur MCP externe.

Références : https://code.claude.com/docs/en/cli-reference ; https://developers.openai.com/codex/cli/reference
