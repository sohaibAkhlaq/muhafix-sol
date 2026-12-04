"""Render compose.html to JPEG frames (or review stills) with headless Chromium.

usage:
  python render.py frames [workers]        all frames -> video/work/render/r_00001.jpg ...
  python render.py stills t1 t2 ...        selected times -> video/work/stills/s_<t>.jpg
  python render.py range a b               re-render frames a..b-1 in place
"""

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "video" / "work"
PAGE = (ROOT / "video" / "diagrams" / "compose.html").as_uri()
TL = json.loads((WORK / "timeline.json").read_text(encoding="utf-8"))


def _open(p):
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    pg.goto(PAGE)
    pg.evaluate("tl => window.boot(tl)", TL)
    pg.wait_for_timeout(300)
    return b, pg


def render_range(args):
    start, end, out_dir = args
    out = Path(out_dir)
    with sync_playwright() as p:
        b, pg = _open(p)
        for f in range(start, end):
            t = f / TL["fps"]
            pg.evaluate("t => window.render(t)", t)
            pg.screenshot(path=str(out / f"r_{f + 1:05d}.jpg"), type="jpeg", quality=92)
        b.close()
    return end - start


def frames(workers: int):
    out = WORK / "render"
    out.mkdir(parents=True, exist_ok=True)
    n = TL["frames"]
    step = (n + workers - 1) // workers
    jobs = [(i, min(n, i + step), str(out)) for i in range(0, n, step)]
    t0 = time.time()
    with ProcessPoolExecutor(workers) as ex:
        done = sum(ex.map(render_range, jobs))
    print(f"rendered {done} frames in {time.time() - t0:.0f}s")


def stills(times):
    out = WORK / "stills"
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b, pg = _open(p)
        for t in times:
            pg.evaluate("t => window.render(t)", float(t))
            pg.screenshot(path=str(out / f"s_{float(t):07.2f}.jpg"), type="jpeg", quality=85)
        b.close()


if __name__ == "__main__":
    if sys.argv[1] == "range":   # re-render frames [a, b) in place (0-based)
        render_range((int(sys.argv[2]), int(sys.argv[3]), str(WORK / "render")))
    elif sys.argv[1] == "frames":
        frames(int(sys.argv[2]) if len(sys.argv) > 2 else 6)
    else:
        stills(sys.argv[2:])
