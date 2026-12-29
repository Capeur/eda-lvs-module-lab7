# Gate 0 probe set — learn_lvs (LVS device matching / compare / engine labs)

Proven on learn_lvs Lab 07 (device-match), 2026-12-28. Report:
`tools/lab07-notes/GATE0_AUDIT.md` in the workspace; evidence files `lvs_dump_js.json`,
`lvs_dump_py.json`, `lvs_diff.txt`, `lvs_antigame.json` next to it.

## Files

| File | Role |
|---|---|
| `lvs_probe_core.mjs` | Dump the JS twin (`platform/assets/lvs-core.js`) on the canonical `courses/<course>/common/tiny_lvs.json` + 8 synthetic edge probes. Usage: `node lvs_probe_core.mjs <clone_dir> <out.json>` |
| `lvs_probe_core.py` | Same dump for the Python reference (`common/solvers.py`). Usage: `lvs_probe_core.py <clone_dir> <out.json>` |
| `lvs_diff.py` | Deep-diff the two dumps (reuses the harness `deep_diff`; generic camelCase→snake_case normalizer that NEVER lowercases data keys like device ids `X0` / pin names `D`). Usage: `lvs_diff.py <js.json> <py.json> <out.txt>` |

Both probes emit the same dump shape: `hardcoded_vs_json`, `goldens`, `canonical` (all core
functions), `canonical_on_hardcoded_starter` (JS side), `edge_probes` (each `{comment, ok, value}`
or `{comment, ok:false, error_type, error}`).

## Confirmed parity-trap list for LVS-style cores (check these on every LVS-course Gate 0)

1. **`localeCompare` vs code-point sort** — JS `extractNets` used `localeCompare` (numeric +
   locale collation: `["net_10","net_2","net_a","net_A","Net_b"]`) while Python `sorted()` uses
   code points (`["Net_b","net_10","net_2","net_A","net_a"]`). Identical on all-lowercase ids,
   divergent on mixed-case/numeric ones. Policy: code-point order everywhere.
2. **undefined-vs-null dropped keys** — JS `JSON.stringify` drops keys whose value is
   `undefined` (`mapped`, `port`); Python emits `null`. Structural DELTA on any missing-value
   path. Policy: explicit null, never a dropped key.
3. **Crash-class mismatch on dangling references** — a binding that references a missing device
   crashes JS with `TypeError` and Python with `KeyError`. Policy: validate up front, clean
   error naming the id, same on both sides.
4. **Hardcoded STARTER drift** — the JS twin hardcodes a copy of the canonical JSON and never
   reads it (byte-identical today, drift tomorrow). Policy: the browser core must READ the JSON.
5. **`Object.entries().sort()` vs `sorted(items())`** — agree for realistic alphanumeric ids
   (probe-verified on X1/X10/X2); diverge only when one key prefixes another and the next char
   is < `,` (44). Documented as a pinned policy, not an active bug.

## Anti-gaming patterns confirmed on the upstream LVS tools (all labs share the chrome)

- `setup()` runs the task (`api.runMatch()`) for the learner; the shared wrapper also runs
  `applyDefault()` on load AND on every setup → answer state pre-computed on load.
- A "golden" challenge that checks a constant (`GOLDENS.matchedDevices === 2`) passes even
  after Reset.
- Unguarded `getLast()` reads crash on Reset→Check (`Cannot read properties of null`).
- The shared `interactive-lvs-lab.js` action bar exposes ALL stage buttons in every lab
  (N+1/N−1 boundary leak) — capture `extra_action_buttons` from `antigame_probe.py` output.
- Empirical result on Lab 07 upstream: **8/8 challenges auto-pass with zero learner edits**
  (click-through Start→Check).
