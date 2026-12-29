#!/usr/bin/env python3
"""Pre-flight check: SKILL.md `description` frontmatter length <= 1024 chars.

Bug class (found 2026-12-21): a skill whose description exceeds 1024 characters
FAILS TO LOAD entirely — Vibe reports
`Failed to load: 1 validation error for SkillMetadata / description /
String should have at most 1024 characters` and the skill is unavailable to
every session (stage sessions included) until fixed. lesson-animator broke this
way when its description grew to 1042 chars while documenting the new pattern
scene; fixed by trimming to 862.

Usage: python3 check_skill_description.py [skills_dir]   (default ~/.vibe/skills)
Exit 0 = all descriptions within limit, exit 1 = violations printed.
"""
import re
import sys
from pathlib import Path

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / ".vibe" / "skills"
LIMIT = 1024
bad = []
for sk in sorted(root.glob("*/SKILL.md")):
    text = sk.read_text(encoding="utf-8")
    m = re.search(r"^description:\s*(.+)$", text, re.M)
    if not m:
        bad.append((sk, -1, "no description line"))
        continue
    n = len(m.group(1).strip())
    if n > LIMIT:
        bad.append((sk, n, "over limit"))
    print(f"{n:5d}  {sk.parent.name}")
if bad:
    print("\nFAIL:")
    for sk, n, why in bad:
        print(f"  {sk}: {n} chars ({why})")
    sys.exit(1)
print("\nOK: all skill descriptions within the 1024-char limit")
sys.exit(0)
