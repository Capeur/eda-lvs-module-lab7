# Part 3 — The flipped pair (slides 17–20, scene `match`)

Stage 5b lesson part for learn_lvs Lab 07 (`device-match`). One storyboard drives EN, FR and ZH;
every animation is anchored to a word (or a slide boundary) in each language.

## Inputs

| Input | Value |
|---|---|
| Transcript EN | `../../../eda-learning-lab07/courses/learn_lvs/module03-01-device-match/transcript.md` (teacher clone, read-only) |
| Transcript FR | `../../i18n/fr/module03-01-device-match/transcript.md` (this repo) |
| Transcript ZH | `../../i18n/zh/module03-01-device-match/transcript.md` (this repo) |
| Slide range | slides **17–20** (21 spoken sentences, identical count per slide in EN/FR/ZH — checked by `tools/check_sentences.py` and `build_site.py`) |
| Voice source | A) new voice: `voice_build.py` (EN `en-US-AndrewMultilingualNeural`, FR `fr-FR-RemyMultilingualNeural`, ZH `zh-CN-YunxiNeural`, `--rate=-4%`, workdir `.cache/voice`, `LD_LIBRARY_PATH` unset) |
| Lab data | `../../build/lessons/part-3/data/type_flip.json` — the `type_flip` instance (layout X1 is **nmos** but bound to mp1 (**pmos**); X0→mn1 unchanged; golden count=1, mismatchCount=1, the mismatch entry's `type` is **nmos** — the layout device's), emitted by `examples/match_devices_check.py --json-dir` in the teacher clone |
| Output | `../../docs/lessons/part-3/` (EN), `../../docs/fr/lessons/part-3/` (FR), `../../docs/zh/lessons/part-3/` (ZH) |
| Plan | `../../../tools/lab07-notes/LESSON_PLANS.md` → "Part 3 — The flipped pair" |
| Boundaries | `../../../tools/lvs-synthesis/CURRICULUM_MAP.md` (Lab 07 row + binding detail) |

## What this part teaches (and what it deliberately does not)

- Opens by **answering Part 2's closing question** (slide 17 narration: "Mismatch: the two types
  differ."), then works the flipped pair: the ✗ verdict, the counters (1 matched · 1 mismatch),
  the verdict entry (its `type` field records the layout device's type), and the name-only
  pitfall ("a name-only check would have waved this pair through").
- **Zero overlap** (curriculum gate b): the Lab 06 binding table is only *referenced* (the arrows
  carry over from Part 2 via `bind: 1` in `initial`); the Part 2 type rule is *applied*, never
  re-taught (q1's hint says "recall whose" — one clause, no re-explanation).
- **N+1 ban** (gate d): no pin-connectivity, net-compare, `lvsCompare`/`lvsEngine` or benchmark
  concept appears anywhere in narration, overlays, questions or scene strings. The closing
  question previews **Part 4's code-point order**, which Lab 07 owns (curriculum map, owned
  concept 4) — not a Lab 08 leak. The Lab 08 Handoff hook belongs to Part 5.
- Owned concepts taught here (Lab 07 exclusive): the per-pair verdict on a flipped type; the
  `matched[]`/`mismatches[]` partition on a 1·1 instance; the entry's `type` = the layout
  device's type (R2); the name-only pitfall.

## Storyboard design notes

- **Timeline** (plan-faithful): `camera pair:X1` + `hl [X1, mp1]` on *layout* (S17 sen 2 — for
  this 2-device instance `pair:X1` resolves to exactly `full`, as in Part 2); `verdicts: 1` on
  *matched* (S17 sen 6 — reveals X0's ✓ first, code-point order X0 < X1); `verdicts: 2` +
  `camera full` + `hl []` on *did* (S17 sen 7 — reveals X1's ✗); `hl [X1, mp1]` on *type*
  (S18 sen 11); `hl []` on *binding* (S19 sen 14); `dim 0.25` at `slide:20:end` for the closing
  card. Counter show window `@matched → end` (1·0, then 1·1); widget at `x:36, y:84` (Part 2's
  value, for clearance from the centered cards).
- **Two mid-part Pause & Predict checkpoints** (auto-lab standing UI requirements items 3–4), in
  addition to the closing question, each a non-trivial **pre-reveal** prediction inside a
  synthesized **3.0 s silence** (`pauses` after the anchor's sentence), card window 2.2 s
  (`@anchor+0.7 → @anchor+2.9`), scene dimmed to 0.25 for exactly that window (dim keys at
  `@anchor` and `@anchor+2.9`) so the centered card never covers a device card (dimmed cards,
  opacity < 0.6, are excluded from `boxes()`):
  - **q0** at `@pmos3+0.7` — anchor `pmos3` = the word *pmos* with `edge: "end"`, i.e. the end of
    slide 17 sentence 3 ("The schematic side is pmos." / « Le côté schéma est pmos. » /
    « 原理图一侧是 pmos。 » — all three languages end the sentence with *pmos*). *Predict both
    final counters before the verdicts appear.* Spoken so far: the X1↔mp1 types differ (S1–S3);
    NOT yet spoken: X0↔mn1's verdict and both counts (S6–S9 reveal them). No overlay active at
    the checkpoint contains the answer (headline "Mismatch" carries no number; the counter is
    hidden until `@matched`; no verdict badge is revealed). Non-trivial: requires reading X0's
    and mn1's badges (both nmos) and combining with the known X1 failure.
  - **q1** at `@entryEnd+0.7` — anchor `entryEnd` = the last word of slide 18 sentence 10 with
    `edge: "end"` (EN *pair* / FR *paire* / ZH *条目*). *Predict the failed entry's type-field
    value before it is shown.* Sentence 11 ("Its type field says nmos.") and the tag overlay
    (anchored at `@type`, inside sentence 11) both come after the card window. Non-trivial:
    applies the Part 2 rule (the entry records the layout device's type) to this instance
    (X1's badge = nmos) against the pmos/both distractors.
  - Anchor→sentence mappings verified in all three languages with a probe replicating the
    engine's `findWords` (joined normalized words, nth occurrence): 9 anchors × 3 languages, all
    on the intended sentences (layout→S2, pmos3→S3 end, matched→S6, did→S7, entryEnd→S10 end,
    type→S11, binding→S14, name→S17, guess→S20 sen 1). ZH disambiguations: `matched` = « 匹配了 »
    (plain « 匹配 » would hit « 不匹配 » in S1/S5/S9 first), `did` = « 没有 ».
- **Closing question** at `slide:20:end+0.3` (plan-exact): "Four bound pairs wait in a file,
  listed x1, X2, X10, A0. Which is checked first?" — answered by Part 4. Reaction targets use
  `X0` (the plan's Wish 5: A0/X10/x1 do not exist in this instance). The S20 headline sub
  invites the bench click on X1 (anchored on *guess*), flipping X1 back to pmos live — the
  mismatch disappears and the counters return to 2·0.
- **Overlays**: one headline per slide (top-left, x 3 / y 4); `tag` "type = nmos — the layout
  device's type" from `@type` (S18 sen 11) at x 37 / y 16 (inter-column gap, below the headline
  band); `tag` "a name-only check would pass this pair" from `@name` (S19 sen 17) at x 3 / y 72
  (bottom-left, clear of the counter at y 84).
- **Claims** (7): the plan's 3 (two pair verdicts + matched/mismatches counts) plus the 4
  per-device type claims (the narration and the q0 reply state each device's type — hard rule 1).
  All recomputed from the data file, 0-DELTA both ways (checker: "6 entry(ies) … all equal").
- **Deviations from LESSON_PLANS.md** (each deliberate, none structural):
  1. The plan's S19 `stamp` overlay became a `tag`: the engine's stamp style (6cqw uppercase,
     rotated −9°) provably cannot hold a 38-char sentence — the first draft produced 12 warnings
     (runs off the stage, covers nodes X0/X1 and the match counter). Same text, compact tag
     style, bottom-left. The FR text was shortened at integration to « le nom seul laisserait
     passer cette paire » (same meaning, fits the band).
  2. The S18 tag sits at y 16 instead of y 8: at y 8 it overlapped the S18 headline
     (text-over-text warning in EN and FR drafts).
  3. Two `dim` key pairs added around the mid-part cards (the plan predates the standing
     checkpoints requirement; Part 2 made the same addition).
- **Localization routing** (auto-lab SKILL.md, Model Routing): storyboard design, anchors
  (EN/FR/ZH words verified against the three transcripts), checkpoint placement and all
  debugging stayed in this Flash session; the 37 FR/ZH display strings were delegated to the
  lab-localizer subagent (purely mechanical translation, terminology matched to the transcripts
  and Part 2's established display usage) and integrated + verified here. Integration repairs
  made in this session: the FR name-only tag shortened (deviation 1); no other changes needed.

## Site integration notes (Stage 5b, part 3)

- **`i18n/strings.py` + `strings_fr.json` + `strings_zh.json` `part_titles[2]` were synced to
  this part's storyboard title** ("The flipped pair" / "La paire inversée" / "翻转的那一对";
  the Stage-5 placeholder was "One flipped type" / "Un type inversé" / "一个被翻转的类型").
  `tools/test_site.py` enforces player titles == `part_titles`.
- **Restart the docs server after every `build_site.py` run**: `serve.py` chdirs into `docs/`,
  which the rebuild deletes and recreates.

## Verification results (this build)

- `check_lesson.py` on `docs/lessons/part-3`, `docs/fr/lessons/part-3`, `docs/zh/lessons/part-3`
  (real voice timings, `words: exact` for EN en-US-AndrewMultilingualNeural / FR
  fr-FR-RemyMultilingualNeural / ZH zh-CN-YunxiNeural, `--rate=-4%`): **0 errors, 0 warnings**
  on all three; claims 7/7; the data file's match block recomputed all-equal both ways
  (6 entries); 3 checkpoints per language inside the synthesized silences; ZH anchors resolve
  exactly against edge-tts CJK word boundaries. Silent drafts (EN/FR/ZH) also 0/0. Contact
  sheets inspected in all three languages (cards clear the counter under every card, tags clear
  the headlines).
- `tools/test_site.py` against `serve.py docs 8090` after `build_site.py --repo
  ../eda-learning-lab07` and the three `build_player.py` runs: **254 checks, 0 failed**
  (EN 79, FR 79, ZH 79, static 17) — including every part-3 check in every language
  (`#part-3` opens, language links carry `#part-3`, part titles == `part_titles`, no console
  errors, `__lesson.errors` empty, `match.dataDiffer = 0`, subtitles menu, Sounds button,
  audio 200). Log: `build/lessons/part-3/test-site-final.log`.
- Server stopped after the run. Nothing committed or pushed.

## Build (from this repo's root, with `/home/capeur/eda-venv/bin/python`)

```bash
SK=~/.vibe/skills/lesson-animator
PY=/home/capeur/eda-venv/bin/python
B=build/lessons/part-3
# data file (teacher clone, read-only): python3 examples/match_devices_check.py --json-dir <dir> -> type_flip.json
# silent drafts (storyboard checking before the voices exist)
$PY $SK/scripts/draft_timing.py --transcript <EN transcript> --slides 17-20 --lang en --storyboard lessons/part-3/storyboard.json \
    --repo ../eda-learning-lab07 --out-audio $B/draft-en.m4a --out-timing $B/timing-draft-en.json
# ... same for fr (i18n/fr transcript) and zh (i18n/zh transcript)
$PY $SK/scripts/build_lesson.py --storyboard lessons/part-3/storyboard.json --timing $B/timing-draft-en.json \
    --audio $B/draft-en.m4a --lang en --out $B/draft-en --storage-key lab07-lesson-speed \
    --data $B/data/type_flip.json --fonts docs/fonts
$PY $SK/scripts/check_lesson.py $B/draft-en/index.html $B/draft-fr/index.html $B/draft-zh/index.html --sheets $B/check-draft
# voices (unset LD_LIBRARY_PATH first), then final builds with --subs, players, site:
#   voice_build.py --slides 17-20 --lang {en,fr,zh} --voice {en-US-AndrewMultilingualNeural,fr-FR-RemyMultilingualNeural,zh-CN-YunxiNeural} \
#     --rate=-4% --workdir .cache/voice --out-audio $B/lesson-<lang>.m4a --out-timing $B/timing-<lang>.json
#   subs_build.py --transcript i18n/zh/.../transcript.md --slides 17-20 --lang zh --against $B/timing-en.json --out $B/subs-zh.json
#   build_lesson.py ... --out docs/{,fr/,zh/}lessons/part-3 --subs <other languages>   (exact argv in docs/*/lessons/part-3/build-cmd.json)
#   build_player.py --lessons docs/{,fr/,zh/}lessons ...                              (exact argv in docs/*/lessons/build-cmd.json)
#   build_site.py --repo ../eda-learning-lab07 && serve.py docs 8090 && tools/test_site.py
```
