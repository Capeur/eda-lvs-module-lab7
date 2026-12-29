#!/usr/bin/env python3
"""Hard check (b): non-empty initial lab state (no empty-on-load placeholder).

Standing rule (auto-lab SKILL.md, "Stage 5/6 hard checks", added 2026-12-28 after the
learn_lvs Lab 07 empty-on-load audit): on initial page load, BEFORE any click, the lab
must (1) have its first step active (UX v2: Step 1 auto-loads), (2) render the primary
interactive board POPULATED (device cards / shapes / cells — never an empty
"pick a challenge step first" placeholder), and (3) still show 0/N cleared (auto-loading
the step must never auto-pass the challenge).

Usage (serve the built site first, e.g. lesson-animator/scripts/serve.py docs 8090):
    python3 check_lab_initial_state.py --base http://127.0.0.1:8090 --tool device-match [--lang all]

Selectors are CLI-overridable so any lab can wire the check (defaults match the UX v2
step-bar + board-card pattern). Exit 0 = all pass, 1 = any failure.
"""
from __future__ import annotations

import argparse
import re
import sys

from playwright.sync_api import sync_playwright

LANGS = {"en": "", "fr": "fr", "zh": "zh"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default="http://127.0.0.1:8090")
    ap.add_argument("--tool", required=True, help="lab tool dir name under docs/<lang>/tools/")
    ap.add_argument("--lang", choices=["en", "fr", "zh", "all"], default="all")
    ap.add_argument("--step-selector", default=".step-bar button, .step-btn, [data-step]")
    ap.add_argument("--board-selector", default="#board-card, #board, .board, .stage")
    ap.add_argument("--progress-selector", default="#chal-progress, .chal-progress, #progress-line")
    ap.add_argument("--card-selector", default=".dev-card, .device-card, [data-device], [data-device-id]")
    ap.add_argument("--placeholder-pattern", default=r"pick a challenge|choose a step|select a step|pick one")
    ap.add_argument("--min-cards", type=int, default=1)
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
            url = f"{base}/{prefix}tools/{args.tool}/index.html"
            page = browser.new_page(viewport={"width": 1360, "height": 1000})
            page.add_init_script("try { localStorage.setItem('spotlight-tour-disabled', '1'); } catch (e) {}")
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url, wait_until="networkidle")
            page.wait_for_timeout(600)  # let the module script render

            # (1) first step active on load, no clicks
            steps = page.query_selector_all(args.step_selector)
            check(f"{lang}: step bar renders steps", len(steps) >= 1, f"selector {args.step_selector!r} matched {len(steps)}")
            # filter in Python: appending [aria-current] to a comma-separated selector list would only
            # constrain the LAST branch, so never compose selectors that way
            current = [s for s in steps if (s.get_attribute("aria-current") or "") == "true"]
            check(f"{lang}: a step is active on load (Step 1 auto-loads)", len(current) == 1,
                  f"{len(current)} steps with aria-current=true out of {len(steps)}")

            # (2) board populated on load
            board = page.query_selector(args.board_selector)
            check(f"{lang}: board container exists", board is not None, f"selector {args.board_selector!r}")
            if board is not None:
                text = (board.inner_text() or "").strip()
                check(f"{lang}: board renders text content on load", len(text) >= 20, f"only {len(text)} chars: {text[:60]!r}")
                cards = board.query_selector_all(args.card_selector)
                buttons = board.query_selector_all("button")
                check(f"{lang}: board renders populated cards on load (>= {args.min_cards})",
                      len(cards) >= args.min_cards or len(buttons) >= args.min_cards,
                      f"cards={len(cards)} buttons={len(buttons)}")
                ph = re.compile(args.placeholder_pattern, re.I)
                check(f"{lang}: no empty placeholder on load", not ph.search(text), f"placeholder text found: {text[:80]!r}")

            # (3) still 0/N cleared on load (auto-load must never auto-pass)
            prog = page.query_selector(args.progress_selector)
            if prog is not None:
                ptext = (prog.inner_text() or "").strip()
                m = re.search(r"(\d+)\s*/\s*(\d+)", ptext)
                check(f"{lang}: progress shows 0/N cleared on load", bool(m) and m.group(1) == "0",
                      f"progress text: {ptext!r}")
            else:
                check(f"{lang}: progress indicator exists", False, f"selector {args.progress_selector!r}")

            check(f"{lang}: zero page errors on load", not errors, "; ".join(errors[:2]))
            page.close()
        browser.close()

    print(f"\n{checks} checks, {len(failures)} failed")
    for f in failures:
        print("FAIL:", f)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
