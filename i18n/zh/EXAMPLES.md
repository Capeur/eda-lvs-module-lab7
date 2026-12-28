# 示例 — 器件匹配（learn_lvs 实验 07）

## 目标

> **衔接（来自实验 06）：** 在实验 06 中，你把每个版图器件绑定到一个原理图名称——但
> 绑定只是一种声明。实验 07 来验证它：每一对绑定在器件类型上是否一致？

给定原理图器件、版图器件和绑定表（在实验 06 中构建），对每一个**绑定对**判定两个器件在**类型**上是否一致，并产生带计数器的 `matched[]` /
`mismatches[]` 划分。绑定只是一种声明——本模块验证它。

范围（课程地图）：图构建和绑定表本身属于之前的实验；匹配之后的任何
连通性比较属于之后的实验，超出此处范围。

## API

```python
validate_binding(data)  # -> None, or raises ValueError with the exact R5 message
match_devices(data)     # -> {"matched": [entry, ...], "mismatches": [entry, ...],
                         #     "count": int, "mismatch_count": int}
```

- `data` 是从 `examples/*.json` 文件加载的实例字典（与
  `courses/learn_lvs/common/solvers.py` 相同的调用约定，因此可以比较）。
- `entry = {"layout": str, "schematic": str, "type": str, "ok": bool}`——恰好这四个键。
  `"type"` 是**版图**器件的类型，两种类型不一致时也如此。
- `"mismatchCount"` 也被接受；线格式（`--json`）始终拼写为 camelCase。
- 在悬空引用或缺少绑定表时，抛出带确切 R5 消息的 `ValueError`。

## 规则（准确写出）

| # | 规则 |
|---|---|
| R1 | 绑定对按**码点排序的版图 id 顺序**处理（Python `sorted()`）：绝不是文件顺序，绝不是区域/数值排序，绝不是把对字符串化后再排序。`["X0","x1","A","a"]` → `["A","X0","a","x1"]`；`["X1","X10","X2"]` → `["X1","X10","X2"]`；`["X1","X1+"]` → `["X1","X1+"]`（前缀排在前面）；星形平面 id 按真实码点排序，而不是 UTF-16 码元。 |
| R2 | `ok = (layout.type == schematic.type)`；条目记录**版图**类型。仅有名字绑定**不**算匹配。 |
| R3 | `ok` 条目追加到 `matched[]`，其余追加到 `mismatches[]`，各自按处理顺序；`count = len(matched)`，`mismatchCount = len(mismatches)`。 |
| R4 | **没有绑定条目的器件被忽略**——不匹配，不属于不匹配，不计数。 |
| R5 | **提前验证**：第一个悬空引用（码点顺序，先检查版图 id）抛出 `ValueError("binding references unknown layout device '<id>'")` / `("... unknown schematic device '<id>'")`；缺少绑定表抛出 `ValueError("missing binding.devices table")`；存在但为空的表 `{}` 是有效的，匹配 0/0。绝不是原始的 `KeyError`/`TypeError`。 |
| R6 | `--json` 线文档**恰好**携带匹配场景的键（`{schematic, layout, binding, match}`；卡片 `{id, type, pins}`；`binding {devices}` 仅此；`match {matched, mismatches, count, mismatchCount}`；条目 `{layout, schematic, type, ok}`）。每个键始终存在——缺失的值是显式的 `null` 或空容器，绝不丢弃。卡片保持文件顺序；绑定键按码点排序输出。仅匹配范围。 |
| R7 | **确定性**：任何地方都没有 PRNG；Python 与 JS 双胞胎 0-DELTA 一致（`--vs-node`）。 |

## 伪代码

```text
validate every binding.devices entry up front                    # R5
for each layout id L in code-point-sorted binding.devices keys:  # R1
    S   ← binding.devices[L]
    ok  ← (layout[L].type == schematic[S].type)                  # R2
    entry ← {layout: L, schematic: S, type: layout[L].type, ok: ok}
    append entry to matched if ok else to mismatches             # R3
count ← len(matched);  mismatchCount ← len(mismatches)           # R3
devices with no binding entry never appear                       # R4
```

## 黄金值表

粘贴自 `python3 examples/match_devices_check.py --show`（下面每个数字都来自
检查器；在故意更改规则后用 `--dump-goldens` 重新生成）。

### 文件实例（`examples/*.json`）

| 实例 | 处理顺序（R1） | 黄金值结果 | 为什么重要 |
|---|---|---|---|
| `tiny_lvs.json` | X0, X1 | matched: X0→mn1 (nmos, ok), X1→mp1 (pmos, ok)；**count=2, mismatchCount=0** | 典型反相器：两对绑定类型都一致。 |
| `type_flip.json` | X0, X1 | matched: X0→mn1 (nmos, ok)；mismatches: X1→mp1（**type=nmos**, ok=false）；**count=1, mismatchCount=1** | 类型检查让一对绑定翻转——只看名字的匹配会错误地放过 X1→mp1。条目记录的是**版图**类型（nmos），而不是 mp1 的 pmos。 |
| `sort_order.json` | 文件顺序 x1, X2, X10, A0 → **A0, X10, X2, x1** | matched: A0→mp1, X2→mn2, x1→mp2；mismatches: X10→mn1 (pmos vs nmos)；**count=3, mismatchCount=1** | 码点顺序，而非文件顺序：`A0` < `X10` < `X2` < `x1`（`A`<`X`<`x`；`X10`<`X2` 因为 `1`<`2`）。 |
| `unbound_device.json` | X0, X1 | 与 tiny_lvs 相同：**count=2, mismatchCount=0** | 版图 X2 和原理图 mn2 没有绑定条目——它们无处出现（R4）。 |
| `empty_binding.json` | （无） | matched=[], mismatches=[]，**count=0, mismatchCount=0** | 存在但为空的表是有效的：零对绑定匹配 0/0。 |
| `dangling_layout.json` | X0, X9 | **清晰的 ValueError：`binding references unknown layout device 'X9'`** | 提前验证指名悬空 id；根本不产生任何判定（R5）。 |
| `dangling_schematic.json` | X0 | **清晰的 ValueError：`binding references unknown schematic device 'mn9'`** | 一对的原理图一侧同样会被验证（R5）。 |

### 比较器探针（检查器内的代码探针——R1/R5/R6 的回归测试）

| 探针 | 黄金值 | 为什么重要 |
|---|---|---|
| `mixed_case_sort` | 顺序 **A, X0, a, x1**；count=4 | 码点顺序把大写排在小写之前——区域排序会给出不同的顺序（Gate 0 D1）。 |
| `prefix_keys` | 顺序 **X1, X10, X2**；count=3 | 前缀排在其扩展之前；然后 `1` < `2`。 |
| `prefix_pair_sort` | 顺序 **X1, X1+**；count=2 | 键排序，而非字符串化对排序：把 `"X1+,mp1"` 与 `"X1,mn1"` 当作字符串排序会颠倒它们（`+` < `,`）。 |
| `astral_codepoint` | 顺序 **X\uE000, X\U0001F600**；count=2 | 真实码点（0xE000 < 0x1F600）；UTF-16 码元顺序会颠倒它们。 |
| `type_mismatch` | mismatches: X0→mn1（**type=pmos**, ok=false）；**count=1, mismatchCount=1** | 不一致时条目仍记录**版图**类型（R2）。 |
| `null_pin_wire` | match 不变（count=2, mismatchCount=0）；线格式保留 `"G": null` | 缺失的值在线格式上保持**显式 null**——绝不丢弃键（R6，Gate 0 D2/D3 策略）。 |
| `missing_binding` | **清晰的 ValueError：`missing binding.devices table`** | 完全没有 `binding` 部分——清晰的错误，而不是原始崩溃（R5）。 |
| `missing_devices_key` | **清晰的 ValueError：`missing binding.devices table`** | `binding` 存在但没有 `devices`——同样的清晰错误（R5）。 |

## 试试这些

```bash
python3 examples/match_devices_check.py                  # every instance + probe, reference impl
python3 examples/match_devices_check.py --show           # the rules + every golden table
python3 examples/match_devices_check.py --instance examples/type_flip.json
python3 examples/match_devices_check.py --impl my_match.py                        # check YOUR functions
python3 examples/match_devices_check.py --impl examples/ok_impl.py                 # correct impl: all PASS
python3 examples/match_devices_check.py --impl examples/wrong/wrong_name_only.py    # must FAIL
python3 examples/match_devices_check.py --vs-node        # JS twin vs Python: 0-DELTA, live
python3 examples/match_devices_check.py --json           # the match-scene data file (storyboard.md)
python3 examples/match_devices_check.py --json --instance examples/dangling_layout.json
#   -> stderr: match: binding references unknown layout device 'X9'   (exit 1)
python3 examples/match_devices_check.py --json-dir /tmp/lvs-bundle   # scene files + traces.json + seeds.json
```

### 故意错误的实现（`examples/wrong/`）——每一个都必须失败

| 文件 | 破坏的规则 | 实测结果 |
|---|---|---|
| `wrong_name_only.py` | R2——从不比较类型（仅有绑定不算匹配） | exit 1, 13 FAIL |
| `wrong_file_order.py` | R1——按文件顺序迭代绑定 | exit 1, 9 FAIL |
| `wrong_locale_sort.py` | R1 / Gate 0 D1——不区分大小写（区域风格）排序 | exit 1, 6 FAIL |
| `wrong_dangling_crash.py` | R5 / Gate 0 D4——没有提前验证，原始 `KeyError` | exit 1, 4 FAIL |
| `wrong_dropped_keys.py` | R6 / Gate 0 D2-D3——为空时丢弃键 | exit 1, 20 FAIL |
| `wrong_unbound_counted.py` | R4——把未绑定器件计入 `mismatch_count` | exit 1, 6 FAIL |
| `wrong_schematic_type.py` | R2——条目 `type` 记录原理图一侧 | exit 1, 7 FAIL |
| `ok_impl.py`（正确） | 无 | exit 0, **130 PASS, 0 FAIL, 0 SKIP** |

## 入门提示（问*为什么*）

1. 在 `sort_order.json` 中，为什么 X10 比 X2 先处理，而 A0 又为什么最先处理？
2. 在 `type_flip.json` 中绑定说 X1→mp1。为什么这一对仍然是不匹配——条目记录的是谁的类型？
3. 为什么 `unbound_device.json` 给出的计数器与 `tiny_lvs.json` 完全相同？
4. `empty_binding.json`（0/0）与缺少绑定表（清晰错误）之间有什么区别，为什么这条线划在那里？
5. 为什么悬空引用必须在产生任何判定**之前**被拒绝，而不是仅仅跳过那一对？

> **交接（到实验 08）：** 类型一致是必要条件但不充分：两个器件可能在类型上匹配，而它们的引脚却落在错误的网络上。实验 08 在重命名后比较引脚连通性。
