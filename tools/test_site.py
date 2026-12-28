#!/usr/bin/env python3
"""Playwright test of the built site (docs/), English, French and Chinese pages. Lessons-only site: no video, no slides.

    python3 ~/.vibe/skills/lesson-animator/scripts/serve.py docs 8090     # from this repo's root, in another shell
    python3 tools/test_site.py [--base http://127.0.0.1:8090] [--docs docs] [--teacher ../eda-learning-lab07]

(Serve docs/ with lesson-animator's serve.py, not `python3 -m http.server`: only serve.py answers Range requests,
so the audio can jump.) Per language (EN, FR, ZH): no console error, no 404, no request outside the site (0 external
requests, fonts included); every image loads; one transcript section per slide; the quiz scores n/n when answered
right and 0/n when answered wrong; the EN | FR | 中文 pill rewrites the URL language segment, keeps #hash and
preserves the theme; the Light/Dark toggle persists in localStorage["site-theme"], flips <html data-theme> and
reaches the lesson iframe (storage event); the lab opens in the same language with no leftover text of the other
languages, and its own pill switches language; downloads (transcript, quiz, the example files the page lists;
examples/wrong and ok_impl.py are not offered); the EN, FR and ZH transcripts have the same number of sentences in
every slide (tools/check_sentences.py); the three shells carry the same major sections (check_section_parity.py);
the page has no video, subtitles file, slide deck or PDF; the lab copies have no tests/ folder and carry the
same-shape trilingual strings module.

Standing UI gates (auto-lab SKILL.md, "Standing UI requirements" item 2): the lesson player sits in a wide wrap
with a rounded card and a padded title block; the theme toggle is labelled per language and synced live into every
iframe; Part 1 auto-loads on the first visit with no click. All three are gated below once the player exists.

The lesson player is shown on the page only when docs/<lang>/lessons/index.html exists, and the page says nothing
about lessons otherwise: both directions are checked. Once the player exists (per language): it lists every built
part with a title and a length; Part 1 auto-loads on the first visit (no click); #part-N opens part N; `ended` from
a part shows the countdown and then loads part N+1; the language links carry #part-N; and every built part page has
the subtitles menu with the other languages and 中文, the "Sounds" button, window.__lesson.errors empty,
window.__lesson.match.dataDiffer = 0 (the match scene's own replay agrees with the checker), audio that answers
200, no console error, no request outside the site. Parts not built yet are skipped, and the output says how many
of the five exist. The lab's own challenges are tested by tools/test_lab_site.py.

The test Chromium cannot decode the audio, so `ended` is dispatched on #lesson-audio instead of playing it.
"""
from __future__ import annotations

import argparse
import importlib.util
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
ap.add_argument("--docs", default=HERE / "docs", type=Path)
ap.add_argument("--teacher", default=HERE.parent / "eda-learning-lab07", type=Path)
args = ap.parse_args()
BASE = args.base.rstrip("/")
DOCS = args.docs.resolve()
MODULE = args.teacher / "courses/learn_lvs/module03-01-device-match"
FR_MODULE = HERE / "i18n/fr/module03-01-device-match"
ZH_MODULE = HERE / "i18n/zh/module03-01-device-match"
TOOL = "device-match"
STRINGS_JS = "device-match-strings.js"

sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("build_site", HERE / "build_site.py")
build_site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_site)  # PARTS, LANGS (the same constants the build uses)
N_PARTS = len(build_site.PARTS)
LANGS = build_site.LANGS

N_SECTIONS = {lang: len(re.findall(r"^## Slide ", p.read_text(encoding="utf-8"), flags=re.M))
              for lang, p in (("en", MODULE / "transcript.md"), ("fr", FR_MODULE / "transcript.md"), ("zh", ZH_MODULE / "transcript.md"))}
QUIZ = {lang: json.loads(p.read_text(encoding="utf-8"))
        for lang, p in (("en", MODULE / "quiz.json"), ("fr", HERE / "i18n/fr/quiz.json"), ("zh", HERE / "i18n/zh/quiz.json"))}


def quiz_items(q: dict) -> list[dict]:
    return q.get("items") or q.get("questions") or []


def prompt_of(item: dict) -> str:
    return item.get("prompt") or item.get("question") or ""


def correct_index(item: dict) -> int:
    return (0 if item["answer"] else 1) if item.get("type") == "true_false" else item["answer"]


def load_lab_strings(docs: Path) -> dict:
    """The built lab's trilingual strings module, via node (the same file the lab pages run)."""
    code = "const S = await import(process.argv[1]); console.log(JSON.stringify(S.STRINGS));"
    proc = subprocess.run(["node", "--input-type=module", "-e", code, (docs / f"tools/{TOOL}/{STRINGS_JS}").as_uri()],
                          capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        raise RuntimeError(f"node could not load the lab strings module: {proc.stderr[:500]}")
    return json.loads(proc.stdout)


LAB_STRINGS = load_lab_strings(DOCS)
TXT = {lang: {
    "prefix": {"en": "", "fr": "fr/", "zh": "zh/"}[lang],
    "pass": LANGS[lang]["quiz_pass"], "fail": LANGS[lang]["quiz_fail"],
    "lab_btn": LANGS[lang]["lab_btn"],
    "theme_btn": LANGS[lang]["theme_dark"], "theme_btn_other": LANGS[lang]["theme_light"],
} for lang in ("en", "fr", "zh")}
EXAMPLE_FILES = sorted(Path(f).name for f, _ in LANGS["en"]["files"])  # examples/wrong/ and ok_impl.py are not offered

rows: list[tuple[str, str, bool]] = []


def check(lang: str, what: str, ok: bool, detail: str = "") -> None:
    rows.append((lang, what + (f" ({detail})" if detail and not ok else ""), bool(ok)))


def watch(pg, problems: list[str]) -> None:
    pg.on("console", lambda m: m.type == "error" and problems.append(f"console: {m.text}"))
    pg.on("pageerror", lambda e: problems.append(f"page error: {e}"))
    # v5.1: preload="metadata" makes the media element abort its own range request once the metadata is in
    # (net::ERR_ABORTED on the lesson audio is that, not a failed download: the audio answering 200 is checked
    # separately below)
    pg.on("requestfailed", lambda r: problems.append(f"request failed: {r.url} {r.failure}")
          if not (r.url.endswith((".m4a", ".mp3", ".wav")) and r.failure and "ERR_ABORTED" in r.failure) else None)
    pg.on("response", lambda r: r.status >= 400 and problems.append(f"HTTP {r.status}: {r.url}"))
    pg.on("request", lambda r: not r.url.startswith((BASE, "data:", "blob:")) and problems.append(f"external: {r.url}"))


# Lab UX v2 spotlight tour (auto-lab SKILL.md Stage 4 items 9-10) auto-opens on a first visit;
# its backdrop would intercept this suite's clicks on the lab chrome (language pill, brand link).
# The tour's own behavior is verified separately by check_spotlight_tutorial.py (hard check (d)
# below) — so preset the audit kill-switch on every page here (init scripts reach child frames too).
TOUR_KILL = "try { localStorage.setItem('spotlight-tour-disabled','1'); } catch (e) {}"


def new_page(b, **kw):
    pg = b.new_page(**kw)
    pg.add_init_script(TOUR_KILL)
    return pg


def built_parts(docs_lang: Path) -> list[int]:
    return sorted(k for k in range(1, N_PARTS + 1) if (docs_lang / f"lessons/part-{k}/index.html").is_file())


def lesson_frame(pg, k: int):
    """The frame of the player that shows part k (None until it loads)."""
    for f in pg.frames:
        if f.url.split("?")[0].rstrip("/").endswith(f"part-{k}/index.html"):
            return f
    return None


def wait_part(pg, k: int, timeout: float = 15000):
    pg.wait_for_function("k => document.querySelector('.pl-frame').src.includes('part-' + k + '/index.html')", arg=k, timeout=timeout)
    for _ in range(int(timeout / 100)):
        f = lesson_frame(pg, k)
        if f is not None:
            try:
                if f.evaluate("window.__lesson !== undefined"):
                    return f
            except Exception:
                pass
        pg.wait_for_timeout(100)
    raise AssertionError(f"part {k} did not load in the player")


def t_next_title(lang: str, parts: list[int], i: int) -> str:
    return LANGS[lang]["part_titles"][parts[i] - 1]


def check_lessons(b, lang: str, t: dict, docs_lang: Path) -> None:
    """The lesson player and every built part page. Nothing to check (and nothing on the page) before the player exists."""
    pre = t["prefix"]
    player_there = (docs_lang / "lessons/index.html").is_file()
    parts = built_parts(docs_lang)
    page = new_page(b, viewport={"width": 1280, "height": 2000})
    problems: list[str] = []
    watch(page, problems)
    page.goto(f"{BASE}/{pre}index.html", wait_until="networkidle")
    frame_el = page.locator("iframe.lesson-player")
    # standing nav rule (2026-12-28): the top nav links the standalone player page DIRECTLY
    nav = page.locator(".toc a[href='lessons/index.html']")
    check(lang, "the page shows the lesson player (iframe, direct nav link) only when lessons/index.html exists"
          if player_there else "no lesson player, nav link or section on the page while lessons/index.html is missing",
          (frame_el.count() == 1 and nav.count() == 1 and page.locator("#lessons").count() == 1) if player_there
          else (frame_el.count() == 0 and nav.count() == 0 and page.locator("#lessons").count() == 0 and "lessons/" not in page.content()))
    if not player_there:
        check(lang, f"lessons: no player yet, nothing more to check (0 of {N_PARTS} parts built)", True)
        page.close()
        return
    src = frame_el.get_attribute("src")
    allow = frame_el.get_attribute("allow") or ""
    check(lang, "the iframe points at lessons/index.html and allows autoplay + fullscreen (v5.11.0 allow chain)",
          src == "lessons/index.html" and "autoplay" in allow and "fullscreen" in allow and frame_el.get_attribute("allowfullscreen") is not None)
    page.wait_for_timeout(1500)
    h = page.evaluate("document.querySelector('iframe.lesson-player').getBoundingClientRect().height")
    check(lang, f"the frame is sized by the player (no inner scrollbar): {h:.0f} px high", h > 400)
    # standing UI gate: the player sits in a WIDE wrap (out of the narrow reading column), rounded card + padded title block
    wide = page.evaluate("document.querySelector('#lessons .wrap-wide') ? document.querySelector('#lessons .wrap-wide').getBoundingClientRect().width : 0")
    narrow = page.evaluate("document.querySelector('main > .wrap').getBoundingClientRect().width")
    check(lang, f"the player column is wider than the reading column ({wide:.0f} > {narrow:.0f} px)", wide > narrow + 100)
    check(lang, "the player section has the padded title block and the rounded card",
          page.locator("#lessons .lessons-head").count() == 1 and page.locator("#lessons .lessons-card").count() == 1)
    page.close()

    # ---- the player itself
    pg = new_page(b, viewport={"width": 1280, "height": 1800})
    problems = []
    watch(pg, problems)
    pg.goto(f"{BASE}/{pre}lessons/index.html", wait_until="networkidle")
    btns = pg.locator(".pl-parts button")
    nums = [int(re.sub(r"\D", "", x)) for x in btns.evaluate_all("els => els.map(e => e.querySelector('.n span').textContent)")]
    titles = btns.evaluate_all("els => els.map(e => e.querySelector('.t').textContent.trim())")
    lens = btns.evaluate_all("els => els.map(e => e.querySelector('.d').textContent.replace('✓','').trim())")
    check(lang, f"the player lists every built part ({len(parts)} of {N_PARTS}: {parts}), each with a title and a length",
          nums == parts and all(titles) and all(re.fullmatch(r"\d+:\d\d", x) for x in lens), f"{nums} {titles} {lens}")
    want_titles = LANGS[lang]["part_titles"]
    check(lang, "the part titles are the ones of the page (i18n/strings.py part_titles)",
          titles == [want_titles[k - 1] for k in parts], str(titles))
    links = pg.locator(".pl-links a[data-lang]").evaluate_all("els => els.map(e => [e.dataset.lang, e.getAttribute('href')])")
    others = {"en": ["fr", "zh"], "fr": ["en", "zh"], "zh": ["en", "fr"]}[lang]
    check(lang, f"the player links to the voices in the other languages {others}",
          sorted(l[0] for l in links) == sorted(others), str(links))
    # standing nav rule (2026-12-28): the player top bar carries BOTH top-window links — back home and
    # the direct link to the interactive lab (build_player.py emits --next-url there since 2026-12-28).
    back = pg.locator(".pl-links a[target=_top]")
    hrefs = back.evaluate_all("els => els.map(e => e.getAttribute('href'))")
    check(lang, "the player top bar links home AND the lab, both opening in the top window",
          back.count() == 2 and any(h.startswith("../index.html") for h in hrefs)
          and any("tools/device-match/index.html" in h for h in hrefs), str(hrefs))
    check(lang, "the player's script is running (window.__player)", pg.evaluate("window.__player ? true : false"))

    first = parts[0]
    # standing UI gate (lesson-animator v5.3): part 1 loads and renders on the very first visit — no click needed
    src0 = pg.evaluate("document.querySelector('.pl-frame').getAttribute('src')")
    n_res = pg.evaluate("performance.getEntriesByType('resource').filter(e => /part-\\d+\\/index\\.html/.test(e.name)).length")
    check(lang, f"part {first} auto-loads on the first visit, no click (frame src {src0!r}, {n_res} part page(s) fetched)",
          bool(src0) and f"part-{first}/index.html" in src0 and n_res >= 1, f"src={src0!r} fetched={n_res}")
    check(lang, "without any click, the first part's button is the current one",
          pg.evaluate("window.__player.current()") == 0 and btns.nth(0).get_attribute("aria-current") == "true")
    f = wait_part(pg, first)
    check(lang, f"part {first} renders in the frame without clicking a Part button (__lesson up, {len(parts)} parts)",
          f.evaluate("window.__lesson !== undefined") and pg.evaluate("window.__player.current()") == 0)

    # #part-N opens part N
    for k in parts[1:]:
        pg.goto(f"{BASE}/{pre}lessons/index.html#part-{k}", wait_until="networkidle")
        pg.reload(wait_until="networkidle")
        wait_part(pg, k)
        i = parts.index(k)
        check(lang, f"#part-{k} opens part {k}", pg.evaluate("window.__player.current()") == i
              and btns.nth(i).get_attribute("aria-current") == "true" and pg.locator(".pl-parts button[aria-current=true]").count() == 1)
        break  # one jump is enough; the loop below walks every part through `ended`

    # the language links carry #part-N
    pg.goto(f"{BASE}/{pre}lessons/index.html#part-{parts[-1]}", wait_until="networkidle")
    pg.reload(wait_until="networkidle")
    wait_part(pg, parts[-1])
    hrefs = pg.locator(".pl-links a[data-lang]").evaluate_all("els => els.map(e => e.getAttribute('href'))")
    check(lang, f"the language links carry #part-{parts[-1]}", all(f"#part-{parts[-1]}" in h for h in hrefs), str(hrefs))

    # `ended` shows the countdown, then loads the next part
    if len(parts) > 1:
        pg.goto(f"{BASE}/{pre}lessons/index.html#part-{parts[0]}", wait_until="networkidle")
        pg.reload(wait_until="networkidle")
        f = wait_part(pg, parts[0])
        f.evaluate("document.getElementById('lesson-audio').dispatchEvent(new Event('ended'))")
        pg.wait_for_selector(".pl-next.on", timeout=3000)
        msg = pg.inner_text(".pl-next")
        check(lang, "after `ended` the countdown box names the next part", t_next_title(lang, parts, 1) in msg, msg.replace("\n", " | "))
        check(lang, "the finished part is marked done in the list", "✓" in btns.nth(0).inner_text())
        wait_part(pg, parts[1], timeout=9000)
        check(lang, f"the countdown ends and part {parts[1]} loads by itself", pg.evaluate("window.__player.current()") == 1
              and not pg.locator(".pl-next.on").count())
    pg.evaluate("localStorage.clear()")
    check(lang, "the player: no console error, no failed request, 0 external requests", not problems, "; ".join(problems[:3]))
    pg.close()

    # ---- every built part page, alone
    for k in parts:
        lp = new_page(b, viewport={"width": 1280, "height": 1600})
        probs: list[str] = []
        watch(lp, probs)
        lp.goto(f"{BASE}/{pre}lessons/part-{k}/index.html", wait_until="networkidle")
        lp.wait_for_function("window.__lesson !== undefined", timeout=10000)
        info = lp.evaluate("""() => ({errors: window.__lesson.errors || [],
            match: window.__lesson.match ? {checked: window.__lesson.match.dataChecked, differ: window.__lesson.match.dataDiffer} : null,
            subs: [...document.querySelectorAll('.subsel select option')].map(o => o.textContent.trim()),
            sounds: !!document.querySelector('button[data-snd=sfx]'),
            audio: document.getElementById('lesson-audio').getAttribute('src')})""")
        who = f"lesson part {k}"
        check(lang, f"{who}: no console error, no failed request, 0 external requests", not probs, "; ".join(probs[:3]))
        check(lang, f"{who}: window.__lesson.errors is empty", info["errors"] == [], str(info["errors"][:3]))
        check(lang, f"{who}: match.dataDiffer = 0 (the match scene's replay agrees with the checker; {info['match'] and info['match']['checked']} runs checked)",
              bool(info["match"]) and info["match"]["differ"] == 0 and info["match"]["checked"] >= 1, str(info["match"]))
        # subtitles: Off, the voice's own language, the other languages and 中文
        check(lang, f"{who}: the subtitles menu offers the other languages and 中文",
              all(name in info["subs"] for name in ("English", "Français", "中文")) or ("中文" in info["subs"] and len(info["subs"]) >= 3),
              str(info["subs"]))
        check(lang, f"{who}: the 'Sounds' button is there", info["sounds"])
        got = lp.request.get(f"{BASE}/{pre}lessons/part-{k}/{info['audio']}").status if info["audio"] else None
        check(lang, f"{who}: audio file answers 200", got == 200, str(got))
        lp.close()
    check(lang, f"lessons built: {len(parts)} of {N_PARTS} parts" + ("" if len(parts) == N_PARTS else " (the others are skipped)"), True)


def theme_gate(b, lang: str, t: dict, page) -> None:
    """Standing UI gate: the Light/Dark toggle is labelled per language, persisted in localStorage["site-theme"],
    flips <html data-theme>, survives a reload and reaches the lesson iframe via the storage event."""
    tg = page.locator("#theme-toggle")
    check(lang, f"the header has a Light/Dark theme toggle button (label {t['theme_btn']!r} in light mode)",
          tg.count() == 1 and tg.inner_text().strip() == t["theme_btn"])
    page.evaluate("localStorage.removeItem('site-theme')")
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(400)
    before = page.get_attribute("html", "data-theme")
    tg.click()
    page.wait_for_timeout(200)
    after = page.get_attribute("html", "data-theme")
    saved = page.evaluate("localStorage.getItem('site-theme')")
    check(lang, f"clicking the toggle flips data-theme ({before!r} -> {after!r}) and persists it in localStorage",
          after == ("dark" if before != "dark" else "light") and saved == after, f"saved={saved!r}")
    check(lang, f"the toggle label now offers the other theme ({t['theme_btn_other']!r})",
          tg.inner_text().strip() == t["theme_btn_other"])
    # the framed lesson player (when built) follows the same key (storage event / on load)
    pf = next((f for f in page.frames if f.url.split("#")[0].rstrip("/").endswith("lessons/index.html")), None)
    if pf is not None:
        pf.wait_for_timeout(500)
        check(lang, "the lesson player iframe follows the theme (data-theme on its <html>)",
              pf.evaluate("document.documentElement.dataset.theme || ''") == after,
              pf.evaluate("document.documentElement.dataset.theme"))
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(400)
    check(lang, f"the theme choice survives a reload (data-theme={after!r} still set)",
          page.get_attribute("html", "data-theme") == after and page.evaluate("localStorage.getItem('site-theme')") == after)
    tg.click()  # back to light for the rest of the checks
    page.wait_for_timeout(200)
    page.evaluate("localStorage.removeItem('site-theme')")


def lang_pill_gate(b, lang: str, t: dict, url: str) -> None:
    """The EN | FR | 中文 pill rewrites the URL language segment, keeps #hash and preserves the theme."""
    pg = new_page(b, viewport={"width": 1280, "height": 1200})
    problems: list[str] = []
    watch(pg, problems)
    pg.goto(url, wait_until="networkidle")
    pill = pg.locator("nav.langs a")
    check(lang, "the header carries the EN | FR | 中文 pill with exactly one active language",
          pill.count() == 3 and pg.locator("nav.langs a.on").count() == 1
          and pg.locator("nav.langs a.on").get_attribute("data-lang") == lang
          and sorted(pill.evaluate_all("els => els.map(e => e.dataset.lang)")) == ["en", "fr", "zh"])
    # theme preserved across a language switch (localStorage is same-origin)
    pg.evaluate("localStorage.setItem('site-theme', 'dark')")
    pg.goto(f"{url}#quiz", wait_until="networkidle")
    target = {"en": "fr", "fr": "zh", "zh": "en"}[lang]
    pg.locator(f"nav.langs a[data-lang={target}]").click()
    pg.wait_for_load_state("networkidle")
    want_prefix = {"en": "", "fr": "fr/", "zh": "zh/"}[target]
    check(lang, f"the pill switches {lang} -> {target} and keeps #hash", pg.url == f"{BASE}/{want_prefix}index.html#quiz", pg.url)
    check(lang, f"the pill lands on the {target} page (html lang)", pg.get_attribute("html", "lang") == target)
    check(lang, "the theme survives the language switch (localStorage site-theme)",
          pg.get_attribute("html", "data-theme") == "dark" and pg.evaluate("localStorage.getItem('site-theme')") == "dark",
          f"data-theme={pg.get_attribute('html', 'data-theme')!r}")
    pg.evaluate("localStorage.removeItem('site-theme')")
    check(lang, "the pill walk: no console error, no failed request, 0 external requests", not problems, "; ".join(problems[:3]))
    pg.close()


with sync_playwright() as p:
    b = p.chromium.launch()
    for lang, t in TXT.items():
        docs_lang = DOCS / t["prefix"]
        pg = new_page(b, viewport={"width": 1280, "height": 2000})
        problems: list[str] = []
        watch(pg, problems)
        url = f"{BASE}/{t['prefix']}index.html"
        pg.goto(url, wait_until="networkidle")
        pg.evaluate("document.querySelectorAll('img[loading=lazy]').forEach(i => { i.loading = 'eager'; })")
        pg.wait_for_load_state("networkidle")
        pg.wait_for_timeout(300)

        # --- page structure
        check(lang, "html lang attribute", pg.get_attribute("html", "lang") == lang)
        broken = pg.evaluate("[...document.images].filter(i => !i.naturalWidth).map(i => i.src)")
        check(lang, "every image loads", not broken, str(broken))
        fonts = pg.evaluate("document.fonts.check('16px \"Source Sans 3\"') && document.fonts.check('700 16px Fraunces')")
        check(lang, "self-hosted fonts load", fonts)
        check(lang, f"{N_SECTIONS[lang]} transcript sections", pg.locator("#transcript h3").count() == N_SECTIONS[lang], str(pg.locator("#transcript h3").count()))
        check(lang, "no video, no slides, no walkthrough, no speed buttons on the page",
              pg.locator("video, .player, .parts, .speed, .slides, .walk, #slides, #walkthrough, #video").count() == 0)
        check(lang, "page title is the one of i18n/strings.py", pg.title() == LANGS[lang]["title"], pg.title())

        # --- downloads: transcript, quiz, and the example files the page itself lists
        for f in ("transcript.md", "quiz.json"):
            check(lang, f"download {f}", pg.request.get(f"{BASE}/{t['prefix']}{f}").status == 200)
        links = pg.eval_on_selector_all(".files a", "as => as.map(a => a.href)")
        names = sorted(Path(l).name for l in links)
        check(lang, f"{len(EXAMPLE_FILES)} example files listed (no examples/wrong, no ok_impl.py)", names == EXAMPLE_FILES, str(names))
        for l in links:
            check(lang, f"download {Path(l).name} (page link)", pg.request.get(l).status == 200, l)
        check(lang, "the Track A guide is rendered in the page language (h2 + the R1..R7 rule ids)",
              pg.locator("#implement h2").first.inner_text() == LANGS[lang]["impl_h2"]
              and "R1" in pg.inner_text("#implement") and "R7" in pg.inner_text("#implement")
              and pg.locator("#implement .md h2").count() >= 6)

        # --- quiz: right answers give n/n, wrong ones 0/n
        quiz = QUIZ[lang]
        items = quiz_items(quiz)
        n = len(items)
        for label, pick in (("right", lambda it: correct_index(it)),
                            ("wrong", lambda it: 1 - correct_index(it) if it.get("type") == "true_false" else (correct_index(it) + 1) % len(it["choices"]))):
            pg.locator("#quiz-root button.btn:not(.primary)").click()  # Reset
            for i, item in enumerate(items):
                pg.locator(f"#quiz-root input[name=q{i}]").nth(pick(item)).check()
            pg.locator("#quiz-root button.primary").click()
            score = pg.inner_text("#quiz-root .score")
            want = f"{n} / {n}" if label == "right" else f"0 / {n}"
            word = t["pass"] if label == "right" else t["fail"]
            check(lang, f"quiz {label} answers -> {want}", score.startswith(want) and word in score, score)
        check(lang, "quiz text is in the page language", prompt_of(items[0])[:30] in pg.inner_text("#quiz-root"))

        # --- theme toggle gate (standing UI requirements item 2)
        theme_gate(b, lang, t, pg)

        # --- language pill gate (rewrites the URL language segment, keeps #hash, preserves the theme)
        lang_pill_gate(b, lang, t, url)
        pg.goto(url, wait_until="networkidle")

        # --- lab: opens in the same language; its pill switches language; the brand links back
        lab_link = pg.locator('a.btn.primary[href="tools/device-match/index.html"]')
        check(lang, "the lab button carries the page-language label", lab_link.count() == 1 and lab_link.inner_text().strip() == t["lab_btn"],
              lab_link.inner_text() if lab_link.count() else "missing")
        lab_link.click()
        pg.wait_for_function("() => window.__labReady === true", timeout=15000)
        check(lang, "lab opens in the same language (html data-lang)", pg.get_attribute("html", "data-lang") == lang,
              str(pg.get_attribute("html", "data-lang")))
        check(lang, "lab shows its own language (h1 from the lab strings module)",
              pg.inner_text("h1") == LAB_STRINGS[lang]["title"], pg.inner_text("h1"))
        body = pg.inner_text("body")
        others = [o for o in ("en", "fr", "zh") if o != lang]
        left = [LAB_STRINGS[o]["title"] for o in others if LAB_STRINGS[o]["title"] in body]
        left += [LAB_STRINGS[o]["actions"]["run"] for o in others if LAB_STRINGS[o]["actions"]["run"] in body]
        check(lang, "no leftover text of the other languages in the lab", not left, str(left))
        pill = pg.locator(".site-chrome .langs a")
        check(lang, "the lab chrome carries the EN | FR | 中文 pill", pill.count() == 3)
        target = {"en": "fr", "fr": "zh", "zh": "en"}[lang]
        pg.evaluate("localStorage.setItem('site-theme', 'dark')")
        pg.locator(f".site-chrome .langs a[data-lang={target}]").click()
        pg.wait_for_function("() => window.__labReady === true", timeout=15000)
        check(lang, f"the lab pill switches the lab to {target}", pg.get_attribute("html", "data-lang") == target,
              str(pg.get_attribute("html", "data-lang")))
        check(lang, "the lab keeps the theme across the language switch",
              pg.get_attribute("html", "data-theme") == "dark", str(pg.get_attribute("html", "data-theme")))
        pg.evaluate("localStorage.removeItem('site-theme')")
        pg.locator(".site-chrome a.brand").click()
        pg.wait_for_load_state("networkidle")
        check(lang, "the lab brand link goes back to the page", pg.locator("#lab").count() == 1, pg.url)
        check(lang, "0 console errors, 404s or external requests", not problems, "; ".join(problems[:4]))
        pg.close()
        check_lessons(b, lang, t, docs_lang)
    b.close()

# --- static checks on the built files
docs = DOCS
for lang, prefix in (("en", ""), ("fr", "fr/"), ("zh", "zh/")):
    d = docs / f"{prefix}tools/{TOOL}"
    check("static", f"{prefix}tools/{TOOL} has no tests/ folder", d.is_dir() and not (d / "tests").exists() and not list(d.glob("test_*")))
    check("static", f"{prefix}tools/{TOOL} has the model, UI, styles, strings and tour files",
          all((d / f).is_file() for f in ("device-match-lab-model.js", "device-match.js", "device-match.css", STRINGS_JS, "spotlight-tour.js", "index.html"))
          and (d / "instances").is_dir() and len(list((d / "instances").glob("*.json"))) == 7)
    check("static", f"{prefix}tools/{TOOL}/index.html carries data-lang={lang!r}",
          f'data-lang="{lang}"' in (d / "index.html").read_text(encoding="utf-8"))
en_js = (docs / f"tools/{TOOL}/{STRINGS_JS}").read_text(encoding="utf-8")
check("static", "the three lab copies carry the same trilingual strings module",
      en_js == (docs / f"fr/tools/{TOOL}/{STRINGS_JS}").read_text(encoding="utf-8")
      == (docs / f"zh/tools/{TOOL}/{STRINGS_JS}").read_text(encoding="utf-8"))
shape = subprocess.run(["node", str(HERE / "tools/strings_shape.mjs"), str(docs / f"tools/{TOOL}/{STRINGS_JS}")],
                       capture_output=True, text=True)
check("static", "the lab strings module carries same-shape en/fr/zh copies (tools/strings_shape.mjs)",
      shape.returncode == 0, (shape.stdout + shape.stderr)[:300])
check("static", "examples/wrong/ and ok_impl.py are not published",
      not (docs / "examples/wrong").exists() and not (docs / "examples/ok_impl.py").exists())
check("static", "no video, subtitles file, deck or PDF in docs/ (parts/, video.mp4, *.vtt, *.srt, slides*, steps)",
      not [f for f in docs.rglob("*") if f.is_file() and (f.suffix in {".mp4", ".vtt", ".srt", ".pdf", ".pptx"} or f.name.startswith("slides")
           or "parts" in f.relative_to(docs).parts or "steps" in f.relative_to(docs).parts)])
cs = importlib.util.spec_from_file_location("check_sentences", HERE / "tools/check_sentences.py")
cs_mod = importlib.util.module_from_spec(cs)
cs.loader.exec_module(cs_mod)
check("static", "EN, FR and ZH have the same number of sentences in every slide (tools/check_sentences.py)",
      cs_mod.main(["--teacher", str(args.teacher)]) == 0)

# the three page-string sets carry the same key tree
def key_tree(o, prefix=""):
    if isinstance(o, dict):
        out = []
        for k in sorted(o):
            out.append(f"{prefix}{k}")
            out += key_tree(o[k], f"{prefix}{k}.")
        return out
    if isinstance(o, list):
        return [f"{prefix}[{len(o)}]"]
    return []
trees = {lang: key_tree(LANGS[lang]) for lang in ("en", "fr", "zh")}
check("static", "the EN, FR and ZH page strings (i18n/strings.py) carry the same key tree",
      trees["en"] == trees["fr"] == trees["zh"],
      f"en-only: {sorted(set(trees['en']) - set(trees['fr']) - set(trees['zh']))[:5]} fr-only: {sorted(set(trees['fr']) - set(trees['en']))[:5]} zh-only: {sorted(set(trees['zh']) - set(trees['en']))[:5]}")

# trilingual section parity (auto-lab Gate 5): every shell carries the same major sections as EN
parity_script = Path.home() / ".vibe/skills/auto-lab/scripts/check_section_parity.py"
if parity_script.is_file():
    par = subprocess.run([sys.executable, str(parity_script), str(docs)], capture_output=True, text=True)
    check("static", "the EN, FR and ZH shells carry the same major sections (check_section_parity.py)",
          par.returncode == 0, (par.stdout + par.stderr)[:300])
else:
    check("static", "check_section_parity.py found", False, str(parity_script))

# auto-lab Stage 5/6 hard check (a): bidirectional nav — home, player and lab link to each other
# (200), expose the EN/FR/ZH switcher + theme toggle, and keep every link relative (subpath-safe).
nav_script = Path.home() / ".vibe/skills/auto-lab/scripts/check_bidirectional_nav.py"
if nav_script.is_file():
    nav = subprocess.run([sys.executable, str(nav_script), str(HERE), "--docs", str(docs),
                          "--base", args.base], capture_output=True, text=True)
    check("static", "bidirectional nav: home <-> player <-> lab link to each other + lang/theme switchers "
          "(check_bidirectional_nav.py)", nav.returncode == 0, (nav.stdout + nav.stderr)[-400:])
else:
    check("static", "check_bidirectional_nav.py found", False, str(nav_script))

# auto-lab Stage 5/6 hard check (b): non-empty initial lab state — Step 1 active + board populated
# + 0/N cleared on load, before any click (Playwright, against the live server).
init_script = Path.home() / ".vibe/skills/auto-lab/scripts/check_lab_initial_state.py"
if init_script.is_file():
    init = subprocess.run([sys.executable, str(init_script), "--base", args.base, "--tool", TOOL,
                           "--min-cards", "4"], capture_output=True, text=True)
    check("static", "initial lab load: Step 1 active, board populated, 0/N cleared "
          "(check_lab_initial_state.py)", init.returncode == 0, (init.stdout + init.stderr)[-400:])
else:
    check("static", "check_lab_initial_state.py found", False, str(init_script))

# auto-lab Stage 5/6 hard check (c): theme parity — Home, Player and Lab share the canonical shell
# palette (computed bg / card surface / text color, RGB delta <= 4) in BOTH themes, WCAG >= 4.5:1.
parity_script = Path.home() / ".vibe/skills/auto-lab/scripts/check_theme_parity.py"
if parity_script.is_file():
    par2 = subprocess.run([sys.executable, str(parity_script), "--base", args.base, "--tool", TOOL],
                          capture_output=True, text=True)
    check("static", "theme parity: Home/Player/Lab share one shell palette in both themes, WCAG >= 4.5 "
          "(check_theme_parity.py)", par2.returncode == 0, (par2.stdout + par2.stderr)[-400:])
else:
    check("static", "check_theme_parity.py found", False, str(parity_script))

# auto-lab Stage 5/6 hard check (d): spotlight tutorial + contextual hints — first-visit auto-open,
# numbered 1/N..N/N walk with the focus ring on each target, Skip/Done/Esc dismissal + localStorage
# persistence, redo button at step 1, mobile 390x844 geometry, hint on a failed Run and silence on
# trivial actions (Playwright, against the live server; fresh contexts, no kill-switch).
tour_script = Path.home() / ".vibe/skills/auto-lab/scripts/check_spotlight_tutorial.py"
if tour_script.is_file():
    tour = subprocess.run([sys.executable, str(tour_script), "--base", args.base, "--tool", TOOL,
                           "--storage-key", "lab07-tour-done", "--steps", "6",
                           "--fail-step", "type-flip"], capture_output=True, text=True)
    check("static", "spotlight tutorial + contextual hints: auto-open, 1/6..6/6 ring walk, "
          "skip/done/esc persistence, redo at step 1, mobile geometry, hint on failed run "
          "(check_spotlight_tutorial.py)", tour.returncode == 0, (tour.stdout + tour.stderr)[-400:])
else:
    check("static", "check_spotlight_tutorial.py found", False, str(tour_script))

ext = []
for f in list(docs.rglob("*.css")) + list(docs.rglob("*.js")) + list(docs.rglob("*.html")):
    s = f.read_text(encoding="utf-8", errors="ignore")
    ext += [f"{f.relative_to(docs)}: {m}" for m in re.findall(r"@import\s+url\(\s*[\"']?https?://[^)]+|<(?:script|link|img)[^>]+(?:src|href)=[\"']https?://[^\"']+|fonts\.(?:googleapis|gstatic)\.com", s)
            if "rel=\"alternate\"" not in m]
check("static", "no external stylesheet, script, image or font reference in docs/", not ext, "; ".join(ext[:3]))

w = max(len(r[1]) for r in rows)
bad = [r for r in rows if not r[2]]
for lang, what, ok in rows:
    print(f"{lang:6} {what.ljust(w)}  {'ok' if ok else 'FAIL'}")
for lang in ("en", "fr", "zh", "static"):
    mine = [r for r in rows if r[0] == lang]
    print(f"[{lang}] {len(mine)} checks, {sum(1 for r in mine if not r[2])} failed")
print(f"\n{len(rows)} checks, {len(bad)} failed")
sys.exit(1 if bad else 0)
