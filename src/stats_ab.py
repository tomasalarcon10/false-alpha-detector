"""t and F tests for fund skill and volatility, written out by hand (incomplete beta) so the browser twin follows the same steps,
plus corrections for multiple testing and a seeded simulation of 'false alpha'."""
from __future__ import annotations

import math

import numpy as np


def _betacf(a, b, x):
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (tiny if abs(d) < tiny else d)
    h = d
    for m in range(1, 500):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d; d = tiny if abs(d) < tiny else d
        c = 1 + aa / c; c = tiny if abs(c) < tiny else c
        d = 1 / d; h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d; d = tiny if abs(d) < tiny else d
        c = 1 + aa / c; c = tiny if abs(c) < tiny else c
        d = 1 / d
        de = d * c
        h *= de
        if abs(de - 1) < 1e-16:
            break
    return h


def ibeta(a, b, x):
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return bt * _betacf(a, b, x) / a
    return 1 - bt * _betacf(b, a, 1 - x) / b


def t_cdf(t, df):
    tail = 0.5 * ibeta(df / 2, 0.5, df / (df + t * t))
    return tail if t < 0 else 1 - tail


def t_inv(p, df):
    lo, hi = -1e3, 1e3
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def f_cdf(x, d1, d2):
    return 0.0 if x <= 0 else ibeta(d1 / 2, d2 / 2, d1 * x / (d1 * x + d2))


def f_inv(p, d1, d2):
    lo, hi = 0.0, 1e3
    for _ in range(200):
        mid = (lo + hi) / 2
        if f_cdf(mid, d1, d2) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def active_return_test(rf, rb):
    """One-sided t test on monthly active returns d = fund − benchmark. H1: mean(d) > 0."""
    d = np.asarray(rf, float) - np.asarray(rb, float)
    n = len(d)
    m, s = float(d.mean()), float(d.std(ddof=1))
    t = m / (s / math.sqrt(n))
    return {"n": n, "mean": m, "sd": s, "t": t, "df": n - 1, "p": 1 - t_cdf(t, n - 1), "ir_annual": m / s * math.sqrt(12)}


def capm_alpha(rf, rb, rfree):
    """OLS of fund excess on benchmark excess returns. H1: α > 0 (one-sided)."""
    y = np.asarray(rf, float) - np.asarray(rfree, float)
    x = np.asarray(rb, float) - np.asarray(rfree, float)
    n = len(y)
    xm, ym = x.mean(), y.mean()
    sxx = float(((x - xm) ** 2).sum())
    beta = float(((x - xm) * (y - ym)).sum() / sxx)
    alpha = float(ym - beta * xm)
    e = y - alpha - beta * x
    s2 = float((e ** 2).sum() / (n - 2))
    se_a = math.sqrt(s2 * (1 / n + xm ** 2 / sxx))
    t = alpha / se_a
    return {"alpha": alpha, "beta": beta, "se_alpha": se_a, "t": t, "df": n - 2, "p": 1 - t_cdf(t, n - 2), "resid_sd": math.sqrt(s2),
            "alpha_annual": alpha * 12, "r2": 1 - float((e ** 2).sum()) / float(((y - ym) ** 2).sum())}


def f_test(rf, rb, level=0.95):
    """F = s_fund² / s_bench². H1: σ_fund² < σ_bench² (one-sided, p = F_cdf). CI for the variance ratio with F quantiles.
    Assumes two independent samples; see pitman_morgan for the paired version."""
    a, b = np.asarray(rf, float), np.asarray(rb, float)
    n1, n2 = len(a), len(b)
    F = float(a.var(ddof=1) / b.var(ddof=1))
    al = 1 - level
    lo = F / f_inv(1 - al / 2, n1 - 1, n2 - 1)
    hi = F / f_inv(al / 2, n1 - 1, n2 - 1)
    return {"F": F, "df1": n1 - 1, "df2": n2 - 1, "p_less": f_cdf(F, n1 - 1, n2 - 1), "ci_low": lo, "ci_high": hi, "vol_ratio": math.sqrt(F)}


def pitman_morgan(rf, rb):
    """Paired test of equal variances: var(a) − var(b) = cov(a + b, a − b). H1: var(a) < var(b) ⇔ corr(a + b, a − b) < 0."""
    a, b = np.asarray(rf, float), np.asarray(rb, float)
    s, d = a + b, a - b
    r = float(np.corrcoef(s, d)[0, 1])
    n = len(a)
    t = r * math.sqrt(n - 2) / math.sqrt(1 - r * r)
    return {"r": r, "t": t, "df": n - 2, "p_less": t_cdf(t, n - 2)}


def adjust(p, method):
    """Adjusted p-values for m tests: Bonferroni, Holm (step-down) and Benjamini-Hochberg (step-up, controls FDR)."""
    p = np.asarray(p, float)
    m = len(p)
    o = np.argsort(p, kind="stable")
    out = np.empty(m)
    if method == "bonferroni":
        return np.minimum(1, p * m)
    if method == "holm":
        run = 0.0
        for i, j in enumerate(o):
            run = max(run, min(1, (m - i) * p[j]))
            out[j] = run
        return out
    if method == "bh":
        run = 1.0
        for i in range(m - 1, -1, -1):
            j = o[i]
            run = min(run, p[j] * m / (i + 1))
            out[j] = min(1, run)
        return out
    raise ValueError(method)


# seeded simulation shared with the browser -----------------------------------------------------------
def mulberry32(seed):
    a = seed & 0xFFFFFFFF

    def nxt():
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = a
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296
    return nxt


def false_alpha_sim(n_funds, months, te, trials, level=0.05, seed=85):
    """Funds with zero true alpha: active returns ~ N(0, te²) each month. Share of trials where at least one fund looks skilled
    (one-sided t test at `level`), raw and after Holm/BH."""
    rnd = mulberry32(seed)
    tcrit = t_inv(1 - level, months - 1)
    hits = {"raw": 0, "holm": 0, "bh": 0}
    best_t = []
    for _ in range(trials):
        ps, ts = [], []
        for _ in range(n_funds):
            s = ss = 0.0
            for _ in range(months):
                u1, u2 = rnd(), rnd()
                z = math.sqrt(-2 * math.log(1 - u1)) * math.cos(2 * math.pi * u2)
                x = te * z
                s += x
                ss += x * x
            m = s / months
            sd = math.sqrt((ss - months * m * m) / (months - 1))
            t = m / (sd / math.sqrt(months))
            ts.append(t)
            ps.append(1 - t_cdf(t, months - 1))
        best_t.append(max(ts))
        hits["raw"] += any(t > tcrit for t in ts)
        hits["holm"] += bool((adjust(ps, "holm") < level).any())
        hits["bh"] += bool((adjust(ps, "bh") < level).any())
    return {k: v / trials for k, v in hits.items()} | {"theory_raw": 1 - (1 - level) ** n_funds, "best_t_median": float(np.median(best_t))}
