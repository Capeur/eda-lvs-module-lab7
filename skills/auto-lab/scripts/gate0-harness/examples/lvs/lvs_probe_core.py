#!/usr/bin/env python3
"""Gate 0 parity probe — Python reference dump for learn_lvs Lab 07 (device-match).

Mirror of lvs_probe_core.mjs: same dump shape, same edge probes, run against
courses/learn_lvs/common/solvers.py on the canonical tiny_lvs.json.
Usage: lvs_probe_core.py <clone_dir> <out.json>
Read-only w.r.t. the clone; writes only <out.json>.
"""
import copy
import json
import sys
from pathlib import Path

clone = Path(sys.argv[1])
out_path = Path(sys.argv[2])
sys.path.insert(0, str(clone / "courses/learn_lvs/common"))

import solvers  # noqa: E402

canon = json.loads((clone / "courses/learn_lvs/common/tiny_lvs.json").read_text(encoding="utf-8"))


def capture(fn):
    try:
        return {"ok": True, "value": fn()}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error_type": type(e).__name__, "error": str(e)}


# ---- 1. hardcoded STARTER vs canonical JSON (Python reads the JSON directly) --
hardcoded_vs_json = {
    "starter_identical": None,
    "note": "Python reference reads tiny_lvs.json directly; no hardcoded copy exists on this side",
}

# ---- 2. GOLDENS ---------------------------------------------------------------
goldens = dict(solvers.GOLDENS)

# ---- 3. canonical dumps --------------------------------------------------------
canonical = {
    "schematic_graph": solvers.schematic_graph(canon),
    "recognize_devices": solvers.recognize_devices(canon),
    "extract_nets": solvers.extract_nets(canon),
    "layout_graph": solvers.layout_graph(canon),
    "pin_binding": solvers.pin_binding(canon),
    "match_devices": solvers.match_devices(canon),
    "lvs_compare": solvers.lvs_compare(canon),
    "lvs_engine_ok": solvers.lvs_engine(canon)["ok"],
}
canonical_on_hardcoded_starter = {
    "note": "n/a on the Python side (no hardcoded STARTER); JS-side dump covers STARTER drift",
}

# ---- 4. edge probes (same mutations as the JS probe) ---------------------------
edge = {}

d = copy.deepcopy(canon)
d["layout"]["nets"] = {
    "net_a": {"shapes": ["m1_a"], "port": "a"},
    "Net_b": {"shapes": ["m1_y"], "port": "y"},
    "net_A": {"shapes": ["poly"], "port": "vss"},
    "net_10": {"shapes": ["m1_vss"]},
    "net_2": {"shapes": ["m1_vdd"]},
}
edge["extract_nets_sort_mixed_case"] = {
    "comment": "net id sort order: JS extractNets uses localeCompare, Python sorted() uses code points",
    **capture(lambda: [r["id"] for r in solvers.extract_nets(d)["nets"]]),
}

d = copy.deepcopy(canon)
d["layout"]["devices"] = [
    {"id": "X1", "type": "nmos", "pins": {"G": "net_a", "D": "net_y", "S": "net_vss"}},
    {"id": "X10", "type": "pmos", "pins": {"G": "net_a", "D": "net_y", "S": "net_vdd"}},
    {"id": "X2", "type": "nmos", "pins": {"G": "net_a", "D": "net_y", "S": "net_vss"}},
]
d["schematic"]["devices"] = [
    {"id": "mn1", "type": "nmos", "pins": {"G": "a", "D": "y", "S": "vss"}},
    {"id": "mp1", "type": "pmos", "pins": {"G": "a", "D": "y", "S": "vdd"}},
]
d["binding"]["devices"] = {"X2": "mn1", "X10": "mp1", "X1": "mn1"}
edge["match_bind_prefix_keys"] = {
    "comment": "bind entry iteration order: JS Object.entries().sort() (stringifies pairs) vs Python sorted(items()) (tuple compare)",
    **capture(lambda: [m["layout"] for m in solvers.match_devices(d)["matched"]]),
}

d = copy.deepcopy(canon)
d["binding"]["devices"] = {"X9": "mn1"}
edge["match_dangling_binding"] = {
    "comment": "binding references a layout device that does not exist — crash class probe",
    **capture(lambda: solvers.match_devices(d)),
}

d = copy.deepcopy(canon)
del d["binding"]["nets"]["net_y"]
edge["compare_missing_net_binding"] = {
    "comment": "net_mismatch entry when the layout net has no binding: JS mapped=undefined (key dropped by JSON.stringify) vs Python mapped=None (null)",
    **capture(lambda: solvers.lvs_compare(d)["mismatches"]),
}

d = copy.deepcopy(canon)
del d["layout"]["nets"]["net_y"]["port"]
edge["extract_net_no_port"] = {
    "comment": "net row without port: JS port=undefined (key dropped) vs Python port=None (null)",
    **capture(lambda: solvers.extract_nets(d)["nets"]),
}

d = copy.deepcopy(canon)
d["layout"]["devices"][0]["pins"]["B"] = "net_a"
edge["compare_pin_missing"] = {
    "comment": "pin present on layout device only -> pin_missing entry shape parity",
    **capture(lambda: solvers.lvs_compare(d)["mismatches"]),
}

d = copy.deepcopy(canon)
d["schematic"]["ports"] = {"a": "input", "Y": "output", "vdd": "power", "vss": "ground"}
d["schematic"]["devices"][0]["pins"]["D"] = "Y"
d["schematic"]["devices"][1]["pins"]["D"] = "Y"
edge["sch_nets_sort_mixed_case"] = {
    "comment": "schematic net list order with mixed-case names",
    **capture(lambda: solvers.schematic_graph(d)["nets"]),
}

d = copy.deepcopy(canon)
d["layout"]["devices"][0]["type"] = "pmos"  # X0 bound to mn1 (nmos)
edge["match_type_mismatch"] = {
    "comment": "bound pair with disagreeing types -> mismatch entry + counts",
    **capture(lambda: solvers.match_devices(d)),
}

dump = {
    "probe": "lvs_probe_core.py (Python reference)",
    "hardcoded_vs_json": hardcoded_vs_json,
    "goldens": goldens,
    "canonical": canonical,
    "canonical_on_hardcoded_starter": canonical_on_hardcoded_starter,
    "edge_probes": edge,
}
out_path.write_text(json.dumps(dump, indent=2) + "\n", encoding="utf-8")
print("wrote", out_path)
