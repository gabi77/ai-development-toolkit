# Python V3.2

Détection des métadonnées racine (pyproject.toml, requirements.txt, setup.py, setup.cfg, Pipfile) et des dépendances déclarées Django, FastAPI, Flask. Pas de résolution de lockfile ni d'installation automatique. Profils explicites possibles. Utiliser Python 3.11+ pour le runtime ; l'AST vérifie la syntaxe de cet interpréteur, pas celle d'une autre version cible.

| Contrôle | Fonction |
| --- | --- |
| python-syntax | AST des fichiers .py suivis par Git |
| pytest | Tests |
| ruff | Lint |
| ruff-format | Vérification de format |
| mypy | Typage |
| bandit | Analyse statique de sécurité |
| pip-audit | Audit réseau explicite |

Les outils doivent être préinstallés dans l'environnement virtuel de test. Les tests et outils peuvent exécuter du code du projet ; ne pas utiliser de secrets ni accès production. La cartographie AST relève classes, fonctions et imports, non un graphe complet. Les worktrees acceptent les patches .py et le hook vérifie leur syntaxe. Les rapports PHPUnit/PHPStan historiques restent PHP ; les résultats exécutés Python sont visibles dans le tableau de bord. Aucun test de fournisseurs IA réel effectué.
