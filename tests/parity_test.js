// app/stats.js against src/stats_ab.py, then the built page in Chromium.
const fs = require("fs"), path = require("path");
const root = path.resolve(__dirname, "..");
const S = require(path.join(root, "app/stats.js"));
const P = JSON.parse(fs.readFileSync(path.join(root, "outputs/parity.json"), "utf8"));
const A = JSON.parse(fs.readFileSync(path.join(root, "outputs/app_data.json"), "utf8"));
const M = JSON.parse(fs.readFileSync(path.join(root, "outputs/metrics.json"), "utf8"));
let gap = 0; const rel = (a, b) => Math.abs(a - b) / Math.max(Math.abs(b), 1e-12);
const K = Object.keys(A.funds), b = A.R[A.bench];
for (const k of K) {
  const f = A.R[k], q = P.funds[k], r = { active: S.active(f, b), capm: S.capm(f, b, A.rf), f: S.fTest(f, b), pm: S.pm(f, b) };
  for (const g of Object.keys(r)) for (const [x, v] of Object.entries(q[g])) if (typeof v === "number") gap = Math.max(gap, Math.abs(v) < 1e-12 ? Math.abs(r[g][x] - v) : rel(r[g][x], v));
}
const pp = K.map(k => S.capm(A.R[k], b, A.rf).p);
for (const meth of ["bonferroni", "holm", "bh"]) S.adjust(pp, meth).forEach((v, i) => gap = Math.max(gap, Math.abs(v - P.adjust[meth][i])));
let sd = 0;
for (const c of P.sims) { const r = S.sim(c.n, c.months, c.te, c.trials); for (const x of ["raw", "holm", "bh", "best_t_median"]) sd = Math.max(sd, Math.abs(r[x] - c.res[x])); }
console.log(`stats parity: max gap ${gap.toExponential(1)}; seeded simulations max gap ${sd.toExponential(1)}`);
(async () => {
  const { chromium } = require("playwright");
  const br = await chromium.launch(process.env.BP ? { executablePath: process.env.BP } : {});
  const p = await br.newPage({ viewport: { width: 1450, height: 1000 } });
  const errs = []; p.on("pageerror", e => errs.push(String(e)));
  if (process.env.PLOTLY_JS) await p.route(/cdnjs/, r => r.fulfill({ path: process.env.PLOTLY_JS, contentType: "text/javascript" }));
  await p.goto("file://" + path.join(root, "outputs/false_alpha.html"));
  await p.waitForTimeout(6000);
  const yes = await p.evaluate(() => [...document.querySelectorAll("#tbl td.y")].length);
  const kpi = await p.evaluate(() => document.getElementById("k_sim").textContent);
  if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT, fullPage: true });
  console.log(`browser: ${yes} "Yes" cells (python skilled after Holm ${M.count.beat_holm}, less volatile ${M.count.lower_vol_pm_holm}); sim "${kpi}"; ${errs.length} page errors`);
  await br.close();
  const ok = gap < 1e-9 && sd < 1e-12 && yes === M.count.beat_holm + M.count.lower_vol_pm_holm && errs.length === 0;
  console.log(ok ? "PASS" : "FAIL"); process.exit(ok ? 0 : 1);
})();
