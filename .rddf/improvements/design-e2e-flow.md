---
name: design-e2e-flow
状态: "✅ **已完成并归档**（2026-12-26 planner 收口：7 个 change 全归档） · 原记录：proposed"
主题: design-e2e
来源: 用户要求「构建 design 维度真正可跑的 E2E，含 LLM 调用」
创建: 2026-12-12
---

# improvement: design-e2e-flow

| 项 | 值 |
|---|---|
| 状态 | 已完成（2026-12-26 planner 收口；7 个 change 全归档） |
| 创建 | 2026-12-12 |
| 来源 | 用户要求「构建 design 维度真正可跑的 E2E，含 LLM 调用」 |
| 架构依据（实施基线 hash） | `docs/adr/ADR-design-001-e2e-flow.md`、`ADR-design-003-projector.md`、`ADR-design-009-g2-gate.md`，均 `APPROVE_WITH_CONDITIONS`；Status：`ADR-design-003` 已 `Accepted`（2026-12-22 转正，commit `b19827a`；审稿 `.rddf/reviews/ADR-design-003-acceptance-review.md`），`ADR-design-001` / `ADR-design-009` 已 `Accepted`（2026-12-26 转正，commit `02714a0`；审稿 `.rddf/reviews/ADR-design-001-acceptance-review.md` / `.rddf/reviews/ADR-design-009-acceptance-review.md`） |
| 机制依据 | `docs/architecture/design-e2e-stage-validation.md`、`design-e2e-patch-protocol.md`、`design-e2e-projections.md` |
| 拆分结论 | **本 improvement 覆盖 7 个 change**（0-前置 + 0/A/B/C/D/E，见 What Changes 表），不合成单一 change |

> **收口（2026-12-26，planner）**：`What Changes` 表全部 change 已归档 —— `design-adr012-data-ownership`（0-前置）、`design-projection-hardening`（A）、`design-adr010-carrier`（0）、`design-e2e-runtime`（B）、`design-gate-machine`（C）、`design-doc-projection`（D）、`design-e2e-vertical-slice`（E）；逐条状态见 `.rddf/roadmap.md` Change 表，验收报告在 `.rddf/reviews/*-verify.md`。**残留项不在本提案**：`BL-5`（三份反例图判别力，ADR-012 D7 判红）、`BL-19`（ADR-002 转 `Accepted` 的 host-session 取证）、~~`BL-20` 剩余（`ADR-design-013` 读侧隔离未立项）~~ ✅ 已闭合（2026-12-27：`ADR-design-013` 读侧隔离两个 change 已实施并归档；ADR 已 `Accepted` `ff00a30`）—— 均登记在 `.rddf/roadmap.md` §backlog。本提案**关闭**，不再作为待实施栈位。

## Why

`workflow-transformer/design/` 只有确定性内核与人工夹具，34 项回归证明的是**内核结构正确性**，不是端到端可用性：没有任何 LLM 调用代码，无法从「一句用户需求」产出架构文档 + ADR。

三份 ADR 已审定并给出可执行契约，但缺实现层。且**真实模型垂直切片是 ADR-001/003/009 转 Accepted 的阻塞项**（oracle 明确判定，非「Accepted 后首关」）——不做切片，架构决策停在纸面。

两条独立的证明不可互冒充：

- 五案例可投影（靠 ADR-010 载体 + 夹具改造）
- 新需求可端到端跑通（靠真实模型切片）

## ADR 依赖矩阵（实施前必读）

| ADR | 决策内容 | 阻塞 change | 阻塞 AC | 未裁决时的降级口径 | 归属 |
|---|---|---|---|---|---|
| 002 执行后端 | OpenCode 会话 vs 直调 API；凭据注入、provider/model 记录、有无工具面 | B、E | A6 | B 用 `FakeExecutor` 跑协议与重放；A6 推迟到 E | **外部（architect）** |
| 004 created_at 规范化 | 格式/时区/精度、是否移出哈希域 | E | A5b | A5b 只比 `graph_hash` 与 `gate_decision` 事件；004 未落地前不比字节 | **已 `Accepted`**（`ADR-design-004`，2026-12-22 转正：UTC 秒精度 + `created_at` 移出哈希域；起草审稿 `.rddf/reviews/ADR-design-004-created-at-normalization.md`；转正审稿 `.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`） |
| 005 handoff 是否 S7 必过 | J1–J7 是否并入 S7 | C、E | A3、A9 | **不并入 S7**（S7 只跑 I0–I11 全量 + P5.2 激活的 I12/I13/I14），J1–J7 保持独立 `check_handoff.py` | **已 `Accepted`**（`ADR-design-005`，2026-12-22 转正；无独立实施 change；起草审稿 `.rddf/reviews/ADR-design-005-handoff-s7-gate.md`；转正审稿 `.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`） |
| 007 落盘命名空间 | 生成物是否落 `docs/adr` 治理序列 | D | A9 | 生成文档落 `<output_root>/<project_key>/<category>/…`（默认 `docs/generated/`），不落治理目录；测试用临时根 | **已 `Accepted`**（`ADR-design-007`，2026-12-22 转正；落地 change `design-doc-projection` 已归档 2026-12-22；起草审稿 `.rddf/reviews/ADR-design-007-doc-output-namespace.md`；转正审稿 `.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`） |
| 008 G1/冲突披露展示面 | G1 展示内容、条件 6 的 (b) 列表结构 | C、D | A4、A11 | 按 ADR-001 D1 默认（G1 不展示推荐）；⚠️ **2026-12-23 更新：条件 6(b) 已按 ADR-008 正式口径落地**（`disclosed[]` 四元组与**事件快照图**上的 `E_disclose` 期望集相等 ⇒ `G2_COND6_B`；commit `1a00271`），**不再是**「只验 `CHOICE.info_snapshot_hash` 非空且等于记录的 `snapshot_hash`」的降级形态 | **已 `Accepted`**（2026-12-23 转正，commit `831a99a`；审稿 `.rddf/reviews/ADR-design-008-acceptance-review.md`；权威口径 = `docs/architecture/design-e2e-predicates.md` P1/P3；**Verification 已同步**（勾选 8/13，未勾 AC2 / AC6 / AC7 / AC8 / AC12；逐条证据 `.rddf/reviews/ADR-design-008-verification-sync.md`）；⚠️ **残留**：真实台账轨迹（`events.jsonl`）仍缺、B2-重指 / `snapshot_reanchored` 仍缺生产编排接线） |
| **011 目录边界** | E2E 运行时落 `compiler/`；域实现留 `workflow-transformer/` 并按 ADR-003 修正；沙箱运行；`compiler/runs/<run_id>/` 自包含 | A、B、C、D、E | A2、A5b、A13、A16、A22、**A23** | **已 `Accepted`**（2026-12-13）：§6 十项全部完成 + 审稿闭合（oracle 第 3 轮 / critic 第 4 轮 / 复审 `mergeable: yes`）⇒ **change A 的门禁已解** | **外部（architect）→ 已签批** |
| **010 机判载体** | 候选绑定表示、架构推荐载体、`relaxes` 引用字段、条件 4/6 优先级的图上表示 | **A（仅 P3 成功分支）、0** | A2 的 Positive 转绿、A9 | A 只实现「缺载体 ⇒ 整次投影中止 + `MISSING_ARCH_RECOMMENDATION`」；**不改夹具、不自行选表示** | **外部 → change 0**（已起草，`docs/adr/ADR-design-010-selection-carrier.md`，Status `Draft`） |
| **012 数据归属载体** | `OPTION.data_ownership` 字段（第三维载体）+ G2 条件 1 升三维（真源 P9） | **0-前置**（新增 change `design-adr012-data-ownership`）、C | C 阶段条件 1 的第三维反例 | G2 条件 1 维持两维（数据归属差异若未体现在两维 ⇒ 条件 1 不通过 ⇒ 合法候选被误杀）；**已知收窄，非 bug** | **外部，已落地**（`docs/adr/ADR-design-012-data-ownership.md`，Status `Accepted`（2026-12-28 转正 `b246b9a`）；change `design-adr012-data-ownership` **已实施**，commit `66befd0`） |

**红线（2026-12-13 修订）**：本 improvement 及其所有 change **不修改**五份 `graph.json` 与 `graph.schema.json`，**唯一例外**是 change **`design-adr012-data-ownership`**——它经 `ADR-design-012`（偏离 **D23**）授权，对 `graph.schema.json` 的 OPTION 分支做**一次** schema 增量（新增必填的 `data_ownership`）并同步补齐**全部 8 份图的 24 个 OPTION 节点**（5 份主夹具 15 个 + **3 份反例图 9 个**）。**夹具改造**由两个 change 承担：change `design-adr012-data-ownership`（补 `data_ownership`，**已实施**）与 change `design-adr010-carrier`（补架构选型 CHOICE + `assesses.note`）；**其余 change 一律零夹具、零 schema 改动**。⚠️ **落地顺序**（来源 `ADR-012` §5 + `ADR-003` AC3/AC7/AC7′，完整表见 `.rddf/roadmap.md`）：`design-adr012-data-ownership` → `design-projection-hardening` → `design-adr010-carrier` → **artifact 重投影迁移提交**（五案例 × 11 份 artifacts **+ 5 份 `handoff.json`** = **60 份**；判据以 `git ls-files` 的 glob 全集为准）。⚠️ 重投影**只能在 change 0 之后**：`ADR-003` AC3 规定「推荐源缺失 ⇒ 整次中止、零 artifact 写出」，而 change A 执行时夹具里还没有载体 ⇒ 该处重投影会写出 **0 份**（提交是空的）。⚠️ **`handoff.json` 的归属**按 `ADR-design-011` **AC8 第 6 条**并入该独立提交（**不得**并入 change 0 / change A）⇒ 与 `ADR-012` §5 的「55 份」表述的差异由该优先级声明裁定（同步项挂 roadmap **BL-7**）。原红线（绝对禁改 schema / 夹具）见 `ADR-011` §6 与本 improvement 的历史版本。

## What Changes（按 change 而非里程碑）

| 顺序 | change | 范围 | 进入条件 |
|---|---|---|---|
| **0-前置** | `design-adr012-data-ownership` | ADR-012 落地：`OPTION` 增必填 `data_ownership`（schema 增量）+ **8 份图 / 24 个 OPTION** 补该字段 + **首次建立** `compiler/fixtures/SHA256SUMS` + 同批重算 2 份 plan 夹具的 `design_hash` | **已实施**（commit `66befd0`；D7 判红 = 三份反例图自始 schema 拦截的既存缺陷 ⇒ 已由 `design-e2e-counterexample-graphs` 闭合（2026-12-26 归档，实现 `4c75b80`，verify 6/6 AC pass）） |
| 0 | `design-adr010-carrier` | ADR-010 落地：内核物化架构选型 CHOICE + 五案例夹具补该 CHOICE 与 `assesses.note` + 同批重算 2 份 plan 夹具的 `design_hash` | **已归档**（2026-12-15）；原口径：architect 010 已 `Accepted`（2026-12-14）；**必须在 `design-projection-hardening` 之后**（ADR-003 AC7：投影器 fail-closed 先落地时，夹具必须还没有载体） |
| A | `design-projection-hardening` | `validate.py` 按不变量拆分；P1/P2/P3/P5 fail-closed；强制时钟；`project_stage`/`project_diagnose` + 能力矩阵 + `stage_view`；`check_artifacts` 拆两条判定 | **已归档**（2026-12-15）；原进入条件「待 `ADR-011` 转 `Accepted`」已满足（`ADR-011` 2026-12-13 转 `Accepted`） |
| B | `design-e2e-runtime` | 确定性 runner、`RoleExecutor` 适配器（先用 Fake）、`RolePatchEnvelope`、`apply_patch` 字段级鉴权、`events.jsonl` 台账与重放 | A；真后端待 002 |
| C | `design-gate-machine` | G1/G2 状态机与快照、逐子句激活判定、七条 G2 条件、有界回退、`BLOCKED` 终态、stale 计算与清零 | A、B |
| D | `design-doc-projection` | 架构文档与 ADR Markdown 投影、漂移检测、输出根可配置、编号分配 | A；**ADR-design-007 已 `Accepted`**（2026-12-22 转正；落点 `docs/generated/<project_key>/<category>/…`）；本 change **已归档**（2026-12-22） |
| E | `design-e2e-vertical-slice` | 真实模型切片、`check_e2e`、六类对抗场景、成本上限、Accepted 申请包 | 0、A–D、008（或降级口径） |

**关键设计裁决（消除歧义）**

1. **阶段视图不是流水线必经步骤**：runner 默认只在被显式请求时落 `project_stage()`。因此 ADR-010 是 **A2「Positive 转绿」与 A9 的硬前置**，但**不是** change B（协议/台账/重放）与 C（状态机）的硬前置——否则 010 未决会卡住整条实现线。
2. **A 不宣称五案例全绿**：A 完成后 `Positive` 的 5 个 subTest 各自必须命中 `MISSING_ARCH_RECOMMENDATION`，且 `artifacts/` 无新增。
3. **计数口径统一**（引 ADR-003 定义）：`Negative 22 + Contract 8 + LedgerGuards 2 = 32 项非 Positive`；`Positive` 含 2 个测试方法（其一是 5 case × 4 脚本的 subTest）。全文不再用「29 项」。

## Acceptance

### A 阶段（投影加固）

- **A2** 32 项非 `Positive` 全绿；`Positive.test_all_cases_pipeline` 的 5 个 subTest **唯一**失败原因是 DecisionMatrix 投影返回结构化错误码 `MISSING_ARCH_RECOMMENDATION`（断言错误对象字段，不看 returncode）。
- **A13 失败原子性与通道边界**：投影失败时目标 `artifacts/` 目录**零写入**（内容与 mtime 均不变）；`stage_view` 标记出现于发布检查即拒绝；`project_diagnose` 输出不出现在 `artifacts/`、**通不过** `decision-matrix.schema.json`，且**时钟缺失时同样失败**（诊断不得成为绕过口）。
- **A16 不变量守卫**：`graph.schema.json` 字节不变；五份 `graph.json` 字节不变；34 项测试**名称集合**不变（防「删两个补两个同名」）。**作用域澄清（2026-12-13）**：本 AC 约束 **change `design-projection-hardening` 自己的 diff**；该 change 按落地顺序排在 `design-adr012-data-ownership` **之后**（schema 增量先落）⇒ 其执行时的字节基线**已是**改后的 schema 与夹具，「字节不变」指**本 change 不得再改**；且它**自身必须早于** `design-adr010-carrier`（ADR-003 AC7/AC7′ 的状态翻转）。**计数澄清（metis 指出）**：「34 项」= `Negative 22 + Contract 8 + LedgerGuards 2` + `Positive` 的 **2 个**方法（`test_all_cases_validate_clean` 与 `test_all_cases_pipeline`）；「名称集合不变」应读作「既有 34 项名称作为**子集**保留，**新增测试另计**」——否则任何新增测试的 change 都会让该 AC 无法按字面成立。另：change `design-adr012-data-ownership` 的 schema 增量**必须**与全部图的补齐**同批提交**（否则 schema 与图不一致 ⇒ 34 项回归红）。

### B 阶段（运行层）

- **A5a 时钟契约**：同注入串 ⇒ 同字节；未注入且无 `run_clock` 记录 ⇒ 失败。
- **A5b 录像重放**：重放进程**只允许读** `events.jsonl` 与 `raw/*`（测试须在移走终态 `graph.json` 的目录里跑），重建最终图与门决策；比较对象为 `graph_hash` 与 `gate_decision` 事件序列，**不比较字节**（ADR-design-004 已裁决；落地前仍不比字节）。
- **A15 台账完整性**：`run_clock` 恰一条；每条 patch 的 `graph_hash_before/after` 可成链；`kernel_writes` 含 `chosen/status` 实际值；`raw_ref` 可解析；**末行半截 JSON 必须「截断到最后完整行 + 告警/失败」**，不得静默跳过。
- **A18 幂等语义**：以 `ops` 内容寻址判幂等（非 `run_id`）；`base_graph_hash` 过期 ⇒ 要求重取上下文，且**重试有上限**，超限转 `BLOCKED`。

### C 阶段（闸门状态机）

- **A3 G2 正例与反例**：最小完整合法 G2 图通过，且按 ADR-009 stale 定义 OPTION 集合非 stale（反恒红实验）；「无 DRIVER」「缺 assesses」「重复冲突 assesses」「空白 note」「空白 disposition」「chosen 未命中 option_id」逐条阻断。**条件 1 的三维反例（依赖 change `design-adr012-data-ownership` 已落地）**：两维全同而第三维不同 ⇒ 条件 1 **通过**（差异成立）；三维全同 ⇒ 条件 1 **不通过**（阻断）。断言对象 = **校验器输出**，不是 ADR 文本。
- **A4 条件 6 四联反例**：`(a)(b)(c)(d)` 中任一缺失必须阻断，共四条反例（`silent_default`、`self_approved` 削弱 hard、EXT 支撑 REQ、无披露列表）。**(b) 按 008 降级口径实现**。
- **A11 G1 八条逐条反例**：VOICE span 伪造、NEED 缺字段、REQ 无可验证 acceptance、低置信 NEED、ASSUME 无依据、`deadline_stage=GATE1` 的 CHOICE 仍 pending、REQ>30、存在 stale —— 每条断言「状态不前进」。
- **A12 空真守卫**：空 `raw_requirement`、0 NEED、0 DRIVER、0 OPTION、缺 `deadline_stage`、CHOICE 不属任何 GATE ⇒ 必须阻断，不得因空真而全绿。
- **A14 终态 BLOCKED**：「两次驳回」「连续两次无确认」「全候选 violated」三条路径各自落 `BLOCKED`，落盘位置与事件序列可复现。
- **A19 确认作废范围**：多 CHOICE 图 reopen 时，作废范围 = **受影响 CHOICE 集合**（非全量），并断言「未受影响 CHOICE 的确认仍有效」——否则用户被要求反复确认未变之事，状态机不收敛。
- **A20 stale 生命周期**：必须有一条端到端轨迹「reopen ⇒ 旧 OPTION 进 stale ⇒ 重算 stale 集全体 ⇒ 清零」；**no-op 重算必须写 `stale_cleared`**（不得靠产生同值 `set_field` 掩盖）；`tensions/conflicts_with/supersedes` 不参与传播，`refines/serves/derives/assesses` 的方向成文为单值表。

### D 阶段（文档投影）

- **A9 交付物**：架构文档 + ADR Markdown + 双台账，`graph_hash` 与源图一致；手改文档一个字符 ⇒ 漂移检查退出非 0。**`Proposed` 不计入交付**（只有 `status != Proposed` 且过 G2 者算）。
- **A17 输出根与编号**（按 `ADR-design-007` 裁决）：默认 `output_root=docs/generated/`，配置入口形态由 design.md 定稿，测试一律写临时根；编号 = 图内 `ADR.id` 三位数字（`ADR-<category>-<nnn>.md`，不重编号）；同编号不同身份 ⇒ `OUTPUT_CONFLICT` fail-closed（拒绝覆盖）；交付集 = `status != proposed` 且过 G2（A9）；写前最终解析路径预检（不落 `docs/adr` / `docs/architecture` / `workflow-transformer`）。

### E 阶段（垂直切片）

- **A1 真实性**：只注入 `raw_requirement` 字符串到空运行目录；**不得**读取人工答案图；`compiler/runs/<run_id>/raw/*.txt` 存在且非空、`provider/model` 非 `fake`、`prompt_hash`/`context_hash` 可从台账复算；**provider 不可用时 fail，不得 skip 算绿**。
- **A6 隔离边界**：canary 放入 recommendation、其他 Architect 输出、原始图，断言请求体/工具事件/最终输出均未越权；**必须并行独立调用**（串行会让隔离断言失去意义）；加**正向对照**——把 canary 放进 allowlist 字段，断言检测器**能报出来**；canary 扫描结果写入 `context_rendered` 事件（否则只是人看日志）。
- **A7 语义接缝**：按 `design-e2e-projections.md` §6 消费者矩阵**逐行**验收（falsifier / claims.note / serves.how / assesses.note / recommendation / measurement），不写「逐跳到达」这种不可判定表述。
- **A8 六类对抗**：截断流、重复/过期 patch、跨 Architect canary、删除 assesses、空泛判据与无依据 claim、falsifier/serves.how 接缝丢失 ⇒ 全部**阻断发布**。
- **A10 Accepted 申请包**：交付「证据索引 + 每条 AC 一条可执行复现命令，且全部可执行成功」；**Status 变更由 architect 执行**，本 improvement 的判据是申请包完整，不是「ADR 已 Accepted」。
- **A21 成本上限**：单次 slice 记录并断言模型调用次数与 token 上限（超上限即失败），并按 `prompt_hash` 复用 raw 缓存。⚠️ **口径澄清（ADR-002 §4.1，2026-12-15，planner 行）**：「模型调用次数」**计 session，不计 turn** —— ADR-002 把准入粒度收紧为「每次角色调用一次 fresh session」⇒ 计数单位 = **session 数**；同一 session 内的多个 turn 只算 1 次；**重试是新 call ⇒ 新 session ⇒ 计入**。
- **A22 基线冻结**：实施基线 = `ADR-design-001` / `003` / `009` 的文件 hash；**`ADR-design-011` / `008` / `010` / `012` 在各自 `Accepted` 之后才计入基线集合**（未生效决策不得充当实施依据）。任一基线 ADR 变更 ⇒ 必须产生「实现影响评估」条目并写入台账，否则 E 阶段验收失败。**本轮已发生基线 ADR 变更**（ADR-001/003/009 因「抽共享谓词真源 + D23 + 条件 1 升三维」被修订）⇒ E 阶段台账**必须**为这些修订各产生一条「实现影响评估」条目。
- **A23 落点边界（ADR-design-011）**：`compiler/` 内**不得存在第二份投影或不变量实现**；`compiler/domains/**` 下不得有任何 `.py`；可执行的 P1–P5 与 I0–I11 判定只在 `workflow-transformer/design/`。由 `compiler/tests/test_single_impl.py` 的 AST 断言验证。

## Capabilities

| capability | 说明 |
|---|---|
| `e2e-kernel-seam`（**维度无关**） | runner、patch 信封与鉴权执行器、事件台账与重放、GATE 状态机骨架、结构化错误码信封。**为后续 plan/exec 泛化预留 seam，禁止埋在 `design/` 内部复制三份** |
| `design-domain-config`（**design 专属，声明式数据**） | 不变量激活表、可见范围 allowlist、**投影能力矩阵**、门禁阈值与清单、哨兵约定、受保护根字段清单。**只放数据不放判定**（ADR-011 §1） |
| `design-projection-hardening` | design 维度的 fail-closed 投影与阶段视图 |
| `design-stage-validation` | 逐子句激活与 GATE 条件 |
| `design-doc-artifacts` | 架构文档 / ADR Markdown 投影 |
| `design-e2e-verification` | check_e2e、反例集、垂直切片证据 |

## Impact

- **代码**：`workflow-transformer/design/`（validate/project/check_artifacts 的**缺陷修正**，按 ADR-003）+ 新增 `compiler/kernel/`（维度无关运行时）+ `compiler/domains/design/`（声明式配置）+ `compiler/tests/`。**禁止**在 `compiler/` 另写投影或不变量实现；**禁止**在 `workflow-transformer/` 新增 E2E 运行时代码、新 fixture 目录或 run 产物（ADR-011 D17）
- **夹具**：**除下列两个 change 外，本 improvement 不修改任何 `graph.json` / `graph.schema.json`**：change `design-adr012-data-ownership`（`OPTION.data_ownership` schema 增量 + **8 份图 / 24 个 OPTION** 补齐，**已实施**）与 change `design-adr010-carrier`（架构选型 CHOICE + `assesses.note` + 同批重算 2 份 plan 夹具的 `design_hash`）。**落地顺序**：前者**必须在前**。其余 change（`design-projection-hardening` / `design-e2e-runtime` / `design-gate-machine` / `design-doc-projection` / `design-e2e-vertical-slice`）**一律零夹具、零 schema 改动**
- **回归**：34 项测试名集合不变；A 完成后 32 绿 + 1 方法预期阻塞红（错误码匹配）
- **产物落点**：E2E 产物一律写 `compiler/runs/<run_id>/`（自包含、gitignore）；不污染 `docs/adr`、`docs/architecture`、`workflow-transformer/design/<case>/`。参考树回归在临时沙箱运行（工作树快照 + `PYTHONDONTWRITEBYTECODE=1`），禁止自动化 `git checkout`/`git clean`（ADR-011 §4）
- **已知副作用**：**夹具改动** ⇒ 已提交的 `artifacts/**`（五案例 × 11 份 = 55 份）与 `handoff.json` 与源图脱节 ⇒ 需**重投影**；**重投影只能在载体落地后执行**（`ADR-003` AC3：推荐源缺失 ⇒ 整次中止、零 artifact 写出 ⇒ change A 处重投影写不出产物）⇒ 重投影归**载体落地之后的独立提交**，不与逻辑改动混提（⚠️ 其在 `ADR-011` AC8 下的归属见 roadmap **BL-4**）
- **不影响**：plan / exec 两层不在本 improvement 范围
- **流程路径**：**本路径未启用 `rdd-planner` skill**——缺 `.rddf/state/.arch-handoff.json`（架构工作以手写 ADR 完成，未走 `rdd-arch`），且规则禁止手写 handoff 伪造前置。立项走 planner 内置流程；后续实施若要进 `rdd-builder` P0，需先补 arch 阶段产物或明确走 `rdd-quick` 旁路（由用户裁决）

## metis 结论（第 1 轮，额度已用尽）

判定：**不通过原方案，已按 P0/P1 修改后再立项**。

| 类别 | metis 指出的问题 | 本稿处置 |
|---|---|---|
| **P0-1 冲突（最严重）** | Impact 写「M0 落地后需为五份 `graph.json` 补载体」，**直接违反 ADR-003 §2 实施红线**；且使 A2「Positive 转绿」被划入本 change，与「本 change 不改夹具」互斥 | 已改为：本 improvement 及全部 change **不改夹具**；夹具改造唯一由 change `0`（`design-adr010-carrier`）承担，本 change 只消费其结果 |
| P0-1 依赖矩阵缺失 | 未收敛哪些 ADR 必须在实施前关闭，且 008 未起草、005/007 影响未写 | 新增「ADR 依赖矩阵」，六行含降级口径与归属 |
| P0-3 阶段视图是否必经未定义 | 决定 010 是否阻塞 M2 | 已裁决：**非必经**，仅显式请求时落；010 只阻塞 A2 转绿与 A9 |
| P0-4 A5 自相矛盾 | 「不含规范化盲区」的括注既像排除项又像待办 | 拆为 A5a（时钟契约）与 A5b（重放比 hash 不比字节） |
| P0-5 计数口径混用 | Why/A2/Impact 混用 34/29 | 统一为 32 = 22+8+2，并注明 Positive 含 5 subTest |
| P1 验收缺失 | 缺 M0 完成判据、G1 八条反例、回退终止判据、失败粒度、台账完整性、空真守卫、夹具/schema 守卫、输出根与编号 | 新增 A11–A22 |
| AI slop | FakeExecutor 冒充真模型、canary 自证、台账不用于重放、AC 复制成测试名、stale 恒真、诊断抄一份 project、文档投影手填 hash | 已写入 A1/A6/A13/A20/A5b 的判别力要求（正向对照、只读台账、必须通不过 schema、改图字段则 hash 变） |
| 隐藏意图 | 要可演示（一条命令跑通）、离线可复现、plan/exec 可复用 seam、成本可控、Draft ADR 基线冻结 | 新增 `e2e-kernel-seam` + `design-domain-config` capability、A21 成本上限、A22 基线冻结；D 阶段要求一条命令入口 |
| 边界情况 | 全候选 violated、多 CHOICE 确认作废范围、no-op 重算、双向边、时钟×诊断、截断/重复 patch、并发 Architect、测试污染工作区 | 已入 A14/A19/A20/A13/A18/A6/产物落点段 |
| 拆分建议 | 反对 M1–M5 合成单一 change（A2 被 010 长期绑架、红灯不可归因、diff 无法 review） | 采纳，拆为 0/A/B/C/D/E 六个 change 并给进入条件 |

**metis 工具限制声明**：其 shell 调用被拒，`upstream1(CHOICE)=∅` 与落点枚举未经代码二次复核。
**已由 planner 复核**：读 `validate.py:40-68` 的 `ETYPE` 确认——27 类边中**无任何边以 CHOICE 为 `to` 端点**（`constrains` 是 CHOICE→DRIVER，`selects` 不存在），故 ADR-009「CHOICE 不参与 stale」成立。

## metis 结论（change `design-adr012-data-ownership` 立项，第 1 轮）

> 场景驱动的 gap 分析（**不占**上节那 1 轮的额度），对象 = 012 的**落地 change**（schema 增量 + 补齐全部图 + 建立字节守卫基线）。

判定：**不通过原方案，已按 P0/P1 修改后再立项**。

| 类别 | metis 指出的问题 | 本 change 的处置 |
|---|---|---|
| **P0-1 范围算错（最严重）** | 「五份夹具的每一个 OPTION」实为 **8 份图 / 24 个 OPTION**——三份反例图（`sample/graph-broken.json` / `sample/graph-pregate.json` / `case/graph-nodegate.json`）各 3 个。schema 校验作用于**全部**图 ⇒ 只补 15 个 ⇒ 三份反例图**先在 schema 层被拦** ⇒ `run_regression.sh` 只看退出码 ⇒ 旧的 I5 / 门禁演示断言**假绿** | 提案范围改为 **8 份图 / 24 个 OPTION**，并新增 **D7**（反例图仍有判别力：断言具体 FAIL 段，不只看退出码） |
| **P0-2 「重算」无基线** | `compiler/` 此前**不存在**（`git ls-files compiler` 为空）⇒ 清单是**首次建立**，不是「重算」；「相对父提交只改 6 行」这条判据没有基线可对照 | ADR-012 §5 与提案改为「**首次建立**」；**D6** 的基线改为「路径集合 + `git cat-file blob` 复算」，并**不**要求与旧清单逐条比对 |
| **P0-3 负向 schema 判据不足** | 只断言顶层 `oneOf` 的 `"is not valid under any of the given schemas"` **不算数**（任何无关 schema 错误都会命中）⇒ 必须**直接对 OPTION 子 schema** 校验并断言 `validator` / `validator_value` | **D2** 明确三条负向用例（删键 ⇒ `required`；`[]` ⇒ `minItems`；`[""]` ⇒ `minLength`） |
| **P0-4 值质量与「维度是死的」** | 15 处全写 `["无"]` 也能全绿；15 处全写同一数组也能全绿 | **D3**（24 节点全覆盖 + 占位黑名单 + `strip()` 非空 + 长度 ≥ 6）+ **D4**（`case4` 的 `O-001 ≠ O-002`；每份主夹具至少两个集合不同） |
| **P0-5 附带改动与归属不清** | 手改夹具时顺带重排/重格式化会被 `SHA256SUMS` 祝福；`handoff.json` 的重导出**无 owner** | **D5**（语义差分：从新图删掉 `data_ownership` 后与父提交图解析结果相等；冻结提交路径集）；`handoff.json` 的重导出**已定 owner**（`ADR-design-011` **AC8 第 6 条**：归「载体落地后的独立关闭提交」，**不得**并入 change 0 / change A）⇒ 与本 row 原先的「owner = change 0 或 change A」相反，以 AC8 为准 |
| **P0-6 条件 1 行为被「schema 有字段」冒充** | 本 change 无条件 1 实现，实施方容易写成「schema 有了 ⇒ 条件 1 生效了」 | 提案首段与 **D10** 明确「本 change 只交付载体」，`ADR-012` 的 AC5 / AC7 **保持未勾选**；A3 增补顺序/重复/大小写三条边界 |
| **P1-1 ADR-012 措辞收紧** | 「非空」口径未写死；「不引入新的可机判不变量」按字面成立、按意图不成立；「不新增权限条目」漏了字段级 allowlist | ADR-012 §2 规格改为 `items.minLength:1` + 值质量行（空白 / 占位黑名单 / 规范格式）；AC6 与 §7 改为「**不新增 I 编号**，但新增一条 **schema 结构约束**」；字段级 allowlist 登记为**下游义务** |
| **P1-2 「集合相等」未写死** | 顺序 / 重复 / 大小写 / 空白是否归一？三种实现（`set()` / `list==` / `casefold+strip`）都自称「集合相等」 | **P9** 的判定口径行补写死：**顺序与重复不影响相等；不做大小写归一、不做空白归一**；A3 增补三条边界用例 |
| **P1-3 `mk.py` 的构造器** | `mk.py` 的 `OPT()` 仍只产 7 个字段 ⇒ 改完后用它构造的图会 schema 红 | 记为 builder 的实现义务（提案 **What Changes** 已含「新增测试」；具体修 `mk.py` 归 builder 的 change 0 / A 范围，**不**在本 change 的代码范围内 ⇒ 已列入 D5 的「不含 `project.py`/`validate.py`」之外的**待修清单**，由 builder 在实现时确认） |
| **P1-4 文档提交边界** | 本轮有大量未提交的 architect 文档 ⇒ 混入代码提交会让 D5 的路径集不成立 | architect 文档**单独一次提交**先落（AC3 / AC4 对文档提交核验）⇒ 代码提交只含 schema / 图 / 清单 / 测试 |
| **P1-5 A16 计数措辞** | 「34 项名称集合不变」在有新增测试时无法按字面成立 | A16 补「计数澄清」：34 = `Negative 22 + Contract 8 + LedgerGuards 2` + `Positive` 的 **2 个**方法；「名称集合不变」= 既有 34 项作为**子集**保留，新增测试另计 |
| **P2** | `run_regression.sh` 的「26 项」文案陈旧；是否 bump 夹具 `schema_version` | 两者**不阻塞**本 change：前者是既有文案漂移（属参考树遗留，不在本 improvement 范围）；后者本仓库**无 `schema_version` 兼容机制**，故**不 bump**（已在提案记录该事实） |
| **未实跑** | metis 未跑任何测试或构建（职责边界） | 全部验收由 builder/verifier 实跑 |

**残留未决（交回 builder / 用户）**：`handoff.json` 的重导出**已定 owner**（`ADR-design-011` AC8 第 6 条 ⇒ 随**独立关闭提交**一并处理，与 artifacts 同一次）；`mk.py` 的 `OPT()` 修在哪一个 change；`apply_patch` 字段级 allowlist 加入 `data_ownership` 的落点（见 ADR-012 §已知限制）。

**残留未决（交回 architect / 用户）**：**002** 已起草（`Proposed`）；**004 / 005 / 007** 已 `Accepted`（2026-12-22 转正；起草 oracle → critic 零 BLOCKER；转正审稿 `.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`）：004 = UTC 秒精度 + `created_at` 移出哈希域（落地 change 仍 backlog: design-e2e-flow 未立项）；005 = J1–J7 **不并入 S7**（无独立实施 change）；007 = 生成文档落 `docs/generated/<project_key>/<category>/…`（`design-doc-projection` 已归档 2026-12-22；详见各 ADR 与 `.rddf/reviews/ADR-design-{004,005,007}-*.md`）。**008**（闸门披露，2026-12-23 转正）、**010**（选择载体，2026-12-14 签批）、**003**（投影器，2026-12-22 转正）均 **已 `Accepted`**（003 / 008 转正审稿 `.rddf/reviews/ADR-design-003-acceptance-review.md` / `.rddf/reviews/ADR-design-008-acceptance-review.md`；commit `b19827a` / `831a99a`）；**011**（目录边界）**已 `Accepted`**（2026-12-13）；**012**（数据归属载体）**已 `Accepted`**（2026-12-28 转正 `b246b9a`；审稿 `.rddf/reviews/ADR-design-012-acceptance-review.md`）且其 change **已实施**（D7 已由 `design-e2e-counterexample-graphs` 闭合）；**002** 仍 `Proposed`（2026-12-23 profile 修订：审稿 `.rddf/reviews/ADR-design-002-plugin-profile-revision.md`）。⚠️ **008 / 010 在各自 `Accepted` 前不计入** A22 的实施基线集合，其条款只能按本 improvement 的降级口径引用。**（2026-12-23 更新：008 与 010 均 已 `Accepted` ⇒ 均已计入 A22 实施基线集合）**⚠️ **2026-12-23 续更：008 条件 6(b) 已按正式口径落地**（`1a00271`），且其转正清单的未落实现已由 6 个 builder 提交落地（`f30ef4f` / `5f9be37` / `1a00271` / `fb66a2d` / `1e51faa` / `fee894c`）⇒ **Verification 勾选 8/13**（`.rddf/reviews/ADR-design-008-verification-sync.md`）；⚠️ 残留 = 真实台账轨迹 + B2 生产编排接线⚠️ **ADR-design-004 决策 7 对 `ADR-design-011` AC8 第 2/6 条的修订已获用户批准（2026-12-22）并落盘 `3d91d15`**（审稿 `.rddf/reviews/ADR-design-011-ac8-revision-review.md`）。
⚠️ **011 已 `Accepted`** ⇒ 按 A22，它**自此计入**实施基线集合（`ADR-design-001` / `003` / `009` / **`011`**）；其 AC8 与 `ADR-012` 的三处文本差异由 **BL-7** 挂账（以 AC8 为准）。
⚠️ **三份反例图的判别力为零**（roadmap **BL-5**）：自始 schema 拦截 ⇒ 不变量从未执行 ⇒ `run_regression.sh` 第三节的退出码断言**自始假绿** ⇒ `ADR-012` 的 **D7 判红**；修复须由**独立 change** 承担（先定「指定缺陷码清单」，再基于当前主夹具**重建**三图）。
