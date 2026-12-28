/**
 * device-match-lab-model.js — PURE MODEL for the Lab 07 "Device match" browser lab
 * (learn_lvs, module03-01-device-match). No DOM, no fetch, no UI text: importable from Node
 * (tests/test_model_vs_checker.py drives it) and from the UI (device-match.js), which takes
 * every label from device-match-strings.js.
 *
 * The rules implemented here are the canonical written rules R1-R7 of the Stage 2 checker
 * courses/learn_lvs/module03-01-device-match/examples/match_devices_check.py (docstring,
 * printed by --show). The shipped platform/assets/lvs-core.js diverges from them (Gate 0
 * DELTAs D1-D5: localeCompare sort, dropped keys on the wire, raw crashes on dangling
 * bindings); the upgrade rules forbid editing platform/assets/, so the canonical rules are
 * re-implemented in this tool folder. This IS the canonical JS core of the Stage 4 rebuild
 * (UPGRADE_NOTES.md section 5 binding policies); tests/test_model_vs_checker.py proves this
 * model equals the checker on every instance and probe (0 DELTA) and that tampered models
 * (locale sort, file order, schematic-type entries, missing validation, wrong counters)
 * are caught.
 *
 *   R1 processing order: code-point-sorted layout id (true code points via Array.from —
 *      NOT UTF-16 code units, NOT localeCompare, NOT stringified-pair sort).
 *   R2 verdict: ok = (layout.type === schematic.type); entry {layout, schematic, type, ok}
 *      with type = the LAYOUT device's type, also on disagreement.
 *   R3 partition: ok -> matched[], else mismatches[], each in processing order;
 *      count = matched.length, mismatchCount = mismatches.length (wire camelCase).
 *   R4 unbound devices (no binding entry) are IGNORED.
 *   R5 up-front validation: first dangling reference in code-point order (layout id checked
 *      first) raises ValueError naming the id; a missing binding.devices table raises
 *      ValueError("missing binding.devices table"); present-but-empty {} is valid (0/0).
 *   R6 wire format: exact keys, explicit nulls, never dropped keys (buildSceneDoc).
 *   R7 determinism: no PRNG anywhere.
 *
 * Lab state machine (anti-gaming invariants, Gate 0 section 3 / UPGRADE_NOTES section 5):
 *   - userActed is set ONLY by real learner task actions (runMatch / flipType / setPair /
 *     removePair) — never by loadChallenge (step click), resetState, setSandbox,
 *     loadPreset or applyReveal.
 *   - edited is set ONLY by edit actions (flipType / setPair / removePair).
 *   - runFresh is set only by runMatch and cleared by any edit or reveal (edit-after-run
 *     cancels the run and downgrades a shown PASS/FAIL status back to idle).
 *   - every challenge check is a PURE reader gated on
 *     userActed && runFresh && !revealed && !sandbox — so 0/N challenges pass on page load,
 *     on a step click (preset), on Reset, on a sandbox preset or on the study reveal.
 *   - loadPreset works only inside sandbox mode; sandbox runs never evaluate a challenge.
 *
 * Instance data is NOT embedded here: the UI fetches instances/*.json (match-scope
 * projections of the module examples, drift-guarded by the tests) and passes the data in.
 */

export class ValueError extends Error {
  constructor(msg) {
    super(msg);
    this.name = "ValueError";
  }
}

// ---------------- R1: true code-point comparator ----------------

/** Code-point comparison (Array.from iterates code points, not UTF-16 code units). */
export function cmpCodePoints(a, b) {
  const aa = Array.from(a);
  const bb = Array.from(b);
  const n = Math.min(aa.length, bb.length);
  for (let i = 0; i < n; i++) {
    const d = aa[i].codePointAt(0) - bb[i].codePointAt(0);
    if (d !== 0) return d;
  }
  return aa.length - bb.length;
}

export function sortedCodePoints(ids) {
  return [...ids].sort(cmpCodePoints);
}

// ---------------- small pure helpers ----------------

export function deepClone(obj) {
  return obj === undefined ? undefined : JSON.parse(JSON.stringify(obj));
}

export function deepEqual(a, b) {
  if (a === b) return true;
  if (typeof a !== typeof b || a === null || b === null) return false;
  if (Array.isArray(a) || Array.isArray(b)) {
    if (!Array.isArray(a) || !Array.isArray(b) || a.length !== b.length) return false;
    return a.every((v, i) => deepEqual(v, b[i]));
  }
  if (typeof a === "object") {
    const ka = Object.keys(a);
    const kb = Object.keys(b);
    if (ka.length !== kb.length) return false;
    return ka.every((k) => k in b && deepEqual(a[k], b[k]));
  }
  return false;
}

function devicesById(devs) {
  const m = new Map();
  for (const d of devs || []) m.set(d.id, d);
  return m;
}

// ---------------- R5: up-front validation ----------------

/** R5. Returns null when every bound pair references existing devices, else throws ValueError. */
export function validateBinding(data) {
  const bind = data ? data.binding : undefined;
  if (
    bind === undefined || bind === null || typeof bind !== "object" || Array.isArray(bind) ||
    !("devices" in bind) || bind.devices === null || typeof bind.devices !== "object" ||
    Array.isArray(bind.devices)
  ) {
    throw new ValueError("missing binding.devices table");
  }
  const lay = new Set((data.layout && data.layout.devices ? data.layout.devices : []).map((d) => d.id));
  const sch = new Set((data.schematic && data.schematic.devices ? data.schematic.devices : []).map((d) => d.id));
  for (const lid of sortedCodePoints(Object.keys(bind.devices))) {
    if (!lay.has(lid)) throw new ValueError(`binding references unknown layout device '${lid}'`);
    const sid = bind.devices[lid];
    if (!sch.has(sid)) throw new ValueError(`binding references unknown schematic device '${sid}'`);
  }
  return null;
}

// ---------------- R1-R4: the match itself ----------------

/** R1-R5 reference. Returns the wire-shape result dict (camelCase mismatchCount). Never mutates data. */
export function matchDevices(data) {
  validateBinding(data);
  const bind = data.binding.devices;
  const lay = devicesById(data.layout.devices);
  const sch = devicesById(data.schematic.devices);
  const matched = [];
  const mismatches = [];
  for (const lid of sortedCodePoints(Object.keys(bind))) {
    const sid = bind[lid];
    const L = lay.get(lid);
    const S = sch.get(sid);
    const ok = L.type === S.type; // R2
    const entry = { layout: lid, schematic: sid, type: L.type, ok }; // R2: the LAYOUT type
    if (ok) matched.push(entry);
    else mismatches.push(entry); // R3
  }
  return { matched, mismatches, count: matched.length, mismatchCount: mismatches.length };
}

// ---------------- R6: the exact match-scene wire document ----------------

/** R6: a device card carries exactly {id, type, pins}; absent pins -> {} (key present). */
export function wireDevice(d) {
  const pins = d.pins;
  return {
    id: d.id,
    type: d.type,
    pins: pins && typeof pins === "object" && !Array.isArray(pins) ? { ...pins } : {},
  };
}

/** R6: the exact match-scene wire document (storyboard.md section "Match scene"). */
export function buildSceneDoc(data) {
  validateBinding(data);
  const m = matchDevices(data);
  const bind = data.binding.devices;
  const bindingDevices = {};
  for (const lid of sortedCodePoints(Object.keys(bind))) bindingDevices[lid] = bind[lid];
  return {
    schematic: { devices: (data.schematic.devices || []).map(wireDevice) },
    layout: { devices: (data.layout.devices || []).map(wireDevice) },
    binding: { devices: bindingDevices },
    match: { matched: m.matched, mismatches: m.mismatches, count: m.count, mismatchCount: m.mismatchCount },
  };
}

// ---------------- the per-run trace (pair-verdict walk + trace table widgets) ----------------

/**
 * The per-pair verdict trace in processing order (R1), with running counters — the same
 * shape as the checker's build_trace. Throws the clean R5 ValueError on a dangling build.
 */
export function buildTrace(data) {
  validateBinding(data);
  const bind = data.binding.devices;
  const lay = devicesById(data.layout.devices);
  const sch = devicesById(data.schematic.devices);
  const steps = [];
  let count = 0;
  let mismatch = 0;
  let i = 0;
  for (const lid of sortedCodePoints(Object.keys(bind))) {
    i += 1;
    const sid = bind[lid];
    const L = lay.get(lid);
    const S = sch.get(sid);
    const ok = L.type === S.type;
    if (ok) count += 1;
    else mismatch += 1;
    steps.push({
      pair: i,
      layout: lid,
      schematic: sid,
      layoutType: L.type,
      schematicType: S.type,
      ok,
      countAfter: count,
      mismatchCountAfter: mismatch,
    });
  }
  return { steps, count, mismatchCount: mismatch };
}

// ---------------- lab state machine ----------------

export function createState() {
  return {
    challengeId: null,
    instanceId: null,
    data: null, // working copy the learner edits
    initialData: null, // pristine starter (for "build unchanged" checks)
    userActed: false, // ONLY real task actions set this
    edited: false, // ONLY edit actions set this
    editStamp: 0,
    runResult: null,
    runError: null,
    runFresh: false,
    revealed: false,
    revealResult: null,
    revealError: null,
    sandbox: false,
    status: "idle", // idle | pass | fail | sandbox
    cleared: {}, // challengeId -> true (progress display only; never read by checks)
  };
}

function resetFlags(state) {
  state.userActed = false;
  state.edited = false;
  state.editStamp = 0;
  state.runResult = null;
  state.runError = null;
  state.runFresh = false;
  state.revealed = false;
  state.revealResult = null;
  state.revealError = null;
  state.status = "idle";
}

export function currentChallenge(state) {
  return CHALLENGES.find((c) => c.id === state.challengeId) || null;
}

/** Step click / Reset: load the challenge starter. NEVER runs the task, NEVER sets userActed. */
export function loadChallenge(state, ch, instances) {
  state.challengeId = ch.id;
  state.instanceId = ch.instance;
  state.data = deepClone(instances[ch.instance]);
  if (ch.starter) ch.starter(state.data);
  state.initialData = deepClone(state.data);
  resetFlags(state);
  state.sandbox = false;
}

export function resetState(state, instances) {
  const ch = currentChallenge(state);
  if (ch) loadChallenge(state, ch, instances);
  else resetFlags(state);
}

/** Sandbox toggle: entering AND leaving always reset state to the challenge starter. */
export function setSandbox(state, on, instances) {
  const ch = currentChallenge(state);
  if (ch) loadChallenge(state, ch, instances);
  else resetFlags(state);
  state.sandbox = !!on;
}

/** Sandbox preset: load a raw instance as the workspace. Only inside sandbox mode. */
export function loadPreset(state, instanceId, instances) {
  if (!state.sandbox || !instances[instanceId]) return false;
  state.instanceId = instanceId;
  state.data = deepClone(instances[instanceId]);
  state.initialData = deepClone(state.data);
  resetFlags(state);
  state.sandbox = true;
  return true;
}

/**
 * Study reveal: compute the reference result of the raw instance and show it as study
 * material. Taints the attempt (revealed) and cancels any run — never sets userActed.
 */
export function applyReveal(state, instances) {
  if (!state.instanceId || !instances[state.instanceId]) return false;
  const ref = deepClone(instances[state.instanceId]);
  try {
    state.revealResult = matchDevices(ref);
    state.revealError = null;
  } catch (e) {
    if (e instanceof ValueError) {
      state.revealResult = null;
      state.revealError = e.message;
    } else throw e;
  }
  state.revealed = true;
  state.runResult = null;
  state.runError = null;
  state.runFresh = false;
  if (state.status !== "idle") state.status = "idle";
  return true;
}

/** Any edit cancels the run and downgrades a shown PASS/FAIL back to idle. */
function touchEdit(state) {
  state.edited = true;
  state.userActed = true;
  state.editStamp += 1;
  state.runResult = null;
  state.runError = null;
  state.runFresh = false;
  if (state.status !== "idle") state.status = "idle";
}

/** Learner flips a device type badge (nmos <-> pmos). side: "layout" | "schematic". */
export function flipType(state, side, id) {
  if (!state.data || (side !== "layout" && side !== "schematic")) return false;
  const devs = state.data[side] && state.data[side].devices;
  const d = (devs || []).find((x) => x.id === id);
  if (!d) return false;
  d.type = d.type === "nmos" ? "pmos" : "nmos";
  touchEdit(state);
  return true;
}

/** Learner sets a binding pair (the claim under test) — any names, even dangling ones. */
export function setPair(state, layoutId, schId) {
  if (!state.data) return false;
  const l = String(layoutId == null ? "" : layoutId).trim();
  const s = String(schId == null ? "" : schId).trim();
  if (!l || !s) return false;
  state.data.binding.devices[l] = s;
  touchEdit(state);
  return true;
}

/** Learner removes a binding entry. */
export function removePair(state, layoutId) {
  if (!state.data) return false;
  if (!(layoutId in state.data.binding.devices)) return false;
  delete state.data.binding.devices[layoutId];
  touchEdit(state);
  return true;
}

/**
 * The single primary action: run the match on the current build and (outside sandbox)
 * evaluate the active challenge. Sets userActed (a real task action) and runFresh.
 * Returns the result dict, or null when there is no active challenge or the run errored.
 */
export function runMatch(state) {
  if (!state.challengeId || !state.data) return null;
  state.userActed = true;
  try {
    state.runResult = matchDevices(state.data);
    state.runError = null;
  } catch (e) {
    if (e instanceof ValueError) {
      state.runResult = null;
      state.runError = e.message;
    } else throw e;
  }
  state.runFresh = true;
  if (state.sandbox) {
    state.status = "sandbox"; // sandbox runs never evaluate a challenge
    return state.runResult;
  }
  const ch = currentChallenge(state);
  const ok = ch ? !!ch.check(state) : false;
  state.status = ok ? "pass" : "fail";
  if (ok && ch) state.cleared[ch.id] = true;
  return state.runResult;
}

// ---------------- challenge check helpers (pure readers of state) ----------------

const gate = (s) =>
  !!s.data && s.userActed === true && s.runFresh === true && s.revealed === false && s.sandbox === false;

const bindOf = (s) => s.data.binding.devices;
const initBindOf = (s) => s.initialData.binding.devices;

function typeMap(devs) {
  const m = {};
  for (const d of devs || []) m[d.id] = d.type;
  return m;
}

const layoutTypes = (s) => typeMap(s.data.layout.devices);
const schTypes = (s) => typeMap(s.data.schematic.devices);
const initLayoutTypes = (s) => typeMap(s.initialData.layout.devices);
const initSchTypes = (s) => typeMap(s.initialData.schematic.devices);

const layoutType = (s, id) => layoutTypes(s)[id];
const schType = (s, id) => schTypes(s)[id];

function typesSameExcept(map, init, exceptId) {
  const keys = new Set([...Object.keys(map), ...Object.keys(init)]);
  for (const k of keys) {
    if (k === exceptId) continue;
    if (map[k] !== init[k]) return false;
  }
  return true;
}

const layoutTypesSame = (s) => deepEqual(layoutTypes(s), initLayoutTypes(s));
const schTypesSame = (s) => deepEqual(schTypes(s), initSchTypes(s));
const layoutTypesSameExcept = (s, id) => typesSameExcept(layoutTypes(s), initLayoutTypes(s), id);
const schTypesSameExcept = (s, id) => typesSameExcept(schTypes(s), initSchTypes(s), id);

const sameBind = (s) => deepEqual(bindOf(s), initBindOf(s));
const bindEquals = (s, obj) => deepEqual(bindOf(s), obj);
const dataSame = (s) => deepEqual(s.data, s.initialData);

/** binding identical to the starter except one ADDED key. */
function bindSameExceptAdded(s, id) {
  const b = bindOf(s);
  const init = initBindOf(s);
  if (!(id in b) || id in init) return false;
  for (const k of Object.keys(init)) if (b[k] !== init[k]) return false;
  return Object.keys(b).length === Object.keys(init).length + 1;
}

/** binding identical to the starter except one CHANGED value. */
function bindSameExceptChanged(s, id) {
  const b = bindOf(s);
  const init = initBindOf(s);
  if (!(id in b) || !(id in init) || b[id] === init[id]) return false;
  return deepEqual(Object.keys(b).sort(), Object.keys(init).sort()) &&
    Object.keys(init).every((k) => k === id || b[k] === init[k]);
}

const E = (layout, schematic, type, ok) => ({ layout, schematic, type, ok });

// ---------------- the 5 challenges (Interactive Lab UX v2: ≤ 5 progressive, lesson-aligned) ----------------
//
// Trimmed from the Stage-4 set of 9 to 5 progressive steps aligned to the five lesson parts
// (lessons/part-1..5, scene "match"). Each new check is the OR of the old checks it merges, so
// every build that passed an old check still passes and the anti-gaming gate
// (userActed && runFresh && !revealed && !sandbox) is byte-for-byte the same. Old -> new:
//   run-given                              -> warm-up          (parts 1-2: the given table, 2/0)
//   flip-layout-type + flip-schematic-type -> type-flip        (parts 2-3: 1/1, layout type recorded)
//   unbound-ignored + empty-table-valid    -> edge-cases       (part 5: ignored 2/0, empty 0/0)
//   code-point-order + dangling-layout-error
//     + dangling-schematic-error           -> order-and-errors (parts 4-5: 3/1 A0 first; clean X9/mn9 errors)
//   flip-to-all-match                      -> all-match        (sign-off: 4/0)
//
// Instance note (documented deviation): each merged step shares ONE instance. edge-cases uses
// unbound_device (the old unbound-ignored instance; the empty-table variant is instance-agnostic).
// order-and-errors uses sort_order (the old code-point-order instance): the dangling-layout variant
// (add X9 -> mp1) works verbatim there, and the dangling-schematic variant is generalized from the
// old pinned pair X0 -> mn9 (tiny_lvs has the pair; sort_order has no X0) to "exactly one entry
// re-pointed at mn9" — the same clean error naming mn9, same single-edit semantics.
//
// Every check verifies WHAT THE LEARNER BUILT (the edited binding table / flipped types) plus the
// run result computed by the pipeline on that build. Nothing passes on load, on a step click, on
// Reset, on a sandbox preset or on the study reveal: all of those leave runFresh false (or revealed
// / sandbox set), and the gate rejects the state.

const checkRunGiven = (s) =>
  gate(s) && !s.edited && dataSame(s) && !s.runError && !!s.runResult &&
  s.runResult.count === 2 && s.runResult.mismatchCount === 0 &&
  deepEqual(s.runResult.matched, [E("X0", "mn1", "nmos", true), E("X1", "mp1", "pmos", true)]) &&
  s.runResult.mismatches.length === 0;

const checkFlipLayout = (s) =>
  gate(s) && s.edited && layoutType(s, "X1") === "nmos" && layoutTypesSameExcept(s, "X1") &&
  schTypesSame(s) && sameBind(s) && !s.runError && !!s.runResult &&
  s.runResult.count === 1 && s.runResult.mismatchCount === 1 &&
  deepEqual(s.runResult.matched, [E("X0", "mn1", "nmos", true)]) &&
  deepEqual(s.runResult.mismatches, [E("X1", "mp1", "nmos", false)]);

const checkFlipSchematic = (s) =>
  gate(s) && s.edited && schType(s, "mp1") === "nmos" && schTypesSameExcept(s, "mp1") &&
  layoutTypesSame(s) && sameBind(s) && !s.runError && !!s.runResult &&
  s.runResult.count === 1 && s.runResult.mismatchCount === 1 &&
  deepEqual(s.runResult.matched, [E("X0", "mn1", "nmos", true)]) &&
  deepEqual(s.runResult.mismatches, [E("X1", "mp1", "pmos", false)]);

const checkUnboundIgnored = (s) =>
  gate(s) && s.edited && bindEquals(s, { X0: "mn1", X1: "mp1" }) &&
  layoutTypesSame(s) && schTypesSame(s) && !s.runError && !!s.runResult &&
  s.runResult.count === 2 && s.runResult.mismatchCount === 0 &&
  deepEqual(s.runResult.matched, [E("X0", "mn1", "nmos", true), E("X1", "mp1", "pmos", true)]) &&
  s.runResult.mismatches.length === 0;

const checkEmptyTable = (s) =>
  gate(s) && s.edited && Object.keys(bindOf(s)).length === 0 &&
  layoutTypesSame(s) && schTypesSame(s) && !s.runError && !!s.runResult &&
  s.runResult.count === 0 && s.runResult.mismatchCount === 0 &&
  s.runResult.matched.length === 0 && s.runResult.mismatches.length === 0;

const checkCodePointOrder = (s) =>
  gate(s) && s.edited && bindOf(s).A0 === "mp1" && bindSameExceptAdded(s, "A0") &&
  layoutTypesSame(s) && schTypesSame(s) && !s.runError && !!s.runResult &&
  s.runResult.count === 3 && s.runResult.mismatchCount === 1 &&
  deepEqual(s.runResult.matched, [
    E("A0", "mp1", "pmos", true),
    E("X2", "mn2", "nmos", true),
    E("x1", "mp2", "pmos", true),
  ]) &&
  deepEqual(s.runResult.mismatches, [E("X10", "mn1", "pmos", false)]);

const checkDanglingLayout = (s) =>
  gate(s) && s.edited && bindOf(s).X9 === "mp1" && bindSameExceptAdded(s, "X9") &&
  layoutTypesSame(s) && schTypesSame(s) &&
  s.runError === "binding references unknown layout device 'X9'" && s.runResult === null;

/** binding identical to the starter except exactly one entry re-pointed at `value`. */
function oneRepointedTo(s, value) {
  const b = bindOf(s);
  const init = initBindOf(s);
  if (!deepEqual(Object.keys(b).sort(), Object.keys(init).sort())) return false;
  const changed = Object.keys(init).filter((k) => b[k] !== init[k]);
  return changed.length === 1 && b[changed[0]] === value;
}

const checkDanglingSchematic = (s) =>
  gate(s) && s.edited && oneRepointedTo(s, "mn9") &&
  layoutTypesSame(s) && schTypesSame(s) &&
  s.runError === "binding references unknown schematic device 'mn9'" && s.runResult === null;

const checkAllMatch = (s) =>
  gate(s) && s.edited && layoutType(s, "X10") === "nmos" && layoutTypesSameExcept(s, "X10") &&
  schTypesSame(s) && sameBind(s) && !s.runError && !!s.runResult &&
  s.runResult.count === 4 && s.runResult.mismatchCount === 0 &&
  deepEqual(s.runResult.matched, [
    E("A0", "mp1", "pmos", true),
    E("X10", "mn1", "nmos", true),
    E("X2", "mn2", "nmos", true),
    E("x1", "mp2", "pmos", true),
  ]) &&
  s.runResult.mismatches.length === 0;

export const CHALLENGES = [
  {
    id: "warm-up",
    level: "Warm-up",
    instance: "tiny_lvs",
    starter: null,
    // Lesson parts 1-2 (slides 1-16): run the match on the given inverter -> 2 matched, 0 mismatches.
    // Behind the userActed gate: on page load (step 1 auto-loaded) this cannot pass — the learner
    // must press Run match, a real DOM action.
    check: checkRunGiven,
  },
  {
    id: "type-flip",
    level: "Warm-up",
    instance: "tiny_lvs",
    starter: null,
    // Lesson parts 2-3 (slides 8-20): flip one type badge (layout X1 or schematic mp1) -> 1/1,
    // the verdict entry records the LAYOUT device's type.
    check: (s) => checkFlipLayout(s) || checkFlipSchematic(s),
  },
  {
    id: "edge-cases",
    level: "Practice",
    instance: "unbound_device",
    // Starter adds the X2 -> mn2 entry; the learner removes it (R4: unbound ignored -> 2/0)
    // or empties the whole table (R5: present-but-empty is valid -> 0/0).
    starter: (data) => {
      data.binding.devices.X2 = "mn2";
    },
    // Lesson part 5 (slides 26-33).
    check: (s) => checkUnboundIgnored(s) || checkEmptyTable(s),
  },
  {
    id: "order-and-errors",
    level: "Practice",
    instance: "sort_order",
    // Starter drops the A0 -> mp1 entry; the learner adds it back (R1 order demo -> 3/1, A0 first)
    // or probes R5 validation with a dangling reference (clean error naming X9 / mn9).
    starter: (data) => {
      delete data.binding.devices.A0;
    },
    // Lesson parts 4-5 (slides 21-33).
    check: (s) => checkCodePointOrder(s) || checkDanglingLayout(s) || checkDanglingSchematic(s),
  },
  {
    id: "all-match",
    level: "Stretch",
    instance: "sort_order",
    starter: null,
    // Sign-off on the four-pair table: flip layout X10 to nmos -> all 4 pairs match, code-point order.
    check: checkAllMatch,
  },
];

export const CHALLENGE_IDS = CHALLENGES.map((c) => c.id);

// ---------------- widget views (PURE readers — never mutate state) ----------------

/**
 * Live rule checklist on the current build (pure view). Returns:
 *   binding: {ok, detail}   — R5 validation of the current binding table
 *   order:   [ids]          — R1 code-point processing order of the bound pairs
 *   types:   {ok, agree, total} — R2 agreement over the resolvable bound pairs
 *   unbound: {layout: [ids], schematic: [ids]} — R4 devices with no binding entry
 */
export function ruleBadges(data) {
  const out = {
    binding: { ok: true, detail: "" },
    order: [],
    types: { ok: true, agree: 0, total: 0 },
    unbound: { layout: [], schematic: [] },
  };
  if (!data) return out;
  try {
    validateBinding(data);
  } catch (e) {
    if (e instanceof ValueError) out.binding = { ok: false, detail: e.message };
    else throw e;
  }
  const bind = data.binding && data.binding.devices ? data.binding.devices : {};
  out.order = sortedCodePoints(Object.keys(bind));
  const lay = devicesById(data.layout ? data.layout.devices : []);
  const sch = devicesById(data.schematic ? data.schematic.devices : []);
  for (const lid of out.order) {
    const L = lay.get(lid);
    const S = sch.get(bind[lid]);
    if (!L || !S) continue; // dangling — reported by the binding badge
    out.types.total += 1;
    if (L.type === S.type) out.types.agree += 1;
    else out.types.ok = false;
  }
  const boundSch = new Set(Object.values(bind));
  out.unbound.layout = (data.layout && data.layout.devices ? data.layout.devices : [])
    .filter((d) => !(d.id in bind))
    .map((d) => d.id);
  out.unbound.schematic = (data.schematic && data.schematic.devices ? data.schematic.devices : [])
    .filter((d) => !boundSch.has(d.id))
    .map((d) => d.id);
  return out;
}

/** The pair-verdict walk / trace table view of the current build (pure; throws R5 errors). */
export function widgetTrace(data) {
  return buildTrace(data);
}
