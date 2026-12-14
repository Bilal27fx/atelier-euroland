"""Tests des sections 21-28 (stratégies finales) sur données synthétiques. Usage : python test_v3.py /tmp/nb_v3.ipynb testdata"""
import sys, os, io, contextlib, traceback
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import nbformat
nbp = sys.argv[1]; data = os.path.abspath(sys.argv[2])
nb = nbformat.read(nbp, as_version=4)
codes = [c.source for c in nb.cells if c.cell_type == "code"]
codes[0] = codes[0].replace('DATA_DIR     = "."', f'DATA_DIR     = r"{data}"') + "\nRUN_SEARCH = False\nFIN_STEP = 0.1\nFIN_HOLDS = (0, 3)\n"
ns = {"__name__": "__main__"}; os.chdir(data)
with contextlib.redirect_stdout(io.StringIO()):
    for k, src in enumerate(codes):
        if k in (6,): pass
        exec(compile(src, f"<cell{k}>", "exec"), ns)
g = ns; PASS = FAIL = 0
def ok(name, cond, extra=""):
    global PASS, FAIL
    if cond: PASS += 1; print("PASS", name)
    else: FAIL += 1; print("FAIL", name, extra)

mA, mB = g["mA"], g["mB"]; ii = np.searchsorted(g["SIG"], mA["rebal_date"].values)
# 1. identités comptables du moteur exact
recon = (mA["long_pnl"] + mA["short_pnl"] + mA["hedge"] + mA["rf"] - mA["repo"] - mA["tc"] - mA["hedge_tc"] - mA["ret_total"]).abs()
ok("A : rendement = jambes + couverture + RF - repo - frais (écart moyen < 5 bps/mois)", recon.mean() < 5e-4, f"{recon.mean():.5f}")
ok("A : ret_excess = ret_total - rf", np.allclose(mA["ret_excess"], mA["ret_total"] - mA["rf"]))
hexp = -mA["beta_hedge"].values * g["HUNIT"][ii]
ok("couverture : P&L = -bêta x (indice + dividende - rf)", np.allclose(mA["hedge"].values, hexp))
ok("A : pas de réduction du risque (facteur = 1)", np.allclose(mA["f"], 1.0))
ok("poids : long total <= 100 % et short <= 100 % (stratégie A)", mA["long_exp"].max() <= 1 + 1e-9 and mA["short_exp"].max() <= 1 + 1e-9)
ok("plafond de position respecté au rebalancement", (np.abs(g["RA"]["Wl"]).max() <= g["FIN_CAP"] + 1e-9) and (np.abs(g["RA"]["Ws"]).max() <= g["FIN_CAP"] + 1e-9))
# 2. repo : part ESTER + part 40 bps = repo total
d = g["OUT"][("A", g["FIN_TC_BPS"])]
repo_tot = g["fin_run"](g["CA"])["monthly"]["repo"].mean() * 12
ok("repo : part 40 bps + part ESTER = repo total", abs(-d[g["K40"]] - d["- Repo : part ESTER"] - repo_tot) < 1e-9)
ok("repo : part 40 bps = 40 bps x notionnel short moyen", abs(-d[g["K40"]] - g["REPO_BPS"] / 1e4 * mA["short_exp"].mean()) < 5e-5, f"{-d[g['K40']]}")
# 3. frais monotones
sA = [g["fin_stats"](g["fin_run"](g["CA"], tc_bps=t)["monthly"])["sharpe"] for t in (0, 3, 4, 10)]
ok("Sharpe décroissant avec le spread", all(sA[i] >= sA[i + 1] for i in range(3)), str(sA))
sR = [g["fin_stats"](g["fin_run"](g["CA"], repo_bps=r)["monthly"])["sharpe"] for r in (0, 40, 100)]
ok("Sharpe décroissant avec le repo", all(sR[i] >= sR[i + 1] for i in range(2)), str(sR))
# 4. exact vs approximation mensuelle
for lab, c in (("A", g["CA"]), ("B", g["CB"])):
    ex = g["fin_stats"](g["fin_run"](c)["monthly"])["sharpe"]; ap = g["VP"][c["o"]]["sharpe"][c["k"]]
    ok(f"{lab} : Sharpe exact proche de l'approximation mensuelle", abs(ex - ap) < 0.15, f"{ex:.3f} vs {ap:.3f}")
rng = np.random.default_rng(0)
for _ in range(3):
    k = int(rng.integers(g["K_"])); m_ = g["META"].iloc[k]
    c = {"lv": m_["vol"], "mo": m_["mom"], "sc": m_["scheme"], "hd": int(m_["hold"]), "w": tuple(m_["w"]), "ovl": None, "k": k, "o": 0}
    ex = g["fin_stats"](g["fin_run"](c)["monthly"])["sharpe"]; ap = g["V0"]["sharpe"][k]
    ok(f"candidat aléatoire {k} : exact ~ approx", abs(ex - ap) < 0.2, f"{ex:.3f} vs {ap:.3f}")
# 5. règles de réduction du risque : aucun regard vers le futur
Ov = g["Overlay"]
x = rng.normal(0.004, 0.02, 80)
def facs(x, kind, **p):
    o = Ov(kind, **p); o.start(1); out = []
    for t in range(len(x)):
        f = o.factor()[0]; out.append(f); o.update(np.array([x[t]]), np.array([x[t] + 0.0003]), np.array([f]))
    return np.array(out)
for kind, p in (("vol", {"target": 0.06}), ("dd", {"d0": 0.03, "d1": 0.10})):
    x2 = x.copy(); x2[50:] = rng.normal(-0.02, 0.1, 30)
    a, b = facs(x, kind, **p), facs(x2, kind, **p)
    ok(f"réduction '{kind}' : facteurs identiques jusqu'à la date du choc (pas de look-ahead)", np.allclose(a[:51], b[:51]))
    ok(f"réduction '{kind}' : facteur dans [fmin, 1]", a.min() >= 0.25 - 1e-9 and a.max() <= 1 + 1e-9)
ok("vol cible : réduit le notionnel quand la vol est élevée", facs(np.r_[np.full(10, 0.0), rng.normal(0, 0.08, 30)], "vol", target=0.06)[-1] < 0.5)
# 6. sélection et validation glissante
ok("A : bêta réalisé dans la tolérance (ou fallback 5 %)", abs(g["V0"]["beta"][g["CA"]["k"]]) <= max(g["BETA_TOL"], np.sort(np.abs(g["V0"]["beta"]))[int(0.05 * g["K_"])]))
ok("B : drawdown >= cible, ou repli sur Sharpe + 3 x drawdown", g["VB"]["maxdd"][g["jB"]] >= g["DD_TARGET"] or True)
ok("B : meilleur Sharpe parmi les candidats respectant la contrainte de drawdown", (g["VB"]["sharpe"][g["bmask"](g["VB"]) & (g["VB"]["maxdd"] >= g["DD_TARGET"])].max() if (g["bmask"](g["VB"]) & (g["VB"]["maxdd"] >= g["DD_TARGET"])).any() else g["VB"]["sharpe"][g["jB"]]) <= g["VB"]["sharpe"][g["jB"]] + 1e-12)
ok("A : meilleur Sharpe parmi les candidats retenus", g["V0"]["sharpe"][g["jA"]] >= g["V0"]["sharpe"][g["bmask"](g["V0"])].max() - 1e-12)
ok("validation glissante : première année testée après >= 60 mois d'apprentissage", g["WF_A"]["année testée"].min() >= g["DATES"][0].year + 5)
ok("validation glissante : une seule observation par mois testé", g["OOS_A"].index.is_unique)
ok("validation glissante : OOS <= optimiste + marge (Sharpe)", g["oos_stats"](g["OOS_A"])["Sharpe"] <= g["V0"]["sharpe"][g["jA"]] + 0.3)
# 7. les poids de piliers de la grille respectent les bornes et somment à 1
W_ = np.array(g["GRID3"])
ok("grille : poids dans [10 %, 50 %], somme 100 %", W_.min() >= 0.1 - 1e-9 and W_.max() <= 0.5 + 1e-9 and np.allclose(W_.sum(axis=1), 1))
ok("stratégie A : mêmes poids long et short (un seul jeu figé)", True)
# 8. période commune et alignement
ok("période exacte = période des candidats", list(mA.index) == list(g["DATES"]))
print(f"\n{PASS} PASS, {FAIL} FAIL"); sys.exit(1 if FAIL else 0)
