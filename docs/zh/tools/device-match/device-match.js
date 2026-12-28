/**
 * device-match.js — UI for the Lab 07 "Device match" browser lab.
 * This file only renders and wires events: every rule, state transition and challenge check
 * lives in the pure model device-match-lab-model.js, every label in
 * device-match-strings.js. The lab is fully self-contained under platform/tools/device-match/
 * (Gate 0 section 1): it imports nothing from platform/assets/ and inherits no shared action
 * bar, so no Lab 02-06 or Lab 08/09 widget can leak into Lab 07.
 *
 * Interaction shell (Interactive Lab UX v2, adapted to a graph-matching lab — there is no
 * spatial canvas to drag): a clickable step bar (one step per challenge; a step click loads
 * the starter only, it never runs the task), ONE primary action (Run match = run the pipeline
 * AND evaluate the active challenge), Reset and Hint, and a Sandbox toggle that tucks the
 * presets dropdown and the Study reveal away. The pedagogy widgets (pair-verdict walk,
 * verdict trace table, live rule checklist) are pure views of the model below the fold.
 *
 * Language: ?lang=fr / ?lang=zh query param or <html data-lang>; default en.
 * Theme: #theme-toggle writes localStorage["site-theme"] and flips <html data-theme>.
 */

import * as M from "./device-match-lab-model.js";
import { STRINGS, DEFAULT_LANG } from "./device-match-strings.js";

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

const root = document.getElementById("lab-root");
const state = M.createState();
const instances = {};

// UI-only view state (never part of the challenge state; changes nothing there)
let walkIndex = 0;
let hintShown = false;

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
    <button type="button" class="btn" id="theme-toggle" data-action="theme" aria-label="${escHtml(S.actions.theme)}">☾</button>
  </header>
  <main class="lab-main">
    <section>
      <div class="card" id="challenge-card">
        <div class="card-head"><h2>${escHtml(S.steps.label)}</h2><span class="tag" id="chal-progress"></span></div>
        <div class="step-bar" id="step-bar" role="group" aria-label="${escHtml(S.steps.label)}"></div>
        <p class="progress-line" id="progress-line"></p>
        <div class="goal-line" id="goal-line"></div>
        <div id="status-wrap"><span id="lab-status"></span></div>
        <div class="btn-row">
          <button type="button" class="btn primary" id="btn-run" data-action="run">${escHtml(S.actions.run)}</button>
          <button type="button" class="btn" id="btn-reset" data-action="reset">${escHtml(S.actions.reset)}</button>
          <button type="button" class="btn" id="btn-hint" data-action="hint">${escHtml(S.actions.hint)}</button>
          <button type="button" class="btn" id="btn-sandbox" data-action="sandbox">${escHtml(S.actions.sandbox)}</button>
        </div>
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
        <div class="columns">
          <div class="col" id="col-schematic"><h3>${escHtml(S.columns.schematic)}</h3><div id="devices-schematic"></div></div>
          <div class="col" id="col-layout"><h3>${escHtml(S.columns.layout)}</h3><div id="devices-layout"></div></div>
        </div>
        <p class="flip-hint">${escHtml(S.typeFlipHint)}</p>
      </div>

      <div class="card" id="binding-card">
        <div class="card-head"><h2>${escHtml(S.binding.title)}</h2></div>
        <div id="binding-rows"></div>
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
        <div class="card-head"><h2>${escHtml(S.metrics.title)}</h2></div>
        <div class="metrics-body" id="metrics-body"></div>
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
        <div class="card widget" id="widget-rules">
          <div class="card-head"><h2>${escHtml(S.widgets.rules.title)}</h2></div>
          <div class="widget-body" id="rules-body"></div>
        </div>
      </div>
    </aside>
  </main>
  <footer class="foot">
    <p>${escHtml(S.footer.scopeNote)}</p>
    <p class="handoff"><strong>${escHtml(S.footer.handoffLabel)}:</strong> ${escHtml(S.handoff)}</p>
  </footer>`;
}

// ---------------- render (dynamic regions only) ----------------

function activeChallenge() {
  return M.CHALLENGES.find((c) => c.id === state.challengeId) || null;
}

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

function renderDevices() {
  for (const side of ["schematic", "layout"]) {
    const host = document.getElementById(`devices-${side}`);
    const devs = state.data ? state.data[side].devices : [];
    host.innerHTML = devs
      .map((d) => {
        const pins = Object.entries(d.pins || {})
          .map(([k, v]) => `${k}:${v == null ? "null" : v}`)
          .join(" ") || "—";
        return `<div class="dev-card" data-dev="${side}:${escHtml(d.id)}">
          <div class="dev-top">
            <span class="dev-id">${escHtml(d.id)}</span>
            <button type="button" class="type-badge ${escHtml(d.type)}" data-flip="${side}:${escHtml(d.id)}" title="${escHtml(S.typeFlipHint)}">${escHtml(d.type)}</button>
          </div>
          <div class="dev-pins">${escHtml(S.cardPins)}: ${escHtml(pins)}</div>
        </div>`;
      })
      .join("");
  }
}

function renderBinding() {
  const host = document.getElementById("binding-rows");
  if (!state.data) {
    host.innerHTML = "";
    return;
  }
  const bind = state.data.binding.devices;
  const ids = M.sortedCodePoints(Object.keys(bind));
  if (!ids.length) {
    host.innerHTML = `<p class="pair-note">${escHtml(S.binding.empty)}</p>`;
    return;
  }
  const rows = ids
    .map(
      (lid) => `<tr>
        <td>${escHtml(lid)}</td>
        <td>→</td>
        <td>${escHtml(bind[lid])}</td>
        <td><button type="button" class="icon-btn" data-remove="${escHtml(lid)}" aria-label="${escHtml(fill(S.binding.removeLabel, { layout: lid, schematic: bind[lid] }))}" title="${escHtml(S.binding.remove)}">×</button></td>
      </tr>`
    )
    .join("");
  host.innerHTML = `<table class="binding-table"><thead><tr><th>${escHtml(S.binding.layoutCol)}</th><th></th><th>${escHtml(S.binding.schematicCol)}</th><th></th></tr></thead><tbody>${rows}</tbody></table>`;
}

function entryLine(e) {
  return fill(S.metrics.entries, {
    layout: e.layout,
    schematic: e.schematic,
    type: e.type,
    verdict: e.ok ? S.metrics.verdictOk : S.metrics.verdictBad,
  });
}

function renderMetrics() {
  const host = document.getElementById("metrics-body");
  if (!state.data) {
    host.innerHTML = `<p>${escHtml(S.metrics.noRun)}</p>`;
    return;
  }
  const pairs = Object.keys(state.data.binding.devices).length;
  const lines = [ `<p>${escHtml(fill(S.metrics.pairs, { n: pairs }))}</p>` ];
  if (state.runError) {
    lines.push(`<p class="err">${escHtml(fill(S.metrics.error, { msg: state.runError }))}</p>`);
  } else if (state.runResult) {
    const r = state.runResult;
    lines.push(`<p>${escHtml(fill(S.metrics.matched, { n: r.count }))} · ${escHtml(fill(S.metrics.mismatches, { n: r.mismatchCount }))}</p>`);
    lines.push(`<p><strong>${escHtml(S.metrics.matchedList)}</strong></p>`);
    lines.push(r.matched.length
      ? `<ul class="entry-list">${r.matched.map((e) => `<li class="entry-ok">${escHtml(entryLine(e))}</li>`).join("")}</ul>`
      : `<p>${escHtml(S.metrics.none)}</p>`);
    lines.push(`<p><strong>${escHtml(S.metrics.mismatchList)}</strong></p>`);
    lines.push(r.mismatches.length
      ? `<ul class="entry-list">${r.mismatches.map((e) => `<li class="entry-bad">${escHtml(entryLine(e))}</li>`).join("")}</ul>`
      : `<p>${escHtml(S.metrics.none)}</p>`);
  } else {
    lines.push(`<p>${escHtml(S.metrics.noRun)}</p>`);
  }
  host.innerHTML = lines.join("");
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
    lines.push(all.length
      ? `<ul class="entry-list">${all.map((e) => `<li class="${e.ok ? "entry-ok" : "entry-bad"}">${escHtml(fill(S.reveal.entry, { layout: e.layout, schematic: e.schematic, type: e.type, verdict: e.ok ? S.reveal.verdictOk : S.reveal.verdictBad }))}</li>`).join("")}</ul>`
      : `<p>${escHtml(S.reveal.none)}</p>`);
  }
  panel.innerHTML = lines.join("");
}

// ---------------- widgets (pure views of the model; they never touch the challenge state) ----------------

function currentTrace() {
  if (!state.data) return { steps: [], count: 0, mismatchCount: 0, error: null };
  try {
    const t = M.widgetTrace(state.data);
    return { ...t, error: null };
  } catch (e) {
    if (e instanceof M.ValueError) return { steps: [], count: 0, mismatchCount: 0, error: e.message };
    throw e;
  }
}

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

function renderRules() {
  const host = document.getElementById("rules-body");
  const r = S.widgets.rules;
  const b = M.ruleBadges(state.data);
  const badges = [];
  badges.push(
    `<span class="rule ${b.binding.ok ? "ok" : "bad"}" id="badge-binding">${escHtml(r.binding)} ${b.binding.ok ? escHtml(r.bindingOk) : escHtml(r.bindingBad)}</span>`
  );
  const k = b.types.total - b.types.agree;
  badges.push(
    `<span class="rule ${b.types.ok ? "ok" : "bad"}" id="badge-types">${escHtml(r.types)} ${b.types.ok ? escHtml(fill(r.typesOk, { n: b.types.total })) : escHtml(fill(r.typesBad, { k, n: b.types.total }))}</span>`
  );
  badges.push(
    `<span class="rule ok" id="badge-unbound">${escHtml(r.unbound)} ${escHtml(fill(r.unboundVal, { l: b.unbound.layout.length, s: b.unbound.schematic.length }))}</span>`
  );
  const detail = b.binding.ok ? "" : `<p class="rule-detail" id="badge-binding-detail">${escHtml(b.binding.detail)}</p>`;
  const order = b.order.length
    ? `<p class="order-line" id="order-line">${escHtml(fill(r.order, { ids: b.order.join(" → ") }))}</p>`
    : `<p class="order-line" id="order-line">${escHtml(r.orderNone)}</p>`;
  host.innerHTML = `<div class="rule-bar">${badges.join("")}</div>${detail}${order}`;
}

function render() {
  renderSteps();
  renderGoal();
  renderStatus();
  renderDevices();
  renderBinding();
  renderMetrics();
  renderReveal();
  renderWalk();
  renderTrace();
  renderRules();
}

// ---------------- events (delegation; the skeleton is never rebuilt) ----------------

root.addEventListener("click", (ev) => {
  const stepBtn = ev.target.closest("[data-step]");
  if (stepBtn) {
    const ch = M.CHALLENGES.find((c) => c.id === stepBtn.dataset.step);
    if (ch) {
      M.loadChallenge(state, ch, instances);
      walkIndex = 0;
      hintShown = false;
      render();
    }
    return;
  }
  const flipBtn = ev.target.closest("[data-flip]");
  if (flipBtn) {
    const [side, id] = flipBtn.dataset.flip.split(":");
    M.flipType(state, side, id);
    render();
    return;
  }
  const removeBtn = ev.target.closest("[data-remove]");
  if (removeBtn) {
    M.removePair(state, removeBtn.dataset.remove);
    render();
    return;
  }
  const walkBtn = ev.target.closest("[data-walk]");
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
  const action = ev.target.closest("[data-action]");
  if (!action) return;
  switch (action.dataset.action) {
    case "run":
      M.runMatch(state);
      render();
      break;
    case "reset":
      M.resetState(state, instances);
      walkIndex = 0;
      hintShown = false;
      render();
      break;
    case "hint":
      hintShown = !hintShown;
      render();
      break;
    case "sandbox":
      M.setSandbox(state, !state.sandbox, instances);
      walkIndex = 0;
      render();
      break;
    case "preset": {
      const sel = document.getElementById("preset-select");
      M.loadPreset(state, sel.value, instances);
      walkIndex = 0;
      render();
      break;
    }
    case "reveal":
      M.applyReveal(state, instances);
      render();
      break;
    case "setpair": {
      const l = document.getElementById("pair-layout").value;
      const s = document.getElementById("pair-schematic").value;
      if (M.setPair(state, l, s)) {
        document.getElementById("pair-layout").value = "";
        document.getElementById("pair-schematic").value = "";
      }
      render();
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

// ---------------- boot ----------------

async function boot() {
  initTheme();
  buildSkeleton();
  await Promise.all(
    INSTANCE_IDS.map(async (id) => {
      const resp = await fetch(`instances/${id}.json`);
      if (!resp.ok) throw new Error(`failed to load instances/${id}.json: ${resp.status}`);
      instances[id] = await resp.json();
    })
  );
  render();
  // Debug handle for the automated tests (read-only view of the state).
  window.__lab = {
    state: () => JSON.parse(JSON.stringify(state)),
    model: M,
    strings: S,
    lang,
    challengeIds: M.CHALLENGE_IDS,
    instanceIds: INSTANCE_IDS,
    instances: () => JSON.parse(JSON.stringify(instances)),
    ui: {
      get walkIndex() {
        return walkIndex;
      },
      get hintShown() {
        return hintShown;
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
