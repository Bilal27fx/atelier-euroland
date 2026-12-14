# Données

`stoxx600_extraction/` : sortie de `notebooks/stoxx600_extraction_v4.ipynb` (600 titres du STOXX 600, cours Yahoo Finance via API, taux sans risque), CSV compressés en gzip (`gunzip -k`). Données publiques de l'API, versionnées à la demande de l'équipe malgré la consigne du dépôt sur les données de fournisseur. Provenance : API Yahoo Finance, extraction du 9 décembre 2026. Prix en devise locale, rendements en décimal. Le cache intermédiaire et le dictionnaire pickle ne sont pas inclus : le notebook les régénère.

`tests/testdata_synthetique.tar.gz` : données synthétiques au même format que les CSV du moteur, pour lancer les tests (`tar xzf`, puis `python3 tests/test_v3.py <notebook> testdata`).
