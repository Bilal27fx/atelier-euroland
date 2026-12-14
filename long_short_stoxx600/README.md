# Long/short equity bêta-neutre sur le STOXX 600

Deux stratégies (A : Sharpe ; B : Sharpe avec drawdown limité), paramètres figés sur 2011-2026, couverture du bêta par future sur l'indice, short à ESTER + 40 bps, spread de 4 bps.

| Dossier | Contenu |
| --- | --- |
| `notebooks/` | `stoxx600_extraction_v4.ipynb` (extraction des données) et `long_short_engine_v3.ipynb` (moteur, sections 21 à 29) |
| `fiche/` | PDF des fiches descriptives de A et B (frais, robustesse, hypothèses) |
| `resultats/` | `rets_v3.csv` (rendements mensuels de A et B, unités : rendement mensuel en décimal), graphiques et leur script |
| `tests/` | Tests du moteur et données synthétiques |
| `data/` | Explication des données (les CSV réels ne sont pas versionnés) |

Résultats en échantillon, après frais : A Sharpe 1,20 ; B Sharpe 1,23. Validation glissante sans regard vers le futur : 0,42 et 0,50. Univers = titres actuels du STOXX 600 (biais du survivant). Détails dans la fiche.
