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
| D18 | 无对应源方案条款（新增运行约定） | 参考树回归必须在临时沙箱运行，且**沙箱取自当前工作树而非 `HEAD`**（`tar --exclude='__pycache__' -cf - workflow-transformer \| tar -xf - -C $tmp`，或暂存态 `git archive "$(git write-tree)"`），配 `PYTHONDONTWRITEBYTECODE=1`（**适用范围同 ADR-011 §4：每一个会加载 `workflow-transformer/**/*.py` 的进程，含 `compiler/` 经 CLI 调用域实现时派生的子进程**，不得只给沙箱回归设置）；**禁止**自动化脚本对 `workflow-transformer/` 执行 `git checkout` / `git clean` | `checkout` 还原不出 pristine（未跟踪 `__pycache__` 不还原、import 重生成 `.pyc`、`set -e` 下失败即跳过还原），且会冲掉合法未提交工作；而用 `HEAD` 打沙箱会让回归测到旧代码、工作树调用测到新代码，形成假绿 | **ADR-design-011** |
| D19 | §4.2 把 CHOICE 限定为「价值/偏好/混合」三类用户题，未涵盖架构方案本身 | **架构方案的选择也建模为一道 CHOICE**：由**内核在 S3 之后**物化，其 `options[].option_id` 直接取 `OPTION` 节点 id；`recommendation.option`（S4）与 `chosen`（G2）同处一个标识空间 | 这是 AC9「选择一致」可判定的前提；`option_id` 本就是无约束自由字符串，故不需改 schema。与「让 Specifier 预知候选」有本质区别：写入者是内核、时点在 OPTION 存在之后 | **ADR-design-010** |
| D20 | I0–I11 为既有集合 | 新增 **I12（架构选型唯一性与一致性）** 与 **I13（放宽确认闭环，经 `--events` 读台账）**，均为**附加**不变量，不改 I0–I11 的语义与判定内容 | 无绑定时 AC9 恒真、`relaxes` 无引用载体；仅靠事件台账自觉不足以机判 | **ADR-design-010** |
| D21 | 约束 2 规定 `CHOICE.options[].consequence` 归 Driver（S1.5）、约束 7 规定 `options[].impact[]` 归 Specifier（S1），且「禁止空占位通过」 | **架构选型题是例外**：其 `options[]` 的 `label`/`difference`/`consequence` 由**内核在 S4 从 OPTION 既有字段按规范化规则派生**（`label` 含 `OPTION.id` 以保证同题内唯一；`difference` 分段输出并按 **Unicode 码位序**规范化（口径见 ADR-010 §2；该派生**只能在 ③ 回填**——基准 `recommendation.option` 此刻尚不存在 ⇒ ① 只写**占位串 `"待派生"`**，schema `minLength ≥ 2` ⇒ 不可空串）；`consequence` 按 `costs` 原序拼接）；`costs` 为空数组 ⇒ **整次物化 FAIL** 并回 S3 补 `costs`，不得占位、**也不得「跳过该候选、其余照常入题」**（那是被 **D24** 废掉的过滤形态） | 该题在 S3 之后才存在，Driver/Specifier 的时点均已过去，且阶段鉴权会拒 S4 提交；强行让它们补写等于把架构候选属性冒充用户价值后果 | **ADR-design-010** |
| D22 | §7.3 / ADR-009 条件 6 声称覆盖**全部**非 pending 的 CHOICE | **架构选型题不参与 REQ 削弱判定**：其 `options[].impact[]` 固定为空，削弱关系由 `assesses`（OPTION × DRIVER）表达；**值层题的 `impact[]` 通道不变** | 两个来源并存会造成同一削弱双写且可能互相矛盾；但若不显式登记，等同于静默掏空条件 6 在架构题上的适用范围 | **ADR-design-010** |
| D23 | §7.3 条件 1「组件划分 / 通信机制 / **数据归属** 任一维度不同」 | G2 条件 1 **升为三维析取**（`decomposition` ∨ `mechanisms` ∨ `data_ownership`；真源 **P9**）；第三维载体 = **本仓在 `OPTION` 层新增的 `data_ownership` 字段**（必填、`minItems ≥ 1`）。**三维度同一判定口径**：集合相等比较，**禁止**语义分类式比较（真源 **P9**） | 源方案把该维度写成 **OPTION 层**判据，但 OPTION 行（只给风格/划分/机制/代价）与 DESIGN 行都**无对应字段** ⇒ **源方案在该维度上无载体定义**（内部不一致，性质同 **D3**）⇒ 本仓**选定载体并显式登记**，不继承不存在的时序安排。载体只能落在**候选层**：条件 1 问的是候选之间的差异，而 `DESIGN` 在 S5 按**已选定的单个 ADR** 创建，结构上无法表达候选间比较。代价：一次 schema 增量 + 五份夹具补字段 + 一个新 change + planner 修订 improvement 的五处约束 | **ADR-design-012** |
| D24 | ADR-010 §1 的「被硬驱动因子判 violated 的候选**在物化时即被过滤**出 `options[]`」（该规则由 ADR-010 第 3 轮审稿的 SF-物化未过滤 处置引入） | 改为**全候选入题 + 选择期阻断 + 快照锚定披露**：`options[]` = 该图 `OPTION` 全集（`status`/`chosen` 由 G2 写，夹具侧为终态值）；**阻断集** = **P2c**（当前图口径的硬违反候选集），I12⑤ 据此判 `recommendation.option` 与 `chosen` 均不得命中；**披露集与条件 4 的期望集** = **P2** 在**事件绑定的快照图**上求值。配套：真源 `P2` 增加「求值图」参数 | 三条既有约束在 S4 口径下互斥且已实测：`graph.schema.json` 的 CHOICE 分支 `options.minItems = 2` 与 **P7** 定义 D 的 `len ≥ 2` 要求候选**留在题内**（`case2/case3/case4` 过滤后各只剩 1 个候选 ⇒ 造不出合法载体），而 **P2b** 要求被违反候选在 S5 有 `rejected_in` 边 —— **被过滤掉的候选永远拿不到该边**。另有两个静默失效：`rejected_in` 一旦生成，**P2** 在当前图上即为空 ⇒ ADR-009 条件 4 与 **I14** 双双真空（假绿）；而把它改按当前图求值又会让披露义务在 S5 后消失。本取舍回到 **D8** 已定的形状（G2 侧义务是「有依据 + 进不可选清单」，不是「移出候选集」） | **ADR-design-010**（载体与 I12⑤）；真源求值图参数与新谓词 **P2c** 归 `docs/architecture/design-e2e-predicates.md` |
| D25 | ADR-010 §2 只规定了 `options[]` 四字段，**未规定架构选型题节点自身的字段**（`id`/`question`/`deadline_stage`/`default_if_silent`/`decider`/`beneficiary`/`proxy_note`/`info_snapshot_hash`）；且 `role_write_allowlist.json` 的写集是**字段级、无节点实例条件**的 ⇒ 表达不了「内核仅对架构题可写」 | ① **写权**：allowlist 新增**条件化写集**（`writer=kernel` ∧ 节点满足 **P7** ⇒ 内核可写 `id` / `options[]` 全子字段 / 六个节点级字段），**值层题的同名字段维持 specifier / driver 不变**；② **显式覆写** allowlist 现状（`question`/`deadline_stage`/`default_if_silent` 现判给 S1 specifier ⇒ 对架构题**时序倒置**：该题 S3 之后才存在）；③ **主体**（`decider`/`beneficiary`/`proxy_note`）归 **S4 作者写**（**不做派生**），并配三条图侧判据：主体 ∈ `SH.id`、`decider` 的 SH `can_express=true`、`proxy_note` 非空且**只准引用受益人的 `V-*`/`N-*` id**（主体准入两项自 2026-12-22 扩至**全部 CHOICE** —— `ADR-design-008` §4.1 / BL-14；`proxy_note` 的 **id 引用子句**仍限 P7）；④ 新增错误码 `ARCH_SUBJECT_UNDERIVABLE`（**图级**触发：该图不存在 `can_express=true` 的 SH） | ① 这七字段**既无合法写入者、也无任何判据消费**：实测填 `SH-404`、填与受益人无关的 `proxy_note`、`question` 留空 ⇒ 五图 `validate` **全绿**；② 派生的三条路都被否：「沿用既有题口径」越界 / 不稳定 / 过拟合；「`decider ≡ beneficiary`」会让 I9 在它唯一要保护的场景（受益人 `can_express=false`）上**天然为绿** = 构造性绿；「新增 `OPTION.decided_by`」语义挂错层（拍板人是决策的属性）；③ 派生**在图上也不成立**：图内**无 `SH ↔ ADR` 边**，`is_beneficiary`/`can_express` 复原不了既有题主体（case3 既有题 `decider=SH-002`，而「可表达且受益」是 `SH-001`）⇒ 既有题的主体本就是**语义判断**，不是派生结果；④ 值层题的同名字段时序正确，不该被一并改判 | **ADR-design-010**（载体与 I12⑦⑧）；写集数据形状归 `compiler/domains/design/role_write_allowlist.json`。⚠️ **与 D26 互为前置、须同批生效**：D25 给 `default_if_silent` 的写权（内核）与 C 类四字段的写权（Evaluator），D26 给其值规则 ⇒ 缺任一条 ⇒ 该字段无写权或无值规则 ⇒ 载体不可实施 |
| D26 | ADR-010 §2 未规定 `default_if_silent` 与 `status` 的口径；ADR-009 决策三允许**代决**技术类冲突（`basis ∈ {silent_default, self_approved}`），而 **P4** 规定 `self_approved` 在图内**必须**写 `status=defaulted` | ① `default_if_silent` := `recommendation.option`（**定义式**；语料 12/12 成立，且 `case` 的 C-002 证明「默认 ≠ 选择」是既有语义 ⇒ **禁止**改指到别的候选）；② **架构选型题允许 `status=defaulted`，但仅当**其 G2 事件的 `basis=self_approved`（图内 `defaulted` 与 `silent_default` **不可区分** ⇒ 校验器须带 `--events` 才能判；不带 ⇒ 该题记 `skipped` 而非通过）⇒ `silent_default` 档**不适用**于架构题（静默默认不得是被违反候选）；③ `id`：重开时按 **P7** **复用既有架构题 id**，否则从 `C-001` 起取该图未占用的最小号（**不得 `C-000`**）；覆写用 `set_field`（协议**无 `remove_node`**）⇒ `pending` 期间 **I12③ 不激活**（`chosen` 无法清空，G2 必然覆写） | ① 「默认 = 推荐」有语料独立支持（12/12），且是**唯一**能在不动 schema、不动授权形状的前提下落地的静默语义；② 若禁掉 `defaulted`，会**同时废掉** `silent_default` 与 `self_approved` 两条通道 ⇒ delegated 档在架构题上不可表示（009 决策三明确允许它代决技术类冲突）⇒ 收窄 delegated 档属对 009 的实质变更，须另议；③ 图内 `defaulted` 不可区分两档 ⇒ 必须把「无台账即未判」写进判据（**不可判定 ≠ 通过**），否则该题状态含义未知；④ 「删旧节点后重建」没有 op（协议只有 `add_node`/`add_edge`/`set_field`）⇒ **稳定 id + 覆写**是零新 op 的最小路径 | **ADR-design-010**（静默默认与 status 口径）；与 **D25** **须同批生效**（`default_if_silent` 的写权在 D25、值规则在 D26） |
| D27 | **本仓机制文档** `design-e2e-patch-protocol.md` §5 写的是「每个 Architect 用 fresh session」，而本文 `:105` 的隔离约束只写「fresh session」、**未定粒度**；⚠️ **源方案未定粒度**（`设计编译器架构方案.md` §6.3 只要求 Architect 互不可见，§12 G-1 只要求与宿主解耦） | **收紧为「每次角色调用一个 fresh session」**（含重试 ⇒ 重试是新调用 ⇒ 新 session） | ① 避免失败态污染下一次尝试；② 使「上下文必须全在 prompt 里」成为硬约束，利于确定性。**代价** = 调用次数（**计 session，不计 turn**）上升 ⇒ 与 improvement **A21** 的上限口径挂钩（由 planner 重估） | **ADR-design-002** §4.1（判据与其余细节见该篇；本行只登记「真源已收紧」） |
| D28 | 源方案 §12 G-1：「**runner** 只依赖 CLI/stdio 与统一 JSON 进出，OpenCode 只作为语义节点执行器」 | **G-1 的适用范围收窄为「协议层」**：适配层（`compiler/kernel/backends/<backend_id>/`）**可直接触达宿主 API**（形态由该宿主的 CLI / HTTP / SDK 决定），但**协议与状态机不得含宿主类型**；适配器与宿主的传输形态裁决归 runtime | ① 否则实施方按 G-1 字面读会判定适配器调用宿主 API 违规；② 「runner 整体与宿主解耦」与「宿主即默认执行后端」这一已裁决方向相矛盾 ⇒ 收窄的是**解耦的边界位置**，不是解耦本身 | **ADR-design-002** §3 + AC-B5（白名单判据） |
| D29 | 约束 4（隔离必须可验证）的隔离义务写的是「fresh session、只收 allowlist 上下文、**不挂共享工作区/文件与会话搜索工具**、patch 走独立 stdout 通道；用 canary 断言实际请求与工具轨迹未越权」；而 **ADR-design-002** §4 表把 P-2 的判据写为「**可按会话禁用工具**（新建会话后尝试调用一个本应被禁的工具，**必须失败**）」 | ① **P-2 的载体**由「宿主按会话禁工具」扩展为「**角色调用进程的文件系统视图内，越权目标不可写**」（判据形态见 **ADR-design-002** §4.4：身份独立核验 + 正控 + 负控；负控的拒绝证据**必须**是 OS errno `EACCES`/`EPERM`，只读挂载另接受 `EROFS`）；② **粒度 = 只管写不可达**（用户 2026-12-15 裁决）⇒ **读侧**（「共享工作区 / 文件与会话搜索工具」的**读取**面）**不由 P-2 承担** ⇒ **读侧隔离的落实载体与判据形态待另立**（**开放项**；载体形态 = architect，roadmap 登记 = planner；⚠️ **2026-12-23：该开放项已由 `ADR-design-013` 结案（见 D32）⇒ 本行的「无判据 / 待另立」为历史状态**）；⚠️ 约束 4 的「不挂工具」是**能力面**义务（仍有效，与 P-2 **正交**）⚠️ **但它的可验证性未随本次改写保留**（旧 P-2 曾是其唯一探测项）⇒ **无判据**，登记为开放项；③ **「事前阻断」原则不放宽** —— 仍禁止「事后轨迹检测替代事前阻断」⇒ 本条是**判据载体**变更 + **覆盖面按用户裁决收窄为写侧**（读侧 = 残余风险 / 开放项，接受人 = 用户），**不是**目标放宽 | ① **字面载体在真实宿主上不可判定且不可靠**（2026-12-15 实测）：宿主（opencode v2.4.1）虽有会话级 `permissions` 入口并原样回显，但拒绝原因被治理面插件抢先 ⇒ 无法区分「permissions 生效」与「插件拦截」；且同一会话内 `shell` 工具**全部成功** ⇒ 字面判据**可在越权仍可达时判绿**（名义更严、实质更松）；② **新载体更强且可归因**：越权写**事前不可能发生**（内核层面），且**不依赖**宿主是否提供该入口（部分宿主根本没有）；③ **不登记即静默漂移**：实施方按 `:105` 字面实现「按会话禁工具」⇒ P-2 在部分宿主上恒不可判定 ⇒ 默认后端永久不可用、ADR-002 永远停在 `Proposed`。⚠️ **代价已登记**：新载体要求 runner 对宿主进程的 uid / 视图有控制权 ⇒ 与插件形态可能冲突（见 **ADR-design-002** 的「负面」段与「已知限制」） | **ADR-design-002** §4 / §4.4 / AC-B6 ③ / AC-B7（判据与载体）；⚠️ **读侧开放项**待另立 |
| D30 | **ADR-design-009 决策三**：「决策冲突 reopen ⇒ 旧 `confirmed_conflicts` **全部作废**」（同句另见 ADR-008 §5、patch-protocol §4、stage-validation §2、predicates P6） | **收窄为「仅 `Invalidated(c)`（真源 **P10**）的 CHOICE 确认作废并重确认」**：① 本闸绑定集 `ev.covers` = 本事件 `kernel_writes` 写 `chosen/status` 的 CHOICE ∪ `Invalidated(c)` 的旧闸 CHOICE；② 仅旧闸已决且 `Invalidated(c)=false` 的 CHOICE 保留旧 `info_snapshot_hash` 与旧确认（与 ADR-008 §5 第 3 行/AC6/AC7 同向）；③ I13 的「当前有效 `g2_rev`」按 `c.info_snapshot_hash` 定位当前有效 `gate_decision` 事件（G1 或 G2）；④ B2-一致性按事件签发时 / 该 `seq` 历史图态校验 | 「全部作废」与 ADR-008 §5/AC7 冲突，且正常 reopen 会迫使未受影响的 G1 题反复重确认 ⇒ 状态机不收敛；按事件级 `expected_hash` 驱动全员重确认过宽（全图级哈希）且过窄（不含 strength/EXT/披露文本）；逐 CHOICE 比对 `c.info_snapshot_hash` 历史事件可同时避开两者 | **ADR-design-009** 决策三/AC4、**ADR-design-008** §1/§3/§5、**ADR-design-010** §4/AC4、`design-e2e-predicates` **P10**、patch-protocol §4、stage-validation §2 |
| D31 | **ADR-design-001 约束 3 / ADR-design-002 / ADR-compiler-001 / `design-e2e-patch-protocol.md` §1** 的「`RolePatchEnvelope` 字段集冻结（12 项，不增删字段）」 vs **ADR-design-010 §6**：「提交批内出现 `relaxes` 边 ⇒ 该批的 `RolePatchEnvelope` 必须携带 `g2_rev` 引用」 | **以 ADR-design-010 §6 为准**（010 已 `Accepted`；`relaxes` 边在 schema 中只有 `note`、无引用字段；I13 仅 S7 激活 ⇒ 需要 S5 提交期协议级阻断）：① **键集 = 封闭并集** = 基础 12 项 ∪ {`g2_rev`}（13 键封顶）；基础 12 项恒必填、不增删；`g2_rev` **仅当** `ops` 含 `add_edge` 且 `edge.type == "relaxes"` 时必填（`type(v) is int`、正整数；`bool` / `0` / 负数 / 字符串 / 浮点 / `None` 拒；**值须等于当前有效 G2 代次**，见 ②），**最终信封**无 `relaxes` 时禁止携带（带即拒；**模型原始 JSON 的自报值由 runner 在解析处剥离，不构成违反**）；未知顶层键一律拒绝（`additionalProperties: false` 语义）；明文保留 `backend` / `prompt_ref` 不进信封；未来新增任何字段仍须 ADR + D 条目 + 升 `protocol_version`；② **写入者 = runner**（编排侧）：`g2_rev` 只能取自台账有效 `gate_decision(gate=G2)` 事件的 **`rev`**（G2 闸门代次计数），且须等于当前有效 G2 代次；**无有效 G2 事件 ⇒ fail-closed 拒批（禁填默认 `1`）**；模型自报不采信（解析处剥离后按台账重填）；**被校验对象 = runner 组装的最终信封**，域侧纯函数入参 `(envelope, ops, current_g2_rev|None)`、输出结构化错误 `{code, stage, role, offending_op, reason}`；③ **错误分流**：缺 G2 代次 / 回填失败属准入/状态失败，**不回喂 K3 模型重试**，仅 `ops` 结构错误走既有 L1 重试；**回退去向** = 按 `ADR-design-009` 决策三 reopen 序列回 G2 取得有效 `gate_decision` 后再提交（不消耗 K3 额度）；④ **落点**：域侧纯校验函数（`workflow-transformer/design/`，kernel 零 diff；同 `patch_auth` 条件化写集走域数据的先例）——**登记为对 `ADR-design-011` §1「patch 鉴权归 kernel」的局部偏离**（信封类型/键集规则仍属通用协议，但 `relaxes` 触发与 `g2_rev` 取值含 design 域语义，`kernel/**` 无 design 词汇守卫禁止写 `relaxes`）+ 接线点 = `examples/design-e2e/harness.py` 的 `_run_phase`（`parse_ops` 之后、`apply_ops` 之前）；`patch_applied` 不追加 `g2_rev`（不动 `ledger.py`）⇒ 登记已知缺口「重放台账不保留 `g2_rev` 审计值」；**声称口径 = 当前不声称已强制**——待 `design-s7-release-gate` 实施完成后、且仅在存在有效 G2 事件的 run 上可声称「提交批入口已接线强制」；不声称完整生产状态机闭环 / 不声称已防造假；**已知缺口**：真实通路 `examples/design-e2e` 现状无 G1/G2 阶段（无 `gate_decision` 事件）⇒ 接线后该规则在真实通路退化为「无有效 G2 ⇒ 恒拒」，正例仅合成台账单测可达；否决「批级引用而非信封字段」（improvement 选项 C：本仓无信封外批容器，绕过信封失去重放/审计载体） | ① 001 约束 3 / 002 / compiler-001 的「12 项冻结」与 010 §6 的「必带 `g2_rev`」直接冲突，不登记即静默漂移；② 只按「条件字段」开放会架空 `backend` / `prompt_ref` 被挡在信封外的理由（AC-B1）⇒ 必须以**封闭并集**封顶；③ 若让模型自报 `g2_rev`，「正整数」检查 = 模型自证且隔离契约下模型读不到台账 ⇒ 必须 runner 从台账回填；④ 缺 G2 代次/回填失败是**状态**失败，回喂 K3 会诱导模型伪造 `g2_rev` | **ADR-design-001** 约束 3、**ADR-design-002**、**ADR-compiler-001**、**ADR-design-010** §6、`design-e2e-patch-protocol.md` §1/§2/§4、`knowledge-e2e-patch-protocol.md`、**ADR-design-011** §1（局部偏离） |
| D32 | `ADR-design-001` 约束 4 的「隔离必须可验证」在 D29 后遗留的**读侧无载体、无判据**状态（D29 ②「读侧隔离的落实载体与判据形态待另立」= 开放项） | **由 `ADR-design-013` 结案**：载体与判据形态定 = **能力面事前闸 = P-7a（致命、准入项）**（合成探测调用的请求体 / 工具轨迹中**读侧能力效果集合为空**；检测器幂等 + 四观察面各自可判红；载体复用 `compiler/kernel/canary.py` 与 P-5 轨迹）＋ **能力面逐调用事后断言 = P-7b**（每次实际调用后四处无越权 canary ⇒ 该 run 失败，不降级 / 不换后端）＋ **系统面读侧载体 = P-8（非致命 + 必须记录）**（§4.4 三段式的读侧变体：身份独立核验 + 正控真读 + 负控对**普通文件读锚点**发读 syscall 得 `EACCES`/`EPERM`（**不接受 `EROFS`** —— 只读挂载仍可读）；读成功 = fail；`ENOENT` 归判据无效、不得算通过） | ① **D29 ③ 的「事前阻断」原则不放宽**：能力面义务（不挂工具）此前**无判据、无准入后果**（D29 ② 已自陈其可验证性未保留）⇒ 由 **P-7a** 接回（事前能力闸，致命 ⇒ 可阻断准入）；⚠️ **事后检测不得替代事前闸**（P-7b 只是逐调用断言，不承担准入）；② **覆盖面仍不扩大**：用户 2026-12-15 裁决的粒度（只管写不可达 + 残余风险接受）**不变** ⇒ 「读到未复述 / 非逐字改写」**不在** P-7 / P-8 的覆盖内，须被表述为**残余风险**；③ **P-8 取非致命而非致命**：真实效力依赖**视图隔离**（宿主依赖强、跨宿主不可移植）⇒ 若致命则 A 在 `plugin` 拓扑永久不可用（与 ADR-002 §1「plugin 默认 B」重叠而无增量）且把可移植的 P-7a 一并作废 ⇒ 定为**非致命 + 强制记录**（与 P-4 / P-6 同级）；④ **零新增面**：P-7 / P-8 复用既有载体与探针通道 | **`ADR-design-013`**（载体与判据形态 + 后果）+ `ADR-design-002` §4 表（P-7 / P-8 行）+ `design-e2e-patch-protocol` §5 / §4；⚠️ **D29 ② 的开放项由 `ADR-design-013` 结案**（原措辞作废） |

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
