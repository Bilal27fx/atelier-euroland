---
name: github-issues
description: Créer ou consulter une issue dans le fork de l’équipe Euroland.
---

1. Vérifiez le remote avec `git remote get-url origin` et la connexion avec `gh auth status`.
2. Utilisez le dépôt `OWNER/REPO` du fork comme cible explicite. Formulez le besoin, l’utilisateur et les critères observables.
3. Pour une création demandée, utilisez `gh issue create --repo OWNER/REPO --title TITRE --body-file FICHIER`. Retournez le lien de l’issue.
