# Gate 0 harness — `examples/compaction/` (learn_compaction Labs 06–10)

Proven probe set from the **learn_compaction Lab 06 (`compact-1d`) Gate 0 audit (2026-12-22)** — reuse it for
every later lab of the same course (Lab 07 `compact-2d`, Lab 08 `wire-jogs`, Lab 09 `shear-lite`,
Lab 10 `sequential-compact`) instead of rewriting probes. Report of the original run:
workspace `tools/lab06-notes/GATE0_AUDIT.md` (+ `compaction_dump_{js,py}.json`, `compaction_diff.txt`).

| File | Role | Usage |
|------|------|-------|
| `compaction_probe_core.mjs` | Dump the JS twin (`platform/assets/compaction-core.js`) on the canonical JSON + synthetic edge cases | `node compaction_probe_core.mjs <core.js> <tiny_compact.json> <out.json>` |
| `compaction_probe_core.py` | Same dump for the Python twin (`common/solvers.py` + `compactutil.py`) — mirrored format | `python3 compaction_probe_core.py <common_dir> <tiny_compact.json> <out.json>` |
| `compaction_diff_dumps.py` | Deep-diff the two dumps (ordered lists, exact values, camelCase/snake_case normalized) | `python3 compaction_diff_dumps.py <js.json> <py.json> <out.txt>` |
| `compaction_antigame.py` | Headless Playwright anti-gaming audit of the upstream tool page (auto-pass count, state-mutation evidence, N+1 button inventory) | adapt selectors to the target lab page; serve the clone's `platform/` read-only |

**Parity traps these probes pin (all confirmed real on 2026-12-22):** (a) `int(round())` half-even vs
`Math.round` half-up in `applyPositions`; (b) the first-overlap-only `break` in `build_constraint_graph`'s
pair loop; (c) wires kept in the graph only for `axis == "x"`; (d) `is_legal` diagonal near-miss blind spot +
equality-at-min_gap passing; (e) longest-path epsilon `1e-12` + source forcing; (f) touching pairs still get
gap edges; (g) zero-height wire handling in `bbox`/`layout_stats` (JS excluded wires, Python includes them —
the largest DELTA class found); (h) JS hardcoded `MIN_GAP`/`CHIP`/`STARTER`/`GOLDENS` never read from the JSON
(`GOLDENS.xConstraintMin: 8` was stale — actual count 10 in both twins; `GOLDENS.initialHeight: 6`
contradicted the JS core's own derived 5).

**Anti-gaming pattern found upstream (all 10 compaction tools):** challenges run the task inside `setup`
(e.g. `setup: (_c, api) => api.compactX()`), `golden` challenges test constants, some `check()` mutate state —
Lab 06 measured **8/8 auto-pass** on Start→Check with zero learner edits. Every rebuild needs a pure read-only
`check()` behind a `userActed` gate (0/N on load/Start/Reset).
