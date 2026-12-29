---
name: lesson-animator
description: Turn one part of an eda-learning lab's narration into an animated, interactive lesson page drawn live in the browser and synced to the voice (word-timed text, zooms, counters, auto-pause "pause and guess", click-to-try, EN/FR/ZH from one storyboard), with natural pauses and optional MP4 export. Six scenes: "graph" (partitioning/clustering - nodes, splits, cut), "floorplan" (floorplanning - B*-tree + blocks dropping onto the skyline), "placement" (placement - cells and net boxes on a chip floor, SA run replayed move by move), "routing" (detailed routing - track grid, blockages, cell pins, access points), "pattern" (DRC pattern matching - layered rectangles, min-space edge-pair and min-width rules, measurement overlays, violation markers) and "match" (LVS device matching - schematic/layout device cards, binding arrows, per-pair type verdicts, matched/mismatch counters). Use when asked for a dynamic or animated video/lesson for a lab, or to add one next to the site's video parts.
---

# Lesson animator (version 5.14.1)

Full dated history — including the measured before/after metrics every engine entry must
carry — lives in [CHANGELOG.md](CHANGELOG.md).

## What changed

**Rule (added 2026-12-22): every engine CHANGELOG entry MUST include measured before/after
metrics** (widths in px/%, heights, stage %) — an unmeasured claim is how regressions ship
(proven: v5.10.0's CHANGELOG asserted the desktop transport kept the "same visual rhythm as
before" without measuring, and the desktop regression shipped). Current engine version:
`VERSION` in `scripts/build_lesson.py` (5.14.1). Latest entries: **5.14.1** UX fixes — Questions
toggle decoupled from subtitles (the $(".tbtn") selector matched the Questions button when cfg.subs
was set, hiding captions on every toggle) + checkpoint re-arming on toggle OFF (dismissAsk(false)
re-arms instead of consuming) + pill-style toggle matching Sounds; mobile/fullscreen transport
auto-hide after 5s idle while playing (tap to reveal, pinned when paused/scrubbing/asking);
pattern-scene camera restored to Lab 4 cubic in-out ease (was smootherstep easeCam override);
**5.14.0** new "match" scene — LVS
device matching (learn_lvs Lab 07): schematic/layout device cards side by side, binding arrows,
per-pair type verdicts revealed one at a time, matched/mismatch counters, flip-a-type try-it bench;
engine recomputes the match with the course core's matchDevices rule (code-point sort, NOT
localeCompare) and verifies the data file's "match" block both ways; **5.13.2** horizontal camera slide fix — center-locked (cx,cy,scale) interpolation + vertical/scale-only safe-zone clamp (the v5.13.0 horizontal dodge slid the chip flush-left on zoom) + destination pre-clamp + contained-shape label fix + the `check_lesson.py` §7 chip-centerX gate (validated FAIL on v5.13.1); **5.13.1** playback-regression fixes —
critically damped zero-bounce camera (smootherstep) + gliding safe-zone clamp offset with a §3b-safe
safety override + instant snap on seek/scrub, and the audio seek/scrub stutter eliminated (scrub drag
pauses audio + moves visuals only, ONE clean commit seek, monotonic `seekToken`/`au.seeking` guards,
one audio element at a time) + the `check_lesson.py` §6 seek/scrub regression gate (validated FAIL on
v5.13.0); **5.13.0** "Dark Silicon CAD"
design system (shared `--ds-*` tokens) + top safe-zone camera clamp + auto-compact titles
(fixes headline-vs-figure overlap) + spring camera easing + 3D-lift/focus dim + kinetic
micro-animations + the `check_lesson.py` §3b overlap gate; **5.12.0** pattern-scene enclosure
measurement/marker + marker `rule_id`; **5.11.0** Hybrid Adaptive
Mobile Video (native fullscreen + orientation lock + iOS CSS pseudo-fullscreen relayed
part→player→shell + localized rotate hint + Screen Wake Lock + automatic landscape theater
mode with viewport-locked iframes and a height-driven 16:9 stage); **5.10.1** desktop
transport 2-row flex layout fix (v5.10.0 regression); **5.10.0** mobile full-bleed stage +
compact control bar + fullscreen button. See CHANGELOG.md for the full history.

Builds a web page that plays the narration and **draws the lesson live** (not a video file). One storyboard
drives English and French; each animation is anchored to a word in each language, so it lands on that word
whatever the language's pace. Everything on screen is a pure function of the audio time, so seeking, the 1×–2×
speed buttons and frame-by-frame MP4 recording all agree.

**Scenes** (`"scene"` in the storyboard):
| Scene | For | Picture | Worked example |
|---|---|---|---|
| `graph` (default) | partitioning, clustering | nodes, weighted edges, splits, cut counter, balance bars | `examples/lab03-part1/` |
| `floorplan` | floorplanning (Lab 05 B*-tree) | B*-tree + floor: blocks fly out of their node and fall onto the skyline; swap / turn / move; bounding box, wasted squares, fits the outline | `examples/lab05-floorplan-demo/` |
| `placement` | placement (Lab 07 simulated annealing; Lab 06 congestion heat map) | chip floor with walls, cells, a box per net, wirelength counter; one move up close (ghost, change in wirelength, dice against the chance, verdict), fast replay of a run, thermometer, accepted/rejected tally, chart of current and best, spread over seeds; v5.1: optional heat-grid overlay (GCell lattice + per-tile colour) with the `deposit` replay of the congestion checker's events, heat counters, tile highlight | `examples/lab07-placement-demo/`, `examples/lab06-congestion-demo/` |
| `routing` | detailed routing (pin access) | 12×8 track grid, blockage rectangles, movable cell pins, computed access-point markers, dashed pin→access arrows, try-it nudge bench | (no example shipped; proven in `eda-detailed-routing-lesson03/`) |
| `pattern` (v5.9) | DRC layout pattern matching (learn_pattern_matching) | chip floor with layered rectangles (M1/M2/VIA), min-space edge-pair and min-width rules recomputed by the engine, gap/width measurement overlays with verdict badges, violation markers + count widget, pair/width try-it bench | `examples/pattern-demo/` |
| `match` (v5.14.0) | LVS device matching (learn_lvs Lab 07) | two columns of device cards (schematic left, layout right) with id + type badge + pin→net labels, curved binding arrows between bound pairs, per-pair ✓/✗ type verdicts revealed one at a time, matched/mismatch counters, flip-a-type try-it bench | `examples/match-demo/` |

Read the example's README for the scene you use. Version 4 changed nothing for the graph scene: the Lab 03 example
gives pixel-identical frames and the same check result as version 3.

## Hard rules
1. **Numbers come from the lab's rules.** Every number the narration or a text states goes in `claims`; the engine
   recomputes it (graph: cut, legality, the course's mulberry32 dealer; floorplan: the course's B*-tree packing)
   and the checker fails on any mismatch. Floorplan: build with `--data <checker --json>`, and the engine also
   re-packs every tree of the lab checker and must agree with all of them. Placement: build with
   `--data <trace json> ... <seeds json>` (SA traces; the engine runs the annealer itself — the course's
   mulberry32 and draw order — and must agree with every move of every trace and with every seed of the seeds
   file), or with `--data <congestion checker --json>` (Lab 06: each run becomes a static placement replay whose
   ordered deposit events the engine recomputes and must agree with, event by event; pass the same file to
   `check_lesson.py --data` to compare every claim with the file at 12 significant digits).
2. **Never edit the teacher's pipeline.** The lesson page sits *next to* the course video. It reads the
   transcript and (optionally) the site's existing part audio; it writes only into the site repo
   (or a folder the user names).
3. **One storyboard per part, both languages in it.** Each anchor has an `en` and an `fr` word; each text has
   `en` and `fr`. A word that occurs twice in a slide is written `"three#1"` (second occurrence).
4. **Run the checker before showing anything** (`scripts/check_lesson.py`, 0 errors, 0 warnings), and look at
   the contact sheet of each language.
5. Long network steps (voice) print one line per sentence; if nothing new appears for a minute, stop, ask the
   user to switch VPN server or check network, and rerun the same command (finished sentences are cached).
6. **Colours follow the lab**: graph = group colours (the group holding the first node name is blue);
   floorplan = one fixed colour per block id (from the checker JSON), left child solid, right child dashed.
7. **Outer-shell palette is canonical** (added 2026-12-29): `engine/player.html`, `engine/lesson.css`
   and every site shell/lab stylesheet declare the Dark Silicon shell palette from
   `reference/shell-tokens.css` VERBATIM (light accent `#0f766e`, dark accent `#2dd4bf`, dark bg
   `#0d1117` …) — Home, player and lab must compute identical colors in both themes, enforced by
   `auto-lab/scripts/check_theme_parity.py`. Scene-semantic colors (group colours, nmos/pmos badges,
   status colors) stay scene-owned.

## Inputs (ask once, then write them in the part's folder `lessons/part-N/README.md`)
| Input | Example |
|---|---|
| Transcript(s) | `courses/<course>/<module>/transcript.md` (EN), `i18n/fr/<module>/transcript.md` (FR) |
| Part's slide range | transcript slides `1-6` (the site's `PARTS` use PDF pages; code slides make them differ) |
| Voice source | A) new voice: `voice_build.py` (preferred) · B) the site's `docs/parts/part-N.mp4` + `.vtt`: `timing_from_vtt.py` · C) no voice yet: `draft_timing.py` (silent, to write and check the storyboard early) |
| Voices (A) | listen to samples first; e.g. `en-US-AndrewMultilingualNeural`, `fr-FR-VivienneMultilingualNeural`, `--rate=-4%` |
| Voices (Lab 05) | en-US-AndrewMultilingualNeural, fr-FR-RemyMultilingualNeural, `--rate=-4%` (exact word timings) |
| Lab data | graph: the module's `examples/*.json`; floorplan: the checker's `--json` output (`bstar_check.py --json > examples/bstar-check.json` or a build folder); placement: the checker's trace files and seeds file (`examples/trace_seed42_60.json ... seeds_1_200.json`); pattern (v5.9): the pattern checker's `--json` (chip, layers, shapes, rules, markers — see `examples/pattern-demo/data/tiny-patterns.json`); match (v5.14.0): the LVS checker's `--json` (schematic + layout devices, binding, golden match — see `examples/match-demo/data/tiny-lvs.json`) |
| Output | site repo `docs/lessons/part-N/` and `docs/fr/lessons/part-N/` |

## Steps (one Claude Code conversation per part is plenty)
1. **Read** `reference/storyboard.md` (format; the floorplan scene has its own section) and
   `reference/design-rules.md`. List the part's spoken sentences in each language:
   `python3 scripts/lessonlib.py <transcript.md> 1-6 --repo <teacher clone>`. EN and FR should have the same
   sentences per slide; if not, anchors still work (they search the whole slide), but compare the two lists.
2. **Write `storyboard.json`**, starting from the example of your scene. Keep its rhythm (one idea per sentence,
   one visual change per idea). Floorplan: trees by the checker's names (`golden`, `lift`, ...), `placed` keyed
   on the word naming each block, the lesson plan from the module's notes (which tree, which blocks, when the
   skyline or the bounding box shows). Since v5.3 give **each part 1–2 mid-part "Pause & Predict" checkpoints**
   (`"questions": [...]`, one overlay `{"type": "question", "q": i, ...}` per checkpoint, `at` a mid-part anchor)
   in addition to the closing `"question"`.
3. **Draft check (optional, no voice needed)**:
   `python3 scripts/draft_timing.py --transcript T --slides 1-6 --lang en --storyboard SB --repo <clone> --out-audio build/draft-en.m4a --out-timing build/draft-timing-en.json`,
   then steps 5–6 with those files. Fix the storyboard while the voices are not chosen yet.
4. **Voice + timings** for each language:
   - A (new, natural voice, exact word timings):
     `python3 scripts/voice_build.py --transcript T --slides 1-6 --lang en --voice V --rate=-4% --storyboard SB --repo <teacher clone> --workdir .cache/voice --out-audio build/lesson-en.m4a --out-timing build/timing-en.json`
   - B (reuse the existing narration, estimated word timings):
     `python3 scripts/timing_from_vtt.py --transcript T --slides 1-6 --vtt docs/parts/part-1.vtt --audio docs/parts/part-1.mp4 --lang en --storyboard SB --repo <clone> --out-audio ... --out-timing ...`
   All three add the pauses (`reference/voice-and-pacing.md`).
5. **Build**: `python3 scripts/build_lesson.py --storyboard SB --timing build/timing-en.json --audio build/lesson-en.m4a --lang en --out docs/lessons/part-1 --fonts site_src/fonts --storage-key labNN-lesson-speed [--data examples/bstar-check.json]` (same for `fr` into `docs/fr/lessons/part-1`). `--fonts` self-hosts the fonts (for regions where Google Fonts is blocked). `--data` is for the floorplan scene (the checker's `--json`), for the placement scene the SA traces + seeds file, or (v5.1) the congestion checker's `--json`, or (v5.9) the pattern scene's checker `--json` (chip, layers, shapes, rules, markers). Since v5.1 the engine JS is written once to `<out>/../lesson-engine.js` and the part page references it (`../lesson-engine.js`), so it is downloaded once and cached; `--artifact` still inlines everything into one file.
6. **Check**: `python3 scripts/check_lesson.py docs/lessons/part-1/index.html docs/fr/lessons/part-1/index.html --sheets build/check`. Fix every error and warning in the storyboard (move a text, shorten it, add a pause after a sentence, move a key), rebuild, recheck. Then look at both contact sheets.
7. **Link it from the site** next to the video parts (`reference/site-integration.md`), rebuild the site, run its tests.
5b. **Subtitles in other languages** (optional): add to each `build_lesson.py` call
   `--subs fr=build/lessons/part-1/timing-fr.json` (a voiced language: its timing file) and/or
   `--subs zh=build/lessons/part-1/subs-zh.json` (a language with no voice: first
   `python3 scripts/subs_build.py --transcript i18n/zh/<module>/transcript.md --slides 1-6 --lang zh --against build/lessons/part-1/timing-en.json --out build/lessons/part-1/subs-zh.json`).
   The page then has a "Subtitles" menu: Off, the voice's language (words light up as they are said), or another
   language (the same sentence, shown whole). The choice is remembered for every part. **Every language must have
   the same number of sentences in every slide**; the build stops and names the slides that differ.
7b. **The player with all parts** (once every part of a language is built, and again after any rebuild):
   `python3 scripts/build_player.py --lessons docs/lessons --lang en --heading "<lab title>" --eyebrow "Lab NN · animated lessons" --other fr=../fr/lessons/index.html --back ../index.html --next-url ../tools/<tool>/index.html --next-label "Open the browser lab" --storage-key labNN-lessons`
   (and the same for `docs/fr/lessons` with `--other en=../../lessons/index.html`). It writes `docs/lessons/index.html`:
   part list with lengths and ✓ for finished parts, previous / next, the next part starts by itself after a 7 s
   countdown (default; `--next-delay S`, can be switched off — also armed when the part's LAST question card is
   answered, and an `ended` while that countdown is armed is ignored), a link per part (`index.html#part-3`), and the language link opens the same part.
   Each part page still works alone. Since v5.3 **part 1 loads and renders on the first visit** (no `#part-N` needed;
   the frame gets its `src` immediately), and the page follows the site's light/dark theme (`localStorage["site-theme"]`,
   synced live into the framed lesson pages). Parts built before v5.0 step 2 must be rebuilt first, and parts built
   before v5.1 too (they must reference the shared `lesson-engine.js`); the script says which.
   **v5.9.2 link-depth rule:** `--back` and `--next-url` are emitted VERBATIM (only `--other` is rebased), so they
   must be relative to the player page itself — from `docs/<lang>/lessons/` that is `../index.html` (shell) and
   `../tools/<tool>/index.html` (lab), NOT `../../…` (proven 404-on-GitHub-Pages bug, learn_compaction Lab 06
   FR/ZH players, 2026-12-22). Since v5.9.2 `build_player.py` prints a WARNING when either flag does not resolve
   to an existing file from the player page — read it before shipping.
   **Player top-bar lab link (added 2026-12-28, learn_lvs Lab 07 nav audit):** `--next-url`/`--next-label`
   (the interactive lab) is emitted in the player TOP BAR (`nav.pl-links`, `target="_top"`) as well as on the
   end screen — standing rule: home, player and lab must link to each other bidirectionally (enforced by
   `auto-lab/scripts/check_bidirectional_nav.py`). Always pass `--next-url ../tools/<tool>/index.html`
   `--next-label "…"` when building players for a lab site, and re-run `build_player.py` (all languages)
   after any lab-URL change — it regenerates ONLY the player shells (`docs/<lang>/lessons/index.html`),
   never the part pages, audio or timings.
8. Optional: `python3 scripts/record_mp4.py docs/lessons/part-1/index.html --audio ... --out lesson-part1-en.mp4` (about 3 s of work per second of video at 1280 px).

## Files
- `engine/lesson-engine.js` (core + the `graph`, `routing`, `floorplan`, `placement`, `pattern` and `match` scenes), `engine/lesson.css`, `engine/lesson.html`: the player (no library, no network).
- `scripts/lessonlib.py`: transcript → spoken sentences (the teacher's cleaner when `--repo` is given), anchors, pauses, ffmpeg concat.
- `scripts/voice_build.py`, `scripts/timing_from_vtt.py`, `scripts/draft_timing.py`, `scripts/build_lesson.py`, `scripts/check_lesson.py`, `scripts/record_mp4.py`, `scripts/build_player.py` (+ `engine/player.html`), `scripts/subs_build.py`, `scripts/serve.py` (local preview; `python3 -m http.server` cannot seek audio).
- `reference/storyboard.md`, `reference/design-rules.md`, `reference/voice-and-pacing.md`, `reference/site-integration.md`.
- `examples/lab03-part1/` (graph), `examples/lab05-floorplan-demo/` (floorplan), `examples/lab07-placement-demo/` (placement, SA), `examples/lab06-congestion-demo/` (placement heat grid, v5.1), `examples/pattern-demo/` (pattern, v5.9), `examples/match-demo/` (match, v5.14.0).

Needs: Python 3.10+, ffmpeg, `pip install playwright pillow edge-tts` (edge-tts 7.1+ for word timings), `python3 -m playwright install chromium`.
