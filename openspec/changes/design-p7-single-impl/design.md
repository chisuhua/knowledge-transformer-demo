# design-p7-single-impl · design

> 配套提案：`proposal.md`（AC-P0-1…AC-P0-7）。

## 1. 真源与现状

**真源**（`docs/architecture/design-e2e-predicates.md` §8）：

> **定义 D**：`is_arch_choice(c) ⇔ len(c.options) ≥ 2 且 ∀o ∈ c.options: o.option_id ∈ OPTION.id 集合`
>
> I12①、投影器取载体、`apply_patch` 的内核专属写权判定，**三者必须共用同一实现**。

**现状两处判定式**：

| 位置 | 表达式 | 口径 |
|---|---|---|
| `workflow-transformer/design/project.py:104-106` | `len(c.get("options") or []) >= 2 and all(o.get("option_id") in opt_ids for o in c["options"])` | ∀ + `len ≥ 2` ✅ 合真源 |
| `workflow-transformer/design/materialize.py:32` | `any(row.get("option_id") in option_ids for row in node.get("options", []))` | 任一命中、**无 `len ≥ 2`** ❌ 偏离 |

## 2. 收敛形态：唯一实现 + 转调

真源要求「共用同一实现」⇒ 目标形态是**判定式在代码里只存在一份**，两侧都调用它。

### 2.1 为什么唯一实现留在 `project.py`（不新建模块、也不把它搬走）

| 候选 | 判定 |
|---|---|
| 新建 `workflow-transformer/design/p7.py` 当唯一实现 | ❌ `project.py` **不能改**（落地顺序守卫，见 §3）⇒ `project.py` 里的旧判定式搬不走 ⇒ 仍有两份 ⇒ 不满足真源 |
| 把判定式搬到 `p7.py`，**改** `project.py` 转调 | ❌ 同上：`project.py` 一改就破坏 `identify_steps` |
| **保留 `project.py` 的实现当唯一实现，`materialize.py` 转调它** | ✅ `project.py` 现有实现**本就合真源** ⇒ 零改动即达成「单一实现」 |

### 2.2 `materialize.py` 的改法

```python
import project as project_mod          # 新增：P7 的唯一实现（真源同形）
# …
def find_arch_choice(graph: dict):
    """返回该图的架构选型题节点（没有 ⇒ `None`）。

    ⚠️ **P7 的唯一实现**在 `project.find_arch_choice`（真源：
    `docs/architecture/design-e2e-predicates.md` §8 定义 D）—— 本模块**不持有第二份
    判定式**。旧实现用 `any(...)` 且缺 `len ≥ 2` ⇒ 偏离真源（已移除）。
    """
    hits = project_mod.find_arch_choice(graph)
    return hits[0] if hits else None
```

**被删除的**：`materialize.is_arch_choice(node, option_ids)`（本地判定式）。

- 调用方核查：全仓 `is_arch_choice` 的调用点**只有** `materialize.py` 内部；`design/tests/test_materialize.py` 的 import 列表**不含**它 ⇒ 删除无外部影响。
- `materialize.find_arch_choice(graph)` 的**返回语义不变**（第一个匹配或 `None`）⇒ 只收敛**判定口径**。
- `option_nodes(graph)`（OPTION 节点表）**保留** —— 它不是 P7 判定式，`build_skeleton` / `backfill` 在用。

### 2.3 为什么用「整图」接口而不是「单节点」接口

`project.find_arch_choice(g)` 的入参是**整张图**（它内部自取 `OPTION.id` 集合）。`materialize` 需要的判定是**单节点**语义，但 `materialize.find_arch_choice` 本来就拿得到**整张图** ⇒ 直接转调整图接口即可，**不需要**构造「伪图」把节点塞进去（那会引入一层无意义的适配）。

⚠️ `materialize.is_arch_choice(node, option_ids)` 的 `option_ids` 入参消失 ⇒ 该函数整体删除（无调用方）。

## 3. 约束：`project.py` 不可改（落地顺序守卫）

`compiler/tests/test_landing_order.py`：

```python
PROJ_FILES = ["workflow-transformer/design/project.py",
              "workflow-transformer/design/validate.py",
              "workflow-transformer/design/check_artifacts.py"]        # :44-46
…
a_commits = commits_touching(PROJ_FILES, {"M", "R"})
…
return {…, "A": a_commits[-1] if a_commits else None, …}              # :199
```

- `identify_steps` 的 docstring 明写：「**change A 是多提交的**（C1…C7 逐 Task 提交）⇒ 不能只认『首个改 `project.py` 的提交』…排序判据取**最后一个**」（`:173-175`）。
- `CONSTRAINTS = [("012","0"), ("A","0"), ("0","reproj")]`（`:71`），`order_violations` 判 `p1 >= p2` 即红（`:285`）。
- ⇒ **在 change 0 / 关闭提交之后新改 `project.py`**，会把 change A 的落点推到**最末** ⇒ `("A","0")` 判红 ⇒ **落地顺序守卫被破坏**。
- ⇒ 本 change 的实现文件**必须不含** `PROJ_FILES` 的任何一项 ⇒ 只动 `materialize.py`（不在 `PROJ_FILES` 内）✓

⚠️ 该脆弱性本身已登记为遗留 **R4**（交 architect / planner 裁决判据健壮性），本 change 不改守卫判据。

## 4. 守卫 G-k：代码侧的 P7 单实现判据

### 4.1 为什么需要新守卫（现有 G-d 为什么不够）

- **G-d**（`test_predicate_source.py:27`）的禁写集是 `["is_arch_choice(c) ⇔"]`，扫描范围是 `iter_doc_files()` ⇒ **只扫 `docs/**/*.md`**，**不扫代码** ⇒ 对 `materialize.py` 的偏离**零判别力**。
- **G-j**（`:67-81` 的 `find_index_style_lookups_in_code`）已有**代码侧**形态 ⇒ P7 应当照它补一条。

### 4.2 判据设计（AST 级，避免注释 / docstring 误命中）

**为什么用 AST 而不是文本扫描**：本仓既有代码侧守卫 `test_single_impl.py` 已用 AST 判据；文本扫描会被 docstring 里的 `all(` / `any(` 误命中，也会漏掉跨行的判定式。

```python
P7_CALLS = ("all", "any")

def find_p7_decision_sites_in_code():
    """生产代码里 P7 判定式站点：`(all|any)(…)` 且实参触及 `option_id` ⇒ [(relpath, lineno, funcname)]。

    ⚠️ **排除测试目录**（测试要构造反例）与守卫自身（守卫含禁写集与自检样本）。
    ⚠️ AST 级 ⇒ 注释与 docstring **不会**被误命中。
    """
```

判定式站点 = `ast.Call` 且 `func` 是 `Name("all"|"any")` 且该调用的 AST 子树里出现属性名 `option_id`。

**三条断言**（对应 AC-P0-1 / AC-P0-2 / AC-P0-7）：

| # | 断言 | 反例（必须能判红） |
|---|---|---|
| 1 | 站点**恰好 1 处**，且 `relpath == "workflow-transformer/design/project.py"` | 新增第二份实现 ⇒ 站点数 2 ⇒ 红 |
| 2 | 该站点用 **`all`**（∀），不是 `any` | 还原旧实现（`any`）⇒ 红 |
| 3 | `any` 形态的站点计数 **= 0** | 同上 |

**反例自检（防空集恒真）**：守卫自带合成样本 —— 把旧实现形态（`any(row.get("option_id") in option_ids …)`）喂给检查器 ⇒ 必须被报出；把真源形态（`all(o.get("option_id") in opt_ids …)`）喂进去 ⇒ 必须**不**被报成 `any` 形态。

### 4.3 `len ≥ 2` 半边怎么守

定义 D 有两半：`len ≥ 2` 与 `∀`。AST 的「`all`/`any` 调用」只覆盖 `∀` 半边 ⇒ `len ≥ 2` 半边用**函数体文本**判：

- 断言：`project.py` 的 `find_arch_choice` 函数源码里含 **`>= 2`**（与 `len(` 同现）。
- 反例自检：合成一份**只有 `all`、没有 `len ≥ 2`** 的函数体 ⇒ 必须报红。

## 5. 反例夹具（3 条）

在 `workflow-transformer/design/tests/test_materialize.py` 新增（**只读夹具、物化到内存副本**，与该文件既有纪律一致）：

| # | 合成图 | 期望 `project.find_arch_choice` | 期望 `materialize.find_arch_choice` |
|---|---|---|---|
| 1 | 1 个 CHOICE，`options` **长度 1**，其 `option_id` **命中** `OPTION.id` | `[]`（**不**满足 D：缺 `len ≥ 2`） | `None` |
| 2 | 1 个 CHOICE，`options` 长度 2，**一个命中一个不命中** | `[]`（**不**满足 D：`∀` 不成立） | `None` |
| 3 | 1 个 CHOICE，`options` 长度 2，**两个都命中** | `[该 CHOICE]` | 该 CHOICE 节点 |

⇒ 断言**两侧结果一致**（转调 ⇒ 必然一致；但断言它是为了在有人把 `materialize` 改回本地实现时立刻红）。

⚠️ 这 3 条**在旧实现下第 1、2 条会红**（旧 `any` 口径：case 1 命中 ⇒ 认；case 2 任一命中 ⇒ 认）⇒ **夹具有判别力**。

## 6. 实施顺序（TDD）

| 步 | 动作 | 期望 |
|---|---|---|
| 1 | 写 3 条反例夹具 + G-k 守卫（含 3 条反例自检） | **红**（旧实现：case 1/2 红；G-k：站点数 2 ⇒ 红） |
| 2 | 改 `materialize.py`：删本地判定式 + 转调 `project` | 夹具转绿；G-k 仍红（若 project.py 的站点判定写错）⇒ 调试至绿 |
| 3 | 跑全量回归（4 个测试目录 + `sha256sum -c`） | 全绿 |
| 4 | 落地顺序守卫复核（`test_landing_order.py` 全量，不 skip） | 全绿、`order_violations` 为空 |
| 5 | `git diff --stat` 核对零产物影响 | 只含 3 个实现/测试文件 |

## 7. 风险与回退

| # | 风险 | 处置 |
|---|---|---|
| R1 | `materialize.py` 新增 `import project` ⇒ 拖入 `validate` 依赖（`jsonschema`/`referencing`） | `design/tests` 本就依赖 `jsonschema` ⇒ 不新增环境要求；`validate.py` 不 import `project.py` ⇒ 无循环 import |
| R2 | `materialize.find_arch_choice` 仍取第一个匹配（真源要求多架构 ⇒ BLOCKED） | 本 change 只收敛判定口径；取用策略**已登记**为遗留（交 architect/planner） |
| R3 | `build_skeleton` 在「无满足 D 的题」时仍新建骨架 | 既有行为，**不变** |
| R4 | `identify_steps` 用 `a_commits[-1]` ⇒ 后续任何改 `PROJ_FILES` 的提交都会破坏守卫 | 本 change 规避（不碰 `PROJ_FILES`）；脆弱性本身**已登记**为遗留 |
| 回退 | 本 change 为**单提交**且零产物影响 | `git revert <sha>` 即完全回退（不改夹具 / 产物 / schema） |
