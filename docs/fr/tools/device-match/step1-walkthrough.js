/* ============================================================================
   step1-walkthrough.js — reusable, zero-dependency "Step 1 Guided Walkthrough"
   for eda-learning browser labs (Lab UX v2 standing rule item 11, added
   2026-12-29 on learn_lvs Lab 07). Companion module to spotlight-tour.js.

   DISTINCT FROM THE UI TOUR: the tour (? Tour) explains what the buttons do;
   the walkthrough explains how to SOLVE Problem 1 — the goal, each resolution
   step in numbered order (1 / K .. K / K), the exact board elements/controls
   involved (accent focus ring), and why the final verdict passes.

   Styled STRICTLY with the canonical shell tokens (lesson-animator/reference/
   shell-tokens.css): --bg --surface --surface-2 --border --text --muted
   --accent --accent-hover --accent-soft --accent-ink. No hardcoded colors
   except the backdrop dim, derived from --text via color-mix. WCAG >= 4.5:1 in
   both themes (canonical verified pairs); responsive at 390x844 (popover
   clamps to the viewport, max-width calc(100vw - 24px), >= 44px buttons,
   internal scroll fallback, zero horizontal overflow).

   PASS-THROUGH BACKDROP: unlike the modal tour, the walkthrough's backdrop is
   pointer-events:none — the learner can click the real board controls while
   reading (e.g. press Run match on the step that highlights it). The guide
   itself is PURE UI: it never calls into the lab model, never sets the
   anti-gaming userActed flag, and stopPropagation()s its own popover clicks.
   Stepping through the guide therefore NEVER auto-passes Step 1; if the
   learner clears Step 1 while the guide is open, that was their own action.

   REDO WITHOUT GUIDE: the final card carries a "Redo without guide" button
   ([data-guide-act="redo"]), and the lab renders a persistent one on Step 1
   after the guide has been finished (localStorage[opts.storageKey] == "done").
   Both call opts.onRedo() — the lab's own reset: close the guide, reset
   Step 1 to its untouched starter board (loadChallenge/resetState never set
   userActed) and clear Step 1's solved badge (delete state.cleared[step1Id])
   so the learner can solve Problem 1 completely unassisted.

   AUDIT KILL-SWITCH: localStorage["spotlight-tour-disabled"] = "1" makes
   start() a no-op and isWalkthroughKilled() return true — labs hide their
   entry buttons ("Guide me (Step 1)", the persistent redo, the tour CTA)
   while killed, so layout/nav/contrast audit scripts that preset the key
   never see or hit the walkthrough. check_spotlight_tutorial.py uses fresh
   contexts WITHOUT the key to verify the real behavior.

   DOM contract (labs and check scripts rely on these ids/classes):
     #step1-guide             overlay root (role="dialog", pass-through)
       #guide-backdrop        fixed dim layer (pointer-events: none)
       #guide-ring            fixed accent focus ring around the target
       #guide-popover         fixed card anchored near the target
         .guide-counter       "n / K" numbered step counter
         .guide-title         step title
         .guide-body          step explanation
         [data-guide-act=back]   "Back" button (hidden on step 1)
         [data-guide-act=next]   "Next" button, becomes "Done" on the last step
         [data-guide-act=skip]   "Skip guide" button (Esc does the same)
         [data-guide-act=redo]   "Redo without guide" (last step only)
     Entry buttons are lab-rendered and lab-wired (typical ids #guide-me,
     #guide-redo); this module only hosts the overlay.

   Usage:
     import { createStepWalkthrough, isWalkthroughKilled } from "./step1-walkthrough.js";
     const guide = createStepWalkthrough({
       storageKey: "lab07-guide-done",
       steps: [ { target: "#goal-line", title: "...", body: "..." }, ... ],
       strings: { label, skip, back, next, done, redo, counter: (i, n) => `${i} / ${n}` },
       onRedo: () => { resetStep1StarterAndClearBadge(); },
       onFinish: () => renderGuideRow(),   // refresh the persistent redo button
       onClose: () => renderGuideRow(),
     });
     document.getElementById("guide-me").addEventListener("click", (ev) => {
       ev.stopPropagation(); guide.start(0);
     });
     document.getElementById("guide-redo").addEventListener("click", (ev) => {
       ev.stopPropagation(); guide.redoWithoutGuide();
     });
   ========================================================================== */

const GUIDE_CSS_ID = "step1-walkthrough-css";

const GUIDE_CSS = `
#step1-guide { position: fixed; inset: 0; z-index: 9998; pointer-events: none; }
#guide-backdrop { position: fixed; inset: 0; pointer-events: none;
  background: rgba(13, 17, 23, 0.55);
  background: color-mix(in srgb, var(--text) 45%, transparent); }
#guide-ring { position: fixed; pointer-events: none; border: 3px solid var(--accent);
  border-radius: 10px; box-shadow: 0 0 0 4px var(--accent-soft), 0 8px 24px rgba(0,0,0,.25);
  transition: top .18s ease, left .18s ease, width .18s ease, height .18s ease; z-index: 9999; }
#guide-popover { position: fixed; z-index: 10002; pointer-events: auto;
  max-width: min(420px, calc(100vw - 24px)); max-height: 60vh; overflow: auto;
  background: var(--surface); color: var(--text); border: 1px solid var(--border);
  border-radius: 12px; padding: 14px 16px; box-shadow: 0 12px 32px rgba(0,0,0,.28);
  font: inherit; }
#guide-popover .guide-counter { font: 600 12px/1 var(--mono, ui-monospace, monospace);
  color: var(--muted); letter-spacing: .08em; text-transform: uppercase; }
#guide-popover .guide-title { font-weight: 700; font-size: 1.05rem; margin: 6px 0 4px; color: var(--text); }
#guide-popover .guide-body { color: var(--muted); font-size: .92rem; line-height: 1.45; margin: 0 0 12px; }
#guide-popover .guide-actions { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
#guide-popover .guide-actions button { font: inherit; font-size: .9rem; border-radius: 999px;
  padding: 8px 14px; min-height: 40px; cursor: pointer; border: 1px solid var(--border);
  background: var(--surface); color: var(--text); }
#guide-popover .guide-actions button[data-guide-act="next"] { background: var(--accent);
  border-color: var(--accent); color: var(--accent-ink); font-weight: 700; }
#guide-popover .guide-actions button[data-guide-act="next"]:hover { background: var(--accent-hover); }
#guide-popover .guide-actions button[data-guide-act="redo"] { background: var(--accent-soft);
  border-color: var(--accent); color: var(--text); font-weight: 700; }
#guide-popover .guide-actions button[data-guide-act="skip"] { margin-left: auto; color: var(--muted); }
#guide-popover .guide-actions button:hover { border-color: var(--accent); }
#guide-popover .guide-actions button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
@media (max-width: 640px) {
  #guide-popover { left: 12px !important; right: 12px; max-width: calc(100vw - 24px);
    max-height: 52vh; padding: 12px 14px; }
  #guide-popover .guide-actions button { min-height: 44px; flex: 1 1 auto; }
}
`;

function ensureCss(doc) {
  if (doc.getElementById(GUIDE_CSS_ID)) return;
  const style = doc.createElement("style");
  style.id = GUIDE_CSS_ID;
  style.textContent = GUIDE_CSS;
  doc.head.appendChild(style);
}

/** The shared audit kill-switch (same key the spotlight tour honors). */
export function isWalkthroughKilled(doc) {
  try {
    return (doc || document).defaultView.localStorage.getItem("spotlight-tour-disabled") === "1";
  } catch (e) {
    return false; // private mode — never killed
  }
}

export function createStepWalkthrough(opts) {
  const doc = opts.document || document;
  const steps = opts.steps || [];
  const S = opts.strings || {};
  const storageKey = opts.storageKey || "lab-guide-done";
  const counter = S.counter || ((i, n) => `${i} / ${n}`);
  let index = 0;
  let root = null;
  let ring = null;
  let pop = null;

  const isOpen = () => !!root;
  const current = () => index;
  const isDone = () => {
    try {
      return doc.defaultView.localStorage.getItem(storageKey) === "done";
    } catch (e) {
      return false;
    }
  };

  function targetEl(step) {
    try {
      return doc.querySelector(step.target);
    } catch (e) {
      return null;
    }
  }

  function place() {
    const step = steps[index];
    const el = targetEl(step);
    if (!el || !ring || !pop) return;
    const r = el.getBoundingClientRect();
    const pad = 6;
    ring.style.top = `${r.top - pad}px`;
    ring.style.left = `${r.left - pad}px`;
    ring.style.width = `${r.width + pad * 2}px`;
    ring.style.height = `${r.height + pad * 2}px`;
    // popover: prefer below the target, flip above when space is tight, clamp horizontally
    const vw = doc.documentElement.clientWidth;
    const vh = doc.documentElement.clientHeight;
    const pw = Math.min(420, vw - 24);
    pop.style.maxWidth = `${pw}px`;
    const left = Math.min(Math.max(12, r.left), vw - pw - 12);
    let top = r.bottom + 14;
    const ph = pop.offsetHeight || 180;
    if (top + ph > vh - 12) top = r.top - ph - 14;
    // keep the popover inside the viewport even when the target itself is off-screen
    // (the guide is pass-through: the learner can scroll the board out from under it)
    top = Math.min(Math.max(12, top), Math.max(12, vh - ph - 12));
    pop.style.left = `${left}px`;
    pop.style.top = `${top}px`;
  }

  function render() {
    const step = steps[index];
    const n = steps.length;
    const last = index === n - 1;
    pop.querySelector(".guide-counter").textContent = counter(index + 1, n);
    pop.querySelector(".guide-title").textContent = step.title;
    pop.querySelector(".guide-body").textContent = step.body;
    pop.querySelector('[data-guide-act="back"]').hidden = index === 0;
    pop.querySelector('[data-guide-act="next"]').textContent = last ? (S.done || "Done") : (S.next || "Next");
    pop.querySelector('[data-guide-act="redo"]').hidden = !last;
    const el = targetEl(step);
    if (el) {
      const r = el.getBoundingClientRect();
      if (r.top < 0 || r.bottom > doc.documentElement.clientHeight) {
        el.scrollIntoView({ block: "center", behavior: "smooth" });
      }
    }
    requestAnimationFrame(place);
  }

  function onKey(ev) {
    if (!root) return;
    if (ev.key === "Escape") {
      ev.preventDefault();
      skip();
    } else if (ev.key === "ArrowRight") {
      ev.preventDefault();
      go(1);
    } else if (ev.key === "ArrowLeft") {
      ev.preventDefault();
      go(-1);
    }
  }

  function persist() {
    try {
      doc.defaultView.localStorage.setItem(storageKey, "done");
    } catch (e) {
      /* private mode */
    }
  }

  function close() {
    if (!root) return;
    doc.removeEventListener("keydown", onKey, true);
    doc.removeEventListener("scroll", place, true);
    doc.defaultView.removeEventListener("resize", place);
    if (root.__ro) root.__ro.disconnect();
    root.remove();
    root = ring = pop = null;
    if (opts.onClose) opts.onClose();
  }

  /** Skip / Esc: close WITHOUT persisting — the guide was abandoned, not finished. */
  function skip() {
    close();
  }

  function go(delta) {
    const n = steps.length;
    const next = index + delta;
    if (next < 0) return;
    if (next >= n) {
      // Done on the last card: the guide was finished — persist + notify.
      persist();
      close();
      if (opts.onFinish) opts.onFinish();
      return;
    }
    index = next;
    render();
  }

  /** "Redo without guide": close, persist (finished), then the lab's own reset. */
  function redoWithoutGuide() {
    if (!root && !isDone()) return;
    persist();
    close();
    if (opts.onRedo) opts.onRedo();
    if (opts.onFinish) opts.onFinish();
  }

  function start(i = 0) {
    if (root || !steps.length) return;
    if (isWalkthroughKilled(doc)) return; // audit kill-switch (see header)
    ensureCss(doc);
    index = Math.max(0, Math.min(i, steps.length - 1));
    root = doc.createElement("div");
    root.id = "step1-guide";
    root.setAttribute("role", "dialog");
    root.setAttribute("aria-modal", "false"); // pass-through backdrop: the board stays clickable
    root.setAttribute("aria-label", S.label || "Step 1 guided walkthrough");
    root.innerHTML =
      '<div id="guide-backdrop"></div><div id="guide-ring"></div>' +
      '<div id="guide-popover" tabindex="-1">' +
      '<div class="guide-counter"></div><div class="guide-title"></div><div class="guide-body"></div>' +
      '<div class="guide-actions">' +
      '<button type="button" data-guide-act="back">' + (S.back || "Back") + "</button>" +
      '<button type="button" data-guide-act="next">' + (S.next || "Next") + "</button>" +
      '<button type="button" data-guide-act="redo" hidden>' + (S.redo || "Redo without guide") + "</button>" +
      '<button type="button" data-guide-act="skip">' + (S.skip || "Skip guide") + "</button>" +
      "</div></div>";
    // the guide is pure UI: its own popover clicks never reach lab handlers;
    // the backdrop is pointer-events:none so the learner can act on the board.
    pop = root.querySelector("#guide-popover");
    pop.addEventListener("click", (ev) => ev.stopPropagation());
    pop.addEventListener("pointerdown", (ev) => ev.stopPropagation());
    root.querySelector('[data-guide-act="skip"]').addEventListener("click", skip);
    root.querySelector('[data-guide-act="back"]').addEventListener("click", () => go(-1));
    root.querySelector('[data-guide-act="next"]').addEventListener("click", () => go(1));
    root.querySelector('[data-guide-act="redo"]').addEventListener("click", redoWithoutGuide);
    doc.body.appendChild(root);
    ring = root.querySelector("#guide-ring");
    doc.addEventListener("keydown", onKey, true);
    doc.addEventListener("scroll", place, true);
    doc.defaultView.addEventListener("resize", place);
    // pass-through guide: learner actions can shift the layout without a scroll event
    // (status line, contextual hint) — re-anchor on body resizes too
    if (doc.defaultView.ResizeObserver) {
      var ro = new doc.defaultView.ResizeObserver(() => place());
      ro.observe(doc.body);
      root.__ro = ro;
    }
    render();
    pop.focus();
  }

  return { start, skip, close, redoWithoutGuide, isOpen, current, isDone };
}
