#!/usr/bin/env python3
"""Browser test of the BUILT site's lab (device match, Lab 07, Dark Silicon Lab UX v2), in English, French and Chinese.

It is the course's own platform/tools/device-match/tests/test_lab_playwright.py (same learner actions, same cases:
every one of the 5 progressive challenges passes when solved with the real controls, and never on page load, from a
step click, from Reset, from a sandbox preset or from the study reveal; the script's numbers 2/0, 1/1 with the layout
type recorded, 3/1 in code-point order with A0 first, 4/0, 0/0, clean errors naming X9 / mn9) run against docs/,
docs/fr/ and docs/zh/. The actions use element ids, so they are identical in all three languages; the per-language
text (the PASS word, the widget labels, the words that must NOT be left over from the other languages) is read from
the built lab's own trilingual strings module via node, so the test clicks exactly what device-match-strings.js declares.

UX v2 additions (this suite gates them):
  - on initial load (no clicks) step 1 is ACTIVE (aria-current on the first step button), the board renders
    populated device cards + live counters + binding arrows + verdict badges, and progress shows 0/N cleared;
  - the board's direct-manipulation interactions work and are scoreable by the checker: type-badge flip,
    bind/unbind via card clicks, via pointer drag, and via keyboard;
  - WCAG >= 4.5:1 contrast probes (fg vs effective bg) on primary buttons, status badges (pass AND fail),
    counters, type badges, verdict badges and rule-deck badges in BOTH themes.
Per language it also checks the pedagogy widgets as pure views of the model: the pair-verdict walk stepper
(incl. its clean-error view), the verdict trace table, the verdict list and the R1-R6 rule deck — content checked
against the model's own pure view functions, and widget interactions proven not to touch the challenge state; the
rendered ban scans (no upstream stage-button label, no Lab 08+/Lab 06 term); the Light/Dark theme toggle (persisted
in localStorage["site-theme"]); and zero console/page/request errors on every load.

    python3 ~/.vibe/skills/lesson-animator/scripts/serve.py docs 8090      # from this repo's root, in another shell
    python3 tools/test_lab_site.py [--base http://127.0.0.1:8090] [--lang en|fr|zh|all] [--docs docs]

Lab-src direct mode (pre-build smoke, no site chrome): serve lab-src/ statically and run
    python3 tools/test_lab_site.py --docs lab-src --lab-url "index.html?lang={lang}" --base http://127.0.0.1:PORT
(the node meta import then reads lab-src/device-match-lab-model.js + device-match-strings.js; the build-time
chrome/data-lang assertions are skipped because build_site.py injects those).

Lab UX v2 (spotlight tour + contextual hints, lab-src/spotlight-tour.js): every PRE-EXISTING
test context presets localStorage["lab07-tour-done"]="done" via new_lab_context() (add_init_script)
so the auto-opening tour backdrop never intercepts its clicks; run_spotlight_tests() then verifies
the tour and the hints in FRESH contexts (no preset): first-visit auto-open, the 1/6..6/6 counter
walk, ring + popover-inside-viewport + zero h-overflow on every step at 1280x900 and 390x844
hasTouch, Skip/Done/Esc persistence, #tour-redo, the failed-run hint acceptance flow
(type-flip + Run with no edit), no hint on trivial actions, WCAG contrast of the new surfaces in
both themes, and the tour's purity (0/N progress + Step 1 active + untouched state underneath).

Needs: pip install playwright && python3 -m playwright install chromium, and node (to read the model + strings).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--base", default="http://127.0.0.1:8090")
ap.add_argument("--lang", choices=["en", "fr", "zh", "all"], default="all")
ap.add_argument("--docs", default=HERE / "docs", type=Path)
ap.add_argument("--lab-url", default=None,
                help="lab page path template with {prefix} and {lang} (default '{prefix}tools/device-match/index.html')")
ap.add_argument("--headed", action="store_true")
args = ap.parse_args()
BASE = args.base.rstrip("/")
DOCS = args.docs.resolve()
TOOL = DOCS / "tools/device-match"
BUILT = TOOL.is_dir()  # built docs/ layout (site chrome injected) vs lab-src direct mode
TOL = TOOL if BUILT else DOCS
MODEL = TOL / "device-match-lab-model.js"
STRINGS = TOL / "device-match-strings.js"
LAB_URL = args.lab_url or "{prefix}tools/device-match/index.html"

BANNED_BUTTON_LABELS = {"Schematic", "Recognize", "Extract", "Layout", "Binding", "Match", "Compare", "Engine"}
BANNED_TERMS = [
    "net_mismatch", "pin_missing", "device_type", "matchedNets", "matched_nets",
    "matchedNetCount", "matched_net_count", "lvsCompare", "lvsEngine", "lvs_compare", "lvs_engine",
    "pinBinding", "pin_binding",
]

# Lab UX v2 spotlight tour (lab-src/spotlight-tour.js): storage key + step count, shared by
# the context helper below and the new spotlight tests (run_spotlight_tests).
TOUR_STORAGE_KEY = "lab07-tour-done"
TOUR_STEPS = 6
# Lab UX v2 item 11: Step 1 Guided Walkthrough (lab-src/step1-walkthrough.js).
GUIDE_STORAGE_KEY = "lab07-guide-done"


def new_lab_context(b, **kwargs):
    """Context for every PRE-EXISTING test: preset localStorage["lab07-tour-done"]="done"
    via add_init_script so the first-visit auto-opening tour backdrop never intercepts
    the test's clicks (the init script re-runs on every reload inside the context).
    The new spotlight tests create fresh contexts WITHOUT this preset on purpose."""
    ctx = b.new_context(**kwargs)
    ctx.add_init_script(f"try {{ localStorage.setItem('{TOUR_STORAGE_KEY}', 'done'); }} catch (e) {{}}")
    return ctx


results: list[tuple[str, bool, str]] = []


def record(name: str, ok: bool, detail: str = ""):
    results.append((name, bool(ok), detail))


def lab_meta() -> dict:
    code = (
        "const M = await import(process.argv[1]);"
        "const S = await import(process.argv[2]);"
        "console.log(JSON.stringify({ids: M.CHALLENGE_IDS, meta: M.CHALLENGES.map(c=>({id:c.id,level:c.level,instance:c.instance})), "
        "strings: S.STRINGS}));"
    )
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", code, MODEL.as_uri(), STRINGS.as_uri()],
        capture_output=True, text=True, timeout=60,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"node meta failed: {proc.stderr[:1000]}")
    return json.loads(proc.stdout)


CONTRAST_JS = """
([sel]) => {
  const el = document.querySelector(sel);
  if (!el) return null;
  const parse = (c) => {
    const m = String(c).match(/rgba?\\(([^)]+)\\)/);
    if (!m) return null;
    const p = m[1].split(',').map((x) => parseFloat(x));
    return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
  };
  const lum = (c) => {
    const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
  };
  const blend = (fg, bg) => ({
    r: fg.r * fg.a + bg.r * (1 - fg.a), g: fg.g * fg.a + bg.g * (1 - fg.a),
    b: fg.b * fg.a + bg.b * (1 - fg.a), a: 1,
  });
  let fg = parse(getComputedStyle(el).color);
  let node = el, bg = null, bgNode = null;
  while (node) {
    const c = parse(getComputedStyle(node).backgroundColor);
    if (c && c.a > 0) { bg = c; bgNode = node; break; }
    node = node.parentElement;
  }
  if (!bg) { bg = { r: 255, g: 255, b: 255, a: 1 }; bgNode = document.body; }
  if (fg.a < 1) fg = blend(fg, bg);
  if (bg.a < 1) bg = blend(bg, { r: 255, g: 255, b: 255, a: 1 });
  const l1 = lum(fg), l2 = lum(bg);
  const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  return { ratio, fg: getComputedStyle(el).color, bg: getComputedStyle(bgNode).backgroundColor };
}
"""


def make_probe(pg, tag: str):
    """WCAG >= 4.5:1 contrast probe (fg vs effective bg) on one selector; records the result."""
    def probe(sel: str, name: str):
        r = pg.evaluate(CONTRAST_JS, [sel])
        ok = r is not None and r["ratio"] >= 4.5
        record(f"{tag} contrast>=4.5 {name} ({sel})", ok,
               "" if not r else f'{r["ratio"]:.2f}:1 fg={r["fg"]} bg={r["bg"]}')
    return probe


def run_lang(b, lang: str, prefix: str, meta: dict) -> None:
    IDS = meta["ids"]
    TOTAL = len(IDS)
    ST = meta["strings"][lang]
    url = f"{BASE}/{LAB_URL.format(prefix=prefix, lang=lang)}"
    tag = f"[{lang}]"
    ctx = new_lab_context(b, viewport={"width": 1400, "height": 3000})
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("console", lambda m: errors.append(f"console: {m.text}") if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    # net::ERR_ABORTED on navigation/reload is a benign media/request abort (see auto-lab Gate 5)
    pg.on("requestfailed", lambda r: errors.append(f"requestfailed: {r.url}")
          if "ERR_ABORTED" not in str(r.failure) else None)
    pg.on("response", lambda r: errors.append(f"HTTP {r.status}: {r.url}") if r.status >= 400 else None)
    pg.goto(url, wait_until="load")
    pg.add_style_tag(content="html{scroll-behavior:auto!important}")
    pg.wait_for_function("() => window.__labReady === true", timeout=15000)
    record(f"{tag} page boots without a boot error", pg.evaluate("() => !window.__labError"),
           str(pg.evaluate("() => window.__labError || ''")))
    if BUILT:
        record(f"{tag} html data-lang is {lang!r}", pg.get_attribute("html", "data-lang") == lang,
               str(pg.get_attribute("html", "data-lang")))

    # ---------- helpers ----------
    def status_text() -> str:
        return pg.inner_text("#lab-status")

    def state() -> dict:
        return pg.evaluate("() => window.__lab.state()")

    def progress_text() -> str:
        return pg.inner_text("#chal-progress")

    def fmt_progress(n: int) -> str:
        return ST["steps"]["progress"].format(n=n, total=TOTAL)

    def click_step(cid: str):
        pg.click(f'[data-step="{cid}"]')

    def click_run():
        pg.click("#btn-run")

    def flip(side: str, dev: str):
        pg.click(f'[data-flip="{side}:{dev}"]')

    def remove_pair(lid: str):
        pg.click(f'[data-remove="{lid}"]')

    def set_pair(l: str, s: str):
        pg.fill("#pair-layout", l)
        pg.fill("#pair-schematic", s)
        pg.click("#btn-setpair")

    def click_card(side: str, dev: str):
        # click the card body (bottom-left = pins area, never the type badge)
        box = pg.locator(f'[data-dev="{side}:{dev}"]').bounding_box()
        pg.mouse.click(box["x"] + 12, box["y"] + box["height"] - 10)

    def drag_card(side_from: str, dev_from: str, side_to: str, dev_to: str):
        b1 = pg.locator(f'[data-dev="{side_from}:{dev_from}"]').bounding_box()
        b2 = pg.locator(f'[data-dev="{side_to}:{dev_to}"]').bounding_box()
        pg.mouse.move(b1["x"] + 12, b1["y"] + b1["height"] - 10)
        pg.mouse.down()
        pg.mouse.move(b2["x"] + b2["width"] / 2, b2["y"] + b2["height"] / 2, steps=8)
        pg.mouse.up()

    def binding() -> dict:
        return state()["data"]["binding"]["devices"]

    def is_pass() -> bool:
        return status_text() == ST["status"]["pass"]

    probe = make_probe(pg, tag)

    # ---------- 0. page structure + INITIAL LOAD (UX v2: step 1 auto-loads, board populated, 0/N) ----------
    steps = pg.eval_on_selector_all("#step-bar [data-step]", "els => els.map(e => e.dataset.step)")
    record(f"{tag} page has the {TOTAL} model challenges on the step bar", steps == IDS, f"steps={steps}")
    record(f"{tag} initial load: step 1 is active (aria-current on the first step button)",
           pg.get_attribute(f'[data-step="{IDS[0]}"]', "aria-current") == "true"
           and pg.eval_on_selector_all("#step-bar [aria-current='true']", "els => els.length") == 1,
           str(pg.get_attribute(f'[data-step="{IDS[0]}"]', "aria-current")))
    record(f"{tag} initial load: Run is enabled (a challenge is active)",
           pg.eval_on_selector("#btn-run", "e => e.disabled") is False)
    record(f"{tag} initial load: progress shows 0/{TOTAL} cleared", progress_text() == fmt_progress(0), progress_text())
    record(f"{tag} initial load: status is idle, not the pick-a-step placeholder",
           status_text() == ST["status"]["idle"] and status_text() != ST["status"]["noChallenge"], status_text())
    record(f"{tag} initial load: goal line shows the step-1 goal, not the idle prompt",
           ST["idlePrompt"] not in pg.inner_text("#goal-line") and len(pg.inner_text("#goal-line").strip()) > 0)
    record(f"{tag} initial load: board hint rendered", len(pg.inner_text("#board-hint").strip()) > 0)
    st = state()
    record(f"{tag} initial load: state is clean (step 1 active, no userActed / runFresh / cleared)",
           st["challengeId"] == IDS[0] and st["userActed"] is False and st["runFresh"] is False
           and st["edited"] is False and st["cleared"] == {} and st["status"] == "idle",
           json.dumps({k: st[k] for k in ("challengeId", "userActed", "runFresh", "edited", "status")}))
    # board populated: device cards + counters + arrows + verdict badges + chips, all model-derived
    inst = pg.evaluate("() => window.__lab.instances()")
    inst0 = meta["meta"][0]["instance"]
    devs0 = inst[inst0]
    n_cards = len(devs0["schematic"]["devices"]) + len(devs0["layout"]["devices"])
    n_bound = len(devs0["binding"]["devices"])
    cards = pg.eval_on_selector_all(
        "#match-board [data-dev]",
        "els => els.map(e => ({side: e.dataset.side, id: e.dataset.id, "
        "idtxt: e.querySelector('.dev-id').textContent, "
        "badge: e.querySelector('.type-badge').textContent, "
        "pins: e.querySelector('.dev-pins').textContent}))")
    record(f"{tag} initial load: board renders all {n_cards} device cards (schematic left, layout right)",
           len(cards) == n_cards
           and sum(1 for c in cards if c["side"] == "schematic") == len(devs0["schematic"]["devices"])
           and sum(1 for c in cards if c["side"] == "layout") == len(devs0["layout"]["devices"]),
           json.dumps(cards)[:300])
    record(f"{tag} initial load: every card carries id + type badge (nmos/pmos) + pin->net labels",
           all(c["idtxt"] and c["badge"] in ("nmos", "pmos") and c["pins"] for c in cards), json.dumps(cards)[:300])
    live = pg.evaluate("() => { const M = window.__lab.model; const r = M.matchDevices(window.__lab.state().data);"
                       " return { c: r.count, x: r.mismatchCount }; }")
    record(f"{tag} initial load: counters rendered and equal the model's live computation",
           pg.inner_text("#counter-matched") == str(live["c"]) and pg.inner_text("#counter-mismatches") == str(live["x"]),
           f'counters={pg.inner_text("#counter-matched")}/{pg.inner_text("#counter-mismatches")} live={live}')
    record(f"{tag} initial load: one verdict badge + one curved arrow per bound pair",
           pg.locator("#board-overlay .verdict-badge").count() == n_bound
           and pg.locator("#board-arrows path").count() == 2 * n_bound,
           f'badges={pg.locator("#board-overlay .verdict-badge").count()} paths={pg.locator("#board-arrows path").count()}')
    record(f"{tag} initial load: binding chips rendered for every bound pair",
           pg.locator("#binding-rows .pair-chip").count() == n_bound)
    if BUILT:
        record(f"{tag} the site chrome carries the EN | FR | 中文 pill",
               pg.locator(".site-chrome .langs a").count() == 3)

    # ---------- 1. anti-gaming: step click / Reset never pass ----------
    for cid in IDS:
        click_step(cid)
        st = state()
        record(f"{tag} step-click-no-pass:{cid}",
               status_text() == ST["status"]["idle"] and st["runFresh"] is False
               and st["userActed"] is False and st["edited"] is False,
               f'status="{status_text()}"')
        pg.click("#btn-reset")
        st = state()
        record(f"{tag} reset-no-pass:{cid}",
               status_text() == ST["status"]["idle"] and st["runFresh"] is False
               and st["userActed"] is False,
               f'status="{status_text()}"')

    # ---------- 2. anti-gaming: sandbox preset + study reveal never pass ----------
    for cid in IDS:
        click_step(cid)
        pg.click("#btn-sandbox")  # enter sandbox (resets state)
        pg.select_option("#preset-select", "sort_order")
        pg.click("#btn-preset")
        click_run()
        record(f"{tag} sandbox-preset-run-no-pass:{cid}",
               status_text() == ST["status"]["sandbox"], f'status="{status_text()}"')
        pg.click("#btn-reveal")
        click_run()
        record(f"{tag} sandbox-reveal-run-no-pass:{cid}",
               status_text() == ST["status"]["sandbox"], f'status="{status_text()}"')
        st = state()
        record(f"{tag} reveal-taints-state:{cid}",
               st["revealed"] is True and status_text() == ST["status"]["sandbox"],
               f'revealed={st["revealed"]} status="{status_text()}"')
        pg.click("#btn-sandbox")  # exit sandbox (resets state)
        st = state()
        record(f"{tag} sandbox-exit-resets:{cid}",
               status_text() == ST["status"]["idle"] and st["runFresh"] is False
               and st["revealed"] is False and st["sandbox"] is False,
               f'status="{status_text()}"')

    # ---------- 3. board interactions (UX v2 direct manipulation) work and are scoreable ----------
    # (b1) type-badge flip on the board: live counters + verdict badge update, and the run scores it
    click_step("type-flip")
    before = pg.inner_text('[data-flip="layout:X1"]')
    flip("layout", "X1")
    after_flip = pg.inner_text('[data-flip="layout:X1"]')
    st = state()
    record(f"{tag} board: type-badge click flips nmos<->pmos on the card and in the model",
           before == "pmos" and after_flip == "nmos"
           and [d for d in st["data"]["layout"]["devices"] if d["id"] == "X1"][0]["type"] == "nmos",
           f"{before} -> {after_flip}")
    record(f"{tag} board: live counters + verdict badge react to the flip (1 mismatch)",
           pg.inner_text("#counter-mismatches") == "1"
           and pg.locator("#board-overlay .verdict-badge.bad").count() >= 1,
           f'counters={pg.inner_text("#counter-matched")}/{pg.inner_text("#counter-mismatches")}')
    click_run()
    st = state()
    record(f"{tag} board: badge flip is scoreable (type-flip layout variant passes)",
           is_pass() and st["runResult"]["mismatches"][0] == {"layout": "X1", "schematic": "mp1", "type": "nmos", "ok": False},
           json.dumps(st["runResult"])[:200])
    click_step("type-flip")
    flip("schematic", "mp1")
    click_run()
    st = state()
    record(f"{tag} board: schematic badge flip is scoreable (entry records the layout type pmos)",
           is_pass() and st["runResult"]["mismatches"][0] == {"layout": "X1", "schematic": "mp1", "type": "pmos", "ok": False},
           json.dumps(st["runResult"])[:200])

    # (b2) bind/unbind via card clicks, scoreable by the checker
    click_step("edge-cases")
    click_card("layout", "X2")
    record(f"{tag} board: clicking a layout card selects it (aria-pressed + UI selection)",
           pg.get_attribute('[data-dev="layout:X2"]', "aria-pressed") == "true"
           and pg.evaluate("() => window.__lab.ui.selectedLayout") == "X2")
    click_card("schematic", "mn2")
    record(f"{tag} board: layout-card then schematic-card click unbinds the pair",
           "X2" not in binding() and pg.locator("#binding-rows .pair-chip").count() == 2,
           json.dumps(binding()))
    record(f"{tag} board: live counters follow the unbind (2/0)",
           pg.inner_text("#counter-matched") == "2" and pg.inner_text("#counter-mismatches") == "0")
    click_run()
    st = state()
    record(f"{tag} board: card-click unbind is scoreable (edge-cases unbound variant passes)",
           is_pass() and st["runResult"]["count"] == 2 and st["runResult"]["mismatchCount"] == 0, status_text())
    click_card("layout", "X2")
    click_card("schematic", "mn2")
    record(f"{tag} board: card clicks re-bind the pair", binding().get("X2") == "mn2", json.dumps(binding()))
    click_card("schematic", "mn2")  # bound schematic card selects its layout partner
    record(f"{tag} board: clicking a bound schematic card selects its layout partner",
           pg.evaluate("() => window.__lab.ui.selectedLayout") == "X2")
    click_card("schematic", "mn2")  # ... and clicking it again unbinds
    record(f"{tag} board: second click on the bound schematic card unbinds", "X2" not in binding(), json.dumps(binding()))

    # (b3) pointer drag bind/unbind
    click_step("edge-cases")
    drag_card("layout", "X2", "schematic", "mn2")
    record(f"{tag} board: dragging a layout card onto its schematic card unbinds the pair",
           "X2" not in binding(), json.dumps(binding()))
    drag_card("layout", "X2", "schematic", "mn2")
    record(f"{tag} board: dragging again re-binds the pair", binding().get("X2") == "mn2", json.dumps(binding()))

    # (b4) sub-threshold press is a tap (selection), not an edit
    click_step("edge-cases")
    box = pg.locator('[data-dev="layout:X0"]').bounding_box()
    pg.mouse.move(box["x"] + 12, box["y"] + box["height"] - 10)
    pg.mouse.down()
    pg.mouse.move(box["x"] + 15, box["y"] + box["height"] - 10, steps=2)
    pg.mouse.up()
    record(f"{tag} board: sub-threshold press is a no-op edit (tap selects, binding unchanged)",
           binding().get("X0") == "mn1" and pg.evaluate("() => window.__lab.ui.selectedLayout") == "X0",
           json.dumps(binding()))

    # (b5) keyboard: Enter on focused cards binds/unbinds
    click_step("edge-cases")
    pg.focus('[data-dev="layout:X2"]')
    pg.keyboard.press("Enter")
    record(f"{tag} board: keyboard Enter on a layout card selects it",
           pg.evaluate("() => window.__lab.ui.selectedLayout") == "X2")
    pg.focus('[data-dev="schematic:mn2"]')
    pg.keyboard.press("Enter")
    record(f"{tag} board: keyboard Enter on the schematic card unbinds the pair", "X2" not in binding(), json.dumps(binding()))

    # ---------- 4. positives via real DOM actions (the 5 challenges) ----------
    click_step(IDS[0])
    pre_cleared = len(state()["cleared"])  # earlier sections may already have cleared some steps
    click_run()
    st = state()
    record(f"{tag} positive:warm-up (run the given table)", is_pass() and st["runResult"]["count"] == 2
           and st["runResult"]["mismatchCount"] == 0 and st["cleared"].get(IDS[0]) is True, status_text())
    record(f"{tag} positive:warm-up verdict list shows the entries",
           "X0" in pg.inner_text("#metrics-body") and "mn1" in pg.inner_text("#metrics-body"),
           pg.inner_text("#metrics-body").replace("\n", " | ")[:200])
    record(f"{tag} progress line tracks the model's cleared count (+1 after this pass)",
           progress_text() == fmt_progress(pre_cleared + 1) == fmt_progress(len(st["cleared"])),
           f'progress={progress_text()} pre={pre_cleared}')
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.__labReady === true", timeout=15000)
    record(f"{tag} reload: back to 0/{TOTAL} cleared, step 1 active, status idle",
           progress_text() == fmt_progress(0) and status_text() == ST["status"]["idle"]
           and state()["cleared"] == {} and state()["challengeId"] == IDS[0],
           f'progress={progress_text()} status={status_text()}')
    click_step(IDS[0])
    click_run()
    record(f"{tag} reload: step 1 is re-passable with a real run after the reload",
           is_pass() and state()["cleared"].get(IDS[0]) is True, status_text())

    click_step("type-flip")
    flip("layout", "X1")
    click_run()
    st = state()
    record(f"{tag} positive:type-flip (layout variant)", is_pass() and st["runResult"]["count"] == 1
           and st["runResult"]["mismatchCount"] == 1
           and st["runResult"]["mismatches"][0] == {"layout": "X1", "schematic": "mp1", "type": "nmos", "ok": False},
           json.dumps(st["runResult"])[:200])

    click_step("edge-cases")
    remove_pair("X2")
    click_run()
    st = state()
    record(f"{tag} positive:edge-cases (unbound ignored)", is_pass() and st["runResult"]["count"] == 2
           and st["runResult"]["mismatchCount"] == 0
           and all(e["layout"] != "X2" and e["schematic"] != "mn2"
                   for e in st["runResult"]["matched"] + st["runResult"]["mismatches"]),
           json.dumps(st["runResult"])[:200])
    click_step("edge-cases")
    remove_pair("X0")
    remove_pair("X1")
    remove_pair("X2")
    click_run()
    st = state()
    record(f"{tag} positive:edge-cases (empty table valid 0/0)", is_pass() and st["runResult"]["count"] == 0
           and st["runResult"]["mismatchCount"] == 0 and st["runError"] is None,
           json.dumps(st["runResult"])[:200])

    click_step("order-and-errors")
    set_pair("A0", "mp1")
    click_run()
    st = state()
    record(f"{tag} positive:order-and-errors (code-point order, A0 first, 3/1)", is_pass()
           and [e["layout"] for e in st["runResult"]["matched"]] == ["A0", "X2", "x1"]
           and [e["layout"] for e in st["runResult"]["mismatches"]] == ["X10"]
           and st["runResult"]["count"] == 3 and st["runResult"]["mismatchCount"] == 1,
           json.dumps(st["runResult"])[:250])
    click_step("order-and-errors")
    set_pair("X9", "mp1")
    record(f"{tag} positive:order-and-errors dangling layout shows the clean error live (before the run)",
           "unknown layout device 'X9'" in pg.inner_text("#metrics-body"),
           pg.inner_text("#metrics-body")[:200])
    click_run()
    st = state()
    record(f"{tag} positive:order-and-errors (dangling layout X9)", is_pass()
           and st["runError"] == "binding references unknown layout device 'X9'"
           and st["runResult"] is None, f'error={st["runError"]!r}')
    click_step("order-and-errors")
    set_pair("X10", "mn9")
    click_run()
    st = state()
    record(f"{tag} positive:order-and-errors (dangling schematic mn9)", is_pass()
           and st["runError"] == "binding references unknown schematic device 'mn9'"
           and st["runResult"] is None, f'error={st["runError"]!r}')

    click_step("all-match")
    flip("layout", "X10")
    click_run()
    st = state()
    record(f"{tag} positive:all-match (4/0 sign-off)", is_pass() and st["runResult"]["count"] == 4
           and st["runResult"]["mismatchCount"] == 0
           and [e["layout"] for e in st["runResult"]["matched"]] == ["A0", "X10", "X2", "x1"],
           json.dumps(st["runResult"])[:250])
    st = state()
    record(f"{tag} all {TOTAL} challenges cleared after the positive passes (progress {TOTAL}/{TOTAL})",
           set(st["cleared"].keys()) == set(IDS) and progress_text() == fmt_progress(TOTAL),
           f'cleared={sorted(st["cleared"])} progress={progress_text()}')

    # ---------- 5. negatives ----------
    click_step("type-flip")
    flip("layout", "X0")  # wrong device
    click_run()
    record(f"{tag} negative:wrong-device:type-flip", not is_pass(), status_text())

    click_step("edge-cases")
    click_run()  # no edit at all
    record(f"{tag} negative:no-edit:edge-cases", not is_pass(), status_text())

    click_step("edge-cases")
    remove_pair("X0")
    remove_pair("X1")  # X2 left -> neither variant
    click_run()
    record(f"{tag} negative:partial:edge-cases", not is_pass(), status_text())

    click_step("order-and-errors")
    set_pair("A0", "mn1")  # wrong target
    click_run()
    record(f"{tag} negative:wrong-target:order-and-errors", not is_pass(), status_text())

    click_step("order-and-errors")
    set_pair("X9", "mn9")  # not the pinned X9 -> mp1 layout error
    click_run()
    record(f"{tag} negative:wrong-error:order-and-errors", not is_pass(), status_text())

    # edit after a pass downgrades the status back to idle and cancels the run
    click_step(IDS[0])
    click_run()
    record(f"{tag} setup:warm-up pass before edit", is_pass(), status_text())
    flip("layout", "X0")
    st = state()
    record(f"{tag} edit-after-pass downgrades to idle and cancels the run",
           status_text() == ST["status"]["idle"] and st["runFresh"] is False
           and st["runResult"] is None, f'status="{status_text()}"')

    # ---------- 6. widgets (pure views) ----------
    click_step("order-and-errors")
    walk0 = pg.inner_text("#walk-line")
    record(f"{tag} widgets: walk starts at pair 0", "0/3" in walk0, walk0)
    expected = pg.evaluate("""() => {
        const M = window.__lab.model;
        const t = M.widgetTrace(window.__lab.state().data);
        return t.steps.map(s => ({pair: s.pair, layout: s.layout, schematic: s.schematic,
                                  lt: s.layoutType, st: s.schematicType, ok: s.ok,
                                  c: s.countAfter, m: s.mismatchCountAfter}));
    }""")
    pg.click("#walk-next")
    line1 = pg.inner_text("#walk-line")
    e0 = expected[0]
    record(f"{tag} widgets: walk step 1 shows the first pair in code-point order (X10)",
           "1/3" in line1 and e0["layout"] in line1 and e0["schematic"] in line1
           and e0["lt"] in line1 and e0["st"] in line1,
           line1)
    record(f"{tag} widgets: walk step 1 verdict is the model's (X10 = MISMATCH)",
           (ST["widgets"]["walk"]["bad"] in line1) == (not e0["ok"]),
           line1)
    pg.click("#walk-next"); pg.click("#walk-next")
    line3 = pg.inner_text("#walk-line")
    e2 = expected[2]
    verdict_word = ST["widgets"]["walk"]["ok"] if e2["ok"] else ST["widgets"]["walk"]["bad"]
    want_line = ST["widgets"]["walk"]["step"].format(
        k=3, n=3, layout=e2["layout"], schematic=e2["schematic"], lt=e2["lt"], st=e2["st"],
        verdict=verdict_word, c=e2["c"], m=e2["m"])
    record(f"{tag} widgets: walk reaches pair 3/3 with running counters (the localized step line)",
           line3 == want_line, f"got: {line3} | want: {want_line}")
    pg.click("#walk-prev")
    record(f"{tag} widgets: walk Prev goes back to pair 2/3",
           "2/3" in pg.inner_text("#walk-line"), pg.inner_text("#walk-line"))
    before = state()
    pg.click("#walk-next"); pg.click("#walk-prev")
    after = state()
    record(f"{tag} widgets: walk stepper never touches the challenge state", before == after)

    click_step("order-and-errors")
    set_pair("X9", "mp1")
    record(f"{tag} widgets: walk shows the clean error on a dangling build",
           "unknown layout device 'X9'" in pg.inner_text("#walk-line"),
           pg.inner_text("#walk-line"))

    click_step("order-and-errors")
    rows = pg.eval_on_selector_all("#trace-body tbody tr",
                                   "els => els.map(e => [...e.children].map(c => c.textContent.trim()))")
    record(f"{tag} widgets: trace table lists the 3 starter pairs in code-point order",
           len(rows) == 3 and [r[1] for r in rows] == ["X10", "X2", "x1"], str(rows))
    record(f"{tag} widgets: trace table verdict column matches the model",
           [r[5] for r in rows] == [ST["widgets"]["trace"]["bad"], ST["widgets"]["trace"]["ok"], ST["widgets"]["trace"]["ok"]],
           str([r[5] for r in rows]))
    set_pair("A0", "mp1")
    rows = pg.eval_on_selector_all("#trace-body tbody tr",
                                   "els => els.map(e => [...e.children].map(c => c.textContent.trim()))")
    record(f"{tag} widgets: trace table updates live to 4 pairs with A0 first",
           len(rows) == 4 and [r[1] for r in rows] == ["A0", "X10", "X2", "x1"], str(rows))
    click_step("edge-cases")
    remove_pair("X0"); remove_pair("X1"); remove_pair("X2")
    record(f"{tag} widgets: trace table shows the empty note on an empty build",
           ST["widgets"]["trace"]["empty"] in pg.inner_text("#trace-body"),
           pg.inner_text("#trace-body"))

    click_step(IDS[0])
    record(f"{tag} widgets: rule deck on the canonical build (R5 valid, R2 all agree, order X0 → X1)",
           pg.eval_on_selector("#badge-binding", "e => e.classList.contains('ok')") is True
           and ST["ruleDeck"]["r5Ok"] in pg.inner_text("#badge-binding")
           and pg.eval_on_selector("#badge-types", "e => e.classList.contains('ok')") is True
           and "X0 → X1" in pg.inner_text("#order-line")
           and pg.eval_on_selector("#badge-wire", "e => e.classList.contains('ok')") is True,
           pg.inner_text("#rules-body").replace("\n", " | "))
    flip("layout", "X1")
    record(f"{tag} widgets: R2 badge turns bad live after a flip (1 of 2 disagree)",
           pg.eval_on_selector("#badge-types", "e => e.classList.contains('bad')") is True
           and "1" in pg.inner_text("#badge-types") and "2" in pg.inner_text("#badge-types"),
           pg.inner_text("#badge-types"))
    record(f"{tag} widgets: R4 unbound badge counts the ignored devices",
           ST["ruleDeck"]["r4"] in pg.inner_text("#rules-body") or ST["ruleDeck"]["r4Val"].format(l=0, s=0) in pg.inner_text("#badge-unbound"),
           pg.inner_text("#badge-unbound"))
    click_step("order-and-errors")
    set_pair("X9", "mp1")
    record(f"{tag} widgets: R5 badge turns bad with the clean error detail on a dangling build",
           pg.eval_on_selector("#badge-binding", "e => e.classList.contains('bad')") is True
           and "unknown layout device 'X9'" in pg.inner_text("#rules-body"),
           pg.inner_text("#rules-body").replace("\n", " | "))

    # ---------- 7. rendered ban scans ----------
    btn_texts = pg.eval_on_selector_all("button", "els => els.map(e => e.textContent.trim())")
    hits = sorted(BANNED_BUTTON_LABELS & set(btn_texts))
    record(f"{tag} ban scan: no upstream stage-button label on any rendered button", not hits, str(hits))
    body = pg.inner_text("body")
    hits = [b_ for b_ in BANNED_TERMS if b_ in body]
    record(f"{tag} ban scan: no Lab 08+/Lab 06 term in the rendered page text", not hits, str(hits))
    # no leftover text of the other languages
    others = [o for o in ("en", "fr", "zh") if o != lang]
    left = [meta["strings"][o]["title"] for o in others if meta["strings"][o]["title"] in body]
    left += [meta["strings"][o]["actions"]["run"] for o in others if meta["strings"][o]["actions"]["run"] in body]
    record(f"{tag} no leftover text of the other languages", not left, str(left))

    # ---------- 8. theme toggle (persisted) + WCAG contrast probes in BOTH themes ----------
    record(f"{tag} theme starts light", pg.evaluate("() => document.documentElement.dataset.theme") == "light")
    # light theme, idle state on the step-1 starter
    click_step(IDS[0])
    pg.click("#btn-reset")
    for sel, name in [
        (".btn.primary", "primary button"), ("#btn-reset", "reset button"), ("#lab-status", "status idle"),
        (".type-badge.nmos", "nmos type badge"), (".type-badge.pmos", "pmos type badge"),
        ("#counter-matched", "matched counter"), ("#counter-mismatches", "mismatches counter"),
        (".verdict-badge.ok", "verdict badge ok"), ("#badge-binding", "rule badge R5 ok"),
        ("#badge-types", "rule badge R2 ok"), ("#badge-unbound", "rule badge R4"), ("#badge-wire", "rule badge R6"),
        ("#order-line", "rule badge R1 order"), ("#badge-counters", "rule badge R3"),
        (".step-btn[aria-current='true']", "current step button"), (".chip-pair", "binding chip"),
        ("#chal-progress", "progress tag"), (".board-hint", "board hint"), (".dev-pins", "card pins"),
    ]:
        probe(sel, f"light {name}")
    # light theme, PASS state
    click_run()
    record(f"{tag} contrast setup: warm-up passes (light)", is_pass(), status_text())
    for sel, name in [("#lab-status", "status PASS"), (".verdict-badge.ok", "verdict badge ok (pass state)"),
                      ("#counter-matched", "matched counter (good state)"), ("#badge-types", "rule badge R2 (pass state)")]:
        probe(sel, f"light {name}")
    # light theme, FAIL state + live mismatch badges
    click_step("type-flip")
    click_run()
    record(f"{tag} contrast setup: type-flip fails without an edit (light)", status_text() == ST["status"]["fail"], status_text())
    probe("#lab-status", "light status FAIL")
    flip("layout", "X1")
    for sel, name in [(".verdict-badge.bad", "verdict badge FAIL"), ("#badge-types", "rule badge R2 bad"),
                      ("#counter-mismatches", "mismatches counter (bad state)"), ("#badge-counters", "rule badge R3 bad")]:
        probe(sel, f"light {name}")
    # dark theme: toggle, assert persistence, re-probe the same state-driven badges
    pg.click("#theme-toggle")
    record(f"{tag} theme toggle flips to dark and persists",
           pg.evaluate("() => document.documentElement.dataset.theme") == "dark"
           and pg.evaluate("() => localStorage.getItem('site-theme')") == "dark")
    # genuine dark FAIL state: reset the type-flip starter, run without an edit
    pg.click("#btn-reset")
    probe("#lab-status", "dark status idle")
    click_run()
    record(f"{tag} contrast setup: type-flip fails without an edit (dark)",
           status_text() == ST["status"]["fail"], status_text())
    probe("#lab-status", "dark status FAIL")
    flip("layout", "X1")  # live mismatch (the edit also downgrades the status back to idle)
    for sel, name in [
        (".verdict-badge.bad", "verdict badge FAIL"), ("#badge-types", "rule badge R2 bad"),
        ("#counter-mismatches", "mismatches counter bad"), ("#badge-counters", "rule badge R3 bad"),
        (".type-badge.nmos", "nmos type badge"), (".type-badge.pmos", "pmos type badge"),
        (".btn.primary", "primary button"), ("#btn-reset", "reset button"),
        (".step-btn[aria-current='true']", "current step button"), ("#badge-binding", "rule badge R5 ok"),
        ("#order-line", "rule badge R1 order"), (".chip-pair", "binding chip"),
        ("#chal-progress", "progress tag"), (".board-hint", "board hint"), ("#counter-matched", "matched counter"),
    ]:
        probe(sel, f"dark {name}")
    click_step(IDS[0])
    click_run()
    record(f"{tag} contrast setup: warm-up passes (dark)", is_pass(), status_text())
    for sel, name in [("#lab-status", "status PASS"), (".verdict-badge.ok", "verdict badge ok"),
                      ("#counter-matched", "matched counter good"), ("#badge-types", "rule badge R2 ok")]:
        probe(sel, f"dark {name}")
    pg.click("#theme-toggle")
    record(f"{tag} theme toggle restores light", pg.evaluate("() => document.documentElement.dataset.theme") == "light")
    pg.evaluate("localStorage.removeItem('site-theme')")

    # ---------- 9. no console / page / request errors ----------
    record(f"{tag} no console/page/request errors on any load", not errors, "; ".join(errors[:6]))
    ctx.close()


def run_spotlight_tests(b, lang: str, prefix: str, meta: dict) -> None:
    """Lab UX v2 spotlight tour + smart contextual hints (Tasks 1-3 acceptance).

    Every context here is FRESH (no lab07-tour-done preset) so the real first-visit
    behavior is exercised; the pre-existing suite above presets the flag via
    new_lab_context() so its clicks are never intercepted by the tour backdrop.
    DOM contract (check_spotlight_tutorial.py CLI defaults): #spotlight-tour,
    #tour-popover, .tour-counter, #tour-ring, [data-tour-act=skip|next|back], #tour-redo,
    #context-hint, #btn-run, [data-step=...], storage key lab07-tour-done, 6 steps,
    fail-step type-flip.
    """
    IDS = meta["ids"]
    TOTAL = len(IDS)
    ST = meta["strings"][lang]
    TR = ST["tour"]
    url = f"{BASE}/{LAB_URL.format(prefix=prefix, lang=lang)}"
    tag = f"[{lang}/tour]"
    N = TOUR_STEPS

    def boot(pg) -> None:
        pg.goto(url, wait_until="load")
        pg.wait_for_function("() => window.__labReady === true", timeout=15000)
        pg.wait_for_timeout(400)  # let the tour render and place its ring

    def tour_open(pg) -> bool:
        el = pg.query_selector("#spotlight-tour")
        return bool(el and el.is_visible())

    def counter_text(pg) -> str:
        el = pg.query_selector(".tour-counter")
        return (el.inner_text() or "").strip() if el else ""

    def step_ui(pg, vw: int, vh: int):
        """(ring visible, popover fully inside the viewport, zero horizontal overflow)."""
        rb = pg.query_selector("#tour-ring")
        rbox = rb.bounding_box() if rb else None
        ring = bool(rbox and rbox["width"] > 10 and rbox["height"] > 10)
        pb = pg.query_selector("#tour-popover")
        pbox = pb.bounding_box() if pb else None
        inside = bool(pbox and pbox["x"] >= -1 and pbox["y"] >= -1
                      and pbox["x"] + pbox["width"] <= vw + 1 and pbox["y"] + pbox["height"] <= vh + 1)
        overflow = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        return ring, inside, overflow <= 1

    def hint_state(pg):
        el = pg.query_selector("#context-hint")
        if not el:
            return None, ""
        return el.is_visible(), (el.inner_text() or "").strip()

    # ---- A. first-visit auto-open + numbered walk + ring/popover on every step (desktop) ----
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    errs: list[str] = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    boot(pg)
    record(f"{tag} first visit: tour auto-opens on top of the loaded lab", tour_open(pg))
    record(f"{tag} counter starts at 1/{N}", counter_text(pg).replace(" ", "") == f"1/{N}", repr(counter_text(pg)))
    record(f"{tag} Back is hidden on step 1", pg.locator('[data-tour-act="back"]').is_hidden())
    probe = make_probe(pg, tag)
    for sel, name in [
        ("#tour-popover .tour-title", "tour title"), ("#tour-popover .tour-body", "tour body"),
        (".tour-counter", "tour counter"), ('[data-tour-act="next"]', "tour next button"),
        ('[data-tour-act="skip"]', "tour skip button"), ("#tour-redo", "tour redo button"),
    ]:
        probe(sel, f"light {name}")
    seen = []
    rings_ok = pops_ok = overflow_ok = True
    for i in range(1, N + 1):
        seen.append(counter_text(pg))
        ring, inside, no_overflow = step_ui(pg, 1280, 900)
        rings_ok = rings_ok and ring
        pops_ok = pops_ok and inside
        overflow_ok = overflow_ok and no_overflow
        if i == 1:
            pg.click('[data-tour-act="next"]')
            pg.wait_for_timeout(300)
            record(f"{tag} Back appears from step 2 on", pg.locator('[data-tour-act="back"]').is_visible())
            continue
        if i < N:
            pg.click('[data-tour-act="next"]')
            pg.wait_for_timeout(300)
    record(f"{tag} focus ring visible on every step (desktop 1280x900)", rings_ok)
    record(f"{tag} popover fully inside the viewport on every step (desktop)", pops_ok)
    record(f"{tag} zero horizontal overflow on every step (desktop)", overflow_ok)
    record(f"{tag} counter walks 1/{N}..{N}/{N}",
           [s.replace(" ", "") for s in seen] == [f"{i}/{N}" for i in range(1, N + 1)], str(seen))
    next_label = (pg.query_selector('[data-tour-act="next"]').inner_text() or "").strip()
    record(f"{tag} last step shows the Done label", next_label == TR["done"], repr(next_label))
    pg.click('[data-tour-act="next"]')  # Done
    pg.wait_for_timeout(250)
    record(f"{tag} Done closes the tour", not tour_open(pg))
    record(f"{tag} Done persists localStorage[{TOUR_STORAGE_KEY}]=done",
           pg.evaluate(f"localStorage.getItem('{TOUR_STORAGE_KEY}')") == "done")
    record(f"{tag} zero page errors during the tour walk", not errs, "; ".join(errs[:2]))
    ctx.close()

    # ---- A2. the same tour in the dark theme (WCAG contrast pairs) ----
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script("try { localStorage.setItem('site-theme', 'dark'); } catch (e) {}")
    pg = ctx.new_page()
    boot(pg)
    record(f"{tag} tour auto-opens in the dark theme",
           tour_open(pg) and pg.evaluate("() => document.documentElement.dataset.theme") == "dark")
    probe = make_probe(pg, tag)
    for sel, name in [
        ("#tour-popover .tour-title", "tour title"), ("#tour-popover .tour-body", "tour body"),
        (".tour-counter", "tour counter"), ('[data-tour-act="next"]', "tour next button"),
    ]:
        probe(sel, f"dark {name}")
    ctx.close()

    # ---- B. mobile 390x844 hasTouch: auto-open, ring + popover + zero overflow per step ----
    ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    pg = ctx.new_page()
    boot(pg)
    record(f"{tag}/mobile: tour auto-opens", tour_open(pg))
    counters = []
    rings_ok = pops_ok = overflow_ok = True
    for i in range(1, N + 1):
        counters.append(counter_text(pg))
        ring, inside, no_overflow = step_ui(pg, 390, 844)
        rings_ok = rings_ok and ring
        pops_ok = pops_ok and inside
        overflow_ok = overflow_ok and no_overflow
        if i < N:
            pg.tap('[data-tour-act="next"]')
            pg.wait_for_timeout(300)
    record(f"{tag}/mobile: counter walks 1/{N}..{N}/{N} by tap",
           [s.replace(" ", "") for s in counters] == [f"{i}/{N}" for i in range(1, N + 1)], str(counters))
    record(f"{tag}/mobile: focus ring visible on every step (390x844 hasTouch)", rings_ok)
    record(f"{tag}/mobile: popover fully inside 390x844 on every step", pops_ok)
    record(f"{tag}/mobile: zero horizontal overflow on every step", overflow_ok)
    pg.tap('[data-tour-act="next"]')  # Done
    pg.wait_for_timeout(250)
    record(f"{tag}/mobile: Done closes the tour", not tour_open(pg))
    ctx.close()

    # ---- C/D. Skip persists + reload does not re-open; #tour-redo re-opens at step 1; Esc ----
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    boot(pg)
    record(f"{tag} tour open before Skip", tour_open(pg))
    pg.click('[data-tour-act="skip"]')
    pg.wait_for_timeout(250)
    record(f"{tag} Skip dismisses the tour", not tour_open(pg))
    record(f"{tag} Skip persists localStorage[{TOUR_STORAGE_KEY}]=done",
           pg.evaluate(f"localStorage.getItem('{TOUR_STORAGE_KEY}')") == "done")
    pg.reload(wait_until="load")
    pg.wait_for_function("() => window.__labReady === true", timeout=15000)
    pg.wait_for_timeout(400)
    record(f"{tag} reload after Skip does not re-open the tour", not tour_open(pg))
    pg.click("#tour-redo")
    pg.wait_for_timeout(300)
    record(f"{tag} #tour-redo re-opens the tour", tour_open(pg))
    record(f"{tag} #tour-redo re-opens at step 1",
           counter_text(pg).replace(" ", "") == f"1/{N}", repr(counter_text(pg)))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    record(f"{tag} Esc dismisses the tour", not tour_open(pg))
    ctx.close()

    # ---- E. smart contextual hints: hidden on load, none on trivial actions, diagnostic on a failed run ----
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    boot(pg)
    vis, _ = hint_state(pg)
    record(f"{tag} hint region hidden on load (tour open on top)", vis is False)
    pg.click('[data-tour-act="skip"]')  # fresh page -> tour dismissed
    pg.wait_for_timeout(250)
    vis, _ = hint_state(pg)
    record(f"{tag} hint still hidden after dismissing the tour", vis is False)
    pg.click("#theme-toggle")  # trivial action #1
    pg.wait_for_timeout(250)
    vis, _ = hint_state(pg)
    record(f"{tag} no hint on a trivial action (theme toggle)", vis is False)
    pg.click("#theme-toggle")  # back to light for the probes below
    pg.wait_for_timeout(250)
    pg.click('[data-step="type-flip"]')
    pg.wait_for_timeout(250)
    pg.click("#btn-run")  # Run with zero edits on a step that requires an edit
    pg.wait_for_timeout(400)
    st = pg.evaluate("() => window.__lab.state()")
    record(f"{tag} acceptance flow: the no-edit type-flip run still FAILS", st["status"] == "fail", st["status"])
    vis, txt = hint_state(pg)
    record(f"{tag} acceptance flow: #context-hint visible with >= 10 chars of diagnostic text",
           bool(vis and len(txt) >= 10), repr(txt[:80]))
    record(f"{tag} failed-run hint kind is warn",
           pg.get_attribute("#context-hint", "data-kind") == "warn",
           str(pg.get_attribute("#context-hint", "data-kind")))
    probe = make_probe(pg, tag)
    probe("#context-hint", "light context hint")
    pg.click("#theme-toggle")  # dark theme; a trivial action must not clear the hint either
    pg.wait_for_timeout(250)
    vis, _ = hint_state(pg)
    record(f"{tag} theme toggle leaves a shown hint untouched", vis is True)
    probe("#context-hint", "dark context hint")
    pg.click('[data-flip="layout:X1"]')  # meaningful board edit
    pg.wait_for_timeout(250)
    vis, txt = hint_state(pg)
    record(f"{tag} meaningful edit (type flip) shows the run nudge (kind info)",
           bool(vis and pg.get_attribute("#context-hint", "data-kind") == "info"), repr(txt[:80]))
    pg.click("#btn-run")
    pg.wait_for_timeout(400)
    st = pg.evaluate("() => window.__lab.state()")
    record(f"{tag} edited run still passes (hints never changed check semantics)", st["status"] == "pass", st["status"])
    record(f"{tag} step clear shows the advance prompt (kind ok)",
           pg.get_attribute("#context-hint", "data-kind") == "ok",
           str(pg.get_attribute("#context-hint", "data-kind")))
    ctx.close()

    # ---- F. the tour is pure UI: 0/N progress and Step 1 stay active underneath ----
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    boot(pg)
    record(f"{tag} tour open: progress still 0/{TOTAL} cleared",
           pg.inner_text("#chal-progress") == ST["steps"]["progress"].format(n=0, total=TOTAL),
           pg.inner_text("#chal-progress"))
    active = pg.eval_on_selector_all(".step-btn[aria-current='true']", "els => els.map(e => e.dataset.step)")
    record(f"{tag} tour open: Step 1 stays the only active step underneath", active == [IDS[0]], str(active))
    st = pg.evaluate("() => window.__lab.state()")
    record(f"{tag} tour open: state untouched (no userActed / runFresh / cleared)",
           st["userActed"] is False and st["runFresh"] is False and st["cleared"] == {}
           and st["challengeId"] == IDS[0] and st["status"] == "idle",
           json.dumps({k: st[k] for k in ("userActed", "runFresh", "cleared", "status")}))
    n_cards = pg.locator("#match-board [data-dev]").count()
    record(f"{tag} tour open: the board underneath stays populated", n_cards > 0, f"cards={n_cards}")
    pg.click('[data-tour-act="next"]')
    pg.wait_for_timeout(300)
    pg.click('[data-tour-act="next"]')
    pg.wait_for_timeout(300)
    st2 = pg.evaluate("() => window.__lab.state()")
    record(f"{tag} walking the tour never touches the challenge state", st2 == st)
    ctx.close()


def run_guide_tests(b, lang: str, prefix: str, meta: dict) -> None:
    """Lab UX v2 item 11: Step 1 Guided Walkthrough + "Redo without guide"
    (lab-src/step1-walkthrough.js, strings namespace "guide").

    Contexts preset localStorage["lab07-tour-done"]="done" (so the modal tour never
    intercepts clicks) but NOT the audit kill-switch, so the walkthrough entry points
    are visible; the tour-CTA scenario uses a fresh context so the tour auto-opens.
    DOM contract: #step1-guide, #guide-popover, .guide-counter, #guide-ring,
    [data-guide-act=back|next|skip|redo], #guide-me, #guide-redo, #guide-row.
    """
    IDS = meta["ids"]
    TOTAL = len(IDS)
    ST = meta["strings"][lang]
    G = ST["guide"]
    K = len(G["steps"])
    url = f"{BASE}/{LAB_URL.format(prefix=prefix, lang=lang)}"
    tag = f"[{lang}/guide]"

    def boot(pg) -> None:
        pg.goto(url, wait_until="load")
        pg.wait_for_function("() => window.__labReady === true", timeout=15000)
        pg.wait_for_timeout(400)

    def guide_open(pg) -> bool:
        el = pg.query_selector("#step1-guide")
        return bool(el and el.is_visible())

    def counter_text(pg) -> str:
        el = pg.query_selector(".guide-counter")
        return (el.inner_text() or "").strip() if el else ""

    def progress_n(pg):
        m = re.search(r"(\d+)\s*/\s*(\d+)", pg.inner_text("#chal-progress"))
        return int(m.group(1)) if m else None

    def state(pg):
        return pg.evaluate("() => window.__lab.state()")

    def hint_state(pg):
        el = pg.query_selector("#context-hint")
        if not el:
            return None, ""
        return el.is_visible(), (el.inner_text() or "").strip()

    def tour_done_context(b, **kw):
        ctx = b.new_context(**kw)
        ctx.add_init_script(f"try {{ localStorage.setItem('{TOUR_STORAGE_KEY}', 'done'); }} catch (e) {{}}")
        pg = ctx.new_page()
        pg.set_default_timeout(5000)
        return ctx, pg

    def walk_to_final(pg) -> None:
        for _ in range(2, K + 1):
            pg.click('[data-guide-act="next"]')
            pg.wait_for_timeout(250)

    # ---- A. entry, numbered walk + ring, never auto-passes, final-card redo, Esc (desktop) ----
    ctx, pg = tour_done_context(b, viewport={"width": 1280, "height": 900})
    errs: list[str] = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    boot(pg)
    me = pg.query_selector("#guide-me")
    record(f"{tag} 'Guide me (Step 1)' entry visible on Step 1, localized",
           bool(me and me.is_visible()) and (me.inner_text() or "").strip() == G["guideMe"],
           repr(me.inner_text() if me else None))
    redo0 = pg.query_selector("#guide-redo")
    record(f"{tag} persistent redo hidden before the guide is finished",
           bool(redo0 and not redo0.is_visible()))
    probe = make_probe(pg, tag)
    pg.click("#guide-me")
    pg.wait_for_timeout(300)
    record(f"{tag} guide opens at 1/{K}",
           guide_open(pg) and counter_text(pg).replace(" ", "") == f"1/{K}", repr(counter_text(pg)))
    ring = pg.query_selector("#guide-ring")
    rb = ring.bounding_box() if ring else None
    record(f"{tag} focus ring visible on step 1", bool(rb and rb["width"] > 10 and rb["height"] > 10), str(rb))
    for sel, name in [
        ("#guide-popover .guide-title", "guide title"), ("#guide-popover .guide-body", "guide body"),
        (".guide-counter", "guide counter"), ('[data-guide-act="next"]', "guide next button"),
        ('[data-guide-act="skip"]', "guide skip button"),
    ]:
        probe(sel, f"light {name}")
    seen = [counter_text(pg)]
    rings_ok = True
    for _ in range(2, K + 1):
        pg.click('[data-guide-act="next"]')
        pg.wait_for_timeout(250)
        seen.append(counter_text(pg))
        rg = pg.query_selector("#guide-ring")
        rbox = rg.bounding_box() if rg else None
        rings_ok = rings_ok and bool(rbox and rbox["width"] > 10)
    record(f"{tag} counter walks 1/{K}..{K}/{K}",
           [s.replace(" ", "") for s in seen] == [f"{i}/{K}" for i in range(1, K + 1)], str(seen))
    record(f"{tag} focus ring visible on every step", rings_ok)
    record(f"{tag} stepping through NEVER auto-passes Step 1 (progress 0/{TOTAL})",
           progress_n(pg) == 0, f"progress={progress_n(pg)}")
    st = state(pg)
    record(f"{tag} guide walk leaves the anti-gaming state untouched (no userActed/runFresh/cleared)",
           st["userActed"] is False and st["runFresh"] is False and st["cleared"] == {}
           and st["status"] == "idle" and st["challengeId"] == IDS[0],
           json.dumps({k: st[k] for k in ("userActed", "runFresh", "cleared", "status")}))
    vis, _ = hint_state(pg)
    record(f"{tag} guide interactions never trigger a contextual hint", vis is False)
    redo_btn = pg.query_selector('[data-guide-act="redo"]')
    record(f"{tag} final card carries 'Redo without guide', localized",
           bool(redo_btn and redo_btn.is_visible()) and (redo_btn.inner_text() or "").strip() == G["redo"],
           repr(redo_btn.inner_text() if redo_btn else None))
    probe('[data-guide-act="redo"]', "light guide redo button")
    next_label = (pg.query_selector('[data-guide-act="next"]').inner_text() or "").strip()
    record(f"{tag} last step shows the Done label", next_label == G["done"], repr(next_label))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    record(f"{tag} Esc closes the guide", not guide_open(pg))
    record(f"{tag} Esc does NOT persist guide-done (abandoned != finished)",
           pg.evaluate(f"localStorage.getItem('{GUIDE_STORAGE_KEY}')") is None)
    record(f"{tag} zero page errors during the guide walk", not errs, "; ".join(errs[:2]))
    ctx.close()

    # ---- B. final-card redo resets to the starter; solve unassisted; persistent redo ----
    ctx, pg = tour_done_context(b, viewport={"width": 1280, "height": 900})
    boot(pg)
    pg.click("#guide-me")
    pg.wait_for_timeout(300)
    walk_to_final(pg)
    pg.click('[data-guide-act="redo"]')
    pg.wait_for_timeout(300)
    record(f"{tag} final-card redo closes the guide", not guide_open(pg))
    st = state(pg)
    record(f"{tag} redo resets Step 1 to its untouched starter (0/{TOTAL}, idle, no userActed)",
           progress_n(pg) == 0 and st["status"] == "idle" and st["userActed"] is False
           and st["cleared"] == {} and st["challengeId"] == IDS[0],
           f"progress={progress_n(pg)} status={st['status']}")
    record(f"{tag} redo persists localStorage[{GUIDE_STORAGE_KEY}]=done",
           pg.evaluate(f"localStorage.getItem('{GUIDE_STORAGE_KEY}')") == "done")
    pg.click("#btn-run")  # solve Problem 1 unassisted: Run on the untouched starter
    pg.wait_for_timeout(400)
    st = state(pg)
    record(f"{tag} Step 1 solvable unassisted after redo (pass + 1/{TOTAL} + badge)",
           st["status"] == "pass" and progress_n(pg) == 1 and st["cleared"].get(IDS[0]) is True,
           f"status={st['status']} progress={progress_n(pg)} cleared={st['cleared']}")
    prep = pg.query_selector("#guide-redo")
    record(f"{tag} persistent redo visible on Step 1 after finishing, localized",
           bool(prep and prep.is_visible()) and (prep.inner_text() or "").strip() == G["redo"],
           repr(prep.inner_text() if prep else None))
    pg.click("#guide-redo")
    pg.wait_for_timeout(300)
    st = state(pg)
    record(f"{tag} persistent redo resets to 0/{TOTAL} and clears the solved badge",
           progress_n(pg) == 0 and st["cleared"] == {} and st["status"] == "idle" and st["userActed"] is False,
           f"progress={progress_n(pg)} cleared={st['cleared']}")
    pg.click("#btn-run")
    pg.wait_for_timeout(400)
    record(f"{tag} solvable again after the persistent redo (1/{TOTAL})",
           progress_n(pg) == 1 and state(pg)["status"] == "pass", f"progress={progress_n(pg)}")
    ctx.close()

    # ---- C. Step 1 cleared DURING the guide (learner's own Run via the pass-through
    #         backdrop) is reset by the final-card redo ----
    ctx, pg = tour_done_context(b, viewport={"width": 1280, "height": 900})
    boot(pg)
    pg.click("#guide-me")
    pg.wait_for_timeout(300)
    walk_to_final(pg)
    pg.click("#btn-run")  # the learner acts while the guide is open
    pg.wait_for_timeout(400)
    st = state(pg)
    record(f"{tag} learner's own Run during the guide clears Step 1 (pass + 1/{TOTAL})",
           st["status"] == "pass" and progress_n(pg) == 1, f"status={st['status']} progress={progress_n(pg)}")
    record(f"{tag} guide still open after the learner's Run", guide_open(pg))
    pg.click('[data-guide-act="redo"]')
    pg.wait_for_timeout(300)
    st = state(pg)
    record(f"{tag} final-card redo clears a badge earned during the guide (0/{TOTAL}, closed)",
           progress_n(pg) == 0 and st["cleared"] == {} and not guide_open(pg) and st["status"] == "idle",
           f"progress={progress_n(pg)} cleared={st['cleared']}")
    ctx.close()

    # ---- D. the last tour card carries the localized 'Start Step 1 guide' CTA ----
    ctx = b.new_context(viewport={"width": 1280, "height": 900})  # fresh: tour auto-opens
    pg = ctx.new_page()
    boot(pg)
    record(f"{tag} tour auto-opens (fresh context)", pg.evaluate("() => window.__lab.tour.isOpen()"))
    for _ in range(2, TOUR_STEPS + 1):
        pg.click('[data-tour-act="next"]')
        pg.wait_for_timeout(250)
    cta = pg.query_selector('[data-tour-act="cta"]')
    record(f"{tag} last tour card shows the CTA, localized",
           bool(cta and cta.is_visible()) and (cta.inner_text() or "").strip() == G["tourCta"],
           repr(cta.inner_text() if cta else None))
    pg.click('[data-tour-act="cta"]')
    pg.wait_for_timeout(400)
    record(f"{tag} CTA closes the tour and opens the guide at 1/{K}",
           not pg.evaluate("() => window.__lab.tour.isOpen()") and guide_open(pg)
           and counter_text(pg).replace(" ", "") == f"1/{K}", repr(counter_text(pg)))
    ctx.close()

    # ---- E. mobile 390x844 hasTouch ----
    ctx, pg = tour_done_context(b, viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    boot(pg)
    me = pg.query_selector("#guide-me")
    record(f"{tag}/mobile: entry visible", bool(me and me.is_visible()))
    pg.tap("#guide-me")
    pg.wait_for_timeout(300)
    record(f"{tag}/mobile: guide opens", guide_open(pg))
    pop = pg.query_selector("#guide-popover")
    box = pop.bounding_box() if pop else None
    inside = bool(box and box["x"] >= -1 and box["y"] >= -1
                  and box["x"] + box["width"] <= 391 and box["y"] + box["height"] <= 845)
    record(f"{tag}/mobile: popover fully inside 390x844", inside, str(box))
    overflow = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    record(f"{tag}/mobile: zero horizontal overflow with the guide open", overflow <= 1, f"overflow={overflow}px")
    ring = pg.query_selector("#guide-ring")
    rb = ring.bounding_box() if ring else None
    record(f"{tag}/mobile: focus ring visible", bool(rb and rb["width"] > 10), str(rb))
    pg.tap('[data-guide-act="next"]')
    pg.wait_for_timeout(250)
    record(f"{tag}/mobile: tap Next advances to 2/{K}",
           counter_text(pg).replace(" ", "") == f"2/{K}", repr(counter_text(pg)))
    nb = pg.query_selector('[data-guide-act="next"]')
    nbox = nb.bounding_box() if nb else None
    record(f"{tag}/mobile: next button >= 44px touch target", bool(nbox and nbox["height"] >= 44), str(nbox))
    ctx.close()

    # ---- F. dark-theme WCAG contrast probes on the guide popover ----
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script(
        f"try {{ localStorage.setItem('{TOUR_STORAGE_KEY}', 'done'); localStorage.setItem('site-theme', 'dark'); }} catch (e) {{}}")
    pg = ctx.new_page()
    boot(pg)
    pg.click("#guide-me")
    pg.wait_for_timeout(300)
    walk_to_final(pg)
    probe = make_probe(pg, tag)
    for sel, name in [
        ("#guide-popover .guide-title", "guide title"), ("#guide-popover .guide-body", "guide body"),
        (".guide-counter", "guide counter"), ('[data-guide-act="next"]', "guide next button"),
        ('[data-guide-act="redo"]', "guide redo button"), ('[data-guide-act="skip"]', "guide skip button"),
    ]:
        probe(sel, f"dark {name}")
    ctx.close()

    # ---- G. the audit kill-switch hides the entry points ----
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script(
        f"try {{ localStorage.setItem('{TOUR_STORAGE_KEY}', 'done');"
        f" localStorage.setItem('spotlight-tour-disabled', '1'); }} catch (e) {{}}")
    pg = ctx.new_page()
    boot(pg)
    me = pg.query_selector("#guide-me")
    row = pg.query_selector("#guide-row")
    record(f"{tag} kill-switch hides the entry button and the guide row",
           (not me or not me.is_visible()) and bool(row and not row.is_visible()))
    record(f"{tag} kill-switch keeps the guide closed", not guide_open(pg))
    ctx.close()


def main() -> int:
    meta = lab_meta()
    langs = {"en": "", "fr": "fr/", "zh": "zh/"}
    todo = list(langs.items()) if args.lang == "all" else [(args.lang, langs[args.lang])]
    with sync_playwright() as p:
        b = p.chromium.launch(headless=not args.headed)
        for lang, prefix in todo:
            run_lang(b, lang, prefix, meta)
            run_spotlight_tests(b, lang, prefix, meta)
            run_guide_tests(b, lang, prefix, meta)
        b.close()
    npass = sum(1 for _, ok, _ in results if ok)
    nfail = sum(1 for _, ok, _ in results if not ok)
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}".rstrip())
    print(f"\n{npass} PASS, {nfail} FAIL")
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main())
