#!/usr/bin/env python3
"""Gate 0 parity probe — Python reference core (solvers.py + patternutil.py).

Usage: probe_core.py <common_dir> <out.json>
Read-only w.r.t. the clone: only writes the dump file given as argv[2].
"""
import json
import sys
from pathlib import Path

common_dir = Path(sys.argv[1]).resolve()
out_path = Path(sys.argv[2])
sys.path.insert(0, str(common_dir))

import patternutil  # noqa: E402
import solvers  # noqa: E402

data = patternutil.load_toy(common_dir / "tiny_patterns.json")


def P(id_, layer, x0, y0, x1, y1):
    return {"id": id_, "layer": layer, "x0": x0, "y0": y0, "x1": x1, "y1": y1}


def with_shapes(shapes, rules=None):
    d = {"chip": data["chip"], "layers": data["layers"],
         "shapes": shapes, "rules": rules or data["rules"]}
    return d


# ---- edge-case probes (mirrored exactly in probe_core.mjs) ----
probes = {
    "a_xTouch_gap0": {
        "comment": "x-touching (gap 0) with strict y-projection overlap; 0 < min_space 2 -> marker expected",
        "shapes": [P("P", "M1", 0, 0, 5, 5), P("Q", "M1", 5, 1, 9, 4)],
    },
    "b_yTouch_only": {
        "comment": "y-touching only (b.y0 == a.y1): strict projection overlap must be FALSE -> no marker",
        "shapes": [P("P", "M1", 0, 0, 5, 5), P("Q", "M1", 6, 5, 9, 9)],
    },
    "c_eqLimit_width": {
        "comment": "min(w,h) exactly equal to limit must PASS (strict <); F thin=2 must FAIL",
        "shapes": [P("E", "M1", 0, 0, 4, 3), P("F", "M1", 10, 0, 12, 9)],
    },
    "d_pairOrder_reversedInput": {
        "comment": "input order [R,L]; marker shapes must be ordered [left,right] by x0 -> [L,R]",
        "shapes": [P("R", "M1", 5, 1, 9, 3), P("L", "M1", 0, 1, 4, 3)],
    },
    "d_multiPair_order": {
        "comment": "marker list order must follow input pair order (i<j): expect [(S1,S2),(S2,S3)]",
        "shapes": [P("S1", "M1", 0, 0, 2, 2), P("S2", "M1", 3, 0, 5, 2), P("S3", "M1", 6, 0, 8, 2)],
    },
    "e_crossLayer": {
        "comment": "A(M1) vs C(M2) overlap in x and y; cross-layer pairs must never form; VIA has no min_space rule",
        "shapes": [P("A", "M1", 0, 0, 10, 10), P("C", "M2", 2, 2, 8, 8)],
    },
    "f_floatCoords": {
        "comment": "dyadic float coords: JS keeps floats, Python int() truncates -> value DELTA expected, verdict parity expected",
        "shapes": [P("F1", "M1", 0.5, 0, 5.5, 4), P("F2", "M1", 7.25, 1, 9.25, 3), P("F3", "M1", 20, 0, 22.75, 10)],
    },
}

edge_probes = {}
for name, p in probes.items():
    d = with_shapes(p["shapes"])
    edge_probes[name] = {
        "comment": p["comment"],
        "shapes": p["shapes"],
        "matchSpace_M1": solvers.match_space(d, "M1"),
        "matchSpace_M2": solvers.match_space(d, "M2"),
        "matchSpace_VIA": solvers.match_space(d, "VIA"),
        "matchWidth": solvers.match_width(d),
    }

# custom-rules probe: Python reads rules from the data dict; the JS twin cannot (hardcoded RULES)
custom_rules = json.loads(json.dumps(data["rules"]))
custom_rules["min_width"]["M1"] = 5
custom_rules["min_space"]["M1"] = 9

dump = {
    "probe": "python-core",
    "common_dir": str(common_dir),
    "hardcoded_shapes": None,
    "hardcoded_rules": None,
    "hardcoded_chip": None,
    "input_json": data,
    "hardcoded_vs_json": {
        "note": "Python core loads shapes/rules/chip from tiny_patterns.json at call time (load_toy); no hardcoded copy exists.",
    },
    "goldens": solvers.GOLDENS,
    "geometry_stats": solvers.geometry_stats(data),
    "match_space_M1": solvers.match_space(data, "M1"),
    "match_space_M2": solvers.match_space(data, "M2"),
    "match_width": solvers.match_width(data),
    "scanline_events_M1_count": len(solvers.scanline_events(data, "M1")),
    "custom_rules_probe": {
        "comment": "min_width.M1=5, min_space.M1=9 injected via the data dict",
        "match_width": solvers.match_width(with_shapes(data["shapes"], custom_rules)),
        "match_space_M1": solvers.match_space(with_shapes(data["shapes"], custom_rules), "M1"),
    },
    "rules_source_note":
        "Python core reads rules from the passed data dict (d['rules']); rules are injectable per call.",
    "edge_probes": edge_probes,
}

out_path.write_text(json.dumps(dump, indent=2) + "\n", encoding="utf-8")
print(f"wrote {out_path}")
print(f"scanline_events_M1_count={dump['scanline_events_M1_count']} "
      f"GOLDENS.scan_events_m1={solvers.GOLDENS['scan_events_m1']}")
