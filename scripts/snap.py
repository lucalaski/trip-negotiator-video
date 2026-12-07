#!/usr/bin/env python3
"""Photograph each slide the storyboard uses.

    python3 scripts/snap.py <slug>             # dry run: which steps, which files
    python3 scripts/snap.py <slug> --confirm   # write slides/step-N.png

Opens videos/<slug>/deck.html?step=N&capture=1 in a headless browser at
1920x1080 for every {"step": N} in storyboard.json, and saves the picture.
Look at the PNGs before you build: a slide that fits in your browser can
still run off a 1080p frame.
"""
import argparse
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _kit import config, emit, fail, load_storyboard, project  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--confirm", action="store_true", help="take the pictures")
    args = ap.parse_args()

    cfg = config()
    proj = project(args.slug)
    sb = load_storyboard(proj)
    deck = os.path.join(proj, "deck.html")
    if not os.path.isfile(deck):
        fail(f"no videos/{args.slug}/deck.html")
    steps = sorted({a["step"] for s in sb["scenes"] for a in s["show"] if "step" in a})
    shots = [{"step": n, "out": f"videos/{args.slug}/slides/step-{n}.png"} for n in steps]
    if not args.confirm:
        emit({"dry_run": True, "deck": f"videos/{args.slug}/deck.html", "shots": shots})
        sys.exit(0)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        fail("Playwright is not installed. Run: python3 -m pip install -r requirements.txt, "
             "then python3 -m playwright install chromium")

    os.makedirs(os.path.join(proj, "slides"), exist_ok=True)
    url = pathlib.Path(deck).resolve().as_uri()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": cfg["width"], "height": cfg["height"]})
        for s in shots:
            page.goto(f"{url}?step={s['step']}&capture=1", wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            if not page.query_selector(f'.plate[data-step="{s["step"]}"]'):
                browser.close()
                fail(f"deck.html has no slide with data-step=\"{s['step']}\"")
            page.wait_for_timeout(300)
            out = os.path.join(proj, "slides", f"step-{s['step']}.png")
            page.screenshot(path=out)
            s["bytes"] = os.path.getsize(out)
        browser.close()
    emit({"captured": len(shots), "shots": shots})
