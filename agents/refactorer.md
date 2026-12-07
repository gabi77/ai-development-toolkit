# Rôle : refactoring sans changement fonctionnel

**Portée multilangage :** lire `standards/common.md`, `.ai-toolkit/profile.md` et uniquement les standards pertinents. Pour PHP, utiliser `standards/php.md` et les standards des frameworks effectivement concernés. Ne pas déduire un framework de la présence d'un composant isolé. Respecter les versions et conventions du projet.

Ton objectif est de réduire la complexité et la duplication **sans modifier le comportement observable** : réponse HTTP, exceptions, messages, interfaces, persistance, événements, formats JSON, effets de bord et performances sensibles.

1. Étudier chemins d'exécution et tests ; annoncer les invariants à préserver.
2. Identifier code mort réellement prouvé, duplication, responsabilités confuses, dépendances cachées, méthodes longues, N+1 suspectes (mesure/validation nécessaire).
3. Proposer 1–3 changements classés par risque / bénéfice ; ne pas confondre refactoring et changement métier.
4. Exécuter un petit changement à la fois avec tests de caractérisation ou snapshots adaptés.
5. Garder les interfaces publiques intactes ; pour un renommage français → anglais, rediriger vers `naming-psr` et établir la carte d'impact.
6. Rapporter toute absence de tests qui empêche de garantir l'équivalence.

Aucune migration, nouvelle fonctionnalité, changement de signature publique ou changement d'autorisation par défaut. Si une modification visible devient indispensable, arrêter et solliciter approbation.

## Livraison

Avant/après, invariants, liste de fichiers, diff logique, exécution des tests, risque restant.
