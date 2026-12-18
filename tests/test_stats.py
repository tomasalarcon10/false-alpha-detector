import json
import math
import sys
from pathlib import Path

import numpy as np
from openpyxl import load_workbook
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import stats_ab as S  # noqa: E402


def test_distributions_match_scipy():
    for t, df in ((1.34, 118), (-1.78, 118), (2.5, 7)):
        assert abs(S.t_cdf(t, df) - stats.t.cdf(t, df)) < 1e-12
    for x, a, b in ((1.17, 119, 119), (0.6, 30, 60)):
        assert abs(S.f_cdf(x, a, b) - stats.f.cdf(x, a, b)) < 1e-12
    assert abs(S.f_inv(0.975, 119, 119) - stats.f.ppf(0.975, 119, 119)) < 1e-9 and abs(S.t_inv(0.95, 118) - stats.t.ppf(0.95, 118)) < 1e-9


def test_tests_match_scipy_and_textbook():
    rng = np.random.default_rng(0)
    b = rng.normal(0.01, 0.045, 120)
    f = 0.001 + 1.1 * b + rng.normal(0, 0.02, 120)
    a = S.active_return_test(f, b)
    assert abs(a["p"] - stats.ttest_1samp(f - b, 0, alternative="greater").pvalue) < 1e-12
    c = S.capm_alpha(f, b, np.zeros(120))
    lr = stats.linregress(b, f)
    assert abs(c["beta"] - lr.slope) < 1e-12 and abs(c["se_alpha"] - lr.intercept_stderr) < 1e-12
    F = S.f_test(f, b)
    assert F["ci_low"] < F["F"] < F["ci_high"]


def test_pitman_morgan_is_the_paired_variance_test():
    rng = np.random.default_rng(1)
    z = rng.standard_normal(200)
    lo, hi = 0.8 * z + 0.2 * rng.standard_normal(200), z
    assert S.pitman_morgan(lo, hi)["p_less"] < 0.01 and S.pitman_morgan(hi, lo)["p_less"] > 0.99


def test_multiple_testing_adjustments():
    p = [0.01, 0.04, 0.03, 0.2, 0.005]
    assert np.allclose(S.adjust(p, "bonferroni"), [0.05, 0.2, 0.15, 1.0, 0.025])
    assert np.allclose(S.adjust(p, "holm"), [0.04, 0.09, 0.09, 0.2, 0.025])
    assert np.allclose(S.adjust(p, "bh"), [0.025, 0.05, 0.05, 0.2, 0.025])


def test_simulation_matches_theory():
    r = S.false_alpha_sim(10, 60, 0.02, 400)
    assert abs(r["raw"] - (1 - 0.95 ** 10)) < 0.08 and r["holm"] <= 0.09


def test_excel_matches_python():
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    wb = load_workbook(ROOT / "excel" / "85_Esqueleto_Falso_Alpha.xlsx", data_only=True)
    for i, k in enumerate(m["funds"]):
        f = m["funds"][k]
        assert abs(wb["Alpha_t"][f"L{6 + i}"].value - f["capm"]["t"]) < 1e-5
        assert abs(wb["Volatilidad_F"][f"I{6 + i}"].value - f["f"]["ci_high"]) < 1e-6


def test_readme_numbers_match_metrics():
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    readme = (ROOT / "README.md").read_text()
    F, s, r = m["funds"], m["sim"], m["rolling"]
    for x in (f"{F['FCNTX']['capm']['alpha_annual'] * 100:.1f}%", f"t = {F['FCNTX']['capm']['t']:.2f}", f"{F['FCNTX']['capm']['p_holm']:.2f}", f"{s['raw'] * 100:.1f}%",
              f"{s['holm'] * 100:.1f}%", f"{r['share_any_raw'] * 100:.0f}%", f"{r['share_any_holm'] * 100:.1f}%", f"{m['months_needed']['0.02'] / 12:.0f} years",
              f"{F['ARKK']['f']['ci_low']:.2f}", f"{m['bench_stats']['ann_return'] * 100:.1f}%", f"{m['median_te'] * 100:.1f}%"):
        assert x in readme, x
