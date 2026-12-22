# design E2E · 阶段校验矩阵

> 配套决策：`docs/adr/ADR-design-001-e2e-flow.md`
> 用途：规定**每个阶段**允许创建什么、允许跑哪些不变量、GATE 卡什么。解决「中间态跑全量校验器必然变红」的时序冲突。
> 谓词真源：本文涉及的判定式一律引用 `docs/architecture/design-e2e-predicates.md` 的编号（**P1–P10**），**不保留定义副本**。

## 1. 为什么必须子集化

现有 `validate.py` 面向**最终图**：I1 要求每个 REQ 有 `realizes` 入边，I2 要求 ADR/DESIGN/`selected_as`/`rejected_in` 齐备，I5 要求 CHOICE 非 `pending`，I7 要求已削弱硬需求必有 `relaxes`。这些在中间态**必然缺失**，直接跑全量校验会把合法中间态判死。

因此每阶段有独立的 `validate_stage(stage, graph)`：只跑该阶段可满足的子集 + 该阶段 GATE 条件。

## 2. 阶段表（已按复审意见修正）

| 阶段 | 执行者 | 允许创建 | 必须存在的入边 | 可跑的 I 子集 | 不可跑（延后） | 失败回退到 |
|---|---|---|---|---|---|---|
| S0 INTAKE | 内核 | SH, VOICE | — | 原话 span 保真 | — | 拒绝入库（要求重述原话） |
| S1 SPEC_DRAFT | Specifier | NEED, REQ, ASSUME, CHOICE（question/options.label/difference/**options[].impact[]**/deadline_stage/default_if_silent） | VOICE→NEED(`expresses`)、NEED→REQ(`refines`) | I0, I9, 原话保真 | I1(realizes)、I5、I2 | 同阶段重试 ≤2 轮 → 人工 |
| S1.5 CONSEQUENCE | Driver | `CHOICE.options[].consequence` | — | — | 除 consequence 外全部 | 回 S1（需求不清导致后果无法判断） |
| G1 | 内核 + 用户 | `CHOICE.chosen/status`（仅 `deadline_stage=GATE1` 者） | — | I0、I1(refines 分支)、I5(GATE1 子集)、I9 + G1 八条（I10 本阶段为空集） | I2、I7、I1(realizes) | **modify/reject → S1(rev+1)**，且 S1.5 后果作废重算 |
| S2 DRIVER | Driver | DRIVER, TENSION | REQ/ASSUME/EXT→DRIVER(`derives`/`conditions`/`obligates`) | I4, I10 | I6(serves)、I2 | 同阶段重试 ≤2 轮 → 人工 |
| S3 DIVERGE | Architect ×N | OPTION, `claims`, `serves` | OPTION→DRIVER(`claims`)、OPTION→NEED(`serves`) | I6 | I2、I7 | **I6 盲区（某 NEED 无候选承接）→ 再跑一轮 S3，或回 S1 谈范围**（S4 不产 `serves` 边，不能在此补；源方案范围环） |
| S4 EVALUATE | Evaluator | `assesses` 边、`CHOICE.recommendation`、FINDING、**内核物化的架构选型 CHOICE**（`add_node` + 四字段派生，见 `ADR-design-010` §1/§2） | DRIVER→OPTION(`assesses`) | 评估覆盖（按显式 assesses 边，见 §4）、I12 子集见 **P5.2**（S4 激活 ①② 与 ⑤ 的 `recommendation` 合取项、⑥⑦⑧）**；S4 内部分两子态**：**物化中**（`default_if_silent` 为空 ⇒ 载体未完整 ⇒ ⑥⑦⑧ 记 `skipped`、**不判**）与**物化完成**（判全集）——与 `design-e2e-patch-protocol.md` §3 的三步序列同表（同型先例：S1 的 draft 校验） | I2、I7 | 同阶段重试 → 人工 |
| G2 | 内核 + 用户 | `CHOICE.chosen/status`（`deadline_stage=GATE2` 者） | — | **按逐子句激活表（表体见 `docs/architecture/design-e2e-predicates.md` P5.1；决策见 `ADR-design-009` 决策一）** + G2 七条 | 见 **P5.1** 的「G2 关闭的子句」列 | **① 条件 6 失败（有削弱、无知情确认）→ 停在 G2 重新呈现并再请求确认；用户拒认 → 回 S1/G1 改需求或改选；连续 2 次无确认 → `BLOCKED`**（不计入驳回额度）。**② 决策冲突 → reopen 序列固定为 `S3 DIVERGE → S4 EVALUATE → G2`**（只回 S4 会让 OPTION 仍 stale 而下一次仍失败）；**仅 `Invalidated(c)`（P10）的 CHOICE 确认作废并重确认**（未受影响者保留旧确认，偏离 **D30**）；**CHOICE 不参与 stale 计算**（图内无入边指向 CHOICE，见 **P6**），其失效由「`Invalidated(c)` 确认作废」驱动；stale 集**全体**重算（含被取代的旧 OPTION），额度按「G1 冻结周期」计、回 G1 后重置；第二次仍冲突 → 接受推荐（推荐项自身不得触发条件 4）或回 G1 |
| S5 AUTHOR | Author | ADR, DESIGN, `selected_as`/`rejected_in`/`relaxes` | OPTION→ADR、ADR→DESIGN | I2 全量, I7, **I8 复跑**, **S5 被否归属检查**（§3.5） | I1(realizes) | **Author 本地缺陷（缺 mitigation / 漏 specifies）→ S5 内重试 ≤2 轮，不 reopen G2**；**决策冲突（violated 候选被 selected / relaxes 无确认记录 / relaxes 指向 EXT 支撑 REQ）→ reopen G2**；全部候选均违反硬约束 → 回 G1 谈范围（**不得以 `Proposed` 绕过**，见 `ADR-design-009` 决策三）；**D31 新增提交前拒批**：提交批含 `relaxes` 但信封缺/非法 `g2_rev`（或台账无有效 `gate_decision(gate=G2)` 事件）⇒ 域侧校验拒批（不回喂 K3）；回退去向 = 按 `ADR-design-009` 决策三 reopen 序列回 G2 取得有效 `gate_decision` 后再提交 |
| S6 STRUCT | Author | ELEM, SCENARIO, MS | DESIGN→ELEM(`decomposes`/`justifies`)、ELEM→REQ(`realizes`)、MS→REQ(`verifies`) | I1 全量, I2, I3, **I4**, I11 | — | **`realizes`/I4 失败 → 回 S5 补 DESIGN 分解**；结构不可行 → 回 G2 |
| S7 AUDIT | 内核 + Auditor | 无（只读图） | — | I0–I11 全量 + P5.2 激活的 I12/I13/I14（**不并入 J1–J7**，见 **ADR-design-005**） | — | **修正环 S7 → S6/S5**；需求级缺陷 → G1 |

**关于 J1–J7**：**`ADR-design-005` 已裁决：不并入 S7** —— S7 只跑 I0–I11 全量 + P5.2 激活的 I12/I13/I14；J1–J7 保持 `check_handoff.py` 的独立检查（下游 handoff 契约，由消费方显式调用），不进入 S7 报告或 `release_gate` 的 `blockers`。

**为什么必须有「失败回退到」列**：延后校验把一致性检查推到后面，如果后面失败没有合法出路，闸门就从「把关」变成「死锁」。源方案 §7.5 本来有三条回环（澄清环 / 范围环 / 修正环），本矩阵逐项继承，不得丢失。

## 3. 关键时序裁决（逐条回应复审）

### 3.1 把「后果生成」拆成 S1.5（G1 前置）

原方案存在**内部矛盾**：§2 拓扑把 G1 放在 S1 与 S2 之间，§4.5 却规定「S2 Driver 补 consequences」，而 schema 把 `options[].consequence` 设为必填。三者无法同时成立。

裁决：**新增 S1.5 CONSEQUENCE 子阶段**，由 Driver 在任何 GATE 之前补齐全部 CHOICE 的 consequences；S2 只产 DRIVER/TENSION。这样 G1 展示时后果齐备，SPEC_DRAFT 阶段允许 consequence 缺失。

### 3.2 中间态 draft schema，最终 graph schema 不动

S1 的 CHOICE 在 `consequence` 未填时无法通过最终 schema。裁决：定义**中间态 draft 校验**（`validate_stage("SPEC_DRAFT")` 只要求 `question/options[].label/difference/deadline_stage/default_if_silent`），`graph.schema.json` **保持不变**；draft 校验只在 runner 流程内**被调用**，其实现仍在 `workflow-transformer/design/validate.py`（见 `ADR-design-011` §1 边界表），不产出可通过最终 schema 校验的图。

### 3.3 G1 只检查 `deadline_stage=GATE1` 的 CHOICE

I5 在 G1 阶段只对 `deadline_stage=GATE1` 的 CHOICE 要求非 pending；混合类/技术类 CHOICE 可保留 `pending` 到 G2。这消除了「G1 跑全量 I5 却又允许 pending」的矛盾。

### 3.4 G2 不用区间简写，按逐子句激活

G2 的检查范围以**逐子句激活表**为准：**表体见 `docs/architecture/design-e2e-predicates.md` P5.1**（采用该表而非区间写法的决策与理由见 `ADR-design-009` 决策一）。**禁止用「I0–I6」这类区间写法描述 G2 范围**——区间会把已关闭的 I2 包含进去，造成自相矛盾。

### 3.5 G2 的「被否候选」必须在图内可判定，且不得跨标识空间比较

两个约束先摆清：

1. **`rejected_in` 边在 S5 才生成**，G2 时不存在。
2. **`CHOICE.options[].option_id`（`a`/`b`/`c`）与 `OPTION` 节点 id（`O-001`）是两个不相交的标识空间**，图里**没有** `selects` 边或字段把它们绑定（源方案 §5.2 曾列 `CHOICE ──selects──▶ OPTION`，未落地）。因此任何形如「`recommendation.option ≠ o`」的比较都是跨空间比较，**恒真、无判别力**，不得写入闸门。

裁决（不改 schema、不新增边）：

- **G2 侧**：只检查「被硬驱动因子判 violated 的候选**有依据、且展示面明确呈现其不可选**」。期望集 = **P2** `E_unselect(G)`，**求值图 `G` = 该 CHOICE 绑定的 gate 快照图**（唯一权威见 `docs/architecture/design-e2e-predicates.md` P2 的「求值图 `G`」行；⚠️ 按当前图求值会在 S5 `rejected_in` 生成后恒空 ⇒ 本条件静默真空，偏离 **D24**）；判定式为 `∀o ∀d：(o,d) ∈ E_unselect(快照图) ⇒ (assesses(d→o).note ≠ "" ∧ o ∈ 展示面「不可选」清单)`。注意量词顺序：是 `∀o ∀d (条件 ⇒ 义务)`，**不是** `∀o ∃d (条件 ⇒ 义务)`——后者恒真、无判别力。
- **S5 侧**：检查被否归属（此时 `rejected_in` 已存在）——判据见 **P2b**（`docs/architecture/design-e2e-predicates.md` §3）。
- **条件 4 第二合取的判定依据**：判定方 = 从**当前图**遍历得出的硬违反集（**P2c** `V_cur(当前图)`，与快照口径的期望集**刻意不同**：`rejected_in` 出现后 P2 收缩而 P2c 不收缩）；被判定方 = 「内核在 G2 渲染出的展示面集合」（走投影路径）。**两者必须走不同路径**，否则该断言只能测出渲染 bug，测不出图状态。
- **S5 的边界规则**：若**所有**候选都被硬约束违反，则「不得 `selected_as`」与 I2「每份 ADR 至少一条 `selected_as`」互斥。此时**唯一合法出路是回 G1 谈范围**；`Proposed` 降级**不是**出口——I2 对所有 ADR 状态都要求归属，降级不解除互斥。无解时终态 `BLOCKED` 交人工裁决（详见 `ADR-design-009` 决策三）。
- 源方案 §7.3 条件 4「G2 时 violated 候选已 rejected_in」**在 G2 不可判定**，本处置是对它的偏离，登记为 D8，归属 `ADR-design-009`。
- 若未来要恢复「G2 直接判候选去留」，需先落地 `selects` 绑定边 —— 那是新决策，须另立 ADR，不得由实施方自行加边。

### 3.6 G2 前置条件：已 chosen 选项削弱硬需求必须用户确认

> 本节的**权威定义**是 `ADR-design-009` 决策二的条件 6（含合取项 (a) 记录存在 + (b) 出现在冲突披露 snapshot）与决策三的模式表；本节只给动机与**指针**。两处不一致时以 ADR-009 为准。

源方案 I7 的补救是 Author 写一条 `relaxes` 边 —— 那是**模型替用户决定「这条硬需求可以放宽」**。若用户在 G2 选了某选项却不知道它削弱了自己的硬需求，这个决定权就悄悄从用户手里转移了。

G2 增加一条前置条件（**判据本体见 `ADR-design-009` 决策二条件 6**；本文不保留表达式副本）：

- 期望集（哪些冲突必须被知情）= **P1** `E_disclose`（唯一权威定义见 `docs/architecture/design-e2e-predicates.md` P1）；
- 确认准入（什么确认才算数）= **P4** `basis` 白名单；
- 披露载体的绑定键与一致性判据 = **ADR-design-008** §1/§3。

**「知情」的机判落点**：不是「有记录」就算。必须 `(a)` 记录存在 **且** `(b)` 该冲突出现在用户看到的那份快照里 —— 图内挂点为 `CHOICE.info_snapshot_hash`（graph schema 已有该字段）必须等于记录中的 `snapshot_hash`；**(b) 的披露列表内容结构由 `ADR-design-008` 定义（已 `Accepted`，2026-12-23）**；⚠️ 当前实现仍按上述等式做降级校验（放宽属后续 builder 实现）。再加 `(c)` basis 准入与 `(d)` 非 EXT 支撑。未确认不得进入 S5；S5 的 `relaxes` 只能记录已被确认的放宽，引用白名单见 **P4**。

### 3.7 G1 驳回回路与 S1.5 后果失效规则

源方案 §7.5 的 `G1 modify/reject → SPEC_DRAFT(rev+1)` 必须保留。由于 consequence 在 G1 前生成（S1.5），**需求一旦修改，S1.5 的后果即作废**：回 S1 后须重新进入 S1.5 重算受影响 CHOICE 的 consequences；受影响 CHOICE/REQ 标 `stale`，且在 S2 之前必须清除（G1 时刻图中尚无 DRIVER，故此处只可能涉及 CHOICE/REQ）。

### 3.8 S6 必须跑 I4

MS 在 S6 创建，而 I4 要求每个 MS 有 `verifies` 出边。若 S6 不跑 I4，未绑定判据的 MS 只会在 S7 全量时变红，而 S7 失败意味着架构文档与 ADR 已生成、修补代价最高。故 S6 的 I 子集加入 I4。

### 3.9 G1 展示面不含推荐

`recommendation` 由 S4 Evaluator 生成，位于 G2 之前。若 G1 展示推荐，就需要 S4 前移，违反「先冻结需求再发散方案」。裁决：**G1 展示「差异 + 不选则默认 + Top-3 猜测风险」，不展示推荐**；推荐属于 G2 展示面。原方案 §7.2「G1 展示面含推荐」与 §2 拓扑冲突，取舍**已由 `ADR-design-008` §7 裁决**（G1 展示面不含推荐；见 ADR 偏离登记 D1），本文据此执行。

### 3.10 S5 只要求 ADR→DESIGN，不要求 DESIGN→ELEM

ELEM 在 S6 创建。S5 的入边要求是 `OPTION→ADR`（selected_as/rejected_in）与 `ADR→DESIGN`（specifies）；`DESIGN→ELEM`（decomposes/justifies）在 S6 检查。

### 3.11 中间态 DecisionMatrix 不复用 `project.py`

`project.py` 生成推荐时读首个 ADR 的负面后果，S4 无 ADR。E2E 需独立 `project_stage()`，或在 S4 用 `provisional=true` 的占位 `top3_regrets` 由 S5 覆盖。选哪条由 `ADR-design-003` 决定。

## 4. GATE 条件与阻断判据

现有 `validate.py` 把低置信 NEED、候选不足、TENSION 未处置都记为 **WARN**，退出码只看 FAIL，不能直接当 GATE。每阶段 GATE 必须**逐条判定并阻断**。

**GATE 1（8 条）**：VOICE span 精确；NEED 三字段齐；REQ 有可验证 acceptance 且可上溯；低置信 NEED 与 `must_ask` 缺口=0；ASSUME 有依据与风险；`deadline_stage=GATE1` 的 CHOICE 非 pending；REQ≤30 且派生比≤3；无 stale。

**GATE 2（7 条）** —— **权威定义见 `ADR-design-009` 决策二（条件 1 的判据形状以 `docs/architecture/design-e2e-predicates.md` §10 的 P9 为准）**，此处只作摘要；条件 2–7 的口径不一致时仍以 ADR-009 为准：

1. OPTION≥2 且至少一对满足 **P9** `structural_difference`（**唯一真源见 `docs/architecture/design-e2e-predicates.md` §10**；本文只留指针，不保留表达式副本。第三维载体由 **ADR-design-012** 裁决为 `OPTION` 新增的 `data_ownership` 字段（必填、`minItems ≥ 1`））
2. `DRIVER` 非空，且每个 `(OPTION, DRIVER)` 对**恰好一条** `assesses` 边（缺失 / 重复 / impact 冲突均失败）
3. 每个 TENSION 的 `disposition.strip() ≠ ""`
4. 凡被硬驱动因子判 `violated` 的候选：`assesses.note.strip() ≠ ""`，且该候选出现在**内核签发的结构化「不可选清单」gate snapshot**（带 `graph_hash`，非 Markdown 匹配）。期望集 = **P2** `E_unselect(G)`，**求值图 `G` = 该事件绑定的快照图**（指派见真源 P2；按当前图求值即空 ⇒ 本条件静默真空，偏离 **D24**）；判定式为 `∀o ∀d：(o,d) ∈ E_unselect(快照图) ⇒ (assesses(d→o).note.strip() ≠ "" ∧ o ∈ 不可选清单)`。
   量词是 `∀o ∀d (条件⇒义务)`，不得写成 `∀o ∃d`（恒真）；清单由图遍历生成期望集、由展示面渲染另行核对，两者走不同实现以避免自证。
   （真实 `rejected_in` 归属在 S5 检查，见 §3.5 与 **P2b**）
5. `deadline_stage=GATE2` 的 CHOICE 非 pending，且 `chosen` **唯一命中** `options[].option_id`
6. **全部非 pending 的 CHOICE（含 G1 已决项）**：已 chosen 选项若 undermine 硬需求，须**四项同时成立**：`(a)` 内核签发记录存在、`(b)` 该冲突出现在 `CHOICE.info_snapshot_hash` 所指向的 `gate_decision` 事件的 `disclosed[]` 中，且该四元组与图侧 `E_disclose` 的期望集相等（**定义与集合口径见 P1**；008 未转 `Accepted` 前按降级口径验 `CHOICE.info_snapshot_hash` 非空且等于记录的 `snapshot_hash`）、`(c)` **basis 准入**（白名单见 **P4**）、`(d)` 被削弱 REQ **不由 EXT 支撑**（I8）。缺任一项即阻断，不得进 S5（权威定义见 ADR-009 决策二条件 6）
7. **按逐子句激活表全绿（表体见 `docs/architecture/design-e2e-predicates.md` P5.1，决策见 `ADR-design-009` 决策一）+ stale 集合为空（stale 定义见 **P6**）**（stale 由 `events.jsonl` 的 patch 序列与上游依赖计算，**不是**「信封 `base_graph_hash` ≠ 当前 `graph_hash`」，后者会永久恒红）

每条条件都要有对应的 E2E 反例（断言「该条件缺失时状态不前进」）。

## 5. 已知缺口（须在 E2E 中显式处理）

| 缺口 | 现状 | 影响 |
|---|---|---|
| 缺评补 `neutral` | `project.py` 找不到 `assesses` 就填 neutral；`check_artifacts` 只数格子数 | 「Evaluator 漏评」仍显示矩阵无空格 |
| 推荐取首个存活候选 | `project.py` 不读 `CHOICE.recommendation` | 矩阵、用户选择、ADR 可能互相矛盾但结构合法 |
| `serves.how` 被套话替换 | 图要求 `how`，投影读 `note` | 承接理由丢失，检查仍通过 |
| falsifier 不进双台账 | `ledger.py` 不展示，`handoff.py` 丢弃 | 「什么情况说明我理解错了」到不了用户与下游 |
| GATE 只认 FAIL | 低置信/候选不足/TENSION 未处置都是 WARN | 闸门可能把缺失误判为通过 |

§4 的 G2 条件 2 已要求「按源图 assesses 边计算覆盖」，部分缓解缺评缺口；其余由 `ADR-design-003` 裁决。**未处置前不能声称「结构绿灯 = 可用」。**
