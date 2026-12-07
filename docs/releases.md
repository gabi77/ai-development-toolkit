# Publication des versions GitHub

La version est définie par `VERSION` (format MAJOR.MINOR.PATCH). Modifier également `CHANGELOG.md` dans la pull request correspondante.

Le workflow [Publish validated release](../.github/workflows/release.yml) est exécuté après une CI réussie sur un push de la branche `main`. Il vérifie que le commit validé est toujours la tête de main et lit VERSION à cette révision. Si la release existe déjà, il ne la modifie pas. Un tag existant qui pointe ailleurs n'est jamais déplacé. Une branche de développement ou une pull request ne publie pas de release stable.

La publication nécessite que GitHub Actions soit autorisé à créer des tags et releases avec `contents: write`. Le workflow ne décompresse ni n'exécute aucun fichier du dépôt : il lit les résultats de validation, la tête de main et VERSION via l'API GitHub. La CI reste en lecture seule. Depuis la v4.2.1, le workflow de validation appelle SkillSpector sur la même révision que les tests PHP. Le job `Required release gate` exige la réussite de la matrice et du scanner ; un échec, un saut ou une annulation bloque la publication. Le workflow de publication vérifie par l'API Actions que ce job a réussi pour le commit, le run et la tentative concernés. Il dispose également de `actions: read`. Aucun artefact ni script produit par la CI n'est exécuté avec le jeton de publication.

- [Releases GitHub](https://github.com/gabi77/ai-development-toolkit/releases)
- [Tags](https://github.com/gabi77/ai-development-toolkit/tags)
- [Historique de la CI](https://github.com/gabi77/ai-development-toolkit/actions)

Pour une publication manuelle exceptionnelle, vérifier la réussite du même contrôle de sécurité sur le commit main concerné, puis sélectionner ce commit validé et créer le tag correspondant depuis Releases. Ne pas réutiliser ni déplacer un tag publié. Une préversion éventuelle doit porter un suffixe distinct (par exemple -rc.1) et être marquée prerelease.

## PR successives / stacked PRs

Les PR de versions successives sont empilées : chaque PR dépend de la précédente. Fusionner la première dans main, vérifier la CI et la présence de sa release, puis changer la base de la PR suivante vers main avant de la fusionner. Ne pas fusionner plusieurs versions d'un seul coup : le workflow de release saute volontairement un commit validé qui n'est plus la tête de main, pour éviter de publier une version obsolète. Conserver les branches de base jusqu'au changement de cible.

## Protection des fusions

Pour empêcher une fusion manuelle malgré un échec de CI, configurer dans GitHub une règle de protection de main exigeant le status check `Required release gate`. La publication automatique est déjà conditionnée par ce contrôle ; la configuration de la protection du dépôt est une opération distincte. Un audit lancé manuellement ne suffit pas à autoriser une release.

## Intégrité des releases à partir de 5.5.1

La publication crée un tag léger sur le commit validé si nécessaire, puis une release en brouillon. Elle ajoute une archive tar.gz de ce commit, SHA256SUMS et release-provenance.json (version, commit, identifiant et tentative de validation). L'archive est traitée comme des octets inertes ; gzip -t vérifie le flux. Les trois assets sont téléchargés de nouveau et comparés ou vérifiés avant de publier le brouillon. Le tag et l'état stable sont contrôlés après publication. Les checksums couvrent l'archive uploadée, pas les archives automatiques GitHub, et ne sont pas une signature cryptographique. Les releases antérieures ne sont pas modifiées. Un brouillon interrompu bloque une nouvelle publication automatique et doit être examiné manuellement ; ne jamais déplacer un tag. Une erreur de téléchargement ou de vérification bloque la publication. Vérification locale : `sha256sum --check SHA256SUMS` dans le dossier contenant l'archive téléchargée.
