#!/usr/bin/env bash
set -euo pipefail

export PYTHONDONTWRITEBYTECODE=1
unset LD_LIBRARY_PATH || true

WORKSPACE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${HOME}/eda-venv/bin/python"
SK_UP="${HOME}/.vibe/skills/lab-upgrade"
SK_AN="${HOME}/.vibe/skills/lesson-animator"
SK_AU="${HOME}/.vibe/skills/auto-lab"

# Generic defaults (all overridable per run)
COURSE="" ; MODULE="" ; TOOL="" ; LAB_NUM="" ; SCENE=""
CLONE_DIR="" ; SITE_DIR="" ; TEMPLATE_SITE="eda-placement-module-lab7"
PARTS="5"
EN_VOICE="en-US-AndrewMultilingualNeural"
FR_VOICE="fr-FR-RemyMultilingualNeural"
ZH_VOICE="zh-CN-YunxiNeural"
VOICE_RATE="-4%"
MAX_TURNS="${MAX_TURNS:-120}"

# --- Per-stage model routing (added 2026-12-22: conservative Flash-primary / Nano-mechanical split) ---
# Every stage passes --model explicitly to vibe and logs the model it ran.
# Defaults: Flash (max thinking) for every reasoning stage; Nano only for the
# strictly mechanical Stage 6. Override one stage via env (MODEL_S1..MODEL_S5,
# MODEL_S5B, MODEL_S6); --all-flash forces Flash on every stage (wins over env).
MODEL_FLASH="mistral-5-0-flash"
MODEL_NANO="mistral-5-0-nano"
MODEL_S1="${MODEL_S1:-$MODEL_FLASH}"
MODEL_S2="${MODEL_S2:-$MODEL_FLASH}"
MODEL_S3="${MODEL_S3:-$MODEL_FLASH}"
MODEL_S4="${MODEL_S4:-$MODEL_FLASH}"
MODEL_S5="${MODEL_S5:-$MODEL_FLASH}"
MODEL_S5B="${MODEL_S5B:-$MODEL_FLASH}"
MODEL_S6="${MODEL_S6:-$MODEL_NANO}"

ONLY_STAGE="" ; FROM_STAGE="1" ; TO_STAGE="6" ; ONLY_PART=""
PAUSE_REVIEW=0 ; DRY_RUN=0 ; ALL_FLASH=0

usage() {
  cat <<USAGE
Usage: ./run_lab.sh --course <course> --module <module> --tool <tool> --lab <NN> --scene <scene> [options]

Required:
  --course <name>     e.g. learn_partitioning, learn_floorplanning, learn_placement, learn_routing
  --module <dir>      e.g. module02-07-sa-placement
  --tool <dir>        bare tool name under platform/tools/
  --lab <NN>          two-digit lab number from website crumb (e.g. 07)
  --scene <name>      lesson-animator scene (e.g. graph, floorplan, placement)

Optional:
  --clone <dir>       teacher clone folder under workspace (default: eda-learning-lab<NN>)
  --site <dir>        output site repo folder under workspace (default: eda-<course_short>-module-lab<NN>)
  --template <dir>    lessons-only template site under workspace (default: eda-placement-module-lab7)
  --parts <N>         number of lesson parts (default: 5)
  --stage <id>        run one stage only: 1, 2, 3, 4, 5, 5b, 6
  --from <id>         start from stage (default: 1)
  --to <id>           stop after stage (default: 6)
  --part <N>          with stage 5b: run only part N
  --pause             pause after Stage 1 and Stage 3 for human review
  --dry-run           print prompts without calling vibe
  --all-flash         force mistral-5-0-flash on every stage (overrides MODEL_S* env vars)

Model routing: every stage passes --model to vibe and logs the model it ran.
  Defaults: stages 1,2,3,4,5,5b = mistral-5-0-flash ; stage 6 = mistral-5-0-nano
  Env overrides: MODEL_S1 MODEL_S2 MODEL_S3 MODEL_S4 MODEL_S5 MODEL_S5B MODEL_S6
USAGE
  exit 1
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --course)   COURSE="$2"; shift 2 ;;
    --module)   MODULE="$2"; shift 2 ;;
    --tool)     TOOL="$2"; shift 2 ;;
    --lab)      LAB_NUM="$2"; shift 2 ;;
    --scene)    SCENE="$2"; shift 2 ;;
    --clone)    CLONE_DIR="$2"; shift 2 ;;
    --site)     SITE_DIR="$2"; shift 2 ;;
    --template) TEMPLATE_SITE="$2"; shift 2 ;;
    --parts)    PARTS="$2"; shift 2 ;;
    --stage)    ONLY_STAGE="$2"; shift 2 ;;
    --from)     FROM_STAGE="$2"; shift 2 ;;
    --to)       TO_STAGE="$2"; shift 2 ;;
    --part)     ONLY_PART="$2"; shift 2 ;;
    --pause)    PAUSE_REVIEW=1; shift ;;
    --dry-run)  DRY_RUN=1; shift ;;
    --all-flash) ALL_FLASH=1; shift ;;
    -h|--help)  usage ;;
    *) echo "Unknown option: $1" >&2; usage ;;
  esac
done

[[ -n "$COURSE" && -n "$MODULE" && -n "$TOOL" && -n "$LAB_NUM" && -n "$SCENE" ]] || usage

if (( ALL_FLASH )); then
  MODEL_S1="$MODEL_FLASH" ; MODEL_S2="$MODEL_FLASH" ; MODEL_S3="$MODEL_FLASH"
  MODEL_S4="$MODEL_FLASH" ; MODEL_S5="$MODEL_FLASH" ; MODEL_S5B="$MODEL_FLASH"
  MODEL_S6="$MODEL_FLASH"
fi

COURSE_SHORT="${COURSE#learn_}"
CLONE_DIR="${CLONE_DIR:-eda-learning-lab${LAB_NUM}}"
SITE_DIR="${SITE_DIR:-eda-${COURSE_SHORT}-module-lab${LAB_NUM#0}}"

CLONE="${WORKSPACE}/${CLONE_DIR}"
SITE="${WORKSPACE}/${SITE_DIR}"
MOD_REL="courses/${COURSE}/${MODULE}"
TOOL_REL="platform/tools/${TOOL}"
MOD="${CLONE}/${MOD_REL}"
NOTES_DIR="${WORKSPACE}/tools/lab${LAB_NUM}-notes"
LOG_DIR="${NOTES_DIR}/logs"
mkdir -p "$LOG_DIR"

# Standing multi-lab continuity rules (auto-lab skill, 2026-12-08): when a course-level
# CURRICULUM_MAP.md exists, every content/lab/lesson stage must read it and enforce its
# intro-bridge / zero-overlap / clean-handoff gates and N+1 ban list.
CURRICULUM_MAP="${WORKSPACE}/tools/${COURSE_SHORT}-synthesis/CURRICULUM_MAP.md"
MAP_READ=""
if [[ -f "$CURRICULUM_MAP" ]]; then
  MAP_READ="Read ${CURRICULUM_MAP} FIRST and enforce its standing gates: (a) open with this lab's Intro bridge from Lab N-1; (b) ZERO OVERLAP - never re-teach prerequisite concepts and never rebuild a widget owned by another lab (one-sentence reference max); (c) close with this lab's Handoff hook to Lab N+1; (d) respect the N+1 ban list (no leaked buttons/widgets/concepts from later labs)."
fi

# Gate 0 (Phase-1 audit) findings, when present, must be consumed by the build stages.
GATE0_AUDIT="${NOTES_DIR}/GATE0_AUDIT.md"
GATE0_READ=""
if [[ -f "$GATE0_AUDIT" ]]; then
  GATE0_READ="Read ${GATE0_AUDIT} (Gate 0 Phase-1 audit findings) and fix every confirmed issue it lists: JS-vs-Python parity DELTAs, anti-gaming loopholes (upstream auto-pass counts, setup-runs-the-task, constant-checking challenges, state-mutating checks), and N+1 widget/concept leaks. Your rebuild must close all of them."
fi

stage_idx() {
  case "$1" in
    1) echo 1 ;; 2) echo 2 ;; 3) echo 3 ;; 4) echo 4 ;;
    5) echo 5 ;; 5b) echo 6 ;; 6) echo 7 ;;
    *) echo "Unknown stage: $1" >&2; exit 1 ;;
  esac
}

should_run() {
  local s="$1"
  if [[ -n "$ONLY_STAGE" ]]; then [[ "$s" == "$ONLY_STAGE" ]]; return; fi
  local i from_i to_i
  i=$(stage_idx "$s"); from_i=$(stage_idx "$FROM_STAGE"); to_i=$(stage_idx "$TO_STAGE")
  (( i >= from_i && i <= to_i ))
}

check_clone_boundaries() {
  [[ -d "$CLONE/.git" ]] || return 0
  local bad
  bad=$(git -C "$CLONE" status --porcelain | awk '{print $2}' | grep -vE "^(${MOD_REL}|${TOOL_REL})/" | grep -v "__pycache__" || true)
  if [[ -n "$bad" ]]; then
    echo "GATE FAILED: Clone modified outside allowed folders:"
    echo "$bad"
    exit 1
  fi
  echo "  [OK] git status inside allowed folders only"
}

run_vibe() {
  local tag="$1" workdir="$2" prompt="$3" model="$4"
  local logfile="${LOG_DIR}/$(date +%Y%m%d-%H%M%S)_${tag}.log"

  echo ""
  echo "============================================================"
  echo " STAGE: ${tag}  (fresh Vibe session)"
  echo " Workdir: ${workdir}"
  echo " Model:   ${model}"
  echo " Log:     ${logfile}"
  echo "============================================================"

  if (( DRY_RUN )); then
    echo "[DRY-RUN] vibe --workdir \"$workdir\" --auto-approve --max-turns ${MAX_TURNS} --model ${model} -p \"...\""
    echo "$prompt"
    return 0
  fi

  # Record which model this stage ran on, inside the log itself (tee -a below
  # appends, so this header line survives).
  printf '[run_lab.sh] stage=%s model=%s workdir=%s max_turns=%s utc=%s\n' \
    "$tag" "$model" "$workdir" "$MAX_TURNS" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$logfile"

  local vibe_rc
  set +e
  vibe --workdir "$workdir" --auto-approve --max-turns "$MAX_TURNS" --model "$model" -p "$prompt" | tee -a "$logfile"
  vibe_rc=${PIPESTATUS[0]}
  set -e
  # 2026-12-22 (learn_compaction Lab 06): vibe exits non-zero on a turn-limit stop; with set -e/pipefail
  # that killed the runner HERE, before the stage gate ran. Tolerate it — the gate decides pass/fail.
  if (( vibe_rc != 0 )); then
    echo "  [WARN] vibe exited $vibe_rc (e.g. turn-limit stop) — continuing to the stage gate, which decides pass/fail"
  fi
}

pause_if_requested() {
  if (( PAUSE_REVIEW && !DRY_RUN )); then
    echo ""
    echo ">>> CHECKPOINT: $1"
    read -r -p "Press Enter to continue (or Ctrl+C to stop)... "
  fi
}

# --- Stage 1: Audit ---
if should_run "1"; then
  PROMPT="Use skill lab-upgrade for Stage 1 (lessons-only lab, no classic video).
Inputs: course=${COURSE}, module=${MODULE}, tool=${TOOL_REL}, Lab ${LAB_NUM}, teacher clone=${CLONE} (on main, no branch), site repo=${SITE}. ${GATE0_READ}
Run ${SK_UP}/scripts/audit_lab.py and lint_transcript.py, cross-check every golden against platform/assets/*.js with node, note what common/ lacks and every vague rule, and write ${MOD}/UPGRADE_NOTES.md with section 0 decisions (lessons-only, EN/FR voices ${EN_VOICE} & ${FR_VOICE} at ${VOICE_RATE}, EN/FR/ZH sentence-matched subtitles, ${SCENE} scene), gaps, 2-4 concepts, plan, and open questions with recommended answers.
Do NOT edit anything else. End your final message with STAGE_1_DONE."

  run_vibe "stage1_audit" "$CLONE" "$PROMPT" "$MODEL_S1"
  if (( !DRY_RUN )); then
    [[ -f "${MOD}/UPGRADE_NOTES.md" ]] || { echo "GATE FAILED: UPGRADE_NOTES.md missing"; exit 1; }
    check_clone_boundaries
    echo "  [OK] Stage 1 verified"
  fi
  pause_if_requested "Review ${MOD}/UPGRADE_NOTES.md."
fi

# --- Stage 2: Content & Goldens ---
if should_run "2"; then
  PROMPT="Use skill lab-upgrade for Stage 2 (lessons-only).
Read ${MOD}/UPGRADE_NOTES.md first. ${MAP_READ} ${GATE0_READ} Write the checker in ${MOD}/examples/*_check.py (exact rules, --show, --impl, --vs-node, --json for the ${SCENE} scene; the ${SCENE} scene's --json data format is specified in ${SK_AN}/reference/storyboard.md — read its \"${SCENE}\" scene section and emit EXACTLY that format), extra examples, wrong/ implementations, EXAMPLES.md, quiz.json, CHECKLIST.md, README.md, and assets/_demo.sh. Every number must come from the checker. Prove a wrong --impl fails. Update UPGRADE_NOTES.md. End your final message with STAGE_2_DONE."

  run_vibe "stage2_content" "$CLONE" "$PROMPT" "$MODEL_S2"
  if (( !DRY_RUN )); then
    CHECKER=$(find "${MOD}/examples" -maxdepth 1 -name "*_check.py" | head -n 1)
    [[ -n "$CHECKER" ]] || { echo "GATE FAILED: No *_check.py found in ${MOD}/examples"; exit 1; }
    ( cd "$MOD" && "$PY" -B "$CHECKER" && "$PY" -B "$CHECKER" --vs-node )
    check_clone_boundaries
    echo "  [OK] Stage 2 verified ($CHECKER)"
  fi
fi

# --- Stage 3: Script in Parts & Lesson Plans ---
if should_run "3"; then
  PROMPT="Use skill lab-upgrade for Stage 3 (lessons-only, no classic video).
Read ${MOD}/UPGRADE_NOTES.md first. ${MAP_READ} Rewrite ${MOD}/transcript.md (teacher format, ${PARTS} parts of 1-2 min, hook + Pause and guess, 1100-1300 spoken words, one idea per sentence, short sentences, numbers in words, lint clean). Do NOT build figures, slides, PDF, audio or video.
Read ${SK_AN}/reference/storyboard.md (${SCENE} section) and write ${NOTES_DIR}/LESSON_PLANS.md naming ONLY existing engine features (put missing features under Wishes for the engine).
Write ${NOTES_DIR}/stage3_facts.py checking every spoken number against the checker JSON and run it until all PASS. Update UPGRADE_NOTES.md. End your final message with STAGE_3_DONE."

  run_vibe "stage3_script" "$CLONE" "$PROMPT" "$MODEL_S3"
  if (( !DRY_RUN )); then
    "$PY" -B "${SK_UP}/scripts/lint_transcript.py" "${MOD}/transcript.md"
    [[ -f "${NOTES_DIR}/LESSON_PLANS.md" ]] || { echo "GATE FAILED: LESSON_PLANS.md missing"; exit 1; }
    [[ -f "${NOTES_DIR}/stage3_facts.py" ]] && ( cd "$MOD" && "$PY" -B "${NOTES_DIR}/stage3_facts.py" )
    check_clone_boundaries
    echo "  [OK] Stage 3 verified"
  fi
  pause_if_requested "Review ${MOD}/transcript.md and ${NOTES_DIR}/LESSON_PLANS.md."
fi

# --- Stage 4: Browser Lab ---
if should_run "4"; then
  PROMPT="Use skill lab-upgrade for Stage 4 (lessons-only).
Read ${MOD}/UPGRADE_NOTES.md first. ${MAP_READ} ${GATE0_READ} Rebuild ${CLONE}/${TOOL_REL} as pure model + strings + UI with the challenge count and interaction shell required by the canonical 'Interactive Lab UX v2' standing rule in ${SK_AU}/SKILL.md (read it FIRST and follow ALL items 1-11 exactly; the canonical rule — ≤ 5 progressive video-aligned challenges — wins over any older inline count text; if you notice a conflict, follow the canonical rule and record it in UPGRADE_NOTES.md) — challenges that check what the learner builds (0 pass on load, preset, or study reveal), matching the script numbers. Domain-adaptation rule (canonical, ${SK_AU}/SKILL.md section 'Interactive Lab UX v2'): keep the shell, nav, 5-step structure, tutorial, hints, and gates UNIFORM; adapt the interactive board/mechanics NATIVELY to this lesson's subject and animator scene — never copy another lab's board verbatim. The lab must also ship the interactive pedagogy widgets required by the standing rules: read ${SK_AU}/SKILL.md section Standing UI requirements item 1 FIRST and follow it exactly (widgets as PURE VIEWS of the model, never touching challenge state / anti-gaming invariants; every widget string in the strings module + FR same-shape copy; Lab 02 reference implementation: ${WORKSPACE}/eda-legalization-module-lab2 platform/tools/site-row-model/). UX v2 items 9-11 (MANDATORY, added 2026-12-29): vendor ${SK_AU}/reference/spotlight-tour.js into the lab source (copy it next to the lab JS — built docs must be self-contained), wire a numbered Spotlight Tutorial (first-visit auto-open persisted per lab in localStorage[<lab>-tour-done], dimmed backdrop + accent focus ring + anchored popover with n/N counter, Skip/Esc/Back/Next/Done, persistent '? Tour' redo button in the lab HUD, 4-6 steps covering step bar + board + controls + primary action + verdict panel + Reset/Hint/Sandbox, pure UI — never touches the model or userActed, attaches to document.body, tour copy must NOT contain the placeholder phrases 'pick a challenge'/'choose a step'/'select a step'/'pick one') AND Smart Contextual Action Hints (#context-hint region, hidden by default, data-kind info|warn|ok, shown ONLY on failed primary action / blocked action / meaningful board edit / step clear — NEVER on trivial actions like hover/theme/language/tour; additive UI only). All tour + hint strings live in the lab strings module (EN/FR/ZH same-shape). UX v2 item 11 (MANDATORY, added 2026-12-29): ALSO vendor ${SK_AU}/reference/step1-walkthrough.js into the lab source and wire a Step 1 Guided Walkthrough for this lab's OWN Problem 1 (read the canonical item 11 in ${SK_AU}/SKILL.md FIRST and follow it exactly) — numbered resolution steps 1/K..K/K highlighting the exact board elements (goal, starter board, the required action, the verdict/rules, why the final verdict passes), a 'Guide me (Step 1)' entry button visible only while Step 1 is active, an optional 'Start Step 1 guide' CTA on the last tour card (spotlight-tour.js per-step cta), Skip/Esc at any step, a PASS-THROUGH backdrop (pointer-events:none — the learner can act on the board while reading), pure UI that NEVER calls a model mutation or sets userActed (stepping through must never auto-pass Step 1), and a 'Redo without guide' button on the final card + persistently on Step 1 after finishing (localStorage[<lab>-guide-done]=done) that closes the guide, resets Step 1 to its untouched starter board and clears Step 1's solved badge so the learner can solve Problem 1 completely unassisted; all guide strings in the lab strings module under a guide namespace (EN/FR/ZH same-shape, exact placeholder parity); the same spotlight-tour-disabled audit kill-switch hides the entry points. Lab stylesheet declares the canonical shell tokens from ${SK_AN}/reference/shell-tokens.css VERBATIM (dark + light). Write tests/test_model_vs_checker.py and tests/test_lab_playwright.py (positive + negative cases, PLUS checks for every widget, PLUS tour auto-open/walk/dismiss/persist/redo + contextual-hint show/hide assertions + Step 1 walkthrough open/walk/never-auto-pass/redo-reset/solve-unassisted assertions, PLUS WCAG >= 4.5:1 contrast probes in BOTH themes including state-driven badges) and run both with ${PY} until 0 FAIL. No screenshot recapture, no deck. Update UPGRADE_NOTES.md. End your final message with STAGE_4_DONE."

  run_vibe "stage4_lab" "$CLONE" "$PROMPT" "$MODEL_S4"
  if (( !DRY_RUN )); then
    ( cd "$CLONE" && "$PY" -B "${TOOL_REL}/tests/test_model_vs_checker.py" && "$PY" -B "${TOOL_REL}/tests/test_lab_playwright.py" )
    check_clone_boundaries
    echo "  [OK] Stage 4 verified"
  fi
fi

# --- Stage 5: Bilingual Site + ZH Subtitles ---
if should_run "5"; then
  PROMPT="Use skill lab-upgrade for Stage 5 (lessons-only site).
Read ${MOD}/UPGRADE_NOTES.md and ${SK_UP}/reference/site-template.md (Lessons-only section).
Model routing (canonical: ${SK_AU}/SKILL.md section Model Routing): this session runs on Flash and keeps ALL build, code, checkpoint and debugging work here. Delegate ONLY purely mechanical localization to the lab-localizer subagent (agent config lab-localizer, model mistral-5-0-flash-fast): the FR transcript/EXAMPLES/quiz/lab-strings copies, the ZH transcript and the same-shape ZH UI strings. Integrate and verify their output yourself (check_sentences.py EN=FR=ZH, tools/test_site.py, tools/test_lab_site.py).
Create ${SITE} from ${WORKSPACE}/${TEMPLATE_SITE} (fresh git init -b main, no old docs/.cache/build/lessons). Adapt build_site.py, strings, FR transcript/EXAMPLES/quiz/lab strings, and ZH transcript (i18n/zh/${MODULE}/transcript.md). FULL TRILINGUAL BAR (auto-lab Gate 4, proven in ${WORKSPACE}/eda-global-routing-lesson06): build the ZH shell docs/zh/ (page + lab + lessons player), a same-shape ZH copy in the lab strings module, the EN | FR | 中文 switcher on every shell (rewrites the URL language segment, preserves the theme), and extend tools/test_site.py with ZH checks mirroring the EN/FR ones. Add/run tools/check_sentences.py until EN=FR=ZH per slide. UI requirements: read ${SK_AU}/SKILL.md sections 'Standing UI requirements' item 2, 'Standing unified UI layout rules', AND 'Stage 4/5/6 template defaults' FIRST and follow them exactly. SPECIFICALLY: (1) declare the canonical shell tokens from ${SK_AN}/reference/shell-tokens.css VERBATIM in site_src/page.css AND the lab stylesheet (dark + light, WCAG >= 4.5:1); (2) bidirectional top nav on ALL 3 surfaces — Home <-> Animated Lessons player <-> Interactive Lab — with plain <a href> links that resolve, plus EN/FR/ZH switcher + synced theme toggle on every surface (player top bar carries the --next-url lab link via build_player.py; lab chrome links the player directly at ../../lessons/index.html, NOT via a home#lessons anchor); (3) wide player wrap with rounded card + padded title block; Light/Dark toggle persisted in localStorage site-theme, labelled per language, synced live into every iframe via the storage event; Part 1 auto-load on the first visit with no click. Wire ALL hard gates into tools/test_site.py at scaffold time (NOT post-hoc): check_section_parity.py, check_bidirectional_nav.py, check_lab_initial_state.py, check_theme_parity.py, check_spotlight_tutorial.py — copy the wiring pattern from ${WORKSPACE}/eda-lvs-module-lab7/tools/test_site.py (the Lab 07 reference). tools/test_lab_site.py must check the lab widgets in EN/FR/ZH plus the spotlight tutorial + contextual hints. Build with ${PY} build_site.py --repo ${CLONE}, serve docs on 127.0.0.1:8090 with ${SK_AN}/scripts/serve.py, run tools/test_site.py and tools/test_lab_site.py until 0 failed, then stop serve.py. Shell plumbing (mandatory, added 2026-12-24): after copying the template, run ${PY} ${SK_AU}/scripts/patch_shell_v5110.py ${SITE} (idempotent; adds the lesson-animator v5.11.0 iframe allow chain + allowfullscreen, the pseudo-fs relay listener, the guarded height auto-sizer and the page.css landscape-theater block — see ${SK_UP}/reference/site-template.md Lessons-only Add and ${SK_AN}/reference/site-integration.md last section) and rebuild; viewport_audit.py is a hard gate after Stage 5b and at Stage 6 and fails a shell without it. Do not push. Update UPGRADE_NOTES.md. End your final message with STAGE_5_DONE."

  run_vibe "stage5_site" "$WORKSPACE" "$PROMPT" "$MODEL_S5"
  if (( !DRY_RUN )); then
    (
      cd "$SITE"
      "$PY" -B tools/check_sentences.py
      "$PY" -B build_site.py --repo "$CLONE"
      "$PY" "${SK_AN}/scripts/serve.py" docs 8090 >/dev/null 2>&1 &
      SRV_PID=$!
      trap 'kill "$SRV_PID" 2>/dev/null || true' EXIT
      sleep 1
      "$PY" -B tools/test_site.py
      "$PY" -B tools/test_lab_site.py
      # Hard gates (added 2026-12-29): run every Stage 5/6 hard check DIRECTLY,
      # not relying on the stage session having wired them into test_site.py.
      "$PY" -B "${SK_AU}/scripts/check_section_parity.py" docs \
        || { echo "GATE FAILED: check_section_parity.py"; exit 1; }
      "$PY" -B "${SK_AU}/scripts/check_bidirectional_nav.py" "$SITE" --docs docs --base http://127.0.0.1:8090 \
        || { echo "GATE FAILED: check_bidirectional_nav.py"; exit 1; }
      "$PY" -B "${SK_AU}/scripts/check_lab_initial_state.py" --base http://127.0.0.1:8090 --tool "$TOOL" \
        || { echo "GATE FAILED: check_lab_initial_state.py"; exit 1; }
      "$PY" -B "${SK_AU}/scripts/check_theme_parity.py" --base http://127.0.0.1:8090 --tool "$TOOL" \
        || { echo "GATE FAILED: check_theme_parity.py"; exit 1; }
      "$PY" -B "${SK_AU}/scripts/check_spotlight_tutorial.py" --base http://127.0.0.1:8090 --tool "$TOOL" \
        --storage-key "lab${LAB_NUM}-tour-done" \
        || { echo "GATE FAILED: check_spotlight_tutorial.py"; exit 1; }
      kill "$SRV_PID" 2>/dev/null || true
      trap - EXIT
    )
    echo "  [OK] Stage 5 verified (incl. all hard checks a-d + section parity)"
  fi
fi

# --- Stage 5b: Animated Lessons (1 fresh Vibe session per part) ---
if should_run "5b"; then
  PART_LIST=$(seq 1 "$PARTS")
  [[ -n "$ONLY_PART" ]] && PART_LIST="$ONLY_PART"

  for N in $PART_LIST; do
    STYLE_REF="Part 1: follow ${SK_AN}/examples/"
    (( N > 1 )) && STYLE_REF="follow ${SITE}/lessons/part-$((N-1))/storyboard.json and its README.md"
    AUDIT_NOTE=""
    if [[ "$N" == "$PARTS" ]]; then
      AUDIT_NOTE="5) This is the LAST part: before finishing, run ${PY} ${SK_AU}/scripts/viewport_audit.py ${SITE} --out ${NOTES_DIR}/logs/viewport_audit_stage5b and fix every failure (missing v5.11.0 shell plumbing: run ${PY} ${SK_AU}/scripts/patch_shell_v5110.py ${SITE}, rebuild with build_site.py --repo ${CLONE}, re-run) — viewport_audit.py is a hard gate after the part loop and at Stage 6."
    fi

    PROMPT="Use skill lesson-animator for Part ${N} of ${PARTS} of Lab ${LAB_NUM}, scene=${SCENE}.
Teacher clone: ${CLONE}. Site repo: ${SITE} (write lesson files there). Use ${PY} for all scripts and unset LD_LIBRARY_PATH before voice_build.py.
Read ${SK_AN}/reference/storyboard.md (${SCENE} section), design-rules.md, Part ${N} plan in ${NOTES_DIR}/LESSON_PLANS.md, and ${STYLE_REF}. ${MAP_READ}
Model routing (canonical: ${SK_AU}/SKILL.md section Model Routing): this session runs on Flash and keeps ALL storyboard design, Pause and Predict checkpoint placement, lesson code and debugging here. Delegate ONLY purely mechanical localization to the lab-localizer subagent (agent config lab-localizer, model mistral-5-0-flash-fast): FR/ZH narration sentence translation and UI string localization. Integrate and verify their output yourself (check_lesson.py 0 errors and 0 warnings on EN, FR and ZH).
1) Write lessons/part-${N}/storyboard.json and README.md. Include the mid-part Pause and Predict checkpoints required by ${SK_AU}/SKILL.md section Standing UI requirements items 3-4 — read them FIRST and follow them exactly (1-2 per part in addition to the closing question; each a NON-TRIVIAL PRE-REVEAL prediction placed BEFORE the narration reveals the answer; collision-free card positions so check_lesson.py stays at 0 warnings). Checkpoint mechanics (questions list, one question overlay per checkpoint, options, replies, Skip/Continue) are specified in ${SK_AN}/reference/storyboard.md, already referenced above.
2) Build EN & FR silent drafts with draft_timing.py + build_lesson.py, run check_lesson.py until 0 errors and 0 warnings.
3) Run voice_build.py (EN ${EN_VOICE}, FR ${FR_VOICE}, ZH ${ZH_VOICE}, --rate=${VOICE_RATE}, workdir .cache/voice; retry if edge-tts stalls), verify words=exact for all three, build ZH subs with subs_build.py, build final docs/lessons/part-${N}, docs/fr/lessons/part-${N} with --subs AND the ZH lesson page docs/zh/lessons/part-${N} with ZH voice (CJK anchors must resolve exactly like Latin ones), and run check_lesson.py on all three until 0 errors and 0 warnings. 4) Run build_player.py for all three languages (EN/FR/ZH players), rebuild site with build_site.py --repo ${CLONE}, serve docs on 8090, run tools/test_site.py (including its ZH checks), stop server. ${AUDIT_NOTE} Do not commit or push. End with STAGE_5B_PART_${N}_DONE.
"

    run_vibe "stage5b_part${N}" "$SITE" "$PROMPT" "$MODEL_S5B"
    if (( !DRY_RUN )); then
      (
        cd "$SITE"
        "$PY" -B "${SK_AN}/scripts/check_lesson.py" "docs/lessons/part-${N}/index.html" "docs/fr/lessons/part-${N}/index.html" "docs/zh/lessons/part-${N}/index.html"
      )
      echo "  [OK] Stage 5b Part ${N} verified (EN+FR+ZH check_lesson.py)"
    fi
  done
  # Hard gate (added 2026-12-24): full-part 5b runs must pass the viewport/fullscreen audit —
  # a shell without the v5.11.0 plumbing (allow chain, landscape theater, pseudo-fs relay) fails here.
  if (( !DRY_RUN )) && [[ -z "$ONLY_PART" ]]; then
    "$PY" -B "${SK_AU}/scripts/viewport_audit.py" "$SITE" --out "${NOTES_DIR}/logs/viewport_audit_stage5b" --port 8916 \
      || { echo "GATE FAILED: viewport_audit.py found viewport/fullscreen regressions after Stage 5b (logs in ${NOTES_DIR}/logs/viewport_audit_stage5b) — apply ${SK_AU}/scripts/patch_shell_v5110.py to ${SITE}, rebuild, and re-run this stage"; exit 1; }
    echo "  [OK] Stage 5b viewport audit passed"
  fi
fi

# --- Stage 6: Final Check & Hand-off ---
if should_run "6"; then
  PROMPT="Use skill lab-upgrade for Stage 6 (lessons-only).
Read ${MOD}/UPGRADE_NOTES.md first. Use ${PY}.
Verify git status in ${CLONE} (only ${MOD_REL} and ${TOOL_REL}). Rebuild ${SITE}, serve docs on 127.0.0.1:8090, rerun tools/test_site.py and tools/test_lab_site.py (which must include ALL hard checks wired at Stage 5: check_section_parity.py, check_bidirectional_nav.py, check_lab_initial_state.py, check_theme_parity.py, check_spotlight_tutorial.py), stop the server. Run ${PY} ${SK_AU}/scripts/viewport_audit.py ${SITE} --out ${NOTES_DIR}/logs/viewport_audit_stage6 and fix every failure before hand-off (missing v5.11.0 shell plumbing: run ${PY} ${SK_AU}/scripts/patch_shell_v5110.py ${SITE}, rebuild, re-run) — it is a hard gate below. Write ${SITE}/WHAT_CHANGED.md and update ${SITE}/ai-workflow/README.md. Write ${SITE}/HOW_IT_WAS_MADE.md (mandatory Gate 5 provenance deliverable, five sections per ${SK_AU}/SKILL.md): assemble the skeleton with ${PY} ${SK_AU}/scripts/write_provenance.py --site ${SITE} --notes ${NOTES_DIR} --clone ${CLONE} --course ${COURSE} --module ${MODULE} --tool ${TOOL} --lab ${LAB_NUM} --scene ${SCENE} and complete every TODO placeholder (never leave a TODO in the committed doc). Copy UPGRADE_NOTES.md to ${NOTES_DIR}/UPGRADE_NOTES.md and delete it from ${MOD}. Do NOT commit or push. End with STAGE_6_DONE."

  run_vibe "stage6_final" "$WORKSPACE" "$PROMPT" "$MODEL_S6"
  if (( !DRY_RUN )); then
    check_clone_boundaries
    [[ -f "${SITE}/WHAT_CHANGED.md" ]] || { echo "GATE FAILED: WHAT_CHANGED.md missing"; exit 1; }
    [[ -f "${SITE}/HOW_IT_WAS_MADE.md" ]] || { echo "GATE FAILED: HOW_IT_WAS_MADE.md missing (provenance deliverable)"; exit 1; }
    # Hard gate (added 2026-12-24): no site passes the pipeline with viewport/fullscreen regressions.
    "$PY" -B "${SK_AU}/scripts/viewport_audit.py" "$SITE" --out "${NOTES_DIR}/logs/viewport_audit_stage6" --port 8917 \
      || { echo "GATE FAILED: viewport_audit.py found viewport/fullscreen regressions (logs in ${NOTES_DIR}/logs/viewport_audit_stage6) — apply ${SK_AU}/scripts/patch_shell_v5110.py to ${SITE}, rebuild, and re-run Stage 6"; exit 1; }
    echo "  [OK] Stage 6 viewport audit passed"
    # Hard gates (added 2026-12-29): re-run every Stage 5/6 hard check directly at hand-off.
    (
      cd "$SITE"
      "$PY" "${SK_AN}/scripts/serve.py" docs 8090 >/dev/null 2>&1 &
      SRV_PID=$!
      trap 'kill "$SRV_PID" 2>/dev/null || true' EXIT
      sleep 1
      "$PY" -B "${SK_AU}/scripts/check_section_parity.py" docs \
        || { echo "GATE FAILED: check_section_parity.py at Stage 6"; exit 1; }
      "$PY" -B "${SK_AU}/scripts/check_bidirectional_nav.py" "$SITE" --docs docs --base http://127.0.0.1:8090 \
        || { echo "GATE FAILED: check_bidirectional_nav.py at Stage 6"; exit 1; }
      "$PY" -B "${SK_AU}/scripts/check_lab_initial_state.py" --base http://127.0.0.1:8090 --tool "$TOOL" \
        || { echo "GATE FAILED: check_lab_initial_state.py at Stage 6"; exit 1; }
      "$PY" -B "${SK_AU}/scripts/check_theme_parity.py" --base http://127.0.0.1:8090 --tool "$TOOL" \
        || { echo "GATE FAILED: check_theme_parity.py at Stage 6"; exit 1; }
      "$PY" -B "${SK_AU}/scripts/check_spotlight_tutorial.py" --base http://127.0.0.1:8090 --tool "$TOOL" \
        --storage-key "lab${LAB_NUM}-tour-done" \
        || { echo "GATE FAILED: check_spotlight_tutorial.py at Stage 6"; exit 1; }
      # check_lesson.py on EVERY built lesson page in EVERY language (incl. §3b/§6/§7)
      for part_dir in docs/lessons/part-*/ docs/fr/lessons/part-*/ docs/zh/lessons/part-*/; do
        [[ -f "${part_dir}index.html" ]] && "$PY" -B "${SK_AN}/scripts/check_lesson.py" "${part_dir}index.html" \
          || { echo "GATE FAILED: check_lesson.py on ${part_dir}"; exit 1; }
      done
      # Last-question regression gate (parallel, all languages)
      "$PY" -B "${SK_AU}/scripts/test_last_question_parallel.py" "$SITE" \
        || { echo "GATE FAILED: test_last_question_parallel.py at Stage 6"; exit 1; }
      kill "$SRV_PID" 2>/dev/null || true
      trap - EXIT
    )
    echo "  [OK] Stage 6 all hard checks passed"
    echo "  [OK] Stage 6 verified — ready for your final git commit & push!"
    echo "  [NEXT] Orchestrator: run Gate 6 auto-publish, then the read-only Post-Publish Debrief (see ${SK_AU}/SKILL.md)."
  fi
fi
