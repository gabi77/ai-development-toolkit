# Workflow d'intervention sur un projet logiciel

## 1. Qualification

Confirmer le comportement attendu, la branche et le diff, les versions et frameworks pertinents, les interfaces exposées et les tests. Identifier si l'opération est à comportement constant, un changement de contrat ou une nouvelle fonctionnalité.

## 2. Attribution claire

- Nouvelle règle métier / correction d'anomalie : `implementer`.
- Simplification sans effet observable : `refactorer`.
- Mise en conformité de noms en français et conventions : `naming-psr` (audit et cartographie d'abord).
- Tests manquants / échecs CI : `test-engineer`.
- Revue indépendante : `reviewer`.
- Surfaces sensibles (auth, comptes, fichiers, API, données, SQL, paiement) : `security-auditor`.

## 3. Conditions d'arrêt et approbation

Demander une décision avant de modifier : contrat HTTP ou JSON, schéma de données ou migration, fichier généré utilisé par un tiers, interface partagée, route publique, identifiant externe, permissions et authentification, dépendance majeure, suppression de code ou changement susceptible de modifier un comportement métier. Expliquer le coût de compatibilité, la solution alternative, la migration éventuelle et le plan de retour arrière.

Pour un renommage, séparer les **identifiants internes** (autorisés après analyse de tous les usages) des **identifiants contractuels** (pas de modification par défaut). Une conversion français → anglais ne justifie jamais à elle seule une rupture de contrat.

## 4. Travail et séparation

Un seul agent écrit à la fois dans un même chemin. Le reviewer et le security-auditor sont indépendants et ne font aucune édition. L'implémenteur ou le refactorer produit un diff minimal ; le test engineer complète par des tests distincts après synchronisation.

## 5. Validation

- Tests spécifiques au changement et analyse des cas limites.
- Couverture des chemins d'échec, des autorisations, du type et de la compatibilité sérialisée.
- Contrôles PSR / syntaxe / analyse statique / audit de dépendances si configurés.
- Relecture des modifications de config, de DI, du schéma, des commandes et des migrations.

## 6. Format d'une revue

Présenter chaque constat comme : `Criticité [P0/P1/P2/P3] — chemin:ligne — fait observé — impact concret — condition de reproduction — correction proposée — niveau de confiance`.

P0 : exposition critique ou blocage général ; P1 : bug sécurité/fonctionnel probable important ; P2 : défaut circonscrit/maintenance significative ; P3 : amélioration facultative. Ne pas multiplier les notes P3. Ne pas supposer qu'un fichier est sûr faute d'avoir pu l'inspecter.

## 7. Critères de livraison

Documenter l'objectif, les changements exacts, les vérifications réellement exécutées et leurs résultats, l'exposition résiduelle, les points non vérifiés, ainsi que les actions requérant validation humaine. Un résultat non testé ne doit pas être présenté comme une régression exclue.

## 8. V2 orchestration

For complex work: project-discovery → planner → architect → human approval when required → existing implementer/refactorer/naming-psr → test-engineer → reviewer and relevant security/performance auditors → documentation-engineer → human release decision. Small changes may use the shorter original flow. Read active profiles and the installed role/module selection from .ai-toolkit/profile.md. Use memory only if installed and relevant. If a suggested role is unavailable, assign an authorized human review instead of inventing an available agent. Reuse the skills by name; never invoke all agents by default. Independent reviews use the same frozen diff; cross-provider review is opt-in. Preserve actual test evidence and update memory only with permission.
