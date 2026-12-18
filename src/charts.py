"""Charts for the false-alpha project: outputs/charts/*.png and *.html."""
import json
import sys
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stats_ab as S  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "charts"
INK, MUTED, GRID = "#1F2430", "#5B6475", "#E3E7EE"
TEAL, ORANGE, RED, LIGHT = "#00798C", "#D9822B", "#B3412E", "#7FB8C2"


def style(fig, title, subtitle=None, h=500, w=1000):
    t = f"<b>{title}</b>" + (f"<br><span style='font-size:13px;color:{MUTED}'>{subtitle}</span>" if subtitle else "")
    fig.update_layout(title=dict(text=t, x=0.01, xanchor="left", y=0.96), font=dict(family="Calibri, Carlito, Arial", size=14, color=INK),
                      paper_bgcolor="white", plot_bgcolor="white", height=h, width=w, margin=dict(l=70, r=30, t=100, b=60))
    fig.update_xaxes(gridcolor=GRID, zerolinecolor="#9AA3B2", linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor="#9AA3B2", linecolor=GRID)
    return fig


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.write_html(OUT / f"{name}.html", include_plotlyjs="cdn")
    fig.write_image(OUT / f"{name}.png", scale=2)


import math  # noqa: E402

import pandas as pd  # noqa: E402


def growth(m, a):
    fig = go.Figure()
    for k, name in a["funds"].items():
        v = 100 * np.cumprod(1 + np.array(a["R"][k]))
        sig = k in ("FCNTX", "TWCUX", "ARKK")
        fig.add_trace(go.Scatter(x=a["dates"], y=v, mode="lines", line=dict(width=2 if sig else 1.2, color={"FCNTX": TEAL, "TWCUX": LIGHT, "ARKK": ORANGE}.get(k, "#C9CFDA")), name=k))
    fig.add_trace(go.Scatter(x=a["dates"], y=100 * np.cumprod(1 + np.array(a["R"]["SPY"])), mode="lines", line=dict(color=INK, width=3), name="SPY"))
    fig.update_yaxes(type="log", title="Growth of $100 (log scale)")
    b = m["bench_stats"]
    style(fig, f"{m['count']['beat_bench_return']} of 10 active funds beat the S&P 500's {b['ann_return'] * 100:.1f}% a year over ten years",
          f"Monthly total returns, {m['start'][:7]} to {m['end'][:7]}. Beating the index on return is not the same as having alpha: the winners also carried more market risk (β > 1)", h=560)
    save(fig, "growth_of_100")


def alpha_t(m):
    F = m["funds"]
    o = sorted(F, key=lambda k: F[k]["capm"]["t"])
    df = F[o[0]]["capm"]["df"]
    t1, tb = S.t_inv(0.95, df), S.t_inv(1 - 0.05 / 10, df)
    fig = go.Figure(go.Bar(y=[f"{F[k]['name']} ({k})" for k in o], x=[F[k]["capm"]["t"] for k in o], orientation="h", marker_color=[TEAL if F[k]["capm"]["alpha"] > 0 else "#C9CFDA" for k in o],
                           text=[f"α {F[k]['capm']['alpha_annual'] * 100:+.1f}%/yr, p = {F[k]['capm']['p']:.2f}" for k in o], textposition="outside"))
    fig.add_vline(x=t1, line=dict(color=ORANGE, dash="dash"), annotation_text=f"5%, one fund alone: t > {t1:.2f}", annotation_position="bottom left")
    fig.add_vline(x=tb, line=dict(color=RED, dash="dash"), annotation_text=f"5% for ten funds (Bonferroni): t > {tb:.2f}", annotation_position="bottom right")
    fig.update_xaxes(title="t statistic of α (one-sided test of α > 0)", range=[-3.6, 4.6])
    best = o[-1]
    style(fig, f"No fund shows skill: the best, {F[best]['name']}, has α = {F[best]['capm']['alpha_annual'] * 100:.1f}% a year with t = {F[best]['capm']['t']:.2f}",
          f"CAPM regression of monthly excess returns on SPY's, {m['months']} months. Holm-adjusted p of the best fund: {F[best]['capm']['p_holm']:.2f}", h=560, w=1150)
    save(fig, "alpha_t_stats")


def vol_ci(m):
    F = m["funds"]
    o = sorted(F, key=lambda k: F[k]["f"]["F"])
    fig = go.Figure()
    for i, k in enumerate(o):
        f = F[k]["f"]
        col = RED if f["ci_low"] > 1 else (TEAL if f["ci_high"] < 1 else MUTED)
        fig.add_trace(go.Scatter(x=[f["ci_low"], f["ci_high"]], y=[k, k], mode="lines", line=dict(color=col, width=4), showlegend=False))
        fig.add_trace(go.Scatter(x=[f["F"]], y=[k], mode="markers", marker=dict(color=col, size=11), showlegend=False))
    fig.add_vline(x=1, line=dict(color=INK, dash="dash"), annotation_text="Same variance as SPY", annotation_position="top")
    fig.update_xaxes(type="log", title="σ²_fund / σ²_SPY with its 95% interval (log scale)")
    hi = sum(F[k]["f"]["ci_low"] > 1 for k in F)
    style(fig, f"None of the ten is less volatile than the market; {hi} are significantly more volatile",
          "F = s²_fund / s²_SPY, interval [F / F₀.₉₇₅(119, 119), F / F₀.₀₂₅(119, 119)] (Excel INV.F). Red: whole interval above 1", h=560)
    save(fig, "variance_ratio_ci")


def rolling(m):
    w = m["rolling"]["series"]
    fig = go.Figure([go.Bar(x=[x["end"] for x in w], y=[x["raw"] for x in w], marker_color=ORANGE, name="Funds with p < 5%, each tested alone"),
                     go.Bar(x=[x["end"] for x in w], y=[x["holm"] for x in w], marker_color=TEAL, name="After Holm's correction for 10 tests")])
    fig.update_layout(barmode="overlay", legend=dict(x=0.02, y=0.98)); fig.update_yaxes(title="Funds that look skilled", dtick=1)
    r = m["rolling"]
    style(fig, f"In {r['share_any_raw'] * 100:.0f}% of 3-year windows at least one fund looked skilled; after correcting for ten tests, {r['share_any_holm'] * 100:.1f}%",
          f"Rolling 36-month CAPM alpha tests, one bar per window end. The 'skilled' fund kept changing ({', '.join(r['funds_ever_raw'])}): that is what luck looks like")
    save(fig, "rolling_false_alpha")


def sim_chart(m):
    ns = np.arange(1, 51)
    fig = go.Figure([go.Scatter(x=ns, y=(1 - 0.95 ** ns) * 100, mode="lines", line=dict(color=ORANGE, width=3), name="No correction: 1 − 0.95ⁿ"),
                     go.Scatter(x=ns, y=[5] * len(ns), mode="lines", line=dict(color=TEAL, width=3, dash="dash"), name="Holm or Bonferroni: at most 5%")])
    s = m["sim"]
    fig.add_trace(go.Scatter(x=[10, 10, 10], y=[s["raw"] * 100, s["holm"] * 100, s["bh"] * 100], mode="markers+text", marker=dict(size=12, color=[ORANGE, TEAL, INK]),
                             text=[f"simulated {s['raw'] * 100:.1f}%", f"Holm {s['holm'] * 100:.1f}%", f"BH {s['bh'] * 100:.1f}%"], textposition=["middle right", "bottom right", "top right"], name="Simulation, 10 funds"))
    fig.update_xaxes(title="Number of zero-skill funds tested"); fig.update_yaxes(title="Chance at least one looks skilled (%)", range=[0, 100])
    fig.update_layout(legend=dict(x=0.45, y=0.3))
    style(fig, f"Test ten funds with no skill and {s['theory_raw'] * 100:.0f}% of the time one of them 'beats the market'",
          f"{s['trials']:,} simulated worlds of {s['n_funds']} funds, {s['months']} months, tracking error {s['te'] * 100:.1f}% a month (the median of the real funds)")
    save(fig, "multiple_testing")


def months_surface(m):
    al = np.linspace(0.005, 0.05, 30)
    te = np.linspace(0.005, 0.05, 30)
    z = 1.6448536269514722 + 0.8416212335729143
    Z = np.array([[(z * t / (a / 12)) ** 2 / 12 for a in al] for t in te])
    fig = go.Figure(go.Surface(x=al * 100, y=te * 100, z=np.minimum(Z, 200), colorscale=[[0, TEAL], [0.3, LIGHT], [1, RED]], colorbar=dict(title="Years", len=0.6)))
    fig.update_layout(scene=dict(xaxis_title="True alpha (% a year)", yaxis_title="Tracking error (% a month)", zaxis_title="Years of data needed (capped at 200)",
                                 camera=dict(eye=dict(x=-1.7, y=-1.5, z=0.8))))
    mn = m["months_needed"]
    style(fig, f"To prove a 2%-a-year alpha with a typical tracking error you would need {mn['0.02'] / 12:.0f} years of monthly data",
          f"n = ((z₀.₉₅ + z₀.₈₀)·TE / α_monthly)² for a one-sided 5% test with 80% power. With TE = {m['median_te'] * 100:.1f}% a month: 1% alpha needs {mn['0.01'] / 12:.0f} years, 3% needs {mn['0.03'] / 12:.0f}", h=660, w=1000)
    save(fig, "years_needed_3d")


if __name__ == "__main__":
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    a = json.loads((ROOT / "outputs" / "app_data.json").read_text())
    growth(m, a); alpha_t(m); vol_ci(m); rolling(m); sim_chart(m); months_surface(m)
    print("charts done")
