"""Données synthétiques au même format que les 3 CSV réels (+ universe / benchmark_monthly) avec des effets plantés."""
import sys, json, os
import numpy as np, pandas as pd

out = sys.argv[1] if len(sys.argv) > 1 else "testdata"
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 7
os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(seed)

N = 600
sfx = {"L": "GBp", "PA": "EUR", "DE": "EUR", "SW": "CHF", "ST": "SEK", "MI": "EUR", "MC": "EUR", "AS": "EUR", "OL": "NOK",
       "CO": "DKK", "WA": "PLN", "BR": "EUR", "HE": "EUR"}
keys = list(sfx)
tick = [f"T{i:03d}.{keys[i % len(keys)]}" for i in range(N)]
ccy = [sfx[t.split(".")[1]] for t in tick]

days = pd.bdate_range("2010-01-01", "2026-12-09")
T = len(days)
cal = pd.date_range(days[0], days[-1], freq="D")

# ---- caractéristiques des titres
z_vol = rng.standard_normal(N)
sig = 0.25 * np.exp(0.40 * z_vol)                       # vol annuelle idiosyncratique + totale
dy = np.where(rng.random(N) < 0.15, 0.0, np.clip(rng.gamma(4, 0.009, N), 0, 0.14))   # 15 % de non-payeurs
z_dy = (dy - dy.mean()) / dy.std()
beta = rng.uniform(0.6, 1.4, N)

# ---- espérances de rendement : prime low vol, prime dividende, drift persistant (momentum)
mu_static = 0.04 - 0.05 * (z_vol / 1.0) + 0.035 * z_dy                  # annuel, rendement TOTAL
drift = np.zeros((T, N)); a = np.zeros(N)
rho = 0.5 ** (1 / 126)                                                    # demi-vie ~6 mois
for t in range(T):
    a = rho * a + np.sqrt(1 - rho ** 2) * 0.12 * rng.standard_normal(N)
    drift[t] = a
mkt = rng.standard_normal(T) * 0.15 / np.sqrt(252) + 0.06 / 252
idio = rng.standard_normal((T, N)) * (sig / np.sqrt(252))
# chocs de vol : régimes de turbulence communs
turb = (rng.random(T) < 0.03)
idio *= np.where(turb[:, None], 1.8, 1.0)
ret_tr = beta * mkt[:, None] + (mu_static + drift) / 252 + idio * 0.95

# ---- jours fériés globaux (rendement nul)
hol = rng.choice(T, size=int(T * 0.03), replace=False)
ret_tr[hol] = 0.0

# ---- cours Close (non ajusté du dividende) : détachement trimestriel de dy/4
P = np.empty((T, N)); P[0] = 50 * np.exp(rng.standard_normal(N) * 0.5)
divs = np.zeros((T, N))
exdates = {}
for q in (3, 6, 9, 12):
    for y in range(2010, 2027):
        d = pd.Timestamp(y, q, 1) + pd.offsets.BDay(int(rng.integers(5, 15)))
        if d in days: exdates[days.get_loc(d)] = exdates.get(days.get_loc(d), []) + [q]
for t in range(1, T):
    P[t] = P[t - 1] * (1 + ret_tr[t])
    if t in exdates:                              # détachement : le cours baisse du dividende, qui est versé
        d_ = dy / 4 * P[t - 1]
        P[t] = P[t] - d_
        divs[t] = d_
    P[t] = np.maximum(P[t], 0.5)

px = pd.DataFrame(P, index=days, columns=tick)
dv = pd.DataFrame(divs, index=days, columns=tick)

# ---- accidents de données / cotations incomplètes
late = rng.choice(N, 12, replace=False)
for j in late:                                   # IPO tardives
    px.iloc[: int(rng.integers(300, 3000)), j] = np.nan
dead = rng.choice(np.setdiff1d(np.arange(N), late), 5, replace=False)
for j in dead:                                   # sorties de cote (dernier cours puis NaN)
    px.iloc[int(rng.integers(2000, 4000)):, j] = np.nan
glitch_t, glitch_j = 1500, 33
px.iloc[glitch_t, glitch_j] *= 10                # erreur de donnée +900 % un jour

# ---- 7j/7 avec recopie (limite 10 jours)
px7 = px.reindex(cal).ffill(limit=10)
dv7 = dv.reindex(cal).fillna(0)

# ---- indice STOXX600 (prix) et RF
stoxx = (px7.ffill().div(px7.ffill().bfill().iloc[0]).mean(axis=1) * 100)
rate = pd.Series(np.where(cal < "2019-10-02", 0.4, -0.5) + np.where(cal > "2022-07-21", 3.2, 0), index=cal)
rf_ret = (rate.shift(1) / 100 / 360).fillna(0)
rf_idx = 100 * (1 + rf_ret).cumprod()
rf_out = pd.DataFrame({"rf_rate_pct": rate, "rf_source": np.where(cal < "2019-10-02", "eonia", "estr"),
                       "rf_daily_return": rf_ret, "rf_index": rf_idx})
rf_out.rename_axis("date").to_csv(f"{out}/risk_free.csv", float_format="%.10g")

prices_out = px7.copy(); prices_out["STOXX600"] = stoxx; prices_out["RF_INDEX"] = rf_idx
prices_out.rename_axis("date").to_csv(f"{out}/prices_close.csv", float_format="%.8g")

# ---- div yield trimestriel : dividendes 12 m glissants (fenêtre partielle la 1re année, comme l'extraction) / cours
ttm = dv7.rolling("365D").sum()
qd = pd.date_range("2010-03-31", "2026-09-30", freq="QE")
dy_q = ttm.loc[qd] / px7.loc[qd]
METRICS = ["div_yield", "pe", "earnings_yield", "pb", "book_to_price", "ev_ebitda", "fcf_yield", "revenue_growth",
           "eps_growth", "ebitda_growth", "mcap_eur"]
# fondamentaux (comme les vrais fichiers : seulement à partir de 2023, certains champs vides) avec une petite prime value/growth plantée
FUND_START = pd.Timestamp("2023-03-31")
fz_v = rng.standard_normal(N); fz_g = rng.standard_normal(N)
fund = {"book_to_price": np.exp(0.3 * fz_v - 0.5), "fcf_yield": 0.04 + 0.03 * fz_v, "ev_ebitda": np.exp(2.3 - 0.3 * fz_v),
        "revenue_growth": 0.05 + 0.08 * fz_g, "ebitda_growth": 0.06 + 0.15 * fz_g, "mcap_eur": np.exp(rng.standard_normal(N) + 21)}
blocks = []
for d in qd:
    for mtr in METRICS:
        if mtr == "div_yield":
            row = dy_q.loc[d]
        elif mtr in fund and d >= FUND_START:
            row = pd.Series(fund[mtr] * np.exp(0.05 * rng.standard_normal(N)), index=tick)
            if mtr == "ev_ebitda":
                row[rng.random(N) < 0.15] = -5.0                    # EBITDA négatif : ev/ebitda inexploitable
            if mtr in ("book_to_price", "fcf_yield", "ev_ebitda", "revenue_growth", "ebitda_growth", "mcap_eur"):
                row[rng.random(N) < 0.05] = np.nan
        else:
            row = pd.Series(np.nan, index=tick)
        blocks.append(pd.concat([pd.Series({"date": d, "metric": mtr}), row]))
pd.DataFrame(blocks).to_csv(f"{out}/metrics_quarterly.csv", index=False, float_format="%.6g")

# ---- universe + FX mensuels
uni = pd.DataFrame({"ticker": tick, "name": [f"Société {i}" for i in range(N)], "country": "X", "sector": rng.choice(["Tech", "Banks", "Health", "Energy"], N),
                    "industry": "", "exchange": "", "currency": ccy, "report_currency": ccy, "mcap_eur": 1e9, "trading_eur": 1e7})
uni.to_csv(f"{out}/universe.csv", index=False)
me = pd.date_range("2010-01-31", "2026-11-30", freq="ME")
fx = pd.DataFrame(index=me)
for c, base, vol in [("EURGBP", 0.87, .03), ("EURCHF", 1.45, .03), ("EURSEK", 10, .03), ("EURNOK", 8, .03), ("EURDKK", 7.44, 0.001),
                     ("EURPLN", 4.0, .03), ("EURUSD", 1.3, .035)]:
    fx[c] = base * np.exp(np.cumsum(rng.standard_normal(len(me)) * vol))
tr = np.exp(np.cumsum(rng.standard_normal(len(me)) * 0.04 + 0.004))
bmk = pd.DataFrame({"stoxx600_level": stoxx.reindex(me).values, "stoxx600_tr_etf": 16 * tr})
bmk["ret_stoxx600"] = bmk["stoxx600_tr_etf"].pct_change()
bm = pd.concat([bmk.set_index(me), fx], axis=1).rename_axis("date")
bm.to_csv(f"{out}/benchmark_monthly.csv", float_format="%.8g")

json.dump({"seed": seed, "glitch": [str(days[glitch_t].date()), tick[glitch_j]], "late": [tick[j] for j in late], "dead": [tick[j] for j in dead]},
          open(f"{out}/truth.json", "w"))
print("ok", prices_out.shape)
