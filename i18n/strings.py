"""Visible text of the landing page, per language. Keys are used as {{key}} in site_src/index.html.tmpl.

EN lives here; FR and ZH are the mechanical translations in strings_fr.json / strings_zh.json
(same key tree — tools/test_site.py asserts the three shapes match). The lab page chrome
(lab_* keys) is injected into the built lab copies by build_site.py copy_lab().
"""
import json
from pathlib import Path

COURSE_URL = "https://github.com/yongfu-li/eda-learning"

EN = {
    "lang": "en",
    "title": "Lab 07 — Device match · LVS for EDA",
    "description": "Lab 07 of the LVS for EDA course: device matching (binding + type agreement) told in five short animated lessons, with an interactive browser lab, a Python checker and a quiz.",
    "crumb": "LVS for EDA · <strong>Lab 07</strong>",
    "toc_label": "On this page",
    "langs_label": "Language",
    "nav_lessons": "Lessons",
    "nav_lab": "Interactive lab",
    "nav_implement": "Implement",
    "nav_quiz": "Quiz",
    "nav_transcript": "Transcript",
    "theme_dark": "Dark",
    "theme_light": "Light",
    "theme_label": "Switch the light / dark theme",
    "theme_toggle_title": "Light / dark theme (remembered; also applies to the lessons and the lab)",
    "eyebrow": "Lab 07 · Device matching",
    "h1": "Device match",
    "lead": "Two devices can share a bound name and still be different kinds. In Lab 06 you bound every layout device to a schematic name — but a binding is only a claim. This lab checks that claim pair by pair: does each bound pair agree on device type? Five short animated lessons tell the story, then the browser lab lets you run the match yourself.",
    "lessons_h2": "Animated lessons",
    "lessons_intro": "Five short lessons, drawn live in the browser and told by a voice. The next one starts by itself; pause and guess when a question appears. The voice follows the language of this page, and the subtitles menu under each lesson also offers the other languages and Chinese.",
    "lessons_title": "Animated lesson",
    "part_titles": ["A binding is only a claim", "The type check, worked on the inverter", "The flipped pair", "Code-point order", "What the verdict never checks"],
    "lab_h2": "Interactive lab",
    "lab_img_alt": "The device-match browser lab: the schematic and layout device cards, the binding table and the challenge step bar",
    "lab_intro": "Run it and play with it, right in the browser:",
    "lab_items": [
        "Pick a challenge step, build what its goal line asks — flip a type badge, edit the binding table — then click Run match.",
        "Nine challenges check what you built: the exact binding table or flipped types, plus the run's verdicts and counters (2 matched / 0 mismatches on the canonical inverter).",
        "Walk the verdicts pair by pair with the stepper, read the full trace table, and watch the live rule badges (binding, types, unbound).",
        "Try the edge cases yourself: an empty table is valid (0/0), an unbound device is ignored, a dangling reference stops the run with a clean error.",
    ],
    "lab_outro": "Nothing passes on page load, from a step click, from a preset or from the study reveal — only your own build, run by you, counts. Editing after a run cancels that run's verdicts.",
    "lab_btn": "Open the lab",
    "impl_h2": "Implement (Track A)",
    "impl_intro": f'Write <code>validate_binding</code> and <code>match_devices</code> yourself, from the written rules R1–R7, and check them against the goldens. The commands below run inside the <a href="{COURSE_URL}">course repository</a>, from <code>courses/learn_lvs/module03-01-device-match/</code>.',
    "files": [
        ("examples/tiny_lvs.json", "The canonical tiny inverter: schematic, layout and the binding table"),
        ("examples/match_devices_check.py", "Golden self-check; --impl checks your code, --vs-node compares with JavaScript"),
        ("examples/match_node.mjs", "The same matcher in JavaScript (used by --vs-node)"),
        ("examples/type_flip.json", "One flipped type turns a match into a mismatch (1/1)"),
        ("examples/sort_order.json", "Four pairs: code-point order, not file order (3/1, A0 first)"),
        ("examples/unbound_device.json", "Unbound devices are ignored — same counters as tiny_lvs"),
        ("examples/empty_binding.json", "An empty binding table is valid: 0/0, no error"),
        ("examples/dangling_layout.json", "A dangling layout reference: clean error naming X9"),
        ("examples/dangling_schematic.json", "A dangling schematic reference: clean error naming mn9"),
    ],
    "quiz_h2": "Quiz",
    "quiz_intro": "{n} quick questions on this lab. Pick an answer for each, then check.",
    "quiz_check": "Check my answers",
    "quiz_reset": "Reset",
    "quiz_pass": "passed",
    "quiz_fail": "try again",
    "quiz_true": "True",
    "quiz_false": "False",
    "transcript_summary": "Full narration transcript",
    "footer": f'Lab 07 of the LVS for EDA course, from the <a href="{COURSE_URL}">EDA Algorithms Platform</a> (CC BY 4.0). Review build, not yet merged into the course repository.',
    # lab page chrome (injected into the built lab copies by build_site.py; the lab UI itself
    # speaks through its own trilingual strings module, device-match-strings.js)
    "lab_title": "Device match — Lab 07 interactive lab",
    "lab_brand": "LVS for EDA · Lab 07",
    "lab_nav_home": "Lab 07 home",
    "lab_nav_lessons": "Animated lessons",
    "lab_footer": f'Lab 07 · Device match — part of the <a href="{COURSE_URL}">EDA Algorithms Platform</a> LVS course (CC BY 4.0).',
}

_HERE = Path(__file__).resolve().parent
FR = json.loads((_HERE / "strings_fr.json").read_text(encoding="utf-8"))
ZH = json.loads((_HERE / "strings_zh.json").read_text(encoding="utf-8"))

LANGS = {"en": EN, "fr": FR, "zh": ZH}
