#!/usr/bin/env python3
"""Hard check (a): bidirectional navigation on a lessons-only lab site.

Standing rule (auto-lab SKILL.md, "Stage 5/6 hard checks", added 2026-12-28 after the
learn_lvs Lab 07 nav audit): on EVERY language, the three surfaces — Home
(docs/<lang>/index.html), the Animated Lessons player (docs/<lang>/lessons/index.html)
and the Interactive Lab (docs/<lang>/tools/<tool>/index.html) — must link to EACH OTHER
with plain <a href> links that resolve (HTTP 200 on the static site = the target file
exists under docs/), and each surface must expose the EN/FR/ZH language switcher and a
theme toggle (a control that writes localStorage["site-theme"]).

Static mode (default): resolves every href relative to its page and asserts the target
file exists under docs/ — equivalent to 200 for a static host, no server needed.
Live mode (--base http://127.0.0.1:PORT): additionally requests every link and asserts
HTTP 200 (use with lesson-animator/scripts/serve.py for Range support).

Usage:
    python3 check_bidirectional_nav.py <site-repo> [--docs docs] [--base URL] [-v]

Exit 0 = all pass, 1 = any failure. Prints one line per check.
"""
from __future__ import annotations

import argparse
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

LANG_DIRS = {"en": "", "fr": "fr", "zh": "zh"}


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links: list[str] = []          # <a href>
        self.iframes: list[str] = []         # <iframe src>
        self.buttons: list[dict] = []       # <button ...> attrs
        self.scripts: list[str] = []        # inline script bodies
        self._in_script = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag == "iframe" and a.get("src"):
            self.iframes.append(a["src"])
        elif tag == "button":
            self.buttons.append(a)
        elif tag == "script" and not a.get("src"):
            self._in_script = True
            self.scripts.append("")

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_script = False

    def handle_data(self, data):
        if self._in_script and self.scripts:
            self.scripts[-1] += data


def parse_page(path: Path) -> LinkParser:
    p = LinkParser()
    p.feed(path.read_text(encoding="utf-8"))
    return p


def resolve(page: Path, docs: Path, href: str) -> Path | None:
    """Resolve href relative to page; return the target file under docs/ or None if unsafe/external."""
    if href.startswith(("http://", "https://", "//", "mailto:", "data:", "#")):
        return None
    target = href.split("#")[0].split("?")[0]
    if not target:
        return None
    if target.startswith("/"):
        return None  # root-absolute: 404 on GitHub Pages project sites
    out = (page.parent / target).resolve()
    try:
        out.relative_to(docs.resolve())
    except ValueError:
        return None
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("site", type=Path)
    ap.add_argument("--docs", default=None, type=Path)
    ap.add_argument("--base", default=None, help="live base URL, e.g. http://127.0.0.1:8090 (optional)")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    site = args.site.resolve()
    docs = (args.docs or site / "docs").resolve()
    failures: list[str] = []
    checks = 0

    def check(name: str, ok: bool, detail: str = ""):
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{name}: {detail}")
        if args.verbose or not ok:
            print(f"{'ok  ' if ok else 'FAIL'} {name}{(' — ' + detail) if detail else ''}")

    def fetch(url: str) -> int | None:
        try:
            req = urllib.request.Request(url, method="HEAD")
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.status
        except Exception:
            try:
                with urllib.request.urlopen(url, timeout=15) as r:
                    return r.status
            except Exception as e:  # noqa: BLE001
                return getattr(e, "code", None)

    # discover the tool dir name from docs/<lang>/tools/*/index.html
    tools = sorted({p.parent.name for p in docs.glob("*/tools/*/index.html")} | {p.parent.name for p in docs.glob("tools/*/index.html")})
    if not tools:
        print("FAIL no lab page found under docs/*/tools/*/index.html")
        return 1
    tool = tools[0]

    for lang, sub in LANG_DIRS.items():
        lang_root = docs / sub
        home = lang_root / "index.html"
        player = lang_root / "lessons" / "index.html"
        lab = lang_root / "tools" / tool / "index.html"
        for name, page in (("home", home), ("player", player), ("lab", lab)):
            if not page.is_file():
                check(f"{lang}/{name} exists", False, str(page))
                continue
            check(f"{lang}/{name} exists", True)

        if not (home.is_file() and player.is_file() and lab.is_file()):
            continue

        pages = {"home": home, "player": player, "lab": lab}
        parsed = {k: parse_page(v) for k, v in pages.items()}

        def links_to(src: str, target: Path) -> list[str]:
            out = []
            for href in parsed[src].links:
                r = resolve(pages[src], docs, href)
                if r is not None and r == target.resolve():
                    out.append(href)
            return out

        def live_url(src: str, href: str) -> str:
            """Absolute URL of href as seen from the src page, under the live base."""
            rel_page = pages[src].relative_to(docs).parent.as_posix()
            page_url = args.base.rstrip("/") + "/" + (rel_page + "/" if rel_page != "." else "")
            return urllib.parse.urljoin(page_url, href)

        # --- bidirectional links between the three surfaces ---
        pairs = [("home", player, "player"), ("home", lab, "lab"),
                 ("player", home, "home"), ("player", lab, "lab"),
                 ("lab", home, "home"), ("lab", player, "player")]
        for src, target, tname in pairs:
            hrefs = links_to(src, target)
            check(f"{lang}: {src} links to {tname}", bool(hrefs), f"no <a href> resolves to {target.relative_to(docs)}")
            for h in hrefs:
                if args.base:
                    url = live_url(src, h)
                    code = fetch(url)
                    check(f"{lang}: {src} -> {tname} live 200 ({h})", code == 200, f"got {code} for {url}")

        # --- subpath safety: no root-absolute / protocol-relative hrefs; switcher links never external ---
        for src, p in parsed.items():
            bad = [h for h in p.links if h.startswith(("/", "//"))]
            check(f"{lang}: {src} links are relative (no root-absolute)", not bad, f"root-absolute: {bad[:3]}")
            # switcher links (data-lang) must never be external either
            html_text = pages[src].read_text(encoding="utf-8")
            ext_switch = re.findall(r'data-lang="[^"]*"[^>]*href="(?:https?:)?//[^"]*"|href="(?:https?:)?//[^"]*"[^>]*data-lang=', html_text)
            check(f"{lang}: {src} switcher links are not external", not ext_switch, f"{ext_switch[:2]}")

        # --- language switcher on every surface (links to the same surface in the other languages) ---
        for src, page in pages.items():
            rel = page.relative_to(lang_root)  # e.g. lessons/index.html or tools/<tool>/index.html or index.html
            ok_langs = []
            for other, osub in LANG_DIRS.items():
                if other == lang:
                    continue
                target = (docs / osub / rel).resolve()
                if any(resolve(page, docs, h) == target for h in parsed[src].links):
                    ok_langs.append(other)
            check(f"{lang}: {src} has EN/FR/ZH switcher", len(ok_langs) == 2, f"missing: {set(LANG_DIRS) - {lang} - set(ok_langs)}")

        # --- theme toggle on every surface (a control writing localStorage["site-theme"]) ---
        for src, page in pages.items():
            p = parsed[src]
            html_text = page.read_text(encoding="utf-8")
            has_btn = any(b.get("id") in ("theme-toggle", "chrome-theme-btn", "theme-btn", "pl-theme") for b in p.buttons)
            writes_key = 'localStorage' in html_text and "site-theme" in html_text
            check(f"{lang}: {src} exposes a theme toggle", has_btn and writes_key,
                  f"button={has_btn} site-theme wiring={writes_key}")

    print(f"\n{checks} checks, {len(failures)} failed")
    for f in failures:
        print("FAIL:", f)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
