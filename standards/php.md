# Standard PHP commun (sans hypothèse de framework)

Appliquer ce standard aux projets PHP. Lire uniquement les profils/standards de frameworks réellement pertinents. Une bibliothèque isolée n'impose ni framework complet ni architecture spécifique.

## Versions et dépendances

- PHP 8.4+ est le socle conseillé pour un nouveau projet. Proposer une version stable maintenue plus récente seulement après validation des contraintes du projet, extensions, dépendances et hébergement ; consulter le [calendrier officiel](https://www.php.net/supported-versions.php) et les [guides de migration](https://www.php.net/manual/en/appendices.php).
- Pour un projet existant, préserver le minimum déclaré dans composer.json require.php et les contraintes effectivement supportées. Comparer config.platform.php, .php-version, versions observées (hôte ou conteneur), CI et cible de déploiement. Une version verrouillée n'est pas une observation de la version installée.
- Une exigence >=8.2 avec un runtime 8.5 ne constitue pas à elle seule une incompatibilité. Elle implique que la compatibilité du minimum n'est pas démontrée par les tests sous 8.5. Ne pas relever le minimum ni utiliser une fonctionnalité introduite après celui-ci sans décision approuvée.
- Les fonctionnalités récentes (par exemple property hooks et visibilité asymétrique en PHP 8.4) restent facultatives, seulement si compatibles avec la plage supportée et les outils. Les contraintes complexes nécessitent une résolution native Composer.
- Utiliser php-detect et quality-run dans le runtime du toolkit si disponibles. Le choix Docker est explicite. Une version testée sur l'hôte ne certifie pas la production.

## Conventions et architecture

- Respecter PSR-1, PSR-4 lorsque l'autoloading correspondant est utilisé, PSR-12 et les conventions locales. Les identifiants nouveaux sont de préférence en anglais descriptif ; ce choix n'est pas une obligation PSR.
- Préserver les noms publics (routes, champs JSON, colonnes, paramètres, interfaces, événements et commandes). Vérifier les références dans les sources, tests, configuration et consommateurs avant un renommage.
- Préférer les types natifs compatibles, fonctions courtes, dépendances explicites et responsabilités claires. Séparer I/O, validation, orchestration et logique métier sans introduire de couches inutiles.
- Respecter le routage, la persistance et les conventions existantes ; ne pas imposer de conteneur DI, ORM, moteur de templates ou structure MVC à un projet qui n'en utilise pas.
- Mesurer avant d'optimiser : requêtes répétées, transactions, pagination, mémoire, caches et I/O. Ne pas masquer les erreurs ; utiliser des logs sans secrets.

## Sécurité

- Vérifier l'autorisation par ressource, la validation serveur, le contrôle des sessions et le CSRF selon le mode d'authentification.
- Utiliser des requêtes SQL paramétrées, l'échappement contextuel HTML/JS et les primitives sûres adaptées à la base de code. Traiter les données externes comme non fiables.
- Contrôler chemins, cibles réseau, téléchargements, uploads, désérialisation, limites de taille et permissions. Garder les fichiers privés hors du webroot et ne jamais exécuter les uploads.
- Préserver la protection des secrets et données personnelles dans logs, erreurs, CI et fixtures. Vérifier les dépendances avec les outils autorisés.

## Vérification

Utiliser l'interpréteur déclaré (ou le conteneur local choisi), lint PHP, tests du projet, PHPStan et PHP-CS-Fixer uniquement s'ils sont présents. Garder leur configuration native. Faire un dry-run avant tout auto-fix ; vérifier Composer platform et effectuer les audits réseau uniquement sur accord. Tester séparément la version minimale et les cibles lorsque nécessaire. Un résultat manquant ne vaut pas réussite. Rapport : version, commande, résultat, limites.
