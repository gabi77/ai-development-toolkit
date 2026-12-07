# Standard Symfony

Applicable uniquement aux projets Symfony effectivement concernés. Lire standards/php.md et profiles/symfony.md. Identifier la version du framework et les composants réellement utilisés ; vérifier la compatibilité PHP et les dépréciations version par version.

- Respecter le conteneur de services, l'autowiring, les attributs ou fichiers de configuration et les conventions de découverte des contrôleurs, formulaires, commandes et subscribers.
- Préserver les routes, contrats Serializer/DTO, Validator et formulaires, les intégrations API, événements et consommateurs. Les changements de noms couvrent YAML, XML, PHP et autres références.
- Doctrine uniquement si présent : vérifier mappings, noms de colonnes distincts des propriétés, transactions, N+1, requêtes paramétrées et migrations. Aucune migration appliquée sans accord.
- Security : access_control, voters et autorisations par objet selon la configuration. Twig uniquement si utilisé : échappement contextuel et prudence avec raw. Messenger uniquement si utilisé : contrats, idempotence, retry et transport.
- Utiliser les commandes bin/console et suites existantes seulement lorsqu'elles sont disponibles et dans un environnement autorisé ; ne pas supposer leur présence.
