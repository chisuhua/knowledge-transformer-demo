# ADR-design-009 · G2 闸门强度：逐子句激活表 + 有界回退状态机

## 元数据

| 项 | 值 |
|---|---|
| Status | Draft |
| Date | 2026-12-12 |
| Author | architect session（本仓库） |
| Parent | `ADR-design-001`（偏离登记 D2/D8/D9/D10/D11 指向本文） |
| 关联 change | backlog: design-e2e-flow |
| 硬前置 | `ADR-design-010` — 仅阻塞 **S5 侧 `relaxes`→确认记录的引用闭环**。G2 侧条件 6 的 **(a) 记录载体**已在 `gate_decision.confirmed_conflicts[]` 落地、不被 010 阻塞；**(b) 冲突披露列表的内容契约**由 `ADR-design-008` 定义，**008 未起草 ⇒ (b) 半边在 008 前不可验收**（008 未起草时按降级口径：仅验 `CHOICE.info_snapshot_hash` 非空且等于记录中的 `snapshot_hash`） |
| AC 映射 | 本文 Verification 章 AC1–AC8 |
| 审稿报告 | `.rddf/reviews/ADR-design-009-g2-gate.md` |

## 背景与问题

源方案 §7.3 的 G2 条件 6 要求「十二条不变量通过」，但有三类子句在 G2 时刻结构上不可能满足：I2 需 ADR/DESIGN/`selected_as`/`rejected_in`（S5 才生成）、I7 需 `relaxes`（S5）、I1 的 `realizes` 分支需 ELEM（S6 才建）。结果只有两种：闸门恒红，或「十二条通过」成为假宣称。

本文用**逐子句激活表**取代区间写法，并把回退写成有界状态机。

## 决策一：G2 的不变量按子句激活

| 不变量 | G2 激活的子句 | G2 关闭的子句 | 关闭部分的落点 |
|---|---|---|---|
| I0 出处 | 全部（NEED 三态出处） | — | — |
| I1 覆盖性 | `NEED→REQ(refines)` | `REQ←ELEM(realizes)`、`ELEM.source_reqs ↔ realizes` | S6 |
| I2 依据性 | **无** | **整条关闭** | **S5（含「每个 OPTION 必须被 `selected_as`/`rejected_in` 归属」）** |
| I3 闭合性 | **无（空集）** | 全部（`exposes/consumes/depends_on` 均需 ELEM） | S6 |
| I4 来源性 | DRIVER 可上溯 REQ/ASSUME/EXT | MS 有 `verifies` | S6 |
| I5 归属性 | 全部非 pending 的 CHOICE（G1 已决 + GATE2） | — | — |
| I6 意图承接 | 每个 NEED 有 `serves` | — | S3 当阶段即拦 |
| I7 约束一致性 | **无** | 整条关闭（需 `relaxes`） | S5 |
| I8 外部约束 | EXT 有 citation；EXT 支撑的 REQ **不得被确认放宽** | 与 `relaxes` 边相关的分支 | S5 复跑 |
| I9 主体归属 | 全部 | — | — |
| I10 可测性 | DRIVER measurement | — | — |
| I11 资产来源 | **无（空集）** | 全部（需 ELEM） | S6 |

禁止用「I0–I6」这类区间写法描述 G2 范围：区间会把已关闭的 I2 包含进去。

## 决策二：七条 G2 条件的机判定义

| 条件 | 机判定义 |
|---|---|
| 1 结构差异 | 至少一对 OPTION 满足**任一维度**集合不相等：`decomposition`（组件划分）或 `mechanisms`（通信机制）。数据归属维度无图内载体，已登记为收窄（D11） |
| 2 评估全覆盖 | `DRIVER` 非空；每个 `(OPTION, DRIVER)` 对**恰好一条** `assesses` 边（缺失 / 重复 / impact 冲突均失败）。注：源方案 §7.3 条件 2 字面写 `constrains`，v1.1 已改判为 `assesses` 但 §7.3 未同步，该偏离登记为 **D13** |
| 3 TENSION 处置 | `disposition.strip() ≠ ""` |
| 4 violated 候选 | `∀o ∀d：(assesses(d→o).impact=violated ∧ d.kind=constraint) ⇒ assesses(d→o).note.strip()≠"" ∧ o ∈ 不可选清单`。清单 = 内核签发、带 `graph_hash` 的结构化 gate snapshot 记录；期望集由图遍历独立生成，与被渲染的展示面走不同实现，避免自证 |
| 5 GATE2 选择已决 | `deadline_stage=GATE2` 的 CHOICE 非 pending，且 `chosen` **唯一命中** `options[].option_id` |
| 6 冲突须知情确认 | 覆盖**全部非 pending 的 CHOICE（含 G1 已决项）**。机判合取项**四项全需成立**：`(a)` 存在内核签发记录 `{choice, chosen_option_id, req, effect, ext_supported, basis, graph_hash, snapshot_hash}`；`(b)` 该冲突项出现在本次 gate snapshot 的「冲突披露」列表中，且与 `CHOICE.info_snapshot_hash` 一致（`(b)` 的**列表内容结构**由 ADR-design-008 定义，008 未落地前 `(b)` 仅能验 `info_snapshot_hash` 非空且等于记录中的 `snapshot_hash`）；`(c)` **basis 准入**——被削弱 REQ 为 `strength=hard` 时只接受 `basis=user_chosen`，`silent_default` 与 `self_approved` 一律不算确认；`(d)` 该 REQ **不由 EXT 支撑**（I8 绝对约束，法规不因确认而失效） |
| 7 激活子集全绿 + stale 为空 | 按决策一激活表逐条跑；stale 见下方定义 |

### stale 的定义（可机判，且不会恒红）

载体：`events.jsonl` 的**行序** `seq`（不用 `ts`，避免同刻乱序）。本文的 stale 是 **runner 侧节点级状态，不是图字段**，因此不需要改 schema。

```
touch(op) = { 被 set_field 的节点 }
          ∪ { add_edge / remove_edge 的 from 端点, to 端点 }
          ∪ { add_node 的新节点 }
          ∪ { kernel_writes / status_set 触及的节点 }

last_write(n) = max{ seq(op) : n ∈ touch(op) }   （无则记 0）

upstream1(n) = { m : 当前图中存在**单向依赖边** m → n }

n 为 stale ⇔ ∃ m ∈ upstream1(n)：last_write(m) > last_write(n)
```

> 以上为**规范性机判定义**（非示意）。四条约束：

1. **写边即同时推进两端**：S4 新增 `assesses(DRIVER→OPTION)` 使 `last_write(OPTION)` 与 `last_write(DRIVER)` 同 seq 前移，因此不会把刚被评估的 OPTION 判为 stale（这正是恒红陷阱）。
2. **传递性自然成立**：`X→Y→Z` 中 X 被改后，Y 因 `last_write(X)>last_write(Y)` 为 stale；Z 的 upstream1 是 Y，`last_write(Y)` 未推进 ⇒ Z 同样 stale。无需声明多跳传播。
3. **双向边不参与传播**：`tensions`、`conflicts_with`、`supersedes` 这类**同对节点双向语义**的边不计入 `upstream1`，否则「改 TENSION 的 disposition」与「改 DRIVER」会互标 stale 且永不清零。这三项的一致性由条件 3（`disposition` 非空）与 I3（无环）保证，不靠 stale 机制。
4. **清零有显式载体**：重算若产生 patch，`last_write` 前移即自愈；若重算结果与现值相同（**no-op，不产生 op**），必须写事件 `{"event":"stale_cleared","node":n}` 显式清除。**本文不宣称「不存在无法自愈的 stale」**，只宣称「重算并提交 patch、或写 `stale_cleared` 后解除」。

### CHOICE 不参与 stale 计算

图内**没有任何边以 CHOICE 为 `to` 端点**（`validate.py:40-68` 的 ETYPE 与 graph schema 边枚举均可核对）⇒ `upstream1(CHOICE) = ∅`，CHOICE 永远不会被公式判为 stale。因此：

- reopen 时**不得**把 CHOICE 列入 stale 集（列了也无法实现）；
- CHOICE 侧失效由「**旧 `confirmed_conflicts` 全部作废**」驱动，与 stale 机制**并列**、互不替代；
- 需要 stale 的只是有入边依赖的节点（OPTION / DRIVER / REQ / NEED / ELEM / MS / DESIGN）。

### reopen 的重算范围必须覆盖 stale 全集

stale 集由公式算出，**不等于**「本次决策涉及的候选」。被取代但未删除的旧 OPTION（ops 只有 `add_node/add_edge/set_field/remove_edge`，无节点删除）会在 S4 重写 `assesses(D→O_new)` 后变 stale（其上游 DRIVER 的 `last_write` 前移）。只重算新候选 ⇒ 旧 OPTION 永久 stale ⇒ 条件 7 恒红。

**必须实现其一**：

- **(i) 主路径**：reopen 后对 **stale 集全体**重算，每个节点要么产生写 op、要么写 `stale_cleared`；
- **(ii) 辅助**：用户已明确否掉某旧候选时，`remove_edge(assesses(D→O_old))` + 为 `O_old` 补 `rejected_in` 归属，使其退出矩阵与覆盖计算。

### 类型一致

stale 只标注**节点**；reopen 的表述统一为「`assesses` 的两端节点（DRIVER、OPTION）标 stale」，不存在「边标 stale」。

### 条件 4 与条件 6 的优先级

- 条件 4 管 **OPTION × 硬 DRIVER**（评估层违反），条件 6 管 **CHOICE × 硬 REQ**（价值层削弱）：维度不同，互不替代。
- 冲突时顺序：**I8 绝对约束（EXT 支撑的 REQ 不可放宽）> 条件 4（violated 即不得被推荐/选中）> 条件 6**。
- 即**用户确认不能把「违反硬驱动因子」的候选变成可选**。若确需如此，唯一路径是把该 DRIVER 的 `kind` 从 `constraint` 改为 `quality` —— 这是一次决策变更，必须 reopen G2。
- 上述优先级在图上的可判定表达归 `ADR-design-010`。

## 决策三：回退是有界状态机

| 失败类型 | 触发点 | 处置 | 边界 |
|---|---|---|---|
| Author 本地缺陷 | S5（缺 mitigation、漏 `specifies`、字段格式） | 留在 S5 重试 ≤2 轮 | 不 reopen G2，不消耗用户额度 |
| **G2 条件 6 失败** | **G2**（存在 undermine hard 的已选选项，但无知情确认记录） | **停在 G2**，展示面重呈现并再次请求确认；用户拒认 → 回 S1/G1 改需求或改选 | 不计入「驳回两次」额度（它是缺确认，不是否决方案）；连续 2 次无确认 → `BLOCKED` |
| 决策冲突 | S5（violated 候选被 `selected_as`；`relaxes` 无确认引用；`relaxes` 指向 EXT 支撑的 REQ） | **reopen 序列固定为 `S3 DIVERGE → S4 EVALUATE → G2`**；快照 `G2.rev+1`；旧 `confirmed_conflicts` 全部作废；按 stale 定义标记**并重算 stale 集全体**（OPTION/DRIVER/REQ/NEED 等有入边依赖的节点；**CHOICE 不参与 stale**，其失效由「旧确认作废」驱动） | 计入源方案 §7.5 的「G2 最多两次驳回」；第二次仍冲突 → 回 G1 谈范围。**回 G1 后 G2 额度重置为 0**（源方案 §7.5 令 G1 驳回不限次，故本 ADR 明确：额度按「G1 冻结周期」计数，一个周期内最多两次） |
| 需求级冲突 | S5（**全部**候选均违反硬约束） | 回 G1 谈范围；`Proposed` **不是**出口（I2 对所有状态的 ADR 都要求归属，降级不解除互斥） | 无解时终态 `BLOCKED`，交人工裁决 |

源方案 §7.5 第二次驳回的出口是「接受推荐 **或** 回 G1」；本文**收紧为仍保留两个出口**，但「接受推荐」要求推荐项自身不触发条件 4（否则等于让恒 violated 的候选绕过闸门）。这是一次有意收紧，登记为 **D14**。

**收敛承诺只到「有界终止」**：可修夹具有界收敛；不可满足夹具有界阻断并升级人工。不承诺所有回退都能成功。

### 四种模式下的「确认」语义

| 模式 | 触发 | 确认记录要求 | 允许的出口 |
|---|---|---|---|
| `user_chosen` | 用户当场作答 | 正常内核签发记录 | 通过 |
| `silent_default` | 用户未答、按 `default_if_silent` 生效 | 记录 `basis: "silent_default"` + `default_if_silent` 快照哈希 | **仅当该默认选项不削弱任何硬需求**时通过；削弱则必须 reopen G1 求答 |
| `self_approved` | 用户明示「你全权决定」（delegated 档） | 记录 `basis: "self_approved"` + 子对象 `self_approval{must_ask_zero:true, assumptions_le_5:true, all_high_confidence:true}`；`must_ask` 取自 **G1 冻结快照**（图 schema 无该字段，见 `spec.schema.json`） | 可代决技术类冲突；**削弱硬需求的冲突不可代批**（源方案 §4.6 高风险条目） |
| `conditional` | 长期不回但想推进 | 无确认记录 | G2 **不放行**；允许产出 `Proposed` ADR 起草下游，但条件 6 未满足时禁止进入 S6 之后的文档定稿 |

注 1：源方案 §7.4 的 `delegated` 档在 G2 原本无附加条件即可自批；本文对 G2 追加「三条硬条件 + 硬需求削弱不可代批」，属实质收紧，登记为 **D15**。
注 2：`self_approval` 子对象必须完整：`{must_ask_zero, assumptions_le_5, all_high_confidence, snapshot_ref}`，其中 `snapshot_ref` 指向 G1 冻结快照（`must_ask` 不在 graph schema 中，只能从快照取）。字段命名统一用 `must_ask_zero`（图内无 `must_ask`，源方案 §7.4 的「`must_ask = 0`」是描述性写法）。

**`basis` 与图内 `CHOICE.status` 的映射（二者不是一套枚举）**

| `basis` | 可写入的 `status`（`common.schema.json` 枚举为 `pending|user_chosen|defaulted`） | 说明 |
|---|---|---|
| `user_chosen` | `user_chosen` | 直接对应 |
| `silent_default` | `defaulted` | 直接对应 |
| `self_approved` | **无合法值可写** | 写 `defaulted` 会把系统代决误记成用户默认；写 `self_approved` 违反 schema。因此 `self_approved` **只存在于事件台账的确认记录中**，图内 `status` 仍写 `defaulted`，并靠事件的 `basis` 与 `self_approval` 证据区分性质。**该图内表示（新增 status 值或字段）归 `ADR-design-010`**；010 前不得在图里伪装 |

### `relaxes` 可引用的 basis 白名单（唯一口径）

| 被放宽的 REQ | 可引用的 basis |
|---|---|
| `strength = hard` | **仅 `user_chosen`** |
| `strength = soft` | `user_chosen` 或 `self_approved` |
| 任何（EXT 支撑的 REQ） | **不可放宽**（I8 绝对约束） |

`silent_default` 不得作为任何 `relaxes` 的依据。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| **A. 逐子句激活 + 有界回退（选定）** | 采纳 | 每条检查落在它可满足的时刻；口径不含糊；回退可执行且必然终止 |
| B. G2 跑全量十二条 | 否决 | I1(realizes)/I3/I11 需要 ELEM（S6 才建），即使 ADR 前移也无法在 G2 满足 |
| B′. ADR 草稿前移为 `Proposed`，G2 预跑 I2/I7，S5 定稿 | 未采纳，记录为备选 | 能减少晚期往返；代价是 Author 在用户拍板前影响决策、驳回后草稿需重生成；仍需 S6 才能跑 realizes，不解决全部问题 |
| C. 取消 G2，只在 S7 审计 | 否决 | 硬需求冲突与不可归属候选被推迟到文档生成之后，且绕过 G2 的知情确认；反馈成本最高 |
| D. 用投影的「拟拒绝集合」补强 | 否决（限定读法） | 投影自行决定集合再自证是循环验证；若由独立图遍历生成期望集核对投影，则与条件 4 同构，不构成额外选项 |

## 后果 / 代价

**正面**：G2 不再假宣称「十二条通过」；激活表精确到子句；stale 有可机判定义且不恒红；回退区分本地缺陷与决策冲突。

**负面**：G2 与 S5 之间存在真实信息缺口（候选未绑定），必须显式承认；逐子句表需随每条新不变量维护；stale 计算依赖事件台账的完整性。

**风险**：
- 条件 6 的 **G2 侧已可实现**（载体为 `gate_decision.confirmed_conflicts[]`）；**S5 侧不可闭环**——`relaxes` 边只能携带 `note`，无引用字段。因此 010 落地前只能验「G2 知情确认已发生」，不能验「S5 写的 relaxes 确实对应那条确认」。
- 条件 1 只覆盖两个维度，是近似（D11）。
- 有界回退会让部分项目在额度耗尽后 `BLOCKED`，这是期望行为，需在交付说明中明确。

## Verification（前瞻判据）

- [ ] **AC1** 最小完整合法 G2 图（含 VOICE/SH/NEED/REQ/ASSUME/CHOICE 及 DRIVER 的来源边，仅缺 ADR/DESIGN/ELEM）通过 G2；且按本文 stale 定义计算，OPTION 集合**不**为 stale（防恒红判定实验）。
- [ ] **AC2** 「无 DRIVER」图被条件 2 阻断；缺 `assesses`、重复冲突边、空白 `note`、空白 `disposition`、`chosen` 未命中 option_id 各有一个反例。
- [ ] **AC3** 条件 6 的正反例：**只有确认记录 (a) 而无冲突披露列表 (b)** ⇒ 阻断；(a)+(b) 齐备 ⇒ 通过。
- [ ] **AC4** Author 本地缺陷不 reopen G2；决策冲突按 `S3→S4→G2` 序列重入且旧确认作废、受影响节点标 stale 并可在重算后清零。
- [ ] **AC5** reopen 计数按「G1 冻结周期」计，回 G1 后额度重置；两次用尽 → `BLOCKED` 或回 G1，不死循环。
- [ ] **AC6** 校验器输出含机器可读的「激活子集」字段；任何肯定性宣称不得出现「G2 十二条不变量通过」。断言对象是校验器输出字段，**不对 ADR 文本做朴素 grep**。
- [ ] **AC7** `relaxes` 引用白名单可判定：hard 只认 `user_chosen`；soft 认 `user_chosen|self_approved`；EXT 支撑一律拒绝；`silent_default` 一律拒绝。
- [ ] **AC8** 条件 4/6 优先级可判定：`assesses` 显示 violated 的候选，即使存在用户确认记录，仍不得成为推荐或被 `selected_as`。

## 已知限制

- **被 ADR-010 阻塞**：S5 侧 `relaxes`→确认记录的引用闭环（对应 AC7 的 S5 半边、以及 ADR-001 AC9 的跨空间「选择一致」）。G2 侧条件 6（AC3）**不被阻塞**。
- 条件 1 是近似判定（`decomposition ∨ mechanisms`），D11 已登记。
- **本文不裁决**「G1/G2 展示面的具体形态」（`ADR-design-008`）与投影器实现（`ADR-design-003`）。条件 6 的 **(b) 冲突披露列表内容契约依赖 ADR-008**，而 **008 尚未起草** —— 它与 010 并列构成条件 6 的未闭环半边：008 前只能按上面的降级口径验 `(a) + info_snapshot_hash` 一致。
- **`ADR-design-010` 只拥有「条件 4/6 优先级在图上的表示」**；本文决策二已确定的闸门执行顺序（`I8 > 条件4 > 条件6`）**现在就可验收**，AC8 不被 010 阻塞。
