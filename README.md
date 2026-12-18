# False-Alpha Detector: Skill or Luck in Active Funds, with t and F Tests

**Does a fund that beats the index have skill (α > 0), or is it noise? And is it really less volatile than the market?** This project tests ten well-known US active funds against the S&P 500 (SPY) over ten years of monthly total returns. It uses:
- one-sided t tests on the active return and on the CAPM alpha;
- F tests with INV.F intervals for the ratio of variances, plus the paired Pitman-Morgan test;
- Bonferroni, Holm and Benjamini-Hochberg corrections for testing ten funds at once.

A seeded simulation shows how often skill appears by chance. Two Spanish Excel workbooks in `excel/` rebuild every test with native formulas (DISTR.T.CD, INV.T, DISTR.F.N, INV.F, PENDIENTE, ERROR.TIPICO.XY). A LinkedIn demo is in `outputs/demo.mp4`.

All numbers come from `outputs/metrics.json`.

![Rolling false alpha](outputs/charts/rolling_false_alpha.png)

## Answer

**Data.**
- 120 months, December 2016 to November 2026, of monthly total returns from Yahoo Finance.
- The funds: Fidelity Contrafund, Growth Fund of America, Dodge & Cox Stock, T. Rowe Price Growth Stock, Fidelity Magellan, Vanguard Windsor, American Century Ultra, Primecap Odyssey Aggressive Growth, ARK Innovation and AMCAP.
- The benchmark is SPY, which returned 14.6% a year. The risk-free rate is the 13-week T-bill.

1. **No fund shows skill.**
   - Three funds matched or beat SPY's 14.6% a year: Contrafund (17.4%), American Century Ultra (16.2%) and Growth Fund of America (by 0.01 points). The last two did it with more market risk (β of 1.18 and 1.08).
   - Once the regression adjusts for that, only Contrafund has a positive alpha: 2.5% a year, t = 1.34, one-sided p = 0.09.
   - That fails even a single-fund test at 5%, where the critical t is 1.66. Corrected for ten funds, its Holm-adjusted p is 0.91.
   - Nine of the ten have negative alphas.
2. **None is less volatile than the market.**
   - Every fund's variance is above SPY's.
   - The 95% intervals for σ²_fund/σ²_SPY, [F / F₀.₉₇₅, F / F₀.₀₂₅] with 119 and 119 degrees of freedom, lie entirely above 1 for four funds: T. Rowe Price Growth, American Century Ultra, Primecap and ARK. ARK's runs from 4.38 to 9.02.
   - The F test assumes independent samples, but these are the same months. The paired Pitman-Morgan test, built on var(a) − var(b) = cov(a + b, a − b), reaches the same verdict.
3. **False alpha is easy to find.**
   - With ten zero-skill funds and a 5% test, the chance that at least one "beats the market" is 1 − 0.95¹⁰ = 40%. 5,000 seeded simulated worlds with the funds' median tracking error (2.2% a month) gave 40.3%, against 4.9% after Holm's correction.
   - On the real funds: in 28% of the rolling 3-year windows at least one fund had a significant alpha at 5%, and the "skilled" fund kept changing (Contrafund, American Century Ultra, ARK). After Holm's correction, 1.2% of windows.
4. **Why it is so hard to tell.** At that tracking error, a one-sided 5% test with 80% power needs ((z₀.₉₅ + z₀.₈₀)·TE / α)² months to detect a real alpha:
   - 2% a year: 89 years;
   - 1% a year: 355 years.

   Ten years can only rule out very large alphas. "Not significant" means "not distinguishable from luck", not "zero".

![Alpha t statistics](outputs/charts/alpha_t_stats.png)

![Variance ratio intervals](outputs/charts/variance_ratio_ci.png)

![Multiple testing](outputs/charts/multiple_testing.png)

![Growth of 100](outputs/charts/growth_of_100.png)

![Years needed](outputs/charts/years_needed_3d.png)

## Method

- **Active return test.** d = fund − SPY each month, t = d̄ / (s_d/√n), one-sided p = P(T₁₁₉ > t).
- **Alpha.** OLS of fund excess returns on SPY excess returns. se(α̂) = s_e √(1/n + x̄²/Sxx), and t = α̂/se(α̂) with n − 2 degrees of freedom.
- **Volatility.**
  - F test: F = s²_fund/s²_SPY. The one-sided p for "less volatile" is P(F ≤ F_obs).
  - Pitman-Morgan: the correlation r between a + b and a − b, with t = r√(n−2)/√(1−r²).
- **Corrections.**
  - Bonferroni: p·m.
  - Holm: step-down, the i-th smallest p compared with α/(m − i + 1).
  - Benjamini-Hochberg: step-up on i·α/m, which controls the false discovery rate.
- **Written by hand.** The t and F distributions are written out (regularized incomplete beta), so the browser twin computes the same numbers, and the simulation uses the same seeded generator (mulberry32) in Python and JavaScript.

## Excel workbooks (Spanish, `excel/`)

- **`85_Teoria_Pruebas_t_F.xlsx`**, the theory:
  - one-sided t tests, critical values, the information ratio, the F statistic, the INV.F interval, the chance of a false positive across m tests, Bonferroni, Holm, BH and the months needed to detect alpha, on a live example;
  - the exam traps: one- vs two-sided, the sign of t, the order of the F degrees of freedom, σ vs σ², paired samples, "not significant" vs zero, beating the index vs alpha;
  - a phrase translator and the Spanish functions.
- **`85_Esqueleto_Falso_Alpha.xlsx`**, the worked model:
  - the 120 months of data and excess returns;
  - per fund: the t tests on the active return and on alpha (with SLOPE, INTERCEPT and STEYX);
  - the F tests with INV.F intervals and the Pitman-Morgan test;
  - the Bonferroni, Holm and BH tables built with RANK.EQ;
  - the false-alpha and months-needed tables;
  - six exam-style exercises with answers.

## App

`outputs/false_alpha.html` lets you change the significance level, the correction and the window (36 to 120 months), and recomputes every test in the browser. Its false-alpha lab simulates 1,000 worlds of zero-skill funds for any number of funds, months and tracking error.

## Checks

- **`tests/test_stats.py` (pytest, 7 tests):**
  - the t and F distributions match scipy;
  - the t test and the regression's standard error match scipy;
  - Pitman-Morgan detects a lower variance in paired data;
  - the adjustments match hand-computed values;
  - the simulation matches 1 − (1 − α)ᵐ;
  - the recalculated Excel workbook matches Python;
  - the README's numbers match `metrics.json`.
- **`tests/parity_test.js` (Node and Playwright).** The JavaScript twin (`app/stats.js`) reproduces every Python statistic (largest gap 4e-13) and the seeded simulations exactly. The page shows the same verdicts.

## Limitations

- **Survivorship bias.** These are famous funds that still exist. Funds that closed after doing badly are missing, which biases the sample toward winners, so the true picture for active management is worse.
- **One factor.** CAPM against SPY alone. Growth and value tilts would be separated with more factors (Fama-French).
- **Fees.** Mutual fund returns are after fees, which is what an investor gets, but part of the negative alphas is simply the fee.

## Development process and use of AI

I chose the question, the funds and the tests, and decided what the workbooks should drill for the course's exams. I built the project with Claude (Anthropic) as a coding assistant. It helped write the statistics, the browser twin, the workbooks, the charts, the demo video and this README. I ran the data download on my own computer. Every number here is produced by the code and checked by the tests.

## Run

```bash
pip install -r requirements.txt
python src/fetch.py       # data/raw/monthly_close.csv from Yahoo Finance
python src/run.py         # outputs/metrics.json and the app
python src/excel.py       # excel/*.xlsx
python src/charts.py
python src/video.py       # outputs/demo.mp4 (needs Playwright and ffmpeg)
pytest -q
```

## Sources

- Price data: Yahoo Finance, through the `yfinance` package.
- Jensen, M. (1968). The performance of mutual funds in the period 1945-1964. *Journal of Finance*, 23(2), 389-416.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2), 65-70.
- Benjamini, Y. and Hochberg, Y. (1995). Controlling the false discovery rate. *Journal of the Royal Statistical Society B*, 57(1), 289-300.
- Pitman, E. J. G. (1939); Morgan, W. A. (1939), on comparing paired variances. *Biometrika*, 31.
