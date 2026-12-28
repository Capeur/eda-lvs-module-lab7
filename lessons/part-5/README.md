# Part 5 — What the verdict never checks (slides 26–33, scene `match`)

Stage 5b lesson part for learn_lvs Lab 07 (`device-match`) — the LAST of the five parts.
One storyboard drives EN, FR and ZH; every animation is anchored to a word (or a slide
boundary) in each language.

## Inputs

| Input | Value |
|---|---|
| Transcript EN | `../../../eda-learning-lab07/courses/learn_lvs/module03-01-device-match/transcript.md` (teacher clone, read-only) |
| Transcript FR | `../../i18n/fr/module03-01-device-match/transcript.md` (this repo) |
| Transcript ZH | `../../i18n/zh/module03-01-device-match/transcript.md` (this repo) |
| Slide range | slides **26–33** (37 spoken sentences, identical count per slide in EN/FR/ZH — 4/3/8/5/5/6/3/3, checked by `tools/check_sentences.py` and `build_site.py`) |
| Voice source | A) new voice: `voice_build.py` (EN `en-US-AndrewMultilingualNeural`, FR `fr-FR-RemyMultilingualNeural`, ZH `zh-CN-YunxiNeural`, `--rate=-4%`, workdir `.cache/voice`, `LD_LIBRARY_PATH` unset) |
| Lab data | `../../build/lessons/part-5/data/unbound_device.json` — the `unbound_device` instance (the canonical inverter **plus** an unbound layout device X2 (nmos) and an unbound schematic device mn2 (nmos); binding X0→mn1, X1→mp1 only; golden identical to `tiny_lvs`: count=2, mismatchCount=0), emitted by `examples/match_devices_check.py --json-dir` in the teacher clone (regenerated with `PYTHONDONTWRITEBYTECODE=1`; byte-identical to the part-4 copy) |
| Output | `../../docs/lessons/part-5/` (EN), `../../docs/fr/lessons/part-5/` (FR), `../../docs/zh/lessons/part-5/` (ZH) |
| Plan | `../../../tools/lab07-notes/LESSON_PLANS.md` → "Part 5 — Ignored devices, clean errors, and what comes next" |
| Boundaries | `../../../tools/lvs-synthesis/CURRICULUM_MAP.md` (Lab 07 row + binding detail) |

## What this part teaches (and what it deliberately does not)

- Opens by **answering Part 4's closing question** (slide 26 sentence 1: "Nothing: a device
  with no entry is simply ignored."), then teaches the edge cases Lab 07 owns: unbound
  devices are ignored (neither matched nor a mismatch — the two extra cards render with
  **no binding arrow**, the existing visual for "ignored"), the counters stay 2·0, a
  **dangling reference** stops the run before any verdict with a clean error naming the
  culprit (the exact checker message appears as a tag when the narration says it), an
  **empty binding table** is valid (0/0, no crash), a recap glossary, the browser-lab /
  Python-track try-it slide, and the limit of the verdict: **types only, never pins**.
- **Clean Handoff (curriculum gate c)**: slide 33 closes with the Lab 08 hook — narration
  ("That limit is exactly what the next lab solves. Lab eight checks pin connectivity after
  renaming."), the headline sub (pops on "eight"/"huit"/"08"), and the closing card's
  correct reply ("**Lab eight checks pin connectivity after renaming.**").
- **Zero overlap** (gate b): the Lab 06 binding table is only *referenced* (arrows carry
  over via `bind: 1` in `initial`); the Part 2 type rule is *applied*, never re-taught;
  the closing card's "names" distractor reply references Lab 06 in one sentence.
- **N+1 ban** (gate d): no `net_mismatch`/`pin_missing`/`device_type` compare entries, no
  `matchedNets`, no `lvsCompare`/`lvsEngine` concepts, no Compare/Engine buttons, no
  benchmark metrics anywhere in narration, overlays, questions or scene strings. The only
  Lab 08 mention is the designed Handoff hook itself.
- Owned concepts taught here (Lab 07 exclusive): unbound-devices-ignored, dangling
  reference → clean up-front error naming the id, empty table valid (0/0), and the
  type-only limit of the verdict.

## Storyboard design notes

- **Instance geometry** (measured on the built pages, all languages): 3 rows per column →
  cards at y 29.6/49.3/68.9 % (h 17.0 %, bottom row ends 85.9 %), schematic column
  x 4.2–35.4 %, layout column x 64.6–95.8 %; the inter-column gap x 35.4–64.6 % is
  card-free at every height; binding arrows cross the gap at the row mid-heights
  (≈38 % and ≈58 %). Counter widget at `x:64, y:3` (top-right; measured box EN 28.1 % /
  FR 31.7 % wide, 16.1 % tall — clears every headline: widest is FR "Les compteurs ne
  bougent pas" at 58 % wide, right edge 61 % < 64 %).
- **Timeline**: `hl [X2, mn2]` on `@unbound26` (S26 sen 3 — the sentence that introduces
  the extra cards; moved from the plan's sen-1 anchor because the ZH draft resolves any
  sen-1 anchor to the sentence start, 0.25 s after `initial`, shorter than the 0.4 s hl
  move — deviation documented); q0 card window dim 0.25 at `@q0` / dim 1 at `@q0+2.9`;
  `verdicts "all"` + `hl []` on `@stays` (S27 sen 5, "The count stays two" — both ✓ land
  together because the sentence states the final count); `hl [X2, mn2]` again on `@asIf`
  (S27 sen 7, "Exactly as if the extra devices were not there") and `hl []` on `@worse`
  (S28 sen 8); q1 card window dim 0.25 at `@q1` / dim 1 at `@q1+2.9`; dim 0.12 at
  `@remember` (S30, under the recap vocab) / dim 1 at `slide:31`; dim 0.25 at
  `slide:33:end` (under the closing card). No camera keys (the plan has none; pair shots
  clamp to FULL on wide instances — parts 2–4 documented the same).
- **Counter**: one show window `@stays → end`. Note (engine v5.14.0 semantics, verified in
  `lesson-engine.js`): once the first verdict is revealed the counter auto-shows whenever
  no window is active, so it stays visible from S27 on — position (top-right) was chosen
  to clear every overlay and all three question cards (part-4 proven position).
- **Two mid-part Pause & Predict checkpoints** (auto-lab standing UI requirements items
  3–4), in addition to the closing question, each a non-trivial **pre-reveal** prediction
  inside a synthesized **3.0 s silence** (`pauses`), scene dimmed to 0.25 for exactly the
  card window (2.2 s):
  - **q0** at `@q0+0.7` (`@q0` = last word of S26 sen 4, `edge:"end"`) — *"An extra card
    sits unbound on each side, with no arrow. Before the verdicts appear, predict both
    counters — matched and mismatches."* Options: 3·0 (type-alone misconception: X2 nmos
    ↔ mn2 nmos with no binding entry) / **2·0** (correct) / 2·1 (unbound-as-mismatch
    misconception, Part 4's closing distractor). Pre-reveal: no verdict revealed yet
    (`verdicts: 0` until `@stays` in S27 sen 5), counter hidden until then, and no counter
    value is spoken in S26 sen 1–4 (the *rule* "unbound = ignored" was just taught — the
    same rule-then-application pattern as Part 4's q0 — but the *values* require reading
    the bound pairs' type badges). Active overlay at the card: the S26 headline
    "**Ignored**" (states the rule, not the values).
  - **q1** at `@q1+0.7` (`@q1` = last word of S29 sen 16 "What if the binding table is
    empty?", `edge:"end"`) — *"The binding table is empty — zero entries, no arrows at
    all. Before the answer is spoken, predict what the tool does."* Options: a clean error
    like the dangling case (the tempting wrong answer right after S28) / **0 matched · 0
    mismatches — valid, no crash** (correct) / a raw crash. Pre-reveal: sen 17–20 (the
    reveal) are unspoken at the card; the S29 headline "**An empty** table" names the case
    only; the plan's S29 tags overlay was **moved after the card** (items pop on sen 18
    and sen 20 words) so it cannot leak the answer.
- **Closing question** at `slide:33:end+0.3` (plan-exact; the last part's card answers its
  own question — a recap, not a mid-part checkpoint, so item 4's pre-reveal rule does not
  apply): "Our verdict looks at types only. What does it **never** check?" → "The pins"
  (correct, reply carries the Handoff hook in bold) / "The types" / "The names".
- **Overlays**: one headline per slide (top-left, x 3 / y 4); S28 error text as a
  width-constrained `tag` (x 36, y 62, width 27 — lower inter-column gap, below both
  arrows; the plan's `stamp` was replaced because the stamp visual is a 6 cqw uppercase
  rotated display type whose measured box ran 80 %×68 % off the stage — deviation
  documented); S29 `tags` (x 36, y 62, width 27 — same lower-gap family, no time overlap
  with the S28 tag; moved from the plan's sen-16 anchor to sen 17+ so the q1 card comes
  first); S30 `vocab` (x 30, y 22, four items popping on sen 22–25 words, over the dimmed
  scene); S31 headline sub inviting the bench click (pops on "flipping"/"inverser"/"翻转");
  S32 `tag` "pins not checked" (x 3, y 89 — bottom band below the cards; plan's `stamp`
  replaced for the same reason); S33 headline sub carrying the Handoff hook (pops on
  "eight"/"huit"/"08").
- **Bench invite**: the S31 sub invites clicking a layout card to flip its type live —
  clicking **X1** (bound) makes a mismatch appear exactly as sen 29 narrates; clicking
  **X2** (unbound, the plan's learner try) flips its type but changes no verdict and no
  counter (R4 live) — both experiments are available; the sub wording stays generic so
  neither is prescribed.
- **Claims** (9): the plan's 5 (two pair verdicts + matched/mismatches counts + X2/mn2
  device types) plus the 4 remaining per-device type claims (hard rule 1 — the cards show
  every type badge). All recomputed from the data file, 0-DELTA both ways (checker:
  "6 entry(ies) … all equal").
- **Anchors** (18): all verified against the three transcripts with a probe replicating
  the engine's `findWords` (joined normalized words, nth occurrence) — each lands on the
  intended sentence in EN/FR/ZH. Disambiguations: `zeroCount` = `zero#2`/`zéro#2`/`0`
  (S29 sen 18's first "zero"; sen 17 holds hits #0/#1 in EN/FR, and ZH sen 18 uses the
  digit `0` while sen 17 uses `零`); `q0`/`q1` use `edge:"end"` on the last word of their
  sentence; `pins32` = first "pins"/"broches"/"引脚" (S32 sen 33; sen 34 holds hit #1).
- **Localization routing** (auto-lab SKILL.md, Model Routing): storyboard design, anchors,
  checkpoint placement and all debugging stayed in this Flash session; the FR/ZH display
  strings were delegated to the **lab-localizer** subagent for mechanical review against
  the FR/ZH transcripts and parts 1–4 terminology, then integrated and verified here
  (`check_lesson.py` 0/0 on all three languages).

## Site integration notes (Stage 5b, part 5)

- `i18n/strings.py` + `strings_fr.json` + `strings_zh.json` `part_titles[4]` already
  matched this part's storyboard title ("What the verdict never checks" / "Ce que le
  verdict ne vérifie jamais" / "判定从不检查什么"); no sync needed. `tools/test_site.py`
  enforces player titles == `part_titles`.
- Part 5 is the LAST part: the all-parts player lists five parts; after part 5 there is no
  next part to auto-advance to.
- **Restart the docs server after every `build_site.py` run**: `serve.py` chdirs into
  `docs/`, which the rebuild deletes and recreates.

## Build (from this repo's root, with `/home/capeur/eda-venv/bin/python`)

```bash
SK=~/.vibe/skills/lesson-animator
PY=/home/capeur/eda-venv/bin/python
B=build/lessons/part-5
# data file (teacher clone, read-only): PYTHONDONTWRITEBYTECODE=1 python3 examples/match_devices_check.py --json-dir <dir> -> unbound_device.json
# silent drafts (storyboard checking before the voices exist)
$PY $SK/scripts/draft_timing.py --transcript <EN transcript> --slides 26-33 --lang en --storyboard lessons/part-5/storyboard.json \
    --repo ../eda-learning-lab07 --out-audio $B/draft-en.m4a --out-timing $B/timing-draft-en.json
# ... same for fr (i18n/fr transcript) and zh (i18n/zh transcript)
$PY $SK/scripts/build_lesson.py --storyboard lessons/part-5/storyboard.json --timing $B/timing-draft-en.json \
    --audio $B/draft-en.m4a --lang en --out $B/draft-en --storage-key lab07-lesson-speed \
    --data $B/data/unbound_device.json --fonts docs/fonts
$PY $SK/scripts/check_lesson.py $B/draft-en/index.html $B/draft-fr/index.html $B/draft-zh/index.html --sheets $B/check-draft
# voices (unset LD_LIBRARY_PATH first), then final builds with --subs, players, site:
#   unset LD_LIBRARY_PATH; voice_build.py --slides 26-33 --lang {en,fr,zh} --voice {en-US-AndrewMultilingualNeural,fr-FR-RemyMultilingualNeural,zh-CN-YunxiNeural} \
#     --rate=-4% --workdir .cache/voice --out-audio $B/lesson-<lang>.m4a --out-timing $B/timing-<lang>.json
#   subs_build.py --transcript i18n/zh/.../transcript.md --slides 26-33 --lang zh --against $B/timing-en.json --out $B/subs-zh.json
#   build_lesson.py ... --out docs/{,fr/,zh/}lessons/part-5 --subs <other languages>   (exact argv in docs/*/lessons/part-5/build-cmd.json)
#   build_player.py --lessons docs/{,fr/,zh/}lessons ...                              (exact argv in docs/*/lessons/build-cmd.json)
#   build_site.py --repo ../eda-learning-lab07 && serve.py docs 8090 && tools/test_site.py
```

## Verification results (this build)

- Silent drafts (EN/FR/ZH, estimated words): `check_lesson.py` **0 errors, 0 warnings** on
  all three; claims 9/9; the data file's match block recomputed all-equal both ways
  (6 entries); 3 checkpoints per language inside the synthesized silences. Contact sheets
  and targeted frame screenshots inspected in all three languages (error tag and tags in
  the lower inter-column gap below both arrows, vocab over the dimmed scene clear of the
  counter, pins tag in the bottom band, handoff sub top-left, all three question cards
  clear of the counter).
- Final voice builds: `voice_build.py` EN `en-US-AndrewMultilingualNeural` / FR
  `fr-FR-RemyMultilingualNeural` / ZH `zh-CN-YunxiNeural`, `--rate=-4%`, workdir
  `.cache/voice`, `LD_LIBRARY_PATH` unset — all three completed exit 0, **words=exact**
  (edge-tts source, 37 sentences each, no empty word lists; EN 151.5 s, FR 173.8 s, ZH
  172.9 s, 32.9 s of pauses each). ZH subs built with `subs_build.py --against
  timing-en.json` (37 sentences lined up).
- Final pages (`docs/lessons/part-5`, `docs/fr/lessons/part-5`, `docs/zh/lessons/part-5`,
  each with `--subs` for the other two languages, ZH page voiced in ZH):
  `check_lesson.py` **0 errors, 0 warnings on all three** — claims 9/9, match block
  all-equal both ways (6 entries), 3 checkpoints per language inside the audio (EN
  16.1/63.4/148.6 s, FR 17.8/70.5/170.3 s, ZH 17.8/70.8/169.5 s), **ZH CJK anchors resolve
  exactly** against the real edge-tts word boundaries. Final contact sheets inspected in
  all three languages.
- Localization routing: the **lab-localizer** subagent reviewed 55 FR + 55 ZH display
  strings (read-only, markup-preserving) and returned **2 corrections**, both verified
  against the sources and integrated here: the S27 ZH headline now reads «计数器不**动**»
  (matching the ZH transcript slide-27 title «计数器不动») and the vocab item reads
  «绑定加类型相同» (matching part 1's wording for the same EN source). Structural scan
  clean: no missing fr/zh fields, markup-skeleton parity everywhere, correct-flag
  consistency on all three questions.
- Players: `build_player.py` × 3 — each lists **5 parts** (10.3 min EN / 11.7 min FR / ZH),
  no link-depth warnings (v5.9.2 rule).
- `build_site.py --repo ../eda-learning-lab07`: sentence check clean (149 sentences per
  language, same per slide), players detected in all three languages, lesson pages survive
  the rebuild.
- `tools/test_site.py` against `serve.py docs 8090`: **290 checks, 0 failed** (EN 91, FR
  91, ZH 91, static 17) — including all 18 part-5 checks (6 per language: no console
  error, `__lesson.errors` empty, `match.dataDiffer = 0` with 6 runs checked, subtitles
  menu, Sounds button, audio 200) and "lessons built: 5 of 5 parts". Log:
  `build/lessons/part-5/test-site-final.log`. Server stopped after the run.
- `viewport_audit.py <repo> --out tools/lab07-notes/logs/viewport_audit_stage5b`
  (hard gate after the part loop): **189 checks, 0 failed**, exit 0 — 36 h-overflow
  probes (portrait/landscape × light/dark × EN/FR/ZH × shell/player/lab, all 0 px),
  inside-iframe portrait + desktop transport + landscape theater assertions, the v5.11.0
  allow chain (`allow="autoplay; fullscreen; screen-wake-lock"` + `allowfullscreen` on
  both player and shell iframes), and the pseudo-fullscreen fallback with localized
  rotate hints and clean restore at every level. **The v5.11.0 shell plumbing was already
  present in this site's scaffold — `patch_shell_v5110.py` was NOT needed.** 69
  screenshots saved in the out dir. Log saved under
  `tools/lab07-notes/logs/viewport_audit_stage5b/`.
- Nothing committed or pushed; the teacher clone was not modified (data regenerated with
  `PYTHONDONTWRITEBYTECODE=1`, output written only into this repo's `build/`).

## Deviations from LESSON_PLANS.md (each deliberate, none structural)

1. **hl key moved from S26 sen 1 to sen 3** (`@unbound26`): the ZH draft tokenizes sen 1 as
   a single whitespace word, so any sen-1 anchor resolves to the sentence start (0.25 s
   after `initial`) — shorter than the 0.4 s hl move, which the checker flags. Sen 3 is
   the sentence that introduces the extra cards ("…can sit unbound"), so the rings land
   exactly when the cards are named.
2. **S28/S32 `stamp` → width-constrained `tag`**: the stamp visual (6 cqw uppercase,
   rotated −9°) measured 80 %×68 % (S28) and 73 %×19 % (S32) at the planned position and
   ran off the stage in all three languages. The tag carries the same texts (the exact
   checker error message; "pins not checked") in the inter-column gap / bottom band.
3. **S29 tags moved after the q1 card** (plan had them from the sen-16 word "empty"):
   with the checkpoint inside the sen-16 pause, tags popping on sen 16 would leak the
   answer; items now pop on sen 18 and sen 20 words, after the card.
4. **S28 error tag anchored on sen 13** ("references"/"référence"/"引用") instead of the
   plan's sen-8 "worse": the error text appears when the narration says it, not before the
   case is introduced.
5. **Closing-card dim 0.25** (parts 3–4 convention) instead of the plan's 0.12; the S30
   vocab dim stays 0.12 as planned. Both are below the 0.6 card-exclusion threshold.
