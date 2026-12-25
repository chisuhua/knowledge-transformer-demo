# ADR-design-001 · design E2E 的执行架构：确定性 runner + 可插拔 RoleExecutor

## 元数据

| 项 | 值 |
|---|---|
| Status | **`Accepted`**（2026-12-25 转正批次：本文 5 条签批判据逐项对账后判定满足（第 3 条按演进口径判定，见下方口径注；真实模型垂直切片已由 `design-e2e-vertical-slice` 完成并归档，2026-12-20）；转正审稿（oracle → critic）见 `.rddf/reviews/ADR-design-001-acceptance-review.md`。**Accepted = 决策生效，不等于 Verification AC1–AC10 已勾选**） |
| Date | 2026-12-11 |
| Author | architect session（本仓库） |
| Parent | 无 |
| 关联 change | **已实施并全部归档**（原 `backlog: design-e2e-flow` 的拆分 change 已于 2026-12-15～2026-12-22 陆续归档）：`design-adr012-data-ownership`、`design-projection-hardening`、`design-adr010-carrier`、`design-e2e-runtime`、`design-gate-machine`、`design-s7-release-gate`、`design-doc-projection`、`design-e2e-vertical-slice`（归档目录见 `openspec/changes/archive/`；同族另有 `design-e2e-runtime-p2` / `design-e2e-p2-carrier` / `design-p7-single-impl` / `design-created-at-normalization` 等已归档项）；源 improvement `.rddf/improvements/design-e2e-flow.md` |
| AC 映射 | 本文 Verification 章 AC1–AC10 ↔ 已归档 change 的 AC（**非一一对应**；AC1–AC10 的落地分布在 `design-e2e-runtime` / `design-gate-machine` / `design-s7-release-gate` / `design-doc-projection` / `design-e2e-vertical-slice` 等）；逐 AC 覆盖与未覆盖子句见 `.rddf/reviews/ADR-design-001-acceptance-review.md` |
| 审稿报告 | 起草：`.rddf/reviews/ADR-design-001-e2e-flow.md`；转正：`.rddf/reviews/ADR-design-001-acceptance-review.md` |
| 验收证据 | 已归档 change 的验收报告（`design-e2e-runtime-verify.md` / `design-gate-machine-verify.md` / `design-s7-release-gate-verify.md` / `design-doc-projection-verify.md` 等）+ `examples/design-e2e/evidence/vertical-slice-20261220/`（54 个已入库文件）；逐 AC 覆盖与缺口见转正审稿报告 |

## 背景与问题

`workflow-transformer/design/` 已有确定性内核与 34 项回归测试，但没有 LLM 调用代码：NEED / DRIVER / OPTION / ADR 等语义节点是人工夹具。因此只能验证「给定一张图如何校验与投影」，不能验证「一句用户需求 → 架构文档 + ADR」。

要解决的问题：**design 维度的 E2E 应由谁执行状态跳转、模型如何交出语义、内核如何在中间态把关。**

范围边界：只覆盖 design；plan / exec 不在本文决策范围。终点是 S7 通过后的架构文档 + ADR + 双台账；`handoff.json` 的 J1–J7 **不并入 S7**（`ADR-design-005`）。

## 决策边界（一文件一决策）

**本文唯一决策**：design E2E 采用**确定性 runner + 可插拔 RoleExecutor + 结构化 patch 协议**，内核按阶段夹逼校验与投影；状态跳转、重试判定、权限校验一律归 runner，不归模型。

**本文不决定**（另立单决策 ADR，都是影响方向的选择）：
- ADR-design-002：默认执行后端（OpenCode 会话 vs runner 直调 LLM API）—— **已起草**（`docs/adr/ADR-design-002-execution-backend.md`，2026-12-14；裁决：默认 = **宿主 OpenCode 会话**，B 保留为非默认实现；**2026-12-23 修订**：默认按执行 profile 区分 —— `standalone`/`host-isolated` 默认 A，`plugin` 无可验证隔离执行器时默认 B，见 ADR-002 §1）
- ADR-design-003：投影器处置（修内核 vs 另建独立 E2E 投影链）。**前提已由本文定死**：投影器不得用默认值替代缺失字段（fail-closed 语义）；ADR-design-003 只裁决「改哪里」，不裁决「要不要 fail-closed」。
- ADR-design-004：`created_at` 与派生 `inputs.hash` 的规范化重放规则（**已裁决**：UTC 秒精度 + `created_at` 移出哈希域）
- ADR-design-005：`handoff.json` / J1–J7 **不并入 S7**（已裁决）
- ADR-design-006：异构可判定规则（**Architect 内部 + Evaluator 与 Architect 跨角色**，源方案 §6.3 要求 Evaluator 与 Architect 不同厂商）
- ADR-design-007：产物命名空间与落盘布局（生成物落在 `docs/architecture` / `docs/adr` 会与治理序列重叠，多项目只剩 slug 区分）
- ADR-design-008：G1 展示面是否含推荐（源方案 §7.2/§9.3 要求含推荐，但推荐由 S4 生成）
- ADR-design-009：G2 闸门强度（**已 `Accepted` 2026-12-25**：源方案 §7.3 条件 6「十二条不变量通过」改为**逐子句激活 + 七条条件**，见 `docs/adr/ADR-design-009-g2-gate.md`）
- ADR-design-010：**选择与确认的机判载体**。裁决结果（第 5 版，含本表 **D24** 的反转）：① 绑定不用加边/加根字段，改由**内核在 S4 物化「架构选型 CHOICE」**、其 `options[].option_id` 直接取 `OPTION.id`；② 架构推荐载体 = 该题的 `recommendation.option`；③ `relaxes` 的确认引用**不入图**，由校验器经 `--events` 直读台账（I13）；④ 条件 4/6 优先级的图上表达**已由 I12⑤ 承接**（I12⑤ 按 **P2c** 当前图口径判 `recommendation`/`chosen`，**不再**把被违反候选滤出题外 —— 见 **D24**）。**不含**「数据归属」维度载体（D11）——它需要给 OPTION 增领域字段，属 schema 增量演进 ⇒ 另立 **ADR-design-012**
- ADR-design-012：**「数据归属」维度的载体与 G2 条件 1 的判据形状**（D11 的归属对象）。裁决结果：在 **`OPTION` 层新增 `data_ownership` 字段**（必填、`minItems ≥ 1`），G2 条件 1 升为**三维析取**（`decomposition` ∨ `mechanisms` ∨ `data_ownership`，真源 **P9**）。源方案在该维度上**无载体定义**（条件 1 写成 OPTION 层判据，但 OPTION/DESIGN 两处节点定义都没有对应字段，性质同 **D3**）⇒ 本仓**选定载体并登记为 D23**；**D11 由此闭合**。其落地 change 的排序约束见 ADR-012 §5（**必须排在 change 0 之前**）。
- `ADR-design-010` **曾是** ADR-003 与 009 的硬前置（已 `Accepted` 2026-12-14 并落地；`design-adr010-carrier` 2026-12-15 归档；ADR-012 不改变该依赖关系）。

## 对源方案的偏离登记

本文与 `workflow-transformer/设计编译器架构方案.md` **以及既有 ADR**（D27 / D28 / D29 为 ADR 之间的偏离）存在以下偏离。**实施方只读 ADR 即可知道每条偏离的归属**；未列出的偏离视为不存在。

| # | 源方案条目 | 本文取舍 | 理由 | 归属 |
|---|---|---|---|---|
| D1 | §7.2 G1 展示面含推荐；§9.3 台账模板「待你决定（含推荐）」 | G1 **不展示推荐** | 推荐由 S4 Evaluator 生成，S4 在 G2 前；G1 展示推荐需把 S4 前移，违反「先冻结需求再发散方案」 | **已由 ADR-design-008 §7 裁决**（D9 仍归 009） |
| D2 | §7.3 G2 条件 6「十二条不变量通过」 | G2 的检查范围改为**逐子句激活表**（见 `ADR-design-009` 决策一）：I0 / I1-refines / I4-DRIVER / I5 / I6 / I8 / I9 / I10 激活；I2、I7 整条关闭；I3、I11 为空集；I1-realizes 延 S6 | I2/I7 需 ADR/DESIGN（S5 才有）、`realizes`/I3/I11 需 ELEM（S6 才有）。**禁止再用「I0–I6」区间写法**，该写法会把已关闭的 I2 包含进去 | **ADR-design-009** |
| D3 | §2 拓扑 G1 位于 S1 与 S2 之间；§4.5 S2 补 consequence | 新增 **S1.5 CONSEQUENCE** 子阶段（G1 前） | 三处原文无法同时成立：G1 在 S2 前、consequence 由 S2 产、schema 要求 consequence 必填 | 本文约束 2（已登记） |
| D4 | §5.5 落盘 `design/<req-id>/doc|adr` | **生成文档**落 `<output_root>/<project_key>/<category>/{architecture.md, adr/ADR-<category>-<nnn>.md}`（默认 `docs/generated/`；**不落** `docs/adr` / `docs/architecture` 治理目录） | 与既有投影器布局解耦、不与治理序列重叠 | **ADR-design-007**（已裁决） |
| D5 | 投影器现状（缺评补 neutral、推荐取首个存活、`serves.how` 读成 note） | 投影器**不得**用默认值替代缺失字段 | 默认值兜底会让「缺评」「丢字段」静默通过 | 本文约束 5 的前提；修法归 **ADR-design-003** |
| D6 | §7.5 三条回环（澄清环 S1→G1、范围环 S4→S1、修正环 S7→S6/S5） | **保留**，并在阶段矩阵的「失败回退到」列逐项登记 | 线性阶段表会让 S5/S6 失败无出路 | 本文约束 6（见 `design-e2e-stage-validation.md` 阶段表及其后的说明段） |
| D7 | §6.1 权限矩阵未列 `options[].impact[]` 的写者 | 归 **Specifier**（与 §4.4「question/options 归 Specifier」一致） | I7 只读 impact[]；无归属则 I7 恒不触发或被迫由 Author 越权代写 | 本文约束 7 |
| D8 | §7.3 G2 条件 4「有 violated 硬驱动因子的候选已 rejected_in」 | G2 改判「violated 候选须有 `assesses.note` 依据并列入展示面不可选清单」；`rejected_in` 归属校验移到 S5，并**收紧为「须有 `rejected_in` 且无 `selected_as`」**（源方案未言明的收紧） | `rejected_in` 在 S5 才生成；`CHOICE.options[].option_id` 与 `OPTION.id` 是两个标识空间且无 `selects` 绑定边，任何跨空间比较恒真 | **ADR-design-009** |
| D9 | §7.3 G2 无「已选选项削弱硬需求须用户知情确认」这条条件 | G2 **新增条件 6**：覆盖全部非 pending 的 CHOICE（含 G1 已决项），冲突须有内核签发的确认记录，且被放宽的 REQ 不得由 EXT 支撑 | 源方案把 I7 的补救留给 Author 写 `relaxes`，等于模型替用户决定硬需求可放宽；确认权必须回到用户 | **ADR-design-009** |
| D10 | §5.2 拓扑列有 `CHOICE ──selects──▶ OPTION`，但 schema 边枚举与 ETYPE 均未落地 | **不需要该边**：由内核在 S3 之后物化「架构选型 CHOICE」，令其 `options[].option_id` 直接取 `OPTION` 节点 id（详见 D19），绑定即成立；实施方仍不得自行加 `selects` 边 | 无绑定时「G2 冻结了哪个候选」与「ADR 选中的是用户批准的那个」均不可机判；而 `option_id` 本是无约束自由字符串，故绑定可在不改 schema 下表达 | **ADR-design-010** |
| D11 | §7.3 条件 1「组件划分 / 通信机制 / 数据归属任一维度不同」 | ~~G2 只判 `decomposition` **或** `mechanisms` 两个集合维度；**数据归属维度无图内载体**，不纳入判定~~ —— **本条由 ADR-design-012 闭合**：第三维的载体已在 `OPTION` 层补齐（`data_ownership`，必填），G2 条件 1 升为三维析取（见 **D23**）。本行保留为缺口的历史登记 | `OPTION` 节点原无数据归属字段，且相关 ADR 均要求不改 `graph.schema.json`（**历史理由；schema 增量已由 ADR-012 授权**）；若忽略该维度会导致合法候选被误杀，故先登记为收窄 | **已由 ADR-design-012 闭合**（D23 为其替代条目） |
| D12 | §9 / `project.py:189,201`：`top3_regrets` 取首个 ADR 的负面后果，不足三条补通用套话 | 改为取**被推荐 OPTION 的 `costs` 前 3 项**；缺失即失败、不足三条取全部、删除套话补位；展示面标题由「Top-3」改为「最可能后悔（≤3 项）」 | 用户改选后「首个 ADR 的后果」与「Evaluator 的推荐」会拼接错对象；套话使占位值进入事实产物 | **ADR-design-003** |
| D13 | §7.3 条件 2 字面写 `constrains`（v1.1 changelog 已把 DRIVER→OPTION 改判为 `assesses`，但 §7.3 未同步） | G2 条件 2 以 `assesses` 边判定 | 沿用 §7.3 字面会实现成错误的边类型 | **ADR-design-009** |
| D14 | §7.5「G2 第二次驳回 → 接受推荐 或 回 G1」 | 保留两个出口，但**「接受推荐」要求推荐项自身不触发条件 4** | 否则恒 violated 的候选可借「接受推荐」绕过闸门 | **ADR-design-009** |
| D15 | §7.4 `delegated` 档在 G2 可无条件自批 | G2 追加两条限制：须满足 `must_ask=0` / 假设≤5 / 全高置信，且**削弱硬需求的冲突不可代批** | 源方案把这三条只写在 G1；G2 无限制会让代批覆盖价值判断 | **ADR-design-009** |
| D16 | 源方案无「诊断输出」落点 | 新增第三类落点 `compiler/runs/<run_id>/diagnostics/`：不是 artifact、不被消费者搜索路径命中、不参与 AC 验收 | ADR-010 未落地前需要一条不产出事实产物的观察通道；归入 run 目录以保证重放自包含 | **ADR-design-003** |
| D17 | 源方案未规定「E2E 运行时」与「域实现」的目录关系 | 新增顶层 `compiler/` 承载维度无关 E2E 运行时（`kernel` / `domains/design` / `fixtures` / `runs` / `tests`）；`workflow-transformer/` 为域实现 + 交付包目录——**禁止新增 E2E 代码 / fixture / 产物，但允许并要求按 ADR-003 修正其缺陷**；跨目录只经 CLI/stdio + JSON | 交付包被 E2E 运行时侵入、维度无关层无处安放；污染问题靠沙箱运行解决，不靠冻结缺陷 | **ADR-design-011** |
| D18 | 无对应源方案条款（新增运行约定） | 参考树回归须在临时沙箱运行，且**沙箱取自当前工作树而非 `HEAD`**；**禁止**自动化脚本对 `workflow-transformer/` 执行 `git checkout` / `git clean`。细节见 `docs/architecture/design-e2e-patch-protocol.md` §4 | `checkout` 还原不出 pristine 且会冲掉合法未提交工作；用 `HEAD` 打沙箱会让回归测到旧代码（假绿） | **ADR-design-011** |
| D19 | §4.2 把 CHOICE 限定为「价值/偏好/混合」三类用户题，未涵盖架构方案本身 | **架构方案的选择也建模为一道 CHOICE**：由**内核在 S3 之后**物化，其 `options[].option_id` 直接取 `OPTION` 节点 id；`recommendation.option`（S4）与 `chosen`（G2）同处一个标识空间 | 这是 AC9「选择一致」可判定的前提；`option_id` 本就是无约束自由字符串，故不需改 schema。与「让 Specifier 预知候选」有本质区别：写入者是内核、时点在 OPTION 存在之后 | **ADR-design-010** |
| D20 | I0–I11 为既有集合 | 新增 **I12（架构选型唯一性与一致性）** 与 **I13（放宽确认闭环，经 `--events` 读台账）**，均为**附加**不变量，不改 I0–I11 的语义与判定内容 | 无绑定时 AC9 恒真、`relaxes` 无引用载体；仅靠事件台账自觉不足以机判 | **ADR-design-010** |
| D21 | 约束 2 / 约束 7 规定 `options[].consequence` 归 Driver、`options[].impact[]` 归 Specifier，且禁止空占位通过 | **架构选型题是例外**：`options[]` 的 `label`/`difference`/`consequence` 由内核在 S4 派生；① 只写占位串 `"待派生"`，`costs` 为空 ⇒ 整次物化 FAIL 并回 S3 补 `costs`（不得占位或跳过候选）。细节见 `docs/architecture/design-e2e-patch-protocol.md` §3 | 该题 S3 之后才存在，Driver/Specifier 时点已过；强行补写等于冒充用户价值后果 | **ADR-design-010** |
| D22 | §7.3 / ADR-009 条件 6 声称覆盖**全部**非 pending 的 CHOICE | **架构选型题不参与 REQ 削弱判定**：其 `options[].impact[]` 固定为空，削弱关系由 `assesses`（OPTION × DRIVER）表达；**值层题的 `impact[]` 通道不变** | 两个来源并存会造成同一削弱双写且可能互相矛盾；但若不显式登记，等同于静默掏空条件 6 在架构题上的适用范围 | **ADR-design-010** |
| D23 | §7.3 条件 1「组件划分 / 通信机制 / **数据归属** 任一维度不同」 | G2 条件 1 **升为三维析取**（`decomposition` ∨ `mechanisms` ∨ `data_ownership`）；第三维载体 = `OPTION` 层新增 `data_ownership` 字段（必填、`minItems ≥ 1`）；三维同一判定口径（集合相等比较）。细节见 `docs/architecture/design-e2e-predicates.md` §10 | 源方案把维度写在 OPTION 层，但 OPTION 行与 DESIGN 行无对应字段（内部不一致）；载体只能落候选层 | **ADR-design-012** |
| D24 | ADR-010 §1 的「被硬驱动因子判 violated 的候选在物化时即被滤出 `options[]`」 | 改为**全候选入题 + 选择期阻断 + 快照锚定披露**：`options[]` = `OPTION` 全集；阻断集 = P2c（当前图），披露集/条件 4 期望集 = P2 在事件绑定快照图求值（P2 增加求值图参数）。细节见 `docs/architecture/design-e2e-predicates.md` §3 | 过滤会让候选拿不到 `rejected_in` 边并与 P2b/P7 互斥；P2 按当前图求值会真空（假绿） | **ADR-design-010** |
| D25 | ADR-010 §2 未规定架构选型题节点字段；写集是字段级、无节点实例条件的 | ① 条件化写集（`writer=kernel` ∧ 节点满足 P7 ⇒ 写 `id` / `options[]` 子字段 / 节点级字段；值层题同名不变）；② 显式覆写 S1 归属；③ `question`/`decider`/`beneficiary`/`proxy_note` 归 S4 作者写，主体准入见 ADR-010 §4 I12⑦；④ 新增 `ARCH_SUBJECT_UNDERIVABLE`。细节见 `docs/architecture/design-e2e-patch-protocol.md` §3 | 七个字段无合法写入者也无判据消费；派生路均否 | **ADR-design-010**（写集数据形状归 `compiler/domains/design/role_write_allowlist.json`） |
| D26 | ADR-010 §2 未规定 `default_if_silent` 与 `status` 口径；ADR-009 决策三允许代决技术类冲突，而 P4 规定 `self_approved` 须写 `status=defaulted` | ① `default_if_silent` := `recommendation.option`（定义式）；② 架构题允许 `status=defaulted` 仅当 G2 事件 `basis=self_approved`（`silent_default` 不适用）；③ 重开复用 P7 既有 id，覆写用 `set_field`。细节见 `docs/architecture/design-e2e-patch-protocol.md` §3 | 「默认=推荐」有语料支持；图内无法区分两档 ⇒ 校验器须带 `--events`；无 `remove_node` op ⇒ 稳定 id + 覆写 | **ADR-design-010** |
| D27 | **本仓机制文档** `design-e2e-patch-protocol.md` §5 写的是「每个 Architect 用 fresh session」，而本文 `:105` 的隔离约束只写「fresh session」、**未定粒度**；⚠️ **源方案未定粒度**（`设计编译器架构方案.md` §6.3 只要求 Architect 互不可见，§12 G-1 只要求与宿主解耦） | **收紧为「每次角色调用一个 fresh session」**（含重试 ⇒ 重试是新调用 ⇒ 新 session） | ① 避免失败态污染下一次尝试；② 使「上下文必须全在 prompt 里」成为硬约束，利于确定性。**代价** = 调用次数（**计 session，不计 turn**）上升 ⇒ 与 improvement **A21** 的上限口径挂钩（由 planner 重估） | **ADR-design-002** §4.1（判据与其余细节见该篇；本行只登记「真源已收紧」） |
| D28 | 源方案 §12 G-1：「**runner** 只依赖 CLI/stdio 与统一 JSON 进出，OpenCode 只作为语义节点执行器」 | **G-1 的适用范围收窄为「协议层」**：适配层（`compiler/kernel/backends/<backend_id>/`）**可直接触达宿主 API**（形态由该宿主的 CLI / HTTP / SDK 决定），但**协议与状态机不得含宿主类型**；适配器与宿主的传输形态裁决归 runtime | ① 否则实施方按 G-1 字面读会判定适配器调用宿主 API 违规；② 「runner 整体与宿主解耦」与「宿主即默认执行后端」这一已裁决方向相矛盾 ⇒ 收窄的是**解耦的边界位置**，不是解耦本身 | **ADR-design-002** §3 + AC-B5（白名单判据） |
| D29 | 约束 4 的隔离义务写 fresh session / 不挂工具 / canary 断言；而 ADR-002 §4 把 P-2 写为「可按会话禁用工具」 | ① P-2 载体扩展为「角色调用进程文件系统视图内越权目标不可写」（拒绝证据须 OS errno）；② 粒度 = 只管写不可达，读侧不由 P-2 承担（开放项已由 ADR-013 结案，见 D32）；③ 事前阻断原则不放宽。细节见 `docs/architecture/design-e2e-patch-protocol.md` §5 | 字面载体在真实宿主不可判定且可假绿；新载体更强且可归因；不登记即静默漂移 | **ADR-design-002** §4 / §4.4 |
| D30 | ADR-009 决策三「决策冲突 reopen ⇒ 旧 `confirmed_conflicts` 全部作废」 | **收窄为「仅 `Invalidated(c)`（P10）的 CHOICE 确认作废并重确认」**：① 本闸绑定集、② 未受影响者保留旧确认、③ I13 按 `c.info_snapshot_hash` 定位 G1/G2 有效事件、④ B2 一致性按事件签发时校验。细节见 `docs/architecture/design-e2e-predicates.md` §10b | 「全部作废」与 ADR-008 §5/AC7 冲突且使状态机不收敛；事件级 `expected_hash` 驱动过宽或过窄 | **ADR-design-009** 决策三/AC4、**ADR-design-008** §1/§3/§5、**ADR-design-010** §4/AC4 |
| D31 | ADR-001 约束 3 / ADR-002 / compiler-001 / patch-protocol §1 的「`RolePatchEnvelope` 字段集冻结（12 项）」 vs ADR-010 §6「含 `relaxes` 边须带 `g2_rev`」 | **以 ADR-010 §6 为准**：信封键集 = 基础 12 项 ∪ {`g2_rev`}（封闭并集、13 键封顶；`relaxes` 批必填否则禁带；runner 从台账 G2 `rev` 回填；无有效事件 fail-closed；错误分流不回喂 K3）。细节见 `docs/architecture/design-e2e-patch-protocol.md` §1 / §2 / §3 | 两条款直接冲突，不登记即静默漂移；模型自报不可信；缺 G2 代次属状态失败 | **ADR-design-001** 约束 3、**ADR-design-002**、**ADR-compiler-001**、**ADR-design-010** §6、**ADR-design-011** §1 |
| D32 | ADR-001 约束 4「隔离必须可验证」在 D29 后遗留的读侧无载体、无判据（D29 ② 开放项） | **由 ADR-013 结案**：读侧载体与判据形态定 = 能力面事前闸 P-7a（致命）+ 逐调用事后断言 P-7b + 系统面读侧载体 P-8（非致命 + 必须记录）。细节见 `docs/architecture/design-e2e-patch-protocol.md` §5 | D29 ② 开放项须有归属；P-7a 接回事前阻断；P-8 取非致命（否则 plugin 拓扑不可用） | **ADR-design-013**、**ADR-design-002** §4 |

**未登记即视为不存在**：任何实施方若发现本文与源方案的其他冲突，须先回报 architect 补登，不得自行取舍。

**机制细节不写进 ADR**，放架构主题文档：
- `docs/architecture/design-e2e-stage-validation.md` — 阶段校验矩阵与 GATE 阻断判据
- `docs/architecture/design-e2e-patch-protocol.md` — patch 信封、原子提交、事件台账、隔离契约
- `docs/architecture/design-e2e-projections.md` — 投影、哈希链、重放分层、接缝消费者矩阵
- `docs/architecture/design-e2e-predicates.md` — **共享谓词真源**（`E_disclose` / `E_unselect` / `verdict` / `basis` 白名单 / 阶段激活表 / `stale` 谓词 / 定义 D；编号 P1–P10（含 **P2c**））。**各 ADR 与机制文档只引用编号、不重述定义式**——谓词重复是 ADR-008 / ADR-010 多轮返工的共性根因，同一谓词多份定义必然漂移。

**实施与发布的前置依赖**（不满足则 E2E 项目不得宣布完成，也不得声称产出可信 ADR）：
1. `ADR-design-004`（`created_at` 规范化）与 `ADR-design-005`（`handoff` / J1–J7 是否 S7 必过）**均已裁决**（004：UTC 秒精度 + `created_at` 移出哈希域；005：J1–J7 不并入 S7）；此前「在它们裁决前 AC6 / S7 终态只能按条件验收」的口径随之解除。
2. `ADR-design-003` **已裁决**（选定选项 A：最小修正 + 共用纯 builder + 阶段能力矩阵）⇒ 本文约束 5 落地路径确定：投影器**可修正**，代价是 `check_artifacts.py` 同步改造、34 项回归重算、P3 在 ADR-010 落地前受阻（`Positive.test_all_cases_pipeline` 的 DecisionMatrix 步骤为**预期阻塞红**，非回归失败）。原「若不能修正则另建投影链」的假设不再成立，本文不再按 B 方案预留成本。
3. `ADR-design-007`（落盘命名空间）**已裁决**：生成文档落 `<output_root>/<project_key>/<category>/{architecture.md, adr/ADR-<category>-<nnn>.md}`（默认 `docs/generated/`，不落治理目录）；AC4 的最终路径按 `ADR-design-007`。
4. `ADR-design-008`（G1 展示面）与 `ADR-design-009`（G2 闸门强度）决定 AC3 的具体判据；未裁决前按本文偏离登记 D1/D2 执行，实施方不得回退到源方案原文。

## 决策

流水线形态：

```
raw_requirement → [内核] VOICE/SH → [RoleExecutor] 语义 patch
  → [runner] 阶段鉴权 + 子集校验 → [GATE] 内核判定 + 用户确认
  → …… → [投影] <output_root>/<project_key>/<category>/{architecture.md, adr/ADR-<category>-<nnn>.md}（默认 output_root=docs/generated/；ADR-design-007）
  → [check_e2e] 阶段反例 + 语义哨兵 + 决策一致性 → 发布
```

关键约束（是本文决策的可行性前提，不是新决策）：

1. **阶段校验子集化**：中间态不能调用要求最终图合法的全量校验器。G1 前 CHOICE 允许 `pending`；`REQ.realizes` 只在 **S6 / 终态**检查；完整 I2 / I7 在 ADR 与 DESIGN 生成后（S5）检查；GATE 放行必须逐条判定 8 / 7 条条件，不能只看 FAIL 退出码（现有校验器把低置信、候选不足、TENSION 未处置只报 WARN）。
2. **G1 选项后果**：`CHOICE.options[].consequence` 由 Driver 在 **S1.5 CONSEQUENCE 子阶段、G1 之前**生成；S2 只产 DRIVER / TENSION。G1 展示必须等后果齐备；禁止 Specifier 越权填写或空占位通过。
3. **运行协议**（细节见 `docs/architecture/design-e2e-patch-protocol.md`）：`RolePatchEnvelope{run_id,stage,role,instance,base_graph_hash,context_hash,provider,model,prompt_hash,ops,finish_reason,raw_output_hash}`（合法顶层键集 = 上述 12 项 ∪ {`g2_rev`} 的**封闭并集**；`g2_rev` 为条件键，见 **D31** 与 patch 协议 §1）；流式 token 只作传输，完整解析后在临时图原子应用；patch 幂等、Architect 独立 ID 命名空间、禁止根替换与过期基线提交。**`CHOICE.info_snapshot_hash` 为内核可写字段**（`rev` 递增时的重指需要改写它，见 `ADR-design-008` §1；该字段不是模型可写字段）。
4. **隔离必须可验证**：fresh session（**粒度见 ADR-design-002 §4.1 / 偏离登记 D27**：每次角色调用一个）、只收 allowlist 上下文、不挂共享工作区/文件与会话搜索工具、patch 走独立 stdout 通道；用 canary 断言**上下文投影 / 实际请求体 / 工具轨迹 / 最终输出**四处均不含越权 canary（**真源 = `design-e2e-patch-protocol.md` §5**；`ADR-design-002` AC-B3 / AC-B7 同口径），记录真实 provider/model 后才允许声称异构。⚠️ **2026-12-15 追加（偏离登记 D29）**：本条是**能力面**义务（不挂工具 ⇒ 仍有效、**不受** P-2 改写影响）；其**系统面**的**写侧**另由 P-2 承担 = 「**角色调用进程的文件系统视图内，越权目标不可写**」（判据形态见 **ADR-design-002** §4.4；粒度 = **只管写不可达**，用户裁决）。⚠️ **临时收窄声明（2026-12-23 已由 `ADR-design-013` 取代）**：**读侧**的载体与判据形态**已定** —— **能力面** = **`ADR-design-013` P-7a（事前能力闸，致命，接上准入后果）+ P-7b（逐调用事后断言）**；**系统面**读侧载体 = **`ADR-design-013` P-8（非致命 + 必须记录）**；⚠️ 「读到未复述 / 非逐字改写」**仍是残余风险**（用户 2026-12-15 裁决的粒度**不变**，见 D29 与 ADR-013 §4）⇒ 「P-7a（+P-7b / P-8）通过」**不得**表述为「读侧已隔离」。⚠️ 「事前阻断」原则**不放宽**（不得以事后轨迹检测替代）。
5. **投影 fail-closed（本文前提，不是 ADR-003 的待决项）**：投影器**不得**用默认值替代缺失字段（`neutral`、`首个存活候选`、`note` 兜底 `how`）；缺失即投影失败，交回角色补齐。ADR-design-003 只裁决「改内核还是另建 E2E 投影链」，不裁决这条语义。
6. **延后校验必须有回流动线**：每个延后项（I2 / I7 / `realizes` / I6 盲区）在阶段矩阵里都要有「阻断什么 → 回哪个阶段 → 谁复算 → 用户是否需重新确认」。**没有回退去向的阻断等于死锁**；S5/S6 的失败必须有合法出路，或明确声明「不回流＝整条重跑」并计入代价。
7. **`options[].impact[]` 归 Specifier 写**：I7 只读该字段；若无人负责，I7 在 E2E 路径恒不触发，或被迫由 Author 越权代写（违反源方案 §6.4「Author 写文档时倒推需求」）。
8. **文档与产物落盘约定**：**生成文档**落 `<output_root>/<project_key>/<category>/architecture.md` 与 `<output_root>/<project_key>/<category>/adr/ADR-<category>-<nnn>.md`（默认 `output_root=docs/generated/`；**不得**落 `docs/adr` / `docs/architecture` 治理目录 —— `ADR-design-007`）；治理（手写）文档约定不变：架构文档 → `docs/architecture/<slug>.md`；决策文档 → `docs/adr/ADR-<category>-<nnn>-<slug>.md`；ADR 唯一编号、禁止覆盖；生成物不得落回旧 `design/<req-id>/doc|adr` 布局。**E2E 运行产物一律落 `compiler/runs/<run_id>/`**（图快照、artifact、handoff、双台账、`raw/`、`events.jsonl`、`diagnostics/`），该目录 gitignore；`compiler/fixtures/` 只存只读输入图。三类投影落点：终态 artifact（run 目录内）、阶段视图（带 `stage_view`，检出即拒绝发布）、诊断输出（`compiler/runs/<run_id>/diagnostics/`，不是 artifact，见 D16/D17）。**渲染缓存（`render_ref` / `render_hash`）落 `compiler/runs/<run_id>/diagnostics/renders/`** —— 复用**已登记**的第三类落点的子路径，**不新增顶层落点类别**（见 `ADR-design-008` §8）。**治理文档目录与生成物的最终命名空间以 ADR-design-007 为准**（见偏离登记 D4）。

**内核契约不变的范围**：I0–I11 的**语义**不变、34 项回归必须保持绿（**唯一例外**：`ADR-design-003` 登记的「`Positive.test_all_cases_pipeline` 中 DecisionMatrix 因缺同空间推荐载体而阻塞失败」属预期阻塞红，不计为回归失败）；但 `validate.py` 允许按不变量拆分为可独立调用的单元以支持子集调用（现为单函数顺序执行），这属于实现重构成本，已计入「后果 / 代价」。投影器处置已由 `ADR-design-003` 选定选项 A，本文**不承诺「零改动」**。

## 选项对比表（按 oracle 复核后修正）

| 选项 | 结论 | 理由（修正后） |
|---|---|---|
| **E. 确定性 runner + 可插拔 RoleExecutor**（选定） | 采纳 | A/B 都实现同一 patch 协议，执行后端选型正交后移 ADR-design-002；状态与权限不被模型持有 |
| A. 宿主 OpenCode 会话作执行器 | 保留为实现之一 | G-1 只约束 runner↔内核的 CLI/stdio，允许宿主会话；但会话边界**不是天然安全边界**，需 fresh session + canary 验证 |
| B. runner 内直调 LLM API | 保留为实现之一 | 原「必然耦合内核」的否决理由不成立：只要模型调用不进入 `validate.py`/`project.py` 就不耦合；真实代价是密钥/网络/可观测性 |
| C. 单一 agent 包办六角色 | 否决 | 字段权限可由 `apply_patch` 实现，故原理由不成立；真正缺陷是 Architect 缺独立发散、Evaluator/Auditor 自我确认，无法声称异构 |
| D. 人工夹具（现状） | 长期并存 | 是确定性回归、故障注入、录像重放的永久基线，不是「过渡形态」 |

## 后果 / 代价

**正面**：状态与权限归 runner，模型只产语义；A/B 后端可替换而不动内核；phase 校验子集化使中间态可测。

**负面**：
- 新增 runner、patch 协议、阶段上下文投影器、文档/ADR 投影器与 `check_e2e`；隔离验证与会话日志需要额外基础设施。
- `validate.py` 需从单函数拆成可按不变量独立调用的单元（语义不变、34 项回归保持绿，但属实际重构成本）。
- 需实现回流动线（G1 驳回、S5/S6 失败回退、I6 盲区），否则延后校验会变成死锁。
- 投影器处置已由 ADR-design-003 选定「最小修正」；残留代价是 `check_artifacts.py` 同步改造、34 项回归重算，以及 P3 的载体表示待 ADR-design-010（其 `Positive` 用例在 010 前为**预期阻塞红**）。
- 偏离登记表需随每次与源方案的冲突同步维护，否则实施方会回退到源方案原文。
- **D31** 给 `RolePatchEnvelope` 增加一个条件键 `g2_rev`（封闭并集 13 键封顶）；`patch_applied` 不追加该值 ⇒ 重放台账不保留 `g2_rev` 审计值（已知缺口）；`examples/design-e2e` 现状无 G1/G2 阶段 ⇒ 该规则在真实通路退化为「无有效 G2 ⇒ 恒拒」，正例仅合成台账单测可达。

**风险**：
- ~~`created_at` 会通过上游 artifact 哈希污染下游 `inputs.hash`~~ —— **已由 `ADR-design-004` 闭合**：`created_at` 移出内容哈希域（`h(obj)` 剔顶层 `created_at`）；规范时钟 `YYYY-MM-DDTHH:MM:SSZ` + `resolve_clock` 归一 + `is_canonical_clock` 严格校验。**实证**：工作区曾有 22 个 artifact 仅因 `created_at` 变化被重写（`git diff` 可见，成因 `project.py:47`）。
- 缺评补 `neutral`、推荐取首个存活候选、`serves.how` 被套话替换等投影缺陷会让「结构绿灯」不代表决策正确（ADR-design-003）。
- `falsifier` 目前不进双台账，设计内消费者虽已在接缝矩阵定义，但实现未做。
- 若 G2 未补「已 chosen 选项削弱硬需求须用户确认」的前置条件，用户会在不知情下削弱自己说过的硬需求，而补救权落在 Author 手里（模型替用户放宽约束）。
- **D31** 的 `relaxes` 批门槛若在实施后误拒面扩大 ⇒ 回滚路径 = 撤回条件键回到 12 项封闭集（代价 = `ADR-design-010` §6 失去协议级载体、须另立偏离）；缺 G2 代次的批被拒后须回 G2 取得有效 `gate_decision`。

## Verification（前瞻判据）

- [ ] **AC1** 只把 `raw_requirement` 字符串注入空运行目录，runner 在无人工填图下产出 NEED/REQ/CHOICE/ASSUME；模型不得读取人工答案图；至少用一个 fixture/prompt 之外的新需求。
- [ ] **AC2** 每个角色输出含完整 `RolePatchEnvelope` 且符合图 schema；写前权限违规（Specifier 写 DRIVER、Author 写 NEED）被拒。
- [ ] **AC3** GATE 1 的 8 条与 GATE 2 的 7 条逐条判定；未满足时状态不前进，且展示面列 Top-3 猜测风险。
- [ ] **AC4** 生成架构文档落 `<output_root>/<project_key>/<category>/architecture.md`、生成 ADR 落 `<output_root>/<project_key>/<category>/adr/ADR-<category>-<nnn>.md`（默认 `output_root=docs/generated/`；**不落** `docs/adr` / `docs/architecture` —— `ADR-design-007`），两者带源图哈希、无手改漂移；不落回旧布局。
- [ ] **AC5** 注入反例（删 `serves`、硬需求削弱无 `relaxes`、VOICE span 篡改）必须报出指定 FAIL 文案。
- [ ] **AC6** 三种重放分层验收：同图重投影（**同一规范时钟串**下逐字节）、基于 `events.jsonl` 的无 LLM 重放（逐字节）、live 调用（不承诺逐字节）。`created_at` 规范化规则见 `ADR-design-004`（已裁决：UTC 秒精度 + `created_at` 移出哈希域）。
- [ ] **AC7** 角色隔离按实际执行边界验收：canary 放入 recommendation、其他 Architect 输出、原始图，断言**上下文投影 / 请求体 / 工具事件 / 最终输出**四处均未越权（真源 = patch 协议 §5）；记录真实 provider/model。
- [ ] **AC8** 语义接缝：给 `falsifier`、`serves.how`、claim/assessment 依据放唯一哨兵，逐跳断言到达声明的消费者，而非只做字段名 grep。
- [ ] **AC9** 决策一致性分两条断言（**不要求四项同为一家**）：
  - **推荐一致**：DecisionMatrix 的推荐必须落在 `OPTION.id` 集合内，且与图内**同空间的架构推荐载体**一致；
  - **选择一致**：`CHOICE.chosen` 与 ADR `selected_as` 一致——依 **D19**，架构选型 CHOICE 的 `chosen` 与 `options[].option_id` 均取 `OPTION` 节点 id，故该等式**同空间可判**，由 **I12④** 执行；载体未落地（change 0 未完成）时该项仍不可验收。
  - ⚠ 历史缺口说明：在 D19 之前，`CHOICE.options[].option_id`（`a`/`b`）与 `OPTION.id`（`O-001`）分属两个标识空间且无绑定边，任何跨空间等式比较恒真或恒假；**该缺陷不得以「自行加 `selects` 边」绕过**（见 D10）。
  - 推荐项**允许**被用户合法否决；用户改选后，`recommendation` 保留原值、`chosen` 记录新值，两者不一致是**正常审计信息**，不得为迎合而重写推荐历史。
  - 缺评、空泛 acceptance、无依据 deal-breaker、占位符不得发布。
- [ ] **AC10** 六类对抗场景（截断流、重复/过期 patch、跨 Architect canary、删除 `assesses`、空泛判据/无依据 claim、falsifier/serves.how 接缝丢失）全部阻断发布。

### 各 AC 的前置依赖与当前可验收性

> ⚠️ 2026-12-25 转正注：下表为起草时点评估（AC 状态未刷新，不构成转正判据）；各 AC 的实际落地与验收见已归档 change 的验收报告，逐 AC 覆盖与未覆盖子句见 `.rddf/reviews/ADR-design-001-acceptance-review.md`（含未覆盖的 AC8 语义哨兵、AC10 六类对抗等子句）。

| AC | 前置依赖 | 当前可否验收 |
|---|---|---|
| AC1 | runner + 真实模型切片（fixture 外新需求） | **否** —— 未实现 runner |
| AC2 | runner + `apply_patch` | **否** |
| AC3 | 阶段校验器 + ADR-design-008/009 裁决 | **否**（判据待 008/009） |
| AC4 | 文档投影器 + ADR-design-007 裁决 | **否**（007 已裁决，待落地） |
| AC5 | `validate_stage` 反例 | **否** |
| AC6 | ADR-design-004 | **已裁决**（004；待落地） |
| AC7 | fresh session + canary 基建 | **否** |
| AC8 | 投影器语义（ADR-design-003） | **否** |
| AC9 | 推荐一致 → **ADR-design-010** 的同空间载体；选择一致 → **ADR-design-010** 的候选绑定（003 明确**禁止**投影器读 `CHOICE.recommendation.option` 冒充架构推荐） | **否** |
| AC10 | `check_e2e` | **否** |

**本文档自身的签批判据**（与上面 AC 不同，是「这份 ADR 是否可被采纳」的判据；2026-12-25 转正批次逐项对账，证据见 `.rddf/reviews/ADR-design-001-acceptance-review.md`）：

- [x] 偏离登记表覆盖全部与源方案的冲突，且每条有归属；
- [x] 每个延后校验项都有回退去向（阻断→回退→复算→用户确认）；
  - 复算与重新确认规则见 `docs/architecture/design-e2e-patch-protocol.md` §4（`expected_hash` 变 ⇒ `rev` 递增 + 仅 `Invalidated(c)`（P10）的 CHOICE 确认作废并重确认、未受影响者保留旧确认）；回退去向逐阶段列于 `docs/architecture/design-e2e-stage-validation.md` §2「失败回退到」列。
- [x] GATE 条件全部可由「图字段 + 边」判定，不引用投影产物；
  - 判定口径（**非原字面满足**，按本文偏离登记 D8/D9/D26 与后续 `Accepted` ADR 的演进口径判定）：`ADR-design-008` / `010` 之后，条件 4 的期望集与条件 5 的 `basis` 已超出「仅图字段 + 边」字面；判定对象为图字段 / 边 + 台账事件，**期望集独立源自图 / 台账、不由投影自证**（条件 4 的判定方是从图遍历得到的期望集，被判定方是 GATE 内渲染出的展示面（走投影路径）——两者走不同路径）。字面措辞为 `ADR-design-008` / `009` / `010` 之前的写法（起草审稿 critic 第 3 轮建议 5 已记 backlog；判据字面修改须另案）。
- [x] oracle 与 critic 的 BLOCKER 全部闭合；
  - **起草审稿**：oracle 4 轮（末轮 `APPROVE`）、critic 3 轮（末轮 `APPROVE_WITH_CONDITIONS` / `mergeable: yes`），无未闭合 BLOCKER；**本转正批次**的 oracle → critic 见转正审稿报告。
- [x] 真实模型垂直切片完成（**阻塞转 Accepted 的硬前置**）。

## 已知限制

- ~~无真实模型执行记录；状态保持 Draft。~~（**2026-12-25 转正注**：真实模型垂直切片已由 change `design-e2e-vertical-slice` 完成并归档（2026-12-20；归档目录 `openspec/changes/archive/2026-12-20-design-e2e-vertical-slice/`；3 例 live 证据在 `examples/design-e2e/evidence/vertical-slice-20261220/`，54 个已入库文件）⇒ 阻塞转 `Accepted` 的硬前置已满足，Status 已转 `Accepted`。真实模型垂直切片是**阻塞转 Accepted 的硬前置**，不是「Accepted 后的首关」——该原则不变。）
- ~~AC1–AC10 中除 AC6 可按近似验收外，其余当前均不可验收（见上表）。~~（**2026-12-25 转正注**：该条与上表均为起草时点状态，未在转正时改写；各 AC 的实际落地与未覆盖子句见 `.rddf/reviews/ADR-design-001-acceptance-review.md`。）
- 原未决项 ADR-design-003 ～ ADR-design-007 **均已起草/裁决**：**004**（`created_at` 规范化）/ **005**（`handoff` / J1–J7 不并入 S7）/ **007**（落盘命名空间）已于 2026-12-21 裁决；**ADR-design-002（执行后端）已起草**（`docs/adr/ADR-design-002-execution-backend.md`，2026-12-14；裁决：默认 = **宿主 OpenCode 会话**；**2026-12-23 修订：profile-scoped 默认** —— `standalone`/`host-isolated` 默认 A；`plugin` 无可验证隔离执行器时默认 B，见 ADR-002 §1）；**ADR-design-003**（投影器）、**ADR-design-008**（闸门披露）、**ADR-design-010**（选择载体）、**ADR-design-012**（数据归属载体）**均已起草**；其中 008 与 010 分别是条件 6 的 (b) 半边与 S5 侧引用闭环的前置，012 已补齐数据归属维度（D11 闭合 / D23 登记）。
