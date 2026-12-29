#!/usr/bin/env python3
"""Gate 0 deep-diff for learn_lvs Lab 07: lvs_dump_js.json vs lvs_dump_py.json.

Reuses the gate0-harness deep_diff; normalizes JS camelCase keys to snake_case
generically (the stock diff_dumps.py KEYMAP is pattern-matching-specific).
Usage: lvs_diff.py <js.json> <py.json> <out.txt>
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

HARNESS = Path.home() / ".vibe/skills/auto-lab/scripts/gate0-harness/diff_dumps.py"
spec = importlib.util.spec_from_file_location("diff_dumps", HARNESS)
dd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dd)

CAMEL = re.compile(r"([a-z0-9])([A-Z])")


def _camel_to_snake(k):
    # convert only camelCase transitions; NEVER lowercase data keys (device ids
    # like "X0", pin names like "D" must survive unchanged)
    return CAMEL.sub(lambda m: m.group(1) + "_" + m.group(2).lower(), k)


def norm_js(o):
    if isinstance(o, dict):
        return {_camel_to_snake(k): norm_js(v) for k, v in o.items()}
    if isinstance(o, list):
        return [norm_js(v) for v in o]
    return o


def section_diff(out, name, a, b):
    out.append(f"== {name} ==")
    g = []
    dd.deep_diff(a, b, name, g)
    out.extend(g or ["(identical)"])
    out.append("")
    return len(g)


def main():
    js = norm_js(json.load(open(sys.argv[1])))
    py = json.load(open(sys.argv[2]))
    out = [f"JS dump: {sys.argv[1]}", f"PY dump: {sys.argv[2]}", ""]

    # JS-side-only evidence (no Python counterpart by design)
    h = js.get("hardcoded_vs_json", {})
    out.append("== 0. JS hardcoded STARTER vs canonical tiny_lvs.json (JS-side evidence) ==")
    out.append(f"starter_identical={h.get('starter_identical')}")
    for d in h.get("diffs", []):
        out.append(f"  DIFF {d}")
    out.append(f"PY side: {py.get('hardcoded_vs_json', {}).get('note', '')}")
    cos = js.get("canonical_on_hardcoded_starter", {})
    out.append(f"JS canonical-on-hardcoded-STARTER: match.count={cos.get('match_devices', {}).get('count')} "
               f"compare.mismatch_count={cos.get('lvs_compare', {}).get('mismatch_count')} engine.ok={cos.get('lvs_engine_ok')}")
    out.append("")

    n = 0
    n += section_diff(out, "goldens", js.get("goldens"), py.get("goldens"))
    n += section_diff(out, "canonical", js.get("canonical"), py.get("canonical"))

    out.append("== edge_probes ==")
    jprobes = js.get("edge_probes", {})
    pprobes = py.get("edge_probes", {})
    for name in sorted(set(jprobes) | set(pprobes)):
        jp, pp = jprobes.get(name, {}), pprobes.get(name, {})
        out.append(f"-- probe {name}: {jp.get('comment') or pp.get('comment', '')}")
        g = []
        dd.deep_diff({k: v for k, v in jp.items() if k != "comment"},
                     {k: v for k, v in pp.items() if k != "comment"}, name, g)
        out.extend(g or ["   (identical)"])
        out.append(f"   JS={json.dumps({k: v for k, v in jp.items() if k != 'comment'})}")
        out.append(f"   PY={json.dumps({k: v for k, v in pp.items() if k != 'comment'})}")
        n += len(g)
        out.append("")

    out.append(f"== TOTAL DELTA lines: {n} ==")
    text = "\n".join(out) + "\n"
    Path(sys.argv[3]).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
