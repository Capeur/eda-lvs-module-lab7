# Gate 0 / Gate 1 reusable harness (added 2026-12-21, from the learn_pattern_matching Lab 03/04 audit)

Proven probe scripts from the joint Gate 0 audit of `learn_pattern_matching` Labs 03+04
(reports: `tools/lab03-notes/GATE0_AUDIT.md`, `tools/lab04-notes/GATE0_AUDIT.md` in the workspace).
Reuse them for every new course's Gate 0 (Phase-1 audit) and Gate 1 (0-DELTA parity) instead of
rewriting probes from scratch. The probe *targets* (which functions to dump) are course-specific;
the harness *structure* is generic.

## Scripts

| Script | Role |
|---|---|
| `probe_core.mjs` | Dump the browser JS twin core on the canonical instance JSON: match outputs, built-in STARTER/RULES/CHIP constants vs the JSON (hardcoded-divergence check), GOLDENS, plus synthetic edge-case probes (touching gap 0, strict projection overlap, equality-at-limit, pair ordering, cross-layer exclusion, float coordinates). Usage: `node probe_core.mjs <core.js> <instance.json> <out.json>` |
| `probe_core.py` | Same dump for the Python reference core (`common/solvers.py` + `patternutil.py`). Usage: `probe_core.py <common_dir> <out.json>` |
| `diff_dumps.py` | Deep-diff the two dumps: ordered lists, exact values, camelCase/snake_case normalized. Usage: `diff_dumps.py <js.json> <py.json> <out.txt>` |
| `antigame_probe.py` | Headless Playwright anti-gaming audit: serve the clone's `platform/` read-only, drive the upstream tool page, and try to pass every challenge with zero genuine learner edits (load / Start / Check / Reset / click-through sequences). Records auto-pass counts, state-mutation evidence, console crashes, and N+1 button inventory. |

## Gate 0 checklist these support (bindings from the auto-lab skill)

1. **JS vs Python parity probes on the canonical JSON BEFORE building** — dump both cores, deep-diff,
   and probe the edge cases that historically diverge: rounding (half-up vs half-even), strict vs
   non-strict inequalities (touching = violation? equality at limit = pass?), tie-break and ordering
   rules (marker list order, [left,right] ordering), capacity/policy constants hardcoded in JS vs
   read from the JSON, neighbor/pair iteration order, cross-layer/cross-category exclusion.
2. **Hardcoded-divergence check** — diff the JS core's built-in constants against the canonical JSON
   on every run (the JS twin often never reads the JSON; today's equality is not tomorrow's).
3. **Anti-gaming audit** — empirically count auto-passes (X/N) on load / Start / Check / Reset /
   click-through; confirm or refute the classic loopholes: `setup()` runs the task for the learner,
   `check()` tests a constant, `check()` mutates state, `check()` computes the answer itself,
   unguarded `getMarkers()[0]`-style crashes on empty state.
4. **Boundary leak inventory** — click every button on the upstream tool page and record which
   later-lab (N+1+) widgets/concepts it exposes; grep narration for later-lab concept words.

## Adapting per course

- Edit the probe function lists in `probe_core.mjs` / `probe_core.py` to the course's core API
  (e.g. `matchSpace`/`matchWidth` for pattern matching, `abacus`/`tetris` for legalization).
- Keep the dump format identical between the two probes so `diff_dumps.py` works unchanged.
- **Ready-made probe sets live in `examples/`** — `examples/compaction/` (learn_compaction Labs 06–10:
  constraint-graph/longest-path/compact probes + anti-gaming audit, with the confirmed parity-trap list);
  copy and adapt rather than rewriting from scratch.
- Write findings to `tools/lab<NN>-notes/GATE0_AUDIT.md` (the runner's `GATE0_READ` injection feeds
  that file into the Stage 1/2/4 session prompts automatically when present). Mind the shared
  notes-dir convention (auto-lab SKILL.md): prefix per-course files with `<course_short>_`.
