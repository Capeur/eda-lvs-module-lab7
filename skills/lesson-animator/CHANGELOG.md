# CHANGELOG — lesson-animator

Dated history of the lesson-animator skill (`engine/`, `scripts/`, `reference/`). The current version is
stamped in `scripts/build_lesson.py` (`VERSION`) and in each built page (`<meta name="lesson:engine">`).
auto-lab's own pipeline rules live in `../auto-lab/SKILL.md` (standing sections, not here).

**Entry rule (added 2026-12-22): every engine entry MUST include measured before/after metrics**
(widths in px/%, heights, stage %) — an unmeasured claim is how regressions ship (proven: 5.10.0's
entry asserted the desktop transport kept the "same visual rhythm as before" without measuring, and
the desktop regression shipped).

## 5.14.1 — 2026-12-29 (engine: UX fixes — Questions toggle decoupling, mobile transport auto-hide, Lab 4 camera feel restore)
- **Fix 1 — Questions toggle decoupled from subtitles.** Root cause: `const ccBtn = $(".tbtn")`
  (lesson-engine.js) selected the FIRST `.tbtn` in the DOM. The Questions button carries
  `class="tbtn qbtn"` — when `cfg.subs` is set (labs with subtitle tracks), the CC button is NOT
  rendered (replaced by the `.subsel` label), so `$(".tbtn")` matched the **Questions button**.
  Clicking Questions fired BOTH the ccBtn handler (toggling `player.nocc` → `.player.nocc .captions
  { display: none; }` hid the subtitle bar) AND the qbtn handler (toggling questions). Fixed by:
  (a) `ccBtn = $(".tbtn:not([data-act])")` — only matches the true CC button; (b) `dismissAsk(consume)`
  — when the Questions toggle turns OFF mid-checkpoint, `dismissAsk(false)` re-arms
  `asked[askIdx]=false` and resets the card instead of permanently consuming it (`card.gone=true`);
  toggling back ON lets the loop re-trigger upcoming checkpoints and seeking back re-arms earlier
  ones via `resetAsk()`; (c) CSS: `.qbtn[aria-pressed="false"]` strikethrough replaced with a clean
  filled/outline pill matching the Sounds button (`.sbtn`) pattern + `aria-pressed`.
- **Fix 2 — mobile/fullscreen transport auto-hide.** On mobile/touch viewports (≤640px or coarse
  pointer) and in fullscreen (native or pseudo), the bottom `.transport` bar auto-hides after 5 s
  of inactivity WHILE PLAYING (`TRANSPORT_IDLE_MS = 5000`). The `.captions` subtitle bar (a sibling
  of `.transport`) stays visible. Reveal triggers: tap anywhere on the stage/player, any transport
  control interaction, pause, scrub, or an active Pause & Predict checkpoint (`stage.asking`).
  CSS: `.player.transport-auto-hidden .transport` collapses via `max-height: 0; opacity: 0` with a
  0.3s ease transition; in pseudo-fs/native fullscreen the stage flex-grows into the reclaimed
  height. Test hook: `window.__lessonTransport = { hidden, show, scheduleHide, idleMs }`.
- **Fix 3 — pattern-scene camera restored to Lab 4 (v5.11.0) feel.** Diff vs Lab 4
  (`eda-pattern_matching-module-lab4/docs/lessons/lesson-engine.js`, v5.11.0): Lab 4 used the
  default cubic in-out `ease` (`4p³` / `1-(-2p+2)³/2`, peak velocity 1.5× at midpoint) with
  `mixArr` (component-wise `[x,y,w,h]` lerp) and no safe-zone clamp. v5.14.0's pattern scene
  overrode the easing to `easeCam` (smootherstep `6p⁵-15p⁴+10p³`, peak velocity 1.875×) — the
  ONLY scene besides match carrying this override (graph/floorplan/placement/routing all use the
  default cubic ease). Fix: removed the `ease: (p) => cx.easeCam(p)` override from the pattern
  scene camera track (line ~4198), restoring the default cubic ease. `mixCam` (center-locked
  cx,cy,scale) and `clampCamera` (vertical/scale-only safe-zone) are KEPT — they are load-bearing
  for the §7 horizontal-drift and §3b headline-overlap invariants. `DUR_CAM=1.3s` and `shotOf`
  margins (40/80/26) are unchanged from Lab 4. §6 seek/audio invariants untouched (no changes to
  the seek/scrub code path).
- **New Playwright regression gates in check_lesson.py:** (a) Questions OFF keeps subtitles visible
  + non-empty; Questions ON re-triggers an upcoming/sought checkpoint; (b) 390×844 mobile
  playback: transport auto-hides after the idle timeout and reappears on stage tap; stays visible
  when paused. Both validated FAIL on the v5.14.0 engine before passing on v5.14.1.

## 5.14.0 — 2026-12-28 (engine: new "match" scene — LVS device matching, learn_lvs Lab 07 "device-match")
- **What/why:** LVS device-matching labs (learn_lvs) had no scene. The match scene draws two columns of
  device cards (schematic left, layout right; each card = id + type badge + pin→net mono labels), curved
  binding arrows between bound pairs, per-pair ✓/✗ type verdicts revealed one pair at a time, and
  matched/mismatches counters. A flip-a-type try-it bench lets the learner click a layout card to swap
  nmos↔pmos and watch the verdict + counters update live (pure view of the model).
- **Canonical rule:** the engine recomputes the match from schematic+layout+binding with the course
  core's `matchDevices` (`platform/assets/lvs-core.js`) / `match_devices` (`solvers.py`): binding entries
  sorted by layout id in **code-point order** (NOT `localeCompare` — measured probe: `["X0","X1","x2","X10","x1","A","a","10","2"]`
  code-point-sorts to `["10","2","A","X0","X1","X10","a","x1","x2"]` = Python `sorted()` exactly;
  `localeCompare` gives `["10","2","a","A","X0","x1","X1","X10","x2"]` — diverges on 4 of 9 positions).
  The data file's `match` block is verified **both ways** (0-DELTA, like the pattern scene's markers).
  A dangling binding reference is a clean build-time error naming the id (validated: `X9` →
  `match: binding references unknown layout device 'X9'`, exit 1).
- **Timeline keys:** `bind` 0/1 (arrows), `verdicts` 0..n/"all" (per-pair verdicts in code-point order),
  `hl` (device ring), `camera` ("full"/"pair:<layoutId>"/device id/[cx,cy,w]), `dim`. Show windows:
  `counter`, `highlight`. Claims: `{matched, mismatches}`, `{pair, ok, type, schematic}`,
  `{device, side, type}`. I18N keys `lm*` (en/fr/zh). `clampCamera` (v5.13.x vertical/scale-only
  safe-zone) treats device cards + column headers as figures.
- **Layout safe-zone (measured):** cards start at y=160/540 (29.6% of stage height), column headers at
  y=130–154 (24.1–28.5%). Measured headline bottom on the demo: 0.191 of stage height (+0.02 clamp pad
  = 0.211). Clearance: 0.241 − 0.211 = **3.0% of stage height** → the safe-zone clamp's scale fallback
  **never fires** (measured `scaleClamped=false` at all 7 sampled times, camera stays `[0,0,960,540]`).
  Before the fix (cards at y=130, headers at y=100–124 = 18.5–23.0%): headers overlapped the headline
  band (0.211), the vertical push bottomed out at vy=0, and the scale fallback fired — measured camera
  `[68.5, 0, 823.1, 463.0]` (vw shrunk 960→823, vx shifted 0→68.5), pushing the left column 34px off
  the left stage edge at 1280px viewport.
- **Measured results** (examples/match-demo, draft timing, Chromium/Playwright):
  - **check_lesson.py: 0 errors, 0 warnings** EN + FR (claims 7/7; match data 6 entries all equal;
    2 matched, 0 mismatches, 2 bound pairs). EN 51.2 s, FR 57.4 s (12 sentences each).
  - **Script per frame (CPU 6× slowed):** median 2.1–2.2 ms, p95 ≤ 3.6 ms, worst ≤ 16.5 ms.
  - **Viewport:** zero horizontal overflow at 390px and 1280px; stage = 100.0% of viewport width at
    390px, 76.4% at 1280px; all scene boxes inside the stage rect at every sampled time (0–50s, 2s step).
  - **Gate validation:** broken claim `{"matched":3}` → `claim failed: {"matched":3,"mismatches":0} ->
    {"matched":2,"mismatches":0}` (exit 1). Mismatch variant data (`tiny-lvs-mismatch.json`: X1 flipped
    to nmos) builds + checks 0/0 (1 matched, 1 mismatch, all equal).
  - **Regression:** `examples/pattern-demo/` rebuilt with v5.14.0 → identical results to v5.13.2
    (0 errors; same 2 pre-existing draft-timing warnings — proven pre-existing by rebuilding with the
    stashed v5.13.2 engine: identical warnings at identical timestamps). Existing five scenes untouched.
- **New assertions:** 3 claim types (counts / per-pair / per-device), both-ways data verification
  (matched + mismatches + count + mismatchCount = up to 6 checks per file), build-time dangling-reference
  validation (2 checks: layout id + schematic id), code-point sort comparator.
- **Known limitations (recorded 2026-12-28 after the learn_lvs Lab 07 build):** (a) `check_lesson.py` §7
  (chip-centerX gate) skips match-scene pages ("not a pattern-scene page") — a match-scene equivalent
  probe (e.g. column-centerX) is a wish, not yet implemented; (b) the I18N keys `lmBound`/`lmNoBinding`
  are defined but not yet surfaced in the UI (reserved for a future bound/unbound card label);
  (c) `camera: "pair:<id>"` resolves to ≈ `full` on 2-device instances (columns span the stage width) —
  useful zooms need larger instances. None of these blocked the Lab 07 build (all 5 parts shipped
  0 errors / 0 warnings EN/FR/ZH).

## Tooling notes (no engine version bump)
- 2026-12-29: **canonical Dark Silicon shell palette** (`reference/shell-tokens.css`) — one token set
  shared verbatim by the home shell, `engine/player.html`, `engine/lesson.css` (lesson stage chrome,
  next part build) and lab stylesheets: light bg `#f6f8fb` / surface `#ffffff` / surface-2 `#eef2f6` /
  border `#d0d7de` / text `#1f2328` / muted `#57606a` / accent `#0f766e`; dark bg `#0d1117` / surface
  `#161b22` / surface-2 `#1c222b` / border `#2b323d` / text `#e6edf3` / muted `#8b949e` / accent
  `#2dd4bf`. Retires the navy-blue dark (`#0b1220`/`#111a2e`/`#7aa2ff`) and neutral-gray player dark
  (`#0e1412`/`#151d1a`) splits. Enforced by `auto-lab/scripts/check_theme_parity.py` (Stage 5/6 hard
  check (c)): computed bg / card surface / text color must match across Home/Player/Lab (RGB delta
  <= 4) in both themes with WCAG >= 4.5:1 — validated FAIL on the pre-fix learn_lvs Lab 07 build
  (light bg delta 9, dark bg delta 14, dark card delta 20) then PASS after unification. NOTE: lesson
  part pages inline their CSS at build time, so already-built parts keep their embedded styles
  (ZERO-TTS rule); the palette reaches them via `engine/lesson.css` on the next part build.
- 2026-12-28: **`build_player.py` emits the `--next-url`/`--next-label` link (the interactive lab) in the player
  TOP BAR** (`nav.pl-links`, `target="_top"`) as well as on the end screen, and **`engine/player.html` gains a
  theme toggle button** (`#pl-theme`, ☾/☀, writes `localStorage["site-theme"]`, label synced via
  MutationObserver) — standing rule (auto-lab `check_bidirectional_nav.py`): home, player and lab must link to
  each other bidirectionally AND each expose the EN/FR/ZH + theme switchers. Proven bug: learn_lvs Lab 07's
  players shipped with no lab link and no theme toggle in the top bar. Scripts+player-shell change; engine
  VERSION stays 5.14.0; regenerating players touches ONLY `docs/<lang>/lessons/index.html` (never part pages,
  audio or timings). Also added: `auto-lab/scripts/check_bidirectional_nav.py` +
  `check_lab_initial_state.py` (Stage 5/6 hard checks, see `../auto-lab/SKILL.md`).
- 2026-12-27: **auto-lab "Interactive Lab UX v2" standing rule** (lives in `../auto-lab/SKILL.md`, binding on
  every Stage 4 browser lab; reference build `eda-drc-module-lab6/lab-src/` + `tools/test_lab_site.py`):
  direct canvas manipulation (click/tap select, pointer-drag move with integer snap, edge/corner handle
  resize, Arrow/Shift+Arrow nudging) replaces SELECT/MOVE/RESIZE button rows; ≤ 5 progressive video-aligned
  challenges on a clickable step bar replace the dropdown + Start/Check/Next ceremony (the primary action
  runs the task AND evaluates the active challenge); one short goal line per challenge; 3–4 visible action
  controls with presets + Study reveal tucked into a Sandbox toggle. Anti-gaming invariants unchanged and
  re-asserted (0/N on load/step/reset/sandbox/preset/reveal, edit-after-collect cancels + downgrades PASS,
  no GOLDENS import, pure checks). New verified gates folded in: WCAG ≥ 4.5:1 contrast probes in BOTH
  themes incl. state-driven pass/fail badges (validated to FAIL on the known-bad pattern: dark-mode
  `.panel-head` kept the shared light `rgba(255,255,255,.55)` head → 1.23:1 white-on-light-gray on Lab 06
  before the fix; fixed build measures 12.7:1), drag/handle/keyboard interaction cases, and the
  vendored-`lab-src/` pattern for read-only teacher clones. Engine VERSION stays 5.12.0 — pipeline/tooling
  only; zero TTS touched (144 lesson files + 15 media files sha256-identical across the rebuild).
- 2026-12-24: `reference/site-integration.md` (lessons-only snippet) now carries the **v5.11.0 shell plumbing**
  by default — iframe `allow="autoplay; fullscreen; screen-wake-lock"` + `allowfullscreen`, the guarded height
  handler, the `{type:"lesson-pseudo-fs"}` relay listener, and the pointer to the canonical page.css block in
  `auto-lab/scripts/patch_shell_v5110.py`. Root cause: learn_drc Lab 06's shell was scaffolded from the
  pre-v5.11.0 snippet and failed 9/189 `viewport_audit.py` assertions (allow chain, landscape viewport-lock,
  pseudo-fs shell relay — identical on EN/FR/ZH); the Stage 5 template site and `tools/run_lab.sh` (hard Stage
  5b/6 gate) were fixed in the same pass. Engine VERSION stays 5.12.0 — reference/tooling only.
- 2026-12-22: `build_lesson.py` / `build_player.py` now write `<out>/build-cmd.json` (exact invocation
  argv + UTC timestamp) on every build, so engine rollouts can rebuild from cached audio/timings
  without command archaeology. Built pages are unchanged — VERSION stays 5.10.1.

## 5.13.2 — 2026-12-27 (engine: horizontal camera slide fix — center-locked (cx,cy,scale) interpolation + vertical/scale-only safe-zone clamp + destination pre-clamp + contained-shape label fix + §7 chip-centerX gate)
- **What/why:** on the v5.13.1 build of learn_drc Lab 06, the beat "The whole deck in one pass"
  (part-1, camera key `chip` at t=4.232) slid the centered chip **flush-left** (~23-28% empty right
  margin) during the zoom, then **drifted back right** when the headline left — measured on 1043
  samples @ 0.1 s: chip centerX **0.5000 → 0.4148 → 0.3955** during the zoom, **0.3955 → 0.5000**
  at the headline gap (t≈28.4), back to 0.3955 at the next headline; 773/1043 samples rested
  de-centered at 0.396. Root cause: after the vertical safe-zone push, the chip's left border
  strip top edge lands *exactly* on the headline band edge, and the old `hits()` counted
  boundary contact as a hit → the horizontal "dodge" (`dir:"h"`) fired for a **zero-area touch**,
  nudging vx **+78.4** (183.3 vs the natural 104.9) on every headline-visible frame.
- **Fixes:**
  1. **Center-locked interpolation:** new `cx.mixCam` interpolates cameras in (cx, cy, scale) with
     a fixed 16:9 viewBox (used by every scene's camera track; for 16:9 keys it equals the old raw
     lerp component-wise, but the view center is now structurally `lerp(c0, c1, p)`). With both
     endpoints centering the chip, the chip's screen centerX is **exactly 0.5 at every frame** of
     the zoom — mathematically guaranteed, not just measured.
  2. **Vertical/scale-only clamping:** `safeCam` never touches viewBox.x — the `dir:"h"` dodge is
     removed and `hits()` is now strict positive-area overlap (boundary touch ≠ hit), so the
     vertical push alone clears the vertical borders too (their top edge rides below the title).
     A bounded top-anchored, center-x-locked zoom-in fallback exists for the vy=0 case (never
     triggered on the Lab 06 data — the vertical push always suffices).
  3. **Destination pre-clamp:** the render-time offset is computed from the active segment's
     DESTINATION camera (`cx.seg("camera", t).cur`) instead of the interpolated frame, so the ease
     runs straight to an already-safe target — zero mid-flight snap, zero release drift; the
     v5.13.1 glide + safety override still guard playback frames (§3b stays 0/0).
  4. **Contained-shape labels:** a shape that contains another (M1 shape A holding VIA V) draws
     its label at its top-left inside corner instead of its center — the A/V label overlap is gone.
  5. **New gate (`check_lesson.py` §7):** samples the chip's screen centerX every 0.1 s via the
     engine's new `chipProbe` (final vs pre-clamp natural camera) and asserts (A) no horizontal
     clamp shift > 2% of stage width, (B) no direction reversal inside any camera transition,
     (C) holds horizontally static (range ≤ 2%), (D) no unintended asymmetric margin at rest
     (> 6% vs natural). Right-side-widget beats are exempt from A/D. Legacy engines without
     `chipProbe` run B/C from the chip border figure strips.
- **Measured before → after** (learn_drc Lab 06 part-1 EN, Chromium/Playwright, 1280×800, API
  renders @ 0.1 s over the full 104.3 s):
  - **centerX range:** before **0.3846–0.5000** (773 samples at 0.396); after **0.5000–0.5000**
    (all 1043 samples exactly centered).
  - **Zoom transition (t=4.232, FULL→chip):** before vx 0 → **183.3** (+78.4 nudge vs natural
    104.9), cx 0.500→0.396; after vx 0 → 6.6 → 69.9 → **104.9** (natural target exactly), cx
    **0.5000 at every sample**; vy 0 → 26.3 → 60.9 → 61.0 (vertical safe-zone push only).
  - **Headline gap (t≈28.4):** before cx 0.3955 → 0.5000 (drift back right) → 0.3955 (re-engage);
    after cx **0.5000 constant**, only vy 61 ↔ 104 changes (vertical release/re-engage).
  - **§7 gate validation:** on the v5.13.1 build (legacy mode) it FAILS with 3 errors — part-1
    hold t=5.6..87.1 s range **0.104** of stage width; part-4 holds t=0..26.8 s and t=45.8..71.4 s
    range **0.104** each — before passing on the rebuilt v5.13.2 pages.
  - **Visual before/after** (screenshots of the same frames from the git-archived v5.13.1 docs vs
    the rebuilt v5.13.2 docs): mid-zoom t=5.0 and rest t=16.9 — before: chip flush-left, A/V
    labels overlapping inside shape A; after: chip centered with symmetric margins, A label at
    A's top-left inside corner, V at its center, headline clear of the chip border.

## 5.13.1 — 2026-12-27 (engine: playback-regression fixes — critically damped zero-bounce camera + gliding safe-zone clamp + audio seek/scrub stutter eliminated + §6 regression gate)
- **What/why:** two regressions reported on the v5.13.0 build of learn_drc Lab 06. (1) **Awkward camera:**
  the v5.13.0 `easeSpring` (easeOutBack) overshot every zoom and the render-time safe-zone clamp was applied
  instantly, so the camera snapped whenever a headline window opened/closed. (2) **Audio repetition stutter
  on seek/scrub:** the scrub `input` handler called `seek()` on every drag event — setting `au.currentTime`
  while the audio kept playing — and `change` sought again on release.
- **Camera fix:** `easeSpring` replaced by `cx.easeCam` = smootherstep (`6p⁵−15p⁴+10p³`, zero velocity AND
  acceleration at both ends, strictly monotonic). The clamp offset now glides exponentially during continuous
  playback (attack τ=0.10 s while clearance grows, release τ=0.30 s on pull-back) instead of snapping, with a
  **safety override** that instantly snaps any component that would under-clear a fully-shown (opacity > 0.9 —
  the exact population `boxes()` measures) headline, so §3b stays 0/0. Seeks, scrub drags and API renders
  (`__lesson.render`, `cx.render`) snap instantly — a pure function of `t`, so the checker and MP4 recording
  are unaffected. A monotonic `dt` backstop (dt<0 or >0.25 s) snaps after tab-switches/stalls.
- **Audio fix:** scrub `pointerdown` pauses the audio (remembering whether it was playing); `input` events
  move the **visuals only** (`render(t, true)` — never `au.currentTime`); the commit (`pointerup`/`change`/
  `blur`/`pointercancel`, guarded so the pair commits once) performs **ONE** clean seek while paused and
  resumes only if the gesture began while playing. `seek()` carries a monotonic `seekToken` (stale
  `loadedmetadata`/`armResume`/reaction-promise callbacks no-op); the rAF `loop()` returns early while
  `au.seeking`; `playReaction()` pauses the main audio first and `play()`→`dismissAsk()`→`stopReaction()`
  unloads the reaction element first — **one audio element ever plays at a time**.
- **New gate (`check_lesson.py` §6):** instrumented real-mouse gestures on a fresh page (Questions OFF) —
  drag while playing, single track click while playing, click while paused, 3 programmatic `__lesson.seek()`s —
  asserting zero currentTime-sets-while-playing during a drag, ≤1 seek commit per gesture, ≤1 play/playing
  trigger per seek, never 2 concurrent audio elements (continuous rAF sampler), resume-only-if-was-playing.
  **Validated to FAIL on the v5.13.0 build first** (gate-validation rule): 6 errors on part-1 EN
  (drag: 6 sets all while playing + 5 `playing` events; click: 2 sets to the same value; paused click: 2 commits).
- **Measured before → after** (learn_drc Lab 06 part-1 EN, Chromium/Playwright, real playback at 1280×800;
  per-frame viewBox deltas sampled every rAF during playback):
  - **Spring overshoot:** before — camera key target w=750.2 driven to **743.5** (6.7 units past target) then
    bounced back (+1.2/+2.3/+2.2/+1.0 per frame) before settling; after — w **never leaves [750.2, 960]**,
    **0 direction reversals** across the whole transition.
  - **Clamp snap at headline window edges:** before — **78.4 viewBox units in ONE frame** (part-1 t=28.45 /
    30.62; part-4 t=26.91 worst **87.0** ≈ 110+ screen px on a 1000 px stage); after — worst per-frame delta
    **12.0 units**, decaying smoothly over ~0.3–0.5 s (12.0 → 9.7 → 9.1 → 7.2 → 6.4 → 5.5 …), i.e. a visible
    glide instead of a teleport (6.5× smaller worst frame).
  - **Residual (documented honestly):** mid-zoom, when a figure crosses into a *fully visible* headline's
    band, the safety override still snaps the clearance instantly (worst frame 55.3 units vs 85.6 before) —
    the alternative is a visible headline/figure overlap, which §3b forbids.
  - **Audio stutter:** before — drag while playing set `currentTime` **6×, all 6 while playing** (every set
    flushes the audio pipeline) with 4–5 `playing` events; single click set it **2× to the same value**
    (input + change — the second seek aborts the first mid-flight). After — drag: **1 set, 0 while playing**,
    events exactly `pause → seeking → play → seeked → playing`; click: **1 set**, same clean sequence;
    max concurrent audio elements **1** (was already 1; now asserted continuously).
  - **Gates after rebuild:** `check_lesson.py` **15/15 pages (5 parts × EN/FR/ZH) 0 errors 0 warnings**
    (incl. §3b safe-zone 0/0 and the new §6 on every page); perf p95 ≤ 2.2 ms/frame at 6× CPU throttle
    (budget 8 ms) — the extra per-frame clamp call is free; sha256 **83/83** media/timing files identical
    (zero TTS).

## 5.13.0 — 2026-12-27 (engine: "Dark Silicon CAD" design system + top safe-zone overlap fix + spring camera + kinetic motion)
- **What/why:** two driver problems on learn_drc Lab 06. (1) **Headline-vs-figure overlap:** headline/subtitle
  overlays are HTML and never move with the SVG camera, so the zoomed `"chip"` camera pushed the chip border
  up into the title band — the "Our chip: five shapes, eight rules" headline overlapped the chip top border.
  (2) **Visual drift:** the pattern scene's layer fills were JS hex attributes (M1 `#2a6f97`, M2 `#bc4749`,
  VIA `#6a994e`) that had drifted from the interactive lab's palette. v5.13.0 fixes both and adds motion polish.
- **Dark Silicon CAD tokens:** shared `--ds-*` CSS custom properties on `:root` + `html[data-theme="dark"]`
  (board `#0d1117`/`#f6f8fb`, grid, cyan M1, hatched coral M2 via SVG `#pt-hatch-m2`, amber VIA crosshair via
  `#pt-cross-via`, crimson violation pills). CSS `fill`/`stroke` override the JS attributes, so the re-skin is
  automatic on rebuild; the interactive lab (`lab-src/violation-markers.css`) declares the same tokens.
- **Top safe-zone:** new scene hook `clampCamera(cam, headRect)`; the pattern scene's `safeCam` re-clamps the
  interpolated camera every frame so no figure (chip border + shape bodies) intersects the union of visible
  headline/subtitle rects. The core measures each visible headline's layout rect every frame, **auto-fits**
  any that would exceed 20 % of the stage height (transform `scale()` toward the top-left anchor, so long FR/ZH
  titles shrink instead of overlapping), and passes the union rect down. Horizontal borders (chip top/bottom)
  and shape bodies are cleared **vertically** (view pushed up); the chip's full-height left/right borders are
  cleared **horizontally** (minimal `vx` nudge). When no title is on screen the clamp is a no-op, so figures
  are never shoved into bottom widgets. `.cam-zoomed` auto-compacts titles (`.hl` 2.7cqw `!important` — beats
  the storyboard's inline `size`; `.sub` 1.7cqw). Camera keys stay natural; clamping is render-time only.
- **Spring camera (superseded in 5.13.1):** pattern `camera` track used `ease: cx.easeSpring` (mild easeOutBack);
  the core clamps the interpolated camera to scene bounds so overshoot never leaves the board. **3D lift/focus dim:** `.hl` shapes
  lift `translate(0 -3)` + drop-shadow while unfocused layers dim. **Kinetic micro-animations:** dimension arrows
  draw in via `stroke-dashoffset` (`mline`), violation pills spring-pop on reveal. All GPU-only, reduced-motion safe.
- **Overlap gate (`check_lesson.py` §3b):** `boxes()` now tags text overlays with `type` and measures the whole
  headline container (incl. `.sub`); the pattern scene emits the chip frame as four `kind:"figure"` border strips.
  §3b warns on any headline/subtitle vs `figure`/`node` overlap > 2 % across keyframes.
- **Measured before → after** (learn_drc Lab 06, all 5 parts × EN/FR/ZH; Chromium/Playwright, cached audio/timings):
  - safe-zone gate on a **pre-fix** build (clampCamera disabled): part-1 EN **7 SAFE-ZONE warnings**, part-1 FR
    **8** (e.g. `16.50s headline 'Our chip: five shapes, eight rules' overlaps figure 'chip-top' 1300px²`) → gate
    **validated to FAIL** pre-fix.
  - same storyboards on **v5.13.0**: all **15 lessons (5 parts × EN/FR/ZH) → 0 errors, 0 warnings**. Longer FR/ZH
    headlines are auto-fit (scale) and the camera clamps around the measured title rect; an intermediate
    fixed-band clamp fixed EN but left FR/ZH edge cases (a 40 %-tall FULL-camera FR headline; a chip-left
    vertical-border crossing) — the dynamic-rect + auto-fit + 2D-clearance design closes those → **0 warnings**.
- Zero TTS touched: lessons rebuild from cached `build/lessons/part-N/{lesson-*,timing-*,subs-*}`; every .m4a and
  timing file is sha256-identical before/after (83 files verified on the Lab 06 rebuild).

## 5.12.0 — 2026-12-24 (engine: pattern scene — enclosure measurement/marker + marker `rule_id`, opt-in and strictly additive)
- **What/why:** learn_drc Lab 06 (violation markers) hit the pattern scene's two hard limits in every build
  stage: `min_enclosure` was carried in the data but **not measured** (no enclosure overlay, no enclosure
  marker type), and scene markers had **no `rule_id`** — while the lab's core concept is exactly
  "every violation carries its rule_id". Stage 2 measured that a `{"markers": 3}` claim **fails** on
  v5.11.0 data (`claim failed: {"markers":3} -> {"markers":2}` — the engine implies width+space only), so
  all five lesson parts had to carry the count-3 golden, the `E.VIA_M2` violation and every rule_id in
  overlay text + the lab UI instead. v5.12.0 adds, **opt-in and additive**: (1) enclosure implication from
  `rules.min_enclosure` (keys `"<inner>_in_<outer>"`), active only when the data opts in (`"enclosure": true`
  or any enclosure marker/measurement in the file) — course semantics: the inner passes when ANY containing
  outer has all four margins `>=` limit, marker value = best containing outer's min margin (`null` when
  none contains); (2) an `enclosure` timeline key + bench mode drawing four margin arrows with per-side
  values and a verdict badge; (3) enclosure markers (`type:"enclosure"`, badge above the inner shape's
  top-left) verified both ways like width/space; (4) optional `rule_id` on any marker — preserved, painted
  on the badge (`RULE_ID · text`), claimable via `{"rule_id": ...}`; (5) claims `{"enclosure": ...}` and
  `{"rule_id": ...}`; (6) null-safe marker `value` (v5.11.0 coerced `null` to `0` via `+null`).
- **Measured before → after** (fixture: pattern-demo copy + DRC canonical data extended with rule_ids, an
  enclosure marker `E.VIA_M2` on V and enclosure measurements; draft timing, Chromium/Playwright):
  - same storyboard, same data, engine 5.11.0 → 5.12.0: check_lesson **3 errors → 0 errors, 0 warnings**
    (before: `marker {...enclosure...} is not implied`, `measurement {...enclosure...} does not match
    (recomputed null)`, `claim failed: {"rule_id":"E.VIA_M2"} -> null`; claims 4/5, pattern 8 checked with
    2 DIFFER, 2 implied / 3 shown) → **claims 5/5, 9 checked all equal, 3 implied / 3 shown**, plus the new
    report line `enclosure implication ON (opt-in), rule_id(s) on markers: S.M1, W.M1, E.VIA_M2`.
  - storyboard with the `enclosure` timeline key + enclosure claim: **build rejected on 5.11.0**
    (`timeline #11: keys ['enclosure'] do not exist in the pattern scene`) → **builds clean on 5.12.0,
    claims 6/6, 0 errors 0 warnings**.
  - visual (isolated engine files, Playwright render sweep): 5.11.0 → max **2** marker badges, texts
    `space 1 < 2` / `width 1 < 3` (no rule_id), **0** enclosure arrows, badge widths 177 px; 5.12.0 → max
    **3** badges, texts `S.M1 · space 1 < 2` / `W.M1 · width 1 < 3` / `E.VIA_M2 · enclosure — < 1`,
    **4 margin arrows + 8 heads**, badge widths 192/192/268 px, 0 pageerrors both.
- **Backward compat (measured):** pattern-demo rebuilt on 5.12.0 is byte-behavior identical to 5.11.0
  (claims 4/4, 4 markers/measurements recomputed all equal, 2 implied / 2 shown, 0 errors 0 warnings);
  the new check_lesson.py re-run on all existing built pages — eda-drc-module-lab6 (15 pages),
  eda-pattern_matching-module-lab3 (15), eda-pattern_matching-module-lab4 (15), all on their own v5.11.0
  engine copies — **0 errors, 0 warnings everywhere, 0 files modified** in those repos. Data files without
  the enclosure opt-in imply exactly the v5.11.0 marker set (the opt-in gate is the additive mechanism).
- Files: `engine/lesson-engine.js` (scene logic, i18n en/fr/zh keys, bench mode), `scripts/build_lesson.py`
  (VERSION 5.12.0, `add_pattern_data` copies `enclosure`, `check_pattern` validates it + enclosure markers +
  `rule_id` + the new timeline key), `scripts/check_lesson.py` (pattern report prints the opt-in flag and
  rule_ids when the page exposes them), `reference/storyboard.md` (Pattern scene section: schema, opt-in,
  timeline key, claims incl. the measured claims-cap rule, bench, i18n keys). No CSS change needed (reuses
  `pt-marrow`/`pt-mhead`/`pt-mval`/`pt-note`/`pt-badge`).

## 5.11.0 — 2026-12-22 (engine: Hybrid Adaptive Mobile Video — smart fullscreen + landscape lock + iOS pseudo-fullscreen + automatic landscape theater mode)
- **What/why:** phones got a real fullscreen experience. (1) `.fsbtn` now tries the native
  Fullscreen API (called synchronously inside the click/tap user-gesture handler) and, on
  resolve, `screen.orientation.lock("landscape")` (caught silently; `unlock()` on exit). Both
  iframes of the chain carry `allowfullscreen` + `allow="…fullscreen; screen-wake-lock"`
  (player.html `.pl-frame`; the site shell `.lesson-player` via each repo's
  `build_site.py`/`index.html.tmpl`/`page.css`) so native fullscreen works inside nested
  iframes. (2) When the native API is unavailable or rejects (iPhone Safari), a CSS
  pseudo-fullscreen mode activates: `html.pseudo-fs` on the part page posts
  `{type:"lesson-pseudo-fs", active}` up the chain — player.html expands `.pl-frame` and
  relays to the shell, which expands the top-level `.lesson-player` to
  `position:fixed; inset:0; 100vw/100dvh; z-index:9999` with body scroll locked — plus a
  compact dismissible localized "Rotate phone for widescreen" hint (EN/FR/ZH) while in
  portrait. A second tap cleanly restores every level. (3) Optional Screen Wake Lock
  (`navigator.wakeLock.request("screen")`) while playing, released on pause/ended/
  visibilitychange, all calls wrapped silent. (4) **Automatic landscape theater mode**:
  `@media (orientation:landscape) and (max-height:500px)` compacts chrome at every level
  (shell: title card folded + `.lesson-player` viewport-locked via CSS `!important`;
  player.html: single-line title, one-row scrollable part list, nav bar folded, `.pl-frame`
  viewport-locked; part page: header folded, compact captions/transport) and the stage sizes
  itself from the available HEIGHT with its exact 16:9 box preserved
  (`width: min(100%, (100dvh - chrome) * 16/9)`, centered) — the viewport-locked iframes
  break the content-height feedback loop that would otherwise make a height-driven stage
  grow without bound inside JS-sized iframes.
- **Additive only:** every new rule lives in blocks appended at the END of `lesson.css` /
  `player.html` inside the new queries — the v5.10.1 desktop >640px and v5.10.0 portrait
  ≤640px cascades are untouched. Height postMessages pause while pseudo-fs is active
  (class removal re-fires the ResizeObserver, so heights restore on exit).
- **Measured (eda-pattern_matching-module-lab3, part pages + full shell→player→part chain,
  upgraded `auto-lab/scripts/viewport_audit.py` — 189 checks, 0 failed; gates validated to
  FAIL on the pre-v5.11.0 build first: 24/24 new assertions failed there):**
  - Landscape 844×390 via player page: part iframe viewport **314px** (was content-sized
    **1250px** — stage overflowed the phone screen); stage **348×196** 16:9 (was 770×433
    overflowing); transport bottom 298 ≤ 314; 0 clipped, 0 h-overflow. Via shell page:
    viewport **308px** (was 1388px), stage **338×190** (was 712×401).
  - Pseudo-fullscreen (requestFullscreen stubbed to reject, 390×844 via shell): part →
    player (`.pl-frame` position:fixed) → shell (`.lesson-player` position:fixed + body
    overflow:hidden) all activate; localized rotate hint shows in portrait (EN/FR/ZH) and
    dismisses; second click restores every level (position:static, scroll restored).
    Standalone landscape pseudo-fs stage: **498×280** with the transport pinned at the
    390px bottom edge.
  - Portrait 390×844: stage **370px/370px = 100%** of the iframe, 0 clipped — unchanged
    vs v5.10.1. Desktop 1280×800: scrub **96.4%** via player / **96.3%** via shell, time
    88×19px single line, row 2 5/5 one row — unchanged vs v5.10.1.
- **VERSION = "5.11.0"** — built part pages embed the CSS inline and reference the shared
  `lesson-engine.js`, so repos MUST be rebuilt from cached audio + timings (zero TTS);
  shell repos must also re-run `build_site.py` after patching `build_site.py` /
  `site_src/index.html.tmpl` / `site_src/page.css` (see
  `~/eda-workspace/tools/patch_shell_v5110.py`).

## 5.10.1 — 2026-12-22 (engine: desktop transport 2-row layout fix — v5.10.0 regression)
- **Bug (proven at ~1280px on eda-pattern_matching-module-lab3/4 + eda-compaction-module-lab6):** the
  v5.10.0 desktop grid (`grid-template-columns: auto 1fr auto auto auto`, areas
  `"play scrub seg opts fs"` / `". time . . ."`) let the auto columns take everything:
  1. **`.scrub` crushed to ~30–48px** — seg (240px max-content, nowrap) + opts (~518px
     max-content) + play + fsbtn left the `1fr` scrub column almost nothing (measured: 48px
     at 946px transport content, ~30px at the 882px shell→player→part width of a 1280px viewport).
  2. **`.time` wrapped vertically into 3 lines** ("0:00" / "/" / "1:47", 48×40px) — it sat in
     the crushed column with no `white-space: nowrap`.
  3. **"Sounds" wrapped onto a stray second row** under the volume slider — `.opts`
     `flex-wrap: wrap` under grid pressure.
- **Fix — `engine/lesson.css` (additive only):** all new rules live in `@media (min-width: 641px)`
  blocks appended at the END of the file, so the ≤640px mobile cascade is bit-for-bit unchanged
  (verified: 0 differing pixels vs v5.10.0 at 390×844, identical stage/transport metrics).
  - **Desktop (>640px) is now a 2-row flex layout:** row 1 = `.scrub` at `flex: 0 0 100%`
    (full-width scrubber); row 2 = single line with [play] + [.time `nowrap`, `flex-shrink: 0`]
    on the left, `.seg`'s `margin-left: auto` pushing [seg] + [.opts `flex-wrap: nowrap`] +
    [.fsbtn `order: 1` — the DOM has fsbtn before opts; the v5.10.0 grid placed it last via
    grid-area] to the right. Every row-2 item is `flex-shrink: 0` (nothing squishes) and
    `.transport` keeps `flex-wrap: wrap` as a safety valve — narrow widths wrap controls to
    extra rows instead of clipping off the right edge.
  - **Compaction** so row 2 fits the ~880px transport content of a 1280px desktop embedded
    via shell→player→part: 12.5px fonts, 5px 6–7px button padding, 50px volume slider, 3px opts
    gap, 6px column gap, 42px play / 36px fullscreen, `.scrub input { margin: 0 }` (Chromium UA
    gives range inputs a 2px margin that overhangs the track).
  - **Intermediate tier (641–939px part-page width):** same 2-row layout compacted further —
    hides the 1.25×/1.75× pills and the subtitles label text (the mobile pattern), 44px volume,
    no numeric volume readout — row 2 stays one line down to ~640px of content (covers 1024×768
    and 844×390 landscape embedded); below that the flex-wrap valve degrades gracefully.
- **Measured (lab3 part-1, EN/FR/ZH, standalone = embedded widths):** scrub 100% of transport
  content at every width ≥641px (was 48px/5%); time 19px single line (was 40px/3 lines); row 2
  single line with zero clipping at 1280/1024/948/940/918/844/803/742/700px part widths; mobile
  390×844 pixel-identical to v5.10.0 (stage 100% of viewport, transport 199px, 0 clipped).
- **VERSION = "5.10.1"** (CSS-only engine change — built part pages embed the CSS inline, so
  they MUST be rebuilt from cached audio + timings; zero TTS regeneration).

## 5.10.0 — 2026-12-22 (engine: mobile player full-bleed stage + compact 2-row control bar + fullscreen button)
- **Bug (proven on real phones at 390x844, eda-pattern_matching-module-lab3/4 + eda-compaction-module-lab6):**
  1. **Stage too small (~50–76% of viewport width)** — stacked horizontal padding/borders across
     site shell `.lessons-card` → `player.html` `body`/`.pl-wrap` → lesson part `body`/`.wrap` →
     `.player` card (1px border + 14px radius) squeezed the 16:9 stage.
  2. **Control bar clipped off the right edge** — the ≤640px layout used
     `grid-template-areas: "scrub scrub" "play opts"` with the 44px play button in a left column,
     squeezing `.opts` (speed seg + subtitles select + questions + volume + sounds) so the 1.5×
     button, language dropdown and volume slider were cut off. Transport height was 283px.
  3. **No fullscreen button** — phone users had no way to enlarge the stage.
- **Fix — `engine/lesson.css`:**
  - **Full-bleed at ≤640px:** `body` padding 0, `.wrap` max-width 100%, `.player` border 0 +
    radius 0, `.stage` radius 0, `header`/`.cols`/`.note` get 10px side padding only. The stage
    now uses ≥92% of the viewport width (was ~50–76%).
  - **Compact 2-row control bar:** `.transport` is now a flat grid (all controls are direct
    children — `.time` moved out of `.scrub`, `.seg` moved out of `.opts`). Mobile areas:
    `"scrub scrub scrub scrub"` / `"play time seg fs"` / `"opts opts opts opts"` — scrubber
    full-width on top, then [play] + [time] + [speed] + [fullscreen], then a flex-wrap row of
    [subtitles] [questions] [volume] [sounds] with compact sizing (12.5px font, 6px 10px padding,
    38px min-height, `min-width: 0`, subtitles label text hidden, select max 110px, volume
    slider 56px). Nothing clips off the right edge; transport height drops from 283px to ~120px.
  - **Captions tightened:** 15px font, 8px 10px padding, min-height 2.8em (was 16px/10px 12px/3.2em).
  - Desktop transport updated to the new flat structure with grid areas
    (`"play scrub seg opts fs"` / `". time . . ."`) — same visual rhythm as before plus the
    fullscreen button on the right.
- **Fix — `engine/lesson-engine.js`:**
  - Transport HTML flattened: `.scrub` now holds only the range input; `.time`, `.seg`, `.fsbtn`
    are direct children of `.transport`; `.opts` holds only subtitles/captions + questions +
    volume + sounds. All JS references use `root.querySelector()` (subtree search) so the
    restructure is safe — verified by `node --check` and the full test suite.
  - **New `.fsbtn` fullscreen button** (⛶/⤢ toggle) on the `.player` card — uses the Fullscreen
    API with webkit fallback, `fullscreenchange` sync, `aria-pressed` state.
  - New I18N key `fullscreen` (en: "Fullscreen", fr: "Plein écran", zh: "全屏").
- **Fix — `engine/player.html`:** at ≤640px when embedded (`html.embedded`), `body` and `.pl-wrap`
  padding go to 0; `.pl-top`/`.pl-parts`/`.pl-bar`/`.pl-next` get 6px side margin instead — the
  framed lesson part page now reaches the shell iframe edges.
- **VERSION = "5.10.0"** (engine change — built part pages and players MUST be rebuilt; the CSS is
  inlined per page and the transport HTML structure changed).

## 5.9.3 — 2026-12-22 (reference-only: mobile-ui-reference.css; engine unchanged at 5.9.1, no rebuild required)
- **New file `reference/mobile-ui-reference.css`:** proven mobile-first CSS patterns folded back from the
  eda-pattern_matching-module-lab3/4 + eda-compaction-module-lab6 mobile UI/UX upgrade (2026-12-22).
  Eight bug classes documented with fixes, all verified at 390x844 portrait + 844x390 landscape,
  Light+Dark, EN/FR/ZH via Playwright (zero horizontal overflow, zero double scrollbars):
  1. Inline `<code>` with long commands overflows the viewport (proven: 88px on Lab3 shell at 390px) —
     `overflow-wrap: break-word` on `.md code`.
  2. Shell header crams nav + lang pill + theme toggle at ≤640px — `flex-direction: column`,
     `position: static` (sticky eats vertical space on phones).
  3. CJK badge (中文) clips in the lang pill — explicit `min-width: 2.6rem` + symmetric padding.
  4. Lab buttons < 44px on phones — `min-height/min-width: 44px` at ≤640px.
  5. Lab canvas too small — full-bleed `width:100%`, `aspect-ratio`, `touch-action: manipulation`.
  6. Lab `.tool-layout.split-wide` switches at 860px — too late; use ≤980px for single-column stack.
  7. iframe auto-height needs ResizeObserver + resize + orientationchange on the SHELL side
     (not just the framed page's postMessage) — reference JS snippet included.
  8. Landscape phone (844x390) needs `(max-width: 900px) and (max-height: 500px)` media query.
- **Docs:** auto-lab SKILL.md "Standing unified UI layout rules" §7 (Mobile-First UI) updated with
  these patterns; Gate 5 mobile viewport suite now references the visual audit script.

## 5.9.2 — 2026-12-22 (scripts-only: build_player.py verbatim-link validation; engine unchanged at 5.9.1, no part-page rebuild required)
- **Bug (proven on learn_compaction Lab 06, 2026-12-22):** `--back` and `--next-url` are emitted VERBATIM into
  the player page (only `--other` goes through `player_rel_url` rebasing). The Lab 06 Stage 5b session passed
  `--back ../../index.html#lessons --next-url ../../tools/compact-1d/index.html` for the FR/ZH players — one
  level too deep from `docs/<lang>/lessons/` — so the back link landed on the EN shell and the "Open the browser
  lab" link pointed at a nonexistent `docs/tools/…`. Local tests caught the back link (FR/ZH "link back to the
  lab page" FAIL); the wrong next-url would have 404'd on GitHub Pages.
- **Fix — `scripts/build_player.py`:** after argument parsing, each verbatim flag (`--back`, `--next-url`) is
  resolved relative to the player page (`<lessons>/index.html`); if the target file does not exist, a loud
  WARNING naming the flag, the value, the resolved path and the correct depths is printed to stderr (build
  still proceeds — non-breaking). Verified: warns on `../../index.html`, silent on `../index.html`.
- **Docs:** SKILL.md step 7b gained the link-depth rule. Engine `VERSION` intentionally NOT bumped (scripts-only
  change; built part pages and players are unaffected).

## 5.9.1 — 2026-12-21 (late) — fix: "last question jumps to the next video"
- **Root cause (reproduced in Playwright on eda-pattern_matching-module-lab3 and
  eda-detailed-routing-lesson03, non-final Part 1, wrong and right branches):** the player armed its
  next-part countdown on the engine's `answered` message — posted at the instant of answer validation —
  and the `play` handler deliberately kept that countdown (`if (armedBy !== "answered") cancel()`).
  With v5.4+ auto-resume and v5.7 reaction clips the main audio stays paused through the reaction, so
  the fixed DELAY (7 s) countdown ran through the reaction and the remaining tail and fired
  `load(cur+1)` mid-reaction / mid-tail. Measured: detailed-routing Part 1 last question at 93.78 s of
  117.97 s — the player jumped to Part 2 at dt=7.2 s with the main audio still paused at 93.78 s
  (24 s of tail cut off, resume never fired). Secondary defect: engine `play()` restarted the part from
  0 whenever `au.ended || currentTime >= DUR - 0.05`, so an automatic resume landing at/after EOF
  replayed the whole part instead of finishing.
- **Fix — `engine/player.html`:** the `answered` message no longer arms the next-part countdown
  (informational only); the countdown arms ONLY on the lesson's genuine `ended`; any `play` event
  (including an explicit replay after `ended`) cancels a pending countdown.
- **Fix — `engine/lesson-engine.js`:** `play(fromTimer)` — automatic resumes (answer 2.5 s timer,
  reaction-end + 0.6 s beat, 9 s safety) pass `fromTimer=true` and never restart the part or skip past
  EOF (`au.ended && fromTimer` → dismiss the card only); only explicit user replays (transport Play /
  Space / Continue / chapter) restart from 0. VERSION bumped to 5.9.1 in `scripts/build_lesson.py`.
- **Rollout:** built part pages reference the shared `../lesson-engine.js`, so repos are patched by
  swapping/patching that file plus the generated player HTML — zero TTS, zero timing changes. A
  version-aware patcher handles 5.4–5.9 engines (auto-resume flow) and 5.1/5.2 freeze-flow engines
  (player-only fix, same unified guard: `answered` never arms the countdown — a mid-card timer must
  never navigate to the next part; any `play` cancels a pending countdown; the genuine `ended` still
  arms the designed auto-advance, and the player's manual prev/next part buttons remain). Regression
  gate: `auto-lab/scripts/test_last_question.py` (mandatory Gate 5 test; it serves the site with HTTP
  Range support — plain `http.server` does not implement Range, Chromium then reports
  `seekable=[0,0]` on m4a audio and every seek silently clamps to 0).

## Field notes — 2026-12-21 (evening) — Lab 04: edge-tts outage riding + known issues
- **New `scripts/`**: `prefetch_voice.py` (patient per-sentence cache warmer; same cache key
  format as `voice_build.py`: `sha1(voice|rate|text)[:16]` → `{key}.mp3` + `{key}.json`) and
  `prefetch_loop.sh` (persistent per-language loop until `ALL_CACHED`). During a sustained
  `NoAudioReceived` outage, run one loop per language IN PARALLEL (cache keys include the
  voice, so loops never collide): throughput multiplied ~10x and the Lab 04 voice caches
  (slides 6-30 x 3 languages) completed in ~50 min instead of stalling for hours. Verify
  completeness independently by recomputing expected cache keys from the transcript
  (`lessonlib.slide_sentences`) and counting missing `{key}.mp3`/`{key}.json` pairs.
- **Known issue (cosmetic, unfixed)**: the pattern scene's verdict `badge()` sizes its rect
  with `text.length * 7.2 + 18` (`engine/lesson-engine.js`, `function badge`); CJK glyphs
  count as one unit but render ~2x wide, so ZH badge text overflows by a few px (seen in the
  Lab 03/04 ZH pages). Recommended fix for the next engine version: weight East Asian
  Wide/Fullwidth codepoints as 2 units, e.g.
  `const units=[...text].reduce((n,ch)=>n+(/[\u1100-\u115F\u2E80-\uA4CF\uAC00-\uD7A3\uF900-\uFAFF\uFE30-\uFE4F\uFF00-\uFF60\uFFE0-\uFFE6]/.test(ch)?2:1),0); const w=Math.max(46, units*7.2+18);`
  then rebuild affected pages and re-run `check_lesson.py` (wider badges may change collision
  results). NOT applied to the Lab 03/04 builds to avoid late-cycle layout churn.
- **`lab-upgrade/scripts/audit_lab.py`** now accepts both quiz.json schemas (`items` and
  `questions`, with `prompt`/`question`/`q` text fields) — a module's key must never be
  renamed to match a script bug (Lab 04 Stage 1 finding).

## Field notes — 2026-12-21 — `pattern` scene first production use (learn_pattern_matching Lab 03, 5 parts)
No engine change; feedback from the first full auto-lab build on the new scene (all 5 parts shipped
check_lesson 0 errors / 0 warnings, words=exact EN+FR, pre-reveal checkpoints verified on real timings):
- **Pre-reveal rule bites early**: plan checkpoints anchored on the sentence that names the answer must
  move one sentence EARLIER (the binding v5.4 rule) — storyboard authors should design the pause gap
  first, then anchor. Auto-pause cards must sit inside designed ~3 s gaps, never mid-sentence.
- **Collision management**: dim the scene (`dim: 0.25`) under question cards (dimmed layers leave the
  collision test); pin `widgets.counter` clear of shapes in every camera shot; convert rotated stamps to
  tags when their bbox collides; `markers: 0` initial state when a badge would render over a closing card.
- **Engine wishes logged for a future version** (from the Lab 03 LESSON_PLANS.md Wishes list): bench
  mode filter per storyboard (pair-only vs width-only), named datasets + a dataset-switch timeline key
  (one build currently holds one dataset — trap-instance numbers must stay overlay-only), a live `limit`
  key (slider-driven limit changes inside a lesson), coordinate claims, a projection-band overlay,
  edge coordinate tags, a trace-table overlay, pattern `thumbs`.
- **Skill-metadata lesson (auto-lab)**: SKILL.md `description` must stay <= 1024 chars or the skill
  fails to load everywhere (this file's parent skill hit 1042 during the v5.9 update; trimmed to 862).
  Pre-flight checker: `../auto-lab/scripts/check_skill_descriptions.py`.

## 5.9 — 2026-12-21 — new scene `pattern` (DRC-style layout pattern matching)
- **Scene** (`engine/lesson-engine.js` + `lesson.css`, dependency-free as always): a chip floor with
  axis-aligned rectangles on layers (M1/M2/VIA; default fills = the course core's palette `#2a6f97` /
  `#bc4749` / `#6a994e`, overridable via `pattern.colors`), shape labels, and measurement overlays.
- **Canonical rules recomputed by the engine** (shared with the course core
  `platform/assets/pattern-matching-core.js`): `horizGap` — two facing vertical edges, only when the
  y-projections overlap — vs `min_space[layer]`, and `min(w,h)` vs `min_width[layer]`. Every marker of the
  checker's `--json` is verified **both ways** (a marker the rules do not imply, or a violation the file does
  not list, is an error); optional precomputed `measurements` are verified too. `check_lesson.py` prints the
  all-equal line (`pattern: N marker(s)/measurement(s) ... all equal`).
- **Timeline keys**: `camera` (`"full"` / `"chip"` / a shape id / `"A,B"` / `[cx,cy,w]` / a `cameras` name —
  shape shots keep a generous margin for the overlays), `focus` (layer name / `[layers]` / `"all"`: other
  layers dim to 22 %), `hl` (ring shapes), `edges` (`"A"` = all four, `"A:left"` … = one edge), `gap`
  (`["A","B"]`: facing edges + double arrow + numeric gap + pass/fail verdict badge), `width` (`"D"`: w/h
  dimension arrows + `min(w,h)` callout + verdict badge, kept inside the current camera view), `markers`
  (`0..n` / `"all"` / `[indices]`: violation flag badges + the count widget), plus the common `dim`.
- **Show windows**: `highlight` (ids) and `counter` (the marker-count widget, also self-shown when markers
  are on screen). **Bench**: pair mode (click two shapes → gap + verdict) and width mode (click one shape →
  w × h + verdict); a violating measurement raises its marker badge. **`react()`** (v5.7 hook): `shake` /
  `flash` / `pulse` on a shape id, `pop` on `"marker:<i>"` (green when right, red shake when wrong).
- **I18N**: `pt*` keys in en / fr / zh (zh falls back to en per the existing rules), overridable via the
  storyboard's `strings`.
- **Data** (`build_lesson.py --data <pattern checker --json>`, VERSION = `5.9`): `{chip, layers, colors?,
  shapes: [{id, layer, x0, y0, x1, y1}], rules: {min_width, min_space, min_enclosure}, markers: [{type:
  "space"|"width", layer, shapes, value, limit}], measurements?}` — documented in
  `reference/storyboard.md` (new "Pattern scene" section). `build_lesson.py` validates the storyboard shape
  (required keys, shape ids, timeline keys, overlay keys); `min_enclosure` is carried but not measured yet.
- **Example**: `examples/pattern-demo/` (EN + FR, draft/silent timing) on the canonical tiny instance
  (24×16 chip, shapes A/B/C/D/V, goldens: 1 space marker on A–B gap 1 < 2, 1 width marker on D min(w,h) 1 < 3):
  0 errors, 0 warnings, claims 4/4, markers all equal; headless Playwright pass covers the gap/width
  overlays, the bench (pair + width), and both reaction animations. Regression: the Lab 07 placement example
  rebuilt with the new engine gives byte-identical check results (9/9 claims, 420 moves all equal, 200 seeds,
  same single pre-existing warning as v5.8.1).

## 5.8.1 — 2026-12-15 — subpath-safe player language links (GitHub Pages 404 fix)
- **Root cause:** `build_player.py` wrote each `--other LANG=URL` verbatim into the voice switcher's
  `href`/`data-base`, but callers pass URLs relative to the *parent* of `--lessons` (the docs dir), so from
  `docs/lessons/index.html` the EN player linked `fr/lessons/index.html` (→ `docs/lessons/fr/...`, 404) and the
  FR/ZH players linked `../lessons/index.html` (→ resolved to the page itself). On GitHub Pages a project
  site is served under `/<repo-name>/`, so any root-absolute link would 404 too.
- **Fix:** `build_player.py` now reads every `--other` URL relative to the parent of `--lessons`, rebases a
  leading `/` onto that dir (never emitted), and emits a **strict relative path from the player page itself**
  (`docs/lessons/` → `../fr/lessons/index.html` / `../zh/lessons/index.html`;
  `docs/fr/lessons/` → `../../lessons/index.html` / `../../zh/lessons/index.html`), for both `href` and
  `data-base` (the in-player switcher the player shell rewrites per part). The build fails if the result
  would not be subpath-safe. `engine/player.html` additionally strips a leading `/` from `data-base` at
  runtime as belt-and-braces. No timing, scene, storyboard or audio change — `VERSION = "5.8.1"`.
- **Verification:** auto-lab Gate 5 gained a mandatory Playwright check that serves `docs/` under a
  simulated GitHub Pages subpath and clicks every language switcher (top shell `nav.langs` + in-player voice
  switcher) EN → FR → ZH → EN, asserting HTTP 200 everywhere, zero 404s/failed requests/console errors, and
  no leading-`/` hrefs (see `../auto-lab/SKILL.md` Gate 5; proven in `eda-detailed-routing-lesson03/tests/test_site.py`).

## 5.8 — 2026-12-15 — mobile-responsive player & controls
- Control bar at ≤ 640 px: clean 2-row reflow — full-width seek/scrub bar on top with a 24 px thumb
  (custom `::-webkit-slider-thumb` / `::-moz-range-thumb`, 30 px-tall input), play + grouped controls below
  with ≥ 40 px tap targets; the volume cluster compacts (64 px slider) and wraps cleanly while mute and the
  v5.6 logarithmic GainNode boost chain stay intact. Nothing overflows or crushes at 375–390 px width.
- Stage / subtitles / Pause & Predict (+ reaction feedback) cards: the 16:9 stage keeps scaling fluidly to
  100 % width (SVG viewBox — canvas labels scale, zero clipped labels at 390 px); captions tighten to 16 px;
  the question card becomes 94 cqw wide with full-width option buttons ≥ 44 px tall, bumped cqw text sizes
  and `max-height: calc(100% - 16px)` + internal scroll — it fits cleanly inside a 390×844 viewport.
- Dynamic height reporting: `{ev:"height", h}` now re-emits on `resize`, `orientationchange` and
  `visualViewport` resize in addition to the ResizeObserver, in BOTH the lesson part page and the player
  shell (`engine/player.html`) — zero double scrollbars on phones after rotation. Player shell ≤ 640 px:
  stacked header card, ≥ 40 px part/nav buttons, 420 px frame minimum.
- `build_lesson.py` VERSION = 5.8; no timing/scene/storyboard change, so existing part pages rebuild as-is.
- Mobile gates for the site shell / labs are now mandatory in `../auto-lab/SKILL.md` (Standing UI rules +
  Gates 2 and 5: 390×844 hasTouch Playwright suite).

## 5.7 — 2026-12-15 — adaptive per-option reactions + routing scene
- A question option may carry `"reaction": { "audio": { "en": "reax/…m4a", "fr"?: …, "zh"?: … }, "anim": { "kind": …, "target": … } }`.
  Clicking the option keeps the main audio paused at the checkpoint, plays the reaction clip on a **second Audio
  element routed through the SAME Web Audio GainNode** as the lesson audio (so the v5.6 log volume / boost
  slider and mute apply; falls back to `element.volume`), and fires the scene hook
  `cx.react(anim, { correct, qi })` — a canvas micro-animation on its own rAF loop while the card stays up.
  Resume: clip end + 0.6 s beat, else the v5.4 2.5 s default. `dismissAsk()` stops the reaction audio, cancels
  the rAF and resets the scene hook, so Continue / Play / Space / Seek / Questions-OFF abort any in-flight
  reaction at once. `build_lesson.py` copies every `reaction.audio` file into `<out>/reax/` and rewrites the
  paths; `check_lesson.py` validates the files, the required `en` key and the `anim.kind` — the no-spoiler
  rule is unchanged (option labels stay plain; **zero `**`/`!!`/`##` markup**). Test hooks:
  `window.__lesson.reaction`, `window.__lessonReactionAudio`.
- New scene **`routing`** (detailed-routing labs): 12×8 track grid with blockage rectangles, movable cell pins,
  computed access-point markers (round-half-even + clamp + nudge to the first free neighbor4 — the canonical
  rule shared with the course's `shared/dr_core.py` / `shared/detailed-routing-core.js`, checked via `claims`),
  dashed pin→access arrows, timeline keys `pins` / `access` / `arrows` / `block` / `hl`, `highlight` show
  windows, a try-it bench, and a `react()` implementation (`shake`, `flash`, `pulse`, `pulseArrow`, `arrow`).
- Proven in `eda-detailed-routing-lesson03/` (3 parts × EN/FR/ZH, 15 reaction clips voiced in all three languages).

## 5.6 — 2026-12-13 — Questions ON/OFF toggle + logarithmic volume/boost
- Questions toggle in the lesson control bar (EN/FR "Questions", ZH "提问", default ON), persisted in
  `localStorage["lesson-questions"]`, synced across parts via `storage` events. OFF skips all
  `questions[]`/final-question checkpoint pauses (nothing marked asked, so they re-arm when back ON);
  toggling OFF while a card is open dismisses it and resumes immediately. Test hook: `window.__lessonQuestions`.
- Logarithmic volume slider (0–150) + mute + boost via Web Audio
  (`MediaElementAudioSourceNode → GainNode → DynamicsCompressorNode` limiter): 0/muted ⇒ gain 0; 1..100 ⇒
  −40..0 dB linear (50 ⇒ −20 dB ⇒ ≈ 0.10); 100..150 ⇒ 0..+8 dB boost (150 ⇒ ≈ 2.51×). Persisted in
  `localStorage["lesson-volume"]` / `["lesson-muted"]`; mute restores the last non-zero volume; slider > 0
  auto-unmutes; lazy AudioContext resumed on gesture; fallback to `audio.volume` clamped 0..1. Test hook:
  `window.__lessonAudio`.
- Proven in `eda-global-routing-lesson06/` (v5.6 controls + full EN/FR/ZH localization).

## 5.5 — 2026-12-08 — auto-hidden SA widgets + small fixes
- Placement scene: a lesson with **no SA run** (no named run with moves > 0 — e.g. legalization labs with
  static placements, `moves: 0`) auto-hides every SA widget in the manual sandbox ("Your try" / "Votre essai"):
  thermometer, side panel (move card, dice, tally, chart, seed spread), landscape sketch — only the chip
  floor and the live wirelength counter remain. Lessons with an SA run are unchanged.
- Bugfixes: only the ASKED question card paints above the scene dim while `asking`; the volume slider's
  thumb/fill follows whenever the learner is not actively dragging it.

## 5.4 — 2026-12-06 — checkpoint flow + dark-mode player + Chinese
- Answering a question option auto-resumes playback after 2.5 s (Continue ▶ at once); every resume path
  (Play button, Space — also while a card button has focus — Continue, Skip, a play order from the player,
  seeking back re-arms the checkpoint) dismisses the card immediately via `dismissAsk()`.
- Dark mode on the player shell and the lesson pages (`color-scheme: dark`, `html` carries
  `background: var(--bg)`; embedded wrappers get clean padding in both themes).
- Chinese (zh) lessons: `I18N` zh locale (missing keys fall back to EN), CJK anchors (`norm()` keeps Han
  characters, `findWords()` matches the normalized phrase in the joined normalized words); storyboards carry
  `zh` next to `en`/`fr` on every text and anchor; `check_lesson.py` / `build_lesson.py` require en+fr and
  accept further complete languages; `build_player.py` speaks zh.
- Checkpoint rule (mirrored in auto-lab): a mid-part "Pause & Predict" sits BEFORE the reveal and asks a genuine
  prediction — never a question whose answer is written in the slide title above the card.

## 5.3 — 2026-12-05 — Lab 02 UI pass
- Placement scene: cells draw at their exact grid footprints `[x, x+w) × [y, y+rowH)` (one stage unit per
  site; edge-touching cells visibly touch).
- Mid-part "Pause & Predict" checkpoints: `"questions": [{ at, text, hint, options }]` next to the legacy
  single `"question"` (treated as the last); auto-pause, instant reply, Skip/Continue; one
  `{"type": "question", "q": i}` overlay per question; `answered` posts `{ ev, q, last }`.
- The player loads Part 1 on the first visit and follows the site-wide light/dark theme
  (`localStorage["site-theme"]` → `<html data-theme>`, synced live into framed lesson pages).

## 5.2 — 2026-11-24 — "pause and guess" finish-flow fix
- While the stage holds `asking`, the question card renders at opacity 1 above the scene dim (the fade computed
  exactly 0 at the pause). Answering freezes (no resume, `asking` stays); manual resume plays the tail; the
  player arms its next-part countdown on `answered`. Player next-part countdown default 4 s → 7 s
  (`build_player.py --next-delay`).

## 5.1 — 2026-11-23 — placement heat grid + generic `--data` + performance
- `placement.heat` from the congestion checker's `--json` (GCell lattice, per-tile palette, capacity/maxC,
  `t = clamp(cong/maxC)`); the `deposit` timeline key replays the checker's ordered deposit events; counters
  `demand` / `ovtotal` / `ovmax` / `ovcount` / `hottestTile`; `highlight` accepts tile ids `"t{i},{j}"`;
  try-it readout gains overflow; cells draw at their `--json` sizes; `build_lesson.py --data` accepts the
  checker `--json` directly; `check_lesson.py --data` compares claims at 12 significant digits.
- Performance: `preload="metadata"`, lazy first part page in the player, one shared cached
  `lesson-engine.js` instead of per-part inlining (`--artifact` still inlines), trimmed font faces.

## 5.0 — 2026-11 (Lab 07) — placement scene, one player, cross-language subtitles, browser sounds
- Placement scene (chip floor, walls, cells, net boxes, wirelength counter; one move up close with ghost /
  Δwirelength / dice / verdict; SA run replay; thermometer, tally, chart, seed spread).
- One player for all parts (`build_player.py`), subtitles in another language than the voice (`--subs`,
  `subs_build.py`), browser-made sound effects with a remembered "Sounds" toggle.

## 2026-12-15 — framed-player height contract + per-lab UI freeze (no engine change)
- No engine/builder change in this entry. The all-parts player (`build_player.py` output) posts
  `{lessonPlayer: 1, ev: "height", h}` to its parent whenever it is framed (`window.parent !== window`,
  via a `ResizeObserver` on `documentElement`) — site shells MUST consume that message and size the
  iframe to `max(420, ceil(h)+8)` px so the framed player never scrolls internally next to the page
  scrollbar (zero double-scrollbars; proven on `eda-detailed-routing-lesson03`, gated in
  `tests/test_site.py` at 1360x1000 and 1024x768, EN/FR/ZH, Light+Dark).
- Player and part pages stay stock across labs (v5.3 player / v5.7 engine): the shell and browser-lab
  visuals follow the unified token/layout standard recorded in `../auto-lab/SKILL.md`
  ("Standing unified UI layout rules", 2026-12-15); lesson pages themselves are never restyled per lab,
  and UI-only rebuilds never regenerate TTS audio.
