# Skills Snapshot — eda-lvs-module-lab7 (Lab 07, device-match)

Clean, public-safe snapshot of the Mistral Vibe skills and pipeline runner used to build this lab.
Exported on 2026-12-29, refreshed the same day against the v5.14.1 skills commit. **ZERO TTS**: this
snapshot touches no files inside `docs/` and regenerates no media or lessons.

## Source

| What | Value |
|---|---|
| Source repo | `~/.vibe/skills/` (Mistral Vibe skills directory) |
| Source commit | **`37b7f2a0d7aff64ccc7f814bca7c87afb1cf5f8f`** (short: `37b7f2a`) |
| Source commit message | "lesson-animator v5.14.1: Questions toggle decoupling, mobile transport auto-hide, Lab 4 camera feel" |
| lesson-animator version | **5.14.1** (`VERSION` in `lesson-animator/scripts/build_lesson.py`) |
| Agent configs | `~/.vibe/agents/lab-engineer.toml`, `~/.vibe/agents/lab-localizer.toml` (not inside the skills git repo; copied verbatim) |
| Pipeline runner | `tools/run_lab.sh` from the build workspace (copied verbatim) |
| Export date | 2026-12-29 |

### Refresh history

| Snapshot | Skills commit | lesson-animator | What changed |
|---|---|---|---|
| Initial export (site commit `3c44d91`) | `ed3d373` | 5.14.0 | First public-safe export |
| **This refresh** | **`37b7f2a`** | **5.14.1** | 6 files updated, all in `lesson-animator/`: `SKILL.md`, `CHANGELOG.md` (v5.14.1 entry), `engine/lesson-engine.js` (Questions-toggle decoupling, mobile transport auto-hide, pattern-camera ease restore), `engine/lesson.css` (pill-style Questions toggle, transport auto-hide), `scripts/build_lesson.py` (`VERSION = "5.14.1"`), `scripts/check_lesson.py` (new §8a/§8b Playwright gates). Same sanitization rules re-applied; no other file differs from the source beyond the documented scrubs below. |

## Contents

| Path | What | Role in the Lab 07 build |
|---|---|---|
| `auto-lab/SKILL.md` | Orchestrator skill — standing rules, gates, model routing | Canonical rule source for all stages |
| `auto-lab/scripts/` | Gate scripts: `check_bidirectional_nav.py`, `check_lab_initial_state.py`, `check_theme_parity.py`, `check_spotlight_tutorial.py`, `check_section_parity.py`, `viewport_audit.py`, `test_last_question.py`, `test_last_question_parallel.py`, `patch_shell_v5110.py`, `write_provenance.py`, `check_runner_prompts.py`, `check_skill_descriptions.py`, `find_overflow.py`, `mobile_audit.py` | Hard gates at Stage 5/5b/6 |
| `auto-lab/scripts/gate0-harness/` | Gate 0 probe harness: `probe_core.mjs/.py`, `diff_dumps.py`, `antigame_probe.py` + `examples/lvs/` (the LVS probe set used for this lab) + `examples/compaction/` | Gate 0 Phase-1 audit (JS-vs-Python parity, anti-gaming) |
| `auto-lab/reference/spotlight-tour.js` | Reusable zero-dependency Spotlight Tutorial + contextual hint host | Vendored into `lab-src/spotlight-tour.js` (Lab UX v2 items 9–10) |
| `lesson-animator/SKILL.md` | Animated lesson skill — scenes, storyboard format, build steps (v5.14.1) | Stage 5b animated lessons |
| `lesson-animator/CHANGELOG.md` | Full dated engine history with measured metrics, incl. the v5.14.1 entry | Provenance record |
| `lesson-animator/engine/` | `lesson-engine.js` (6 scenes incl. `match`, engine v5.14.1), `lesson.css`, `lesson.html`, `player.html` | The lesson runtime |
| `lesson-animator/scripts/` | `build_lesson.py` (stamps `VERSION = "5.14.1"`), `build_player.py`, `check_lesson.py` (§3b/§6/§7/§8a/§8b gates), `voice_build.py`, `draft_timing.py`, `timing_from_vtt.py`, `subs_build.py`, `lessonlib.py`, `serve.py`, `record_mp4.py`, `prefetch_loop.sh`, `prefetch_voice.py` | Lesson build + check + voice pipeline |
| `lesson-animator/reference/` | `storyboard.md`, `design-rules.md`, `shell-tokens.css` (canonical Dark Silicon palette), `site-integration.md`, `mobile-ui-reference.css`, `voice-and-pacing.md` | Storyboard format + design system |
| `lesson-animator/examples/` | Worked examples per scene — `match-demo/` is the one used for Lab 07 | Scene reference implementations |
| `lab-upgrade/SKILL.md` | Stage-by-stage lab upgrade skill (v3.3) | Stage 1–6 session guidance |
| `lab-upgrade/PLAYBOOK.md` | Full Lab 03 build story with problems and fixes | Historical reference |
| `lab-upgrade/prompts.md` | Copy-paste prompts per stage | Stage session prompts |
| `lab-upgrade/reference/` | `content-recipe.md`, `pipeline-gotchas.md`, `site-template.md`, `testing.md`, `workflow.md` | Stage reference docs |
| `lab-upgrade/scripts/` | `audit_lab.py`, `lint_transcript.py`, `stage_tokens.py` | Stage 1/3 tooling |
| `agents/lab-engineer.toml` | Subagent config (Flash) — Gate 0/1/2/5 heavy engineering | Delegation target |
| `agents/lab-localizer.toml` | Subagent config (Flash-fast) — FR/ZH localization | Delegation target |
| `run_lab.sh` | Deterministic multi-stage pipeline runner | Launched by `/auto-lab`; spawns one fresh `vibe` session per stage |

## Security sanitization applied

The exported snapshot was scanned and sanitized for public safety. All changes below are
documentation/comment-only — no logic was altered.

| Issue found | Files affected | Fix applied |
|---|---|---|
| Absolute personal paths (`/home/<user>/...`) | `lesson-animator/scripts/prefetch_loop.sh`, `prefetch_voice.py`, `auto-lab/scripts/viewport_audit.py`, `find_overflow.py` | Replaced with `python3` / script-relative paths (`Path(__file__).resolve()`) |
| Personal workspace path (local `~/Documents/...` course directory) | All `.md` files across all three skills | Replaced with generic `~/eda-workspace` |
| Academic/personal context (university name, course code) | `lab-upgrade/PLAYBOOK.md` | Removed from header |
| VPN provider + location references (specific provider, regions, server cities) | `lab-upgrade/PLAYBOOK.md`, `lab-upgrade/reference/workflow.md`, `lab-upgrade/reference/site-template.md`, `lesson-animator/reference/voice-and-pacing.md`, `lesson-animator/scripts/voice_build.py`, `lesson-animator/scripts/build_lesson.py`, `lesson-animator/SKILL.md` | Generalized to "a VPN may be required depending on region" / "slow on some networks" / "for regions where Google Fonts is blocked" |
| Symlinks pointing outside the snapshot | `lesson-animator/lesson-animator`, `lab-upgrade/lab-upgrade` | Removed |

**Verified clean** (post-sanitization scan, re-run on this refresh):
- Zero absolute personal paths (`/home/`, `/Users/`) in file contents
- Zero academic/personal structure references
- Zero VPN provider / location references
- Zero secrets, API keys, tokens, or passwords (remaining `token` grep hits are CSS `--ds-*` design tokens and a `seekToken` JS variable — false positives)
- Zero symlinks, zero `.git/` directories, zero `__pycache__/` / `.pyc` files, zero audio/build caches, zero `.env` files
- Every file verified against the source commit: the only differences are the documented scrubs above
- 99 files, ~1.8 MB total

## How these skills fit together

See the "How the Skill & Pipeline Work" section in [`../HOW_IT_WAS_MADE.md`](../HOW_IT_WAS_MADE.md)
for the full pipeline narrative with direct links into this snapshot.
