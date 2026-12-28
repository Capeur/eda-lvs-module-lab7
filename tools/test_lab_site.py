#!/usr/bin/env python3
"""Browser test of the BUILT site's lab (device match, Lab 07), in English, French and Chinese.

It is the course's own platform/tools/device-match/tests/test_lab_playwright.py (same learner actions, same cases:
every challenge passes when solved with the real controls, and never on page load, from a step click, from Reset,
from a sandbox preset or from the study reveal; the script's numbers 2/0, 1/1 with the layout type recorded, 3/1 in
code-point order with A0 first, 4/0, 0/0, clean errors naming X9 / mn9) run against docs/, docs/fr/ and docs/zh/.
The actions use element ids, so they are identical in all three languages; the per-language text (the PASS word,
the widget labels, the words that must NOT be left over from the other languages) is read from the built lab's own
trilingual strings module via node, so the test clicks exactly what device-match-strings.js declares.

Per language it also checks the three pedagogy widgets as pure views of the model: the pair-verdict walk stepper
(incl. its clean-error view), the verdict trace table and the live rule checklist badges + processing-order line —
content checked against the model's own pure view functions, and widget interactions proven not to touch the
challenge state; the rendered ban scans (no upstream stage-button label, no Lab 08+/Lab 06 term); the Light/Dark
theme toggle (persisted in localStorage["site-theme"]); and zero console/page/request errors on every load.

    python3 ~/.vibe/skills/lesson-animator/scripts/serve.py docs 8090      # from this repo's root, in another shell
    python3 tools/test_lab_site.py [--base http://127.0.0.1:8090] [--lang en|fr|zh|all] [--docs docs]

Needs: pip install playwright && python3 -m playwright install chromium, and node (to read the model + strings).
"""
from __future__ import annotations

import argparse
import json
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
ap.add_argument("--headed", action="store_true")
args = ap.parse_args()
BASE = args.base.rstrip("/")
DOCS = args.docs.resolve()
TOOL = DOCS / "tools/device-match"
MODEL = TOOL / "device-match-lab-model.js"
STRINGS = TOOL / "device-match-strings.js"

BANNED_BUTTON_LABELS = {"Schematic", "Recognize", "Extract", "Layout", "Binding", "Match", "Compare", "Engine"}
BANNED_TERMS = [
    "net_mismatch", "pin_missing", "device_type", "matchedNets", "matched_nets",
    "matchedNetCount", "matched_net_count", "lvsCompare", "lvsEngine", "lvs_compare", "lvs_engine",
    "pinBinding", "pin_binding",
]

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


def run_lang(b, lang: str, prefix: str, meta: dict) -> None:
    IDS = meta["ids"]
    ST = meta["strings"][lang]
    EN = meta["strings"]["en"]
    url = f"{BASE}/{prefix}tools/device-match/index.html"
    tag = f"[{lang}]"
    ctx = b.new_context(viewport={"width": 1400, "height": 3000})
    pg = ctx.new_page()
    errors: list[str] = []
    pg.on("console", lambda m: errors.append(f"console: {m.text}") if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    pg.on("requestfailed", lambda r: errors.append(f"requestfailed: {r.url}"))
    pg.on("response", lambda r: errors.append(f"HTTP {r.status}: {r.url}") if r.status >= 400 else None)
    pg.goto(url, wait_until="load")
    pg.add_style_tag(content="html{scroll-behavior:auto!important}")
    pg.wait_for_function("() => window.__labReady === true", timeout=15000)
    record(f"{tag} page boots without a boot error", pg.evaluate("() => !window.__labError"),
           str(pg.evaluate("() => window.__labError || ''")))
    record(f"{tag} html data-lang is {lang!r}", pg.get_attribute("html", "data-lang") == lang,
           str(pg.get_attribute("html", "data-lang")))

    # ---------- helpers ----------
    def status_text() -> str:
        return pg.inner_text("#lab-status")

    def state() -> dict:
        return pg.evaluate("() => window.__lab.state()")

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

    def is_pass() -> bool:
        return status_text() == ST["status"]["pass"]

    # ---------- 0. page structure ----------
    steps = pg.eval_on_selector_all("#step-bar [data-step]", "els => els.map(e => e.dataset.step)")
    record(f"{tag} page has the 9 model challenges on the step bar", steps == IDS, f"steps={steps}")
    record(f"{tag} Run is disabled before any step is picked",
           pg.eval_on_selector("#btn-run", "e => e.disabled") is True)
    record(f"{tag} progress line starts at 0/9",
           pg.inner_text("#chal-progress") == ST["steps"]["progress"].format(n=0, total=9),
           pg.inner_text("#chal-progress"))
    record(f"{tag} fresh load shows the no-challenge status",
           status_text() == ST["status"]["noChallenge"], status_text())
    st = state()
    record(f"{tag} fresh load state is clean (no userActed / runFresh)",
           st["userActed"] is False and st["runFresh"] is False and st["challengeId"] is None)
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

    # ---------- 3. positives via real DOM actions ----------
    click_step("run-given")
    click_run()
    st = state()
    record(f"{tag} positive:run-given", is_pass() and st["runResult"]["count"] == 2
           and st["runResult"]["mismatchCount"] == 0, status_text())
    record(f"{tag} positive:run-given metrics show 2 matched / 0 mismatches",
           "2" in pg.inner_text("#metrics-body") and "0" in pg.inner_text("#metrics-body"),
           pg.inner_text("#metrics-body").replace("\n", " | ")[:200])
    record(f"{tag} progress line shows 1/9 after the first pass",
           pg.inner_text("#chal-progress") == ST["steps"]["progress"].format(n=1, total=9),
           pg.inner_text("#chal-progress"))

    click_step("flip-layout-type")
    flip("layout", "X1")
    click_run()
    st = state()
    record(f"{tag} positive:flip-layout-type", is_pass() and st["runResult"]["count"] == 1
           and st["runResult"]["mismatchCount"] == 1
           and st["runResult"]["mismatches"][0] == {"layout": "X1", "schematic": "mp1", "type": "nmos", "ok": False},
           json.dumps(st["runResult"])[:200])

    click_step("flip-schematic-type")
    flip("schematic", "mp1")
    click_run()
    st = state()
    record(f"{tag} positive:flip-schematic-type", is_pass()
           and st["runResult"]["mismatches"][0] == {"layout": "X1", "schematic": "mp1", "type": "pmos", "ok": False},
           json.dumps(st["runResult"])[:200])

    click_step("unbound-ignored")
    remove_pair("X2")
    click_run()
    st = state()
    record(f"{tag} positive:unbound-ignored", is_pass() and st["runResult"]["count"] == 2
           and st["runResult"]["mismatchCount"] == 0
           and all(e["layout"] != "X2" and e["schematic"] != "mn2"
                   for e in st["runResult"]["matched"] + st["runResult"]["mismatches"]),
           json.dumps(st["runResult"])[:200])

    click_step("empty-table-valid")
    remove_pair("X0")
    remove_pair("X1")
    click_run()
    st = state()
    record(f"{tag} positive:empty-table-valid", is_pass() and st["runResult"]["count"] == 0
           and st["runResult"]["mismatchCount"] == 0 and st["runError"] is None,
           json.dumps(st["runResult"])[:200])

    click_step("code-point-order")
    set_pair("A0", "mp1")
    click_run()
    st = state()
    record(f"{tag} positive:code-point-order", is_pass()
           and [e["layout"] for e in st["runResult"]["matched"]] == ["A0", "X2", "x1"]
           and [e["layout"] for e in st["runResult"]["mismatches"]] == ["X10"]
           and st["runResult"]["count"] == 3 and st["runResult"]["mismatchCount"] == 1,
           json.dumps(st["runResult"])[:250])

    click_step("flip-to-all-match")
    flip("layout", "X10")
    click_run()
    st = state()
    record(f"{tag} positive:flip-to-all-match", is_pass() and st["runResult"]["count"] == 4
           and st["runResult"]["mismatchCount"] == 0
           and [e["layout"] for e in st["runResult"]["matched"]] == ["A0", "X10", "X2", "x1"],
           json.dumps(st["runResult"])[:250])

    click_step("dangling-layout-error")
    set_pair("X9", "mp1")
    click_run()
    st = state()
    record(f"{tag} positive:dangling-layout-error", is_pass()
           and st["runError"] == "binding references unknown layout device 'X9'"
           and st["runResult"] is None
           and "unknown layout device 'X9'" in pg.inner_text("#metrics-body"),
           f'error={st["runError"]!r}')

    click_step("dangling-schematic-error")
    set_pair("X0", "mn9")
    click_run()
    st = state()
    record(f"{tag} positive:dangling-schematic-error", is_pass()
           and st["runError"] == "binding references unknown schematic device 'mn9'"
           and st["runResult"] is None,
           f'error={st["runError"]!r}')

    # ---------- 4. negatives ----------
    click_step("flip-layout-type")
    flip("layout", "X0")  # wrong device
    click_run()
    record(f"{tag} negative:wrong-device:flip-layout-type", not is_pass(), status_text())

    click_step("unbound-ignored")
    click_run()  # no edit at all
    record(f"{tag} negative:no-edit:unbound-ignored", not is_pass(), status_text())

    click_step("empty-table-valid")
    remove_pair("X0")  # only one removed
    click_run()
    record(f"{tag} negative:partial:empty-table-valid", not is_pass(), status_text())

    click_step("code-point-order")
    set_pair("A0", "mn1")  # wrong target
    click_run()
    record(f"{tag} negative:wrong-target:code-point-order", not is_pass(), status_text())

    click_step("dangling-layout-error")
    set_pair("X0", "mn9")  # the C9 error, not C8's
    click_run()
    record(f"{tag} negative:wrong-error:dangling-layout-error", not is_pass(), status_text())

    # edit after a pass downgrades the status back to idle and cancels the run
    click_step("run-given")
    click_run()
    record(f"{tag} setup:run-given pass before edit", is_pass(), status_text())
    flip("layout", "X0")
    st = state()
    record(f"{tag} edit-after-pass downgrades to idle and cancels the run",
           status_text() == ST["status"]["idle"] and st["runFresh"] is False
           and st["runResult"] is None, f'status="{status_text()}"')

    # ---------- 5. widgets (pure views) ----------
    click_step("code-point-order")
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

    click_step("dangling-layout-error")
    set_pair("X9", "mp1")
    record(f"{tag} widgets: walk shows the clean error on a dangling build",
           "unknown layout device 'X9'" in pg.inner_text("#walk-line"),
           pg.inner_text("#walk-line"))

    click_step("code-point-order")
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
    click_step("empty-table-valid")
    remove_pair("X0"); remove_pair("X1")
    record(f"{tag} widgets: trace table shows the empty note on an empty build",
           ST["widgets"]["trace"]["empty"] in pg.inner_text("#trace-body"),
           pg.inner_text("#trace-body"))

    click_step("run-given")
    record(f"{tag} widgets: rule badges on the canonical build (binding valid, types agree, order X0 → X1)",
           pg.eval_on_selector("#badge-binding", "e => e.classList.contains('ok')") is True
           and ST["widgets"]["rules"]["bindingOk"] in pg.inner_text("#badge-binding")
           and pg.eval_on_selector("#badge-types", "e => e.classList.contains('ok')") is True
           and "X0 → X1" in pg.inner_text("#order-line"),
           pg.inner_text("#rules-body").replace("\n", " | "))
    flip("layout", "X1")
    record(f"{tag} widgets: types badge turns bad live after a flip (1 of 2 disagree)",
           pg.eval_on_selector("#badge-types", "e => e.classList.contains('bad')") is True
           and "1" in pg.inner_text("#badge-types") and "2" in pg.inner_text("#badge-types"),
           pg.inner_text("#badge-types"))
    record(f"{tag} widgets: unbound badge counts the ignored devices",
           ST["widgets"]["rules"]["unbound"] in pg.inner_text("#badge-unbound"),
           pg.inner_text("#badge-unbound"))
    click_step("dangling-layout-error")
    set_pair("X9", "mp1")
    record(f"{tag} widgets: binding badge turns bad with the clean error detail on a dangling build",
           pg.eval_on_selector("#badge-binding", "e => e.classList.contains('bad')") is True
           and "unknown layout device 'X9'" in pg.inner_text("#rules-body"),
           pg.inner_text("#rules-body").replace("\n", " | "))

    # ---------- 6. rendered ban scans ----------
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

    # ---------- 7. theme toggle (persisted in localStorage["site-theme"]) ----------
    record(f"{tag} theme starts light", pg.evaluate("() => document.documentElement.dataset.theme") == "light")
    pg.click("#theme-toggle")
    record(f"{tag} theme toggle flips to dark and persists",
           pg.evaluate("() => document.documentElement.dataset.theme") == "dark"
           and pg.evaluate("() => localStorage.getItem('site-theme')") == "dark")
    pg.click("#theme-toggle")
    record(f"{tag} theme toggle restores light", pg.evaluate("() => document.documentElement.dataset.theme") == "light")
    pg.evaluate("localStorage.removeItem('site-theme')")

    # ---------- 8. no console / page / request errors ----------
    record(f"{tag} no console/page/request errors on any load", not errors, "; ".join(errors[:6]))
    ctx.close()


def main() -> int:
    meta = lab_meta()
    langs = {"en": "", "fr": "fr/", "zh": "zh/"}
    todo = list(langs.items()) if args.lang == "all" else [(args.lang, langs[args.lang])]
    with sync_playwright() as p:
        b = p.chromium.launch(headless=not args.headed)
        for lang, prefix in todo:
            run_lang(b, lang, prefix, meta)
        b.close()
    npass = sum(1 for _, ok, _ in results if ok)
    nfail = sum(1 for _, ok, _ in results if not ok)
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}".rstrip())
    print(f"\n{npass} PASS, {nfail} FAIL")
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main())
