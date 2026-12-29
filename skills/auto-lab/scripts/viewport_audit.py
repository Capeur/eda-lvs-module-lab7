#!/usr/bin/env python3
"""Viewport visual audit (mobile portrait/landscape AND desktop): capture screenshots at
390x844 + 844x390 + 1280x800, light+dark, for shell home, lesson player, and interactive
lab. Works across all 3 repos. (Renamed from mobile_audit.py 2026-12-22 — the old name
caused a blind spot: a desktop-only regression shipped because nobody ran a "mobile"
audit for a desktop change. mobile_audit.py remains as a thin alias.)

v5.10.0 additions (2026-12-22): inside-iframe player assertions at 390x844:
  a) Stage width >= 85% of the 390px viewport (fails if nested boxes shrink the video)
  b) Every visible button/select/input inside the lesson iframe has
     rect.right <= iframeWidth and rect.left >= 0 (fails on right-edge clipping)
  c) Fresh 390x844 element-level screenshot of the .player card for visual inspection

v5.10.1 additions (2026-12-22): DESKTOP transport regression assertions at 1280x800
(inside the lesson part iframe, via both the player page and the shell page):
  a) .scrub width >= 70% of the .player width (v5.10.0 bug: crushed to ~30-48px / ~5%)
  b) .time renders on a single line (height <= 28px; v5.10.0 bug: 40px / 3 lines)
  c) Every Row-2 control (play, time, seg, opts buttons, fsbtn) aligns on a single
     row (vertical centers within 4px), .opts children on a single row (no "Sounds"
     stray wrap), .scrub on its own row above, zero right-edge clipping vs the
     transport content box, AND left-to-right order play < time < seg < opts < fsbtn
     (catches visual misordering that geometry-only checks miss).
  d) Fresh 1280x800 element-level screenshots of .player and .transport.

v5.11.0 additions (2026-12-22): Hybrid Adaptive Mobile Video gates (lesson-animator
v5.11.0 — smart fullscreen + landscape lock + iOS pseudo-fullscreen + automatic
landscape theater mode). ALL validated to FAIL on pre-v5.11.0 builds first:
  a) iframe allow attrs: the shell .lesson-player iframe AND the player .pl-frame
     iframe carry allowfullscreen and allow="...fullscreen..." (native Fullscreen
     API inside nested iframes requires the allow chain).
  b) Phone landscape (844x390) inside-iframe theater audit, via the player page AND
     the shell page, per language: the part iframe viewport is viewport-locked
     (<= 390px phone height + 2 — pre-v5.11.0 it is content-sized ~1000px+), the
     stage keeps a readable 16:9 ratio and is >= 150px tall, stage + captions +
     transport all fit inside the part viewport (zero vertical clipping), captions
     never overlap the transport, zero horizontal overflow, zero clipped controls;
     fresh 844x390 screenshots (page + .player element).
  c) Pseudo-fullscreen fallback test at 390x844 via the shell page (full chain):
     requestFullscreen/webkitRequestFullscreen are stubbed to REJECT (iPhone Safari
     simulation), then clicking .fsbtn must activate html.pseudo-fs on the PART page,
     relay through the PLAYER (.pl-frame position:fixed) up to the SHELL
     (.lesson-player position:fixed + body scroll locked), show the localized
     rotate hint in portrait — and a second click must cleanly restore every level.
  d) Fresh element-level screenshots at 844x390 landscape, 390x844 portrait and
     1280x800 desktop for visual inspection.

Usage: python3 viewport_audit.py <repo_dir> --out <dir> [--port N] [--lessons-only]
  --lessons-only: skip the shell-home and lab surfaces (engine-only rollouts); the
  player page + all inside-iframe assertions (portrait + desktop) still run. The
  shell-dependent v5.11.0 gates (shell allow attrs, via-shell landscape audit,
  shell leg of the pseudo-fs chain) are skipped too.
Exit 0 = all assertions pass, 1 = any failure.
"""
import argparse, subprocess, sys, time, os, signal, json
from pathlib import Path
from playwright.sync_api import sync_playwright

SERVE = str(Path(__file__).resolve().parent.parent.parent / "lesson-animator" / "scripts" / "serve.py")

VIEWPORTS = {
    "portrait": {"width": 390, "height": 844},
    "landscape": {"width": 844, "height": 390},
}
DESKTOP_VIEWPORT = {"width": 1280, "height": 800}   # v5.10.1 desktop transport regression pass
THEMES = ["light", "dark"]
LANGS = {"en": "", "fr": "fr/", "zh": "zh/"}

# Lab UX v2 spotlight tour (auto-lab/reference/spotlight-tour.js) auto-opens on a
# first visit; its backdrop would intercept this audit's interactions with lab
# surfaces and its fixed popover would pollute layout screenshots. Preset the
# audit kill-switch in every page (init scripts apply to child iframes too).
# check_spotlight_tutorial.py verifies the real first-visit behavior separately.
TOUR_KILL_SCRIPT = "try { localStorage.setItem('spotlight-tour-disabled','1'); } catch (e) {}"

# v5.10.0 thresholds
MIN_STAGE_PCT = 85  # stage must be >= 85% of viewport width at 390px
# v5.10.1 desktop thresholds
MIN_SCRUB_PCT_DESKTOP = 70   # .scrub >= 70% of the .player width on desktop
MAX_TIME_HEIGHT_DESKTOP = 28 # .time single line (height <= 28px)
ROW_CENTER_TOLERANCE = 4     # px — row-2 controls share one line (centers within tolerance)


def start_server(docs: Path, port: int):
    proc = subprocess.Popen(
        [sys.executable, SERVE, str(docs), str(port)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    time.sleep(1.5)
    return proc


def audit_player_iframe(page, outdir: Path, tag: str) -> list:
    """Inside-iframe assertions on the lesson part page (v5.10.0).
    Returns list of (check_name, ok, detail) tuples."""
    checks = []
    # Find the part frame inside the player
    part_frame = None
    for f in page.frames:
        if "/part-" in f.url and f.url.endswith("index.html"):
            part_frame = f
            break
    if not part_frame:
        checks.append(("part-frame-found", False, "no part iframe found"))
        return checks
    checks.append(("part-frame-found", True, part_frame.url.split("/")[-2]))

    try:
        part_frame.wait_for_function("window.__lesson !== undefined", timeout=10000)
    except Exception:
        checks.append(("lesson-loaded", False, "window.__lesson timeout"))
        return checks
    checks.append(("lesson-loaded", True, ""))

    result = part_frame.evaluate("""() => {
        const vw = window.innerWidth;
        const stage = document.querySelector('.stage');
        const sr = stage ? stage.getBoundingClientRect() : null;
        const clipped = [];
        document.querySelectorAll('button, select, input, .seg, .volbox, .subsel, .fsbtn').forEach(el => {
            const r = el.getBoundingClientRect();
            const cs = getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden' || r.width === 0) return;
            if (r.right > vw + 1 || r.left < -1) {
                clipped.push({
                    tag: el.tagName,
                    cls: (el.className && el.className.baseVal !== undefined) ? el.className.baseVal : (el.className || ''),
                    left: Math.round(r.left), right: Math.round(r.right),
                    text: (el.textContent || el.getAttribute('aria-label') || '').trim().slice(0, 30),
                });
            }
        });
        const transport = document.querySelector('.transport');
        return {
            vw,
            stageWidth: sr ? Math.round(sr.width) : 0,
            stagePct: sr ? Math.round(sr.width / vw * 100) : 0,
            transportHeight: transport ? Math.round(transport.getBoundingClientRect().height) : 0,
            clippedCount: clipped.length,
            clipped: clipped,
            hasFsbtn: !!document.querySelector('.fsbtn'),
        };
    }""")

    # (a) Stage width >= 85% of viewport
    ok_a = result["stagePct"] >= MIN_STAGE_PCT
    checks.append(("stage-width>=85pct", ok_a,
                   f"{result['stageWidth']}px/{result['vw']}px={result['stagePct']}%"))

    # (b) Zero clipped controls inside the iframe
    ok_b = result["clippedCount"] == 0
    detail_b = f"{result['clippedCount']} clipped" if ok_b else json.dumps(result["clipped"][:3])
    checks.append(("zero-clipped-controls", ok_b, detail_b))

    # (c) Fullscreen button present (v5.10.0)
    checks.append(("fullscreen-button", result["hasFsbtn"], ""))

    # Save element-level screenshot of the .player card (frame.locator auto-scrolls it into
    # view — an outer page.screenshot after an inner scrollIntoView does NOT frame the player).
    try:
        part_frame.locator(".player").screenshot(path=str(outdir / f"{tag}_player_iframe.png"))
    except Exception:
        pass

    checks.append(("transport-height", True, f"{result['transportHeight']}px"))
    return checks


def audit_player_iframe_desktop(page, outdir: Path, tag: str) -> list:
    """Desktop (1280x800) inside-iframe transport regression assertions (v5.10.1).
    Catches the v5.10.0 desktop grid regression: crushed .scrub, vertically-wrapped
    .time, and .opts controls wrapping onto stray rows. Returns (check_name, ok, detail)."""
    checks = []
    part_frame = None
    for f in page.frames:
        if "/part-" in f.url and f.url.endswith("index.html"):
            part_frame = f
            break
    if not part_frame:
        checks.append(("desktop-part-frame-found", False, "no part iframe found"))
        return checks
    try:
        part_frame.wait_for_function("window.__lesson !== undefined", timeout=10000)
    except Exception:
        checks.append(("desktop-lesson-loaded", False, "window.__lesson timeout"))
        return checks

    result = part_frame.evaluate("""() => {
        const q = s => document.querySelector(s);
        const rect = el => el ? el.getBoundingClientRect() : null;
        const player = q('.player'), transport = q('.transport');
        const pr = rect(player), tr = rect(transport);
        if (!pr || !tr) return { error: 'no .player/.transport' };
        const tcs = getComputedStyle(transport);
        const contentLeft = tr.left + parseFloat(tcs.paddingLeft);
        const contentRight = tr.right - parseFloat(tcs.paddingRight);
        const scrub = rect(q('.scrub'));
        const time = rect(q('.time'));
        // Row-2 controls: play, time, seg, opts, fsbtn — vertically centered on one flex line
        const row2 = ['.play', '.time', '.seg', '.opts', '.fsbtn']
            .map(s => [s, rect(q(s))]).filter(([s, r]) => r && r.width > 0);
        const centers = row2.map(([s, r]) => r.top + r.height / 2);
        const singleRow = centers.length > 0 && (Math.max(...centers) - Math.min(...centers)) <= 4;
        // .opts children must also share one row (no "Sounds" stray second line)
        const optsKids = [...(q('.opts') ? q('.opts').children : [])]
            .filter(el => getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().width > 0);
        const kidCenters = optsKids.map(el => { const b = el.getBoundingClientRect(); return b.top + b.height / 2; });
        const optsSingleRow = kidCenters.length < 2 || (Math.max(...kidCenters) - Math.min(...kidCenters)) <= 4;
        // .scrub on its own row above row 2
        const scrubAbove = scrub && row2.length
            ? scrub.bottom <= Math.min(...row2.map(([s, r]) => r.top)) + 2 : false;
        // zero right-edge clipping vs the transport content box
        const clipped = [];
        document.querySelectorAll('.transport button, .transport select, .transport input, .transport .seg, .transport .volbox, .transport .subsel').forEach(el => {
            const b = el.getBoundingClientRect();
            const cs = getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden' || b.width === 0) return;
            if (b.right > contentRight + 1 || b.left < contentLeft - 1) {
                clipped.push({
                    cls: (el.className && el.className.baseVal !== undefined) ? el.className.baseVal : (el.className || el.tagName),
                    left: Math.round(b.left), right: Math.round(b.right),
                    contentLeft: Math.round(contentLeft), contentRight: Math.round(contentRight),
                });
            }
        });
        // Left-to-right visual order of row-2 controls (catches misordering that
        // geometry-only checks miss — e.g. fsbtn rendering between seg and opts because
        // flex flows in DOM order while the old grid placed it last via grid-area).
        const orderSel = ['.play', '.time', '.seg', '.opts', '.fsbtn'];
        const orderLefts = orderSel.map(s => { const el = q(s); const r = el ? el.getBoundingClientRect() : null; return r && r.width > 0 ? Math.round(r.left) : null; });
        const orderOk = orderLefts.every(v => v !== null) && orderLefts.every((v, i) => i === 0 || v > orderLefts[i - 1]);
        return {
            playerW: Math.round(pr.width),
            scrubW: scrub ? Math.round(scrub.width) : 0,
            scrubPct: scrub ? Math.round(scrub.width / pr.width * 1000) / 10 : 0,
            timeH: time ? Math.round(time.height) : 0,
            timeW: time ? Math.round(time.width) : 0,
            singleRow, optsSingleRow, scrubAbove,
            row2Count: row2.length,
            orderOk, orderLefts,
            clippedCount: clipped.length, clipped: clipped.slice(0, 4),
            partWidth: window.innerWidth,
        };
    }""")

    if "error" in result:
        checks.append(("desktop-transport-present", False, result["error"]))
        return checks

    # (a) .scrub >= 70% of the .player width
    ok_a = result["scrubPct"] >= MIN_SCRUB_PCT_DESKTOP
    checks.append(("desktop-scrub>=70pct", ok_a,
                   f"{result['scrubW']}px/{result['playerW']}px={result['scrubPct']}% (part width {result['partWidth']}px)"))

    # (b) .time single line (height <= 28px)
    ok_b = 0 < result["timeH"] <= MAX_TIME_HEIGHT_DESKTOP
    checks.append(("desktop-time-single-line", ok_b,
                   f"{result['timeW']}x{result['timeH']}px"))

    # (c) row 2 single row + opts single row + scrub above + zero clipping
    ok_c1 = result["singleRow"] and result["row2Count"] == 5
    checks.append(("desktop-row2-single-row", ok_c1,
                   f"{result['row2Count']}/5 controls, centers within 4px" if ok_c1 else "controls on multiple rows"))
    checks.append(("desktop-opts-single-row", result["optsSingleRow"],
                   "opts children on one row" if result["optsSingleRow"] else "opts children WRAPPED"))
    checks.append(("desktop-scrub-own-row", result["scrubAbove"], ""))
    ok_c2 = result["clippedCount"] == 0
    checks.append(("desktop-zero-clipping", ok_c2,
                   "0 clipped" if ok_c2 else json.dumps(result["clipped"])))
    # (c2) left-to-right visual order: play < time < seg < opts < fsbtn
    checks.append(("desktop-row2-order", result["orderOk"],
                   "play < time < seg < opts < fsbtn" if result["orderOk"]
                   else f"ORDER VIOLATED, left edges: {result['orderLefts']}"))

    # (d) fresh element-level desktop screenshots (frame.locator auto-scrolls into view)
    try:
        part_frame.locator(".player").screenshot(path=str(outdir / f"{tag}_desktop_player.png"))
        part_frame.locator(".transport").screenshot(path=str(outdir / f"{tag}_desktop_transport.png"))
    except Exception:
        pass
    return checks


def find_part_frame(page):
    """The lesson part iframe (nested: shell -> player -> part)."""
    for f in page.frames:
        if "/part-" in f.url and f.url.endswith("index.html"):
            return f
    return None


def find_player_frame(page):
    """The all-parts player iframe (docs/<lang>/lessons/index.html), when framed by the shell."""
    for f in page.frames:
        if "/lessons/index.html" in f.url:
            return f
    return None


def audit_iframe_allow_attrs(page, surface: str) -> list:
    """v5.11.0 (a): the lesson iframe carries allowfullscreen + allow="...fullscreen...".
    surface = "shell" (.lesson-player) or "player" (.pl-frame)."""
    sel = ".lesson-player" if surface == "shell" else ".pl-frame"
    res = page.evaluate("""(sel) => { const f = document.querySelector(sel);
        if (!f) return { found: false };
        return { found: true, allowfullscreen: f.hasAttribute('allowfullscreen'),
                 allow: f.getAttribute('allow') || '' }; }""", sel)
    ok = bool(res.get("found")) and bool(res.get("allowfullscreen")) and "fullscreen" in (res.get("allow") or "")
    return [(f"{surface}-iframe-allow-fs", ok, json.dumps(res))]


def audit_player_iframe_landscape(page, outdir: Path, tag: str) -> list:
    """v5.11.0 (b): phone landscape (844x390) inside-iframe theater-mode audit.
    The part iframe must be viewport-locked (<= the 390px phone height — pre-v5.11.0 it is
    content-sized ~1000px+, so the stage overflows the screen), the stage keeps a readable
    16:9 ratio and is >= 150px tall, and stage + captions + transport all fit inside the
    part viewport with zero horizontal overflow and zero clipped controls."""
    checks = []
    part_frame = find_part_frame(page)
    if not part_frame:
        return [("landscape-part-frame-found", False, "no part iframe found")]
    try:
        part_frame.wait_for_function("window.__lesson !== undefined", timeout=10000)
    except Exception:
        return [("landscape-lesson-loaded", False, "window.__lesson timeout")]
    result = part_frame.evaluate("""() => {
        const q = s => document.querySelector(s);
        const r = el => el ? el.getBoundingClientRect() : null;
        const vw = window.innerWidth, vh = window.innerHeight;
        const st = r(q('.stage')), tr = r(q('.transport')), cap = r(q('.captions'));
        const clipped = [];
        document.querySelectorAll('button, select, input, .seg, .volbox, .subsel, .fsbtn').forEach(el => {
            const b = el.getBoundingClientRect();
            const cs = getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden' || b.width === 0) return;
            if (b.right > vw + 1 || b.left < -1) {
                clipped.push({ cls: (el.className && el.className.baseVal !== undefined) ? el.className.baseVal : (el.className || el.tagName),
                               left: Math.round(b.left), right: Math.round(b.right) });
            }
        });
        return { vw, vh,
                 stageW: st ? Math.round(st.width) : 0, stageH: st ? Math.round(st.height) : 0,
                 stageBottom: st ? Math.round(st.bottom) : 0,
                 transportBottom: tr ? Math.round(tr.bottom) : 0, transportTop: tr ? Math.round(tr.top) : 0,
                 capBottom: cap ? Math.round(cap.bottom) : 0,
                 hOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                 clippedCount: clipped.length, clipped: clipped.slice(0, 3) };
    }""")
    PHONE_H = VIEWPORTS["landscape"]["height"]   # 390
    checks.append(("landscape-frame-vportlocked", 0 < result["vh"] <= PHONE_H + 2,
                   f"part iframe viewport {result['vh']}px <= {PHONE_H}px phone height (pre-v5.11.0: content-sized ~1000px+)"))
    aspect = result["stageW"] / max(1, result["stageH"])
    checks.append(("landscape-stage-16x9", abs(aspect - 16 / 9) <= 0.12,
                   f"{result['stageW']}x{result['stageH']} ratio {aspect:.3f}"))
    checks.append(("landscape-stage-large", result["stageH"] >= 150,
                   f"stage {result['stageH']}px tall (>= 150px readable)"))
    checks.append(("landscape-stage-fits", 0 < result["stageBottom"] <= result["vh"] + 1,
                   f"stage bottom {result['stageBottom']} <= viewport {result['vh']}"))
    checks.append(("landscape-transport-visible", 0 < result["transportBottom"] <= result["vh"] + 1,
                   f"transport bottom {result['transportBottom']} <= viewport {result['vh']}"))
    checks.append(("landscape-captions-no-overlap", result["capBottom"] <= result["transportTop"] + 1,
                   f"captions bottom {result['capBottom']} <= transport top {result['transportTop']}"))
    checks.append(("landscape-zero-h-overflow", result["hOverflow"] <= 1, f"h-overflow={result['hOverflow']}px"))
    checks.append(("landscape-zero-clipped", result["clippedCount"] == 0,
                   "0 clipped" if result["clippedCount"] == 0 else json.dumps(result["clipped"])))
    try:
        part_frame.locator(".player").screenshot(path=str(outdir / f"{tag}_landscape_part.png"))
        page.screenshot(path=str(outdir / f"{tag}_landscape_page.png"), full_page=False)
    except Exception:
        pass
    return checks


def audit_pseudo_fs(page, outdir: Path, tag: str, check_shell: bool = True) -> list:
    """v5.11.0 (c): pseudo-fullscreen fallback test (iPhone Safari simulation).
    Stub requestFullscreen/webkitRequestFullscreen to REJECT, click .fsbtn inside the part
    frame, and assert the pseudo-fullscreen state activates across part -> player -> shell
    (position:fixed + body scroll lock at the top level, localized rotate hint in portrait),
    then cleanly restores on a second click."""
    checks = []
    part_frame = find_part_frame(page)
    player_frame = find_player_frame(page)
    if not part_frame:
        return [("pseudofs-part-frame-found", False, "no part iframe found")]
    try:
        part_frame.wait_for_function("window.__lesson !== undefined", timeout=10000)
    except Exception:
        return [("pseudofs-lesson-loaded", False, "window.__lesson timeout")]
    # simulate iPhone Safari: native Fullscreen API rejects
    part_frame.evaluate("""() => {
        Element.prototype.requestFullscreen = function () { return Promise.reject(new Error('stubbed-denied')); };
        Element.prototype.webkitRequestFullscreen = function () { return Promise.reject(new Error('stubbed-denied')); };
    }""")
    part_frame.click(".fsbtn")
    page.wait_for_timeout(900)
    st = part_frame.evaluate("""() => ({ pseudo: document.documentElement.classList.contains('pseudo-fs'),
        hint: !!document.querySelector('.fs-rotate-hint'),
        hintText: (document.querySelector('.fs-rotate-hint span') || {}).textContent || '' })""")
    checks.append(("pseudofs-part-active", st["pseudo"], f"html.pseudo-fs on part page: {st['pseudo']}"))
    checks.append(("pseudofs-rotate-hint", st["hint"], f"portrait hint shown: {st['hintText']!r}"))
    if player_frame:
        ps = player_frame.evaluate("""() => { const f = document.querySelector('.pl-frame');
            return { pseudo: document.documentElement.classList.contains('pseudo-fs'),
                     frameCls: f ? f.classList.contains('pseudo-fs') : false,
                     pos: f ? getComputedStyle(f).position : '' }; }""")
        checks.append(("pseudofs-player-relay", ps["pseudo"] and ps["frameCls"] and ps["pos"] == "fixed", json.dumps(ps)))
    else:
        checks.append(("pseudofs-player-relay", False, "no player frame (top-level part page?)"))
    if check_shell:
        ss = page.evaluate("""() => { const f = document.querySelector('.lesson-player');
            return { pseudo: document.documentElement.classList.contains('pseudo-fs'),
                     frameCls: f ? f.classList.contains('pseudo-fs') : false,
                     pos: f ? getComputedStyle(f).position : '',
                     bodyOverflow: getComputedStyle(document.body).overflow }; }""")
        checks.append(("pseudofs-shell-relay",
                       ss["pseudo"] and ss["frameCls"] and ss["pos"] == "fixed" and ss["bodyOverflow"] == "hidden",
                       json.dumps(ss)))
    try:
        page.screenshot(path=str(outdir / f"{tag}_active.png"), full_page=False)
    except Exception:
        pass
    # second click: clean restore at every level
    part_frame.click(".fsbtn")
    page.wait_for_timeout(900)
    st2 = part_frame.evaluate("""() => ({ pseudo: document.documentElement.classList.contains('pseudo-fs'),
        hint: !!document.querySelector('.fs-rotate-hint') })""")
    checks.append(("pseudofs-part-restored", not st2["pseudo"] and not st2["hint"], json.dumps(st2)))
    if player_frame:
        ps2 = player_frame.evaluate("""() => { const f = document.querySelector('.pl-frame');
            return { pseudo: document.documentElement.classList.contains('pseudo-fs'),
                     pos: f ? getComputedStyle(f).position : '' }; }""")
        checks.append(("pseudofs-player-restored", not ps2["pseudo"] and ps2["pos"] != "fixed", json.dumps(ps2)))
    if check_shell:
        ss2 = page.evaluate("""() => { const f = document.querySelector('.lesson-player');
            return { pseudo: document.documentElement.classList.contains('pseudo-fs'),
                     pos: f ? getComputedStyle(f).position : '',
                     bodyOverflow: getComputedStyle(document.body).overflow }; }""")
        checks.append(("pseudofs-shell-restored", not ss2["pseudo"] and ss2["pos"] != "fixed" and ss2["bodyOverflow"] != "hidden",
                       json.dumps(ss2)))
    return checks


def audit_repo(repo: Path, outdir: Path, port: int, lessons_only: bool = False):
    docs = repo / "docs"
    outdir.mkdir(parents=True, exist_ok=True)
    server = start_server(docs, port)
    base = f"http://127.0.0.1:{port}"
    results = []
    all_checks = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for vp_name, vp in VIEWPORTS.items():
                for theme in THEMES:
                    for lang, prefix in LANGS.items():
                        ctx = browser.new_context(viewport=vp, has_touch=True, is_mobile=True)
                        page = ctx.new_page()
                        page.add_init_script(f"localStorage.setItem('site-theme','{theme}')")
                        page.add_init_script(TOUR_KILL_SCRIPT)
                        tag = f"{vp_name}_{theme}_{lang}"

                        # (a) Shell home (skipped with --lessons-only)
                        if not lessons_only:
                            try:
                                page.goto(f"{base}/{prefix}index.html", wait_until="networkidle", timeout=15000)
                                page.wait_for_timeout(800)
                                ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                                results.append((tag, "shell", f"h-overflow={ov}px", ov == 0))
                                page.screenshot(path=str(outdir / f"{tag}_shell.png"), full_page=False)
                            except Exception as e:
                                results.append((tag, "shell", f"ERROR: {str(e)[:80]}", False))

                        # (b) Lesson player + inside-iframe assertions (portrait only)
                        try:
                            page.goto(f"{base}/{prefix}lessons/index.html", wait_until="networkidle", timeout=15000)
                            page.wait_for_timeout(3000)
                            ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                            results.append((tag, "player", f"h-overflow={ov}px", ov == 0))
                            page.screenshot(path=str(outdir / f"{tag}_player.png"), full_page=False)

                            if vp_name == "portrait":
                                iframe_checks = audit_player_iframe(page, outdir, tag)
                                for name, ok, detail in iframe_checks:
                                    all_checks.append((tag, name, ok, detail))
                        except Exception as e:
                            results.append((tag, "player", f"ERROR: {str(e)[:80]}", False))

                        # (c) Interactive lab (skipped with --lessons-only)
                        if not lessons_only:
                            try:
                                tools_dir = docs / prefix / "tools"
                                tool = next(tools_dir.iterdir()).name if tools_dir.is_dir() else None
                                if tool:
                                    page.goto(f"{base}/{prefix}tools/{tool}/index.html", wait_until="networkidle", timeout=15000)
                                    page.wait_for_function("window.__lab !== undefined", timeout=10000)
                                    page.wait_for_timeout(800)
                                    ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                                    results.append((tag, "lab", f"h-overflow={ov}px", ov == 0))
                                    page.screenshot(path=str(outdir / f"{tag}_lab.png"), full_page=False)
                            except Exception as e:
                                results.append((tag, "lab", f"ERROR: {str(e)[:80]}", False))

                        ctx.close()

            # ---- v5.10.1 desktop transport regression pass (1280x800, light theme, per lang) ----
            # Via the player page (part iframe ~1000px) AND via the shell page (part iframe
            # ~948px) — the regression was observed through the shell at ~1280px.
            for lang, prefix in LANGS.items():
                for entry, url in [("player", f"{base}/{prefix}lessons/index.html"),
                                   ("shell", f"{base}/{prefix}index.html")]:
                    ctx = browser.new_context(viewport=DESKTOP_VIEWPORT)
                    page = ctx.new_page()
                    page.add_init_script("localStorage.setItem('site-theme','light')")
                    page.add_init_script(TOUR_KILL_SCRIPT)
                    tag = f"desktop_{entry}_{lang}"
                    try:
                        page.goto(url, wait_until="networkidle", timeout=15000)
                        page.wait_for_timeout(3000)
                        for name, ok, detail in audit_player_iframe_desktop(page, outdir, tag):
                            all_checks.append((tag, name, ok, detail))
                    except Exception as e:
                        all_checks.append((tag, "desktop-audit", False, f"ERROR: {str(e)[:80]}"))
                    ctx.close()

            # ---- v5.11.0 gates: iframe allow attrs, landscape theater, pseudo-fs fallback ----
            for lang, prefix in LANGS.items():
                # (a) iframe allow attrs (static HTML — fast, no lesson wait)
                surfaces = [("player", f"{base}/{prefix}lessons/index.html")]
                if not lessons_only:
                    surfaces.append(("shell", f"{base}/{prefix}index.html"))
                for surface, url in surfaces:
                    ctx = browser.new_context(viewport=DESKTOP_VIEWPORT)
                    page = ctx.new_page()
                    tag = f"allow_{surface}_{lang}"
                    try:
                        page.goto(url, wait_until="domcontentloaded", timeout=15000)
                        page.wait_for_timeout(400)
                        for name, ok, detail in audit_iframe_allow_attrs(page, surface):
                            all_checks.append((tag, name, ok, detail))
                    except Exception as e:
                        all_checks.append((tag, "allow-attrs", False, f"ERROR: {str(e)[:80]}"))
                    ctx.close()

                # (b) landscape 844x390 theater inside-iframe audit (light theme), via player AND shell
                entries = [("player", f"{base}/{prefix}lessons/index.html")]
                if not lessons_only:
                    entries.append(("shell", f"{base}/{prefix}index.html"))
                for entry, url in entries:
                    ctx = browser.new_context(viewport=VIEWPORTS["landscape"], has_touch=True, is_mobile=True)
                    page = ctx.new_page()
                    page.add_init_script("localStorage.setItem('site-theme','light')")
                    page.add_init_script(TOUR_KILL_SCRIPT)
                    tag = f"landscape_{entry}_{lang}"
                    try:
                        page.goto(url, wait_until="networkidle", timeout=15000)
                        page.wait_for_timeout(2500)
                        for name, ok, detail in audit_player_iframe_landscape(page, outdir, tag):
                            all_checks.append((tag, name, ok, detail))
                    except Exception as e:
                        all_checks.append((tag, "landscape-audit", False, f"ERROR: {str(e)[:80]}"))
                    ctx.close()

                # (c) pseudo-fs fallback full-chain test at 390x844 portrait (via shell when available)
                entry = "player" if lessons_only else "shell"
                url = f"{base}/{prefix}lessons/index.html" if lessons_only else f"{base}/{prefix}index.html"
                ctx = browser.new_context(viewport=VIEWPORTS["portrait"], has_touch=True, is_mobile=True)
                page = ctx.new_page()
                page.add_init_script("localStorage.setItem('site-theme','light')")
                page.add_init_script(TOUR_KILL_SCRIPT)
                tag = f"pseudofs_{entry}_{lang}"
                try:
                    page.goto(url, wait_until="networkidle", timeout=15000)
                    page.wait_for_timeout(2500)
                    for name, ok, detail in audit_pseudo_fs(page, outdir, tag, check_shell=not lessons_only):
                        all_checks.append((tag, name, ok, detail))
                except Exception as e:
                    all_checks.append((tag, "pseudofs-audit", False, f"ERROR: {str(e)[:80]}"))
                ctx.close()
            browser.close()
    finally:
        server.send_signal(signal.SIGTERM)
        server.wait()

    return results, all_checks


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--port", type=int, default=8901)
    ap.add_argument("--lessons-only", action="store_true",
                    help="skip shell-home and lab surfaces (engine-only rollouts); player + inside-iframe assertions still run")
    args = ap.parse_args()
    results, all_checks = audit_repo(args.repo.resolve(), args.out.resolve(), args.port, lessons_only=args.lessons_only)

    print(f"\n=== Audit results for {args.repo.name} ===")
    failed = 0
    for tag, surface, msg, ok in results:
        flag = "" if ok else " !!"
        if not ok:
            failed += 1
        print(f"  {tag:30s} {surface:8s} {msg}{flag}")

    if all_checks:
        print(f"\n=== Inside-iframe player assertions (390x844 portrait + 844x390 landscape + 1280x800 desktop + v5.11.0 gates) ===")
        for tag, name, ok, detail in all_checks:
            flag = "ok" if ok else "FAIL"
            if not ok:
                failed += 1
            print(f"  {tag:30s} {name:25s} {flag:5s} {detail}")

    total = len(results) + len(all_checks)
    print(f"\n{total} checks, {failed} failed")
    sys.exit(1 if failed else 0)
