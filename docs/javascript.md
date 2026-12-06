# JavaScript et TypeScript V3.3

Détection de package.json et tsconfig.json à la racine ; React, Vue, Next.js et TypeScript par dépendances. Les projets hybrides peuvent cumuler leurs profils. Aucun téléchargement automatique. L'inventaire liste les fichiers suivis ; ce n'est pas un parseur TypeScript.

| Contrôle | Fonction |
| --- | --- |
| node-syntax | node --check sur .js, .mjs et .cjs |
| eslint | Lint local |
| prettier | Vérification de format |
| tsc | Vérification TypeScript sans émission |
| vitest / jest | Tests selon le projet |
| npm-audit | Audit réseau explicite |

Les outils npm doivent être installés dans node_modules par le projet de confiance. Les exécutables sont résolus dans node_modules, sans npx ni installation. L'environnement POSIX est la cible testée par CI. Les tests et configurations peuvent exécuter du code ; aucune donnée de production. Les patches JS, TS et Vue sont autorisés dans les worktrees sous les règles habituelles. L'AST JS/TS et le support complet des monorepos restent hors périmètre.
