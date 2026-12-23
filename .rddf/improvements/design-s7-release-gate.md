---
name: design-s7-release-gate
priority: P1
phase: phase-1
category: core-impl
type: feature
状态: "✅ **已实施并归档**（2026-12-21 归档） · 原记录：pending"
优先级: P1
主题: design-e2e
依赖: ADR-design-001, ADR-design-008, ADR-design-009, ADR-design-010, ADR-design-011, ADR-design-012
来源: roadmap（`design-s7-release-gate` 行）+ D2 critic 定案（.rddf/reviews/design-gate-machine-d2-critic.md）+ 用户 2026-12-21 确认
生成时间: 2026-12-21
---

# design-s7-release-gate

**主题**: design-e2e

## 架构依据

- **ADR-design-001**（E2E 流程主线）：S7 为终态审计阶段（`docs/architecture/design-e2e-stage-validation.md` §2：S7 只读图，I0–I11 全量）；流程尾部 `[check_e2e] 阶段反例 + 语义哨兵 + 决策一致性 → 发布`。
- **ADR-design-008** §3 / §9：I14 披露完整性在 G1 / G2 / S7 复跑。
- **ADR-design-009** 决策一：逐子句激活表（真源 **P5.1 / P5.2**）。
- **ADR-design-010** §4 / §6：I13 仅 S7 终态激活；`skipped` 在发布链上一律阻断（「不可判定 ≠ 通过」）；协议级规则「提交批内含 `relaxes` ⇒ 信封必须携带 `g2_rev` 引用」。
- **ADR-design-011** 布局：域实现与声明式数据分离；`workflow-transformer/design/` 承载 `check_*` 校验脚本；kernel 不得含 design 词汇。
- **上游交接**：`design-gate-machine` 已归档（2026-12-21）—— 判定器（I12/I13/I14、历史快照重建、`skipped` 三态、`release_readiness` 纯函数）已落地；本 change 只做 **S7 接线面**（D2 critic 第三方案 D2-2，`.rddf/reviews/design-gate-machine-d2-critic.md`）。当前 `gate_predicates.activation_subset` 的 I13/I14 S7 行仍是显式 `not_wired`（`S7_NOT_WIRED`），`validate_stage` 仅支持 G1/G2。
- **D31（architect 裁决，commit `5d064c9`）**：`docs/adr/ADR-design-001-e2e-flow.md` 偏离表 **D31** + 6 文档同步，裁决信封 `g2_rev` 与字段集冻结冲突（封闭并集 13 键封顶；runner 回填 `rev`；错误分流/落点/声称口径见 D2）；审稿报告 `.rddf/reviews/D31-envelope-g2-rev.md`（oracle 2 轮 + critic 1 轮，无 BLOCKER）。
- **共享真源**（只引用编号，不复制定义）：`docs/architecture/design-e2e-predicates.md` P1–P10；`docs/architecture/design-e2e-stage-validation.md` §2；`docs/architecture/design-e2e-patch-protocol.md` §1/§2/§4。

## 固定输入（D 决策）

> 2026-12-21 用户确认（planner 起草，落盘后经 metis 1 轮复审，P0 处置见下）。实施方按此表执行，不再另议。**D2 已由 architect 裁决 D31 闭合**（commit `5d064c9`，见「architect 裁决（D31）」段）；其余 D1/D3/D4/D5 为定案。

| # | 决策 | 定案 |
|---|---|---|
| **D1** | S7 接线对象与接口 | 扩 `validate_stage(stage, path, events=None, g2_rev=None)` 接受 `"S7"`（CLI `--stage S7`）：S7 激活子集 = I0–I11 全量（I2 全集含 `selected_as`/`rejected_in`、I7 `relaxes`、I8 非 partial 复跑分支）+ I12 全集 + I13 + I14 S7 复跑行；**所有 S7 激活行均来自真实评估**（I0–I11 的 S7 行取 `_run` 全量 `Report` 的真实结果，禁止在 `activation_subset` 复制不变量实现、禁止无条件 `pass`）；S7 行去掉 `not_wired`；`validate_stage("G1"/"G2")` 的 `rep.items` 不传新参数时保持原样，其 `activation_subset` 的 S7 行按同一新语义改接真实评估（既有 `test_gate_predicates.py::test_activation_subset_not_wired_marker` 随之更新） |
| **D2** | 信封 `g2_rev` 生产侧强制 | **architect 裁决 D31 闭合**（`.rddf/reviews/D31-envelope-g2-rev.md`，commit `5d064c9`）：以 ADR-design-010 §6 为准 ⇒ `RolePatchEnvelope` 键集 = **封闭并集**（基础 12 项 ∪ {`g2_rev`}，13 键封顶）；`g2_rev` 仅当 `ops` 含 `add_edge` 且 `edge.type == "relaxes"` 时必填（`type(v) is int` 正整数，且须等于当前有效 G2 代次 = `gate_decision(gate=G2).rev`）；**最终信封**无 `relaxes` 时禁带（模型原始 JSON 自报值由 runner 在解析处剥离，不构成违反）；未知顶层键拒；`backend` / `prompt_ref` 不进信封；写入者 = runner（取自台账有效 `gate_decision(gate=G2)` 事件的 `rev`；无有效 G2 事件 ⇒ fail-closed 拒批、禁填默认 `1`）；被校验对象 = runner 组装的最终信封，域侧纯函数入参 `(envelope, ops, current_g2_rev|None)`、输出 `{code, stage, role, offending_op, reason}`；缺 G2 代次 / 回填失败属准入/状态失败、**不回喂 K3**（回退去向 = ADR-009 决策三 reopen 序列回 G2）；落点 = 域侧纯校验函数（`workflow-transformer/design/`，kernel 零 diff；对 ADR-011 §1 的局部偏离已由 D31 登记）+ `examples/design-e2e/harness.py::_run_phase` 接线；`patch_applied` 不追加 `g2_rev`（已知缺口：重放台账不保留该审计值）；**声称口径条件式**：当前不声称已强制，待本 change 实施完成且仅在有有效 G2 事件的 run 上可声称「提交批入口已接线强制」，不声称完整生产状态机闭环 / 不声称已防造假；真实通路现状无 G1/G2 ⇒ 接线后退化为「无有效 G2 ⇒ 恒拒」，正例仅合成台账单测可达 |
| **D3** | 发布门与唯一消费方 | 新增域侧发布门函数（如 `workflow-transformer/design/release_gate.py::release_gate(graph, events)`，命名由 design.md 定稿）：S7 激活子集 → `gate_predicates.release_readiness()` → `{releasable, blockers}`；`validate_stage("S7")` 挂 `rep.release_gate`；`release_readiness()` 的**唯一调用点 = 该发布门函数**（`validate_stage("S7")` 与 `check_e2e.py` 都只调发布门）；`release_readiness()` 返回的 `consumer: "design-s7-release-gate"` 字面量保留不变；S7 中 `skipped` 记 **FAIL**（不得只记 WARN、`--stage S7` 退出码非零）；缺/空台账时 I13/I14 落 `skipped(no_events_ledger)` 且 `releasable=false` |
| **D4** | `check_e2e` 发布链接线 | 新建 `workflow-transformer/design/check_e2e.py`（同族 `check_*.py` CLI）：位置参数 `graph.json`、`--events <path>`（可选；省略 = 空台账 ⇒ 门阻断 exit 1）；退出码 `0`=通过 / `1`=发布门阻断 / `2`=输入或台账损坏（文件不存在、坏 JSON、`EVENTS_CORRUPT`、`SNAPSHOT_*` 等）；stdout 沿用 `check_*.py` 风格并逐条打印 blocker 的 invariant/result/code；S7 链路含 I0–I11 全量（经发布门）。仅「发布链」一条线，不扩六类对抗 / 语义哨兵 |
| **D5** | 边界与守卫 | 不改 `graph.schema.json`、五份主夹具、`compiler/fixtures/SHA256SUMS`；`compiler/domains/**` 无 `.py`；`compiler/kernel/**` 零改动；`validate.py` 新增行不含 `data_ownership`（`test_landing_order.py` 陷阱）；**builder 实施窗口内** `docs/adr/**` 零 diff（D31 的 6 文档同步已由 architect 落 `5d064c9`，不在本 change 实施 diff 内）；`_ACTIVATION["S7"]` 不改（I12 保留在 S7 激活）；不引入 `skipped` 白名单（`NO_ARCH_CHOICE` 的 skipped 阻断发布，G2 条件 1 要求 OPTION≥2 ⇒ 正常通过 G2 的图必有架构题）；`_ACTIVATION` 不搬进 `gate_config.json`；J1–J7 不并入 S7（ADR-design-005 不存在，stage-validation §2 的条件句保持现状）；builder 实施窗口内 `docs/architecture/*.md` 零 diff（D31 文档同步已由 architect 完成）；`test_predicate_source` / `test_single_impl` 守卫保持绿 |

## architect 裁决（D31，commit `5d064c9`）

- **冲突（metis P0-4）**：`ADR-design-001` 约束 3 / `ADR-design-002` / `ADR-compiler-001` / `design-e2e-patch-protocol.md` §1 冻结信封字段集（12 项） vs `ADR-design-010` §6（Accepted）「含 `relaxes` 的提交批 ⇒ 信封必须携带 `g2_rev`」；仓内无信封实现与调用链。
- **裁决**：以 ADR-design-010 §6 为准（Accepted + `relaxes` 边无引用字段 + I13 仅 S7 激活需 S5 提交期协议级阻断）；**封闭并集** 13 键封顶；`g2_rev` = 条件键，runner 从 `gate_decision(gate=G2).rev` 回填、无有效 G2 事件 fail-closed；错误分流不回喂 K3；域侧纯校验函数 + `harness.py::_run_phase` 接线；对 ADR-011 §1 的局部偏离由 D31 登记；声称口径条件式（详见固定输入 D2）。
- **审查链**：oracle 首轮 REJECT（4 项 must-fix）→ 复审 APPROVE；critic（arch 档）APPROVE_WITH_CONDITIONS（`mergeable: yes`，无 BLOCKER）→ S1–S7 已就地采纳；审稿报告 = `.rddf/reviews/D31-envelope-g2-rev.md`。
- **architect 已同批落盘**：`docs/adr/ADR-design-001-e2e-flow.md`（D31 行 + 约束 3 + 后果/代价）、`ADR-design-002`、`ADR-compiler-001`、`ADR-design-010`、`design-e2e-patch-protocol.md`、`knowledge-e2e-patch-protocol.md`（不改任何 ADR Status）；`test_predicate_source` / `test_single_impl` / `test_prompt_guards` 46 tests OK。
- **范围边界**：D31 文档改动**不在本 change 实施 diff**（builder 实施窗口内 `docs/adr/**` 与 `docs/architecture/*.md` 零 diff）；本 change 只做 D31 之下的实施侧（域侧校验函数 / `harness.py` 接线 / 测试，见 D2、AC5）。
- **遗留 backlog（scope_exceeded，不在本 change）**：ADR-008 §1/AC1、ADR-010:227、ADR-011:136、`design-e2e-stage-validation.md:25`（见审稿报告「遗留」段）。

## metis 结论

> metis 独立复审（2026-12-21，1 轮，session `ses_d6954bffcffeXd446VpEuogVUJ`）。逐条处置见「复审处置」段。

- **隐藏意图**：要的是「终态闸门能拦发布」，不是把 `not_wired` 换成表面通过；`activation_subset` 若仍有硬编码 `pass`，`release_readiness()` 恒真 ⇒ S7 无拦截力；上游 D2-5 纪律（不得静默 skipped / 不得判通过）延续；最怕「没有车却先修路」（`RolePatchEnvelope` 全仓无实现却声称「生产侧强制」）与范围膨胀（`check_e2e` 只做发布链）。
- **歧义**：① D1「G1/G2 逐字节不变」与 Scope「G1/G2 的 S7 行改真实评估」冲突（`test_activation_subset_not_wired_marker` 断言 not_wired）；② S7 是否含 I12 未定（`_ACTIVATION["S7"]` 有 I12；`NO_ARCH_CHOICE` skipped 经 `release_readiness` 会永久阻断）；③ 「S7 行均为真实评估」口径不清（I0–I11 行现无条件 `pass`、`activation_subset` 不接收 report）；④ 信封 `g2_rev` 与 12 字段冻结冲突 + 无调用点；⑤ 发布门函数名 / Report 字段 / `release_readiness` 唯一消费方未命名；⑥ `check_e2e` CLI 契约未定；⑦ `skipped` 在 `validate_stage` 里记 WARN 会导致 CLI 退出 0；⑧ A15 截断告警被 `_load_events_arg` 丢弃；⑨ `docs/architecture/*.md` 改动边界未定。
- **AI slop 风险**：在 `activation_subset` 重写 I0–I11 判定（第二份不变量实现）→ 应复用 `_run` report；把 `_ACTIVATION` 搬进 `gate_config.json`；为「生产侧强制」动 `compiler/kernel/**`；把 `check_e2e` 做成迷你框架；用「逐字节不变」当万能保险；新增持久化中间产物；断言退化为「不报错」。
- **缺失的验收标准**：激活子集与真实结果打通（I2/I7/I8 失败 ⇒ 激活行 fail ⇒ `releasable=false`）；`skipped` 的退出码/报告级别；`release_readiness` 真正单消费方（AST/导入证明）；I12 在 S7 的归属；信封 `g2_rev` 可验证契约（错误结构、边界值、`relaxes` 识别范围、`bool`/`0`/负数/字符串/浮点拒绝）；`check_e2e` 完整 CLI 契约；既有测试的显式变更清单；空真守卫 AC；`Report` section 稳定性（`SECTION_CODES`）；文档/守卫兼容；变异自检证明发布门非空转；A15 告警可见性。
- **边界情况**：`events=None`/空文件/仅空行/路径不存在/中间行坏 JSON（`EVENTS_CORRUPT`）/末行半截（A15）/无 `gate_decision`/重复 `snapshot_hash`/`snapshot_hash` 无命中；空 `nodes`/`edges`、无 `CHOICE`、无 `relaxes`、无架构题；`_run(path, stage="S7")` 会误套 `G2_CLOSED`/`G2_PARTIAL` 的陷阱（必须走全量分支）；`evaluate_i14` 的 stage 标签硬编码 `"G2"`；信封 `ops` 非 list、`g2_rev=True/0/-1/"1"/1.0`；CLI 边界（非仓库根 cwd、events 相对路径、`--stage S7 --g2-rev`）；`evaluate_i14` 每次重建快照的 O(CHOICE × 台账)；S1/S4 仍须 `ValueError`。
- **建议修改**：
  - **P0**：① 消除 G1/G2 兼容性矛盾（定受保护面 + 列出更新测试）；② I0–I11 激活行真实评估写硬 AC 并定数据流（复用 `_run` report，禁复制实现）；③ 裁决 I12 在 S7 的归属与 `NO_ARCH_CHOICE` 是否阻断；④ 解决 `g2_rev` 与 12 字段冻结冲突（architect 裁决）；⑤ 定义 S7 的 `skipped`/CLI 映射并命名发布门与 Report 字段、定单消费方；⑥ 写全 `check_e2e` CLI 契约。
  - **P1**：⑦ 列出必须改动的既有测试；⑧ 报告 section 与 code 稳定性 + `evaluate_i14` stage 标签；⑨ A15 告警可见性；⑩ 显式列出 Out of Scope / 不改的文档面（`docs/adr/**` 零改动、J1–J7 不并入、`_ACTIVATION` 不搬配置）；⑪ 补空真/自检 AC；⑫ 台账错误路径 AC。
  - **P2**：⑬ 性能与重复重建（不引入新持久化格式）；⑭ 输出格式一致性；⑮ 文案只引用 P1–P10 与 D 编号。

## 复审处置（metis → 草稿）

- **P0-1 → 已定**：写进 D1 / AC1——`validate_stage("G1"/"G2")` 的 `rep.items` 不变；所有 `activation_subset` 的 S7 行按新语义改真实评估；`test_activation_subset_not_wired_marker` 显式更新。
- **P0-2 → 已定**：写进 D1 / AC1 / AC9——S7 的 I0–I11 行取 `_run` 全量 `Report` 真实结果（禁止复制不变量实现），并断言「I2/I7/I8 失败 ⇒ 激活行 fail ⇒ `releasable=false`」。
- **P0-3 → 已定**：`_ACTIVATION["S7"]` 保留 I12；不引入 skipped 白名单；`NO_ARCH_CHOICE` 的 skipped 阻断发布（G2 条件 1 保证正常图有架构题；退化图不可发布属空真守卫）——写进 D5 / AC2。
- **P0-4 → 已由 architect 裁决（D31，commit `5d064c9`）**：封闭并集 13 键 + runner 回填 `rev` + 错误分流 + 条件式声称口径；已写进 D2 / AC5（见「architect 裁决（D31）」段）。
- **P0-5 → 已定**：写进 D3——命名发布门函数 + `rep.release_gate` 字段；`release_readiness()` 唯一调用点 = 发布门函数；`consumer` 字面量保留；S7 的 `skipped` 记 FAIL、CLI 非零。
- **P0-6 → 已定**：写进 D4 / AC6——CLI 契约与退出码 0/1/2、stdout blocker 行、输入/台账错误路径。
- **P1-7 → 已定**：写进 AC7——既有测试显式变更清单（`test_activation_subset_not_wired_marker`、`test_release_readiness_blocks_on_skipped` 的 `consumer` 断言保留、`test_gate_validate_stage.py`、`test_projection.py`）。
- **P1-8 → 已定**：写进 AC7——S7 报告仅用 `SECTION_CODES` 已登记段（I0–I11 中文段名 + `I12`/`I13`/`I14`）；`evaluate_i14` 在 S7 下的 stage 字段断言写进 AC1。
- **P1-9 → 已定**：写进 AC10 / 风险——半截台账的 A15 截断告警在 S7 链路可见（报告 WARN 或 `check_e2e` stderr），至少一条测试锁定。
- **P1-10 → 已定**：写进 D5 / Out of Scope——`docs/adr/**` 零 diff；J1–J7 不并入 S7；`_ACTIVATION` 不搬配置；`docs/architecture/*.md` 改动白名单。
- **P1-11 → 已定**：写进 AC9——空图/退化图不得 all-pass、`releasable=false`；至少一条变异/差分断言证明门非空转。
- **P1-12 → 已定**：写进 AC10——`EVENTS_CORRUPT`/`SNAPSHOT_NOT_FOUND`/`SNAPSHOT_AMBIGUOUS`/文件不存在 四类输入的结构化失败与非零退出。
- **P2-13/14/15 → 采纳为约束**：不引入新持久化格式；`check_e2e` 沿用 `check_*.py` 风格；新文案只引用 P1–P10 与 D 编号。

## 范围

**In Scope**：

1. **S7 激活子集**：`validate_stage("S7", ...)` 与 `activation_subset("S7", ...)` 真评估（I0–I11 全量 + I12 + I13 + I14 S7 复跑行）；I0–I11 的 S7 行取 `_run` 全量 `Report` 真实结果（不复制实现）；G1/G2 的 `activation_subset` S7 行同步改真实评估（去掉 `not_wired` 分支）；`validate_stage` 的 `"S7"` 支持 + `--stage S7`。
2. **信封 `g2_rev` 生产侧强制**（按 D31）：域侧纯校验函数（入参 `(envelope, ops, current_g2_rev|None)`）+ `examples/design-e2e/harness.py::_run_phase` 接线（`parse_ops` 后、`apply_ops` 前）+ 测试（封闭并集键集 / 条件键 / 未知键 / 模型自报剥离 / 无 G2 事件 fail-closed / 错误不回 K3）。
3. **S7 发布门**：新增域侧发布门函数（S7 激活子集 → `release_readiness()` → `{releasable, blockers}`）；`validate_stage("S7")` 挂 `rep.release_gate`；`releasable=false` 阻断；S7 的 `skipped` 记 FAIL / 非零退出；与 `skipped` 三态闭环。
4. **`check_e2e` 发布链接线**：`workflow-transformer/design/check_e2e.py`（graph + `--events` → S7 发布门 → 退出码 0/1/2）。
5. **测试**：每条判据正例 + 反例 + 自检能红（断言具体 section/code/字段），空输入不得平凡全绿；合成台账，不引入新持久化格式；既有测试变更清单显式登记。
6. **遗留清扫**：本 change 触及范围内不得留 TODO / 临时日志 / 被 skip 的测试 / 未替换的 mock；范围外既存登记项只记录不清理。

**Out of Scope**：

- **ADR Status 转换**；builder 实施窗口内 `docs/adr/**` 与 `docs/architecture/*.md` 零改动（D31 文档同步已由 architect 落 `5d064c9`；含 `ADR-design-005` 不存在导致的 J1–J7 不并入 S7）。
- **六类对抗、语义哨兵、`check_e2e` 的其余检查项**（只做发布链接线）。
- **文档投影**（`design-doc-projection`）；**真实模型切片**（已归档）。
- **graph schema / 五份主夹具 / SHA256SUMS** 改动；**`compiler/kernel/**` 改动**；**`_ACTIVATION` 搬进 `gate_config.json`**；新增持久化中间产物。
- **条件 6(b) 的 008 Draft 降级口径放宽**（architect 决策；2026-12-23：008 已 `Accepted`，放宽的实现属 builder 后续）。
- 范围外既存 BL 项（BL-5 / BL-13 / BL-14 / BL-17 / BL-18 等）只记录。

## Why

`design-gate-machine` 已把判定器、快照重建、`skipped` 三态与就绪纯函数落地，但 **S7 终态闸门仍未接线**：`validate_stage` 只认 `G1`/`G2`（`S7` 直接 `ValueError`），`activation_subset` 对 I13/I14 的 S7 行恒为 `not_wired`，I0–I11 行无条件 `pass`；`release_readiness()` 的消费方只停留在字面量登记（`consumer: "design-s7-release-gate"`），没有任何代码消费它；patch 协议 §4 的「含 `relaxes` 的提交批必须带 `g2_rev`」**没有任何实现**；`check_e2e` 全仓不存在。

后果：终态审计（I2 全集 / I7 `relaxes` / I8 复跑 / I13 确认闭环 / I14 复跑）无法执行 ⇒ 「可发布」没有机判判据；`skipped` 只可判不可阻断 ⇒ 未消解 `skipped` 的 run 在发布侧无人拦；`relaxes` 的 G2 代次引用仍不可验证。

## What Changes

1. **`workflow-transformer/design/validate.py`**：`validate_stage` 扩 `"S7"`（CLI `--stage S7`）—— I0–I11 全量（复用 `_run` 的全量分支，**不得**误套 `G2_CLOSED`/`G2_PARTIAL`）+ I12/I13/I14 判定 + 激活子集 + `rep.release_gate`；不传新参数时 G1/G2 的 `rep.items` 不变。
2. **`workflow-transformer/design/gate_predicates.py`**：`activation_subset` 的 S7 行接真实评估（I0–I11 取 report 结果、I12 既有 `evaluate_i12`、I13 `evaluate_i13`、I14 `evaluate_i14` 且 S7 行 stage 标注为 `S7`），去掉 `S7_NOT_WIRED` 占位；缺 events ⇒ `skipped(no_events_ledger)`。
3. **发布门**：新增域侧发布门函数（命名由 design.md 定稿），唯一调用 `release_readiness()`；`validate_stage("S7")` 挂 `rep.release_gate`；`releasable=false` 阻断。
4. **`workflow-transformer/design/check_e2e.py`**（新建）：graph + `--events` → S7 发布门 → 退出码 0/1/2。
5. **信封 `g2_rev` 校验**（按 D31）：域侧纯校验函数（`workflow-transformer/design/`，kernel 零 diff）——封闭并集键集（基础 12 项 ∪ {`g2_rev`}，13 键封顶；未知顶层键拒；`backend` / `prompt_ref` 禁令不变）；`g2_rev` 仅当 `ops` 含 `add_edge` 且 `edge.type == "relaxes"` 时必填（`type(v) is int` 正整数、等于当前有效 G2 代次）；最终信封无 `relaxes` 禁带（模型自报在解析处剥离）；`examples/design-e2e/harness.py::_run_phase` 在 `parse_ops` 后、`apply_ops` 前接线（runner 从台账有效 `gate_decision(gate=G2).rev` 回填；无有效事件 fail-closed 拒批、禁填默认；缺代次/回填失败不回喂 K3，回退去向 = ADR-009 决策三 reopen 序列）。
6. **测试**：S7 正例/反例、空真/退化图、缺台账与坏台账、发布门端到端、`check_e2e` CLI、守卫兼容与回归、变异自检。

## Capabilities

- **C1** S7 终态可**机判**：S7 激活子集输出真实评估（无 `not_wired` 占位、无无条件 pass），覆盖 I0–I11 全量 + I12 + I13 + I14 复跑。
- **C2** 发布**可阻断**：`skipped`/`fail`/`not_wired` 未消解 ⇒ `releasable=false`，发布门与 `check_e2e` 均阻断。
- **C3** `relaxes` 的 G2 代次引用**可验证**（封闭并集条件键 `g2_rev` = `gate_decision(gate=G2).rev`，runner 回填、无有效 G2 事件 fail-closed；仍不声称已防造假）。
- **C4** 无效台账**不判绿**：缺/空 `events.jsonl` ⇒ I13/I14 `skipped(no_events_ledger)` 且 `releasable=false`；坏台账结构化失败、非零退出。

## Impact

- **代码**：`workflow-transformer/design/validate.py`、`workflow-transformer/design/gate_predicates.py`、新建 `workflow-transformer/design/check_e2e.py` + 域侧发布门模块 + 域侧信封校验模块 + `examples/design-e2e/harness.py`（D31 接线点）+ 测试；`compiler/domains/design/` 如有新增只放声明式数据。
- **不改**：`graph.schema.json` 与五份主夹具字节不变；`compiler/fixtures/SHA256SUMS` 7/7 不变；`compiler/domains/**` 无 `.py`；`compiler/kernel/**` 零改动；builder 实施窗口内 `docs/adr/**` 与 `docs/architecture/*.md` 零 diff（D31 文档同步已由 architect 落 `5d064c9`）。
- **风险**：① ~~008 仍是 Draft~~（2026-12-23 已 `Accepted`）⇒ 本 change 实施时条件 6(b) 沿用降级口径（不放宽；放宽属 builder 后续）；② `g2_rev` 声称口径**条件式**（实施完成 + 仅在存在有效 G2 事件的 run 上可声称提交批入口已接线强制；不声称完整生产状态机闭环 / 不声称已防造假；真实通路现状无 G1/G2 ⇒ 退化为恒拒，正例仅合成台账单测可达）；③ S7 依赖台账完整（半截行按既有 A15 截断口径，告警须可见）；④ 发布门对空台账必须判不可发布（不得因 `skipped` 判绿）；⑤ `evaluate_i14` 对长台账重复重建快照的 O(CHOICE × 台账) 现状不改（不引入缓存/新持久化）；⑥ `patch_applied` 不追加 `g2_rev` ⇒ 重放台账不保留该审计值（D31 已知缺口）。
- **基线**：实施基线 = 当前 HEAD（`design-gate-machine` 归档后）；实施影响评估记录在 change 的 `design.md`。

## Acceptance

> **总则**：① 所有反例必须断言**具体 section / code / 字段**（schema 先拦不算闸门逻辑生效）；② 每条新判据须有「正例 + 反例 + 检查器自检能红」，空输入不得平凡全绿；③ 断言对象 = 校验器 / 发布门 / 信封校验输出，不对 ADR 文本做朴素 grep。

- [ ] **AC1 S7 激活子集与真实结果打通**：`validate_stage("S7", path, events=...)` 支持 S7；`activation_subset("S7")` 的 I0–I11 / I12 / I13 / I14 行结果均来自真实评估（无 `not_wired`、无无条件 `pass`）；构造 I2/I7/I8 任一失败的图 ⇒ 对应激活行 `fail` ⇒ `releasable=false`；全绿图 + 完整合成台账 ⇒ 全行 pass 且 `releasable=true`；`--stage S7` CLI 可用；`validate_stage("G1"/"G2")` 的 `rep.items` 不传新参数时不变；`evaluate_i14` 在 S7 行的 stage 标注为 `S7`。
- [ ] **AC2 S7 反例判别力 + I12 归属**：I2 全集（缺 `selected_as` / 缺 `rejected_in` / OPTION 未归属）、I7（`relaxes` 缺失）、I8（`relaxes` 指向 EXT 支撑 REQ）、I13 fail（确认缺失/basis 拒绝/EXT 不符）、I14 S7 复跑（披露集不等 / `covers[]` 不等 / `expected_hash` 不符）逐条阻断，断言具体 section/code；I12 保留在 S7 激活，无架构题（`NO_ARCH_CHOICE`）⇒ `skipped` ⇒ `releasable=false`（无 skipped 白名单）。
- [ ] **AC3 空/缺台账不判绿**：缺 `events`、空台账、`--stage S7` 省略 `--events` 三种输入下 I13/I14 = `skipped(no_events_ledger)`，`releasable=false`，S7 报告含 FAIL 项且 CLI 退出码非零（不得只记 WARN 退出 0）。
- [ ] **AC4 发布门端到端**：发布门函数消费 S7 激活子集经 `release_readiness()` 得 `{releasable, blockers}`，挂在 `rep.release_gate`；`releasable=false` 阻断；**`release_readiness()` 的唯一调用点是该发布门函数**（测试/AST 或导入证明）；`release_readiness()` 的 `consumer: "design-s7-release-gate"` 字面量保留。
- [ ] **AC5 信封 `g2_rev` 生产侧强制（D31）**：域侧纯校验函数（入参 `(envelope, ops, current_g2_rev|None)`，输出 `{code, stage, role, offending_op, reason}`）覆盖——① 键集封闭并集（13 键封顶）：未知顶层键拒、`backend`/`prompt_ref` 仍在禁列；② `ops` 含 `add_edge` 且 `edge.type == "relaxes"` ⇒ `g2_rev` 必填且 `type(v) is int` 正整数、须等于当前有效 G2 代次（`bool`/`0`/负数/字符串/浮点/`None`/非当前代次 各自反例）；③ 最终信封无 `relaxes` 时禁带 `g2_rev`（带即拒）；**模型原始 JSON 自报值由 runner 解析处剥离、不构成违反**；④ runner 从台账有效 `gate_decision(gate=G2)` 事件的 `rev` 回填；**无有效 G2 事件 ⇒ fail-closed 拒批（禁填默认 `1`）**；⑤ 缺代次/回填失败属准入/状态失败，**不产 K3 模型重试项**（仅 `ops` 结构错误走 L1）；回退去向 = ADR-009 决策三 reopen 序列；⑥ `examples/design-e2e/harness.py::_run_phase`（`parse_ops` 后、`apply_ops` 前）调用该校验函数（接线有测试，不只域侧单测）；`compiler/tests/live_e2e_test.py` 的 `parse_ops` 显式登记为 legacy 测试夹具、不计入强制接线点；⑦ 声称口径按 D31 条件式（不声称已防造假 / 不声称完整生产状态机闭环）。
- [ ] **AC6 `check_e2e` 发布链接线**：`workflow-transformer/design/check_e2e.py` 存在并消费 S7 发布门；位置参数 graph、`--events <path>`；退出码 `0`=通过 / `1`=门阻断 / `2`=输入或台账损坏；stdout 逐条打印 blocker 的 invariant/result/code；经 S7 链路含 I0–I11 全量；`releasable=false` ⇒ 1，通过 ⇒ 0。
- [ ] **AC7 守卫兼容 + 既有测试变更清单 + section 稳定**：`compiler/tests/test_single_impl.py` / `test_landing_order.py` / `test_predicate_source.py` 全绿；`validate.py` 新增行不含 `data_ownership`；`compiler/kernel/**` 零 diff；`compiler/domains/**` 无 `.py`；schema 与夹具零 diff；builder 实施窗口内 `docs/adr/**` 与 `docs/architecture/*.md` 零 diff（D31 同步已由 architect 落 `5d064c9`）；S7 报告只用 `SECTION_CODES` 已登记段（含 `I12`/`I13`/`I14`）；既有测试显式变更清单写进 change `design.md`（`test_activation_subset_not_wired_marker` 更新；`test_release_readiness_blocks_on_skipped` 的 consumer 断言保留；`test_gate_validate_stage.py` 未知阶段文案含 S7；`test_projection.py` S4 仍抛）。
- [ ] **AC8 回归**：`compiler/tests` / `workflow-transformer/design/tests` / `workflow-transformer/knowledge/tests` / `plan/tests` / `exec/tests` 全绿（写实测数与 skip 口径）；`sha256sum -c compiler/fixtures/SHA256SUMS` 7/7。
- [ ] **AC9 空真守卫与自检能红**：空 `nodes`/`edges` 的合法 schema 图经 S7 不得 all-pass 且 `releasable=false`；无 `gate_decision` / 无 `relaxes` / 无 `CHOICE` 的退化输入有反例；至少一条变异/差分断言证明发布门非空转（如把 I7 失败图激活行强制改 pass 会被测试捕获）。
- [ ] **AC10 台账错误路径与 A15 告警**：`EVENTS_CORRUPT`（中间行坏 JSON）、`SNAPSHOT_NOT_FOUND`、`SNAPSHOT_AMBIGUOUS`、events 文件不存在 四类输入在 `validate_stage("S7")` 与 `check_e2e` 下给出结构化失败与非零退出（不得 traceback 或跳过）；末行半截按 A15 截断且告警在 S7 报告 WARN 或 `check_e2e` stderr 可见（有测试锁定）。
- [ ] **AC11 遗留清扫**：本 change 范围内无 TODO / 临时日志 / 被 skip 的测试 / 未替换的 mock；范围外既存登记项只记录不清理。
