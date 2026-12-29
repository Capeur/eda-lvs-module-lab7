/**
 * device-match-strings.js — ALL user-facing text of the Lab 07 "Device match" browser lab.
 * Pure data (no DOM, no logic): device-match.js composes the UI from these templates and
 * fills the {placeholders} with values taken from device-match-lab-model.js, so every number
 * on screen comes from running code, never from a string. en / fr / zh carry the SAME shape
 * (tools/strings_shape.mjs asserts the key trees are identical at build time). Add a language
 * by adding a key next to "en".
 *
 * Scope (CURRICULUM_MAP Lab 07 row): match only — the binding plus the type agreement, the
 * verdict entries, the matched/mismatches partition and the counters. Lab 06 is referenced
 * in one sentence (the intro bridge); Lab 08 appears only as the one-sentence handoff hook.
 * No Lab 08+ compare term and no Lab 06 binding-construction term appears anywhere in this
 * file — enforced by the ban scans in tools/test_lab_site.py (the term lists live there, not
 * here, so this scan can never trip over its own documentation).
 *
 * Localization status (Dark Silicon Lab UX v2 pass): keys whose en text is byte-identical to
 * a Stage-4 key keep that key's existing fr/zh translation (verdicts.entry/ok/bad/empty/error,
 * ruleDeck.r2Ok/r2Bad/r4Val/r5Ok/r5Bad, challenges.warm-up.goal/hint, challenges.all-match.goal/hint).
 * Every NEW or CHANGED key carries the EN text as a fr/zh PLACEHOLDER pending the lab-localizer
 * pass (see the UX-v2 upgrade report for the full list). The whole "tour" and "hint" namespaces
 * (Lab UX v2 spotlight tour + contextual hints, wired in device-match.js via spotlight-tour.js)
 * were translated by the lab-localizer subagent on 2026-12-29 (placeholders {i} {n} {m} {x}
 * {msg} {run} {total} preserved exactly; {run} is filled with the ACTIVE language's actions.run
 * at render time, so no template ever contains another language's literal title or run label).
 * None contains the check_lab_initial_state placeholder phrases ("pick a challenge",
 * "choose a step", "select a step", "pick one").
 */

export const DEFAULT_LANG = "en";

export const STRINGS = {
  en: {
    langLabel: "EN",
    eyebrow: "Lab 07 · interactive lab",
    title: "Device match",
    lead:
      "A binding is only a claim. This lab checks it, pair by pair: does each bound pair agree on device type?",
    bridge:
      "In Lab 06 you bound every layout device to a schematic name — but a binding is only a claim. Lab 07 checks it: does each bound pair agree on device type?",
    handoff:
      "Type agreement is necessary but not sufficient: two devices can match on type while their pins land on the wrong nets. Lab 08 checks pin connectivity after renaming.",
    idlePrompt:
      "Pick a challenge step below, build what its goal line asks, then click Run match. Nothing passes on load, from a step click, from a preset or from the study reveal — only your own build, run by you, counts.",
    columns: { schematic: "Schematic devices", layout: "Layout devices" },
    cardPins: "pins",
    typeFlipHint: "click a type badge to flip it (nmos ↔ pmos)",
    board: {
      title: "Match board",
      matched: "Matched",
      mismatches: "Mismatches",
      hint:
        "Click a type badge to flip it (nmos ↔ pmos) · click a layout card, then a schematic card, to bind or unbind a pair · or drag a layout card onto a schematic card",
      noticePickLayout: "Pick a layout card first, then click a schematic card.",
      selectedNote: "Layout {id} selected — click a schematic card to bind or unbind the pair.",
      cardAria: "Device {id} ({column}) · type {type}",
      flipAria: "Flip the type of {id}",
      verdictOk: "✓",
      verdictBad: "✗",
      verdictAria: "Pair {layout} → {schematic}: {verdict}",
    },
    binding: {
      title: "Bound pairs — the claim under test",
      empty: "(no pairs — an empty table is valid)",
      remove: "remove",
      removeLabel: "Remove pair {layout} → {schematic}",
    },
    pairEditor: {
      title: "Set a pair",
      layoutLabel: "layout id",
      schematicLabel: "schematic id",
      set: "Set pair",
      note: "A table entry costs nothing — even one that points nowhere.",
    },
    actions: {
      run: "Run match",
      reset: "Reset",
      hint: "Hint",
      sandbox: "Sandbox",
      exitSandbox: "Exit sandbox",
      theme: "Theme",
    },
    steps: { label: "Challenges", progress: "{n}/{total} cleared", stepLabel: "Step {k}: {title}" },
    goal: { challenge: "Challenge", hintLabel: "Hint" },
    status: {
      idle: "Not run yet — build, then Run match.",
      pass: "PASS",
      fail: "Not yet — compare your build with the goal line.",
      sandbox: "Sandbox: runs never evaluate a challenge.",
      noChallenge: "Pick a challenge step first.",
    },
    verdicts: {
      title: "Verdict list — live on this build",
      entry: "{layout} → {schematic} · type {type} · {verdict}",
      ok: "match ✓",
      bad: "MISMATCH ✗",
      typesDiffer: "{a} vs {b}",
      empty: "no bound pairs in this build",
      error: "clean error: {msg}",
    },
    ruleDeck: {
      title: "Rule deck — R1–R6 live on this build",
      r1: "code-point order",
      r1None: "(none)",
      r2: "type verdict",
      r2Ok: "all {n} agree",
      r2Bad: "{k} of {n} disagree",
      r2None: "(no bound pairs)",
      r3: "partition & counters",
      r3Val: "{m} matched · {x} mismatches",
      r4: "unbound ignored",
      r4Val: "{l} layout + {s} schematic ignored",
      r5: "binding valid",
      r5Ok: "valid",
      r5Bad: "dangling",
      r6: "wire format",
      r6Ok: "keys complete",
      r6Bad: "keys missing",
    },
    sandbox: {
      title: "Sandbox",
      presetLabel: "Load instance",
      presetGo: "Load",
      reveal: "Study reveal (reference result)",
      note:
        "Sandbox runs never evaluate a challenge. Entering or leaving the sandbox resets the workspace. Presets and the study reveal are study material only.",
      instances: {
        tiny_lvs: "tiny inverter (canonical)",
        type_flip: "type flip (X1 is nmos)",
        sort_order: "four pairs, mixed-case ids",
        unbound_device: "extra unbound devices",
        empty_binding: "empty binding table",
        dangling_layout: "dangling layout id (X9)",
        dangling_schematic: "dangling schematic id (mn9)",
      },
    },
    reveal: {
      title: "Study view — reference result of {instance}",
      matched: "matched: {n}",
      mismatches: "mismatches: {n}",
      error: "clean error: {msg}",
      none: "(none)",
      entry: "{layout} → {schematic} · type {type} · {verdict}",
      verdictOk: "ok",
      verdictBad: "MISMATCH",
    },
    widgets: {
      walk: {
        title: "Pair-verdict walk — the current build, pair by pair",
        prev: "← Prev",
        next: "Next →",
        replay: "Replay",
        step: "pair {k}/{n}: {layout} → {schematic} · layout {lt} vs schematic {st} · {verdict} · count {c} · mismatches {m}",
        step0: "pair 0/{n}: nothing walked yet — press Next →",
        ok: "match ✓",
        bad: "MISMATCH ✗",
        error: "this build stops with a clean error: {msg}",
        empty: "no bound pairs in this build",
      },
      trace: {
        title: "Verdict trace — current build in code-point order",
        pair: "pair",
        layout: "layout",
        schematic: "schematic",
        ltype: "layout type",
        stype: "schematic type",
        verdict: "verdict",
        count: "count",
        mism: "mismatches",
        ok: "✓",
        bad: "✗",
        empty: "(no bound pairs)",
        error: "clean error: {msg}",
      },
    },
    levels: { "Warm-up": "Warm-up", Practice: "Practice", Stretch: "Stretch" },
    challenges: {
      "warm-up": {
        title: "Warm-up",
        goal:
          "Run the match on the given inverter — the Lab 06 table, untouched. You should see 2 matched pairs and 0 mismatches.",
        hint: "Click Run match. Nothing is pre-computed: the run is yours.",
      },
      "type-flip": {
        title: "Guided type flip",
        goal:
          "Flip one type badge — layout X1 or schematic mp1 — then run: 1 matched, 1 mismatch, and the verdict entry records the layout device's type.",
        hint:
          "Click the type badge on the X1 card (layout column) or the mp1 card (schematic column), then run.",
      },
      "edge-cases": {
        title: "Edge cases",
        goal:
          "Remove the extra pair X2 → mn2 (unbound devices are ignored: 2 matched, 0 mismatches) — or empty the whole table (valid: 0 matched, 0 mismatches, no error).",
        hint:
          "Click the X2 layout card then the mn2 schematic card to unbind, or remove every pair with its × button; then run.",
      },
      "order-and-errors": {
        title: "Code-point order & dangling refs",
        goal:
          "Add the missing pair A0 → mp1 and run: 3 matched / 1 mismatch in code-point order, A0 first — or probe validation with a dangling id (add X9 → mp1, or re-point a pair at mn9): a clean error names the culprit.",
        hint:
          "Ids with no card (X9, mn9) go through the pair editor under the board; everything else by clicking cards.",
      },
      "all-match": {
        title: "Sign-off: all-match",
        goal:
          "On the four-pair table, flip layout device X10 to nmos, then run: all 4 pairs match, in code-point order.",
        hint: "Click the type badge on the X10 card in the layout column, then Run match.",
      },
    },
    footer: { handoffLabel: "Next lab", scopeNote: "Scope: device matching only — binding + type agreement." },
    // Lab UX v2 (spotlight tour + contextual hints). {run} is filled with actions.run of the
    // ACTIVE language at render time, so no template ever carries another language's literal
    // title/run label (the leftover-language ban scan stays clean on untranslated placeholders).
    tour: {
      label: "Spotlight tutorial",
      skip: "Skip tutorial",
      back: "Back",
      next: "Next",
      done: "Done",
      redo: "? Tour",
      counter: "{i} / {n}",
      steps: [
        {
          title: "Challenge steps",
          body:
            "Five progressive challenges aligned with the lesson parts. The highlighted step is active and its goal line states what to build; cleared steps carry a ✓. Nothing passes on load or from a step click — only your own run counts.",
        },
        {
          title: "Device cards & type badges",
          body:
            "Schematic devices on the left, layout devices on the right. Each card shows its id, its pin→net labels and a clickable type badge: click a badge to flip nmos ↔ pmos and watch the counters and verdict badges update live.",
        },
        {
          title: "Bindings & arrows",
          body:
            "A binding is only a claim. Click a layout card, then a schematic card (or drag one onto the other) to bind or unbind a pair; the pair editor takes any ids. Curved arrows and ✓/✗ badges show each pair's live verdict.",
        },
        {
          title: "The primary action",
          body:
            "Press {run} to execute the match on your current build and evaluate the active step. Nothing is pre-computed — the run is yours, and an edit after a run cancels it.",
        },
        {
          title: "Verdicts, counters & rule deck",
          body:
            "The verdict list and the R1–R6 rule deck are live views of the current build, and the Matched / Mismatches counters on the board update with every edit — all of it before any run.",
        },
        {
          title: "Reset, Hint & Sandbox",
          body:
            "Reset restores the step's starter build · Hint reveals a nudge for the active step · Sandbox opens free play with presets and a study reveal (sandbox runs never evaluate a challenge). Replay this tour anytime with the ? Tour button in the header.",
        },
      ],
    },
    guide: {
      label: "Step 1 guided walkthrough",
      guideMe: "Guide me (Step 1)",
      skip: "Skip guide",
      back: "Back",
      next: "Next",
      done: "Done",
      redo: "Redo without guide",
      tourCta: "Start Step 1 guide",
      counter: "{i} / {n}",
      steps: [
        {
          title: "Problem 1 — the goal",
          body:
            "Warm-up: run the match on the given inverter — the Lab 06 binding table, untouched. The goal line states the expected verdict: 2 matched pairs, 0 mismatches. This guide walks the resolution step by step and highlights each element involved; it never acts for you.",
        },
        {
          title: "Inspect the schematic cards",
          body:
            "Left column: mn1 (nmos) and mp1 (pmos) — the inverter's pull-down and pull-up. Each card shows its id, its type badge and its pin→net labels (G→a, D→y, S→vss for mn1; S→vdd for mp1).",
        },
        {
          title: "Inspect the layout cards",
          body:
            "Right column: X0 (nmos) and X1 (pmos) with their layout net labels (net_a, net_y, net_vss / net_vdd). Compare each layout device's type with the schematic device it is bound to.",
        },
        {
          title: "Read the binding claims",
          body:
            "The given table claims X0 → mn1 and X1 → mp1 — the curved arrows on the board and the pair chips in the binding card. A binding is only a claim; the match run is what verifies it.",
        },
        {
          title: "Run the match yourself",
          body:
            "Press {run} whenever you are ready — the guide never presses it for you, and its own clicks never reach the board. The engine processes the bound pairs in code-point order (R1) and compares the two types of each pair (R2); an edit after a run cancels it.",
        },
        {
          title: "Read the verdict — why it passes",
          body:
            "Both claims hold: X0 nmos = mn1 nmos ✓ and X1 pmos = mp1 pmos ✓, so the run reports 2 matched / 0 mismatches (R3) and Problem 1 clears — the R1–R6 deck shows each rule's live badge. Now redo the step completely unassisted:",
        },
      ],
    },
    hint: {
      runNoEdit:
        "Not cleared — this run scored {m} matched / {x} mismatches on the untouched starter. This step needs a build of your own: compare the goal line with the board, make an edit, then run again.",
      runFail:
        "Not cleared — this run scored {m} matched / {x} mismatches on your build. Compare the counters and the verdict list with the goal line, adjust the build, then run again.",
      runError:
        "The run stopped on a clean error: {msg}. Fix the reference it names — re-point or remove the pair — then run again.",
      nudge: "Build updated — press {run} to score it against the goal line.",
      dangling:
        "That pair points at an id with no card on the board, so a run stops with a clean error naming it. Re-point the pair at an existing card, remove it with its × button, or run to see the error.",
      setpairBlocked:
        "A pair needs both a layout id and a schematic id — fill in the two fields, then set the pair.",
      stepClear:
        "Step cleared — {n}/{total} done. Advance to the next step when you are ready, or keep experimenting on this build.",
      stepClearLast:
        "Step cleared — {n}/{total} done. That was the last step on the bar — keep experimenting, or replay the tour with the ? Tour button.",
    },
  },

  fr: {
    langLabel: "FR",
    eyebrow: "Labo 07 · laboratoire interactif",
    title: "Correspondance des dispositifs",
    lead:
      "Une correspondance n'est qu'une affirmation. Ce laboratoire la vérifie, paire par paire : chaque paire liée s'accorde-t-elle sur le type de dispositif ?",
    bridge:
      "Au labo 06, vous avez lié chaque dispositif du layout à un nom du schéma — mais une correspondance n'est qu'une affirmation. Le labo 07 la vérifie : chaque paire liée s'accorde-t-elle sur le type ?",
    handoff:
      "L'accord sur le type est nécessaire mais pas suffisant : deux dispositifs peuvent correspondre par le type alors que leurs broches atterrissent sur les mauvais réseaux. Le labo 08 vérifie la connectivité des broches après renommage.",
    idlePrompt:
      "Choisissez une étape de défi ci-dessous, construisez ce que demande sa ligne d'objectif, puis cliquez sur Lancer la correspondance. Rien ne passe au chargement, depuis un clic d'étape, depuis un préréglage ou depuis la révélation d'étude — seuls votre construction et votre exécution comptent.",
    columns: { schematic: "Dispositifs du schéma", layout: "Dispositifs du layout" },
    cardPins: "broches",
    typeFlipHint: "cliquez sur un badge de type pour l'inverser (nmos ↔ pmos)",
    board: {
      title: "Plateau de correspondance",
      matched: "Correspondances",
      mismatches: "Désaccords",
      hint:
        "Cliquez sur un badge de type pour l'inverser (nmos ↔ pmos) · cliquez sur une carte layout, puis une carte schéma, pour lier ou délier une paire · ou glissez une carte layout sur une carte schéma",
      noticePickLayout: "Choisissez d'abord une carte layout, puis cliquez sur une carte schéma.",
      selectedNote: "Layout {id} sélectionné — cliquez sur une carte schéma pour lier ou délier la paire.",
      cardAria: "Dispositif {id} ({column}) · type {type}",
      flipAria: "Inverser le type de {id}",
      verdictOk: "✓",
      verdictBad: "✗",
      verdictAria: "Paire {layout} → {schematic} : {verdict}",
    },
    binding: {
      title: "Paires liées — l'affirmation à vérifier",
      empty: "(aucune paire — une table vide est valide)",
      remove: "retirer",
      removeLabel: "Retirer la paire {layout} → {schematic}",
    },
    pairEditor: {
      title: "Définir une paire",
      layoutLabel: "id layout",
      schematicLabel: "id schéma",
      set: "Définir la paire",
      note: "Une entrée de table ne coûte rien — même celle qui ne pointe nulle part.",
    },
    actions: {
      run: "Lancer la correspondance",
      reset: "Réinitialiser",
      hint: "Indice",
      sandbox: "Bac à sable",
      exitSandbox: "Quitter le bac à sable",
      theme: "Thème",
    },
    steps: { label: "Défis", progress: "{n}/{total} réussis", stepLabel: "Étape {k} : {title}" },
    goal: { challenge: "Défi", hintLabel: "Indice" },
    status: {
      idle: "Pas encore lancé — construisez, puis lancez la correspondance.",
      pass: "RÉUSSI",
      fail: "Pas encore — comparez votre construction avec la ligne d'objectif.",
      sandbox: "Bac à sable : les exécutions n'évaluent jamais un défi.",
      noChallenge: "Choisissez d'abord une étape de défi.",
    },
    verdicts: {
      title: "Liste des verdicts — en direct sur cette construction",
      entry: "{layout} → {schematic} · type {type} · {verdict}",
      ok: "correspondance ✓",
      bad: "DÉSACCORD ✗",
      typesDiffer: "{a} vs {b}",
      empty: "aucune paire liée dans cette construction",
      error: "erreur propre : {msg}",
    },
    ruleDeck: {
      title: "Jeu de règles — R1–R6 en direct sur cette construction",
      r1: "ordre des points de code",
      r1None: "(aucun)",
      r2: "verdict de type",
      r2Ok: "les {n} s'accordent",
      r2Bad: "{k} sur {n} en désaccord",
      r2None: "(aucune paire liée)",
      r3: "partition et compteurs",
      r3Val: "{m} correspondances · {x} désaccords",
      r4: "non liés ignorés",
      r4Val: "{l} layout + {s} schéma ignorés",
      r5: "liaison valide",
      r5Ok: "valide",
      r5Bad: "pendante",
      r6: "format de fil",
      r6Ok: "clés complètes",
      r6Bad: "clés manquantes",
    },
    sandbox: {
      title: "Bac à sable",
      presetLabel: "Charger une instance",
      presetGo: "Charger",
      reveal: "Révélation d'étude (résultat de référence)",
      note:
        "Les exécutions du bac à sable n'évaluent jamais un défi. Entrer ou sortir du bac à sable réinitialise l'espace de travail. Les préréglages et la révélation d'étude sont du matériel d'étude uniquement.",
      instances: {
        tiny_lvs: "petit onduleur (canonique)",
        type_flip: "type inversé (X1 est nmos)",
        sort_order: "quatre paires, ids à casse mixte",
        unbound_device: "dispositifs supplémentaires non liés",
        empty_binding: "table de correspondance vide",
        dangling_layout: "id layout pendant (X9)",
        dangling_schematic: "id schéma pendant (mn9)",
      },
    },
    reveal: {
      title: "Vue d'étude — résultat de référence de {instance}",
      matched: "correspondances : {n}",
      mismatches: "désaccords : {n}",
      error: "erreur propre : {msg}",
      none: "(aucun)",
      entry: "{layout} → {schematic} · type {type} · {verdict}",
      verdictOk: "ok",
      verdictBad: "DÉSACCORD",
    },
    widgets: {
      walk: {
        title: "Parcours des verdicts — la construction actuelle, paire par paire",
        prev: "← Préc.",
        next: "Suiv. →",
        replay: "Rejouer",
        step: "paire {k}/{n} : {layout} → {schematic} · layout {lt} vs schéma {st} · {verdict} · count {c} · désaccords {m}",
        step0: "paire 0/{n} : rien parcouru — appuyez sur Suiv. →",
        ok: "correspondance ✓",
        bad: "DÉSACCORD ✗",
        error: "cette construction s'arrête sur une erreur propre : {msg}",
        empty: "aucune paire liée dans cette construction",
      },
      trace: {
        title: "Trace des verdicts — construction actuelle en ordre de points de code",
        pair: "paire",
        layout: "layout",
        schematic: "schéma",
        ltype: "type layout",
        stype: "type schéma",
        verdict: "verdict",
        count: "count",
        mism: "désaccords",
        ok: "✓",
        bad: "✗",
        empty: "(aucune paire liée)",
        error: "erreur propre : {msg}",
      },
    },
    levels: { "Warm-up": "Échauffement", Practice: "Pratique", Stretch: "Défi" },
    challenges: {
      "warm-up": {
        title: "Échauffement",
        goal:
          "Lancez la correspondance sur l'onduleur donné — la table du labo 06, intacte. Vous devriez voir 2 paires correspondantes et 0 désaccord.",
        hint: "Cliquez sur Lancer la correspondance. Rien n'est précalculé : l'exécution est à vous.",
      },
      "type-flip": {
        title: "Inversion de type guidée",
        goal:
          "Inversez un badge de type — layout X1 ou schéma mp1 — puis lancez : 1 correspondance, 1 désaccord, et l'entrée de verdict enregistre le type du dispositif layout.",
        hint:
          "Cliquez sur le badge de type de la carte X1 (colonne layout) ou de la carte mp1 (colonne schéma), puis lancez.",
      },
      "edge-cases": {
        title: "Cas limites",
        goal:
          "Retirez la paire en trop X2 → mn2 (les dispositifs non liés sont ignorés : 2 correspondances, 0 désaccord) — ou videz toute la table (valide : 0 correspondance, 0 désaccord, aucune erreur).",
        hint:
          "Cliquez sur la carte layout X2 puis sur la carte schéma mn2 pour délier, ou retirez chaque paire avec son bouton × ; puis lancez.",
      },
      "order-and-errors": {
        title: "Ordre des points de code et refs pendantes",
        goal:
          "Ajoutez la paire manquante A0 → mp1 et lancez : 3 correspondances / 1 désaccord dans l'ordre des points de code, A0 en premier — ou testez la validation avec un id pendant (ajoutez X9 → mp1, ou re-pointez une paire vers mn9) : une erreur propre nomme le coupable.",
        hint:
          "Les ids sans carte (X9, mn9) passent par l'éditeur de paires sous le plateau ; tout le reste se fait en cliquant sur les cartes.",
      },
      "all-match": {
        title: "Validation : tout correspond",
        goal:
          "Sur la table de quatre paires, inversez le dispositif layout X10 en nmos, puis lancez : les 4 paires correspondent, dans l'ordre des points de code.",
        hint: "Cliquez sur le badge de type de la carte X10 dans la colonne layout, puis lancez la correspondance.",
      },
    },
    footer: { handoffLabel: "Labo suivant", scopeNote: "Périmètre : correspondance des dispositifs uniquement — liaison + accord de type." },
    // tour/hint namespaces translated by the lab-localizer subagent (2026-12-29);
    // placeholders {i} {n} {m} {x} {msg} {run} {total} preserved exactly (see header).
    tour: {
      label: "Tutoriel guidé",
      skip: "Passer le tutoriel",
      back: "Retour",
      next: "Suivant",
      done: "Terminé",
      redo: "? Tutoriel",
      counter: "{i} / {n}",
      steps: [
        {
          title: "Étapes de défi",
          body:
            "Cinq défis progressifs alignés sur les parties de la leçon. L'étape surlignée est active et sa ligne d'objectif indique quoi construire ; les étapes réussies portent un ✓. Rien ne passe au chargement ni depuis un clic d'étape — seule votre propre exécution compte.",
        },
        {
          title: "Cartes de dispositifs & badges de type",
          body:
            "Dispositifs du schéma à gauche, dispositifs du layout à droite. Chaque carte affiche son id, ses étiquettes broche→réseau et un badge de type cliquable : cliquez sur un badge pour inverser nmos ↔ pmos et regardez les compteurs et les badges de verdict se mettre à jour en direct.",
        },
        {
          title: "Liaisons & flèches",
          body:
            "Une liaison n'est qu'une affirmation. Cliquez sur une carte layout, puis sur une carte schéma (ou glissez l'une sur l'autre) pour lier ou délier une paire ; l'éditeur de paires accepte tous les ids. Les flèches courbes et les badges ✓/✗ montrent le verdict en direct de chaque paire.",
        },
        {
          title: "L'action principale",
          body:
            "Appuyez sur {run} pour exécuter la correspondance sur votre construction actuelle et évaluer l'étape active. Rien n'est précalculé — l'exécution est à vous, et une modification après une exécution l'annule.",
        },
        {
          title: "Verdicts, compteurs & jeu de règles",
          body:
            "La liste des verdicts et le jeu de règles R1–R6 sont des vues en direct de la construction actuelle, et les compteurs Correspondances / Désaccords du plateau se mettent à jour à chaque modification — le tout avant toute exécution.",
        },
        {
          title: "Réinitialiser, Indice & Bac à sable",
          body:
            "Réinitialiser restaure la construction de départ de l'étape · Indice révèle un coup de pouce pour l'étape active · Bac à sable ouvre un jeu libre avec préréglages et révélation d'étude (les exécutions du bac à sable n'évaluent jamais un défi). Rejouez ce tutoriel à tout moment avec le bouton ? Tutoriel dans l'en-tête.",
        },
      ],
    },
    guide: {
      label: "Visite guidée de l'étape 1",
      guideMe: "Guide-moi (étape 1)",
      skip: "Passer le guide",
      back: "Retour",
      next: "Suivant",
      done: "Terminé",
      redo: "Refaire sans guide",
      tourCta: "Démarrer le guide de l'étape 1",
      counter: "{i} / {n}",
      steps: [
        {
          title: "Problème 1 — l'objectif",
          body:
            "Échauffement : lancez la correspondance sur l'onduleur donné — la table de correspondance du Lab 06, intacte. La ligne d'objectif indique le verdict attendu : 2 paires correspondantes, 0 désaccord. Ce guide parcourt la résolution étape par étape et surligne chaque élément concerné ; il n'agit jamais à votre place.",
        },
        {
          title: "Inspecter les cartes du schéma",
          body:
            "Colonne de gauche : mn1 (nmos) et mp1 (pmos) — le pull-down et le pull-up de l'onduleur. Chaque carte affiche son id, son badge de type et ses étiquettes broche→réseau (G→a, D→y, S→vss pour mn1 ; S→vdd pour mp1).",
        },
        {
          title: "Inspecter les cartes du layout",
          body:
            "Colonne de droite : X0 (nmos) et X1 (pmos) avec leurs étiquettes de réseau layout (net_a, net_y, net_vss / net_vdd). Comparez le type de chaque dispositif layout avec celui du dispositif schéma auquel il est lié.",
        },
        {
          title: "Lire les affirmations de liaison",
          body:
            "La table donnée affirme X0 → mn1 et X1 → mp1 — les flèches courbes du plateau et les puces de paire dans la carte de liaison. Une liaison n'est qu'une affirmation ; c'est l'exécution de la correspondance qui la vérifie.",
        },
        {
          title: "Lancer la correspondance vous-même",
          body:
            "Appuyez sur {run} quand vous êtes prêt — le guide ne l'appuie jamais à votre place, et ses propres clics n'atteignent jamais le plateau. Le moteur traite les paires liées dans l'ordre des points de code (R1) et compare les deux types de chaque paire (R2) ; une modification après une exécution l'annule.",
        },
        {
          title: "Lire le verdict — pourquoi ça passe",
          body:
            "Les deux affirmations tiennent : X0 nmos = mn1 nmos ✓ et X1 pmos = mp1 pmos ✓, donc l'exécution rapporte 2 correspondances / 0 désaccord (R3) et le Problème 1 est résolu — le jeu de règles R1–R6 montre le badge en direct de chaque règle. Réfaites maintenant l'étape entièrement sans aide :",
        },
      ],
    },
    hint: {
      runNoEdit:
        "Pas encore réussi — cette exécution a obtenu {m} correspondances / {x} désaccords sur la construction de départ intacte. Cette étape exige une construction à vous : comparez la ligne d'objectif avec le plateau, faites une modification, puis relancez.",
      runFail:
        "Pas encore réussi — cette exécution a obtenu {m} correspondances / {x} désaccords sur votre construction. Comparez les compteurs et la liste des verdicts avec la ligne d'objectif, ajustez la construction, puis relancez.",
      runError:
        "L'exécution s'est arrêtée sur une erreur propre : {msg}. Corrigez la référence qu'elle nomme — re-pointez ou retirez la paire — puis relancez.",
      nudge: "Construction mise à jour — appuyez sur {run} pour la noter par rapport à la ligne d'objectif.",
      dangling:
        "Cette paire pointe vers un id sans carte sur le plateau : une exécution s'arrête donc sur une erreur propre qui le nomme. Re-pointez la paire vers une carte existante, retirez-la avec son bouton ×, ou lancez pour voir l'erreur.",
      setpairBlocked:
        "Une paire exige à la fois un id layout et un id schéma — remplissez les deux champs, puis définissez la paire.",
      stepClear:
        "Étape réussie — {n}/{total} terminées. Passez à l'étape suivante quand vous êtes prêt, ou continuez à expérimenter sur cette construction.",
      stepClearLast:
        "Étape réussie — {n}/{total} terminées. C'était la dernière étape de la barre — continuez à expérimenter, ou rejouez le tutoriel avec le bouton ? Tutoriel.",
    },
  },

  zh: {
    langLabel: "中文",
    eyebrow: "实验 07 · 交互式实验",
    title: "器件匹配",
    lead: "绑定只是一种声明。本实验逐对验证它：每一对绑定的器件在类型上是否一致？",
    bridge:
      "在实验 06 中，你把每个版图器件绑定到一个原理图名称——但绑定只是一种声明。实验 07 来验证它：每一对绑定在器件类型上是否一致？",
    handoff:
      "类型一致是必要条件，但不是充分条件：两个器件可能在类型上匹配，而它们的引脚却落在错误的网络上。实验 08 在重命名后检查引脚连通性。",
    idlePrompt:
      "在下方选择一个挑战步骤，按目标行的要求完成构建，然后点击「运行匹配」。页面加载、步骤点击、预设或学习揭示都不会通过任何挑战——只有你自己的构建和运行才有效。",
    columns: { schematic: "原理图器件", layout: "版图器件" },
    cardPins: "引脚",
    typeFlipHint: "点击类型徽章可翻转（nmos ↔ pmos）",
    board: {
      title: "匹配板",
      matched: "匹配",
      mismatches: "不匹配",
      hint:
        "点击类型徽章可翻转（nmos ↔ pmos）· 点击版图卡片，再点击原理图卡片，以绑定或解绑一对 · 或把版图卡片拖到原理图卡片上",
      noticePickLayout: "请先选择一张版图卡片，再点击原理图卡片。",
      selectedNote: "已选择版图 {id}——点击原理图卡片以绑定或解绑该对。",
      cardAria: "器件 {id}（{column}）· 类型 {type}",
      flipAria: "翻转 {id} 的类型",
      verdictOk: "✓",
      verdictBad: "✗",
      verdictAria: "绑定对 {layout} → {schematic}：{verdict}",
    },
    binding: {
      title: "已绑定对——待验证的声明",
      empty: "（没有绑定对——空表是有效的）",
      remove: "移除",
      removeLabel: "移除绑定对 {layout} → {schematic}",
    },
    pairEditor: {
      title: "设置绑定对",
      layoutLabel: "版图 id",
      schematicLabel: "原理图 id",
      set: "设置绑定对",
      note: "写一条表项不需要任何代价——即使它指向不存在的地方。",
    },
    actions: {
      run: "运行匹配",
      reset: "重置",
      hint: "提示",
      sandbox: "沙盒",
      exitSandbox: "退出沙盒",
      theme: "主题",
    },
    steps: { label: "挑战", progress: "{n}/{total} 已完成", stepLabel: "步骤 {k}：{title}" },
    goal: { challenge: "挑战", hintLabel: "提示" },
    status: {
      idle: "尚未运行——先构建，再点击运行匹配。",
      pass: "通过",
      fail: "还不——请把你的构建与目标行对比。",
      sandbox: "沙盒：运行永远不会评估挑战。",
      noChallenge: "请先选择一个挑战步骤。",
    },
    verdicts: {
      title: "判定列表——本次构建实时更新",
      entry: "{layout} → {schematic} · 类型 {type} · {verdict}",
      ok: "匹配 ✓",
      bad: "不匹配 ✗",
      typesDiffer: "{a} vs {b}",
      empty: "此构建中没有绑定对",
      error: "清晰错误：{msg}",
    },
    ruleDeck: {
      title: "规则面板——R1–R6 本次构建实时生效",
      r1: "码点顺序",
      r1None: "（无）",
      r2: "类型判定",
      r2Ok: "全部 {n} 对一致",
      r2Bad: "{k}/{n} 对不一致",
      r2None: "（没有绑定对）",
      r3: "分区与计数器",
      r3Val: "{m} 匹配 · {x} 不匹配",
      r4: "忽略未绑定",
      r4Val: "忽略 {l} 个版图 + {s} 个原理图器件",
      r5: "绑定有效",
      r5Ok: "有效",
      r5Bad: "悬空",
      r6: "连线格式",
      r6Ok: "键完整",
      r6Bad: "键缺失",
    },
    sandbox: {
      title: "沙盒",
      presetLabel: "载入实例",
      presetGo: "载入",
      reveal: "学习揭示（参考结果）",
      note: "沙盒中的运行永远不会评估挑战。进入或退出沙盒都会重置工作区。预设和学习揭示仅为学习材料。",
      instances: {
        tiny_lvs: "微型反相器（canonical）",
        type_flip: "类型翻转（X1 为 nmos）",
        sort_order: "四对绑定，大小写混合 id",
        unbound_device: "额外的未绑定器件",
        empty_binding: "空绑定表",
        dangling_layout: "悬空的版图 id（X9）",
        dangling_schematic: "悬空的原理图 id（mn9）",
      },
    },
    reveal: {
      title: "学习视图——{instance} 的参考结果",
      matched: "匹配：{n}",
      mismatches: "不匹配：{n}",
      error: "清晰错误：{msg}",
      none: "（无）",
      entry: "{layout} → {schematic} · 类型 {type} · {verdict}",
      verdictOk: "一致",
      verdictBad: "不匹配",
    },
    widgets: {
      walk: {
        title: "逐对判定漫游——当前构建，一对一对看",
        prev: "← 上一对",
        next: "下一对 →",
        replay: "重播",
        step: "第 {k}/{n} 对：{layout} → {schematic} · 版图 {lt} 对原理图 {st} · {verdict} · 计数 {c} · 不匹配 {m}",
        step0: "第 0/{n} 对：还没有漫游——按「下一对 →」",
        ok: "匹配 ✓",
        bad: "不匹配 ✗",
        error: "此构建因清晰错误而停止：{msg}",
        empty: "此构建中没有绑定对",
      },
      trace: {
        title: "判定追踪——当前构建按码点顺序",
        pair: "序号",
        layout: "版图",
        schematic: "原理图",
        ltype: "版图类型",
        stype: "原理图类型",
        verdict: "判定",
        count: "计数",
        mism: "不匹配",
        ok: "✓",
        bad: "✗",
        empty: "（没有绑定对）",
        error: "清晰错误：{msg}",
      },
    },
    levels: { "Warm-up": "热身", Practice: "练习", Stretch: "进阶" },
    challenges: {
      "warm-up": {
        title: "热身",
        goal: "在给定的反相器上运行匹配——实验 06 的绑定表，保持原样。你应该看到 2 对匹配、0 个不匹配。",
        hint: "点击「运行匹配」。没有什么是预先算好的：这次运行属于你。",
      },
      "type-flip": {
        title: "引导式类型翻转",
        goal:
          "翻转一个类型徽章——版图 X1 或原理图 mp1——然后运行：1 对匹配、1 个不匹配，判定条目记录版图器件的类型。",
        hint:
          "点击 X1 卡片（版图列）或 mp1 卡片（原理图列）上的类型徽章，然后运行。",
      },
      "edge-cases": {
        title: "边界情况",
        goal:
          "移除多余的绑定对 X2 → mn2（未绑定器件会被忽略：2 对匹配、0 个不匹配）——或清空整张表（有效：0 对匹配、0 个不匹配、无错误）。",
        hint:
          "点击 X2 版图卡片，再点击 mn2 原理图卡片以解绑，或用每对的 × 按钮移除所有绑定对；然后运行。",
      },
      "order-and-errors": {
        title: "码点顺序与悬空引用",
        goal:
          "添加缺失的绑定对 A0 → mp1 并运行：按码点顺序 3 对匹配 / 1 个不匹配，A0 排在最前——或用悬空 id 测试验证（添加 X9 → mp1，或把某对重新指向 mn9）：清晰的错误会点名肇事者。",
        hint:
          "没有卡片的 id（X9、mn9）通过板下方的绑定对编辑器输入；其余都通过点击卡片完成。",
      },
      "all-match": {
        title: "签收：全部匹配",
        goal: "在四对绑定的表上，把版图器件 X10 翻转为 nmos，然后运行：全部 4 对都匹配，按码点顺序排列。",
        hint: "点击版图列中 X10 卡片上的类型徽章，然后运行匹配。",
      },
    },
    footer: { handoffLabel: "下一实验", scopeNote: "范围：仅器件匹配——绑定 + 类型一致。" },
    // tour/hint namespaces translated by the lab-localizer subagent (2026-12-29);
    // placeholders {i} {n} {m} {x} {msg} {run} {total} preserved exactly (see header).
    tour: {
      label: "分步导览",
      skip: "跳过导览",
      back: "上一步",
      next: "下一步",
      done: "完成",
      redo: "? 导览",
      counter: "{i} / {n}",
      steps: [
        {
          title: "挑战步骤",
          body:
            "五个循序渐进的挑战，与课程各部分相对应。高亮的步骤处于激活状态，其目标行说明需要构建什么；已完成的步骤带有 ✓。页面加载或点击步骤都不会通过任何挑战——只有你自己的运行才有效。",
        },
        {
          title: "器件卡片与类型徽章",
          body:
            "原理图器件在左，版图器件在右。每张卡片显示其 id、引脚→网络标签和一个可点击的类型徽章：点击徽章可翻转 nmos ↔ pmos，观察计数器和判定徽章实时更新。",
        },
        {
          title: "绑定与箭头",
          body:
            "绑定只是一种声明。点击版图卡片，再点击原理图卡片（或把一张拖到另一张上）以绑定或解绑一对；绑定对编辑器接受任意 id。弯曲的箭头和 ✓/✗ 徽章显示每一对的实时判定。",
        },
        {
          title: "主要操作",
          body:
            "按「{run}」在当前构建上执行匹配，并评估激活的步骤。没有什么是预先算好的——运行属于你，而运行之后的编辑会使它失效。",
        },
        {
          title: "判定、计数器与规则面板",
          body:
            "判定列表和 R1–R6 规则面板是当前构建的实时视图，匹配板上的「匹配 / 不匹配」计数器随每次编辑更新——所有这些都发生在运行之前。",
        },
        {
          title: "重置、提示与沙盒",
          body:
            "「重置」恢复该步骤的初始构建 · 「提示」给出激活步骤的一点指点 · 「沙盒」打开带预设和学习揭示的自由练习（沙盒中的运行永远不会评估挑战）。随时可用页头中的「? 导览」按钮重播本导览。",
        },
      ],
    },
    guide: {
      label: "第 1 步引导式讲解",
      guideMe: "引导我（第 1 步）",
      skip: "跳过指南",
      back: "上一步",
      next: "下一步",
      done: "完成",
      redo: "不看指南重做",
      tourCta: "开始第 1 步指南",
      counter: "{i} / {n}",
      steps: [
        {
          title: "问题 1——目标",
          body:
            "热身：在给定的反相器上运行匹配——Lab 06 的绑定表，保持原样。目标行说明了预期的判定：2 对匹配、0 个不匹配。本指南逐步讲解整个求解过程并高亮每个涉及的元素；它永远不会替你操作。",
        },
        {
          title: "查看原理图卡片",
          body:
            "左列：mn1（nmos）和 mp1（pmos）——反相器的下拉管和上拉管。每张卡片显示其 id、类型徽章和引脚→网络标签（mn1 为 G→a、D→y、S→vss；mp1 为 S→vdd）。",
        },
        {
          title: "查看版图卡片",
          body:
            "右列：X0（nmos）和 X1（pmos），带有它们的版图网络标签（net_a、net_y、net_vss / net_vdd）。把每个版图器件的类型与它所绑定的原理图器件的类型进行对比。",
        },
        {
          title: "读取绑定声明",
          body:
            "给定的表声称 X0 → mn1 和 X1 → mp1——即匹配板上的弯曲箭头和绑定卡片中的绑定对芯片。绑定只是一种声明；真正验证它的是匹配运行。",
        },
        {
          title: "自己运行匹配",
          body:
            "准备好后按「{run}」——指南永远不会替你按下它，它自己的点击也永远不会到达匹配板。引擎按码点顺序处理已绑定的绑定对（R1），并比较每一对的两个类型（R2）；运行之后的编辑会使它失效。",
        },
        {
          title: "读取判定——为什么通过",
          body:
            "两个声明都成立：X0 nmos = mn1 nmos ✓ 且 X1 pmos = mp1 pmos ✓，因此运行报告 2 对匹配 / 0 个不匹配（R3），问题 1 通过——R1–R6 规则面板显示每条规则的实时徽章。现在完全不借助指南重做这一步：",
        },
      ],
    },
    hint: {
      runNoEdit:
        "未通过——这次运行在未改动的初始构建上得到 {m} 对匹配 / {x} 个不匹配。此步骤需要你自己的构建：把目标行与匹配板对比，做一次编辑，然后再次运行。",
      runFail:
        "未通过——这次运行在你的构建上得到 {m} 对匹配 / {x} 个不匹配。把计数器和判定列表与目标行对比，调整构建，然后再次运行。",
      runError:
        "运行因清晰错误而停止：{msg}。修复它点名的引用——重新指向或移除该绑定对——然后再次运行。",
      nudge: "构建已更新——按「{run}」对照目标行为它评分。",
      dangling:
        "该绑定对指向一个在匹配板上没有卡片的 id，因此运行会因清晰错误而停止并点名它。把绑定对重新指向现有的卡片，用它的 × 按钮移除，或直接运行以查看错误。",
      setpairBlocked:
        "一个绑定对需要版图 id 和原理图 id 两者——填写这两个字段，然后设置绑定对。",
      stepClear:
        "步骤已通过——{n}/{total} 已完成。准备好后进入下一步，或继续在这份构建上实验。",
      stepClearLast:
        "步骤已通过——{n}/{total} 已完成。这是栏上最后一个步骤——继续实验，或用「? 导览」按钮重播导览。",
    },
  },
};
