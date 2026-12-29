# eda-lvs-module-lab7 — Lab 07 « Device match » (LVS for EDA), trilingual lessons-only site

GitHub Pages site for **Lab 07 (device matching)** of the `learn_lvs` course of
[yongfu-li/eda-learning](https://github.com/yongfu-li/eda-learning): five short animated lessons
(lesson-animator, `match` scene), an interactive browser lab, the Track A guide, a quiz and the full
transcript — in **English, French and Chinese** (`docs/`, `docs/fr/`, `docs/zh/`).

This is a **lessons-only** site: no slide video, no video parts, no subtitle files, no slide deck.
The teaching media are the animated lessons built by the lesson-animator skill (Stage 5b); the page
shows the player only once `docs/<lang>/lessons/index.html` exists.

## How this lab was built

This site was produced by a single `/auto-lab` prompt orchestrating a deterministic multi-stage
pipeline (Gate 0 audit → Stage 2 checker parity → Stage 4 Dark Silicon Lab UX v2 → Stage 5 trilingual
site → Stage 5b animated lessons → Stage 6 automated gates & publish). The full narrative, provenance
hashes, and verification evidence are in **[`HOW_IT_WAS_MADE.md`](HOW_IT_WAS_MADE.md)**, and a clean
public-safe snapshot of every skill file used is bundled in **[`skills/`](skills/)** (see
[`skills/SNAPSHOT.md`](skills/SNAPSHOT.md)).

## Layout

| Path | What |
|---|---|
| `build_site.py` | the builder: `python3 build_site.py --repo ../eda-learning-lab07` → `docs/` |
| `i18n/strings.py` + `strings_fr.json` + `strings_zh.json` | the page text in EN / FR / ZH (same key tree) |
| `i18n/fr/module03-01-device-match/transcript.md` | French narration (sentence-for-sentence with EN) |
| `i18n/fr/EXAMPLES.md`, `i18n/fr/quiz.json` | French Track A guide and quiz |
| `i18n/zh/module03-01-device-match/transcript.md` | Chinese narration (subtitles; native-reader check pending) |
| `i18n/zh/EXAMPLES.md`, `i18n/zh/quiz.json` | Chinese Track A guide and quiz |
| `site_src/` | the page template, styles, self-hosted fonts, quiz renderer |
| `tools/check_sentences.py` | EN = FR = ZH sentence count per slide (runs first in the build) |
| `tools/strings_shape.mjs` | the lab strings module carries same-shape en/fr/zh copies (build gate) |
| `tools/test_site.py` | Playwright test of the built site, EN + FR + ZH (theme toggle, language pill, quiz, downloads, lessons player gates, section parity) |
| `tools/test_lab_site.py` | Playwright test of the built lab in EN + FR + ZH (9 challenges, anti-gaming, the three pedagogy widgets, ban scans) |
| `tools/capture_lab.py` | lab screenshots for the landing page (`site_src/img/lab-<lang>.png`) |

The browser lab itself is self-contained and trilingual in the teacher clone
(`platform/tools/device-match/`: pure model + `device-match-strings.js` with `STRINGS = {en, fr, zh}`
+ UI); the build copies it into `docs/<lang>/tools/device-match/`, sets `<html data-lang>` and injects
the site chrome (brand, home/lessons links, the EN | FR | 中文 pill).

## Build, serve, test

```bash
/home/capeur/eda-venv/bin/python build_site.py --repo ../eda-learning-lab07
/home/capeur/eda-venv/bin/python ~/.vibe/skills/lesson-animator/scripts/serve.py docs 8090 &
/home/capeur/eda-venv/bin/python tools/test_site.py
/home/capeur/eda-venv/bin/python tools/test_lab_site.py
```

Serve `docs/` with lesson-animator's `serve.py`, not `python3 -m http.server` (only serve.py answers
Range requests, so lesson audio can seek). Stop the server by pid afterwards.

## Shell plumbing

The shell carries the lesson-animator v5.11.0 plumbing (iframe `allow="autoplay; fullscreen;
screen-wake-lock"` + `allowfullscreen`, the pseudo-fullscreen relay listener, the guarded height
auto-sizer, the page.css landscape-theater block) — applied with
`python3 ~/.vibe/skills/auto-lab/scripts/patch_shell_v5110.py <this repo>` (idempotent) and verified by
`viewport_audit.py` at Stage 6. The Light/Dark toggle persists in `localStorage["site-theme"]` and syncs
live into every iframe via the `storage` event; the EN | FR | 中文 pill rewrites the URL language segment
and preserves the theme.

## Status

Published — all pipeline stages done: EN/FR/ZH shells, the interactive lab, the five animated
lessons (lesson-animator v5.14.1, `match` scene), and all Stage 5/5b/6 gates green
(`HOW_IT_WAS_MADE.md` §4 has the full evidence table). The ZH transcript is machine translation:
a native reader must check it.
