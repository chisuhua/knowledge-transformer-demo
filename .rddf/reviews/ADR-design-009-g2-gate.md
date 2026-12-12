# ADR-design-009 审稿报告

## 意图检查点

- 意图来源：ADR-design-001 偏离登记 D2 要求单独裁决「G2 闸门强度」。范围边界：只裁决 G2 强度与推迟项兜底，不碰模型架构（001）、G1 展示面（008）、投影器（003）。
- 审查域：其他审查（项目内架构文档）。

## 第 1 轮 oracle

判定：`REJECT`。

| # | finding | 处置 |
|---|---|---|
| 1 | **G2 冻结的选择与 S5 校验的候选无绑定**：`CHOICE.options[].option_id` 与 `OPTION.id` 不同空间、无 `selects` 边，故「G2 已冻结用户批准的候选」名实不符，ACR-001 的「选择一致」不可验证 | 承认为硬前置：新增 **ADR-design-010**；本文写明绑定未落地前不得声称冻结候选；AC7 显式禁止该宣称 |
| 2 | **「I0–I6」自相矛盾**：同时写「跑 I0–I6」与「I2 延至 S5」，而 I2 ∈ I0–I6 | 改为**逐子句激活表**（I0/I1-refines/I4-DRIVER/I5/I6/I8/I9/I10 激活；I2/I7 整条关闭；I3/I11 空集），并禁止再用区间简写 |
| 2b | AC1 的「只有 OPTION/DRIVER/assesses」夹具必违反 I4（DRIVER 需上游来源），按字面恒红 | AC1 改为「最小完整合法 G2 图（含 VOICE/NEED/REQ/CHOICE 及 DRIVER 来源边，仅缺 ADR/DESIGN/ELEM）」，另加「无 DRIVER 必须阻断」反例 |
| 3 | 回退只是阶段名，非可执行状态转换；所有 I2 失败都回 G2 会把 Author 本地缺陷升级为用户往返；「Proposed 降级」不是合法出口（I2 对所有状态都要求归属）；AC4 要求「重跑能收敛」不可保证 | 改为**有界状态机**：本地缺陷留 S5 重试 ≤2 轮；决策冲突才 reopen G2（rev+1、旧确认作废、S3/S4 标 stale、计入两次驳回额度）；删除 Proposed 绕过，唯一出口是回 G1 或 `BLOCKED`；收敛承诺降为「有界终止」 |
| 4 | 条件 6 未闭合分支：EXT 支撑的 REQ 禁止放宽但 G2 不跑 I8 ⇒ 用户可能确认法律不允许的放宽、S7 才失败；量词只覆盖 GATE2 而 I7 检查所有非 pending；defaulted/delegated/conditional 未规定；条件 4 与 6 在无绑定时相撞 | I8 明确在 G2 激活且 S5 复跑；量词覆盖全部非 pending CHOICE；确认为**内核签发记录**；绑定缺失的后果单列为 010 前置。defaulted/delegated 语义本文未展开，记为残留 |
| 5 | 七条条件仍有不可机判项：结构差异无 `structural_difference` 载体；无 DRIVER 时全覆盖 vacuous；`note`/`disposition` 无 minLength；「不可选清单」需结构化 gate snapshot；I5 不校验 chosen 命中 option_id | 条件表逐条改为可机判定义（`decomposition` 集合不等、DRIVER 非空且每对恰一条边、`strip()` 非空、结构化 gate snapshot、chosen 唯一命中、stale=`base_graph_hash` 失配） |
| 6 | `confirmed_conflicts` 只是线索不是闭环：缺 `chosen_option_id` 与匹配规则；`relaxes` 边无引用字段可承载；AC3 把必要条件写成充分条件 | 改为**精确集合等式**判定（所需放宽集合 = 有效确认集合 = 实际 relaxes 集合），AC3 枚举缺失/多余/错配/过期/非 approve/非内核签发/EXT 六类失败；并声明机判载体依赖 ADR-010，010 前不得声称防造假闭环 |
| 7 | **AC5 自指**：AC5 自身含被禁字样，朴素 grep 恒红 | AC5 改为断言校验器输出的激活子集字段与机器可读范围声明，明确不对 ADR 文本自身做 grep |
| 8 | 新增条件 6 只在本文已知限制承认，未同步 ADR-001 偏离表（该表声明「未登记即视为不存在」） | 已在 ADR-001 补登 **D9**（条件 6 新增）与 **D10**（`selects` 未落地） |
| 9 | 选项 B 被过度否定：「ADR 草稿前移」≠「用户确认最终 ADR」，且 G2 前已有矩阵与死因 | 选项表新增 **B′**（G2 前生成 Proposed ADR/DESIGN 预跑 I2/I7、S5 定稿）并记录为**未采纳的备选**及其代价，不再一句话排除 |
| 10 | 选项 C/D 的理由需修正（不是绝对不可逆；D 只在「投影自证」读法下成立） | 已改写：C 改为反馈成本论证；D 限定为循环验证读法，并指出与条件 4 第二合取同构 |

## 残留（本轮未闭合，交第 2 轮判定）

- `defaulted` / `delegated` / `conditional` 三种代决与超时路径下，「用户确认」的语义与是否等价仍需定义。
- 条件 1 用 `decomposition` 集合差异近似结构差异，语义准确性未证明。
- ADR-010 未起草，条件 4/6 与 AC3/AC7 的可验收性被其阻塞。

## 第 2 轮 oracle（定向复审）

判定：`REJECT`。#1/#7/#8/#9 已闭合；#2–#6 部分闭合；并指出本轮引入的 **2 个新 BLOCKER**。

### 新 BLOCKER 与处置

| # | 问题 | 处置 |
|---|---|---|
| 新1 | **stale 定义不可执行**：用「`base_graph_hash` ≠ 当前 `graph_hash`」判 stale ⇒ 任何一次成功提交都会让 stale 永久非空（闸门重新恒红），且 `base_graph_hash` 是信封级字段、图内无节点载体 | 改为由 `events.jsonl` 的 patch 序列计算：`节点 n stale ⇔ 存在晚于 n.last_written_patch 且修改其直接上游入边的提交`；给出**清零方式**（重算并提交后 last_written_patch 前移）与**初始态**（从未写入的节点不参与）；明确这是 runner 侧状态、不是图字段，故不需改 schema |
| 新2 | **结构差异被缩成单维度**：源方案允许「组件划分/通信机制/数据归属」任一不同，我只比 `decomposition` ⇒ 仅通信机制不同的合法候选被误杀 | 改为 `decomposition` 集合不等 **∨** `mechanisms` 集合不等；「数据归属」维度确认无图内载体，**不静默忽略**，登记为 ADR-001 偏离 **D11** 并归 ADR-010 载体扩展 |

### #2–#6 残留的同步处置

| # | 残留 | 处置 |
|---|---|---|
| 2 | ADR-001 D2 仍写被禁止的「I0–I6 + 七条条件」 | D2 改为逐子句激活表述，并显式写明「禁止区间写法（会把已关闭的 I2 包含进去）」 |
| 3 | 主题文档仍保留「全候选 violated 可降级 Proposed」旧出口 | 删除；统一为「唯一出路回 G1，无解终态 BLOCKED 交人工」 |
| 5 | 主题文档 §4 仍是旧判据（`note ≠ ""`、展示面清单、仅要求存在评估边、不校验 chosen 命中） | §4 七条改写为与 ADR-009 一致的机判定义（`strip()`、恰好一条、唯一命中、结构化 gate snapshot），并声明「两处不一致以 ADR-009 为准」 |
| 6 | 协议正文仍是旧三元组 | 补 `chosen_option_id / ext_supported / basis / graph_hash / snapshot_hash` + `kernel_issued`；示例与约束条目同步 |
| 4 | `defaulted` / `delegated` / `conditional` 语义缺失；条件 4 与 6 的优先级未定 | 新增**模式语义表**（四种 basis 的记录要求与允许出口；`silent_default` 不得作为削弱硬需求的确认依据；`conditional` 下 G2 不放行）；新增**优先级**：I8 绝对约束 > 条件 4（violated 不得被推荐/选中）> 条件 6（确认只解除 I7 记录要求，不解除硬约束违反；要变必须把 DRIVER.kind 从 constraint 改回 quality 并 reopen G2） |

## 预算与状态（第 2 轮后）

- 已用：oracle 2 轮（第 2 轮定向复审额度用尽）。
- critic（arch 档）第 1 轮结论见下节。
- 状态保持 `Draft`；关联 change `backlog: design-e2e-flow`。

## critic 第 1 轮（arch 档）

判定：`REJECT`，`mergeable: no`，`scope_exceeded: false`。

### BLOCKER

| # | finding | 处置 |
|---|---|---|
| **B1** | 决策一 I2 行两格互斥：激活列写「『每个 OPTION 已被归属』以外的无」（字面＝该子句激活），关闭列写「整条关闭」。按前者 G2 要查 `selected_as/rejected_in`（S5 才存在）⇒ **G2 恒红**，正是本文要消灭的失败模式 | 激活列改为「**无**」，关闭列「整条关闭」，落点写「**S5（含 OPTION 归属）**」，与 stage-validation 逐字对齐 |
| **B2** | stale 定义不可机判且存在恒红读法：写边（如 `assesses(D→O)`）若算「修改上游 D」，则 OPTION 在 G2 永久 stale ⇒ AC1 不可能通过；且未定义「写入/修改」边界、传播跳数、序号口径；:84 把边标 stale 与节点级定义类型不一致 | 给出精确定义：`touch(op)` 集合、`last_write(n)`、`upstream1(n)`、stale 谓词；**写边同时推进两端**（消除恒红）；传递性自然成立（无需声明多跳）；重算即清零（无自愈死角）；`seq` 取 `events.jsonl` 行序；reopen 的标 stale 对象改为**节点** |
| **B3** | 条件 6 的可执行性在元数据 / 风险 / 已知限制 / patch-protocol 四处口径不一（一会说被 010 阻塞、一会说可实现、限制里只列 AC3/AC7） | 统一为：**G2 侧不被 010 阻塞**（载体 `gate_decision.confirmed_conflicts[]` 已定），**S5 侧引用闭环被 010 阻塞**；条件 6 改为合取式 (a) 记录存在 ∧ (b) 出现在 snapshot 的冲突披露列表，并新增 AC3 反例「只有 (a) 无 (b) ⇒ 阻断」 |

### SHOULD_FIX（已处置）

| # | 项 | 处置 |
|---|---|---|
| 1 | reopen 只写 `→ EVALUATE`，与「S3/S4 标 stale 重算」冲突（只回 S4 则 OPTION 仍 stale，下次仍失败） | 重入序列固定为 **`S3 DIVERGE → S4 EVALUATE → G2`** |
| 2 | reopen 计数与源方案额度关系未定义；两处出口不一致；回 G1 后是否重置未写 | 明确：额度按「**G1 冻结周期**」计，回 G1 后重置为 0；两处出口统一为「接受推荐（推荐项自身不得触发条件 4）或回 G1」，收紧登记为 **D14** |
| 3 | 决策三失败类型表缺「G2 条件 6 失败」这一触发 | 新增该行为独立一行：停在 G2 重新呈现请求确认；不计驳回额度；连续 2 次无确认 → `BLOCKED` |
| 4 | §3.6 与条件 6 合取项不同（知情 vs 已记录），且 §4 的「以 ADR-009 为准」不覆盖 §3.6 | §3.6 顶部加权威声明并改为同一合取式；「知情」落点＝ `snapshot_hash` 指向的冲突披露列表可核对 |
| 5 | `self_approved` 三条硬条件无载体；`must_ask` 不在 graph schema | 定义为 `gate_decision.self_approval{...}` 子对象 + `snapshot_ref` 引用 **G1 冻结快照** |
| 6 | `delegated` 在 G2 的收紧未登记 | 新增偏离 **D15** |
| 7 | 条件 2 取 `assesses` 而 §7.3 字面是 `constrains`，未登记 | 新增偏离 **D13** |
| 8 | `relaxes` 白名单两文档不一致（hard 是否可用 self_approved） | 统一口径写入 ADR-009 决策三与 patch-protocol：hard 只认 `user_chosen`；soft 认 `user_chosen|self_approved`；EXT 一律不可；`silent_default` 一律不可 |

### NITS（已处置）

修订史叙述（「上一版的自相矛盾」）从决策正文移入本报告；已知限制的条件 1 措辞同步为「`decomposition ∨ mechanisms`」；I2 落点与 stage-validation 逐字对齐；本报告第 2 轮的「复审进行中 / critic 未启动」过期表述已改写为实际状态。

## 第 2 轮 critic（定向复审，预算末轮）

判定：`APPROVE_WITH_CONDITIONS`，`mergeable: yes`，`scope_exceeded: false`。**无 BLOCKER**；B1/B2/B3 与 SF1–SF8 全部判为已闭合。

| 残留 | 处置 |
|---|---|
| SF-A（高）§3.6 写 `basis ∈ {user_chosen, self_approved}`，与「硬需求削弱不可代批」矛盾 | 改为「hard 被削弱时 basis 只能 `user_chosen`；`self_approved` 仅限 soft；`silent_default` 一律不可」 |
| SF-B（高）条件 6 机判缺两个合取项 | 决策二条件 6 改为 **(a)∧(b)∧(c)∧(d)** 四项：记录存在、出现在披露列表（绑 `CHOICE.info_snapshot_hash`）、basis 准入、REQ 非 EXT 支撑；§4 摘要同步 |
| SF-C（高）「不被 010 阻塞」把 (a)(b) 当一个载体 | 元数据/风险/已知限制三处限定：010 只影响 (a) 的 S5 侧闭环；**(b) 的披露列表内容契约归 ADR-design-008**，008 未起草 ⇒ (b) 按降级口径（hash 等式）验收 |
| SF-D stale 宣称「不存在无法自愈」过头 | 增加显式 `stale_cleared` 事件覆盖 no-op 重算；宣称收窄为「提交 patch 或写 `stale_cleared` 后解除」 |
| SF-E CHOICE 无入边 ⇒ 永不 stale，但四处写「CHOICE 标 stale」 | 新增专章说明 `upstream1(CHOICE)=∅`；CHOICE 移出 stale 集，其失效由「旧确认作废」驱动；ADR-009 决策三行与阶段矩阵 G2 行同步 |
| SF-F 重算范围≠stale 集，旧 OPTION 成孤儿致条件 7 恒红 | 规定 reopen 必须重算 **stale 集全体**，每个节点要么写 op 要么写 `stale_cleared`；辅助路径 `remove_edge + rejected_in` 清理被否候选 |
| SF-G 双向边乒乓 stale | 声明 `tensions/conflicts_with/supersedes` 不参与传播，其一致性由条件 3 与 I3 保证 |
| SF-H 阶段矩阵缺「G2 条件 6 失败」出口 | G2 行「失败回退到」新增①：停在 G2 重呈现再请求确认；拒认→回 S1/G1；连续 2 次无确认→`BLOCKED`；不计驳回额度 |
| SF-I (b) 无载体 | 绑定到图内既有字段 `CHOICE.info_snapshot_hash == 记录.snapshot_hash` |
| SF-J `self_approval` 缺 `snapshot_ref`、命名不一 | 补 `snapshot_ref` 指向 G1 快照；统一 `must_ask_zero`，并注明源方案的 `must_ask = 0` 是描述性写法 |
| SF-K AC8 是否被 010 阻塞表述打架 | 明确：010 只拥有「优先级的图上表示」，闸门执行顺序本文已定，**AC8 现在可验收** |
| SF-L basis 与 `CHOICE.status` 枚举不覆盖 | 新增映射表：`self_approved` **无合法 status**，只存在于事件台账，图内仍写 `defaulted`；图内表示归 ADR-010 |
| SF-M ADR-001 未决项漏 010 | 改为「ADR-design-002 ～ 010」，并注明 008/010 尚未起草 |
| NIT | `touch` 补入 `kernel_writes/status_set`；stale 定义标注为规范性块；「v1.1 已改判」保留为背景指针 |

- critic 判定「本轮未引入新 BLOCKER」，且明示可推进。

## 预算与状态

- 已用：oracle 2 轮 + critic 2 轮（**双额度均用尽**）。
- 结论：`APPROVE_WITH_CONDITIONS` / `mergeable: yes`。残留 SHOULD_FIX 全部处置；`defaulted/delegated` 的图内表示与披露列表内容契约分别交由 ADR-010 / ADR-008。
- 状态保持 `Draft`；关联 change `backlog: design-e2e-flow`。
