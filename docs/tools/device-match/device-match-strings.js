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
 * pass (see the UX-v2 upgrade report for the full list).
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
  },
};
