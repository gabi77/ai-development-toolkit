# Magento 2 / Adobe Commerce

Read standards/magento.md when this profile is relevant. The detected profile is guidance, not proof of installed dependencies.

Inspect Magento edition, patch level, PHP matrix and module dependencies. Prefer DI, service contracts, plugins and observers over core edits; respect areas, scopes, indexers, cache types, declarative schema and setup patches. Do not flush production caches or run setup:upgrade automatically.

Apply only when selected in .ai-toolkit/profile.md; project-specific constraints override this guidance.
