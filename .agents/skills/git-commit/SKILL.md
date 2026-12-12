---
name: git-commit
description: Préparer un commit ciblé après revue et vérifications.
---

1. Relisez le statut et le diff. Demandez à l’équipe de relire le changement si elle ne l’a pas encore fait.
2. Lancez `npm test` et `npm run build`. En cas d’échec, rapportez le résultat avant de committer.
3. Indexez les fichiers liés à l’issue et vérifiez le diff indexé. Committez avec un message clair. Le push et la PR font l’objet de demandes séparées.
