# ADR-design-009 · G2 闸门强度：逐子句激活表 + 有界回退状态机

## 元数据

| 项 | 值 |
|---|---|
| Status | **`Accepted`**（2026-12-25 转正批次：转正判据 = Verification AC1–AC8 的落地证据对账 + 硬前置现状（本文无独立「签批判据」小节）。**Accepted = 决策生效，不等于 Verification AC1–AC8 已勾选** —— 复选框保持 `[ ]`；逐 AC 覆盖与**未覆盖子句**见 `.rddf/reviews/ADR-design-009-acceptance-review.md`；转正审稿（oracle → critic）同该报告） |
| Date | 2026-12-12 |
| Author | architect session（本仓库） |
| Parent | `ADR-design-001`（偏离登记 D2/D8/D9/D10/D23 指向本文；**D11 由 ADR-design-012 闭合**） |
| 关联 change | `design-gate-machine`（**已实施并归档** 2026-12-21；归档目录 `openspec/changes/archive/2026-12-21-design-gate-machine/`）+ `design-s7-release-gate`（**已实施并归档** 2026-12-21；归档目录 `openspec/changes/archive/2026-12-21-design-s7-release-gate/`）；源 improvement `.rddf/improvements/design-e2e-flow.md` |
| 硬前置 | `ADR-design-010`（**已 `Accepted` 2026-12-14**，`design-adr010-carrier` 2026-12-15 归档）— **原阻塞**：**S5 侧 `relaxes`→确认记录的引用闭环**（闭环判据在 **S7** 执行，见 P5.2）；**2026-12-25 转正时已解除**（机制 / I13 / S7 / D31 已随 `design-s7-release-gate` 2026-12-21 归档落地；正例仅合成台账、真实通路无 G1/G2 未取证）。G2 侧条件 6 的 **(a) 记录载体**已在 `gate_decision.confirmed_conflicts[]` 落地、不被 010 阻塞；**(b) 冲突披露列表的内容契约**由 `ADR-design-008`（**已 `Accepted`**，2026-12-23）定义 ⇒ (b) 半边不再缺落点；⚠️ **2026-12-23 同步**：条件 6 的 (b) 半边**已按正式口径落地**（`disclosed[]` 四元组与**事件快照图**上的 `E_disclose` 期望集相等 ⇒ `G2_COND6_B`；降级口径只验 `info_snapshot_hash` 非空且等于 `snapshot_hash` 的形态已被替换） |
| 谓词真源 | `docs/architecture/design-e2e-predicates.md` — 本文涉及的判定式（`E_disclose` / `E_unselect` / `verdict` / `basis` 白名单 / 阶段激活表 / `stale` / 定义 D / 条件 1 判据形状）**一律只引用编号 P1–P10，不重述定义式** |
| AC 映射 | 本文 Verification 章 AC1–AC8 ↔ 已归档 change（`design-gate-machine` 18/18 pass、`design-s7-release-gate` 11/11 pass）的 AC；**非一一对应**，逐 AC 覆盖与未覆盖子句见 `.rddf/reviews/ADR-design-009-acceptance-review.md` |
| 审稿报告 | 起草：`.rddf/reviews/ADR-design-009-g2-gate.md`；转正：`.rddf/reviews/ADR-design-009-acceptance-review.md` |
| 验收证据 | `.rddf/reviews/design-gate-machine-verify.md`（18/18 pass）、`.rddf/reviews/design-s7-release-gate-verify.md`（11/11 pass）、`.rddf/reviews/adr-008-cond6b-rawdir-verify.md`（条件 6(b) 正式口径）、`.rddf/reviews/design-adr010-carrier-verify.md`；逐 AC 覆盖与未覆盖子句见转正审稿报告 |

## 背景与问题

源方案 §7.3 的 G2 条件 6 要求「十二条不变量通过」，但有三类子句在 G2 时刻结构上不可能满足：I2 需 ADR/DESIGN/`selected_as`/`rejected_in`（S5 才生成）、I7 需 `relaxes`（S5）、I1 的 `realizes` 分支需 ELEM（S6 才建）。结果只有两种：闸门恒红，或「十二条通过」成为假宣称。

本文用**逐子句激活表**取代区间写法，并把回退写成有界状态机。

## 决策一：G2 的不变量按子句激活

**决策**：G2 的检查范围用**逐子句激活表**描述，**禁止**用「I0–I6」这类区间写法——区间会把已关闭的 I2 包含进去。

**表体真源**：`docs/architecture/design-e2e-predicates.md` **P5**（P5.1 = I0–I11 的逐子句激活；P5.2 = 新增不变量的激活阶段）。**本文只保留决策与理由，不保留表格副本**（谓词重复是本轮 ADR-008/010 多轮返工的共性根因，见真源文档 §0）。

新增不变量的激活阶段摘要（详见 P5.2）：**I12** = S4 激活 ①② 与 ⑤ 的 `recommendation` 合取项、⑥⑦⑧；`chosen` 合取项与 ③④⑨ 在 G2 之后激活全部（ADR-010 §4）；**I13** = 仅 S7 终态（ADR-010 §4）；**I14** = G1 / G2 / S7 复跑（ADR-008 §3）。

## 决策二：七条 G2 条件的机判定义

| 条件 | 机判定义 |
|---|---|
| 1 结构差异 | 至少一对 OPTION 满足 **P9** `structural_difference`（**唯一真源见 `docs/architecture/design-e2e-predicates.md` §10**；本文只留指针，**不保留表达式副本**）。第三维的载体 = **`OPTION` 节点新增的 `data_ownership` 字段**（必填、`minItems ≥ 1`），由 **ADR-design-012** 裁决（偏离 **D23**；**D11 由该 ADR 闭合**） |
| 2 评估全覆盖 | `DRIVER` 非空；每个 `(OPTION, DRIVER)` 对**恰好一条** `assesses` 边（缺失 / 重复 / impact 冲突均失败）。注：源方案 §7.3 条件 2 字面写 `constrains`，v1.1 已改判为 `assesses` 但 §7.3 未同步，该偏离登记为 **D13** |
| 3 TENSION 处置 | `disposition.strip() ≠ ""` |
| 4 violated 候选 | 期望集 = **P2** `E_unselect(G)`，**求值图 `G` = 该 CHOICE 的 `info_snapshot_hash` 所绑定的 gate 快照图**（指派与重建路径的唯一权威见 `docs/architecture/design-e2e-predicates.md` P2 的「求值图 `G`」行；本文与 stage-validation §4 均为委托引用，不再各自重述。⚠️ **不得**按当前图求值：`rejected_in` 在 S5 生成后当前图上的期望集即为空 ⇒ 本条件静默真空 = 假绿，偏离 **D24**）。判定式：`∀o ∀d：(o,d) ∈ E_unselect(快照图) ⇒ assesses(d→o).note.strip()≠"" ∧ o ∈ 不可选清单`。清单 = 内核签发、带 `graph_hash` 的结构化 gate snapshot 记录（清单结构由 **ADR-design-008** §1 的 `unselectable[]` 承载）；期望集由图遍历独立生成，与被渲染的展示面走不同实现，避免自证 |
| 5 GATE2 选择已决 | `deadline_stage=GATE2` 的 CHOICE 非 pending，且 `chosen` **唯一命中** `options[].option_id`；**架构选型题**（满足 **P7**）若 `status=defaulted` ⇒ 其 `info_snapshot_hash` 指向的 G2 事件 `basis` 须为 **`self_approved`**（图内 `defaulted` 与 `silent_default` **不可区分** ⇒ 须带 `--events` 才能判；未带 ⇒ 记 `skipped`，**不得**判通过。偏离 **D26**） |
| 6 冲突须知情确认 | 覆盖**全部非 pending 的 CHOICE（含 G1 已决项）**。机判合取项**四项全需成立**：`(a)` 存在内核签发记录 `{choice, chosen_option_id, req, effect, ext_supported, basis, graph_hash, snapshot_hash}`；`(b)` **该冲突项出现在 `CHOICE.info_snapshot_hash` 所指向的 `gate_decision` 事件的 `disclosed[]` 中，且该四元组与图侧 `E_disclose` 的期望集相等**（`E_disclose` 定义与**集合口径**见 `docs/architecture/design-e2e-predicates.md` **P1**；绑定键与一致性判据见 **ADR-design-008** §1/§3）；`(c)` **basis 准入**——白名单唯一口径见 `design-e2e-predicates.md` **P4**；`(d)` 该 REQ **不由 EXT 支撑**（I8 绝对约束，法规不因确认而失效）。**适用范围**：架构选型题**不参与** REQ 削弱判定（其 `options[].impact[]` 固定为空，削弱关系由 `assesses` 表达）；**值层题的 `impact[]` 通道不变**（偏离登记 **D22**） |
| 7 激活子集全绿 + stale 为空 | 按决策一激活表（P5.1）逐条跑；stale 定义见 **P6** |

### stale 的定义（可机判，且不会恒红）

**决策**：stale 必须是**可机判**的，且**不得恒红**；它是 **runner 侧节点级状态，不是图字段** ⇒ 不需要改 schema。载体取 `events.jsonl` 的**行序** `seq`（不用 `ts`，避免同刻乱序）。

**定义真源**：`docs/architecture/design-e2e-predicates.md` **P6** —— 含 `touch` / `last_write` / `upstream1` 的**规范性机判定义**（非示意）、四条约束（「写边即同时推进两端」「传递性自然成立」「双向边不参与传播」「清零有显式载体」）、**CHOICE 不参与 stale 计算**的推导、**reopen 重算范围必须覆盖 stale 全集**（主路径 (i) / 辅助路径 (ii)）与**类型一致**口径（只标节点、不标边）。

**本文只保留决策与理由，不保留定义副本**（本仓 ADR-008 / ADR-010 多轮返工的共性根因是同一谓词在多份文档各写一遍；见真源文档 §0）。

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
| 决策冲突 | S5（violated 候选被 `selected_as`；`relaxes` 无确认引用；`relaxes` 指向 EXT 支撑的 REQ） | **reopen 序列固定为 `S3 DIVERGE → S4 EVALUATE → G2`**；快照 `G2.rev+1`；**仅 `Invalidated(c)`（真源 **P10**，偏离 **D30**）的 CHOICE 确认作废并重确认**（未受影响者保留旧确认 —— 与 ADR-008 §5 第 3 行/AC7 同向）；按 stale 定义标记**并重算 stale 集全体**（OPTION/DRIVER/REQ/NEED 等有入边依赖的节点；**CHOICE 不参与 stale**，其失效由「`Invalidated(c)` 确认作废」驱动） | 计入源方案 §7.5 的「G2 最多两次驳回」；第二次仍冲突 → 回 G1 谈范围。**回 G1 后 G2 额度重置为 0**（源方案 §7.5 令 G1 驳回不限次，故本 ADR 明确：额度按「G1 冻结周期」计数，一个周期内最多两次） |
| 架构选型题的代决口径 | G2（`basis` 取 `silent_default` / `self_approved`） | **架构选型题（满足 P7）的代决仅限 `self_approved`**；**`silent_default` 档不适用**——静默默认不得是被违反候选（默认 := `recommendation.option`，偏离 **D26**；推荐命中违反集 ⇒ 物化期 FAIL `ARCH_RECOMMENDATION_VIOLATED`）。「禁止代决」曾被评估并否决：它会**同时废掉** `silent_default` 与 `self_approved` 两条通道 ⇒ delegated 档在架构题上不可表示 ⇒ 属对本文决策三的实质收窄，须另议 | **ADR-design-010** |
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

映射表见 `docs/architecture/design-e2e-predicates.md` **P4**。**本文保留的约束**：二者**不是一套枚举**；`self_approved` 在 graph schema 内**没有合法 `status` 值可写** ⇒ 它**只存在于事件台账的确认记录中**，图内 `status` 仍写 `defaulted`，靠事件的 `basis` 与 `self_approval` 证据区分性质。**该图内表示（新增 status 值或字段）归 `ADR-design-010`**；010 前不得在图里伪装。

### `relaxes` 可引用的 basis 白名单（唯一口径）

**决策与理由**：硬需求的放宽等于**模型替用户决定** ⇒ 必须用户本人签字（仅 `user_chosen`）；软需求允许系统代决（`self_approved`）以控制用户额度；EXT 支撑的 REQ 属绝对约束（I8），确认不能使其失效；`silent_default` 一律不算确认。

**表体真源**：`docs/architecture/design-e2e-predicates.md` **P4** —— 含「被放宽的 REQ → 可引用 basis」查表、`basis` 与图内 `CHOICE.status` 的映射、`self_approved` 的证据子对象要求。**本文只保留决策与理由，不保留表格副本。**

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
- 条件 6 的 **G2 侧已可实现**（载体为 `gate_decision.confirmed_conflicts[]`）；**S5 侧的闭环判据在 S7 执行**（I13 仅 S7 激活，见 P5.2）——`relaxes` 边只能携带 `note`，无引用字段。因此 010 落地前只能验「G2 知情确认已发生」，不能验「S5 写的 relaxes 确实对应那条确认」。
- 条件 1 已升为**三维析取**（真源 **P9**）；第三维载体 = `OPTION.data_ownership`（必填、`minItems ≥ 1`），由 **ADR-design-012** 裁决（**D23**；**D11 由该 ADR 闭合**）。代价 = 一次 schema 增量 + **8 份图 / 24 个 OPTION** 补字段 + 一个新 change（该 change **已实施**，commit `66befd0`；落地顺序见 ADR-012 §5）。
- 有界回退会让部分项目在额度耗尽后 `BLOCKED`，这是期望行为，需在交付说明中明确。

## Verification（前瞻判据）

> ⚠️ 2026-12-25 转正注：以下 AC 复选框保持未勾（Accepted = 决策生效）；落地验证见 `design-gate-machine` / `design-s7-release-gate` 的验收报告与 `.rddf/reviews/ADR-design-009-acceptance-review.md`（逐 AC 覆盖与未覆盖子句见该报告）。

- [ ] **AC1** 最小完整合法 G2 图（含 VOICE/SH/NEED/REQ/ASSUME/CHOICE 及 DRIVER 的来源边，仅缺 ADR/DESIGN/ELEM）通过 G2；且按 **P6** 的 stale 定义计算，OPTION 集合**不**为 stale（防恒红判定实验）。
- [ ] **AC2** 「无 DRIVER」图被条件 2 阻断；缺 `assesses`、重复冲突边、空白 `note`、空白 `disposition`、`chosen` 未命中 option_id 各有一个反例。
- [ ] **AC3** 条件 6 的正反例：**只有确认记录 (a) 而无冲突披露列表 (b)** ⇒ 阻断；(a)+(b) 齐备 ⇒ 通过。
- [ ] **AC4** Author 本地缺陷不 reopen G2；决策冲突按 `S3→S4→G2` 序列重入且**仅 `Invalidated(c)`（P10）的 CHOICE 确认作废并重确认**、受影响节点标 stale 并可在重算后清零。
- [ ] **AC5** reopen 计数按「G1 冻结周期」计，回 G1 后额度重置；两次用尽 → `BLOCKED` 或回 G1，不死循环。
- [ ] **AC6** 校验器输出含机器可读的「激活子集」字段，**且该字段须含 I12 / I13 / I14 的激活结果与激活阶段**（P5.2）；任何肯定性宣称不得出现「G2 十二条不变量通过」。断言对象是校验器输出字段，**不对 ADR 文本做朴素 grep**。
- [ ] **AC7** `relaxes` 引用白名单可判定：判定对象是 **P4** 的查表，断言对象是校验器输出字段（不得对 ADR / 机制文档做文本 grep）；hard 只认 `user_chosen`；soft 认 `user_chosen|self_approved`；EXT 支撑一律拒绝；`silent_default` 一律拒绝。
- [ ] **AC8** 条件 4/6 优先级可判定：`assesses` 显示 violated 的候选，即使存在用户确认记录，仍不得成为推荐或被 `selected_as`。

## 已知限制

- ~~**被 ADR-010 阻塞**：S5 侧 `relaxes`→确认记录的引用闭环（**I13**；旧称「AC7 的 S5 半边」、以及 ADR-001 AC9 的跨空间「选择一致」）。~~（**2026-12-25 转正注**：`ADR-design-010` 于 2026-12-14 转 `Accepted`，载体随 `design-adr010-carrier`（2026-12-15 归档）落地；机制 / I13 / S7 / D31 已随 `design-s7-release-gate`（2026-12-21 归档，11/11 pass）落地 ⇒ 硬前置已解除；**口径限定**：正例仅合成台账，真实通路无 G1/G2 阶段未取证（`design-s7-release-gate-verify.md` 备注））G2 侧条件 6（AC3）**不被阻塞**。
- 条件 1 的**维度近似已消除**（三维析取，真源 **P9**）；残余近似有两处且**均不归本文**：① 第三维**取值词表未收紧**（ADR-012 §已知限制 明示不裁决）；② 第三维为自由文本 ⇒ **归属声明的真实性不可机判**（与既有两维同质）。
- **本文不裁决**「G1/G2 展示面的具体形态」（`ADR-design-008`）与投影器实现（`ADR-design-003`）。条件 6 的 **(b) 冲突披露列表内容契约由 ADR-008 定义**，而 **008 已 `Accepted`**（2026-12-23；`docs/adr/ADR-design-008-gate-disclosure.md`）⇒ (b) 半边不再缺落点；⚠️ **2026-12-23 同步**：实现**已按正式口径**判 (b)（`disclosed[]` 与事件快照图上的 `E_disclose` 期望集相等），不再是「`(a) + info_snapshot_hash` 一致」的降级形态。
- **`ADR-design-010` 只拥有「条件 4/6 优先级在图上的表示」**；本文决策二已确定的闸门执行顺序（`I8 > 条件4 > 条件6`）**现在就可验收**，AC8 不被 010 阻塞。
