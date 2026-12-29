#!/usr/bin/env python3
"""Patch the site-shell sources of a lessons-only repo for lesson-animator v5.11.0
(Hybrid Adaptive Mobile Video). Idempotent — safe to re-run (marker-checked).

Canonical copy: ~/.vibe/skills/auto-lab/scripts/patch_shell_v5110.py (the workspace
tools/patch_shell_v5110.py copy must stay identical). Handles BOTH shell lineages:
  - "sizeframe" lineage (tmpl carries its own `function sizeFrame` auto-sizer, e.g.
    eda-pattern_matching-module-lab3): the pseudo-fs listener goes into the tmpl and
    sizeFrame gains pseudo-fs / landscape-theater guards;
  - "inline" lineage (the only sizer is the inline <script> next to the iframe, emitted
    by build_site.py lessons_html — eda-placement-module-lab7, eda-drc-module-lab6):
    the listener is added to that same inline script; the tmpl needs no change.

Edits (UI/HTML/CSS/JS only — zero TTS, zero timing files):
  1. build_site.py lessons_html(): the .lesson-player iframe gains
     allow="autoplay; fullscreen; screen-wake-lock" + allowfullscreen, and its inline
     height-message handler pauses while pseudo-fullscreen is active or the landscape
     theater media query matches (CSS owns the iframe height then).
  2. pseudo-fs relay listener ({type:"lesson-pseudo-fs", active} from the player):
     toggles html.pseudo-fs + .lesson-player.pseudo-fs on the shell page (tmpl for the
     sizeframe lineage, the inline script for the inline lineage).
  3. sizeframe lineage only: site_src/index.html.tmpl sizeFrame() skips the
     .lesson-player frame in theater mode and every frame during pseudo-fullscreen.
  4. site_src/page.css: appends the v5.11.0 block — pseudo-fullscreen styles
     (position:fixed; inset:0; 100vw/100dvh; z-index:9999; body scroll lock) and the
     automatic landscape theater mode (chrome collapse + viewport-locked player iframe).
  5. tools/test_site.py: the iframe allow assertion follows the v5.11.0 allow chain.

Usage: patch_shell_v5110.py <repo_dir>   (run from anywhere)
"""
import sys
from pathlib import Path

MARK = "v5.11.0"

IFRAME_OLD = 'title="{esc(t["lessons_title"])}" allow="autoplay" '
IFRAME_NEW = 'title="{esc(t["lessons_title"])}" allow="autoplay; fullscreen; screen-wake-lock" allowfullscreen '

HEIGHT_OLD = """'  if (f && e.source === f.contentWindow && e.data && e.data.lessonPlayer && e.data.ev === "height") f.style.height = e.data.h + 16 + "px"; });\\n'"""
HEIGHT_NEW = """'  if (f && e.source === f.contentWindow && e.data && e.data.lessonPlayer && e.data.ev === "height"\\n'
        '      && !document.documentElement.classList.contains("pseudo-fs")\\n'
        '      && !matchMedia("(orientation: landscape) and (max-height: 500px)").matches) f.style.height = e.data.h + 16 + "px"; });\\n'"""
# inline lineage: the pseudo-fs relay listener lives in the same inline <script>
HEIGHT_NEW_INLINE = HEIGHT_NEW + "\n" + """        '  addEventListener("message", (e) => { const f = document.querySelector(".lesson-player");\\n'
        '    if (!f || e.source !== f.contentWindow || !e.data || e.data.type !== "lesson-pseudo-fs") return;\\n'
        '    const on = !!e.data.active;\\n'
        '    document.documentElement.classList.toggle("pseudo-fs", on);\\n'
        '    f.classList.toggle("pseudo-fs", on); });\\n'"""

SIZEFRAME_OLD = """  function sizeFrame(f) {
    try {"""
SIZEFRAME_NEW = """  function sizeFrame(f) {
    /* v5.11.0: pseudo-fullscreen viewport-locks frames via CSS; theater mode locks the
       .lesson-player height via CSS !important — JS content-height sizing must not fight either. */
    if (document.documentElement.classList.contains("pseudo-fs")) return;
    if (f.classList && f.classList.contains("lesson-player") && window.matchMedia
        && window.matchMedia("(orientation: landscape) and (max-height: 500px)").matches) return;
    try {"""

PSEUDO_LISTENER = """  /* v5.11.0: pseudo-fullscreen request relayed by the lesson player (iOS fallback) —
     expand the top-level iframe to the full viewport; CSS locks body scroll. */
  window.addEventListener("message", function (e) {
    var f = document.querySelector(".lesson-player");
    if (!f || e.source !== f.contentWindow || !e.data || e.data.type !== "lesson-pseudo-fs") return;
    var on = !!e.data.active;
    document.documentElement.classList.toggle("pseudo-fs", on);
    f.classList.toggle("pseudo-fs", on);
  });
})();
</script>"""

LISTENER_ANCHOR = """})();
</script>"""

PAGE_CSS_BLOCK = """
/* v5.11.0 (2026-12-22): hybrid adaptive mobile video — iOS pseudo-fullscreen fallback +
   automatic landscape theater mode (lesson-animator v5.11.0 engine chain). */
html.pseudo-fs, html.pseudo-fs body { overflow: hidden; }
.lesson-player.pseudo-fs { position: fixed; inset: 0; width: 100vw; height: 100dvh !important; min-height: 0 !important; z-index: 9999; border-radius: 0; }
@media (orientation: landscape) and (max-height: 500px) {
  .top { position: static; }
  .hero { padding: 0.5rem 0 0.2rem; }
  h1 { font-size: clamp(1.2rem, 3.5vw, 1.6rem); }
  section { padding: 0.5rem 0 0.2rem; }
  #lessons .wrap-wide { padding: 0; max-width: 100%; }
  .lessons-head { display: none; }   /* theater: collapse the lessons title card */
  .lessons-card { padding: 0; border: 0; border-radius: 0; }
  .lesson-player { height: calc(100dvh - 6px) !important; min-height: 0 !important; border-radius: 0; }
}
"""


def patch(path: Path, old: str, new: str, label: str, count: int = 1) -> bool:
    text = path.read_text(encoding="utf-8")
    if new in text:
        print(f"  skip {label} (already patched)")
        return True
    n = text.count(old)
    if n != count:
        print(f"  FAIL {label}: anchor found {n}x (expected {count}) in {path.name}")
        return False
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"  ok {label}")
    return True


TEST_OLD_1LINE = '''check(lang, "the iframe points at lessons/index.html and allows autoplay", src == "lessons/index.html" and frame_el.get_attribute("allow") == "autoplay")'''
TEST_OLD_2LINE = '''check(lang, "the iframe points at lessons/index.html and allows autoplay",
          src == "lessons/index.html" and frame_el.get_attribute("allow") == "autoplay")'''
TEST_NEW = '''allow = frame_el.get_attribute("allow") or ""
    check(lang, "the iframe points at lessons/index.html and allows autoplay + fullscreen (v5.11.0 allow chain)",
          src == "lessons/index.html" and "autoplay" in allow and "fullscreen" in allow)'''
TEST_VARIANTS = [(TEST_OLD_1LINE, TEST_NEW), (TEST_OLD_2LINE, TEST_NEW)]


def main() -> int:
    repo = Path(sys.argv[1]).resolve()
    print(f"=== patch shell v5.11.0: {repo.name} ===")
    ok = True

    tmpl = repo / "site_src/index.html.tmpl"
    tmpl_text = tmpl.read_text(encoding="utf-8") if tmpl.is_file() else ""
    sizeframe = "function sizeFrame" in tmpl_text
    lineage = "sizeframe" if sizeframe else "inline"
    print(f"  lineage: {lineage} (tmpl sizeFrame sizer: {'yes' if sizeframe else 'no'})")

    # 1) build_site.py — iframe attrs + inline height-handler guards (+ relay listener
    #    for the inline lineage, whose only sizer is this script)
    bs = repo / "build_site.py"
    ok &= patch(bs, IFRAME_OLD, IFRAME_NEW, "build_site.py iframe allow/allowfullscreen")
    ok &= patch(bs, HEIGHT_OLD, HEIGHT_NEW_INLINE if not sizeframe else HEIGHT_NEW,
                "build_site.py inline height guard" + (" + pseudo-fs relay listener" if not sizeframe else ""))

    # 2) site_src/index.html.tmpl — sizeframe lineage only: sizeFrame guards + listener
    if sizeframe:
        ok &= patch(tmpl, SIZEFRAME_OLD, SIZEFRAME_NEW, "tmpl sizeFrame guards")
        text = tmpl.read_text(encoding="utf-8")
        if "lesson-pseudo-fs" not in text:
            if text.count(LISTENER_ANCHOR) != 1:
                print(f"  FAIL tmpl pseudo-fs listener: anchor found {text.count(LISTENER_ANCHOR)}x")
                ok = False
            else:
                tmpl.write_text(text.replace(LISTENER_ANCHOR, PSEUDO_LISTENER), encoding="utf-8")
                print("  ok tmpl pseudo-fs listener")
        else:
            print("  skip tmpl pseudo-fs listener (already patched)")
    else:
        print("  skip tmpl (inline lineage: relay listener lives in build_site.py's inline script)")

    # 3) site_src/page.css — append the v5.11.0 block
    css = repo / "site_src/page.css"
    text = css.read_text(encoding="utf-8")
    if MARK not in text:
        css.write_text(text.rstrip() + "\n" + PAGE_CSS_BLOCK, encoding="utf-8")
        print("  ok page.css v5.11.0 block appended")
    else:
        print("  skip page.css (already patched)")

    # 4) tools/test_site.py — the iframe allow assertion follows the v5.11.0 allow chain
    #    (allow="autoplay; fullscreen; screen-wake-lock" replaces the old exact "autoplay")
    ts = repo / "tools/test_site.py"
    if ts.is_file():
        ts_text = ts.read_text(encoding="utf-8")
        if "v5.11.0 allow chain" in ts_text:
            print("  skip test_site.py iframe allow assertion (already patched)")
        else:
            for old, new in TEST_VARIANTS:
                if ts_text.count(old) == 1:
                    ok &= patch(ts, old, new, "test_site.py iframe allow assertion")
                    break
            else:
                print("  FAIL test_site.py iframe allow assertion: no known anchor found")
                ok = False

    if not ok:
        print("!!! PATCH INCOMPLETE — fix anchors before rebuilding")
        return 1
    print(f"=== {repo.name} shell sources patched (re-run build_site.py to regenerate docs/) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
