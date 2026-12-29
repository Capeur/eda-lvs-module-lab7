#!/usr/bin/env python3
"""Find which scroll containers themselves overflow the viewport (not their scrollable children)."""
import subprocess, sys, time, signal
from pathlib import Path
from playwright.sync_api import sync_playwright

SERVE = str(Path(__file__).resolve().parent.parent.parent / "lesson-animator" / "scripts" / "serve.py")

def find_overflow(repo: Path, port: int, lang_prefix: str = "", theme: str = "light"):
    docs = repo / "docs"
    server = subprocess.Popen([sys.executable, SERVE, str(docs), str(port)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    base = f"http://127.0.0.1:{port}"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            page = ctx.new_page()
            page.add_init_script(f"localStorage.setItem('site-theme','{theme}')")
            page.goto(f"{base}/{lang_prefix}index.html", wait_until="networkidle", timeout=15000)
            page.wait_for_timeout(800)
            
            result = page.evaluate("""() => {
                const vw = document.documentElement.clientWidth;
                const offenders = [];
                document.querySelectorAll('*').forEach(el => {
                    const r = el.getBoundingClientRect();
                    const cs = getComputedStyle(el);
                    // Only report elements that themselves extend beyond viewport
                    // AND are not inside a scrollable ancestor (overflow-x: auto/scroll/hidden)
                    if (r.right > vw + 1) {
                        // check if any ancestor has overflow-x that would clip
                        let p = el.parentElement;
                        let clipped = false;
                        while (p) {
                            const pcs = getComputedStyle(p);
                            if (['auto','scroll','hidden','clip'].includes(pcs.overflowX)) {
                                const pr = p.getBoundingClientRect();
                                if (pr.right <= vw + 1) { clipped = true; break; }
                            }
                            p = p.parentElement;
                        }
                        if (!clipped) {
                            offenders.push({
                                tag: el.tagName,
                                cls: (el.className && el.className.baseVal !== undefined) ? el.className.baseVal : (el.className || ''),
                                id: el.id || '',
                                left: Math.round(r.left),
                                right: Math.round(r.right),
                                width: Math.round(r.width),
                                overflowX: cs.overflowX,
                                text: (el.textContent || '').trim().slice(0, 50),
                            });
                        }
                    }
                });
                return { vw, scrollWidth: document.documentElement.scrollWidth, offenders: offenders.slice(0, 20) };
            }""")
            browser.close()
            return result
    finally:
        server.send_signal(signal.SIGTERM)
        server.wait()

if __name__ == "__main__":
    repo = Path(sys.argv[1]).resolve()
    prefix = sys.argv[2] if len(sys.argv) > 2 else ""
    port = int(sys.argv[3]) if len(sys.argv) > 3 else 8902
    r = find_overflow(repo, port, prefix)
    print(f"viewport={r['vw']} scrollWidth={r['scrollWidth']} overflow={r['scrollWidth'] - r['vw']}px")
    print("\nUnclipped offenders:")
    for o in r["offenders"]:
        print(f"  <{o['tag']}> .{o['cls'][:30]} #{o['id']} L={o['left']} R={o['right']} W={o['width']} ox={o['overflowX']} {o['text']!r}")
