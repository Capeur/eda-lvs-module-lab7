#!/usr/bin/env python3
"""One player page for all the parts of a lab's animated lessons.

It lists the built lesson pages of one language (<lessons>/part-N/index.html, made by build_lesson.py), plays the one
you pick in a frame, moves on to the next part when one ends or when its question card is answered (a countdown, can be
switched off; --next-delay seconds, 7 by default — 4 before v5.2), remembers the
finished parts, takes a link per part (index.html#part-3) and links to the same part in the other languages.

  python3 build_player.py --lessons docs/lessons --lang en --heading "Simulated annealing placement" \\
      --eyebrow "Lab 07 · animated lessons" --other fr=fr/lessons/index.html --other zh=zh/lessons/index.html \\
      --back ../index.html --next-url ../tools/sa-placement/index.html --next-label "Open the browser lab" \\
      --storage-key lab07-lessons
  python3 build_player.py --lessons docs/fr/lessons --lang fr --heading "..." --other en=../lessons/index.html ...

Each `--other LANG=URL` is read relative to the PARENT of `--lessons` (the site's docs/ dir: `fr/lessons/index.html`
for the EN player, `../lessons/index.html` for the FR player, ...) and is emitted as a STRICT RELATIVE path from the
player page itself (`docs/lessons/` -> `../fr/lessons/index.html`; `docs/fr/lessons/` -> `../../lessons/index.html`).
A leading "/" is rebased onto the docs dir, never emitted: GitHub Pages serves a project site under a subpath
(/<repo-name>/), so root-absolute links 404 there (v5.8.1 fix — the links used to be written verbatim, which broke
the in-player voice switcher on GitHub Pages).

The page has no library and makes no outside request (fonts come from part-1/fonts when that folder exists).
Since v5.3 the first part loads and renders on the very first visit (no #part-N link needed; before v5.3 a
landing-only visit downloaded no part page until one was picked). The page follows the site-wide light/dark
theme (localStorage "site-theme", see engine/player.html) and arms the next-part countdown on "answered" only
when the answered question was the part's last (v5.3 mid-part checkpoints must not advance the part).
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent / "engine"
T = {
    "en": {"part": "Part {n}", "parts": "Parts of the lesson", "links": "Other pages", "lesson": "Animated lesson", "prev": "Previous part", "next": "Next part",
           "auto": "Play the next part by itself", "nextUp": "Next:", "inSec": "starts in {s} s", "playNow": "Play it now", "stay": "Stay here",
           "end": "You have finished every part.", "back": "Back to the lab page", "voice": "Voice",
           "theme": "Switch the light / dark theme (remembered; also applies to the site and the lab)"},
    "fr": {"part": "Partie {n}", "parts": "Parties de la leçon", "links": "Autres pages", "lesson": "Leçon animée", "prev": "Partie précédente", "next": "Partie suivante",
           "auto": "Enchaîner la partie suivante", "nextUp": "Ensuite :", "inSec": "démarre dans {s} s", "playNow": "La lancer", "stay": "Rester ici",
           "end": "Vous avez terminé toutes les parties.", "back": "Retour à la page du lab", "voice": "Voix",
           "theme": "Basculer le thème clair / sombre (mémorisé ; s'applique aussi au site et au labo)"},
    "zh": {"part": "第 {n} 部分", "parts": "课程各部分", "links": "其他页面", "lesson": "动画课程", "prev": "上一部分", "next": "下一部分",
           "auto": "自动播放下一部分", "nextUp": "接下来：", "inSec": "{s} 秒后开始", "playNow": "立即播放", "stay": "留在此处",
           "end": "你已看完所有部分。", "back": "返回实验页面", "voice": "配音",
           "theme": "切换浅色 / 深色主题（已记住；同时应用于网站和实验）"},
}
LANG_NAMES = {"en": "English", "fr": "Français", "zh": "中文"}
FONTS = [("Fraunces", 700, "fraunces-latin-700-normal.woff2"), ("Source Sans 3", 400, "source-sans-3-latin-400-normal.woff2"),
         ("Source Sans 3", 600, "source-sans-3-latin-600-normal.woff2"), ("IBM Plex Mono", 400, "ibm-plex-mono-latin-400-normal.woff2")]


def meta(page: str, name: str) -> str | None:
    m = re.search(rf'<meta name="lesson:{name}" content="([^"]*)"', page)
    return html.unescape(m.group(1)) if m else None


def player_rel_url(lessons: Path, url: str) -> str:
    """v5.8.1 — subpath-safe URL for an `--other` voice-switcher link.

    The URL is interpreted relative to the PARENT of the --lessons folder (the site's docs/ dir); a leading "/"
    is rebased onto that dir, never emitted (GitHub Pages project pages live under /<repo-name>/, so a
    root-absolute href 404s there). The result is always a strict relative path from the player page itself,
    e.g. docs/lessons/ -> ../fr/lessons/index.html, docs/fr/lessons/ -> ../../lessons/index.html.
    """
    if "://" in url:  # a full URL to another origin is left untouched
        return url
    base, _, frag = url.partition("#")
    root = lessons.resolve().parent
    target = (root / base.lstrip("/")).resolve()
    rel = Path(os.path.relpath(target, lessons.resolve())).as_posix()
    if rel.startswith("/") or "://" in rel:
        print(f"--other {url!r} would not be subpath-safe relative ({rel!r})", file=sys.stderr)
        raise SystemExit(1)
    return rel + (f"#{frag}" if frag else "")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lessons", type=Path, required=True, help="folder that holds part-1/, part-2/, ... (built lesson pages)")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--heading", required=True, help="the big title of the player")
    ap.add_argument("--eyebrow", default="", help="small line above the title, e.g. 'Lab 07 · animated lessons'")
    ap.add_argument("--other", action="append", default=[], metavar="LANG=URL", help="the player of another language (repeat)")
    ap.add_argument("--back", help="link back to the lab page")
    ap.add_argument("--back-label")
    ap.add_argument("--next-url", help="where the button shown after the last part goes (e.g. the browser lab)")
    ap.add_argument("--next-label")
    ap.add_argument("--titles", type=Path, help='JSON list of part titles for this language, to replace the lesson pages\' own titles')
    ap.add_argument("--storage-key", default="lessons", help="localStorage prefix (finished parts, auto-continue)")
    ap.add_argument("--next-delay", type=int, default=7, metavar="S",
                    help="seconds of the next-part countdown shown after a part ends or its question card is answered (default 7; 4 before v5.2)")
    a = ap.parse_args()

    # v5.9.2 (2026-12-22, scripts-only): --back and --next-url are emitted VERBATIM into the player
    # (unlike --other, which player_rel_url rebases), so a one-level-too-deep value silently ships links
    # that work locally but 404 on GitHub Pages project sites (proven: learn_compaction Lab 06 FR/ZH
    # players shipped ../../index.html instead of ../index.html). Warn when a verbatim link does not
    # resolve to an existing file relative to the player page (a.lessons/index.html).
    for flag, val in (("--back", a.back), ("--next-url", a.next_url)):
        if not val:
            continue
        target = (a.lessons / val.split("#")[0]).resolve()
        if not target.exists():
            print(f"WARNING: {flag} {val!r} does not resolve to an existing file from the player page "
                  f"{a.lessons}/index.html (resolved: {target}). This flag is emitted verbatim — check the "
                  f"relative depth (from docs/<lang>/lessons/: shell = ../index.html, lab = ../tools/<tool>/index.html).",
                  file=sys.stderr)

    t = T.get(a.lang, T["en"])
    dirs = sorted((d for d in a.lessons.glob("part-*") if (d / "index.html").is_file()), key=lambda d: int(re.sub(r"\D", "", d.name) or 0))
    if not dirs:
        print(f"no part-N/index.html under {a.lessons}", file=sys.stderr)
        return 1
    titles = json.loads(a.titles.read_text(encoding="utf-8")) if a.titles else None
    parts, old = [], []
    # v5.1: the engine lives in one shared file next to the parts; the parts must reference it (and carry the
    # engine-version meta), and that file must hold the player hooks ("lessonCmd")
    eng = a.lessons / "lesson-engine.js"
    eng_txt = eng.read_text(encoding="utf-8") if eng.is_file() else ""
    for i, d in enumerate(dirs):
        page = (d / "index.html").read_text(encoding="utf-8")
        n = int(re.sub(r"\D", "", d.name))
        title, dur = meta(page, "title"), meta(page, "duration")
        if title is None or dur is None:
            old.append(d.name)
            title, dur = title or d.name, dur or "0"
        if "lessonCmd" not in eng_txt or 'src="../lesson-engine.js"' not in page or 'name="lesson:engine"' not in page:
            old.append(d.name)
        parts.append({"n": n, "src": f"{d.name}/index.html", "title": titles[i] if titles else title, "dur": float(dur)})
    if old:
        print(f"rebuild these parts with this version of build_lesson.py first (no shared lesson-engine.js / player hooks in them): {sorted(set(old))}", file=sys.stderr)
        return 1

    links = []
    if a.back:
        links.append(f'<a href="{html.escape(a.back)}" target="_top">← {html.escape(a.back_label or t["back"])}</a>')
    if a.other:
        links.append(f'<span class="lab">{html.escape(t["voice"])}</span>')
    links.append(f'<a aria-current="true">{html.escape(LANG_NAMES.get(a.lang, a.lang))}</a>')
    for o in a.other:
        code, _, url = o.partition("=")
        if not url:
            print(f"--other needs LANG=URL, not {o}", file=sys.stderr)
            return 1
        url = player_rel_url(a.lessons, url)  # v5.8.1: strict relative, never a leading "/" (GitHub Pages subpath)
        links.append(f'<a data-lang="{html.escape(code)}" data-base="{html.escape(url)}" href="{html.escape(url)}" lang="{html.escape(code)}">{html.escape(LANG_NAMES.get(code, code))}</a>')
    if a.next_url:
        # v5.14.0 tooling note (2026-12-28, learn_lvs Lab 07): the --next-url link (the interactive lab)
        # also lives in the TOP BAR, not only on the end screen — standing rule: home, player and lab
        # must link to each other bidirectionally. Emitted VERBATIM like --back/--next-url always are
        # (v5.9.2: relative to the player page, never root-absolute); target="_top" breaks out of the
        # shell iframe exactly like the back link.
        links.append(f'<a href="{html.escape(a.next_url)}" target="_top">{html.escape(a.next_label or t["next"])}</a>')
    fdir = dirs[0] / "fonts"
    faces = "".join(f"@font-face{{font-family:'{fam}';font-weight:{wt};font-style:normal;font-display:swap;src:url({dirs[0].name}/fonts/{fn}) format('woff2')}}"
                    for fam, wt, fn in FONTS if (fdir / fn).is_file())
    cfg = {"parts": parts, "t": t, "key": a.storage_key, "nextUrl": a.next_url, "nextLabel": a.next_label,
           "nextDelay": a.next_delay}   # v5.2: the next-part countdown in seconds (default 7)
    page = (ENGINE / "player.html").read_text(encoding="utf-8")
    for k, v in {"__LANG__": a.lang, "__TITLE__": html.escape(a.heading), "__FONTS__": faces, "__EYEBROW__": html.escape(a.eyebrow),
                 "__HEADING__": html.escape(a.heading), "__LINKS__": "".join(links), "__T_LINKS__": t["links"], "__T_PARTS__": t["parts"],
                 "__T_LESSON__": t["lesson"], "__T_AUTO__": t["auto"], "__T_PREV__": t["prev"], "__T_NEXT__": t["next"],
                 "__T_THEME__": t["theme"],
                 "__CONFIG__": json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/")}.items():
        page = page.replace(k, v)
    out = a.lessons / "index.html"
    out.write_text(page, encoding="utf-8")
    total = sum(p["dur"] for p in parts)
    print(f"{out}: {len(parts)} part(s), {total / 60:.1f} min in all, languages: {a.lang}" + "".join(f", {o.split('=')[0]}" for o in a.other))
    # Build manifest (tooling): exact invocation argv + UTC timestamp next to the player page.
    try:
        manifest = {
            "tool": "build_player.py",
            "argv": sys.argv[1:],
            "cwd": str(Path.cwd()),
            "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        (a.lessons / "build-cmd.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except Exception as e:
        print(f"warning: could not write build-cmd.json: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
