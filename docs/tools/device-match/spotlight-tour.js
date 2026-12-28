/* ============================================================================
   spotlight-tour.js — reusable, zero-dependency Spotlight Tutorial + contextual
   hint host for eda-learning browser labs (Lab UX v2 standing rule, added
   2026-12-29 after the learn_lvs Lab 07 post-publish UX audit).

   This is the Lab 07 vendored copy of ~/.vibe/skills/auto-lab/reference/
   spotlight-tour.js (labs must be self-contained; built docs cannot import from
   ~/.vibe/skills). Adaptations vs the reference, all UI-only:
     - a step's `target` may be a selector string OR an array of selector
       strings; the focus ring then surrounds the union of the targets'
       bounding boxes (Lab 07 uses it for "both device columns",
       "binding card + SVG arrows", "verdict list + rule deck" and the
       "Reset / Hint / Sandbox" button triple);
     - the popover is clamped fully inside the viewport on every placement
       (hard guarantee for the 390x844 zero-overflow audit);
     - scrollIntoView uses behavior "auto" (instant) so the ring lands
       deterministically on the target for the Playwright audits.

   Styled STRICTLY with the canonical shell tokens (lesson-animator/reference/
   shell-tokens.css): --bg --surface --surface-2 --border --text --muted
   --accent --accent-hover --accent-soft --accent-ink. No hardcoded colors
   except the backdrop dim, which is derived from --text via color-mix.
   WCAG >= 4.5:1 in both themes (surface/text and accent/accent-ink pairs are
   the canonical verified pairs); responsive at 390x844 (popover clamps to the
   viewport, max-width calc(100vw - 24px), internal scroll fallback).

   DOM contract (labs and check scripts rely on these ids/classes):
     #spotlight-tour            overlay root (role="dialog" aria-modal="true")
       #tour-backdrop           fixed dim layer (derived from --text)
       #tour-ring               fixed accent focus ring around the target
       #tour-popover            fixed card anchored near the target
         .tour-counter          "n / N" numbered step counter
         .tour-title            step title
         .tour-body             step explanation
         [data-tour-act=back]   "Back" button (hidden on step 1)
         [data-tour-act=next]   "Next" button, becomes "Done" on the last step
         [data-tour-act=skip]   "Skip tutorial" button (Esc does the same)
     #tour-redo                 persistent "? Tour" button in the lab HUD
     #context-hint              inline contextual-hint region (data-kind info|warn|ok)

   The tour is PURE UI: it never calls into the lab model, never sets the
   anti-gaming userActed flag, and stopPropagation()s its own clicks so they
   never reach lab handlers. Auto-launch is persisted per lab in localStorage
   (opts.storageKey, value "done"); Skip/Done/Esc dismiss cleanly and the lab
   underneath keeps its auto-loaded Step 1 populated (check_lab_initial_state
   keeps passing). The persistent #tour-redo button re-opens at step 1 anytime.

   AUDIT KILL-SWITCH: setting localStorage["spotlight-tour-disabled"] = "1"
   suppresses the first-visit auto-launch (the #tour-redo button still works).
   Layout/navigation/contrast audit scripts (viewport_audit.py,
   check_bidirectional_nav.py, check_lab_initial_state.py, check_theme_parity.py)
   preset this key via add_init_script so the backdrop never intercepts their
   clicks; check_spotlight_tutorial.py uses fresh contexts WITHOUT the key to
   verify the real first-visit behavior.

   Usage:
     import { createSpotlightTour, createContextHint } from "./spotlight-tour.js";
     const tour = createSpotlightTour({
       storageKey: "lab07-tour-done",
       steps: [ { target: "#step-bar", title: "...", body: "..." },
                { target: ["#a", "#b"], title: "...", body: "..." }, ... ],
       strings: { skip, back, next, done, redo, counter: (i, n) => `${i} / ${n}` },
     });
     tour.maybeAutoLaunch();          // first visit only
     document.getElementById("tour-redo").addEventListener("click", () => tour.start(0));
     const hint = createContextHint(document.getElementById("context-hint"));
     hint.show("...", "warn"); hint.clear();
   ========================================================================== */

const TOUR_CSS_ID = "spotlight-tour-css";

const TOUR_CSS = `
#spotlight-tour { position: fixed; inset: 0; z-index: 9999; }
#tour-backdrop { position: fixed; inset: 0; background: rgba(13, 17, 23, 0.55);
  background: color-mix(in srgb, var(--text) 60%, transparent); }
#tour-ring { position: fixed; pointer-events: none; border: 3px solid var(--accent);
  border-radius: 10px; box-shadow: 0 0 0 4px var(--accent-soft), 0 8px 24px rgba(0,0,0,.25);
  transition: top .18s ease, left .18s ease, width .18s ease, height .18s ease; z-index: 10000; }
#tour-popover { position: fixed; z-index: 10001; max-width: min(420px, calc(100vw - 24px));
  max-height: 60vh; overflow: auto; background: var(--surface); color: var(--text);
  border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px;
  box-shadow: 0 12px 32px rgba(0,0,0,.28); font: inherit; }
#tour-popover .tour-counter { font: 600 12px/1 var(--mono, ui-monospace, monospace);
  color: var(--muted); letter-spacing: .08em; text-transform: uppercase; }
#tour-popover .tour-title { font-weight: 700; font-size: 1.05rem; margin: 6px 0 4px; color: var(--text); }
#tour-popover .tour-body { color: var(--muted); font-size: .92rem; line-height: 1.45; margin: 0 0 12px; }
#tour-popover .tour-actions { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
#tour-popover .tour-actions button { font: inherit; font-size: .9rem; border-radius: 999px;
  padding: 8px 14px; min-height: 40px; cursor: pointer; border: 1px solid var(--border);
  background: var(--surface); color: var(--text); }
#tour-popover .tour-actions button[data-tour-act="next"] { background: var(--accent);
  border-color: var(--accent); color: var(--accent-ink); font-weight: 700; }
#tour-popover .tour-actions button[data-tour-act="next"]:hover { background: var(--accent-hover); }
#tour-popover .tour-actions button[data-tour-act="skip"] { margin-left: auto; color: var(--muted); }
#tour-popover .tour-actions button:hover { border-color: var(--accent); }
#tour-popover .tour-actions button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
#tour-redo { font: inherit; }
#context-hint { border-left: 3px solid var(--accent); background: var(--accent-soft);
  color: var(--text); border-radius: 8px; padding: 8px 12px; font-size: .9rem; line-height: 1.45; }
#context-hint[data-kind="warn"] { border-left-color: var(--warn, var(--accent)); }
#context-hint[data-kind="ok"] { border-left-color: var(--good, var(--accent)); }
#context-hint[hidden] { display: none !important; }
@media (max-width: 640px) {
  #tour-popover { left: 12px !important; right: 12px; max-width: calc(100vw - 24px);
    max-height: 52vh; padding: 12px 14px; }
  #tour-popover .tour-actions button { min-height: 44px; flex: 1 1 auto; }
}
`;

function ensureCss(doc) {
  if (doc.getElementById(TOUR_CSS_ID)) return;
  const style = doc.createElement("style");
  style.id = TOUR_CSS_ID;
  style.textContent = TOUR_CSS;
  doc.head.appendChild(style);
}

export function createSpotlightTour(opts) {
  const doc = opts.document || document;
  const steps = opts.steps || [];
  const S = opts.strings || {};
  const storageKey = opts.storageKey || "lab-tour-done";
  const counter = S.counter || ((i, n) => `${i} / ${n}`);
  let index = 0;
  let root = null;
  let ring = null;
  let pop = null;

  const isOpen = () => !!root;
  const current = () => index;

  /** A step target is one selector or an array of selectors (union ring). */
  function targetEls(step) {
    const list = Array.isArray(step.target) ? step.target : [step.target];
    const els = [];
    for (const sel of list) {
      try {
        const el = doc.querySelector(sel);
        if (el) els.push(el);
      } catch (e) { /* bad selector — skip */ }
    }
    return els;
  }

  /** Union bounding box of the step's targets (null when no target resolves). */
  function targetRect(step) {
    const els = targetEls(step);
    if (!els.length) return null;
    let left = Infinity, top = Infinity, right = -Infinity, bottom = -Infinity;
    for (const el of els) {
      const r = el.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) continue;
      left = Math.min(left, r.left);
      top = Math.min(top, r.top);
      right = Math.max(right, r.right);
      bottom = Math.max(bottom, r.bottom);
    }
    if (left === Infinity) return null;
    return { left, top, right, bottom, width: right - left, height: bottom - top };
  }

  function place() {
    const step = steps[index];
    if (!step || !ring || !pop) return;
    const r = targetRect(step);
    if (!r) return;
    const pad = 6;
    ring.style.top = `${r.top - pad}px`;
    ring.style.left = `${r.left - pad}px`;
    ring.style.width = `${r.width + pad * 2}px`;
    ring.style.height = `${r.height + pad * 2}px`;
    // popover: prefer below the target, flip above when space is tight, then
    // clamp hard inside the viewport (390x844 zero-overflow guarantee)
    const vw = doc.documentElement.clientWidth;
    const vh = doc.documentElement.clientHeight;
    const pw = Math.min(420, vw - 24);
    pop.style.maxWidth = `${pw}px`;
    const ph = pop.offsetHeight || 180;
    let left = Math.min(Math.max(12, r.left), Math.max(12, vw - pw - 12));
    let top = r.bottom + 14;
    if (top + ph > vh - 12) top = r.top - ph - 14;
    top = Math.min(Math.max(12, top), Math.max(12, vh - ph - 12));
    pop.style.left = `${left}px`;
    pop.style.top = `${top}px`;
  }

  function render() {
    const step = steps[index];
    const n = steps.length;
    pop.querySelector(".tour-counter").textContent = counter(index + 1, n);
    pop.querySelector(".tour-title").textContent = step.title;
    pop.querySelector(".tour-body").textContent = step.body;
    const back = pop.querySelector('[data-tour-act="back"]');
    const next = pop.querySelector('[data-tour-act="next"]');
    back.hidden = index === 0;
    next.textContent = index === n - 1 ? (S.done || "Done") : (S.next || "Next");
    const r = targetRect(step);
    if (r && (r.top < 0 || r.bottom > doc.documentElement.clientHeight)) {
      const el = targetEls(step)[0];
      if (el) el.scrollIntoView({ block: "center", behavior: "auto" });
    }
    requestAnimationFrame(place);
  }

  function onKey(ev) {
    if (!root) return;
    if (ev.key === "Escape") { ev.preventDefault(); skip(); }
    else if (ev.key === "ArrowRight") { ev.preventDefault(); go(1); }
    else if (ev.key === "ArrowLeft") { ev.preventDefault(); go(-1); }
  }

  function persist() {
    try { localStorage.setItem(storageKey, "done"); } catch (e) { /* private mode */ }
  }

  function close() {
    if (!root) return;
    doc.removeEventListener("keydown", onKey, true);
    doc.removeEventListener("scroll", place, true);
    doc.defaultView.removeEventListener("resize", place);
    root.remove();
    root = ring = pop = null;
    if (opts.onClose) opts.onClose();
  }

  function skip() { persist(); close(); }

  function go(delta) {
    const n = steps.length;
    const next = index + delta;
    if (next < 0) return;
    if (next >= n) { persist(); close(); if (opts.onFinish) opts.onFinish(); return; }
    index = next;
    render();
  }

  function start(i = 0) {
    if (root || !steps.length) return;
    ensureCss(doc);
    index = Math.max(0, Math.min(i, steps.length - 1));
    root = doc.createElement("div");
    root.id = "spotlight-tour";
    root.setAttribute("role", "dialog");
    root.setAttribute("aria-modal", "true");
    root.setAttribute("aria-label", S.label || "Spotlight tutorial");
    root.innerHTML =
      '<div id="tour-backdrop"></div><div id="tour-ring"></div>' +
      '<div id="tour-popover" tabindex="-1">' +
      '<div class="tour-counter"></div><div class="tour-title"></div><div class="tour-body"></div>' +
      '<div class="tour-actions">' +
      '<button type="button" data-tour-act="back">' + (S.back || "Back") + "</button>" +
      '<button type="button" data-tour-act="next">' + (S.next || "Next") + "</button>" +
      '<button type="button" data-tour-act="skip">' + (S.skip || "Skip tutorial") + "</button>" +
      "</div></div>";
    // the tour is pure UI: its clicks never reach lab handlers
    root.addEventListener("click", (ev) => ev.stopPropagation());
    root.addEventListener("pointerdown", (ev) => ev.stopPropagation());
    root.querySelector('[data-tour-act="skip"]').addEventListener("click", skip);
    root.querySelector('[data-tour-act="back"]').addEventListener("click", () => go(-1));
    root.querySelector('[data-tour-act="next"]').addEventListener("click", () => go(1));
    doc.body.appendChild(root);
    ring = root.querySelector("#tour-ring");
    pop = root.querySelector("#tour-popover");
    doc.addEventListener("keydown", onKey, true);
    doc.addEventListener("scroll", place, true);
    doc.defaultView.addEventListener("resize", place);
    render();
    pop.focus();
  }

  function maybeAutoLaunch() {
    let done = null, killed = null;
    try {
      done = localStorage.getItem(storageKey);
      killed = localStorage.getItem("spotlight-tour-disabled");
    } catch (e) { /* ignore */ }
    if (killed === "1") return;          // audit kill-switch (see header)
    if (done !== "done") start(0);
  }

  return { start, skip, close, isOpen, current, maybeAutoLaunch };
}

export function createContextHint(hostEl, opts = {}) {
  const doc = (opts.document || document);
  ensureCss(doc);
  if (!hostEl) return { show() {}, clear() {} };
  hostEl.id = hostEl.id || "context-hint";
  hostEl.hidden = true;
  return {
    show(text, kind = "info") {
      hostEl.textContent = text;
      hostEl.dataset.kind = kind;
      hostEl.hidden = false;
    },
    clear() {
      hostEl.textContent = "";
      hostEl.hidden = true;
      delete hostEl.dataset.kind;
    },
  };
}
