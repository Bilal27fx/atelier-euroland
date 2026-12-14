import os, shutil, sys
import numpy as np, pandas as pd
from harness import run_nb_code

NB = "long_short_engine.ipynb"; D = os.path.abspath("testdata")
res = []
def check(name, ok, info=""):
    res.append(ok); print(("PASS" if ok else "FAIL"), name, info)

base = run_nb_code(NB, D, "REPO_BPS = 0.0")
RES, W, SCORE, PZ, FEAT, HOLD = base["RES"], base["W"], base["SCORE"], base["PILLAR_Z"], base["FEATURES"], base["HOLD"]
m = RES["monthly"]

# ------------------------------------------------------------------ 1. recalcul indépendant des scores (numpy pur)
px = pd.read_csv(f"{D}/prices_close.csv", index_col=0, parse_dates=True).drop(columns=["STOXX600", "RF_INDEX"])
wd = px[px.index.dayofweek < 5]; V = wd.values
metrics = pd.read_csv(f"{D}/metrics_quarterly.csv", parse_dates=["date"])
dyq = metrics[metrics.metric == "div_yield"].set_index("date").drop(columns="metric")
rfidx = pd.read_csv(f"{D}/risk_free.csv", index_col=0, parse_dates=True)["rf_index"]

def indep_scores(d):
    i = wd.index.searchsorted(d, side="right") - 1
    n = V.shape[1]
    vol = lambda w: np.array([np.nan if (np.isnan(V[i - w:i + 1, j]).sum() > 1 or np.sum(~np.isnan(np.diff(np.log(V[i - w:i + 1, j])))) < int(np.ceil(.8 * w)))
                              else np.nanstd(np.diff(np.log(V[i - w:i + 1, j])), ddof=1) * np.sqrt(252) for j in range(n)])
    # fenêtre de w rendements = w+1 cours ; on tolère NaN via min_periods : recalcul explicite
    def vol2(w):
        out = np.full(n, np.nan)
        for j in range(n):
            lp = np.log(V[i - w:i + 1, j]); r = np.diff(lp); ok = ~np.isnan(r)
            if ok.sum() >= int(np.ceil(.8 * w)) and not np.isnan(V[i, j]):
                out[j] = r[ok].std(ddof=1) * np.sqrt(252)
        return out
    v30, v1y = vol2(30), vol2(252)
    m15 = V[i] / V[i - 15] - 1; m3 = V[i] / V[i - 63] - 1
    q = dyq.index[dyq.index.searchsorted(d, side="right") - 1]
    y = dyq.loc[q].reindex(px.columns).values * px.loc[q].values / px.loc[:d].iloc[-1].values
    y = np.where(np.isnan(V[i]), np.nan, np.clip(y, 0, None))
    def z(x):
        lo, hi = np.nanquantile(x, [.01, .99]); x = np.clip(x, lo, hi)
        return (x - np.nanmean(x)) / np.nanstd(x)
    def zz(x):
        return (x - np.nanmean(x)) / np.nanstd(x)
    lv = zz(-(0.5 * z(v30) + 0.5 * z(v1y))); dv = zz(z(y)); mo = zz(0.5 * z(m15) + 0.5 * z(m3))
    return pd.Series((lv + dv + mo) / 3, index=px.columns), (v30, v1y, m15, m3, y)

for d in ["2013-03-31", "2018-07-31", "2024-11-30"]:
    d = pd.Timestamp(d)
    s, _ = indep_scores(d)
    s_nb = SCORE.loc[d]
    both = s.notna() & s_nb.notna()
    check(f"score indépendant == notebook {d.date()}", np.allclose(s[both], s_nb[both], atol=1e-9) and (s.notna() == s_nb.notna()).all(),
          f"(maxdiff {np.abs(s[both]-s_nb[both]).max():.2e}, n={both.sum()})")
    top = set(s.dropna().nlargest(20).index); bot = set(s.dropna().nsmallest(20).index)
    w = W.loc[d]
    check(f"top20/bottom20 identiques {d.date()}", top == set(w[w > 0].index) and bot == set(w[w < 0].index))

# ------------------------------------------------------------------ 2. P&L du mois recalculé à la main
d = pd.Timestamp("2018-07-31"); d2 = pd.Timestamp("2018-08-31")
_, (v30, v1y, m15, m3, y) = indep_scores(d)
yy = pd.Series(y, index=px.columns).fillna(0)
pr = px.loc[d2] / px.loc[d] - 1
tr = pr + yy / 12
w = W.loc[d]
long_man = (tr[w > 0] * 1 / 20).sum(); short_man = -(tr[w < 0] * 1 / 20).sum()
rf_man = rfidx.asof(d2) / rfidx.asof(d) - 1
row = m[m.rebal_date == d].iloc[0]
check("long_pnl mensuel == calcul manuel", abs(row.long_pnl - long_man) < 1e-12, f"{row.long_pnl:.6f} vs {long_man:.6f}")
check("short_pnl mensuel == calcul manuel", abs(row.short_pnl - short_man) < 1e-12)
check("rf mensuel == calcul manuel", abs(row.rf - rf_man) < 1e-12)
check("ret_total = long+short+rf (coûts nuls)", abs(row.ret_total - (long_man + short_man + rf_man)) < 1e-12)
check("1er rebalancement: expo brute 2.0, 20/20 titres", abs(W.abs().sum(axis=1).max() - 2.0) < 1e-12 and (m.n_long == 20).all() and (m.n_short == 20).all())
check("premier mois investi", m.rebal_date.iloc[0] == pd.Timestamp("2010-12-31"), str(m.rebal_date.iloc[0].date()))

# ------------------------------------------------------------------ 3. pas de look-ahead : on massacre le futur après T, les poids <= T ne bougent pas
T = pd.Timestamp("2020-06-30")
Dt = os.path.abspath("testdata_tamper"); shutil.rmtree(Dt, ignore_errors=True); shutil.copytree(D, Dt)
p2 = pd.read_csv(f"{Dt}/prices_close.csv", index_col=0, parse_dates=True)
rng = np.random.default_rng(0)
fut = p2.index > T
p2.loc[fut] = p2.loc[fut] * rng.uniform(0.3, 3, size=(fut.sum(), p2.shape[1]))
p2.to_csv(f"{Dt}/prices_close.csv")
mm2 = pd.read_csv(f"{Dt}/metrics_quarterly.csv", parse_dates=["date"])
f2 = mm2.date > T; num = [c for c in mm2.columns if c not in ("date", "metric")]
mm2.loc[f2, num] = mm2.loc[f2, num] * rng.uniform(0.2, 5, size=(f2.sum(), len(num)))
mm2.to_csv(f"{Dt}/metrics_quarterly.csv", index=False)
t = run_nb_code(NB, Dt, "REPO_BPS = 0.0")
sel = W.index <= T
check("pas de look-ahead : poids identiques jusqu'à T", np.allclose(W[sel].values, t["W"][sel].values))
check("pas de look-ahead : z-scores identiques jusqu'à T", all(np.allclose(PZ[k][sel].fillna(-99).values, t["PILLAR_Z"][k][sel].fillna(-99).values) for k in PZ))
last_ok = m[m.rebal_date < T].index[-1]
check("rendements identiques jusqu'à la fin du mois T", np.allclose(m.loc[:T, "ret_total"].values, t["RES"]["monthly"].loc[:T, "ret_total"].values))
shutil.rmtree(Dt)

# ------------------------------------------------------------------ 4. coûts
c = run_nb_code(NB, D, "REPO_BPS = 120.0\nTC_BPS = 15.0")["RES"]["monthly"]
diff = m.ret_total - c.ret_total
exp = 1.0 * 0.012 / 12 + m.traded * 15e-4
check("coûts repo + transaction = écart de perf attendu", np.allclose(diff, exp, atol=1e-12), f"max {np.abs(diff-exp).max():.2e}")
check("turnover 1er mois = 2.0 (construction du book)", abs(m.traded.iloc[0] - 2.0) < 1e-12)
dflt = run_nb_code(NB, D)
check("défaut : REPO_BPS = 30", dflt["REPO_BPS"] == 30.0 and dflt["REPO_ADD_RF"] is False)
r30 = dflt["RES"]["monthly"]
check("repo 30 bps global : coût = 0,30 %/12 x notionnel short chaque mois", np.allclose((m.ret_total - r30.ret_total).values, 0.003 / 12 * m.short_exp.values, atol=1e-13))
check("repo 30 bps : colonne 'repo' du résultat", np.allclose(r30["repo"].values, 0.003 / 12 * r30.short_exp.values, atol=1e-13))
rr = run_nb_code(NB, D, "REPO_ADD_RF = True")["RES"]["monthly"]
check("REPO_ADD_RF : coût = (RF + 30 bps) sur le notionnel short", np.allclose((m.ret_total - rr.ret_total).values, (0.003 / 12 + m.rf.values) * m.short_exp.values, atol=1e-13))
rx = run_nb_code(NB, D, "SHORT_EXPOSURE = 0.5")["RES"]["monthly"]
check("repo proportionnel à l'exposition short (50 %)", np.allclose(rx["repo"].values, 0.003 / 12 * 0.5, atol=1e-13))

# ------------------------------------------------------------------ 5. conversion EUR
e = run_nb_code(NB, D, "CONVERT_TO_EUR = True")
bm = pd.read_csv(f"{D}/benchmark_monthly.csv", parse_dates=["date"]).set_index("date")
uni = pd.read_csv(f"{D}/universe.csv").set_index("ticker")
fxmap = {"GBp": "EURGBP", "CHF": "EURCHF", "SEK": "EURSEK", "NOK": "EURNOK", "DKK": "EURDKK", "PLN": "EURPLN", "USD": "EURUSD", "EUR": None}
fac = pd.Series({t: 1.0 if fxmap[uni.at[t, "currency"]] is None else bm.at[d, fxmap[uni.at[t, "currency"]]] / bm.at[d2, fxmap[uni.at[t, "currency"]]] for t in px.columns})
tr_eur = (1 + tr) * fac - 1
long_eur = (tr_eur[w > 0] / 20).sum(); short_eur = -(tr_eur[w < 0] / 20).sum()
r_e = e["RES"]["monthly"]; r_e = r_e[r_e.rebal_date == d].iloc[0]
check("conversion EUR == calcul manuel (long)", abs(r_e.long_pnl - long_eur) < 1e-12, f"{r_e.long_pnl:.6f} vs {long_eur:.6f}")
check("conversion EUR == calcul manuel (short)", abs(r_e.short_pnl - short_eur) < 1e-12)
check("poids inchangés par la conversion EUR", np.allclose(e["W"].values, W.values))

# ------------------------------------------------------------------ 6. exécution décalée d'un jour
l = run_nb_code(NB, D, "EXEC_LAG_BD = 1")
wi = wd.index.searchsorted(d, side="right") - 1; wi2 = wd.index.searchsorted(d2, side="right") - 1
pr_l = wd.iloc[wi2 + 1] / wd.iloc[wi + 1] - 1
tr_l = pr_l + yy / 12
long_l = (tr_l[w > 0] / 20).sum()
r_l = l["RES"]["monthly"]; r_l = r_l[r_l.rebal_date == d].iloc[0]
check("EXEC_LAG_BD=1 == calcul manuel", abs(r_l.long_pnl - long_l) < 1e-12)
check("EXEC_LAG_BD ne change pas les poids", np.allclose(l["W"].values, W.values))

# ------------------------------------------------------------------ 7. piliers seuls : signe attendu (effets plantés) et inversion de signe
def sharpe(pw, ns=base):
    Wk, _ = ns["build_weights"](ns["PILLAR_Z"], pw)
    return ns["perf_stats"](ns["run_backtest"](Wk))["Ratio de Sharpe (excès / vol)"]
sh = {k: sharpe({k: 1}) for k in ("low_vol", "div_yield", "momentum")}
check("chaque pilier seul a un Sharpe > 0 (effets plantés)", all(v > 0.3 for v in sh.values()), str({k: round(v, 2) for k, v in sh.items()}))
inv = run_nb_code(NB, D, 'PILLARS["low_vol"]["sign"] = +1\nPILLAR_WEIGHTS = {"low_vol": 1}')
check("signe inversé du low vol => Sharpe < 0", inv["perf_stats"](inv["RES"])["Ratio de Sharpe (excès / vol)"] < 0)
w0 = run_nb_code(NB, D, 'PILLAR_WEIGHTS = {"low_vol": 0.5, "div_yield": 0.5, "momentum": 0}')
check("poids nul = pilier ignoré (== run avec 2 piliers)", np.allclose(w0["W"].values, base["build_weights"](PZ, {"low_vol": 1, "div_yield": 1})[0].values))

# ------------------------------------------------------------------ 8. variantes de paramètres sans erreur
for name, ov in [("START_DATE 2015", 'START_DATE = "2015-01-01"'), ("DIV_YIELD_REPRICE False", "DIV_YIELD_REPRICE = False"),
                 ("DIVIDEND_MODE none", 'DIVIDEND_MODE = "none"'), ("clip rendements", "MAX_ABS_STOCK_RET = 0.5"),
                 ("N=10/30", "N_LONG, N_SHORT = 10, 30"), ("WINSOR 5/95", "WINSOR_Q = (0.05, 0.95)"), ("skip 5j", "MOM_SKIP_DAYS = 5"),
                 ("sans restandardisation", "RESTANDARDIZE_PILLARS = False")]:
    try:
        r = run_nb_code(NB, D, ov); ok = True; info = f"1er mois {r['RES']['monthly'].rebal_date.iloc[0].date()}, Sharpe {r['perf_stats'](r['RES'])['Ratio de Sharpe (excès / vol)']:.2f}"
    except Exception as ex:
        ok, info = False, repr(ex)[:200]
    check("variante : " + name, ok, info)
r = run_nb_code(NB, D, "N_LONG, N_SHORT = 10, 30")
check("N=10/30 : 10 longs / 30 shorts, expo 1.0/1.0", (r["RES"]["monthly"].n_long == 10).all() and (r["RES"]["monthly"].n_short == 30).all()
      and np.isclose(r["RES"]["monthly"].long_exp.max(), 1.0) and np.isclose(r["RES"]["monthly"].short_exp.max(), 1.0))

# ------------------------------------------------------------------ 9. données s'arrêtant un 31 décembre (pas de date live)
Dm = os.path.abspath("testdata_me"); shutil.rmtree(Dm, ignore_errors=True); shutil.copytree(D, Dm)
for fn in ("prices_close.csv", "risk_free.csv"):
    x = pd.read_csv(f"{Dm}/{fn}", index_col=0, parse_dates=True); x.loc[:"2025-12-31"].to_csv(f"{Dm}/{fn}")
z = run_nb_code(NB, Dm)
check("sans date live : SIGNAL_DATES finit au 31/12", z["LIVE_DATE"] is None and z["SIGNAL_DATES"][-1] == pd.Timestamp("2025-12-31"))
check("sans date live : dernière perf = rebal 30/11/2025", z["RES"]["monthly"].rebal_date.iloc[-1] == pd.Timestamp("2025-11-30"))
shutil.rmtree(Dm)

# ------------------------------------------------------------------ 10. turnover : entrées / sorties recomptées à la main
import itertools
ns = dflt
TT = ns["TURN"]; Wd = ns["RES"]["W"]; reb = list(ns["RES"]["monthly"]["rebal_date"])
ok = True
for k, (a, b) in enumerate(zip(reb[:-1], reb[1:])):
    la, lb = set(Wd.columns[Wd.loc[a] > 0]), set(Wd.columns[Wd.loc[b] > 0])
    sa, sb = set(Wd.columns[Wd.loc[a] < 0]), set(Wd.columns[Wd.loc[b] < 0])
    row = TT.loc[b]
    ok &= (row.long_in == len(lb - la)) and (row.long_out == len(la - lb)) and (row.short_in == len(sb - sa)) and (row.short_out == len(sa - sb))
    ok &= abs(row.traded - (len(lb - la) + len(la - lb) + len(sb - sa) + len(sa - sb)) / 20) < 1e-12      # notionnel = (entrées+sorties)/N par jambe
check("turnover : entrées/sorties/notionnel == comptage manuel (190 mois)", bool(ok) and len(TT) == len(reb) - 1)
check("turnover : entrées = sorties par jambe (N fixe)", (TT.long_in == TT.long_out).all() and (TT.short_in == TT.short_out).all())

# ------------------------------------------------------------------ 11. grille de poids et optimisation
G_ = ns["GRID"]
ref = [c for c in itertools.product(range(4, 21), repeat=3) if sum(c) == 40]          # pas 2,5 % : unités de 1/40, bornes 10 % = 4, 50 % = 20
check("grille : nb de combinaisons == énumération indépendante", len(G_) == len(ref), f"{len(G_)}")
check("grille : somme = 100 %, bornes 10 % - 50 % respectées", all(abs(sum(g.values()) - 1) < 1e-9 and min(g.values()) >= 0.1 - 1e-9 and max(g.values()) <= 0.5 + 1e-9 for g in G_))
check("grille : combinaisons toutes distinctes", len({tuple(g.values()) for g in G_}) == len(G_))
g5 = ns["weight_grid"](list("abcde"), 0.05, 0.10, 0.50)
check("grille 5 piliers : contraintes OK", len(g5) > 100 and all(abs(sum(g.values()) - 1) < 1e-9 and 0.1 - 1e-9 <= min(g.values()) and max(g.values()) <= 0.5 + 1e-9 for g in g5), str(len(g5)))
GM = ns["GM"]
okm = True
for i in (0, len(G_) // 3, len(G_) - 1, int(GM["sharpe"].idxmax())):
    r = ns["run_backtest"](ns["build_weights"](ns["PILLAR_Z"], G_[i])[0])
    s = ns["perf_stats"](r)
    okm &= abs(GM.at[i, "return"] - s["Rendement annualisé (total return)"]) < 1e-12 and abs(GM.at[i, "sharpe"] - s["Ratio de Sharpe (excès / vol)"]) < 1e-9 \
           and abs(GM.at[i, "maxdd"] - s["Perte maximale (max drawdown)"]) < 1e-12 and abs(GM.at[i, "vol"] - s["Volatilité annualisée"]) < 1e-12 \
           and abs(GM.at[i, "calmar"] - s["Calmar (rdt annualisé / |max DD|)"]) < 1e-9
check("optimisation : métriques vectorisées == run_backtest + perf_stats", bool(okm))
brute = max(range(len(G_)), key=lambda i: ns["perf_stats"](ns["run_backtest"](ns["build_weights"](ns["PILLAR_Z"], G_[i])[0]))["Ratio de Sharpe (excès / vol)"])
check("optimisation : optimum == meilleur Sharpe en force brute", G_[brute] == ns["OPT_WEIGHTS"], str(ns["OPT_WEIGHTS"]))
check("optimisation : poids optimaux dans [10 %, 50 %] et somme 100 %", abs(sum(ns["OPT_WEIGHTS"].values()) - 1) < 1e-9 and 0.1 <= min(ns["OPT_WEIGHTS"].values()) and max(ns["OPT_WEIGHTS"].values()) <= 0.5)
check("optimisation : Sharpe optimal >= équipondéré (grille contient un voisin proche)", GM["sharpe"].max() >= ns["perf_stats"](ns["RES_EQ"])["Ratio de Sharpe (excès / vol)"] - 1e-9)
rc = run_nb_code(NB, D, 'OPT_OBJECTIVE = "calmar"')
check("critère calmar : optimum == argmax calmar", rc["OPT_WEIGHTS"] == rc["GRID"][int(rc["GM"]["calmar"].idxmax())])
rs = run_nb_code(NB, D, "OPT_MIN_W, OPT_MAX_W, OPT_STEP = 0.2, 0.4, 0.05")
check("bornes 20-40 % : poids optimaux dans les bornes", 0.2 - 1e-9 <= min(rs["OPT_WEIGHTS"].values()) and max(rs["OPT_WEIGHTS"].values()) <= 0.4 + 1e-9)
# l'équipondéré est bien un pilier à 1/3 et ne dépend pas de la grille
check("RES_EQ == run avec poids 1/3", np.allclose(ns["RES_EQ"]["W"].values, ns["build_weights"](ns["PILLAR_Z"], {k: 1 for k in ns["PILLARS"]})[0].values))

print(f"\n{sum(res)}/{len(res)} tests OK")
sys.exit(0 if all(res) else 1)
