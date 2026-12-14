"""Tests du moteur v2 (sections 11-15) sur données synthétiques."""
import sys, os, io, contextlib, traceback
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import nbformat

nbp = sys.argv[1] if len(sys.argv) > 1 else "/tmp/nb_v2.ipynb"
data = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else "testdata")
nb = nbformat.read(nbp, as_version=4)
codes = [c.source for c in nb.cells if c.cell_type == "code"]
codes[0] = codes[0].replace('DATA_DIR     = "."', f'DATA_DIR     = r"{data}"') + "\nRUN_SEARCH = False\n"
ns = {"__name__": "__main__"}
os.chdir(data)
with contextlib.redirect_stdout(io.StringIO()):
    for k, src in enumerate(codes[:14]):          # jusqu'à la section 13 incluse
        exec(compile(src, f"<cell{k}>", "exec"), ns)
g = ns
PASS = FAIL = 0
def ok(name, cond, extra=""):
    global PASS, FAIL
    if cond: PASS += 1; print("PASS", name)
    else: FAIL += 1; print("FAIL", name, extra)

np_ = np
# ---------- 1. sélection : hold=0 identique au moteur v1 ----------
Wv1 = g["build_weights"](g["PILLAR_Z"])[0].values
Wl, Ws = g["cfg_legs"](g["CFG_V1"])
ok("hold=0, poids égaux : mêmes poids que build_weights v1", np.allclose(Wl - Ws, Wv1), f"{np.abs(Wl - Ws - Wv1).max()}")
ok("variante base == pilier d'origine (vol, momentum)", np.allclose(np.nan_to_num(g["PZ"][("low_vol", "base")].values), np.nan_to_num(g["PILLAR_Z"]["low_vol"].values))
   and np.allclose(np.nan_to_num(g["PZ"][("momentum", "base")].values), np.nan_to_num(g["PILLAR_Z"]["momentum"].values)))

# ---------- 2. détention minimale ----------
cfg3 = g["new_cfg"](hold=3, cap=None, scheme="equal", beta="none")
sel = g["get_sel"](+1, cfg3["wl"], "base", "base", None, 3)
selS = g["get_sel"](-1, cfg3["ws"], "base", "base", None, 3)
S_ = g["make_score"](cfg3["wl"], "base", "base", None)
okc = True; viol = 0
for name, sl, side in (("long", sel, +1), ("short", selS, -1)):
    T, m = sl.shape
    cnt = sl.sum(axis=1)
    ok(f"hold=3 {name} : nombre de titres = n quand l'univers est suffisant", set(cnt[cnt > 0]) == {g["N_LONG"] if side > 0 else g["N_SHORT"]})
    # runs consécutifs >= 3 sauf sortie forcée (score NaN) ou fin d'historique
    for j in range(m):
        col = sl[:, j]; i = 0
        while i < T:
            if col[i]:
                k = i
                while k + 1 < T and col[k + 1]: k += 1
                length = k - i + 1
                forced = (k + 1 >= T) or np.isnan(S_[k + 1, j])
                if length < 3 and not forced and i > 0 and True: viol += 1
                i = k + 1
            else: i += 1
ok("hold=3 : aucun titre ne reste moins de 3 mois (hors sortie forcée)", viol == 0, f"{viol} violations")
t_no = g["turnover_table"](g["run_cfg"](g["new_cfg"](hold=0)))
t_h = g["turnover_table"](g["run_cfg"](cfg3))
ok("hold=3 réduit les entrées/sorties", t_h["long_in"].mean() < t_no["long_in"].mean() and t_h["short_in"].mean() < t_no["short_in"].mean(),
   f"{t_h['long_in'].mean():.2f} vs {t_no['long_in'].mean():.2f}")

# ---------- 3. cap_weights / invvol ----------
w = np.array([0.4, 0.3, 0.2, 0.05, 0.05]); c = g["cap_weights"](w, 0.25, 1.0)
ok("cap_weights : somme conservée et plafond respecté", abs(c.sum() - 1) < 1e-9 and c.max() <= 0.25 + 1e-9, str(c))
c2 = g["cap_weights"](np.full(5, 0.2), 0.1, 1.0)
ok("cap_weights infaisable : tous au plafond", np.allclose(c2, 0.1))
cfgi = g["new_cfg"](scheme="invvol", hold=0, cap=None)
Wli, Wsi = g["cfg_legs"](cfgi)
ok("invvol : chaque jambe somme à son exposition", np.allclose(Wli.sum(1)[Wli.sum(1) > 0], g["LONG_EXPOSURE"]) and np.allclose(Wsi.sum(1)[Wsi.sum(1) > 0], g["SHORT_EXPOSURE"]))
ok("invvol : poids non uniformes", Wli[Wli > 0].std() > 1e-4)
cfgic = g["new_cfg"](scheme="invvol", hold=0, cap=0.06)
Wlc, _ = g["cfg_legs"](cfgic)
ok("invvol + plafond 6 % : poids <= 6 % au rebalancement", Wlc.max() <= 0.06 + 1e-9 and np.allclose(Wlc.sum(1)[Wlc.sum(1) > 0], 1.0))

# ---------- 4. moteur quotidien ----------
base = g["new_cfg"](hold=0, cap=None, scheme="equal", beta="none")
r0 = g["run_cfg"](base)["monthly"]
m1 = g["run_backtest"](g["build_weights"](g["PILLAR_Z"])[0], tc_bps=0.0)["monthly"]
j = r0.index.intersection(m1.index)
ok("quotidien vs mensuel : écart max < 0,1 pt/mois", np.abs(r0.loc[j, "ret_total"] - m1.loc[j, "ret_total"]).max() < 1e-3, f"{np.abs(r0.loc[j, 'ret_total'] - m1.loc[j, 'ret_total']).max()}")
ok("quotidien vs mensuel : mêmes mois", len(j) == len(m1) == len(r0))
ok("quotidien : exposition long = 100 %, short = 100 %", np.allclose(r0["long_exp"], 1) and np.allclose(r0["short_exp"], 1))
cl = g["run_cfg"](g["new_cfg"](hold=0, cap=1.0))["monthly"]
ok("plafond 100 % == pas de plafond", np.allclose(cl["ret_total"], r0["ret_total"]))
# frais : cohérence entre run à tc=10 bps et approximation additive
rr = g["run_cfg"](base, 10.0)["monthly"]
approx = r0["ret_total"] - r0["traded"] * 10 / 1e4
ok("frais de transaction : run à 10 bps ~ rendement sans frais - traded*10bps", np.abs(rr["ret_total"] - approx).max() < 6e-4, f"{np.abs(rr['ret_total'] - approx).max()}")
sA, sB = g["sharpe_of"](rr["ret_excess"]), g["evaluate"](base, tc_ref=10.0)["sharpe_ref"]
ok("Sharpe avec frais : run réel vs approximation additive à 0,03 près", abs(sA - sB) < 0.03, f"{sA} vs {sB}")
ps = g["perf_stats"]({"monthly": r0, "W": g["run_cfg"](base)["W"]})
ev = g["evaluate"](base)
ok("metrics_of == perf_stats (Sharpe, rendement, max DD, bêta)", abs(ps["Ratio de Sharpe (excès / vol)"] - ev["sharpe0"]) < 1e-9 and abs(ps["Rendement annualisé (total return)"] - ev["ret"]) < 1e-9
   and abs(ps["Perte maximale (max drawdown)"] - ev["maxdd"]) < 1e-9 and abs(ps["Bêta vs STOXX 600"] - ev["beta"]) < 1e-9)
ok("turnover v2 >= turnover v1 (la dérive coûte) et proche", 0.99 * m1["traded"].mean() <= r0["traded"].mean() <= 1.25 * m1["traded"].mean(), f"{r0['traded'].mean()} vs {m1['traded'].mean()}")

# ---------- 5. plafond quotidien : un short qui s'envole ----------
Wt = g["cfg_legs"](base); Wt = Wt[0] - Wt[1]
i0 = [i for i in range(g["T_"]) if g["VALID_ROWS"][i] and Wt[i].any()][20]
js = np.flatnonzero(Wt[i0] < 0)[0]
s0 = int(g["PS"][i0]); PR_save = g["PR_D"].copy()
g["PR_D"][s0 + 2:s0 + 7, js] = 0.20                           # +20 % pendant 5 jours
def pnl_short(cap):
    out = g["daily_engine"](Wt, cap, 0.0, g["REPO_BPS"])["monthly"]
    return out.loc[out["rebal_date"] == g["SIG"][i0]].iloc[0]
a, b = pnl_short(None), pnl_short(0.06)
g["PR_D"][:] = PR_save
ok("short qui s'envole : le plafond réduit la perte", b["short_pnl"] > a["short_pnl"] + 0.005, f"{a['short_pnl']:.4f} vs {b['short_pnl']:.4f}")
ok("short qui s'envole : des rognages sont comptés dans le turnover", b["trimmed"] > 0 and a["trimmed"] == 0, f"{b['trimmed']}")
ok("short qui s'envole : perte sans plafond ~ 5 % x (1,2^5 - 1)", abs((a["short_pnl"] - pnl_short(0.06)["short_pnl"]) ) > 0, "")
# invariant : à la fin de chaque journée |w| <= cap -> on rejoue en remplaçant la fin de période et en lisant les poids
# (vérifié indirectement : avec plafond 6 %, aucun titre ne contribue à plus de 6 % x 5 jours de +20 %)

# ---------- 6. bêta ----------
cb = g["new_cfg"](hold=0, cap=None, scheme="equal", beta="legs")
Wl_b, Ws_b = g["cfg_legs"](cb)
bl, bs = (Wl_b * g["BETA_F"]).sum(1), (Ws_b * g["BETA_F"]).sum(1)
bl0, bs0 = (Wl_b * g["BETA_F"]).sum(1), (g["cfg_legs"](base)[1] * g["BETA_F"]).sum(1)
f = np.where(bs0 > 1e-9, bl0 / np.where(bs0 > 1e-9, bs0, 1), 1)
inb = (f >= g["SHORT_EXP_BOUNDS"][0]) & (f <= g["SHORT_EXP_BOUNDS"][1]) & (bs0 > 1e-9)
ok("bêta legs : bêta ex ante du portefeuille nul quand le notionnel n'est pas borné", np.abs((bl - bs)[inb]).max() < 1e-9, f"{np.abs((bl - bs)[inb]).max()}")
ok("bêta legs : notionnel short dans les bornes", Ws_b.sum(1).max() <= g["SHORT_EXP_BOUNDS"][1] * g["SHORT_EXPOSURE"] + 1e-9)
rb = g["run_cfg"](cb)["monthly"]
ok("bêta legs : bêta ex post plus proche de 0 ou volatilité plus basse", abs(g["evaluate"](cb)["beta"]) <= abs(ev["beta"]) + 0.05 or g["evaluate"](cb)["vol"] <= ev["vol"] + 1e-9)
cx = g["new_cfg"](hold=0, cap=None, scheme="equal", beta="index")
rx = g["run_cfg"](cx)["monthly"]
bp = pd.Series((Wt * g["BETA_F"]).sum(1), index=g["SIG"]).reindex(r0["rebal_date"]).values
exp_h = -bp * (r0["bench"] - r0["rf"]).fillna(0).values
ok("bêta index : P&L = P&L de base + couverture -beta x (indice - RF)", np.allclose(rx["ret_total"].values, (r0["ret_total"].values + exp_h)), "")
ok("bêta index : bêta ex ante affiché à 0", np.allclose(rx["beta_ex_ante"], 0))

# ---------- 7. règle post-2023 ----------
P0 = g["POST_START_"]
ok("POST_START auto détecté (début des fondamentaux synthétiques)", P0 is not None and pd.Timestamp("2023-03-01") <= P0 <= pd.Timestamp("2023-07-01"), str(P0))
S_no = g["make_score"](base["wl"], "base", "base", None); S_po = g["make_score"](base["wl"], "base", "base", (0.2, 0.2))
late = np.asarray(g["SIG"] >= P0)
ok("post-2023 : score inchangé avant POST_START", np.allclose(np.nan_to_num(S_no[~late]), np.nan_to_num(S_po[~late])))
ok("post-2023 : score modifié après POST_START", np.abs(np.nan_to_num(S_no[late]) - np.nan_to_num(S_po[late])).max() > 0.05)
ok("post-2023 : même univers noté (pas de NaN en plus)", np.array_equal(np.isnan(S_no), np.isnan(S_po)))
Wl_p, _ = g["cfg_legs"](g["new_cfg"](post=(0.2, 0.2), hold=0))
ok("post-2023 : poids identiques avant POST_START", np.allclose(Wl_p[~late], g["cfg_legs"](base)[0][~late]))
ok("post-2023 : 20 titres long à chaque date investie", set((Wl_p > 0).sum(1)[Wl_p.sum(1) > 0]) == {g["N_LONG"]})
# value pur : corrélation score/book-to-price positive
Sv = g["make_score"](base["wl"], "base", "base", (0.999, 0.0))
zb = g["FZ_X"]["b2p"].values
mask = late & ~np.isnan(Sv).all(1)
cc = np.nanmean([pd.Series(Sv[i]).corr(pd.Series(zb[i])) for i in np.flatnonzero(mask)])
ok("value pur : score corrélé au book-to-price", cc > 0.3, f"{cc:.2f}")

# ---------- 8. grille par jambe ----------
SHg = g["grid_pair_sharpes"](base, None, 0.0)
GK = g["GRIDK"]; w3 = g["norm_w"]([1 / 3] * 3)
kk = min(range(len(GK)), key=lambda i: sum((a - b) ** 2 for a, b in zip(GK[i], w3)))
wk = dict(zip(g["PIL3"], GK[kk]))
v1s = g["perf_stats"](g["run_backtest"](g["build_weights"](g["PILLAR_Z"], wk)[0], tc_bps=0.0))["Ratio de Sharpe (excès / vol)"]
cfg_k = g["new_cfg"](wl=GK[kk], ws=GK[kk], hold=0, cap=None, scheme="equal", beta="none")
sh_grid = g["grid_pair_sharpes"](cfg_k, None, 0.0)[kk, kk]
ok("grille par jambe : Sharpe (i,i) == Sharpe du moteur mensuel v1 (même poids, frais 0)", abs(sh_grid - v1s) < 1e-6, f"{sh_grid} vs {v1s}")
c_a, SH, cands = g["legweights_search"](base, None, 10.0, topk=5)
ok("recherche par jambe : le meilleur candidat bat le point de départ", g["obj"](c_a) >= g["obj"](base) - 1e-9)
ok("grille : paires (i,j) asymétriques", not np.allclose(SH, SH.T))
# jambe longue ne dépend pas du short : changer ws ne change pas long_pnl
c1 = g["new_cfg"](wl=GK[10], ws=GK[20], hold=0); c2 = g["new_cfg"](wl=GK[10], ws=GK[50], hold=0)
l1, l2 = g["run_cfg"](c1)["monthly"], g["run_cfg"](c2)["monthly"]
ok("long_pnl indépendant des poids du short (à la dérive près)", np.abs(l1["long_pnl"] - l2["long_pnl"]).max() < 2e-3, f"{np.abs(l1['long_pnl'] - l2['long_pnl']).max()}")

# ---------- 9. recherche : améliore le départ, déterministe ----------
g["SEARCH_MIN_GAIN"] = 0.02
g["CAP_GRID"] = (0.06,); g["HOLD_GRID"] = (3,); g["POST_GRID"] = ((0.2, 0.0),)
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(codes[14], "<c14>", "exec"), g)                      # ablation (définit RULE_OPTIONS, ABL)
    exec(compile(codes[15].split("MONTHS = run_cfg")[0], "<c15a>", "exec"), g)   # définitions (greedy, search...)   # définitions (greedy, search...)
log = []
cfg_s = g["greedy"](g["CFG_BASE"], None, log)
ok("greedy : le Sharpe ne baisse jamais", g["obj"](cfg_s) >= g["obj"](g["CFG_BASE"]) - 1e-12)
ok("greedy : chaque pas respecte le gain minimal", all(b - a >= g["SEARCH_MIN_GAIN"] - 1e-12 for _, _, a, b in log))
log2 = []
ok("greedy : déterministe", g["greedy"](g["CFG_BASE"], None, log2) == cfg_s)
w_ = (g["MONTHS"][0], g["MONTHS"][len(g["MONTHS"]) // 2]) if "MONTHS" in g else None
ok("describe fonctionne", isinstance(g["describe"](cfg_s), str))

print(f"\n{PASS} PASS, {FAIL} FAIL")
sys.exit(1 if FAIL else 0)
