# Part 1 — A binding is only a claim (slides 1–7, scene `match`)

Stage 5b lesson part for learn_lvs Lab 07 (`device-match`). One storyboard drives EN, FR and ZH;
every animation is anchored to a word (or a slide boundary) in each language.

## Inputs

| Input | Value |
|---|---|
| Transcript EN | `../../../eda-learning-lab07/courses/learn_lvs/module03-01-device-match/transcript.md` (teacher clone, read-only) |
| Transcript FR | `../../i18n/fr/module03-01-device-match/transcript.md` (this repo) |
| Transcript ZH | `../../i18n/zh/module03-01-device-match/transcript.md` (this repo) |
| Slide range | slides **1–7** (33 spoken sentences, identical count per slide in EN/FR/ZH — checked by `tools/check_sentences.py`) |
| Voice source | A) new voice: `voice_build.py` (EN `en-US-AndrewMultilingualNeural`, FR `fr-FR-RemyMultilingualNeural`, ZH `zh-CN-YunxiNeural`, `--rate=-4%`, workdir `.cache/voice`) |
| Lab data | `../../build/lessons/part-1/data/tiny_lvs.json` — emitted by `examples/match_devices_check.py --json-dir` in the teacher clone (canonical `tiny_lvs` instance: schematic mn1 nmos / mp1 pmos, layout X0 nmos / X1 pmos, binding X0→mn1, X1→mp1, golden matched=2 / mismatches=0) |
| Output | `../../docs/lessons/part-1/` (EN), `../../docs/fr/lessons/part-1/` (FR), `../../docs/zh/lessons/part-1/` (ZH) |
| Plan | `../../../tools/lab07-notes/LESSON_PLANS.md` → "Part 1 — A binding is only a claim" |
| Boundaries | `../../../tools/lvs-synthesis/CURRICULUM_MAP.md` (Lab 07 row + binding detail) |

## What this part teaches (and what it deliberately does not)

- Opens with the **Lab 06 intro bridge** (curriculum gate a): slide 1 narration — "In Lab six you bound
  every layout device to a schematic name. But a binding is only a claim."
- **Zero overlap** (gate b): the binding table is *referenced* in one sentence (slide 4: "Lab six already
  bound X0 to mn1, and X1 to mp1. We take that table as given. This lab never rebuilds it.") and shown as
  arrows; it is never rebuilt, and no Lab 02/05/06 widget is reproduced.
- **N+1 ban** (gate d): no pin-connectivity, net-compare, `lvsCompare`/`lvsEngine` or benchmark concept
  appears anywhere in narration, overlays, questions or scene strings. (The Lab 08 handoff hook belongs to
  Part 5, per the curriculum map.)
- No verdict is revealed in this part (the type check is Part 2), so the matched/mismatch counter stays
  hidden; the bench (click a layout card to flip its type) is always on, as in every match-scene part.

## Storyboard design notes

- **Timeline** (plan-faithful): `hl` rings the four cards on the thesis word *claim* (S1, "a binding is only
a claim" — anchored on S3's *claim*, not S1's *kinds*: the fast ZH pace put a *kinds* key 0.25 s after the
  initial key, tripping the checker's moves-cut-short warning), the schematic
  column on *schematic* (S2/S3), the layout column on *layout* (S2/S3); `bind: 1` draws the binding arrows
  on *bound* (S4); `hl` clears on *type* (S6). Camera stays `full` (for a 2-device instance `pair:` shots
  resolve to ≈ full anyway).
- **Two mid-part Pause & Predict checkpoints** (auto-lab standing UI requirements items 3–4), in addition
  to the closing question, each a non-trivial **pre-reveal** prediction:
  - **q0** at `slide:3:end+0.7` — *predict the binding table* before slide 4 reveals it (no arrow drawn
    yet, pairs never spoken, not in any slide title). Reveal: slide 4 narration + arrows on *bound*.
  - **q1** at `slide:4:end+0.7` — *predict what the check compares* ("agree on what?") before slides 5–6
    reveal the type (the word *type* is not spoken before slide 5 in EN/FR/ZH — verified by grep).
  - Each checkpoint sits inside a synthesized **3.0 s silence** (`pauses` after slide 3 / slide 4) so its
    card window (`slide:N:end+0.7` → `slide:N+1`) is 2.3 s — above the checker's 2 s short-text floor —
    with the scene dimmed to 0.25 for exactly that window (dim keys at `slide:N:end` and `slide:N+1`), so
    the centered card never covers a device card in the checker's collision test.
- **Closing question** at `slide:7:end+0.3` (plan-exact): "The binding says X1 is mp1. Is that name enough
  for a match?" — answered by Part 2.
- **Terms**: `Binding` (from *bound*, S4 — "a name claim, built in Lab 06", one-sentence reference) and
  `Match` (from *type*, S6 — "binding plus equal type"), both bottom-left (x 3, y 72) clear of the cards.
- **Claims**: per-device types for all four devices + `{matched: 2, mismatches: 0}`, recomputed by the
  engine from the data file (0-DELTA both ways).
- **Deviations from LESSON_PLANS.md**: (1) `hl` rings also fire on S1 *claim* and S2 *schematic*/*layout*
  so the picture changes at least every ~10 s in the hook slides (design-rules rhythm); the plan's S3 keys
  are kept. (2) The two mid-part checkpoints are added on top of the plan's closing card (standing UI
  requirements items 3–4). (3) Reactions are anim-only (pulse/shake on device cards), as in
  `examples/match-demo/`.

## Build (from this repo's root, with `/home/capeur/eda-venv/bin/python`)

```bash
SK=~/.vibe/skills/lesson-animator
PY=/home/capeur/eda-venv/bin/python
B=build/lessons/part-1
# silent drafts (storyboard checking before the voices exist)
$PY $SK/scripts/draft_timing.py --transcript <EN transcript> --slides 1-7 --lang en --storyboard lessons/part-1/storyboard.json \
    --repo ../eda-learning-lab07 --out-audio $B/draft-en.m4a --out-timing $B/timing-draft-en.json
# ... same for fr (i18n/fr transcript) and zh (i18n/zh transcript)
$PY $SK/scripts/build_lesson.py --storyboard lessons/part-1/storyboard.json --timing $B/timing-draft-en.json \
    --audio $B/draft-en.m4a --lang en --out $B/draft-en --storage-key lab07-lesson-speed \
    --data $B/data/tiny_lvs.json --fonts docs/fonts
$PY $SK/scripts/check_lesson.py $B/draft-en/index.html ... --sheets $B/check
# voices (unset LD_LIBRARY_PATH first), then final builds with --subs, players, site — see HOW_IT_WAS_MADE.md
```
