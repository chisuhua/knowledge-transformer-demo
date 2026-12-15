# design-p7-single-impl

> **状态：实施中**（2026-12-15 立项）。范围 = **P7 谓词单实现收敛 + 代码侧守卫补判别力**。
> 触发：本会话为「真 E2E 还缺什么」做缺口盘点时，实测发现 **P7（架构选型题识别）存在两份判定式且其中一份偏离真源**；
> 该偏离**当前潜伏**（五份主夹具上两实现零分歧），但真 E2E 一旦让模型产出新 CHOICE 就会显现 ⇒ 必须先于真 E2E 收敛。
> 上游依据：oracle 咨询（2026-12-15，推荐「路径 A」，判定 APPROVE）；用户裁决 **P-2 粒度 = 只管写不可达**（P-2 判据改写属 `design-e2e-backend-p2-rewrite`，**不在本 change**）。

## Why

真源 `docs/architecture/design-e2e-predicates.md` §8（定义 D）明写：

> `is_arch_choice(c) ⇔ len(c.options) ≥ 2 且 ∀o ∈ c.options: o.option_id ∈ OPTION.id 集合`
>
> **I12①、投影器取载体、`apply_patch` 的内核专属写权判定，三者必须共用同一实现。**

现状：**两份判定式，口径不一致，且其中一份偏离真源**。

| 实现 | 口径 | 合真源 |
|---|---|---|
| `workflow-transformer/design/project.py:104-106` | `len ≥ 2` 且 **∀**（`all`） | ✅ |
| `workflow-transformer/design/materialize.py:24-32` | **任一**（`any`）命中，且**缺 `len ≥ 2`** | ❌ 偏离 |

后果（真 E2E 语境下的真实风险，不是理论风险）：

1. **投影侧与物化侧对「什么是架构选型题」判法不同** ⇒ 模型产 patch → 落图 → 再投影 ⇒ 前后语义漂移 ⇒ E2E 必红，且**红因看似「模型产错了」**，实为实现漂移 ⇒ 归因极难。
2. **分歧发生在写侧**：真源 §8「支持范围：单架构选型图。**多于一个满足 D ⇒ I12① FAIL → `BLOCKED` 人工裁决**」——`materialize` 的 `any` 口径会把**不满足 D** 的图误判为架构选型图并去建骨架/回填 `difference`，与该裁决机制直接冲突；而 `materialize.build_skeleton` 在同一 run 里**先产生写 op** ⇒ 分歧会污染一次真实 run 的**已发生的内核写操作**（不像读侧错误那样无副作用）。

**为什么现有守卫没抓到**：`compiler/tests/test_predicate_source.py` 的 **G-d** 只扫**文档**（`docs/**/*.md`），且只查字面形态 `"is_arch_choice(c) ⇔"` ⇒ 对**代码**里的第二份实现**零判别力**。G-j 有代码侧形态（`find_index_style_lookups_in_code`），P7 没有 ⇒ 这就是缺口。

## What Changes

1. **`materialize.py` 收敛到单一实现**：删除其本地 `is_arch_choice` 判定式；`find_arch_choice(graph)` 改为**转调** `project.find_arch_choice(graph)`（真源唯一实现），保持既有返回语义（**第一个**匹配节点或 `None`）。
2. **新增代码侧守卫 G-k**（`compiler/tests/test_predicate_source.py`）：P7 判定式（以 AST 判「`all`/`any` 调用且实参触及 `option_id`」）在**生产代码**里必须**恰好 1 处**、位于 `workflow-transformer/design/project.py`、且用 `all`（∀）而非 `any`。
3. **新增 3 条反例夹具**（`workflow-transformer/design/tests/test_materialize.py`）：`len=1 且命中 ⇒ False` / `len=2` 一中一不中 ⇒ `False` / `len=2` 全命中 ⇒ `True`，并断言**两处实现结果一致**。

### ⚠️ 为什么不改 `project.py`（而是让它当唯一实现）

`compiler/tests/test_landing_order.py::identify_steps` 以 **`a_commits[-1]`**（**最后一个**触碰 `PROJ_FILES` 的提交）作为 change A 的落点（`:170-178`，注释明写「change A 是多提交的 ⇒ 排序判据取**最后一个**」），而 `PROJ_FILES = [project.py, validate.py, check_artifacts.py]`（`:44-46`）。

⇒ **任何在 change 0 / 关闭提交之后新改 `project.py` 的提交，都会把 change A 的识别点推到最末** ⇒ `order_violations` 的硬约束 `("A","0")`（A 必须早于 0）会**判红** ⇒ 落地顺序守卫被破坏。

⇒ 本 change **不碰 `project.py`**（`materialize.py` 不在 `PROJ_FILES` ⇒ 不影响）。`project.py` 现有实现**本就符合真源** ⇒ 直接把它当唯一实现，`materialize.py` 转调即可达成「三者共用同一实现」，**且零产物影响**。

## Out of Scope

- **不改** `project.py` / `validate.py` / `check_artifacts.py`（理由见上）；**不改**任何 `graph.json` / `graph.schema.json`；**不改** `artifacts/**` / `handoff.json`；**不改** `compiler/fixtures/SHA256SUMS`。
- **不裁决**「多架构图（多于一个满足 D）时 `materialize` 取第一个 vs 真源要求 `BLOCKED` 人工裁决」——这是同一偏离的**另一面**，涉及 `materialize` 的**取用策略**而非判定口径。本 change 只收敛**判定口径**（两者对「哪些题算架构选型题」的判断）；取用策略**归 architect / planner 裁决**，已在本提案登记（见「遗留登记」）。
- **不改** ADR-002 的 P-2 判据（用户 2026-12-15 裁决：粒度 = 只管写不可达）—— 该改写属独立批次 `design-e2e-backend-p2-rewrite`，需 architect 开轮 + critic 审稿。
- **不实现** `RolePatchEnvelope` / `apply_patch` / `gate_machine.py` / `check_e2e` / runner CLI（属 `design-e2e-runtime` 后续批次与 `design-gate-machine`）。
- **不改** `compiler/kernel/**`（`probe.py` 的 P-4/P-6 硬编码 `_ok`、两处 `collect_patch()` 空串、`adapter.py:84` 缺 `/api` 前缀、runner 无 CLI / 缺 `patch_applied` 事件）—— 属真 E2E 链路批次，**不在本 change**。

## 验收标准

> 每条给出**可机判**的形式与证据命令；**判据判红 ≠ 通过**。

- [ ] **AC-P0-1 单一实现**：**域实现代码**里 P7 判定式**恰好 1 处**，且位于 `workflow-transformer/design/project.py`。
  > 判据：G-k 的 AST 判据（`all`/`any` 调用 + 实参触及 `option_id` + 子树含**成员于某集合**的 `In` 比较）；证据：`python3 -m unittest compiler.tests.test_predicate_source -v`。
  > ⚠️ **扫描集口径**（critic SF-2 后收紧）：只扫**域实现模块**（`workflow-transformer/{design,plan,exec}` 顶层 `*.py` + `compiler/**` 递归）⇒ **不含**交付/夹具载荷树（`exec/case*/`、`exec/exercise/`、各案例目录）⇒ 不产生与 P7 无关的误红。
- [ ] **AC-P0-2 口径同形**：唯一判定式用 **`all`**（∀）且函数体内存在 **`len(...) >= 2`** 形态（`ast.Compare` + `ast.GtE` + 常量 `2` + 左操作数是 `len(...)` 调用）⇒ 与真源定义 D 三要素齐备。
  > 判据：同上守卫的两条断言 + **AST 级**（⇒ docstring 里的同形文本**不算** ⇒ 该断言不退化成空判据）；**反例自检**：变异真实实现 `>= 2` → `>= 1` 必须报红。
  > ⚠️ **写法被钉死**：`len(x) > 1` / `2 <= len(x)` 语义等价但**会判红**（刻意：写法漂移会让真源与实现的对应关系不可机判）；等价写法需显式登记后再放行。
- [ ] **AC-P0-3 反例夹具**：3 条合成图（`len=1` 命中 / `len=2` 一中一不中 / `len=2` 全命中）下，`materialize.find_arch_choice` 与 `project.find_arch_choice` **结果一致**，且期望值分别为 `None` / `None` / 命中。
  > 判据：`workflow-transformer/design/tests/test_materialize.py` 新增用例；证据：`python3 -m unittest discover -s workflow-transformer/design/tests -p "test_materialize.py" -v`。
- [ ] **AC-P0-4 守卫有判别力（反例自检）**：G-k 对**旧实现形态**必须**能报红**。三条独立证据：① **实施前的实测** —— `materialize.py` 尚持有旧本地判定式时，G-k 报红（红因 = 站点 2 处：`materialize.py:32` 为 `any` 形态 + `project.py:106` 为 `all` 形态）；② **常驻合成自检** —— 旧实现形态作为合成源码喂给检查器 ⇒ 必须被报出；③ **常驻真实实现派生自检** —— 读**真实** `project.find_arch_choice` 源码并**变异**（`all(` → `any(`；`>= 2` → `>= 1`）⇒ 各自必须被检出（把「一次性实验」升级为**常驻证据**）。
  > 判据：`test_selfcheck_p7_old_any_form_is_detected` / `test_selfcheck_p7_real_impl_mutation_is_detected`；**不依赖**真实改回文件。
- [ ] **AC-P0-5 零产物影响**：五份主夹具、`graph.schema.json`、55 份 `artifacts/**`、5 份 `handoff.json`、`compiler/fixtures/SHA256SUMS` **字节不变**（`git diff --stat` 为空）；`sha256sum -c compiler/fixtures/SHA256SUMS` **6/6 OK**。
  > 判据：`git diff --stat` + `sha256sum -c`；证据命令见 Impact 段。
- [ ] **AC-P0-6 全量回归绿**：`compiler/tests`、`design/tests`、`plan/tests`、`exec/tests` **全绿**，且 `compiler/tests/test_landing_order.py::DeliveryFreshnessTest`（交付包新鲜度）**不 skip 且绿**。
  > ⚠️ **落地顺序守卫必须仍绿**：本 change 不触碰 `PROJ_FILES` ⇒ `identify_steps` 的 change A 落点不变 ⇒ `order_violations(pos, CONSTRAINTS)` 仍为空。
- [ ] **AC-P0-7 无第二份判定式（扫描口径）**：代码里不得再出现 `any(...option_id...)` 形态的架构选型题判定（不限 `all`/`any` 两种）。
  > 判据：G-k 的第三条断言（`any` 形态计数必须为 0）。
- [ ] **AC-P0-8 扫描集不含载荷**：G-k 的扫描集**不得**包含 `workflow-transformer/exec/case*/`、`exec/exercise/`、各案例目录下的路径。
  > 判据：`test_p7_scan_set_excludes_fixture_payloads`；**判红**条件：扫描集含该前缀 ⇒ 红。
- [ ] **AC-P0-9 未决项机判登记**：R2（取用策略未收敛）必须在 `materialize.py` 里有**机判标记** ⇒ 未决项不得只停留在散文登记（否则会静默消失）。
  > 判据：`test_p7_r2_marker_present`（标记字面量 `# 未决项 R2`）；**判红**条件：R2 已收敛却未同步更新本守卫。
- [ ] **AC-P0-10 仓内旧口径副本清零**：测试侧 `test_derive.py::arch_pairs` 曾持有一份**行级旧口径**副本（自称 P7）⇒ 必须转调唯一实现。
  > 判据：`test_derive.py` 的 `arch_pairs` 改为转调 `project.find_arch_choice`；**回归**：ADR-010 AC5 的 **45 个黄金值**与**非空自检（15 行）**必须仍绿。

## Impact

- **代码**：`workflow-transformer/design/materialize.py`（判定式删除 + 转调）、`workflow-transformer/design/tests/test_materialize.py`（3 条反例夹具）、`compiler/tests/test_predicate_source.py`（新增 G-k + 反例自检）。
- **夹具 / 产物 / schema**：**零改动**。
- **提交纪律**：**一个提交**（逻辑改动 + 守卫 + 夹具同批 ⇒ 守卫的判别力由同批夹具见证；拆开会产生「守卫已红但实现未改」的中间态）。**不得**混入任何夹具 / 产物 / schema 路径。
- **风险**：
  - **R1（低）**：`materialize.py` 改为 `import project` ⇒ ① 拖入 `validate` 依赖（`jsonschema` / `referencing`）—— ⚠️ `design/tests` 本就依赖 `jsonschema`（`validate.py` 的测试）⇒ **不新增环境要求**；且 `validate.py` 不 import `project.py` ⇒ **无循环 import**；② **模块名通用**（`project`）—— ⚠️ 仓内 `design/` 是**扁平模块目录**（无 `__init__.py`）⇒ `import project` 按 `sys.path` 解析 ⇒ 与 `derive` / `validate` / `ledger` / `handoff` 是**既有同款扁平导入**（非本 change 引入）；⚠️ `git ls-files` 显示 `design/project.py` 是仓内唯一 `project.py` ⇒ **今日无遮蔽**；③ **导入期全局副作用** —— `project.py:19` 有 `sys.path.insert(0, HERE)` ⇒ `import materialize` 现在会改调用方的**导入解析顺序**（把 `design/` 插到 `sys.path[0]`）⇒ 已核实 `compiler/kernel/*` 全部用**包限定**导入（`from kernel.ledger import …`）⇒ **不遮蔽 kernel 模块**；但这是**导入面扩大**，若将来 `design/` 下新增与外部同名的模块需重新评估。
  - **R2（低）**：`materialize.find_arch_choice` 仍取**第一个**匹配（与真源「多于一个 ⇒ BLOCKED」不同）—— 本 change **只收敛判定口径**，取用策略已列入 Out of Scope 并登记。
  - **R3（低）**：`materialize.build_skeleton` 在「图内**无**满足 D 的题」时仍会新建骨架（既有行为，不变）。

## 已知边界（**不得夸大 G-k 的覆盖范围**）

> ⚠️ **G-k 是「形态检测器」，不是「完备的重复检测器」。** 它能证明「域实现代码里**没有第二份
> 「量词调用 + 成员于某集合」形态**的 P7 判定式」；它**不能**证明「域实现代码里没有第二份
> P7 判定式」—— 后者还须覆盖**逐行成员判**、**helper 抽取**（`all(_ok(r) for r in _rows(c))`）、
> **`builtins.all`**（`func` 是 `Attribute`）等形态（**未覆盖**，见遗留 R8）。
> ⇒ **引用「G-k 全绿」时不得据此断言「P7 判定式全仓唯一」。**

另两条已知边界：

- **落点覆盖不全**：`apply_patch` 与 I12① 在代码里**尚不存在**（`RolePatchEnvelope` / `apply_patch` 只在文档里）⇒ 真源 §8「三者共用同一实现」目前**实际只覆盖两处**（投影侧 + 物化侧）⇒ 本 change **不谎称**已满足「三者」。
- **`project.py:95` 的既有定义式副本**：真源 §12 纪律 1 要求「引用方只改编号，不改判据语义」⇒ `project.py:95` 的 docstring 逐字引用了定义式 ⇒ 该副本**本 change 无法修**（改 `project.py` 会触发落地顺序守卫，见上）⇒ 登记为遗留 **R9**。

## 遗留登记（本次不做，交用户 / planner / architect 裁决）

| # | 内容 | 归属 |
|---|---|---|
| **R2** | `materialize.find_arch_choice` 取**第一个**匹配 vs 真源 §8「多于一个满足定义 D ⇒ I12① FAIL → `BLOCKED` 人工裁决」—— **取用策略偏离**（读侧 `project.resolve_arch_selection` 在 >1 时抛错阻断，**写侧照写**）⇒ 本 change 只收敛判定口径。⚠️ 已在 `materialize.py` 留**机判标记**（`# 未决项 R2`）+ G-k ④ 断言 ⇒ 未决项不得退化为纯散文登记 | architect / planner（裁决「取用策略」是否也须收敛） |
| **R4** | `compiler/tests/test_landing_order.py::identify_steps` 以 `a_commits[-1]`（最后一个改 `PROJ_FILES` 的提交）作 change A 落点 ⇒ **任何后续改 `project.py` / `validate.py` / `check_artifacts.py` 的提交都会破坏落地顺序守卫**（本 change 因此被迫不碰 `project.py`） | architect / planner（判据健壮性） |
| **R5** | `compiler/kernel/probe.py:79`、`:91` 的 **P-4 / P-6 硬编码 `_ok(...)`**（不做任何探测）⇒ ADR-002 AC-B6 的「③ 恒真通过 ⇒ 红」反例自检未覆盖这两项 | 真 E2E 链路批次（本 change 不碰 `compiler/kernel/**`） |
| **R6** | `docs/adr/ADR-design-010-selection-carrier.md:101` 与 `:254` 写「**域侧 P7 可执行表达见 `workflow-transformer/design/materialize.py`**」⇒ 本 change 后 `materialize.py` **不再持有** P7 可执行表达（转调 `project.py`）⇒ 已签批 ADR 的**事实性指针**失准 | architect（ADR-010 下次修订时改写为「域侧 P7 可执行表达 = `project.find_arch_choice`（唯一实现），`materialize.find_arch_choice` 转调」） |
| **R7** | 真源 §11 的守卫表登记了 G-a…G-j，**没有 G-k** ⇒ 本 change 自称「G-k」但清单里查无此项（编号悬空）。⚠️ §11 是 **architect 写集**（`:333`「归属：builder 实现」⇒ 规格在 §11、实现归 builder）⇒ 本 change **不改** | architect（真源 §11 增一行：G-k 的判据形态 + 红的样子） |
| **R8** | **G-k 不覆盖**的形态：逐行成员判（`for row in rows: if row["option_id"] in ids`）、helper 抽取（`all(_ok(r) for r in _rows(c))`）、`builtins.all`（`func` 是 `Attribute`）⇒ 「G-k 全绿」**不等于**「P7 判定式全仓唯一」（已在「已知边界」段逐字写明） | architect（决定是否扩守卫形态） |
| **R9** | `workflow-transformer/design/project.py:95` 的 docstring **逐字复述**了定义式 ⇒ 违反真源 §12 纪律 1「引用方只改编号，不改判据语义」。⚠️ 本 change **无法修**（改 `project.py` 触发落地顺序守卫）⇒ 已确保**本 change 不新增**同类副本（`materialize.py` 的 docstring 已改为**编号引用**） | architect（随 R6 一并在 ADR-010 / 真源修订时处理） |
| **R10** | 收敛后 `materialize` 走 `project.by_type`（`n["type"]`）⇒ 缺 `type` 键的节点会 `KeyError`；旧实现用 `.get("type")` ⇒ 静默跳过。schema 侧 `type` 必填 ⇒ **对 schema-valid 图无差异**，仅**中间态图**有别 ⇒ 记一笔 | architect（若「中间态图」需容错则裁决） |
