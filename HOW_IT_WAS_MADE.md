# HOW_IT_WAS_MADE — eda-lvs-module-lab7 (learn_lvs Lab 07, device-match)

Assembled 2026-12-28 by `auto-lab/scripts/write_provenance.py`, completed by the Stage 6 session.

---

## How the Skill & Pipeline Work

This lab was built by a **single bare prompt** — `/auto-lab learn_lvs module03-01-device-match` — that
orchestrates a deterministic multi-stage pipeline. No mid-run questions, no manual stage invocation.
Here is how the pieces fit together.

### The orchestrator: `skills/auto-lab/SKILL.md`

The [`auto-lab` skill](skills/auto-lab/SKILL.md) is the canonical rule source. It defines:

- **Zero-pause input resolution** (Step 1): the bare prompt's `<lesson_name> <module>` is resolved
  unambiguously against the teacher repo — course directory, module directory, tool name from the
  README, lab number from the page crumb, scene from the course domain. No questions asked.
- **Scene auto-delegation** (Step 3): if the lesson's domain needs an animator scene that doesn't
  exist yet, it is built + verified + committed by the `lab-engineer` subagent before the pipeline
  launches. For Lab 07, the `match` scene (lesson-animator v5.14.0) was built this way.
- **Standing rules**: the Dark Silicon shell palette, bidirectional nav, Interactive Lab UX v2
  (≤5 challenges, Spotlight Tutorial, Contextual Hints), trilingual EN/FR/ZH pipeline, mobile-first
  responsive rules, and the domain-adaptation rule (shell uniform, board mechanics native).
- **Mandatory gates** (Gate 0–6): each gate has explicit pass/fail criteria enforced by scripts.

### The runner: `skills/run_lab.sh`

[`run_lab.sh`](skills/run_lab.sh) is the deterministic pipeline runner. The orchestrator resolves
inputs, then invokes it once. It spawns **one fresh `vibe` session per stage**, passing each session
a detailed prompt that references the canonical rules in `auto-lab/SKILL.md` by name (never copying
rule text inline, so prompt and skill can never drift). After each stage session exits, the runner
executes **hard gate scripts directly** — not relying on the session having wired them:

| Stage | Session work | Hard gates run by the runner |
|---|---|---|
| **1** Audit | `audit_lab.py`, golden cross-checks, `UPGRADE_NOTES.md` | File existence + clone boundary check |
| **2** Content | Deterministic checker `*_check.py` with `--json` scene data contract | Checker PASS + `--vs-node` 0-DELTA |
| **3** Script | `transcript.md` (5 parts), `LESSON_PLANS.md`, `stage3_facts.py` | `lint_transcript.py` + facts script PASS |
| **4** Browser lab | Self-contained lab rebuild (Dark Silicon Lab UX v2: canonical `shell-tokens.css`, 5-step progression, direct manipulation, ≤5 challenges, Spotlight Tutorial, Smart Contextual Hints, **Step 1 Guided Walkthrough + Redo without guide**, vendored `lab-src/`) | `test_model_vs_checker.py` + `test_lab_playwright.py` |
| **5** Trilingual site | Scaffold from template, EN/FR/ZH shells, `shell-tokens.css` verbatim, bidirectional nav, wire all hard checks into `test_site.py` | `check_sentences.py` + `test_site.py` + `test_lab_site.py` + **`check_section_parity.py` + `check_bidirectional_nav.py` + `check_lab_initial_state.py` + `check_theme_parity.py` + `check_spotlight_tutorial.py`** |
| **5b** Animated lessons | One session per part: storyboard → draft → voice (EN/FR/ZH) → build → player; lesson-animator **v5.14.1**, FR/ZH localization delegated to `lab-localizer` on **flash-fast** | `check_lesson.py` on **EN+FR+ZH** (incl. §3b overlap, §6 seek/audio, §7 drift, §8a/§8b UX gates) + `viewport_audit.py` after the part loop |
| **6** Final check + publish | Rebuild, `WHAT_CHANGED.md`, `HOW_IT_WAS_MADE.md`; Gate 6 auto-publish (commit → push → GitHub Pages) | `viewport_audit.py` + **all hard checks (a)–(d) re-run** (bidirectional nav, initial state, theme/WCAG contrast, Spotlight tutorial) + `check_lesson.py` on every part × every language + `test_last_question_parallel.py` |

### The lesson engine: `skills/lesson-animator/`

The [`lesson-animator` skill](skills/lesson-animator/SKILL.md) turns each part's narration into an
animated, interactive lesson page drawn live in the browser and synced to the voice. For Lab 07 it
provides:

- The **`match` scene** ([`engine/lesson-engine.js`](skills/lesson-animator/engine/lesson-engine.js),
  introduced in v5.14.0, current engine **v5.14.1**): two columns of device cards (schematic left, layout right), curved binding arrows,
  per-pair ✓/✗ type verdicts revealed one at a time, matched/mismatch counters, flip-a-type try-it bench.
  The engine recomputes the match with the course core's `matchDevices` rule (code-point sort) and
  verifies the data file's `match` block both ways (0-DELTA).
- **Build pipeline** ([`scripts/`](skills/lesson-animator/scripts/)): `build_lesson.py` (storyboard +
  timing + audio → lesson page), `build_player.py` (all-parts player with Part 1 auto-load, top-bar
  lab link, theme sync), `check_lesson.py` (0 errors / 0 warnings gate incl. §3b headline-overlap,
  §6 seek/scrub audio, §7 horizontal-drift, §8a/§8b Questions-toggle + mobile-transport gates),
  `voice_build.py` (edge-tts word-exact timings, resumable per-sentence cache).
- **Canonical design tokens** ([`reference/shell-tokens.css`](skills/lesson-animator/reference/shell-tokens.css)):
  the Dark Silicon palette declared verbatim on every outer surface (Home, Player, Lesson chrome, Lab),
  enforced by `check_theme_parity.py`.
- **Storyboard format** ([`reference/storyboard.md`](skills/lesson-animator/reference/storyboard.md)):
  one storyboard drives EN/FR/ZH; each animation anchored to a word in each language.

### The stage skill: `skills/lab-upgrade/`

The [`lab-upgrade` skill](skills/lab-upgrade/SKILL.md) provides the per-stage playbook that each
fresh `vibe` session follows — audit methodology, content recipe, site template, testing patterns.
Stage prompts say "Use skill lab-upgrade for Stage N" and the session loads it.

### The subagents: `skills/agents/`

- [`lab-engineer.toml`](skills/agents/lab-engineer.toml) (Flash): heavy engineering — Gate 0 audit,
  Gate 1 0-DELTA parity, Gate 2 browser lab, Gate 5 Playwright debugging. Also builds missing
  animator scenes on demand.
- [`lab-localizer.toml`](skills/agents/lab-localizer.toml) (Flash-fast, low thinking): purely
  mechanical FR/ZH translation and same-shape UI string localization, delegated from the Flash
  stage sessions.

### The Gate 0 harness: `skills/auto-lab/scripts/gate0-harness/`

Reusable probe scripts for the Phase-1 audit: [`probe_core.mjs`](skills/auto-lab/scripts/gate0-harness/probe_core.mjs)
/ [`probe_core.py`](skills/auto-lab/scripts/gate0-harness/probe_core.py) dump both language cores on
the canonical JSON, [`diff_dumps.py`](skills/auto-lab/scripts/gate0-harness/diff_dumps.py) deep-diffs
them, and [`antigame_probe.py`](skills/auto-lab/scripts/gate0-harness/antigame_probe.py) empirically
counts upstream auto-passes. The [`examples/lvs/`](skills/auto-lab/scripts/gate0-harness/examples/lvs/)
probe set was built specifically for this lab's Gate 0.

### The Step 1 walkthrough: `skills/auto-lab/reference/step1-walkthrough.js`

[Lab UX v2 item 11](skills/auto-lab/SKILL.md) — added on this lab after the tour/hint rounds, then
folded back into the skills as a reusable default. The
[`step1-walkthrough.js`](skills/auto-lab/reference/step1-walkthrough.js) module (vendored into
`lab-src/`) hosts a complete resolution guide for Problem 1: a "Guide me (Step 1)" button (visible
only while Step 1 is active) opens numbered steps `1 / 6` .. `6 / 6` that highlight the goal line,
the schematic/layout cards, the binding claims, the Run match button and the verdict panel, and
explain why the final verdict passes. The backdrop is **pass-through** (`pointer-events: none`) so
the learner can act on the board while reading; the guide itself is pure UI and never sets
`userActed`, so stepping through can never auto-pass Step 1. The final card — and a persistent
button on Step 1 after finishing (`localStorage["lab07-guide-done"]`) — carry **"Redo without
guide"**, which closes the guide, resets Step 1 to its untouched starter board and clears its
solved badge so the learner can solve Problem 1 unassisted. The last UI-tour card carries a "Start
Step 1 guide" CTA (per-step `cta` in [`spotlight-tour.js`](skills/auto-lab/reference/spotlight-tour.js)).
All copy lives in the strings module `guide` namespace (EN/FR/ZH same-shape, localized via
`lab-localizer` on flash-fast with exact placeholder parity); the same `spotlight-tour-disabled`
audit kill-switch hides the entry points. Enforced by `check_spotlight_tutorial.py` scenario F and
`tools/test_lab_site.py` `run_guide_tests`.

### The full flow

```
/auto-lab learn_lvs module03-01-device-match
  │
  ├─ Step 1–3: resolve course/module/tool/lab/scene from teacher repo (zero questions)
  │            └─ match scene missing → delegate build to lab-engineer → commit → continue
  │
  ├─ run_lab.sh launched once
  │   ├─ Stage 1 session (Flash)  → audit        → gate: UPGRADE_NOTES.md exists
  │   ├─ Stage 2 session (Flash)  → checker      → gate: PASS + --vs-node 0-DELTA
  │   ├─ Stage 3 session (Flash)  → transcript   → gate: lint clean + facts PASS
  │   ├─ Stage 4 session (Flash)  → browser lab  → gate: model + Playwright tests PASS
  │   ├─ Stage 5 session (Flash)  → EN/FR/ZH site → gate: test_site + test_lab_site
  │   │                                                   + checks (a)-(d) + section parity
  │   ├─ Stage 5b sessions ×5 (Flash) → lessons  → gate: check_lesson.py EN+FR+ZH
  │   │                                                   + viewport_audit.py
  │   └─ Stage 6 session (Nano)   → final check  → gate: viewport + all hard checks
  │                                                   + check_lesson.py all parts
  │                                                   + last-question regression
  │
  ├─ Gate 6: auto-publish (commit → gh repo create → push → Pages enable)
  └─ Post-Publish Debrief (read-only): workarounds, friction, token report, top-3 skill upgrades
```

The complete snapshot of every skill file used is bundled in [`skills/`](skills/) with provenance
details in [`skills/SNAPSHOT.md`](skills/SNAPSHOT.md).

---

## 1. Skill & Engine Provenance

- `~/.vibe/skills` git commit at build time: **`628b1d933241e000266d32f0d3ecf46852228fb8`** (match scene
  v5.14.0); at publish time (after the Step 7 fold-ins, section 5): **`ffde55f1b4ffa8a06b5d0ac97fa80bed6e99144d`**;
  at the v5.14.1 engine rollout + skills-snapshot refresh (section 5, item 6): **`37b7f2a0d7aff64ccc7f814bca7c87afb1cf5f8f`**;
  at the Step 1 Guided Walkthrough round (section 5, item 7): **`965c1439c91b49cc899ac5663a5ec628e6d5ac7a`**
  (`git -C ~/.vibe/skills rev-parse HEAD`).
- lesson-animator **`VERSION = "5.14.0"`** at build time; **`VERSION = "5.14.1"`** since the v5.14.1 engine
  rollout (site commit `3a3ab8a`, skills commit `37b7f2a`) — (`~/.vibe/skills/lesson-animator/scripts/build_lesson.py`).
- Skills snapshot in [`skills/`](skills/): refreshed against skills commit **`965c143`** / lesson-animator
  **v5.14.1** — see [`skills/SNAPSHOT.md`](skills/SNAPSHOT.md) (export history: `ed3d373` → `37b7f2a` → `965c143`).
- Course `learn_lvs`, module `module03-01-device-match`, tool `device-match`, **Lab 07**, scene `match`.
- Teacher clone `/home/capeur/Documents/3A/SJTU/VLSI_Mort/test2/eda-learning-lab07` — read-only source repo: never committed, branched or pushed.
- **Voices:** EN `en-US-AndrewMultilingualNeural`, FR `fr-FR-RemyMultilingualNeural`, both at **−4 %** rate; ZH subtitles via `zh-CN-YunxiNeural` (subs only). Built in Stage 5b by the user (long media runs, skill rule 7).
- **Curriculum map:** `tools/lvs-synthesis/CURRICULUM_MAP.md` — Lab 07 owns only `matchDevices` (per-bound-pair type check, `matched[]`/`mismatches[]` partition, `count`/`mismatchCount`, the `match` lesson scene, the pair-verdict walk lab widget). N−1 = Lab 06 pin-binding (bridge, never re-taught). N+1 = Lab 08 lvs-compare (ban list).

## 2. Phase-1 Audit Findings (Gate 0 — read-only)

Full report: `/home/capeur/Documents/3A/SJTU/VLSI_Mort/test2/tools/lab07-notes/GATE0_AUDIT.md`.

**Curriculum boundaries enforced:** the upstream shared chrome `platform/assets/interactive-lvs-lab.js`
`extraActions` rendered a 9-button action bar `[Schematic, Recognize, Extract, Layout, Binding, Match,
Compare, Engine, Reset]` inside Lab 07 — exposing Labs 02–06 and N+1 Labs 08 (Compare) / 09 (Engine).
Closed by rebuilding the lab self-contained under `platform/tools/device-match/` with own model,
strings, UI, CSS, tests — zero imports from `platform/assets/`; only match-scope controls exist.
Exact button-label scan test enforces the N+1/N−1 ban in EN/FR/ZH.

**JS-vs-Python parity DELTAs caught at Gate 0** (canonical instance identical on all 8 core functions;
4 edge-case DELTAs, all closed by binding policies pinned in UPGRADE_NOTES.md §4):
- **D1** `extract_nets_sort_mixed_case`: JS `localeCompare` vs Python code-point sort → policy: code-point sort everywhere (JS twin uses `Array.from` true code points).
- **D2/D3** missing net-binding / port: JS drops the key on the JSON wire (`undefined`), Python emits `null` → policy: explicit `null`, never a dropped key.
- **D4** `match_dangling_binding`: JS `TypeError`, Python `KeyError` → policy: up-front validation with clean matching error naming the dangling id.
- **D5** `goldens` key misalignment (`engine_ok`) → closed by construction: no GOLDENS import anywhere; every expectation computed by running the pipeline.

**Anti-gaming loopholes found and fixed** (upstream auto-passed **8/8 with zero edits**):
- Setup runs the task: 7/8 challenges call `api.runMatch()` in `setup`; shared wrapper runs
  `applyDefault()` → `runMatch()` on load and every setup.
- Constant-checking challenge: `golden` checks `GOLDENS.matchedDevices === 2` — passes even after Reset.
- State-mutating / unguarded checks: `check()` reads `getLast()` unguarded → page errors on Reset→Check.
- Click-through: Start → Check with zero learner actions clears 8/8.

All closed in the Stage 4 rebuild: pure read-only `check()` behind a `userActed` gate set ONLY by real
DOM actions; **0/N on load, Start, Reset, preset, Study reveal**; no GOLDENS import; edit-after-run
cancels the run and downgrades PASS→idle; guards on empty state (no null-reading crashes).

## 3. Build Pipeline

Stage sessions (fresh `vibe` session per stage, logs under `/home/capeur/Documents/3A/SJTU/VLSI_Mort/test2/tools/lab07-notes/logs/`):

- `20261228-125939_stage1_audit.log` — stage `stage1_audit`, model `mistral-5-0-flash`
- `20261228-130608_stage2_content.log` — stage `stage2_content`, model `mistral-5-0-flash`
- `20261228-131700_stage3_script.log` — stage `stage3_script`, model `mistral-5-0-flash`
- `20261228-132756_stage4_lab.log` — stage `stage4_lab`, model `mistral-5-0-flash`
- `20261228-134243_stage5_site.log` — stage `stage5_site`, model `mistral-5-0-flash`
- `20261228-135617_stage5b_part1.log` — stage `stage5b_part1`, model `mistral-5-0-flash`
- `20261228-141946_stage5b_part2.log` — stage `stage5b_part2`, model `mistral-5-0-flash`
- `20261228-144931_stage5b_part3.log` — stage `stage5b_part3`, model `mistral-5-0-flash`
- `20261228-150956_stage5b_part4.log` — stage `stage5b_part4`, model `mistral-5-0-flash`
- `20261228-153239_stage5b_part5.log` — stage `stage5b_part5`, model `mistral-5-0-flash`
- `20261228-160341_stage6_final.log` — stage `stage6_final`, model `mistral-5-0-nano`

**Exact build commands per stage:**

- **Stage 2 (content + goldens):** `python3 examples/match_devices_check.py` (177 PASS) · `--vs-node` (30 PASS, 0-DELTA) · `--impl examples/ok_impl.py` (130 PASS) · 7 wrong impls all exit 1 · `--json` (match-scene wire) · `--json-dir` (traces + seeds bundle).
- **Stage 3 (script):** `transcript.md` rewritten (33 slides, 5 parts, 1,173 words, lint clean); `stage3_facts.py` (58 PASS + completeness guard); `LESSON_PLANS.md` written.
- **Stage 4 (browser lab):** self-contained rebuild under `platform/tools/device-match/` — `device-match-lab-model.js` (pure model), `device-match-strings.js` (EN/FR/ZH same-shape, 136 keys), `device-match.js` (UI), `device-match.css`, `index.html`, 7 `instances/*.json`, `tests/test_model_vs_checker.py` (383 PASS), `tests/test_lab_playwright.py` (149 PASS).
- **Stage 5 (site):** `build_site.py --repo ../eda-learning-lab07` builds `docs/` (EN/FR/ZH shells + lab copies); `patch_shell_v5110.py` run (idempotent — template already carried v5.11.0 plumbing).
- **Stage 5b (lessons):** 5 parts built with lesson-animator v5.14.0 `match` scene; voices EN/FR at −4 %, ZH subtitles; `--data` from checker `--json-dir` bundle; `build_player.py` per language.
- **Stage 6 (this):** rebuild, `tools/test_site.py` + `tools/test_lab_site.py`, `viewport_audit.py` hard gate, provenance docs.

## 4. Verification Evidence

All commands run with `/home/capeur/eda-venv/bin/python` unless noted. All exit 0.

| Command | Result |
|---|---|
| `examples/match_devices_check.py` | **178 PASS, 0 FAIL, 0 SKIP** |
| `examples/match_devices_check.py --vs-node` | **30 PASS, 0 FAIL** (JS twin 0-DELTA) |
| `examples/match_devices_check.py --impl examples/ok_impl.py` | **130 PASS, 0 FAIL, 0 SKIP** |
| `examples/match_devices_check.py --impl examples/wrong/*.py` (each of 7) | **exit 1** (all FAIL) |
| `tools/lab07-notes/stage3_facts.py` | **58 PASS, 0 FAIL** + completeness guard |
| `~/.vibe/skills/lab-upgrade/scripts/lint_transcript.py` | 33 slides, 1,173 words, **0 problems** |
| `platform/tools/device-match/tests/test_model_vs_checker.py` | **383 PASS, 0 FAIL** |
| `platform/tools/device-match/tests/test_lab_playwright.py` | **149 PASS, 0 FAIL** |
| `tools/check_sentences.py --teacher ../eda-learning-lab07` | **EN 149 = FR 149 = ZH 149** sentences over 33 slides |
| `build_site.py --repo ../eda-learning-lab07` | builds `docs/` (22.4 MB), all gates pass |
| `tools/test_site.py` (served on 127.0.0.1:8090) | **290 checks, 0 failed** (91×3 languages + 17 static) |
| `tools/test_lab_site.py` (served on 127.0.0.1:8090) | **306 PASS, 0 FAIL** (102 per language) |
| `auto-lab/scripts/check_section_parity.py docs` | EN/FR/ZH section parity pass |
| `auto-lab/scripts/viewport_audit.py <site> --out …` | **189 checks, 0 failed** (h-overflow=0 everywhere; v5.11.0 iframe allow chain, landscape theater, pseudo-fs relay all ok) |

## 5. Skill Feedback Loop (Step 7)

Two skills commits bracket this build:

1. **Pre-launch (build enabler): `628b1d933241e000266d32f0d3ecf46852228fb8`** — the new `match`
   scene (lesson-animator **v5.14.0**) was built for this lab before the pipeline launched
   (user-approved scene decision at Gate 0): engine scene + `storyboard.md` "Match scene"
   section + `examples/match-demo/` + CHANGELOG entry, verified 0 errors / 0 warnings EN+FR
   with gate-validation (broken claim fails exit 1) and a purely-additive engine diff.
2. **Post-run Step 7 fold-ins: `ffde55f1b4ffa8a06b5d0ac97fa80bed6e99144d`** — what this lab
   surfaced, folded back into `~/.vibe/skills/`:
   - `auto-lab/SKILL.md` standing sections: **prompt-vs-canonical conflict resolution**
     (this run's Stage 4 prompt said "8-10 challenges" while the binding UX v2 rule says ≤ 5;
     the session followed the prompt and shipped 9 challenges — canonical rule now explicitly
     wins, and the workspace `tools/run_lab.sh` Stage 4 prompt was fixed to reference the
     canonical section); **shared lab-chrome boundary leaks** (the upstream
     `interactive-lvs-lab.js` action bar exposed all 9 LVS stage buttons in Lab 07 — Gate 0
     now captures `extra_action_buttons` and rebuilds must be self-contained with a
     button-label ban scan); **parallel-range voice pre-warm** (disjoint slide ranges never
     collide — 5 loops warmed all 447 sentences in ~50 min and all five Stage-5b parts ran
     with zero edge-tts stalls); **last-part turn budget** (Part 5 hit the 120-turn limit;
     artifacts were complete and the gate passed).
   - `auto-lab/scripts/gate0-harness/examples/lvs/`: the proven LVS Gate 0 probe set
     (`lvs_probe_core.mjs/.py`, `lvs_diff.py`, README with the confirmed parity-trap list:
     `localeCompare` vs code-point sort, undefined-vs-null dropped keys, dangling-reference
     crash classes, hardcoded STARTER drift) + the confirmed upstream anti-gaming patterns
     (8/8 auto-pass, constant-checking challenge, null-crash checks, shared action-bar leak).
   - `lesson-animator/CHANGELOG.md`: v5.14.0 known limitations recorded (§7 chip-center gate
     skips match-scene pages; `lmBound`/`lmNoBinding` defined-but-unused; `pair:` cameras
     ≈ `full` on 2-device instances).

### Post-publish addendum (four ZERO-TTS UX rounds after the initial publish)

3. **Nav / empty-load / UX-v2 parity round (site commit `cb32ab1`): skills commit
   `fc1fae82da1b8408a00109036d13c83aa0f9d0cf`** — `auto-lab/scripts/check_bidirectional_nav.py`
   + `check_lab_initial_state.py` (Stage 5/6 hard checks (a)+(b)): every surface must link to
   the other two and expose the EN/FR/ZH + theme switchers; the lab must load with Step 1
   active, a populated board and 0/N cleared. Both gate-validated FAIL on the pre-fix build.
4. **Shell theme unification round (site commit `1fd724c`): skills commit
   `f154f8e146abc4b14a3021c4291bc70eae429aa7`** — one canonical Dark Silicon shell palette
   (`lesson-animator/reference/shell-tokens.css`) verbatim on Home / player / lesson chrome /
   lab, plus `auto-lab/scripts/check_theme_parity.py` (hard check (c): computed bg / card /
   text RGB delta <= 4 across the three surfaces, WCAG >= 4.5:1, both themes; gate-validated
   FAIL on the pre-fix build: light bg delta 9, dark card delta 20).
5. **Spotlight tutorial + contextual hints round (this commit): skills commit
   `fdff15ec4be0529e4769061971b4978f6e052c93`** — Lab UX v2 standing items 9-10
   (`auto-lab/SKILL.md`): every lab ships a numbered spotlight tour (reusable zero-dependency
   `auto-lab/reference/spotlight-tour.js`, vendored into `lab-src/spotlight-tour.js`; auto-launch
   once per lab via `localStorage["lab07-tour-done"]`, Skip/Esc/Back/Next/Done, persistent
   "? Tour" redo button, dimmed backdrop + accent focus ring + anchored popover, 390x844-
   responsive, pure UI that never touches the model or `userActed`) and smart contextual hints
   (`#context-hint`: failed run / blocked action / meaningful edit / step clear only — never on
   trivial actions). New Stage 5/6 hard check (d) `auto-lab/scripts/check_spotlight_tutorial.py`
   (gate-validated FAIL on the pre-tour build: 17 fails exit 1; 93/0 after, all languages), wired
   into `tools/test_site.py` alongside (a)-(c). Audit kill-switch
   `localStorage["spotlight-tour-disabled"]="1"` preset by `viewport_audit.py`,
   `check_lab_initial_state.py`, `check_theme_parity.py` and the site suites so the auto-opening
   backdrop never intercepts audit clicks. FR/ZH tour+hint strings translated by the
   lab-localizer subagent (54 strings, placeholder parity {i}{n}{m}{x}{msg}{run}{total} exact).
   Verification this round: test_site.py 294/0 (incl. hard checks a-d), test_lab_site.py 633/0,
   check_spotlight_tutorial.py 93/0, nav 87/0, initial-state 24/0, theme-parity 90/0,
   viewport_audit 189/0; sha256 proof: only the 12 `docs/*/tools/device-match/*` lab files
   changed (+3 new `spotlight-tour.js`), 0 lesson part HTML / .m4a / timing / player files touched.
6. **Lesson-engine v5.14.1 rollout + skills-snapshot refresh (site commit `3a3ab8a`, snapshot refresh
   in this commit): skills commit `37b7f2a0d7aff64ccc7f814bca7c87afb1cf5f8f`** — three engine fixes
   rolled out to all 15 lesson parts (EN+FR+ZH) with ZERO TTS: **Fix 1** Questions toggle decoupled
   from subtitles (`$(".tbtn")` had matched the Questions button when `cfg.subs` was set, hiding
   captions; fixed with `$(".tbtn:not([data-act])")`, `dismissAsk(consume=false)` re-arming
   checkpoints on toggle OFF, pill-style toggle); **Fix 2** mobile/fullscreen transport auto-hide
   after 5 s idle while playing (tap to reveal, pinned when paused/scrubbing/asking); **Fix 3**
   pattern-scene camera restored to the Lab 4 cubic in-out ease (was a smootherstep `easeCam`
   override). New Playwright gates §8a (Questions/subtitles decoupling) and §8b (mobile transport
   auto-hide) in `check_lesson.py`, both gate-validated FAIL on the v5.14.0 engine before passing.
   Verification (all exit 0): `check_lesson.py` 15/15 parts EN+FR+ZH, 0 errors; `test_site.py`
   294 checks, 0 failed; `viewport_audit.py` 189 checks, 0 failed; sha256 proof: 0 `.m4a`,
   0 `timing-*.json`, 0 `subs-*.json` changed (95 files verified identical). The bundled
   [`skills/`](skills/) snapshot was refreshed against this skills commit (6 `lesson-animator/`
   files updated, same public-safe sanitization — see [`skills/SNAPSHOT.md`](skills/SNAPSHOT.md)).
7. **Step 1 Guided Walkthrough + Redo without guide (this commit): skills commit
   `965c1439c91b49cc899ac5663a5ec628e6d5ac7a`** — Lab UX v2 item 11, folded back into
   `~/.vibe/skills/` as a reusable default so every future `/auto-lab` writes a domain-specific
   Problem 1 walkthrough: new reference module `auto-lab/reference/step1-walkthrough.js`
   (zero-dependency, canonical shell tokens, WCAG ≥ 4.5:1 both themes, 390x844 responsive,
   pass-through backdrop, popover clamped inside the viewport even when the target is off-screen —
   proven bug: the redo button became unreachable after a learner action scrolled the board under
   the guide; fixed with a vertical clamp + body-ResizeObserver re-anchoring), per-step `cta`
   support in `spotlight-tour.js` (the "Start Step 1 guide" handover on the last tour card),
   `check_spotlight_tutorial.py` scenario F (gate-validated FAIL on the pre-walkthrough build:
   18 clean FAILs, exit 1, before implementation), SKILL.md item 11 + the Stage 4 runner prompt
   (items 1–11; `check_runner_prompts.py` + `check_skill_descriptions.py` exit 0). Implemented on
   this lab: 6-step Problem 1 walkthrough (goal → schematic cards → layout cards → binding claims
   → run the match yourself → verdict & why it passes), "Guide me (Step 1)" entry visible only on
   Step 1, final-card + persistent "Redo without guide" (resets the untouched starter board and
   clears the solved badge via `delete state.cleared[step1]`; `cleared` is progress-display only,
   never read by the checks), EN/FR/ZH `guide` strings via the `lab-localizer` subagent
   (flash-fast) with exact placeholder parity (`{run}`/`{i}`/`{n}`) and same-shape verification.
   Verification (all exit 0): `test_site.py` **294 checks, 0 failed**; `test_lab_site.py`
   **777 PASS, 0 FAIL** (incl. 144 new guide checks across EN/FR/ZH); `check_spotlight_tutorial.py`
   **186 checks, 0 failed** (tour + hints + walkthrough scenario F, all languages);
   `check_bidirectional_nav.py` **87/0**; `check_lab_initial_state.py` **24/0**;
   `check_theme_parity.py` **90/0**; `viewport_audit.py` **189/0**. ZERO TTS sha256 proof:
   15 lesson part HTML, 15 `.m4a`, 18 `build-cmd.json`, 3 `lesson-engine.js` and 3 player
   `index.html` byte-identical before/after the rebuild; **0 files changed outside
   `docs/*/tools/device-match/`** (12 lab files updated + 3 new `step1-walkthrough.js`).
   Visual inspection: desktop + 390x844 mobile screenshots, light + dark, EN/FR/ZH — popover
   inside the viewport, ring on target, localized buttons, zero overflow. The
   [`skills/`](skills/) snapshot was refreshed against `965c143` (100 files, same public-safe
   sanitization — see [`skills/SNAPSHOT.md`](skills/SNAPSHOT.md)).
