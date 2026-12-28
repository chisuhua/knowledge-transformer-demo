---
name: design-gate-machine
priority: P1
phase: phase-1
category: core-impl
type: feature
状态: "✅ **已实施并归档**（2026-12-21 归档） · 原记录：pending"
优先级: P1
主题: design-e2e
依赖: ADR-design-001, ADR-design-008, ADR-design-009, ADR-design-010, ADR-design-011, ADR-design-012
来源: roadmap（`design-gate-machine` 行）+ ADR-design-009 + design-e2e-flow improvement C 阶段
生成时间: 2026-12-20
---

# design-gate-machine

**主题**: design-e2e

## 架构依据

- **ADR-design-009**（G2 闸门强度，Status=`Draft`）：决策一「逐子句激活表」（表体真源 = `design-e2e-predicates.md` **P5.1 / P5.2**）；决策二「七条 G2 条件的机判定义」；决策三「有界回退状态机」（Author 本地缺陷不 reopen；决策冲突 reopen 序列固定 `S3 → S4 → G2`；额度按 G1 冻结周期计；`BLOCKED` 终态；**确认作废范围已按偏离 D30 / 谓词 P10 `Invalidated(c)` 收窄**）；stale 定义与清零载体（真源 **P6**）。验收 = 本文 **AC1–AC8**。
- **ADR-design-001**（E2E 流程主线，Status=`Draft`）：S0–S7 阶段表与三条回环（澄清 / 范围 / 修正）；G1 / G2 是用户拍板点，`validate_stage(stage, graph)` 只跑该阶段可满足的子集。
- **ADR-design-010**（选择载体，`Accepted`）：条件 4 / 6 的优先级在图上可判定（**AC8**）；架构选型题代决仅限 `self_approved`。
- **ADR-design-011**（项目布局，`Accepted`）：`kernel/` 只留通用协议的解释与执行（**跑状态机**）；`domains/design/` 只承载声明式数据；可执行判定留在 `workflow-transformer/design/`。§3.6 白名单已登记 `compiler/kernel/gate_machine.py` 为「可读 `domains/**` 并输出判定」的两个文件之一。
- **ADR-design-008**（闸门披露，**2026-12-23 已 `Accepted`**，commit `831a99a`）：条件 6(b) 的内容契约；**008 未转 `Accepted` 前只按降级口径**验 `CHOICE.info_snapshot_hash` 非空且等于 `gate_decision` 记录的 `snapshot_hash`（转正后实现仍按降级口径，放宽属 builder 后续实现，见 `.rddf/reviews/ADR-design-008-acceptance-review.md`）。
- **ADR-design-012**（数据归属，`Accepted` 2026-12-28 转正 `b246b9a`，载体已落地）：条件 1 第三维 `OPTION.data_ownership`；**G2 条件 1 的第三维反例依赖该 change**（已归档）。
- **共享真源**：`docs/architecture/design-e2e-predicates.md` P1–P10（判定式**只引用编号，不复制定义**；P10 `Invalidated(c)` = 偏离 D30，commit `f101709`）；`docs/architecture/design-e2e-stage-validation.md` §2（S0–S7 阶段表与回退列）。
- **上游**：`design-e2e-flow` improvement 的 C 阶段验收 **A3 / A4 / A11 / A12 / A14 / A19 / A20**。

## 固定输入（D 决策）

> 2026-12-20/21 用户裁决 + architect D1 裁决（commit `f101709`）+ critic D2 定夺（`.rddf/reviews/design-gate-machine-d2-critic.md`）+ metis D3/D4 建议。实施方按此表执行，不再另议。

| # | 决策 | 定案 |
|---|---|---|
| **D1** | 确认作废范围（A19 vs ADR-009 决策三「全部作废」） | 采 ADR-008 §5 第 3 行 / AC7 口径：**仅真源 P10 `Invalidated(c)` 的 CHOICE 确认作废并重确认**；未受影响 CHOICE（含 G1 已决且语义未变者）保留旧 `info_snapshot_hash` 与旧确认。I13 确认定位按 `c.info_snapshot_hash` 定位有效 `gate_decision` 事件（G1 或 G2）。偏离登记 **D30**，真源 **P10**（`design-e2e-predicates.md` §10b） |
| **D2** | I12 / I13 / I14、历史快照重建、`skipped` 发布门通道归属 | **critic 第三方案**：**判定面归本 change，S7 接线面归 follow-up `design-s7-release-gate`**（硬排在本 change 之后）。本 change 纳入：I12 ①–⑨ 全量（I12⑤ 按 **P2c** `V_cur(当前图)`）；G1/G2 条件求值（条件 6(b) 按 008 Draft 降级口径；条件 4 求值图 = **事件快照图**）；**历史快照图重建**（首个独立子交付：按台账 `seq` 重建完整图，节点 + `add_edge`/`remove_edge`/`set_field`/`kernel_writes`/`raw_ref` 兜底）；**I14 判定器**（P1/P2 双向集合 + `covers[]` 一致性 + `expected_hash`，G1/G2 激活，同一函数具备 S7 复跑能力但 S7 激活行只登记不执行）；**I13 判定器**（P1 期望集 + 按 `c.info_snapshot_hash` 定位有效事件的确认指纹 + P4 准入 + 图侧重算 strength/EXT）+ ADR-010 AC4 六反例 + 软 REQ 正例（合成台账，不依赖信封 `g2_rev` 生产侧协议）；**`skipped` 三态** + 激活子集字段（AC6）+ **发布就绪判定纯函数**（未消解 `skipped` ⇒ `releasable=false`，唯一消费方 = `design-s7-release-gate` 发布链校验器）。另立 `design-s7-release-gate` 承接：S7 激活子集（I2 全集含 `selected_as`/`rejected_in`、I7 `relaxes`、I8 S5 复跑分支、I13 激活、I14 S7 复跑行）、信封 `g2_rev` 生产侧强制、S7 发布门端到端消费 `skipped` 与就绪函数、`check_e2e` 发布链接线 |
| **D3** | 接线对象 | 本 change 只交**库 API + `validate_stage` 扩展**：`validate_stage(stage, graph, events=None, g2_rev=None)`（不传新参数行为逐字节不变）；CLI 增 `--stage G1\|G2`、`--events`、`--g2-rev`，非 G1/G2 阶段显式报错不静默退化。**不改** `examples/design-e2e/harness.py` 阶段编排（无 G1/G2 阶段）；**不在** `kernel/runner.py` 造阶段循环（现状无） |
| **D4** | 接口契约 | ① **事件行形状**沿用 `Ledger` 的 `{"run_id","event","payload":{...}}` 包装；`EVENT_NAMES` 增 `gate_decision` / `stale_cleared` / `status_set`。② **`gate_decision` payload = ADR-008 §1 全量字段**（只引用不复制：必含 `snapshot_hash` / `covers[]` / `disclosed[]` / `unselectable[]` / `expected_hash` / `rev` / `confirmed_conflicts[]` / `kernel_writes` / `kernel_issued` / `graph_hash_before/after` 等；`render_ref` 存在时 `render_hash` 必填）。③ G2 版本号用 **`rev`**（无独立 `g2_rev` 事件字段；信封 `g2_rev` 仅指 S5 提交批的 G2 代次）。④ **状态只从 `events.jsonl` 重放**（无第二状态文件）；`BLOCKED` 落 `gate_decision` 事件 `payload.status="BLOCKED"` + 由重放导出；`BLOCKED` 后再调 gate 幂等拒绝、不新增事件；同 `rev` 重复签发拒绝。⑤ **`skipped` 三态**：`{result: "skipped", reason_code, scope}`，不等于通过；**激活子集字段**：`{invariant, result: pass\|fail\|skipped\|not_wired, stage, reason}`（`not_wired` = 判定器已落地但阶段未接线，见 D2-5 纪律）。⑥ `gate_decision.kernel_writes` **不含 `status→pending` 写**；本闸绑定集 `covers` = `(写 chosen/status 者 ∪ Invalidated(c) 者) ∩ status ≠ pending`。⑦ 台账**末行半截**按 A15 口径截断到最后完整行 + 告警（不静默吞错） |
| **D5** | G1 八条可机判口径（补 metis P0③） | ① VOICE span 精确 = 既有 I0 原话保真（span 与 `text` 逐字匹配）；② NEED 三字段齐 = `statement` / `inference_basis` / `falsifier` 均 `strip() ≠ ""`；③ REQ 有可验证 acceptance 且可上溯 = `acceptance` 每项 `strip() ≠ ""` 且 REQ 有 `refines` 入边（来自 NEED）；④ 低置信 NEED 与 `must_ask` 缺口=0 = `confidence=low` 的 NEED 均在 G1 冻结快照 `spec.schema.json::must_ask` 内（快照不可得 ⇒ FAIL，不得 skipped）；⑤ ASSUME 有依据与风险 = `basis` / `risk` 均 `strip() ≠ ""`；⑥ `deadline_stage=GATE1` 的 CHOICE `status ≠ pending`；⑦ REQ≤30 且派生比≤3，派生比 = `len(REQ)/len(NEED)`（`NEED=0` ⇒ 由 A12 空真守卫阻断；边界：REQ=30 过 / 31 阻断，派生比=3 过）；⑧ 无 stale（**P6**）。低置信 NEED 仅 G1 判 FAIL，**不改**既有全量 `validate()` 的 WARN 行为 |

## 范围

**In Scope**：

1. **G1 / G2 状态机**（`compiler/kernel/gate_machine.py`，新建）：GATE 边界推进、`G2.rev` 递增、reopen 序列 `S3 → S4 → G2`、驳回计数（按「G1 冻结周期」计，回 G1 后重置）、连续 2 次无确认 / 两次驳回 / 全候选 violated 三条 `BLOCKED` 路径、`gate_decision` / `stale_cleared` / `status_set` 事件签发（字段见 D4 / ADR-008 §1）。
2. **逐子句激活与 G1 / G2 条件判定**（`workflow-transformer/design/` 新模块）：P5.1 激活表执行（输出机器可读「激活子集」，含 I12 / I13 / I14 激活结果与阶段，含 `not_wired` 标记）；G1 八条（D5）；G2 七条条件（条件 1 三维 **P9**、条件 2 评估全覆盖、条件 3 TENSION 处置、条件 4 快照图求值 **P2**、条件 5 GATE2 已决、条件 6 四联 `(a)(b)(c)(d)` 与 008 降级口径、条件 7 激活子集全绿 + stale 为空）。
3. **I12 / I13 / I14 判定器**（域侧，复用 `project.py::find_arch_choice`）：I12 ①–⑨ 全量（I12⑤ 按 **P2c** 当前图）；I13 判定器（按 `c.info_snapshot_hash` 定位有效 `gate_decision` 事件 + P4 准入 + 图侧重算）；I14 判定器（P1/P2 双向 + `covers[]` 一致性 + `expected_hash`）。**判定式只引用 P1–P10 编号**；condition 1（含 `data_ownership`）判定**不写进 `validate.py` 新增行**（避 `test_landing_order.py` 陷阱）。
4. **历史快照图重建**（域侧，首个独立子交付）：按台账 `seq` 重放完整图（节点 + `add_edge` / `remove_edge` / `set_field` / `kernel_writes` / `raw_ref` 兜底），`snapshot_hash` 唯一对应（事件 + 前后状态）、`graph_hash` 校验等式；失败 = FAIL（具体 section/code），不得记 `skipped`；含 A15 半截行截断告警。
5. **stale 生命周期**（域侧）：按 **P6** 计算 `touch` / `last_write` / `upstream1`；reopen 时标记并**重算 stale 集全体**；no-op 重算写 `stale_cleared`；CHOICE 不参与 stale 计算，其失效由 **P10 `Invalidated(c)`** 驱动。
6. **`basis` 白名单与优先级**：按 **P4** 查表（hard 仅 `user_chosen`；soft 认 `user_chosen | self_approved`；EXT 支撑一律拒绝；`silent_default` 一律拒绝）；执行顺序 `I8 > 条件 4 > 条件 6`（AC8）。
7. **`skipped` 三态契约 + 发布就绪判定纯函数**（`releasable=false` 规则，消费方 = `design-s7-release-gate`）。
8. **台账 / 校验器接线**：`ledger.py::EVENT_NAMES` 扩展；`validate_stage` 新签名与 CLI（D3）。
9. **声明式配置**（`compiler/domains/design/`）：激活表、阈值等**纯数据**（阈值单真源；**复用**既有 `protected_root_fields.json`，不新建第二份清单）；不放判定逻辑。
10. **测试与反例**：A3 / A4 / A11 / A12 / A14 / A19 / A20 + ADR-010 AC4 六反例 + 快照重建 D24 反例（断言对象 = 校验器 / 状态机输出字段，**不对 ADR 文本做朴素 grep**）。

**Out of Scope**：

- **`design-s7-release-gate`**（另立，硬排在本 change 之后）：S7 激活子集 / 信封 `g2_rev` 生产侧强制 / S7 发布门端到端接线 / `check_e2e` 发布链接线。
- **文档投影**（架构文档 / ADR Markdown，change `design-doc-projection`）；**真实模型切片**（已由 `design-e2e-vertical-slice` 归档）。
- **条件 6(b) 的内容契约放宽**：008 转 `Accepted` 前只按降级口径实现；放宽属 architect 决策（2026-12-23：008 已 `Accepted`；放宽的实现属 builder 后续）。
- **不改** `examples/design-e2e/harness.py` 阶段编排；**不在** `kernel/runner.py` 造阶段循环（D3）。
- **BL-5**（三份化石反例图自始 schema 拦截）：本 change 的 A3 / A11 / A12 用**测试内基于当前主夹具构造**的图，**不复用**三份化石图；化石图重建另立 change。
- **BL-13 / BL-14 / BL-17**（ADR-008 侧值层题字段判据）：只登记，不在本 change 裁决；BL-13/17 图在条件 6 / I14 的临时口径见 D5/D4（按 008 降级口径 + `skipped` 显式标注，不得判通过）。
- **BL-18**（patch 协议 ① 的空串占位清单含内核无权写的三字段）：登记项，归 patch 协议侧。
- **ADR-009 / 001 / 003 / 008 的 Status 转换**：判定权在各自 ADR（architect），本 change 不代判。
- **不改** schema、五份主夹具与 `SHA256SUMS`；不新持久化格式（重建只读台账 + `raw/`）。

## metis 结论

> metis 独立复审（2026-12-20，1 轮，session `ses_d6bef5b8affeO0HRhVHUORMHBc`）。P0 项已由「固定输入（D 决策）」表裁决；以下为 6 节摘要。
> ⚠️ **已被 D2 定案取代的表述**：metis 结论中「`validate_stage` …S7 由本 change 落」（原 D2-f）与「不建议任何一项全部另立」已被 D2 critic 第三方案取代（本 change 只落 G1/G2 + 判定器；S7 接线与信封 `g2_rev` 生产侧归 `design-s7-release-gate`）。以「固定输入（D 决策）」表为准。A19 冲突（原歧义① / P0①）已由 D1 / 偏离 D30 / P10 裁决闭合。

- **隐藏意图**：要的是「能红的机判闸门」而非状态机模块——每条新判据须自证能红、空输入不得平凡全绿；上游把 **I12/I13/I14 执行、历史快照图重建（ADR-008 §125）、`skipped` 发布门通道（ADR-010 §142）** 记在 `design-gate-machine` 名下，须明说归属；须遵守既有守卫（kernel 无 design 词汇 / P7 单实现 / 落地顺序 / 夹具与 schema 冻结）；接口契约须在立项时定死而非留给 design.md 即兴。
- **歧义**：① **A19 与 ADR-009 决策三 / patch-protocol §4 冲突**（受影响 CHOICE 集合 vs 全部作废），「受影响」计算口径未定；② 接线对象未定（`kernel/runner.py` 无阶段循环，实际编排在 `examples/design-e2e/harness.py` 且无 G1/G2 阶段）；③ 接口面未定义（`validate_stage` 新签名 / `--events` / 激活子集字段形状与消费方 / `skipped` 三态）；④ 事件形状与事件名（`EVENT_NAMES` 无 `gate_decision` / `stale_cleared` / `status_set`；payload 包装 vs 平铺；`gate_decision` 字段漏 `covers[]` / `unselectable[]` / `expected_hash` / `rev` / `kernel_issued` 等；`rev` vs `g2_rev`；状态落点与 `BLOCKED` 载体）；⑤ 历史快照重建未入 Scope（`reconstruct.py` 只重建 CHOICE 节点）；⑥ G1 八条非可机判谓词（`must_ask` 无 graph 字段、`acceptance` 可验证性、派生比公式、三字段齐均缺定义）；⑦ 条件 4 在 008 Draft 期间降级边界与 BL-13/17 临时口径；⑧ P6 `upstream1` 边类型单值表载体与归属；⑨ 阈值/受保护字段清单与既有 `protected_root_fields.json` 重复真源。
- **AI slop 风险**：单一域下做通用 DSL 过度设计（撞 `check_kernel_vocabulary` / `check_semantic_judge`）；新造第二份受保护字段清单；倾向一份 change 打包 6 个子系统且把模块边界推给 design.md；把 ADR 的 AC 复制成同名测试（缺变异反例 / 自证能红）；激活子集若无人消费即成摆设；复述真源定义式撞 G-a…G-e 守卫。
- **缺失的验收标准**：I12/I13/I14 上游 AC 归属表；历史快照重建 AC（含 D24 反例：当前图补 `rejected_in` 后判定不变）；`gate_decision` 必填字段与绑定 AC；台账/重放 AC（含 A15 半截行截断 + 告警）；接口契约 AC；激活子集形状与消费方 AC；守卫兼容性 AC（含 `test_landing_order.py` 扫描 `validate.py` 新增行禁 `data_ownership` 陷阱 ⇒ condition 1 判定勿写进 `validate.py`）；P9 规范化边界三例；G1 边界值（REQ=30/31、派生比=3）；计数器/`BLOCKED`/幂等 AC；stale 细节 AC；回归含 `knowledge/tests` 与实测基线数；反例自检 AC。
- **边界情况**：空/缺/半截/重复/乱序台账；`snapshot_hash` 不存在；BL-13/17 图在条件 6/I14 的行为；空集与退化图（0 OPTION / 0 assesses / ≥2 P7 CHOICE）；空白字符串与 strip 口径；阈值边界（驳回 1 vs 2、连续无确认 1 vs 2、G1 重置、REQ 30 vs 31、派生比取整）；多 CHOICE 混合 GATE 的 A19 冲突面；stale 从未写过/双向边/自环/`status_set` 无事件名；全候选 violated 不得死循环；schema 先拦 vs 闸门拦（须断言具体 section/code）；同 rev 重复调用与 BLOCKED 后行为；payload 包装 vs 平铺与行序重放；reopen 轨迹在临时目录合成构造不碰五份夹具。
- **建议修改**：
  - **P0（立项前必须解决）**：① 加「固定输入（D 决策）」表锁死 D1 确认作废口径（A19 vs ADR-009 冲突交 architect 登记/改 ADR）/ D2 I12–I14 与快照重建归属表 / D3 接线对象 / D4 接口契约（签名 / 事件形状 / 字段 / `skipped` 三态 / `BLOCKED` 载体 / 激活子集形状）；② 条件 4 快照图求值入 What Changes（或 D 决策降级为调用方传入快照图并写清 A3 正例构造）；③ G1 八条改可机判表（`must_ask` 来源 / acceptance 口径 / 三字段 / ASSUME 依据 / 派生比公式 / 低置信仅 G1 FAIL 不改既有 WARN）；④ 补事件契约（行形状 + `EVENT_NAMES` 扩展 + `gate_decision` 全字段 + `rev` 定义）；⑤ 写死断言对象 = 闸门输出（具体 section/code）+ 正/反例 + 自检能红。
  - **P1**：⑥ 守卫兼容性条目（kernel 无 design 词汇、复用 `find_arch_choice`、condition 1 判定放新模块避开 `test_landing_order.py` 陷阱、复用 `protected_root_fields.json`）；⑦ P6 stale 细节（边类型单值表载体与维护方、`status_set` 口径、`seq` 取行序、`stale_cleared` 粒度）；⑧ 008 Draft 降级口径与 BL-13/17 临时口径；⑨ 计数器/`BLOCKED`/幂等判定口径；⑩ 派生与回归基线（含 `knowledge/tests`、实测数、A22 基线 hash 落点与验收项）；⑪ A19/A20/AC6 的判别力细节与消费方断言。
  - **P2**：⑫ 考虑拆分或给分阶段交付与阶段验收子集；⑬ 收紧数据驱动配置、阈值单真源、复用既有清单；⑭ 不复述定义式、字段表只引用真源；⑮ A22 可追溯并避免「G2 十二条不变量通过」式肯定性措辞。

## Why

`validate.py` 目前只有两条 GATE 前 `warn`（`_check_gate_prechecks`，`validate.py:505-513`），**没有任何 G1 / G2 门禁**：G2 的七条条件、逐子句激活表、stale 定义、有界回退全部**只有文档没有载体** ⇒ ADR-009 的 AC1–AC8 无一可执行，`design-e2e-flow` 的 C 阶段验收（A3 / A4 / A11 / A12 / A14 / A19 / A20）全部无落点。

后果是设计流程的**用户拍板点**不可机判：中间态校验（change A 已落地）能证明「每个阶段可满足的子集」，但无法回答「此刻能不能过 G2」「失败该回退到哪」「重开几次后必须停」。没有这道闸门，S5 的决策冲突只能靠事后审计发现，而 ADR-009 决策三的有界终止承诺（可修夹具有界收敛、不可满足夹具有界阻断）无法兑现。

## What Changes

1. **新增 `compiler/kernel/gate_machine.py`**：维度无关的状态机骨架（阶段推进、G2 版本与 reopen、驳回 / 无确认计数、`BLOCKED` 终态、`gate_decision` / `stale_cleared` / `status_set` 事件写入）；判定结果由域侧提供，内核不复制谓词、**不得出现 design 词汇**（`test_single_impl.py` 守卫）。
2. **域侧判定模块**（`workflow-transformer/design/` 新模块，具体文件切分由 design.md 定稿）：P5.1 激活表解释、G1 八条（D5）、G2 七条条件、I12 ①–⑨、I13 判定器、I14 判定器、P6 stale 计算、P4 basis 查表、AC8 优先级；全部只引用 P1–P10 编号；P7 识别复用 `project.py::find_arch_choice`。
3. **历史快照图重建**（域侧，首个独立子交付）：按台账 `seq` 重建完整图（节点 + `add_edge`/`remove_edge`/`set_field`/`kernel_writes`/`raw_ref`）；`snapshot_hash` 绑定与 `graph_hash` 校验等式；A15 半截行截断 + 告警。
4. **`compiler/domains/design/` 增声明式数据**：激活表、阈值（**单真源**）；**复用**既有 `protected_root_fields.json`；**不新增 `.py`**（ADR-011 边界）。
5. **台账 / 校验器接线**：`ledger.py::EVENT_NAMES` 增 `gate_decision` / `stale_cleared` / `status_set`；`events.jsonl` 沿用 payload 包装；`validate_stage` 新签名 + CLI `--stage G1|G2` / `--events` / `--g2-rev`（D3/D4）。
6. **`skipped` 三态 + 激活子集字段 + 发布就绪纯函数**（`releasable=false`）；`not_wired` 标记按 D2-5 纪律输出。
7. **测试**：A3 / A4 / A11 / A12 / A14 / A19 / A20 + ADR-010 AC4 六反例 + 软 REQ 正例 + 快照重建 D24 反例 + P9 规范化边界三例；`test_landing_order.py` 路径约束保持绿；**不改** schema、五份主夹具与 `SHA256SUMS`。
8. **遗留清扫**：本 change 触及范围内不得留 TODO / 临时日志 / 被 skip 的测试；范围外既存登记项（BL-5 / BL-13 / BL-14 / BL-17 / BL-18）只记录不清理。

## Capabilities

- **C1** G1 / G2 可**机判**：每条检查落在它可满足的时刻，输出机器可读的激活子集（含 I12 / I13 / I14，含 `not_wired` 标记）。
- **C2** 失败**可路由**：Author 本地缺陷留在 S5；决策冲突按 `S3 → S4 → G2` 重入并**仅按 P10 `Invalidated(c)` 作废受影响 CHOICE 的确认**；需求级冲突回 G1；额度耗尽落 `BLOCKED`。
- **C3** stale **可计算、可清零**：reopen 后旧 OPTION 进 stale，重算全体后清零，且 no-op 重算有显式载体。
- **C4** 条件 4 / 6 的**优先级**可判定：violated 候选即使有确认也不得被推荐或选中（I8 绝对约束；I12⑤ 按 P2c 当前图）。
- **C5** `relaxes` 的 `basis` 准入**可查表**：hard 仅 `user_chosen`，soft 认 `user_chosen | self_approved`，EXT 支撑与 `silent_default` 一律拒绝。
- **C6** 历史快照**可重放求值**：仅凭 `events.jsonl` + `raw/` 重建事件绑定快照图；当前图补 `rejected_in` 后条件 4 / I14 / `expected_hash` 判定不变（D24 反例）。
- **C7** `skipped` **可判不可发布**：三态契约 + 发布就绪纯函数（消费方 `design-s7-release-gate`）。

## Impact

- **代码**：`compiler/kernel/gate_machine.py`（新建；ADR-011 §3.6 白名单文件）+ `workflow-transformer/design/`（域判定 / 重建 / stale）+ `compiler/domains/design/`（纯数据）+ `compiler/kernel/ledger.py`（`EVENT_NAMES`）+ 两侧测试。
- **不改**：`graph.schema.json` 与五份主夹具字节不变；`compiler/fixtures/SHA256SUMS` 7/7 不变；`compiler/domains/**` 不出现 `.py`；`compiler/live/` 不存在；`examples/design-e2e/harness.py` 不改。
- **风险**：① 条件 6(b) 在 008 转 `Accepted` 前只按降级口径，S5 侧 `relaxes` 引用闭环仍不可验（ADR-009 已知限制；2026-12-23：008 已 `Accepted`，实现放宽待 builder）；② stale 计算依赖 `events.jsonl` 完整性（半截行须按 A15 口径截断 + 告警）；③ 有界回退会让部分项目在额度耗尽后 `BLOCKED`，属期望行为，须在交付说明中写明；④ 历史快照重建失败 = FAIL（不得 skipped），否则 I14/条件 4 在坏台账下静默真空。
- **基线**：实施基线 = ADR-001 / 003 / 009 的文件 hash（**A22**）；任一基线 ADR 变更须产生「实现影响评估」条目，否则验收失败（记录位置 = change 的 `design.md` 实施影响评估段）。

## Acceptance

> **总则**：① 所有反例必须断言**具体 section / code / 状态字段**（schema 先拦不算闸门逻辑生效）；② 每条新判据须有「正例 + 反例 + 检查器自检能红」，空输入不得平凡全绿；③ 断言对象 = 校验器 / 状态机输出字段，**不对 ADR 文本做朴素 grep**。

- [ ] **A3 G2 正例与反例**：最小完整合法 G2 图通过，且 OPTION 集合非 stale（反恒红实验）；「无 DRIVER」「缺 assesses」「重复冲突 assesses」「空白 note」「空白 disposition」「chosen 未命中 option_id」逐条阻断。**条件 1 三维反例**：两维全同而第三维不同 ⇒ 条件 1 通过；三维全同 ⇒ 条件 1 不通过；**P9 规范化边界**：`["a","b"]` vs `["b","a"]` 相等、`["a","a"]` vs `["a"]` 相等、`["A"]` vs `["a"]` 不等、`["a "]` vs `["a"]` 不等。
- [ ] **A4 条件 6 四联反例**：`(a)(b)(c)(d)` 任一缺失必须阻断，共四条反例（`silent_default`、`self_approved` 削弱 hard、EXT 支撑 REQ、无披露列表）；**(b) 按 008 降级口径**（只验 `info_snapshot_hash` 非空且等于 `snapshot_hash`）。
- [ ] **A11 G1 八条逐条反例**（口径见 **D5**）：VOICE span 伪造 / NEED 缺三字段 / REQ 无可验证 acceptance / 低置信 NEED / ASSUME 无依据或风险 / `deadline_stage=GATE1` 的 CHOICE 仍 pending / REQ>30 / 存在 stale —— 每条断言「状态不前进」；增补 **`must_ask` 缺口** 与 **派生比>3** 两条反例 + 边界值（REQ=30 过 / 31 阻断、派生比=3 过）。
- [ ] **A12 空真守卫**：空 `raw_requirement`、0 NEED、0 DRIVER、0 OPTION、缺 `deadline_stage`、CHOICE 不属任何 GATE ⇒ 必须阻断，不得因空真而全绿（断言具体 section / code）。
- [ ] **A14 终态 BLOCKED**：「两次驳回」「连续两次无确认」「全候选 violated」三条路径各自落 `BLOCKED`（`gate_decision.payload.status="BLOCKED"`），落盘位置与事件序列可复现；`BLOCKED` 后再调 gate 幂等拒绝、不新增事件。
- [ ] **A19 确认作废范围（P10 `Invalidated(c)`）**：多 CHOICE 图 reopen 时，作废范围 = `Invalidated(c)` 的 CHOICE（非全量），断言「未受影响 CHOICE 的确认仍有效」；逐条覆盖 P10 ①–⑤（`chosen` 变更、`E_disclose(c)` 变化、披露文本变化、`strength`/`verdict` 变化、`ext_supported` 变化）；**跨 G1/G2 反例**：G1 已决项 `soft→hard` ⇒ 须重确认；G1 未受影响项保留旧指针，S7 I13 定位其有效事件并通过。
- [ ] **A20 stale 生命周期**：端到端轨迹「reopen ⇒ 旧 OPTION 进 stale ⇒ 重算 stale 集全体 ⇒ 清零」；no-op 重算必须写 `stale_cleared`；`tensions / conflicts_with / supersedes` 不参与传播，`refines / serves / derives / assesses` 的方向成文为单值表；`status_set` 作为 `touch` 来源的口径成文；`seq` 取行序；末行半截按 A15 截断 + 告警。
- [ ] **AC6 激活子集字段**：校验器输出含机器可读的「激活子集」，含 I12 / I13 / I14 的激活结果与激活阶段（P5.2）；**I13/I14 的 S7 行必须输出显式 `not_wired` 标记**（归 `design-s7-release-gate`；漏输出标记 ⇒ 红，不得静默 `skipped`）；任何肯定性宣称不得出现「G2 十二条不变量通过」。
- [ ] **AC7 `relaxes` 白名单**：判定对象是 P4 查表、断言对象是校验器输出字段；hard 只认 `user_chosen`；soft 认 `user_chosen | self_approved`；EXT 支撑一律拒绝；`silent_default` 一律拒绝。
- [ ] **AC8 条件 4 / 6 优先级**：`assesses` 显示 violated 的候选，即使存在用户确认记录，仍不得成为推荐或被 `selected_as`（I12⑤ 按 **P2c 当前图**，补 `rejected_in` 后仍红）。
- [ ] **AC9 历史快照重建**：仅凭 `events.jsonl` + `raw/` 重建完整图（节点 + 边 + 节点字段），`snapshot_hash` 唯一对应（事件 + 前后状态），`graph_hash` 校验等式成立；**D24 反例**：当前图补 `rejected_in` 后，条件 4 / I14 / `expected_hash` 判定结果**不变**；失败路径（快照找不到 / 重复 / raw 缺 / ops 缺失 / 末行半截）⇒ FAIL（具体 section/code），不得 `skipped`；A15 截断 + 告警。
- [ ] **AC10 I13 判定器 + ADR-010 AC4**：I13 期望集从图导出（不按 strength 过滤）；按 `c.info_snapshot_hash` 定位有效 `gate_decision` 事件核对指纹；P4 准入 + 图侧重算 strength/EXT；**六条反例**（无台账、指纹不匹配、`basis` 与图内 status 冲突、`ext_supported` 与重算不符、确认事件非有效事件/已作废、`RELAX_CONFIRMATION_MISSING`）+ **软 REQ + `basis=self_approved` 正例 PASS**；全部用合成台账，不碰五份主夹具。
- [ ] **AC11 `skipped` 三态与发布就绪纯函数**：`skipped` 带 `reason_code`，不等于通过；空台账 / 缺 `--events` 时条件 5、I13、I14 落 `skipped(no_events_ledger)` 且 `releasable=false`；就绪纯函数有**唯一消费方**（`design-s7-release-gate`）登记 + 至少一条合成消费测试；不得因 `skipped` 判绿。
- [ ] **AC12 守卫兼容**：`compiler/kernel/gate_machine.py` 通过 `test_single_impl.py` 全部 AST 守卫（kernel 无 design 词汇含 docstring/字符串常量）；P7 识别复用 `project.py::find_arch_choice`；条件 1（P9，含 `data_ownership`）判定不在 `validate.py` 新增行（`test_landing_order.py` 全绿）；复用 `protected_root_fields.json`（无第二份清单）；`design-e2e-predicates.md` G-l 守卫实现（P10；`test_predicate_source.py` 已有 G-k 用于 P7 代码侧单实现）；`compiler/README.md` 与 `role_write_allowlist.json` 的 P1–P10 同步。
- [ ] **AC13 接口契约**：`validate_stage(stage, graph, events=None, g2_rev=None)` 不传新参数时既有行为逐字节不变；CLI 增 `--stage G1|G2` / `--events` / `--g2-rev`，非 G1/G2 显式报错；`EVENT_NAMES` 增 `gate_decision` / `stale_cleared` / `status_set`；事件行沿用 payload 包装；`gate_decision` payload 含 ADR-008 §1 全量字段；状态只从台账重放（无第二状态文件）。
- [ ] **AC14 计数器 / 幂等**：「一次驳回」「连续两次无确认」的计数事件与重置条件（回 G1 重置）成文并有测试；同 `rev` 重复签发拒绝；`BLOCKED` 幂等。
- [ ] **A22 基线可追溯**：实施基线 ADR-001 / 003 / 009 的文件 hash 记入 change `design.md`；任一基线 ADR 变更须产生「实现影响评估」条目（验收项，非口头声明）。
- [ ] **回归**：`compiler/tests` / `workflow-transformer/design/tests` / `workflow-transformer/knowledge/tests` / `plan/tests` / `exec/tests` 全绿（写实测数与 skip 口径）；`sha256sum -c compiler/fixtures/SHA256SUMS` 7/7；五份主夹具与 schema 零 diff；`compiler/domains/**` 无 `.py`。
