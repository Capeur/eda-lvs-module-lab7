# HOW_IT_WAS_MADE — eda-lvs-module-lab7 (learn_lvs Lab 07, device-match)

Assembled 2026-12-28 by `auto-lab/scripts/write_provenance.py`, completed by the Stage 6 session.

## 1. Skill & Engine Provenance

- `~/.vibe/skills` git commit at build time: **`628b1d933241e000266d32f0d3ecf46852228fb8`** (match scene
  v5.14.0); at publish time (after the Step 7 fold-ins, section 5): **`ffde55f1b4ffa8a06b5d0ac97fa80bed6e99144d`**
  (`git -C ~/.vibe/skills rev-parse HEAD`).
- lesson-animator **`VERSION = "5.14.0"`** (`~/.vibe/skills/lesson-animator/scripts/build_lesson.py`).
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

### Post-publish addendum (three ZERO-TTS UX rounds after the initial publish)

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
