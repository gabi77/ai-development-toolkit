# Docker / Terraform V3.4

Détection des Dockerfile/Compose et fichiers .tf à la racine. Profils explicites possibles. Inventaire des chemins suivis uniquement, sans lecture des states ni variables.

| Contrôle | Fonction |
| --- | --- |
| hadolint | Dockerfile racine |
| compose-config | Validation silencieuse de la configuration Compose |
| terraform-fmt | Vérification du format, sans écriture |
| terraform-validate | Validation locale ; providers et modules déjà initialisés |

Les outils sont préinstallés par le développeur. Les configurations peuvent lire des variables locales et Terraform peut charger des plugins ; utiliser un environnement de test sans secrets. Aucun init, build, pull, plan, apply, destroy ou déploiement automatique. Les patches .tf, Dockerfile et noms Compose standard sont permis après validation humaine ; tfvars, state et chemins sensibles sont refusés. Les tests simulent les exécutables ; une validation réelle sur un projet IaC reste nécessaire.
