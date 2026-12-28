// JS twin of match_devices_check.py --vs-node (learn_lvs Lab 07, device-match).
// Implements the SAME written rules R1-R7 as the Python reference, independently:
//   R1 code-point sort of layout ids (true code points via Array.from — NOT UTF-16 code units,
//      NOT localeCompare, NOT a sort of stringified "key,value" pairs)
//   R2 verdict ok = (layout.type === schematic.type); entry.type = the LAYOUT device's type
//   R3 matched[]/mismatches[] partition in processing order; count / mismatchCount
//   R4 unbound devices ignored
//   R5 up-front validation, clean ValueError-class messages naming the dangling id
//   R6 exact match-scene wire format (storyboard.md "Match scene"), explicit nulls, never dropped keys
//   R7 determinism — no PRNG anywhere
// This twin pins the Gate 0 policies; the Stage 4 browser core must pass the same probes
// (platform/tools/device-match/tests/test_model_vs_checker.py).
// Usage: node match_node.mjs < request.json > answer.json
//   request:  { inputs: [{name, data}], upstreamCoreUrl: "file://.../lvs-core.js" | null }
//   answer:   { results: [{name, ok, match | error, errorType, sceneOk, scene | sceneError}],
//               upstream: [{name, ok, value | error, errorType}] | null }
import fs from "node:fs";

class ValueError extends Error {
  constructor(msg) { super(msg); this.name = "ValueError"; }
}

// R1: true code-point comparator (Array.from iterates code points, not UTF-16 code units).
function cmpCodePoints(a, b) {
  const aa = Array.from(a), bb = Array.from(b);
  const n = Math.min(aa.length, bb.length);
  for (let i = 0; i < n; i++) {
    const d = aa[i].codePointAt(0) - bb[i].codePointAt(0);
    if (d !== 0) return d;
  }
  return aa.length - bb.length;
}

function devicesById(devs) {
  const m = new Map();
  for (const d of devs) m.set(d.id, d);
  return m;
}

// R5: up-front validation. Layout id checked first, then schematic id, in code-point order.
function validateBinding(data) {
  const bind = data.binding;
  if (bind === undefined || bind === null || typeof bind !== "object" || Array.isArray(bind)
      || !("devices" in bind) || bind.devices === null || typeof bind.devices !== "object"
      || Array.isArray(bind.devices)) {
    throw new ValueError("missing binding.devices table");
  }
  const lay = new Set((data.layout.devices || []).map((d) => d.id));
  const sch = new Set((data.schematic.devices || []).map((d) => d.id));
  for (const lid of Object.keys(bind.devices).sort(cmpCodePoints)) {
    if (!lay.has(lid)) throw new ValueError(`binding references unknown layout device '${lid}'`);
    const sid = bind.devices[lid];
    if (!sch.has(sid)) throw new ValueError(`binding references unknown schematic device '${sid}'`);
  }
}

// R1-R4: the match itself.
function matchDevices(data) {
  validateBinding(data);
  const bind = data.binding.devices;
  const lay = devicesById(data.layout.devices);
  const sch = devicesById(data.schematic.devices);
  const matched = [], mismatches = [];
  for (const lid of Object.keys(bind).sort(cmpCodePoints)) {
    const sid = bind[lid];
    const L = lay.get(lid), S = sch.get(sid);
    const ok = L.type === S.type;                       // R2
    const entry = { layout: lid, schematic: sid, type: L.type, ok };  // R2: layout type
    if (ok) matched.push(entry); else mismatches.push(entry);          // R3
  }
  return { matched, mismatches, count: matched.length, mismatchCount: mismatches.length };
}

// R6: a device card carries exactly {id, type, pins}; absent pins -> {} (key present, never dropped).
function wireDevice(d) {
  const pins = d.pins;
  return { id: d.id, type: d.type, pins: pins && typeof pins === "object" && !Array.isArray(pins) ? { ...pins } : {} };
}

// R6: the exact match-scene wire document.
function buildSceneDoc(data) {
  validateBinding(data);
  const m = matchDevices(data);
  const bind = data.binding.devices;
  const bindingDevices = {};
  for (const lid of Object.keys(bind).sort(cmpCodePoints)) bindingDevices[lid] = bind[lid];
  return {
    schematic: { devices: data.schematic.devices.map(wireDevice) },
    layout: { devices: data.layout.devices.map(wireDevice) },
    binding: { devices: bindingDevices },
    match: { matched: m.matched, mismatches: m.mismatches, count: m.count, mismatchCount: m.mismatchCount },
  };
}

const req = JSON.parse(fs.readFileSync(0, "utf8"));
const results = [];
for (const inp of req.inputs || []) {
  const r = { name: inp.name };
  try {
    r.ok = true;
    r.match = matchDevices(inp.data);
  } catch (e) {
    r.ok = false;
    r.errorType = e && e.name ? e.name : typeof e;
    r.error = String(e && e.message !== undefined ? e.message : e);
  }
  try {
    r.sceneOk = true;
    r.scene = buildSceneDoc(inp.data);
  } catch (e) {
    r.sceneOk = false;
    r.sceneError = String(e && e.message !== undefined ? e.message : e);
  }
  results.push(r);
}

let upstream = null;
if (req.upstreamCoreUrl) {
  const core = await import(req.upstreamCoreUrl);
  upstream = [];
  for (const inp of req.inputs || []) {
    const u = { name: inp.name };
    try {
      u.ok = true;
      u.value = core.matchDevices(JSON.parse(JSON.stringify(inp.data)));
    } catch (e) {
      u.ok = false;
      u.errorType = e && e.name ? e.name : typeof e;
      u.error = String(e && e.message !== undefined ? e.message : e);
    }
    upstream.push(u);
  }
}
process.stdout.write(JSON.stringify({ results, upstream }));
