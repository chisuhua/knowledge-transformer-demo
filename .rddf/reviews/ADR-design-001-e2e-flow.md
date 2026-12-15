# ADR-design-001 审稿报告

## 意图检查点

- 意图来源：用户明确要求「先梳理 design 的 E2E 过程，含 LLM，最终产出架构设计与 ADR」，并限定「暂不考虑 plan/exec」。范围边界可判定。
- 歧义 / slop / 边界情况：未单独调 metis——目标场景、终点产物、范围边界均由用户或方案给出；机制细节留待主题文档。
- 审查域：其他审查（项目内架构文档，非 `~/.config/opencode/**` 治理面）。

## 第 1 轮 oracle

- 判定：`REJECT`。
- 输入：ADR 全文（当时位于 `docs/architecture/`，审查中按用户约定移到 `docs/adr/` 并已告知）。

### 处置

| # | finding（归纳） | 处置 |
|---|---|---|
| 1 | 阶段顺序与 I1/I2/I5/I7 冲突，全量校验器不能用于中间态 | 补「阶段校验子集化」+ 主题文档 `design-e2e-stage-validation.md` |
| 1 | `project.py` 中间态读首个 ADR 负面后果 | 撤回「零改动」承诺；投影器处置交 ADR-design-003 |
| 1 | G1 选项 consequence 与 schema 必填冲突 | 见第 2 轮：新增 S1.5 子阶段 |
| 2 | 三构件不足：缺文档/ADR 投影器、patch 信封、执行完整性 | 补运行协议：runner + RoleExecutor、`RolePatchEnvelope`、原子提交、事件台账、`check_e2e` |
| 3 | GATE 把 WARN 当通过；缺评补 neutral 仍显示矩阵无空格 | GATE 逐条阻断；G2 条件 2 改为按源图 assesses 边计算覆盖 |
| 4 | 会话边界不是天然隔离；IntentBrief 不含 `chosen` | 补隔离契约（fresh session / allowlist / canary / 工具轨迹）+ AC7 |
| 5 | claims/serves.how/falsifier 接缝丢失；推荐取首个存活候选 | 补 AC8/AC9 + 接缝消费者矩阵 |
| 6 | `created_at` 污染下游 `inputs.hash`；handoff 与 S7 矛盾 | 拆 ADR-design-004/005；三种重放分层 |
| 7 | 选项 B 被过度否定、C 理由错误、D 不应称过渡 | 改写选项表：E 选定，A/B 正交后移 ADR-design-002 |
| 下一步 | 真实模型垂直切片后才转 Accepted | 写入「已知限制」，状态保持 Draft |

## 第 2 轮 oracle（复审，只验闭合）

- 判定：`REJECT`（复审仍不通过）。
- 已闭合：finding 4（隔离）、finding 7（选项理由）。
- 部分闭合：finding 1/2/3/5/6，并新增 B1/B2。

### 第 2 轮 finding 与处置

| # | finding | 处置 |
|---|---|---|
| 1 | G1 检查 S2 才生成的 consequence；schema 必填与「schema 不动」缺衔接 | 新增 **S1.5 CONSEQUENCE** 子阶段；定义中间态 draft 校验，最终 schema 不动 |
| 1 | G2 跑全量 I0–I11，但 I2/I7 在 S5 才有、`realizes` 在 S6 | G2 改为只跑 I0–I6；I2/I7 移到 S5，`realizes` 移到 S6 |
| 1 | G2 要求 S5 才生成的 `rejected_in` | G2 改查 Evaluator 拟拒绝集合与 recommendation 排除；真实 `rejected_in` 在 S5/S7 检查 |
| 1 | G1 跑全量 I5 又允许 pending | I5 在 G1 只查 `deadline_stage=GATE1` 者 |
| 1 | S5 要求 `DESIGN→ELEM`，但 ELEM 在 S6 | S5 只要求 `OPTION→ADR`、`ADR→DESIGN`；`DESIGN→ELEM` 移到 S6 |
| 2（B2） | 事件台账只记 `ops_count`，无法重放内核与用户写 | 事件改为记录**完整 ops + 前后图哈希 + `kernel_writes` 明细** |
| 3 | 缺评仍被 neutral 掩盖 | G2 条件 2 明确「按源图 assesses 边计算覆盖，投影 neutral 不算」 |
| 5 | 只有缺口登记，无字段级契约；falsifier 消费者未定 | 新增「接缝消费者矩阵」，定义 6 个字段的载体与断言方式；投影器禁止默认值兜底 |
| 6 | AC6 承诺逐字节与「未裁决只能近似」冲突；J1–J7 无条件要求 | AC6 限定为「ADR-design-004 未决前按近似验收」；S7 的 J1–J7 改为以 ADR-design-005 裁决为条件 |
| 6 | handoff 与 S7 关系不确定 | 同上一行；ADR 增「实施与发布前置依赖」章 |
| B1 | AC9 要求四项一致，阻断合法人工覆盖 | AC9 拆为「推荐一致」与「选择一致」两条；推荐允许被否决，不得重写推荐历史 |

## 第 3 轮 oracle（用户批准的预算例外，只验第 2 轮闭合）

- 判定：`REJECT`，但只剩 2 处残留。
- 已闭合：第 2 轮 finding 2、3、4、5、6(B1)、7(B2)、8、9。
- 部分闭合：finding 1（主 ADR 仍写「S2 生成」、patch 协议写 `CHOICE.consequences`）、finding 10（重放表仍承诺逐字节）。

### 第 3 轮处置

| # | 残留 | 处置 |
|---|---|---|
| 1 | `ADR:60` 仍写「由 Driver 在 S2 生成」 | 改为「S1.5 CONSEQUENCE 子阶段、G1 之前生成；S2 只产 DRIVER/TENSION」 |
| 1 | `patch-protocol:48` Driver 写集写 `CHOICE.consequences` | 改为 `CHOICE.options[].consequence`，并细化 Specifier 写集到字段级 |
| 10 | `projections:52` 投影重放仍承诺「去掉 created_at 后逐字节」 | 改为「ADR-design-004 未决前仅近似重放，不承诺逐字节；裁决后按规范化规则验收」 |

- 修复后已 grep 验证：无「在 S2 生成」残留，无「去掉 created_at 后逐字节」残留。

## 第 4 轮 oracle（定向复审，用户批准）

- 判定：`APPROVE`（仅就 2 处残留）。
- 残留 A（finding 1）：**已闭合** —— ADR:60 明确 consequence 由 Driver 在 S1.5、G1 前生成；patch-protocol:48 Driver 写集改为 `CHOICE.options[].consequence`，Specifier 写集同步细化，字段路径一致。
- 残留 B（finding 10）：**已闭合** —— projections:52 明确 ADR-design-004 未决前仅近似重放、不承诺逐字节；裁决后才按含派生 `inputs.hash` 的规范化规则验收。
- 未发现修复引入新矛盾。
- oracle 结论：ADR-design-001 **文档层面已达「可送 critic」状态**。

## 第 1 轮 critic（arch 档）

- 判定：`REJECT`，`mergeable: no`，`scope_exceeded: false`。
- 3 个 BLOCKER + 6 个 SHOULD_FIX + 3 个 NITS。

### BLOCKER 处置

| # | BLOCKER | 处置 |
|---|---|---|
| B1 | 单决策边界破裂：主题文档持有未登记的方向性决定（G1 展示面无推荐、G2 闸门强度弱化、投影器 fail-closed、落盘布局） | ADR 新增「**对源方案的偏离登记**」表 D1–D7，每条给归属；新增 ADR-design-007（落盘命名空间）、008（G1 展示面）、009（G2 闸门强度）；投影器 fail-closed 明确为**本文约束 5 的前提**，ADR-003 只裁决「改哪里」 |
| B2 | 延后校验无回流动线；I7 补救由 Author 代用户放宽硬需求；G1 驳回回路与 S1.5 失效规则缺失；S6 `realizes` 失败无出路；S3 I6 盲区 | 阶段表新增「**失败回退到**」列，逐阶段填值并继承源方案三条回环；G2 增条件 6「已 chosen 选项 undermine 硬需求须展示并用户确认」；新增 §3.6/§3.7 明确 G2 前置条件与 G1 驳回后 S1.5 后果作废重算 |
| B3 | G2 条件 4 引用图里不存在的「Evaluator 拟拒绝集合」，不可机判 | 改写为图字段+边可判定谓词：`∀o, ∃d: assesses(d→o).impact=violated ∧ d.kind=constraint ⇒ recommendation.option ≠ o`；§3.5 同步说明为何不用投影反推 |

### SHOULD_FIX 处置

| # | 项 | 处置 |
|---|---|---|
| 1 | 写集漏 `options[].impact[]`，I7 恒不触发 | patch-protocol 写集加入 `options[].impact[]` 归 Specifier，并说明理由 |
| 2 | 「schema/I0–I11/34 项不动」与子集化不相容 | 改为「语义不变、34 项保持绿；`validate.py` 允许按不变量拆分」，并把重构成本写入后果章 |
| 3 | S6 未跑 I4（MS 未绑判据只在 S7 红） | S6 子集加入 I4；阶段表入边补 `MS→REQ(verifies)` |
| 4 | ADR-006 问题陈述窄于源方案（缺跨角色异构） | ADR-006 扩为「Architect 内部 + Evaluator/Architect 跨角色」 |
| 5 | 产物落盘与治理目录重叠无决策 | 升为 ADR-design-007，偏离登记 D4 指向它 |
| 6 | Verification 章与签批判据脱钩 | 新增「各 AC 前置依赖与当前可验收性」表 + 「本文档自身签批判据」清单 |

### NITS 处置

- 交叉引用 §3.5 → §3.11（`project_stage`）；
- G1 行 I10 标注「本阶段为空集」；
- `realizes` 措辞统一为「S6 / 终态」。

## 第 2 轮 critic（复审，只验 BLOCKER 闭合）

- 判定：`REJECT`，`mergeable: no`，`scope_exceeded: false`。
- **B1 已闭合**（偏离登记 D1–D7 覆盖点名项，fail-closed 与 ADR-003 关系理清）。
- **B2 已闭合**（回退列逐阶段填值；四个延后项各有去向；§3.6/§3.7/§3.8 补齐；S5 不得 Author 自行补 relaxes 已封死）。
- **B3 未闭合**：替换谓词**恒真**——`recommendation.option` 取 `CHOICE.options[].option_id`（`a`/`b`），`o` 是 `OPTION` 节点 id（`O-001`），两空间不相交且图内无 `selects` 绑定边，故 `recommendation.option ≠ o` 永远成立，闸门空转。
- 未引入新 BLOCKER；另报 5 条 SHOULD_FIX、2 条 NITS。

### 第 2 轮处置

| 项 | 处置 |
|---|---|
| **B3** | 采用 critic 的**路径 B**（不改 schema）：G2 条件 4 改为「violated 候选须有 `assesses.note` 依据 + 列入展示面不可选清单」；`rejected_in` 归属校验移到 S5；新增偏离登记 **D8**，归属 ADR-design-009。§3.5 重写，明确「跨标识空间比较恒真、不得写入闸门」，并记录若未来要恢复需先落地 `selects` 边（另案（backlog：`selects` 边 ADR）） |
| SF1 | S1 阶段表「允许创建」补 `options[].impact[]`，与 patch 协议写集一致 |
| SF2 | 条数统一为 7：D2、AC3、§3.4 全部改为七条；D2 增记条件 4 偏离 |
| SF3 | `gate_decision` 增 `confirmed_conflicts[]`，并注明必填理由（否则无法区分知情确认与普通 approve） |
| SF4 | §3.7 的「stale DRIVER」改为「stale CHOICE/REQ」（G1 时刻尚无 DRIVER） |
| SF5 | D6 的失效指针 §3.9 改为指向阶段表及其说明段 |
| NIT1 | S3 回退改为「再跑一轮 S3，或回 S1 谈范围」（S4 不产 serves 边） |
| NIT2 | §3.6 量词限定为 `deadline_stage=GATE2` 且非 pending，G1 已决项注明「G2 重确认」 |

## 第 3 轮 critic（定向复审，用户批准，只验 B3）

- 判定：`APPROVE_WITH_CONDITIONS`，`mergeable: yes`，`scope_exceeded: true`。
- **B3 已闭合（实质）**：新谓词只引用图内字段与边（`assesses` 边、`impact`、`note`、`DRIVER.kind`、展示面），不引用投影产物；对现有样本图有区分力（`D-002`/`D-003` assess `O-003` 为 violated 且无 note ⇒ 该图不通过，证明非恒真）；G2/S5 分工无重叠无遗漏；D8 描述与归属准确。
- 未引入新 BLOCKER；B1/B2 未重开。

### 第 3 轮 SHOULD_FIX 处置（本轮范围内）

| 项 | 处置 |
|---|---|
| 1 公式量词歧义（`∀o∃d(P⇒Q)` 恒真） | §3.5 与 §4 条件 4 的公式统一改为 `∀o ∀d (条件 ⇒ 义务)`，并显式注明「不得写成 `∀o ∃d`」 |
| 2 S5 新增检查未登记执行点与失败去向 | S5 行补「S5 被否归属检查」到可跑列；失败回退列补该检查；新增边界规则：全部候选均违反硬约束 ⇒ 回 G1 谈范围或 ADR 降级 `Proposed`（否则与 I2「至少一条 selected_as」死锁） |
| 3 条件 4 第二合取可能自证恒真 | 明确判定方（图遍历期望集）与被判定方（内核渲染的展示面）**必须走不同路径** |
| 4 D2 与 D8 重复登记同一偏离 | D2 收敛为指针（条件 4 见 D8）；「无 `selected_as`」的收紧写入 D8 |

### 记入 backlog（`scope_exceeded: true`，本轮不返工）

- 建议 5：ADR 签批判据「GATE 条件全部可由图字段+边判定」字面会卡住条件 4/6（它们依赖 GATE 内渲染的展示面，非投影产物）。属既存措辞，记 backlog。
- 建议 6：接缝矩阵要求 `assesses.note` 全量非空，而 G2 条件 4 只要求 `violated ∧ constraint` 子集；当前样本 decision-matrix 0 处 note，缺口未登记。属既存不一致，记 backlog。
- 附带提醒（交实施）：`sample/graph.json` 的两条 violated 评估边无 `note`，新条件 4 下该图不通过 G2；实现 `validate_stage("G2")` 时需说明 fixture 的 `note` 约定。

## 预算与状态

- 已用：oracle 4 轮（末轮 APPROVE）；critic **3 轮**（第 3 轮经用户批准，判定 APPROVE_WITH_CONDITIONS / mergeable: yes）。
- **审查阶段收口**：无未闭合 BLOCKER。本轮 SHOULD_FIX 1–4 已修；scope_exceeded 的 2 条记 backlog。
- **ADR 状态保持 `Draft`**：真实模型垂直切片是转 Accepted 的硬前置，尚未执行。
- 关联 change 保持 `backlog: design-e2e-flow`。**

## 后续待办（交 planner / builder）

1. 真实模型垂直切片（AC1）——按 oracle 要求使用 fixture/prompt 之外的新需求，保留 `run_id`、raw、events、AC1–AC10 结果。
2. ADR-design-002 ～ 009 待立项裁决；其中 003（投影器处置）与 009（G2 闸门强度）直接影响实施形状。
3. `validate_stage` 需把 `validate.py` 按不变量拆分为可独立调用单元（语义不变，34 项回归保持绿）。
4. fixture 的 `note` 约定随 `validate_stage("G2")` 一并实现。
- **oracle 明确裁定**：真实模型垂直切片是**阻塞转 Accepted 的硬前置**，不是「Accepted 后的实施首关」。若要放宽，需用户明确修改验收门槛并同步 ADR「已知限制」与本报告。
- 切片要求：按 AC1 使用 fixture/prompt 之外的新需求，保留真实模型执行记录（`run_id`、raw、events、AC1–AC10 结果）。
