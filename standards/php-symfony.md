# Standard PHP commun / complément Symfony

Les règles PHP sont générales ; les exemples Symfony, Doctrine, Twig et Messenger ne s'appliquent que si les composants correspondants existent dans le projet. Lire les profils actifs dans `.ai-toolkit/profile.md`.

## Profil du dépôt à identifier avant toute action

- Version PHP (Composer platform, CI, runtime), version du framework effectivement installé (`composer.lock`), bibliothèques et bundles installés.
- Architecture réelle (DDD, hexagonale, services, MVC, modules ou structure conventionnelle Symfony), points d'entrée HTTP/CLI/messages.
- Outils qualité réellement présents, niveau d'exigence, tests et fixtures.
- Contraintes de compatibilité : REST/GraphQL, Doctrine, serializer, Twig, Messenger, jobs, fichiers config, caches et consommateurs externes.

## Référence technique : PHP 8.4 et versions ultérieures

- Socle recommandé pour les nouveaux projets : **PHP 8.4 minimum**. Proposer une version stable plus récente, notamment PHP 8.5 ou 8.6, si elle est maintenue et compatible ; consulter le [calendrier officiel](https://www.php.net/supported-versions.php) et les guides de migration. La version minimale d'un projet existant reste contractuelle tant qu'une migration n'est pas approuvée. Avant édition, comparer `composer.json` (`require.php`, éventuel `config.platform.php`), version CLI/CI/runtime et dépendances verrouillées ; identifier toute divergence.
- Vérifier la compatibilité réelle avec la version PHP ciblée des versions Symfony, Doctrine, PHPUnit, PHPStan, PHP-CS-Fixer et des bundles installés, sans supposer qu'une version est compatible.
- Prendre en compte les dépréciations et changements de comportement de chaque version traversée ; traiter leurs impacts sur les signatures, types nullable, extensions et tests sans modifications globales non demandées.
- Les fonctionnalités récentes (par exemple *property hooks* et visibilité asymétrique depuis PHP 8.4) sont **facultatives** : ne les introduire que si elles clarifient le code et si l'outillage du dépôt cible les accepte. Préserver les contrats et le comportement. Une exécution réussie sous une version récente ne prouve pas la compatibilité avec une version inférieure.
- Pour valider les modifications PHP, utiliser **l'interpréteur PHP déclaré par le projet cible** (tester aussi la version minimale déclarée lorsqu'elle diffère de la version cible) (`php -v`, `php -l`, PHPUnit et analyse statique si disponibles), et signaler clairement tout test exécuté sous une autre version.

## Styles et nommage

- PSR-1 : structure et conventions de base ; PSR-4 : autoloading ; PSR-12 : style de code. Appliquer les règles locales plus strictes si explicites.
- **L'anglais n'est pas une obligation PSR** : c'est la politique du pack pour le code métier **nouveau**.
- Types/classes/interfaces/traits/enum : `PascalCase` ; méthodes/variables/propriétés : `camelCase` ; constantes : `UPPER_SNAKE_CASE` sous réserve des conventions de la base ; namespace aligné sur Composer/PSR-4 ; noms expressifs.
- Conserver tels quels les identifiants hérités qui font partie d'un contrat externe, sauf migration validée. Les noms Symfony auto-découverts (ex. `*Controller`, `*Type`, `*Command`, `*Subscriber`) doivent préserver leur wiring.
- Un changement de nom doit couvrir usages PHP, tests, YAML/XML/PHP config, DI, expressions Twig, routes, attributs, formulaires, serializer, OpenAPI, traductions et intégrations externes selon pertinence.

## Qualité et conception

- Petits services composables. Ne pas écrire de logique métier coûteuse dans les contrôleurs ; séparer I/O, validation, orchestration et domaine.
- Injection de dépendances plutôt que recherche de services globale. Favoriser les types natifs documentables, contrats stables et gestion d'exceptions contextualisée.
- Méthodes courtes et testables, effets de bord clairs, pas d'abstraction prématurée ni de sur-ingénierie.
- Performances : surveiller N+1 Doctrine, transactions, pagination, cache invalidation, requêtes non indexées ; mesurer avant d'optimiser.
- Ne pas masquer les exceptions ou transformer un échec en succès silencieux ; privilégier logs structurés sans données sensibles.

## Sécurité Symfony et PHP

- Authentification vs autorisation : vérifier les **droits par ressource** et l'absence d'IDOR (voters, access_control, contrôles métier).
- Contrôler le CSRF selon le type d'authentification et l'usage (formulaires et actions d'état en session) ; ne pas présenter CSRF comme pertinent à toutes les API stateless avec jeton.
- Injection SQL/Doctrine : paramètres liés, QueryBuilder/ORM correctement utilisés ; jamais concaténer une entrée non fiable dans SQL ou DQL.
- Injection de commande, chemins de fichier et SSRF : valider les cibles et les autorisations, minimiser les accès filesystem/réseau.
- XSS : échappement contextuel Twig ; limiter `raw`, encodage HTML et JavaScript correct ; ne pas interpréter des chaînes utilisateurs comme du HTML sûr.
- Validation serveur, limites de taille, upload MIME/contenu, extensions, dossier hors webroot, nom généré par serveur ; pas d'exécution des fichiers uploadés.
- Secrets par configuration sécurisée, jamais codés en dur, ni exposés dans logs, CI ou messages d'erreur.
- Serializer / mass assignment : DTO/validation/groups explicites ; limiter champs modifiables.
- Données personnelles : minimisation et non-divulgation dans traces et fixtures publiques.
- Dépendances : composer audit, versions supportées ; ne pas « corriger » des alertes sans évaluer les compatibilités.

## Vérifications proportionnées

1. Syntaxe PHP modifiée (`php -l`) et lint Symfony si disponible.
2. Test ciblé des comportements modifiés, puis suites pertinentes.
3. `phpstan` / `php-cs-fixer` seulement si présents ; style en dry-run avant toute application.
4. `composer audit` si possible (nécessite accès dépendances/au registre ; noter impossibilité réseau).
5. Révisions humaines des contrats publics, sécurité sensible et changements de schéma.

L'absence d'outil ne vaut pas réussite ; rapporter `non exécuté` et pourquoi.
