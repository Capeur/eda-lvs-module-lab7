---
name: auto-lab
description: Orchestrate a complete, staged, lessons-only upgrade of any yongfu-li/eda-learning lab using fresh Mistral Vibe sessions per stage (1 -> 2 -> 3 -> 4 -> 5 -> 5b -> 6) with the mandatory gates in this file — Phase-1 audit, canonical engine 0-DELTA parity, anti-gaming browser lab, lesson-animator v5.14.0 animated lessons, EN/FR/ZH trilingual pipeline, full verification, Gate 6 auto-publish to GitHub Pages, and the post-lab skill-improvement step. Full-Auto by default: Gate 0 proceeds automatically into Gates 1-6 unless the user says 'audit only'. Zero-pause by default: a single bare prompt '/auto-lab <lesson_name> <module>' resolves all inputs from the teacher repo and runs end-to-end with no mid-run questions. Use when the user asks to auto-build, automate, or run the full pipeline for a course and module.
---

# Auto-Lab Orchestrator (eda-learning)

Launch the deterministic multi-stage runner `~/eda-workspace/tools/run_lab.sh` for **any** `eda-learning` course and module. Never execute all stages inside this single conversation — your job is ONLY to resolve inputs, prepare the sparse teacher clone if missing, and invoke `run_lab.sh` so each stage runs in its own fresh `vibe` session.

## Workspace
- Root: `~/eda-workspace`
- Runner: `~/eda-workspace/tools/run_lab.sh`
- Template site (default): newest `eda-*-module-lab*` lessons-only site (default `eda-placement-module-lab7`)

## Step 1 — Resolve inputs from the user's prompt (ZERO-PAUSE, added 2026-12-29)
Extract `course` (e.g., `learn_placement`, `learn_partitioning`, `learn_floorplanning`, `learn_routing`, `learn_lvs`, `learn_drc`) and `module` (e.g., `module03-01-density-bins`), plus any optional flags the user mentioned (`--pause`, `--stage`, `--from`, `--to`, `--part`, `--parts`, `--scene`, `--dry-run`).

**The bare prompt `/auto-lab <lesson_name> <module>` must resolve ALL inputs unambiguously from the teacher repo with ZERO questions.** Resolution order:
1. **Course:** match `<lesson_name>` against `courses/learn_*` directory names in the teacher repo (sparse clone or `https://github.com/yongfu-li/eda-learning`). Accept flexible forms: `placement` → `learn_placement`, `lvs` → `learn_lvs`, `drc` → `learn_drc`, `pattern_matching` → `learn_pattern_matching`, etc. If exactly one `courses/learn_*<name>` matches, use it. If zero match, try substring/fuzzy match. If still ambiguous, pick the closest match and log the resolution in the run header — DO NOT ask.
2. **Module:** match `<module>` against `courses/<course>/module*` directory names. Accept flexible forms: `03` → the module whose name contains `-03-` or starts `module03`, `density-bins` → the module whose name contains `density-bins`, etc. If exactly one match, use it. If ambiguous, pick the first sorted match and log it — DO NOT ask.
3. **Tool:** read the primary lab (`tool`) name from `courses/<course>/<module>/README.md` (the lab page's `<script src>` under `platform/tools/`). If the README is ambiguous, list `platform/courses/<course>/labs/` and pick the dir matching the module name.
4. **Lab number:** read `data-lab-crumb` from `platform/courses/<course>/labs/<tool>/index.html` (zero-pad to 2 digits). Never guess from the module number.
5. **Scene:** see Step 3 — auto-detected from course/domain, auto-delegated if missing.

Only if the teacher repo itself is unreachable (network down, repo renamed) is a single short question permitted. Every resolution decision is logged to the run header and `UPGRADE_NOTES.md` section 0.

## Step 2 — Ensure the sparse teacher clone exists
Check if a clone folder for this lab already exists in `~/eda-workspace/`.
If not, create a clean light sparse clone on `main` (never create a branch or commit in it):

    cd ~/eda-workspace
    git clone --depth 1 --filter=blob:none --sparse [https://github.com/yongfu-li/eda-learning.git](https://github.com/yongfu-li/eda-learning.git) <clone_dir>
    cd <clone_dir>
    git sparse-checkout set .cursor/skills/module-slides courses/<course>/common courses/<course>/scripts \
      courses/<course>/<module> platform/assets platform/courses/<course>/labs

Once `courses/<course>/<module>/README.md` is checked out, read the primary lab (`tool`) name from it and add `platform/tools/<tool>` to sparse-checkout:

    git sparse-checkout add platform/tools/<tool>

## Step 3 — Auto-detect lab number and scene (ZERO-PAUSE)
1. **Lab number (`--lab <NN>`):** Read `data-lab-crumb` from `platform/courses/<course>/labs/<tool>/index.html` (zero-pad to 2 digits, e.g., `07`). Never guess it from the module number.
2. **Scene (`--scene`):** Auto-detect from course/domain — `graph` for partitioning/clustering, `floorplan` for floorplanning, `placement` for placement/congestion/legalization/compaction, `routing` for detailed/global routing, `pattern` for DRC/pattern-matching, `match` for LVS. The six existing scenes live in `lesson-animator/engine/lesson-engine.js` (`SCENES.graph`, `SCENES.routing`, `SCENES.floorplan`, `SCENES.placement`, `SCENES.pattern`, `SCENES.match`).
3. **Missing scene → auto-delegate, never ask (added 2026-12-29):** if the lesson's domain needs a scene that does NOT yet exist in `lesson-animator/engine/lesson-engine.js`, autonomously delegate building + verifying + committing it to the **lab-engineer** subagent BEFORE launching `run_lab.sh`, then continue straight into the pipeline. The delegation prompt must instruct lab-engineer to: (a) read `lesson-animator/SKILL.md` + `reference/storyboard.md` + `reference/design-rules.md`; (b) add the new `SCENES.<name>` to `engine/lesson-engine.js` following the existing scene contract; (c) add a worked example under `lesson-animator/examples/<name>-demo/`; (d) document the scene in `lesson-animator/SKILL.md` (scene table + inputs row) and `reference/storyboard.md`; (e) bump `VERSION` in `scripts/build_lesson.py` + add a dated CHANGELOG.md entry with measured before/after metrics; (f) run `check_skill_descriptions.py` (exit 0) and the new scene's example through `check_lesson.py` (0 errors, 0 warnings); (g) commit in `~/.vibe/skills/`. Then re-read the updated scene name and proceed to Step 4. **Never pause to ask the user whether to build a scene — build it and continue.**
4. **Clone folder name:** Rename `<clone_dir>` to `eda-learning-lab<NN>` if it used a temporary name.

## Step 4 — Launch `run_lab.sh`
Before the first launch of a course/module, **Gate 0 (Phase-1 Audit)** below runs read-only and logs its
findings (into the lab's `HOW_IT_WAS_MADE.md`). By default (**Full-Auto**, no approval pauses) the pipeline
then proceeds automatically through Gates 1–6 end-to-end. **Only pause after Gate 0 if the user explicitly
writes `audit only` or `wait for approval`.** Then run from `~/eda-workspace/tools`:

    ./run_lab.sh \
      --course "<course>" \
      --module "<module>" \
      --tool "<tool>" \
      --lab "<NN>" \
      --scene "<scene>" \
      [optional --pause / --from / --to / --stage / --part / --parts / --dry-run]

**Pre-flight checks (standing, added 2026-12-21 after the learn_pattern_matching Lab 03 run) — run
BEFORE every launch:**
1. `python3 ~/.vibe/skills/auto-lab/scripts/check_runner_prompts.py ~/eda-workspace/tools/run_lab.sh`
   — must exit 0. A stage prompt with bare inner `"` inside its double-quoted bash string terminates
   early and kills the runner with `line N: <prompt text>: No such file or directory` (exit 127)
   BEFORE the stage session starts; `bash -n` does not catch it. (Proven: the Stage 5b prompt had
   12 bare quotes, latent until a run first reached Stage 5b.)
2. `python3 ~/.vibe/skills/auto-lab/scripts/check_skill_descriptions.py` — must exit 0. A SKILL.md
   `description` over 1024 chars makes the whole skill FAIL TO LOAD for every session (proven:
   lesson-animator at 1042 chars after the v5.9 pattern-scene update).
3. Use `MAX_TURNS=120` (env var) for full pipeline runs — Stage 5 (site) and Stage 5b (lessons with
   edge-tts) routinely exceed 60 turns; a turn-limited session leaves the repo mid-rebuild and the
   runner's gate then fails on the inconsistent state (proven: Stage 5 at MAX_TURNS=60). **Stage 5b part
   sessions with a cold voice cache can exceed 120 turns too (proven: learn_compaction Lab 06 Part 1 hit
   the 120 limit mid-build on 2026-12-22) — run parts individually with `MAX_TURNS=250 ./run_lab.sh …
   --stage 5b --part N`.** If a stage session hit its turn limit, re-verify the stage gate commands
   manually, document the state in the module's UPGRADE_NOTES.md, and resume with `--from <next-stage>`
   (or `--stage 5b --part N`). Note: `vibe` exits non-zero on a turn-limit stop; the workspace
   `tools/run_lab.sh` `run_vibe` must tolerate that (fixed 2026-12-22: `set +e` around the vibe
   pipeline + `PIPESTATUS` warning) so the runner reaches the stage gate, which decides pass/fail —
   keep that fix if the runner is ever regenerated.
4. The runner is **ZH-native since 2026-12-21** (Stage 5 builds the `docs/zh/` shell + ZH lab
   strings + EN|FR|中文 switcher + ZH test checks; Stage 5b builds ZH voice `zh-CN-YunxiNeural`
   + ZH lesson pages + ZH player). If edge-tts hits a `NoAudioReceived` outage burst mid-run,
   do NOT restart blindly: warm the voice cache with one
   `lesson-animator/scripts/prefetch_loop.sh` per language IN PARALLEL over the remaining
   parts' slide range, verify completeness by recomputing cache keys, then resume with
   `--stage 5b --part N`. Finished sentences are cached, so resumes are cheap. **Pre-warm before Part 1
   (added 2026-12-24, learn_drc Lab 06):** the EN endpoint hit `NoAudioReceived` bursts in ALL five Stage-5b
   parts of that run — before launching `--stage 5b` (or a full run), warm the EN voice cache once with
   `prefetch_loop.sh` over the whole remaining slide range so Part 1 does not stall mid-build.
5. `run_lab.sh` automatically injects into stage prompts, when the files exist:
   `tools/<course_short>-synthesis/CURRICULUM_MAP.md` (MAP_READ, stages 2/3/4/5b — note
   `<course_short>` keeps underscores, e.g. `pattern_matching-synthesis/`) and
   `tools/lab<NN>-notes/GATE0_AUDIT.md` (GATE0_READ, stages 1/2/4). Write both BEFORE launching;
   the Gate 0 harness lives in `~/.vibe/skills/auto-lab/scripts/gate0-harness/` (see its README).

**Canonical rules (added 2026-12-22):** this SKILL.md is the single canonical source for the standing
rules. `tools/run_lab.sh` stage prompts REFERENCE these sections by name instead of repeating rule text
inline — when editing a stage prompt, point at the canonical section (e.g. 'read
`~/.vibe/skills/auto-lab/SKILL.md` section "Standing UI requirements" item 1 FIRST and follow it')
rather than copying rules, so prompt and skill can never drift. After ANY prompt edit, re-run
`check_runner_prompts.py` + `bash -n` on the runner (a bare inner `"` kills the runner with exit 127
before the stage session starts).

**Prompt-vs-canonical conflict resolution (added 2026-12-28, proven on learn_lvs Lab 07):** when a stage
prompt's inline text conflicts with a canonical standing rule of this SKILL.md, the CANONICAL RULE WINS
(proven: the Stage 4 prompt said "8-10 challenges" while the binding "Interactive Lab UX v2" rule says
≤ 5; the Stage 4 session followed the prompt text and shipped 9 challenges, documented in its
UPGRADE_NOTES). Orchestrators must grep stage prompts for drifted inline rule text before launch and fix
the prompt (point at the canonical section), and stage sessions that notice a conflict must follow the
canonical rule and record the conflict in UPGRADE_NOTES.md.

**Shared lab-chrome boundary leaks (added 2026-12-28, proven on learn_lvs Lab 07 — generalizes the DRC
rule 4 below to ANY course whose tools import shared `platform/assets/interactive-*.js` chrome):** a
shared lab shell (e.g. `interactive-lvs-lab.js`) that renders a fixed action bar leaks every other lab's
widgets into each lab's UI (Lab 07's upstream page exposed all 9 LVS stage buttons: Schematic, Recognize,
Extract, Layout, Binding, Match, Compare, Engine, Reset — empirical button inventory via the Gate 0
anti-gaming probe). Gate 0 MUST capture the upstream page's button inventory (`extra_action_buttons` in
`antigame_probe.py` output) and the rebuild MUST be self-contained under `platform/tools/<tool>/` with an
exact button-label ban scan test. Read-only imports of shared cores are fine; shared ACTION BARS are not.

**Parallel-range voice pre-warm (added 2026-12-28, proven on learn_lvs Lab 07):** cache keys are
per-sentence (`sha1(voice|rate|text)[:16]`), so multiple `prefetch_loop.sh` loops over DISJOINT slide
ranges of the SAME language never collide and multiply throughput. Proven: 5 parallel loops (EN
1-17/18-25/26-33 + FR 1-33 + ZH 1-33) warmed 447 sentences (149×3) in ~50 min and all five Stage-5b
parts ran with zero edge-tts stalls ("no stalls (warm cache)"). Run the loops from one neutral directory
(e.g. `voice-cache-warm/<lab>/`, NOT inside the site repo — Stage 5 scaffolds it fresh and excludes
`.cache`), then `cp -n` the warmed files into `<site>/.cache/voice/` once the site repo exists and
before Stage 5b part 1 reaches `voice_build.py` (re-sync periodically; `cp -n` never overwrites). Warm
FR/ZH only after their transcripts exist and `check_sentences.py` reports EN=FR=ZH (Stage 5 output).
Reaction-clip sentences (checkpoint options) are NOT in the transcript and are always fetched live.

**Last-part turn budget (added 2026-12-28, proven on learn_lvs Lab 07):** the FINAL Stage-5b part (it
also runs the viewport audit + final site rebuild) hit the 120-turn limit on this run — the artifacts
were complete and the stage gate passed, but the session's final message was cut. For full runs consider
`MAX_TURNS=250` for the last part (`--stage 5b --part <N>`), and always re-verify the stage gate
commands manually after any turn-limit stop (the gate, not the session exit code, decides pass/fail).

**Shared notes-dir convention (added 2026-12-22 after the learn_compaction Lab 06 run):** the runner
derives the notes dir from the lab number ONLY (`tools/lab<NN>-notes/`), so two courses with the same
lab number share one directory (proven: `lab03-notes` = learn_partitioning + learn_pattern_matching;
`lab06-notes` = learn_congestion + learn_compaction). Standing rules: (a) every file a new course adds
carries a `<course_short>_` prefix (e.g. `compaction_GATE0_AUDIT.md` content inside `GATE0_AUDIT.md`
with a clear course header, `compaction_LESSON_PLANS.md`); (b) keep a `README-shared-dir.md` in the
directory listing which course owns which files; (c) BEFORE launching, check the exact filenames the
runner gates and injects (`GATE0_AUDIT.md`, `LESSON_PLANS.md`, `stage3_facts.py`, `UPGRADE_NOTES.md`)
— if a previous course's file sits at that exact name, preserve it under its `<course_short>_` prefix
and copy the current course's version into the exact name, so gates pass on the right content and
Stage 5b reads the right lesson plans (proven bug: Stage 5b would have read the congestion Lab 06
plans for the compaction Lab 06 build).

If the course is a multi-lab sequence (Lab 1..N), the Stage 2 (transcript) and Stage 4 (interactive lab)
sessions MUST read the course-level CURRICULUM_MAP.md first — see "Standing multi-lab continuity &
zero-overlap rules" below.

**Multi-lesson prompts.** If the user requests several lessons in one prompt (e.g. Lesson 03 and 04):
first run ONE combined Gate 0 that maps the shared boundary between the requested lessons (what each owns,
what the N−1 bridge and N+1 handoff are across the set), log it, then build, verify, and publish each
lesson **sequentially** — complete Gates 1–6 + Step 7 for lesson A (including its Gate 6 auto-publish) before
starting lesson B — each lesson in its own standalone repo. Never interleave the builds of two lessons.

## Step 5 — Report back
When `run_lab.sh` finishes (or stops on a failed gate):
- Report which stages passed and where logs were saved (`tools/lab<NN>-notes/logs/`).
- If a gate failed, show the exact failing command and how to resume with `--from <stage>`.
- If Gate 6 auto-published, report the live EN/FR/ZH URLs, then run the **Post-Publish Debrief** (see Gate 6) and report its top-3 skill upgrades. Never commit or push the teacher clone;

## Standing UI requirements (added after the Lab 02 UI pass, 2026-12-05 — every new lab gets these by default)

These are non-negotiable parts of Stages 4, 5 and 5b now (the stage prompts in `run_lab.sh` repeat them; the
template site `eda-placement-module-lab7` and the Lab 07 reference build `eda-lvs-module-lab7` show working implementations):

1. **Stage 4 — the browser lab is not just a board + buttons.** Alongside the challenges it must ship
   domain-appropriate interactive pedagogy widgets, all pure views of the model (never touching the challenge
   state or the anti-gaming invariants), with every string in the lab's strings module and its FR copy
   (same-shape check): e.g. a parameter trade-off slider with a live winner badge (Lab 02: λ = HPWL + λ·disp,
   Tetris 38 vs 42 at λ=1, Abacus 58 vs 62 at λ=5), a step-by-step algorithm trace table (Lab 02: the Abacus
   per-cell candidate rows / L1 costs / tie-break / chosen slot), a per-step replay stepper (Lab 02: the
   greedy-snap prefixes of the float starter, overlaps forming one cell at a time), a live rule checklist
   (Lab 02: ROW / SITE / BOUNDS / FIXED / OVERLAP badges), and highlighted forbidden zones for fixed objects
   (Lab 02: hatched, locked macro D [8,10) on y=4). `tests/test_lab_playwright.py` must cover them. Since
   2026-12-27 the interaction shell itself follows the **"Interactive Lab UX v2" standing rule** below
   (direct canvas manipulation + clickable step bar + minimal chrome); the widgets remain as pure views.
2. **Stage 5 — the site ships a wide lesson player, a framed title block, a Light/Dark theme toggle, and
   Part 1 auto-load.** The lesson player section sits in a wide wrap (out of the narrow reading column) with a
   rounded card around the iframe and a padded title/subtitle block; the top header has a Light/Dark toggle
   persisted in `localStorage["site-theme"]`, labelled in EN and FR, synced live into the same-origin lesson
   player / lesson pages / lab via the `storage` event (lesson-animator v5.3 bootstraps read the same key).
   The lesson player must load and render **Part 1 on the first visit, without clicking a Part button**
   (lesson-animator v5.3 `build_player.py` does this). `tools/test_site.py` gates: Part 1 auto-loads on the
   initial visit and the theme toggle works (persists across reload, flips `<html data-theme>`, reaches the
   lesson iframe).
3. **Stage 5b — 1–2 mid-part "Pause & Predict" checkpoints per lesson part**, in addition to the closing
   question: lesson-animator v5.3 `"questions": [...]` in the storyboard (each with its own `question` overlay
   bound by `"q"`), auto-pausing playback, 2–4 options with instant EN/FR replies, Skip/Continue, and
   `check_lesson.py` validating them (0 errors; keep 0 warnings by giving each card a collision-free position).
4. **Stage 5b — every mid-part checkpoint is a NON-TRIVIAL, PRE-REVEAL prediction** (rule added after the Lab 02
   polish pass, 2026-12-06): place each checkpoint's `at` (and its card window) BEFORE the slide or the narration
   reveals the answer, and phrase it as a genuine prediction or misconception check — e.g. "If cell B starts at
   x=6 next to A=[4,6), is that legal or an overlap?", "After greedy-snapping the float starter, is the chip
   legal?", "At λ=5, does Tetris or Abacus win?". NEVER ask a question whose answer is literally written in the
   slide title right above the card (e.g. "How many rules?" on a "Legal means five rules" headline) or already
   spoken in the sentences before the pause — the checkpoint must come first, the reveal after the learner has
   answered (auto-resume after ~2.5 s, lesson-animator v5.4). Verify by reading the storyboard top to bottom:
   at each checkpoint's `at`, no overlay active at that time may contain the answer.

## Standing "Interactive Lab UX v2" rule (added 2026-12-27 after the learn_drc Lab 06 UX v2 upgrade — binding on every Stage 4 browser lab; reference build: `eda-drc-module-lab6/lab-src/` + its `tools/test_lab_site.py`)

**Domain-adaptation rule (added 2026-12-29 — binding on every Stage 4 browser lab):** the shell, nav, 5-step structure, spotlight tutorial, contextual hints, Step 1 guided walkthrough, and all gates are UNIFORM across every lab. What adapts natively to the lesson's subject is the interactive board/mechanics: the canvas or card layout, the drag/resize/click interactions, the challenge content, and the animator scene it aligns to. Never copy another lab's board mechanics verbatim — rebuild them natively for the domain while keeping every shell/UX/gate invariant identical. Reference builds per domain: `eda-drc-module-lab6/lab-src/` (pattern/DRC), `eda-lvs-module-lab7/lab-src/` (match/LVS), `eda-legalization-module-lab2/` (placement/legalization).

1. **Direct canvas manipulation first.** Click/tap a shape to select, pointer-drag to move (integer grid
   snap, clamped to the board), edge/corner handles to resize, Arrow keys nudge the selection, Shift+Arrow
   resizes it. NO per-shape SELECT/MOVE/RESIZE button rows and no dropdown+Start/Check/Next ceremony.
   Implementation notes that matter (all proven on Lab 06): build the DOM skeleton ONCE and let render()
   update only the dynamic regions — the canvas node must never be re-created mid-drag or pointer capture
   is lost; Pointer Events with `touch-action: none` on the drag surface; all pointer math through
   `getBoundingClientRect()`; an adaptive handle hit-radius (`max(8, min(14, 0.3 × min shape screen dim))`)
   so a tiny shape's centre never falls inside a handle on small canvases; `[hidden]{display:none!important}`
   whenever buttons set `display` (`.btn{display:inline-flex}` otherwise beats the UA `[hidden]` rule).
2. **≤ 5 progressive video-aligned challenges, ranked by difficulty** (e.g. 1 Warm-up → 5 Sign-off), each
   aligned to a lesson-video case, each carrying ONE short goal line (no meta-rule text walls) plus an
   optional one-line Hint.
3. **Clickable step bar.** Clicking a step loads its starting chip immediately (resetState only — it never
   runs the task); the single primary action (e.g. Collect) both runs the pipeline and evaluates the active
   challenge. Progress "n/5 cleared" with a done mark (✓) per cleared step.
4. **Minimal visible chrome.** 3–4 visible action controls max (primary action, Reset, Hint); the presets
   dropdown and the Study reveal live inside a Sandbox toggle mode only. Sandbox collects never evaluate a
   challenge; entering Sandbox always resets state; the pedagogy widgets (stepper/inspector/tally…) stay as
   pure views below the fold (standing UI requirements item 1 still applies).
5. **Anti-gaming invariants, re-asserted for v2:** 0/N auto-pass on load / step click / Reset / Sandbox /
   preset / Study reveal; edit-after-collect cancels the run AND downgrades a shown PASS status back to
   idle; no GOLDENS import (every expectation computed by running the pipeline); checks are pure readers;
   the N+1/N-1 button-label ban scan is updated to the v2 label set (step labels + the 3-4 actions +
   widget buttons — a generic "Reset" label is Lab-owned in v2, so the upstream scan set drops bare
   "Reset" and keeps the distinctive N+1 labels).
6. **Verification (all asserted in the lab Playwright suite):** pointer-drag move with integer snap
   (sub-grid drags are no-ops, not edits), handle-resize drag, keyboard nudge/resize, tap-to-select parity
   at 390x844 (scroll the canvas into view before computing points — text-length differences between
   languages shift scroll positions), per-challenge positives via real DOM actions plus negatives (no edit /
   partial / overshoot / boundary-broken), edit-cancel + status downgrade, check purity, widgets as pure
   views, both ban scans, AND **WCAG ≥ 4.5:1 contrast probes in BOTH themes including state-driven badges
   (pass AND fail)** — validated to FAIL on the known-bad pattern first (gate-validation rule). Dark theme
   must explicitly override `.panel-head` backgrounds: shared stylesheets carry light
   `rgba(255,255,255,.55)` heads, which rendered white-on-light-gray (1.23:1) on Lab 06 before the fix.
7. **UI-only rebuilds never touch TTS** (unified UI rules item 6): lab-source + build-script changes
   regenerate `docs/` only; verify with sha256 that every lesson media/timing/part HTML file is
   byte-identical before/after the rebuild.
8. **Vendored lab-source pattern (when the teacher clone must stay read-only):** keep the lab source of
   truth in the site repo (`lab-src/`), have the build script prefer it over the clone's tool directory,
   and point the site test's static strings-module equality check at `lab-src/` instead of the clone.
9. **Numbered Spotlight Tutorial (added 2026-12-29 after the learn_lvs Lab 07 post-publish UX audit —
   binding on every Stage 4 browser lab; reference module `auto-lab/reference/spotlight-tour.js`,
   reference build `eda-lvs-module-lab7/lab-src/`).** Every lab ships a zero-dependency spotlight tour
   (copy the reference module into `lab-src/` — built docs must be self-contained), styled strictly
   with the canonical shell tokens, that auto-launches ONCE on the first visit (persisted per lab in
   `localStorage["<lab>-tour-done"] = "done"`), with a dimmed backdrop, an accent focus ring around
   the target, an anchored popover carrying a "n / N" counter, Skip tutorial (+Esc) / Back / Next /
   Done controls, and a persistent "? Tour" redo button in the lab HUD that re-opens at step 1.
   4–6 steps covering: the challenge step bar, the primary board + its direct-manipulation
   affordances, the binding/editing controls, the primary action button, the verdict/readout panel,
   and Reset / Hint / Sandbox. The tour is PURE UI: it never touches the model, never sets
   `userActed`, stopPropagation()s its own clicks, and attaches to `document.body` (never inside the
   board card) — the auto-loaded Step 1 stays populated and 0/N cleared underneath (hard check (b)
   keeps passing). Tour copy must never contain the placeholder phrases scanned by
   `check_lab_initial_state.py` ("pick a challenge", "choose a step", "select a step", "pick one").
   Responsive at 390x844 (popover fully inside the viewport, zero horizontal overflow, ≥ 44px
   buttons) and WCAG ≥ 4.5:1 in both themes. All tour strings live in the lab's strings module
   (EN/FR/ZH same-shape). A step may carry an optional `cta: { label, action }` — rendered as a
   `[data-tour-act="cta"]` button on that card only (used on the last card for the "Start Step 1
   guide" handover to the item-11 walkthrough; `action()` is lab-supplied, typically
   `tour.skip()` + `guide.start(0)`).
10. **Smart Contextual Action Hints + audit kill-switch (added 2026-12-29, same audit).** A
    `#context-hint` region (hidden by default, `data-kind` info|warn|ok) shows a concise hint ONLY
    when it genuinely helps the learner proceed or recover: failed primary action (diagnostic
    direction — what the current build did vs what the step requires, NEVER the answer),
    blocked/invalid actions (why + how to continue), meaningful board edits (subtle nudge to run the
    primary action), step clear (prompt to advance). NEVER on trivial actions (hover, theme toggle,
    language switch, tour or guide interactions). Hints are additive UI: they never change check/status/
    anti-gaming semantics, and every pre-existing test expectation keeps passing. **Audit
    kill-switch:** `localStorage["spotlight-tour-disabled"] = "1"` suppresses the first-visit
    auto-launch (the redo button still works); layout/nav/contrast audit scripts
    (`viewport_audit.py`, `check_lab_initial_state.py`, `check_theme_parity.py`) preset it via
    `add_init_script` so the backdrop never intercepts their clicks, the lab's own Playwright suite
    presets the per-lab `"done"` flag for pre-existing tests and uses fresh contexts (no flag) for
    the tour assertions. Enforced by Stage 5/6 hard check (d) below.
11. **Step 1 Guided Walkthrough + "Redo without guide" (added 2026-12-29 on learn_lvs Lab 07 —
    binding on every Stage 4 browser lab; reference module `auto-lab/reference/step1-walkthrough.js`
    (companion to `spotlight-tour.js`), reference build `eda-lvs-module-lab7/lab-src/`).** Every lab
    ships a complete step-by-step resolution guide for its OWN Problem 1 (the auto-loaded first
    challenge), distinct from the UI tour: the tour explains what buttons do, the walkthrough
    explains how to SOLVE Problem 1 — the goal, each resolution step in numbered order (`1 / K` ..
    `K / K` counter), the exact board elements/controls involved (accent focus ring on each target),
    and why the final verdict passes. Contract:
    - **Module**: copy `auto-lab/reference/step1-walkthrough.js` into `lab-src/` (built docs must be
      self-contained); zero-dependency, styled strictly with the canonical shell tokens, WCAG ≥ 4.5:1
      in both themes, responsive at 390x844 (popover clamped inside the viewport — including when the
      target is off-screen — zero horizontal overflow, ≥ 44px buttons). DOM contract: `#step1-guide`
      overlay, `#guide-backdrop`, `#guide-ring`, `#guide-popover`, `.guide-counter`, `.guide-title`,
      `.guide-body`, `[data-guide-act="back"|"next"|"skip"|"redo"]`.
    - **Entry points**: a "Guide me (Step 1)" button visible ONLY while Step 1 is the active
      challenge (lab-rendered, typically `#guide-me` in the challenge card), and an optional
      "Start Step 1 guide" CTA on the last UI-tour card (item 9 `cta`). Clean Skip / Close (`Esc`)
      at any step; `Esc`/Skip close WITHOUT persisting (abandoned ≠ finished).
    - **Pass-through backdrop**: unlike the modal tour, the walkthrough backdrop is
      `pointer-events: none` — the learner can click the real board controls while reading (e.g.
      press the primary action on the step that highlights it). The popover re-anchors on scroll,
      resize AND body ResizeObserver (learner actions shift the layout).
    - **Anti-gaming (strict)**: the guide is PURE UI — it never calls a model mutation, never sets
      `userActed`, stopPropagation()s its own popover clicks. Stepping through the guide must NEVER
      auto-pass Step 1; if the learner clears Step 1 while the guide is open, that was their own
      action through the pass-through backdrop.
    - **Redo without guide**: the final card carries a "Redo without guide" button
      (`[data-guide-act="redo"]`), and the lab renders a persistent one on Step 1 after the guide
      has been finished (persisted per lab in `localStorage["<lab>-guide-done"] = "done"` on Done /
      redo — typically `#guide-redo`, visible only while Step 1 is active). Both close the guide and
      call the lab's own reset: reset Step 1 to its untouched starter board
      (`loadChallenge`/`resetState` never set `userActed`) AND clear Step 1's solved badge
      (`delete state.cleared[step1Id]` — `cleared` is progress display only, never read by checks)
      so the learner can solve Problem 1 completely unassisted (0/N → solve → 1/N).
    - **Audit kill-switch**: the same `localStorage["spotlight-tour-disabled"] = "1"` key — the
      module's `start()` no-ops and `isWalkthroughKilled()` returns true while killed; labs hide
      their entry buttons (guide-me, persistent redo, tour CTA) under the kill-switch so audit
      scripts never see them. `check_spotlight_tutorial.py` uses fresh contexts WITHOUT the key.
    - **Strings**: all walkthrough copy (label, guideMe, skip, back, next, done, redo, tourCta,
      counter `{i} / {n}`, K steps of title+body) lives in the lab's strings module under a `guide`
      namespace (EN/FR/ZH same-shape, exact placeholder parity — e.g. `{run}` filled with the active
      language's primary-action label). Author the K steps domain-natively for the lab's own
      Problem 1 (goal → inspect starter board → the required action → read the verdict/rules → why
      it passes → redo unassisted); K is typically 5–7. Guide interactions never trigger contextual
      hints (item 10).
    Enforced by Stage 5/6 hard check (d) below (scenario F) and the lab's own Playwright suite.

## Standing unified UI layout rules (added 2026-12-15 after the Lesson 03 UI audit vs `eda-global-routing-lesson06/` + `eda-legalization-course/` — binding on every lab's shell and browser lab, EN/FR/ZH)

One visual standard, so labs never drift: the site shell (`scripts/gen_site_shell.py` → `docs/{,fr/,zh/}index.html` + shared `site.css`) and the browser lab (`lab-src/` → `scripts/build_lab.py` → `docs/{,fr/,zh/}lab/`) follow these rules; the lesson-animator player/part pages stay stock (v5.10.1 responsive player) and are never restyled per lab.

1. **One canonical shell token set for ALL outer surfaces (updated 2026-12-29, learn_lvs Lab 07 palette audit).** Home shell, lessons player (`engine/player.html`), lesson stage chrome (`engine/lesson.css`) and the interactive lab each declare the SAME Dark Silicon palette verbatim — the single source of truth is `lesson-animator/reference/shell-tokens.css`. Canonical values — light: bg `#f6f8fb`, surface `#ffffff`, surface-2 `#eef2f6`, border `#d0d7de`, text `#1f2328`, muted `#57606a`, accent `#0f766e` (teal), accent-hover `#115e59`, accent-soft `#f0fdfa`, accent-ink `#ffffff`; dark: bg `#0d1117`, surface `#161b22`, surface-2 `#1c222b`, border `#2b323d`, text `#e6edf3`, muted `#8b949e`, accent `#2dd4bf` (teal), accent-hover `#5eead4`, accent-soft `#134e4a`, accent-ink `#0d1117`. Legacy token names (`--ink`, `--line`, `--surface2`) alias the canonical ones (`--text`, `--border`, `--surface-2`). No blue-vs-gray split: the old navy-blue dark (`#0b1220`/`#111a2e`/`#7aa2ff`) and neutral-gray player dark (`#0e1412`/`#151d1a`) are RETIRED. Semantic status colors (`--ok/--good/--bad/--warn` + `-bg` variants) and domain colors (nmos/pmos badges, arrows) stay surface-owned with contrast-verified pairs. Anything sitting on `--accent` (`.btn.primary`, `.btn.sel`, selected lang pill is ink-on-bg) MUST use `--accent-ink` as its text color — a hardcoded `#fff` on the dark accent scored 2.98:1 (proven Lesson 03 bug). Enforced by `check_theme_parity.py` (Stage 5/6 hard check (c) below): computed body background, card surface and text color must match across Home/Player/Lab (RGB delta ≤ 4) in both themes, with WCAG ≥ 4.5:1.
2. **Shell layout.** Max-width 1280px wrap; `header.top` with eyebrow / h1 / lead (+ bridge & handoff lines with a 3px `--accent` left border); controls = EN | FR | 中文 pill (`nav.langs`, active `a.on` = ink-on-bg) + localized Light/Dark text button (`#theme-btn`, global `setTheme()`, `localStorage["site-theme"]`, `storage`-event sync into every iframe); `main` = grid of `.card` panels, each with a `.card-head` (h2 + `.tag` badge on `--accent-soft`) and a **full-bleed iframe** (`width:100%; border:0; display:block`); footer `.foot`.
3. **Zero double-scrollbars.** Framed pages post their content height (`{ev:"height", h}` — the player already does when `window.parent !== window`; the lab must too, via ResizeObserver on `documentElement`) and the shell listens for `message` and sets `iframe.style.height = max(420, ceil(h)+8) + "px"` for the matching frame; CSS keeps only a fallback height (`#lessons-frame`/`#lab-frame`). The nested part page must fit the player's `.pl-frame` the same way. Result: `contentDocument.scrollHeight <= iframe.clientHeight + 2` everywhere — asserted in tests.
4. **Lab layout.** `.lab-header` (eyebrow brand link, h1, lead, own `#theme-toggle` writing the same `site-theme` key) ; `.lab-main` grid `minmax(0,660px) minmax(320px,1fr)` with `@media (max-width:980px){1fr}`; `.stage` card around the canvas (canvas `width:100%; height:auto`, aspect ratio kept by JS) + `.legend` swatches + hint; side `.panel` of `.card`s with h2 headers — challenge card uses `.card-head` + progress, then select/prompt/hint/Start+Check/status; cell card (cell buttons + nudge arrows), hover-readout card (`#hover-line`, mono), terminals card (table with `td.ok`/`td.bad`). Buttons: `.btn`, `.btn.primary` and `.btn.sel` = accent bg + accent-ink; status `.pass/.fail/.idle` = `--good/--bad/--muted`.
5. **Playwright geometry + contrast gate (mandatory in `tests/test_site.py`).** At 1360x1000 AND a 1024x768 narrow pass, for each of EN/FR/ZH and both themes: no horizontal overflow (`scrollWidth <= clientWidth+1`) on shell, player, part and lab frames; both shell iframes auto-sized (no inner scrollbar, no h-overflow) and the part page fits `.pl-frame`; header controls (`nav.langs`, `#theme-btn`) and lab controls (`#btn-start #btn-check #btn-reset #chal-sel #chal-progress #chal-status #hover-line #term-table #cell-btns #nudge-btns`) not clipped; `#grid` canvas fully visible (width ≥ 300, ≥ 280 at 1024); WCAG contrast ≥ 4.5 (computed fg vs effective bg) on shell probes `nav.langs a.on`, `nav.langs a:not(.on)`, `#theme-btn`, `h1`, `.lead`, `.bridge`, `.card-head h2`, `.tag`, `.foot` and lab probes `.btn.primary`, `#btn-reset`, `#cell-btns .btn.sel`, `#chal-status`, `#hover-line`, `#chal-progress`, `#chal-sel`, `#term-table th`, `#term-table td.ok`, `#term-table td.bad`, `.hint`, `.legend`, `h1`, `h2`, `.lead`.
6. **UI-only rebuilds never touch TTS.** Changing shell/lab CSS/HTML regenerates `docs/` with `scripts/gen_site_shell.py` + `scripts/build_lab.py` only; audio, timings and reaction clips are reused as-is (voice caches under `build/`). Lesson pages/players are rebuilt only through the lesson-animator builders when their storyboards change.
7. **Mobile-First UI (added 2026-12-15 with lesson-animator v5.8 — binding on every lab's shell AND browser lab, EN/FR/ZH; verified at 390x844 mobile portrait with touch enabled, plus 1024x768 and 1360x1000 desktop passes).**
   - **Shell header ≤ 640px:** wraps cleanly — the title, the EN | FR | 中文 switcher (`nav.langs`) and the Light/Dark toggle (`#theme-btn`) never overflow horizontally (`scrollWidth <= clientWidth`); controls get ≥ 40px tap targets.
   - **Lab responsive stack:** `.lab-main` collapses to a clean single-column stack at ≤ 980px (`@media (max-width:980px){1fr}`), padding tightens at ≤ 640px, and every primary / nudge / action button (`.btn.primary`, `.btn`, nudge arrows) has a ≥ 44px touch target at ≤ 640px.
   - **Canvas responsiveness & touch parity:** the canvas scales fluidly (`width: 100%; height: auto`, aspect kept by JS) and all pointer math maps through `getBoundingClientRect()` (canvas CSS size vs internal resolution) — never `offsetX` assumptions. Use Pointer Events (`pointerdown`/`pointermove`/`pointerup`) for drags, with `touch-action: manipulation` on tappable controls and `touch-action: none` on the canvas where dragging is used. Every desktop hover readout has **tap-to-inspect parity**: tapping a cell/edge/pin updates the same inspect readout (`#hover-line`) as hovering does.
   - **Zero double scrollbars on phones:** framed pages (lab, player, part pages) re-emit their content height (`{ev:"height", h}`) from a ResizeObserver **and** `resize`/`orientationchange` listeners; the shell sizes each iframe to `max(420, ceil(h)+8)` px so `contentDocument.scrollHeight <= iframe.clientHeight + 2` at 390x844 too (lesson-animator v5.10.1 does this for the player/part pages).
   - **Proven mobile CSS patterns (added 2026-12-22 from the Lab03/04/06 mobile upgrade):** see `~/.vibe/skills/lesson-animator/reference/mobile-ui-reference.css` for the complete reference. Key bug classes: (a) inline `<code>` with long commands overflows — `overflow-wrap: break-word` on `.md code` (proven: 88px overflow on Lab3 shell at 390px); (b) shell header at ≤640px needs `flex-direction: column` + `position: static` (sticky eats vertical space); (c) CJK badge (中文) needs explicit `min-width: 2.6rem`; (d) lab `.tool-layout.split-wide` must stack at ≤980px (not 860px); (e) canvas needs `touch-action: manipulation` + full-bleed `width:100%` + `aspect-ratio`; (f) landscape phone (844x390) needs `(max-width:900px) and (max-height:500px)` media query; (g) shell-side iframe auto-height needs ResizeObserver on `contentDocument` + `resize` + `orientationchange` listeners (not just the framed page's postMessage); (h) `overflow-x: hidden` on `html, body` as safety net.
8. **Dark-theme semantic colors need explicit dark overrides (added 2026-12-22, proven on learn_compaction Lab 06):** a dark `:root` block that overrides only the neutral tokens (`--bg/--surface/--ink/--muted/--border/--accent…`) leaves the status/semantic colors (`--ok/--err/--warn/--signal` and their `-bg` variants, panel headings, status badges) at their light-theme values — measured contrast failures on the Lab 06 lab dark theme before fix: `.panel-head h2` 2.34:1, `.rule.ok` 3.3:1, `.rule.bad`/`.gap-badge.bad` 2.71:1, `#lab-status.fail` 1.94:1, `#lab-status.pass` 1.73:1, `.chal-hint` 2.22:1 (all ≥ 4.5 after adding dark overrides for the semantic tokens + their bg variants). The Gate 5 contrast gate must probe **state-driven** badges (pass AND fail states, ok/bad rule rows, hint cards), not only static ones — static-only probes miss this bug class.

## Standing multi-lab continuity & zero-overlap rules (added 2026-12-08 — binding on every lab of a multi-lab course)

When a course is a sequence of labs (Lab 1, Lab 2, … Lab N — e.g. `learn_legalization`), the labs are ONE
course, not independent modules. The boundaries live in one course-level map:

- **Read `tools/<x>-synthesis/CURRICULUM_MAP.md` before Stage 2 (transcript) AND again before Stage 4
  (interactive lab).** For course `learn_<x>` the map is
  `~/eda-workspace/tools/<x>-synthesis/CURRICULUM_MAP.md`
  (e.g. `learn_legalization` → `tools/legalization-synthesis/CURRICULUM_MAP.md`). Every lab build MUST read
  it before writing the transcript (Stage 2) and before building the browser lab (Stage 4); the stage
  prompts in `run_lab.sh` repeat this. The map lists, per lab: prerequisites (assumed known), the intro
  bridge, the core concepts owned exclusively by that lab, the unique interactive widget(s) it owns, and
  the handoff hook to the next lab. If the map is missing or stale for the course, Stage 2 / Stage 4 STOP
  and ask for the map to be (re)written and reviewed first — never improvise lab boundaries.

Three standing gates, checked at the Stage 2 gate, the Stage 4 gate, and re-checked at Stage 5:

- **(a) Proper Introduction.** Part 1 opens by briefly bridging from Lab N−1's takeaway and motivating why
  Lab N's new concept is needed (the exact limitation Lab N−1 left open). Use the lab's "Intro bridge" row
  in CURRICULUM_MAP.md as the opening hook — one or two sentences, then move on to the new material.
- **(b) Zero Overlap.** Never re-explain definitions, rules, or algorithms already owned by an earlier lab
  — reference them in one sentence max ("as you saw in Lab 2, …"). Never duplicate an interactive widget
  owned by another lab: every widget in the map has exactly one home lab; other labs may only reference
  it, never rebuild it. When a concept currently sits in the wrong lab, the map's audit notes say whether
  it stays as a light preview or moves to its true home lab.
- **(c) Clean Handoff.** The final part closes by motivating the exact limitation that Lab N+1 solves (the
  lab's "Handoff hook" row), so Lab N+1's Part 1 has something to bridge from. For the last lab of the
  course, close with the course-level takeaway instead.

## Model Routing (added 2026-12-22 — conservative Flash-primary / Nano-mechanical split)

**Runner per-stage models (`tools/run_lab.sh`).** Every stage session passes `--model` explicitly to `vibe`, and the runner logs the model per stage (stage header on console + a `model=` header line inside each stage log). Defaults:

| Stage | Work | Default model |
|---|---|---|
| 1 | Audit | `mistral-5-0-flash` |
| 2 | Content & goldens | `mistral-5-0-flash` |
| 3 | Script & lesson plans | `mistral-5-0-flash` |
| 4 | Browser lab | `mistral-5-0-flash` |
| 5 | Trilingual site | `mistral-5-0-flash` |
| 5b | Animated lessons (per part) | `mistral-5-0-flash` |
| 6 | Final check reruns, template docs, commit/push prep | `mistral-5-0-nano` |

- Override one stage with env vars `MODEL_S1` … `MODEL_S5`, `MODEL_S5B`, `MODEL_S6` (e.g. `MODEL_S6=mistral-5-0-flash ./run_lab.sh …`).
- `--all-flash` forces `mistral-5-0-flash` on every stage (wins over the env vars).
- `~/.vibe/config.toml` defines the aliases explicitly (zero alias/fallback warnings): `mistral-5-0-flash` (thinking `max`, the default `active_model`), `mistral-5-0-nano` (thinking `low`), and the optional lower-thinking `mistral-5-0-flash-fast` (same Flash model, thinking `low`).

**Stage 5 / 5b delegation rule.** The Stage 5 and 5b sessions run on Flash and keep ALL storyboard, checkpoint, code, build and debugging work on Flash. They delegate ONLY purely mechanical work to the **lab-localizer** subagent (`mistral-5-0-flash-fast` — same Flash model, thinking `low`; switched from `mistral-5-0-nano` on 2026-12-24 after learn_drc Lab 06, where Nano localization output needed 38+ Flash repair edits across five parts): FR/ZH narration translation and same-shape UI string localization. The Flash session integrates and verifies the localized output itself (`check_sentences.py` EN=FR=ZH, `check_lesson.py` 0 errors / 0 warnings on all three languages).

**Subagent delegation.** Delegate the heavy gate work to the dedicated subagents (configs in `~/.vibe/agents/`) instead of running those gates in this session:
- **lab-engineer** (`mistral-5-0-flash`): Gate 0 (Phase-1 audit), Gate 1 (canonical engine / 0-DELTA parity), Gate 2 (interactive browser lab), and Gate 5 (Playwright / parity debugging).
- **lab-localizer** (`mistral-5-0-flash-fast`, thinking `low` — config `~/.vibe/agents/lab-localizer.toml`; was `mistral-5-0-nano` until 2026-12-24, see the delegation rule above): purely mechanical localization work — FR/ZH translation, UI strings, reaction transcripts — delegated from the Flash stage sessions per the rule above (Stage 6 docs still run on `mistral-5-0-nano` directly). Note: `~/.vibe/agents/` is NOT inside the skills git repo, so the toml model change itself is unversioned — this SKILL.md section is the versioned record of it.

## Standing DRC-course (pattern-scene) lab rules (added 2026-12-24 after learn_drc Lab 06 — binding on DRC-style courses using the `pattern` scene)

1. **Claims cap (measured rule).** A `markers` claim must never exceed the number of markers the engine implies from the data. Measured on learn_drc Lab 06 (lesson-animator v5.11.0): `{"markers": 3}` failed with `claim failed: {"markers":3} -> {"markers":2}` because data without the enclosure opt-in implies width+space only. Since lesson-animator **v5.12.0**, enclosure markers/measurements and marker `rule_id` are supported (opt-in via `"enclosure": true` or enclosure entries in the data) — use them instead of overlay workarounds; on pre-5.12.0 engines keep the count golden, enclosure violations and rule_ids in overlay text + the lab UI marker table.
2. **Float-parity closing policy.** When Gate 0 finds the float DELTA class (JS raw floats vs Python `int()` truncation, verdicts identical), close it by policy, not by hoping: pin the checker to integer coordinates and reject non-integer input up front (learn_drc Lab 06 checker rule 8), and pin `--vs-node` probes to the integer scope. Record the policy in UPGRADE_NOTES.md.
3. **Curriculum-map authoring rule.** Every numeric/behavioral claim in a course `CURRICULUM_MAP.md` must be marked verified (with its measurement) or must-measure; unverified suggestions get disproved by stage sessions mid-run (learn_drc Lab 06: the map's `{"markers": 3}` scene-fit suggestion and a self-contradictory boolean-pitfall ban row were both flagged by stages). Contradictory rows (ban list vs owned-concepts list) must be resolved in the map, never left for stages to interpret.
4. **Clone-boundary-aware lab rebuilds.** The runner's `check_clone_boundaries` gate forbids edits outside the module + tool dirs, so `platform/assets/` shared chrome is read-only: rebuilds must be self-contained under `platform/tools/<tool>/` (own chrome, strings module, tests; read-only imports OK) and must not inherit shared action bars that leak N+1 widgets; enforce the N+1 ban with an exact button-label scan test (learn_drc Lab 06 Stage 4 pattern).
5. **"Dark Silicon CAD" shared design system + headline safe-zone (added 2026-12-27 with lesson-animator v5.13.0 — binding on every pattern-scene/DRC lab).** One palette shared by the animated lessons AND the interactive lab, declared as `--ds-*` CSS tokens on `:root` + `html[data-theme="dark"]` (deep silicon-slate board `--ds-board` `#0d1117` dark / `#f6f8fb` drafting-paper light, 1-unit grid `--ds-grid`, cyan M1 `--ds-m1`, diagonally hatched coral M2 `--ds-m2`, amber-gold VIA crosshair `--ds-via`, crimson violation pills `--ds-violation`). The lesson engine re-skins the pattern scene automatically on rebuild (CSS overrides the JS hex attributes); the lab declares the same tokens in its own stylesheet and reads them via `getComputedStyle` for its canvas renderer. **Headline safe-zone:** the engine clamps the camera every frame (`scene.clampCamera`) so no figure intersects the measured headline rect, and auto-fits over-tall titles — `check_lesson.py` §3b asserts zero headline/subtitle-vs-figure intersection across keyframes and MUST be observed failing on a pre-fix build before its passes are trusted (gate-validation rule). Reference build: `eda-drc-module-lab6/` (lessons + `lab-src/`). **Currency (v5.13.1, 2026-12-27):** the camera ease is now critically damped (`cx.easeCam` smootherstep — the v5.13.0 easeOutBack spring overshot and bounced), the safe-zone clamp offset glides during playback with a §3b-safe override (seeks/scrubs snap), the audio seek/scrub stutter is fixed (scrub pauses + visuals-only drag, one commit seek, `seekToken`/`au.seeking` guards), and `check_lesson.py` **§6** (instrumented real-mouse seek/scrub regression gate) MUST also be observed failing on a pre-fix build before its passes are trusted.

## Stage 4/5/6 template defaults (added 2026-12-29 — every freshly scaffolded repo inherits these BY DEFAULT, not via post-hoc patches)

When `run_lab.sh` Stage 5 scaffolds a new site repo from the template, and Stage 4 builds the browser lab, the following are DEFAULTS baked into the scaffold and the stage prompts — never post-hoc patches applied after a gate fails:

| Default | Where it lives | Enforced by |
|---|---|---|
| **Canonical `shell-tokens.css`** declared VERBATIM on every outer surface (Home shell, `engine/player.html`, `engine/lesson.css`, lab stylesheet) — dark + light, WCAG ≥ 4.5:1 | `lesson-animator/reference/shell-tokens.css` copied into `site_src/page.css` + lab CSS at scaffold time | `check_theme_parity.py` (hard check (c)) |
| **Bidirectional top nav** on all 3 surfaces (Home ↔ Animated Lessons ↔ Interactive Lab) + EN/FR/ZH switcher + synced theme toggle on every surface | Scaffold `site_src/index.html.tmpl` + `build_player.py --next-url` + lab chrome header | `check_bidirectional_nav.py` (hard check (a)) |
| **Vendored `lab-src/`** — lab source of truth lives in the site repo, build script prefers it over the clone | `lab-src/` in the site repo from Stage 4 | Stage 4 gate + `test_lab_site.py` static strings check |
| **Step 1 auto-loaded & populated** (`0/N` cleared on load, board populated, no placeholder) | Lab UX v2 item 3 + hard check (b) | `check_lab_initial_state.py` (hard check (b)) |
| **≤ 5 progressive video-aligned challenges + Sandbox** | Lab UX v2 items 2–4 | Stage 4 gate + `test_lab_site.py` |
| **Numbered Spotlight Tutorial** (first-visit auto-open, Skip/Esc, persistent Redo button, `localStorage["<lab>-tour-done"]`) | `auto-lab/reference/spotlight-tour.js` copied into `lab-src/` at Stage 4 | `check_spotlight_tutorial.py` (hard check (d)) |
| **Smart Contextual Action Hints** (`#context-hint`, error recovery + next-step cues only when logical, audit kill-switch `localStorage["spotlight-tour-disabled"]`) | Lab UX v2 item 10, same reference module | `check_spotlight_tutorial.py` (hard check (d)) |
| **Step 1 Guided Walkthrough + "Redo without guide"** (numbered `1/K..K/K` resolution guide for the lab's own Problem 1, "Guide me (Step 1)" entry on Step 1, final-card + persistent redo that resets the starter board and clears the solved badge, pass-through backdrop, audit kill-switch) | `auto-lab/reference/step1-walkthrough.js` copied into `lab-src/` at Stage 4 (Lab UX v2 item 11) | `check_spotlight_tutorial.py` scenario F (hard check (d)) |
| **v5.11.0 shell plumbing** (iframe allow chain, pseudo-fs relay, landscape theater) | `patch_shell_v5110.py` run at scaffold time + template sources | `viewport_audit.py` (hard gate after 5b + at Stage 6) |
| **All hard gates wired into `tools/test_site.py` / `tools/test_lab_site.py`** at scaffold time | Stage 5 prompt instructs wiring; Stage 5/6 gates re-run them directly | See "Hard-gate wiring" below |

**Hard-gate wiring (added 2026-12-29 — every gate below runs in the DEFAULT Stage 5/6 path, not optionally):**

| Gate script | Stage 5 gate | Stage 5b gate | Stage 6 gate | Also wired into |
|---|---|---|---|---|
| `check_lesson.py` (incl. §3b overlap, §6 seek/audio, §7 horizontal drift) | — | EN+FR+ZH per part | All languages, all parts | `tools/test_site.py` |
| `check_bidirectional_nav.py` | ✅ direct run | — | ✅ direct run | `tools/test_site.py` |
| `check_lab_initial_state.py` | ✅ direct run | — | ✅ direct run | `tools/test_site.py` |
| `check_theme_parity.py` | ✅ direct run | — | ✅ direct run | `tools/test_site.py` |
| `check_spotlight_tutorial.py` (tutorial + contextual hints) | ✅ direct run | — | ✅ direct run | `tools/test_site.py` |
| `check_section_parity.py` | ✅ direct run | — | ✅ direct run | `tools/test_site.py` |
| `viewport_audit.py` | — | ✅ after part loop | ✅ direct run | — |
| `test_last_question.py` (or `_parallel.py`) | — | — | ✅ direct run | — |
| `tests/test_core_parity.py` | — | — | ✅ direct run | Stage 1/2 gates |

The Stage 5 and Stage 6 gates in `run_lab.sh` run every ✅ script DIRECTLY (not relying on the stage session having wired them into `test_site.py`). The stage prompts ALSO instruct the session to wire them into `tools/test_site.py` so they run as part of the repo's own suite on every future rebuild.

## Mandatory pipeline gates (added 2026-12-15 — every standard below is proven in the workspace reference builds `eda-legalization-course/`, `eda-global-routing-lesson06/`, `eda-detailed-routing-lesson03/`; they are binding defaults for every lab of every course, enforced at the stage gates of `run_lab.sh`)

### Gate 0 — Phase-1 Audit (read-only first step; proceeds automatically into Gates 1–6 unless 'audit only' is requested)
1. **Curriculum boundaries.** Map the lab against the course-level `CURRICULUM_MAP.md`: its Intro bridge,
   the concepts it owns exclusively, its owned widgets, its Handoff hook — and verify **no leaked buttons,
   widgets or concepts from Lab N+1+** appear in Lab N's narration, lesson scenes or lab UI (proven case:
   Lesson 03 pin-access must not expose Lee/A\*/rip-up buttons owned by Lessons 04–11).
2. **JS vs Python parity probes on the canonical JSON.** Dump both cores on the canonical instance JSON and
   diff them BEFORE building, to catch rounding / tie-break / capacity-policy / neighbor-order divergence
   early (proven cases: `Math.round` half-up vs Python `round()` half-even on .5 coordinates; hardcoded
   browser `TRACK_CAPACITY = 2` vs the JSON's `cap = 1`; A\* open-list sorted by `f` only vs `(f, g, x, y)`).
3. **Interactive-challenge anti-gaming audit.** Try to pass every challenge with zero genuine edits
   (load / Start / Check / Reset sequences) and fix any auto-pass (proven cases: upstream
   `maze-gcell-route.js` auto-passed 5/8 because `setup` routed for the user and `check` mutated state;
   upstream pin-access passed 8/8 with zero edits).
This gate is **read-only**: it writes nothing to any course repo or site repo — it reports findings and
logs them (e.g. into the lab's `HOW_IT_WAS_MADE.md` section 2). **Full-Auto by default:** after Gate 0 the
pipeline proceeds automatically into Gates 1–6 with no approval pause. **Only pause after Gate 0 if the
user explicitly writes `audit only` or `wait for approval`** — in that case stop and report the findings
and wait.

### Gate 1 — Canonical Engine & 0-DELTA Parity
- **Single source of truth = the canonical JSON instance** (`shared/instances.json`, `shared/tiny_*.json`):
  capacity, cell sizes, blockages, seeds all read from it. No hardcoded capacity/constant drift between
  the browser engine and the Python checker (the `TRACK_CAPACITY = 2`-in-JS vs `cap = 1`-in-JSON bug class).
- **Exact rounding/tie-break parity** between the JS core and the Python twin: round-**half-even**
  (Python `round()`) for coordinate snapping (`snapX(2.5) = 2`, `snapX(3.5) = 4`), floor for midpoints
  (Z-route midpoint, star center = bbox `(min+max)//2`), A\* open list ordered by `(f, g, x, y)`, fixed
  neighbor orders (BFS `+i, −i, +j, −j`; nudge `(1,0), (−1,0), (0,1), (0,−1)` first-free), first-max tie rule
  for rip-up.
- **`tests/test_core_parity.py`** runs `node tests/*dump*.mjs` vs `python3 tests/*dump*.py` and asserts
  **0 DELTA** (deep diff) on every probe — terminals, rounding probes, nudge order, clamp bounds, paths with
  exact shapes, router goldens (overflow + usage), rip-up before/after, goldens recomputed at module load.
  Exit 0 = 0 DELTA; any DELTA fails the stage.

### Gate 2 — Interactive Browser Lab
- **Interaction shell = "Interactive Lab UX v2"** (standing section above, binding since 2026-12-27):
  direct canvas manipulation, ≤ 5 video-aligned challenges on a clickable step bar, minimal chrome,
  Sandbox-tucked presets/reveal — reference build `eda-drc-module-lab6/lab-src/`.
- **Strict current-lab scope only**: no buttons, readouts or scenes owned by another lab, in any language.
- **Pure read-only `Check()` behind a `userActed` gate**: `check()` is a pure verifier
  (`{ok, missing[], expected, actual, offender}`) that never mutates state and never computes the answer
  itself; `userActed` is set **only** by real DOM actions (canvas moves, button clicks) — never by
  `setup`, `start` or `reset`. **0/N challenges may pass on load, on Start, or on Reset** (asserted in
  `tests/test_site.py`).
- **Live hover/inspect readout** (e.g. raw pin → rounded+clamped candidate → blocked? → final access
  point; per-edge `usage/capacity` labels).
- **Expected-vs-actual failure hints** naming exactly what is still missing, plus **visual highlighting**
  (red ring on the offending cell/edge).
- **Mobile-first canvas & touch parity (added 2026-12-15, with the v5.8 mobile gates)**: the lab must be
  fully usable at **390x844 portrait with touch enabled**: fluid `width:100%` canvas with
  `getBoundingClientRect()`-based coordinate mapping; Pointer Events (`pointerdown`/`pointermove`) for
  dragging with `touch-action: none` on the drag surface (`manipulation` elsewhere); **tap-to-inspect
  parity** — every desktop hover readout must also update on tap; primary/nudge/action buttons ≥ 44px;
  single-column stack ≤ 980px, tightened padding ≤ 640px; the lab iframe re-emits `{ev:"height", h}` via
  ResizeObserver + resize listeners so the phone shows zero double scrollbars. All of it asserted by the
  Gate 5 mobile Playwright suite.

### Gate 3 — Animated Lesson (lesson-animator v5.14.0)
- **Part-1 auto-load** in the all-parts player on the first visit; **auto-hidden SA widgets** (v5.5) when the
  lesson has no simulated-annealing run; **Light/Dark sync** via `localStorage["site-theme"]` (storage event
  into the player, part pages and lab iframes).
- **Responsive lesson player (v5.8 mobile reflow; v5.10.1 adds the desktop 2-row transport)**: control bar reflows at ≤ 640px into a 2-row layout (full-width
  scrub bar with a 24px thumb on top, ≥ 40px controls below, compact wrapping volume slider with mute +
  GainNode boost intact); stage/subtitles/Pause & Predict cards scale fluidly to 390px with full-width ≥ 44px
  option buttons and internal scroll fallback; `{ev:"height", h}` re-emits on ResizeObserver **and**
  resize/orientationchange in both part pages and the player shell (zero double scrollbars on phones).
- **Questions ON/OFF toggle** persisted in `localStorage["lesson-questions"]`: OFF skips all checkpoint
  pauses (and re-arms them when switched back ON) and aborts an open card mid-reaction.
- **Logarithmic volume + Web Audio GainNode boost (0–150)** persisted in `localStorage["lesson-volume"]` /
  `["lesson-muted"]`: `MediaElementAudioSourceNode → GainNode → DynamicsCompressorNode` limiter;
  0/muted ⇒ gain 0, 1..100 ⇒ −40..0 dB (50 ⇒ ≈0.10), 100..150 ⇒ 0..+8 dB boost (150 ⇒ ≈2.5×).
- **Adaptive per-option voiced reactions + canvas micro-animations** on every checkpoint option
  (`reaction.audio.{en,fr,zh}` played on a second Audio element routed through the SAME GainNode while the
  main audio stays paused; `cx.react(anim, {correct, qi})` micro-animation on its own rAF; auto-resume after
  the clip + 0.6 s beat, else 2.5 s) — with **zero `**`/`!!`/`##` spoiler markup** in option labels.
- **`ffmpeg -movflags faststart` on every audio clip** (main tracks AND reaction clips) so they seek over
  HTTP range requests.

### Gate 4 — Trilingual Pipeline (EN + FR + ZH)
- **`docs/{,fr/,zh/}` shells** with an **EN | FR | 中文** switcher that rewrites the URL's language segment to
  the same page/lab and **preserves the Light/Dark theme** (`localStorage["site-theme"]`, synced live into
  every iframe via the `storage` event).
- **Full browser-lab STRINGS translation** (`STRINGS = {en, fr, zh}` in the lab source, page language
  injected as `<html data-lang>`): every heading, button, challenge, hint and failure message — while the
  **0/N anti-gaming invariant holds in all three languages**.
- **Edge TTS** at `--rate=-4%` with **word-exact WordBoundary timings**, **resumable per-sentence cache** in
  `build/voice/{en,fr,zh}/`, voices **en-US-AndrewMultilingualNeural / fr-FR-HenriNeural /
  zh-CN-YunxiNeural** — for the main tracks AND every reaction clip.
- **CJK anchor matching** (normalization keeps Han characters; zh anchors resolve exactly like Latin ones),
  equal sentence counts per slide across languages, and **cross-language subtitles + a voice/language
  switcher** in the player.

### Gate 5 — Verification
- `check_lesson.py` on **every built lesson page in every language**: **0 errors, 0 warnings**.
- `tests/test_core_parity.py`: **0 DELTA** between Node and Python.
- **Last-question regression gate (added 2026-12-21 after the "last question jumps to the next video"
  bug — MANDATORY, run via `python3 ~/.vibe/skills/auto-lab/scripts/test_last_question.py <repo>`)**:
  on a **non-final part (Part 1)** of the all-parts player, trigger the part's **LAST Pause & Predict
  question**, validate an answer on **both the wrong AND the right branch**, and assert: **(a)** the
  URL/active part does **NOT** jump to the next part during validation or reaction playback — no
  navigation before the lesson's genuine `ended`; **(b)** the next-part countdown is never armed before
  genuine `ended` (a mid-card timer must never navigate); **(c)** the adaptive reaction clip (when the
  option carries one) plays to ~its full duration and completes before the main audio resumes;
  **(d)** the main audio resumes and plays the remaining tail without overshooting EOF or restarting
  from 0; **(e)** the designed auto-advance still fires **after** genuine `ended` (+ DELAY). Exit 0 =
  pass, 1 = fail, 2 = not applicable. The gate serves the site **with HTTP Range support** (plain
  `http.server` lacks Range → Chromium reports `seekable=[0,0]` and no seek lands). Run it per
  language (`--prefix fr/`, `--prefix zh/`) and with `--mobile` (390x844 touch) where the lab ships
  those — or all four CONCURRENTLY on distinct ports via
  `auto-lab/scripts/test_last_question_parallel.py <repo>` (added 2026-12-22; per-run logs in
  `/tmp/lastq_<repo>_<lang>.log`); root cause + fix live in lesson-animator ≥ **v5.9.1** (`engine/player.html` never arms on
  `answered`; `engine/lesson-engine.js` `play(fromTimer)` guard). Older built repos are patched with
  `tools/patch_last_question.py` (zero TTS).
- Playwright Chromium `tests/test_site.py`: **0 console/page errors**; theme + language sync across
  shell/player/lesson/lab iframes; **wrong AND right adaptive reactions** (main paused, localized reaction
  clip plays, micro-animation fires, auto-resume); **Questions OFF skips checkpoints and aborts mid-reaction**;
  **GainNode curve** (mute ⇒ 0, 50 ⇒ <0.25, 150 ⇒ >2.0, persisted); **0/N anti-gaming** on load/Start/Reset
  plus real-action passes — in all three languages.
- **GitHub Pages subpath + language-switcher click gate (added 2026-12-15 after the Lesson 03 in-player
  voice-switcher 404 — MANDATORY in `tests/test_site.py`)**: serve `docs/` under a simulated project subpath
  (e.g. `http://127.0.0.1:<port>/<repo-name>/`) and click **EVERY** language switcher — the top shell
  `nav.langs` **and** the in-player `.pl-links a[data-lang]` voice switcher (whose `data-base`/`href` are
  rewritten per part) — across **EN → FR → ZH → EN**, asserting every navigation lands **HTTP 200 under the
  subpath**, with **zero 404/5xx responses, zero failed requests (ignoring benign `net::ERR_ABORTED` media
  aborts on navigation) and zero console/page errors**. Also assert statically that no switcher `href`/`data-base`
  ever starts with `/` or contains `://`: root-absolute links 404 on GitHub Pages project sites.
  `lesson-animator` ≥ 5.8.1 guarantees this at build time (`build_player.py` re-emits every `--other` URL as a
  strict relative path from the player page, e.g. `docs/lessons/` → `../fr/lessons/index.html`,
  `docs/fr/lessons/` → `../../lessons/index.html`).
- **Trilingual section-parity gate (added 2026-12-24 after learn_drc Lab 06 shipped a ZH shell without the Track A / quiz sections):** `python3 ~/.vibe/skills/auto-lab/scripts/check_section_parity.py <site>/docs` must pass — the EN, FR and ZH shells must carry matching major sections (including Track A / implement and the quiz whenever EN has them). Wire it into `tools/test_site.py` per `lab-upgrade/reference/site-template.md`. Validated to FAIL on the known-bad build first (eda-drc-module-lab6 `docs/zh/` before its Track A/quiz patch) per the gate-validation rule.
- **UI geometry gate** (see "Standing unified UI layout rules" above): 1360x1000 + 1024x768 narrow passes, EN/FR/ZH,
  Light+Dark — no horizontal overflow, iframes auto-sized from height postMessages (no double scrollbars), no clipped
  controls, canvas visible, WCAG contrast ≥ 4.5 on all probed badges/buttons/readouts.
- **Mobile viewport suite (added 2026-12-15 — MANDATORY in `tests/test_site.py`)**: a Playwright pass at
  **390x844, `hasTouch: true`** (mobile portrait), for each of EN/FR/ZH and both Light+Dark themes, asserting:
  - **zero horizontal overflow** (`document.documentElement.scrollWidth <= clientWidth`) on the shell, the
    player, the lesson part page and the lab;
  - **zero double scrollbars** — every auto-sized iframe (shell's `#lessons-frame` / `#lab-frame`, the player's
    `.pl-frame`) matches its content height (`contentDocument.scrollHeight <= iframe.clientHeight + 2` after the
    `{ev:"height", h}` messages, including after an orientation/resize re-emit);
  - the **Pause & Predict checkpoint card and every option button sit fully inside the viewport and are
    tappable** (`boundingBox` within the 390x844 viewport, `touchscreen.tap()` hits them, ≥ 44px tall, no clipping);
  - the **lab canvas scales inside the viewport** (fluid width ≤ clientWidth) and **tap/pointer events work**:
    a `touchscreen.tap()` / `pointerdown` on a cell or edge updates the inspect readout (`#hover-line`) exactly
    like the desktop hover, and a valid drag/tap triggers a real move that the checker can score.
- **Landscape phone pass (added 2026-12-22 — MANDATORY alongside the 390x844 portrait pass)**: the same
  assertions at **844x390, `hasTouch: true`** (mobile landscape), for each of EN/FR/ZH and both themes.
  Catches landscape-specific bugs: sticky headers eating the short viewport, canvases overflowing the
  reduced height, control bars wrapping awkwardly. Use `(max-width:900px) and (max-height:500px)` media
  queries for landscape-specific fixes (see `lesson-animator/reference/mobile-ui-reference.css`).
- **Visual viewport audit (added 2026-12-22 — RECOMMENDED before and after any UI change)**: capture
  Playwright screenshots at 390x844 + 844x390 + 1280x800, Light+Dark, EN/FR/ZH, of (a) shell home, (b) lesson player,
  (c) interactive lab — and visually inspect for cramped headers, tiny canvases, clipped overlays, CJK
  badge overflow, and nested scrollbars. The audit script is
  `~/.vibe/skills/auto-lab/scripts/viewport_audit.py` (renamed from `mobile_audit.py` 2026-12-22 — the old
  name caused a blind spot: a desktop-only regression shipped because nobody ran a "mobile" audit for a
  desktop change; `mobile_audit.py` remains as a thin alias; `--lessons-only` skips shell/lab surfaces for
  engine-only rollouts). Probe: `document.documentElement.scrollWidth - clientWidth` must be 0 on every surface.
- **Gate validation rule (added 2026-12-22 — binding on every new automated gate)**: a new gate MUST first
  be run against a known-failing (pre-fix) build and observed to FAIL before its passes are trusted.
  Proven practice from the v5.10.1 desktop transport gate: it failed on v5.10.0 builds (scrub 3.4% of
  player, time 60px/3 lines, opts wrapped) before passing on v5.10.1. A gate never observed failing is
  unproven.
- **Inside-iframe player assertions (added 2026-12-22 with lesson-animator v5.10.0 — MANDATORY at 390x844
  portrait for every lab shipping animated lessons)**: `viewport_audit.py` now drills into the lesson part
  iframe and asserts: **(a)** stage width ≥ 85% of the 390px viewport (fails if nested
  shell→player→part padding/borders shrink the video — proven bug: stage was ~50–76% before v5.10.0
  full-bleed fix); **(b)** every visible `button`/`select`/`input`/`\.seg`/`\.volbox`/`\.subsel`/`\.fsbtn`
  inside the iframe has `rect.right <= iframeWidth + 1` and `rect.left >= -1` (fails on right-edge
  clipping — proven bug: speed buttons, subtitles select and volume were cut off before the v5.10.0
  compact 2-row control bar); **(c)** a `.fsbtn` fullscreen button exists (v5.10.0+); **(d)** a fresh
  390x844 screenshot is saved for visual inspection. Exit 0 = all pass, 1 = any failure.
- **Desktop transport regression assertions (added 2026-12-22 with lesson-animator v5.10.1 — MANDATORY at
  1280x800 for every lab shipping animated lessons)**: `viewport_audit.py` runs a desktop pass (light theme, per
  EN/FR/ZH, via BOTH the player page — part iframe ~1000px — and the shell page — part iframe ~948px, the path
  where the regression was observed) and asserts inside the lesson part iframe: **(a)** `.scrub` width ≥ 70% of
  the `.player` width (v5.10.0 bug: crushed to ~30–48px ≈ 5% because the grid's auto columns — seg + opts —
  took everything); **(b)** `.time` renders on a single line (height ≤ 28px; v5.10.0 bug: 40px / 3 vertical
  lines); **(c)** every Row-2 control (play, time, seg, opts buttons, fsbtn) aligns on a single row (vertical
  centers within 4px) AND in left-to-right order play < time < seg < opts < fsbtn (catches visual misordering
  that geometry-only checks miss), `.opts` children share one row (no "Sounds" stray wrap), `.scrub` sits on its own row
  above, and zero right-edge clipping vs the transport content box; **(d)** fresh element-level 1280x800
  screenshots of `.player` and `.transport` are saved for visual inspection alongside the 390x844 mobile one. The fix lives in
  lesson-animator ≥ **v5.10.1** (`engine/lesson.css`: desktop >640px is a 2-row flex layout — full-width
  `.scrub` row 1, single-line row 2 with `flex-shrink: 0` controls and a `flex-wrap: wrap` anti-clipping
  safety valve; ≤640px mobile cascade bit-for-bit unchanged).
- **Hybrid Adaptive Mobile Video assertions (added 2026-12-22 with lesson-animator v5.11.0 — MANDATORY for
  every lab shipping animated lessons; validated to FAIL on pre-v5.11.0 builds first — 24/24 new assertions
  failed on a v5.10.1 build)**: `viewport_audit.py` runs three new gate groups per language:
  **(a) iframe allow chain** — the shell `.lesson-player` iframe AND the player `.pl-frame` iframe carry
  `allowfullscreen` and `allow="…fullscreen…"` (native Fullscreen API inside nested iframes requires the
  whole allow chain; shell repos apply the canonical patch
  `python3 ~/.vibe/skills/auto-lab/scripts/patch_shell_v5110.py <site-repo>` (idempotent, handles both shell
  lineages — tmpl-sizeFrame and inline-script — and updates `build_site.py` + `site_src/index.html.tmpl` +
  `site_src/page.css` + `tools/test_site.py`) and re-run `build_site.py`); **(b) phone landscape (844x390) theater audit** inside the part iframe, via
  the player page AND the shell page — the part iframe viewport is viewport-locked (≤ 390px phone height
  + 2; pre-v5.11.0 it is content-sized ~1000px+ so the stage overflows the screen), the stage keeps a
  readable 16:9 ratio and is ≥ 150px tall, stage + captions + transport all fit inside the part viewport
  (zero vertical clipping), captions never overlap the transport, zero horizontal overflow, zero clipped
  controls, fresh 844x390 screenshots; **(c) pseudo-fullscreen fallback test** at 390x844 via the shell
  page — `requestFullscreen`/`webkitRequestFullscreen` stubbed to REJECT (iPhone Safari simulation), then
  clicking `.fsbtn` must activate `html.pseudo-fs` on the part page, relay through the player
  (`.pl-frame` position:fixed) up to the shell (`.lesson-player` position:fixed + body scroll locked),
  show the localized rotate hint in portrait, and a second click must cleanly restore every level. The
  fix lives in lesson-animator ≥ **v5.11.0** (`engine/lesson-engine.js` hybrid fsbtn handler + wake lock,
  `engine/player.html` relay + theater CSS, `engine/lesson.css` pseudo-fs + theater blocks appended at
  the end of the file — desktop >640px and portrait ≤640px cascades untouched).
- **v5.11.0 shell plumbing is a scaffold default, not an afterthought (added 2026-12-24 — root-cause fix after
  learn_drc Lab 06 shipped a shell without it and failed 9/189 viewport_audit assertions)**: every site scaffolded
  from the Stage 5 template (`eda-placement-module-lab7`, patched in its sources on 2026-12-24) inherits the
  plumbing — iframe `allow="autoplay; fullscreen; screen-wake-lock"` + `allowfullscreen`, the
  `{type:"lesson-pseudo-fs"}` postMessage relay listener on the shell page, the guarded height auto-sizer, and the
  page.css pseudo-fs + landscape-theater block. Older sites get it with
  `python3 ~/.vibe/skills/auto-lab/scripts/patch_shell_v5110.py <site-repo>` + rebuild (zero TTS). Enforcement:
  `viewport_audit.py <site>` is a **hard gate in `tools/run_lab.sh`** — after the Stage 5b part loop (full-part
  runs) and again at Stage 6 before hand-off; a site with viewport/fullscreen regressions cannot pass the
  pipeline. The canonical copy-paste snippet lives in `lesson-animator/reference/site-integration.md` (last
  section) and the scaffolding rule in `lab-upgrade/reference/site-template.md` (Lessons-only → Add).
- **Provenance deliverable — root `HOW_IT_WAS_MADE.md` (MANDATORY in every lab repo built by auto-lab, at the repo
  root alongside `README.md` and `WHAT_CHANGED.md`; Gate 5 fails if it is missing).** Written during Stage 6 —
  assemble the skeleton with `auto-lab/scripts/write_provenance.py --site <site> --notes <notes> --clone <clone>`
  (added 2026-12-24 after learn_drc Lab 06, where no stage owned the doc and the orchestrator had to write it
  at publish time), then complete every TODO placeholder; the runner's Stage 6 prompt and gate enforce its
  presence — and verified at this gate, it must contain exactly these five sections:
  1. **Skill & Engine Provenance** — the `~/.vibe/skills/` git commit hash, the auto-lab gate version, and the
     lesson-animator version used for the build (e.g. `git -C ~/.vibe/skills rev-parse HEAD`, lesson-animator
     `VERSION` from `scripts/build_lesson.py`).
  2. **Phase-1 Audit Findings** — curriculum boundaries enforced (N−1 bridge, N ownership, N+1 ban), upstream
     JS-vs-Python parity bugs caught at Gate 0, and anti-gaming loopholes found and fixed.
  3. **Build Pipeline** — the exact scripts/commands used for the canonical core, the interactive lab, the
     trilingual shells, the Edge TTS voices/timings, and the lesson pages.
  4. **Verification Evidence** — the exact test commands and the recorded pass counts for `check_lesson.py`,
     `tests/test_core_parity.py`, and the Playwright `tests/test_site.py`.
  5. **Skill Feedback Loop (Step 7)** — what bug or pattern from this lab was folded back into
     `~/.vibe/skills/`, with the resulting commit hash.

- **Stage 5/6 hard checks — bidirectional nav, non-empty initial lab state, theme parity + spotlight
  tutorial (added 2026-12-28/29 after the learn_lvs Lab 07 post-publish audits; binding on every lab
  site).** Four reusable gate scripts live in `auto-lab/scripts/` and MUST be wired into the site's
  `tools/test_site.py` (and re-run at Stage 6 before hand-off):
  - **(a) `check_bidirectional_nav.py <site>`** — on EVERY language (EN/FR/ZH), the three surfaces —
    Home (`docs/<lang>/index.html`), the Animated Lessons player (`docs/<lang>/lessons/index.html`) and
    the Interactive Lab (`docs/<lang>/tools/<tool>/index.html`) — must link to EACH OTHER with plain
    `<a href>` links that resolve (static mode: target file exists under `docs/`; `--base URL` mode:
    live HTTP 200), must expose the EN/FR/ZH language switcher (links to the same surface in the other
    two languages) and a theme toggle (a control writing `localStorage["site-theme"]`), and no switcher
    link may be root-absolute or external (GitHub Pages subpath rule). Proven bug class: the Lab 07
    player shipped with no lab link in its top bar and the lab chrome linked lessons only via a
    `home#lessons` anchor — players must carry the `--next-url` lab link in the TOP BAR
    (lesson-animator `build_player.py` emits it there since 2026-12-28) and lab chrome must link the
    player directly (`../../lessons/index.html`), not via a home-page anchor.
  - **(b) `check_lab_initial_state.py --base URL --tool <tool>`** (Playwright, serve docs first) — on
    initial load, BEFORE any click: a step is active (UX v2 Step 1 auto-loads), the primary board
    renders POPULATED (cards/shapes present, no "pick a challenge step first" placeholder), and the
    progress still shows 0/N cleared (auto-load must never auto-pass). Selectors are CLI-overridable;
    wire the lab's own selectors in `tools/test_site.py`. Proven bug class: Lab 07 shipped with
    `challengeId: null` on load — an empty board until the learner clicked a step.
  - **(c) `check_theme_parity.py --base URL --tool <tool>`** (Playwright, serve docs first) — for every
    language and BOTH themes (`localStorage["site-theme"]` forced via init script), loads Home, the
    Lessons Player and the Interactive Lab and reads the computed effective body background, primary
    card surface and text color: FAILs when any surface diverges (per-channel RGB delta > 4) or any
    text-vs-background / text-vs-card contrast drops below WCAG 4.5:1. Enforces the canonical shell
    palette (standing unified UI layout rules item 1, `lesson-animator/reference/shell-tokens.css`).
    Gate-validation rule applies: observed FAILING on the pre-fix learn_lvs Lab 07 build (light bg
    delta 9, dark bg delta 14, dark card delta 20) before passing after the palette unification.
    NOTE: lesson PART pages inline their CSS at build time — the canonical palette reaches them via
    `engine/lesson.css` on the NEXT part build; UI-only rebuilds must never regenerate part pages
    (ZERO-TTS rule), so already-built parts keep their embedded styles by design.
  - **(d) `check_spotlight_tutorial.py --base URL --tool <tool> --storage-key <lab>-tour-done
    --steps N --fail-step <step> [--guide-steps K --guide-storage-key <lab>-guide-done]`**
    (Playwright, serve docs first) — verifies the UX v2 items 9–11 contract on every language.
    Tour + hints (items 9–10): first-visit auto-open; the numbered counter walking 1/N..N/N with the
    focus ring visible on each target; Next/Done walk; Done, Skip and Esc all dismiss AND persist
    `localStorage[<storage-key>]="done"` (reload does not re-open); the persistent redo button
    re-opens at step 1; mobile 390x844 `hasTouch` (popover fully inside the viewport, zero horizontal
    overflow, tap Next advances); the auto-loaded Step 1 stays active with a populated board and 0/N
    cleared under the dismissed tour; and the contextual-hint region stays hidden on load and after
    trivial actions (theme toggle) but appears with real diagnostic text after a failed primary
    action on `--fail-step`. Walkthrough (item 11, scenario F; `--no-guide` opts out): the "Guide me
    (Step 1)" entry opens the guide at `1/K`; Next walks the numbered resolution steps `1/K..K/K`
    with the focus ring visible on each target (desktop + mobile 390x844, popover inside the
    viewport, zero horizontal overflow, tap advances); stepping through NEVER auto-passes Step 1
    (progress stays 0/N, status never pass); the final card carries "Redo without guide", which
    closes the guide, resets Step 1 to its starter state (0/N cleared, solved badge cleared) and
    lets the user solve Step 1 unassisted to 1/N cleared (`--solve-clicks`, default `#btn-run`); the
    persistent redo button does the same after finishing (`localStorage[<lab>-guide-done]="done"`); a
    Step 1 cleared DURING the guide (the learner's own action through the pass-through backdrop) is
    reset by the final-card redo; and the audit kill-switch hides the entry points. Selectors are
    CLI-overridable; wire the lab's own selectors in `tools/test_site.py`. Gate-validation rule
    applies: observed FAILING on the pre-tour learn_lvs Lab 07 build before passing after the
    tour/hint implementation, and the walkthrough scenario observed FAILING on the pre-walkthrough
    build (18 clean FAILs, exit 1) before passing after the item-11 implementation.

### Step 7 — Mandatory Post-Lab Skill Improvement Gate (after every lab)
After any lab is complete and verified (all gates green), review what **new bug, scene type, or reusable
pattern** that lab surfaced, then:
1. update `~/.vibe/skills/auto-lab/` and/or `~/.vibe/skills/lesson-animator/` so the pattern is a permanent
   default (standing section / engine feature / validator rule);
2. append a **dated entry to `~/.vibe/skills/lesson-animator/CHANGELOG.md`** (and note auto-lab changes in
   `auto-lab/SKILL.md`);
3. **commit the skill upgrade inside `~/.vibe/skills/`** (`git -C ~/.vibe/skills add -A && git -C ~/.vibe/skills commit`);
4. record the feedback loop in the lab repo's root **`HOW_IT_WAS_MADE.md` section 5** (Gate 5 deliverable above):
   what was folded back into `~/.vibe/skills/` and the resulting commit hash (`git -C ~/.vibe/skills rev-parse HEAD`
   after the commit).
This gate never modifies any course repo — skills only (the `HOW_IT_WAS_MADE.md` entry is written in the lab/site
repo, not in any teacher course repo).

### Gate 6 — Auto-Publish (only after Gate 5 is 100% green AND Step 7 is complete)
Once Gate 5 is 100% green (0 errors, 0 DELTA, all Playwright checks passing) and Step 7 has recorded the
skill commit hash in `HOW_IT_WAS_MADE.md` section 5, auto-publish the lab site repo — never push a broken
build, and never touch the teacher clone:
1. **Commit on `main`** in the lab site repo: `git add -A && git commit` (includes the final
   `HOW_IT_WAS_MADE.md`).
2. **Create the GitHub repo under `Capeur/` if it does not exist**, then push:
   `gh repo create <repo> --public --source=. --remote=origin --push` (run from the site repo root). If the
   repo already exists under `Capeur/`, just ensure the `origin` remote points at it and `git push -u origin main`.
3. **Enable GitHub Pages** on `main` / `/docs` via the GitHub API:
   `gh api --method POST repos/Capeur/<repo>/pages -f "source[branch]=main" -f "source[path]=/docs"`
   (if Pages already exists — HTTP 409 — update it instead with
   `gh api --method PUT repos/Capeur/<repo>/pages -f "source[branch]=main" -f "source[path]=/docs"`).
4. **Print the live URLs** once Pages serves the site:
   - EN: `https://Capeur.github.io/<repo>/`
   - FR: `https://Capeur.github.io/<repo>/fr/`
   - ZH: `https://Capeur.github.io/<repo>/zh/`

### Post-Publish Debrief (added 2026-12-29 — automatic, read-only, runs at the end of Gate 6 after the URLs are printed)
Immediately after Gate 6 publishes, the orchestrator runs a **read-only debrief** — no repo modifications, no skill commits (Step 7 already ran before Gate 6). It captures, into `tools/lab<NN>-notes/DEBRIEF.md`:
1. **Workarounds** — every place a stage session had to work around a tool/skill/runner gap instead of using a clean default (e.g. hand-patching a shell because the template lacked plumbing, manual voice-cache warming, turn-limit resumes).
2. **Friction** — every pause, question, retry, or manual intervention the run needed (target: zero for a bare `/auto-lab <lesson> <module>` prompt).
3. **Token/model report** — which stages ran on Flash vs Flash-fast vs Nano, roughly how many turns each consumed, and whether the model routing defaults were right (e.g. did Stage 6 on Nano need Flash repair? did localization on Flash-fast hold up?).
4. **Top 3 skill upgrades** — the three highest-leverage changes to fold back into `~/.vibe/skills/` before the next lab (candidate Step 7 items for the NEXT run; this debrief itself does not commit them).
The debrief is written by the orchestrator session (not a stage session) and is purely informational — it never blocks the pipeline and never modifies any lab repo.
