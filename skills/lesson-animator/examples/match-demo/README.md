# Example: match scene (v5.14.0), LVS device matching, engine demo, EN + FR

**This is a demo of the engine, not a lesson of the lab.** Its four short slides (`transcript-en.md`,
`transcript-fr.md`) are demo narration written to use the match scene once on the course's canonical tiny
LVS instance. The real lessons follow the module's script (auto-lab Stage 3) and its lesson plans.

Data (`data/tiny-lvs.json`): the canonical `tiny_lvs` instance in the LVS checker's `--json` shape (see
`reference/storyboard.md`, "Match scene"): schematic devices mn1 (nmos, pins G/D/S on a/y/vss) and mp1
(pmos, pins G/D/S on a/y/vdd); layout devices X0 (nmos, pins on net_a/net_y/net_vss) and X1 (pmos, pins on
net_a/net_y/net_vdd); binding `{X0: mn1, X1: mp1}`; golden result matched=2, mismatchCount=0. The engine
recomputes the match from schematic+layout+binding with the course core's `matchDevices` rule — binding
entries sorted by layout id in **code-point order** (NOT `localeCompare`, which diverges from Python
`sorted()` on mixed-case/numeric ids) — and verifies the file's `match` block both ways.

`data/tiny-lvs-mismatch.json` is the same instance with X1 flipped to nmos (matched=1, mismatchCount=1) —
exactly what the bench produces when you click the X1 card. It is provided as a reference for the mismatch
visuals (red ✗ badge, crimson arrow, red card ring, mismatch counter) and for building a mismatch demo.

## Scenes (anchor words EN / FR)
| Slide | Scene | Main changes |
|---|---|---|
| 1 | Two device lists | headline; `hl` rings the schematic column on *schematic / schéma*, then the layout column on *layout* |
| 2 | Binding the pairs | `bind: 1` draws the curved binding arrows on *Binding / liaison*; `hl` rings the X0↔mn1 pair on *X0*; arrows alone on *arrows / flèches* |
| 3 | Checking each pair | camera `pair:X0` on *matching / appariement*; first verdict (✓) on *match#1 / accord*; **mid-part Pause & Predict** on *Guess / Devinez* (scene dimmed); second verdict (✓) + camera `pair:X1` on *Yes / Oui*; camera back to `full` on *Two / Deux*; counter widget from the first verdict |
| 4 | Your turn | headline invites the bench; **closing question** (how many mismatches?) with v5.7 reactions: correct pulses X0 green, wrong shakes X1 |

## Commands (draft/silent timing — no TTS needed)
```bash
SK=~/.vibe/skills/lesson-animator; EX=$SK/examples/match-demo
for L in en fr; do
  python3 $SK/scripts/draft_timing.py --transcript $EX/transcript-$L.md --slides 1-4 --lang $L --storyboard $EX/storyboard.json \
      --out-audio build/match/draft-$L.m4a --out-timing build/match/timing-$L.json
  python3 $SK/scripts/build_lesson.py --storyboard $EX/storyboard.json --timing build/match/timing-$L.json \
      --audio build/match/draft-$L.m4a --lang $L --out build/match/$L --storage-key match-demo-speed \
      --data $EX/data/tiny-lvs.json
done
python3 $SK/scripts/check_lesson.py build/match/en/index.html build/match/fr/index.html --sheets build/match/check
```
The audio is silent (draft timing). For a voice, replace `draft_timing.py` with `voice_build.py --voice ... --rate=-4%`.

## Results (2026-12-28, draft timing, Chromium via Playwright)
- Claims 7/7 (matched=2, mismatches=0, per-pair verdicts for X0 and X1, per-device types for all four
  devices); match data: 6 entries of the checker's match block recomputed by the engine, **all equal**
  (2 matched, 0 mismatches, 2 bound pairs).
- **0 errors, 0 warnings**, EN and FR. Length with pauses: EN 51.2 s, FR 57.4 s (12 sentences each).
- Script per frame on a CPU slowed 6×: median 2.1–2.2 ms, 95 % under 3.6 ms.
- Viewport sanity: zero horizontal overflow at 390px and 1280px; stage = 100 % of viewport width at
  390px, 76.4 % at 1280px; all scene boxes inside the stage rect at every sampled time.
- Gate validation: a deliberately broken claim `{"matched": 3}` fails with
  `claim failed: {"matched":3,"mismatches":0} -> {"matched":2,"mismatches":0}` (exit 1). A dangling
  binding reference (`X9` not in layout) fails the build with
  `match: binding references unknown layout device 'X9'` (exit 1).
- Code-point sort probe: `["X0","X1","x2","X10","x1","A","a","10","2"]` sorts to
  `["10","2","A","X0","X1","X10","a","x1","x2"]` with the engine's code-point comparator — identical to
  Python `sorted()`; `localeCompare` gives `["10","2","a","A","X0","x1","X1","X10","x2"]` (diverges).
- Regression: `examples/pattern-demo/` rebuilt with the v5.14.0 engine gives identical check results to
  the v5.13.2 engine (0 errors; the same 2 pre-existing draft-timing warnings about the marker counter
  covering shape A — proven pre-existing by rebuilding with the stashed v5.13.2 engine).

## Notes for storyboard authors
- The two-column layout keeps the top ~30 % of the stage clear for headlines (cards start at y=160 in
  960×540 space), so the v5.13.x safe-zone camera clamp never needs its scale fallback — the camera
  stays at `full` and the two columns never shift sideways.
- `pair:<layoutId>` cameras frame both cards of a bound pair; for a 2-device instance they resolve to
  ≈`full` (the columns span the stage width). They become useful zooms for instances with more devices
  stacked vertically.
- The bench is always on: click a **layout** device card to flip its type (nmos ↔ pmos); the pair's
  verdict badge, arrow colour, card ring and both counters update live, recomputed by the engine from
  the same `matchDevices` rule. Schematic cards are not clickable.
- Dim the scene (`dim: 0.25`) under a question card: dimmed cards are excluded from the checker's
  text-over-card collision test.
- Anchor warning: `"match"` as an anchor word matches inside "matching" first (substring search on the
  joined normalized words). Use `"match#1"` for the standalone word "match".
