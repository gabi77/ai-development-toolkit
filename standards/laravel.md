# Standard Laravel

Applicable uniquement aux applications Laravel concernées. Lire standards/php.md et profiles/laravel.md. Vérifier la version verrouillée, les contraintes PHP, le conteneur de services, les conventions du projet et les paquets utilisés.

Respecter routes, middleware, form requests, policies et autorisations par objet. Eloquent seulement si présent : paramètres liés, eager loading, transactions, migrations et contrats de données. Utiliser Blade et les mécanismes d'échappement seulement lorsque pertinents. Vérifier queues, retry et idempotence si utilisés. Garder les configurations et suites Pest/PHPUnit existantes.

Ne pas lancer de migrations, jobs ou commandes Artisan modifiant l'environnement sans accord. Tester sur une base et des services dédiés, pas en production.
