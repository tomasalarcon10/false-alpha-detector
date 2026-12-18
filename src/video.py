"""Film the LinkedIn demo from the built app: outputs/demo.mp4 (1920x1080, 30 fps, silent, captions drawn in the page).

    python src/video.py          # needs playwright (chromium) and ffmpeg; run src/run.py first

Each scene is drawn frame by frame, screenshotted as JPEG and piped into ffmpeg; scenes are joined with the concat demuxer."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W, H, FPS = 1920, 1080, 30
VW, VH = 1536, 864   # filmed at 80% and scaled up, so text stays readable on a phone
ENC = ["-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS)]
CDN = {"https://cdnjs.cloudflare.com/ajax/libs/plotly.js/2.35.2/plotly.min.js": "PLOTLY_JS"}
CAPTION_CSS = """
#cap{position:fixed;left:50%;bottom:26px;transform:translateX(-50%);background:rgba(31,36,48,.92);color:#fff;font:600 26px Calibri,Carlito,Arial;
padding:14px 28px;border-radius:12px;z-index:99;box-shadow:0 6px 24px rgba(0,0,0,.25);white-space:nowrap}
#cap:empty{display:none}
#cap b{color:#7FD3DE}
"""


def card(title, lines, foot):
    return f"""<html><body style="margin:0;width:{VW}px;height:{VH}px;background:#1F2430;color:#fff;font-family:Calibri,Carlito,Arial;
display:flex;flex-direction:column;justify-content:center;padding:0 120px;box-sizing:border-box">
<div style="font-size:24px;color:#7FD3DE;font-weight:700;letter-spacing:1px">{foot}</div>
<div style="font-size:64px;font-weight:700;margin:18px 0 30px;line-height:1.05">{title}</div>
{''.join(f'<div style="font-size:31px;color:#D5DAE3;margin:10px 0">{l}</div>' for l in lines)}
</body></html>"""


def picture(path, caption):
    return f"""<html><body style="margin:0;width:{VW}px;height:{VH}px;background:#fff;display:flex;align-items:center;justify-content:center">
<img src="{Path(path).resolve().as_uri()}" style="max-width:{VW - 120}px;max-height:{VH - 110}px"><div id="cap">{caption}</div>
<style>{CAPTION_CSS}</style></body></html>"""


class Scene:
    def __init__(self, page, tmp, name):
        self.page, self.name = page, name
        self.path, self.part = tmp / f"{name}.mp4", tmp / f"{name}.part.mp4"
        self.proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                                      "-vf", f"scale={W}:{H}:flags=lanczos", *ENC, str(self.part)], stdin=subprocess.PIPE)

    def frame(self, n=1):
        b = self.page.screenshot(type="jpeg", quality=92)
        for _ in range(n):
            self.proc.stdin.write(b)

    def hold(self, seconds):
        self.frame(int(seconds * FPS))

    def close(self):
        self.proc.stdin.close()
        if self.proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed on {self.name}")
        self.part.rename(self.path)
        return self.path


def ease(t):
    return t * t * (3 - 2 * t)


def setv(page, key, value, ev="change"):
    page.evaluate("([k, v, ev]) => { const e = document.getElementById(k); e.value = v; e.dispatchEvent(new Event('input')); e.dispatchEvent(new Event(ev)); }", [key, value, ev])


def main():
    from playwright.sync_api import sync_playwright
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    html = (ROOT / "outputs" / "false_alpha.html").read_text(encoding="utf-8")
    for url, env in CDN.items():
        if os.environ.get(env):
            html = html.replace(url, Path(os.environ[env]).resolve().as_uri())
    html = html.replace("</style>", CAPTION_CSS + "</style>").replace("<main>", "<main><div id='cap'></div>")
    tmp = Path(tempfile.mkdtemp())
    app = tmp / "app.html"
    app.write_text(html, encoding="utf-8")
    F, c, s, r, mn = m["funds"], m["count"], m["sim"], m["rolling"], m["months_needed"]
    files = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("BP") or None)
        page = b.new_page(viewport={"width": VW, "height": VH})
        cap = lambda t: page.evaluate("t => document.getElementById('cap').innerHTML = t", t)
        page.set_content(card("Does your fund manager have skill, or just luck?", ["Ten famous active funds against the S&P 500, ten years of monthly returns.",
                                                                                  "One-sided t tests on alpha, F tests on volatility, and the correction most people forget."], "PORTFOLIO PROJECT 85"))
        s_ = Scene(page, tmp, "01_title"); s_.hold(4.0); files.append(s_.close())
        page.goto(app.as_uri()); page.wait_for_timeout(6000)
        page.evaluate("window.scrollTo(0, 0)")
        s_ = Scene(page, tmp, "02_table")
        cap(f"<b>1</b> &nbsp;{c['beat_bench_return']} of 10 funds beat the S&P 500 on return, but none has a significant alpha. The best: Contrafund, t = {F['FCNTX']['capm']['t']:.2f}")
        s_.hold(5.0); files.append(s_.close())
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        setv(page, "s_f", "50", "input"); page.click("#go"); page.wait_for_timeout(2500)
        s_ = Scene(page, tmp, "03_lab")
        cap("<b>2</b> &nbsp;Test 50 funds with zero skill: in most simulated worlds at least one 'beats the market' by luck")
        s_.hold(4.5); files.append(s_.close())
        page.set_content(picture(ROOT / "outputs" / "charts" / "multiple_testing.png", f"<b>3</b> &nbsp;With ten funds the chance of a false genius is {s['theory_raw'] * 100:.0f}%. Holm's correction brings it back to 5%"))
        page.wait_for_timeout(300)
        s_ = Scene(page, tmp, "04_mt"); s_.hold(4.5); files.append(s_.close())
        page.set_content(picture(ROOT / "outputs" / "charts" / "rolling_false_alpha.png", f"<b>4</b> &nbsp;In {r['share_any_raw'] * 100:.0f}% of 3-year windows some fund looked skilled. The 'genius' kept changing"))
        page.wait_for_timeout(300)
        s_ = Scene(page, tmp, "05_roll"); s_.hold(4.5); files.append(s_.close())
        page.set_content(picture(ROOT / "outputs" / "charts" / "variance_ratio_ci.png", "<b>5</b> &nbsp;Less risky than the market? None of them. Four are significantly MORE volatile (F test, INV.F intervals)"))
        page.wait_for_timeout(300)
        s_ = Scene(page, tmp, "06_vol"); s_.hold(4.5); files.append(s_.close())
        page.set_content(picture(ROOT / "outputs" / "charts" / "years_needed_3d.png", f"<b>6</b> &nbsp;Proving a real 2%-a-year alpha would take about {mn['0.02'] / 12:.0f} years of data"))
        page.wait_for_timeout(300)
        s_ = Scene(page, tmp, "07_power"); s_.hold(5.0); files.append(s_.close())
        page.set_content(card("<span style='font-size:52px'>github.com/tomasalarcon10/<br>false-alpha-detector</span>",
                              ["One-sided t tests, F intervals, Pitman-Morgan, Bonferroni, Holm and Benjamini-Hochberg",
                               "Python model and browser twin, parity-tested; Excel rebuild with native formulas"], "OPEN SOURCE"))
        s_ = Scene(page, tmp, "09_end"); s_.hold(4.0); files.append(s_.close())
        b.close()
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{f}'\n" for f in files))
    out, part = ROOT / "outputs" / "demo.mp4", ROOT / "outputs" / "demo.part.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(part)], check=True)
    part.replace(out)
    shutil.rmtree(tmp, ignore_errors=True)
    return out


if __name__ == "__main__":
    print(main())
