# Consignes communes des agents

Lire les instructions propres au projet et le profil actif dans `.ai-toolkit/profile.md`. En cas de divergence, respecter les contraintes du projet, signaler le conflit et demander une décision avant de modifier un contrat.

- Lire `standards/common.md` et le contrat du rôle concerné dans `agents/`. Charger seulement les standards et profils pertinents pour les fichiers modifiés.
- Identifier les versions, dépendances, conventions et commandes réellement disponibles. Utiliser `environment` et, pour PHP, `php-detect` du runtime local lorsque disponibles ; observer Docker seulement sur autorisation explicite.
- Respecter les versions minimales et contrats déclarés. Ne pas déduire une compatibilité complète d'un test réussi sur une version récente ; ne pas confondre versions verrouillées et versions installées.
- PHP uniquement : **socle conseillé pour les nouveaux projets : PHP 8.4 minimum (8.4+).** Choisir une version stable maintenue et compatible ; préserver la version minimale effective des projets existants. Lire `standards/php.md` ; charger un standard de framework seulement si applicable.
- Limiter le périmètre, préférer les petits diffs et expliquer les impacts. Un seul agent porte les modifications d'un fichier ; les rôles de revue restent en lecture seule.
- Ne pas exposer secrets, données personnelles ou données de production. Préserver les contrôles d'accès, contrats publics et validations métier.
- Pour une évolution non triviale, présenter le plan, les critères d'acceptation et les vérifications. Exécuter uniquement les contrôles autorisés dans un environnement de test approprié.
- Ne pas installer de dépendances, activer de services externes, lancer de migrations, modifier de contrats publics, publier ou déployer sans accord distinct. Aucun push, merge, suppression de branche ou commit automatique.
- Rapporter les preuves, commandes réellement exécutées, résultats, limites et décisions restantes.

Pour le déroulement complet, consulter `workflows/delivery.md`. Pour les opérations runtime, mémoire, patchs et revue externe, lire les règles dans `standards/common.md`. Pour les skills et extensions, appliquer `standards/agent-security.md`.
