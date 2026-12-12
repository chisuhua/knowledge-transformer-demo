# design-projection-hardening

## Why

`workflow-transformer/design/project.py` 有 5 处默认值兜底或隐式推导，使「结构绿灯」不代表决策正确；`validate.py` 是单函数顺序执行，无法按阶段跑不变量子集（ADR-009 的逐子句激活表要求）。这两件事是所有后续 E2E 工作的地基，且**不依赖任何未决 ADR**，可立即开工。

依据：`ADR-design-003`（已审两轮，`APPROVE_WITH_CONDITIONS`）、`ADR-design-009`（逐子句激活表）、`docs/architecture/design-e2e-projections.md`。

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
- 不实现 runner、事件台账、GATE 状态机（属 `design-e2e-runtime` / `design-gate-machine`）
- 不实现文档投影器（属 `design-doc-projection`）
- 不裁决 `created_at` 的格式/时区/精度规范化（ADR-004）

## 验收标准

- [ ] **AC-A1** 32 项非 `Positive` 用例全绿（`Negative 22 + Contract 8 + LedgerGuards 2`）；34 项测试**名称集合**不变。
- [ ] **AC-A2** `Positive.test_all_cases_pipeline` 的 5 个 subTest **唯一**失败原因是 DecisionMatrix 投影返回结构化错误码 `MISSING_ARCH_RECOMMENDATION`；断言对象是错误对象字段，不看 returncode。
- [ ] **AC-A3 失败原子性**：触发 P1/P2/P3 任一失败时，目标 `artifacts/` 目录内容与 mtime **零变化**。
- [ ] **AC-A4 反例成对**：删 `assesses`、重复冲突 `assesses`、`serves` 缺 `how`、`costs` 为空、无推荐载体，各有一条断言命中对应错误码；且「有 `how` 时产物逐字等于图字段」有哨兵验证。
- [ ] **AC-A5 时钟契约**：同注入串两次投影逐字节一致；未注入且无 `run_clock` ⇒ 失败；同次进程内不同 artifact 时间值唯一。**不得**声称「同图重放逐字节一致」（ADR-004 未决）。
- [ ] **AC-A6 通道边界**：`project_stage("S4")` 在无 ADR 的图上成功且必带 `stage_view`；终态产物出现 `stage_view` ⇒ 发布检查拒绝；`project_diagnose` 输出不在 `artifacts/` 下、**通不过** `decision-matrix.schema.json`、时钟缺失时同样失败。
- [ ] **AC-A7 归属判定解耦**：构造「推荐 A、用户选 B、ADR 只 `rejected_in` C」的图，`check_artifacts` 不误报 FAIL。
- [ ] **AC-A8 不变量守卫**：`graph.schema.json` 与五份 `graph.json` 字节不变（`git diff --stat` 为空）。
- [ ] **AC-A9 拆分可用性**：`validate_stage("G2")` 可只跑 ADR-009 激活子集（I2/I7 关闭），且在最小完整合法 G2 图上通过——这是 change C 的前置能力。

## Impact

- 代码：`workflow-transformer/design/{validate,project,check_artifacts}.py` + 新增阶段投影模块与 `tests/`
- 夹具：**零改动**
- 提交纪律：时钟改造导致 11 份 artifact 重投影 diff，必须**单独一次提交**，不与逻辑改动混提
- 风险：M1 若一次大 diff 完成，32 项红灯无法归因 ⇒ 实施必须按「时钟 → P1/P2 → P3 → P5 → check_artifacts 拆分」小步推进，每步保持可判定
