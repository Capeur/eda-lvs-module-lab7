#!/usr/bin/env python3
"""Screenshot of the built lab (the canonical inverter after a run) for the landing page: site_src/img/lab-<lang>.png.

    python3 ~/.vibe/skills/lesson-animator/scripts/serve.py docs 8090      # in another shell
    python3 tools/capture_lab.py [--base http://127.0.0.1:8090]              # then rebuild the site

Shows the schematic and layout device cards with their type badges and the binding table (the board and
binding cards of the lab), in each language.
"""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--base", default="http://127.0.0.1:8090")
args = ap.parse_args()

with sync_playwright() as p:
    b = p.chromium.launch()
    for lang, prefix in (("en", ""), ("fr", "fr/"), ("zh", "zh/")):
        pg = b.new_page(viewport={"width": 1280, "height": 1400}, device_scale_factor=1)
        pg.goto(f"{args.base.rstrip('/')}/{prefix}tools/device-match/index.html", wait_until="networkidle")
        pg.add_style_tag(content="html{scroll-behavior:auto!important}")
        pg.wait_for_function("() => window.__labReady === true", timeout=15000)
        pg.click('[data-step="run-given"]')
        pg.click("#btn-run")
        pg.wait_for_timeout(600)
        out = HERE / "site_src/img" / f"lab-{lang}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        board = pg.locator("#board-card")
        binding = pg.locator("#binding-card")
        box_b = board.bounding_box()
        box_k = binding.bounding_box()
        x = min(box_b["x"], box_k["x"])
        y = min(box_b["y"], box_k["y"])
        w = max(box_b["x"] + box_b["width"], box_k["x"] + box_k["width"]) - x
        h = max(box_b["y"] + box_b["height"], box_k["y"] + box_k["height"]) - y
        pg.screenshot(path=str(out), clip={"x": x, "y": y, "width": w, "height": h})
        print("wrote", out)
        pg.close()
    b.close()
