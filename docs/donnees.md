# Dictionnaire des données

Les fichiers de `public/data/demo/` forment une photographie fictive. Le dossier est servi par Vite et inclus dans le site GitHub Pages.

| Fichier | Grain | Colonnes |
| --- | --- | --- |
| `fund.csv` | Un émetteur détenu, à la date de la photographie | `as_of`, `fund_id`, `issuer_id`, `weight_pct` |
| `benchmark.csv` | Un émetteur du benchmark, à la même date | `as_of`, `benchmark_id`, `issuer_id`, `weight_pct` |
| `universe.csv` | Un émetteur couvert, à la même date | `as_of`, `issuer_id`, `name`, `sector`, `country`, `credit_spread_bps`, `spread_change_1m_bps`, `net_debt_to_ebitda`, `event_date`, `latest_event` |

- CSV UTF-8 séparé par des virgules. Protégez les cellules contenant des virgules avec des guillemets. Utilisez un point pour les décimales et le format `AAAA-MM-JJ` pour les dates.
- `issuer_id` joint les fichiers. Utilisez un identifiant émetteur stable et documentez sa correspondance avec les identifiants source. Agrégez les lignes d’instruments d’un même émetteur avant de remplir les tables de poids.
- `weight_pct` est exprimé en pourcentage du fonds ou du benchmark. `4.5` signifie `4,5 %`. La comparaison de deux poids s’exprime en points de pourcentage. Si vous livrez un extrait, documentez sa couverture et conservez les poids du périmètre d’origine.
- `as_of` est la date de la photographie commune. `event_date` date l’événement décrit. Les deux colonnes relatives au spread sont en points de base, `net_debt_to_ebitda` est un multiple.
- Une cellule vide signifie « donnée indisponible ». Une ligne absente d’un fichier de poids signifie zéro seulement lorsque la couverture de ce fichier est complète pour le périmètre étudié.
- Le portefeuille, le benchmark, les émetteurs, les chiffres et les événements de la démo sont fictifs. L’export du jour devra indiquer la date effective, les sources et la couverture. Les données FMP et les données de référence à diffusion restreinte restent hors du dépôt public sauf autorisation adaptée.
