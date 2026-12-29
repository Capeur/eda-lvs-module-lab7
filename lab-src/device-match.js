/**
 * device-match.js — UI for the Lab 07 "Device match" browser lab (Dark Silicon Lab UX v2).
 * This file only renders and wires events: every rule, state transition and challenge check
 * lives in the pure model device-match-lab-model.js, every label in
 * device-match-strings.js. The lab is fully self-contained under lab-src/ (Gate 0 section 1):
 * it imports nothing from platform/assets/ and inherits no shared action bar, so no Lab 02-06
 * or Lab 08/09 widget can leak into Lab 07.
 *
 * Interaction shell (Interactive Lab UX v2 + the lesson-animator v5.14 "match" scene visual
 * language): a clickable step bar (≤ 5 progressive challenges, aligned to the five lesson
 * parts; STEP 1 AUTO-LOADS on page load — loadChallenge never sets userActed, so 0/N cleared
 * on load and nothing auto-passes), ONE primary action (Run match = run the pipeline AND
 * evaluate the active challenge), Reset and Hint, and a Sandbox toggle that tucks the presets
 * dropdown and the Study reveal away. The board is the lesson's match scene made
 * manipulable: two columns of device cards (schematic left, layout right) with id + type
 * badge (nmos cyan / pmos coral) + pin→net mono labels, curved SVG binding arrows between
 * bound pairs, per-pair ✓/✗ verdict badges at the arrow midpoints and live Matched /
 * Mismatches counters — all pure views of the model. Direct manipulation first: click a type
 * badge to flip nmos↔pmos; click a layout card then a schematic card (or drag one onto the
 * other) to bind/unbind; keyboard accessible (cards are focusable, Enter/Space activates).
 * Pointer Events with touch-action:none on the drag surfaces (layout cards); all pointer math
 * through getBoundingClientRect(). The pedagogy widgets (pair-verdict walk stepper, verdict
 * trace table, R1–R6 rule deck, verdict list) are pure views of the model below/beside the
 * board — they never touch the challenge state or the anti-gaming invariants.
 *
 * Language: ?lang=fr / ?lang=zh query param or <html data-lang>; default en.
 * Theme: #theme-toggle writes localStorage["site-theme"] and flips <html data-theme>.
 *
 * Lab UX v2 (this file wires it, spotlight-tour.js + step1-walkthrough.js host it): a
 * 6-step numbered spotlight tour (#spotlight-tour) auto-launches on the first visit ON TOP
 * of the auto-loaded step-1 board (localStorage["lab07-tour-done"]="done" persists
 * Skip/Done/Esc; #tour-redo in the header re-opens at step 1; the last tour card carries a
 * "Start Step 1 guide" CTA; localStorage["spotlight-tour-disabled"]="1" is the audit
 * kill-switch), a Step 1 Guided Walkthrough (#step1-guide, item 11) walks Problem 1's
 * complete resolution in numbered steps 1/K..K/K from the "Guide me (Step 1)" button
 * (visible only while Step 1 is active) with a "Redo without guide" reset on the final
 * card + persistently on Step 1 after finishing (localStorage["lab07-guide-done"]="done"),
 * and smart contextual action hints (#context-hint, data-kind info|warn|ok) appear ONLY on
 * failed/blocked/meaningful actions — never on trivial ones (hover, theme toggle, language
 * switch, tour or guide interactions). All three are pure UI: they never call a model
 * mutation and never set the anti-gaming userActed flag, so stepping through the tour or
 * the guide can never auto-pass Step 1. All tour/guide/hint copy lives in
 * device-match-strings.js under the "tour", "guide" and "hint" namespaces.
 */

import * as M from "./device-match-lab-model.js";
import { STRINGS, DEFAULT_LANG } from "./device-match-strings.js";
import { createSpotlightTour, createContextHint } from "./spotlight-tour.js";
import { createStepWalkthrough, isWalkthroughKilled } from "./step1-walkthrough.js";

const params = new URLSearchParams(location.search);
const lang = params.get("lang") || document.documentElement.dataset.lang || DEFAULT_LANG;
const S = STRINGS[lang] || STRINGS[DEFAULT_LANG];

/** Fill a "{placeholder}" template from a map (values come from the model, not the strings). */
const fill = (tpl, map) =>
  String(tpl).replace(/\{(\w+)\}/g, (_, k) => (map[k] != null ? String(map[k]) : ""));

const escHtml = (s) =>
  String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

const INSTANCE_IDS = [
  "tiny_lvs",
  "type_flip",
  "sort_order",
  "unbound_device",
  "empty_binding",
  "dangling_layout",
  "dangling_schematic",
];

const SVGNS = "http://www.w3.org/2000/svg";
const DRAG_THRESHOLD = 8; // px of pointer travel before a press becomes a drag

const root = document.getElementById("lab-root");
const state = M.createState();
const instances = {};

// UI-only view state (never part of the challenge state; changes nothing there)
let walkIndex = 0;
let hintShown = false;
let selectedLayout = null; // layout device id selected for binding (UI only)
let notice = null; // transient board hint text (UI only)
let suppressClick = false; // drag-end guard: swallow exactly the one click that follows a drag
let drag = null; // { id, pointerId, x0, y0, moved, lineEl }
let tour = null; // spotlight tour (Lab UX v2) — pure UI, never touches the model
let hint = null; // contextual action-hint host (#context-hint) — pure UI
let guide = null; // Step 1 guided walkthrough (Lab UX v2 item 11) — pure UI, never touches the model

// ---------------- theme ----------------

function applyTheme(t) {
  document.documentElement.dataset.theme = t;
  try {
    localStorage.setItem("site-theme", t);
  } catch (e) {
    /* private mode */
  }
  const btn = document.getElementById("theme-toggle");
  if (btn) btn.textContent = t === "dark" ? "☀" : "☾";
}

function initTheme() {
  let t = "light";
  try {
    t = localStorage.getItem("site-theme") || "light";
  } catch (e) {
    /* ignore */
  }
  applyTheme(t === "dark" ? "dark" : "light");
}

// ---------------- static skeleton (built once; render() only fills dynamic regions) ----------------

function buildSkeleton() {
  root.innerHTML = `
  <header class="lab-header">
    <div class="head-text">
      <p class="eyebrow">${escHtml(S.eyebrow)}</p>
      <h1>${escHtml(S.title)}</h1>
      <p class="lead">${escHtml(S.lead)}</p>
      <p class="bridge">${escHtml(S.bridge)}</p>
    </div>
    <div class="head-actions">
      <button type="button" class="btn" id="tour-redo" aria-label="${escHtml(S.tour.label)}">${escHtml(S.tour.redo)}</button>
      <button type="button" class="btn" id="theme-toggle" data-action="theme" aria-label="${escHtml(S.actions.theme)}">☾</button>
    </div>
  </header>
  <main class="lab-main">
    <section>
      <div class="card" id="challenge-card">
        <div class="card-head"><h2>${escHtml(S.steps.label)}</h2><span class="tag" id="chal-progress"></span></div>
        <div class="step-bar" id="step-bar" role="group" aria-label="${escHtml(S.steps.label)}"></div>
        <p class="progress-line" id="progress-line"></p>
        <div class="goal-line" id="goal-line"></div>
        <div class="btn-row guide-row" id="guide-row" hidden>
          <button type="button" class="btn" id="guide-me">${escHtml(S.guide.guideMe)}</button>
          <button type="button" class="btn" id="guide-redo" hidden>${escHtml(S.guide.redo)}</button>
        </div>
        <div id="status-wrap"><span id="lab-status"></span></div>
        <div class="btn-row">
          <button type="button" class="btn primary" id="btn-run" data-action="run">${escHtml(S.actions.run)}</button>
          <button type="button" class="btn" id="btn-reset" data-action="reset">${escHtml(S.actions.reset)}</button>
          <button type="button" class="btn" id="btn-hint" data-action="hint">${escHtml(S.actions.hint)}</button>
          <button type="button" class="btn" id="btn-sandbox" data-action="sandbox">${escHtml(S.actions.sandbox)}</button>
        </div>
        <div id="context-hint" role="status" hidden></div>
        <div class="sandbox-panel" id="sandbox-panel" hidden>
          <h2>${escHtml(S.sandbox.title)}</h2>
          <div class="row">
            <label for="preset-select">${escHtml(S.sandbox.presetLabel)}</label>
            <select id="preset-select">
              ${INSTANCE_IDS.map((id) => `<option value="${id}">${escHtml(S.sandbox.instances[id] || id)}</option>`).join("")}
            </select>
            <button type="button" class="btn" id="btn-preset" data-action="preset">${escHtml(S.sandbox.presetGo)}</button>
            <button type="button" class="btn" id="btn-reveal" data-action="reveal">${escHtml(S.sandbox.reveal)}</button>
          </div>
          <p class="sandbox-note">${escHtml(S.sandbox.note)}</p>
        </div>
        <div class="reveal-panel" id="reveal-panel" hidden></div>
      </div>

      <div class="card" id="board-card">
        <div class="card-head"><h2>${escHtml(S.board.title)}</h2></div>
        <div class="match-counters" id="match-counters">
          <div class="counter" id="counter-matched-box"><span class="counter-label">${escHtml(S.board.matched)}</span><span class="counter-value" id="counter-matched">–</span></div>
          <div class="counter" id="counter-mismatches-box"><span class="counter-label">${escHtml(S.board.mismatches)}</span><span class="counter-value" id="counter-mismatches">–</span></div>
        </div>
        <div class="match-board" id="match-board">
          <svg class="board-arrows" id="board-arrows" aria-hidden="true" focusable="false"></svg>
          <div class="board-overlay" id="board-overlay" aria-hidden="true"></div>
          <div class="match-col" id="col-schematic"><h3>${escHtml(S.columns.schematic)}</h3><div class="col-cards" id="devices-schematic"></div></div>
          <div class="board-gutter" aria-hidden="true"></div>
          <div class="match-col" id="col-layout"><h3>${escHtml(S.columns.layout)}</h3><div class="col-cards" id="devices-layout"></div></div>
        </div>
        <p class="board-hint" id="board-hint"></p>
      </div>

      <div class="card" id="binding-card">
        <div class="card-head"><h2>${escHtml(S.binding.title)}</h2></div>
        <div class="pair-chips" id="binding-rows"></div>
        <div class="pair-editor">
          <label>${escHtml(S.pairEditor.layoutLabel)}<input type="text" id="pair-layout" autocomplete="off" spellcheck="false"></label>
          <label>${escHtml(S.pairEditor.schematicLabel)}<input type="text" id="pair-schematic" autocomplete="off" spellcheck="false"></label>
          <button type="button" class="btn" id="btn-setpair" data-action="setpair">${escHtml(S.pairEditor.set)}</button>
        </div>
        <p class="pair-note">${escHtml(S.pairEditor.note)}</p>
      </div>
    </section>

    <aside>
      <div class="card" id="metrics-card">
        <div class="card-head"><h2>${escHtml(S.verdicts.title)}</h2></div>
        <div class="metrics-body" id="metrics-body"></div>
      </div>
      <div class="card widget" id="widget-rules">
        <div class="card-head"><h2>${escHtml(S.ruleDeck.title)}</h2></div>
        <div class="widget-body" id="rules-body"></div>
      </div>
      <div class="widgets">
        <div class="card widget" id="widget-walk">
          <div class="card-head"><h2>${escHtml(S.widgets.walk.title)}</h2></div>
          <div class="widget-body">
            <p class="walk-line" id="walk-line"></p>
            <div class="btn-row">
              <button type="button" class="btn" id="walk-prev" data-walk="prev">${escHtml(S.widgets.walk.prev)}</button>
              <button type="button" class="btn" id="walk-next" data-walk="next">${escHtml(S.widgets.walk.next)}</button>
              <button type="button" class="btn" id="walk-replay" data-walk="replay">${escHtml(S.widgets.walk.replay)}</button>
            </div>
          </div>
        </div>
        <div class="card widget" id="widget-trace">
          <div class="card-head"><h2>${escHtml(S.widgets.trace.title)}</h2></div>
          <div class="widget-body" id="trace-body"></div>
        </div>
      </div>
    </aside>
  </main>
  <footer class="foot">
    <p>${escHtml(S.footer.scopeNote)}</p>
    <p class="handoff"><strong>${escHtml(S.footer.handoffLabel)}:</strong> ${escHtml(S.handoff)}</p>
  </footer>`;
}

// ---------------- pure views of the model (never mutate state) ----------------

function activeChallenge() {
  return M.CHALLENGES.find((c) => c.id === state.challengeId) || null;
}

function deviceById(side, id) {
  const devs = state.data && state.data[side] ? state.data[side].devices : [];
  return (devs || []).find((d) => d.id === id) || null;
}

/** The per-pair verdict trace of the CURRENT build (live pure view; clean error on dangling). */
function currentTrace() {
  if (!state.data) return { steps: [], count: 0, mismatchCount: 0, error: null };
  try {
    const t = M.widgetTrace(state.data);
    return { steps: t.steps, count: t.count, mismatchCount: t.mismatchCount, error: null };
  } catch (e) {
    if (e instanceof M.ValueError) return { steps: [], count: 0, mismatchCount: 0, error: e.message };
    throw e;
  }
}

/** Binding table + which existing cards sit in a dangling (unresolvable) pair. */
function bindInfo() {
  const out = { bind: {}, errCards: new Set() };
  if (!state.data || !state.data.binding) return out;
  out.bind = state.data.binding.devices || {};
  for (const lid of Object.keys(out.bind)) {
    const sid = out.bind[lid];
    const lOk = !!deviceById("layout", lid);
    const sOk = !!deviceById("schematic", sid);
    if (!lOk && sOk) out.errCards.add("schematic:" + sid);
    if (lOk && !sOk) out.errCards.add("layout:" + lid);
  }
  return out;
}

/** R6 live check: every device carries the exact wire keys {id, type, pins}. */
function wireKeysOk(data) {
  if (!data) return true;
  for (const side of ["schematic", "layout"]) {
    for (const d of (data[side] && data[side].devices) || []) {
      if (
        typeof d.id !== "string" || typeof d.type !== "string" ||
        !d.pins || typeof d.pins !== "object" || Array.isArray(d.pins)
      ) return false;
    }
  }
  return true;
}

// ---------------- render (dynamic regions only) ----------------

function renderSteps() {
  const bar = document.getElementById("step-bar");
  const total = M.CHALLENGES.length;
  const cleared = Object.keys(state.cleared).length;
  bar.innerHTML = M.CHALLENGES.map((ch, i) => {
    const t = S.challenges[ch.id];
    const cur = state.challengeId === ch.id;
    const done = state.cleared[ch.id] ? ` <span class="done">✓</span>` : "";
    return `<button type="button" class="step-btn" data-step="${ch.id}" aria-current="${cur}" title="${escHtml(fill(S.steps.stepLabel, { k: i + 1, title: t.title }))}">${i + 1}. ${escHtml(t.title)}${done}</button>`;
  }).join("");
  document.getElementById("chal-progress").textContent = fill(S.steps.progress, { n: cleared, total });
  document.getElementById("progress-line").textContent = fill(S.steps.progress, { n: cleared, total });
}

function renderGoal() {
  const el = document.getElementById("goal-line");
  const ch = activeChallenge();
  if (!ch) {
    el.innerHTML = `<p class="goal-text">${escHtml(S.idlePrompt)}</p>`;
    return;
  }
  const t = S.challenges[ch.id];
  const level = S.levels[ch.level] || ch.level;
  el.innerHTML =
    `<p class="goal-text"><span class="tag">${escHtml(level)}</span> <strong>${escHtml(S.goal.challenge)}:</strong> ${escHtml(t.title)}</p>` +
    `<p class="goal-text">${escHtml(t.goal)}</p>` +
    (hintShown ? `<p class="hint-line"><strong>${escHtml(S.goal.hintLabel)}:</strong> ${escHtml(t.hint)}</p>` : "");
}

function renderStatus() {
  const el = document.getElementById("lab-status");
  const ch = activeChallenge();
  let cls = "idle";
  let text = S.status.idle;
  if (!ch) {
    text = S.status.noChallenge;
  } else if (state.status === "pass") {
    cls = "pass";
    text = S.status.pass;
  } else if (state.status === "fail") {
    cls = "fail";
    text = S.status.fail;
  } else if (state.status === "sandbox") {
    cls = "sandbox";
    text = S.status.sandbox;
  }
  el.className = cls === "idle" ? "" : cls;
  el.textContent = text;
  const runBtn = document.getElementById("btn-run");
  runBtn.disabled = !ch;
  const sbBtn = document.getElementById("btn-sandbox");
  sbBtn.textContent = state.sandbox ? S.actions.exitSandbox : S.actions.sandbox;
  sbBtn.classList.toggle("sel", state.sandbox);
  document.getElementById("sandbox-panel").hidden = !state.sandbox;
}

function renderBoard() {
  const info = bindInfo();
  const boundSch = new Set(Object.values(info.bind));
  for (const side of ["schematic", "layout"]) {
    const host = document.getElementById(`devices-${side}`);
    const devs = state.data && state.data[side] ? state.data[side].devices : [];
    host.innerHTML = (devs || [])
      .map((d) => {
        const bound = side === "layout" ? d.id in info.bind : boundSch.has(d.id);
        const selected = side === "layout" && selectedLayout === d.id;
        const err = info.errCards.has(side + ":" + d.id);
        const cls = ["dev-card", bound ? "bound" : "", selected ? "selected" : "", err ? "err" : ""]
          .filter(Boolean)
          .join(" ");
        const pins =
          Object.entries(d.pins || {})
            .map(([k, v]) => `${k}→${v == null ? "null" : v}`)
            .join(" · ") || "—";
        const aria = fill(S.board.cardAria, { id: d.id, column: S.columns[side], type: d.type });
        return `<div class="${cls}" data-dev="${side}:${escHtml(d.id)}" data-side="${side}" data-id="${escHtml(d.id)}" tabindex="0" role="button" aria-pressed="${selected}" aria-label="${escHtml(aria)}">
          <div class="dev-top">
            <span class="dev-id">${escHtml(d.id)}</span>
            <button type="button" class="type-badge ${escHtml(d.type)}" data-flip="${side}:${escHtml(d.id)}" aria-label="${escHtml(fill(S.board.flipAria, { id: d.id }))}" title="${escHtml(S.typeFlipHint)}">${escHtml(d.type)}</button>
          </div>
          <div class="dev-pins">${escHtml(pins)}</div>
        </div>`;
      })
      .join("");
  }
  renderCounters();
  renderBoardHint();
}

function renderCounters() {
  const t = currentTrace();
  const mBox = document.getElementById("counter-matched-box");
  const xBox = document.getElementById("counter-mismatches-box");
  const mEl = document.getElementById("counter-matched");
  const xEl = document.getElementById("counter-mismatches");
  if (!state.data) {
    mEl.textContent = "–";
    xEl.textContent = "–";
    mBox.className = "counter";
    xBox.className = "counter";
    return;
  }
  if (t.error) {
    mEl.textContent = "–";
    xEl.textContent = "–";
    mBox.className = "counter err";
    xBox.className = "counter err";
    mBox.title = t.error;
    xBox.title = t.error;
    return;
  }
  mBox.title = "";
  xBox.title = "";
  mEl.textContent = String(t.count);
  xEl.textContent = String(t.mismatchCount);
  mBox.className = "counter" + (t.count > 0 && t.mismatchCount === 0 ? " good" : "");
  xBox.className = "counter" + (t.mismatchCount > 0 ? " bad" : "");
}

function renderBoardHint() {
  const el = document.getElementById("board-hint");
  if (notice) {
    el.className = "board-hint notice";
    el.textContent = notice;
    return;
  }
  el.className = "board-hint";
  el.textContent = selectedLayout ? fill(S.board.selectedNote, { id: selectedLayout }) : S.board.hint;
}

function renderBinding() {
  const host = document.getElementById("binding-rows");
  if (!state.data) {
    host.innerHTML = "";
    return;
  }
  const info = bindInfo();
  const ids = M.sortedCodePoints(Object.keys(info.bind));
  if (!ids.length) {
    host.innerHTML = `<p class="pair-note">${escHtml(S.binding.empty)}</p>`;
    return;
  }
  host.innerHTML = ids
    .map((lid) => {
      const sid = info.bind[lid];
      const err = info.errCards.has("layout:" + lid) || info.errCards.has("schematic:" + sid);
      return `<span class="pair-chip${err ? " err" : ""}">
        <span class="chip-pair">${escHtml(lid)} → ${escHtml(sid)}</span>
        <button type="button" class="icon-btn" data-remove="${escHtml(lid)}" aria-label="${escHtml(fill(S.binding.removeLabel, { layout: lid, schematic: sid }))}" title="${escHtml(S.binding.remove)}">×</button>
      </span>`;
    })
    .join("");
}

function renderVerdicts() {
  const host = document.getElementById("metrics-body");
  if (!state.data) {
    host.innerHTML = `<p>${escHtml(S.verdicts.empty)}</p>`;
    return;
  }
  const t = currentTrace();
  if (t.error) {
    host.innerHTML = `<p class="err">${escHtml(fill(S.verdicts.error, { msg: t.error }))}</p>`;
    return;
  }
  if (!t.steps.length) {
    host.innerHTML = `<p>${escHtml(S.verdicts.empty)}</p>`;
    return;
  }
  host.innerHTML =
    `<ul class="entry-list">` +
    t.steps
      .map((st) => {
        const verdict = st.ok ? S.verdicts.ok : S.verdicts.bad;
        const sub = st.ok
          ? ""
          : ` <span class="entry-sub">${escHtml(fill(S.verdicts.typesDiffer, { a: st.layoutType, b: st.schematicType }))}</span>`;
        return `<li class="${st.ok ? "entry-ok" : "entry-bad"}">${escHtml(
          fill(S.verdicts.entry, { layout: st.layout, schematic: st.schematic, type: st.layoutType, verdict })
        )}${sub}</li>`;
      })
      .join("") +
    `</ul>`;
}

function ruleRow(rid, name, badgeHtml) {
  return `<div class="rule-row"><span class="rule-id">${rid}</span><span class="rule-name">${escHtml(name)}</span>${badgeHtml}</div>`;
}

function renderRuleDeck() {
  const host = document.getElementById("rules-body");
  const R = S.ruleDeck;
  const b = M.ruleBadges(state.data);
  const t = currentTrace();
  const rows = [];
  // R1 — processing order (code-point sort of the bound layout ids)
  const orderTxt = b.order.length ? b.order.join(" → ") : R.r1None;
  rows.push(ruleRow("R1", R.r1, `<span class="rule${b.order.length ? " ok" : ""}" id="order-line">${escHtml(orderTxt)}</span>`));
  // R2 — type verdict (agreement over the resolvable bound pairs)
  let r2cls = "",
    r2txt = R.r2None;
  if (b.types.total > 0) {
    const k = b.types.total - b.types.agree;
    r2cls = b.types.ok ? "ok" : "bad";
    r2txt = b.types.ok ? fill(R.r2Ok, { n: b.types.total }) : fill(R.r2Bad, { k, n: b.types.total });
  }
  rows.push(ruleRow("R2", R.r2, `<span class="rule ${r2cls}" id="badge-types">${escHtml(r2txt)}</span>`));
  // R3 — partition + counters
  let r3cls = "",
    r3txt = "–";
  if (state.data && !t.error) {
    r3cls = t.mismatchCount > 0 ? "bad" : "ok";
    r3txt = fill(R.r3Val, { m: t.count, x: t.mismatchCount });
  }
  rows.push(ruleRow("R3", R.r3, `<span class="rule ${r3cls}" id="badge-counters">${escHtml(r3txt)}</span>`));
  // R4 — unbound devices ignored
  rows.push(
    ruleRow(
      "R4",
      R.r4,
      `<span class="rule ok" id="badge-unbound">${escHtml(fill(R.r4Val, { l: b.unbound.layout.length, s: b.unbound.schematic.length }))}</span>`
    )
  );
  // R5 — up-front binding validation
  const r5cls = b.binding.ok ? "ok" : "bad";
  rows.push(
    ruleRow("R5", R.r5, `<span class="rule ${r5cls}" id="badge-binding">${escHtml(b.binding.ok ? R.r5Ok : R.r5Bad)}</span>`) +
      (b.binding.ok ? "" : `<p class="rule-detail" id="badge-binding-detail">${escHtml(b.binding.detail)}</p>`)
  );
  // R6 — wire format (exact keys on every device)
  const wOk = wireKeysOk(state.data);
  rows.push(ruleRow("R6", R.r6, `<span class="rule ${wOk ? "ok" : "bad"}" id="badge-wire">${escHtml(wOk ? R.r6Ok : R.r6Bad)}</span>`));
  host.innerHTML = rows.join("");
}

function renderReveal() {
  const panel = document.getElementById("reveal-panel");
  if (!state.revealed) {
    panel.hidden = true;
    panel.innerHTML = "";
    return;
  }
  panel.hidden = false;
  const name = S.sandbox.instances[state.instanceId] || state.instanceId;
  const lines = [`<h3>${escHtml(fill(S.reveal.title, { instance: name }))}</h3>`];
  if (state.revealError) {
    lines.push(`<p class="err">${escHtml(fill(S.reveal.error, { msg: state.revealError }))}</p>`);
  } else if (state.revealResult) {
    const r = state.revealResult;
    lines.push(`<p>${escHtml(fill(S.reveal.matched, { n: r.count }))} · ${escHtml(fill(S.reveal.mismatches, { n: r.mismatchCount }))}</p>`);
    const all = [...r.matched, ...r.mismatches];
    lines.push(
      all.length
        ? `<ul class="entry-list">${all
            .map(
              (e) =>
                `<li class="${e.ok ? "entry-ok" : "entry-bad"}">${escHtml(
                  fill(S.reveal.entry, {
                    layout: e.layout,
                    schematic: e.schematic,
                    type: e.type,
                    verdict: e.ok ? S.reveal.verdictOk : S.reveal.verdictBad,
                  })
                )}</li>`
            )
            .join("")}</ul>`
        : `<p>${escHtml(S.reveal.none)}</p>`
    );
  }
  panel.innerHTML = lines.join("");
}

// ---------------- widgets (pure views of the model; they never touch the challenge state) ----------------

function renderWalk() {
  const line = document.getElementById("walk-line");
  const w = S.widgets.walk;
  const tr = currentTrace();
  const n = tr.steps.length;
  if (tr.error) {
    line.className = "walk-line err";
    line.textContent = fill(w.error, { msg: tr.error });
    return;
  }
  line.className = "walk-line";
  if (!n) {
    line.textContent = w.empty;
    return;
  }
  walkIndex = Math.max(0, Math.min(n, walkIndex));
  if (walkIndex === 0) {
    line.textContent = fill(w.step0, { n });
    return;
  }
  const st = tr.steps[walkIndex - 1];
  line.textContent = fill(w.step, {
    k: st.pair,
    n,
    layout: st.layout,
    schematic: st.schematic,
    lt: st.layoutType,
    st: st.schematicType,
    verdict: st.ok ? w.ok : w.bad,
    c: st.countAfter,
    m: st.mismatchCountAfter,
  });
}

function renderTrace() {
  const host = document.getElementById("trace-body");
  const t = S.widgets.trace;
  const tr = currentTrace();
  if (tr.error) {
    host.innerHTML = `<p class="err">${escHtml(fill(t.error, { msg: tr.error }))}</p>`;
    return;
  }
  if (!tr.steps.length) {
    host.innerHTML = `<p>${escHtml(t.empty)}</p>`;
    return;
  }
  const rows = tr.steps
    .map(
      (st) => `<tr>
        <td>${st.pair}</td>
        <td>${escHtml(st.layout)}</td>
        <td>${escHtml(st.schematic)}</td>
        <td>${escHtml(st.layoutType)}</td>
        <td>${escHtml(st.schematicType)}</td>
        <td class="${st.ok ? "ok" : "bad"}">${st.ok ? escHtml(t.ok) : escHtml(t.bad)}</td>
        <td>${st.countAfter}</td>
        <td>${st.mismatchCountAfter}</td>
      </tr>`
    )
    .join("");
  host.innerHTML = `<table class="trace-table"><thead><tr>
    <th>${escHtml(t.pair)}</th><th>${escHtml(t.layout)}</th><th>${escHtml(t.schematic)}</th>
    <th>${escHtml(t.ltype)}</th><th>${escHtml(t.stype)}</th><th>${escHtml(t.verdict)}</th>
    <th>${escHtml(t.count)}</th><th>${escHtml(t.mism)}</th>
  </tr></thead><tbody>${rows}</tbody></table>`;
}

// ---------------- board geometry: SVG arrows + verdict badges (all via getBoundingClientRect) ----------------

function cardEl(side, id) {
  const esc = String(id).replace(/["\\]/g, "\\$&");
  return root.querySelector(`[data-dev="${side}:${esc}"]`);
}

function positionBoard() {
  const board = document.getElementById("match-board");
  const svg = document.getElementById("board-arrows");
  const overlay = document.getElementById("board-overlay");
  if (!board || !svg || !overlay) return;
  const br = board.getBoundingClientRect();
  const W = Math.max(1, Math.round(br.width));
  const H = Math.max(1, Math.round(br.height));
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  while (svg.firstChild) svg.removeChild(svg.firstChild);
  overlay.innerHTML = "";
  if (!state.data) return;
  const bind = state.data.binding.devices || {};
  const t = currentTrace();
  const byLayout = {};
  for (const st of t.steps) byLayout[st.layout] = st;
  for (const lid of M.sortedCodePoints(Object.keys(bind))) {
    const sid = bind[lid];
    const lEl = cardEl("layout", lid);
    const sEl = cardEl("schematic", sid);
    if (!lEl || !sEl) continue; // dangling reference — no arrow (the chips + rule deck report it)
    const lr = lEl.getBoundingClientRect();
    const sr = sEl.getBoundingClientRect();
    // layout column sits right, schematic left: the arrow runs from the layout card's left
    // edge to the schematic card's right edge, curved through the middle gutter (lesson scene).
    const x1 = lr.left - br.left;
    const y1 = lr.top + lr.height / 2 - br.top;
    const x2 = sr.right - br.left;
    const y2 = sr.top + sr.height / 2 - br.top;
    const mx = (x1 + x2) / 2;
    const my = (y1 + y2) / 2;
    const st = byLayout[lid];
    const cls = "bind-arrow" + (st ? (st.ok ? " ok" : " bad") : "");
    const p = document.createElementNS(SVGNS, "path");
    p.setAttribute(
      "d",
      `M${x1.toFixed(1)},${y1.toFixed(1)} C${mx.toFixed(1)},${y1.toFixed(1)} ${mx.toFixed(1)},${y2.toFixed(1)} ${x2.toFixed(1)},${y2.toFixed(1)}`
    );
    p.setAttribute("class", cls);
    svg.appendChild(p);
    const h = document.createElementNS(SVGNS, "path");
    h.setAttribute("d", `M${x2.toFixed(1)},${y2.toFixed(1)} l10,-5 l0,10 z`);
    h.setAttribute("class", cls + " head");
    svg.appendChild(h);
    if (st) {
      const b = document.createElement("span");
      b.className = "verdict-badge " + (st.ok ? "ok" : "bad");
      b.style.left = `${mx.toFixed(1)}px`;
      b.style.top = `${my.toFixed(1)}px`;
      b.dataset.verdict = lid;
      b.textContent = st.ok ? S.board.verdictOk : S.board.verdictBad;
      b.title = fill(S.board.verdictAria, {
        layout: lid,
        schematic: sid,
        verdict: st.ok ? S.verdicts.ok : S.verdicts.bad,
      });
      overlay.appendChild(b);
    }
  }
}

// ---------------- render ----------------

/** Step 1 Guided Walkthrough entry points (Lab UX v2 item 11): the "Guide me (Step 1)"
 *  button shows only while Step 1 is the active challenge; the persistent "Redo without
 *  guide" button additionally requires the guide to have been finished. Both are hidden
 *  under the audit kill-switch (localStorage["spotlight-tour-disabled"]="1") so layout /
 *  nav / contrast audit scripts never see them. Pure UI — visibility only. */
function renderGuideRow() {
  const row = document.getElementById("guide-row");
  if (!row) return;
  const step1 = M.CHALLENGES[0];
  const active = !!step1 && state.challengeId === step1.id;
  const killed = isWalkthroughKilled();
  row.hidden = !active || killed;
  const me = document.getElementById("guide-me");
  const redo = document.getElementById("guide-redo");
  if (me) me.hidden = !active || killed;
  if (redo) redo.hidden = !(active && !killed && guide && guide.isDone());
}

function render() {
  renderSteps();
  renderGoal();
  renderStatus();
  renderGuideRow();
  renderBoard();
  renderBinding();
  renderVerdicts();
  renderRuleDeck();
  renderReveal();
  renderWalk();
  renderTrace();
  positionBoard();
}

// ---------------- direct manipulation: click / keyboard / drag ----------------

function activateCard(side, id) {
  if (!state.data) return;
  notice = null;
  if (side === "layout") {
    selectedLayout = selectedLayout === id ? null : id;
    render();
    return;
  }
  // schematic card
  if (selectedLayout) {
    const cur = state.data.binding.devices[selectedLayout];
    const edited = cur === id ? M.removePair(state, selectedLayout) : M.setPair(state, selectedLayout, id);
    selectedLayout = null;
    render();
    if (edited) afterEdit();
    return;
  }
  const bind = state.data.binding.devices;
  const partner = Object.keys(bind).find((k) => bind[k] === id);
  if (partner) {
    selectedLayout = partner; // clicking a bound schematic card selects its layout partner
    render();
  } else {
    notice = S.board.noticePickLayout;
    render();
  }
}

function splitDev(s) {
  const i = String(s).indexOf(":");
  return i < 0 ? [String(s), ""] : [String(s).slice(0, i), String(s).slice(i + 1)];
}

function onPointerDown(ev) {
  suppressClick = false; // a new press starts a new gesture (also clears any stale drag guard)
  if (ev.pointerType === "mouse" && ev.button !== 0) return;
  const t = ev.target;
  const card = t && t.closest ? t.closest("[data-dev]") : null;
  if (!card || (t.closest && t.closest("button"))) return;
  if (card.dataset.side !== "layout") return; // drag surface = layout cards
  drag = { id: card.dataset.id, pointerId: ev.pointerId, x0: ev.clientX, y0: ev.clientY, moved: false, lineEl: null };
  window.addEventListener("pointermove", onPointerMove);
  window.addEventListener("pointerup", onPointerUp);
  window.addEventListener("pointercancel", onPointerCancel);
}

function onPointerMove(ev) {
  if (!drag || ev.pointerId !== drag.pointerId) return;
  const dx = ev.clientX - drag.x0;
  const dy = ev.clientY - drag.y0;
  if (!drag.moved && Math.hypot(dx, dy) < DRAG_THRESHOLD) return; // sub-threshold press = tap
  drag.moved = true;
  drawDragLine(ev.clientX, ev.clientY);
}

function drawDragLine(cx, cy) {
  const board = document.getElementById("match-board");
  const svg = document.getElementById("board-arrows");
  const card = cardEl("layout", drag.id);
  if (!board || !svg || !card) return;
  const br = board.getBoundingClientRect();
  const cr = card.getBoundingClientRect();
  const x1 = cr.left - br.left;
  const y1 = cr.top + cr.height / 2 - br.top;
  const x2 = cx - br.left;
  const y2 = cy - br.top;
  const mx = (x1 + x2) / 2;
  const d = `M${x1.toFixed(1)},${y1.toFixed(1)} C${mx.toFixed(1)},${y1.toFixed(1)} ${mx.toFixed(1)},${y2.toFixed(1)} ${x2.toFixed(1)},${y2.toFixed(1)}`;
  if (!drag.lineEl) {
    drag.lineEl = document.createElementNS(SVGNS, "path");
    drag.lineEl.setAttribute("class", "bind-arrow dragging");
    svg.appendChild(drag.lineEl);
  }
  drag.lineEl.setAttribute("d", d);
}

function schematicCardAt(cx, cy) {
  const els = root.querySelectorAll('[data-side="schematic"]');
  for (const el of els) {
    const r = el.getBoundingClientRect();
    if (cx >= r.left - 6 && cx <= r.right + 6 && cy >= r.top - 6 && cy <= r.bottom + 6) return el;
  }
  return null;
}

function endDragListeners() {
  window.removeEventListener("pointermove", onPointerMove);
  window.removeEventListener("pointerup", onPointerUp);
  window.removeEventListener("pointercancel", onPointerCancel);
}

function onPointerUp(ev) {
  if (!drag || ev.pointerId !== drag.pointerId) return;
  const d = drag;
  endDragListeners();
  drag = null;
  if (!d.moved) return; // a tap — the click event handles selection
  suppressClick = true; // swallow exactly the one click that follows this drag
  const target = schematicCardAt(ev.clientX, ev.clientY);
  if (target && state.data) {
    const lid = d.id;
    const sid = target.dataset.id;
    const cur = state.data.binding.devices[lid];
    const edited = cur === sid ? M.removePair(state, lid) : M.setPair(state, lid, sid);
    selectedLayout = null;
    notice = null;
    render();
    if (edited) afterEdit();
  } else {
    positionBoard(); // drop the temporary drag line
  }
}

function onPointerCancel(ev) {
  if (!drag || ev.pointerId !== drag.pointerId) return;
  endDragListeners();
  drag = null;
  positionBoard();
}

// ---------------- events (delegation; the skeleton is never rebuilt) ----------------

root.addEventListener("click", (ev) => {
  if (suppressClick) {
    suppressClick = false;
    return;
  }
  const t = ev.target;
  const stepBtn = t.closest("[data-step]");
  if (stepBtn) {
    const ch = M.CHALLENGES.find((c) => c.id === stepBtn.dataset.step);
    if (ch) {
      M.loadChallenge(state, ch, instances);
      walkIndex = 0;
      hintShown = false;
      selectedLayout = null;
      notice = null;
      render();
      clearHint();
    }
    return;
  }
  const flipBtn = t.closest("[data-flip]");
  if (flipBtn) {
    const [side, id] = splitDev(flipBtn.dataset.flip);
    const flipped = M.flipType(state, side, id);
    notice = null;
    render();
    if (flipped) afterEdit();
    return;
  }
  const removeBtn = t.closest("[data-remove]");
  if (removeBtn) {
    const removed = M.removePair(state, removeBtn.dataset.remove);
    notice = null;
    render();
    if (removed) afterEdit();
    return;
  }
  const card = t.closest("[data-dev]");
  if (card && !t.closest("button")) {
    activateCard(card.dataset.side, card.dataset.id);
    return;
  }
  const walkBtn = t.closest("[data-walk]");
  if (walkBtn) {
    const tr = currentTrace();
    const n = tr.steps.length;
    if (walkBtn.dataset.walk === "prev") walkIndex = Math.max(0, walkIndex - 1);
    else if (walkBtn.dataset.walk === "next") walkIndex = Math.min(n, walkIndex + 1);
    else walkIndex = 0;
    if (walkBtn.dataset.walk === "replay") {
      walkIndex = 0;
      render();
      let k = 0;
      const timer = setInterval(() => {
        k += 1;
        walkIndex = Math.min(n, k);
        renderWalk();
        if (k >= n) clearInterval(timer);
      }, 700);
      return;
    }
    renderWalk();
    return;
  }
  const action = t.closest("[data-action]");
  if (!action) return;
  switch (action.dataset.action) {
    case "run":
      selectedLayout = null;
      notice = null;
      M.runMatch(state);
      render();
      afterRun();
      break;
    case "reset":
      M.resetState(state, instances);
      walkIndex = 0;
      hintShown = false;
      selectedLayout = null;
      notice = null;
      render();
      clearHint();
      break;
    case "hint":
      hintShown = !hintShown;
      render();
      break;
    case "sandbox":
      M.setSandbox(state, !state.sandbox, instances);
      walkIndex = 0;
      selectedLayout = null;
      notice = null;
      render();
      clearHint();
      break;
    case "preset": {
      const sel = document.getElementById("preset-select");
      M.loadPreset(state, sel.value, instances);
      walkIndex = 0;
      selectedLayout = null;
      notice = null;
      render();
      clearHint();
      break;
    }
    case "reveal":
      M.applyReveal(state, instances);
      selectedLayout = null;
      notice = null;
      render();
      clearHint();
      break;
    case "setpair": {
      const l = document.getElementById("pair-layout").value;
      const s = document.getElementById("pair-schematic").value;
      const set = M.setPair(state, l, s);
      if (set) {
        document.getElementById("pair-layout").value = "";
        document.getElementById("pair-schematic").value = "";
      }
      notice = null;
      render();
      if (set) afterEdit();
      else showHint("setpairBlocked", "info"); // blocked action: why + how to continue
      break;
    }
    case "theme": {
      const cur = document.documentElement.dataset.theme === "dark" ? "dark" : "light";
      applyTheme(cur === "dark" ? "light" : "dark");
      break;
    }
    default:
      break;
  }
});

root.addEventListener("keydown", (ev) => {
  if (ev.key !== "Enter" && ev.key !== " " && ev.key !== "Spacebar") return;
  const t = ev.target;
  const card = t && t.closest ? t.closest("[data-dev]") : null;
  if (!card || (t.closest && t.closest("button"))) return; // buttons keep their native behavior
  ev.preventDefault();
  activateCard(card.dataset.side, card.dataset.id);
});

root.addEventListener("pointerdown", onPointerDown);

// ---------------- spotlight tour + contextual hints (Lab UX v2) ----------------
// PURE UI ONLY: the tour and the hints never call a model mutation, never set the
// anti-gaming userActed flag and never change check/status semantics — every existing
// test expectation keeps passing. Tour clicks are stopPropagation()ed inside
// spotlight-tour.js and the overlay is attached to document.body (not #board-card).

/** The 6 numbered tour steps; targets are the lab's existing DOM ids (a step may
 *  highlight several — the ring surrounds their union). {run} is filled with the
 *  ACTIVE language's actions.run so no template carries another language's label. */
function tourSteps() {
  const T = S.tour.steps;
  const body = (i) => fill(T[i].body, { run: S.actions.run });
  return [
    { target: "#step-bar", title: T[0].title, body: body(0) },
    { target: ["#devices-schematic", "#devices-layout"], title: T[1].title, body: body(1) },
    { target: ["#binding-card", "#board-arrows"], title: T[2].title, body: body(2) },
    { target: "#btn-run", title: T[3].title, body: body(3) },
    { target: ["#metrics-card", "#widget-rules"], title: T[4].title, body: body(4) },
    {
      target: ["#btn-reset", "#btn-hint", "#btn-sandbox"],
      title: T[5].title,
      body: body(5),
      // Lab UX v2 item 11: optional CTA on the last tour card into the Step 1 walkthrough.
      cta: {
        label: S.guide.tourCta,
        action: () => {
          tour.skip(); // persist tour-done + close, then hand over to the guide
          guide.start(0); // no-op under the audit kill-switch (module guard)
        },
      },
    },
  ];
}

/** The Step 1 Guided Walkthrough steps (Lab UX v2 item 11): Problem 1's complete
 *  resolution guide — goal → inspect the starter cards & bindings → run the match
 *  yourself → read the verdict & the R1–R6 rules → why it passes → redo unassisted.
 *  Targets are the lab's existing DOM ids; {run} is filled with the ACTIVE language's
 *  actions.run. PURE UI: the guide never calls a model mutation and never sets the
 *  anti-gaming userActed flag — stepping through it can never auto-pass Step 1. */
function guideSteps() {
  const G = S.guide.steps;
  const body = (i) => fill(G[i].body, { run: S.actions.run });
  return [
    { target: "#goal-line", title: G[0].title, body: body(0) },
    { target: "#devices-schematic", title: G[1].title, body: body(1) },
    { target: "#devices-layout", title: G[2].title, body: body(2) },
    { target: "#binding-card", title: G[3].title, body: body(3) },
    { target: "#btn-run", title: G[4].title, body: body(4) },
    { target: "#metrics-card", title: G[5].title, body: body(5) },
  ];
}

/** "Redo without guide" (Lab UX v2 item 11): reset Step 1 to its untouched starter
 *  board and clear its solved badge so the learner can solve Problem 1 completely
 *  unassisted. loadChallenge/resetState never set userActed, and `cleared` is progress
 *  display only (never read by the checks) — the redo itself cannot pass anything. */
function redoStep1WithoutGuide() {
  const ch = M.CHALLENGES[0];
  if (!ch) return;
  if (state.challengeId === ch.id) M.resetState(state, instances);
  else M.loadChallenge(state, ch, instances);
  delete state.cleared[ch.id];
  walkIndex = 0;
  hintShown = false;
  selectedLayout = null;
  notice = null;
  render();
  clearHint();
}

function showHint(key, kind, map) {
  if (hint) hint.show(fill(S.hint[key], map || {}), kind);
}

function clearHint() {
  if (hint) hint.clear();
}

/** After a meaningful board edit (type flip / binding change): a subtle nudge to run
 *  the match — unless the build now dangles (R5), which explains why + how to continue. */
function afterEdit() {
  const badges = state.data ? M.ruleBadges(state.data) : null;
  if (badges && !badges.binding.ok) showHint("dangling", "warn");
  else showHint("nudge", "info", { run: S.actions.run });
}

/** After Run match: diagnostic direction on a fail (what the build did vs what the
 *  step requires, without giving the answer away), advance prompt on a clear. */
function afterRun() {
  if (state.sandbox) {
    clearHint(); // sandbox runs never evaluate a challenge — no verdict hint
    return;
  }
  if (state.status === "pass") {
    const idx = M.CHALLENGES.findIndex((c) => c.id === state.challengeId);
    const last = idx < 0 || idx === M.CHALLENGES.length - 1;
    showHint(last ? "stepClearLast" : "stepClear", "ok", {
      n: Object.keys(state.cleared).length,
      total: M.CHALLENGES.length,
    });
  } else if (state.status === "fail") {
    if (state.runError) {
      showHint("runError", "warn", { msg: state.runError });
    } else {
      const m = state.runResult ? state.runResult.count : 0;
      const x = state.runResult ? state.runResult.mismatchCount : 0;
      showHint(state.edited ? "runFail" : "runNoEdit", "warn", { m, x });
    }
  }
}

// ---------------- boot ----------------

async function boot() {
  initTheme();
  buildSkeleton();
  // Lab UX v2: contextual-hint host + spotlight tour. Both are pure UI — the tour opens
  // ON TOP of the auto-loaded step-1 board (never instead of it) and never calls the model.
  hint = createContextHint(document.getElementById("context-hint"));
  tour = createSpotlightTour({
    storageKey: "lab07-tour-done",
    steps: tourSteps(),
    strings: {
      label: S.tour.label,
      skip: S.tour.skip,
      back: S.tour.back,
      next: S.tour.next,
      done: S.tour.done,
      counter: (i, n) => fill(S.tour.counter, { i, n }),
    },
  });
  document.getElementById("tour-redo").addEventListener("click", (ev) => {
    ev.stopPropagation(); // a tour click never reaches the lab handlers
    tour.start(0);
  });
  // Lab UX v2 item 11: Step 1 Guided Walkthrough — pure UI, same anti-gaming story as
  // the tour (never a model mutation, never userActed). The entry buttons live in the
  // challenge card (#guide-row, visibility handled by renderGuideRow); the module hosts
  // the overlay and owns the guide-done persistence. Created BEFORE the first render so
  // renderGuideRow can read guide.isDone().
  guide = createStepWalkthrough({
    storageKey: "lab07-guide-done",
    steps: guideSteps(),
    strings: {
      label: S.guide.label,
      skip: S.guide.skip,
      back: S.guide.back,
      next: S.guide.next,
      done: S.guide.done,
      redo: S.guide.redo,
      counter: (i, n) => fill(S.guide.counter, { i, n }),
    },
    onRedo: redoStep1WithoutGuide,
    onFinish: () => renderGuideRow(),
    onClose: () => renderGuideRow(),
  });
  document.getElementById("guide-me").addEventListener("click", (ev) => {
    ev.stopPropagation(); // a guide click never reaches the lab handlers
    guide.start(0);
  });
  document.getElementById("guide-redo").addEventListener("click", (ev) => {
    ev.stopPropagation();
    guide.redoWithoutGuide();
  });
  await Promise.all(
    INSTANCE_IDS.map(async (id) => {
      const resp = await fetch(`instances/${id}.json`);
      if (!resp.ok) throw new Error(`failed to load instances/${id}.json: ${resp.status}`);
      instances[id] = await resp.json();
    })
  );
  // UX v2: step 1 auto-loads on page load — the board is populated and playable immediately.
  // loadChallenge never sets userActed, so the load shows 0/N cleared and the step-1 check
  // stays behind its gate: a real learner action (Run match / an edit) is required to pass.
  if (M.CHALLENGES.length) M.loadChallenge(state, M.CHALLENGES[0], instances);
  render();
  // First-visit auto-launch, AFTER the first render: the tour opens on top of the
  // populated board. Skip/Done/Esc persist localStorage["lab07-tour-done"]="done" and
  // a reload does not re-open; localStorage["spotlight-tour-disabled"]="1" is the audit
  // kill-switch. __labReady is set after this so tests see the tour already open.
  tour.maybeAutoLaunch();
  // keep the SVG arrows + badges glued to the cards on resize / reflow / font load
  window.addEventListener("resize", positionBoard);
  if (window.ResizeObserver) new ResizeObserver(() => positionBoard()).observe(document.getElementById("match-board"));
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => positionBoard());
  // Debug handle for the automated tests (read-only view of the state).
  window.__lab = {
    state: () => JSON.parse(JSON.stringify(state)),
    model: M,
    strings: S,
    lang,
    challengeIds: M.CHALLENGE_IDS,
    instanceIds: INSTANCE_IDS,
    instances: () => JSON.parse(JSON.stringify(instances)),
    tour: {
      isOpen: () => tour.isOpen(),
      current: () => tour.current(),
    },
    guide: {
      isOpen: () => guide.isOpen(),
      current: () => guide.current(),
      isDone: () => guide.isDone(),
    },
    ui: {
      get walkIndex() {
        return walkIndex;
      },
      get hintShown() {
        return hintShown;
      },
      get selectedLayout() {
        return selectedLayout;
      },
    },
  };
  window.__labReady = true;
}

boot().catch((err) => {
  root.innerHTML = `<p class="err">${escHtml(String(err && err.message ? err.message : err))}</p>`;
  window.__labReady = true;
  window.__labError = String(err && err.message ? err.message : err);
});
