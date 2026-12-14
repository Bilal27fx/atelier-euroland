import os, numpy as np, pandas as pd
from harness import run_nb_code
NB = "long_short_engine.ipynb"; D = os.path.abspath("testdata")
res = []
def check(name, ok, info=""):
    res.append(bool(ok)); print(("PASS" if ok else "FAIL"), name, info)

ns = run_nb_code(NB, D, "REPO_BPS = 0.0")
clean = ns["clean_prices"]
L0 = ns["CLEAN_LOG"]
check("données synthétiques : seule l'erreur plantée (T033.AS, 2015-10-02, x10 sur 1 séance) est corrigée",
      len(L0) == 1 and L0.ticker.iloc[0] == "T033.AS" and str(L0.date.iloc[0]) == "2015-10-02" and "pic" in L0.correction.iloc[0], str(L0.values.tolist()))
check("données synthétiques : le cours corrigé du 02/10/2015 est revenu au niveau voisin (~50)", 45 < ns["prices"].loc["2015-10-02", "T033.AS"] < 56)

# --- série de base 7j/7 (week-ends recopiés), marche aléatoire douce
rng = np.random.default_rng(0)
idx = pd.date_range("2015-01-01", periods=1500, freq="D")
def base_series(n=1500, seed=0):
    r = np.random.default_rng(seed).normal(0.0003, 0.012, n)
    p = 100 * np.exp(np.cumsum(r))
    s = pd.Series(p, index=idx[:n])
    wk = s.index.dayofweek >= 5
    s[wk] = np.nan; s = s.ffill()                 # week-ends recopiés
    return s
A = base_series(seed=1); B = base_series(seed=2); C = base_series(seed=3); Dd = base_series(seed=4); E = base_series(seed=5)
px = pd.DataFrame({"A": A, "B": B, "C": C, "D": Dd, "E": E})
orig = px.copy()

# A : unité divisée par 100 sur 7 jours (comme ROSE.L), puis retour
a0, a1 = pd.Timestamp("2016-03-10"), pd.Timestamp("2016-03-17")
px.loc[a0:a1, "A"] = px.loc[a0:a1, "A"] / 100
# B : pic isolé x5 un seul jour (comme RILBA.CO), + pic x2 sur 2 jours
px.loc["2017-05-31", "B"] = px.loc["2017-05-30", "B"] * 5
px.loc["2018-02-12":"2018-02-13", "B"] = px.loc["2018-02-09", "B"] * 2
# C : changement d'unité PERMANENT x100 en cours de série + vrai mouvement résiduel -45 % sur un trou de 1 an (comme BGEO.L)
c_cut = pd.Timestamp("2016-06-01")
px.loc[:c_cut - pd.Timedelta(days=1), "C"] = px.loc[:c_cut - pd.Timedelta(days=1), "C"] / 100   # début de série en unité /100
px.loc[pd.Timestamp("2015-12-01"):pd.Timestamp("2016-05-31"), "C"] = np.nan                       # trou
# D : vrais mouvements à préserver : krach -45 % permanent, +400 % permanent (cas Abivax), +60 % puis +40 % supplémentaires
d_cut = pd.Timestamp("2016-09-01"); px.loc[d_cut:, "D"] = px.loc[d_cut:, "D"] * 0.55
d2 = pd.Timestamp("2017-09-01"); px.loc[d2:, "D"] = px.loc[d2:, "D"] * 5.0
# E : aucun défaut
out, log = clean(px)

# A : retour exact à la série d'origine
chk = out["A"] / orig["A"]
check("A (unité /100 sur 7 j) : série corrigée == série d'origine", np.allclose(chk.dropna(), 1.0, atol=1e-9), f"max écart {np.abs(chk-1).max():.2e}")
# B : pics supprimés
ratio_B = out["B"] / orig["B"]
check("B (pic x5 d'un jour) : supprimé", abs(out.loc["2017-05-31", "B"] / orig.loc["2017-05-31", "B"] - 1) < 0.02)
check("B (pic x2 sur 2 jours) : supprimé", np.allclose(out.loc["2018-02-12":"2018-02-13", "B"] / orig.loc["2018-02-12":"2018-02-13", "B"], 1.0, atol=0.05))
check("B : le reste de la série n'est pas modifié", np.allclose(ratio_B.drop(pd.to_datetime(["2017-05-31", "2018-02-12", "2018-02-13"]), errors="ignore").dropna(), 1.0, atol=1e-9))
# C : début de série remis à l'unité de la fin
cc = out["C"].dropna(); oc = orig["C"].dropna()
before = cc[:c_cut - pd.Timedelta(days=1)]
r_before = (before / oc.reindex(before.index))
check("C (unité permanente x100 après trou) : début remis dans l'unité de la fin", np.allclose(r_before, 1.0, atol=1e-9), f"{r_before.min():.4g}-{r_before.max():.4g}")
check("C : partie récente intacte", np.allclose(cc[c_cut:], oc[c_cut:]))
# D : vrais mouvements préservés
check("D (krach -45 % et +400 % permanents) : aucune correction", np.allclose(out["D"].dropna(), px["D"].dropna()) and (log.ticker == "D").sum() == 0)
# E : intacte
check("E (série propre) : identique", np.allclose(out["E"], px["E"]) and (log.ticker == "E").sum() == 0)
# journal
kinds = log.groupby("ticker").correction.apply(list).to_dict()
check("journal : A = 2 sauts d'unité", len(kinds.get("A", [])) == 2 and all("unité" in k for k in kinds["A"]), str(kinds.get("A")))
check("journal : B = 2 pics isolés", len(kinds.get("B", [])) == 2 and all("pic" in k for k in kinds["B"]), str(kinds.get("B")))
check("journal : C = 1 saut d'unité", len(kinds.get("C", [])) == 1 and "unité" in kinds["C"][0], str(kinds.get("C")))
# idempotence + NaN préservés + prix non touchés ailleurs
out2, log2 = clean(out)
check("idempotent : un 2e passage ne change rien", np.allclose(out2.fillna(-1), out.fillna(-1)) and len(log2) == 0, str(len(log2)))
check("NaN (trou, avant cotation) préservés", out["C"].isna().equals(px["C"].isna()))
# non-régression de la perte : un short de 5 % sur A au pire moment ne fait plus -370 % du capital
r_raw = px["A"].loc["2016-03-17"] / px["A"].loc["2016-03-09"] - 1
r_cl = out["A"].loc["2016-03-17"] / out["A"].loc["2016-03-09"] - 1
check("rendement fenêtre ROSE-like : brut ≈ -99 %, nettoyé raisonnable (|r| < 20 %)", r_raw < -0.9 and abs(r_cl) < 0.2, f"brut {r_raw:.2%} -> nettoyé {r_cl:.2%}")

# --- bout en bout : on injecte les erreurs dans les prix du jeu de test et on vérifie que le moteur retrouve les mêmes résultats qu'avec les prix propres
src = pd.read_csv(f"{D}/prices_close.csv", index_col=0, parse_dates=True)
tick = [c for c in src.columns if c not in ("STOXX600", "RF_INDEX")]
bad = src.copy()
t0, t1, t2 = tick[3], tick[10], tick[40]
bad.loc["2019-03-04":"2019-03-12", t0] = bad.loc["2019-03-04":"2019-03-12", t0] / 100
bad.loc["2020-08-31", t1] = bad.loc["2020-08-28", t1] * 6
bad.loc["2014-01-01":"2014-12-31", t2] = bad.loc["2014-01-01":"2014-12-31", t2] * 100
td = os.path.abspath("td_bad"); os.makedirs(td, exist_ok=True)
import shutil
for f in os.listdir(D):
    if f != "prices_close.csv": shutil.copy(f"{D}/{f}", td)
bad.to_csv(f"{td}/prices_close.csv")
nb_ = run_nb_code(NB, td, "REPO_BPS = 0.0")
nb_raw = run_nb_code(NB, td, "REPO_BPS = 0.0\nCLEAN_PRICES = False")
ref = ns["RES"]["monthly"]["ret_total"]
got = nb_["RES"]["monthly"]["ret_total"]; raw = nb_raw["RES"]["monthly"]["ret_total"]
check("bout en bout : 3 titres corrompus => 3+ corrections au journal", nb_["CLEAN_LOG"].ticker.nunique() >= 3, str(nb_["CLEAN_LOG"].ticker.unique()))
check("bout en bout : rendement mensuel max écart nettoyé vs propre < 1 % (pics résiduels éventuels)", np.abs(got - ref).max() < 0.01, f"{np.abs(got-ref).max():.4f}")
check("bout en bout : sans nettoyage l'écart est plus grand", np.abs(raw - ref).max() > np.abs(got - ref).max(), f"brut {np.abs(raw-ref).max():.4f} vs nettoyé {np.abs(got-ref).max():.4f}")
print(f"\n{sum(res)}/{len(res)} tests OK")
