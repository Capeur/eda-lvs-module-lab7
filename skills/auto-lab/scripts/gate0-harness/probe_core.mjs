// Gate 0 parity probe — JS twin core (pattern-matching-core.js).
// Usage: node probe_core.mjs <core.js path> <tiny_patterns.json path> <out.json path>
// Read-only w.r.t. the clone: only writes the dump file given as argv[4].
import fs from "node:fs";
import { pathToFileURL } from "node:url";

const [corePath, jsonPath, outPath] = process.argv.slice(2);
const core = await import(pathToFileURL(corePath).href);
const inputJson = JSON.parse(fs.readFileSync(jsonPath, "utf8"));

const P = (id, layer, x0, y0, x1, y1) => ({ id, layer, x0, y0, x1, y1 });

// ---- hardcoded-divergence check: STARTER/RULES vs tiny_patterns.json ----
function diffShapes(a, b) {
  const diffs = [];
  const ids = new Set([...a.map((s) => s.id), ...b.map((s) => s.id)]);
  for (const id of [...ids].sort()) {
    const sa = a.find((s) => s.id === id);
    const sb = b.find((s) => s.id === id);
    if (!sa) { diffs.push({ id, issue: "missing in STARTER" }); continue; }
    if (!sb) { diffs.push({ id, issue: "missing in tiny_patterns.json" }); continue; }
    for (const k of ["layer", "x0", "y0", "x1", "y1"]) {
      if (sa[k] !== sb[k]) diffs.push({ id, key: k, starter: sa[k], json: sb[k] });
    }
  }
  if (a.length !== b.length) diffs.push({ issue: "length", starter: a.length, json: b.length });
  const orderA = a.map((s) => s.id).join(",");
  const orderB = b.map((s) => s.id).join(",");
  if (orderA !== orderB) diffs.push({ issue: "input order", starter: orderA, json: orderB });
  return diffs;
}
function diffRules(a, b) {
  const diffs = [];
  for (const section of new Set([...Object.keys(a), ...Object.keys(b)])) {
    const ra = a[section] || {};
    const rb = b[section] || {};
    for (const k of new Set([...Object.keys(ra), ...Object.keys(rb)])) {
      if (ra[k] !== rb[k]) diffs.push({ section, key: k, hardcoded: ra[k] ?? null, json: rb[k] ?? null });
    }
  }
  return diffs;
}

const shapeDiffs = diffShapes(core.STARTER, inputJson.shapes);
const ruleDiffs = diffRules(core.RULES, inputJson.rules);
const chipDiffs = ["x0", "y0", "x1", "y1"].filter((k) => core.CHIP[k] !== inputJson.chip[k])
  .map((k) => ({ key: k, hardcoded: core.CHIP[k], json: inputJson.chip[k] }));

// ---- edge-case probes (synthetic shape lists, mirrored exactly in probe_core.py) ----
const probes = {
  a_xTouch_gap0: {
    comment: "x-touching (gap 0) with strict y-projection overlap; 0 < min_space 2 -> marker expected",
    shapes: [P("P", "M1", 0, 0, 5, 5), P("Q", "M1", 5, 1, 9, 4)],
  },
  b_yTouch_only: {
    comment: "y-touching only (b.y0 == a.y1): strict projection overlap must be FALSE -> no marker",
    shapes: [P("P", "M1", 0, 0, 5, 5), P("Q", "M1", 6, 5, 9, 9)],
  },
  c_eqLimit_width: {
    comment: "min(w,h) exactly equal to limit must PASS (strict <); F thin=2 must FAIL",
    shapes: [P("E", "M1", 0, 0, 4, 3), P("F", "M1", 10, 0, 12, 9)],
  },
  d_pairOrder_reversedInput: {
    comment: "input order [R,L]; marker shapes must be ordered [left,right] by x0 -> [L,R]",
    shapes: [P("R", "M1", 5, 1, 9, 3), P("L", "M1", 0, 1, 4, 3)],
  },
  d_multiPair_order: {
    comment: "marker list order must follow input pair order (i<j): expect [(S1,S2),(S2,S3)]",
    shapes: [P("S1", "M1", 0, 0, 2, 2), P("S2", "M1", 3, 0, 5, 2), P("S3", "M1", 6, 0, 8, 2)],
  },
  e_crossLayer: {
    comment: "A(M1) vs C(M2) overlap in x and y; cross-layer pairs must never form; VIA has no min_space rule",
    shapes: [P("A", "M1", 0, 0, 10, 10), P("C", "M2", 2, 2, 8, 8)],
  },
  f_floatCoords: {
    comment: "dyadic float coords: JS keeps floats, Python int() truncates -> value DELTA expected, verdict parity expected",
    shapes: [P("F1", "M1", 0.5, 0, 5.5, 4), P("F2", "M1", 7.25, 1, 9.25, 3), P("F3", "M1", 20, 0, 22.75, 10)],
  },
};

const edgeProbes = {};
for (const [name, p] of Object.entries(probes)) {
  edgeProbes[name] = {
    comment: p.comment,
    shapes: p.shapes,
    matchSpace_M1: core.matchSpace(p.shapes, "M1"),
    matchSpace_M2: core.matchSpace(p.shapes, "M2"),
    matchSpace_VIA: core.matchSpace(p.shapes, "VIA"),
    matchWidth: core.matchWidth(p.shapes),
  };
}

const dump = {
  probe: "js-core",
  core_path: corePath,
  json_path: jsonPath,
  hardcoded_shapes: core.STARTER,
  hardcoded_rules: core.RULES,
  hardcoded_chip: core.CHIP,
  input_json: inputJson,
  hardcoded_vs_json: {
    shape_diffs: shapeDiffs,
    shapes_identical: shapeDiffs.length === 0,
    rule_diffs: ruleDiffs,
    rules_identical: ruleDiffs.length === 0,
    chip_diffs: chipDiffs,
    chip_identical: chipDiffs.length === 0,
  },
  goldens: core.GOLDENS,
  geometry_stats: core.geometryStats(),
  match_space_M1: core.matchSpace(core.STARTER, "M1"),
  match_space_M2: core.matchSpace(core.STARTER, "M2"),
  match_width: core.matchWidth(core.STARTER),
  scanline_events_M1_count: core.scanlineEvents(core.STARTER, "M1").length,
  rules_source_note:
    "JS core uses module-level hardcoded RULES/STARTER constants; it never reads tiny_patterns.json (no fetch/fs import in core). Custom rules cannot be injected.",
  edge_probes: edgeProbes,
};

fs.writeFileSync(outPath, JSON.stringify(dump, null, 2) + "\n");
console.log("wrote " + outPath);
console.log("shapes_identical=" + dump.hardcoded_vs_json.shapes_identical +
  " rules_identical=" + dump.hardcoded_vs_json.rules_identical +
  " chip_identical=" + dump.hardcoded_vs_json.chip_identical);
