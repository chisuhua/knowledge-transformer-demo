# design-p7-single-impl · 验收报告

> **执行者**：build agent（**角色内建的 verifier 契约 · 本地验收路径**）。
> **判据来源**：`openspec/changes/design-p7-single-impl/proposal.md` 的 `## 验收标准` 段（AC-P0-1 … AC-P0-10，共 10 条）。
> **实施提交**：`aff24ce`（9 files changed, 700 insertions(+), 22 deletions(-)）。
> **计划**：`.rddf/plans/design-p7-single-impl.md`（TDD 5 步）。
> **架构审稿**：critic 第 1 轮（`review_profile: build`）⇒ **`APPROVE_WITH_CONDITIONS` / `mergeable: yes` / 零 BLOCKER**；SHOULD_FIX 处置见 §四。
> ⚠️ **未走 `rdd-verifier` skill**：分流三条件之第 2 条不满足（`iteration.json` 中无本 change —— 本 change 走 builder 内置流程，未过 rdd-builder P3 archive gate）⇒ 按 §verifier 产出契约走**本地验收 1–5 步**；判据来源取 proposal 的 `## 验收标准` 段。
> ⚠️ **额外门（`iteration.json` 的 `tasks_done == tasks_total > 0`）在本仓不适用**：本仓无 `iteration.json`（从未走 rdd-builder 记账）⇒ 等价载体 = `openspec/changes/design-p7-single-impl/tasks.md` 的 checkbox（Task 1–7 + 追加 Task 9–19 全部勾选；**Task 8 = 本报告本身**）。

---

## 一、结论

| 判定 | 条数 | AC |
|---|---|---|
| **pass** | **10** | AC-P0-1 … AC-P0-10 |
| fail | 0 | — |
| 不可判定 | 0 | — |

**整体：通过。** 零 fail、零不可判定（⇒ 无「不可判定被当通过」的静默真空）。

---

## 二、逐条判定 + 证据

### AC-P0-1 单一实现 —— pass

- 证据：`python3 -m unittest compiler.tests.test_predicate_source -v` ⇒ `test_p7_decision_site_is_unique ... ok`。
- 证据（站点实测）：G-k 报告的唯一站点 = `workflow-transformer/design/project.py:106`，调用名 `all` ⇒ 与真源 §8 定义 D 的「`len ≥ 2` 且 ∀」同形。
- 推理：判定式**在域实现代码里恰好一处** ⇒ 真源「三者共用同一实现」在**投影侧 + 物化侧**两处已成立（第三处 `apply_patch` 在代码里尚不存在 ⇒ 见 §五 R8/已知边界）。
- ⚠️ 扫描集口径（AC-P0-1 补充）：只扫**域实现模块**（`workflow-transformer/{design,plan,exec}` 顶层 `*.py` + `compiler/**` 递归）⇒ **不含**交付/夹具载荷树。

### AC-P0-2 口径同形 —— pass

- 证据：`test_p7_uses_all_not_any ... ok`（唯一站点用 `all`；`any` 形态站点计数 = 0）。
- 证据：`test_p7_requires_at_least_two_options ... ok`（**AST 级**判据：`ast.Compare` + `ast.GtE` + 常量 `2` + 左操作数是 `len(...)` 调用）。
- 证据（防空转）：`test_selfcheck_p7_docstring_mention_does_not_count ... ok` ⇒ docstring 里写 `len(c.options) >= 2` **不**满足该断言 ⇒ 断言不退化为文本空判据。
- 证据（真实实现派生）：`test_selfcheck_p7_real_impl_mutation_is_detected ... ok` ⇒ 把**真实** `project.find_arch_choice` 源码变异 `>= 2` → `>= 1` ⇒ 被判为「缺半边」；变异 `all(` → `any(` ⇒ 被识别为 `any` 形态。

### AC-P0-3 反例夹具 —— pass

- 证据：`python3 -m unittest discover -s workflow-transformer/design/tests -p "test_materialize.py" -v` ⇒ `Ran 9 tests ... OK`（含 `P7SingleImplTest` 3 条）。
- 证据（判别力）：实施前实测**红** —— `test_partial_hit_is_not_an_arch_choice` / `test_single_option_is_not_an_arch_choice` 的红因是 `materialize` 侧旧口径把「部分命中」与「单选项」误认成架构选型题（`project` 侧判定**正确**）⇒ 夹具不是空转。
- 证据（两侧一致）：`test_project_and_materialize_agree_on_p7` 断言 `materialize.find_arch_choice` 与 `project.find_arch_choice` 对同一张图结论相同。

### AC-P0-4 守卫有判别力 —— pass

三条独立证据：

1. **实施前实测**：旧实现下 G-k 报红，红因 = 站点 **2 处**：`workflow-transformer/design/materialize.py:32`（`any` 形态）+ `workflow-transformer/design/project.py:106`（`all` 形态）⇒ G-d 对该偏离**零判别力**（G-d 只扫 `docs/**/*.md`）。
2. **常驻合成自检**：`test_selfcheck_p7_old_any_form_is_detected ... ok`。
3. **常驻真实实现派生自检**：`test_selfcheck_p7_real_impl_mutation_is_detected ... ok`（把一次性实验升级为常驻证据）。

### AC-P0-5 零产物影响 —— pass

- 证据（提交前）：`git diff --stat` ⇒ 只含 **4 个文件**（`materialize.py` / `test_predicate_source.py` / `test_materialize.py` / `test_derive.py`）⇒ **无** `graph.json` / `graph.schema.json` / `artifacts/**` / `handoff.json` / `SHA256SUMS`。
- 证据：`sha256sum -c compiler/fixtures/SHA256SUMS` ⇒ **6/6 OK**（五份主夹具 + schema）。
- 证据（夹具层独立核验）：五份主夹具每图**恰好 1 个**满足定义 D 的 CHOICE，且旧 `any` 口径给出**同一个** ⇒ 判定口径收敛对现有夹具**结果不变**。
- 证据（提交后）：`git status --porcelain` ⇒ 空（工作树干净）；提交仅 9 个文件（4 个实现/测试 + 5 个 change 工件）。

### AC-P0-6 全量回归绿 —— pass

| 测试集 | 结果 | 基线 |
|---|---|---|
| `compiler/tests` | **141 OK** | 130（+11：G-k 11 条） |
| `workflow-transformer/design/tests` | **111 OK** | 108（+3） |
| `workflow-transformer/plan/tests` | **21 OK** | 21 |
| `workflow-transformer/exec/tests` | **16 OK** | 16 |

- 证据：提交**后**重跑（HEAD 变了 ⇒ 交付包新鲜度判据重投影 HEAD）⇒ 全绿。
- 证据（落地顺序守卫）：`python3 -m unittest compiler.tests.test_landing_order -v` ⇒ **43 OK**，`DeliveryFreshnessTest` **4 条全部执行、不 skip**（`test_closing_commit_path_set_is_the_full_glob ... ok` 等），`order_violations(pos, CONSTRAINTS)` 为空。
  - ⚠️ 成立依据：本 change **不触碰** `PROJ_FILES`（`project.py` / `validate.py` / `check_artifacts.py`）⇒ `identify_steps` 的 change A 落点（`a_commits[-1]`）不变 ⇒ `("A","0")` 硬约束仍成立。
- 证据（ADR-010 AC5 回归）：`test_derive.py` 的 **45 个黄金值**与**非空自检（15 行）**仍绿 ⇒ 改 `arch_pairs` 未改变黄金集。

### AC-P0-7 无第二份判定式 —— pass

- 证据：`test_p7_uses_all_not_any` 的 `any_sites` 断言 ⇒ `any` 形态站点计数 = **0**。

### AC-P0-8 扫描集不含载荷 —— pass

- 证据：`test_p7_scan_set_excludes_fixture_payloads ... ok` ⇒ 扫描集不含 `exec/case*/`、`exec/exercise/`、各案例目录。

### AC-P0-9 未决项机判登记 —— pass

- 证据：`test_p7_r2_marker_present ... ok` ⇒ `workflow-transformer/design/materialize.py` 含标记 `# 未决项 R2`。
- 推理：R2（取用策略未收敛）由「散文登记」升级为**机判登记** ⇒ 它不会静默消失；R2 一旦被收敛而守卫未同步 ⇒ 本条会红（提示收口）。

### AC-P0-10 仓内旧口径副本清零 —— pass

- 证据：`workflow-transformer/design/tests/test_derive.py::arch_pairs` 已改为转调 `project.find_arch_choice`（不再自持判定式）；docstring 已去掉「P7」的自述口径。
- 证据：`design/tests` 全量 **111 OK** ⇒ 45 黄金值 + 15 行非空自检未受影响。

---

## 三、失败项与路由建议

**无失败项。** 无需路由。

---

## 四、critic 第 1 轮 finding 的逐条处置

> critic 结论 `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / **零 BLOCKER** ⇒ 按评审预算规则**不触发复审**（只有 BLOCKER 触发返工与复审）。以下逐条应答「修掉（写明改了什么）」或「不修（写明理由）」。

| # | finding | 处置 |
|---|---|---|
| **SF-1** | `materialize.py` docstring **逐字复述**定义式 ⇒ 与真源 §12 纪律 1 冲突（本 change **新引入**的副本） | ✅ **已修**：`materialize.py` 的 docstring 改为**编号引用**（「定义 D 见真源 §8」），逐字表达式已删除。判绿：`grep "is_arch_choice(c) ⇔" workflow-transformer/design/materialize.py` 无命中。⚠️ `project.py:95` 的**既有**副本**本 change 无法修**（改 `project.py` 触发落地顺序守卫）⇒ 登记为 **R9** |
| **SF-2** | G-k 扫描集把**夹具载荷/交付包源码**算成「生产代码」⇒ 误红路径 | ✅ **已修**：扫描集收窄为**域实现模块**（各域顶层 `*.py` + `compiler/**` 递归），显式排除 `exec/case*/`、`exec/exercise/`、各案例目录；并新增 `test_p7_scan_set_excludes_fixture_payloads`（AC-P0-8） |
| **SF-3(i)** | `test_derive.py::arch_pairs` 是仓内**第二份 P7 判定逻辑**（行级旧口径，自称 P7） | ✅ **已修**：改为转调 `project.find_arch_choice`（AC-P0-10）；回归 45 黄金值 + 15 行非空自检均绿 |
| **SF-3(ii)** | G-k 的 AST 判据**不覆盖**逐行成员判 / helper 抽取 / `builtins.all` ⇒ 「G-k 全绿 ⇒ P7 判定式全仓唯一」不成立 | ✅ **部分修 + 显式登记**：① 守卫 docstring 与 proposal「已知边界」段**逐字**写明「**G-k 是形态检测器，不是完备的重复检测器**」，并明确「引用 G-k 全绿**不得**据此断言 P7 判定式全仓唯一」；② 未覆盖的形态登记为 **R8**（交 architect 决定是否扩守卫形态）。⚠️ **刻意不扩**：跨函数追踪（helper 抽取）会显著抬高误红风险，而收益是「锦上添花」（真源要求的是**共用同一实现**，已由 AC-P0-1/10 达成） |
| **SF-4** | `p7_requires_min_two_options` 用**函数体文本正则** ⇒ 假绿（docstring 写 ASCII `>= 2` 即空判据）与假红（`> 1` 等价写法） | ✅ **已修**：改为 **AST 级**（`Compare`+`GtE`+常量 `2`+左操作数 `len(...)`）⇒ docstring 同形文本**不算**（新增 `test_selfcheck_p7_docstring_mention_does_not_count`）；**写法被钉死**（`len(x) > 1` 会判红）已在 AC-P0-2 与守卫 docstring 中**显式声明** |
| **SF-5** | 「站点恰好 1 处」是**全局**不变式 ⇒ 合法成员判（`any(o["option_id"] == chosen …)`）会被误红 | ✅ **已修**：判据**收紧**为「`all`/`any` 调用 **且** 子树含 `option_id` **且** 子树含**成员于某集合**的 `In` 比较」⇒ `== chosen` 形态**不**命中（新增 `test_selfcheck_p7_legal_membership_check_is_not_a_site`）⇒ 无需白名单即消除误红 |
| **SF-6** | 三条反例自检只覆盖**玩具样本** ⇒ 真实实现漂移时仍全绿（无常驻证据） | ✅ **已修**：新增 `test_selfcheck_p7_real_impl_mutation_is_detected` —— 读**真实** `project.find_arch_choice` 源码并**变异**（`all(`→`any(`、`>= 2`→`>= 1`）⇒ 各自必须被检出（AC-P0-4 ③） |
| **SF-7** | 「G-k 全绿 ⇒ P7 问题已解决」是**误导性绿灯**（R2 只在 prose，无机判抓手） | ✅ **已修**：R2 加**机判标记**（`# 未决项 R2`）+ G-k ④ 断言（AC-P0-9）⇒ 未决项不得退化为纯散文登记。⚠️ **取用策略本身**仍由 architect / planner 裁决（**不越权**） |
| **SF-8** | `ADR-010:101/254` 的「域侧 P7 可执行表达见 `materialize.py`」指针**失准** | ✅ **已登记**为 **R6**（architect 写集 ⇒ builder 单方改 ADR 不合规）。⚠️ 决策内容（真源 §8、ADR-010 AC6）**未**与本 change 冲突 ⇒ 非 BLOCKER |
| **SF-9** | 真源 §11 守卫清单里**没有 G-k** ⇒ 编号悬空 | ✅ **已登记**为 **R7**（§11 是 architect 写集 ⇒ 本 change 不改）。⚠️ 先例成立：G-i / G-j 的判据实现同样在代码、规格在 §11 |
| **NIT-1** | `import project` 模块名通用 + `project.py` 的 `sys.path.insert` 导入期全局副作用 | ✅ **已补记**（proposal 的 R1 拆成三条：依赖扩张 / 模块名遮蔽 / 导入期副作用）。⚠️ 「模块名通用」是仓内**既有模式**（`derive`/`validate`/`ledger`/`handoff` 同款扁平导入）；已核实 `compiler/kernel/*` 全部用**包限定**导入 ⇒ 不遮蔽 kernel 模块 |
| **NIT-2** | `project.by_type` 用 `n["type"]` ⇒ 缺 `type` 的节点会 `KeyError`（旧实现 `.get("type")` 静默跳过） | ✅ **已登记**为 **R10**。⚠️ schema 侧 `type` 必填 ⇒ **对 schema-valid 图无差异**；且收敛后与 `project` 侧一致本就是收敛目的 |
| **NIT-3** | `test_predicate_source.py` 文件 docstring 写「G-a…G-h」（实际已到 G-j） | ✅ **已修**：更正为「G-a…G-j，外加仓内自有的 G-k」 |
| **NIT-4** | `find_arch_choice` 公开名应保留（`test_reconstruct.py` 依赖） | ✅ **无动作**（保留兼容别名正确） |

---

## 五、遗留清扫

| 项 | 结果 |
|---|---|
| TODO / 半截实现 | 无。⚠️ 唯一 `TODO` 形态的未决项是 **`# 未决项 R2`**（`materialize.py`）⇒ **已登记**为遗留 R2 并由 G-k ④ 断言在位 ⇒ 非半截实现 |
| 注释掉的代码 | 无 |
| 临时调试日志 | 无 |
| 被 skip 的测试 | 无新增 skip；`DeliveryFreshnessTest` **4 条全部执行**（不 skip） |
| 未替换的 mock | 无新增 mock |
| 临时 fallback / 死代码 | `materialize.py` 的 `is_arch_choice` 已**删除**且全仓**无孤儿引用**（`grep is_arch_choice` 只剩引述与合成样本）；`option_nodes` 仍在用（`build_skeleton` / `backfill` / `test_reconstruct.py`）⇒ 非死代码；`materialize.py` 的 `copy` / `project_mod` / `derive_*` import **全部在用** |

**遗留登记（交用户 / architect / planner 裁决，见 proposal「遗留登记」段）**

| # | 内容 | 归属 |
|---|---|---|
| **R2** | 取用策略偏离（读侧阻断、写侧照写）；已加机判标记 | architect / planner |
| **R4** | `identify_steps` 以 `a_commits[-1]` 作 change A 落点 ⇒ 后续任何改 `PROJ_FILES` 的提交都会破坏落地顺序守卫 | architect / planner |
| **R5** | `compiler/kernel/probe.py:79/:91` 的 P-4 / P-6 硬编码 `_ok(...)` | 真 E2E 链路批次 |
| **R6** | `ADR-010:101/254` 的 P7 落点指针失准 | architect |
| **R7** | 真源 §11 未登记 G-k | architect |
| **R8** | G-k 不覆盖逐行成员判 / helper 抽取 / `builtins.all` ⇒ 非完备重复检测器 | architect |
| **R9** | `project.py:95` 既有定义式副本（违反真源 §12 纪律 1） | architect |
| **R10** | `n["type"]` vs `.get("type")` 的 `KeyError` 差异（仅中间态图） | architect |

---

## 六、已用轮次

- **verifier（本地验收）**：**1 轮**（本报告）。
- **critic**：**1 轮**（`build` 档，`APPROVE_WITH_CONDITIONS` / `mergeable: yes` / 零 BLOCKER）⇒ 未触发复审（按评审预算：只有 BLOCKER 触发复审；本 change 预算 2 轮，**已用 1，剩 1**）。
- **oracle**：**1 轮咨询**（上游会话，路径 A/B 决策，判定 APPROVE）—— 非本 change 的评审轮次。
- 未触发 halt。

---

## 七、附：验收期发现的一个方法论问题（已修正自己的结论）

验收期实测到 `compiler/tests` 耗时在 **12.1s – 68.5s** 间大幅漂移。**同期对照**（同一环境下 stash / pop 对照）证明：
`test_landing_order` 在 P0 = **42.4s / 44.3s**、在 BASE = **45.8s / 39.5s** ⇒ **完全重叠 ⇒ 无耗时回归**。

⇒ ⚠️ 上一轮我曾用「P0 两次 13.4s vs BASE 一次 18.6s」得出「44.9s 是环境噪声」的结论 —— **该对比方法不严谨**（基线与 P0 **非同期**）。本次的同期对照才是有效证据。记录在此以免后续误用绝对耗时做回归判据。
