#!/usr/bin/env python3
"""Build the trilingual (English / French / Chinese) Lab 07 GitHub Pages site (device match, LVS) into docs/.

    docs/            English page + English lab
    docs/fr/         French page + French lab
    docs/zh/         Chinese page + Chinese lab (language switch EN | FR | 中文 on every page)

This is a lessons-only site: there is no slide video, no video parts, no subtitles file, no slide deck. The media are
the animated lessons of the lesson-animator (docs/lessons/, docs/fr/lessons/, docs/zh/lessons/, one player with all
five parts), built by that skill, not here. They survive a rebuild, and the page shows the player (an iframe) only
when docs/<lang>/lessons/index.html exists, so the site builds before the first lesson is made.

Sources
    English: your eda-learning clone (with the Lab 07 upgrade applied)
        courses/learn_lvs/module03-01-device-match/   transcript, EXAMPLES.md, quiz.json, examples/
        platform/tools/device-match/                  interactive browser lab (tests/ is not copied)
    Lab source of truth: lab-src/ in THIS repo when present (vendored pattern — the clone stays
        read-only); build_site.py prefers lab-src/ over the clone's platform/tools/device-match/.
    French: this repo
        i18n/fr/module03-01-device-match/transcript.md  French narration (same sentences as the English one)
        i18n/fr/EXAMPLES.md, quiz.json                  Track A guide and quiz
        i18n/strings_fr.json                            French page text (same keys as EN)
    Chinese: this repo
        i18n/zh/module03-01-device-match/transcript.md  Chinese narration (subtitles; native-reader check pending)
        i18n/zh/EXAMPLES.md, quiz.json                  Track A guide and quiz
        i18n/strings_zh.json                            Chinese page text (same keys as EN)
    The browser lab speaks all three languages itself: platform/tools/device-match/device-match-strings.js carries
    STRINGS = {en, fr, zh} with identical key trees (checked at build time by tools/strings_shape.mjs); each built
    copy gets <html data-lang="..."> and the site chrome (brand, home/lessons links, EN | FR | 中文 pill) injected
    by copy_lab() below. i18n/strings.py holds the page text in the three languages.

The EN, FR and ZH transcripts must have the same number of sentences in every slide: tools/check_sentences.py runs
first and stops the build when they differ.

Usage (from this repo's root):
    python3 build_site.py --repo ../eda-learning-lab07

Needs: python3, node (to check the trilingual strings module), and `pip install markdown pillow`.
"""
from __future__ import annotations

import argparse
import html
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "site_src"
FR_ROOT = HERE / "i18n/fr"
ZH_ROOT = HERE / "i18n/zh"
FR_MODULE = FR_ROOT / "module03-01-device-match"
ZH_MODULE = ZH_ROOT / "module03-01-device-match"
MODULE_REL = Path("courses/learn_lvs/module03-01-device-match")
TOOL_REL = Path("platform/tools/device-match")
TOOL = "device-match"
STRINGS_JS = "device-match-strings.js"   # every word of the lab; one trilingual module (en/fr/zh same shape)
LAB_SRC = HERE / "lab-src"               # vendored lab source of truth (standing rule: site repo owns lab-src/)


def tool_dir(repo: Path) -> Path:
    """The lab source of truth: lab-src/ in this repo when present (vendored pattern — the teacher clone
    stays read-only), else the clone's platform/tools/device-match/."""
    if (LAB_SRC / "index.html").is_file():
        return LAB_SRC
    return repo / TOOL_REL

# The five lessons, as (first slide, last slide) of transcript.md (slides = narration sections; no PDF in this lab).
# Titles: i18n/strings.py (part_titles); the lessons themselves are in lessons/part-N/storyboard.json (Stage 5b).
PARTS = [(1, 7), (8, 16), (17, 20), (21, 25), (26, 33)]

sys.path.insert(0, str(HERE / "i18n"))
from strings import LANGS  # noqa: E402


FONTS = [  # self-hosted (fonts.googleapis.com is blocked or very slow in some regions)
    ("Source Sans 3", 400, "source-sans-3-latin-400-normal.woff2"),
    ("Source Sans 3", 600, "source-sans-3-latin-600-normal.woff2"),
    ("Source Sans 3", 700, "source-sans-3-latin-700-normal.woff2"),
    ("Fraunces", 500, "fraunces-latin-500-normal.woff2"),
    ("Fraunces", 700, "fraunces-latin-700-normal.woff2"),
    ("IBM Plex Mono", 400, "ibm-plex-mono-latin-400-normal.woff2"),
    ("IBM Plex Mono", 500, "ibm-plex-mono-latin-500-normal.woff2"),
]


def fontface_css(prefix: str) -> str:
    """@font-face rules pointing at docs/fonts/ (prefix = path from the CSS file)."""
    return "".join(
        f'@font-face{{font-family:"{fam}";font-style:normal;font-weight:{w};font-display:swap;'
        f'src:url("{prefix}{f}") format("woff2");}}\n'
        for fam, w, f in FONTS
    )


def webp(src: Path, dest: Path, width: int, quality: int = 82) -> None:
    """Resized WebP copy for fast page loads (the full PNG stays available)."""
    from PIL import Image

    im = Image.open(src).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "WEBP", quality=quality, method=6)


def die(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    raise SystemExit(1)


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- lessons (built by the lesson-animator)

def lessons_ready(out: Path) -> bool:
    """The player of the lessons (docs/<lang>/lessons/index.html) was built."""
    return (out / "lessons" / "index.html").is_file()


def lessons_html(t: dict, out: Path) -> tuple[str, str]:
    """(nav link, section) for the lesson player: both empty until the player exists. The section sits in a
    wide wrap (out of the narrow reading column) with a framed title block above the rounded player card.
    Carries the lesson-animator v5.11.0 shell plumbing (iframe allow chain + allowfullscreen, the guarded
    height auto-sizer and the pseudo-fullscreen relay listener) — do not remove those fragments."""
    if not lessons_ready(out):
        return "", ""
    # Direct link to the standalone player page (bidirectional nav standing rule: home <-> player <-> lab).
    # Relative to out/index.html the player is always at lessons/index.html (out = docs[/fr|/zh]).
    nav = f'<a href="lessons/index.html">{t["nav_lessons"]}</a>'
    section = (
        '<section id="lessons">\n'
        '    <div class="wrap wrap-wide">\n'
        '      <div class="card lessons-head">\n'
        f'        <h2>{t["lessons_h2"]}</h2>\n'
        f'        <p>{t["lessons_intro"]}</p>\n'
        '      </div>\n'
        '      <div class="card lessons-card">\n'
        f'        <iframe class="lesson-player" src="lessons/index.html" title="{esc(t["lessons_title"])}" allow="autoplay; fullscreen; screen-wake-lock" allowfullscreen '
        'style="width:100%;border:0;min-height:700px"></iframe>\n'
        '      </div>\n'
        '      <script>\n'
        'addEventListener("message", (e) => { const f = document.querySelector(".lesson-player");\n'
        '  if (f && e.source === f.contentWindow && e.data && e.data.lessonPlayer && e.data.ev === "height"\n'
        '      && !document.documentElement.classList.contains("pseudo-fs")\n'
        '      && !matchMedia("(orientation: landscape) and (max-height: 500px)").matches) f.style.height = e.data.h + 16 + "px"; });\n'
        '  addEventListener("message", (e) => { const f = document.querySelector(".lesson-player");\n'
        '    if (!f || e.source !== f.contentWindow || !e.data || e.data.type !== "lesson-pseudo-fs") return;\n'
        '    const on = !!e.data.active;\n'
        '    document.documentElement.classList.toggle("pseudo-fs", on);\n'
        '    f.classList.toggle("pseudo-fs", on); });\n'
        '      </script>\n'
        '    </div>\n'
        '  </section>')
    return nav, section


# ---------------------------------------------------------------- browser lab

def check_strings_shape(repo: Path) -> None:
    """The lab's strings module must carry en, fr and zh with identical key trees (same-shape copies)."""
    js = tool_dir(repo) / STRINGS_JS
    if not shutil.which("node"):
        die("node is needed to check the trilingual strings module")
    check = subprocess.run(["node", str(HERE / "tools/strings_shape.mjs"), str(js)], capture_output=True, text=True)
    if check.returncode:
        die(f"{TOOL_REL / STRINGS_JS} does not carry same-shape en/fr/zh strings:\n{check.stdout}{check.stderr}")


def copy_lab(repo: Path, out: Path, docs_root: Path, lang: str, t: dict) -> None:
    """Copy the self-contained lab into docs/<lang>/tools/device-match/ and inject the site chrome:
    <html lang/data-lang> for the language, the localized <title>, the brand/home/lessons links, the
    EN | FR | 中文 pill (same lab page in the other languages) and the site-theme storage listener.
    The lab UI itself is already trilingual (device-match-strings.js); nothing else is translated here."""
    tool = tool_dir(repo)
    dest_tool = out / "tools" / TOOL
    dest_tool.mkdir(parents=True, exist_ok=True)
    for f in tool.iterdir():  # files + instances/: tests/ (Playwright + model checks) stays in the course repo
        if f.is_file():
            shutil.copy2(f, dest_tool / f.name)
        elif f.is_dir() and f.name == "instances":
            shutil.copytree(f, dest_tool / "instances", dirs_exist_ok=True)
    assert not (dest_tool / "tests").exists()

    lab_dir = dest_tool
    home = os.path.relpath(out / "index.html", lab_dir)
    # Direct link to this language's lesson player (docs/<lang>/lessons/index.html) — bidirectional nav rule.
    lessons_url = os.path.relpath(
        docs_root / ("" if lang == "en" else lang) / "lessons" / "index.html", lab_dir
    )
    pill = {}
    for other in ("en", "fr", "zh"):
        other_dir = docs_root / ("" if other == "en" else other) / "tools" / TOOL / "index.html"
        pill[other] = os.path.relpath(other_dir, lab_dir)
    chrome = (
        '<nav class="site-chrome" aria-label="' + esc(t["langs_label"]) + '">\n'
        f'  <a class="brand" href="{home}">{esc(t["lab_brand"])}</a>\n'
        f'  <a href="{home}">{esc(t["lab_nav_home"])}</a>\n'
        f'  <a href="{lessons_url}">{esc(t["lab_nav_lessons"])}</a>\n'
        '  <span class="langs" role="group" aria-label="' + esc(t["langs_label"]) + '">\n'
        + "\n".join(
            f'    <a href="{pill[other]}" data-lang="{other}"' + (' class="on"' if other == lang else "") + '>'
            + {"en": "EN", "fr": "FR", "zh": "中文"}[other] + '</a>'
            for other in ("en", "fr", "zh"))
        + '\n  </span>\n'
        f'  <button type="button" id="chrome-theme-btn" class="chrome-theme" data-dark="{esc(t["theme_dark"])}"'
        f' data-light="{esc(t["theme_light"])}" aria-label="{esc(t["theme_label"])}"'
        f' title="{esc(t["theme_toggle_title"])}">{esc(t["theme_dark"])}</button>\n'
        '</nav>\n'
        '<script>\n'
        '(function () {\n'
        '  var KEY = "site-theme", root = document.documentElement, btn = document.getElementById("chrome-theme-btn");\n'
        '  function label() { if (btn) btn.textContent = root.dataset.theme === "dark" ? btn.dataset.light : btn.dataset.dark; }\n'
        '  label();\n'
        '  if (btn) btn.addEventListener("click", function () {\n'
        '    var next = root.dataset.theme === "dark" ? "light" : "dark";\n'
        '    try { localStorage.setItem(KEY, next); } catch (e) {}\n'
        '    root.dataset.theme = next; label();\n'
        '  });\n'
        '  // keep the chrome label in sync when ANY code flips data-theme (lab toggle, storage event)\n'
        '  new MutationObserver(label).observe(root, { attributes: true, attributeFilter: ["data-theme"] });\n'
        '})();\n'
        '</script>\n'
    )
    head_extra = (
        '<script>\n'
        'try { var __t = localStorage.getItem("site-theme"); if (__t === "dark" || __t === "light") document.documentElement.dataset.theme = __t; } catch (e) {}\n'
        'window.addEventListener("storage", function (e) { if (e.key === "site-theme") document.documentElement.dataset.theme = (e.newValue === "dark" || e.newValue === "light") ? e.newValue : ""; });\n'
        '</script>\n'
        '<style>\n'
        '.site-chrome{display:flex;flex-wrap:wrap;gap:.4rem 1rem;align-items:center;padding:.5rem 1rem;border-bottom:1px solid var(--border);background:var(--surface);font-size:.92rem}\n'
        '.site-chrome a{color:var(--muted);text-decoration:none}\n'
        '.site-chrome a:hover{color:var(--accent)}\n'
        '.site-chrome .brand{color:var(--ink);font-weight:600}\n'
        '.site-chrome .langs{display:inline-flex;border:1px solid var(--border);border-radius:999px;overflow:hidden;margin-left:auto}\n'
        '.site-chrome .langs a{padding:.15rem .7rem;min-width:2.6rem;text-align:center}\n'
        '.site-chrome .langs a.on{background:var(--ink);color:var(--bg)}\n'
        '.site-chrome .chrome-theme{font:inherit;font-size:.92rem;color:var(--muted);background:var(--surface);'
        'border:1px solid var(--border);border-radius:999px;padding:.15rem .7rem;cursor:pointer;min-height:32px}\n'
        '.site-chrome .chrome-theme:hover{color:var(--accent);border-color:var(--accent)}\n'
        '</style>\n'
    )
    page = (dest_tool / "index.html").read_text(encoding="utf-8")
    page = re.sub(r'<html lang="[^"]*" data-lang="[^"]*"', f'<html lang="{lang}" data-lang="{lang}"', page, count=1)
    page = re.sub(r"<title>.*?</title>", f"<title>{esc(t['lab_title'])}</title>", page, count=1, flags=re.S)
    page = page.replace("</head>", head_extra + "</head>", 1)
    page = page.replace('<div id="lab-root"></div>', chrome + '<div id="lab-root"></div>', 1)
    if 'class="site-chrome"' not in page:
        die(f"{lang}: could not inject the site chrome into the lab page (the lab changed in eda-learning?)")
    (dest_tool / "index.html").write_text(page, encoding="utf-8")
    # localized footer line under the lab root
    footer = f'<footer class="site-footer" style="padding:1rem;border-top:1px solid var(--border);color:var(--muted);font-size:.85rem">{t["lab_footer"]}</footer>\n'
    page = (dest_tool / "index.html").read_text(encoding="utf-8")
    page = page.replace("</body>", footer + "</body>", 1)
    (dest_tool / "index.html").write_text(page, encoding="utf-8")


# ---------------------------------------------------------------- page

def render_markdown(path: Path) -> str:
    import markdown

    return markdown.markdown(path.read_text(encoding="utf-8"), extensions=["tables", "fenced_code"])


def transcript_html(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    parts = []
    for title, body in re.findall(r"^## Slide \d+ — (.+?)\n(.*?)(?=^## Slide |\Z)", text, flags=re.S | re.M):
        body = re.sub(r"```.*?```", "", body, flags=re.S)
        body = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", body)
        body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
        paras = [p.strip() for p in body.split("\n\n") if p.strip()]
        parts.append(f"<h3>{esc(title)}</h3>" + "".join(f"<p>{esc(p)}</p>" for p in paras))
    return "\n".join(parts)


def check_sentences(repo: Path) -> None:
    """EN, FR and ZH have the same number of sentences in every slide (the subtitles of one language sit over the
    voice of another, sentence by sentence). Stops the build when they differ."""
    cs = load_module(HERE / "tools/check_sentences.py", "check_sentences")
    if cs.main(["--teacher", str(repo)]):
        die("the EN, FR and ZH transcripts do not have the same sentences per slide (see above)")


def build_language(repo: Path, out: Path, docs_root: Path, lang: str, base: str) -> dict:
    """Build one language into `out`. `base` is the path from `out` to the shared docs/ root."""
    t = LANGS[lang]
    en_module = repo / MODULE_REL
    transcript = {"en": en_module / "transcript.md", "fr": FR_MODULE / "transcript.md", "zh": ZH_MODULE / "transcript.md"}[lang]
    examples_md = {"en": en_module / "EXAMPLES.md", "fr": FR_ROOT / "EXAMPLES.md", "zh": ZH_ROOT / "EXAMPLES.md"}[lang]
    quiz_path = {"en": en_module / "quiz.json", "fr": FR_ROOT / "quiz.json", "zh": ZH_ROOT / "quiz.json"}[lang]

    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(transcript, out / "transcript.md")
    shutil.copy2(quiz_path, out / "quiz.json")

    # Lab screenshot (tools/capture_lab.py makes site_src/img/lab-<lang>.png from the built lab).
    lab_img = ""
    shot = SRC / "img" / f"lab-{lang}.png"
    if shot.is_file():
        (out / "img").mkdir(exist_ok=True)
        shutil.copy2(shot, out / "img" / "lab-starter.png")
        webp(shot, out / "img" / "lab-starter.webp", 1100)
        lab_img = (f'<a href="tools/{TOOL}/index.html"><img src="img/lab-starter.webp" loading="lazy" '
                   f'alt="{esc(t["lab_img_alt"])}"></a>')

    # Browser lab (self-contained, trilingual; the site chrome is injected per language).
    copy_lab(repo, out, docs_root, lang, t)

    quiz = json.loads(quiz_path.read_text(encoding="utf-8"))
    n_quiz = len(quiz.get("items") or quiz.get("questions") or [])
    nav_lessons, lessons = lessons_html(t, out)
    files = "\n".join(f'<a href="{base}{f}" download><code>{Path(f).name}</code><small>{esc(d)}</small></a>'
                      for f, d in t["files"])
    # language pill hrefs: the same page in each language (the URL language segment is rewritten)
    if lang == "en":
        hrefs = {"en": "index.html", "fr": "fr/index.html", "zh": "zh/index.html"}
    elif lang == "fr":
        hrefs = {"en": "../index.html", "fr": "index.html", "zh": "../zh/index.html"}
    else:
        hrefs = {"en": "../index.html", "fr": "../fr/index.html", "zh": "index.html"}
    fill = {k: v for k, v in t.items() if isinstance(v, str)}
    fill.update({
        "base": base,
        "quiz_intro": t["quiz_intro"].format(n=n_quiz),
        "NAV_LESSONS": nav_lessons, "LESSONS": lessons, "LAB_IMG": lab_img,
        "LAB_ITEMS": "\n".join(f"<li>{esc(x)}</li>" for x in t["lab_items"]),
        "QUIZ_JSON": json.dumps(quiz, ensure_ascii=False).replace("</", "<\\/"),
        "EXAMPLES_HTML": render_markdown(examples_md),
        "EXAMPLE_FILES": files,
        "TRANSCRIPT": transcript_html(transcript),
        "lang_href_en": hrefs["en"], "lang_href_fr": hrefs["fr"], "lang_href_zh": hrefs["zh"],
        "on_en": "on" if lang == "en" else "", "on_fr": "on" if lang == "fr" else "", "on_zh": "on" if lang == "zh" else "",
        "alt_en": hrefs["en"], "alt_fr": hrefs["fr"], "alt_zh": hrefs["zh"],
    })
    page = (SRC / "index.html.tmpl").read_text(encoding="utf-8")
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: fill[m.group(1)] if m.group(1) in fill else die(f"no text for {{{{{m.group(1)}}}}}"), page)
    (out / "index.html").write_text(page, encoding="utf-8")
    return {"lessons": lessons_ready(out), "image": bool(lab_img)}


# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", required=True, type=Path, help="path to your eda-learning clone")
    ap.add_argument("--out", default=HERE / "docs", type=Path, help="output folder (default: docs/)")
    args = ap.parse_args()
    repo = args.repo.expanduser().resolve()
    if not (repo / MODULE_REL / "transcript.md").is_file() or not (tool_dir(repo) / "index.html").is_file():
        die(f"{repo} does not look like eda-learning with the Lab 07 upgrade applied (and lab-src/ is missing)")
    check_sentences(repo)
    check_strings_shape(repo)

    out = args.out.resolve()
    docs_root = out
    # Built lessons (docs/lessons, docs/fr/lessons, docs/zh/lessons) are not made by this script: keep them across the rebuild.
    keep = HERE / ".cache/lessons-keep"   # (a crashed run leaves them here: the next run puts them back)
    for rel in ("lessons", "fr/lessons", "zh/lessons"):
        if (out / rel).is_dir():
            shutil.rmtree(keep / rel, ignore_errors=True)
            (keep / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(out / rel), str(keep / rel))
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / ".nojekyll").write_text("", encoding="utf-8")
    shutil.copytree(SRC / "fonts", out / "fonts")
    (out / "page.css").write_text(fontface_css("fonts/") + (SRC / "page.css").read_text(encoding="utf-8"), encoding="utf-8")
    shutil.copy2(SRC / "quiz.js", out / "quiz.js")
    (out / "examples").mkdir()
    for f, _ in LANGS["en"]["files"]:  # code files are shared by all languages
        shutil.copy2(repo / MODULE_REL / f, out / f)

    for rel in ("lessons", "fr/lessons", "zh/lessons"):  # back before the pages are built: they look for the lesson folders
        if (keep / rel).is_dir():
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(keep / rel), str(out / rel))
    report = {
        "en": build_language(repo, out, docs_root, "en", ""),
        "fr": build_language(repo, out / "fr", docs_root, "fr", "../"),
        "zh": build_language(repo, out / "zh", docs_root, "zh", "../"),
    }
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file()) / 1e6
    for lang, r in report.items():
        print(f"[{lang}] lesson player: {'yes' if r['lessons'] else 'not built yet (section hidden)'}, lab screenshot: {'yes' if r['image'] else 'no'}")
    print(f"Built {out} ({size:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
