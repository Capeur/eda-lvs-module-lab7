#!/usr/bin/env python3
"""Trilingual section-parity check for auto-lab site shells (added 2026-12-24, learn_drc Lab 06).

  python3 ~/.vibe/skills/auto-lab/scripts/check_section_parity.py <site>/docs [--reference en]

Every language shell (index.html, fr/index.html, zh/index.html, ...) must carry the SAME set of major
sections — top-level <section id="..."> elements — as the reference language (default EN). In particular,
when the reference shell has the Track A / implement section and the quiz section, every other language
must have them too. learn_drc Lab 06 shipped a ZH shell without Track A / quiz (delegation-scope gap);
this gate fails on that build and passes once the sections are patched in.

Exit 0 = parity holds (missing language dirs are warnings, not failures); 1 = section mismatch.
Wire it into tools/test_site.py per lab-upgrade/reference/site-template.md.
"""
from __future__ import annotations

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

LANG_DIRS = {"en": "", "fr": "fr", "zh": "zh"}  # language -> subdir under docs/


class SectionIdParser(HTMLParser):
    """Collects id attributes of <section> elements (any depth — nested drift is drift too)."""

    def __init__(self) -> None:
        super().__init__()
        self.ids: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "section":
            d = dict(attrs)
            if d.get("id"):
                self.ids.append(str(d["id"]))


def section_ids(path: Path) -> set[str]:
    p = SectionIdParser()
    p.feed(path.read_text(encoding="utf-8", errors="ignore"))
    return set(p.ids)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("docs", type=Path, help="the built docs/ directory (contains index.html, fr/, zh/)")
    ap.add_argument("--reference", default="en", help="reference language (default: en)")
    a = ap.parse_args()
    docs = a.docs
    if not (docs / "index.html").is_file():
        print(f"FAIL: {docs}/index.html not found", file=sys.stderr)
        return 1

    shells: dict[str, Path] = {}
    for lang, sub in LANG_DIRS.items():
        p = docs / sub / "index.html" if sub else docs / "index.html"
        if p.is_file():
            shells[lang] = p
        else:
            print(f"warn: {lang} shell missing at {p} (skipped)")

    ref = a.reference
    if ref not in shells:
        print(f"FAIL: reference language {ref!r} shell not found", file=sys.stderr)
        return 1
    ref_ids = section_ids(shells[ref])
    print(f"reference [{ref}]: {len(ref_ids)} major sections: {sorted(ref_ids)}")
    if not ref_ids:
        print(f"warn: no <section id=...> markers found in the {ref} shell — older template? "
              "the parity check is VACUOUS on this site (passes trivially); do not trust it there")

    bad = 0
    for lang, path in sorted(shells.items()):
        if lang == ref:
            continue
        ids = section_ids(path)
        missing = sorted(ref_ids - ids)
        extra = sorted(ids - ref_ids)
        if missing or extra:
            bad += 1
            print(f"FAIL [{lang}] {path}: section parity broken vs [{ref}]")
            if missing:
                print(f"  missing sections: {missing}")
            if extra:
                print(f"  extra sections:   {extra}")
        else:
            print(f"ok   [{lang}] {path}: {len(ids)} sections match [{ref}]")

    if bad:
        print(f"\nsection parity FAILED ({bad} language shell(s) drifted from [{ref}])")
        return 1
    print("\nsection parity OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
