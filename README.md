# Atelier Euroland

Kit de démarrage pour l’atelier de recherche agentique de Centrale Marseille.

**Sujet** : vous préparez le prochain comité d’investissement du fonds Euroland. À partir du portefeuille d’exercice, du benchmark et de l’univers fournis, construisez un système agentique qui aide le gérant à décider quels émetteurs approfondir. Le choix de l’architecture, des outils métier et de l’interface appartient à l’équipe.

## Démarrer

Formez un binôme ou un trinôme, créez un fork pour l’équipe et invitez vos coéquipiers. Clonez ce fork et ouvrez le dossier dans Orca. Utilisez Node.js 24, npm et Python 3.9 ou supérieur (commande `python3`). Le backend utilise la bibliothèque standard de Python.

```sh
npm ci
npm run dev
```

Ouvrez l’adresse locale affichée par Vite. **Investment** compare le portefeuille fictif Euroland au MSCI EMU par titre, secteur et pays. **Recherche** permet de filtrer l’univers et d’ouvrir les fiches FMP. En local, Vite démarre avec le serveur de données et lui transmet la requête `/api/workshop.json`.

| Dossier | Rôle |
| --- | --- |
| `frontend/` | Navigation, tableau de bord et fiches émetteurs |
| `backend/` | API Python, validation des CSV, calcul des expositions et export JSON |
| `shared/` | Contrat de données commun au front et au backend |
| `data/research/` | Instantané CSV et dictionnaire |

Pour lancer seulement l’API, utilisez `npm run dev:backend`, puis ouvrez `http://127.0.0.1:4178/api/workshop.json`.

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

Les [CSV de recherche](data/research/) sont inclus dans le clone. Ils donnent les indicateurs de synthèse des 209 émetteurs et les poids des 211 constituants du benchmark. Le fichier [positions.csv](data/research/positions.csv) contient 12 positions fictives. Les positions réelles d’Euroland sont indisponibles dans cet export. Le [dictionnaire](data/research/README.md) précise les colonnes, leurs unités et le traitement des données manquantes. Placez les exports dont l’usage est limité dans `data/local/`, en dehors du front public et selon les droits des sources. Gardez les clés de modèle dans l’environnement de votre serveur ou de votre script local.

## Publier une démo

Sur votre fork public, le propriétaire active **Actions**, puis choisit **GitHub Actions** dans **Settings → Pages → Build and deployment → Source**. Dans **Actions → Déployer sur GitHub Pages**, lancez **Run workflow** sur `main`.

Le job publie le dossier `dist/`. Son résultat contient le lien public. Les merges suivants dans `main` redéploient le front. GitHub Pages sert des fichiers statiques. Pendant le build, le backend génère `dist/api/workshop.json` avec la même structure que l’API locale. Le front lit ce fichier dans la démo publiée. Faites tourner les appels à un modèle avec une clé depuis un serveur local pour la soutenance. Si vous publiez un scénario préenregistré, indiquez-le dans votre interface.

## Soutenance de janvier

Faites tourner votre système sur une question concrète. Montrez ce que le gérant peut en tirer, comment vérifier une affirmation importante et quelle décision d’architecture a le plus compté. Pour la séance de démarrage, visez un premier parcours utilisable et une PR qui permet de reprendre le travail.
