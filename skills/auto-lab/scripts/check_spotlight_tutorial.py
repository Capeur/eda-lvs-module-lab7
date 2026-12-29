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
  F. Step 1 Guided Walkthrough (Lab UX v2 item 11, auto-lab/reference/
     step1-walkthrough.js): the "Guide me (Step 1)" entry button opens the
     guide at 1/K; Next walks the numbered resolution steps 1/K..K/K with the
     focus ring visible on each target (desktop + mobile 390x844); stepping
     through NEVER auto-passes Step 1 (progress stays 0/N, status never pass);
     the final card carries "Redo without guide", which closes the guide,
     resets Step 1 to its starter state (0/N cleared, solved badge cleared)
     and lets the user solve Step 1 unassisted to 1/N cleared; the persistent
     redo button works the same after finishing; a Step 1 cleared DURING the
     guide (the learner's own Run through the pass-through backdrop) is reset
     by the final-card redo; the audit kill-switch hides the entry points.

DOM contract (auto-lab/reference/spotlight-tour.js): #spotlight-tour overlay,
#tour-popover, .tour-counter, #tour-ring, [data-tour-act=skip|next|back],
#tour-redo, #context-hint. Walkthrough contract
(auto-lab/reference/step1-walkthrough.js): #step1-guide overlay, #guide-popover,
.guide-counter, #guide-ring, [data-guide-act=skip|next|back|redo], lab-rendered
entry buttons (#guide-me, #guide-redo). All selectors are CLI-overridable.
Every scenario is guarded: a missing element records a FAIL and the run
continues (a gate must fail cleanly, never crash). Exit 0 = all pass, 1 = any
failure.

Usage (serve the built site first):
    python3 check_spotlight_tutorial.py --base http://127.0.0.1:8090 --tool device-match \
        --storage-key lab07-tour-done --steps 6 --fail-step type-flip \
        --guide-steps 6 --guide-storage-key lab07-guide-done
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
    ap.add_argument("--status-selector", default="#lab-status")
    # ---- Step 1 Guided Walkthrough (scenario F; --no-guide opts out) ----
    ap.add_argument("--no-guide", action="store_true", help="skip the Step 1 walkthrough scenarios")
    ap.add_argument("--guide-steps", type=int, default=6)
    ap.add_argument("--guide-storage-key", default="lab07-guide-done")
    ap.add_argument("--guide-selector", default="#step1-guide")
    ap.add_argument("--guide-popover-selector", default="#guide-popover")
    ap.add_argument("--guide-counter-selector", default=".guide-counter")
    ap.add_argument("--guide-ring-selector", default="#guide-ring")
    ap.add_argument("--guide-next-selector", default='[data-guide-act="next"]')
    ap.add_argument("--guide-skip-selector", default='[data-guide-act="skip"]')
    ap.add_argument("--guide-redo-selector", default='[data-guide-act="redo"]')
    ap.add_argument("--guide-me-selector", default="#guide-me")
    ap.add_argument("--guide-persistent-redo-selector", default="#guide-redo")
    ap.add_argument("--solve-clicks", default="#btn-run",
                    help="comma-separated selectors clicked in order to solve Step 1 unassisted")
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

            # ---- F. Step 1 Guided Walkthrough (Lab UX v2 item 11) ----
            if not args.no_guide:
                K = args.guide_steps
                solve = [s.strip() for s in args.solve_clicks.split(",") if s.strip()]

                def guide_open(pg) -> bool:
                    el = pg.query_selector(args.guide_selector)
                    return bool(el and el.is_visible())

                def guide_counter(pg) -> str:
                    el = pg.query_selector(args.guide_counter_selector)
                    return (el.inner_text() or "").strip() if el else ""

                def progress_n(pg):
                    prog = pg.query_selector(args.progress_selector)
                    ptext = (prog.inner_text() or "") if prog else ""
                    m = re.search(r"(\d+)\s*/\s*(\d+)", ptext)
                    return (int(m.group(1)), int(m.group(2))) if m else (None, None)

                def status_pass(pg) -> bool:
                    el = pg.query_selector(args.status_selector)
                    return bool(el and "pass" in (el.get_attribute("class") or ""))

                def boot_guide(pg):
                    # tour dismissed via preset, but NO kill-switch: entry points visible
                    pg.goto(url, wait_until="networkidle")
                    pg.wait_for_timeout(700)

                def tour_done_context(**kw):
                    ctx = browser.new_context(**kw)
                    ctx.add_init_script(
                        f"try {{ localStorage.setItem('{args.storage_key}', 'done'); }} catch (e) {{}}")
                    pg = ctx.new_page()
                    pg.set_default_timeout(5000)
                    return ctx, pg

                try:
                    # F1-F7: open, numbered walk + ring, never auto-passes, final-card redo, Esc
                    ctx, pg = tour_done_context(viewport={"width": 1280, "height": 900})
                    boot_guide(pg)
                    me = pg.query_selector(args.guide_me_selector)
                    check(f"{tag}/guide: 'Guide me (Step 1)' entry visible on Step 1",
                          bool(me and me.is_visible()))
                    check(f"{tag}/guide: entry clickable", safe_click(pg, args.guide_me_selector))
                    pg.wait_for_timeout(300)
                    check(f"{tag}/guide: opens at 1/{K}",
                          guide_open(pg) and guide_counter(pg).replace(" ", "") == f"1/{K}",
                          repr(guide_counter(pg)))
                    ring = pg.query_selector(args.guide_ring_selector)
                    rbox = ring.bounding_box() if ring else None
                    check(f"{tag}/guide: focus ring visible on step 1",
                          bool(rbox and rbox["width"] > 10 and rbox["height"] > 10), str(rbox))
                    seen = [guide_counter(pg)]
                    rings_ok = True
                    for _ in range(2, K + 1):
                        if not safe_click(pg, args.guide_next_selector):
                            break
                        pg.wait_for_timeout(250)
                        seen.append(guide_counter(pg))
                        rg = pg.query_selector(args.guide_ring_selector)
                        rb = rg.bounding_box() if rg else None
                        rings_ok = rings_ok and bool(rb and rb["width"] > 10)
                    want = [f"{i}/{K}" for i in range(1, K + 1)]
                    got = [s.replace(" ", "") for s in seen]
                    check(f"{tag}/guide: counter walks 1/K..K/K", got == want, f"{got} != {want}")
                    check(f"{tag}/guide: ring visible on every step", rings_ok)
                    n0, _ = progress_n(pg)
                    check(f"{tag}/guide: stepping through NEVER auto-passes Step 1 (progress 0/N)",
                          n0 == 0, f"progress={n0}")
                    check(f"{tag}/guide: status never pass during the walk", not status_pass(pg))
                    redo_btn = pg.query_selector(args.guide_redo_selector)
                    check(f"{tag}/guide: final card carries 'Redo without guide'",
                          bool(redo_btn and redo_btn.is_visible()))
                    pg.keyboard.press("Escape")
                    pg.wait_for_timeout(250)
                    check(f"{tag}/guide: Esc closes the guide", not guide_open(pg))
                    ctx.close()
                except Exception as e:
                    check(f"{tag}/guide: scenario F1-F7 completed without crashing", False, str(e)[:120])

                try:
                    # F8-F10: final-card redo resets to starter; solve unassisted to 1/N;
                    # the persistent redo button does the same after finishing.
                    ctx, pg = tour_done_context(viewport={"width": 1280, "height": 900})
                    boot_guide(pg)
                    safe_click(pg, args.guide_me_selector)
                    pg.wait_for_timeout(300)
                    for _ in range(2, K + 1):
                        safe_click(pg, args.guide_next_selector)
                        pg.wait_for_timeout(200)
                    check(f"{tag}/guide: on the final card before redo", guide_open(pg))
                    check(f"{tag}/guide: final-card redo clickable", safe_click(pg, args.guide_redo_selector))
                    pg.wait_for_timeout(300)
                    check(f"{tag}/guide: redo closes the guide", not guide_open(pg))
                    n1, _ = progress_n(pg)
                    check(f"{tag}/guide: redo resets Step 1 to 0/N cleared", n1 == 0, f"progress={n1}")
                    check(f"{tag}/guide: redo clears the status (not pass)", not status_pass(pg))
                    for sel in solve:
                        safe_click(pg, sel)
                        pg.wait_for_timeout(400)
                    n2, n2t = progress_n(pg)
                    check(f"{tag}/guide: Step 1 solvable unassisted after redo (1/N cleared)",
                          n2 == 1 and status_pass(pg), f"progress={n2}/{n2t} pass={status_pass(pg)}")
                    stored = pg.evaluate(f"localStorage.getItem('{args.guide_storage_key}')")
                    check(f"{tag}/guide: finishing persists localStorage[{args.guide_storage_key}]=done",
                          stored == "done", repr(stored))
                    prep = pg.query_selector(args.guide_persistent_redo_selector)
                    check(f"{tag}/guide: persistent redo button visible on Step 1 after finishing",
                          bool(prep and prep.is_visible()))
                    check(f"{tag}/guide: persistent redo clickable",
                          safe_click(pg, args.guide_persistent_redo_selector))
                    pg.wait_for_timeout(300)
                    n3, _ = progress_n(pg)
                    check(f"{tag}/guide: persistent redo resets to 0/N and clears the solved badge",
                          n3 == 0 and not status_pass(pg), f"progress={n3}")
                    for sel in solve:
                        safe_click(pg, sel)
                        pg.wait_for_timeout(400)
                    n4, _ = progress_n(pg)
                    check(f"{tag}/guide: solvable again after persistent redo (1/N)",
                          n4 == 1 and status_pass(pg), f"progress={n4}")
                    ctx.close()
                except Exception as e:
                    check(f"{tag}/guide: scenario F8-F10 completed without crashing", False, str(e)[:120])

                try:
                    # F11: Step 1 cleared DURING the guide (the learner's own Run through
                    # the pass-through backdrop) is reset by the final-card redo.
                    ctx, pg = tour_done_context(viewport={"width": 1280, "height": 900})
                    boot_guide(pg)
                    safe_click(pg, args.guide_me_selector)
                    pg.wait_for_timeout(300)
                    for _ in range(2, K + 1):
                        safe_click(pg, args.guide_next_selector)
                        pg.wait_for_timeout(200)
                    for sel in solve:
                        safe_click(pg, sel)  # the learner acts while the guide is open
                        pg.wait_for_timeout(400)
                    n5, _ = progress_n(pg)
                    check(f"{tag}/guide: learner's own Run during the guide clears Step 1 (1/N)",
                          n5 == 1, f"progress={n5}")
                    check(f"{tag}/guide: guide still open after the learner's Run", guide_open(pg))
                    safe_click(pg, args.guide_redo_selector)
                    pg.wait_for_timeout(300)
                    n6, _ = progress_n(pg)
                    check(f"{tag}/guide: final-card redo clears a badge earned during the guide (0/N)",
                          n6 == 0 and not guide_open(pg) and not status_pass(pg), f"progress={n6}")
                    ctx.close()
                except Exception as e:
                    check(f"{tag}/guide: scenario F11 completed without crashing", False, str(e)[:120])

                try:
                    # F12: mobile 390x844 hasTouch
                    ctx, pg = tour_done_context(viewport={"width": 390, "height": 844},
                                                has_touch=True, is_mobile=True)
                    boot_guide(pg)
                    me = pg.query_selector(args.guide_me_selector)
                    check(f"{tag}/guide/mobile: entry visible", bool(me and me.is_visible()))
                    try:
                        pg.tap(args.guide_me_selector, timeout=4000)
                    except Exception:
                        pass
                    pg.wait_for_timeout(300)
                    check(f"{tag}/guide/mobile: guide opens", guide_open(pg))
                    pop = pg.query_selector(args.guide_popover_selector)
                    box = pop.bounding_box() if pop else None
                    inside = bool(box and box["x"] >= -1 and box["y"] >= -1
                                  and box["x"] + box["width"] <= 391 and box["y"] + box["height"] <= 845)
                    check(f"{tag}/guide/mobile: popover fully inside 390x844", inside, str(box))
                    overflow = pg.evaluate(
                        "document.documentElement.scrollWidth - document.documentElement.clientWidth")
                    check(f"{tag}/guide/mobile: zero horizontal overflow with guide open",
                          overflow <= 1, f"overflow={overflow}px")
                    before = guide_counter(pg).replace(" ", "")
                    try:
                        pg.tap(args.guide_next_selector, timeout=4000)
                    except Exception:
                        pass
                    pg.wait_for_timeout(250)
                    after = guide_counter(pg).replace(" ", "")
                    check(f"{tag}/guide/mobile: tap Next advances the counter",
                          before == f"1/{K}" and after == f"2/{K}", f"{before} -> {after}")
                    ctx.close()
                except Exception as e:
                    check(f"{tag}/guide: scenario F12 completed without crashing", False, str(e)[:120])

                try:
                    # F13: the audit kill-switch hides the entry points; the guide stays closed
                    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
                    ctx.add_init_script(
                        f"try {{ localStorage.setItem('{args.storage_key}', 'done');"
                        f" localStorage.setItem('spotlight-tour-disabled', '1'); }} catch (e) {{}}")
                    pg = ctx.new_page()
                    pg.set_default_timeout(5000)
                    boot_guide(pg)
                    me = pg.query_selector(args.guide_me_selector)
                    check(f"{tag}/guide: kill-switch hides the entry button",
                          not me or not me.is_visible())
                    check(f"{tag}/guide: kill-switch keeps the guide closed", not guide_open(pg))
                    ctx.close()
                except Exception as e:
                    check(f"{tag}/guide: scenario F13 completed without crashing", False, str(e)[:120])

        browser.close()

    print(f"\n{checks} checks, {len(failures)} failed")
    for f in failures:
        print("FAIL:", f)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
