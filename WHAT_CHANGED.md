# WHAT_CHANGED — eda-lvs-module-lab7 (learn_lvs Lab 07, device-match)

Lessons-only upgrade of Lab 07 « device match » (LVS for EDA). No classic video, no slide deck,
no subtitle files on the site — teaching is the five animated `match`-scene lessons (lesson-animator
v5.14.0) plus the rebuilt self-contained browser lab.

## Concepts taught

1. **Match = binding + type agreement.** A binding (Lab 06) is only a claim; Lab 07 checks each
   bound pair: `ok = (layout.type === schematic.type)`. Name alone is not a match.
2. **Per-pair verdicts and the partition.** Entries `{layout, schematic, type, ok}`; `matched[]` vs
   `mismatches[]`; `count` and `mismatchCount` (canonical: X0→mn1 nmos ✓, X1→mp1 pmos ✓, 2/0).
3. **Deterministic tool behavior.** Pairs processed in code-point-sorted layout-id order; absent
   values are explicit `null`; dangling binding references are rejected up front with a clean error
   naming the id (D1–D4 policies taught as « how the tool behaves »).
4. **Scope boundary / handoff.** Type agreement is necessary but not sufficient — pins can still
   land on the wrong nets; Lab 08 compares pin connectivity after renaming.

## Files

**Teacher clone `eda-learning-lab07`** (uncommitted, reviewed via `git diff`):

- `courses/learn_lvs/module03-01-device-match/` — Stage 2 content (`examples/match_devices_check.py`,
  `examples/match_node.mjs`, 6 extra instances, `ok_impl.py`, 7 wrong impls, rewritten `EXAMPLES.md`,
  `quiz.json` (8 items), `CHECKLIST.md`, `README.md`, `assets/_demo.sh`), Stage 3 `transcript.md`
  (33 slides, 5 parts, 1,173 words).
- `platform/tools/device-match/` — Stage 4 self-contained lab: `device-match-lab-model.js` (pure
  model), `device-match-strings.js` (EN/FR/ZH, 136 keys same-shape), `device-match.js` (UI),
  `device-match.css`, `index.html`, 7 `instances/*.json`, `tests/test_model_vs_checker.py`,
  `tests/test_lab_playwright.py`.

**Site repo `eda-lvs-module-lab7`**:

- `build_site.py` — trilingual (EN/FR/ZH) build, LVS constants, sentence-parity + strings-shape gates.
- `i18n/` — FR + ZH transcript/EXAMPLES/quiz/page-strings (delegated to lab-localizer, verified here).
- `site_src/` — unified-UI shell (EN | FR | 中文 pill, Light/Dark toggle, v5.11.0 pseudo-fs plumbing).
- `tools/` — `check_sentences.py`, `strings_shape.mjs`, `test_site.py`, `test_lab_site.py`,
  `capture_lab.py`.
- `docs/` — built site: EN/FR/ZH shells + lab copies + 5 animated lesson parts per language.
- `HOW_IT_WAS_MADE.md`, `WHAT_CHANGED.md`, `ai-workflow/README.md` — Stage 6 provenance docs.

## Figures

No classic figures built (lessons-only §2b). The module's pre-existing `slides.pptx`/`slides.pdf`/
`video.mp4`/`audio/`/`frames/`/`assets/steps/` remain untouched in the clone (skill rule 4).

## Challenges (browser lab)

9 progressive challenges on a clickable step bar (user-directed count per Stage 4 prompt, overriding
the UX v2 ≤ 5 default; the rest of the UX v2 shell kept). Each checks what the learner **built**:

| # | id | Learner builds | Script numbers checked |
|---|---|---|---|
| 1 | `run-given` | runs match on untouched Lab 06 table | 2 matched, 0 mismatches |
| 2 | `flip-layout-type` | flips layout X1 → nmos | 1/1, mismatch entry type=nmos |
| 3 | `flip-schematic-type` | flips schematic mp1 → nmos | entry `type`=pmos (layout type, R2) |
| 4 | `unbound-ignored` | removes X2 entry | 2/0, X2/mn2 appear nowhere (R4) |
| 5 | `empty-table-valid` | removes both entries | 0/0, no error |
| 6 | `code-point-order` | sets A0→mp1 | matched `[A0, X2, x1]`, 3/1 — A0 first (R1) |
| 7 | `flip-to-all-match` | flips layout X10 → nmos | 4/0 in order A0, X10, X2, x1 |
| 8 | `dangling-layout-error` | sets X9→mp1 | clean error `binding references unknown layout device 'X9'` |
| 9 | `dangling-schematic-error` | sets X0→mn9 | clean error `... unknown schematic device 'mn9'` |

## Tests

- `test_model_vs_checker.py`: **383 PASS, 0 FAIL** — 0-DELTA parity on 15 cases × 4 functions,
  drift guards, 9-challenge scenario matrix, positives vs checker reference, widget views,
  trilingual shape/coverage, ban scans, 6/6 tampers caught.
- `test_lab_playwright.py`: **149 PASS, 0 FAIL** — 0-pass matrices, 9 positives + 12 negatives via
  real DOM, edit-after-pass downgrade, 3 widgets vs model views + purity, rendered ban scans
  EN/FR/ZH, WCAG ≥ 4.5 pass+fail/ok+bad in light+dark, FR + ZH passes, 390×844 touch, 0 console errors.
- Site `test_site.py`: **290 checks, 0 failed** (91 per language + 17 static).
- Site `test_lab_site.py`: **306 PASS, 0 FAIL** (102 per language) against built copies.
- `viewport_audit.py`: **189 checks, 0 failed** — hard gate passed.

## Animated lessons (5 parts, match scene v5.14.0)

| Part | Slides | Words | Data file | Scene focus |
|---|---|---|---|---|
| 1 | 1–7 | 274 | `tiny_lvs.json` | hook + Lab 06 bridge « a binding is only a claim » |
| 2 | 8–16 | 283 | `tiny_lvs.json` | the type-check rule, worked X0/X1 pairs |
| 3 | 17–20 | 152 | `type_flip.json` | per-pair verdicts, mismatch on type flip |
| 4 | 21–25 | 167 | `sort_order.json` | counters + code-point processing order |
| 5 | 26–33 | 297 | `unbound_device.json` | pitfalls (unbound/empty/dangling) + Lab 08 handoff |

Voices: EN `en-US-AndrewMultilingualNeural`, FR `fr-FR-RemyMultilingualNeural`, both −4 %;
ZH subtitles via `zh-CN-YunxiNeural`. Each part ends with a pause-and-guess answered by the next.

## Findings for the teacher

- **Shared-file bugs (bypassed, not fixed — on the teacher list):**
  - `platform/assets/interactive-lvs-lab.js`: 9-button action-bar leak (N+1/N−1) — bypassed by the
    self-contained Stage 4 rebuild.
  - `platform/assets/lvs-core.js`: D1 `localeCompare` sort, hardcoded `STARTER` drift risk,
    D5 GOLDENS key misalignment — bypassed by the tool-folder core (no GOLDENS import).
- **Generators not to run:** `courses/learn_lvs/scripts/enrich_transcripts.py` (rewrites transcripts
  with wrong claims — skill rule 6).
- **Stale media:** the module's old `slides.pptx`/`slides.pdf`/`video.mp4`/`audio/`/`frames/`/
  `assets/steps/` no longer match the rewritten transcript — left untouched per skill rule 4.
- **Data/code mismatch:** `common/solvers.py` (read-only) still raises raw `KeyError` on dangling
  binding error cases — documented as NOTE lines by the Stage 2 checker.
- **ZH native-reader check:** the ZH transcript (`i18n/zh/…/transcript.md`) is subtitles-only and
  still pending a native-reader check (open question §10.3 in UPGRADE_NOTES.md).
