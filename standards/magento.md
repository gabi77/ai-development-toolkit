# Standard Magento / Adobe Commerce

Applicable uniquement aux modules et applications Magento concernés. Lire standards/php.md et profiles/magento.md. Vérifier édition, version, patchs, contraintes PHP, modules et dépendances.

Respecter les contrats de service, DI, plugins et observers ; éviter les modifications du cœur et préférer les points d'extension existants. Préserver le comportement des produits, commandes, réservations, paiements et intégrations réellement concernés. Vérifier scopes, areas, ACL, données EAV lorsqu'elles existent, cache et indexation. Analyser les requêtes et transactions avec les outils natifs ; tenir compte des versions de modules et de la configuration.

Préserver les contrats API et les noms de champs. Toute modification de schéma, data patch, mise à niveau, réindexation ou opération de cache doit être validée selon son impact ; aucune action de production automatique. Utiliser uniquement les tests et outils du dépôt effectivement disponibles.
