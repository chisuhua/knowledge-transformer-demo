# design E2E · 共享谓词真源

> 配套决策：`docs/adr/ADR-design-001-e2e-flow.md`（偏离登记表）、`ADR-design-008-gate-disclosure.md`、`ADR-design-009-g2-gate.md`、`ADR-design-010-selection-carrier.md`、`ADR-design-012-data-ownership.md`
> 用途：**全部机判谓词的唯一真源**。各 ADR 与机制文档**只引用编号**，**禁止重述定义式**。
> 性质：机制文档，**不是决策文档**。本文每条谓词都能逐条追溯到已起草 ADR 的对应条款；本文本身不引入任何新的方向性选择（凡引入，必须先在 ADR-001 偏离登记表有对应 D 条目）。

## 0. 为什么有这份文档

ADR-010 走了 4 轮、ADR-008 走了 3 版，**每一轮都发现「上一轮的修法自身不可执行」**（过滤器方向反了、判据落在空集上、缺绑定键）。复核结论是：这些缺陷的共性不是「不够细心」，而是**同一个谓词在 3–4 份文档里各写一遍**——改一处，另几处静默保持旧口径，于是下一轮审稿看到的是矛盾。

**谓词重复 = 结构性缺陷，不是文字问题。** 因此本文把定义集中到一处，其余文档只引用编号；同时 §11 给出**可机判**的守卫（什么反例能让它红）。

## 1. 谓词清单总表

| 编号 | 名称 | 维度 | 决策出处（ADR 条款） | 真源小节 | 主要引用方 |
|---|---|---|---|---|---|
| **P1** | `E_disclose` | 值层：CHOICE × REQ 的削弱 | ADR-008 §2；§3 I14② / AC12（`chosen` 悬空 ⇒ FAIL）、AC7（求值时点） | §2（**2026-12-15 修正**：取选项按 `option_id` 匹配，见 §2「取选项的方式」行；**2026-12-22 补「`chosen` 命中唯一性（悬空）⇒ FAIL」行 +「求值时点」行**） | I14（008 §3，含「`chosen` 悬空 ⇒ FAIL」②）、I13 期望集（010 §4）、**008 §4/AC5（记法 `options[chosen]`，语义同指按 `option_id` 取）** |
| **P2** | `E_unselect` | 评估层：OPTION × 硬 DRIVER 的违反（**带求值图参数**） | ADR-008 §6；求值图锚定见偏离 **D24** | §3 | 009 决策二条件 4（求值图 = 快照图）、stage-validation §4 条件 4（同上）、008 §5 失效锚与 I14（同上）、010 §1 候选入题说明（**不再用于过滤**） |
| **P2b** | S5 侧「被否候选归属」判据 | 评估层（S5） | ADR-001 **D8**、009 决策二条件 4 | §3 | stage-validation §3.5 |
| **P2c** | `V_cur` 当前图口径的硬违反候选集 | 评估层（**当前图**，不含 `rejected_in` 子句） | 偏离 **D24**；用于 010 I12⑤ | §3 | 010 I12⑤（阻断 `recommendation` / `chosen`）、stage-validation §3.5 判定方 |
| **P3** | `verdict` | 披露分级（EXT × 强度） | ADR-008 §2 | §4 | I14、`disclosed[]` 渲染 |
| **P4** | `basis` 白名单 | 确认准入（强度 × basis） | ADR-009 决策三 | §5 | I13（010 §4）、009 条件 6(c)、stage-validation §3.6、patch-protocol §4 |
| **P5** | 阶段激活表 | 逐子句 | ADR-009 决策一；I12/I13/I14 的激活阶段见 ADR-010 §4、ADR-008 §3；I12⑤ 的 S4 半边由 ADR-010 §6 的 `ARCH_RECOMMENDATION_VIOLATED` 消费（**见 D24 / ADR-010 §6**；激活阶段的切分是 010 自己的分配，**D24 不含**它）；I12⑥（`default_if_silent` 等式）、I12⑦（主体准入）、I12⑧（C 类形态与引用完整性）、I12⑨（架构题必须有 `info_snapshot_hash`）由 ADR-010 §4 定义（**见 D25 / D26**） | §6 | stage-validation §2/§3.4、009 决策二条件 7、010 §6 |
| **P6** | `stale` 谓词 | 节点级失效 | ADR-009「stale 的定义」 | §7 | 009 条件 7、stage-validation §4 条件 7、stage-validation §3.7 |
| **P7** | 定义 D `is_arch_choice` | 架构选型题识别 | ADR-010 §3；偏离 **D19** | §8 | I12①（010 §4）、ADR-003 §2、投影器取载体、`apply_patch` 内核写权判定 |
| **P8** | 关系与约定 | 横切 | 见 §9 | §9 | 全部 |
| **P9** | `structural_difference` | G2 条件 1 的判据形状（三维析取） | ADR-009 决策二条件 1；载体裁决见 ADR-012（偏离 **D23**） | §10 | 009 决策二条件 1、stage-validation §4 条件 1 |
| **P10** | `Invalidated(c)` | 确认失效（决策冲突 reopen 的逐 CHOICE 作废范围） | 偏离 **D30**（收窄 ADR-009 决策三「全部作废」）；与 ADR-008 §5 第 3 行 / AC7 同向 | §10b | 009 决策三/AC4、008 §1/§3/§5、010 §4/AC4、patch-protocol §4、stage-validation §2 |

**引用规约**：引用方写「见 `design-e2e-predicates.md` **P2**」，**不得**把定义式抄过去。若某处确实需要展开解释，解释写在本文，引用方只留指针。

**分工原则（本文与 ADR 的边界）**：

| 内容 | 归属 |
|---|---|
| **裁决与理由**（为什么用这条判据、放弃了什么） | 留在 **ADR**（决策文档） |
| **判定式与查表**（可机判的表达式、字段映射、查表） | 收进**本文**（真源） |

ADR 里对应的位置保留「裁决 + 一句理由 + 指向本文的指针」，**不留表格副本**。

---

## 2. P1 · `E_disclose`（披露期望集）

```
E_disclose = { (c.id, o.option_id, im.req_id, im.effect)
             | c ∈ CHOICE, c.status ≠ pending,
               o ∈ c.options, o.option_id = c.chosen,   ← 按 option_id 匹配（chosen 是**选项 id 字符串**，不是下标）
               im ∈ o.impact, im.effect = undermine }
```

| 项 | 规定 | 理由 |
|---|---|---|
| 过滤 | **不按 `REQ.strength` 过滤** | 硬/软都产出期望。软 REQ 的合法放宽由 **P4** 裁决，不是「不必披露」 |
| 过滤 | **不按 EXT 支撑过滤** | EXT 支撑项同样产出期望；它「不可确认」由 P4 裁决，**剔除它会让最高严重度阻断永久不可达** |
| 激活 | G1 / G2 / S7 复跑 | ADR-008 §3（I14 激活阶段）；I13 仅 S7 |
| 字段名映射 | 图侧 `c.id` ↔ 事件侧 `choice`；图侧 `im.req_id` ↔ 事件侧 `req` | 两侧命名不同，比较前必须映射，否则判据恒空 |
| 集合口径 | = **P8 §9.5**（期望集与实际集均按**去重集合**比较，非多重集） | 口径表述**只留在 P8**（§9.5）⇒ 引用方只引 P1，不重述本行 |
| **求值时点** | **按调用时点的当前图**求值（P10 基线行「不给 P1 加求值图参数」）；**事件签发时点 = 快照图**（二者在该时点重合） | ⚠️ 这是 P1 的求值语义口径（不是加参数）：`E_disclose` 在 S5 前后两个时点按**各自时点的当前图**求值 ⇒ 改 `chosen` 选项的 `impact.effect` 会改变它（仅当改动跨 `undermine` 边界；`support ↔ neutral` 之间不变）。P10 的「按当前图求值」行只覆盖 **reopen 签发新事件时**；本行覆盖一般调用时点（2026-12-22 补，配合 ADR-008 AC7） |
| **取选项的方式** | `o ∈ c.options` 且 **`o.option_id = c.chosen`**（**按 id 匹配**） | ⚠️ `c.chosen` 是**选项 id 字符串**（`'a'` / `'b'` / `'O-001'`），**不是数组下标** ⇒ 写作 `c.options[c.chosen]` 会取不到目标选项（**⇒ 报错（类型错误）或恒空，视实现**）。**引用方**写作 `options[chosen]`（如 ADR-008 §4 / AC5）处，语义同指「按 `option_id = chosen` 取」——**记法沿用，语义以此行为准** |
| **`chosen` 命中唯一性（悬空）** | 非 pending 的 CHOICE：`c.chosen` 必须等于 `c.options[].option_id` 中**恰好一个** option 的 id；否则 **FAIL**（不得静默产出空期望集） | ⚠️ 悬空的 `chosen` 会让 P1 的 `E_disclose(c)` **静默为空**（此前无判据拦 ⇒ 双向比较会把它当「期望空 == 实际空 = 通过」= 静默假绿；`I12③` 只覆盖架构选型题（P7）⇒ 值层题无覆盖）。**引用方 = ADR-008 §3 I14 的 ②**；出处 = 登记项 **BL-17**（2026-12-22 闭合）。**不改定义式**，只是给「取不到选项」的边界补上 FAIL 语义 |
| **黄金样例（行为增量的可证伪基准）** | 五份夹具中 `case` 的 `C-002`（`chosen = 'b'`）的**被选选项带 1 条 `undermine`**（`R-002`）⇒ 期望集**不再恒空** | ⚠️ **修正前**（把 `chosen` 当数组下标）在五份夹具的 **17 道带 `recommendation` 的 CHOICE（值层 12 + 架构 5）上全部落空** ⇒ `E_disclose` 恒空 ⇒ I14 / I13 的期望集恒空（静默真空）。**修正后 17/17 命中** ⇒ 本条属**恢复既有定义**（§12.4：不属新方向性选择 ⇒ **不登记 D 条目**），但其**行为增量必须可证伪地登记**（本行 + roadmap 台账句）。⚠️ **口径**：「命中」= **选项取回命中**（17 道题都能按 `option_id = chosen` 取到选项）⇒ **`E_disclose` 的行数仍 = 1**（全库唯一的 `undermine` = `case` 的 `C-002` → `R-002`；ADR-008 §1 的事件样例早已预期该行生效）。⚠️ **「恢复既有定义」的文本证据**（不只事后行为）：ADR-008 §1 的事件样例（`chosen_option_id:"b"` + 同条 `label/difference/consequence`）、ADR-008 **AC6**（已预期 `C-002`→`R-002` 生效）、以及**既有实现** `workflow-transformer/design/validate.py:361`（**早就按 `option_id == chosen` 匹配**）三处先行文本 ⇒ 「按 id 取」是原意 |

**与确认记录的关系**：`E_disclose` 的四元组 `{choice, option_id, req, effect}` 与台账 `confirmed_conflicts[]` **共享键但不同构**——`basis` / `ext_supported` 只属于确认记录，`verdict` / 披露文本只属于披露记录。

> ⚠️ **反例自检（防止「过滤器把应当披露变成禁止披露」）**：期望集推导里**不得**加 `strength=hard`。加了 ⇒ 软 REQ 冲突漏披露 ⇒ I14 的双向相等判红，且 ADR-009 条件 6(d) 的阻断路径不可达。
> ⚠️ **反例自检（防止空集判据恒真）**：`E_disclose` 的来源是 `impact[]`，而**架构选型题的 `impact[]` 恒为空**（P7 / D22）⇒ 架构选型题**不产生** `E_disclose` 行。文本保真判据因此分两条（ADR-008 §4）：价值层题比图内**按 `option_id = chosen` 取到的那个 option** 的原文；架构选型题归 ADR-010 AC5，**不由 I14 判**。

---

## 3. P2 · `E_unselect`（不可选候选集，**带求值图参数**）

```
E_unselect(G) = { (o, d) | assesses(d→o).impact = violated ∧ d.kind = constraint
                          ∧ o 在 G 中未被 rejected_in
                          ∧ 该 assesses 边在 G 中 }
```

**本文是 `E_unselect` 的唯一权威定义**（ADR-008 §6 已声明权威，此处把权威落到唯一可引用处）。

| 项 | 规定 |
|---|---|
| **求值图 `G`（必填）** | 由**调用方显式给定**，**不得默认成「当前图」**。只有两个合法取值：① **事件绑定的快照图** —— `CHOICE.info_snapshot_hash` / `gate_decision.snapshot_hash` 指向的 gate 快照，按 ADR-011 §3 由 `events.jsonl` + `raw/` 重建 ⇒ 用于**披露与确认侧**（009 决策二条件 4、008 I14、008 §5 失效锚）；② **当前图** ⇒ 只用于 **P2b** 的 S5 归属校验 |
| **为什么必须带参数** | 实测五份主夹具：被硬驱动因子判 `violated` 的候选**全部已是 `rejected_in` 的主体**（`sample`/`case` 为 `O-003`，`case2`/`case3`/`case4` 为 `O-001`+`O-003`）⇒ 在**当前图**上求值 `E_unselect = ∅` ⇒ 009 条件 4 与 I14 **恒真空**（义务静默消失 = 假绿）；同一谓词在 **G2 快照图**上（`rejected_in` 尚未生成）等值于「`violated ∧ constraint`」⇒ 义务真实存在。⇒ 不写求值图，同一句判据在 S5 前后给出两个答案（偏离登记 **D24**） |
| 阶段相对性 | `rejected_in` 边**在 S5 才生成** ⇒ 在 G2 快照图上「o 未被 `rejected_in`」**恒真**；在 S5+ 的当前图上该子句才可能为假 |
| `o` 投影 | `π_o(E_unselect(G)) = { o | ∃d：violated ∧ constraint ∧ o 在 G 中未被 rejected_in }` |
| **与 P2c 的关系** | **两者不得共用定义**（求值图与子句都不同）：P2c 按**当前图**求值且**不含** `¬rejected_in` 子句，专供 010 **I12⑤** 判「被违反的候选不得被推荐 / 选中」——该义务必须在 `rejected_in` 出现**之后依然成立**（reopen 后换选到 violated 候选也要拦），故不能复用带 `¬rejected_in` 的 P2 |
| 与 ADR-010 §1 的关系 | **010 §1 不再用本谓词过滤 `options[]`**：架构选型题的 `options[]` = `OPTION` 全集（偏离 **D24**，理由见该条）；本谓词只服务**披露 / 确认 / 归属**三处 |
| 与 P1 的关系 | **不同维度，互不替代**：P1 = 值层（CHOICE × REQ 削弱）；P2 = 评估层（OPTION × 硬 DRIVER 违反）。ADR-009 决策二「条件 4 与条件 6 的优先级」即建立在此区分上 |
| 出处 | `ADR-design-008` §6；求值图参数化与「全候选入题」口径见偏离 **D24**（`ADR-design-001` 偏离表）与 `ADR-design-010` §1 |

> ⚠️ **不得**在引用方把 P2 写成「`assesses(d→o).impact = violated ∧ d.kind = constraint`」的**简写**而丢掉「o 未被 `rejected_in`」与「该 `assesses` 边在 `G` 中」两个子句——那两个子句正是 reopen 后「被取代的旧候选退出集合」的实现依据（ADR-008 §5 第三行）。
> ⚠️ 同样**不得**在引用方**省略求值图参数**或自行规定 `G` 的取值。旧写法 `E_unselect = {…}`（无 `G`）自偏离 **D24** 起作废，在引用方出现即按缺参副本判红（守卫 **G-b**）。

### P2b · S5 侧「被否候选归属」判据

```
∀ OPTION o：
  (∃ DRIVER d：assesses(d→o).impact = violated ∧ d.kind = constraint)
  ⇒ (o 有 rejected_in 边 ∧ o 无 selected_as 边)
```

- 出处：ADR-001 偏离 **D8**（源方案 §7.3 条件 4「G2 时 violated 候选已 `rejected_in`」在 G2 **不可判定**，本处置是它的偏离）；ADR-009 决策二条件 4。
- **量词是 `∀o∀d`**（存在式只出现在**前件**内）—— 不是 `∀o∃d (P ⇒ Q)`（后者恒真、无判别力）。
- **边界**：若**所有**候选都被违反 ⇒ 「不得 `selected_as`」与 I2「每份 ADR 至少一条 `selected_as`」互斥 ⇒ 唯一合法出路是**回 G1 谈范围**；`Proposed` 降级**不是**出口（ADR-009 决策三「需求级冲突」）。此时终态 `BLOCKED` 交人工裁决。

### P2c · `V_cur`（当前图口径的硬违反候选集）

```
V_cur(G) = { o | ∃ d：G 中 assesses(d→o).impact = violated ∧ d.kind = constraint }
```

| 项 | 规定 |
|---|---|
| 与 P2 的差别（**刻意**） | **不含**「o 未被 `rejected_in`」子句 ⇒ `rejected_in` 生成后本集合**不收缩**。这是 I12⑤ 需要的语义：候选一旦被硬约束违反，**不能反过来因为它已被否过就重新变成可推荐 / 可选中** |
| 合法消费方 | **仅**两处：① ADR-010 **I12⑤**（`recommendation.option ∉ V_cur(当前图) ∧ chosen ∉ V_cur(当前图)`）；② stage-validation §3.5 的「判定方」图遍历期望集 |
| **禁止**用途 | **不得**用它生成披露期望集（`unselectable[]` / `expected_hash` 一律用 **P2 + 快照图**）——否则被否候选会永久挂在不可选清单上，与 ADR-008 AC8「被取代候选退出 `E_unselect`、不因历史累积 FAIL」直接冲突 |
| 空集与满集边界 | `V_cur = ∅` ⇒ 无候选被阻断（正常）；`V_cur = OPTION 全集` ⇒ **无合法推荐项**，走 ADR-010 §6 的 `ARCH_RECOMMENDATION_VIOLATED`（物化期 FAIL，回 S4 EVALUATE 重评，不消耗用户额度），**不得**降级为 WARN 后任选一项 |
| 出处 | 偏离 **D24**（`ADR-design-001` 偏离表）；本文是该谓词的唯一权威定义处 |

---

## 4. P3 · `verdict`（披露分级）

```
verdict(item) := ① blocked_disclose   若 ext_supported(req)          ← first-match
                  ② soft_disclose     否则若 REQ.strength = soft
                  ③ hard_disclose     其余（hard 且非 EXT）
```

| 项 | 规定 |
|---|---|
| 互斥 | **first-match 优先级**。三级**不得**用 `∪` 并列书写——并列会让「软 ∧ EXT 支撑」同时命中 ②③ ⇒ 两条断言互斥不可满足 |
| 语义 | `verdict` 是**必要不充分**条件：它只决定该条**必须被披露**；**能否被确认**由 **P4** 裁决（两轴正交，见 P8） |
| `blocked_disclose` | **必须出现**在 `disclosed[]`，且**不得被任何确认引用** ⇒ 闸门必红、用户必须改选（兑现 ADR-009 条件 6(d) 的可达性） |
| EXT 支撑链 | 权威算法沿用 `validate.py:360-361`（`obligates` → `derives` 反查），本文不重定义 |

> ⚠️ **反例自检**：构造「软 ∧ EXT 支撑」的组合 ⇒ 必须得 `blocked_disclose`，且「软 REQ 必须披露且 `verdict=soft_disclose`」的断言**不适用于该行**。这正是 ADR-008 AC11。

---

## 5. P4 · `basis` 白名单（确认准入）

| 被放宽的 REQ | 可引用的 `basis` |
|---|---|
| `strength = hard` | **仅 `user_chosen`** |
| `strength = soft` | `user_chosen` 或 `self_approved` |
| 任何（**EXT 支撑**的 REQ） | **不可放宽**（I8 绝对约束） |

- **`silent_default` 不得**作为任何 `relaxes` 的依据。
- `basis` 与图内 `CHOICE.status` **不是一套枚举**（`common.schema.json` 的 `status ∈ {pending|user_chosen|defaulted}`）：

| `basis` | 可写入的 `status` | 说明 |
|---|---|---|
| `user_chosen` | `user_chosen` | 直接对应 |
| `silent_default` | `defaulted` | 直接对应 |
| `self_approved` | **无合法值可写** | 写 `defaulted` 会把系统代决误记成用户默认；写 `self_approved` 违反 schema ⇒ `self_approved` **只存在于事件台账的确认记录中**，图内 `status` 仍写 `defaulted`，靠事件的 `basis` 与 `self_approval` 证据区分性质 |

- `self_approved` 须附完整子对象 `self_approval{must_ask_zero, assumptions_le_5, all_high_confidence, snapshot_ref}`。`must_ask` **不在** graph schema（只在 `spec.schema.json`）⇒ 只能从 G1 冻结快照取并以 `snapshot_ref` 引用，**不得凭空填写**。
- 出处：ADR-009 决策三；偏离登记 **D9**（条件 6 是新增要求）、**D15**（`delegated` 档在 G2 的三条硬条件 + 削弱硬需求不可代批）。

---

## 6. P5 · 阶段激活表

### P5.1 · I0–I11 在 G2 的逐子句激活（**表体真源**）

> 采用「逐子句激活表」而非「I0–I6 区间写法」的**决策**与理由归 `ADR-design-009` 决策一；本表是那张表。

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

**禁止用「I0–I6」这类区间写法**描述 G2 范围——区间会把已关闭的 I2 包含进去（偏离 **D2**）。

### P5.2 · 新增不变量的激活阶段

| 不变量 | 激活阶段 | 出处 |
|---|---|---|
| **I12** 架构选型唯一性与一致性 | S4 激活 ①② 与 ⑤ 的 `recommendation` 合取项、⑥⑦⑧；`chosen` 合取项与 ③④⑨ 在 G2 之后激活全部 | ADR-010 §4、§6 |

> ℹ️ **S4 的两个子态**（偏离 D25 / D26）：I12⑥⑦⑧ 的字段在**物化中**尚未成立（内核 `add_node` 以空串占位满足 CHOICE 的 `required`）⇒ 该子态下 ⑥⑦⑧ 记 `skipped`、**不判**；**物化完成**（`default_if_silent` 非空）后判全集。口径与依据见 `docs/architecture/design-e2e-patch-protocol.md` §3 的三步序列（同型先例：S1 的 draft 校验，见 `design-e2e-stage-validation.md` §3.2）。
| **I13** 放宽确认闭环（经 `--events` 读台账） | **仅 S7 终态** | ADR-010 §4 |
| **I14** 披露完整性（`disclosed[]` 双向判谎） | **G1、G2、S7 复跑** | ADR-008 §3 |

**`--stage` 取值**：I13/I14 需要 `S0..S7` 之外还有 `G1`/`G2` ⇒ 校验器 `--stage` 的取值集合必须含 `G1`/`G2`（ADR-008 §9、ADR-010 §5）。

---

## 7. P6 · `stale` 谓词

载体：`events.jsonl` 的**行序** `seq`（不用 `ts`，避免同刻乱序）。`stale` 是 **runner 侧节点级状态，不是图字段** ⇒ 不需要改 schema。

```
touch(op) = { 被 set_field 的节点 }
          ∪ { add_edge / remove_edge 的 from 端点, to 端点 }
          ∪ { add_node 的新节点 }
          ∪ { kernel_writes / status_set 触及的节点 }

last_write(n) = max{ seq(op) : n ∈ touch(op) }   （无则记 0）

upstream1(n) = { m : 当前图中存在**单向依赖边** m → n }

n 为 stale ⇔ ∃ m ∈ upstream1(n)：last_write(m) > last_write(n)
```

四条约束：

1. **写边即同时推进两端**：S4 新增 `assesses(DRIVER→OPTION)` 使 `last_write(OPTION)` 与 `last_write(DRIVER)` 同 seq 前移 ⇒ 不会把刚被评估的 OPTION 判为 stale（这正是恒红陷阱）。
2. **传递性自然成立**：`X→Y→Z` 中 X 被改后 Y 为 stale；Z 的 `upstream1` 是 Y，`last_write(Y)` 未推进 ⇒ Z 同样 stale。无需声明多跳传播。
3. **双向边不参与传播**：`tensions`、`conflicts_with`、`supersedes` 这类同对节点双向语义的边**不计入** `upstream1`，否则「改 TENSION 的 disposition」与「改 DRIVER」会互标 stale 且永不清零。这三项的一致性由条件 3（`disposition` 非空）与 I3（无环）保证。
4. **清零有显式载体**：重算若产生 patch，`last_write` 前移即自愈；若重算结果与现值相同（**no-op，不产生 op**），必须写事件 `{"event":"stale_cleared","node":n}` 显式清除。**不宣称「不存在无法自愈的 stale」**，只宣称「重算并提交 patch、或写 `stale_cleared` 后解除」。

**CHOICE 不参与 stale 计算**：图内**没有任何边以 CHOICE 为 `to` 端点**（`validate.py:40-68` 的 ETYPE 与 graph schema 边枚举均可核对）⇒ `upstream1(CHOICE) = ∅` ⇒ CHOICE 永远不会被公式判为 stale。因此 reopen 时**不得**把 CHOICE 列入 stale 集；CHOICE 侧失效由「**`Invalidated(c)`（P10）的 CHOICE 确认作废**」驱动，与 stale 机制**并列、互不替代**。

**reopen 的重算范围必须覆盖 stale 全集**：stale 集由公式算出，**不等于**「本次决策涉及的候选」。被取代但未删除的旧 OPTION（ops 无节点删除）会在 S4 重写 `assesses(D→O_new)` 后变 stale。只重算新候选 ⇒ 旧 OPTION 永久 stale ⇒ 条件 7 恒红。必须实现其一：

- **(i) 主路径**：reopen 后对 **stale 集全体**重算，每个节点要么产生写 op、要么写 `stale_cleared`；
- **(ii) 辅助**：用户已明确否掉某旧候选时，`remove_edge(assesses(D→O_old))` + 为 `O_old` 补 `rejected_in` 归属，使其退出矩阵与覆盖计算。

**类型一致**：`stale` 只标注**节点**；统一表述为「`assesses` 的两端节点（DRIVER、OPTION）标 stale」，不存在「边标 stale」。

---

## 8. P7 · 定义 D（架构选型题识别）

> **定义 D**：`is_arch_choice(c) ⇔ len(c.options) ≥ 2 且 ∀ o ∈ c.options: o.option_id ∈ OPTION.id 集合`

- I12①、投影器取载体、`apply_patch` 的内核专属写权判定，**三者必须共用同一实现**。
- **禁止**按「带 `recommendation`」或「`deadline_stage=GATE2`」识别（实测均会误取需求题：`case2:284,372`、`case4:385`）。
- **支持范围：单架构选型图**。多于一个满足 D ⇒ I12① FAIL → `BLOCKED` 人工裁决（无出路的阻断等于死锁）。多架构并行 / 跨图不在范围。
- 出处：ADR-010 §3；偏离 **D19**（架构方案的选择也建模为一道 CHOICE）、**D21**（字段派生规则）、**D22**（架构选型题不参与 REQ 削弱判定）。

> ⚠️ **同空间前提**：定义 D 里的 `o.option_id ∈ OPTION.id 集合` 是**同空间**比较，它成立**只因为** D19 规定内核物化时 `options[].option_id` **直接取 `OPTION` 节点 id**。在 D19 生效前，`options[].option_id` 的值域是 `a`/`b`/`c` 等自由字符串，与 `OPTION.id`（`O-001`）**不相交** ⇒ 定义 D **恒假** ⇒ I12① 恒 FAIL。**任何在 D19 落地前依赖定义 D 的实现，都是恒假判据。**

---

## 9. P8 · 关系与约定（横切）

### 9.1 I13 与 I14 期望集同源

两者都用 **P1**：I13 判「有没有**确认**」，I14 判「有没有**披露**」⇒ 判的是同一个集合的不同侧面 ⇒ 二者不可能互相矛盾。I13 的期望集**从图侧独立导出**（不采信台账自报值），因此拿另一道题的确认无法洗白。

### 9.2 两条轴正交（不得互相裁决）

| 轴 | 谓词 | 输入 | 决定 |
|---|---|---|---|
| **披露轴** | **P3** `verdict` | EXT 支撑 × REQ 强度 | 该条**必须被披露** |
| **确认轴** | **P4** `basis` 白名单 | REQ 强度 × basis | 什么**确认才算数** |

⟹ 判据必须**分别**引用 P3 与 P4。**禁止**用 P3 裁决 P4（「`verdict` 决定能不能确认」是错的）。

### 9.3 标识空间

`CHOICE.options[].option_id` 与 `OPTION.id` 在 D19 生效前是**两个不相交的标识空间** ⇒ 任何跨空间比较恒真或恒假、无判别力。

D19 生效后（内核物化架构选型 CHOICE，`options[].option_id` 直接取 `OPTION` 节点 id）成立的**同空间**比较**仅限**这三处：

1. **P7** 定义 D 里的 `o.option_id ∈ OPTION.id 集合`；
2. **I12③** 的 `chosen ∈ OPTION.id`（ADR-010 §4）；
3. **ADR-001 AC9「选择一致」** 的 `CHOICE.chosen` 与 ADR `selected_as` 指向的那个 OPTION（ADR-001 AC9）。

除此之外，**禁止**出现「`recommendation.option ≠ o`」「`option_id == OPTION.id`」这类跨空间断言——在 D19 落地前它们恒真或恒假，落地后也多数是无意义比较。

### 9.4 量词

机判义务一律写 **`∀x∀y (P ⇒ Q)`**；**禁止** `∀x∃y (P ⇒ Q)`（后者恒真、无判别力）。存在量词只允许出现在**前件**内（如 P2b 的 `∃ DRIVER d：assesses(d→o)…`）。

### 9.5 双向相等与去重口径

期望集与实际集的比较一律**双向**（漏则隐瞒、多则虚构），且按**去重集合**口径（非多重集）—— 重复行不产生额外义务。

### 9.6 `advisory` 字段

`goal`、`top3_guess_risks`、`superseded` **无图侧载体** ⇒ 显式标 **`advisory`**：I14 不核验其真值；「仅出现一次」按**事件行数**判定。**不得**把它们写进任何机判判据（否则是超额宣称）。

### 9.7 期望集与实际集的分离

期望集必须**从图遍历独立生成**，被判定方（展示面 / 台账披露）走另一条实现路径；两者同源 ⇒ 断言只能测出渲染 bug，测不出图状态（ADR-009 决策二条件 4 的第二合取；ADR-003 §1 的双判定原则）。

---

## 10. P9 · `structural_difference`（G2 条件 1 的判据形状）

```
structural_difference(o₁, o₂) ⇔
    decomposition(o₁) ≠ decomposition(o₂)
  ∨ mechanisms(o₁)   ≠ mechanisms(o₂)
  ∨ data_ownership(o₁) ≠ data_ownership(o₂)
```

| 项 | 规定 |
|---|---|
| 三个维度 | `decomposition`（组件划分）、`mechanisms`（通信机制）、`data_ownership`（数据归属）。第三维的载体由 `ADR-design-012` 裁决为 **`OPTION` 节点新增的 `data_ownership` 字段**（必填、`minItems ≥ 1`） |
| 判定口径 | 三个维度**同一口径**：**集合相等比较**。**禁止**在任何维度上做语义分类式比较（例如按「存储」「数据」等字样识别数据类条目）——语义归并不可机判，且会让两个语义相同的候选被判为「无差异」。**规范化写死**：**顺序与重复不影响相等**（`["a","b"]` 与 `["b","a"]`、`["a","a"]` 与 `["a"]` 均判**相等**）；**不做大小写归一、不做空白归一**（`["A"]` 与 `["a"]`、`["a "]` 与 `["a"]` 均判**不等**） |
| 形状 | **析取**（任一维度不同即成立）⇒ 增维**不收紧**条件 1，只把原本不可见的差异变为可见 |
| 空值 | `data_ownership` 为**必填非空** ⇒ 不存在「省略 ⇒ 维度整体失效」的静默路径 |
| 引用方 | `ADR-design-009` 决策二条件 1、`docs/architecture/design-e2e-stage-validation.md` §4 条件 1 —— **两处均只引用编号，不保留表达式副本** |
| 出处 | 偏离 **D23**（`ADR-design-001` 偏离表）；载体裁决见 `ADR-design-012` |

---

## 10b. P10 · `Invalidated(c)`（确认失效判据）

```
Invalidated(c) ⇔ c.status ≠ pending ∧ (
     ① c.chosen 变更（相对 ev_old.kernel_writes 的 chosen 值）或 c 重新处于 pending
  ∨  ② set(E_disclose(c)) ≠ set({ (choice, option_id, req, effect) ∈ ev_old.disclosed | choice == c })
  ∨  ③ 被选 option 的 label / difference / consequence 与 ev_old.disclosed 该 c 记录不逐字相等
  ∨  ④ 涉及 REQ 的 strength 任一变更，或 P3 verdict 重算值 ≠ ev_old.disclosed 该行 verdict
  ∨  ⑤ 涉及 REQ 的 ext_supported 重算值 ≠ ev_old.disclosed 该行 ext_supported
)
```

其中 `ev_old` = `c.info_snapshot_hash` 绑定的历史 `gate_decision` 事件。

| 项 | 规定 |
|---|---|
| 基线 | 取 `c.info_snapshot_hash` 绑定的历史 `gate_decision` 事件 `ev_old` 的 `disclosed[]` / `confirmed_conflicts[]` / `kernel_writes`；**不对比 `G_old`/`G_new`**，**不给 P1 加求值图参数** |
| ②–⑤ 求值图 | `E_disclose(c)` / 被选 option 文本（`label`/`difference`/`consequence`）/ `REQ.strength` / `P3 verdict` / `ext_supported` 的重算值**一律按当前图（reopen 签发新事件时的图态）求值**；**不得按 `ev_old` 快照图求值**（否则 ②③ 恒等 ⇒ 死条件 = 假绿）。`E_disclose(c)` 记法 = `P1` 按 `choice == c` 投影 `{{choice, option_id, req, effect}}` |
| 生效范围 | `Invalidated(c)=true` ⇒ 该 CHOICE 的旧确认作废并须重确认；`false` ⇒ 旧闸已决（典型 G1）CHOICE 保留旧 `info_snapshot_hash` 与旧确认（ADR-008 AC6/AC7 同向） |
| 本闸绑定集 | 新事件 `ev_new.covers` = **(本事件 `kernel_writes` 写 `chosen/status` 的 CHOICE（含全部新决 GATE2 题）∪ `Invalidated(c)` 的旧闸 CHOICE) ∩ `c.status ≠ pending`**（与 B2-一致性的 `status ≠ pending` 右侧对齐）；内核仅把该集合的 `CHOICE.info_snapshot_hash` 重指为 `ev_new.snapshot_hash`。⚠️ `gate_decision` 事件的 `kernel_writes` **不含 `status→pending` 写**；① 的「重新处于 pending」指该类写回使当前图 `status == pending`（此时不入 `covers`，由 `Invalidated=true` 驱动重决） |
| B2-一致性时点 | 按「事件签发时 / 该 `seq` 历史图态」校验，不用终态图反查旧事件 `covers` |
| `chosen` 新命中 `V_cur` | 由 I12⑤ 与条件 4 优先级硬阻断换选（P2c），不属「确认沿用」问题 |
| 不触发重确认 | `graph_hash` 变而 `expected_hash` 不变 ⇒ 仅 `snapshot_reanchored`（ADR-008 §5 第 1 行） |
| I13 的当前有效 `g2_rev` 定位 | 按 `c.info_snapshot_hash` 定位当前有效 `gate_decision` 事件（G1 或 G2，不按图内状态推断）—— 口径见 `docs/architecture/design-e2e-patch-protocol.md` §4 |
| 出处 | 偏离 **D30**；引用方 = ADR-009 决策三/AC4、ADR-008 §1/§3/§5、ADR-010 §4/AC4、patch-protocol §4、stage-validation §2 |

---

## 11. 机械守卫（可机判，必须能红）

**断言对象 = 文件内容**；断言内容 = 「同一谓词是否只写一遍」。

| # | 守卫 | 红的样子（反例） |
|---|---|---|
| G-a | 定义式 `E_disclose =` 只出现在本文 | 把 P1 的定义式抄进 ADR-009 ⇒ 红 |
| G-b | 定义式 `E_unselect(G) =` 只出现在本文；**缺参写法 `E_unselect =` 亦只允许出现在本文的作废说明里** | 把 P2 抄进 stage-validation §4 ⇒ 红；引用方写不带求值图参数的旧式（D24 前形态）⇒ 同样判红 |
| G-c | 定义式 `verdict(item) :=` 只出现在本文 | 把 P3 抄进 ADR-008 §2 ⇒ 红 |
| G-d | 定义式 `is_arch_choice(c) ⇔` 只出现在本文 | 把 P7 抄进 ADR-010 §3 ⇒ 红 |
| G-e | `last_write(n) =` / `touch(op) =` 只出现在本文 | 把 P6 抄进 ADR-009 ⇒ 红 |
| G-f | `basis` 白名单表只出现在本文 | 在 ADR-010 §4 重建一张强度→basis 表 ⇒ 红 |
| G-g | **P9 的定义式、以及 P9 的三维析取形状与**比较**口径（集合相等 / 禁止语义分类式比较 / 顺序与重复不影响相等 / 不做大小写与空白归一）**只出现在本文** | 把 P9 的形状或口径抄进 ADR-009 决策二条件 1 / stage-validation §4 条件 1 ⇒ 红。⚠️ **载体规格不算副本**：`data_ownership` 的「必填 / `minItems` / `minLength`」属 **ADR-012 §2 的载体规格**，引用方（如 ADR-009 条件 1 行）**可以**提它 ⇒ 不在禁写集内 |
| **G-j** | **取被选选项的写法只允许「按 `option_id` 匹配」**：禁 `options[c.chosen]`（本文旧式）与 `options[chosen]`（引用方旧记法）；白名单 = 本文 §2 的「取选项的方式」行 | 在 ADR-008 §4/AC5 或任何引用方写 `options[chosen]` ⇒ 红；把 `c.options[c.chosen]` 抄进实现 ⇒ 红。⚠️ **规格在本文（architect 写集）；实现归 builder**（`compiler/tests/test_predicate_source.py`，随 §11 的归属规则）⇒ **实现前须先清掉本文与 ADR-008 的旧记法**（本批已清） |
| G-i | **I12 激活阶段的多处声明必须逐字同形**：四处落点（真源 P5.2、`ADR-010` §4、`ADR-009` 激活摘要、`design-e2e-stage-validation` 阶段矩阵 S4 行）都须携带**规范串 A**，其中前三处另须携带**规范串 B**（两串的**逐字**定义见本节表后的代码块；引用方须与它逐字一致） | 只改了引用方、漏改真源 ⇒ 该阶段的判据在真源口径下不可达 = **伪判据**（2026-12-14 第 5 批的 B6）；或把激活串改了一处 ⇒ 四处不同形 ⇒ 两种实现都合规而验收不同。⚠️ 本条与 G-a…G-h **不同类**：G-* 判「定义式只写一遍」，本条判「同一口径的多处声明须同形」⇒ 不得互相替代。⚠️ 机器实现见 `compiler/tests/test_predicate_source.py` 的 `I12_HEAD` / `I12_TAIL` / `I12_SITE_REQUIRE` |
| G-h | 定义式 `V_cur(G) =` 只出现在本文 | 把 P2c 的定义式抄进 ADR-010 §4（I12⑤）或 stage-validation §3.5 ⇒ 红。⚠️ 引用方**可以**写「`V_cur(当前图)`」这类**带参数的调用**（不是定义式），但不得展开成 `∃d：violated ∧ constraint` 的集合构造 |
| G-l | 定义式 `Invalidated(c) ⇔` **及其 ①–⑤ 五条件析取形状**只出现在本文 | 把 P10 的判据抄进 ADR-009 决策三 / ADR-008 §5 / patch-protocol §4 / stage-validation §2 ⇒ 红。⚠️ 引用方**可以**写「`Invalidated(c)`（P10）」这类调用与指针，不得展开成条件列表 |
| G-k | **P7（架构选型题识别）的代码侧单实现**：生产代码中「量词调用（`all`/`any`）+ 成员于某集合」形态的 P7 判定式**必须唯一**（唯一实现 = `workflow-transformer/design/project.py` 的 `find_arch_choice`） | `materialize.py` 等处出现第二份同形 P7 判定式 ⇒ 红；或唯一实现仍用 `any`（偏离真源口径的 ∀）⇒ 红；或 R2 未决标记缺失 ⇒ 红。⚠️ **本条与 G-d 不同类且不得互相替代**：G-d 的禁写集只扫 `docs/**/*.md`（对代码零判别力），G-k 补的是**代码侧**缺口 ⇒ 两条互补。⚠️ **G-k 是形态检测器、不是完备的重复检测器**：它能证「生产代码里无第二份「量词调用 + 成员判」形态」，**不能**证「生产代码里无第二份 P7 判定式」（逐行成员判 / helper 抽取 / `builtins.all` 等形态未覆盖，已登记为遗留 **R8**）⇒ 引用 G-k 全绿时**不得**据此断言「P7 判定式全仓唯一」。⚠️ 机器实现见 `compiler/tests/test_predicate_source.py` 的 `P7_SET_CALLS` / `P7_SINGLE_IMPL` / `P7_SINGLE_IMPL_FUNC` / `R2_MARKER` |

```
规范串 A = S4 激活 ①② 与 ⑤ 的 `recommendation` 合取项、⑥⑦⑧
规范串 B = `chosen` 合取项与 ③④⑨ 在 G2 之后激活全部
```

**与 ADR-009 AC6 的关系**（防误判为冲突）：AC6 禁的是「拿 ADR 文本当**闸门是否通过**的证据」（断言对象必须是校验器输出字段）；本守卫判的是「**文档间是否重复定义同一谓词**」（断言对象是文件内容）。两件事的对象与目的都不同，**不冲突**。

**归属**：builder 实现（建议 `compiler/tests/test_predicate_source.py`）。**本守卫未实现前，§1 总表的「主要引用方」列是唯一的收敛目标**；守卫上线后它才成为硬门。

---

## 12. 变更纪律

1. 改谓词 ⇒ 只改本文；引用方**只改编号**，**不改判据语义**。
2. 每次改本文 ⇒ 同步更新 §1 总表的「决策出处」「真源小节」「主要引用方」三列。
3. 引用方新增/删除定义式 ⇒ §11 守卫红 ⇒ 必须改回引用。
4. 本文若需要引入**新的方向性选择**（而非搬运既有定义）⇒ **先**在 ADR-001 偏离登记表登记 D 条目，**再**写本文；顺序不可颠倒（机制文档不得夹带未登记的方向性选择）。
