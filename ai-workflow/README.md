# AI Workflow — eda-lvs-module-lab7

This site repo was built by the **auto-lab** pipeline (`~/.vibe/skills/auto-lab/`) for
**learn_lvs Lab 07 « device-match »**, lessons-only variant (skill §2b).

## Pipeline stages (all complete)

| Stage | What | Log |
|---|---|---|
| 1 | Gate 0 audit (curriculum boundaries, JS/Python parity, anti-gaming) | `tools/lab07-notes/logs/…stage1_audit.log` |
| 2 | Content + goldens (`match_devices_check.py`, rules R1–R7, JS twin, wrong-impl matrix) | `…stage2_content.log` |
| 3 | Transcript rewrite (33 slides, 5 parts, 1,173 words) + `stage3_facts.py` | `…stage3_script.log` |
| 4 | Self-contained browser lab rebuild (`platform/tools/device-match/`) | `…stage4_lab.log` |
| 5 | Trilingual site (EN/FR/ZH shells + lab copies) | `…stage5_site.log` |
| 5b | 5 animated `match`-scene lessons (EN/FR voices −4 %, ZH subtitles) | `…stage5b_part{1..5}.log` |
| 6 | Final check + provenance docs (this stage) | `…stage6_final.log` |

## Key files

- `HOW_IT_WAS_MADE.md` — Gate 5 provenance deliverable (five sections).
- `WHAT_CHANGED.md` — concepts, files, challenges, tests, lessons, teacher findings.
- `build_site.py` — trilingual build into `docs/`.
- `tools/test_site.py`, `tools/test_lab_site.py` — Playwright verification suites.
- Teacher clone `../eda-learning-lab07` — read-only source; changes uncommitted for review.
- Notes `../tools/lab07-notes/` — Gate 0 audit, lesson plans, stage facts, UPGRADE_NOTES.md.

## Verification (all green)

- `tools/test_site.py`: 290 checks, 0 failed.
- `tools/test_lab_site.py`: 306 PASS, 0 FAIL.
- `viewport_audit.py`: 189 checks, 0 failed (hard gate).
- `tools/check_sentences.py`: EN = FR = ZH = 149 sentences over 33 slides.

## Not done (user action)

Commit and push this repo, enable GitHub Pages on `main` / `/docs`.
