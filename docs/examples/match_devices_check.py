#!/usr/bin/env python3
"""Golden self-check for module03-01 device matching (learn_lvs Lab 07, Track A).

    python3 examples/match_devices_check.py                     # check every instance + probe (all tables)
    python3 examples/match_devices_check.py --show              # print the rules and every golden table
    python3 examples/match_devices_check.py --instance examples/type_flip.json
    python3 examples/match_devices_check.py --impl my_match.py  # check YOUR functions
    python3 examples/match_devices_check.py --vs-node           # 0-DELTA vs the JS twin (examples/match_node.mjs)
    python3 examples/match_devices_check.py --json              # the match-scene data file (storyboard.md "Match scene")
    python3 examples/match_devices_check.py --json-dir DIR      # lessons bundle: one scene file per instance + traces + seeds
    python3 examples/match_devices_check.py --dump-goldens      # regenerate the GOLDENS block below

Your file may define any of (data = the instance dict loaded from an examples/*.json file; same
calling convention as courses/learn_lvs/common/solvers.py, so you can compare):
    validate_binding(data) -> None when every bound pair references existing devices, else raises
        ValueError with the exact R5 message.
    match_devices(data)    -> {"matched": [entry, ...], "mismatches": [entry, ...],
                               "count": int, "mismatch_count": int}   ("mismatchCount" also accepted)
        entry = {"layout": str, "schematic": str, "type": str, "ok": bool}  (exactly these four keys)
        raises ValueError with the exact R5 message on dangling references / a missing binding table.
Functions you have not written yet are reported as SKIP. Never mutate the data you are given.

SCOPE (CURRICULUM_MAP standing gates): this module owns device matching only — the binding plus the
type agreement, the matched[]/mismatches[] partition and count/mismatchCount. Graph construction and
the binding table itself belong to earlier labs (one-sentence reference max); any connectivity
comparison after matching belongs to a later lab and never appears in this module's content — the
built-in N+1 ban scan enforces that on every run.

THE RULES (written exactly, because the course code never wrote them down)
    R1  processing order. Bound pairs are processed in CODE-POINT-sorted layout-id order — Python
        sorted() on the id strings: never file order, never locale/numeric collation, never a sort of
        stringified "key,value" pairs. Pinned examples: ["X0","x1","A","a"] -> ["A","X0","a","x1"];
        ["X1","X10","X2"] -> ["X1","X10","X2"]; ["X1","X1+"] -> ["X1","X1+"] (key sort: a prefix sorts
        before its extension); astral ids sort by true code point (["X\\uE000","X\\U0001F600"] ->
        ["X\\uE000","X\\U0001F600"]), not by UTF-16 code units. (Gate 0 D1: JS localeCompare diverges
        from Python sorted() on mixed-case/numeric ids.)
    R2  verdict. For each bound pair (layout id L -> schematic id S): ok = (layout[L].type ==
        schematic[S].type). The entry is {"layout": L, "schematic": S, "type": layout[L].type,
        "ok": ok} — "type" is the LAYOUT device's type, also when the two types disagree. A name
        binding alone is NOT a match.
    R3  partition and counters. ok entries append to matched[], the rest to mismatches[], each list in
        processing order. count = len(matched); mismatchCount = len(mismatches). The wire spelling is
        camelCase "mismatchCount"; the course Python API spells it "mismatch_count" — this checker
        accepts both from --impl and always emits camelCase on the wire.
    R4  unbound devices. Layout or schematic devices with no binding entry are IGNORED: not matched,
        not mismatches, not counted. A binding that names only some devices matches only those.
    R5  up-front validation (Gate 0 D4). Before any verdict, every binding.devices entry is validated
        in code-point layout-id order, layout id first then schematic id; the first dangling reference
        raises ValueError("binding references unknown layout device '<id>'") or
        ValueError("binding references unknown schematic device '<id>'") — a clean error naming the
        id, never a raw KeyError/TypeError. A missing "binding" section or a missing "devices" key
        raises ValueError("missing binding.devices table"); a present-but-empty table {} is valid and
        matches 0/0. The lesson-scene build wraps the message as "match: <message>" (storyboard.md,
        section "Match scene").
    R6  wire format (Gate 0 D2/D3 policy). The --json scene document carries EXACTLY the keys of
        lesson-animator/reference/storyboard.md section "Match scene": top level {schematic, layout,
        binding, match}; device cards {id, type, pins}; binding {devices} only; match {matched,
        mismatches, count, mismatchCount}; verdict entries {layout, schematic, type, ok}. Every key
        the format defines is always present — absent values are explicit null (a pin with no net
        serializes as "G": null) or empty containers, never a dropped key. Device cards keep instance
        file order (display order); binding.devices keys emit in code-point order. Match scope only:
        nets, ports, shapes and the net binding table never appear on the wire.
    R7  determinism. No PRNG anywhere: the instance file alone determines every verdict and its order,
        so Python and the JS twin (examples/match_node.mjs) agree 0-DELTA — proven live by --vs-node
        on every instance and probe, including the R1 comparator edge cases.

Standard library only; runs with `python3` from anywhere (paths resolve from __file__).
--vs-node needs `node` and examples/match_node.mjs. Set PYTHONDONTWRITEBYTECODE=1 so common/ stays clean.
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import pprint
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # do not leave __pycache__ in common/

HERE = Path(__file__).resolve().parent
MODULE = HERE.parent
COURSE = MODULE.parent
ROOT = HERE.parents[3]  # the clone root (courses/learn_lvs/<module>/examples -> up 3)
COMMON = ROOT / "courses" / "learn_lvs" / "common"
CANON_JSON = COMMON / "tiny_lvs.json"
UPSTREAM_JS = ROOT / "platform" / "assets" / "lvs-core.js"
TWIN = HERE / "match_node.mjs"

# N+1 ban list (CURRICULUM_MAP, Lab 07 row): these Lab 08+ terms must never appear in this
# module's learner-facing content. The checker and its twin are developer tools (they reference the
# read-only upstream file path for the --vs-node evidence) and are excluded from the scan.
BANNED_TERMS = [
    "net_mismatch", "pin_missing", "device_type", "matchedNets", "matched_nets",
    "matchedNetCount", "matched_net_count", "lvsCompare", "lvsEngine", "lvs_compare", "lvs_engine",
]


# ---------------- the reference implementation (the written rules R1-R7) ----------------
def validate_binding(data):
    """R5: up-front validation. Returns None when every bound pair references existing devices."""
    bind = data.get("binding")
    if not isinstance(bind, dict) or "devices" not in bind or not isinstance(bind["devices"], dict):
        raise ValueError("missing binding.devices table")
    lay = {d["id"] for d in data["layout"]["devices"]}
    sch = {d["id"] for d in data["schematic"]["devices"]}
    for lid in sorted(bind["devices"]):  # R1: code-point order (Python str sort)
        if lid not in lay:
            raise ValueError(f"binding references unknown layout device '{lid}'")
        sid = bind["devices"][lid]
        if sid not in sch:
            raise ValueError(f"binding references unknown schematic device '{sid}'")
    return None


def match_devices(data):
    """R1-R5 reference. Returns the wire-shape result dict (camelCase mismatchCount)."""
    validate_binding(data)
    bind = data["binding"]["devices"]
    lay = {d["id"]: d for d in data["layout"]["devices"]}
    sch = {d["id"]: d for d in data["schematic"]["devices"]}
    matched, mismatches = [], []
    for lid in sorted(bind):  # R1
        sid = bind[lid]
        L, S = lay[lid], sch[sid]
        ok = L["type"] == S["type"]  # R2
        entry = {"layout": lid, "schematic": sid, "type": L["type"], "ok": ok}  # R2: layout type
        (matched if ok else mismatches).append(entry)  # R3
    return {"matched": matched, "mismatches": mismatches,
            "count": len(matched), "mismatchCount": len(mismatches)}


def _wire_device(d):
    """R6: a device card carries exactly {id, type, pins}; absent pins -> {} (key present)."""
    pins = d.get("pins")
    return {"id": d["id"], "type": d["type"], "pins": dict(pins) if isinstance(pins, dict) else {}}


def build_scene_doc(data, match=None):
    """R6: the exact match-scene wire document (storyboard.md section "Match scene")."""
    validate_binding(data)
    m = match if match is not None else match_devices(data)
    bind = data["binding"]["devices"]
    return {
        "schematic": {"devices": [_wire_device(d) for d in data["schematic"]["devices"]]},
        "layout": {"devices": [_wire_device(d) for d in data["layout"]["devices"]]},
        "binding": {"devices": {lid: bind[lid] for lid in sorted(bind)}},  # R1 key order on the wire
        "match": {"matched": m["matched"], "mismatches": m["mismatches"],
                  "count": m["count"], "mismatchCount": m["mismatchCount"]},
    }


def build_trace(data):
    """The per-run trace for the lessons bundle: every pair verdict in processing order (R1)."""
    validate_binding(data)
    bind = data["binding"]["devices"]
    lay = {d["id"]: d for d in data["layout"]["devices"]}
    sch = {d["id"]: d for d in data["schematic"]["devices"]}
    steps, count, mismatch = [], 0, 0
    for i, lid in enumerate(sorted(bind), 1):
        sid = bind[lid]
        L, S = lay[lid], sch[sid]
        ok = L["type"] == S["type"]
        count += 1 if ok else 0
        mismatch += 0 if ok else 1
        steps.append({"pair": i, "layout": lid, "schematic": sid,
                      "layoutType": L["type"], "schematicType": S["type"], "ok": ok,
                      "countAfter": count, "mismatchCountAfter": mismatch})
    return {"steps": steps, "count": count, "mismatchCount": mismatch}


REF_FNS = {"match_devices": match_devices, "validate_binding": validate_binding}


# ---------------- code probes (synthetic mutations of the canonical instance) ----------------
def _dev(did, dtype, nets):
    return {"id": did, "type": dtype, "pins": dict(nets)}


SCH_PINS_N = {"G": "a", "D": "y", "S": "vss"}
SCH_PINS_P = {"G": "a", "D": "y", "S": "vdd"}
LAY_PINS_N = {"G": "net_a", "D": "net_y", "S": "net_vss"}
LAY_PINS_P = {"G": "net_a", "D": "net_y", "S": "net_vdd"}


def probe_mixed_case_sort(d):
    """R1/D1: mixed-case ids — code-point order ["A","X0","a","x1"], NOT locale order."""
    d = copy.deepcopy(d)
    d["schematic"]["devices"] = [_dev("mn1", "nmos", SCH_PINS_N), _dev("mn2", "nmos", SCH_PINS_N),
                                 _dev("mp1", "pmos", SCH_PINS_P), _dev("mp2", "pmos", SCH_PINS_P)]
    d["layout"]["devices"] = [_dev("x1", "pmos", LAY_PINS_P), _dev("X0", "nmos", LAY_PINS_N),
                              _dev("a", "pmos", LAY_PINS_P), _dev("A", "nmos", LAY_PINS_N)]
    d["binding"]["devices"] = {"x1": "mp2", "X0": "mn1", "a": "mp1", "A": "mn2"}
    return d


def probe_prefix_keys(d):
    """R1 regression keep (Gate 0 parity-OK probe): X1/X10/X2 -> ["X1","X10","X2"]."""
    d = copy.deepcopy(d)
    d["schematic"]["devices"] = [_dev("mn1", "nmos", SCH_PINS_N), _dev("mp1", "pmos", SCH_PINS_P),
                                 _dev("mn2", "nmos", SCH_PINS_N)]
    d["layout"]["devices"] = [_dev("X2", "nmos", LAY_PINS_N), _dev("X10", "pmos", LAY_PINS_P),
                              _dev("X1", "nmos", LAY_PINS_N)]
    d["binding"]["devices"] = {"X2": "mn2", "X10": "mp1", "X1": "mn1"}
    return d


def probe_prefix_pair_sort(d):
    """R1 latent risk: key sort ["X1","X1+"] vs stringified-pair sort (JS Object.entries().sort())."""
    d = copy.deepcopy(d)
    d["schematic"]["devices"] = [_dev("mn1", "nmos", SCH_PINS_N), _dev("mp1", "pmos", SCH_PINS_P)]
    d["layout"]["devices"] = [_dev("X1+", "pmos", LAY_PINS_P), _dev("X1", "nmos", LAY_PINS_N)]
    d["binding"]["devices"] = {"X1+": "mp1", "X1": "mn1"}
    return d


def probe_astral_codepoint(d):
    """R1 latent risk: true code points vs UTF-16 code units (astral id vs BMP private-use id)."""
    d = copy.deepcopy(d)
    d["schematic"]["devices"] = [_dev("mn1", "nmos", SCH_PINS_N), _dev("mp1", "pmos", SCH_PINS_P)]
    d["layout"]["devices"] = [_dev("X\U0001F600", "nmos", LAY_PINS_N), _dev("X\uE000", "pmos", LAY_PINS_P)]
    d["binding"]["devices"] = {"X\U0001F600": "mn1", "X\uE000": "mp1"}
    return d


def probe_type_mismatch(d):
    """R2 regression keep (Gate 0 parity-OK probe): X0 flipped to pmos, bound to mn1 (nmos)."""
    d = copy.deepcopy(d)
    d["layout"]["devices"][0]["type"] = "pmos"
    return d


def probe_null_pin_wire(d):
    """R6/D2-D3 wire policy: a pin with no net stays an EXPLICIT null on the wire, key never dropped."""
    d = copy.deepcopy(d)
    d["layout"]["devices"][0]["pins"] = {"G": None, "D": "net_y", "S": "net_vss"}
    return d


def probe_missing_binding(d):
    """R5: no "binding" section at all -> clean ValueError, not a raw KeyError."""
    d = copy.deepcopy(d)
    del d["binding"]
    return d


def probe_missing_devices_key(d):
    """R5: "binding" present but without the "devices" key -> clean ValueError."""
    d = copy.deepcopy(d)
    d["binding"] = {}
    return d


PROBES = {
    "mixed_case_sort": {"mutate": probe_mixed_case_sort},
    "prefix_keys": {"mutate": probe_prefix_keys},
    "prefix_pair_sort": {"mutate": probe_prefix_pair_sort},
    "astral_codepoint": {"mutate": probe_astral_codepoint},
    "type_mismatch": {"mutate": probe_type_mismatch},
    "null_pin_wire": {"mutate": probe_null_pin_wire,
                      "goldenExtra": lambda data: {"wirePins": {"layoutIndex": 0,
                                                                 "pins": data["layout"]["devices"][0]["pins"]}}},
    "missing_binding": {"mutate": probe_missing_binding},
    "missing_devices_key": {"mutate": probe_missing_devices_key},
}


# ---------------- cases: file instances + code probes ----------------
def load_file_cases(only=None):
    files = [Path(only)] if only else sorted(HERE.glob("*.json"))
    cases = []
    for f in files:
        if not f.exists():
            continue
        cases.append({"stem": f.stem, "data": json.loads(f.read_text(encoding="utf-8")),
                      "origin": f.name})
    return cases


def load_probe_cases():
    canon = json.loads((HERE / "tiny_lvs.json").read_text(encoding="utf-8"))
    return [{"stem": name, "data": spec["mutate"](canon), "origin": "code probe"}
            for name, spec in PROBES.items()]


def golden_for(case):
    """Compute one golden entry with the reference (used by --dump-goldens)."""
    data = case["data"]
    try:
        m = match_devices(copy.deepcopy(data))
        g = {"matched": m["matched"], "mismatches": m["mismatches"],
             "count": m["count"], "mismatchCount": m["mismatchCount"]}
    except ValueError as e:
        return {"error": str(e)}
    spec = PROBES.get(case["stem"])
    if spec and "goldenExtra" in spec:
        g.update(spec["goldenExtra"](data))
    return g


# ---------------- goldens (pinned literals; regenerate with --dump-goldens) ----------------
# >>> GOLDENS >>>
GOLDENS = {'instances': {'dangling_layout': {'error': "binding references unknown layout device 'X9'"},
               'dangling_schematic': {'error': "binding references unknown schematic device 'mn9'"},
               'empty_binding': {'matched': [], 'mismatches': [], 'count': 0, 'mismatchCount': 0},
               'sort_order': {'matched': [{'layout': 'A0', 'schematic': 'mp1', 'type': 'pmos', 'ok': True},
                                          {'layout': 'X2', 'schematic': 'mn2', 'type': 'nmos', 'ok': True},
                                          {'layout': 'x1', 'schematic': 'mp2', 'type': 'pmos', 'ok': True}],
                              'mismatches': [{'layout': 'X10',
                                              'schematic': 'mn1',
                                              'type': 'pmos',
                                              'ok': False}],
                              'count': 3,
                              'mismatchCount': 1},
               'tiny_lvs': {'matched': [{'layout': 'X0', 'schematic': 'mn1', 'type': 'nmos', 'ok': True},
                                        {'layout': 'X1', 'schematic': 'mp1', 'type': 'pmos', 'ok': True}],
                            'mismatches': [],
                            'count': 2,
                            'mismatchCount': 0},
               'type_flip': {'matched': [{'layout': 'X0', 'schematic': 'mn1', 'type': 'nmos', 'ok': True}],
                             'mismatches': [{'layout': 'X1',
                                             'schematic': 'mp1',
                                             'type': 'nmos',
                                             'ok': False}],
                             'count': 1,
                             'mismatchCount': 1},
               'unbound_device': {'matched': [{'layout': 'X0',
                                               'schematic': 'mn1',
                                               'type': 'nmos',
                                               'ok': True},
                                              {'layout': 'X1',
                                               'schematic': 'mp1',
                                               'type': 'pmos',
                                               'ok': True}],
                                  'mismatches': [],
                                  'count': 2,
                                  'mismatchCount': 0},
               'mixed_case_sort': {'matched': [{'layout': 'A',
                                                'schematic': 'mn2',
                                                'type': 'nmos',
                                                'ok': True},
                                               {'layout': 'X0',
                                                'schematic': 'mn1',
                                                'type': 'nmos',
                                                'ok': True},
                                               {'layout': 'a',
                                                'schematic': 'mp1',
                                                'type': 'pmos',
                                                'ok': True},
                                               {'layout': 'x1',
                                                'schematic': 'mp2',
                                                'type': 'pmos',
                                                'ok': True}],
                                   'mismatches': [],
                                   'count': 4,
                                   'mismatchCount': 0},
               'prefix_keys': {'matched': [{'layout': 'X1', 'schematic': 'mn1', 'type': 'nmos', 'ok': True},
                                           {'layout': 'X10', 'schematic': 'mp1', 'type': 'pmos', 'ok': True},
                                           {'layout': 'X2', 'schematic': 'mn2', 'type': 'nmos', 'ok': True}],
                               'mismatches': [],
                               'count': 3,
                               'mismatchCount': 0},
               'prefix_pair_sort': {'matched': [{'layout': 'X1',
                                                 'schematic': 'mn1',
                                                 'type': 'nmos',
                                                 'ok': True},
                                                {'layout': 'X1+',
                                                 'schematic': 'mp1',
                                                 'type': 'pmos',
                                                 'ok': True}],
                                    'mismatches': [],
                                    'count': 2,
                                    'mismatchCount': 0},
               'astral_codepoint': {'matched': [{'layout': 'X\ue000',
                                                 'schematic': 'mp1',
                                                 'type': 'pmos',
                                                 'ok': True},
                                                {'layout': 'X😀',
                                                 'schematic': 'mn1',
                                                 'type': 'nmos',
                                                 'ok': True}],
                                    'mismatches': [],
                                    'count': 2,
                                    'mismatchCount': 0},
               'type_mismatch': {'matched': [{'layout': 'X1',
                                              'schematic': 'mp1',
                                              'type': 'pmos',
                                              'ok': True}],
                                 'mismatches': [{'layout': 'X0',
                                                 'schematic': 'mn1',
                                                 'type': 'pmos',
                                                 'ok': False}],
                                 'count': 1,
                                 'mismatchCount': 1},
               'null_pin_wire': {'matched': [{'layout': 'X0', 'schematic': 'mn1', 'type': 'nmos', 'ok': True},
                                             {'layout': 'X1',
                                              'schematic': 'mp1',
                                              'type': 'pmos',
                                              'ok': True}],
                                 'mismatches': [],
                                 'count': 2,
                                 'mismatchCount': 0,
                                 'wirePins': {'layoutIndex': 0,
                                              'pins': {'G': None, 'D': 'net_y', 'S': 'net_vss'}}},
               'missing_binding': {'error': 'missing binding.devices table'},
               'missing_devices_key': {'error': 'missing binding.devices table'}}}
# <<< GOLDENS <<<


# ---------------- result normalization (learner output -> wire shape) ----------------
def normalize_match(obj):
    """Map a match_devices result to the wire shape. Returns (normalized or None, problems)."""
    problems = []
    if not isinstance(obj, dict):
        return None, [f"result is {type(obj).__name__}, not a dict"]
    extra = set(obj) - {"matched", "mismatches", "count", "mismatch_count", "mismatchCount"}
    if extra:
        problems.append(f"unexpected top-level keys {sorted(extra)} (R6: exact shape, no extra keys)")
    for k in ("matched", "mismatches", "count"):
        if k not in obj:
            problems.append(f"missing key '{k}' (R6: never a dropped key)")
    if "mismatch_count" not in obj and "mismatchCount" not in obj:
        problems.append("missing key 'mismatch_count' (or 'mismatchCount') (R6: never a dropped key)")
    if "mismatch_count" in obj and "mismatchCount" in obj and obj["mismatch_count"] != obj["mismatchCount"]:
        problems.append("'mismatch_count' and 'mismatchCount' disagree")
    if problems:
        return None, problems

    def norm_entries(lst, name):
        if not isinstance(lst, list):
            problems.append(f"'{name}' is not a list")
            return None
        out = []
        for i, e in enumerate(lst):
            if not isinstance(e, dict) or set(e) != {"layout", "schematic", "type", "ok"}:
                problems.append(f"{name}[{i}] keys {sorted(e) if isinstance(e, dict) else type(e).__name__}"
                                " != exactly {layout, schematic, type, ok} (R6)")
                return None
            if not (isinstance(e["layout"], str) and isinstance(e["schematic"], str)
                    and isinstance(e["type"], str) and isinstance(e["ok"], bool)):
                problems.append(f"{name}[{i}] wrong value types (layout/schematic/type str, ok bool)")
                return None
            out.append({"layout": e["layout"], "schematic": e["schematic"],
                        "type": e["type"], "ok": e["ok"]})
        return out

    matched = norm_entries(obj["matched"], "matched")
    mismatches = norm_entries(obj["mismatches"], "mismatches")
    if problems:
        return None, problems
    count, mc = obj["count"], obj.get("mismatchCount", obj.get("mismatch_count"))
    for label, v in (("count", count), ("mismatch_count", mc)):
        if not isinstance(v, int) or isinstance(v, bool):
            problems.append(f"'{label}' is not an int")
    if problems:
        return None, problems
    if count != len(matched):
        problems.append(f"count={count} but matched[] has {len(matched)} entries (R3: count = len(matched))")
    if mc != len(mismatches):
        problems.append(f"mismatch_count={mc} but mismatches[] has {len(mismatches)} entries (R3)")
    if problems:
        return None, problems
    return {"matched": matched, "mismatches": mismatches, "count": count, "mismatchCount": mc}, []


# ---------------- report helpers ----------------
class Report:
    def __init__(self):
        self.ok = self.fail = self.skip = 0

    def add(self, ok, label, detail=""):
        if ok is None:
            self.skip += 1
            print(f"SKIP  {label}   {detail}".rstrip())
        elif ok:
            self.ok += 1
            print(f"PASS  {label}")
        else:
            self.fail += 1
            print(f"FAIL  {label}   {detail}".rstrip())

    def close(self):
        print(f"\n{self.ok} PASS, {self.fail} FAIL, {self.skip} SKIP")
        return 1 if self.fail else 0


def safe(rep, label, fn, *args):
    try:
        return fn(*args)
    except Exception as exc:  # a learner's bug must be a FAIL line, not a traceback
        rep.add(False, label, f"raised {type(exc).__name__}: {exc}")
        return None


def norm_json(obj):
    """Normalize for deep comparison across the Python/JS wire (key order, int/float)."""
    return json.loads(json.dumps(obj, sort_keys=True))


def fmt_entries(entries):
    if not entries:
        return "(none)"
    return "; ".join(f"{e['layout']}->{e['schematic']} type={e['type']} ok={e['ok']}" for e in entries)


# ---------------- checks that run on any implementation (reference or --impl) ----------------
def check_case(rep, fns, case, is_ref):
    stem, data = case["stem"], case["data"]
    g = GOLDENS["instances"].get(stem)
    if g is None:
        rep.add(None, f"{stem}: pinned golden entry", "(no GOLDENS entry — run --dump-goldens)")
        return
    print(f"\n== {stem} ({case['origin']}) ==")
    if "error" in g:
        _check_error_case(rep, fns, stem, data, g, is_ref)
    else:
        _check_valid_case(rep, fns, stem, data, g, is_ref)


def _check_error_case(rep, fns, stem, data, g, is_ref):
    want = g["error"]
    label = f"{stem}: clean ValueError up front (R5): '{want}'"
    if fns.get("match_devices") is None:
        rep.add(None, f"{stem}: match_devices rejects the bad input (R5)", "(function not defined yet)")
    else:
        try:
            fns["match_devices"](copy.deepcopy(data))
            rep.add(False, label, f"no error raised; want ValueError('{want}')")
        except ValueError as e:
            rep.add(str(e) == want, label, f"got ValueError('{e}')" if str(e) != want else "")
        except Exception as e:
            rep.add(False, label, f"raised {type(e).__name__}: {e} — a raw crash, not the clean R5 error")
    if fns.get("validate_binding") is None:
        rep.add(None, f"{stem}: validate_binding", "(function not defined yet)")
    else:
        try:
            fns["validate_binding"](copy.deepcopy(data))
            rep.add(False, f"{stem}: validate_binding raises the same clean error (R5)", "no error raised")
        except ValueError as e:
            rep.add(str(e) == want, f"{stem}: validate_binding raises the same clean error (R5)",
                    f"got '{e}'" if str(e) != want else "")
        except Exception as e:
            rep.add(False, f"{stem}: validate_binding raises the same clean error (R5)",
                    f"raised {type(e).__name__}: {e}")
    if is_ref:
        try:
            build_scene_doc(copy.deepcopy(data))
            rep.add(False, f"{stem}: scene build fails clean at build time", "no error raised")
        except ValueError as e:
            rep.add(str(e) == want,
                    f"{stem}: scene build fails clean: 'match: {want}' (storyboard.md Match scene)",
                    f"got '{e}'" if str(e) != want else "")


def _check_valid_case(rep, fns, stem, data, g, is_ref):
    if fns.get("match_devices") is None:
        rep.add(None, f"{stem}: match_devices", "(function not defined yet)")
        return
    res = safe(rep, f"{stem}: match_devices runs without crashing", fns["match_devices"], copy.deepcopy(data))
    if res is None:
        return
    norm, problems = normalize_match(res)
    for p in problems:
        rep.add(False, f"{stem}: result shape (R3/R6): {p}")
    if norm is None:
        return
    rep.add(norm["matched"] == g["matched"],
            f"{stem}: matched[] = {fmt_entries(g['matched'])} (R1 order, R2 verdicts)",
            f"got {fmt_entries(norm['matched'])}")
    rep.add(norm["mismatches"] == g["mismatches"],
            f"{stem}: mismatches[] = {fmt_entries(g['mismatches'])}",
            f"got {fmt_entries(norm['mismatches'])}")
    rep.add(norm["count"] == g["count"] and norm["mismatchCount"] == g["mismatchCount"],
            f"{stem}: count={g['count']}, mismatchCount={g['mismatchCount']} (R3)",
            f"got count={norm['count']}, mismatchCount={norm['mismatchCount']}")
    doc = build_scene_doc(copy.deepcopy(data), norm)
    _wire_checks(rep, stem, data, doc, g, is_ref)
    if fns.get("validate_binding") is None:
        rep.add(None, f"{stem}: validate_binding", "(function not defined yet)")
    else:
        try:
            fns["validate_binding"](copy.deepcopy(data))
            rep.add(True, f"{stem}: validate_binding accepts the clean table (R5)")
        except Exception as e:
            rep.add(False, f"{stem}: validate_binding accepts the clean table (R5)",
                    f"raised {type(e).__name__}: {e}")


def _wire_checks(rep, stem, data, doc, g, is_ref):
    rep.add(set(doc) == {"schematic", "layout", "binding", "match"},
            f"{stem}: wire doc top-level keys exactly {{schematic, layout, binding, match}} (R6)",
            f"got {sorted(doc)}")
    rep.add(set(doc["schematic"]) == {"devices"} and set(doc["layout"]) == {"devices"}
            and set(doc["binding"]) == {"devices"},
            f"{stem}: schematic/layout/binding carry only the 'devices' key (match scope only, R6)")
    devs = doc["schematic"]["devices"] + doc["layout"]["devices"]
    rep.add(all(set(d) == {"id", "type", "pins"} for d in devs),
            f"{stem}: every device card carries exactly {{id, type, pins}} (R6)")
    rep.add(set(doc["match"]) == {"matched", "mismatches", "count", "mismatchCount"},
            f"{stem}: match block keys exactly {{matched, mismatches, count, mismatchCount}} (R6)")
    entries = doc["match"]["matched"] + doc["match"]["mismatches"]
    rep.add(all(set(e) == {"layout", "schematic", "type", "ok"} for e in entries),
            f"{stem}: every verdict entry carries exactly {{layout, schematic, type, ok}} (R6)")
    rep.add([d["id"] for d in doc["layout"]["devices"]] == [d["id"] for d in data["layout"]["devices"]]
            and [d["id"] for d in doc["schematic"]["devices"]] == [d["id"] for d in data["schematic"]["devices"]],
            f"{stem}: device cards keep instance file order (display order, R6)")
    rep.add(list(doc["binding"]["devices"]) == sorted(data["binding"]["devices"]),
            f"{stem}: binding.devices emitted in code-point key order (R1/R6)")
    if "wirePins" in g:
        wp = g["wirePins"]
        got = doc["layout"]["devices"][wp["layoutIndex"]]["pins"]
        rep.add(got == wp["pins"] and all(k in got for k in wp["pins"]),
                f"{stem}: absent pin values stay EXPLICIT null on the wire (R6, Gate 0 D2/D3 policy): {wp['pins']}",
                f"got {got}")
    if is_ref:
        rep.add(doc["match"] == {"matched": g["matched"], "mismatches": g["mismatches"],
                                 "count": g["count"], "mismatchCount": g["mismatchCount"]},
                f"{stem}: emitted wire match block equals the pinned golden (--json correctness)")


# ---------------- read-only cross-checks and scans (reference mode only) ----------------
def common_crosscheck(rep, cases):
    """courses/learn_lvs/common/solvers.py (read-only) must agree on every valid case."""
    try:
        sys.path.insert(0, str(COMMON))
        import solvers  # noqa: PLC0415
    except Exception as exc:
        rep.add(None, "common/solvers.py cross-check", f"(import failed: {exc})")
        return
    noted = []
    for case in cases:
        stem, data = case["stem"], case["data"]
        g = GOLDENS["instances"].get(stem)
        if not g:
            continue
        if "error" in g:
            try:
                solvers.match_devices(copy.deepcopy(data))
                noted.append(f"{stem}: unexpectedly returned a result")
            except Exception as e:
                noted.append(f"{stem}: raises {type(e).__name__} ({e})")
            continue
        try:
            r = solvers.match_devices(copy.deepcopy(data))
        except Exception as e:
            rep.add(False, f"common/solvers.py match_devices agrees on {stem}", f"raised {type(e).__name__}: {e}")
            continue
        norm, problems = normalize_match(r)
        ok = (norm is not None and norm["matched"] == g["matched"] and norm["mismatches"] == g["mismatches"]
              and norm["count"] == g["count"] and norm["mismatchCount"] == g["mismatchCount"])
        rep.add(ok, f"common/solvers.py match_devices agrees on {stem} (read-only cross-check)",
                "" if ok else f"got {norm} problems={problems}")
    if noted:
        print("NOTE  common/solvers.py (read-only common/) still crashes raw on the error cases — Gate 0 D4")
        print("      remainder; the pinned clean-ValueError policy lives in this checker and the Stage 4 core")
        print("      (teacher list at Stage 6):")
        for n in noted:
            print(f"      - {n}")


def ban_scan(rep):
    """N+1 ban (CURRICULUM_MAP Lab 07 row): no Lab 08+ term in any learner-facing content file."""
    targets = [MODULE / "EXAMPLES.md", MODULE / "quiz.json", MODULE / "CHECKLIST.md",
               MODULE / "README.md", MODULE / "transcript.md", MODULE / "assets" / "_demo.sh"]
    targets += sorted(HERE.glob("*.json"))
    targets += [HERE / "ok_impl.py"] + sorted((HERE / "wrong").glob("*.py"))
    for t in targets:
        if not t.exists():
            rep.add(None, f"N+1 ban scan: {t.name}", "(file not present yet)")
            continue
        text = t.read_text(encoding="utf-8", errors="replace")
        hits = [b for b in BANNED_TERMS if b in text]
        rel = t.relative_to(MODULE)
        rep.add(not hits, f"N+1 ban scan clean: {rel} (0 of {len(BANNED_TERMS)} banned Lab 08+ terms)",
                f"hits: {hits}")


# ---------------- --vs-node ----------------
def vs_node(cases):
    rep = Report()
    if not TWIN.exists():
        print(f"SKIP  --vs-node: {TWIN.name} not found")
        return 0
    node = shutil.which("node")
    if not node:
        print("SKIP  --vs-node: node not found")
        return 0
    req = {"inputs": [{"name": c["stem"], "data": c["data"]} for c in cases],
           "upstreamCoreUrl": UPSTREAM_JS.as_uri() if UPSTREAM_JS.exists() else None}
    proc = subprocess.run([node, str(TWIN)], input=json.dumps(req),
                          capture_output=True, text=True, timeout=180)
    if proc.returncode != 0:
        print(f"SKIP  --vs-node: node failed ({proc.stderr.strip()[:400]})")
        return 0
    ans = json.loads(proc.stdout)
    print("== --vs-node: JS twin (examples/match_node.mjs, rules R1-R7) vs Python reference, live ==")
    for case, res in zip(cases, ans["results"]):
        stem, data = case["stem"], case["data"]
        try:
            ref_match, ref_err = match_devices(copy.deepcopy(data)), None
        except ValueError as e:
            ref_match, ref_err = None, str(e)
        try:
            ref_doc, ref_doc_err = build_scene_doc(copy.deepcopy(data)), None
        except ValueError as e:
            ref_doc, ref_doc_err = None, str(e)
        if ref_err is not None:
            ok = (not res["ok"]) and res.get("error") == ref_err and res.get("errorType") == "ValueError"
            rep.add(ok, f"twin vs python: {stem} — identical clean error '{ref_err}' (0-DELTA)",
                    "" if ok else f"twin: {json.dumps(res)[:300]}")
        else:
            ok = res["ok"] and norm_json(res["match"]) == norm_json(ref_match)
            rep.add(ok, f"twin vs python: {stem} — identical match result (0-DELTA)",
                    "" if ok else f"twin: {json.dumps(res)[:300]}")
        if ref_doc_err is not None:
            ok = (not res.get("sceneOk")) and res.get("sceneError") == ref_doc_err
            rep.add(ok, f"twin vs python: {stem} — scene build fails with the same clean error",
                    "" if ok else f"twin: {json.dumps(res)[:300]}")
        else:
            ok = res.get("sceneOk") and norm_json(res["scene"]) == norm_json(ref_doc)
            rep.add(ok, f"twin vs python: {stem} — identical scene wire doc (0-DELTA, R6 explicit nulls)",
                    "" if ok else f"twin: {json.dumps(res)[:300]}")
    if ans.get("upstream"):
        print("\n== upstream platform/assets/lvs-core.js (READ-ONLY, pre-rebuild) vs the pinned policies ==")
        print("   documentation only, not counted: Gate 0 DELTAs are closed by the Stage 4 rebuild and")
        print("   pinned here as regression probes (Stage 4 tests/test_model_vs_checker.py must pass them)")
        for case, up in zip(cases, ans["upstream"]):
            stem, data = case["stem"], case["data"]
            try:
                ref_match, ref_err = match_devices(copy.deepcopy(data)), None
            except ValueError as e:
                ref_match, ref_err = None, str(e)
            if ref_err is not None:
                if up["ok"]:
                    print(f"UPSTREAM DELTA: {stem}: upstream returned a result; policy wants clean "
                          f"ValueError '{ref_err}'")
                elif up.get("error") == ref_err:
                    print(f"UPSTREAM agree: {stem}: same clean error '{ref_err}'")
                else:
                    print(f"UPSTREAM DELTA: {stem}: upstream raises {up.get('errorType')}: "
                          f"{str(up.get('error'))[:110]}  (policy: clean ValueError '{ref_err}')")
            else:
                if not up["ok"]:
                    print(f"UPSTREAM DELTA: {stem}: upstream crashes {up.get('errorType')}: "
                          f"{str(up.get('error'))[:110]}  (policy result: count={ref_match['count']}, "
                          f"mismatchCount={ref_match['mismatchCount']})")
                elif norm_json(up["value"]) == norm_json(ref_match):
                    print(f"UPSTREAM agree: {stem}")
                else:
                    print(f"UPSTREAM DELTA: {stem}: result/order differs: upstream "
                          f"{json.dumps(up['value'])[:160]}")
    return rep.close()


# ---------------- --json / --json-dir (the match-scene data, storyboard.md "Match scene") ----------------
def build_json_dir(file_cases, outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    traces, written = {}, []
    for case in file_cases:
        stem, data = case["stem"], case["data"]
        try:
            doc = build_scene_doc(copy.deepcopy(data))
        except ValueError as e:
            traces[stem] = {"error": str(e)}
            print(f"  {stem}: scene build fails clean (match: {e}) — recorded in traces.json, no scene file")
            continue
        (out / f"{stem}.json").write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        traces[stem] = build_trace(copy.deepcopy(data))
        written.append(stem)
        print(f"  wrote {out / (stem + '.json')}")
    (out / "traces.json").write_text(json.dumps(traces, indent=2) + "\n", encoding="utf-8")
    seeds = {
        "deterministic": True,
        "prng": None,
        "note": ("match_devices is fully deterministic (R7): no random draws anywhere; the instance file "
                 "alone determines every verdict and its order. No seeds file is needed — this manifest "
                 "records that fact for the lessons pipeline."),
        "instances": written,
    }
    (out / "seeds.json").write_text(json.dumps(seeds, indent=2) + "\n", encoding="utf-8")
    print(f"  wrote {out / 'traces.json'}")
    print(f"  wrote {out / 'seeds.json'}")


# ---------------- --show ----------------
def show_rules():
    print("""RULES (written exactly)
  R1 processing order: code-point-sorted layout id (Python sorted(); never file order, never locale
     collation, never stringified-pair sort; astral ids by true code point, not UTF-16 code units).
     ["X0","x1","A","a"] -> ["A","X0","a","x1"]; ["X1","X10","X2"] -> ["X1","X10","X2"];
     ["X1","X1+"] -> ["X1","X1+"] (a prefix sorts first).
  R2 verdict: ok = (layout.type == schematic.type); entry = {layout, schematic, type, ok} with
     type = the LAYOUT device's type, also on disagreement. A name binding alone is NOT a match.
  R3 partition: ok -> matched[], else mismatches[], each in processing order; count = len(matched),
     mismatchCount = len(mismatches) (wire camelCase; course Python spells it mismatch_count).
  R4 unbound devices (no binding entry) are IGNORED — not matched, not mismatches, not counted.
  R5 up-front validation: first dangling reference in code-point order (layout id checked first) raises
     ValueError "binding references unknown layout device '<id>'" / "... unknown schematic device '<id>'";
     missing binding table -> ValueError "missing binding.devices table"; present-but-empty {} -> 0/0.
     The scene build wraps the message as "match: <message>". Never a raw KeyError/TypeError.
  R6 wire format (--json): EXACTLY the storyboard.md "Match scene" keys — {schematic, layout, binding,
     match}; cards {id, type, pins}; binding {devices} only; match {matched, mismatches, count,
     mismatchCount}; entries {layout, schematic, type, ok}. Every key always present; absent values are
     explicit null or empty containers, never dropped. Cards keep file order; binding keys emit
     code-point sorted. Match scope only — no nets, ports, shapes or net binding on the wire.
  R7 determinism: no PRNG anywhere; Python and the JS twin agree 0-DELTA (--vs-node, live).""")


def show_case(case):
    stem, data = case["stem"], case["data"]
    g = GOLDENS["instances"].get(stem, {})
    print(f"\n===== {stem} ({case['origin']}) =====")
    sch = data.get("schematic", {}).get("devices", [])
    lay = data.get("layout", {}).get("devices", [])
    print("schematic devices:", ", ".join(f"{d['id']}({d['type']})" for d in sch) or "(none)")
    print("layout devices:   ", ", ".join(f"{d['id']}({d['type']})" for d in lay) or "(none)")
    bind = data.get("binding")
    bind = bind.get("devices") if isinstance(bind, dict) else None
    if bind is None:
        print("binding.devices:  <missing>")
    else:
        print("binding.devices (file order):", ", ".join(f"{k}->{v}" for k, v in bind.items()) or "(empty)")
        print("processing order (R1):      ", ", ".join(sorted(bind)) or "(empty)")
    if "error" in g:
        print(f"GOLDEN: clean ValueError: {g['error']}")
        return
    if not g:
        print("GOLDEN: (no pinned entry — run --dump-goldens)")
        return
    print("GOLDEN matched (in order):")
    for e in g["matched"]:
        print(f"  {e['layout']}->{e['schematic']}  type={e['type']}  ok={e['ok']}")
    if not g["matched"]:
        print("  (none)")
    print("GOLDEN mismatches (in order):")
    for e in g["mismatches"]:
        print(f"  {e['layout']}->{e['schematic']}  type={e['type']}  ok={e['ok']}")
    if not g["mismatches"]:
        print("  (none)")
    print(f"GOLDEN count={g['count']} mismatchCount={g['mismatchCount']}")


# ---------------- --impl ----------------
IMPL_NAMES = ["match_devices", "validate_binding"]


def load_impl(path):
    spec = importlib.util.spec_from_file_location("learner_match", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {n: getattr(mod, n, None) for n in IMPL_NAMES}


# ---------------- main ----------------
def main() -> int:
    ap = argparse.ArgumentParser(
        description="Golden self-check for device matching (see the module docstring for the rules R1-R7).")
    ap.add_argument("--show", action="store_true", help="print the rules and every golden table")
    ap.add_argument("--instance", metavar="FILE", help="check only this examples/*.json (default: all + probes)")
    ap.add_argument("--impl", metavar="FILE", help="check the functions in FILE (see the docstring for the names)")
    ap.add_argument("--vs-node", action="store_true",
                    help="prove 0-DELTA vs the JS twin examples/match_node.mjs (live, every case)")
    ap.add_argument("--json", action="store_true",
                    help="print the match-scene data file (storyboard.md section 'Match scene')")
    ap.add_argument("--json-dir", metavar="DIR",
                    help="write the lessons bundle: one scene file per instance + traces.json + seeds.json")
    ap.add_argument("--dump-goldens", action="store_true", help="print the GOLDENS block computed by the reference")
    args = ap.parse_args()

    file_cases = load_file_cases(args.instance)
    if args.instance and not file_cases:
        ap.error(f"no such instance file: {args.instance}")
    probe_cases = [] if args.instance else load_probe_cases()
    cases = file_cases + probe_cases

    if args.dump_goldens:
        block = {"instances": {c["stem"]: golden_for(c) for c in cases}}
        print("# >>> GOLDENS >>>")
        print("GOLDENS = " + pprint.pformat(block, width=110, sort_dicts=False))
        print("# <<< GOLDENS <<<")
        return 0

    if args.vs_node:
        return vs_node(cases)

    if args.json:
        case = file_cases[0] if args.instance else next(c for c in file_cases if c["stem"] == "tiny_lvs")
        try:
            doc = build_scene_doc(copy.deepcopy(case["data"]))
        except ValueError as e:
            print(f"match: {e}", file=sys.stderr)  # the engine's build-time wrapper (storyboard.md)
            return 1
        sys.stdout.write(json.dumps(doc, indent=2) + "\n")
        return 0

    if args.json_dir:
        build_json_dir(file_cases, args.json_dir)
        return 0

    if args.show:
        show_rules()
        for c in cases:
            show_case(c)

    fns = load_impl(args.impl) if args.impl else REF_FNS
    name = args.impl or "reference"
    print(f"\nchecking {name} against the pinned goldens")
    rep = Report()
    if not args.impl:
        rep.add((HERE / "tiny_lvs.json").read_bytes() == CANON_JSON.read_bytes(),
                "examples/tiny_lvs.json is byte-identical to courses/learn_lvs/common/tiny_lvs.json (drift guard)")
        ban_scan(rep)
    for c in cases:
        check_case(rep, fns, c, is_ref=not args.impl)
    if not args.impl:
        common_crosscheck(rep, cases)
    return rep.close()


if __name__ == "__main__":
    sys.exit(main())
