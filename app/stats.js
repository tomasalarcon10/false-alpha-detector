// Browser twin of src/stats_ab.py.
const ST = (() => {
  function lgamma(x) {
    const cf = [0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
    if (x < 0.5) return Math.log(Math.PI / Math.abs(Math.sin(Math.PI * x))) - lgamma(1 - x);
    x -= 1; let s = cf[0]; for (let i = 1; i < 9; i++) s += cf[i] / (x + i); const t = x + 7.5; return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(s);
  }
  function betacf(a, b, x) {
    const T = 1e-300, qab = a + b, qap = a + 1, qam = a - 1; let c = 1, d = 1 - qab * x / qap; d = 1 / (Math.abs(d) < T ? T : d); let h = d;
    for (let m = 1; m < 500; m++) {
      const m2 = 2 * m; let aa = m * (b - m) * x / ((qam + m2) * (a + m2));
      d = 1 + aa * d; if (Math.abs(d) < T) d = T; c = 1 + aa / c; if (Math.abs(c) < T) c = T; d = 1 / d; h *= d * c;
      aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2));
      d = 1 + aa * d; if (Math.abs(d) < T) d = T; c = 1 + aa / c; if (Math.abs(c) < T) c = T; d = 1 / d; const de = d * c; h *= de; if (Math.abs(de - 1) < 1e-16) break;
    }
    return h;
  }
  function ibeta(a, b, x) { if (x <= 0) return 0; if (x >= 1) return 1; const bt = Math.exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * Math.log(x) + b * Math.log(1 - x)); return x < (a + 1) / (a + b + 2) ? bt * betacf(a, b, x) / a : 1 - bt * betacf(b, a, 1 - x) / b; }
  const tCdf = (t, df) => { const tail = 0.5 * ibeta(df / 2, 0.5, df / (df + t * t)); return t < 0 ? tail : 1 - tail; };
  function bis(f, p, lo, hi) { for (let i = 0; i < 200; i++) { const m = (lo + hi) / 2; if (f(m) < p) lo = m; else hi = m; } return (lo + hi) / 2; }
  const tInv = (p, df) => bis(x => tCdf(x, df), p, -1e3, 1e3);
  const fCdf = (x, d1, d2) => x <= 0 ? 0 : ibeta(d1 / 2, d2 / 2, d1 * x / (d1 * x + d2));
  const fInv = (p, d1, d2) => bis(x => fCdf(x, d1, d2), p, 0, 1e3);
  const mean = a => a.reduce((s, x) => s + x, 0) / a.length;
  const sd = a => { const m = mean(a); return Math.sqrt(a.reduce((s, x) => s + (x - m) ** 2, 0) / (a.length - 1)); };
  function active(f, b) { const d = f.map((x, i) => x - b[i]), n = d.length, m = mean(d), s = sd(d), t = m / (s / Math.sqrt(n)); return { n, mean: m, sd: s, t, df: n - 1, p: 1 - tCdf(t, n - 1), ir_annual: m / s * Math.sqrt(12) }; }
  function capm(f, b, rf) {
    const y = f.map((v, i) => v - rf[i]), x = b.map((v, i) => v - rf[i]), n = y.length, xm = mean(x), ym = mean(y);
    let sxx = 0, sxy = 0; for (let i = 0; i < n; i++) { sxx += (x[i] - xm) ** 2; sxy += (x[i] - xm) * (y[i] - ym); }
    const beta = sxy / sxx, alpha = ym - beta * xm; let se = 0, sst = 0; for (let i = 0; i < n; i++) { se += (y[i] - alpha - beta * x[i]) ** 2; sst += (y[i] - ym) ** 2; }
    const s2 = se / (n - 2), sa = Math.sqrt(s2 * (1 / n + xm * xm / sxx)), t = alpha / sa;
    return { alpha, beta, se_alpha: sa, t, df: n - 2, p: 1 - tCdf(t, n - 2), resid_sd: Math.sqrt(s2), alpha_annual: alpha * 12, r2: 1 - se / sst };
  }
  function fTest(a, b, level = 0.95) {
    const n1 = a.length, n2 = b.length, F = sd(a) ** 2 / sd(b) ** 2, al = 1 - level;
    return { F, df1: n1 - 1, df2: n2 - 1, p_less: fCdf(F, n1 - 1, n2 - 1), ci_low: F / fInv(1 - al / 2, n1 - 1, n2 - 1), ci_high: F / fInv(al / 2, n1 - 1, n2 - 1), vol_ratio: Math.sqrt(F) };
  }
  function pm(a, b) {
    const s = a.map((x, i) => x + b[i]), d = a.map((x, i) => x - b[i]), ms = mean(s), md = mean(d); let sxy = 0, sxx = 0, syy = 0;
    for (let i = 0; i < s.length; i++) { sxy += (s[i] - ms) * (d[i] - md); sxx += (s[i] - ms) ** 2; syy += (d[i] - md) ** 2; }
    const r = sxy / Math.sqrt(sxx * syy), n = a.length, t = r * Math.sqrt(n - 2) / Math.sqrt(1 - r * r); return { r, t, df: n - 2, p_less: tCdf(t, n - 2) };
  }
  function adjust(p, method) {
    const m = p.length, o = p.map((v, i) => [v, i]).sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(x => x[1]), out = new Array(m);
    if (method === "bonferroni") return p.map(v => Math.min(1, v * m));
    if (method === "holm") { let run = 0; o.forEach((j, i) => { run = Math.max(run, Math.min(1, (m - i) * p[j])); out[j] = run; }); return out; }
    let run = 1; for (let i = m - 1; i >= 0; i--) { const j = o[i]; run = Math.min(run, p[j] * m / (i + 1)); out[j] = Math.min(1, run); } return out;
  }
  function mulberry32(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function sim(nf, months, te, trials, level = 0.05, seed = 85) {
    const rnd = mulberry32(seed), tc = tInv(1 - level, months - 1), hits = { raw: 0, holm: 0, bh: 0 }, best = [];
    for (let k = 0; k < trials; k++) {
      const ps = [], ts = [];
      for (let f = 0; f < nf; f++) {
        let s = 0, ss = 0;
        for (let i = 0; i < months; i++) { const u1 = rnd(), u2 = rnd(), z = Math.sqrt(-2 * Math.log(1 - u1)) * Math.cos(2 * Math.PI * u2), x = te * z; s += x; ss += x * x; }
        const m = s / months, sdv = Math.sqrt((ss - months * m * m) / (months - 1)), t = m / (sdv / Math.sqrt(months)); ts.push(t); ps.push(1 - tCdf(t, months - 1));
      }
      best.push(Math.max(...ts)); if (ts.some(t => t > tc)) hits.raw++; if (adjust(ps, "holm").some(v => v < level)) hits.holm++; if (adjust(ps, "bh").some(v => v < level)) hits.bh++;
    }
    best.sort((a, b) => a - b); const med = best.length % 2 ? best[(best.length - 1) / 2] : (best[best.length / 2 - 1] + best[best.length / 2]) / 2;
    return { raw: hits.raw / trials, holm: hits.holm / trials, bh: hits.bh / trials, theory_raw: 1 - (1 - level) ** nf, best_t_median: med };
  }
  return { tCdf, tInv, fCdf, fInv, active, capm, fTest, pm, adjust, sim, mean, sd };
})();
if (typeof module !== "undefined") module.exports = ST;
