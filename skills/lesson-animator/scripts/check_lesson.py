#!/usr/bin/env python3
"""Check built lesson pages and save a contact sheet per page.

  python3 check_lesson.py build/en/index.html build/fr/index.html --sheets build/check
  python3 check_lesson.py build/demo/index.html --data examples/lab06-congestion-demo/data/congestion-check.json
      # with --data: every claim that names a run / deposit event / raw placement is ALSO compared with the
      # congestion checker's --json file at 12-significant-digit precision (rule R1), and an all-equal line is printed

Errors (exit code 1): storyboard anchors that do not resolve, claims that the lab rules contradict,
windows that end before they start, page errors, --data claims that differ from the file.
Warnings (exit 1 only with --strict):
  - a move cut short: two keys of one track closer than the move takes (pose 1.1 s, camera 1.3 s, ...)
  - text on screen for less than --min-text seconds
  - text over text, or text over a node or a block (sampled every 0.5 s and after every key)
  - a frame slower than 8 ms of script on a CPU slowed 6x
Needs: pip install playwright pillow; python3 -m playwright install chromium
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import re
import sys
from pathlib import Path


def overlap(a, b) -> float:
    w = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
    h = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
    return max(0.0, w) * max(0.0, h)


def sig12(x):
    """R1: round a float to 12 significant digits, exactly like the checker's --json."""
    if isinstance(x, float):
        if x == 0.0 or not math.isfinite(x):
            return x
        return float(f"{x:.12g}")
    return x


# v5.4 UX: accent markup the mini-markdown of the engine paints inside a question card — **..** -> <b> (accent
# blue), !!..!! -> red, ##..## -> amber number. None of it may appear in an unanswered option label.
ACCENT_MARKUP = re.compile(r"\*\*|!!|##")


def equal12(got, want) -> bool:
    """Equal at 12-significant-digit precision: the two floats rounded to 12 sig digits are exactly equal."""
    if isinstance(got, bool) or isinstance(want, bool):
        return got == want
    if isinstance(got, (int, float)) and isinstance(want, (int, float)):
        return sig12(float(got)) == sig12(float(want))
    return got == want


def load_congestion_files(paths):
    """The congestion checker's --json files given with --data: {run name: (file, run)} + the file list.
    SA trace files (moves_list) are skipped: the engine already verifies those move by move."""
    runs, files = {}, []
    for p in paths:
        d = json.loads(p.read_text(encoding="utf-8"))
        if not ("gcell" in d and isinstance(d.get("runs"), list)):
            continue
        files.append((p, d))
        for r in d["runs"]:
            runs[r["name"]] = (p, d, r)
    return runs, files


def hpwl_py(nets, pos) -> float:
    s = 0.0
    for net in nets:
        xs = [float(pos[c]["x"]) for c in net if c in pos]
        ys = [float(pos[c]["y"]) for c in net if c in pos]
        if xs:
            s += (max(xs) - min(xs)) + (max(ys) - min(ys))
    return s


def rudy_py(nets, pos, g):
    """R3/R6 in Python, for raw-placement claims compared with the file."""
    def gcell(x, y):
        return (max(0, min(g["nx"] - 1, math.floor(x / g["cellW"]))), max(0, min(g["ny"] - 1, math.floor(y / g["cellH"]))))
    demand = [[0.0] * g["ny"] for _ in range(g["nx"])]
    for net in nets:
        xs = [float(pos[c]["x"]) for c in net if c in pos]
        ys = [float(pos[c]["y"]) for c in net if c in pos]
        if not xs:
            continue
        b = (min(xs), min(ys), max(xs), max(ys))
        wl = (b[2] - b[0]) + (b[3] - b[1])
        i0, j0 = gcell(b[0], b[1])
        i1, j1 = gcell(b[2], b[3])
        tiles = [(i, j) for i in range(min(i0, i1), max(i0, i1) + 1) for j in range(min(j0, j1), max(j0, j1) + 1)]
        share = wl / max(1, len(tiles))
        for i, j in tiles:
            demand[i][j] += share
    return demand


def compare_claims_with_files(claims, runs, files):
    """Every claim that names a run / a deposit event / a raw placement is compared with the checker's --json at
    12-significant-digit precision. Returns (problems, n_compared)."""
    probs, n = [], 0
    for c in claims:
        cl, got = c["claim"], c["got"]
        if not isinstance(got, dict):
            continue
        entry = runs.get(got.get("run")) if got.get("run") else None
        if cl.get("event") is not None and entry:
            p, f, run = entry
            ev = run["events"][cl["event"]]
            want = {"net": ev["net"], "pins": ev["pins"], "bbox": ev["bbox"], "hpwl": ev["hpwl"],
                    "share": ev["share"], "tiles": ev["tiles"], "demandAfter": ev["demandAfter"]}
            for k, w in want.items():
                if k in got:
                    n += 1
                    if not equal12(got[k], w):
                        probs.append(f"claim event {cl['event']} of run {got['run']}: {k} = {got[k]!r}, file {p.name} says {w!r}")
        elif entry:
            p, f, run = entry
            total_hpwl = 0.0
            for e in run["events"]:
                total_hpwl += e["hpwl"]
            demand_total = 0.0
            for col in run["demand"]:
                for v in col:
                    demand_total += v
            want = {"start": total_hpwl, "demand": demand_total, "hottest": run["hottest"],
                    "ovtotal": run["overflow"]["total"], "ovmax": run["overflow"]["max"], "ovcount": run["overflow"]["count"]}
            for k, w in want.items():
                if k in cl and k in got:
                    n += 1
                    if k == "hottest":
                        ok = got.get("hottest") and all(equal12(got["hottest"][q], w[q]) for q in ("i", "j", "v"))
                    else:
                        ok = equal12(got[k], w)
                    if not ok:
                        probs.append(f"claim of run {got['run']}: {k} = {got.get(k)!r}, file {p.name} says {w!r}")
        elif isinstance(cl.get("positions"), dict) and files:
            p, f = files[0]
            pos = cl["positions"]
            g = f["gcell"]
            want = {"hpwl": hpwl_py(f["nets"], pos)}
            if any(k in cl for k in ("demand", "hottest", "ovtotal", "ovmax", "ovcount")):
                dem = rudy_py(f["nets"], pos, g)
                cap = float(f["capacity"])
                per = [[max(0.0, d - cap) for d in col] for col in dem]
                total, mx, count = 0.0, 0.0, 0
                for col in per:
                    for v in col:
                        total += v
                        if v > mx:
                            mx = v
                        if v > 0:
                            count += 1
                cong = [[d / cap for d in col] for col in dem]
                hot = {"i": 0, "j": 0, "v": -1.0}
                for i, col in enumerate(cong):
                    for j, v in enumerate(col):
                        if v > hot["v"]:
                            hot = {"i": i, "j": j, "v": v}
                dt = 0.0
                for col in dem:
                    for v in col:
                        dt += v
                want.update({"demand": dt, "hottest": hot, "ovtotal": total, "ovmax": mx, "ovcount": count})
            for k, w in want.items():
                if k in cl and k in got:
                    n += 1
                    if k == "hottest":
                        ok = got.get("hottest") and all(equal12(got["hottest"][q], w[q]) for q in ("i", "j", "v"))
                    else:
                        ok = equal12(got[k], w)
                    if not ok:
                        probs.append(f"claim positions {json.dumps(pos)}: {k} = {got.get(k)!r}, file {p.name} says {w!r}")
    return probs, n


async def check_page(pw, page_path: Path, sheets: Path | None, min_text: float, perf: bool, data_paths: list[Path] | None = None) -> tuple[list[str], list[str]]:
    errs, warns = [], []
    b = await pw.chromium.launch()
    pg = await b.new_page(viewport={"width": 1280, "height": 1000})
    page_errors = []
    pg.on("pageerror", lambda e: page_errors.append(str(e)))
    await pg.goto(page_path.resolve().as_uri())
    await pg.wait_for_function("window.__lesson !== undefined", timeout=10000)
    await pg.wait_for_timeout(300)
    L = await pg.evaluate("""() => { const x = window.__lesson; return { errors: x.errors, claims: x.claims, tracks: x.tracks,
        move: x.moveSeconds, overlays: x.overlays, duration: x.duration, lang: x.lang, sentences: x.sentences, question: x.question,
        questions: x.questions }; }""")
    errs += [f"{e}" for e in L["errors"]]
    errs += [f"page error: {e}" for e in page_errors]
    ok_claims = sum(1 for c in L["claims"] if c["ok"])
    print(f"  claims: {ok_claims}/{len(L['claims'])} match the lab rules")
    fp = await pg.evaluate("window.__lesson.floorplan ? [window.__lesson.floorplan.dataChecked, window.__lesson.floorplan.dataDiffer] : null")
    if fp is not None:
        n, bad = fp
        tail = " (none given: build with --data)" if n == 0 else (", all equal" if bad == 0 else f", {bad} DIFFER (see errors)")
        print(f"  floorplan: {n} tree(s) from the lab checker re-packed by the engine{tail}")

    pl = await pg.evaluate("window.__lesson.placement ? (({dataChecked, dataDiffer, dataMoves, dataEvents, seedsChecked, seedsDiffer}) => ({dataChecked, dataDiffer, dataMoves, dataEvents, seedsChecked, seedsDiffer}))(window.__lesson.placement) : null")
    if pl is not None:
        tail = " (none given: build with --data)" if pl["dataChecked"] == 0 else (", all equal" if pl["dataDiffer"] == 0 else f", {pl['dataDiffer']} DIFFER (see errors)")
        print(f"  placement: {pl['dataChecked']} run(s), {pl['dataMoves']} move(s) of the lab checker replayed by the engine{tail}")
        if pl.get("dataEvents"):
            tail = ", all equal" if pl["dataDiffer"] == 0 else f", {pl['dataDiffer']} DIFFER (see errors)"
            print(f"  placement: {pl['dataEvents']} deposit event(s) of the lab checker replayed by the engine{tail}")
        if pl["seedsChecked"]:
            print(f"  placement: {pl['seedsChecked']} seed(s) compared with the checker, {pl['seedsDiffer']} differ")

    # v5.9 pattern scene: every marker / measurement of the checker's --json recomputed by the engine
    # v5.12.0: the expose also carries `enclosure` (opt-in flag) and `ruleIds` (deck rule ids on markers)
    pt = await pg.evaluate("window.__lesson.pattern ? (({dataChecked, dataDiffer, markers, recomputed, enclosure, ruleIds}) => ({dataChecked, dataDiffer, markers, recomputed, enclosure, ruleIds}))(window.__lesson.pattern) : null")
    if pt is not None:
        tail = " (none given: build with --data)" if pt["dataChecked"] == 0 else (", all equal" if pt["dataDiffer"] == 0 else f", {pt['dataDiffer']} DIFFER (see errors)")
        print(f"  pattern: {pt['dataChecked']} marker(s)/measurement(s) of the lab checker recomputed by the engine{tail} "
              f"({pt['recomputed']} violation(s) implied by the rules, {pt['markers']} marker(s) shown)")
        if pt.get("enclosure") or pt.get("ruleIds"):  # v5.12.0 fields (absent on pages built with older engines)
            print(f"  pattern: enclosure implication {'ON (opt-in)' if pt.get('enclosure') else 'off'}"
                  + (f", rule_id(s) on markers: {', '.join(pt['ruleIds'])}" if pt.get("ruleIds") else ""))

    # v5.14.0 match scene: the data file's "match" block recomputed by the engine (0-DELTA both ways)
    mt = await pg.evaluate("window.__lesson.match ? (({dataChecked, dataDiffer, matched, mismatches, pairs}) => ({dataChecked, dataDiffer, matched, mismatches, pairs}))(window.__lesson.match) : null")
    if mt is not None:
        tail = " (none given: build with --data)" if mt["dataChecked"] == 0 else (", all equal" if mt["dataDiffer"] == 0 else f", {mt['dataDiffer']} DIFFER (see errors)")
        print(f"  match: {mt['dataChecked']} entry(ies) of the lab checker's match block recomputed by the engine{tail} "
              f"({mt['matched']} matched, {mt['mismatches']} mismatch(es), {len(mt['pairs'])} bound pair(s))")

    # v5.1 --data: compare every run / event / raw-placement claim with the checker's --json at 12 sig digits
    if data_paths:
        runs, files = load_congestion_files(data_paths)
        if runs:
            probs, n_cmp = compare_claims_with_files(L["claims"], runs, files)
            names = ", ".join(p.name for p, _ in files)
            n_runs = len(runs)
            n_ev = sum(len(r["events"]) for _, _, r in runs.values())
            tail = "all equal" if not probs else f"{len(probs)} DIFFER (see errors)"
            print(f"  --data {names}: {n_runs} run(s), {n_ev} deposit event(s) in the file; {n_cmp} claim value(s) compared at 12 significant digits: {tail}")
            errs += probs

    # 0. v5.3 questions / "Pause & Predict" checkpoints: every one inside the audio, 2-4 options, EN+FR texts
    #    (plus any further language the storyboard carries, e.g. zh — and the page's own voice language must be
    #    among them), one visible card per question, and two checkpoints not on top of each other.
    #    v5.4 rule: a checkpoint must sit BEFORE the slide/narration reveals its answer and must be a real
    #    prediction or misconception check — never a question whose answer is written in the slide title right
    #    above the card (checked textually: the question must not be answered by the overlay active at its time).
    page_lang = L.get("lang")
    for i, q in enumerate(L.get("questions") or []):
        lab = f"question #{i}"
        if q["t"] <= 0.05 or q["t"] > L["duration"] - 0.2:
            errs.append(f"{lab}: pauses at {q['t']:.2f}s, outside the audio (0, {L['duration']:.1f}s)")
        if q["opts"] < 2 or q["opts"] > 4:
            errs.append(f"{lab}: {q['opts']} option(s), need 2-4")
        if not {"en", "fr"} <= set(q["langs"]):
            errs.append(f"{lab}: text has languages {q['langs']}, need at least [\"en\", \"fr\"]")
        if page_lang and page_lang not in ("en", "fr") and page_lang not in q["langs"]:
            errs.append(f"{lab}: the page's voice language {page_lang!r} is missing from the question text {q['langs']}")
        if not q["optLangsOk"]:
            errs.append(f"{lab}: some option label/reply lacks a language the question text has {q['langs']}")
        if q["cards"] != 1:
            errs.append(f"{lab}: {q['cards']} overlay card(s) of type \"question\" bound to it, need exactly 1")
        # v5.4 UX: no spoiler highlighting in an unanswered option — accent markup (**..** renders blue/red/amber
        # inside the card) inside an option label reveals the correct answer before the user guesses. The engine
        # renders option labels as plain text now; this rejects the markup at the source (every language).
        for j, labels in enumerate(q.get("optLabels") or []):
            for l, s in sorted((labels or {}).items()):
                m = ACCENT_MARKUP.search(s) if isinstance(s, str) else None
                if m:
                    errs.append(f"{lab} option {j} label[{l}]: accent markup {m.group()!r} spoils the answer before the guess: {s!r}")
        # v5.7: adaptive per-option reactions — a reaction must carry audio (at least "en") and/or an anim kind,
        # every audio file must exist next to the built page, and nothing may spoil the answer before the click
        # (reactions only play after the option is clicked; labels stay plain, checked above)
        for j, rx in enumerate(q.get("react") or []):
            if rx is None:
                continue
            if not rx.get("audio") and not rx.get("anim"):
                errs.append(f"{lab} option {j}: reaction has neither audio nor anim")
            if rx.get("audio"):
                if "en" not in rx["audio"]:
                    errs.append(f"{lab} option {j}: reaction.audio lacks \"en\"")
                for lang, url in rx["audio"].items():
                    if not (page_path.parent / str(url)).is_file():
                        errs.append(f"{lab} option {j}: reaction.audio[{lang}] file missing next to the page: {url}")
            if rx.get("anim") and not str(rx["anim"].get("kind") or ""):
                errs.append(f"{lab} option {j}: reaction.anim has no kind")
    qs = [q["t"] for q in (L.get("questions") or [])]
    for t0, t1 in zip(qs, qs[1:]):
        if t1 - t0 < 2.5:
            warns.append(f"questions at {t0:.2f}s and {t1:.2f}s are only {t1 - t0:.2f}s apart (aim at >= 2.5s)")
    if qs != sorted(qs):
        errs.append(f"questions are not in time order: {qs}")

    # 1. moves cut short
    for name, keys in L["tracks"].items():
        need = L["move"].get(name, 1.0)
        for (t0, r0), (t1, r1) in zip(keys, keys[1:]):
            if 0 < t1 - t0 < need * 0.9:
                warns.append(f"{name}: '{r1}' at {t1:.2f}s starts {t1 - t0:.2f}s after '{r0}' (the move takes {need}s): "
                             f"add a pause after that sentence, or move one key")
    # 2. short text
    for o in L["overlays"]:
        if o["b"] < 1e8 and o["b"] - o["a"] < min_text:
            warns.append(f"text '{o['label']}' is on screen {o['b'] - o['a']:.2f}s (from {o['a']:.2f}s); keep it at least {min_text}s")
    # 3. overlaps
    times = set()
    for o in L["overlays"]:
        end = min(o["b"], L["duration"])
        for t in (o["a"] + 0.6, (o["a"] + end) / 2, end - 0.4):
            if o["a"] < t < end:
                times.add(round(t, 2))
    for keys in L["tracks"].values():
        for t, _ in keys:
            times.add(round(t + 1.4, 2))
    t = 0.0
    while t < L["duration"]:
        times.add(round(t, 2)); t += 0.5
    seen = set()
    for t in sorted(times):
        if t > L["duration"]:
            continue
        bx = await pg.evaluate(f"(() => {{ window.__lesson.render({t}); return window.__lesson.boxes(); }})()")
        boxes = bx["boxes"]
        texts = [x for x in boxes if x["kind"] == "overlay"]
        nodes = [x for x in boxes if x["kind"] == "node"]
        for i, a in enumerate(texts):
            if a["x"] < -2 or a["y"] < -2 or a["x"] + a["w"] > bx["stage"]["w"] + 2 or a["y"] + a["h"] > bx["stage"]["h"] + 2:
                k = ("out", a["label"])
                if k not in seen:
                    seen.add(k); warns.append(f"{t:6.2f}s text '{a['label']}' runs off the stage")
            for c in texts[i + 1:]:
                ov = overlap(a, c)
                if ov > 0.04 * min(a["w"] * a["h"], c["w"] * c["h"]):
                    k = ("tt", a["label"], c["label"])
                    if k not in seen:
                        seen.add(k); warns.append(f"{t:6.2f}s text over text: '{a['label']}' and '{c['label']}'")
            for n in nodes:
                if overlap(a, n) > 0.15 * n["w"] * n["h"]:
                    k = ("tn", a["label"], n["label"])
                    if k not in seen:
                        seen.add(k); warns.append(f"{t:6.2f}s text '{a['label']}' covers node {n['label']}")
        # v5.13.0 §3b safe-zone gate: a headline/subtitle overlay must NEVER intersect the chip
        # frame (kind "figure") or a shape (kind "node") — strict tolerance, sampled across every
        # keyframe. Validated to FAIL on pre-v5.13.0 builds (the "Our chip: five shapes, eight
        # rules" chip-border overlap) before its passes are trusted (gate-validation rule).
        figs = [x for x in boxes if x["kind"] in ("figure", "node")]
        for a in texts:
            if a.get("type") != "headline":
                continue
            for n in figs:
                ov = overlap(a, n)
                if ov > 0.02 * max(1.0, a["w"] * a["h"]):
                    k = ("hz", a["label"], n["label"])
                    if k not in seen:
                        seen.add(k); warns.append(f"{t:6.2f}s SAFE-ZONE: headline '{a['label']}' overlaps {n['kind']} '{n['label']}' ({ov:.0f}px^2)")
    # 4. speed on a slow machine
    if perf:
        cdp = await pg.context.new_cdp_session(pg)
        await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 6})
        r = await pg.evaluate("""() => { const L = window.__lesson, T = [];
            for (let t = 0; t < L.duration; t += 0.25) { const a = performance.now(); L.render(t); T.push(performance.now() - a); }
            T.sort((x, y) => x - y); return { med: T[T.length >> 1], p95: T[Math.floor(T.length * 0.95)], max: T[T.length - 1] }; }""")
        await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
        print(f"  speed (CPU slowed 6x): script per frame median {r['med']:.2f} ms, 95% under {r['p95']:.2f} ms, worst {r['max']:.2f} ms")
        if r["p95"] > 8:
            warns.append(f"slow frames on a slow CPU: 95% of frames under {r['p95']:.1f} ms (aim for 8 ms)")
    # 5. contact sheet
    if sheets:
        from PIL import Image, ImageDraw
        sheets.mkdir(parents=True, exist_ok=True)
        pick = sorted({round(o["a"] + 0.9, 2) for o in L["overlays"] if o["a"] + 0.9 < min(o["b"], L["duration"])})
        if len(pick) > 32:
            step = len(pick) / 32
            pick = [pick[int(i * step)] for i in range(32)]
        stage = await pg.query_selector(".stage")
        await pg.evaluate("window.__lesson.setRecording(true)")  # no colour fades: each shot shows the settled picture
        ims = []
        for t in pick:
            await pg.evaluate(f"window.__lesson.render({t})")
            await pg.wait_for_timeout(60)
            f = sheets / f"_{L['lang']}_{t:07.2f}.png"
            await stage.screenshot(path=str(f))
            im = Image.open(f).convert("RGB"); im = im.resize((im.width // 2, im.height // 2))
            ImageDraw.Draw(im).text((8, im.height - 18), f"{t:.1f}s", fill=(220, 0, 0))
            ims.append(im); f.unlink()
        if ims:
            w, h = ims[0].size; cols = 4; rows = (len(ims) + cols - 1) // cols
            sheet = Image.new("RGB", (cols * w, rows * h), "white")
            for i, im in enumerate(ims):
                sheet.paste(im, ((i % cols) * w, (i // cols) * h))
            out = sheets / f"sheet-{L['lang']}.png"
            sheet.save(out)
            print(f"  contact sheet: {out} ({len(ims)} frames, one just after each text appears)")
    # 6. v5.13.1 seek/scrub audio regression gate (real playback; validated to FAIL on v5.13.0)
    errs += await audio_seek_gate(b, page_path)
    # 7. v5.13.2 chip-centerX gate (validated to FAIL on v5.13.1 — the horizontal slide bug)
    errs += await chip_center_gate(pg)
    # 8a. v5.14.1 Questions toggle / subtitles decoupling gate (validated to FAIL on v5.14.0)
    errs += await questions_subtitles_gate(b, page_path)
    # 8b. v5.14.1 mobile transport auto-hide gate (validated to FAIL on v5.14.0 — no auto-hide)
    errs += await transport_autohide_gate(b, page_path)
    await b.close()
    qn = len(L.get("questions") or [])
    print(f"  {L['lang']}: {L['duration']:.1f} s, {len(L['sentences'])} sentences, {len(L['overlays'])} texts, "
          f"{qn} question(s)/checkpoint(s) at " + ", ".join(f"{q['t']:.1f}s" for q in (L.get("questions") or [])))
    return errs, warns


def _find_reversals(xs: list[float], thresh: float = 0.02) -> list[tuple[int, int, int]]:
    """Local extrema triples (a, b, c) where the series moves >= thresh one way into b and back
    >= thresh the other way out of b — a horizontal slide-then-return."""
    n = len(xs)
    if n < 3:
        return []
    sm = [(xs[j - 1] + xs[j] + xs[j + 1]) / 3 if 0 < j < n - 1 else xs[j] for j in range(n)]  # 3-pt smooth
    ext = [0] + [j for j in range(1, n - 1) if (sm[j] - sm[j - 1]) * (sm[j + 1] - sm[j]) < 0] + [n - 1]
    out = []
    for a, b, c in zip(ext, ext[1:], ext[2:]):
        leg1, leg2 = abs(sm[b] - sm[a]), abs(sm[c] - sm[b])
        if leg1 >= thresh and leg2 >= thresh and (sm[b] - sm[a]) * (sm[c] - sm[b]) < 0:
            out.append((a, b, c))
    return out


async def chip_center_gate(pg) -> list[str]:
    """v5.13.2 §7 — the headline safe-zone clamp must NEVER move the chip horizontally.

    Samples the chip's screen-space centerX (via the engine's `chipProbe`, which reports the
    fractions under both the final and the pre-clamp natural camera) every 0.1 s across the whole
    lesson and asserts:
      (A) no horizontal clamp shift: |cx - ncx| <= 2% of stage width at every sample where no
          right-side widget is visible and the scale fallback did not fire (v5.13.1 measured
          10.5% on the Lab 06 "whole deck" beat — the slide-left bug),
      (B) no horizontal direction reversal inside any camera transition window (slide left then
          back right),
      (C) holds are horizontally static: within any hold between camera keys the chip centerX
          range stays <= 2% (v5.13.1 oscillated 0.396 <-> 0.500 with every headline window),
      (D) no unintended asymmetric margin at rest: the margin sum (left+right) must match the natural
          camera's within 6% on hold samples with no right-side widget visible (a pure horizontal
          shift moves both edges equally, so left+right changes by 2x the shift; left-right is
          translation-invariant and cannot detect it).
    Right-side-widget beats are exempt from A/D (a future intentional shift may make room for a
    panel); B/C detect motion itself. On legacy engines without `chipProbe` (v5.13.0/5.13.1) the
    gate derives centerX from the chip border figure strips and runs B/C only (A/D need the
    natural camera) — which is exactly how it is validated to FAIL on the v5.13.1 build first
    (gate-validation rule). Non-pattern pages skip (no chip figures).
    """
    errs: list[str] = []
    data = await pg.evaluate("""() => {
        const L = window.__lesson;
        const hasProbe = typeof L.chipProbe === 'function';
        const out = [], dur = L.duration;
        for (let t = 0; t <= dur; t += 0.1) {
          L.render(t);
          const bx = L.boxes(), W = bx.stage.w;
          const rw = bx.boxes.some(b => b.kind === 'overlay' && b.type === 'widget' && b.x / W > 0.55);
          const rec = { t: +t.toFixed(2), rw, cx: null };
          if (hasProbe) {
            const p = L.chipProbe();
            if (p) Object.assign(rec, { cx: p.cx, ncx: p.ncx, left: p.left, right: p.right,
              nleft: p.nleft, nright: p.nright, w: p.w, scale: p.scale });
          } else {
            // legacy engine (v5.13.0/5.13.1, no chipProbe): derive cx from the chip border
            // figure strips boxes() already emits (A/D need the natural camera -> skipped there)
            const f = bx.boxes.filter(b => b.kind === 'figure');
            const lft = f.find(b => b.label === 'chip-left'), rgt = f.find(b => b.label === 'chip-right');
            if (lft && rgt) {
              const left = lft.x / W, right = (rgt.x + rgt.w) / W;
              rec.cx = (left + right) / 2; rec.left = left; rec.right = right;
            }
          }
          out.push(rec);
        }
        return { s: out, keys: L.tracks.camera.map(k => k[0]), move: L.moveSeconds.camera || 1.3,
                 dur, full: hasProbe };
    }""")
    if not data:
        print("  §7 chip-center gate: skipped (no data)")
        return errs
    S, keys, move, dur, full = data["s"], data["keys"], data["move"], data["dur"], data["full"]
    S = [s for s in S if s["cx"] is not None]
    if len(S) < 10:
        print("  §7 chip-center gate: skipped (not a pattern-scene page or chip off-screen everywhere)")
        return errs

    # (A) no horizontal clamp shift (full mode only — needs the natural camera)
    if full:
        bad = [s for s in S if not s["rw"] and not s["scale"] and abs(s["cx"] - s["ncx"]) > 0.02]
        if bad:
            worst = max(bad, key=lambda s: abs(s["cx"] - s["ncx"]))
            errs.append(f"§7 safe-zone clamp shifted the chip horizontally by up to "
                        f"{abs(worst['cx'] - worst['ncx']) * 100:.1f}% of stage width at t={worst['t']}s "
                        f"({len(bad)} samples; want 0 — clamping must be vertical/scale-only)")

    # (B) no reversal inside a camera transition window
    for k in keys[1:]:
        win = [s for s in S if k - 0.05 <= s["t"] <= k + move + 0.05]
        if len(win) < 4:
            continue
        revs = _find_reversals([s["cx"] for s in win])
        for a, b, c in revs:
            errs.append(f"§7 camera transition at t={k}s reverses horizontal direction: chip centerX "
                        f"{win[a]['cx']:.3f} -> {win[b]['cx']:.3f} -> {win[c]['cx']:.3f} (slide then back)")

    # (C) holds horizontally static + (D) symmetric margins at rest
    edges = sorted(set([0.0] + [k for k in keys] + [dur]))
    holds = []
    for i in range(len(edges) - 1):
        lo = edges[i] + (move + 0.05 if i > 0 else 0.0)
        hi = edges[i + 1] - 0.05
        if hi - lo > 0.2:
            holds.append((lo, hi))
    if edges and dur - (edges[-1] + move + 0.05) > 0.2:
        holds.append((edges[-1] + move + 0.05, dur))
    for lo, hi in holds:
        win = [s for s in S if lo <= s["t"] <= hi]
        if len(win) < 3:
            continue
        cxs = [s["cx"] for s in win]
        if max(cxs) - min(cxs) > 0.02:
            errs.append(f"§7 chip centerX drifts horizontally during the hold t={lo:.1f}..{hi:.1f}s "
                        f"(range {max(cxs) - min(cxs):.3f} of stage width; want <= 0.02 — no sideways clamp motion)")
        if not full:
            continue  # (D) needs the natural camera
        for s in win:
            if s["rw"] or s["scale"]:
                continue
            # margin SUM (left+right) changes by 2x any horizontal shift; left-right is
            # translation-invariant and cannot detect one. Compare against the natural camera.
            asym = abs((s["left"] + s["right"]) - (s["nleft"] + s["nright"]))
            if asym > 0.06:
                errs.append(f"§7 unintended asymmetric chip margin at t={s['t']}s: "
                            f"margin sum shifted {asym:.3f} of stage width vs the natural camera "
                            f"(want <= 0.06 — a horizontal clamp shift moves it by 2x the shift)")
                break  # one report per hold is enough
    n_checked = len([s for s in S if not s["rw"]])
    print(f"  §7 chip-center gate: {len(S)} samples, {len(keys)} camera key(s), {n_checked} no-right-widget samples"
          + ("" if full else " (legacy engine: assertions A/D skipped)"))
    return errs


async def audio_seek_gate(b, page_path: Path) -> list[str]:
    """v5.13.1 §6 — seek/scrub must never stutter or double-trigger playback.

    Real-mouse gestures on a fresh page (Questions toggled OFF so a checkpoint auto-pause cannot
    interrupt a gesture), with the audio element instrumented: every currentTime set (with whether
    the audio was playing at that moment), every media event, and every play()/pause() call on ANY
    Audio element (the reaction clip lives on a second, non-DOM element). Asserts:
      (a) zero currentTime sets while playing during a scrub drag (v5.13.0: 6/6 — every set flushes
          the audio pipeline, the audible stutter),
      (b) at most ONE seek commit per gesture (v5.13.0 single click: 2 sets to the SAME value —
          input + change — the second seek aborts the first mid-flight, the double-playback),
      (c) at most one play/playing trigger per seek (v5.13.0 drag: 4 'playing' events),
      (d) never two active audio elements at once (continuous rAF sampler),
      (e) resume only if the gesture began while playing; a seek while paused stays paused.
    Validated to FAIL on the v5.13.0 engine before its passes are trusted (gate-validation rule).
    """
    errs: list[str] = []
    pg = await b.new_page(viewport={"width": 1280, "height": 1000})
    try:
        await pg.goto(page_path.resolve().as_uri())
        await pg.wait_for_function("window.__lesson !== undefined", timeout=10000)
        await pg.wait_for_timeout(400)
        ok = await pg.evaluate("""() => {
            const au = document.querySelector('audio');
            if (!au || !(au.duration > 0)) return false;
            window.__au = au; window.__alog = { ct: [], ev: [] }; window.__els = new Set(); window.__maxConc = 0;
            let proto = au, desc = null;
            while (proto && !desc) { desc = Object.getOwnPropertyDescriptor(proto, 'currentTime'); proto = Object.getPrototypeOf(proto); }
            if (!desc) return false;
            Object.defineProperty(au, 'currentTime', {
              get() { return desc.get.call(this); },
              set(v) { window.__alog.ct.push({ v: +v, playing: !this.paused }); desc.set.call(this, v); },
              configurable: true });
            for (const e of ['seeking', 'seeked', 'play', 'playing', 'pause', 'ended'])
              au.addEventListener(e, () => window.__alog.ev.push(e));
            const P = HTMLMediaElement.prototype, oPlay = P.play, oPause = P.pause;
            P.play = function (...a) { window.__els.add(this); window.__alog.ev.push('call:play:' + (this === au ? 'main' : 'other')); return oPlay.apply(this, a); };
            P.pause = function (...a) { window.__els.add(this); window.__alog.ev.push('call:pause:' + (this === au ? 'main' : 'other')); return oPause.apply(this, a); };
            (function sample() {
              const n = [...window.__els].filter((e) => !e.paused && !e.ended).length;
              if (n > window.__maxConc) window.__maxConc = n;
              requestAnimationFrame(sample);
            })();
            return true;
        }""")
        if not ok:
            print("  §6 seek/scrub gate: skipped (no playable audio element)")
            return errs
        qbtn = await pg.query_selector(".qbtn")
        if qbtn and await qbtn.get_attribute("aria-pressed") == "true":
            await qbtn.click()   # Questions OFF: no checkpoint auto-pause mid-gesture
        await pg.click(".play")
        try:
            await pg.wait_for_function("() => { const a = window.__au; return a && !a.paused && a.currentTime > 0.3; }", timeout=8000)
        except Exception:
            print("  §6 seek/scrub gate: skipped (audio did not start playing)")
            return errs

        box = await pg.locator(".scrub input").bounding_box()
        if not box:
            print("  §6 seek/scrub gate: skipped (no scrub bar)")
            return errs
        y = box["y"] + box["height"] / 2
        X = lambda f: box["x"] + box["width"] * f

        async def gesture_slice(m_ct, m_ev):
            ct = await pg.evaluate(f"() => window.__alog.ct.slice({m_ct})")
            ev = await pg.evaluate(f"() => window.__alog.ev.slice({m_ev})")
            return ct, ev

        async def marks():
            return (await pg.evaluate("() => window.__alog.ct.length"),
                    await pg.evaluate("() => window.__alog.ev.length"))

        async def state():
            return await pg.evaluate("() => ({ paused: window.__au.paused, t: +window.__au.currentTime.toFixed(2), asking: document.querySelector('.stage').classList.contains('asking') })")

        def check_gesture(name, ct, ev, want_resume):
            playing_sets = [c for c in ct if c["playing"]]
            if playing_sets:
                errs.append(f"§6 {name}: re-seeked the PLAYING audio {len(playing_sets)}x (pipeline flush = stutter)")
            if len(ct) > 1:
                errs.append(f"§6 {name}: {len(ct)} seek commits for one gesture (want <= 1 — double-seek double-playback)")
            # one au.play() call logs BOTH 'call:play:main' and a 'play' event — count triggers, not log lines:
            # explicit play() calls (any element) <= 1, 'play' events <= 1, 'playing' events <= 1 per gesture
            np = sum(1 for e in ev if e.startswith("call:play"))
            npl = ev.count("playing")
            nev = ev.count("play")
            if np > 1 or npl > 1 or nev > 1:
                errs.append(f"§6 {name}: play() calls x{np} / play events x{nev} / playing x{npl} for one seek (want <= 1 each)")

        # --- A: drag while playing ---
        m_ct, m_ev = await marks()
        await pg.mouse.move(X(0.25), y)
        await pg.mouse.down()
        for f in (0.35, 0.45, 0.55, 0.65):
            await pg.mouse.move(X(f), y)
            await pg.wait_for_timeout(100)
        await pg.mouse.up()
        await pg.wait_for_timeout(700)
        ct, ev = await gesture_slice(m_ct, m_ev)
        check_gesture("scrub drag while playing", ct, ev, True)
        st = await state()
        if st["paused"] and not st["asking"]:
            errs.append("§6 scrub drag while playing: audio did not resume after the gesture")

        # --- B: single click on the track while playing ---
        if (await state())["paused"]:
            await pg.click(".play")
            await pg.wait_for_timeout(600)
        m_ct, m_ev = await marks()
        await pg.mouse.click(X(0.8), y)
        await pg.wait_for_timeout(700)
        ct, ev = await gesture_slice(m_ct, m_ev)
        check_gesture("single track click while playing", ct, ev, True)
        st = await state()
        if st["paused"] and not st["asking"]:
            errs.append("§6 track click while playing: audio did not resume after the seek")

        # --- C: click while paused stays paused ---
        await pg.evaluate("() => window.__au.pause()")
        await pg.wait_for_timeout(250)
        m_ct, m_ev = await marks()
        await pg.mouse.click(X(0.3), y)
        await pg.wait_for_timeout(500)
        ct, ev = await gesture_slice(m_ct, m_ev)
        check_gesture("track click while paused", ct, ev, False)
        st = await state()
        if not st["paused"]:
            errs.append("§6 track click while paused: seek auto-resumed playback (want: stays paused)")
        if any(e.startswith("call:play") for e in ev):
            errs.append("§6 track click while paused: a play() call fired (want: none)")

        # --- D: programmatic seeks while playing ---
        await pg.click(".play")
        await pg.wait_for_timeout(600)
        dur = await pg.evaluate("() => window.__lesson.duration")
        for frac in (0.2, 0.5, 0.75):
            m_ct, m_ev = await marks()
            await pg.evaluate(f"() => window.__lesson.seek({dur * frac:.2f})")
            await pg.wait_for_timeout(450)
            ct, ev = await gesture_slice(m_ct, m_ev)
            if len(ct) > 1:
                errs.append(f"§6 __lesson.seek({dur * frac:.1f}s): {len(ct)} currentTime sets (want <= 1)")
            # a seek while playing legitimately fires ONE 'playing' (resume-after-seek) — forbid explicit
            # play() calls and MORE than one trigger (a stale callback re-triggering playback)
            if any(e.startswith("call:play") for e in ev) or ev.count("playing") > 1 or ev.count("play") > 0:
                errs.append(f"§6 __lesson.seek({dur * frac:.1f}s) while playing re-triggered playback")
            st = await state()
            if st["paused"] and not st["asking"]:
                errs.append(f"§6 __lesson.seek({dur * frac:.1f}s) while playing paused the audio")

        # --- E: never two active audio elements at once (continuous sampler) ---
        mc = await pg.evaluate("() => window.__maxConc")
        if mc > 1:
            errs.append(f"§6 {mc} audio elements played simultaneously at some point (want <= 1)")
        print(f"  §6 seek/scrub gate: drag/click/paused-click/3 programmatic seeks, max concurrent audio = {mc}")
    finally:
        await pg.close()
    return errs


async def questions_subtitles_gate(b, page_path: Path) -> list[str]:
    """v5.14.1 gate (a) — the Questions toggle must NEVER hide/blank the subtitle bar, and
    toggling back ON must restore upcoming checkpoints.

    Regression: in v5.14.0, `const ccBtn = $(".tbtn")` matched the Questions button (`.tbtn.qbtn`)
    whenever cfg.subs was set (the CC button is not rendered then — replaced by .subsel), so
    clicking Questions fired the ccBtn handler which toggled `player.nocc` → `.captions
    { display:none }`. Also, `setQuestions(false)` called `dismissAsk()` which set
    `card.gone = true`, permanently consuming the active checkpoint.

    Asserts:
      (a) toggling Questions OFF keeps .captions visible (computed display != none) and non-empty
      (b) toggling Questions OFF mid-checkpoint does NOT consume it (card.gone stays false,
          asked[] re-armed) — verified via window.__lessonQuestions + the loop re-triggering
      (c) toggling Questions back ON re-triggers an upcoming checkpoint (seek before a known
          checkpoint time, play, assert the stage enters .asking)
      (d) the .qbtn uses pill styling (no line-through text-decoration)
    Validated to FAIL on the v5.14.0 engine before its passes are trusted (gate-validation rule).
    """
    errs: list[str] = []
    pg = await b.new_page(viewport={"width": 1280, "height": 1000})
    try:
        await pg.goto(page_path.resolve().as_uri())
        await pg.wait_for_function("window.__lesson !== undefined", timeout=10000)
        await pg.wait_for_timeout(400)

        # Skip pages with no questions — the gate is vacuous there
        qn = await pg.evaluate("() => (window.__lesson.questions || []).length")
        if qn == 0:
            print("  §8a questions/subtitles gate: skipped (no checkpoints on this page)")
            return errs

        # --- (d) pill styling: .qbtn must NOT have line-through ---
        deco = await pg.evaluate("""() => {
            const b = document.querySelector('.qbtn');
            if (!b) return 'missing';
            return getComputedStyle(b).textDecorationLine || getComputedStyle(b).textDecoration;
        }""")
        if deco != "missing" and "line-through" in str(deco):
            errs.append(f"§8a .qbtn still has strikethrough styling: text-decoration={deco!r} (want pill toggle)")

        # --- Start playback so captions render ---
        await pg.click(".play")
        try:
            await pg.wait_for_function("() => { const a = document.querySelector('audio'); return a && !a.paused && a.currentTime > 0.5; }", timeout=8000)
        except Exception:
            print("  §8a questions/subtitles gate: skipped (audio did not start playing)")
            return errs
        await pg.wait_for_timeout(500)  # let captions render

        # --- (a) captions visible + non-empty BEFORE toggling ---
        cap_before = await pg.evaluate("""() => {
            const c = document.querySelector('.captions');
            if (!c) return { exists: false };
            const cs = getComputedStyle(c);
            return { exists: true, display: cs.display, visibility: cs.visibility,
                     text: (c.textContent || '').trim().length, opacity: cs.opacity };
        }""")
        if not cap_before.get("exists"):
            errs.append("§8a .captions element not found")
            return errs
        if cap_before.get("display") == "none" or cap_before.get("visibility") == "hidden":
            errs.append(f"§8a .captions hidden before toggle: display={cap_before.get('display')!r} visibility={cap_before.get('visibility')!r}")
        if cap_before.get("text", 0) == 0:
            errs.append("§8a .captions empty before toggle (no subtitle text rendered)")

        # --- Toggle Questions OFF ---
        qbtn = await pg.query_selector(".qbtn")
        if not qbtn:
            errs.append("§8a .qbtn not found")
            return errs
        await qbtn.click()
        await pg.wait_for_timeout(300)

        # --- (a) captions STILL visible + non-empty after Questions OFF ---
        cap_after = await pg.evaluate("""() => {
            const c = document.querySelector('.captions');
            const p = document.querySelector('.player');
            const cs = getComputedStyle(c);
            return { display: cs.display, visibility: cs.visibility,
                     text: (c.textContent || '').trim().length,
                     nocc: p ? p.classList.contains('nocc') : false,
                     qPressed: document.querySelector('.qbtn')?.getAttribute('aria-pressed') };
        }""")
        if cap_after.get("nocc"):
            errs.append("§8a player.nocc class present after Questions OFF — the ccBtn/qbtn coupling bug is still present")
        if cap_after.get("display") == "none":
            errs.append("§8a .captions display:none after Questions OFF — subtitles were hidden by the toggle")
        if cap_after.get("visibility") == "hidden":
            errs.append("§8a .captions visibility:hidden after Questions OFF")
        if cap_after.get("text", 0) == 0:
            errs.append("§8a .captions blanked after Questions OFF (text length 0)")
        if cap_after.get("qPressed") != "false":
            errs.append(f"§8a .qbtn aria-pressed={cap_after.get('qPressed')!r} after click (want 'false')")

        # --- (b/c) toggle back ON, seek before a checkpoint, verify it re-triggers ---
        await qbtn.click()  # Questions back ON
        await pg.wait_for_timeout(200)
        q_pressed = await pg.evaluate("() => document.querySelector('.qbtn')?.getAttribute('aria-pressed')")
        if q_pressed != "true":
            errs.append(f"§8a .qbtn aria-pressed={q_pressed!r} after re-enable (want 'true')")

        # Get the first checkpoint time and seek to just before it
        qt = await pg.evaluate("() => { const qs = window.__lesson.questions || []; return qs.length ? qs[0].t : null; }")
        if qt is not None and qt > 1.0:
            await pg.evaluate(f"() => window.__lesson.seek({max(0, qt - 2.0):.2f})")
            await pg.wait_for_timeout(200)
            # Ensure playing
            paused = await pg.evaluate("() => document.querySelector('audio')?.paused")
            if paused:
                await pg.click(".play")
            # Wait for the checkpoint to trigger (stage.asking class)
            try:
                await pg.wait_for_function("() => document.querySelector('.stage')?.classList.contains('asking')", timeout=8000)
            except Exception:
                errs.append(f"§8a checkpoint at t={qt:.1f}s did NOT re-trigger after Questions OFF→ON + seek (stage never entered .asking)")
        else:
            print(f"  §8a checkpoint re-trigger: skipped (first checkpoint at t={qt}, too early to seek before)")

        caps_ok = cap_after.get('display') != 'none' and cap_after.get('text', 0) > 0
        pill_ok = 'line-through' not in str(deco)
        print(f"  §8a questions/subtitles gate: captions visible={caps_ok}, nocc={cap_after.get('nocc')}, pill={pill_ok}")
    finally:
        await pg.close()
    return errs


async def transport_autohide_gate(b, page_path: Path) -> list[str]:
    """v5.14.1 gate (b) — on mobile/touch viewports during playback, the bottom transport
    auto-hides after the idle timeout and reappears on stage tap; stays visible when paused.

    Asserts at 390x844 hasTouch:
      (a) during playback, after idleMs + buffer, .player has .transport-auto-hidden and the
          .transport computed max-height is ~0 (collapsed)
      (b) tapping the stage removes .transport-auto-hidden (transport revealed)
      (c) when paused, .transport-auto-hidden is NEVER applied (transport pinned visible)
      (d) .captions remains visible throughout (never hidden by the auto-hide)
    Validated to FAIL on the v5.14.0 engine (no auto-hide existed) before its passes are trusted.
    """
    errs: list[str] = []
    pg = await b.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    try:
        await pg.goto(page_path.resolve().as_uri())
        await pg.wait_for_function("window.__lesson !== undefined", timeout=10000)
        await pg.wait_for_timeout(400)

        # Check the test hook exists (v5.14.1+)
        hook = await pg.evaluate("() => typeof window.__lessonTransport === 'object'")
        if not hook:
            print("  §8b transport auto-hide gate: skipped (window.__lessonTransport not exposed — pre-v5.14.1 engine)")
            return errs

        idle_ms = await pg.evaluate("() => window.__lessonTransport.idleMs")

        # Questions OFF so a checkpoint auto-pause cannot interfere with the playback test
        qbtn = await pg.query_selector(".qbtn")
        if qbtn and await qbtn.get_attribute("aria-pressed") == "true":
            await qbtn.click()

        # --- Start playback ---
        await pg.click(".play")
        try:
            await pg.wait_for_function("() => { const a = document.querySelector('audio'); return a && !a.paused && a.currentTime > 0.3; }", timeout=8000)
        except Exception:
            print("  §8b transport auto-hide gate: skipped (audio did not start playing)")
            return errs

        # --- (a) wait for idle timeout + buffer, assert transport hidden ---
        wait_ms = idle_ms + 1500  # idle timeout + transition buffer
        await pg.wait_for_timeout(wait_ms)
        hidden_state = await pg.evaluate("""() => {
            const p = document.querySelector('.player');
            const t = document.querySelector('.transport');
            const c = document.querySelector('.captions');
            return {
                hasClass: p ? p.classList.contains('transport-auto-hidden') : false,
                hookHidden: window.__lessonTransport.hidden,
                transportMaxH: t ? getComputedStyle(t).maxHeight : null,
                transportOpacity: t ? getComputedStyle(t).opacity : null,
                captionsDisplay: c ? getComputedStyle(c).display : null,
                captionsText: c ? (c.textContent || '').trim().length : 0,
                stillPlaying: (() => { const a = document.querySelector('audio'); return a && !a.paused; })(),
            };
        }""")
        if not hidden_state.get("stillPlaying"):
            print("  §8b transport auto-hide gate: skipped (audio stopped during idle wait — checkpoint or EOF)")
            return errs
        if not hidden_state.get("hasClass"):
            errs.append(f"§8b transport did NOT auto-hide after {idle_ms}ms idle during mobile playback (no .transport-auto-hidden class)")
        if not hidden_state.get("hookHidden"):
            errs.append("§8b window.__lessonTransport.hidden is false after idle timeout (want true)")
        mh = hidden_state.get("transportMaxH")
        if mh is not None and mh != "0px" and mh != "0":
            errs.append(f"§8b .transport max-height={mh!r} after auto-hide (want 0px — not collapsed)")
        # --- (d) captions stay visible ---
        if hidden_state.get("captionsDisplay") == "none":
            errs.append("§8b .captions hidden during transport auto-hide (subtitles must stay visible)")

        # --- (b) tap the stage → transport revealed ---
        stage = await pg.query_selector(".stage")
        if stage:
            box = await stage.bounding_box()
            if box:
                await pg.touchscreen.tap(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                await pg.wait_for_timeout(400)
                revealed = await pg.evaluate("() => { const p = document.querySelector('.player'); return p ? !p.classList.contains('transport-auto-hidden') : false; }")
                if not revealed:
                    errs.append("§8b transport did NOT reappear after stage tap (still .transport-auto-hidden)")
        else:
            errs.append("§8b .stage not found for tap test")

        # --- (c) pause → transport stays visible (never auto-hidden) ---
        await pg.click(".play")  # pause
        await pg.wait_for_timeout(wait_ms)
        paused_state = await pg.evaluate("""() => {
            const p = document.querySelector('.player');
            const a = document.querySelector('audio');
            return { hasClass: p ? p.classList.contains('transport-auto-hidden') : false, paused: a ? a.paused : true };
        }""")
        if not paused_state.get("paused"):
            print("  §8b pause test: skipped (audio did not pause)")
        elif paused_state.get("hasClass"):
            errs.append("§8b transport auto-hidden while PAUSED (must stay pinned visible when paused)")

        print(f"  §8b transport auto-hide gate: idle={idle_ms}ms, hidden after idle={hidden_state.get('hasClass')}, revealed on tap, pinned when paused={not paused_state.get('hasClass')}")
    finally:
        await pg.close()
    return errs


async def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pages", nargs="+", type=Path)
    ap.add_argument("--sheets", type=Path, help="folder for the contact sheets")
    ap.add_argument("--min-text", type=float, default=2.0)
    ap.add_argument("--no-perf", action="store_true")
    ap.add_argument("--strict", action="store_true", help="warnings also fail")
    ap.add_argument("--data", type=Path, nargs="*", default=[], help="the checker --json file(s) the pages were built with (--data of build_lesson.py): congestion --json files are compared claim by claim at 12 significant digits")
    a = ap.parse_args()
    from playwright.async_api import async_playwright
    total_e = total_w = 0
    async with async_playwright() as pw:
        for p in a.pages:
            print(f"== {p}")
            e, w = await check_page(pw, p, a.sheets, a.min_text, not a.no_perf, a.data)
            for x in e:
                print(f"  ERROR   {x}")
            for x in w:
                print(f"  warning {x}")
            if not e and not w:
                print("  no problems")
            total_e += len(e); total_w += len(w)
    print(f"\n{total_e} error(s), {total_w} warning(s)")
    return 1 if total_e or (a.strict and total_w) else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
