# Critères de stabilité / Stability criteria — 6.0.0

- CI obligatoire : PHP 8.4–8.6, Python 3.11–3.14, SkillSpector, intégrations réelles PHPStan, PHP-CS-Fixer et Compose, benchmark 1 000 fichiers et mise à jour historique.
- Les sources historiques sont figées sur les commits de fusion 9182a79 (5.5.0) et 340009d (5.7.0). Le test installe réellement chaque version en central et legacy, puis vérifie la prévisualisation et la mise à jour, les sélections et les contenus protégés. Il ne couvre pas toutes les releases ni toutes les combinaisons de modules.
- Le workflow manuel compare 5.7.0 et la révision sélectionnée sur un même runner avec des paramètres identiques. Les rapports indiquent les variations par métrique. Le seuil est optionnel et fourni par l'opérateur ; une mesure de référence nulle empêche une validation stricte. La comparaison ne garantit pas une machine parfaitement stable.
- La publication doit conserver le tag du commit validé, les assets et leur provenance ; la CI de PR ne prouve pas une publication réelle. Vérifier la release après fusion.
- L'historique qualité local reste opt-in. Les benchmarks sont des artefacts CI ou fichiers JSON séparés, non importés dans SQLite.
- Une recette sur projet réel reste nécessaire avant de déclarer la version stable pour un environnement donné.

The required CI tests actual historical updates, real PHP tools and the small benchmark. The manual full benchmark is advisory unless an operator explicitly selects a tolerance. Verify stable release assets after merge and perform a project-specific acceptance test. No claim of exhaustive compatibility or tamper-proof local history is made.
