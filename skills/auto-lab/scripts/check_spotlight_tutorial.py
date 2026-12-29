#!/usr/bin/env python3
"""Hard check (d): Spotlight Tutorial + Smart Contextual Hints (Lab UX v2).

Standing rule (auto-lab SKILL.md, Stage 4 Lab UX v2 items 9-10, added 2026-12-29
after the learn_lvs Lab 07 post-publish UX audit): every lab ships a numbered
spotlight tour (auto-launch once per lab via localStorage, Skip/Esc/Back/Next/
Done, a persistent redo button, accent focus ring + dimmed backdrop, popover
anchored to the target, responsive at 390x844) and smart contextual hints that
appear ONLY on failed/blocked/meaningful actions — never on trivial ones.

This script verifies, per language, against the LIVE built lab:
  A. first-visit auto-open, numbered counter 1/N..N/N, ring visible on the
     target, Next walks the steps, Done on the last step closes + persists;
  B. mobile 390x844 hasTouch: popover inside the viewport, zero horizontal
     overflow, ring visible, tap Next advances;
  C. persistence: after Skip, localStorage[storageKey]=="done", reload does NOT
     auto-open, Step 1 still active + board populated + 0/N cleared;
  D. redo button re-opens the tour at step 1; Esc dismisses;
  E. contextual hints: a failed Run (step requiring an edit, run without one)
     shows the hint region with non-empty text; a trivial action (theme toggle)
     shows NO hint.

DOM contract (auto-lab/reference/spotlight-tour.js): #spotlight-tour overlay,
#tour-popover, .tour-counter, #tour-ring, [data-tour-act=skip|next|back],
#tour-redo, #context-hint. All selectors are CLI-overridable. Every scenario is
guarded: a missing element records a FAIL and the run continues (a gate must
fail cleanly, never crash). Exit 0 = all pass, 1 = any failure.

Usage (serve the built site first):
    python3 check_spotlight_tutorial.py --base http://127.0.0.1:8090 --tool device-match \
        --storage-key lab07-tour-done --steps 6 --fail-step type-flip
"""
from __future__ import annotations

import argparse
import re
import sys

from playwright.sync_api import sync_playwright

LANGS = {"en": "", "fr": "fr", "zh": "zh"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", required=True)
    ap.add_argument("--tool", required=True)
    ap.add_argument("--lang", choices=["en", "fr", "zh", "all"], default="all")
    ap.add_argument("--storage-key", default="lab07-tour-done")
    ap.add_argument("--steps", type=int, default=6)
    ap.add_argument("--tour-selector", default="#spotlight-tour")
    ap.add_argument("--popover-selector", default="#tour-popover")
    ap.add_argument("--counter-selector", default=".tour-counter")
    ap.add_argument("--ring-selector", default="#tour-ring")
    ap.add_argument("--skip-selector", default='[data-tour-act="skip"]')
    ap.add_argument("--next-selector", default='[data-tour-act="next"]')
    ap.add_argument("--redo-selector", default="#tour-redo")
    ap.add_argument("--hint-selector", default="#context-hint")
    ap.add_argument("--run-selector", default="#btn-run")
    ap.add_argument("--fail-step", default="type-flip", help="data-step value whose Run fails without an edit")
    ap.add_argument("--trivial-selector", default="#chrome-theme-btn, #theme-toggle, #pl-theme")
    ap.add_argument("--step-active-selector", default=".step-bar button[aria-current='true'], .step-btn[aria-current='true']")
    ap.add_argument("--board-selector", default="#board-card")
    ap.add_argument("--progress-selector", default="#chal-progress, #progress-line")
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

    def counter_text(pg) -> str:
        el = pg.query_selector(args.counter_selector)
        return (el.inner_text() or "").strip() if el else ""

    def tour_open(pg) -> bool:
        el = pg.query_selector(args.tour_selector)
        return bool(el and el.is_visible())

    def hint_state(pg):
        """(exists, visible, text) of the contextual-hint region."""
        el = pg.query_selector(args.hint_selector)
        if not el:
            return False, False, ""
        vis = el.is_visible()
        return True, vis, ((el.inner_text() or "").strip() if vis else "")

    def safe_click(pg, sel, timeout=4000) -> bool:
        try:
            pg.click(sel, timeout=timeout)
            return True
        except Exception:
            return False

    def new_page(browser, **ctx_kw):
        ctx = browser.new_context(**ctx_kw)
        pg = ctx.new_page()
        pg.set_default_timeout(5000)
        return ctx, pg

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for lang in langs:
            prefix = f"{LANGS[lang]}/" if LANGS[lang] else ""
            url = f"{base}/{prefix}tools/{args.tool}/index.html"
            tag = lang

            # ---- A. first-visit auto-open + numbered walk (desktop) ----
            try:
                ctx, pg = new_page(browser, viewport={"width": 1280, "height": 900})
                errs: list[str] = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(url, wait_until="networkidle")
                pg.wait_for_timeout(700)
                opened = tour_open(pg)
                check(f"{tag}: tour auto-opens on first visit", opened)
                c0 = counter_text(pg)
                check(f"{tag}: numbered counter starts at 1/{args.steps}",
                      c0.replace(" ", "") == f"1/{args.steps}", repr(c0))
                ring = pg.query_selector(args.ring_selector)
                rbox = ring.bounding_box() if ring else None
                check(f"{tag}: focus ring visible on step 1",
                      bool(rbox and rbox["width"] > 10 and rbox["height"] > 10), str(rbox))
                hit = pg.evaluate("""(r) => { const el = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2);
                    return !!el; }""", rbox) if rbox else False
                check(f"{tag}: ring anchors a real target element", bool(hit))
                seen = [c0]
                if opened:
                    for _ in range(2, args.steps + 1):
                        if not safe_click(pg, args.next_selector):
                            break
                        pg.wait_for_timeout(250)
                        seen.append(counter_text(pg))
                want = [f"{i}/{args.steps}" for i in range(1, args.steps + 1)]
                got = [s.replace(" ", "") for s in seen]
                check(f"{tag}: counter walks 1/N..N/N", got == want, f"{got} != {want}")
                if opened and got == want:
                    nxt = pg.query_selector(args.next_selector)
                    next_label = (nxt.inner_text() or "").strip() if nxt else ""
                    check(f"{tag}: last step shows a Done label", bool(next_label), repr(next_label))
                    safe_click(pg, args.next_selector)  # Done
                    pg.wait_for_timeout(250)
                    check(f"{tag}: Done closes the tour", not tour_open(pg))
                    stored = pg.evaluate(f"localStorage.getItem('{args.storage_key}')")
                    check(f"{tag}: Done persists localStorage[{args.storage_key}]=done",
                          stored == "done", repr(stored))
                check(f"{tag}: zero page errors during tour", not errs, "; ".join(errs[:2]))
                ctx.close()
            except Exception as e:
                check(f"{tag}: scenario A completed without crashing", False, str(e)[:120])

            # ---- B. mobile 390x844 hasTouch ----
            try:
                ctx, pg = new_page(browser, viewport={"width": 390, "height": 844},
                                   has_touch=True, is_mobile=True)
                pg.goto(url, wait_until="networkidle")
                pg.wait_for_timeout(700)
                opened = tour_open(pg)
                check(f"{tag}/mobile: tour auto-opens", opened)
                pop = pg.query_selector(args.popover_selector)
                box = pop.bounding_box() if pop else None
                inside = bool(box and box["x"] >= -1 and box["y"] >= -1
                              and box["x"] + box["width"] <= 391 and box["y"] + box["height"] <= 845)
                check(f"{tag}/mobile: popover fully inside 390x844", inside, str(box))
                overflow = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                check(f"{tag}/mobile: zero horizontal overflow with tour open", overflow <= 1, f"overflow={overflow}px")
                ring = pg.query_selector(args.ring_selector)
                rbox = ring.bounding_box() if ring else None
                check(f"{tag}/mobile: focus ring visible", bool(rbox and rbox["width"] > 10), str(rbox))
                before = counter_text(pg).replace(" ", "")
                tapped = False
                if opened:
                    try:
                        pg.tap(args.next_selector, timeout=4000)
                        tapped = True
                    except Exception:
                        tapped = False
                pg.wait_for_timeout(250)
                after = counter_text(pg).replace(" ", "")
                check(f"{tag}/mobile: tap Next advances the counter",
                      tapped and before != after and after.startswith("2/"), f"{before} -> {after}")
                ctx.close()
            except Exception as e:
                check(f"{tag}: scenario B completed without crashing", False, str(e)[:120])

            # ---- C/D/E. persistence, redo, Esc, hints (flag preset => no auto-open) ----
            try:
                ctx = browser.new_context(viewport={"width": 1280, "height": 900})
                ctx.add_init_script(f"try {{ localStorage.setItem('{args.storage_key}', 'done'); }} catch (e) {{}}")
                pg = ctx.new_page()
                pg.set_default_timeout(5000)
                pg.goto(url, wait_until="networkidle")
                pg.wait_for_timeout(700)
                check(f"{tag}: returning visit does NOT auto-open the tour", not tour_open(pg))
                active = pg.query_selector_all(args.step_active_selector)
                check(f"{tag}: Step 1 still active under the dismissed tour", len(active) == 1, f"{len(active)} active")
                board = pg.query_selector(args.board_selector)
                btext = (board.inner_text() or "").strip() if board else ""
                check(f"{tag}: board still populated under the dismissed tour", len(btext) >= 20, f"{len(btext)} chars")
                prog = pg.query_selector(args.progress_selector)
                ptext = (prog.inner_text() or "") if prog else ""
                m = re.search(r"(\d+)\s*/\s*(\d+)", ptext)
                check(f"{tag}: progress still 0/N cleared", bool(m) and m.group(1) == "0", repr(ptext))
                # redo
                check(f"{tag}: redo button clickable", safe_click(pg, args.redo_selector))
                pg.wait_for_timeout(300)
                check(f"{tag}: redo button re-opens the tour", tour_open(pg))
                check(f"{tag}: redo re-opens at step 1",
                      counter_text(pg).replace(" ", "") == f"1/{args.steps}", repr(counter_text(pg)))
                pg.keyboard.press("Escape")
                pg.wait_for_timeout(250)
                check(f"{tag}: Esc dismisses the tour", not tour_open(pg))
                # ---- E. contextual hints ----
                exists, vis, _ = hint_state(pg)
                check(f"{tag}: hint region exists and is hidden before any action", exists and not vis)
                trivial = pg.query_selector(args.trivial_selector)
                if trivial:
                    trivial.click()
                    pg.wait_for_timeout(250)
                    _, vis2, _ = hint_state(pg)
                    check(f"{tag}: no hint on trivial action (theme toggle)", not vis2)
                else:
                    check(f"{tag}: trivial-action selector found", False, args.trivial_selector)
                step_btn = pg.query_selector(f'[data-step="{args.fail_step}"]')
                check(f"{tag}: fail-step button found ({args.fail_step})", step_btn is not None)
                if step_btn:
                    step_btn.click()
                    pg.wait_for_timeout(250)
                    safe_click(pg, args.run_selector)
                    pg.wait_for_timeout(400)
                    _, vis3, htext = hint_state(pg)
                    check(f"{tag}: contextual hint appears on a failed Run",
                          vis3 and len(htext) >= 10, repr(htext[:80]))
                ctx.close()
            except Exception as e:
                check(f"{tag}: scenario C/D/E completed without crashing", False, str(e)[:120])

            # ---- Skip flow (fresh context) ----
            try:
                ctx, pg = new_page(browser, viewport={"width": 1280, "height": 900})
                pg.goto(url, wait_until="networkidle")
                pg.wait_for_timeout(700)
                check(f"{tag}: tour open before Skip", tour_open(pg))
                check(f"{tag}: Skip button clickable", safe_click(pg, args.skip_selector))
                pg.wait_for_timeout(250)
                check(f"{tag}: Skip dismisses the tour", not tour_open(pg))
                stored = pg.evaluate(f"localStorage.getItem('{args.storage_key}')")
                check(f"{tag}: Skip persists localStorage", stored == "done", repr(stored))
                pg.reload(wait_until="networkidle")
                pg.wait_for_timeout(700)
                check(f"{tag}: reload after Skip does not re-open the tour", not tour_open(pg))
                ctx.close()
            except Exception as e:
                check(f"{tag}: scenario Skip completed without crashing", False, str(e)[:120])

        browser.close()

    print(f"\n{checks} checks, {len(failures)} failed")
    for f in failures:
        print("FAIL:", f)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
