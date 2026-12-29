#!/usr/bin/env python3
"""Pre-flight check: bare inner double-quotes inside run_lab.sh PROMPT strings.

Bug class (found 2026-12-21, learn_pattern_matching Lab 03 run): a stage prompt
written as a multi-line double-quoted bash string containing BARE inner `"`
characters terminates the string early; bash then parses the rest of the prompt
as shell commands and the runner dies with
`line N: <prompt text>: No such file or directory` (exit 127) before the stage
session even starts. `bash -n` does NOT catch it (the mangled parse is still
valid shell syntax), and the error text can be mistaken for a prompt problem.

Usage: python3 check_runner_prompts.py [path/to/run_lab.sh]
Exit 0 = clean, exit 1 = issues found (line numbers printed).

The scanner tracks PROMPT=" ... " blocks: a block opens at a line containing
`PROMPT="` and closes at a line whose last character is an unescaped `"`.
Any other unescaped `"` inside a block is reported.
"""
import re
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "run_lab.sh"
lines = open(path).read().split("\n")
in_prompt = False
issues = []
for i, ln in enumerate(lines, 1):
    if not in_prompt:
        m = re.search(r'PROMPT="', ln)
        if m:
            in_prompt = True
            rest = ln[m.end():]
            stripped = rest.rstrip()
            if stripped.endswith('"') and not stripped.endswith('\\"'):
                in_prompt = False  # single-line prompt
            else:
                for j, ch in enumerate(rest):
                    if ch == '"' and (j == 0 or rest[j - 1] != "\\"):
                        issues.append((i, "same-line-after-open"))
        continue
    stripped = ln.rstrip()
    if stripped.endswith('"') and not stripped.endswith('\\"'):
        body = stripped[:-1]  # closing quote excluded
        for j, ch in enumerate(body):
            if ch == '"' and (j == 0 or body[j - 1] != "\\"):
                issues.append((i, "inner-bare-quote"))
        in_prompt = False
    else:
        for j, ch in enumerate(ln):
            if ch == '"' and (j == 0 or ln[j - 1] != "\\"):
                issues.append((i, "inner-bare-quote"))

if issues:
    print(f"FAIL {path}: {len(issues)} bare inner quote(s) inside PROMPT strings:")
    for ln, kind in issues:
        print(f"  line {ln}: {kind}")
    print("Fix: escape every inner double-quote as \\\" inside PROMPT strings.")
    sys.exit(1)
print(f"OK {path}: no bare inner quotes in PROMPT strings")
sys.exit(0)
