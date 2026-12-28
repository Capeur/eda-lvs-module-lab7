# Part 2 — The type check, worked on the inverter (slides 8–16, scene `match`)

Stage 5b lesson part for learn_lvs Lab 07 (`device-match`). One storyboard drives EN, FR and ZH;
every animation is anchored to a word (or a slide boundary) in each language.

## Inputs

| Input | Value |
|---|---|
| Transcript EN | `../../../eda-learning-lab07/courses/learn_lvs/module03-01-device-match/transcript.md` (teacher clone, read-only) |
| Transcript FR | `../../i18n/fr/module03-01-device-match/transcript.md` (this repo) |
| Transcript ZH | `../../i18n/zh/module03-01-device-match/transcript.md` (this repo) |
| Slide range | slides **8–16** (38 spoken sentences, identical count per slide in EN/FR/ZH — checked by `tools/check_sentences.py`) |
| Voice source | A) new voice: `voice_build.py` (EN `en-US-AndrewMultilingualNeural`, FR `fr-FR-RemyMultilingualNeural`, ZH `zh-CN-YunxiNeural`, `--rate=-4%`, workdir `.cache/voice`) |
| Lab data | `../../build/lessons/part-2/data/tiny_lvs.json` — same canonical `tiny_lvs` instance as Part 1 (schematic mn1 nmos / mp1 pmos, layout X0 nmos / X1 pmos, binding X0→mn1, X1→mp1, golden matched=2 / mismatches=0), emitted by `examples/match_devices_check.py --json-dir` in the teacher clone |
| Output | `../../docs/lessons/part-2/` (EN), `../../docs/fr/lessons/part-2/` (FR), `../../docs/zh/lessons/part-2/` (ZH) |
| Plan | `../../../tools/lab07-notes/LESSON_PLANS.md` → "Part 2 — The type check, worked on the inverter" |
| Boundaries | `../../../tools/lvs-synthesis/CURRICULUM_MAP.md` (Lab 07 row + binding detail) |

## What this part teaches (and what it deliberately does not)

- Opens by **answering Part 1's closing question** (slide 8 narration: "No: a name alone is not a
  match."), then teaches the tool's second question — the type check — on the canonical inverter.
- **Zero overlap** (curriculum gate b): the Lab 06 binding table is only *referenced* (the arrows
  carry over from Part 1 via `bind: 1` in `initial`); it is never rebuilt, and no Lab 02/05/06
  widget is reproduced.
- **N+1 ban** (gate d): no pin-connectivity, net-compare, `lvsCompare`/`lvsEngine` or benchmark
  concept appears anywhere in narration, overlays, questions or scene strings. (The Lab 08 handoff
  hook belongs to Part 5, per the curriculum map.)
- Owned concepts taught here (Lab 07 exclusive): the verdict entry `{layout, schematic, type, ok}`;
  the type field records the **layout** device's type; the `matched[]`/`mismatches[]` partition and
  the two counters; both canonical pairs worked verdict by verdict.

## Storyboard design notes

- **Timeline** (plan-faithful): camera `pair:X1` on *second* (S8 — resolves to exactly `full` for
  this 2-device instance, columns span 880 px + margins > 960 px); `verdicts: 1` + `hl [X0, mn1]`
  on *first* (S13), `verdicts: 2` + `hl [X1, mp1]` on *second* (S14) — verdicts reveal one pair at
  a time in code-point order (X0 before X1), exactly the order the narration teaches; `hl` clears
  on *two* (S15). Counter show window from `@first` to end (1·0, then 2·0).
- **Two mid-part Pause & Predict checkpoints** (auto-lab standing UI requirements items 3–4), in
  addition to the closing question, each a non-trivial **pre-reveal** prediction:
  - **q0** at `slide:10:end+0.7` — *whose type does the verdict entry record when the two sides
    disagree?* Slide 10 has revealed the four fields (layout, schematic, type, ok) but not whose
    type the single `type` field holds; slide 11 reveals it (the layout device's). Verified: no
    sentence of slides 8–10 states the answer, and no overlay active at the checkpoint contains it.
  - **q1** at `slide:12:end+0.7` — *predict both final counter values* (matched / mismatches)
    before the pairs are worked. Slides 8–12 speak no counter value; the counter widget is hidden
    until `@first` (S13) and no verdict badge is revealed yet; slides 13–15 then work both pairs
    and reveal 2·0. Non-trivial: requires cross-referencing both binding arrows with all four
    type badges.
  - Each checkpoint sits inside a synthesized **3.0 s silence** (`pauses` after slide 10 / slide 12)
    so its card window (`slide:N:end+0.7` → `slide:N+1`) is 2.3 s — above the checker's 2 s
    short-text floor — with the scene dimmed to 0.25 for exactly that window (dim keys at
    `slide:N:end` and `slide:N+1`), so the centered card never covers a device card in the
    checker's collision test (dimmed cards, opacity < 0.6, are excluded from `boxes()`).
- **Closing question** at `slide:16:end+0.3` (plan-exact): "What if X1's type were flipped to
  nmos? Would X1 ↔ mp1 still match?" — answered by Part 3. The S16 headline sub invites the bench
  click on the X1 card (anchored on *flipped*), the existing-feature way to show the flip.
- **Overlays**: one headline per slide (top-left, x 3 / y 4); `term` "Verdict — one entry per bound
  pair" bottom-left (x 3 / y 72, below the cards which end at y 66.3 %); `tags` with the four entry
  fields popping in one by one on their spoken words in S10 sentence 3, stacked in the inter-column
  gap (x 37 / y 8 — the gap x 35.4–64.6 % is free of device cards at every camera, and all cameras
  in this part resolve to `full`).
- **Claims** (7): the plan's 3 (two pair verdicts + matched/mismatches counts) plus the 4 per-device
  type claims (the narration states each device's type on S13/S14; hard rule 1 — every stated fact
  is engine-recomputed). All recomputed from the data file, 0-DELTA both ways.
- **Deviations from LESSON_PLANS.md** (each deliberate, none structural):
  1. S12 headline is "The **lists** and **counters**" instead of the plan's "Two **lists**":
     standing UI requirement item 4 forbids a number word in the overlay above a checkpoint card
     whose answer is numeric (q1 predicts the counter values); "two" in S12 narration refers to the
     counters, not their values, but the headline is reworded to keep the pre-reveal unambiguous.
  2. Two small `hl` accents added on S9 (*nmos* → ring mn1/X0, *pmos* → ring mp1/X1) so the picture
     changes with the narration's nmos-vs-pmos contrast (design-rules rhythm: a change every 5–10 s);
     `hl` clears at `slide:10`.
  3. Counter widget at `y: 84` instead of the plan's `y: 80`: clearance between the centered closing
     question card (which can grow tall in FR) and the counter that stays visible to `end`.
  4. The plan's optional `highlight` show windows are not used — the timeline `hl` keys already ring
     the same cards (part-1 made the same choice).
  5. The S12 headline window ends at `slide:12:end` (not `slide:13`): in FR the q1 card grows tall
     enough (long question text) to reach the headline band, so the headline now fades out as the
     scene dims for the checkpoint — it never coexists with the q1 card in any language.
- **Localization routing**: storyboard design, anchors (EN/FR/ZH words verified against the three
  transcripts) and checkpoint placement were done in the Flash session; the FR/ZH display strings
  were delegated to the lab-localizer subagent (purely mechanical translation) and integrated +
  verified here (`check_lesson.py` 0 errors / 0 warnings on EN, FR and ZH). Integration repairs
  made in the Flash session: FR "slide" → "diapositive" (part-1's established FR display usage)
  and the ZH S12 headline dropped "两个" (same item-4 reason as deviation 1).

## Site integration notes (Stage 5b, part 2)

- **`i18n/strings.py` + `strings_fr.json` + `strings_zh.json` `part_titles[1]` were synced to this
  part's storyboard titles** ("The type check, worked on the inverter" / "La vérification du type,
  sur l'onduleur" / "类型检查：在反相器上演练"). `tools/test_site.py` enforces player titles ==
  `part_titles` (and the countdown box naming the next part); the Stage-5 list held abbreviated
  placeholders ("The type decides"). Convention for the remaining parts: when a part is built,
  sync its `part_titles` entry to the storyboard title in all three strings files.
- **Restart the docs server after every `build_site.py` run**: `serve.py` chdirs into `docs/`,
  which the rebuild deletes and recreates — a server started before the rebuild answers every
  request with `FileNotFoundError`/`ERR_EMPTY_RESPONSE`.

## Verification results (this build)

- `check_lesson.py` on `docs/lessons/part-2`, `docs/fr/lessons/part-2`, `docs/zh/lessons/part-2`
  (real voice timings, `words: exact` for EN en-US-AndrewMultilingualNeural / FR
  fr-FR-RemyMultilingualNeural / ZH zh-CN-YunxiNeural, `--rate=-4%`): **0 errors, 0 warnings** on
  all three; claims 7/7; the data file's match block recomputed all-equal both ways; ZH anchors
  resolve exactly against edge-tts CJK word boundaries. Silent drafts (EN/FR/ZH) also 0/0.
- `tools/test_site.py` against `serve.py docs 8090` after `build_site.py --repo
  ../eda-learning-lab07` and the three `build_player.py` runs: **236 checks, 0 failed**
  (EN 73, FR 73, ZH 73, static 17) — including every part-2 check in every language
  (`#part-2` opens, countdown auto-loads part 2, no console errors, `__lesson.errors` empty,
  `match.dataDiffer = 0`, subtitles menu, audio 200). Log: `build/lessons/part-2/test-site-final.log`.
- Server stopped after the run. Nothing committed or pushed.

## Build (from this repo's root, with `/home/capeur/eda-venv/bin/python`)

```bash
SK=~/.vibe/skills/lesson-animator
PY=/home/capeur/eda-venv/bin/python
B=build/lessons/part-2
# silent drafts (storyboard checking before the voices exist)
$PY $SK/scripts/draft_timing.py --transcript <EN transcript> --slides 8-16 --lang en --storyboard lessons/part-2/storyboard.json \
    --repo ../eda-learning-lab07 --out-audio $B/draft-en.m4a --out-timing $B/timing-draft-en.json
# ... same for fr (i18n/fr transcript) and zh (i18n/zh transcript)
$PY $SK/scripts/build_lesson.py --storyboard lessons/part-2/storyboard.json --timing $B/timing-draft-en.json \
    --audio $B/draft-en.m4a --lang en --out $B/draft-en --storage-key lab07-lesson-speed \
    --data $B/data/tiny_lvs.json --fonts docs/fonts
$PY $SK/scripts/check_lesson.py $B/draft-en/index.html ... --sheets $B/check-draft
# voices (unset LD_LIBRARY_PATH first), then final builds with --subs, players, site — see HOW_IT_WAS_MADE.md
```
