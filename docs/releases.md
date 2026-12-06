# Publication des versions GitHub

La version est définie par `VERSION` (format MAJOR.MINOR.PATCH). Modifier également `CHANGELOG.md` dans la pull request correspondante.

Le workflow [Publish validated release](../.github/workflows/release.yml) est exécuté après une CI réussie sur un push de la branche `main`. Il vérifie que le commit validé est toujours la tête de main et lit VERSION à cette révision. Si la release existe déjà, il ne la modifie pas. Un tag existant qui pointe ailleurs n'est jamais déplacé. Une branche de développement ou une pull request ne publie pas de release stable.

La publication nécessite que GitHub Actions soit autorisé à créer des tags et releases avec `contents: write`. Le workflow ne télécharge ni n'exécute aucun fichier du dépôt : il lit seulement VERSION via l'API GitHub. La CI reste indépendante et en lecture seule.

- [Releases GitHub](https://github.com/gabi77/IA-agent-project-php/releases)
- [Tags](https://github.com/gabi77/IA-agent-project-php/tags)
- [Historique de la CI](https://github.com/gabi77/IA-agent-project-php/actions)

Pour une publication manuelle, sélectionner le commit main validé et créer le tag correspondant depuis Releases. Ne pas réutiliser ni déplacer un tag publié. Une préversion éventuelle doit porter un suffixe distinct (par exemple -rc.1) et être marquée prerelease.

## PR successives / stacked PRs

Les PR de versions successives sont empilées : chaque PR dépend de la précédente. Fusionner la première dans main, vérifier la CI et la présence de sa release, puis changer la base de la PR suivante vers main avant de la fusionner. Ne pas fusionner plusieurs versions d'un seul coup : le workflow de release saute volontairement un commit validé qui n'est plus la tête de main, pour éviter de publier une version obsolète. Conserver les branches de base jusqu'au changement de cible.
