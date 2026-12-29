#!/usr/bin/env python3
"""Hard check (c): outer-shell theme parity across Home, Lessons Player and Interactive Lab.

Standing rule (auto-lab SKILL.md, "Stage 5/6 hard checks", added 2026-12-28/29 after the
learn_lvs Lab 07 palette audit): the three outer surfaces must share ONE canonical shell
palette (lesson-animator/reference/shell-tokens.css) in BOTH themes — same body background,
same primary card surface, same text color (per-channel RGB delta <= 4) — and text must
keep WCAG >= 4.5:1 contrast against both the body background and the card surface.

For every language and both themes (localStorage["site-theme"] forced via init script),
this loads Home, the Lessons Player and the Interactive Lab in Playwright and reads the
computed effective background (first opaque background up the body->html chain), the
primary card surface background, and the body text color. FAILs when any surface diverges
(RGB channel delta > --delta) or any contrast drops below --min-contrast.

Usage (serve the built site first, e.g. lesson-animator/scripts/serve.py docs 8090):
    python3 check_theme_parity.py --base http://127.0.0.1:8090 --tool device-match [--lang all]

Selectors are CLI-overridable. Exit 0 = all pass, 1 = any failure. Prints a value table.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

from playwright.sync_api import sync_playwright

LANGS = {"en": "", "fr": "fr", "zh": "zh"}

JS_PROBE = """
(() => {
  const cardSel = __CARD_SEL__;
  const parse = (s) => {
    const m = s.match(/rgba?\\(([^)]+)\\)/);
    if (!m) return null;
    const p = m[1].split(",").map((x) => parseFloat(x.trim()));
    return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
  };
  const effectiveBg = (el) => {
    let cur = el;
    while (cur) {
      const c = parse(getComputedStyle(cur).backgroundColor);
      if (c && c.a > 0) return c;
      cur = cur.parentElement;
    }
    return parse(getComputedStyle(document.documentElement).backgroundColor);
  };
  const body = document.body;
  const card = document.querySelector(cardSel);
  return {
    bg: effectiveBg(body),
    card: card ? parse(getComputedStyle(card).backgroundColor) : null,
    text: parse(getComputedStyle(body).color),
    cardFound: !!card,
  };
})()
"""


def lum(c: dict) -> float:
    def lin(v: float) -> float:
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(c["r"]) + 0.7152 * lin(c["g"]) + 0.0722 * lin(c["b"])


def contrast(a: dict, b: dict) -> float:
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def fmt(c: dict | None) -> str:
    if c is None:
        return "null"
    return f"#{int(c['r']):02x}{int(c['g']):02x}{int(c['b']):02x}"


def max_delta(vals: list[dict]) -> int:
    d = 0
    for i in range(len(vals)):
        for j in range(i + 1, len(vals)):
            for ch in ("r", "g", "b"):
                d = max(d, abs(int(vals[i][ch]) - int(vals[j][ch])))
    return d


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", required=True, help="live base URL, e.g. http://127.0.0.1:8090 or the GitHub Pages URL")
    ap.add_argument("--tool", required=True)
    ap.add_argument("--lang", choices=["en", "fr", "zh", "all"], default="all")
    ap.add_argument("--delta", type=int, default=4, help="max per-channel RGB delta allowed between surfaces")
    ap.add_argument("--min-contrast", type=float, default=4.5)
    ap.add_argument("--home-card", default=".card")
    ap.add_argument("--player-card", default=".pl-top")
    ap.add_argument("--lab-card", default="#board-card")
    args = ap.parse_args()

    base = args.base.rstrip("/")
    langs = ["en", "fr", "zh"] if args.lang == "all" else [args.lang]
    failures: list[str] = []
    checks = 0

    def check(name: str, ok: bool, detail: str = ""):
        nonlocal checks
        checks += 1
        print(f"{'ok  ' if ok else 'FAIL'} {name}{(' — ' + detail) if detail and not ok else ''}")
        if not ok:
            failures.append(f"{name}: {detail}")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for lang in langs:
            prefix = f"{LANGS[lang]}/" if LANGS[lang] else ""
            surfaces = {
                "home": (f"{base}/{prefix}index.html", args.home_card),
                "player": (f"{base}/{prefix}lessons/index.html", args.player_card),
                "lab": (f"{base}/{prefix}tools/{args.tool}/index.html", args.lab_card),
            }
            for theme in ("light", "dark"):
                ctx = browser.new_context(viewport={"width": 1280, "height": 900})
                ctx.add_init_script(
                    f"try {{ localStorage.setItem('site-theme', '{theme}');"
                    f" localStorage.setItem('spotlight-tour-disabled', '1'); }} catch (e) {{}}")
                probe = {}
                for name, (url, card_sel) in surfaces.items():
                    page = ctx.new_page()
                    errs: list[str] = []
                    page.on("pageerror", lambda e: errs.append(str(e)))
                    page.goto(url, wait_until="networkidle")
                    page.wait_for_timeout(500)
                    probe[name] = page.evaluate(JS_PROBE.replace("__CARD_SEL__", json.dumps(card_sel)))
                    probe[name]["errors"] = errs
                    page.close()
                ctx.close()

                tag = f"{lang}/{theme}"
                print(f"--- {tag}: " + "  ".join(
                    f"{n}: bg={fmt(probe[n]['bg'])} card={fmt(probe[n]['card'])} text={fmt(probe[n]['text'])}"
                    for n in ("home", "player", "lab")))

                for n in ("home", "player", "lab"):
                    p = probe[n]
                    check(f"{tag}: {n} card selector found", p["cardFound"] and p["card"] is not None)
                    check(f"{tag}: {n} zero page errors", not p["errors"], "; ".join(p["errors"][:2]))
                    if p["bg"] and p["text"]:
                        c1 = contrast(p["text"], p["bg"])
                        check(f"{tag}: {n} text-vs-bg contrast >= {args.min_contrast}", c1 >= args.min_contrast, f"{c1:.2f}:1")
                    if p["card"] and p["text"]:
                        c2 = contrast(p["text"], p["card"])
                        check(f"{tag}: {n} text-vs-card contrast >= {args.min_contrast}", c2 >= args.min_contrast, f"{c2:.2f}:1")

                vals = [probe[n] for n in ("home", "player", "lab")]
                if all(v["bg"] for v in vals):
                    d = max_delta([v["bg"] for v in vals])
                    check(f"{tag}: body background identical across surfaces (delta<= {args.delta})", d <= args.delta, f"max channel delta {d}")
                if all(v["card"] for v in vals):
                    d = max_delta([v["card"] for v in vals])
                    check(f"{tag}: card surface identical across surfaces (delta<= {args.delta})", d <= args.delta, f"max channel delta {d}")
                if all(v["text"] for v in vals):
                    d = max_delta([v["text"] for v in vals])
                    check(f"{tag}: text color identical across surfaces (delta<= {args.delta})", d <= args.delta, f"max channel delta {d}")
        browser.close()

    print(f"\n{checks} checks, {len(failures)} failed")
    for f in failures:
        print("FAIL:", f)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
