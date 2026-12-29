#!/usr/bin/env python3
"""Gate 5 regression test — "the LAST Pause & Predict question must not skip to the next video"
(lesson-animator v5.9.1 fix; bug: the player armed its next-part countdown on the engine's
"answered" message — the answer-validation instant — so the fixed DELAY countdown fired
load(cur+1) mid-reaction / mid-tail while the main audio was still paused).

What this gate does, on a built lab's lesson player:
  1. serves the site over HTTP (optionally under a simulated GitHub Pages subpath),
  2. opens the all-parts player on a NON-FINAL part (default Part 1) with auto-advance ON,
  3. seeks into the part's LAST question, waits for the auto-pause,
  4. validates an answer — WRONG branch and RIGHT branch (independent runs),
  5. asserts while polling player + engine state every 0.25 s:

     AUTO mode (v5.4+ engines with resumeTimers):
       A1  no navigation to another part before the lesson's genuine "ended"
       A2  the next-part countdown is never armed before genuine "ended"
       A3  the main audio resumes after validation and plays the remaining tail
       A4  the playhead never overshoots EOF (t > dur) and never seeks past it
       A5  the part never restarts from 0 after validation (secondary bug of the same fix)
       A6  if the chosen option carries a reaction clip for this language: the clip plays,
           reaches ~its full duration, and completes before the main audio resumes
       A7  after genuine "ended" the designed auto-advance still fires (ended + DELAY)
     FREEZE mode (v5.1/v5.2 engines, manual resume):
       F1  answering never arms the next-part countdown (a mid-card timer must not navigate)
       F2  a manual transport Play resumes the tail; no navigation before genuine "ended"
       F3  after genuine "ended" the designed auto-advance still fires

Usage:
  python3 test_last_question.py <repo_root|docs_dir|lessons_dir> [--port N] [--prefix fr/]
      [--part part-1] [--lessons-dir PATH] [--subpath NAME] [--mobile] [--json OUT]
      [--branches both|wrong|right] [--allow-single-part]

--allow-single-part: for single-part players (no next part exists, so no navigation jump is
possible) run the engine-level assertions only — resume after validation, no EOF overshoot, no
restart-from-0, reaction completes, and the "finished" end box appears only after genuine "ended".

Exit codes: 0 = all assertions pass, 1 = at least one FAIL, 2 = not applicable
(no shared-engine lessons player found — e.g. standalone inline-artifact part pages).
"""
import functools
import http.server
import json
import re
import sys
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

# --------------------------------------------------------------------------- args

def parse_args(argv):
    opts = {"port": 8471, "prefix": "", "part": "part-1", "lessons_dir": None,
            "subpath": None, "mobile": False, "json": None, "branches": "both",
            "allow_single": False}
    pos = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--port":
            opts["port"] = int(argv[i + 1]); i += 2
        elif a == "--prefix":
            p = argv[i + 1].strip("/")
            opts["prefix"] = (p + "/") if p else ""
            i += 2
        elif a == "--part":
            opts["part"] = argv[i + 1]; i += 2
        elif a == "--lessons-dir":
            opts["lessons_dir"] = argv[i + 1]; i += 2
        elif a == "--subpath":
            opts["subpath"] = argv[i + 1].strip("/"); i += 2
        elif a == "--mobile":
            opts["mobile"] = True; i += 1
        elif a == "--json":
            opts["json"] = argv[i + 1]; i += 2
        elif a == "--branches":
            opts["branches"] = argv[i + 1]; i += 2
        elif a == "--allow-single-part":
            opts["allow_single"] = True; i += 1
        else:
            pos.append(a); i += 1
    if not pos:
        sys.exit(__doc__)
    opts["target"] = Path(pos[0]).resolve()
    return opts

# --------------------------------------------------------------------------- discovery

def find_lessons_dir(opts):
    """Return (docs_dir, lessons_dir) or (None, None) when not applicable."""
    t = opts["target"]
    if opts["lessons_dir"]:
        ld = Path(opts["lessons_dir"]).resolve()
        return ld.parent, ld
    # target itself is a lessons dir (player index.html + part-* + lesson-engine.js)
    if (t / "index.html").is_file() and (t / "lesson-engine.js").is_file() and list(t.glob("part-*")):
        return t.parent, t
    docs = t / "docs" if (t / "docs").is_dir() else t
    cand = docs / (opts["prefix"] + "lessons")
    if cand.is_dir() and (cand / "lesson-engine.js").is_file():
        return docs, cand
    # legalization-course shape: docs/labs/lab-XX/lessons (prefix selects language root)
    labs = docs / (opts["prefix"].rstrip("/") + "/labs" if opts["prefix"] else "labs")
    if labs.is_dir():
        found = sorted(labs.glob("lab-*/lessons"))
        if found:
            return docs, found[0]
    return None, None


def parse_mount_json(part_html: Path):
    """Parse the inline LessonEngine.mount({...}) storyboard of a built part page."""
    h = part_html.read_text(encoding="utf-8")
    m = re.search(r"LessonEngine\.mount\((\{.*)", h, re.S)
    if not m:
        return None
    try:
        cfg, _ = json.JSONDecoder().raw_decode(m.group(1))
    except Exception:
        return None
    return cfg.get("sb", cfg)


def last_question_info(sb, lang):
    """Return (options, correct_idx, reaction_expected) for the part's LAST question."""
    if not sb:
        return None, None, False
    qs = sb.get("questions")
    if qs:  # auto mode: list of question defs
        q = qs[-1]
    else:   # freeze mode: single closing question
        q = sb.get("question")
    if not isinstance(q, dict):
        return None, None, False
    opts = q.get("options") or []
    correct = next((i for i, o in enumerate(opts) if o.get("correct") is True), None)
    reaction = False
    if opts:
        # reaction expected if ANY option carries a reaction clip for this language
        for o in opts:
            rx = o.get("reaction") or {}
            au = rx.get("audio")
            if isinstance(au, dict) and (au.get(lang) or au.get("en")):
                reaction = True
            elif isinstance(au, str) and au:
                reaction = True
    return opts, correct, reaction


def player_cfg(player_html: Path):
    h = player_html.read_text(encoding="utf-8")
    m = re.search(r"const CFG = (\{.*?\});", h, re.S)
    if not m:
        return None, h
    try:
        return json.loads(m.group(1)), h
    except Exception:
        return None, h

# --------------------------------------------------------------------------- serving

class _LimitedReader:
    """File wrapper that yields at most n bytes (for 206 partial responses)."""
    def __init__(self, f, n):
        self.f = f
        self.n = n

    def read(self, k=-1):
        if self.n <= 0:
            return b""
        if k < 0 or k > self.n:
            k = self.n
        data = self.f.read(k)
        self.n -= len(data)
        return data

    def close(self):
        self.f.close()


class RangeHandler(http.server.SimpleHTTPRequestHandler):
    """Static handler WITH HTTP Range support (plain SimpleHTTPRequestHandler does not
    implement Range, and Chromium then reports seekable=[0,0] on m4a audio — every
    seek silently clamps to 0 and the gate cannot reach the last question).
    GitHub Pages supports Range, so this also matches production behavior."""

    subpath = ""

    def translate_path(self, path):
        if self.subpath:
            prefix = "/" + self.subpath
            if path == prefix or path.startswith(prefix + "/"):
                path = path[len(prefix):] or "/"
        return super().translate_path(path)

    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        super().end_headers()

    def send_head(self):
        import os
        rng = self.headers.get("Range")
        path = self.translate_path(self.path)
        if not rng or not os.path.isfile(path):
            return super().send_head()
        m = re.match(r"bytes=(\d*)-(\d*)", rng)
        if not m:
            return super().send_head()
        size = os.path.getsize(path)
        first, last = m.group(1), m.group(2)
        if first == "":
            n = int(last or 0)
            start = max(size - n, 0)
            end = size - 1
        else:
            start = int(first)
            end = int(last) if last else size - 1
        end = min(end, size - 1)
        if start >= size or start > end:
            self.send_error(416, "Requested Range Not Satisfiable")
            return None
        try:
            f = open(path, "rb")
        except OSError:
            self.send_error(404, "File not found")
            return None
        f.seek(start)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        return _LimitedReader(f, end - start + 1)

    def log_message(self, *a):
        pass

    def copyfile(self, source, outputfile):
        try:
            super().copyfile(source, outputfile)
        except (BrokenPipeError, ConnectionResetError):
            pass  # client aborted mid-transfer (normal when the browser seeks media) — not a test failure


def serve(docs: Path, port: int, subpath):
    # NB: the subpath must live on the handler CLASS — setting it on the functools.partial
    # object would never reach the per-request instances (silent 404s on every subpath URL)
    cls = type("BoundRangeHandler", (RangeHandler,), {"subpath": subpath or ""})
    handler = functools.partial(cls, directory=str(docs))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

# --------------------------------------------------------------------------- browser probes

FRAME_STATE_JS = """() => {
  const au = document.getElementById('lesson-audio') || document.querySelector('audio');
  const st = document.querySelector('.stage');
  const L = window.__lesson || {};
  const R = L.reaction || null;
  let rx = null;
  if (R) {
    let d = null;
    try { d = R.el && R.el.duration; } catch (e) {}
    rx = { active: !!R.active, audioPlaying: !!R.audioPlaying,
           audioTime: R.audioTime != null ? +(+R.audioTime).toFixed(2) : null,
           audioDur: (d && isFinite(d) && d > 0) ? +d.toFixed(2) : null };
  }
  return {
    t: au ? +au.currentTime.toFixed(2) : null,
    dur: au && au.duration && isFinite(au.duration) ? +au.duration.toFixed(2) : null,
    paused: au ? au.paused : null,
    ended: au ? au.ended : null,
    readyState: au ? au.readyState : null,
    asking: st ? st.classList.contains('asking') : null,
    reaction: rx,
  };
}"""

PLAYER_STATE_JS = """() => {
  const f = document.querySelector('.pl-frame');
  const nb = document.querySelector('.pl-next');
  const m = f && f.src ? /part-(\\d+)/.exec(f.src) : null;
  const h = /part[-=](\\d+)/.exec(location.hash || '');
  return {
    cur: m ? +m[1] : (h ? +h[1] : null),
    hash: location.hash,
    frameSrc: f ? f.src : null,
    nextBoxOn: nb ? nb.classList.contains('on') : null,
    autoOn: (document.querySelector('.pl-auto') || {}).checked,
    msglog: (window.__msglog || []).slice(-20),
  };
}"""

INSTRUMENT_JS = """() => {
  window.__msglog = [];
  window.addEventListener('message', (e) => {
    if (e.data && e.data.lesson) window.__msglog.push({ ev: e.data.ev, t: e.data.t, q: e.data.q,
      last: e.data.last, at: +(performance.now() / 1000).toFixed(2) });
  });
}"""

# --------------------------------------------------------------------------- main gate

def run_branch(page, base, prefix, part, part_n, mode, branch, correct_idx, reaction_expected,
               delay, mobile, failures, evidence, single=False):
    tag = f"[{part}/{branch}]"
    # #part-N makes every player generation (incl. v5.1/v5.2 landing-only players) load the part
    page.goto(f"{base}/{prefix}lessons/index.html#part-{part_n}")
    page.wait_for_timeout(1800)
    page.evaluate(INSTRUMENT_JS)
    # auto-advance must be ON (players default to on; localStorage may have turned it off)
    page.evaluate("""() => { const cb = document.querySelector('.pl-auto');
      if (cb && !cb.checked) cb.click(); }""")
    # find the booted part frame
    frame = None
    deadline = time.time() + 30
    while time.time() < deadline:
        for f in page.frames:
            if f"/{part}/" in f.url:
                try:
                    ok = f.evaluate("""() => !!(window.__lesson && (
                        (window.__lesson.questions && window.__lesson.questions.length) ||
                        typeof window.__lesson.question === 'number'))""")
                    if ok:
                        frame = f
                        break
                except Exception:
                    pass
        if frame:
            break
        time.sleep(0.4)
    if not frame:
        failures.append(f"{tag} FAIL boot: part frame with a booted engine not found")
        return
    info = frame.evaluate("""() => {
      const L = window.__lesson;
      let qs = [];
      if (L.questions && L.questions.length)
        qs = L.questions.map(q => (q && typeof q === 'object') ? (q.t != null ? q.t : q.at) : q)
                        .filter(x => typeof x === 'number' && isFinite(x));
      else if (typeof L.question === 'number') qs = [L.question];
      return { dur: L.duration, qs };
    }""")
    dur, qs = info["dur"], info["qs"]
    if not qs:
        failures.append(f"{tag} FAIL boot: no question times exposed by the engine")
        return
    last_t = max(qs)
    evidence[f"{part}/{branch}"]["question_t"] = last_t
    evidence[f"{part}/{branch}"]["duration"] = dur

    # seek just before the LAST question and play into it
    if mode == "auto":
        frame.evaluate(f"() => {{ window.__lesson.seek({last_t - 1.5}); window.__lesson.play(); }}")
    else:
        # freeze engines do not expose seek/play: drive the DOM like a user (scrub + transport)
        deadline = time.time() + 15
        while time.time() < deadline:
            rs = frame.evaluate("() => (document.getElementById('lesson-audio')||{}).readyState")
            if rs and rs >= 1:
                break
            time.sleep(0.3)
        frame.evaluate(f"""() => {{
          const au = document.getElementById('lesson-audio');
          au.currentTime = {last_t - 1.5};
          const sc = document.querySelector('.scrub input');
          if (sc) {{ sc.value = String({last_t - 1.5}); sc.dispatchEvent(new Event('input', {{bubbles:true}})); }}
        }}""")
        frame.click(".play")
    # wait for the auto-pause at the last question
    deadline = time.time() + 25
    asking = False
    while time.time() < deadline:
        st = frame.evaluate(FRAME_STATE_JS)
        if st["asking"]:
            asking = True
            break
        time.sleep(0.25)
    if not asking:
        failures.append(f"{tag} FAIL trigger: never auto-paused at the last question (t={last_t})")
        return
    t_at = frame.evaluate(FRAME_STATE_JS)["t"]

    # click the chosen option on the live card
    sel = ".ov-question.live .qbtns button" if mode == "auto" else ".stage.asking .qbtns button"
    btns = frame.query_selector_all(sel)
    if not btns:
        failures.append(f"{tag} FAIL trigger: no live option buttons (" + sel + ")")
        return
    if branch == "right" and correct_idx is not None and correct_idx < len(btns):
        chosen = correct_idx
    elif branch == "wrong" and correct_idx is not None:
        chosen = next((i for i in range(len(btns)) if i != correct_idx), 0)
    else:
        chosen = 0 if branch == "wrong" else min(1, len(btns) - 1)
    btns[chosen].click()
    t0 = time.time()

    start_cur = page.evaluate(PLAYER_STATE_JS)["cur"]
    polls = []

    def poll_once(dt):
        ps = page.evaluate(PLAYER_STATE_JS)
        try:
            fs = frame.evaluate(FRAME_STATE_JS)
        except Exception:
            fs = {}
        polls.append({"dt": dt, "player": {k: ps[k] for k in ("cur", "hash", "nextBoxOn")},
                      "frame": {k: fs.get(k) for k in ("t", "paused", "ended", "asking")},
                      "reaction": fs.get("reaction")})
        return ps, fs

    ended_seen_at = None
    jump_at = None
    max_t = t_at
    min_t_after = t_at
    resume_dt = None
    react_played = False
    react_completed = False
    react_max_time = 0.0
    react_dur = None
    last_react_playing_dt = None
    nextbox_before_ended = False

    def absorb(dt, ps, fs):
        nonlocal ended_seen_at, jump_at, max_t, min_t_after, resume_dt
        nonlocal react_played, react_completed, react_max_time, react_dur
        nonlocal last_react_playing_dt, nextbox_before_ended
        if fs.get("t") is not None:
            max_t = max(max_t, fs["t"])
            if dt > 0.6:
                min_t_after = min(min_t_after, fs["t"])
        if fs.get("ended") and ended_seen_at is None:
            ended_seen_at = dt
        if ps["cur"] not in (None, start_cur):
            jump_at = dt
        if ps["nextBoxOn"] and ended_seen_at is None:
            nextbox_before_ended = True
        if fs.get("paused") is False and fs.get("t") is not None and fs["t"] > t_at + 0.3 and resume_dt is None:
            resume_dt = dt
        rx = fs.get("reaction")
        if rx:
            if rx.get("audioPlaying"):
                react_played = True
                last_react_playing_dt = dt
                react_max_time = max(react_max_time, rx.get("audioTime") or 0)
                if rx.get("audioDur"):
                    react_dur = rx["audioDur"]
            elif react_played:
                react_completed = True

    if mode == "freeze":
        # F1: answering must NOT arm the next-part countdown — watch 3.5 s with the card up
        deadline = time.time() + 3.5
        while time.time() < deadline and jump_at is None:
            time.sleep(0.25)
            ps, fs = poll_once(round(time.time() - t0, 2))
            absorb(polls[-1]["dt"], ps, fs)
        # F2: the designed freeze-flow resume is a manual transport Play — click it like a user
        if jump_at is None:
            try:
                frame.click(".play")
            except Exception as e:
                failures.append(f"{tag} FAIL F2: transport Play not clickable ({e})")
        timeout = min(max((dur - t_at) + delay + 15, 20), 60)
    else:
        timeout = min(max((dur - t_at) + 45, 25), 100)

    while time.time() - t0 < timeout and jump_at is None:
        time.sleep(0.25)
        dt = round(time.time() - t0, 2)
        ps, fs = poll_once(dt)
        absorb(dt, ps, fs)
        if ended_seen_at is not None and dt - ended_seen_at > delay + 6:
            break
    ev = evidence[f"{part}/{branch}"]
    ev["polls"] = len(polls)
    ev["ended_seen_at"] = ended_seen_at
    ev["jump_at"] = jump_at
    ev["resume_dt"] = resume_dt
    ev["max_t"] = max_t
    ev["react_played"] = react_played
    ev["react_completed"] = react_completed
    ev["react_max_time"] = react_max_time
    ev["react_dur"] = react_dur
    ev["timeline"] = polls

    # ---- assertions
    if jump_at is not None and ended_seen_at is None:
        failures.append(f"{tag} FAIL A1/F2: player navigated to another part "
                        f"at dt={jump_at}s BEFORE the lesson genuinely ended (bug reproduced)")
    if jump_at is not None and ended_seen_at is not None and jump_at < ended_seen_at:
        failures.append(f"{tag} FAIL A1: jump at dt={jump_at} precedes genuine ended at dt={ended_seen_at}")
    if nextbox_before_ended:
        failures.append(f"{tag} FAIL A2/F1: next-part countdown armed before genuine 'ended'")
    if mode == "auto":
        if resume_dt is None and ended_seen_at is None:
            failures.append(f"{tag} FAIL A3: main audio never resumed after validation "
                            f"(stuck paused at t={t_at})")
        if max_t > dur + 0.15:
            failures.append(f"{tag} FAIL A4: playhead overshot EOF (max t={max_t} > dur={dur})")
        if t_at > 5 and min_t_after < 2.0 and jump_at is None:
            failures.append(f"{tag} FAIL A5: part restarted from 0 after validation (min t={min_t_after})")
        if reaction_expected:
            if not react_played:
                failures.append(f"{tag} FAIL A6: reaction clip never played")
            else:
                if not react_completed:
                    failures.append(f"{tag} FAIL A6: reaction clip did not complete")
                if react_dur and react_max_time < react_dur - 0.4:
                    failures.append(f"{tag} FAIL A6: reaction clip cut short "
                                    f"({react_max_time}s of {react_dur}s)")
                if resume_dt is not None and last_react_playing_dt is not None and \
                        resume_dt < last_react_playing_dt - 0.5:
                    failures.append(f"{tag} FAIL A6: main audio resumed while the reaction clip was still playing")
    else:
        if resume_dt is None and ended_seen_at is None:
            failures.append(f"{tag} FAIL F2: manual transport Play did not resume the tail")
    # A7/F3: the designed post-"ended" behavior must still fire — auto-advance to the next
    # part, or (single-part players) the "finished every part" end box
    if ended_seen_at is not None:
        if single:
            endbox = any(p["player"]["nextBoxOn"] for p in polls if p["dt"] >= ended_seen_at)
            if not endbox:
                failures.append(f"{tag} FAIL A7: end box did not appear after genuine 'ended'")
        elif jump_at is None:
            failures.append(f"{tag} FAIL A7/F3: auto-advance did not fire within {delay}+6s after genuine 'ended'")


def main():
    opts = parse_args(sys.argv[1:])
    docs, lessons = find_lessons_dir(opts)
    if not lessons:
        print("SKIP: no shared-engine lessons player found (not applicable)")
        sys.exit(2)
    engine = lessons / "lesson-engine.js"
    player = lessons / "index.html"
    if not engine.is_file():
        print(f"SKIP: no lesson-engine.js in {lessons}")
        sys.exit(2)
    mode = "auto" if "resumeTimers" in engine.read_text(encoding="utf-8") else "freeze"
    if not player.is_file():
        print(f"SKIP: no all-parts player (index.html) in {lessons} — standalone part pages only")
        sys.exit(2)
    cfg, player_src = player_cfg(player)
    cfg_parts = (cfg or {}).get("parts", [])
    parts = [p["src"].split("/")[0] for p in cfg_parts] or \
        sorted(p.name for p in lessons.glob("part-*") if p.is_dir())
    single = len(parts) < 2
    if single and not opts["allow_single"]:
        print("SKIP: fewer than 2 parts — no next part to jump to "
              "(use --allow-single-part to run the engine-level assertions only)")
        sys.exit(2)
    part = opts["part"]
    if part not in parts:
        part = parts[0]
    if not single and parts.index(part) >= len(parts) - 1:
        print(f"SKIP: {part} is the FINAL part — the gate needs a non-final part")
        sys.exit(2)
    part_n = next((p.get("n") for p in cfg_parts if p.get("src", "").split("/")[0] == part),
                  parts.index(part) + 1)
    delay = (cfg or {}).get("nextDelay", 7)
    lang = opts["prefix"].rstrip("/") or "en"
    sb = parse_mount_json(lessons / part / "index.html")
    opts_list, correct_idx, reaction_expected = last_question_info(sb, lang)
    fixed = "v5.9.1" in player_src or "play(fromTimer)" in engine.read_text(encoding="utf-8")
    print(f"gate: lessons={lessons}")
    print(f"gate: mode={mode} parts={len(parts)} target={part} (non-final) lang={lang} "
          f"delay={delay}s reaction_expected={reaction_expected} v5.9.1-fixed={fixed}")

    srv = serve(docs, opts["port"], opts["subpath"])
    base = f"http://127.0.0.1:{opts['port']}" + (f"/{opts['subpath']}" if opts["subpath"] else "")
    failures = []
    evidence = {}
    branches = ["wrong", "right"] if opts["branches"] == "both" else [opts["branches"]]
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
            ctx = browser.new_context(
                viewport={"width": 390, "height": 844} if opts["mobile"] else {"width": 1360, "height": 1000},
                has_touch=opts["mobile"])
            page = ctx.new_page()
            for branch in branches:
                evidence[f"{part}/{branch}"] = {}
                print(f"--- branch: {branch} ---")
                run_branch(page, base, opts["prefix"], part, part_n, mode, branch, correct_idx,
                           reaction_expected, delay, opts["mobile"], failures, evidence,
                           single=single)
            browser.close()
    finally:
        srv.shutdown()
    if opts["json"]:
        Path(opts["json"]).write_text(json.dumps({"mode": mode, "part": part, "lang": lang,
                                                  "failures": failures, "evidence": evidence}, indent=1),
                                      encoding="utf-8")
    for f in failures:
        print(f)
    if failures:
        print(f"RESULT: FAIL ({len(failures)} assertion(s))")
        sys.exit(1)
    print("RESULT: PASS — last question validated (wrong+right), no premature navigation, "
          "reaction/tail played cleanly, auto-advance only after genuine 'ended'")
    sys.exit(0)


if __name__ == "__main__":
    main()
