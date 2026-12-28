# Part 4 — Code-point order (slides 21–25, scene `match`)

Stage 5b lesson part for learn_lvs Lab 07 (`device-match`). One storyboard drives EN, FR and ZH;
every animation is anchored to a word (or a slide boundary) in each language.

## Inputs

| Input | Value |
|---|---|
| Transcript EN | `../../../eda-learning-lab07/courses/learn_lvs/module03-01-device-match/transcript.md` (teacher clone, read-only) |
| Transcript FR | `../../i18n/fr/module03-01-device-match/transcript.md` (this repo) |
| Transcript ZH | `../../i18n/zh/module03-01-device-match/transcript.md` (this repo) |
| Slide range | slides **21–25** (20 spoken sentences, identical count per slide in EN/FR/ZH — 7/3/6/2/2, checked by `tools/check_sentences.py` and `build_site.py`) |
| Voice source | A) new voice: `voice_build.py` (EN `en-US-AndrewMultilingualNeural`, FR `fr-FR-RemyMultilingualNeural`, ZH `zh-CN-YunxiNeural`, `--rate=-4%`, workdir `.cache/voice`, `LD_LIBRARY_PATH` unset) |
| Lab data | `../../build/lessons/part-4/data/sort_order.json` — the `sort_order` instance (schematic mn1/mp1/mn2/mp2; layout in **file order** x1, X2, X10, A0; binding x1→mp2, X2→mn2, X10→mn1, A0→mp1; code-point processing order **A0, X10, X2, x1**; verdicts A0 ✓ pmos/pmos, X10 ✗ pmos vs nmos, X2 ✓ nmos/nmos, x1 ✓ pmos/pmos; golden count=3, mismatchCount=1), emitted by `examples/match_devices_check.py --json-dir` in the teacher clone |
| Output | `../../docs/lessons/part-4/` (EN), `../../docs/fr/lessons/part-4/` (FR), `../../docs/zh/lessons/part-4/` (ZH) |
| Plan | `../../../tools/lab07-notes/LESSON_PLANS.md` → "Part 4 — The processing order" |
| Boundaries | `../../../tools/lvs-synthesis/CURRICULUM_MAP.md` (Lab 07 row + binding detail) |

## What this part teaches (and what it deliberately does not)

- Opens by **answering Part 3's closing question** (slide 21 sentence 1: "A0 goes first."), then
  teaches the processing order: the tool sorts the layout ids as plain text, character by
  character (capitals before lowercase, `X10` before `X2` because the character `1` sorts before
  `2`), the full order A0, X10, X2, x1, the four verdicts revealed one at a time in that order,
  the counters (3 matched · 1 mismatch), and determinism (no randomness anywhere).
- **Zero overlap** (curriculum gate b): the Lab 06 binding table is only *referenced* (the arrows
  carry over from Part 3 via `bind: 1` in `initial`); the Part 2 type rule is *applied*, never
  re-taught.
- **N+1 ban** (gate d): no pin-connectivity, net-compare, `lvsCompare`/`lvsEngine` or benchmark
  concept appears anywhere in narration, overlays, questions or scene strings. The closing
  question previews **Part 5's unbound-device case**, which Lab 07 owns (curriculum map, owned
  concept 5 / pitfall list) — not a Lab 08 leak. The Lab 08 Handoff hook belongs to Part 5.
- Owned concepts taught here (Lab 07 exclusive): the code-point processing order (owned
  concept 4 — code-point sort, never `localeCompare`), deterministic no-randomness checking,
  and the per-pair verdict walk on a 4-pair instance.

## Storyboard design notes

- **Instance geometry** (measured on the built pages): 4 rows per column → cards at y 160/252/344/436
  (stage units), schematic column x 40–340, layout column x 620–920; the inter-column gap
  x 340–620 is card-free at every height. **Every `pair:<id>` camera resolves to exactly FULL**
  for this instance (the two columns span x 40–920, so every pair shot clamps to the full stage —
  parts 2–3 documented the same), so the plan's camera keys are visually inert; they were
  **dropped** after producing move-cut-short warnings (see Deviations). Pair focus is carried by
  the `hl` rings, the engine's per-reveal highlight pulse and the ✓/✗ verdict badges.
- **Timeline** (plan-faithful minus the inert camera keys): `hl [A0, mp1]` on *first* (S21 sen 1);
  `hl []` on *sorts* (S21 sen 3); `dim 0.25` at `slide:21:end` / `dim 1` at `slide:22` (q0 card
  window); `dim 0.25` at `@watchEnd` / `dim 1` at `@watchEnd+2.9` (q1 card window);
  `verdicts 1..4` on `@A0v` (S23 sen 12), `@X10v` (sen 13), `@X2v` (sen 14), `@x1v` (sen 14,
  anchor `x1#1` — `X10` also starts with « x1 »); `dim 0.25` at `slide:25:end` (closing card).
  Verdicts reveal one pair at a time **in code-point order** — exactly the order the narration
  teaches. Counter show window `@A0v → slide:25` (follows the revealed verdicts: 1·0 → 1·1 →
  2·1 → 3·1); widget at `x:64, y:3` (top-right; measured counter box EN 28.1 % / FR 31.7 % /
  ZH 17.0 % of stage width, 16.1 % of height — clears the headline band (max right edge 63 %),
  the cards (top 29.6 %) and the column headers (24 %), and its window ends at `slide:25` so it
  never coexists with a question card).
- **Two mid-part Pause & Predict checkpoints** (auto-lab standing UI requirements items 3–4), in
  addition to the closing question, each a non-trivial **pre-reveal** prediction inside a
  synthesized **3.0 s silence** (`pauses`), scene dimmed to 0.25 for exactly the card window:
  - **q0** at `slide:21:end+0.7` (card window → `slide:22`) — *"The layout column reads x1, X2,
    X10, A0 top to bottom — the file order. A0 goes first. Which pair is checked second?"*
    Options: x1 (file-order misconception) / X2 (numeric-value misconception: "two before ten") /
    **X10** (correct). Spoken so far: the whole of slide 21 (file order not used, plain-text sort,
    capitals before lowercase, the name « code-point order »); NOT yet spoken: `X10` before `X2`
    and the full order (slide 22 sen 9–10 reveal them, and a `tags` overlay pops the four ids on
    their spoken words). No active overlay contains the answer (the S21 headline says only
    « A0 goes first »; the term card states the rule, not its application). Non-trivial: requires
    applying character-by-character comparison to `X10` vs `X2`.
  - **q1** at `@watchEnd+0.7` — `@watchEnd` = the last word of slide-23 sentence 11 ("Watch all
    four verdicts **in that order**." / « …dans cet **ordre**. » / « …全部四个**判定**。 », all
    with `edge: "end"`), i.e. the checkpoint lands exactly on the narration's "watch all four
    verdicts" moment, inside the 3.0 s pause after that sentence (card window
    `@watchEnd+0.7 → @watchEnd+2.9`). *"Four verdicts are about to land in that order. Before
    they are revealed, predict both final counters — matched and mismatches."* Options: 4·0 /
    **3·1** (correct) / 2·2. Pre-reveal: no verdict is revealed yet (`verdicts: 0` until `@A0v` in
    sen 12), the counter widget is hidden until `@A0v`, and sen 12–16 reveal the verdicts and
    counts only after the card. Non-trivial: requires tracing all four binding arrows and
    comparing eight type badges. (Placed here rather than at `slide:22:end` so the order-tags
    overlay keeps ≥ 2 s of screen time in ZH, whose sen 10 is short.)
  - Anchor→sentence mappings verified in all three languages with a probe replicating the
    engine's `findWords` (joined normalized words, nth occurrence): 13 anchors × 3 languages, all
    on the intended sentences. Disambiguations kept: `x1v` = `x1#1` on S23 (`X10` in sen 13 is
    hit #0); tag anchors on S22 sen 10: `tagX10` = `X10#1`, `tagX2` = `X2#1`, `tagx1` = `x1#2`
    (hits #0/#1 are the `X10` of sen 9 and sen 10); `watchEnd` = `order`/`ordre`/`判定` with
    `edge: "end"` (sen 11's last word); `A0v` = `A0` on S23 (sen 12, hit #0).
- **Closing question** at `slide:25:end+0.3` (plan-exact): "A binding names only **some**
  devices. What happens to a device with **no entry**?" — answered by Part 5. Reaction targets
  use `A0`/`X10` (ids present in this instance). The S25 headline sub invites the bench click on
  **X10** (anchored on *guess*), flipping X10 pmos→nmos live: its ✗ turns into a ✓ and the
  counters go to 4·0.
- **Overlays**: one headline per slide (top-left, x 3 / y 4); `term` « Code-point order » from
  `@sorts` (S21 sen 3) to `slide:21:end` at **x:50, y:2** (top band right of the headline; the FR
  title/sub were shortened to « Ordre des points de code » / « texte brut, caractère par
  caractère » so the box stays two lines and clears the cards and column headers); `tags` (the
  full order A0, X10, X2, x1, each popping on its spoken id) from `@full` (S22 sen 10) to
  `@watchEnd` at **x:37, y:33** (inter-column gap, below the headline band; measured box
  x 37–43 %, y 33–73 % — card-free, and it ends before q1's card opens).
- **Claims** (13): the plan's 5 (four pair verdicts + matched/mismatches counts) plus the 8
  per-device type claims (the narration and the q1 hint state each device's type — hard rule 1).
  All recomputed from the data file, 0-DELTA both ways (checker: "10 entry(ies) … all equal").
- **Deviations from LESSON_PLANS.md** (each deliberate, none structural):
  1. **Camera keys dropped.** The plan's `pair:A0`/`pair:X10`/… cameras resolve to exactly FULL
     for this instance (columns span the full stage width), so they are no-ops; kept, they
     produced move-cut-short warnings in EN/FR/ZH (keys too close together, ZH worst). Parts 2–3
     shipped the same no-op cameras because their key timing happened to clear the 1.3 s move
     time; here they did not. Pair focus is carried by `hl` rings + the engine's per-reveal
     highlight + verdict badges.
  2. **q1 moved from `slide:22:end+0.7` to `@watchEnd+0.7`** (the pause after slide-23 sen 11).
     At `slide:22:end` the ZH order-tags overlay had only 1.32 s of screen time (below the 2 s
     minimum) and the FR S22 headline overlapped the q1 card; the new placement fixes both and
     lands the prediction exactly on the narration's "watch all four verdicts" beat. q1's text
     was revised accordingly ("Four verdicts are about to land in that order…" — the order tags
     are no longer on screen at that moment) and translated in-session in the localizer's
     terminology.
  3. **Term overlay repositioned** from the plan-implied top area to x:50, y:2 with shortened FR
     texts: at x:55 the FR term wrapped to a 45 %×30 % box that covered the x1 card (draft
     warning); the new position keeps every language's box in the top band, right of the
     headline (FR headline right edge measured 45.7 % < 50 %).
  4. **`@three` camera key dropped** with the other camera keys (it was camera-only); the
     `three`/`watch` anchors were removed as unused, `watchEnd`/`A0v` added.
- **Localization routing** (auto-lab SKILL.md, Model Routing): storyboard design, anchors
  (EN/FR/ZH words verified against the three transcripts with the findWords probe), checkpoint
  placement and all debugging stayed in this Flash session; the FR/ZH display strings were
  delegated to the **lab-localizer** subagent (purely mechanical review of the first pass
  against the FR/ZH transcripts and parts 1–3 terminology — 44 string paths, 7 corrections:
  ZH lede ending, ZH q0 ordinal markup, two ZH reply phrasings, ZH chapter title, FR/ZH note
  anglicisms) and integrated + verified here. q1's text was revised in-session after the
  checkpoint moved (deviation 2) and translated in the same terminology.

## Site integration notes (Stage 5b, part 4)

- **`i18n/strings.py` + `strings_fr.json` + `strings_zh.json` `part_titles[3]` already matched
  this part's storyboard title** ("Code-point order" / "L'ordre des points de code" / "码点顺序");
  no sync needed. `tools/test_site.py` enforces player titles == `part_titles`.
- **Restart the docs server after every `build_site.py` run**: `serve.py` chdirs into `docs/`,
  which the rebuild deletes and recreates.

## Verification results (this build)

- `check_lesson.py` on `docs/lessons/part-4`, `docs/fr/lessons/part-4`, `docs/zh/lessons/part-4`
  (real voice timings, `words: exact` for EN en-US-AndrewMultilingualNeural / FR
  fr-FR-RemyMultilingualNeural / ZH zh-CN-YunxiNeural, `--rate=-4%`): **0 errors, 0 warnings**
  on all three; claims 13/13; the data file's match block recomputed all-equal both ways
  (10 entries); 3 checkpoints per language inside the synthesized silences (EN 25.8/48.4/93.8 s,
  FR 27.9/50.5/101.4 s, ZH 29.4/54.0/103.5 s); ZH anchors resolve exactly against edge-tts CJK
  word boundaries. Silent drafts (EN/FR/ZH) also 0/0. Contact sheets inspected in all three
  languages, draft and final (cards clear the counter and the term under every frame, tags clear
  the headlines, question cards clear all text).
- `tools/test_site.py` against `serve.py docs 8090` after `build_site.py --repo
  ../eda-learning-lab07` and the three `build_player.py` runs: **272 checks, 0 failed**
  (EN 85, FR 85, ZH 85, static 17) — including every part-4 check in every language
  (`#part-4` opens, language links carry `#part-4`, part titles == `part_titles`, no console
  errors, `__lesson.errors` empty, `match.dataDiffer = 0`, subtitles menu, Sounds button,
  audio 200). Log: `build/lessons/part-4/test-site-final.log`.
- Server stopped after the run. Nothing committed or pushed.

## Build (from this repo's root, with `/home/capeur/eda-venv/bin/python`)

```bash
SK=~/.vibe/skills/lesson-animator
PY=/home/capeur/eda-venv/bin/python
B=build/lessons/part-4
# data file (teacher clone, read-only): python3 examples/match_devices_check.py --json-dir <dir> -> sort_order.json
# silent drafts (storyboard checking before the voices exist)
$PY $SK/scripts/draft_timing.py --transcript <EN transcript> --slides 21-25 --lang en --storyboard lessons/part-4/storyboard.json \
    --repo ../eda-learning-lab07 --out-audio $B/draft-en.m4a --out-timing $B/timing-draft-en.json
# ... same for fr (i18n/fr transcript) and zh (i18n/zh transcript)
$PY $SK/scripts/build_lesson.py --storyboard lessons/part-4/storyboard.json --timing $B/timing-draft-en.json \
    --audio $B/draft-en.m4a --lang en --out $B/draft-en --storage-key lab07-lesson-speed \
    --data $B/data/sort_order.json --fonts docs/fonts
$PY $SK/scripts/check_lesson.py $B/draft-en/index.html $B/draft-fr/index.html $B/draft-zh/index.html --sheets $B/check-draft
# voices (unset LD_LIBRARY_PATH first), then final builds with --subs, players, site:
#   voice_build.py --slides 21-25 --lang {en,fr,zh} --voice {en-US-AndrewMultilingualNeural,fr-FR-RemyMultilingualNeural,zh-CN-YunxiNeural} \
#     --rate=-4% --workdir .cache/voice --out-audio $B/lesson-<lang>.m4a --out-timing $B/timing-<lang>.json
#   subs_build.py --transcript i18n/zh/.../transcript.md --slides 21-25 --lang zh --against $B/timing-en.json --out $B/subs-zh.json
#   build_lesson.py ... --out docs/{,fr/,zh/}lessons/part-4 --subs <other languages>   (exact argv in docs/*/lessons/part-4/build-cmd.json)
#   build_player.py --lessons docs/{,fr/,zh/}lessons ...                              (exact argv in docs/*/lessons/build-cmd.json)
#   build_site.py --repo ../eda-learning-lab07 && serve.py docs 8090 && tools/test_site.py
```
