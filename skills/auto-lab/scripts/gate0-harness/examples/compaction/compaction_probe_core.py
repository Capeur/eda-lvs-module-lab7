#!/usr/bin/env python3
"""Gate 0 parity probe — Python reference core (common/solvers.py + compactutil.py), learn_compaction Lab 06.

Usage: compaction_probe_core.py <common_dir> <tiny_compact.json> <out.json>
Read-only w.r.t. the clone: only writes the dump file given as argv[3].
Run with -B (sys.dont_write_bytecode is also set) so no __pycache__ is written into the clone.
Dump format mirrors compaction_probe_core.mjs exactly so compaction_diff_dumps.py can deep-diff.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

common_dir = Path(sys.argv[1]).resolve()
json_path = Path(sys.argv[2]).resolve()
out_path = Path(sys.argv[3])
sys.path.insert(0, str(common_dir))

import compactutil  # noqa: E402
import solvers  # noqa: E402
import test_solvers  # noqa: E402  (module-level GOLDEN_* constants; tests only run under unittest)

data = compactutil.load(json_path)

CHIP = {"x0": 0, "y0": 0, "x1": 24, "y1": 10}  # same values as the canonical JSON chip


def cell(id_, x0, y0, x1, y1):
    return {"id": id_, "x0": x0, "y0": y0, "x1": x1, "y1": y1, "kind": "cell"}


def wire(id_, x0, y0, x1, y1):
    return {"id": id_, "x0": x0, "y0": y0, "x1": x1, "y1": y1, "kind": "wire", "layer": "M1"}


def mk_data(objects, min_gap=1, chip=CHIP):
    d = {"min_gap": min_gap, "objects": [dict(o) for o in objects]}
    if chip is not None:
        d["chip"] = dict(chip)
    return d


def pick_obj(o):
    r = {"id": o["id"], "x0": o["x0"], "y0": o["y0"], "x1": o["x1"], "y1": o["y1"], "kind": o["kind"]}
    if "layer" in o:
        r["layer"] = o["layer"]
    return r


def norm_stats(s):
    return {
        "bbox": {k: s["bbox"][k] for k in ("x0", "y0", "x1", "y1")},
        "width": s["width"],
        "height": s["height"],
        "chip_width": s["chip_width"],
        "chip_height": s["chip_height"],
        "object_area": s["object_area"],
        "whitespace": s["whitespace"],
        "object_count": s["object_count"],
    }


def norm_graph(g):
    return {
        "axis": g["axis"],
        "nodes": sorted(g["nodes"]),
        "edges": [[e[0], e[1], e[2]] for e in g["edges"]],
        "min_gap": g["min_gap"],
        "constraint_count": len(g["edges"]),
    }


def norm_positions(p):
    return {k: p[k] for k in sorted(p)}


def norm_compact(r):
    return {
        "before_span": r["before_span"],
        "after_span": r["after_span"],
        "improved": r["improved"],
        "constraint_count": r["constraint_count"],
        "positions": norm_positions(r["positions"]),
        "objects": [pick_obj(o) for o in r["layout"]["objects"]],
    }


# ---------- canonical instance ----------
stats = norm_stats(solvers.layout_stats(data))
graph_x = solvers.build_constraint_graph(data, "x")
graph_y = solvers.build_constraint_graph(data, "y")
lp_x = solvers.longest_path_compact(graph_x)
lp_y = solvers.longest_path_compact(graph_y)
c1x = solvers.compact_1d(data, "x")
c1y = solvers.compact_1d(data, "y")
c2 = solvers.compact_2d(data, ("x", "y"))
gap = data["min_gap"]

canonical = {
    "layout_stats": stats,
    "graph_x": norm_graph(graph_x),
    "graph_y": norm_graph(graph_y),
    "longest_path_x": norm_positions(lp_x),
    "longest_path_y": norm_positions(lp_y),
    "compact_1d_x": norm_compact(c1x),
    "compact_1d_y": norm_compact(c1y),
    "is_legal_starter": solvers.is_legal(data, gap),
    "is_legal_after_x": solvers.is_legal(c1x["layout"], gap),
    "is_legal_after_y": solvers.is_legal(c1y["layout"], gap),
    "compact_2d": {
        "initial_width": c2["initial_width"],
        "initial_height": c2["initial_height"],
        "final_width": c2["final_width"],
        "final_height": c2["final_height"],
        "width_improved": c2["width_improved"],
        "height_improved": c2["height_improved"],
        "steps": [
            {"axis": s["axis"], "constraint_count": s["constraint_count"], "width": s["width"], "height": s["height"]}
            for s in c2["steps"]
        ],
        "objects": [pick_obj(o) for o in c2["layout"]["objects"]],
    },
}

# ---------- hardcoded constants vs the canonical JSON ----------
# Python has NO hardcoded copy: everything is read from the JSON at call time.
derived = {
    "object_count": stats["object_count"],
    "initial_width": stats["width"],
    "initial_height": stats["height"],
    "compact_x_width": c1x["after_span"],
    "min_gap": data["min_gap"],
    "x_constraint_count": len(graph_x["edges"]),
}
goldens_vs_derived = {
    "object_count": {"constant": 4, "derived": derived["object_count"], "match": derived["object_count"] == 4,
                     "note": "test_layout_stats asserts object_count == 4 (literal in test_solvers.py)"},
    "initial_width": {"constant": test_solvers.GOLDEN_INITIAL_WIDTH, "derived": derived["initial_width"],
                      "match": test_solvers.GOLDEN_INITIAL_WIDTH == derived["initial_width"],
                      "note": "test_solvers.GOLDEN_INITIAL_WIDTH vs layout_stats.width"},
    "initial_height": {"constant": test_solvers.GOLDEN_INITIAL_HEIGHT, "derived": derived["initial_height"],
                       "match": test_solvers.GOLDEN_INITIAL_HEIGHT == derived["initial_height"],
                       "note": "test_solvers.GOLDEN_INITIAL_HEIGHT vs layout_stats.height (all-objects bbox)"},
    "compact_x_width": {"constant": test_solvers.GOLDEN_COMPACTED_WIDTH, "derived": derived["compact_x_width"],
                        "match": test_solvers.GOLDEN_COMPACTED_WIDTH == derived["compact_x_width"],
                        "note": "test_solvers.GOLDEN_COMPACTED_WIDTH vs compact_1d(x).after_span"},
    "min_gap": {"constant": test_solvers.GOLDEN_MIN_GAP, "derived": derived["min_gap"],
                "match": test_solvers.GOLDEN_MIN_GAP == derived["min_gap"],
                "note": "test_solvers.GOLDEN_MIN_GAP vs JSON min_gap"},
    "x_constraint_count": {"constant": 5, "derived": derived["x_constraint_count"],
                           "match": derived["x_constraint_count"] >= 5,
                           "note": "test_constraint_graph_x asserts len(edges) >= 5 (lower bound, not equality)"},
}

constants_vs_json = {
    "min_gap": {"hardcoded": None, "json": data["min_gap"], "match": None},
    "chip": {"hardcoded": None, "json": data["chip"], "diffs": [], "identical": None},
    "starter": {"hardcoded": None, "json": data["objects"], "diffs": [], "identical": None},
    "goldens_vs_derived": goldens_vs_derived,
    "goldens_hardcoded": None,
    "note": "Python core reads chip/min_gap/objects from the passed data dict at call time (compactutil.load); no hardcoded copy exists. Constants above come from test_solvers.py documented goldens.",
}

# ---------- edge-case probes (mirrored exactly in compaction_probe_core.mjs) ----------
edge_probes = {}

# (a) rounding: Python int(round()) half-even vs JS Math.round half-up
values = [0.5, 1.5, 2.5, 3.5, 4.5, 10.5, -0.5, -2.5]
handfed = {"L_A": 0.5, "R_A": 2.5, "L_B": 3.5, "R_B": 4.5}
d_hand = mk_data([cell("A", 0, 0, 1, 1), cell("B", 0, 0, 1, 1)])
solvers._apply_axis_positions(d_hand, "x", handfed)
applied = {o["id"]: [o["x0"], o["x1"]] for o in d_hand["objects"]}
edge_probes["a_rounding"] = {
    "comment": "int(round()) half-even (PY) vs Math.round half-up (JS) in applyPositions; .5 values fed directly",
    "values": values,
    "rounded": [int(round(v)) for v in values],
    "handfed_positions": handfed,
    "applied_coords": applied,
    "apply_exported": True,  # solvers._apply_axis_positions is module-level importable
    "note": "PY _apply_axis_positions applied the handfed .5 positions directly (half-even).",
}

# (a2) float .5 coordinates end-to-end through compact1d
objs_a2 = [cell("A", 0, 0, 2.5, 4), cell("B", 5, 0, 7, 4)]
r_a2 = solvers.compact_1d(mk_data(objs_a2), "x")
edge_probes["a2_float_end_to_end"] = {
    "comment": "float .5 object coordinates through compact1d end-to-end (JS keeps floats + Math.round; PY int()-truncates + half-even)",
    "input_objects": [pick_obj(o) for o in objs_a2],
    "before_span": r_a2["before_span"],
    "after_span": r_a2["after_span"],
    "improved": r_a2["improved"],
    "positions": norm_positions(r_a2["positions"]),
    "result_objects": [pick_obj(o) for o in r_a2["layout"]["objects"]],
}

# (b) first-overlap-only break in the pair loop
objs_b = [cell("P", 0, 0, 10, 4), cell("Q", 5, 0, 8, 4), cell("R", 12, 0, 14, 4)]
d_b = mk_data(objs_b)
g_b = solvers.build_constraint_graph(d_b, "x")
r_b = solvers.compact_1d(d_b, "x")
edge_probes["b_first_overlap_break"] = {
    "comment": "P x-overlaps Q (first projection-overlapping right of P): no edge emitted for P, break skips R; the P->R gap edge is never created",
    "input_objects": [pick_obj(o) for o in objs_b],
    "graph": norm_graph(g_b),
    "compact": norm_compact(r_b),
    "is_legal_after": solvers.is_legal(r_b["layout"], 1),
}

# (c) wires kept in the graph only when axis == "x"
objs_c = [cell("A", 0, 0, 4, 4), wire("W", 0, 5, 10, 5)]
d_c = mk_data(objs_c)
gx_c = solvers.build_constraint_graph(d_c, "x")
gy_c = solvers.build_constraint_graph(d_c, "y")
ry_c = solvers.compact_1d(d_c, "y")
w_after_c = next(o for o in ry_c["layout"]["objects"] if o["id"] == "W")
edge_probes["c_wire_axis_filter"] = {
    "comment": "wire W must appear in the x graph (L_W/R_W) but not in the y graph (no B_W/T_W); a y pass must not move the wire",
    "input_objects": [pick_obj(o) for o in objs_c],
    "graph_x_nodes": sorted(gx_c["nodes"]),
    "graph_y_nodes": sorted(gy_c["nodes"]),
    "wire_in_graph_x": "L_W" in gx_c["nodes"] and "R_W" in gx_c["nodes"],
    "wire_in_graph_y": "B_W" in gy_c["nodes"] or "T_W" in gy_c["nodes"],
    "wire_y_after_compact_y": [w_after_c["y0"], w_after_c["y1"]],
}

# (d) is_legal edge cases (gap = 2 passed explicitly on both sides)
cases_d = {
    "overlap": [cell("A", 0, 0, 4, 4), cell("B", 2, 2, 6, 6)],
    "x_eq_gap": [cell("A", 0, 0, 4, 4), cell("B", 6, 0, 10, 4)],
    "x_below_gap": [cell("A", 0, 0, 4, 4), cell("B", 5, 0, 9, 4)],
    "y_below_gap": [cell("A", 0, 0, 4, 4), cell("B", 0, 5, 4, 9)],
    "diagonal_near_miss": [cell("A", 0, 0, 4, 4), cell("B", 5, 5, 9, 9)],
    "diagonal_eq_gap": [cell("A", 0, 0, 4, 4), cell("B", 6, 6, 10, 10)],
    "touching_x": [cell("A", 0, 0, 4, 4), cell("B", 4, 0, 8, 4)],
    "wire_overlap_exempt": [cell("A", 0, 0, 4, 4), wire("W", 2, 2, 6, 6)],
}
results_d = {name: solvers.is_legal(mk_data(objs), 2) for name, objs in cases_d.items()}
edge_probes["d_is_legal_edges"] = {
    "comment": "gap=2 explicit; equality at exactly min_gap must PASS; diagonal near-miss (0<dx<gap AND 0<dy<gap) is a known blind spot; wires exempt",
    "gap": 2,
    "results": results_d,
}

# (e) longest-path: weight cast, epsilon 1e-12, source forcing, unreachable nodes
g_e1 = {"nodes": ["SRC_X", "A", "B"], "edges": [["A", "SRC_X", 1], ["B", "A", 1], ["B", "SRC_X", 2.5]]}
g_e2 = {"nodes": ["SRC_X", "A", "B"], "edges": [["A", "SRC_X", 1], ["B", "A", 1], ["B", "SRC_X", 2.0000000000005]]}
g_e3 = {"nodes": ["SRC_X", "A", "B"], "edges": [["A", "SRC_X", 1], ["B", "A", 1], ["B", "SRC_X", 2.000000000002]]}
g_e4 = {"nodes": ["SRC_X", "A", "Z"], "edges": [["A", "SRC_X", 0], ["SRC_X", "A", 5]]}
edge_probes["e_epsilon_sources"] = {
    "comment": "e1 float weight cast (PY int()s weights, JS keeps floats); e2/e3 epsilon 1e-12 below/above; e4 source forced to 0 despite incoming edge, unreachable node stays 0",
    "e1_weight_cast": norm_positions(solvers.longest_path_compact(g_e1)),
    "e2_epsilon_below": norm_positions(solvers.longest_path_compact(g_e2)),
    "e3_epsilon_above": norm_positions(solvers.longest_path_compact(g_e3)),
    "e4_source_forcing": norm_positions(solvers.longest_path_compact(g_e4)),
}

# (f) touching pairs (left.hi == right.lo) still receive gap edges
objs_f = [cell("A", 0, 0, 4, 4), cell("B", 4, 0, 8, 4)]
d_f = mk_data(objs_f)
g_f = solvers.build_constraint_graph(d_f, "x")
r_f = solvers.compact_1d(d_f, "x")
a_f = next(o for o in r_f["layout"]["objects"] if o["id"] == "A")
b_f = next(o for o in r_f["layout"]["objects"] if o["id"] == "B")
edge_probes["f_touching_pairs"] = {
    "comment": "A.hi == B.lo == 4 (touching): gap edge must still be emitted and the pass must push B to exactly min_gap",
    "input_objects": [pick_obj(o) for o in objs_f],
    "graph": norm_graph(g_f),
    "compact": norm_compact(r_f),
    "gap_after_x": b_f["x0"] - a_f["x1"],
    "is_legal_after": solvers.is_legal(r_f["layout"], 1),
}

# (g) exact x-axis edge count on the canonical instance
edge_probes["g_x_edge_count"] = {
    "comment": "hand count says 10 = 4 size + 2 gap + 4 anchor; JS GOLDENS claims xConstraintMin 8; Python test asserts >= 5",
    "edge_count": len(graph_x["edges"]),
    "ordered_edges": [[e[0], e[1], e[2]] for e in graph_x["edges"]],
    "nodes_sorted": sorted(graph_x["nodes"]),
    "hand_count": 10,
}

# (i) chip anchor presence (structural): PY anchors only when data has a chip
objs_i = [cell("A", 0, 0, 4, 4), cell("B", 8, 0, 12, 4)]
d_i = mk_data(objs_i, chip=None)  # no chip key
g_i = solvers.build_constraint_graph(d_i, "x")
edge_probes["i_chip_anchor"] = {
    "comment": "layout without a chip: PY build_constraint_graph adds no SRC anchor; JS buildConstraintGraph always adds SRC_X (chip param is void)",
    "input_objects": [pick_obj(o) for o in objs_i],
    "edge_count": len(g_i["edges"]),
    "nodes": sorted(g_i["nodes"]),
    "has_src_anchor": "SRC_X" in g_i["nodes"],
}

# (j) min_gap default source (structural): PY reads layout['min_gap']; JS defaults to hardcoded MIN_GAP
objs_j = [cell("A", 0, 0, 4, 4), cell("B", 6, 0, 10, 4)]  # dx = 2
d_j = mk_data(objs_j, min_gap=3)
edge_probes["j_min_gap_default"] = {
    "comment": "layout min_gap=3, pair at dx=2: illegal at gap 3, legal at gap 1; probes each twin's DEFAULT gap source",
    "layout_min_gap": 3,
    "is_legal_default": solvers.is_legal(d_j),  # PY default reads layout["min_gap"] = 3
    "is_legal_explicit_gap3": solvers.is_legal(d_j, 3),
    "is_legal_explicit_gap1": solvers.is_legal(d_j, 1),
    "default_gap_source": "layout['min_gap'] read per call (injectable via the data dict)",
}

# ---------- later-lab APIs (OUT of Lab 06 scope; recorded for the boundary audit) ----------
later_lab = {}
s_seq = solvers.sequential_compact(data)
later_lab["sequential_compact"] = {
    "initial_width": s_seq["initial_width"],
    "initial_height": s_seq["initial_height"],
    "final_width": s_seq["final_width"],
    "final_height": s_seq["final_height"],
    "x_constraints": s_seq["x_constraints"],
    "y_constraints": s_seq["y_constraints"],
    "legal": s_seq["legal"],
    "improved": s_seq["improved"],
    "objects": [pick_obj(o) for o in s_seq["layout"]["objects"]],
}
w_obj = next(o for o in data["objects"] if o["id"] == "W")
j_obj = solvers.add_jog(dict(w_obj), 10, 8)
later_lab["add_jog"] = {"id": j_obj["id"], "jog": j_obj["jog"], "points": j_obj["points"], "stretched": j_obj["stretched"]}
sh_obj = solvers.shear_channel_lite(data, 8, 13, 1)
later_lab["shear_channel_lite"] = {
    "moved": sh_obj["moved"],
    "delta_y": sh_obj["delta_y"],
    "channel": list(sh_obj["channel"]),
    "objects": [pick_obj(o) for o in sh_obj["layout"]["objects"]],
}
bb_cells = compactutil.bbox([o for o in data["objects"] if o.get("kind") != "wire"])
st_obj = solvers.stretch_wire_to_bbox(dict(w_obj), bb_cells)
later_lab["stretch_wire_to_bbox"] = {"wire_after": pick_obj(st_obj), "jog": st_obj.get("jog")}

dump = {
    "probe": "python-core",
    "core_path": str(common_dir),
    "json_path": str(json_path),
    "canonical": canonical,
    "constants_vs_json": constants_vs_json,
    "edge_probes": edge_probes,
    "later_lab_apis_out_of_scope": later_lab,
}

out_path.write_text(json.dumps(dump, indent=2) + "\n", encoding="utf-8")
print(f"wrote {out_path}")
print(
    f"py_height={stats['height']} x_edges={len(graph_x['edges'])} "
    f"compact_x={c1x['before_span']}->{c1x['after_span']} improved={c1x['improved']}"
)
