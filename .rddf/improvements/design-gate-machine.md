---
name: design-gate-machine
priority: P1
phase: phase-1
category: core-impl
type: feature
状态: pending
优先级: P1
主题: design-e2e
依赖: ADR-design-001, ADR-design-008, ADR-design-009, ADR-design-010, ADR-design-011, ADR-design-012
来源: roadmap（`design-gate-machine` 行）+ ADR-design-009 + design-e2e-flow improvement C 阶段
生成时间: 2026-12-20
---

# design-gate-machine

**主题**: design-e2e

## 架构依据

- **ADR-design-009**（G2 闸门强度，Status=`Draft`）：决策一「逐子句激活表」（表体真源 = `design-e2e-predicates.md` **P5.1 / P5.2**）；决策二「七条 G2 条件的机判定义」；决策三「有界回退状态机」（Author 本地缺陷不 reopen；决策冲突 reopen 序列固定 `S3 → S4 → G2`；额度按 G1 冻结周期计；`BLOCKED` 终态）；stale 定义与清零载体（真源 **P6**）。验收 = 本文 **AC1–AC8**。
- **ADR-design-001**（E2E 流程主线，Status=`Draft`）：S0–S7 阶段表与三条回环（澄清 / 范围 / 修正）；G1 / G2 是用户拍板点，`validate_stage(stage, graph)` 只跑该阶段可满足的子集。
- **ADR-design-010**（选择载体，`Accepted`）：条件 4 / 6 的优先级在图上可判定（**AC8**）；架构选型题代决仅限 `self_approved`。
- **ADR-design-011**（项目布局，`Accepted`）：`kernel/` 只留通用协议的解释与执行（**跑状态机**）；`domains/design/` 只承载声明式数据；可执行判定留在 `workflow-transformer/design/`。§3.6 白名单已登记 `compiler/kernel/gate_machine.py` 为「可读 `domains/**` 并输出判定」的两个文件之一。
- **ADR-design-008**（闸门披露，Status=`Draft`）：条件 6(b) 的内容契约；**008 未转 `Accepted` 前只按降级口径**验 `CHOICE.info_snapshot_hash` 非空且等于 `gate_decision` 记录的 `snapshot_hash`。
- **ADR-design-012**（数据归属，`Proposed`，载体已落地）：条件 1 第三维 `OPTION.data_ownership`；**G2 条件 1 的第三维反例依赖该 change**（已归档）。
- **共享真源**：`docs/architecture/design-e2e-predicates.md` P1–P9（判定式**只引用编号，不复制定义**）；`docs/architecture/design-e2e-stage-validation.md` §2（S0–S7 阶段表与回退列）。
- **上游**：`design-e2e-flow` improvement 的 C 阶段验收 **A3 / A4 / A11 / A12 / A14 / A19 / A20**。

## 范围

**In Scope**：

1. **G1 / G2 状态机**（`compiler/kernel/gate_machine.py`，新建）：GATE 边界推进、`G2.rev` 递增、reopen 序列 `S3 → S4 → G2`、驳回计数（按「G1 冻结周期」计，回 G1 后重置）、连续 2 次无确认 / 两次驳回 / 全候选 violated 三条 `BLOCKED` 路径、`gate_decision` 事件签发（含 `confirmed_conflicts[]` / `disclosed[]` / `basis` / `snapshot_hash`）。
2. **逐子句激活与 G1 / G2 条件判定**（`workflow-transformer/design/`）：P5.1 激活表执行（输出机器可读「激活子集」字段，含 I12 / I13 / I14 的激活结果与阶段）；G1 八条；G2 七条条件（条件 1 三维 **P9**、条件 2 评估全覆盖、条件 3 TENSION 处置、条件 4 快照图求值 **P2**、条件 5 GATE2 已决、条件 6 四联 `(a)(b)(c)(d)` 与 008 降级口径、条件 7 激活子集全绿 + stale 为空）。
3. **stale 生命周期**（域侧）：按 **P6** 计算 `touch` / `last_write` / `upstream1`；reopen 时标记并**重算 stale 集全体**；no-op 重算写 `stale_cleared`；CHOICE 不参与 stale 计算。
4. **`basis` 白名单与优先级**：按 **P4** 查表（hard 仅 `user_chosen`；soft 认 `user_chosen | self_approved`；EXT 支撑一律拒绝；`silent_default` 一律拒绝）；执行顺序 `I8 > 条件 4 > 条件 6`（AC8）。
5. **声明式配置**（`compiler/domains/design/`）：激活表、阈值、受保护字段清单等**纯数据**；不放判定逻辑。
6. **测试与反例**：A3 / A4 / A11 / A12 / A14 / A19 / A20 落成可执行正例与反例（断言对象 = 校验器 / 状态机输出字段，**不对 ADR 文本做朴素 grep**）。

**Out of Scope**：

- **文档投影**（架构文档 / ADR Markdown，change `design-doc-projection`）；**真实模型切片**（已由 `design-e2e-vertical-slice` 归档）。
- **条件 6(b) 的内容契约放宽**：008 转 `Accepted` 前只按降级口径实现；放宽属 architect 决策。
- **BL-5**（三份化石反例图自始 schema 拦截）：本 change 的 A3 / A11 / A12 用**测试内基于当前主夹具构造**的图，**不复用**三份化石图；化石图重建另立 change。
- **BL-13 / BL-14 / BL-17**（ADR-008 侧值层题字段判据）：只登记，不在本 change 裁决。
- **BL-18**（patch 协议 ① 的空串占位清单含内核无权写的三字段）：登记项，归 patch 协议侧。
- **ADR-009 / 001 / 003 / 008 的 Status 转换**：判定权在各自 ADR（architect），本 change 不代判。

## Why

`validate.py` 目前只有两条 GATE 前 `warn`（`_check_gate_prechecks`，`validate.py:505-513`），**没有任何 G1 / G2 门禁**：G2 的七条条件、逐子句激活表、stale 定义、有界回退全部**只有文档没有载体** ⇒ ADR-009 的 AC1–AC8 无一可执行，`design-e2e-flow` 的 C 阶段验收（A3 / A4 / A11 / A12 / A14 / A19 / A20）全部无落点。

后果是设计流程的**用户拍板点**不可机判：中间态校验（change A 已落地）能证明「每个阶段可满足的子集」，但无法回答「此刻能不能过 G2」「失败该回退到哪」「重开几次后必须停」。没有这道闸门，S5 的决策冲突只能靠事后审计发现，而 ADR-009 决策三的有界终止承诺（可修夹具有界收敛、不可满足夹具有界阻断）无法兑现。

## What Changes

1. **新增 `compiler/kernel/gate_machine.py`**：维度无关的状态机骨架（阶段推进、G2 版本与 reopen、驳回 / 无确认计数、`BLOCKED` 终态、`gate_decision` / `stale_cleared` 事件写入）；判定结果由域侧提供，内核不复制谓词。
2. **域侧判定模块**（`workflow-transformer/design/`，具体文件切分由 design.md 定稿）：P5.1 激活表解释、G1 八条、G2 七条条件、P6 stale 计算、P4 basis 查表、AC8 优先级；全部只引用 P1–P9 编号。
3. **`compiler/domains/design/` 增声明式数据**：激活表、阈值、受保护字段清单；**不新增 `.py`**（ADR-011 边界）。
4. **接线**：runner 在 G1 / G2 调用状态机；`events.jsonl` 记录 `gate_decision`（含 `snapshot_hash` / `disclosed[]` / `confirmed_conflicts[]` / `basis`）与 `stale_cleared`。
5. **测试**：A3 / A4 / A11 / A12 / A14 / A19 / A20 的正例与逐条反例；`test_landing_order.py` 的路径约束保持绿；**不改** schema、五份主夹具与 `SHA256SUMS`。
6. **遗留清扫**：本 change 触及范围内不得留 TODO / 临时日志 / 被 skip 的测试；新增范围外的既存登记项（BL-5 / BL-13 / BL-14 / BL-17 / BL-18）只记录不清理。

## Capabilities

- **C1** G1 / G2 可**机判**：每条检查落在它可满足的时刻，输出机器可读的激活子集（含 I12 / I13 / I14）。
- **C2** 失败**可路由**：Author 本地缺陷留在 S5；决策冲突按 `S3 → S4 → G2` 重入并作废旧确认；需求级冲突回 G1；额度耗尽落 `BLOCKED`。
- **C3** stale **可计算、可清零**：reopen 后旧 OPTION 进 stale，重算全体后清零，且 no-op 重算有显式载体。
- **C4** 条件 4 / 6 的**优先级**可判定：violated 候选即使有确认也不得被推荐或选中（I8 绝对约束）。
- **C5** `relaxes` 的 `basis` 准入**可查表**：hard 仅 `user_chosen`，soft 认 `user_chosen | self_approved`，EXT 支撑与 `silent_default` 一律拒绝。

## Impact

- **代码**：`compiler/kernel/gate_machine.py`（新建；ADR-011 §3.6 白名单文件）+ `workflow-transformer/design/`（域判定与 stale）+ `compiler/domains/design/`（纯数据）+ 两侧测试。
- **不改**：`graph.schema.json` 与五份主夹具字节不变；`compiler/fixtures/SHA256SUMS` 7/7 不变；`compiler/domains/**` 不出现 `.py`；`compiler/live/` 不存在。
- **风险**：① 条件 6(b) 在 008 转 `Accepted` 前只按降级口径，S5 侧 `relaxes` 引用闭环仍不可验（ADR-009 已知限制）；② stale 计算依赖 `events.jsonl` 完整性（半截行须按 A15 口径截断 + 告警）；③ 有界回退会让部分项目在额度耗尽后 `BLOCKED`，属期望行为，须在交付说明中写明。
- **基线**：实施基线 = ADR-001 / 003 / 009 的文件 hash（**A22**）；任一基线 ADR 变更须产生「实现影响评估」条目，否则验收失败。

## Acceptance

- [ ] **A3 G2 正例与反例**：最小完整合法 G2 图通过，且 OPTION 集合非 stale（反恒红实验）；「无 DRIVER」「缺 assesses」「重复冲突 assesses」「空白 note」「空白 disposition」「chosen 未命中 option_id」逐条阻断。**条件 1 三维反例**：两维全同而第三维不同 ⇒ 条件 1 通过；三维全同 ⇒ 条件 1 不通过。
- [ ] **A4 条件 6 四联反例**：`(a)(b)(c)(d)` 任一缺失必须阻断，共四条反例（`silent_default`、`self_approved` 削弱 hard、EXT 支撑 REQ、无披露列表）；**(b) 按 008 降级口径**（只验 `info_snapshot_hash` 非空且等于 `snapshot_hash`）。
- [ ] **A11 G1 八条逐条反例**：VOICE span 伪造 / NEED 缺字段 / REQ 无可验证 acceptance / 低置信 NEED / ASSUME 无依据 / `deadline_stage=GATE1` 的 CHOICE 仍 pending / REQ>30 / 存在 stale —— 每条断言「状态不前进」。
- [ ] **A12 空真守卫**：空 `raw_requirement`、0 NEED、0 DRIVER、0 OPTION、缺 `deadline_stage`、CHOICE 不属任何 GATE ⇒ 必须阻断，不得因空真而全绿。
- [ ] **A14 终态 BLOCKED**：「两次驳回」「连续两次无确认」「全候选 violated」三条路径各自落 `BLOCKED`，落盘位置与事件序列可复现。
- [ ] **A19 确认作废范围**：多 CHOICE 图 reopen 时，作废范围 = 受影响 CHOICE 集合（非全量），并断言「未受影响 CHOICE 的确认仍有效」。
- [ ] **A20 stale 生命周期**：端到端轨迹「reopen ⇒ 旧 OPTION 进 stale ⇒ 重算 stale 集全体 ⇒ 清零」；no-op 重算必须写 `stale_cleared`；`tensions / conflicts_with / supersedes` 不参与传播，`refines / serves / derives / assesses` 的方向成文为单值表。
- [ ] **AC6 激活子集字段**：校验器输出含机器可读的「激活子集」，且含 I12 / I13 / I14 的激活结果与激活阶段（P5.2）；任何肯定性宣称不得出现「G2 十二条不变量通过」。
- [ ] **AC7 `relaxes` 白名单**：判定对象是 P4 查表、断言对象是校验器输出字段；hard 只认 `user_chosen`；soft 认 `user_chosen | self_approved`；EXT 支撑一律拒绝；`silent_default` 一律拒绝。
- [ ] **AC8 条件 4 / 6 优先级**：`assesses` 显示 violated 的候选，即使存在用户确认记录，仍不得成为推荐或被 `selected_as`。
- [ ] **回归**：`compiler/tests` / `workflow-transformer/design/tests` / `plan/tests` / `exec/tests` 全绿；`sha256sum -c compiler/fixtures/SHA256SUMS` 7/7；五份主夹具与 schema 零 diff；`compiler/domains/**` 无 `.py`。
