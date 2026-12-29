#!/usr/bin/env python3
"""Assemble the mandatory root HOW_IT_WAS_MADE.md (auto-lab Gate 5/6 provenance deliverable).

  python3 ~/.vibe/skills/auto-lab/scripts/write_provenance.py \
      --site <site_repo> --notes <tools/labNN-notes> --clone <teacher_clone> \
      [--course learn_x] [--module moduleNN-NN-name] [--tool name] [--lab NN] [--scene name] \
      [--force] [--print]

The auto-lab skill requires every lab repo to ship a root HOW_IT_WAS_MADE.md with exactly five
sections (see auto-lab/SKILL.md, Gate 6 "Provenance deliverable"). The runner's Stage 6 prompt asks
for it; this script assembles the skeleton and auto-fills everything that can be derived from the
workspace (skill commit hash, lesson-animator VERSION, Gate 0 audit pointer, stage-log list with the
model each stage ran on, verification command templates). Sections that need human judgment keep
clear TODO placeholders — the Stage 6 session (or the orchestrator at publish) must complete them
before the Gate 6 commit. Never overwrites an existing file unless --force is given.

Exit 0 = file written (or already present and no --force); 1 = usage/IO error.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

SKILLS = Path.home() / ".vibe" / "skills"


def git_skills_head() -> str:
    try:
        return subprocess.run(["git", "-C", str(SKILLS), "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return "unknown (git -C ~/.vibe/skills rev-parse HEAD failed)"


def lesson_animator_version() -> str:
    p = SKILLS / "lesson-animator" / "scripts" / "build_lesson.py"
    try:
        m = re.search(r'^VERSION\s*=\s*"([^"]+)"', p.read_text(encoding="utf-8"), re.M)
        return m.group(1) if m else "unknown"
    except Exception:
        return "unknown"


def infer_lab(notes: Path) -> str:
    m = re.match(r"lab(\d+)-notes", notes.name)
    return m.group(1).zfill(2) if m else "??"


def infer_course(clone: Path) -> str:
    try:
        out = subprocess.run(["git", "-C", str(clone), "sparse-checkout", "list"],
                             capture_output=True, text=True, check=True).stdout
        for line in out.splitlines():
            m = re.match(r"courses/(learn_[^/]+)/", line.strip())
            if m:
                return m.group(1)
    except Exception:
        pass
    return "learn_??"


def stage_log_rows(notes: Path) -> list[str]:
    rows = []
    logs = notes / "logs"
    if not logs.is_dir():
        return rows
    for f in sorted(logs.glob("*_stage*.log")):
        try:
            head = f.read_text(encoding="utf-8", errors="ignore").splitlines()[0]
        except Exception:
            head = ""
        m = re.search(r"stage=(\S+)\s+model=(\S+)", head)
        tag, model = (m.group(1), m.group(2)) if m else (f.stem, "?")
        rows.append(f"- `{f.name}` — stage `{tag}`, model `{model}`")
    return rows


def build_doc(a: argparse.Namespace) -> str:
    lab = a.lab or infer_lab(a.notes)
    course = a.course or infer_course(a.clone)
    head = git_skills_head()
    ver = lesson_animator_version()
    audit = a.notes / "GATE0_AUDIT.md"
    audit_line = ""
    if audit.is_file():
        first = next((l for l in audit.read_text(encoding="utf-8", errors="ignore").splitlines() if l.strip()), "")
        audit_line = f"Full report: `{audit}` ({len(audit.read_text(encoding='utf-8', errors='ignore').splitlines())} lines). Headline: {first}"
    else:
        audit_line = f"TODO: Gate 0 audit missing at `{audit}` — run the gate0-harness before Stage 1."
    logs = stage_log_rows(a.notes)
    logs_md = "\n".join(logs) if logs else "- TODO: no stage logs found under `logs/`."
    today = date.today().isoformat()
    return f"""# HOW_IT_WAS_MADE — {a.site.name} ({course} Lab {lab}{', ' + a.tool if a.tool else ''})

> Assembled {today} by `auto-lab/scripts/write_provenance.py`. Sections marked TODO must be completed
> by the Stage 6 session (or the orchestrator at publish) before the Gate 6 commit — the gate fails
> while any TODO placeholder remains.

## 1. Skill & Engine Provenance

- `~/.vibe/skills` git commit at publish time: **`{head}`** (`git -C ~/.vibe/skills rev-parse HEAD`).
- lesson-animator **`VERSION = "{ver}"`** (`~/.vibe/skills/lesson-animator/scripts/build_lesson.py`).
- Course `{course}`, module `{a.module or 'TODO'}`, tool `{a.tool or 'TODO'}`, **Lab {lab}**, scene `{a.scene or 'TODO'}`.
- Teacher clone `{a.clone}` — read-only source repo: never committed, branched or pushed.
- Voices / rate / curriculum map: TODO (copy from UPGRADE_NOTES.md section 0 and
  `tools/{course.replace('learn_', '')}-synthesis/CURRICULUM_MAP.md` if present).

## 2. Phase-1 Audit Findings (Gate 0 — read-only)

{audit_line}

TODO: summarize the confirmed findings here — curriculum boundaries enforced (N-1 bridge, N ownership,
N+1 ban), JS-vs-Python parity DELTAs caught at Gate 0, anti-gaming loopholes found and fixed
(upstream auto-pass count, setup-runs-the-task, constant-checking, state-mutating checks).

## 3. Build Pipeline

Stage sessions (fresh `vibe` session per stage, logs under `{a.notes}/logs/`):

{logs_md}

TODO: list the exact build commands per stage (canonical core/checker, interactive lab, trilingual
shells, Edge TTS voices/timings, lesson pages) — copy them from UPGRADE_NOTES.md.

## 4. Verification Evidence

TODO: record the exact commands and pass counts. Command templates:

```
python3 ~/.vibe/skills/lesson-animator/scripts/check_lesson.py docs/lessons/part-*/index.html docs/fr/lessons/part-*/index.html docs/zh/lessons/part-*/index.html
python3 <module>/examples/*_check.py && python3 <module>/examples/*_check.py --vs-node   # 0 DELTA
python3 <clone>/platform/tools/<tool>/tests/test_model_vs_checker.py
python3 <clone>/platform/tools/<tool>/tests/test_lab_playwright.py
cd {a.site} && python3 tools/check_sentences.py
cd {a.site} && python3 ~/.vibe/skills/lesson-animator/scripts/serve.py docs 8090 &  # then:
python3 tools/test_site.py && python3 tools/test_lab_site.py                       # 0 failed
python3 ~/.vibe/skills/auto-lab/scripts/check_section_parity.py {a.site}/docs       # EN/FR/ZH section parity
```

## 5. Skill Feedback Loop (Step 7)

TODO: what bug/pattern from this lab was folded back into `~/.vibe/skills/`, the resulting commit hash
(`git -C ~/.vibe/skills rev-parse HEAD` after the Step 7 commit), and the CHANGELOG entry. If Step 7 is
deliberately deferred (user instruction), say so here and record the hash once it lands.
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--site", type=Path, required=True, help="the lab site repo (HOW_IT_WAS_MADE.md goes at its root)")
    ap.add_argument("--notes", type=Path, required=True, help="the shared notes dir, e.g. tools/lab06-notes")
    ap.add_argument("--clone", type=Path, required=True, help="the teacher clone (read-only)")
    ap.add_argument("--course")
    ap.add_argument("--module")
    ap.add_argument("--tool")
    ap.add_argument("--lab")
    ap.add_argument("--scene")
    ap.add_argument("--force", action="store_true", help="overwrite an existing HOW_IT_WAS_MADE.md")
    ap.add_argument("--print", action="store_true", help="print the document instead of writing it")
    a = ap.parse_args()
    if not a.site.is_dir() or not a.notes.is_dir() or not a.clone.is_dir():
        print("error: --site/--notes/--clone must be existing directories", file=sys.stderr)
        return 1
    doc = build_doc(a)
    if a.print:
        print(doc)
        return 0
    out = a.site / "HOW_IT_WAS_MADE.md"
    if out.exists() and not a.force:
        print(f"{out} already exists (use --force to overwrite) — left untouched")
        return 0
    out.write_text(doc, encoding="utf-8")
    print(f"wrote {out} ({len(doc.splitlines())} lines) — complete the TODO sections before the Gate 6 commit")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
