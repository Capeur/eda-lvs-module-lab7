// Gate 0 parity probe — JS twin core (platform/assets/compaction-core.js), learn_compaction Lab 06.
// Usage: node compaction_probe_core.mjs <core.js path> <tiny_compact.json path> <out.json path>
// Read-only w.r.t. the clone: only writes the dump file given as argv[4].
// Dump format is mirrored exactly by compaction_probe_core.py so compaction_diff_dumps.py can deep-diff.
import fs from "node:fs";
import { pathToFileURL } from "node:url";

const [corePath, jsonPath, outPath] = process.argv.slice(2);
const core = await import(pathToFileURL(corePath).href);
const inputJson = JSON.parse(fs.readFileSync(jsonPath, "utf8"));

const CHIP = { x0: 0, y0: 0, x1: 24, y1: 10 }; // same values as the canonical JSON chip
const cell = (id, x0, y0, x1, y1) => ({ id, x0, y0, x1, y1, kind: "cell" });
const wire = (id, x0, y0, x1, y1) => ({ id, x0, y0, x1, y1, kind: "wire", layer: "M1" });

const pickObj = (o) => {
  const r = { id: o.id, x0: o.x0, y0: o.y0, x1: o.x1, y1: o.y1, kind: o.kind };
  if (o.layer !== undefined) r.layer = o.layer;
  return r;
};
const normStats = (s) => ({
  bbox: { x0: s.bbox.x0, y0: s.bbox.y0, x1: s.bbox.x1, y1: s.bbox.y1 },
  width: s.width,
  height: s.height,
  chip_width: s.chipWidth,
  chip_height: s.chipHeight,
  object_area: s.objectArea,
  whitespace: s.whitespace,
  object_count: s.objectCount,
});
const normGraph = (g) => ({
  axis: g.axis,
  nodes: [...g.nodes].sort(),
  edges: g.edges.map((e) => [e[0], e[1], e[2]]),
  min_gap: g.minGap,
  constraint_count: g.edges.length,
});
const normPositions = (p) =>
  Object.fromEntries(Object.entries(p).sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0)));
const normCompact = (r) => ({
  before_span: r.beforeSpan,
  after_span: r.afterSpan,
  improved: r.improved,
  constraint_count: r.constraintCount,
  positions: normPositions(r.positions),
  objects: r.objects.map(pickObj),
});

// ---------- canonical instance (calls mirror how the upstream tool calls the core: defaults) ----------
const jsonObjects = inputJson.objects;
const stats = normStats(core.layoutStats(jsonObjects)); // default chip = hardcoded CHIP
const graphX = core.buildConstraintGraph(jsonObjects, "x"); // defaults MIN_GAP / CHIP
const graphY = core.buildConstraintGraph(jsonObjects, "y");
const lpX = core.longestPathCompact(graphX);
const lpY = core.longestPathCompact(graphY);
const c1x = core.compact1d(jsonObjects, "x");
const c1y = core.compact1d(jsonObjects, "y");
const c2 = core.compact2d(jsonObjects, ["x", "y"]);
const gap = inputJson.min_gap;

const canonical = {
  layout_stats: stats,
  graph_x: normGraph(graphX),
  graph_y: normGraph(graphY),
  longest_path_x: normPositions(lpX),
  longest_path_y: normPositions(lpY),
  compact_1d_x: normCompact(c1x),
  compact_1d_y: normCompact(c1y),
  is_legal_starter: core.isLegal(jsonObjects, gap),
  is_legal_after_x: core.isLegal(c1x.objects, gap),
  is_legal_after_y: core.isLegal(c1y.objects, gap),
  compact_2d: {
    initial_width: c2.initialWidth,
    initial_height: c2.initialHeight,
    final_width: c2.finalWidth,
    final_height: c2.finalHeight,
    width_improved: c2.widthImproved,
    height_improved: c2.heightImproved ?? null, // MISSING in the JS twin
    steps: c2.steps.map((s) => ({
      axis: s.axis,
      constraint_count: s.constraintCount,
      width: s.width,
      height: s.height,
    })),
    objects: c2.objects.map(pickObj),
  },
};

// ---------- hardcoded constants vs the canonical JSON ----------
function diffObjects(a, b) {
  const diffs = [];
  const ids = new Set([...a.map((o) => o.id), ...b.map((o) => o.id)]);
  for (const id of [...ids].sort()) {
    const oa = a.find((o) => o.id === id);
    const ob = b.find((o) => o.id === id);
    if (!oa) { diffs.push({ id, issue: "missing in STARTER" }); continue; }
    if (!ob) { diffs.push({ id, issue: "missing in tiny_compact.json" }); continue; }
    for (const k of ["x0", "y0", "x1", "y1", "kind", "layer"]) {
      if ((oa[k] ?? null) !== (ob[k] ?? null))
        diffs.push({ id, key: k, hardcoded: oa[k] ?? null, json: ob[k] ?? null });
    }
  }
  if (a.length !== b.length) diffs.push({ issue: "length", hardcoded: a.length, json: b.length });
  const orderA = a.map((o) => o.id).join(",");
  const orderB = b.map((o) => o.id).join(",");
  if (orderA !== orderB) diffs.push({ issue: "input order", hardcoded: orderA, json: orderB });
  return diffs;
}
const starterDiffs = diffObjects(core.STARTER, inputJson.objects);
const chipDiffs = ["x0", "y0", "x1", "y1"]
  .filter((k) => core.CHIP[k] !== inputJson.chip[k])
  .map((k) => ({ key: k, hardcoded: core.CHIP[k], json: inputJson.chip[k] }));

const derived = {
  object_count: stats.object_count,
  initial_width: stats.width,
  initial_height: stats.height, // JS layoutStats height (cells-only bbox)
  compact_x_width: c1x.afterSpan,
  min_gap: inputJson.min_gap,
  x_constraint_count: graphX.edges.length,
};
const G = core.GOLDENS;
const goldensVsDerived = {
  object_count: { constant: G.objectCount, derived: derived.object_count, match: G.objectCount === derived.object_count, note: "GOLDENS.objectCount vs layoutStats.objectCount" },
  initial_width: { constant: G.initialWidth, derived: derived.initial_width, match: G.initialWidth === derived.initial_width, note: "GOLDENS.initialWidth vs layoutStats.width" },
  initial_height: { constant: G.initialHeight, derived: derived.initial_height, match: G.initialHeight === derived.initial_height, note: "GOLDENS.initialHeight vs JS layoutStats.height (cells-only bbox)" },
  compact_x_width: { constant: G.compactXWidth, derived: derived.compact_x_width, match: G.compactXWidth === derived.compact_x_width, note: "GOLDENS.compactXWidth vs compact1d(x).afterSpan" },
  min_gap: { constant: G.minGap, derived: derived.min_gap, match: G.minGap === derived.min_gap, note: "GOLDENS.minGap vs JSON min_gap" },
  x_constraint_count: { constant: G.xConstraintMin, derived: derived.x_constraint_count, match: G.xConstraintMin === derived.x_constraint_count, note: "GOLDENS.xConstraintMin (equality claim) vs actual graph_x edge count" },
};

const constantsVsJson = {
  min_gap: { hardcoded: core.MIN_GAP, json: inputJson.min_gap, match: core.MIN_GAP === inputJson.min_gap },
  chip: { hardcoded: core.CHIP, json: inputJson.chip, diffs: chipDiffs, identical: chipDiffs.length === 0 },
  starter: { hardcoded: core.STARTER.map(pickObj), json: inputJson.objects, diffs: starterDiffs, identical: starterDiffs.length === 0 },
  goldens_vs_derived: goldensVsDerived,
  goldens_hardcoded: G,
  note: "JS core never reads tiny_compact.json (no fetch/fs); MIN_GAP/CHIP/STARTER/GOLDENS are module-level hardcoded constants. Canonical dumps above call the core with its defaults, exactly as the upstream tool does.",
};

// ---------- edge-case probes (mirrored exactly in compaction_probe_core.py) ----------
const edgeProbes = {};

// (a) rounding: Python int(round()) half-even vs JS Math.round half-up
{
  const values = [0.5, 1.5, 2.5, 3.5, 4.5, 10.5, -0.5, -2.5];
  const handfed = { L_A: 0.5, R_A: 2.5, L_B: 3.5, R_B: 4.5 };
  edgeProbes.a_rounding = {
    comment: "int(round()) half-even (PY) vs Math.round half-up (JS) in applyPositions; .5 values fed directly",
    values,
    rounded: values.map((v) => Math.round(v)),
    handfed_positions: handfed,
    applied_coords: null, // applyPositions is NOT exported from compaction-core.js
    apply_exported: false,
    note: "JS applyPositions is module-private (not exported); the Math.round rule is probed via 'rounded' and end-to-end via a2_float_end_to_end.",
  };
}

// (a2) float .5 coordinates end-to-end through compact1d (real applyPositions on the JS side)
{
  const objs = [cell("A", 0, 0, 2.5, 4), cell("B", 5, 0, 7, 4)];
  const r = core.compact1d(objs, "x");
  edgeProbes.a2_float_end_to_end = {
    comment: "float .5 object coordinates through compact1d end-to-end (JS keeps floats + Math.round; PY int()-truncates + half-even)",
    input_objects: objs.map(pickObj),
    before_span: r.beforeSpan,
    after_span: r.afterSpan,
    improved: r.improved,
    positions: normPositions(r.positions),
    result_objects: r.objects.map(pickObj),
  };
}

// (b) first-overlap-only break in the pair loop
{
  const objs = [cell("P", 0, 0, 10, 4), cell("Q", 5, 0, 8, 4), cell("R", 12, 0, 14, 4)];
  const g = core.buildConstraintGraph(objs, "x", 1, CHIP);
  const r = core.compact1d(objs, "x");
  edgeProbes.b_first_overlap_break = {
    comment: "P x-overlaps Q (first projection-overlapping right of P): no edge emitted for P, break skips R; the P->R gap edge is never created",
    input_objects: objs.map(pickObj),
    graph: normGraph(g),
    compact: normCompact(r),
    is_legal_after: core.isLegal(r.objects, 1),
  };
}

// (c) wires kept in the graph only when axis == "x"
{
  const objs = [cell("A", 0, 0, 4, 4), wire("W", 0, 5, 10, 5)];
  const gx = core.buildConstraintGraph(objs, "x", 1, CHIP);
  const gy = core.buildConstraintGraph(objs, "y", 1, CHIP);
  const ry = core.compact1d(objs, "y");
  const wAfter = ry.objects.find((o) => o.id === "W");
  edgeProbes.c_wire_axis_filter = {
    comment: "wire W must appear in the x graph (L_W/R_W) but not in the y graph (no B_W/T_W); a y pass must not move the wire",
    input_objects: objs.map(pickObj),
    graph_x_nodes: [...gx.nodes].sort(),
    graph_y_nodes: [...gy.nodes].sort(),
    wire_in_graph_x: gx.nodes.includes("L_W") && gx.nodes.includes("R_W"),
    wire_in_graph_y: gy.nodes.includes("B_W") || gy.nodes.includes("T_W"),
    wire_y_after_compact_y: [wAfter.y0, wAfter.y1],
  };
}

// (d) is_legal edge cases (gap = 2 passed explicitly on both sides)
{
  const cases = {
    overlap: [cell("A", 0, 0, 4, 4), cell("B", 2, 2, 6, 6)],
    x_eq_gap: [cell("A", 0, 0, 4, 4), cell("B", 6, 0, 10, 4)],
    x_below_gap: [cell("A", 0, 0, 4, 4), cell("B", 5, 0, 9, 4)],
    y_below_gap: [cell("A", 0, 0, 4, 4), cell("B", 0, 5, 4, 9)],
    diagonal_near_miss: [cell("A", 0, 0, 4, 4), cell("B", 5, 5, 9, 9)],
    diagonal_eq_gap: [cell("A", 0, 0, 4, 4), cell("B", 6, 6, 10, 10)],
    touching_x: [cell("A", 0, 0, 4, 4), cell("B", 4, 0, 8, 4)],
    wire_overlap_exempt: [cell("A", 0, 0, 4, 4), wire("W", 2, 2, 6, 6)],
  };
  const results = {};
  for (const [name, objs] of Object.entries(cases)) results[name] = core.isLegal(objs, 2);
  edgeProbes.d_is_legal_edges = {
    comment: "gap=2 explicit; equality at exactly min_gap must PASS; diagonal near-miss (0<dx<gap AND 0<dy<gap) is a known blind spot; wires exempt",
    gap: 2,
    results,
  };
}

// (e) longest-path: weight cast, epsilon 1e-12, source forcing, unreachable nodes
{
  const mk = (nodes, edges) => ({ nodes, edges });
  const g1 = mk(["SRC_X", "A", "B"], [["A", "SRC_X", 1], ["B", "A", 1], ["B", "SRC_X", 2.5]]);
  const g2 = mk(["SRC_X", "A", "B"], [["A", "SRC_X", 1], ["B", "A", 1], ["B", "SRC_X", 2.0000000000005]]);
  const g3 = mk(["SRC_X", "A", "B"], [["A", "SRC_X", 1], ["B", "A", 1], ["B", "SRC_X", 2.000000000002]]);
  const g4 = mk(["SRC_X", "A", "Z"], [["A", "SRC_X", 0], ["SRC_X", "A", 5]]);
  edgeProbes.e_epsilon_sources = {
    comment: "e1 float weight cast (PY int()s weights, JS keeps floats); e2/e3 epsilon 1e-12 below/above; e4 source forced to 0 despite incoming edge, unreachable node stays 0",
    e1_weight_cast: normPositions(core.longestPathCompact(g1)),
    e2_epsilon_below: normPositions(core.longestPathCompact(g2)),
    e3_epsilon_above: normPositions(core.longestPathCompact(g3)),
    e4_source_forcing: normPositions(core.longestPathCompact(g4)),
  };
}

// (f) touching pairs (left.hi == right.lo) still receive gap edges
{
  const objs = [cell("A", 0, 0, 4, 4), cell("B", 4, 0, 8, 4)];
  const g = core.buildConstraintGraph(objs, "x", 1, CHIP);
  const r = core.compact1d(objs, "x");
  const a = r.objects.find((o) => o.id === "A");
  const b = r.objects.find((o) => o.id === "B");
  edgeProbes.f_touching_pairs = {
    comment: "A.hi == B.lo == 4 (touching): gap edge must still be emitted and the pass must push B to exactly min_gap",
    input_objects: objs.map(pickObj),
    graph: normGraph(g),
    compact: normCompact(r),
    gap_after_x: b.x0 - a.x1,
    is_legal_after: core.isLegal(r.objects, 1),
  };
}

// (g) exact x-axis edge count on the canonical instance
{
  edgeProbes.g_x_edge_count = {
    comment: "hand count says 10 = 4 size + 2 gap + 4 anchor; JS GOLDENS claims xConstraintMin 8; Python test asserts >= 5",
    edge_count: graphX.edges.length,
    ordered_edges: graphX.edges.map((e) => [e[0], e[1], e[2]]),
    nodes_sorted: [...graphX.nodes].sort(),
    hand_count: 10,
  };
}

// (i) chip anchor presence (structural): PY anchors only when data has a chip; JS always anchors
{
  const objs = [cell("A", 0, 0, 4, 4), cell("B", 8, 0, 12, 4)];
  const g = core.buildConstraintGraph(objs, "x", 1, null); // no chip supplied
  edgeProbes.i_chip_anchor = {
    comment: "layout without a chip: PY build_constraint_graph adds no SRC anchor; JS buildConstraintGraph always adds SRC_X (chip param is void)",
    input_objects: objs.map(pickObj),
    edge_count: g.edges.length,
    nodes: [...g.nodes].sort(),
    has_src_anchor: g.nodes.includes("SRC_X"),
  };
}

// (j) min_gap default source (structural): PY reads layout['min_gap']; JS defaults to hardcoded MIN_GAP
{
  const objs = [cell("A", 0, 0, 4, 4), cell("B", 6, 0, 10, 4)]; // dx = 2
  edgeProbes.j_min_gap_default = {
    comment: "layout min_gap=3, pair at dx=2: illegal at gap 3, legal at gap 1; probes each twin's DEFAULT gap source",
    layout_min_gap: 3,
    is_legal_default: core.isLegal(objs), // JS default = hardcoded MIN_GAP = 1
    is_legal_explicit_gap3: core.isLegal(objs, 3),
    is_legal_explicit_gap1: core.isLegal(objs, 1),
    default_gap_source: "hardcoded MIN_GAP=1 (module constant; compact1d/isLegal/compact2d/sequentialCompact cannot inject the JSON min_gap)",
  };
}

// ---------- later-lab APIs (OUT of Lab 06 scope; recorded for the boundary audit) ----------
const laterLab = {};
{
  const s = core.sequentialCompact(jsonObjects);
  laterLab.sequential_compact = {
    initial_width: s.initialWidth,
    initial_height: s.initialHeight,
    final_width: s.finalWidth,
    final_height: s.finalHeight,
    x_constraints: s.xConstraints,
    y_constraints: s.yConstraints,
    legal: s.legal,
    improved: s.improved,
    objects: s.objects.map(pickObj),
  };
  const w = jsonObjects.find((o) => o.id === "W");
  const j = core.addJog(w, 10, 8);
  laterLab.add_jog = { id: j.id, jog: j.jog, points: j.points, stretched: j.stretched };
  const sh = core.shearChannelLite(jsonObjects, 8, 13, 1);
  laterLab.shear_channel_lite = {
    moved: sh.moved,
    delta_y: sh.deltaY,
    channel: sh.channel,
    objects: sh.objects.map(pickObj),
  };
  const bb = core.bbox(jsonObjects); // JS bbox filters wires internally
  const st = core.stretchWireToBbox(w, bb);
  laterLab.stretch_wire_to_bbox = { wire_after: pickObj(st), jog: st.jog ?? null };
}

const dump = {
  probe: "js-core",
  core_path: corePath,
  json_path: jsonPath,
  canonical,
  constants_vs_json: constantsVsJson,
  edge_probes: edgeProbes,
  later_lab_apis_out_of_scope: laterLab,
};

fs.writeFileSync(outPath, JSON.stringify(dump, null, 2) + "\n");
console.log("wrote " + outPath);
console.log(
  "starter_identical=" + constantsVsJson.starter.identical +
    " chip_identical=" + constantsVsJson.chip.identical +
    " min_gap_match=" + constantsVsJson.min_gap.match +
    " x_edges=" + graphX.edges.length +
    " js_height=" + stats.height,
);
