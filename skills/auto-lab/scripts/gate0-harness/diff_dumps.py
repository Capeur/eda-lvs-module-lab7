#!/usr/bin/env python3
"""Gate 0 deep-diff: JS twin dump vs Python reference dump (ordered lists, exact values).

Usage: diff_dumps.py <js_dump.json> <py_dump.json> <out.txt>
Normalizes camelCase (JS) vs snake_case (Python) key names, then deep-diffs.
"""
import json
import sys

KEYMAP = {
    "shapeCount": "shape_count", "layerCount": "layer_count", "edgeCount": "edge_count",
    "m1ShapeCount": "m1_shape_count", "widthMarkers": "width_markers",
    "spaceMarkers": "space_markers", "enclosureMarkers": "enclosure_markers",
    "scanEventsM1": "scan_events_m1", "booleanAndHits": "boolean_and_hits",
    "matchEngineMarkers": "match_engine_markers",
    "matchSpace_M1": "match_space_M1", "matchSpace_M2": "match_space_M2",
    "matchSpace_VIA": "match_space_VIA", "matchWidth": "match_width",
}


def norm(o):
    if isinstance(o, dict):
        return {KEYMAP.get(k, k): norm(v) for k, v in o.items()}
    if isinstance(o, list):
        return [norm(v) for v in o]
    return o


def deep_diff(a, b, path, out):
    """a=JS (normalized), b=Python. Reports DELTAs precisely."""
    if type(a) is not type(b) and not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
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

    # 1. hardcoded STARTER/RULES/CHIP vs tiny_patterns.json (JS side)
    h = js.get("hardcoded_vs_json", {})
    out.append("== 1. JS hardcoded constants vs tiny_patterns.json ==")
    out.append(f"shapes_identical={h.get('shapes_identical')} rule_diffs={h.get('rule_diffs')} "
               f"rules_identical={h.get('rules_identical')} chip_identical={h.get('chip_identical')}")
    if h.get("shape_diffs"):
        out.append(f"shape_diffs={h['shape_diffs']}")
    out.append("")

    # 2. GOLDENS
    out.append("== 2. GOLDENS deep-diff (normalized keys) ==")
    g = []
    deep_diff(js.get("goldens"), py.get("goldens"), "goldens", g)
    out.extend(g or ["(identical)"])
    out.append("")

    # 3. geometry stats
    out.append("== 3. geometry_stats deep-diff ==")
    g = []
    deep_diff(js.get("geometry_stats"), py.get("geometry_stats"), "geometry_stats", g)
    out.extend(g or ["(identical)"])
    out.append("")

    # 4. canonical match results (ordered lists)
    out.append("== 4. canonical match results (ordered) ==")
    for key in ["match_space_M1", "match_space_M2", "match_width"]:
        g = []
        deep_diff(js.get(key), py.get(key), key, g)
        out.append(f"-- {key}:")
        out.extend(g or ["   (identical)"])
        out.append(f"   JS={json.dumps(js.get(key))}")
        out.append(f"   PY={json.dumps(py.get(key))}")
    out.append("")

    # 5. scanline golden conflict
    out.append("== 5. scanline golden conflict ==")
    out.append(f"JS GOLDENS.scanEventsM1={js['goldens'].get('scan_events_m1')} "
               f"JS scanlineEvents().length={js.get('scanline_events_M1_count')}")
    out.append(f"PY GOLDENS.scan_events_m1={py['goldens'].get('scan_events_m1')} "
               f"PY scanline_events().length={py.get('scanline_events_M1_count')}")
    out.append("")

    # 6. edge-case probes
    out.append("== 6. edge-case probes deep-diff ==")
    jprobes = js.get("edge_probes", {})
    pprobes = py.get("edge_probes", {})
    for name in sorted(set(jprobes) | set(pprobes)):
        out.append(f"-- probe {name}: {jprobes.get(name, pprobes.get(name, {})).get('comment', '')}")
        for fn in ["matchSpace_M1", "matchSpace_M2", "matchSpace_VIA", "matchWidth"]:
            fnk = KEYMAP.get(fn, fn)
            g = []
            deep_diff(jprobes.get(name, {}).get(fnk), pprobes.get(name, {}).get(fnk),
                      f"{name}.{fn}", g)
            status = "IDENTICAL" if not g else "DELTA"
            out.append(f"   {fn}: {status}")
            for line in g:
                out.append(f"     {line}")
            out.append(f"     JS={json.dumps(jprobes.get(name, {}).get(fnk))}")
            out.append(f"     PY={json.dumps(pprobes.get(name, {}).get(fnk))}")
    out.append("")

    # 7. rules-source divergence
    out.append("== 7. rules source ==")
    out.append(f"JS: {js.get('rules_source_note')}")
    out.append(f"PY: {py.get('rules_source_note')}")
    cp = py.get("custom_rules_probe")
    if cp:
        out.append(f"PY custom-rules probe (min_width.M1=5, min_space.M1=9): "
                   f"match_width={json.dumps(cp['match_width'])} match_space_M1={json.dumps(cp['match_space_M1'])}")
        out.append("JS: cannot inject custom rules (module-level hardcoded RULES) -> structural divergence class.")
    out.append("")

    n_delta = sum(1 for line in out if line.startswith("DELTA"))
    out.append(f"== TOTAL DELTA lines: {n_delta} ==")
    text = "\n".join(out) + "\n"
    open(sys.argv[3], "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
