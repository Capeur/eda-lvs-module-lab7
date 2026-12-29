# Example: pattern scene (v5.9), DRC-style layout pattern matching, engine demo, EN + FR

**This is a demo of the engine, not a lesson of the lab.** Its four short slides (`transcript-en.md`,
`transcript-fr.md`) are demo narration written to use the pattern scene once on the course's canonical tiny
instance. The real lessons follow the module's script (auto-lab Stage 3) and its lesson plans.

Data (`data/tiny-patterns.json`): the canonical `tiny_patterns` instance in the pattern checker's `--json`
shape (see `reference/storyboard.md`, "Pattern scene"): chip 24×16, layers M1/M2/VIA, shapes A M1 (2,2)-(10,6),
B M1 (11,2)-(15,5), D M1 (18,2)-(19,8), C M2 (4,8)-(14,12), V VIA (5,3)-(7,5); rules min_width {M1:3, M2:3,
VIA:2}, min_space {M1:2, M2:2}, min_enclosure {VIA_in_M1:1, VIA_in_M2:1}; goldens: exactly 1 space marker on
{A,B} (gap 1 < 2) and 1 width marker on D (min(w,h) = 1 < 3). The engine recomputes every marker from the
shapes + rules and verifies the file both ways.

## Scenes (anchor words EN / FR)
| Slide | Scene | Main changes |
|---|---|---|
| 1 | The chip and its shapes | camera `chip` on *chip / puce*; headline; the five layered rectangles |
| 2 | The space rule | camera `A,B` + `focus: M1` (M2/VIA dim) on *A and B / A et B*; `highlight` window rings A,B; **mid-part Pause & Predict** on *Guess / Devinez* (the gap is NOT revealed yet, scene dimmed); then the `gap` measurement (facing edges, arrow, "1", red verdict badge) on *gap#1 / écart#1*; the space marker + counter on *marker / marqueur* |
| 3 | The width rule | camera `D`, gap cleared at `slide:3`; `edges: ["D"]` on *D is tall / D est grand*; the `width` measurement (w/h arrows, min(w,h) callout) on *minimum width / largeur minimale*; second marker, camera back to `chip` on *marker / marqueur* |
| 4 | Your turn | `focus: all`; headline invites the bench; **closing question** (how many markers?) with v5.7 reactions: correct pops `marker:1` green, wrong shakes D |

## Commands (draft/silent timing — no TTS needed)
```bash
SK=~/.vibe/skills/lesson-animator; EX=$SK/examples/pattern-demo
for L in en fr; do
  python3 $SK/scripts/draft_timing.py --transcript $EX/transcript-$L.md --slides 1-4 --lang $L --storyboard $EX/storyboard.json \
      --out-audio build/pattern/draft-$L.m4a --out-timing build/pattern/timing-$L.json
  python3 $SK/scripts/build_lesson.py --storyboard $EX/storyboard.json --timing build/pattern/timing-$L.json \
      --audio build/pattern/draft-$L.m4a --lang $L --out build/pattern/$L --storage-key pattern-demo-speed \
      --data $EX/data/tiny-patterns.json
done
python3 $SK/scripts/check_lesson.py build/pattern/en/index.html build/pattern/fr/index.html --sheets build/pattern/check
```
The audio is silent (draft timing). For a voice, replace `draft_timing.py` with `voice_build.py --voice ... --rate=-4%`.

## Results (2026-12-21, draft timing, Chromium via Playwright)
- Claims 4/4 (space A–B = 1 < 2, space A–D = 8 ≥ 2, width D = 1 < 3, markers = 2); pattern data: 4
  marker(s)/measurement(s) recomputed by the engine, **all equal** (2 violations implied, 2 shown).
- **0 errors, 0 warnings**, EN and FR. Length with pauses: EN 53.5 s, FR 60.5 s (12 sentences each).
- Script per frame on a CPU slowed 6×: median 0.10 ms, 95 % under 1.3 ms.
- Headless interaction pass (Playwright): gap + width overlays draw; bench pair mode (click A, B →
  "gap 1 · min space 2 · violation" + marker badge), bench width mode (click D → "w 1 × h 6 · min(w,h) = 1 ·
  min width 3 · violation"); closing checkpoint correct answer fires `react({kind:"pop", target:"marker:1"})`
  (badge pops green), mid-part wrong answer fires `react({kind:"shake", target:"B"})`; zero console/page errors.
- Regression: `examples/lab07-placement-demo/` rebuilt with the v5.9 engine gives identical check results to
  v5.8.1 (claims 9/9, 3 runs / 420 moves all equal, 200 seeds 0 differ, 0 errors, same single pre-existing
  warning about the closing card covering the thermometer).

## Notes for storyboard authors
- Shape cameras (`"A"`, `"A,B"`) keep a generous margin so the measurement overlays fit; the width callout is
  clamped inside the current camera view.
- Dim the scene (`dim: 0.25`) under a question card: dimmed layers are excluded from the checker's
  text-over-shape collision test.
- The marker counter widget sits where you pin it (`widgets.counter`, % of the stage) — keep it clear of the
  shapes in every camera shot (the demo uses bottom-left `{x: 3, y: 78}`).
- A shape covered by a higher layer (VIA on M1) is clicked on its exposed part in the bench.
- `min_enclosure` rules are carried in the data but not measured by this scene yet (no enclosure overlay).
