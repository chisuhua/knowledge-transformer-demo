# improvement: design-e2e-flow

| 项 | 值 |
|---|---|
| 状态 | proposed |
| 创建 | 2026-12-12 |
| 来源 | 用户要求「构建 design 维度真正可跑的 E2E，含 LLM 调用」 |
| 架构依据（实施基线 hash） | `docs/adr/ADR-design-001-e2e-flow.md`、`ADR-design-003-projector.md`、`ADR-design-009-g2-gate.md`，均 `APPROVE_WITH_CONDITIONS` / Status `Draft` |
| 机制依据 | `docs/architecture/design-e2e-stage-validation.md`、`design-e2e-patch-protocol.md`、`design-e2e-projections.md` |
| 拆分结论 | **本 improvement 覆盖 6 个 change**（见「Change 拆分」节），不合成单一 change |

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
| 004 created_at 规范化 | 格式/时区/精度、是否移出哈希域 | E | A5b | A5b 只比 `graph_hash` 与 `gate_decision` 事件，**不比字节** | **外部** |
| 005 handoff 是否 S7 必过 | J1–J7 是否并入 S7 | C、E | A3、A9 | 默认不并入（S7 只跑 I0–I11），J1–J7 作为可选检查 | **外部** |
| 007 落盘命名空间 | 生成物是否落 `docs/adr` 治理序列 | D | A9 | 运行产物一律落 `compiler/runs/<run_id>/`；生成 ADR/架构文档的落点待 007，测试用临时根 | **外部** |
| 008 G1/冲突披露展示面 | G1 展示内容、条件 6 的 (b) 列表结构 | C、D | A4、A11 | 按 ADR-001 D1 默认（G1 不展示推荐）；**(b) 降级为只验 `CHOICE.info_snapshot_hash` 非空且等于记录的 `snapshot_hash`** | **外部，尚未起草** |
| **011 目录边界** | E2E 运行时落 `compiler/`；域实现留 `workflow-transformer/` 并按 ADR-003 修正；沙箱运行；`compiler/runs/<run_id>/` 自包含 | A、B、C、D、E | A2、A5b、A13、A16、A22、**A23** | 已裁决但 Status 仍 `Draft`：按 011 §6，其转 Accepted 的前置含本清单 ⇒ 生效前 change A 一律 `blocked` | **外部（architect，已出审查结论）** |
| **010 机判载体** | 候选绑定表示、架构推荐载体、`relaxes` 引用字段、条件 4/6 优先级的图上表示、数据归属维度 | **A（仅 P3 成功分支）、0** | A2 的 Positive 转绿、A9 | A 只实现「缺载体 ⇒ 整次投影中止 + `MISSING_ARCH_RECOMMENDATION`」；**不改夹具、不自行选表示** | **外部 → change 0** |

**红线（继承 ADR-003 §2）**：本 improvement 及其所有 change **均不修改五份 `graph.json` 与 `graph.schema.json`**。夹具改造唯一由 change `design-adr010-carrier` 承担。

## What Changes（按 change 而非里程碑）

| 顺序 | change | 范围 | 进入条件 |
|---|---|---|---|
| 0 | `design-adr010-carrier` | ADR-010 落地：定义载体 + 五案例夹具补载体与 `assesses.note` | architect 裁决 010 |
| A | `design-projection-hardening` | `validate.py` 按不变量拆分；P1/P2/P3/P5 fail-closed；强制时钟；`project_stage`/`project_diagnose` + 能力矩阵 + `stage_view`；`check_artifacts` 拆两条判定 | **无外部前置**（P3 只需「失败」分支） |
| B | `design-e2e-runtime` | 确定性 runner、`RoleExecutor` 适配器（先用 Fake）、`RolePatchEnvelope`、`apply_patch` 字段级鉴权、`events.jsonl` 台账与重放 | A；真后端待 002 |
| C | `design-gate-machine` | G1/G2 状态机与快照、逐子句激活判定、七条 G2 条件、有界回退、`BLOCKED` 终态、stale 计算与清零 | A、B |
| D | `design-doc-projection` | 架构文档与 ADR Markdown 投影、漂移检测、输出根可配置、编号分配 | A、007 或临时根 |
| E | `design-e2e-vertical-slice` | 真实模型切片、`check_e2e`、六类对抗场景、成本上限、Accepted 申请包 | 0、A–D、008（或降级口径） |

**关键设计裁决（消除歧义）**

1. **阶段视图不是流水线必经步骤**：runner 默认只在被显式请求时落 `project_stage()`。因此 ADR-010 是 **A2「Positive 转绿」与 A9 的硬前置**，但**不是** change B（协议/台账/重放）与 C（状态机）的硬前置——否则 010 未决会卡住整条实现线。
2. **A 不宣称五案例全绿**：A 完成后 `Positive` 的 5 个 subTest 各自必须命中 `MISSING_ARCH_RECOMMENDATION`，且 `artifacts/` 无新增。
3. **计数口径统一**（引 ADR-003 定义）：`Negative 22 + Contract 8 + LedgerGuards 2 = 32 项非 Positive`；`Positive` 含 2 个测试方法（其一是 5 case × 4 脚本的 subTest）。全文不再用「29 项」。

## Acceptance

### A 阶段（投影加固）

- **A2** 32 项非 `Positive` 全绿；`Positive.test_all_cases_pipeline` 的 5 个 subTest **唯一**失败原因是 DecisionMatrix 投影返回结构化错误码 `MISSING_ARCH_RECOMMENDATION`（断言错误对象字段，不看 returncode）。
- **A13 失败原子性与通道边界**：投影失败时目标 `artifacts/` 目录**零写入**（内容与 mtime 均不变）；`stage_view` 标记出现于发布检查即拒绝；`project_diagnose` 输出不出现在 `artifacts/`、**通不过** `decision-matrix.schema.json`，且**时钟缺失时同样失败**（诊断不得成为绕过口）。
- **A16 不变量守卫**：`graph.schema.json` 字节不变；五份 `graph.json` 字节不变；34 项测试**名称集合**不变（防「删两个补两个同名」）。

### B 阶段（运行层）

- **A5a 时钟契约**：同注入串 ⇒ 同字节；未注入且无 `run_clock` 记录 ⇒ 失败。
- **A5b 录像重放**：重放进程**只允许读** `events.jsonl` 与 `raw/*`（测试须在移走终态 `graph.json` 的目录里跑），重建最终图与门决策；比较对象为 `graph_hash` 与 `gate_decision` 事件序列，**不比较字节**（004 未决前）。
- **A15 台账完整性**：`run_clock` 恰一条；每条 patch 的 `graph_hash_before/after` 可成链；`kernel_writes` 含 `chosen/status` 实际值；`raw_ref` 可解析；**末行半截 JSON 必须「截断到最后完整行 + 告警/失败」**，不得静默跳过。
- **A18 幂等语义**：以 `ops` 内容寻址判幂等（非 `run_id`）；`base_graph_hash` 过期 ⇒ 要求重取上下文，且**重试有上限**，超限转 `BLOCKED`。

### C 阶段（闸门状态机）

- **A3 G2 正例与反例**：最小完整合法 G2 图通过，且按 ADR-009 stale 定义 OPTION 集合非 stale（反恒红实验）；「无 DRIVER」「缺 assesses」「重复冲突 assesses」「空白 note」「空白 disposition」「chosen 未命中 option_id」逐条阻断。
- **A4 条件 6 四联反例**：`(a)(b)(c)(d)` 中任一缺失必须阻断，共四条反例（`silent_default`、`self_approved` 削弱 hard、EXT 支撑 REQ、无披露列表）。**(b) 按 008 降级口径实现**。
- **A11 G1 八条逐条反例**：VOICE span 伪造、NEED 缺字段、REQ 无可验证 acceptance、低置信 NEED、ASSUME 无依据、`deadline_stage=GATE1` 的 CHOICE 仍 pending、REQ>30、存在 stale —— 每条断言「状态不前进」。
- **A12 空真守卫**：空 `raw_requirement`、0 NEED、0 DRIVER、0 OPTION、缺 `deadline_stage`、CHOICE 不属任何 GATE ⇒ 必须阻断，不得因空真而全绿。
- **A14 终态 BLOCKED**：「两次驳回」「连续两次无确认」「全候选 violated」三条路径各自落 `BLOCKED`，落盘位置与事件序列可复现。
- **A19 确认作废范围**：多 CHOICE 图 reopen 时，作废范围 = **受影响 CHOICE 集合**（非全量），并断言「未受影响 CHOICE 的确认仍有效」——否则用户被要求反复确认未变之事，状态机不收敛。
- **A20 stale 生命周期**：必须有一条端到端轨迹「reopen ⇒ 旧 OPTION 进 stale ⇒ 重算 stale 集全体 ⇒ 清零」；**no-op 重算必须写 `stale_cleared`**（不得靠产生同值 `set_field` 掩盖）；`tensions/conflicts_with/supersedes` 不参与传播，`refines/serves/derives/assesses` 的方向成文为单值表。

### D 阶段（文档投影）

- **A9 交付物**：架构文档 + ADR Markdown + 双台账，`graph_hash` 与源图一致；手改文档一个字符 ⇒ 漂移检查退出非 0。**`Proposed` 不计入交付**（只有 `status != Proposed` 且过 G2 者算）。
- **A17 输出根与编号**：投影根可配置（`--root` / 环境变量），测试一律写临时根；同 slug 重跑**不得**产生第二个 ADR 编号（必须拒绝覆盖或从编号台账分配）。

### E 阶段（垂直切片）

- **A1 真实性**：只注入 `raw_requirement` 字符串到空运行目录；**不得**读取人工答案图；`compiler/runs/<run_id>/raw/*.txt` 存在且非空、`provider/model` 非 `fake`、`prompt_hash`/`context_hash` 可从台账复算；**provider 不可用时 fail，不得 skip 算绿**。
- **A6 隔离边界**：canary 放入 recommendation、其他 Architect 输出、原始图，断言请求体/工具事件/最终输出均未越权；**必须并行独立调用**（串行会让隔离断言失去意义）；加**正向对照**——把 canary 放进 allowlist 字段，断言检测器**能报出来**；canary 扫描结果写入 `context_rendered` 事件（否则只是人看日志）。
- **A7 语义接缝**：按 `design-e2e-projections.md` §6 消费者矩阵**逐行**验收（falsifier / claims.note / serves.how / assesses.note / recommendation / measurement），不写「逐跳到达」这种不可判定表述。
- **A8 六类对抗**：截断流、重复/过期 patch、跨 Architect canary、删除 assesses、空泛判据与无依据 claim、falsifier/serves.how 接缝丢失 ⇒ 全部**阻断发布**。
- **A10 Accepted 申请包**：交付「证据索引 + 每条 AC 一条可执行复现命令，且全部可执行成功」；**Status 变更由 architect 执行**，本 improvement 的判据是申请包完整，不是「ADR 已 Accepted」。
- **A21 成本上限**：单次 slice 记录并断言模型调用次数与 token 上限（超上限即失败），并按 `prompt_hash` 复用 raw 缓存。
- **A22 基线冻结**：实施基线 = `ADR-design-001` / `003` / `009` 的文件 hash；**`ADR-design-011` 在其 `Accepted` 之后才计入基线集合**（未生效决策不得充当实施依据）。任一基线 ADR 变更 ⇒ 必须产生「实现影响评估」条目并写入台账，否则 E 阶段验收失败。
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
- **夹具**：**本 improvement 不修改任何 `graph.json` / `graph.schema.json`**；五案例补载体与 `assesses.note` 唯一由 change `0` 承担
- **回归**：34 项测试名集合不变；A 完成后 32 绿 + 1 方法预期阻塞红（错误码匹配）
- **产物落点**：E2E 产物一律写 `compiler/runs/<run_id>/`（自包含、gitignore）；不污染 `docs/adr`、`docs/architecture`、`workflow-transformer/design/<case>/`。参考树回归在临时沙箱运行（工作树快照 + `PYTHONDONTWRITEBYTECODE=1`），禁止自动化 `git checkout`/`git clean`（ADR-011 §4）
- **已知副作用**：时钟改造会让五案例 11 份 artifact 全部 diff，须**单独一次提交**，避免与「手改漂移检出」混在一起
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

**残留未决（交回 architect / 用户）**：002/004/005/007/008/010 六个 ADR 的裁决，其中 **010 与 008 尚未起草**，且 010 是 change 0 的内容。
