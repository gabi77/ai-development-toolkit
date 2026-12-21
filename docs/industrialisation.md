# Industrialisation V2.2

Toutes les commandes sont exécutées depuis un projet équipé du toolkit : préfixer les exemples par `python3 .ai-toolkit/runtime/cli.py`.

| Commande | Fonction |
|---|---|
| health | Versions locales des outils, sans appel de modèle |
| health --execute | Test synthétique soumis à la politique de confidentialité (Codex bloqué), appels facturables éventuels |
| automate brief.md --provider claude | Prévisualise les sept rôles et calcule SHA-256 |
| automate brief.md --provider claude --execute --confirm-sha SHA | Exécute la chaîne de conseil après validation du contenu |
| automation-status | Dernière exécution, états et rapports |
| usage | Compteurs réels déclarés par les CLI |
| session-submit DECISIONS "Résumé validable" | Candidat de mémoire à examiner |
| session-list | Afficher les candidats |
| session-decide ID --approve | Intégrer le résumé approuvé dans les notes |
| session-decide ID --reject | Écarter le candidat |
| quality-import phpunit build/junit.xml --apply | Import JUnit |
| quality-import phpstan build/phpstan.json --apply | Import PHPStan JSON |
| quality-import composer build/audit.json --apply | Import audit Composer JSON |
| dashboard-html | Générer le tableau de bord local HTML |

## Sécurité et limites

L'automatisation transmet un brief volontairement sélectionné et les avis précédents au fournisseur choisi. Relire le contenu et confirmer son empreinte. Les rôles proposent des changements, mais ne les appliquent pas ; l'implémentation autonome avec accès en écriture et l'exécution des tests applicatifs restent à valider séparément. Les contrats d'agents et avis sont des textes, pas des garanties de permissions. Les CLI sont lancées hors du dépôt avec outils Claude désactivés et sandbox Codex en lecture seule ; la configuration globale peut modifier l'isolation. Utiliser un environnement dédié sans secrets. Les appels sont séquentiels, bornés et s'arrêtent en cas d'erreur ; aucun retry automatique. Les compteurs de cache diffèrent par fournisseur, aucun total de facturation n'est inventé.

La file de mémoire accepte uniquement des résumés fournis explicitement, pas les transcriptions brutes. AGENTS.md invite les agents à proposer un résumé en fin de tâche, puis à demander validation. Ne jamais y déposer d'identifiants ou données personnelles.

Les rapports qualité sont importés, non exécutés ; les fichiers doivent provenir d'une CI ou d'un environnement de test autorisé. PHPUnit utilise les éléments testcase du JUnit ; PHPStan et Composer utilisent les compteurs structurés. Les rapports vides ou inconnus ne constituent pas une réussite. Le tableau HTML est un instantané local sans serveur ni JavaScript ; il peut contenir des informations internes, ne pas le publier.

La commande health peut vérifier une réponse réelle synthétique si les deux clients sont installés et authentifiés. Elle ne confirme pas une connexion MCP. Les tests CI utilisent des fixtures et des simulations ; un essai MCP dans chacun des clients reste nécessaire. Références : https://code.claude.com/docs/en/cli-reference ; https://developers.openai.com/codex/cli/reference.
