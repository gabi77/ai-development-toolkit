# Matrice de spécialisation des agents

Les dix identifiants historiques sont conservés pour ne pas casser les appels Claude/Codex. Les agents choisissent les standards actifs ; ils ne changent pas de permissions. Pour PHP, le standard commun est indépendant des standards Symfony, Magento et Laravel, chargés seulement si pertinents. Voir [le routage PHP](php-guidance.md).

| Agent | PHP | Python | JS/TS | IaC |
|---|---|---|---|---|
| implementer | PHP, contrats | Python, imports | JS/TS, types | Propositions, sans déploiement |
| refactorer | Comportement, PSR | Comportement, PEP 8 | Comportement, conventions | Modules à comportement constant |
| naming-psr | PSR et anglais | PEP 8 et conventions | Conventions et types | Nommage des ressources sans modification d'état |
| reviewer | Diff et régressions | Diff et régressions | Diff et régressions | Revue statique |
| security-auditor | Autorisations, entrées | Autorisations, entrées | Frontières client/serveur | IAM, secrets, état |
| test-engineer | PHPUnit/Pest | pytest | Vitest/Jest | Validation locale |
| architect | Framework et services | Modules et APIs | Modules et rendu | Dépendances et impacts |
| planner | Plan et critères | Plan et critères | Plan et critères | Plan et approbations |
| performance-auditor | Cache, SQL, I/O | I/O, concurrence | Rendu, I/O | Coûts et ressources, sans accès live |
| documentation-engineer | README, ADR | README, ADR | README, ADR | README, ADR |

Les exemples sont indicatifs. Respecter les permissions de chaque contrat, les versions du projet et l'environnement de test. Aucune intervention sur des systèmes externes ou de production sans autorisation.
