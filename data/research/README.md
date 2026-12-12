# Données de recherche pour l’atelier

| Fichier | Contenu | Date |
| --- | --- | --- |
| [universe.csv](universe.csv) | 209 émetteurs, quelques indicateurs de marché et de bilan, et le titre de la dernière actualité disponible | Données observées jusqu’au 11 décembre 2026 |
| [benchmark.csv](benchmark.csv) | 211 constituants et leurs poids de référence, dont deux sans correspondance dans l’univers | 10 décembre 2026 |

Les fichiers sont en CSV UTF-8. Joignez-les sur `issuer_id`. Une valeur vide signifie que la donnée est indisponible. `weight_pct` et les colonnes `*Percent` sont exprimées en pourcentage. `vsBenchmarkPoints` est exprimé en points de pourcentage et les ratios `*ToEbitda` en multiples. Le prix de clôture est en devise locale.

Sources : Financial Modeling Prep pour les données émetteur, les chiffres de marché et les actualités. iShares CSEMU pour la composition de référence. Les positions d’Euroland sont indisponibles dans cet export. Le portail charge son propre jeu fictif de démarrage.
