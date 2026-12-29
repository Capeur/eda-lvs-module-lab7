// Gate 0 parity probe — JS twin dump for learn_lvs Lab 07 (device-match).
// Dumps platform/assets/lvs-core.js outputs on the canonical tiny_lvs.json plus
// synthetic edge cases. Run: node lvs_probe_core.mjs <clone_dir> <out.json>
// Read-only w.r.t. the clone; writes only <out.json>.
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { join } from "node:path";

const [clone, outPath] = process.argv.slice(2);
const core = await import(pathToFileURL(join(clone, "platform/assets/lvs-core.js")).href);
const canon = JSON.parse(readFileSync(join(clone, "courses/learn_lvs/common/tiny_lvs.json"), "utf8"));

// ---- helpers ---------------------------------------------------------------
function deepDiff(a, b, path, out) {
  if (a === b) return;
  if (typeof a !== typeof b || a === null || b === null || typeof a !== "object") {
    out.push(`${path}: JS=${JSON.stringify(a)} vs JSON=${JSON.stringify(b)}`);
    return;
  }
  if (Array.isArray(a) !== Array.isArray(b)) {
    out.push(`${path}: array-ness differs`);
    return;
  }
  for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) {
    if (!(k in a)) out.push(`${path}.${k}: missing in JS STARTER (JSON=${JSON.stringify(b[k])})`);
    else if (!(k in b)) out.push(`${path}.${k}: missing in JSON (JS=${JSON.stringify(a[k])})`);
    else deepDiff(a[k], b[k], `${path}.${k}`, out);
  }
}
const cloneDesign = (d) => JSON.parse(JSON.stringify(d));
function capture(fn) {
  try {
    return { ok: true, value: fn() };
  } catch (e) {
    return { ok: false, error_type: e.constructor.name, error: String(e.message || e) };
  }
}

// ---- 1. hardcoded STARTER vs canonical JSON --------------------------------
const starterDiffs = [];
deepDiff(core.STARTER, canon, "STARTER", starterDiffs);

// ---- 2. GOLDENS (JS keys camelCase; diff script normalizes) ----------------
const goldens = { ...core.GOLDENS };

// ---- 3. canonical dumps (functions run ON the JSON design) ------------------
const canonical = {
  schematic_graph: core.schematicGraph(canon),
  recognize_devices: core.recognizeDevices(canon),
  extract_nets: core.extractNets(canon),
  layout_graph: core.layoutGraph(canon),
  pin_binding: core.pinBinding(canon),
  match_devices: core.matchDevices(canon),
  lvs_compare: core.lvsCompare(canon),
  lvs_engine_ok: core.lvsEngine(canon).ok,
};
// also dump on the hardcoded STARTER to detect STARTER-vs-JSON behavioral drift
const canonicalOnStarter = {
  match_devices: core.matchDevices(core.STARTER),
  lvs_compare: core.lvsCompare(core.STARTER),
  lvs_engine_ok: core.lvsEngine(core.STARTER).ok,
};

// ---- 4. edge probes ----------------------------------------------------------
const edge = {};

// (a) extractNets sort: JS localeCompare vs Python sorted() on mixed-case ids
{
  const d = cloneDesign(canon);
  d.layout.nets = {
    net_a: { shapes: ["m1_a"], port: "a" },
    Net_b: { shapes: ["m1_y"], port: "y" },
    net_A: { shapes: ["poly"], port: "vss" },
    net_10: { shapes: ["m1_vss"] },
    net_2: { shapes: ["m1_vdd"] },
  };
  edge.extract_nets_sort_mixed_case = {
    comment: "net id sort order: JS extractNets uses localeCompare, Python sorted() uses code points",
    ...capture(() => core.extractNets(d).ids),
  };
}

// (b) matchDevices bind iteration order with prefix keys
{
  const d = cloneDesign(canon);
  d.layout.devices = [
    { id: "X1", type: "nmos", pins: { G: "net_a", D: "net_y", S: "net_vss" } },
    { id: "X10", type: "pmos", pins: { G: "net_a", D: "net_y", S: "net_vdd" } },
    { id: "X2", type: "nmos", pins: { G: "net_a", D: "net_y", S: "net_vss" } },
  ];
  d.schematic.devices = [
    { id: "mn1", type: "nmos", pins: { G: "a", D: "y", S: "vss" } },
    { id: "mp1", type: "pmos", pins: { G: "a", D: "y", S: "vdd" } },
  ];
  d.binding.devices = { X2: "mn1", X10: "mp1", X1: "mn1" };
  edge.match_bind_prefix_keys = {
    comment: "bind entry iteration order: JS Object.entries().sort() (stringifies pairs) vs Python sorted(items()) (tuple compare)",
    ...capture(() => core.matchDevices(d).matched.map((m) => m.layout)),
  };
}

// (c) dangling binding: layout id missing from layout.devices
{
  const d = cloneDesign(canon);
  d.binding.devices = { X9: "mn1" };
  edge.match_dangling_binding = {
    comment: "binding references a layout device that does not exist — crash class probe",
    ...capture(() => core.matchDevices(d)),
  };
}

// (d) lvsCompare with a layout net missing from binding.nets (mapped=undefined in JS)
{
  const d = cloneDesign(canon);
  delete d.binding.nets.net_y;
  edge.compare_missing_net_binding = {
    comment: "net_mismatch entry when the layout net has no binding: JS mapped=undefined (key dropped by JSON.stringify) vs Python mapped=None (null)",
    ...capture(() => core.lvsCompare(d).mismatches),
  };
}

// (e) extractNets row for a net with no port key (port=undefined in JS)
{
  const d = cloneDesign(canon);
  delete d.layout.nets.net_y.port;
  edge.extract_net_no_port = {
    comment: "net row without port: JS port=undefined (key dropped) vs Python port=None (null)",
    ...capture(() => core.extractNets(d).nets),
  };
}

// (f) lvsCompare pin_missing: layout device has a pin the schematic device lacks
{
  const d = cloneDesign(canon);
  d.layout.devices[0].pins.B = "net_a";
  edge.compare_pin_missing = {
    comment: "pin present on layout device only -> pin_missing entry shape parity",
    ...capture(() => core.lvsCompare(d).mismatches),
  };
}

// (g) schNets sort with mixed-case net names (JS .sort() UTF-16 vs Python sorted())
{
  const d = cloneDesign(canon);
  d.schematic.ports = { a: "input", Y: "output", vdd: "power", vss: "ground" };
  d.schematic.devices[0].pins.D = "Y";
  d.schematic.devices[1].pins.D = "Y";
  edge.sch_nets_sort_mixed_case = {
    comment: "schematic net list order with mixed-case names",
    ...capture(() => core.schematicGraph(d).nets),
  };
}

// (h) type mismatch verdict: bound pair with different types
{
  const d = cloneDesign(canon);
  d.layout.devices[0].type = "pmos"; // X0 bound to mn1 (nmos)
  edge.match_type_mismatch = {
    comment: "bound pair with disagreeing types -> mismatch entry + counts",
    ...capture(() => core.matchDevices(d)),
  };
}

// ---- emit -------------------------------------------------------------------
const dump = {
  probe: "lvs_probe_core.mjs (JS twin)",
  hardcoded_vs_json: { starter_identical: starterDiffs.length === 0, diffs: starterDiffs },
  goldens,
  canonical,
  canonical_on_hardcoded_starter: canonicalOnStarter,
  edge_probes: edge,
};
writeFileSync(outPath, JSON.stringify(dump, null, 2) + "\n");
console.log("wrote", outPath);
