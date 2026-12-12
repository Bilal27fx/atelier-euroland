# Atelier Euroland

Kit de démarrage pour l’atelier de recherche agentique de Centrale Marseille.

**Sujet** : vous préparez le prochain comité d’investissement du fonds Euroland. À partir du portefeuille, du benchmark et de l’univers fournis, construisez un système agentique qui aide le gérant à décider quels émetteurs approfondir. Le choix de l’architecture, des outils métier et de l’interface appartient à l’équipe.

## Démarrer

Formez un binôme ou un trinôme, créez un fork pour l’équipe et invitez vos coéquipiers. Clonez ce fork et ouvrez le dossier dans Orca. Utilisez Node.js 24 et npm.

```sh
npm ci
npm run dev
```

Ouvrez l’adresse locale affichée par Vite. La page vérifie les trois CSV et permet de les télécharger. Elle constitue un point de départ pour votre prototype.

## Travailler en équipe

1. Vérifiez le nom du fork avec `git remote get-url origin` et votre connexion GitHub avec `gh auth status`. Connectez-vous via `gh auth login --web --git-protocol https` si nécessaire.
2. Faites créer la première issue dans votre fork depuis Orca avec le skill `github-issues`. Si l’onglet Issues manque, le propriétaire l’active dans **Settings → General → Features**.
3. Travaillez sur une branche, relisez le diff, puis utilisez le skill `git-commit`. Ouvrez la PR vers le `main` de votre fork. Une autre personne relit et teste le changement.
4. Si vous voulez visualiser les branches dans Orca, cherchez **Git Graph** dans **Settings → Plugins**. Les deux skills de travail sont versionnés dans le dépôt. Codex et OpenCode les trouvent sous `.agents/skills/`, Claude Code sous `.claude/skills/`.

```sh
npm test
npm run build
```

## Données

Les [CSV de recherche](data/research/) sont inclus dans le clone. Ils donnent les indicateurs de synthèse des 209 émetteurs et les poids des 211 constituants du benchmark. Les positions d’Euroland sont indisponibles dans cet export. La page de démarrage utilise un jeu synthétique. Le [dictionnaire](docs/donnees.md) précise les colonnes, leurs unités et le traitement des données manquantes. Placez les exports dont l’usage est limité dans `data/local/`, en dehors du front public et selon les droits des sources. Gardez les clés de modèle dans l’environnement de votre serveur ou de votre script local.

## Publier une démo

Sur votre fork public, le propriétaire active **Actions**, puis choisit **GitHub Actions** dans **Settings → Pages → Build and deployment → Source**. Dans **Actions → Déployer sur GitHub Pages**, lancez **Run workflow** sur `main`.

Le job publie le dossier `dist/`. Son résultat contient le lien public. Les merges suivants dans `main` redéploient le front. GitHub Pages sert des fichiers statiques. Faites tourner les appels à un modèle avec une clé depuis un serveur local pour la soutenance. Si vous publiez un scénario préenregistré, indiquez-le dans votre interface.

## Soutenance de janvier

Faites tourner votre système sur une question concrète. Montrez ce que le gérant peut en tirer, comment vérifier une affirmation importante et quelle décision d’architecture a le plus compté. Pour la séance de démarrage, visez un premier parcours utilisable et une PR qui permet de reprendre le travail.
