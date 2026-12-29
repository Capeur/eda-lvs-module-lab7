# Storyboard format (one JSON file per part, both languages)

The stage is a 960 × 540 drawing (16:9). Positions of nodes and camera shots use those units; overlay positions
use % of the stage (`x`, `y` = top-left corner). Copy `examples/lab03-part1/storyboard.json` and edit it.

## Times: anchors and references
Every `at`, `from`, `to` is a **time reference**:

| Reference | Meaning |
|---|---|
| `"@name"` | the word of anchor `name` (defined in `anchors`), in the page's language |
| `"@name+0.4"`, `"@name-0.3"` | shifted by seconds |
| `"slide:4"` / `"slide:4:end"` | start of the first / end of the last sentence of transcript slide 4 |
| `"start"`, `"end"` (`"start+0.2"`) | start / end of the part's audio |
| a number | seconds (avoid: breaks when the voice changes) |

```json
"anchors": {
  "sixteen":   { "slide": 1, "en": "sixteen", "fr": "seize" },
  "threeCuts": { "slide": 1, "en": "three#1", "fr": "trois#1" },
  "two":       { "slide": 4, "en": "two plus", "fr": "deux plus" },
  "edge":      { "slide": 3, "en": "edge", "fr": "arête", "edge": "end" }
}
```
- A word matches when it **starts with** the anchor (case and accents ignored; `l'équilibre` matches `équilibre`).
- `"three#1"` = the second "three" of that slide (counting from 0). Several words = consecutive words (`"two plus"`).
- `"edge": "end"` anchors the end of the word instead of its start; `"shift": 0.3` adds seconds.
- Anchors are searched only inside their slide. A missing word is an **error** in the checker, with the slide's
  words listed, so fix the anchor rather than guessing.
- Pick words that are **said when the thing should happen**: the noun or number that the picture shows.

## Graph, poses, splits, cameras
```json
"graph":  { "nodes": ["A","B","C","D","E"], "edges": [["A","B",5], ["A","C",1]], "groups": 2, "cap": 3 },
"poses":  { "base": { "A": [280,230], "B": [553,195] }, "split": { } },
"splits": { "good": "ABC|DE" },
"cameras": { "wires": [416, 262, 540] },
"divider": { "x": 570 }, "chip": { "x": 175, "y": 120, "w": 610, "h": 395 },
"thumbPose": "base", "freePose": "base", "goodCut": 3, "badCut": 9,
"widgets": { "counter": { "x": 81, "y": 68 }, "balance": { "x": 77, "y": 26 } }
```
- `splits` gives optional names (literal split strings work everywhere too). A camera is `[centre x, centre y, width]`;
  its height is width × 9/16. JSON has no comments: keep notes in the part's README.
- `cap` defaults to ceil(nodes / groups). A split is **legal** when every node is placed and each group has 1..cap nodes.
- A split string lists groups separated by `|` (`"ABC|DE"`, `"ABCDE"` = one group, `"none"` = nothing placed).
  Multi-letter names: separate with commas (`"n1,n2|n3"`).
- Colours never depend on group numbers: the group holding the alphabetically first node is blue, then green,
  amber, rose (same rule as the lab and its figures).
- Keep every pose 30 px inside the stage (the builder refuses otherwise). Leave the top 25 % free for headlines
  and the right 20 % for the counter or balance when they show. For a two-side split, put group 0 left of the divider.
- Camera shots are clamped to the stage; width 520–600 is a gentle zoom.

## Timeline: what changes, on which word
```json
"initial": { "pose": "base", "split": "none", "camera": "full", "shape": "node", "wires": false, "dim": 1 },
"timeline": [
  { "at": "@first",   "pose": "split", "split": "ABC|DE" },
  { "at": "slide:2",  "shape": "cell", "wires": true },
  { "at": "@many",    "camera": "wires" },
  { "at": "@several", "dim": 0.12 }
]
```
| Key | Values | Move time |
|---|---|---|
| `pose` | a pose name: nodes glide to it | 1.1 s |
| `split` | split string or name: colours change, the counter counts to the new cut | 1.2 s (count) |
| `camera` | shot name or `"full"` | 1.3 s |
| `shape` | `"cell"` (chip rectangles) or `"node"` (dots) | 0.9 s |
| `wires` | `true`: each edge drawn as w copper wires; `false`: one line | 1.0 s |
| `dim` | graph opacity (0.12 when a card covers it) | 0.6 s |

A new key starts from wherever the previous move had got to, so motion never jumps. But two keys of one track
closer than its move time make a rushed move; the checker warns. Fix: add a pause after the sentence
(`pauses`) or anchor the second key to a later word.

## Show windows (things on for a while)
```json
"show": [
  { "show": "cut", "from": "@cut", "to": "@need" },
  { "show": "heavy", "from": "@heaviest", "to": "slide:4", "edges": ["A-B", "D-E"] },
  { "show": "labels", "from": "@five", "to": "end", "stagger": 0.3 }
]
```
`weights` (edge numbers), `labels` (node letters; if any `labels` window exists, letters show only inside one;
`stagger` pops them one by one), `chip` (chip outline), `divider` (dashed line + tinted halves), `cut` (cut edges
red and dashed), `heavy` / `pulse` / `flash` (edge highlights; `edges` lists them, several windows can overlap),
`counter` (live cutsize), `balance` (bars per group), `cap` (the max line on the bars).

## Overlays (text on the stage)
Each: `{ "from", "to", "x", "y", "type", ... }`. Text fields are `{ "en": "...", "fr": "..." }`.

| type | fields | use |
|---|---|---|
| `headline` | `text`, `sub`, `size` (cqw, default 4.3) | the idea of the moment, top-left |
| `term` | `text` (the term, capitalised), `sub` (plain definition) | first time a word appears |
| `chip` | `text` | short labels that pile up (method names) |
| `tag` | `text` | one fact next to the picture |
| `tags` | `items: [{ text, at? }]` | 2–3 facts appearing one by one |
| `label` | `text`, `color` 0–3 | coloured caption over a group ("Team 1") |
| `vocab` | `items: [{ k, text, at }]` | a growing glossary |
| `eq` | `text` | an equation built term by term |
| `stamp` | `text` | a verdict ("useless") |
| `bigq` | `text` | a big "?" with a sentence; dim the graph |
| `compare` | `rows: [{ tone: "bad"/"good", label, value, note }]` | two outcomes side by side; dim the graph |
| `thumbs` | `items: [{ split, best?, bestLabel? }]` | small graphs with their cuts (computed) |
| `question` | (uses `question`) | the pause-and-guess card |
| `question` with `"q": i` | (uses `questions[i]`) | a mid-part "Pause & Predict" checkpoint card |
| `html` | `html` | escape hatch; avoid |

Inline markup inside any text:
- `{piece@name}` makes `piece` appear when anchor `name` is said (also `{piece@slide:3}`).
- `**accent**` gives blue bold, `!!red!!` gives red, and `##5##` marks a number.

## Question, bench, chapters, claims, pauses
```json
"question": { "at": "slide:6:end+0.5", "text": {...}, "hint": {...},
              "options": [ { "label": {...}, "reply": {...} } ] },
"questions": [   // v5.3: mid-part "Pause & Predict" checkpoints, in addition to the final "question" above
  { "at": "@midAnchor+0.6", "text": {...}, "hint": {...},
    "options": [ { "label": {...}, "reply": {...}, "correct": true,
                   "reaction": {   // v5.7 (optional): adaptive reaction for THIS option, played after the click
                     "audio": { "en": "reax/q0-o0.m4a", "fr": "reax/q0-o0-fr.m4a" },  // en required, fr/zh optional (en fallback)
                     "anim": { "kind": "pulse", "target": "g4,3" }   // scene hook cx.react(anim, {correct, qi})
                   } }, ... ] }   // 2-4 options, EN+FR label AND reply
],
"bench": { "deal": true, "seed": 3 },
"chapters": [ { "at": "start", "title": {...} } ],
"claims": [ { "split": "ACE|BD", "cut": 16, "legal": true }, { "deal": 3, "split": "ACE|BD" } ],
"pausing": { "between": 0.55, "scene": 0.9, "question": 1.3, "tail": 2.0 },
"pauses": [ { "after": "@sixteen", "sec": 1.3 }, { "after": "slide:2:end", "sec": 1.5 } ]
```
- The player **stops at `question.at`** (and at every `questions[i].at`) and waits for an answer on the stage.
  v5.2 finish flow: at the pause the asked card is pinned fully visible (opacity 1, above the scene dim — its fade
  would compute 0 exactly at the pause); clicking an option shows its reply and plays the win/miss sound but
  **freezes** (no resume, the card stays); pressing play (or Space) resumes and plays the rest, and the audio
  `ended` fires normally. v5.3: the card also has **Skip** and **Continue** buttons (both resume cleanly), and
  each question needs its own overlay of type `"question"` — bind a mid-part one with `"q": <index into
  "questions">`; an overlay without `q` binds to the legacy single `question` (the last question of the part).
  Embedded in the all-parts player, an answered card posts `answered` with `last` = whether it was the part's
  last question; the shell arms its next-part countdown only then (a mid-part checkpoint never advances the part).
  `build_lesson.py` checks the shape (2–4 options, EN+FR label and reply each, one card per question) and
  `check_lesson.py` checks the built page (pauses inside the audio, in order, ≥ 2.5 s apart).
- `bench.deal` adds the "deal a random split with seed" box. It uses the course's mulberry32 dealer, only for
  two-group partition labs.
- `claims` are checked against the rules. Put every number the narration or the texts say here.
- `pauses` override the silence after the sentence holding an anchor (see `voice-and-pacing.md`).

Page text: `pageTitle`, `eyebrow`, `title`, `lede`, `note` (all `{en, fr}`).

---

# Floorplan scene (`"scene": "floorplan"`, Lab 05 B*-tree and other floorplanning labs)

Everything above (anchors, time references, camera, dim, show windows, overlays, question, chapters, pauses) works
the same. What changes is the picture: a **B*-tree** on the left and the **floor** it packs on the right.
Worked example: `examples/lab05-floorplan-demo/` (EN + FR, 0 errors, 0 warnings).

## The rule the engine uses (the course's packBstar, written down in Lab 05)
Walk the tree in preorder: the node, then its whole left subtree, then its right child. The root sits at (0, 0).
A **left child goes next door**: x = parent.x + parent.w. A **right child goes upstairs**: x = parent.x.
Each block falls until it touches the **skyline** (the highest top under its width); the skyline rises to its top.
A turned block swaps its w and h. The engine recomputes every tree, so a wrong number fails the check.

## Data: build with the lab checker's JSON
```bash
python3 build_lesson.py ... --data <module>/examples/bstar-check.json    # bstar_check.py --json > that file
```
It gives the outline, the blocks, the colours (one per block id, the course's paper palette) and **every scene of
the checker as a named tree** (`golden`, `lift`, `swap_start`, `rotate_after`, `best`, ...). The engine re-packs
each one and reports an error if it disagrees with the checker (check_lesson prints "11 tree(s) ... all equal").
Without `--data`, give `floorplan.modules`, `floorplan.outline` and `floorplan.trees` yourself.

```json
"scene": "floorplan",
"floorplan": {
  "start": "golden",
  "trees": { "mine": "A(B(C,-),D)", "chainTurned": { "tree": "rotate_start", "rotated": ["D"] } },
  "labels": { "nextDoor": { "en": "next door", "fr": "à côté" }, "upstairs": { "en": "upstairs", "fr": "à l'étage" } },
  "claims": [ { "tree": "lift", "pos": { "D": [0, 3] }, "bbox": [9, 4], "area": 36, "wasted": 13, "legal": true } ],
  "treeBox": [20, 150, 370, 360], "gridBox": [430, 150, 506, 356], "extent": [12, 8]
}
```
- Tree strings: `name(left,right)`, `-` = empty slot, a leaf is just its name (`"A(B(C(E,-),-),D)"`).
  A named tree can also be `{ "tree": <string or name>, "rotated": ["D"] }`.
- `claims`: `tree` (+ `rotated`), and any of `walk` ("ABCED"), `pos` ({id: [x, y]}), `xD`/`yD`/`wD`/`hD`,
  `bbox` ([w, h]), `area`, `wasted` (bounding-box squares not covered), `legal` (fits the outline).
  Put **every number the narration or a text says** here.
- `treeBox`, `gridBox`: where the two drawings sit (stage units). The defaults leave the top band (y < 150) for the
  headline, the counter and the legal badge. `extent`: make the floor wide enough for a tree the learner may build.
  By default it fits the outline and every tree of the timeline.

## Timeline keys
```json
"initial": { "tree": "golden", "placed": 0, "panel": "tree" },
"timeline": [
  { "at": "@corner", "panel": "both", "placed": 1 },
  { "at": "@follow", "placed": 4 },
  { "at": "@swap",  "tree": "lift" },
  { "at": "@turn",  "tree": "rotate_after" }
]
```
| Key | Values | What you see | Move time |
|---|---|---|---|
| `tree` | a named tree or a tree string | names travel in the tree, blocks glide to their new places, a turned block rotates 90° | 1.2 s |
| `placed` | 0..n, `"all"`, `"none"`, or a block name (= up to and including it) | blocks counted in **walk order**: each flies out of its tree node, then falls onto the skyline; a jump of several drops them 0.55 s apart; a lower number removes blocks at once | 1.0 s per block |
| `panel` | `"both"`, `"tree"`, `"grid"`, `"none"` | fades the other drawing to 22 % (talk about one side) | 0.6 s |
| `camera`, `dim` | as above | zoom: frame the floor, e.g. `[702, 330, 556]` | 1.3 s / 0.6 s |

Tree nodes are **hollow** until their block is picked up, then filled with the block's colour. To make a block
fall again onto the skyline (Lab 05 part 3), lower `placed` at a scene change, then raise it on the word.

## Show windows (floorplan)
| show | extra fields | what |
|---|---|---|
| `skyline` | | the amber skyline of the blocks that have landed |
| `bbox` | | dashed bounding box with "w × h = area" (the label waits until the blocks stop moving) |
| `wasted` | | hatches the bounding box: the holes show the wasted squares |
| `walk` | `stagger` | walk-order badges ①..⑤ on the tree nodes, one after the other |
| `links` | `ids` (children) | "next door" / "upstairs" labels on the tree links (texts from `floorplan.labels`) |
| `coords` | `ids` | (x, y) at each block's lower-left corner |
| `dims` | | "3×2" inside each block |
| `highlight` | `ids` | a dark ring on the node and a dark outline on the block (several windows can overlap) |
| `counter` | `metric`, `label`, `good`, `bad`, `decimals` | one counter, top right. `metric`: `area` (default), `width`, `height`, `wasted`, `placed`, `x:D`, `y:D`. Green when ≤ `good`, red when ≥ `bad`. It counts in whole numbers while blocks move |
| `legal` | | badge "fits the 10 × 8 outline" / "sticks out" (the zone outside the outline is hatched red by itself whenever a block sticks out) |

Widget positions: `"widgets": { "counter": { "x": 80, "y": 3 }, "legal": { "x": 46, "y": 21.5 } }` (% of the stage).

## Overlays
All overlay types work. `thumbs` items are trees: `{ "tree": "golden" }`, `{ "tree": "best", "best": "@best",
"bestLabel": {...} }`; the caption is "w × h = area" unless `label` is given. Put thumbs or a question card over the
tree panel and set `"panel": "grid"` (or the reverse).

## Try it yourself (bench)
`"bench": { "ops": ["swap", "turn", "move"] }` (default: all three). Clicking a block (on the floor or in the tree)
pauses the lesson and starts "Your tree" from the tree on screen, with every block placed:
- **Swap two**: click two blocks, their names trade places in the tree (shapes travel with the names).
- **Turn one**: click a block, it turns 90°.
- **Move a leaf**: click a block with no child, then the block it should hang from (its left slot if free, else
  its right slot).
The readout gives the tree, the bounding box, the wasted squares and whether it fits; "Start again" goes back
to the lesson's tree. These are the Lab 05 moves (`bstar_check.py`: swap, rotate, move_leaf).

## Checks
`check_lesson.py` works unchanged. Tree nodes and the centre of each block count as "nodes": text must not cover
them. It also prints how many checker trees the engine re-packed (all must be equal).

## Before the voice exists: draft timing
`scripts/draft_timing.py` makes a silent audio and estimated word times from the transcript, with the same
pauses, so a storyboard can be written and checked right after the script (Stage 3), long before the voices.


---

# Placement scene (`"scene": "placement"`, Lab 07 simulated annealing and other placement labs)

Everything of the first part (anchors, time references, camera, dim, overlays, question, chapters, pauses) works the
same. The picture: the **chip floor** on the left (walls, cells, one box per net), a **thermometer**, and a **side
panel** on the right (the move in words, the dice bar, the tally, a chart). Worked example:
`examples/lab07-placement-demo/` (EN + FR, 0 errors, 0 warnings).

## The rule the engine uses (the course's saPlace, written down in Lab 07 Stage 2)
Per move: draw the cell (in the order A..F), the axis, the direction and the size (4 draws); the cell stays inside
the walls; Δ = new wirelength − current. **Δ ≤ 0: accepted, no draw.** Δ > 0: one more draw u, accepted when
u < e^(−Δ/T). Then T is multiplied by the cooling factor. The best is updated only by an accepted move that is
strictly better. Wirelength = for every net, width + height of the box around its cells.

## Data: build with the checker's traces (or, v5.1, the congestion checker's --json)
```bash
python3 build_lesson.py ... --data examples/trace_seed42_60.json examples/trace_seed199_60.json examples/seeds_1_200.json
python3 build_lesson.py ... --data examples/lab06-congestion-demo/data/congestion-check.json   # Lab 06 congestion_map_check.py --json
```
Each trace becomes a run named `seed<seed>_<moves>` (`seed42_60`, `seed42_300`, ...). The engine re-runs it and
compares every move (cell, axis, accepted, wirelength, dice draw); `check_lesson.py` prints
"3 run(s), 420 move(s) ... all equal". The seeds file feeds the `spread` picture and is compared seed by seed.

The **congestion checker's `--json`** (Lab 06, `congestion_map_check.py --json`) is also accepted: each run (name,
positions, ordered deposit events with `demandAfter`, demand / congestion / overflow / hottest / heat) becomes a
**static** placement run (`moves: 0`) that the engine replays and verifies event by event (R3/R6/R7/R2, recomputed
from the positions). The GCell lattice, the capacity and the heat palette become `placement.heat`; the cell
sizes become `placement.sizes`. `check_lesson.py --data <that file>` compares every claim with the file at
12-significant-digit precision and prints an all-equal line.

```json
"scene": "placement",
"placement": {
  "run": "seed42_60",
  "pads": ["A", "D"],
  "runs": { "mine": { "seed": 7, "moves": 60 } },
  "claims": [
    { "run": "seed42_60", "start": 52, "best": 49.6, "accepted": 44, "rejected": 16, "better": 11, "worse": 9, "free": 24, "bestMove": 45 },
    { "run": "seed42_60", "move": 1, "cell": "D", "dHpwl": 3, "T": 3, "p": 0.37, "u": 0.17, "accepted": true },
    { "seeds": true, "min": 13.7, "max": 52, "median": 36.0, "beat": { "seed": 42, "count": 197 } },
    { "formula": "p", "dHpwl": 3, "T": 3, "p": 0.37 },
    { "positions": "start", "hpwl": 52 }
  ]
}
```
- `runs`: extra runs the engine computes itself (not compared with the checker; prefer a checker trace).
- `pads`: cells drawn with a dark border (they still move: this lab has no fixed cell).
- `sizes` (v5.1): per-cell draw sizes `{ id: [w, h] }` — set from the congestion `--json` cells (widths 2 for A–D,
  1 for E–F in Lab 06); default 1×1 (labs without sizes render exactly as before).
- `heat` (v5.1, optional): the congestion heat grid. With `--data <congestion --json>` it is filled from the file
  (`chip`, `nx`, `ny`, `cellW`, `cellH`, `capacity`, `palette` = the `--json` heat stops); without `--data` the
  storyboard may pin it itself, including `tiles` (a static cong matrix) and `maxC`:
  ```json
  "heat": { "chip": {"W": 12, "H": 8}, "nx": 4, "ny": 2, "cellW": 3, "cellH": 4, "capacity": 2,
            "palette": [{"u":0,"rgb":[255,255,255]},{"u":0.333,"rgb":[15,107,92]},{"u":0.667,"rgb":[180,83,9]},{"u":1,"rgb":[159,18,57]}],
            "maxC": 3.5, "tiles": [[0,0],[3.5,0],[0,0],[0,0]] }
  ```
  The GCell lattice is drawn as per-axis grid lines on the floor (the walls / sandbox semantics are untouched;
  with a heat block the chip rect and the integer grid follow `chip.W` × `chip.H`, so a non-square 12×8 chip
  works). Each tile is painted with the palette: `u = clamp(cong/maxC, 0, 1)` (R5 — `maxC` from the file; an
  oversubscribed tile (> 1) is not a colour boundary), segment `i = min(n-2, floor(u*(n-1)))`, `f = u*(n-1) - i`,
  RGB lerped between the stops, `alpha = 0.15 + 0.7u`.
- **Claims** (a number is compared to the precision it is written with: `49.6` accepts 49.575):
  - a run: `start`, `best`, `final`, `bestMove` (0 = never beat the start), `accepted`, `rejected`, `better`, `worse`,
    `free`, `draws`, `clamped`, `peak`, `Tend`;
  - one move (`"move": k`): `cell`, `axis`, `dHpwl`, `T`, `p`, `u`, `accepted`, `kind` (better / worse / free),
    `hpwl`, `bestSoFar`, `clamped`;
  - the seeds: `min`, `max`, `median`, `minSeed`, `maxSeed`, `finalAboveBest`, `beat: { seed, count }`;
  - the seeds also take `count` (200) and `worstRank: { seed, rank }` (seed 42 is the 3rd worst);
  - the formula: `{ "formula": "p", "dHpwl", "T", "p" }`; a placement: `{ "positions": "start" or {id: {x, y}}, "hpwl" }`,
    and with `"net": 4` the wirelength of that one net (nets are numbered from 0);
  - two runs with the same seed: `{ "run": "seed42_300", "sameAs": "seed42_60", "moves": 60 }` (same first 60 moves).
  - v5.1, one deposit event of a congestion run: `{ "run": "congested_seed", "event": 4, "net": 4,
    "pins": ["A","B","C","D"], "bbox": [4,2,5,3], "hpwl": 2, "share": 2, "tiles": [[1,0]],
    "demandAfter": { "1,0": 6 } }` (`demandAfter` as a full matrix also works);
  - v5.1, run-level heat claims (the final map of a congestion run): `{ "run": "congested_seed", "start": 7,
    "demand": 7, "hottest": {"i":1,"j":0,"v":3.5}, "ovtotal": 5, "ovmax": 5, "ovcount": 1 }` (`start` = total HPWL);
  - v5.1, a raw placement with heat claims: `{ "positions": {"A": {"x":6.5,"y":2}, ...}, "hpwl": 11.5,
    "ovtotal": 7.5, "ovcount": 2, "hottest": {"i":1,"j":0,"v":3.625} }`.
  Put **every number the narration or a text says** here.
- `floorBox`, `sideBox`: where the floor and the side panel sit (defaults `[36,168,344,344]` and `[470,168,460,344]`;
  the top band, y < 160, is for the headline and the counter).

## Timeline keys
```json
"initial": { "run": "seed42_60", "move": 0, "side": 0 },
"timeline": [
  { "at": "@nudges", "side": 1, "move": { "to": 1, "until": "@accepted+1.2",
      "phases": { "delta": "@three", "dice": "@chance", "verdict": "@accepted" } } },
  { "at": "@watch",   "move": { "to": "all", "until": "@fortyfour-0.2" } },
  { "at": "@another", "run": "seed199_60", "move": { "to": "all", "over": 5 } }
]
```
| Key | Values | What you see |
|---|---|---|
| `run` | a run name | switches to that run **at move 0** (add `move` in the same item to start replaying) |
| `move` | a number, `"all"`, or `{ "to", "over" (seconds) or "until" (time reference), "detail", "phases", "stop" }` | plays the moves from where the run is up to `to` |
| `deposit` (v5.1) | a number, `"all"`, or `{ "to", "over", "until" }` | replays the run's ordered deposit events up to that count: each event repaints the heat tiles from its `demandAfter` (without a `heat` block this only drives the heat counters) |
| `walker` | `"top"`, `"dip"`, `"hill"`, `"valley"` | the ball of the `landscape` sketch rolls there along the curve (1.5 s) |
| `side` | 0..1 | opacity of the side panel (0 while only the floor matters, or under a question card) |
| `camera`, `dim` | as in the other scenes | zoom on the floor: e.g. `[208, 340, 520]` |

- **One move** (`to` = previous + 1) plays **in detail**, 2.8 s by default: a dashed ghost slides to the proposed
  place and the dashed boxes of its nets show what would change (a hit wall turns red) → "wires +3.0" → the dice
  marker runs along the bar and stops at u (green part = the chance) → verdict (accepted / rejected / free move,
  "new best"), the cell moves or the ghost goes back. `phases` pins those three steps to words so the picture
  follows a slow explanation. `"detail": true` forces this for several moves (each gets an equal share of the time).
- **Several moves** play **fast** (0.22 s each, between 1.5 and 9 s; or `over` / `until`): cells glide, a rejected
  move flashes red, the counters and the chart follow.
- **Stop before the dice**: `{ "to": 1, "stop": "delta" }` plays the ghost and "wires +3.0" and holds there (the move
  is not decided: counter, tally and chart do not change); `"stop": "dice"` also shows the dice landing but not the
  verdict. A later key with the same `"to"` plays the rest. Use it under a card that asks "keep it?".
- A lower `move` jumps back at once. A move key that starts before the previous replay has finished is an **error**.

## Show windows (placement)
| show | extra fields | what |
|---|---|---|
| `nets` | `ids` (net numbers from 0), `only` | the box of each net (a two-pin net also has its wire). `ids` makes those nets stand out; with `"only": true` the others fade |
| `netlabels` | `ids` | the wirelength of each net, next to it |
| `counter` | `metric`, `label`, `good`, `bad`, `decimals` | one counter, top right. `metric`: `hpwl` (default; it follows the cells while they move), `best`, `temp`, `move`, `accepted`, `rejected`, `final`; v5.1 heat metrics (need a `heat` block): `demand` (accumulated total demand so far), `ovtotal`, `ovmax`, `ovcount`, `hottestTile` (shows `i,j v`) — they follow the `deposit` replay |
| `heat` (v5.1) | | the GCell lattice and the per-tile colours (from `placement.heat`); without a `show: "heat"` window the grid is on from the start |
| `move` | | the move in words: "Move 12: cell B, x +0.7", the change in wirelength, the verdict |
| `dice` | | the chance bar and the dice marker ("not worse: accepted, no dice" when Δ ≤ 0) |
| `thermo` | | the thermometer with T |
| `tally` | `kinds` | "accepted 44 · rejected 16"; with `"kinds": true` also "11 better · 9 worse · 24 free" |
| `chart` | `best` | wirelength after each move, the start line, and the best so far (dashed; `"best": false` hides it until best is taught) |
| `bestpos` | | dashed outlines where the cells were at the best so far |
| `highlight` | `ids` | a ring around those cells — and, v5.1, around tiles: an id `"t{i},{j}"` rings that GCell (e.g. `["t1,0"]` rings the hottest tile) |
| `piles` | | cells drawn on top of each other get one red ring and a "×4" badge |
| `landscape` | `labels` | the "walking downhill in fog" sketch in the side area: a shallow dip, a hill, a deeper valley, and a ball moved by the `walker` track. Label texts in `placement.landscape.labels: { dip, valley }`. It does not follow `side`; keep `move`, `dice`, `tally`, `chart` and `spread` off while it shows |
| `spread` | `seeds`, `median`, `stagger` | one dot per seed at its best wirelength (stacked), the median, and labels for `seeds: [42, 199, 134]`. It takes the place of the chart and reaches higher: end `move`, `dice` and `tally` before it starts |

Numbers on the stage use the page's decimal sign (49.6 in English, 49,6 in French).

## Overlays
All overlay types work. `thumbs` items: `{ "run": "seed42_60", "move": 60 }` (`"move": "best"` = the best placement)
or `{ "positions": {id: {x, y}} }` for any placement; caption = the wirelength unless `label` is given.

## Try it yourself (bench)
Always on. **Drag a cell** (or focus it and use the arrow keys): the lesson pauses and the readout gives the
wirelength of the learner's placement — and, v5.1, with a `heat` block, also the **total overflow and the
oversubscribed-tile count** beside it (R7, strict > 0, computed with the file's `capacity`; e.g. dragging A to
(6.5, 2) in the Lab 06 demo shows wirelength 11.5, overflow 7.5 over 2 tiles). **One move** plays the next move of
the run in detail and explains it in a sentence; **Run to the end** replays the rest and sums it up; **Seed**
starts another run; **Start again** resets.

## Checks
`check_lesson.py` works unchanged. Cells, the move card, the dice bar, the tally, the chart, the spread and the
thermometer count as "nodes": text must not cover them (fade the side panel with `side: 0` under a question card).

## Sounds (placement)
Nothing to write in the storyboard: the scene makes its cues from the move keys. A detailed move: a swipe when the
ghost slides, a knock when it hits a wall, a rising note when the wires get longer (falling when shorter), a rattle
when the dice rolls, then the verdict (rising tick = accepted and better, two-note tick = accepted although worse,
soft tick = free move, low thud = rejected, chime = new best). A fast replay ticks once per move, more softly and
never more than about 14 times a second. The walker of the landscape and the side panel make a swipe. In the try-it
panel: grab, a note per change while dragging (higher = shorter wires), drop; "One move" and "Run to the end" play
their verdicts, and a run that beat the start ends on a three-note chime.
To let a question card play the right / wrong sound, add `"correct": true` or `false` to its options.

## The stage's own words (5.1)
The scene writes a few words itself (the move card, the verdicts, the tally, the counter labels, the try-it panel).
They must be the words the narration uses. Replace any of them per language at the top level of the storyboard:
```json
"strings": { "fr": { "plMoveLine": "Mouvement {k} : cellule {c}, {axis} {d}", "plVFree": "mouvement neutre", "plFree": "neutres" } }
```
Placement keys: `plMoveLine` ({k} {c} {axis} {d}), `plDelta` ({d}), `plVAcc`, `plVRej`, `plVFree`, `plVBest`, `plAcc`,
`plRej`, `plBetter`, `plWorse`, `plFree`, `plChance` ({p}), `plNoDice`, `plWire`, `plBest`, `plTemp`, `plMoveN`, `plFinal`,
`plMoves`, `plStartLine` ({v}), `plBestLine` ({v}), `plSpread`, `plMedian` ({v}), `plSeedN` ({s} {v}), the v5.1 heat
counter labels `plDemand`, `plOvTotal`, `plOvMax`, `plOvCount`, `plHottest`, and for the try-it
panel `plSeed`, `plStep`, `plRun`, `plReset`, `plHint`, `plStart`, `plBack`, `plDrag`, `plDragOv` ({h} {l} {ov} {n}), `plStepMsg`, `plRunMsg`, `plHowFree`,
`plHowDice`, `plAtMove`, `plNoBest`, `plDone`, `plYours`, `plPaused`. The built-in French says "coup", "coup gratuit",
"graine", "acceptés / refusés"; the built-in English says "move", "free move", "seed", "accepted / rejected".

---

# Routing scene (`"scene": "routing"`, v5.7 — detailed-routing labs, e.g. pin access)

Everything above (anchors, time references, camera, dim, show windows, overlays, questions + v5.7 reactions,
chapters, claims, pauses) works the same. The picture is a **track grid** (default 12×8, M1 horizontal / M2
vertical) with blockage rectangles, one labelled pin per cell, computed **access-point markers** and dashed
pin→access arrows when a pin nudges off a blockage.

```json
"scene": "routing",
"routing": {
  "nx": 12, "ny": 8, "box": [110, 130, 740, 380], "cap": 1,
  "blockages": [{ "x": 5, "y": 2, "w": 2, "h": 2 }],
  "pins": { "A": { "x": 1, "y": 1 }, "B": { "x": 8, "y": 1 }, "E": { "x": 5, "y": 3 }, "F": { "x": 6, "y": 3 } },
  "poses": { "cluster": { "A": { "x": 4, "y": 2 }, ... } }
},
"claims": [
  { "pin": { "x": 2.5, "y": 0.5 }, "expect": [2, 0] },
  { "pins": { "A": {"x":1,"y":1}, "E": {"x":5,"y":3} }, "expect": { "A": [1,1], "E": [4,3] } }
]
```

- **The pin rule is canonical** (shared with the course cores `shared/dr_core.py` / `shared/detailed-routing-core.js`):
  `pin_grid(x,y)` = round-**half-even** (Python `round()`: (0.5,0.5)→(0,0), (2.5,0.5)→(2,0)) clamped to
  `[0,nx-1]×[0,ny-1]`; if that cell is inside a blockage, nudge to the **first free neighbor4** in the order
  (1,0), (-1,0), (0,1), (0,-1). `claims` are recomputed with exactly this rule by the engine and fail the check
  on any mismatch.
- Timeline keys: `pins` (a pose name from `routing.poses` or an inline `{id:{x,y}}`; pins glide, 1.1 s),
  `access` 0/1 (access markers fade in, 0.6 s), `arrows` 0/1 (nudge arrows, 0.6 s), `block` 0/1 (blockage emphasis,
  0.5 s), `hl` (step: an array of cell ids `"A"` or grid points `"g5,3"` to ring), plus the common `camera`/`dim`.
- Show windows: `highlight` with `ids` (same as the placement scene) rings cells / grid points while open.
- Try-it bench: select a pin (A–F buttons or click the pin), then nudge it by 0.5 with the arrow buttons; the readout
  lists every cell's live access point.
- **v5.7 reactions**: `anim` kinds the scene implements — `shake` (target `"block"` shakes the blockage red, or a
  cell id shakes that pin), `flash` (target rings/flashes red = wrong), `pulse` (target expands a green ring =
  right), `arrow` (target cell's nudge arrow lights up). `target` is a cell id (`"E"`), a grid point (`"g4,3"`)
  or `"block"`.

---

# Pattern scene (`"scene": "pattern"`, v5.9 — DRC-style layout pattern matching, e.g. learn_pattern_matching; v5.12.0 adds enclosure measurement/marker + marker `rule_id`, opt-in and additive; v5.13.0 adds the "Dark Silicon CAD" design system, a top safe-zone camera clamp + auto-compact titles, spring camera easing, 3D-lift/focus dim and kinetic micro-animations)

Everything above (anchors, time references, camera, dim, show windows, overlays, questions + v5.7 reactions,
chapters, claims, pauses) works the same. The picture is a **chip floor** with **axis-aligned rectangles on
layers** (M1 / M2 / VIA, one fill colour per layer, the course core's palette by default), **measurement
overlays** (edge-pair gap, w × h width) with **pass/fail verdict badges**, and **violation markers** with a
count widget. Worked example: `examples/pattern-demo/` (EN + FR, 0 errors, 0 warnings).

## The rules the engine uses (the course core, `platform/assets/pattern-matching-core.js`)
- **min space (edge pair)**: two shapes of the same layer violate when their **facing vertical edges** are
  closer than `min_space[layer]` — `horizGap(a,b)`: the y-projections must overlap, then the gap is
  `b.x0 - a.x1` (or the mirror); overlapping in x gives gap 0. Pairs that miss in y have no facing edge pair.
- **min width (region)**: a shape violates when `min(w, h) < min_width[layer]`.
- The engine recomputes **every** violation from the shapes + rules (`emitMarkers` = matchWidth + matchSpace)
  and compares with the checker's `markers` **both ways**: a marker the rules do not imply, or a violation the
  file does not list, is an error. `check_lesson.py` prints the all-equal line.

## Data: build with the checker's JSON
```bash
python3 build_lesson.py ... --data examples/pattern-demo/data/tiny-patterns.json
```
The file (also pinnable directly in the storyboard's `pattern` block) has this shape — keep it simple and
explicit, a checker `--json` flag can emit exactly this:
```json
{
  "chip": { "x0": 0, "y0": 0, "x1": 24, "y1": 16 },
  "layers": ["M1", "M2", "VIA"],
  "colors": { "M1": "#2a6f97", "M2": "#bc4749", "VIA": "#6a994e" },
  "shapes": [ { "id": "A", "layer": "M1", "x0": 2, "y0": 2, "x1": 10, "y1": 6 } ],
  "rules": { "min_width": { "M1": 3, "M2": 3, "VIA": 2 },
             "min_space": { "M1": 2, "M2": 2 },
             "min_enclosure": { "VIA_in_M1": 1, "VIA_in_M2": 1 } },
  "markers": [ { "type": "space", "layer": "M1", "shapes": ["A", "B"], "value": 1, "limit": 2, "rule_id": "S.M1" },
               { "type": "width", "layer": "M1", "shapes": ["D"], "value": 1, "limit": 3, "rule_id": "W.M1" },
               { "type": "enclosure", "layer": "VIA", "shapes": ["V"], "value": null, "limit": 1,
                 "inner": "V", "inner_layer": "VIA", "outer_layer": "M2", "rule_id": "E.VIA_M2" } ],
  "measurements": [ { "type": "space", "shapes": ["A", "B"], "value": 1, "limit": 2 },
                    { "type": "enclosure", "shapes": ["V"], "outer_layer": "M2", "value": null, "limit": 1 } ]
}
```
- `shapes` use corner coordinates (`x0,y0` lower-left, `x1,y1` upper-right, y up), like the course core.
- `colors` is optional (defaults to the course palette above); `pattern.box` `[x, y, w, h]` (stage units)
  places the chip drawing (default `[70, 130, 820, 370]`, top band free for headlines).
- `markers` is optional: without it the engine derives the markers itself from the rules. Marker types:
  `"space"` (shapes = the pair, left first), `"width"` (shapes = the single shape) and — **v5.12.0** —
  `"enclosure"` (shapes = the inner shape; `value` = the best containing outer's minimum margin, `null`
  when no outer contains the inner; plus `inner`/`inner_layer`/`outer_layer`). Every marker may carry an
  optional `rule_id` (the deck rule id): it is preserved, painted on the badge (`RULE_ID · text`) and
  claimable — it is display metadata, not part of the both-ways identity.
- **v5.12.0 opt-in:** enclosure implication activates only when the data opts in — `"enclosure": true` in
  the pattern block, or any enclosure marker/measurement in the file. Without the opt-in the engine implies
  exactly the v5.11.0 width+space markers (existing data files are unaffected). Enclosure semantics (course
  core): the inner passes when ANY containing outer has all four margins `>=` the rule's limit; rules are
  keyed `"<inner_layer>_in_<outer_layer>"` in `rules.min_enclosure`.
- `measurements` (optional): precomputed measurements the engine verifies against the shapes (v5.12.0:
  `"enclosure"` entries compare null-safe — `value: null` matches "no containing outer").
- **Claims** (storyboard `claims`): `{ "space": ["A","B"], "value": 1, "limit": 2 }`,
  `{ "width": "D", "value": 1, "limit": 3 }`, `{ "markers": 2 }`, and — **v5.12.0** —
  `{ "enclosure": "V", "outer_layer": "M2", "value": null, "limit": 1 }` +
  `{ "rule_id": "E.VIA_M2" }` — recomputed with the canonical rules.
  Put **every number the narration or a text says** here. **A `markers` claim must not exceed the number of
  markers the engine implies from the data** (measured on learn_drc Lab 06, v5.11.0: `{"markers": 3}` failed
  with `-> {"markers": 2}` because data without the enclosure opt-in implies width+space only; with the
  v5.12.0 opt-in the same instance implies 3).

## Timeline keys
```json
"initial": { "camera": "full", "focus": "all", "markers": 0 },
"timeline": [
  { "at": "@chip",   "camera": "chip" },
  { "at": "@ab",     "camera": "A,B", "focus": "M1" },
  { "at": "@gap",    "gap": ["A", "B"] },
  { "at": "@marker", "markers": 1 },
  { "at": "@d",      "camera": "D", "gap": "none", "edges": ["D"] },
  { "at": "@minw",   "edges": [], "width": "D" }
]
```
| Key | Values | What you see | Move time |
|---|---|---|---|
| `camera` | `"full"` (whole stage), `"chip"` (whole chip), a shape id `"A"`, a pair `"A,B"`, `[cx, cy, w]`, or a `cameras` name | zoom/pan; shape shots leave a generous margin for the measurement overlays | 1.3 s |
| `focus` | a layer name, `[layers]`, or `"all"` | the other layers dim to 22 % (focus M1 while M2/VIA fade) | 0.5 s |
| `hl` | a shape id or `[ids]` | dark ring on those shapes (step) | 0.4 s |
| `edges` | `"A"` (all four) or `["A:bottom", "A:top", …]` — sides: `bottom`, `top`, `left`, `right` | thick amber highlight on those edges, one at a time or all (step) | 0.4 s |
| `gap` | `["A", "B"]` or `"none"` | the edge-pair measurement: facing edges emphasized, a double arrow with the numeric gap, and a verdict badge (`gap v · min space l`, green pass / red violation); different layers or no y-overlap shows a muted note instead | 0.5 s |
| `width` | `"D"` or `"none"` | the width measurement: `w` and `h` dimension arrows on the shape and a `min(w,h) = v · min width l` verdict badge beside it (kept inside the current camera view) | 0.5 s |
| `enclosure` | `"V"`, `{"inner":"V","outer_layer":"M2"}` or `"none"` (v5.12.0) | the enclosure measurement: four margin arrows (left/right/bottom/top) between the inner shape and its best containing outer, per-side values, and a `margin v · min enclosure l` verdict badge; a muted note when no rule matches or no outer contains the inner | 0.5 s |
| `markers` | `0..n`, `"all"`, or `[indices]` | the violation flag badges (space marker between the pair, width marker on the shape) pop in one by one; the counter widget follows | 0.5 s |
| `dim` | 0..1 | scene opacity (dim under a question card) | 0.6 s |

## Show windows (pattern)
| show | extra fields | what |
|---|---|---|
| `highlight` | `ids` | a dark ring on those shapes while open (several windows can overlap) |
| `counter` | | the marker-count widget (it also shows by itself whenever markers are on screen); position via `"widgets": { "counter": { "x": 3, "y": 78 } }` (% of the stage) — keep it clear of the shapes in every camera shot |

## Overlays
All overlay types work (`thumbs` is not implemented for this scene). Headlines sit in the top band; dim the
scene (`dim: 0.25`) under a question card so the card never covers a shape (dimmed layers are excluded from
the checker's collision test).

## Try it yourself (bench)
Always on, three modes (buttons above the readout): **Pair (space)** — click two shapes on the stage; the scene
pauses, draws the gap measurement and the readout gives `gap v · min space l` + pass/violation (different
layers or no facing edge pair are explained instead). **Width** — click one shape; the readout gives
`w × h`, `min(w,h) = v · min width l` + the verdict. **Enclosure** (v5.12.0) — click the inner shape; the
readout gives the best containing outer, `margin v · min enclosure l` + the verdict (a muted note when no
rule matches the layer or no outer contains the shape). A violating measurement also raises its marker badge
and the counter. "Back to the lesson" resumes. Note: a shape covered by a higher layer (e.g. a VIA on M1) is
clicked on its exposed part.

## v5.7 reactions
`anim` kinds: `shake` / `flash` / `pulse` with `target` = a shape id (red shake/flash = wrong, green pulse =
right), and `pop` with `target` = `"marker:<i>"` — the marker badge pops (green when the answer is right, red
shake when wrong). Example: the correct option of a "how many markers?" question pops `"marker:1"` green.

## The stage's own words (v5.9)
All scene strings go through I18N (`en` / `fr` / `zh`, zh falls back to en) and can be overridden per language
at the top level of the storyboard, like the placement scene:
```json
"strings": { "fr": { "ptFail": "non conforme", "ptGapLine": "écart {v} · espace min {l}" } }
```
Keys: `ptStage`, `ptBench`, `ptPaused`, `ptBack`, `ptPair`, `ptWidthMode`, `ptClickHint`, `ptPickTwo`,
`ptPickOne`, `ptGap`, `ptMinSpace`, `ptMinWidth`, `ptPass`, `ptFail`, `ptMarkers`, `ptGapLine` ({v} {l}),
`ptWidthLine` ({v} {l}), `ptMarkSpace` ({v} {l}), `ptMarkWidth` ({v} {l}), `ptNoPair`, `ptDiffLayer`,
`ptShapeAria` ({n}), and v5.12.0: `ptEncMode`, `ptEncLine` ({v} {l}), `ptMarkEnc` ({v} {l}), `ptNoOuter`
({layer} {id}), `ptNoEncRule` ({layer}), `ptPickInner`.

## v5.13.0 — "Dark Silicon CAD" design system, safe-zone, spring camera, kinetic motion

**Shared palette (design tokens).** The pattern scene is re-skinned with the same `--ds-*` CSS custom
properties the interactive lab uses (`lab-src/violation-markers.css`), declared on `:root` and
`html[data-theme="dark"]` in `engine/lesson.css`: deep silicon-slate board (`--ds-board` `#0d1117` dark /
`#f6f8fb` drafting-paper light), 1-unit grid (`--ds-grid`) + chip border (`--ds-grid-strong`), **cyan M1**
(`--ds-m1`), **diagonally hatched coral M2** (`--ds-m2`, SVG `<pattern>` `#pt-hatch-m2`), **amber-gold VIA
with a crosshair** (`--ds-via`, SVG `<pattern>` `#pt-cross-via`), and **crimson-red violation pills**
(`--ds-violation`). CSS `fill`/`stroke` rules override the JS hex presentation attributes, so the data
file's optional `colors` map is now only a fallback for layers without a CSS rule. No storyboard change is
needed — the re-skin is automatic on rebuild.

**Top safe-zone (fixes headline-vs-figure overlap).** Headline/subtitle overlays are HTML and never move
with the SVG camera, so a zoomed camera used to push the chip border up into the title band (the
"Our chip: five shapes, eight rules" overlap). v5.13.0 clamps the camera **every frame** via the scene
`clampCamera(cam, headRect)` hook: the core measures each visible headline's layout rect, **auto-fits** any
that would exceed 20 % of the stage height (transform `scale()` toward the top-left anchor, so long FR/ZH
titles shrink instead of overlapping), and passes the union rect down; the pattern scene's `safeCam` nudges
the viewBox until no figure (chip border + shape bodies) intersects it — horizontal borders and shapes are
cleared vertically, the chip's full-height left/right borders horizontally. When no title is on screen the
clamp is a no-op, so figures are never shoved into bottom widgets. When the camera is zoomed the engine
toggles `.cam-zoomed` on the stage and CSS auto-compacts titles (`.hl` 2.7cqw `!important`, `.sub` 1.7cqw —
`!important` because a storyboard `size` sets an inline font-size). **No storyboard change is required**;
`check_lesson.py` §3b asserts zero headline/subtitle-vs-figure intersection across keyframes (validated to
FAIL on pre-v5.13.0 builds).

**Critically damped camera easing (v5.13.1).** The pattern `camera` track uses `ease: cx.easeCam` —
smootherstep (`6p⁵−15p⁴+10p³`): zero velocity AND zero acceleration at both ends, strictly monotonic
(**no overshoot/bounce** — it replaces the v5.13.0 easeOutBack spring, which measurably drove the camera
6.7 viewBox units past its target and bounced back). The core clamps the interpolated camera to the scene
bounds. Reduced-motion (`D≈0`) makes moves instant. Other scenes keep the default cubic `ease` unless they
opt in with `ease:` on their camera track.

**Smooth safe-zone camera (v5.13.1, vertical-only since v5.13.2).** The render-time safe-zone clamp
offset glides during playback (fast attack while a title is coming, slower release when it leaves)
with a safety override that instantly snaps any component that would under-clear a fully-shown
(opacity > 0.9) headline, so `check_lesson.py` §3b stays at 0/0. Seeks, scrub drags and API renders
(`__lesson.render`) snap the camera instantly — a pure function of `t`, so MP4 recording and the
checker are unaffected. **Since v5.13.2 the clamp is vertical/scale-only — it never nudges viewBox.x**
(the v5.13.0 horizontal "dodge" slid the whole view sideways to clear a zero-area boundary touch:
measured +78.4 vx on the Lab 06 "whole deck" beat, chip centerX 0.500 → 0.396 → 0.500). The offset is
computed from the segment **destination** camera, so the ease runs straight to an already-safe target.
Cameras interpolate in (cx, cy, scale) with a fixed 16:9 viewBox (`cx.mixCam`), keeping the target's
screen position locked. `check_lesson.py` §7 asserts the chip's screen centerX never shifts
horizontally, never reverses direction within a transition, and stays static during holds.

**3D lift & focus dim.** A highlighted shape (`.hl`) lifts slightly off the board (`translate(0 -3)` +
CSS `drop-shadow` cast shadow) while unfocused layers dim (the existing focus track dims to 22 %). Skipped
under `prefers-reduced-motion` and never fights a reaction shake.

**Kinetic micro-animations** (GPU-only, reduced-motion safe): dimension arrows draw themselves in via
`stroke-dashoffset` (the `mline` helper, driven by the measurement alpha); violation pills spring-pop on
reveal (easeOutBack scale as alpha goes 0→1); highlighted shapes cast a lift shadow.

**Overlap gate (`check_lesson.py` §3b).** `window.__lesson.boxes()` now tags each text overlay with its
`type` (so headlines are identifiable) and measures the whole headline container (so the `.sub` subtitle is
inside the same box); the pattern scene emits the chip frame as four thin `kind:"figure"` border strips
plus the shapes as `kind:"node"`. §3b warns on any headline/subtitle overlap with a `figure`/`node` box
beyond a 2 % tolerance, sampled across every keyframe.

---

# Match scene (`"scene": "match"`, v5.14.0 — LVS device matching, e.g. learn_lvs Lab 07 "device-match")

Everything above (anchors, time references, camera, dim, show windows, overlays, questions + v5.7 reactions,
chapters, claims, pauses) works the same. The picture is **two columns of device cards** — schematic left,
layout right — with **curved binding arrows** between bound pairs, **per-pair type verdicts** (✓/✗ badges
stamped at each arrow's midpoint) revealed one pair at a time, and a **matched/mismatches counter** widget.
Worked example: `examples/match-demo/` (EN + FR, 0 errors, 0 warnings).

## The rule the engine uses (the course core, `platform/assets/lvs-core.js` `matchDevices` / `solvers.py` `match_devices`)
For each `[layoutId, schematicId]` of `binding.devices` **sorted by layoutId in code-point order** (NOT
`localeCompare` — a Gate 0 probe proved `localeCompare` diverges from Python `sorted()` on mixed-case/numeric
ids: `["X0","x1","A","a"]` code-point-sorts to `["A","X0","a","x1"]` = Python, while `localeCompare` gives
`["a","A","x1","X0"]`): look up both devices, `ok = (layout.type === schematic.type)`; push
`{layout, schematic, type, ok}` to `matched` or `mismatches`; `count = matched.length`,
`mismatchCount = mismatches.length`. The engine recomputes the match from schematic+layout+binding and
compares with the data file's `match` block **both ways**: an entry the rule does not imply, or a pair the
file does not list, is an error. `check_lesson.py` prints the all-equal line.

## Data: build with the LVS checker's JSON
```bash
python3 build_lesson.py ... --data examples/match-demo/data/tiny-lvs.json
```
The file (also pinnable directly in the storyboard's `match` block) has this shape — keep it minimal and
fully recomputable, a checker `--json` flag can emit exactly this:
```json
{
  "schematic": { "devices": [ { "id": "mn1", "type": "nmos", "pins": { "G": "a", "D": "y", "S": "vss" } } ] },
  "layout":    { "devices": [ { "id": "X0", "type": "nmos", "pins": { "G": "net_a", "D": "net_y", "S": "net_vss" } } ] },
  "binding":   { "devices": { "X0": "mn1" } },
  "match":     { "matched": [ { "layout": "X0", "schematic": "mn1", "type": "nmos", "ok": true } ],
                 "mismatches": [], "count": 1, "mismatchCount": 0 }
}
```
- `schematic.devices` / `layout.devices`: `{id, type, pins}` — `pins` maps pin names to net names (drawn as
  small mono `G→a D→y S→vss` labels on the card). `type` drives the type badge colour (nmos = cyan
  `--ds-m1`, pmos = coral `--ds-m2`, the shared `--ds-*` tokens).
- `binding.devices`: maps **layout** device id → **schematic** device id.
- `match` (optional): the golden result. Without it the engine derives the result itself; with it, every
  entry is verified both ways (0-DELTA). **Policies pinned from the Gate 0 audit:** code-point sort order
  everywhere; explicit `null` (never a dropped key) for absent values; a **dangling binding reference**
  (layout or schematic id missing) is a clean build-time validation error naming the id
  (`match: binding references unknown layout device 'X9'`), not a runtime crash.

## Timeline keys
```json
"initial": { "camera": "full", "bind": 0, "verdicts": 0, "hl": [], "dim": 1 },
"timeline": [
  { "at": "@binding",   "bind": 1 },
  { "at": "@matchword", "verdicts": 1, "hl": ["X0", "mn1"] },
  { "at": "@yes",       "verdicts": 2, "camera": "pair:X1" },
  { "at": "@two",       "camera": "full", "hl": [] }
]
```
| Key | Values | What you see | Move time |
|---|---|---|---|
| `bind` | `0`/`1` | the curved binding arrows between bound pairs fade in/out | 0.6 s |
| `verdicts` | `0..n`, `"all"` | pair verdicts (✓/✗ badges at each arrow's midpoint + card rings + arrow colour) revealed one pair at a time **in code-point order of the layout id**; the counters follow only the revealed verdicts | 0.5 s (step) |
| `hl` | a device id or `[ids]` | dark ring on those device cards (step) | 0.4 s |
| `camera` | `"full"`, `"pair:<layoutId>"`, a device id, `[cx, cy, w]`, or a `cameras` name | zoom/pan; `pair:X0` frames both cards of the X0↔mn1 pair plus the arrow between them | 1.3 s |
| `dim` | 0..1 | scene opacity (dim under a question card) | 0.6 s |

## Show windows (match)
| show | extra fields | what |
|---|---|---|
| `counter` | | the matched/mismatches widget (two mini-counters side by side); position via `"widgets": { "counter": { "x": 36, "y": 80 } }` (% of the stage) — keep it clear of the cards |
| `highlight` | `ids` | a dark ring on those device cards while open (several windows can overlap) |

## Claims
- `{ "matched": 2, "mismatches": 0 }` — the recomputed counts (either key alone also works).
- `{ "pair": "X0", "ok": true, "type": "nmos", "schematic": "mn1" }` — a per-pair verdict (`ok`, `type`,
  `schematic` all optional; any mismatch fails the claim).
- `{ "device": "mn1", "side": "schematic", "type": "nmos" }` — a device type lookup (`side` defaults to
  `"schematic"`).
Put **every number the narration or a text says** here.

## Try it yourself (bench)
Always on. **Click a layout device card** on the stage: the lesson pauses and the card's type flips
(nmos ↔ pmos); the pair's verdict badge, arrow colour, card ring and both counters update live, recomputed
by the engine from the same `matchDevices` rule (a pure view of the model). The readout gives the flipped
type, the pair line and the verdict. Schematic cards are not clickable. "Back to the lesson" resumes.

## v5.7 reactions
`anim` kinds: `shake` / `pulse` / `flash` with `target` = a device id (red shake = wrong, green pulse =
right). Example: the correct option of a "will they match?" question pulses the schematic device green.

## The stage's own words (v5.14.0)
All scene strings go through I18N (`en` / `fr` / `zh`, zh falls back to en) and can be overridden per
language at the top level of the storyboard:
```json
"strings": { "fr": { "lmMismatch": "DÉSACCORD", "lmPairLine": "{l} ↔ {s} · {t}" } }
```
Keys: `lmStage`, `lmBench`, `lmPaused`, `lmBack`, `lmSchematic`, `lmLayout`, `lmMatched`, `lmMismatches`,
`lmMatch`, `lmMismatch`, `lmClickHint`, `lmPickOne`, `lmPairLine` ({l} {s} {t}), `lmFlip` ({id} {t}),
`lmDeviceAria` ({n}), `lmBound`, `lmNoBinding`, `lmTypesDiffer` ({a} {b}).

## Layout & the v5.13.x safe-zone
The two-column layout keeps the top ~30 % of the stage clear for headlines (cards start at y=160 in
960×540 space; column headers at y=130–154), so at the `full` camera no figure intersects the headline
band and the `clampCamera` safe-zone (vertical/scale-only, same as the pattern scene) never needs its
scale fallback — which would zoom center-x-locked and shift the two columns sideways. Device cards are
emitted as `kind:"node"` boxes for the checker's collision test; dimmed cards (`dim` < 0.6) are excluded.
