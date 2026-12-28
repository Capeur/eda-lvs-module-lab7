/**
 * device-match-strings.js — ALL user-facing text of the Lab 07 "Device match" browser lab.
 * Pure data (no DOM, no logic): device-match.js composes the UI from these templates and
 * fills the {placeholders} with values taken from device-match-lab-model.js, so every number
 * on screen comes from running code, never from a string. en / fr / zh carry the SAME shape
 * (tests/test_model_vs_checker.py asserts the key trees are identical). Add a language by
 * adding a key next to "en".
 *
 * Scope (CURRICULUM_MAP Lab 07 row): match only — the binding plus the type agreement, the
 * verdict entries, the matched/mismatches partition and the counters. Lab 06 is referenced
 * in one sentence (the intro bridge); Lab 08 appears only as the one-sentence handoff hook.
 * No Lab 08+ compare term and no Lab 06 binding-construction term appears anywhere in this
 * file — enforced by the ban scans in tests/test_model_vs_checker.py (the term lists live
 * there, not here, so this scan can never trip over its own documentation).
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
    binding: {
      title: "Binding table — the claim under test",
      layoutCol: "layout",
      schematicCol: "schematic",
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
    metrics: {
      title: "Last run",
      matched: "matched: {n}",
      mismatches: "mismatches: {n}",
      pairs: "bound pairs: {n}",
      error: "clean error: {msg}",
      noRun: "no run yet",
      entries: "{layout} → {schematic} · type {type} · {verdict}",
      verdictOk: "ok",
      verdictBad: "MISMATCH",
      matchedList: "matched list",
      mismatchList: "mismatches list",
      none: "(none)",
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
      rules: {
        title: "Match rules — live on this build",
        binding: "BINDING",
        bindingOk: "valid",
        bindingBad: "dangling",
        types: "TYPES",
        typesOk: "all {n} agree",
        typesBad: "{k} of {n} disagree",
        unbound: "UNBOUND",
        unboundVal: "{l} layout + {s} schematic ignored",
        order: "processing order: {ids}",
        orderNone: "processing order: (none)",
      },
    },
    levels: { "Warm-up": "Warm-up", Practice: "Practice", Stretch: "Stretch" },
    challenges: {
      "run-given": {
        title: "Run the given match",
        goal:
          "Run the match on the given inverter — the Lab 06 table, untouched. You should see 2 matched pairs and 0 mismatches.",
        hint: "Click Run match. Nothing is pre-computed: the run is yours.",
      },
      "flip-layout-type": {
        title: "Flip a layout type",
        goal:
          "Flip layout device X1 to nmos (it is bound to mp1, a pmos), then run: 1 matched, 1 mismatch.",
        hint: "Click the type badge on the X1 card in the layout column, then Run match.",
      },
      "flip-schematic-type": {
        title: "Whose type is recorded",
        goal:
          "Flip schematic device mp1 to nmos (X1 stays pmos), then run: the mismatch entry's type field shows pmos — the layout device's type.",
        hint: "Click the type badge on the mp1 card in the schematic column, then Run match.",
      },
      "unbound-ignored": {
        title: "Unbound devices are ignored",
        goal:
          "Remove the X2 → mn2 entry, then run: X2 and mn2 appear nowhere in the result — 2 matched, 0 mismatches.",
        hint: "Click the × on the X2 row of the binding table, then Run match.",
      },
      "empty-table-valid": {
        title: "An empty table is valid",
        goal: "Remove both binding entries, then run: 0 matched, 0 mismatches, no error.",
        hint: "Click the × on both rows of the binding table, then Run match.",
      },
      "code-point-order": {
        title: "Code-point order",
        goal:
          "The table is missing one pair. Set A0 → mp1, then run: the verdicts come out in code-point order — A0 first — with 3 matched and 1 mismatch.",
        hint: "Type A0 and mp1 in the pair editor, click Set pair, then Run match. File order would start with x1.",
      },
      "flip-to-all-match": {
        title: "Flip to all-match",
        goal:
          "On the four-pair table, flip layout device X10 to nmos, then run: all 4 pairs match, in code-point order.",
        hint: "Click the type badge on the X10 card in the layout column, then Run match.",
      },
      "dangling-layout-error": {
        title: "A dangling layout reference",
        goal:
          "Set the pair X9 → mp1 (no layout device X9 exists), then run: the tool stops before any verdict with a clean error that names X9.",
        hint: "Type X9 and mp1 in the pair editor, click Set pair, then Run match.",
      },
      "dangling-schematic-error": {
        title: "A dangling schematic reference",
        goal:
          "Set the pair X0 → mn9 (no schematic device mn9 exists), then run: a clean error names mn9 — the schematic side is validated too.",
        hint: "Type X0 and mn9 in the pair editor, click Set pair, then Run match.",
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
    binding: {
      title: "Table de correspondance — l'affirmation à l'épreuve",
      layoutCol: "layout",
      schematicCol: "schéma",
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
    metrics: {
      title: "Dernière exécution",
      matched: "correspondances : {n}",
      mismatches: "désaccords : {n}",
      pairs: "paires liées : {n}",
      error: "erreur propre : {msg}",
      noRun: "aucune exécution",
      entries: "{layout} → {schematic} · type {type} · {verdict}",
      verdictOk: "ok",
      verdictBad: "DÉSACCORD",
      matchedList: "liste des correspondances",
      mismatchList: "liste des désaccords",
      none: "(aucun)",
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
      rules: {
        title: "Règles de correspondance — en direct sur cette construction",
        binding: "LIAISON",
        bindingOk: "valide",
        bindingBad: "pendante",
        types: "TYPES",
        typesOk: "les {n} s'accordent",
        typesBad: "{k} sur {n} en désaccord",
        unbound: "NON LIÉS",
        unboundVal: "{l} layout + {s} schéma ignorés",
        order: "ordre de traitement : {ids}",
        orderNone: "ordre de traitement : (aucun)",
      },
    },
    levels: { "Warm-up": "Échauffement", Practice: "Pratique", Stretch: "Défi" },
    challenges: {
      "run-given": {
        title: "Lancer la correspondance donnée",
        goal:
          "Lancez la correspondance sur l'onduleur donné — la table du labo 06, intacte. Vous devriez voir 2 paires correspondantes et 0 désaccord.",
        hint: "Cliquez sur Lancer la correspondance. Rien n'est précalculé : l'exécution est à vous.",
      },
      "flip-layout-type": {
        title: "Inverser un type layout",
        goal:
          "Inversez le dispositif layout X1 en nmos (il est lié à mp1, un pmos), puis lancez : 1 correspondance, 1 désaccord.",
        hint: "Cliquez sur le badge de type de la carte X1 dans la colonne layout, puis lancez la correspondance.",
      },
      "flip-schematic-type": {
        title: "Quel type est enregistré",
        goal:
          "Inversez le dispositif schéma mp1 en nmos (X1 reste pmos), puis lancez : le champ type de l'entrée en désaccord affiche pmos — le type du dispositif layout.",
        hint: "Cliquez sur le badge de type de la carte mp1 dans la colonne schéma, puis lancez la correspondance.",
      },
      "unbound-ignored": {
        title: "Les dispositifs non liés sont ignorés",
        goal:
          "Retirez l'entrée X2 → mn2, puis lancez : X2 et mn2 n'apparaissent nulle part dans le résultat — 2 correspondances, 0 désaccord.",
        hint: "Cliquez sur le × de la ligne X2 de la table de correspondance, puis lancez.",
      },
      "empty-table-valid": {
        title: "Une table vide est valide",
        goal: "Retirez les deux entrées de correspondance, puis lancez : 0 correspondance, 0 désaccord, aucune erreur.",
        hint: "Cliquez sur le × des deux lignes de la table, puis lancez la correspondance.",
      },
      "code-point-order": {
        title: "Ordre des points de code",
        goal:
          "Il manque une paire à la table. Définissez A0 → mp1, puis lancez : les verdicts sortent dans l'ordre des points de code — A0 en premier — avec 3 correspondances et 1 désaccord.",
        hint: "Tapez A0 et mp1 dans l'éditeur de paires, cliquez sur Définir la paire, puis lancez. L'ordre du fichier commencerait par x1.",
      },
      "flip-to-all-match": {
        title: "Inverser pour tout faire correspondre",
        goal:
          "Sur la table de quatre paires, inversez le dispositif layout X10 en nmos, puis lancez : les 4 paires correspondent, dans l'ordre des points de code.",
        hint: "Cliquez sur le badge de type de la carte X10 dans la colonne layout, puis lancez la correspondance.",
      },
      "dangling-layout-error": {
        title: "Une référence layout pendante",
        goal:
          "Définissez la paire X9 → mp1 (aucun dispositif layout X9 n'existe), puis lancez : l'outil s'arrête avant tout verdict avec une erreur propre qui nomme X9.",
        hint: "Tapez X9 et mp1 dans l'éditeur de paires, cliquez sur Définir la paire, puis lancez.",
      },
      "dangling-schematic-error": {
        title: "Une référence schéma pendante",
        goal:
          "Définissez la paire X0 → mn9 (aucun dispositif schéma mn9 n'existe), puis lancez : une erreur propre nomme mn9 — le côté schéma est validé aussi.",
        hint: "Tapez X0 et mn9 dans l'éditeur de paires, cliquez sur Définir la paire, puis lancez.",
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
    binding: {
      title: "绑定表——接受检验的声明",
      layoutCol: "版图",
      schematicCol: "原理图",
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
    metrics: {
      title: "最近一次运行",
      matched: "匹配：{n}",
      mismatches: "不匹配：{n}",
      pairs: "绑定对：{n}",
      error: "清晰错误：{msg}",
      noRun: "还没有运行",
      entries: "{layout} → {schematic} · 类型 {type} · {verdict}",
      verdictOk: "一致",
      verdictBad: "不匹配",
      matchedList: "匹配列表",
      mismatchList: "不匹配列表",
      none: "（无）",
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
      rules: {
        title: "匹配规则——在此构建上实时生效",
        binding: "绑定",
        bindingOk: "有效",
        bindingBad: "悬空",
        types: "类型",
        typesOk: "全部 {n} 对一致",
        typesBad: "{k}/{n} 对不一致",
        unbound: "未绑定",
        unboundVal: "忽略 {l} 个版图 + {s} 个原理图器件",
        order: "处理顺序：{ids}",
        orderNone: "处理顺序：（无）",
      },
    },
    levels: { "Warm-up": "热身", Practice: "练习", Stretch: "进阶" },
    challenges: {
      "run-given": {
        title: "运行给定的匹配",
        goal: "在给定的反相器上运行匹配——实验 06 的绑定表，保持原样。你应该看到 2 对匹配、0 个不匹配。",
        hint: "点击「运行匹配」。没有什么是预先算好的：这次运行属于你。",
      },
      "flip-layout-type": {
        title: "翻转一个版图类型",
        goal: "把版图器件 X1 翻转为 nmos（它绑定到 mp1，后者是 pmos），然后运行：1 对匹配，1 个不匹配。",
        hint: "点击版图列中 X1 卡片上的类型徽章，然后运行匹配。",
      },
      "flip-schematic-type": {
        title: "记录的是哪一侧的类型",
        goal: "把原理图器件 mp1 翻转为 nmos（X1 保持 pmos），然后运行：不匹配条目的类型字段显示 pmos——即版图器件的类型。",
        hint: "点击原理图列中 mp1 卡片上的类型徽章，然后运行匹配。",
      },
      "unbound-ignored": {
        title: "未绑定的器件被忽略",
        goal: "移除 X2 → mn2 这一条目，然后运行：X2 和 mn2 在结果中无处出现——2 对匹配，0 个不匹配。",
        hint: "点击绑定表中 X2 那一行的 ×，然后运行匹配。",
      },
      "empty-table-valid": {
        title: "空表是有效的",
        goal: "移除全部两条绑定条目，然后运行：0 对匹配，0 个不匹配，没有错误。",
        hint: "点击绑定表中两行的 ×，然后运行匹配。",
      },
      "code-point-order": {
        title: "码点顺序",
        goal: "表中缺少一对。设置 A0 → mp1，然后运行：判定按码点顺序输出——A0 排第一——共 3 对匹配、1 个不匹配。",
        hint: "在绑定对编辑器中输入 A0 和 mp1，点击「设置绑定对」，然后运行匹配。文件顺序会以 x1 开头。",
      },
      "flip-to-all-match": {
        title: "翻转使全部匹配",
        goal: "在四对绑定的表上，把版图器件 X10 翻转为 nmos，然后运行：全部 4 对都匹配，按码点顺序排列。",
        hint: "点击版图列中 X10 卡片上的类型徽章，然后运行匹配。",
      },
      "dangling-layout-error": {
        title: "悬空的版图引用",
        goal: "设置绑定对 X9 → mp1（版图中不存在 X9），然后运行：工具在产生任何判定之前停止，并给出指名 X9 的清晰错误。",
        hint: "在绑定对编辑器中输入 X9 和 mp1，点击「设置绑定对」，然后运行匹配。",
      },
      "dangling-schematic-error": {
        title: "悬空的原理图引用",
        goal: "设置绑定对 X0 → mn9（原理图中不存在 mn9），然后运行：清晰错误指名 mn9——原理图一侧同样会被验证。",
        hint: "在绑定对编辑器中输入 X0 和 mn9，点击「设置绑定对」，然后运行匹配。",
      },
    },
    footer: { handoffLabel: "下一实验", scopeNote: "范围：仅器件匹配——绑定 + 类型一致。" },
  },
};
