# Publier ce pack sur votre compte GitHub

Le dépôt local s'appelle `IA-agent-project-php`. Créer sur GitHub un dépôt **vide** de ce nom sous votre compte (ne pas cocher « Ajouter README », `.gitignore` ou licence, car ces fichiers existent déjà dans le pack).

Après extraction du ZIP dans le dossier `IA-agent-project-php`, depuis ce dossier :

```bash
git init -b main
git add .
git commit -m "Initial PHP Symfony multi-agent standard for Claude and Codex"
git remote add origin https://github.com/gabi77/ai-development-toolkit.git
git push -u origin main
```

Utiliser un accès GitHub autorisé (SSH ou HTTPS avec Git Credential Manager) pour publier. Ne jamais coller de jeton d'accès dans une conversation ou dans les fichiers du dépôt.
