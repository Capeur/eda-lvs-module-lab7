#!/usr/bin/env python3
"""Gate 0 deep-diff: JS twin dump vs Python reference dump (learn_compaction Lab 06 compaction probes).

Usage: compaction_diff_dumps.py <js_dump.json> <py_dump.json> <out.txt>
Adapted from gate0-harness/diff_dumps.py: generic recursive deep-diff over the whole dump
(ordered lists, exact values), with metadata keys excluded. Numbers compare numerically
(4 == 4.0); bools are type-checked strictly.
"""
import json
import sys

# metadata / side-specific keys excluded from the diff (report covers them narratively)
EXCLUDE = {"probe", "core_path", "json_path", "note", "default_gap_source"}

KEYMAP = {
    # belt-and-braces camelCase -> snake_case normalization (probes already emit snake_case)
    "chipWidth": "chip_width", "chipHeight": "chip_height", "objectArea": "object_area",
    "objectCount": "object_count", "minGap": "min_gap", "constraintCount": "constraint_count",
    "beforeSpan": "before_span", "afterSpan": "after_span", "initialWidth": "initial_width",
    "initialHeight": "initial_height", "finalWidth": "final_width", "finalHeight": "final_height",
    "widthImproved": "width_improved", "heightImproved": "height_improved",
    "xConstraints": "x_constraints", "yConstraints": "y_constraints", "deltaY": "delta_y",
}


def norm(o):
    if isinstance(o, dict):
        return {KEYMAP.get(k, k): norm(v) for k, v in o.items() if k not in EXCLUDE}
    if isinstance(o, list):
        return [norm(v) for v in o]
    return o


def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def deep_diff(a, b, path, out):
    """a=JS (normalized), b=Python (normalized). Reports DELTAs precisely."""
    if is_num(a) and is_num(b):
        if a != b:
            out.append(f"DELTA {path}: JS={a!r} vs PY={b!r}")
        return
    if type(a) is not type(b):
        out.append(f"DELTA {path}: type JS={type(a).__name__}({a!r}) vs PY={type(b).__name__}({b!r})")
        return
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append(f"DELTA {path}.{k}: missing in JS (PY={b[k]!r})")
            elif k not in b:
                out.append(f"DELTA {path}.{k}: missing in PY (JS={a[k]!r})")
            else:
                deep_diff(a[k], b[k], f"{path}.{k}", out)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append(f"DELTA {path}: list length JS={len(a)} vs PY={len(b)}")
        for i, (x, y) in enumerate(zip(a, b)):
            deep_diff(x, y, f"{path}[{i}]", out)
    else:
        if a != b:
            out.append(f"DELTA {path}: JS={a!r} vs PY={b!r}")


def main():
    js = norm(json.load(open(sys.argv[1])))
    py = norm(json.load(open(sys.argv[2])))
    out = []
    out.append(f"JS dump: {sys.argv[1]}")
    out.append(f"PY dump: {sys.argv[2]}")
    out.append("")

    sections = ["canonical", "constants_vs_json", "edge_probes", "later_lab_apis_out_of_scope"]
    total = 0
    for sec in sections:
        out.append(f"== {sec} ==")
        g = []
        deep_diff(js.get(sec), py.get(sec), sec, g)
        out.extend(g or ["(identical)"])
        n = len(g)
        total += n
        out.append(f"-- section DELTA count: {n}")
        out.append("")

    out.append(f"== TOTAL DELTA lines: {total} ==")
    text = "\n".join(out) + "\n"
    open(sys.argv[3], "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
