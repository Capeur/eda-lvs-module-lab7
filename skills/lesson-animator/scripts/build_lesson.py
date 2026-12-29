#!/usr/bin/env python3
"""Build one animated lesson page from a storyboard, a timing file and its audio.

  python3 build_lesson.py --storyboard storyboard.json --timing timing-en.json --audio lesson-en.m4a \
      --lang en --out docs/lessons/part-1/            # writes index.html + lesson-en.m4a next to it
  ... --fonts site_src/fonts                          # self-host the three fonts (needed when Google Fonts is blocked)
  ... --inline-audio --artifact                       # one self-contained file to preview as a claude.ai artifact
  ... --data bstar-check.json                         # floorplan scene: the lab checker's --json (named trees + packs)
  ... --data trace_seed42_60.json seeds_1_200.json    # placement scene: the checker's traces (+ the seeds file)
  ... --data congestion-check.json                    # placement scene: the Lab 06 congestion checker's --json
                                                      # (runs with deposit events -> static replays + the heat grid)
  ... --data tiny-patterns.json                       # pattern scene (v5.9): the pattern checker's --json
                                                      # (chip, layers, shapes, rules, markers -> verified)

The page is static: CSS + data in one HTML file, the audio beside it (or inlined), and — since v5.1 — the engine
JS in ONE shared, cached file next to the part folders (`<out>/../lesson-engine.js`), not re-inlined per part
(`--artifact` still inlines everything into a single self-contained file).
"""
from __future__ import annotations

import argparse
import base64
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

VERSION = "5.14.1"  # lesson-animator; stamped into the page as <meta name="lesson:engine"> (build_player.py checks it)
                  # 5.14.0: new "match" scene (LVS device matching, learn_lvs Lab 07) — schematic/layout
                  #         device cards side by side, binding arrows, per-pair type verdicts revealed one
                  #         at a time, matched/mismatch counters, flip-a-type try-it bench; the engine
                  #         recomputes the match with the course core's matchDevices rule (code-point sort
                  #         on the layout id, NOT localeCompare) and verifies the data file's "match" block
                  #         both ways; dangling binding references are clean build-time errors
                  # 5.13.2: horizontal camera slide fix — cameras interpolate in (cx,cy,scale) with a
                  #         fixed 16:9 viewBox (mixCam); the headline safe-zone clamp is vertical/scale-only
                  #         (the v5.13.0 horizontal "dodge" slid the chip flush-left +78.4 vx on the Lab 06
                  #         "whole deck" beat — centerX 0.500->0.396->0.500 — by treating a zero-area boundary
                  #         touch as a hit; hits() is now strict and the offset is pre-clamped from the
                  #         segment destination); contained-shape labels move to the top-left inside corner
                  #         (A/V overlap fix); check_lesson.py §7 chip-centerX gate (validated FAIL on 5.13.1)
                  # 5.13.1: playback-regression fixes — (1) smooth critically-damped camera (smootherstep
                  #         replaces the easeOutBack spring that overshot 6.7 units and bounced; the safe-zone
                  #         clamp offset now glides exponentially instead of snapping up to 87 viewBox units
                  #         per frame at headline window edges, with a safety override that keeps the §3b gate
                  #         at 0/0; seeks/scrubs/API renders snap instantly) + (2) audio seek/scrub stutter
                  #         eliminated (scrub drag pauses audio and moves visuals only, ONE clean commit seek
                  #         on release, monotonic seekToken + au.seeking guards, one audio element at a time);
                  #         check_lesson.py §6 seeks/scrubs regression gate (validated FAIL on v5.13.0)
                  # 5.13.0: "Dark Silicon CAD" design system (shared --ds-* tokens + cyan M1 / hatched coral M2 /
                  #         amber VIA crosshair / crimson pills), top safe-zone camera clamp + auto-compact titles
                  #         (fixes headline-vs-figure overlap), spring camera easing, 3D-lift/focus dim, kinetic
                  #         micro-animations (draw-in arrows, spring-pop pills); boxes() emits chip-frame figure
                  #         strips + overlay types for the check_lesson.py §3b overlap gate
                  # 5.12.0: pattern scene — enclosure measurement/marker + marker rule_id (opt-in, additive)

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent / "engine"
GOOGLE = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
          '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700'
          '&family=IBM+Plex+Mono:wght@400;500&family=Source+Sans+3:wght@400;600;700&display=swap">')
FONT_FILES = {  # @fontsource woff2 names used by the course sites (site_src/fonts); v5.1: only the faces the lesson
    ("Fraunces", 700): "fraunces-latin-700-normal.woff2",              # pages actually use (Fraunces 500 trimmed)
    ("IBM Plex Mono", 400): "ibm-plex-mono-latin-400-normal.woff2", ("IBM Plex Mono", 500): "ibm-plex-mono-latin-500-normal.woff2",
    ("Source Sans 3", 400): "source-sans-3-latin-400-normal.woff2", ("Source Sans 3", 600): "source-sans-3-latin-600-normal.woff2",
    ("Source Sans 3", 700): "source-sans-3-latin-700-normal.woff2",
}
REQUIRED = {"graph": ["graph", "poses", "timeline", "overlays"], "floorplan": ["floorplan", "timeline", "overlays"],
            "placement": ["placement", "timeline", "overlays"],
            "routing": ["routing", "timeline", "overlays"],   # v5.7: detailed-routing track grid scene
            "pattern": ["pattern", "timeline", "overlays"],   # v5.9: DRC layout pattern-matching scene
            "match": ["match", "timeline", "overlays"]}       # v5.14.0: LVS device-matching scene


def data_from_checker(d: dict) -> dict:
    """The Lab 05 checker's --json (bstar_check.py): outline, modules, colours, and every scene as a named tree with
    the pack the checker computed (the engine recomputes each one and reports any disagreement as an error)."""
    out = {"outline": d.get("outline"), "modules": d.get("modules"), "colors": d.get("colors", {}), "trees": {}, "expect": {}}
    for sc in d.get("scenes", []):
        out["trees"][sc["id"]] = {"tree": sc["tree"], "rotated": sc.get("rotated", [])}
        out["expect"][sc["id"]] = sc["pack"]
    return out


def add_placement_data(sb: dict, d: dict) -> str:
    """Placement scene: one --json trace of the lab checker (sa_place_check.py --json: header + moves_list) becomes a
    named run "seed<seed>_<moves>"; the seeds file (seeds_1_200.json) becomes the spread. Only what the engine needs to
    re-run and compare is kept (per move: cell, axis, accepted, wirelength, dice draw)."""
    data = sb.setdefault("placement", {}).setdefault("data", {"runs": {}, "seeds": None})
    if "moves_list" in d:
        name = f"seed{d['seed']}_{d['moves']}" + ("_freeze" + "".join(d["frozen"]) if d.get("frozen") else "")
        data["runs"][name] = {k: d[k] for k in ("seed", "moves", "t0", "cool", "step", "cells", "nets", "walls", "start", "best", "accepted") if k in d}
        data["runs"][name]["frozen"] = d.get("frozen", [])
        data["runs"][name]["m"] = [[m["cell"], m["axis"], 1 if m["accepted"] else 0, m["hpwl"], m["u"]] for m in d["moves_list"]]
        return f"run {name}"
    if "seeds" in d:
        data["seeds"] = {"moves": d.get("moves", 60), "seeds": [{k: x[k] for k in ("seed", "best", "final", "accepted", "rejected")} for x in d["seeds"]]}
        return f"{len(d['seeds'])} seeds"
    raise SystemExit("--data: not a trace (moves_list) or a seeds file (seeds) of the placement checker")


def add_congestion_data(sb: dict, d: dict) -> str:
    """The Lab 06 congestion checker's --json (congestion_map_check.py --json): each run (name, positions, ordered
    deposit events with demandAfter, demand / congestion / overflow / hottest / heat) becomes a STATIC placement run
    (moves: 0) that the engine replays and verifies event by event. The GCell lattice, the capacity and the heat
    palette become placement.heat; the cell sizes become placement.sizes."""
    pl = sb.setdefault("placement", {})
    data = pl.setdefault("data", {"runs": {}, "seeds": None})
    g = d["gcell"]
    heat = {"chip": d.get("chip"), "nx": g["nx"], "ny": g["ny"], "cellW": g["cellW"], "cellH": g["cellH"],
            "capacity": d["capacity"], "palette": (d.get("heatPalette") or {}).get("stops")}
    data["heat"] = heat
    if "heat" not in pl:
        pl["heat"] = heat          # the storyboard may pin its own heat block instead (static heat map)
    cells = [c["id"] for c in d.get("cells", [])]
    sizes = {c["id"]: [c.get("width", 1), c.get("height", 1)] for c in d.get("cells", [])}
    if any(v != [1, 1] for v in sizes.values()) and "sizes" not in pl:
        pl["sizes"] = sizes        # v5.1: cells draw at their widths when the data carries sizes
    walls = {"min": 0, "max": max(float(d["chip"]["W"]), float(d["chip"]["H"]))}
    n = 0
    for run in d.get("runs", []):
        name = run["name"]
        data["runs"][name] = {
            "cells": cells, "nets": d["nets"], "start": run["positions"], "walls": walls, "moves": 0, "seed": 0,
            "t0": 1, "cool": 1, "step": 1, "frozen": [],
            "events": run["events"], "demand": run["demand"], "congestion": run["congestion"],
            "overflow": run["overflow"], "hottest": run["hottest"], "heat": run["heat"],
            "capacity": run.get("capacity", d["capacity"]),
        }
        n += 1
    return f"{n} static congestion run(s) + heat grid {g['nx']}x{g['ny']} (capacity {d['capacity']:g})"


def add_pattern_data(sb: dict, d: dict) -> str:
    """Pattern scene (v5.9, enclosure + rule_id since v5.12.0): the pattern checker's --json (chip, layers,
    colors, shapes, rules, markers and optional precomputed measurements) becomes the storyboard's pattern
    block. The engine recomputes every marker from the shapes and rules (the course core's horizGap /
    min-width rules, plus min_enclosure when the data opts in) and fails on any disagreement, both ways.
    Storyboard-only keys (box, widgets, bench) stay untouched."""
    pat = sb.setdefault("pattern", {})
    for k in ("chip", "layers", "colors", "shapes", "rules", "markers", "measurements", "enclosure"):
        if k in d:
            pat[k] = d[k]
    return f"{len(d.get('shapes') or [])} shapes on {len(d.get('layers') or [])} layer(s), {len(d.get('markers') or [])} marker(s)"


def add_match_data(sb: dict, d: dict) -> str:
    """Match scene (v5.14.0): the LVS checker's --json (schematic devices, layout devices, binding, and the
    golden match result) becomes the storyboard's match block. The engine recomputes the match from
    schematic+layout+binding with the course core's matchDevices rule (binding entries sorted by layout id
    in CODE-POINT order — NOT localeCompare, which diverges from Python sorted() on mixed-case/numeric ids)
    and verifies the file's "match" block both ways. A dangling binding reference (layout or schematic id
    missing) is a clean build-time validation error naming the id, not a runtime crash."""
    m = sb.setdefault("match", {})
    for k in ("schematic", "layout", "binding", "match"):
        if k in d:
            m[k] = d[k]
    n_sch = len((d.get("schematic") or {}).get("devices") or [])
    n_lay = len((d.get("layout") or {}).get("devices") or [])
    n_bind = len((d.get("binding") or {}).get("devices") or {})
    return f"{n_sch} schematic + {n_lay} layout device(s), {n_bind} binding(s)"


def check_placement(sb: dict) -> list[str]:
    probs = []
    pl = sb.get("placement", {})
    if not (pl.get("data", {}).get("runs") or pl.get("base")):
        probs.append("placement: no run (build with --data <trace json> ..., or give placement.base)")
    for k in ("floorBox", "sideBox"):
        b = pl.get(k)
        if b and not (b[0] >= 0 and b[1] >= 0 and b[0] + b[2] <= 960 and b[1] + b[3] <= 540):
            probs.append(f"placement.{k} {b} is outside the 960x540 stage")
    heat = pl.get("heat")
    if heat:
        for k in ("nx", "ny", "cellW", "cellH", "capacity"):
            if k not in heat:
                probs.append(f"placement.heat has no '{k}'")
    for i, item in enumerate(sb.get("timeline", [])):
        unknown = set(item) - {"at", "run", "move", "deposit", "camera", "side", "dim", "walker"}
        if unknown:
            probs.append(f"timeline #{i}: keys {sorted(unknown)} do not exist in the placement scene")
    return probs


def check_floorplan(sb: dict) -> list[str]:
    probs = []
    fp = sb.get("floorplan", {})
    data = fp.get("data", {})
    if not (fp.get("modules") or data.get("modules")):
        probs.append("floorplan: no modules (give floorplan.modules, or build with --data <checker json>)")
    for k in ("treeBox", "gridBox"):
        b = fp.get(k)
        if b and not (b[0] >= 0 and b[1] >= 0 and b[0] + b[2] <= 960 and b[1] + b[3] <= 540):
            probs.append(f"floorplan.{k} {b} is outside the 960x540 stage")
    for i, item in enumerate(sb.get("timeline", [])):
        unknown = set(item) - {"at", "tree", "placed", "camera", "panel", "dim"}
        if unknown:
            probs.append(f"timeline #{i}: keys {sorted(unknown)} do not exist in the floorplan scene")
    return probs


def check_pattern(sb: dict) -> list[str]:
    """v5.9 (v5.12.0: enclosure opt-in, enclosure markers, marker rule_id): the pattern scene's storyboard
    shape (the engine re-verifies the numbers itself)."""
    probs = []
    p = sb.get("pattern", {})
    shapes = p.get("shapes")
    if not isinstance(shapes, list) or not shapes:
        probs.append("pattern: 'shapes' must be a non-empty list (give pattern.shapes, or build with --data <checker json>)")
    else:
        ids = set()
        for i, s in enumerate(shapes):
            if not isinstance(s, dict) or not all(k in s for k in ("id", "layer", "x0", "y0", "x1", "y1")):
                probs.append(f"pattern.shapes[{i}]: needs id, layer, x0, y0, x1, y1")
            elif s["id"] in ids:
                probs.append(f"pattern.shapes[{i}]: duplicate id {s['id']!r}")
            else:
                ids.add(s["id"])
    if not isinstance(p.get("rules"), dict):
        probs.append("pattern: 'rules' must map rule names to per-layer limits (min_width, min_space, ...)")
    else:
        me = p["rules"].get("min_enclosure")
        if me is not None and not (isinstance(me, dict) and all(isinstance(v, (int, float)) for v in me.values())):
            probs.append("pattern: 'rules.min_enclosure' must map \"<inner>_in_<outer>\" to a numeric limit (v5.12.0)")
    if "enclosure" in p and not isinstance(p["enclosure"], bool):
        probs.append("pattern: 'enclosure' must be true/false (v5.12.0 opt-in for enclosure implication)")
    for i, m in enumerate(p.get("markers") or []):
        if not isinstance(m, dict) or m.get("type") not in ("space", "width", "enclosure"):
            probs.append(f"pattern.markers[{i}]: type must be space, width or enclosure (v5.12.0)")
        elif m.get("rule_id") is not None and not isinstance(m["rule_id"], str):
            probs.append(f"pattern.markers[{i}]: rule_id must be a string (v5.12.0)")
    box = p.get("box")
    if box and not (box[0] >= 0 and box[1] >= 0 and box[0] + box[2] <= 960 and box[1] + box[3] <= 540):
        probs.append(f"pattern.box {box} is outside the 960x540 stage")
    for i, item in enumerate(sb.get("timeline", [])):
        unknown = set(item) - {"at", "camera", "focus", "hl", "edges", "gap", "width", "enclosure", "markers", "dim"}  # v5.12.0: enclosure
        if unknown:
            probs.append(f"timeline #{i}: keys {sorted(unknown)} do not exist in the pattern scene")
    for i, o in enumerate(sb.get("overlays", [])):
        for k in ("from", "type"):
            if k not in o:
                probs.append(f"overlay #{i} has no '{k}'")
    return probs


def check_match(sb: dict) -> list[str]:
    """v5.14.0: the match scene's storyboard shape (the engine re-verifies the numbers itself)."""
    probs = []
    m = sb.get("match", {})
    for side in ("schematic", "layout"):
        devs = (m.get(side) or {}).get("devices")
        if not isinstance(devs, list) or not devs:
            probs.append(f"match: '{side}.devices' must be a non-empty list (give match.{side}.devices, or build with --data <lvs checker json>)")
        else:
            ids = set()
            for i, d in enumerate(devs):
                if not isinstance(d, dict) or not all(k in d for k in ("id", "type")):
                    probs.append(f"match.{side}.devices[{i}]: needs id, type")
                elif d["id"] in ids:
                    probs.append(f"match.{side}.devices[{i}]: duplicate id {d['id']!r}")
                else:
                    ids.add(d["id"])
    bind = (m.get("binding") or {}).get("devices")
    if not isinstance(bind, dict):
        probs.append("match: 'binding.devices' must map layout device ids to schematic device ids")
    else:
        sch_ids = {d["id"] for d in (m.get("schematic") or {}).get("devices") or [] if isinstance(d, dict)}
        lay_ids = {d["id"] for d in (m.get("layout") or {}).get("devices") or [] if isinstance(d, dict)}
        for lid, sid in bind.items():
            if lid not in lay_ids:
                probs.append(f"match: binding references unknown layout device {lid!r}")
            if sid not in sch_ids:
                probs.append(f"match: binding references unknown schematic device {sid!r} (bound to {lid!r})")
    for i, item in enumerate(sb.get("timeline", [])):
        unknown = set(item) - {"at", "camera", "bind", "verdicts", "hl", "dim"}
        if unknown:
            probs.append(f"timeline #{i}: keys {sorted(unknown)} do not exist in the match scene")
    for i, o in enumerate(sb.get("overlays", [])):
        for k in ("from", "type"):
            if k not in o:
                probs.append(f"overlay #{i} has no '{k}'")
    return probs


def check_questions(sb: dict) -> list[str]:
    """v5.3: mid-part "Pause & Predict" checkpoints ("questions") plus the legacy single "question"."""
    probs = []
    qs = list(sb.get("questions") or []) + ([sb["question"]] if sb.get("question") else [])
    for i, q in enumerate(qs):
        lab = f"questions[{i}]" if i < len(sb.get("questions") or []) else "question"
        if not isinstance(q, dict) or "at" not in q:
            probs.append(f"{lab}: no 'at' (when the player pauses)")
            continue
        for k in ("text", "hint"):
            v = q.get(k)
            # v5.4: "en" and "fr" are required; any further language (e.g. "zh") must then be complete everywhere
            if not isinstance(v, dict) or "en" not in v or "fr" not in v:
                probs.append(f"{lab}: '{k}' must have \"en\" and \"fr\"")
        langs = set(q.get("text") or {}) | set(q.get("hint") or {})
        opts = q.get("options")
        if not isinstance(opts, list) or len(opts) < 2 or len(opts) > 4:
            probs.append(f"{lab}: needs 2-4 'options'")
        else:
            for j, op in enumerate(opts):
                for k in ("label", "reply"):
                    v = op.get(k) if isinstance(op, dict) else None
                    if not isinstance(v, dict) or "en" not in v or "fr" not in v:
                        probs.append(f"{lab}.options[{j}]: '{k}' must have \"en\" and \"fr\"")
                    elif langs - {"en", "fr"} and not (langs <= set(v)):
                        probs.append(f"{lab}.options[{j}]: '{k}' lacks a language the question has {sorted(langs)}")
    n_q_overlays = sum(1 for o in sb.get("overlays", []) if o.get("type") == "question")
    if qs and n_q_overlays < len(qs):
        probs.append(f"{len(qs)} question(s) but only {n_q_overlays} overlay(s) of type \"question\" "
                     "(each question needs one overlay; bind a mid-part one with \"q\": <index into questions>)")
    for o in sb.get("overlays", []):
        if o.get("type") == "question" and o.get("q") is not None and not (0 <= o["q"] < len(sb.get("questions") or [])):
            probs.append(f"overlay question: \"q\": {o['q']} is not an index into \"questions\"")
    return probs


def check_reactions(sb: dict, sb_dir: Path) -> list[str]:
    """v5.7: adaptive per-option reactions. reaction.audio maps languages to files next to the storyboard
    ("en" required, fr/zh optional with en fallback); reaction.anim carries the scene micro-animation
    ({kind, target, ...}). At least one of audio/anim must be present. The no-spoiler rule is unchanged:
    option LABELS stay plain (checked in check_questions); reactions only ever play AFTER the click."""
    probs = []
    qs = list(sb.get("questions") or []) + ([sb["question"]] if sb.get("question") else [])
    for i, q in enumerate(qs):
        lab = f"questions[{i}]" if i < len(sb.get("questions") or []) else "question"
        for j, op in enumerate(q.get("options") or []):
            rx = op.get("reaction") if isinstance(op, dict) else None
            if rx is None:
                continue
            if not isinstance(rx, dict) or not ("audio" in rx or "anim" in rx):
                probs.append(f"{lab}.options[{j}]: 'reaction' needs at least one of 'audio' / 'anim'")
                continue
            audio = rx.get("audio")
            if audio is not None:
                if not isinstance(audio, dict) or "en" not in audio:
                    probs.append(f"{lab}.options[{j}]: reaction.audio must map at least \"en\" to a file")
                else:
                    for lang, rel in audio.items():
                        f = sb_dir / str(rel)
                        if not f.is_file():
                            probs.append(f"{lab}.options[{j}]: reaction.audio[{lang}] file not found: {rel}")
            anim = rx.get("anim")
            if anim is not None and (not isinstance(anim, dict) or not anim.get("kind")):
                probs.append(f"{lab}.options[{j}]: reaction.anim needs a 'kind'")
    return probs


def copy_reaction_audio(sb: dict, sb_dir: Path, out: Path) -> int:
    """v5.7: copy every reaction clip into <out>/reax/ and rewrite the storyboard paths, so the built page is
    self-contained (the engine resolves reaction.audio[lang] relative to the page)."""
    n = 0
    reax_dir = out / "reax"
    qs = list(sb.get("questions") or []) + ([sb["question"]] if sb.get("question") else [])
    for i, q in enumerate(qs):
        for j, op in enumerate(q.get("options") or []):
            rx = op.get("reaction") if isinstance(op, dict) else None
            if not rx or not isinstance(rx.get("audio"), dict):
                continue
            for lang, rel in list(rx["audio"].items()):
                src = sb_dir / str(rel)
                if not src.is_file():
                    continue
                reax_dir.mkdir(parents=True, exist_ok=True)
                dest = reax_dir / f"q{i}-o{j}-{lang}{src.suffix}"
                if src.resolve() != dest.resolve():
                    shutil.copyfile(src, dest)
                rx["audio"][lang] = f"reax/{dest.name}"
                n += 1
    return n


def check_storyboard(sb: dict, sb_dir: Path | None = None) -> list[str]:
    scene = sb.get("scene", "graph")
    if scene not in REQUIRED:
        return [f"unknown scene '{scene}' (graph, floorplan, placement, routing, pattern or match)"]
    probs = [f"storyboard has no '{k}'" for k in REQUIRED[scene] if k not in sb] + check_questions(sb)
    if sb_dir is not None:
        probs += check_reactions(sb, sb_dir)
    if scene == "pattern":
        return probs + check_pattern(sb)
    if scene == "match":
        return probs + check_match(sb)
    if scene == "routing":
        r = sb.get("routing", {})
        if not isinstance(r.get("pins"), dict) or not r["pins"]:
            probs.append("routing: 'pins' must map cell ids to {x, y}")
        for i, item in enumerate(sb.get("timeline", [])):
            unknown = set(item) - {"at", "pins", "access", "arrows", "block", "hl", "camera", "dim"}
            if unknown:
                probs.append(f"timeline #{i}: keys {sorted(unknown)} do not exist in the routing scene")
        for i, o in enumerate(sb.get("overlays", [])):
            for k in ("from", "type"):
                if k not in o:
                    probs.append(f"overlay #{i} has no '{k}'")
        return probs
    if scene in ("floorplan", "placement"):
        for i, o in enumerate(sb.get("overlays", [])):
            for k in ("from", "type"):
                if k not in o:
                    probs.append(f"overlay #{i} has no '{k}'")
        return probs + (check_floorplan(sb) if scene == "floorplan" else check_placement(sb))
    g = sb.get("graph", {})
    nodes = set(g.get("nodes", []))
    for e in g.get("edges", []):
        u, v = (e[0], e[1]) if isinstance(e, list) else (e.get("u"), e.get("v"))
        if u not in nodes or v not in nodes:
            probs.append(f"edge {e} uses a node that is not in graph.nodes")
    for name, pose in sb.get("poses", {}).items():
        for n in nodes:
            p = pose.get(n)
            if not p:
                probs.append(f"pose {name}: no position for {n}")
            elif not (30 <= p[0] <= 930 and 30 <= p[1] <= 510):
                probs.append(f"pose {name}: {n} at {p} is outside the 960x540 stage (keep 30 px clear)")
    for i, o in enumerate(sb.get("overlays", [])):
        for k in ("from", "type"):
            if k not in o:
                probs.append(f"overlay #{i} has no '{k}'")
    return probs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--storyboard", required=True, type=Path)
    ap.add_argument("--timing", required=True, type=Path)
    ap.add_argument("--audio", required=True, type=Path)
    ap.add_argument("--lang", required=True)
    ap.add_argument("--out", required=True, type=Path, help="output folder (index.html is written there)")
    ap.add_argument("--fonts", type=Path, help="folder with the woff2 files to self-host (else Google Fonts)")
    ap.add_argument("--inline-audio", action="store_true", help="embed the audio as base64 (single file)")
    ap.add_argument("--artifact", action="store_true", help="omit doctype/html/head/body (claude.ai artifact preview)")
    ap.add_argument("--storage-key", default=None, help="localStorage key for the speed (default lesson-speed)")
    ap.add_argument("--ui", type=Path, help="JSON of UI string overrides for this language")
    ap.add_argument("--data", type=Path, nargs="+", help="the lab checker's --json output. floorplan: one file (outline, modules, colours, named trees and their packs). placement: one or more trace files and the seeds file, or the congestion checker's --json (runs with deposit events + the GCell heat grid). pattern (v5.9): the pattern checker's --json (chip, layers, shapes, rules, markers). match (v5.14.0): the LVS checker's --json (schematic + layout devices, binding, golden match result)")
    ap.add_argument("--subs", action="append", default=[], metavar="LANG=FILE", help="subtitles in another language than the voice: that language's timing file, or a subs file from subs_build.py (repeat). Same sentences per slide as the voice, or the build stops")
    a = ap.parse_args()

    sb = json.loads(a.storyboard.read_text(encoding="utf-8"))
    timing = json.loads(a.timing.read_text(encoding="utf-8"))
    for f in a.data or []:
        d = json.loads(f.read_text(encoding="utf-8"))
        if sb.get("scene") == "placement":
            if "gcell" in d and "runs" in d:
                print(f"data: {f.name} -> {add_congestion_data(sb, d)}")
            else:
                print(f"data: {f.name} -> {add_placement_data(sb, d)}")
        elif sb.get("scene") == "pattern":
            print(f"data: {f.name} -> {add_pattern_data(sb, d)}")
        elif sb.get("scene") == "match":
            print(f"data: {f.name} -> {add_match_data(sb, d)}")
        else:
            sb.setdefault("floorplan", {})["data"] = data_from_checker(d)
    probs = check_storyboard(sb, a.storyboard.resolve().parent)
    if probs:
        print("storyboard problems:\n  " + "\n  ".join(probs), file=sys.stderr)
        return 1
    if timing.get("lang") and timing["lang"] != a.lang:
        print(f"timing file is for {timing['lang']}, not {a.lang}", file=sys.stderr)
        return 1

    a.out.mkdir(parents=True, exist_ok=True)
    n_rx = copy_reaction_audio(sb, a.storyboard.resolve().parent, a.out)   # v5.7: reaction clips -> <out>/reax/
    if n_rx:
        print(f"v5.7: {n_rx} reaction clip(s) copied to {a.out / 'reax'}")
    if a.inline_audio:
        audio_src = "data:audio/mp4;base64," + base64.b64encode(a.audio.read_bytes()).decode()
    else:
        dest = a.out / f"lesson-{a.lang}{a.audio.suffix}"
        if a.audio.resolve() != dest.resolve():
            shutil.copyfile(a.audio, dest)
        audio_src = dest.name

    head = GOOGLE
    if a.fonts:
        fdir = a.out / "fonts"
        fdir.mkdir(exist_ok=True)
        faces = []
        for (fam, wt), fn in FONT_FILES.items():
            src = a.fonts / fn
            if not src.is_file():
                print(f"missing font file {src}", file=sys.stderr)
                return 1
            shutil.copyfile(src, fdir / fn)
            faces.append(f"@font-face{{font-family:'{fam}';font-weight:{wt};font-style:normal;font-display:swap;src:url(fonts/{fn}) format('woff2')}}")
        head = "<style>" + "".join(faces) + "</style>"

    data = {"sb": sb, "timing": timing, "lang": a.lang}
    subs = {}
    for item in a.subs:
        code, _, f = item.partition("=")
        if not f:
            print(f"--subs needs LANG=FILE, not {item}", file=sys.stderr)
            return 1
        other = json.loads(Path(f).read_text(encoding="utf-8"))["sentences"]
        mine = timing["sentences"]
        bad = [n for n in sorted({s["slide"] for s in mine} | {s["slide"] for s in other})
               if sum(s["slide"] == n for s in mine) != sum(s["slide"] == n for s in other)]
        if bad:
            print(f"subtitles {code}: not the same number of sentences as the voice in slide(s) {bad} "
                  f"(run subs_build.py --against, or compare the two transcripts)", file=sys.stderr)
            return 1
        subs[code] = [s["text"] for s in other]
    if subs:
        data["subs"] = subs
    if a.storage_key:
        data["storageKey"] = a.storage_key
    if a.ui:
        data["ui"] = json.loads(a.ui.read_text(encoding="utf-8"))
    title = sb.get("pageTitle", sb.get("title", "Lesson"))
    title = title.get(a.lang, title.get("en", "Lesson")) if isinstance(title, dict) else title
    # read by build_player.py to list the parts
    esc_attr = lambda v: str(v).replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
    lt = sb.get("title", title)
    lt = lt.get(a.lang, lt.get("en", "")) if isinstance(lt, dict) else lt
    head += f'\n<meta name="lesson:title" content="{esc_attr(lt)}">\n<meta name="lesson:duration" content="{timing["duration"]:.1f}">'
    head += f'\n<meta name="lesson:engine" content="{VERSION}">'
    engine_js = (ENGINE / "lesson-engine.js").read_text(encoding="utf-8")
    if a.artifact:
        engine_tag = "<script>\n" + engine_js + "\n</script>"      # one self-contained file: inline the engine
    else:
        # v5.1: one shared, cached engine file next to the part folders instead of re-inlining it per part
        shared = a.out.parent / "lesson-engine.js"
        shared.write_text(engine_js, encoding="utf-8")
        engine_tag = '<script src="../lesson-engine.js"></script>'
    html = (ENGINE / "lesson.html").read_text(encoding="utf-8")
    html = (html.replace("__LANG__", a.lang).replace("__TITLE__", title).replace("__HEAD_EXTRA__", head)
            .replace("__CSS__", (ENGINE / "lesson.css").read_text(encoding="utf-8"))
            .replace("__ENGINE_TAG__", engine_tag)
            .replace("__AUDIO_SRC__", audio_src)
            .replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
    if a.artifact:
        import re
        html = re.sub(r"<!doctype html>\s*<html[^>]*>\s*<head>\s*<meta charset=\"utf-8\">\s*<meta name=\"viewport\"[^>]*>\s*", "", html, flags=re.I)
        html = html.replace("</head>\n<body>\n", "").replace("</body>\n</html>\n", "")
    out = a.out / "index.html"
    out.write_text(html, encoding="utf-8")
    print(f"{out} ({out.stat().st_size / 1e6:.2f} MB), {timing['duration']:.1f} s, {len(timing['sentences'])} sentences, words {timing.get('words', '?')}")
    # Build manifest (tooling, no engine version bump): exact invocation argv + UTC timestamp,
    # so engine rollouts can rebuild from cached audio/timings without command archaeology.
    try:
        manifest = {
            "tool": "build_lesson.py",
            "engine_version": VERSION,
            "argv": sys.argv[1:],
            "cwd": str(Path.cwd()),
            "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        (a.out / "build-cmd.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except Exception as e:
        print(f"warning: could not write build-cmd.json: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
