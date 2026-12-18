"""Do ten active funds have skill, or is it noise? And are they really less volatile than the market?

    python src/run.py   # needs data/raw/monthly_close.csv from src/fetch.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

import stats_ab as S
from fetch import FUNDS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
BENCH = "SPY"
LEVEL = 0.05
MONTHS = 120
SIM_TRIALS = 5000


def load():
    px = pd.read_csv(ROOT / "data" / "raw" / "monthly_close.csv", index_col=0, parse_dates=True)
    r = px[list(FUNDS) + [BENCH]].pct_change()
    rfree = (px["^IRX"].shift(1) / 100 / 12)          # last month's 13-week T-bill yield, per month
    df = pd.concat([r, rfree.rename("rf")], axis=1).dropna()
    return df.iloc[-MONTHS:]


def main():
    df = load()
    rb, rf = df[BENCH].to_numpy(), df["rf"].to_numpy()
    funds = {}
    for k, name in FUNDS.items():
        x = df[k].to_numpy()
        funds[k] = {"name": name, "ann_return": float((1 + x).prod() ** (12 / len(x)) - 1), "ann_vol": float(x.std(ddof=1) * math.sqrt(12)),
                    "active": S.active_return_test(x, rb), "capm": S.capm_alpha(x, rb, rf), "f": S.f_test(x, rb), "pm": S.pitman_morgan(x, rb)}
    keys = list(FUNDS)
    pa = [funds[k]["capm"]["p"] for k in keys]
    pf = [funds[k]["pm"]["p_less"] for k in keys]
    for meth in ("bonferroni", "holm", "bh"):
        for k, a, b in zip(keys, S.adjust(pa, meth), S.adjust(pf, meth)):
            funds[k]["capm"][f"p_{meth}"] = float(a)
            funds[k]["pm"][f"p_{meth}"] = float(b)
    bench = {"ann_return": float((1 + rb).prod() ** (12 / len(rb)) - 1), "ann_vol": float(rb.std(ddof=1) * math.sqrt(12))}
    te = float(np.median([funds[k]["active"]["sd"] for k in keys]))
    # how many months would it take to see a 1%- or 2%-a-year alpha with that tracking error (one-sided 5%, power 80%)?
    z = 1.6448536269514722 + 0.8416212335729143
    power = {str(a): math.ceil((z * te / (a / 12)) ** 2) for a in (0.01, 0.02, 0.03)}
    sim = S.false_alpha_sim(len(keys), MONTHS, te, SIM_TRIALS)
    # rolling 36-month windows: how often does at least one fund look skilled?
    W = 36
    win = []
    for i in range(len(df) - W + 1):
        sub = df.iloc[i:i + W]
        ps = [S.capm_alpha(sub[k].to_numpy(), sub[BENCH].to_numpy(), sub["rf"].to_numpy())["p"] for k in keys]
        win.append({"end": sub.index[-1].strftime("%Y-%m"), "raw": int(sum(p < LEVEL for p in ps)), "holm": int((S.adjust(ps, "holm") < LEVEL).sum()),
                    "bh": int((S.adjust(ps, "bh") < LEVEL).sum()), "best": keys[int(np.argmin(ps))], "best_p": float(min(ps))})
    rolling = {"window": W, "windows": len(win), "share_any_raw": float(np.mean([w["raw"] > 0 for w in win])), "share_any_holm": float(np.mean([w["holm"] > 0 for w in win])),
               "share_any_bh": float(np.mean([w["bh"] > 0 for w in win])), "funds_ever_raw": sorted({w["best"] for w in win if w["raw"] > 0}), "series": win}
    m = {"bench": BENCH, "start": str(df.index[0].date()), "end": str(df.index[-1].date()), "months": len(df), "level": LEVEL, "funds": funds, "bench_stats": bench,
         "median_te": te, "months_needed": power, "rolling": rolling, "sim": sim | {"trials": SIM_TRIALS, "n_funds": len(keys), "months": MONTHS, "te": te},
         "count": {"beat_raw": sum(funds[k]["capm"]["p"] < LEVEL for k in keys), "beat_holm": sum(funds[k]["capm"]["p_holm"] < LEVEL for k in keys),
                   "beat_bh": sum(funds[k]["capm"]["p_bh"] < LEVEL for k in keys), "lower_vol_F": sum(funds[k]["f"]["p_less"] < LEVEL for k in keys),
                   "lower_vol_pm": sum(funds[k]["pm"]["p_less"] < LEVEL for k in keys), "lower_vol_pm_holm": sum(funds[k]["pm"]["p_holm"] < LEVEL for k in keys),
                   "positive_alpha": sum(funds[k]["capm"]["alpha"] > 0 for k in keys), "beat_bench_return": sum(funds[k]["ann_return"] > bench["ann_return"] for k in keys)}}
    OUT.mkdir(exist_ok=True)
    (OUT / "metrics.json").write_text(json.dumps(m, indent=1))
    app = {"funds": {k: FUNDS[k] for k in keys}, "dates": [d.strftime("%Y-%m") for d in df.index], "R": {k: np.round(df[k].to_numpy(), 8).tolist() for k in keys + [BENCH]},
           "rf": np.round(rf, 8).tolist(), "bench": BENCH}
    (OUT / "app_data.json").write_text(json.dumps(app, separators=(",", ":")))
    R = {k: np.array(v) for k, v in app["R"].items()}
    rfa = np.array(app["rf"])
    par = {"funds": {}, "sims": []}
    for k in keys:
        par["funds"][k] = {"active": S.active_return_test(R[k], R[BENCH]), "capm": S.capm_alpha(R[k], R[BENCH], rfa), "f": S.f_test(R[k], R[BENCH]), "pm": S.pitman_morgan(R[k], R[BENCH])}
    pp = [par["funds"][k]["capm"]["p"] for k in keys]
    par["adjust"] = {meth: S.adjust(pp, meth).tolist() for meth in ("bonferroni", "holm", "bh")}
    for nf, mo, t_, tr in ((10, 120, 0.02, 200), (20, 60, 0.03, 150), (5, 36, 0.01, 200)):
        par["sims"].append({"n": nf, "months": mo, "te": t_, "trials": tr, "res": S.false_alpha_sim(nf, mo, t_, tr)})
    (OUT / "parity.json").write_text(json.dumps(par))
    build_app(app)
    return m


def build_app(app):
    html = (ROOT / "app" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "app" / "stats.js").read_text(encoding="utf-8")
    html = html.replace("/*STATS_JS*/", js).replace("/*APP_DATA*/", "const DATA = " + json.dumps(app, separators=(",", ":")) + ";")
    (OUT / "false_alpha.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    m = main()
    print(m["start"], m["end"], m["months"], m["bench_stats"], m["median_te"], m["months_needed"], m["sim"], m["count"])
    for k, f in m["funds"].items():
        a, c, F, pm = f["active"], f["capm"], f["f"], f["pm"]
        print(f"{k:6} ret {f['ann_return']:.3f} vol {f['ann_vol']:.3f} | act {a['mean'] * 12:.4f} t {a['t']:.2f} p {a['p']:.3f} | a {c['alpha_annual']:.4f} b {c['beta']:.2f} t {c['t']:.2f} p {c['p']:.3f} holm {c['p_holm']:.3f} bh {c['p_bh']:.3f} | F {F['F']:.2f} p {F['p_less']:.3f} ci {F['ci_low']:.2f}-{F['ci_high']:.2f} | pm {pm['r']:.2f} p {pm['p_less']:.4f} holm {pm['p_holm']:.4f}")
