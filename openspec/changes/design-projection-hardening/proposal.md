# design-projection-hardening

> **状态：已实施并归档**（2026-12-15 归档；实施提交 C1–C7：`bdc5ccf`…`b33d653`）—— `ADR-design-011` **已转 `Accepted`**（2026-12-13：§6 十项同步清单全部完成 + 审稿闭合）。**实施计划**：`.rddf/plans/design-projection-hardening.md`（TDD 5 步 × 8 个 Task）。
>
> ⚠️ **追加前置（2026-12-13）**：本 change 的执行**必须排在** change `design-adr012-data-ownership` **之后**（schema 增量 + **8 份图 / 24 个 OPTION** 补 `data_ownership` 先落，夹具基线才稳定；注：该相对次序**不是**硬约束，硬约束只有「本 change **早于** `design-adr010-carrier`」），且**必须早于** change `design-adr010-carrier`（载体落地）——理由：`ADR-003` **AC7** 要求本 change 验收时 `Positive.test_all_cases_pipeline` 的 DecisionMatrix 步骤**唯一失败原因是 `MISSING_ARCH_RECOMMENDATION`** ⇒ **本 change 执行时夹具里必须还没有载体**；而 **AC7′** 要求载体落地后 DecisionMatrix **成功** ⇒ 投影器必须先按 P3 读同空间载体。完整顺序与破坏后果见 `.rddf/roadmap.md` 的「落地顺序」。
>
> ⚠️ **重投影的位置（2026-12-13 事实更正，X6）**：**本 change 处不存在可重投影的产物** —— `ADR-003` **AC3** 规定「推荐源缺失 ⇒ **整次中止、零 artifact 写出**」，而本 change 的执行前提正是「夹具里还没有载体」⇒ 此时重投影会写出 **0 份**（提交是空的 ⇒ `ADR-011` AC8 的「旧 artifact 已刷新」**静默不成立**）。⇒ 重投影必须落在**载体落地之后**（change `design-adr010-carrier` 之后）的独立提交。其在 `ADR-011` AC8 下的**归属冲突**（AC8 现挂在 change A 名下）登记为 `.rddf/roadmap.md` 的 **BL-4**，待 architect 裁决；本提案的 Impact 段按「重投影 = 载体落地之后的独立提交」执行。

## Why

`workflow-transformer/design/project.py` 有 5 处默认值兜底或隐式推导，使「结构绿灯」不代表决策正确；`validate.py` 是单函数顺序执行，无法按阶段跑不变量子集（ADR-009 的逐子句激活表要求）。这两件事是所有后续 E2E 工作的地基。

依据：`ADR-design-003`（已审两轮，`APPROVE_WITH_CONDITIONS`）、`ADR-design-009`（逐子句激活表）、`ADR-design-011`（目录边界，critic `mergeable: yes`，待 Accepted）、`docs/architecture/design-e2e-projections.md`。

## What Changes

1. **`validate.py` 拆分为可独立调用的不变量单元**，新增 `validate_stage(stage, graph)`；语义不变、测试名不变。
2. **`project.py` 消除兜底**：
   - P1 `serves[].how` 读 `how`，删除 `note` 兜底与套话；
   - P2 每个 `(DRIVER, OPTION)` 恰好一条 `assesses`，0 条或冲突多条 ⇒ 失败，删除 `neutral` 填充与 `hit[0]` 选定；
   - P3 删除 `alive[0]` 自选推荐；无同空间推荐载体 ⇒ **整次投影中止、零 artifact 写出**，返回结构化错误 `{code:"MISSING_ARCH_RECOMMENDATION", affected:[...]}`；
   - P5 `top3_regrets` 改取被推荐 OPTION 的 `costs` 前 3 项（不足取全部），删除 `project.py:201` 的通用套话；
3. **P4 强制时钟**：入口只消费一次标量时钟，代码路径不得回退 `datetime.now()`；无注入且无 `run_clock` 记录 ⇒ 失败。
4. **新增 `project_stage(stage, graph)` 与 `project_diagnose(stage, graph)`**，共用同一纯 builder；阶段能力矩阵落地；所有阶段视图/诊断产物必带 `stage_view`（终态禁止出现），发布检查「检出即拒绝」。
5. **`check_artifacts.py` 拆两条独立判定**：矩阵覆盖以源图 `assesses` 边算；候选归属以源图 `selected_as`/`rejected_in` 算，不再用 `dm.recommendation.option` 代理「被选中」。

## Out of Scope

- **不修改** `graph.schema.json` 与任何一份 `graph.json`（ADR-003 §2 红线；夹具改造归 `design-adr010-carrier`）
- **不在 `compiler/` 写第二份投影或不变量实现**：判定逻辑只在 `workflow-transformer/design/`；`compiler/domains/**` 下不得有任何 `.py`（ADR-011 AC2/AC6、本提案 AC-A10）
- **不在 `workflow-transformer/` 新增 E2E 运行时代码、新 fixture 目录或 run 产物**（ADR-011 D17）
- E2E 产物一律落 `compiler/runs/<run_id>/`（自包含、gitignore）；参考树回归在临时沙箱运行（工作树快照 + `PYTHONDONTWRITEBYTECODE=1`），**禁止**自动化 `git checkout` / `git clean`（ADR-011 §4）
- 不实现 runner、事件台账、GATE 状态机（属 `design-e2e-runtime` / `design-gate-machine`）
- 不实现文档投影器（属 `design-doc-projection`）
- 不裁决 `created_at` 的格式/时区/精度规范化（ADR-004）

## 验收标准

> **状态：已实施**（变更 A 的 C1–C7 七个提交）。逐条证据见各条下的引用；两条**部分满足**的已在条目内写明原因（不勾选，也不静默）。

- [x] **AC-A1** 32 项非 `Positive` 用例全绿（`Negative 22 + Contract 8 + LedgerGuards 2`）；34 项测试**名称集合**不变。
  > ✅ 证据：AST 统计 `Positive 2 / Negative 22 / Contract 8 / LedgerGuards 2`（合计 34，非 Positive 恰 32）；`compiler/tests/test_data_ownership.py::DataOwnershipRegressionBaselineTest` 断言 34 个名称**一个不缺**（改名/删除即红）。
- [x] **AC-A2** `Positive.test_all_cases_pipeline` 的 5 个 subTest **唯一**失败原因是 DecisionMatrix 投影返回结构化错误码 `MISSING_ARCH_RECOMMENDATION`；断言对象是错误对象字段，不看 returncode。
  > ✅ 证据：`test_all_cases_pipeline` 解析 stderr 的 JSON 并断言 `code == "MISSING_ARCH_RECOMMENDATION"` + `affected` 非空 + `artifacts/` 未创建；returncode 只用于「必须非零」。
  > ⚠️ **2026-12-14 状态翻转**（change `design-adr010-carrier` 物化架构选型载体后）：本条按 ADR-003 **AC7′** 翻转为「**投影成功**」——`Positive.test_all_cases_pipeline` 断言 `returncode == 0` + `decision-matrix.json` 的 `recommendation.option` 取自载体 + `top3_regrets` == 被推荐 OPTION 的 `costs` 前 3 项（**方法名不变**，34 项基线名集合不变）。「无载体 ⇒ fail-closed 且零写出」改由 `test_projection.py` 的**合成无载体图**承载（见 AC-A3 注记）。
- [x] **AC-A3 失败原子性**：触发 P1/P2/P3 任一失败时，目标 `artifacts/` 目录内容与 mtime **零变化**。
  > ✅ 证据：`test_synthetic_graph_without_carrier_aborts_with_zero_artifacts` / `test_empty_costs_abort_the_whole_projection` 断言 `artifacts/` **目录都不存在**（强于「内容与 mtime 不变」）；实现上所有失败点在**唯一写出点**之前抛出。
  > ⚠️ **2026-12-14 改名**（change `design-adr010-carrier`）：原 `test_fixtures_have_no_carrier_and_abort_with_zero_artifacts` 的前提（「真夹具没有载体」）随载体物化而失效 ⇒ 改名为 `test_synthetic_graph_without_carrier_aborts_with_zero_artifacts`，并改用**合成的无载体图**（把该图的架构题候选标识换成自由串）承载同一条判据（**语义不变，样本来源不同**；该用例不在 34 项基线名集合内）。
- [~] **AC-A4 反例成对**：删 `assesses`、重复冲突 `assesses`、`serves` 缺 `how`、`costs` 为空、无推荐载体，各有一条断言命中对应错误码；且「有 `how` 时产物逐字等于图字段」有哨兵验证。
  > ✅ 4/5 条命中**投影**错误码：`MISSING_ASSESSES` / `CONFLICTING_ASSESSES` / `recommended_option_has_no_costs` / `MISSING_ARCH_RECOMMENDATION`；`how` 有哨兵验证（`test_how_comes_from_the_how_field_not_note`）。
  > ⚠️ **1 条不按字面**：`serves` 缺 `how` **由 graph schema 拦截**（`then.required: ["how"]`），投影器根本不会跑到 ⇒ 断言落在 schema 层（`test_missing_how_is_stopped_by_the_schema` 断言出现 `'how' is a required property`），**不是**投影错误码。该条按「有断言命中」满足字面，但错误码归属与原文不同，故记 `[~]` 并在此说明。
- [x] **AC-A5 时钟契约**：同注入串两次投影逐字节一致；未注入且无 `run_clock` ⇒ 失败；同次进程内不同 artifact 时间值唯一。**不得**声称「同图重放逐字节一致」（ADR-004 未决）。
  > ✅ 证据：`ClockContractTest` 5 项（逐字节一致 / 全部 artifact 同一时间值 / 原样写入 / 缺失即 `MISSING_CLOCK` / 环境变量与显式参数的优先级）；另有 `test_no_wall_clock_fallback` 断言源码里已无 `datetime`。
- [x] **AC-A6 通道边界**：`project_stage("S4")` 在无 ADR 的图上成功且必带 `stage_view`；终态产物出现 `stage_view` ⇒ 发布检查拒绝；`project_diagnose` 输出不在 `artifacts/` 下、**通不过** `decision-matrix.schema.json`、时钟缺失时同样失败。
  > ✅ 证据：`StageViewTest` 7 项，逐条对应；`is_publishable()` 是发布检查的唯一判据（带 `stage_view` 或 `diagnostic` 一律拒绝）。
- [x] **AC-A7 归属判定解耦**：构造「推荐 A、用户选 B、ADR 只 `rejected_in` C」的图，`check_artifacts` 不误报 FAIL。
  > ✅ 证据：`test_candidate_attribution_uses_edges_not_the_recommendation`（该用例在**旧实现**下判红，已实测：`0 != 1`）；矩阵覆盖另有配对级判据（单元格数相同但配对错位 ⇒ 红）。
- [x] **AC-A8 不变量守卫**：`graph.schema.json` 与五份 `graph.json` 字节不变（`git diff --stat` 为空）。**作用域澄清**：本 AC 约束**本 change 自己的 diff**；本 change 按落地顺序排在两个夹具改造 change **之后** ⇒ 其执行时的字节基线**已是**改后的夹具与 schema，「字节不变」指**本 change 不得再改**。
  > ✅ 证据：change A 的**全部 7 个提交**逐个核对，夹具/schema 改动文件数均为 **0**；由 `compiler/tests/test_landing_order.py::test_changeA_path_set` 逐个提交断言（多提交也只查首个的漏洞已在 C2 修掉）。
- [x] **AC-A9 拆分可用性**：`validate_stage("G2")` 可只跑 ADR-009 激活子集（I2/I7 关闭），且在最小完整合法 G2 图上通过——这是 change C 的前置能力。
  > ✅ 证据：`ValidateStageTest` 5 项，**差分**断言（同一张缺 `selected_as` 的图：全量报 I2、G2 不报）；I3/I7/I11 整条关闭且**不留 OK 行**（未跑不得伪装成通过）；关闭集合之外的 I6 仍会红（证明子集是活的）；未实现的阶段**显式 `ValueError`**（不静默退化成全量）。
- [x] **AC-A10 落点边界（依 ADR-design-011）**：`compiler/**/*.py` 不含投影或 I0–I11 判定逻辑；`compiler/domains/**` 下无任何 `.py`；`compiler/` 不 import `workflow-transformer/**` 符号；由 `compiler/tests/test_single_impl.py` 的 AST 断言验证。
  > ✅ 证据：`test_single_impl` 12 项全绿（含反例自检）。
  > ⚠️ **后半句（E2E 运行前后 `git status --ignored` 差分）尚不可执行**：E2E 入口（runner）属 change `design-e2e-runtime`，当前不存在 ⇒ 无「E2E 运行前后」可差分。该半句随 runtime change 落地，此处不勾选为「已验」。

## Impact

- 代码：`workflow-transformer/design/{validate,project,check_artifacts}.py` + 新增阶段投影模块与 `tests/`
- 夹具：**零改动**
- 提交纪律：**本 change 自身不产生 artifact 重投影 diff** —— 执行时夹具里没有载体，投影按 `ADR-003` AC3 **整次中止、零 artifact 写出**（⇒ 「时钟改造导致 11 份 artifact 全部 diff」这个旧前提**不成立**）。真正的重投影发生在**载体落地之后**的独立提交（见首段「重投影的位置」与 `.rddf/roadmap.md` 的 **BL-4**）。**逻辑改动与时钟改造仍须分提交**（小步归因）
- 风险：M1 若一次大 diff 完成，32 项红灯无法归因 ⇒ 实施必须按「时钟 → P1/P2 → P3 → P5 → check_artifacts 拆分」小步推进，每步保持可判定
