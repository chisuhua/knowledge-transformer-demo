# ADR-design-010 · 选择与确认的机判载体：由内核物化的「架构选型 CHOICE」

## 元数据

| 项 | 值 |
|---|---|
| Status | **`Accepted`**（第 5 版，**2026-12-14 签批**；**第 6 版（2026-12-15）为澄清性修订**，改动面 = ① §1 三步序列（`difference` 的派生**移到 ③**、① 写占位串 `"待派生"`）+ §2 规则补 ⑥⑦⑧⑨⑩（元素连接符、`+`/`-` 方向、原样输出、作用域、哨兵值）与 ② 改为 **Unicode 码位序** + AC5 与三态表（`difference` 半边原归 `[待实现:design-e2e-runtime]`；**2026-12-15 状态同步**：该 change 已落地并归档，载体现见 §2 黄金样例注与三态表）+ §6 增哨兵发布门 + **黄金样例**登记；**跨文档同步** = ADR-008 §4/AC5 记法、ADR-001 D21 口径、共享谓词真源 **P1** 的取选项修正 ⇒ **不改任何决策方向**，不重开签批判据 S1–S4；v1 根结构、v2 字段所有权、v3 派生规格与 I13 适用域、v4 的物化期过滤均经复审否决或本批反转）。签批判据 **S1–S4 已满足**：§8 清单 15 行逐行完成、BL-1/2/8 已写死、第 9 轮复审确认 BLOCKER 全闭、关联 change 的 AC 与改写后口径一致 |
| Date | 2026-12-13（v5 修订 2026-12-14；**v6 澄清 2026-12-15**；**2026-12-22 判据作用域同步（BL-14）**） |
| Author | architect session（本仓库）；v5 修订在 `general` 门控下执行（见 `.rddf/reviews/` 台账的本轮角色记明） |
| Parent | `ADR-design-001`（D10/D19/D20/D21/D22/**D24**、约束 2/5/7、AC9）、`ADR-design-003`（P3/P5）、`ADR-design-009`（条件 4/6、决策三白名单） |
| 关联 change | `design-adr010-carrier`（**已解除 `blocked`**：本文已 `Accepted`、判据面齐备 ⇒ 可开工；其 AC 与本文改写后的口径一致） |
| AC 映射 | 本文 Verification 章 AC1(a)(b)(c)、AC2–AC11；签批判据 S1–S4 单列（与 AC 不同类） |
| 审稿报告 | `.rddf/reviews/ADR-design-010-selection-carrier.md` |
| 谓词真源 | `docs/architecture/design-e2e-predicates.md` — 本文涉及的判定式（定义 D / `E_disclose` / `E_unselect` / `basis` 白名单 / 阶段激活表）一律只引用编号 **P1–P10**（含 **P2c**），**不重述定义式** |

## 背景与问题

`CHOICE.options[].option_id` 与 `OPTION.id` 分属两个标识空间且无绑定 ⇒ ADR-001 AC9「选择一致」恒真、ADR-009「G2 冻结了用户批准的候选」不可证明、`relaxes` 边无字段引用用户确认。

### 实测前提

| 事实 | 证据 |
|---|---|
| `option_id`、`recommendation.option` 是无约束自由字符串 | `graph.schema.json` |
| `CHOICE.options[]` 必填 `option_id`/`label`/`difference(minLength:2)`/`consequence`，分支 `additionalProperties:false` | 同上（复测） |
| `selected_as`/`rejected_in` 方向是 `OPTION → ADR` | `validate.py:49-50` |
| 需求题也带 `recommendation` 与 `deadline_stage=GATE2` | `case2:284,372`、`case4:385` |
| `costs` 是 schema 必填 ⇒ 真实缺陷分支是**空数组**而非字段缺失 | `graph.schema.json` OPTION 分支 |
| `relaxes` 边只允许 `note`，无字段承载事件引用 | `graph.schema.json:868-916` |

### 三版废弃原因（摘要）

- **v1** 根结构：无对应 patch op、S4 无载体、要求预知候选、失去 schema 保护；
- **v2** 物化 CHOICE 但未定字段来源：`label/difference/consequence` 的所有者时序均早于 S4 ⇒ 节点建不出来；
- **v3** 派生规则不确定 + I13 适用域与 ADR-009 白名单不闭合（见下）；
- **v4 → v5**：v4 的「物化期过滤」经实测与 schema `minItems=2` / **P7** / **P2b** 三者互斥（见 §1 的三条依据）⇒ 第 5 版改为「全候选入题 + 选择期阻断」，登记为偏离 **D24**；同时写死 AC1 的 schema 基线与提交边界（BL-1 / BL-2）、新增 **P2c** 求值图分工（BL-8）。

## 决策

由**内核在 S4 末尾物化一道「架构选型 CHOICE」**，`options[].option_id` 直接取 `OPTION.id`，四字段按**规范化的确定性规则**派生；**全部 `OPTION` 候选都入题**，被硬驱动因子判 violated 的候选**留在题内、在选择期被阻断**（不进 `recommendation` / `chosen`，并必须进不可选清单）——该改动由偏离 **D24** 裁决，反转的是本文第 3 轮审稿引入的「物化期过滤」；确认记录**不入图**，由校验器经 `--events` 直读台账核验。全程零 schema 变更。

### 1. 物化时机与候选入题

| 时机 | 动作 |
|---|---|
| **S4 末（三步，见 patch-protocol §3）** | ① **内核 `add_node`**：建该 CHOICE（`id` + `options[]`（= 该图 `OPTION` 全集；其中 `option_id`/`label`/`consequence` **① 即可派生**，而 **`difference` ① 不可派生**——它的基准是 `recommendation.option`，此刻**尚不存在** ⇒ ① 只能写**占位串 `"待派生"`**（⚠️ 该串是**哨兵值**：出现即表示「该题尚未派生完成」⇒ 无状态校验器据此判占位期））+ `deadline_stage` + `status=pending`），并以**空串占位**写入 `default_if_silent`（**占位清单只此一项**——内核写集只覆盖它；`question`/`decider`/`beneficiary` 属 C 类四字段，**归 ② Evaluator 写**，不在 ① 的清单里；① 的 L1 **只校验本信封已写字段**的类型与授权 ⇒ ① 节点在 ② 之前不完整是协议允许的中间态，**BL-18 闭合，2026-12-22**；⚠️ **`difference` 不适用空串占位**——schema 对它要求 `minLength ≥ 2` ⇒ 空串非法）② **Evaluator `set_field`**：写 `recommendation`（含 `option`/`reason`/`flip_condition`）与 C 类四字段（`question`/`decider`/`beneficiary`/`proxy_note`）③ **内核 `set_field`**：写 `default_if_silent` := `recommendation.option`（**定义式**，此时 `recommendation` 已存在）**与全部 `options[].difference`**（按 §2 规则派生；基准 = `recommendation.option` ⇒ **只能在 ③ 派生**）（**重评的可判触发点** = §6 的 `ARCH_RECOMMENDATION_VIOLATED` / `ARCH_SUBJECT_UNDERIVABLE` ⇒ 回 **S4 EVALUATE** ⇒ ③ 全量重抄） |
| G2 | 写 `chosen`（∈ `OPTION.id`）与 `status` |

> ⚠️ **每步提交后跑什么（中间态规则，与 patch-protocol §3 同表）**：① 之后图处于**物化中**（`default_if_silent` 为空 ⇒ 载体未完整）⇒ **I12⑥⑦⑧ 记 `skipped`、不判**；② 之后 ⑤ 的 `recommendation` 合取项开始判；③ 之后判全集。⚠️ **占位期（① 之后、③ 之前）**：`options[].difference` 仍是占位串 ⇒ **AC5 的 difference 半边记 `skipped`**（与 ⑥⑦⑧ 同级）；③ 之后才是终值。① 的 L1 **只校验本信封已写字段**（**不要求 schema `required` 全齐**）⇒ `default_if_silent` 以空串占位即过（同型先例：S1 的 `draft` 校验，见 `design-e2e-stage-validation.md` §3.2）。**「不可判定 ≠ 通过」**：③ 之后必须判，`skipped` 不等于通过。

候选集合的登记不单独设「S3 末」步骤（无载体、重放不可见），统一并入 S4 的**两次内核写入**（① `add_node` 建骨架、③ 回填 `default_if_silent` **与全部 `options[].difference`**）。

**候选入题（解 BL-8；取代原「物化期过滤」）**：`options[]` = 该图 **`OPTION` 节点全集**，**不做任何过滤**。被硬约束违反的候选由 **P2c**（当前图口径的硬违反候选集 `V_cur`）在**选择期**拦截：`recommendation.option ∉ V_cur(当前图)` 且 `chosen ∉ V_cur(当前图)`。

> **为什么不按「过滤」实现**（三条既有约束互斥，实测于五份主夹具）：
> ① `graph.schema.json` 的 CHOICE 分支要求 `options.minItems = 2`，**P7** 定义 D 要求 `len(options) ≥ 2`；而按 S4 口径过滤后 `case2`/`case3`/`case4` **各只剩 1 个候选**（`O-002`）⇒ **造不出合法载体**；
> ② **P2b** 要求被违反的候选在 S5 有 `rejected_in` 边 —— 而**被过滤出题的候选永远拿不到该边**，两条规则互相抵消；
> ③ `E_unselect`（**P2**）含「未被 `rejected_in`」子句，一旦按**当前图**求值即在 S5 后恒空 ⇒ 009 条件 4 与 **I14** 双双静默真空（假绿）。⇒ 过滤方向无法同时满足三者；「全候选入题 + 选择期阻断」是本文与 **D8**（G2 侧义务是「有依据 + 进不可选清单」，不是「移出候选集」）一致的形状。

- 被阻断的候选**不静默消失**：必须由 ADR-009 条件 4 的「不可选清单」列出（载体 = ADR-008 台账 `gate_decision.unselectable[]`，其期望集按 **P2** 在**事件快照图**上求值）；该展示面结构属 **ADR-008**（已补入 §8 同步清单）。
- **全部**候选均被违反（`V_cur = OPTION` 全集 ⇒ 无合法推荐项）⇒ 走 §6 新增的 `ARCH_RECOMMENDATION_VIOLATED`（物化期 FAIL，回 S4 EVALUATE 重评）；若重评后仍为全集 ⇒ 走 ADR-009 决策三的「需求级冲突」：回 G1 谈范围，不得强行入选。

### 2. 字段派生规范（规范化到可重放）

| 字段 | 规则 | 非空保证 |
|---|---|---|
| `option_id` | `OPTION.id` | 必然 |
| `label` | `"{OPTION.id} · {instance} · {style}"` | 含 id ⇒ **同题内必然唯一** |
| `difference` | ① **两个维度段恒定输出**（`Δdecomposition` 与 `Δmechanisms` **各一段**，不因该维度无差异而省略；某维度与推荐项完全相同时仍输出 `Δ<dim>: +[] -[]`），两段分别计算并**分段输出**，不合并成一个集合：`"Δdecomposition: +[A] -[B]; Δmechanisms: +[C] -[D]"`；② 集合元素按 **Unicode 码位升序**排列（等价于 Python 默认 `sorted()` / UTF-8 字节序；**不做** locale / 拼音 / 大小写 / 空白归一）；③ 去重取集合语义；④ 空段仍输出 `+[] -[]`，不得省略；⑤ **相对推荐项自身**时输出 `"基准项(推荐)"`（**整值**，不附任何分段）；⑩ **占位串 `"待派生"` 是哨兵值**：出现在 `options[].difference` ⇒ 该题的 difference 半边记 `skipped`（见 §6）；⑥ **元素连接符 = `", "`**（逗号 + 空格；单元素时无连接符）；⑦ **方向**：`+` = 本候选**多出**于推荐项的元素，`-` = 本候选**缺少**的元素（即推荐项多出的那些）——**两侧都相对推荐项计算**；⑧ 元素**原样输出**（不转义、不 trim）；⑨ **作用域**：`difference` 只呈现 `decomposition` 与 `mechanisms` **两维**，**第三维 `data_ownership`（P9）不呈现** ⇒ `+[] -[]` 双空**不得**读成「结构等价」（等价只归 P9 判定） | 满足 `minLength:2` |
| `consequence` | `"代价: " + costs 按数组原序以 "; " 连接`（不排序、不去重，保留声明顺序） | `costs` 非空才建项（见下） |
| `impact[]` | 固定为 `[]`（架构候选对硬需求的削弱由 `assesses` 表达，不在 impact 重复） | — |

> **黄金样例（规则输出的逐字节基准）**：五份主夹具的 **15 个 `difference` + 15 个 `label` + 15 个 `consequence`**（共 45 个值）= 本表规则的**黄金样例**（逐字节可比；均为**终态**值 ⇒ `difference` 的 15 个值对应 §1 ③ 之后的状态）。⚠️ **其可执行载体已由 change `design-e2e-runtime` 落地并归档（2026-12-15）**：`workflow-transformer/design/derive.py` + `tests/test_derive.py::DeriveGoldenTest::test_45_golden_values`（45 个值逐字节断言，含声明顺序无关性与推荐项整值）；原「本 change 阶段只有人工核对」的历史表述作废。

**`costs` 为空的处理**：`costs` 是 schema 必填，真实缺陷形态是**空数组**。此时**整次物化 FAIL 并报 `MISSING_OPTION_COSTS`**，回退方向 = **回 S3 由 Architect 补 `costs`**（阶段内重试 ≤2 轮后升级人工），**不 reopen G2、不消耗用户额度**，也不得降级为 WARN。⚠️ **不得**「跳过该候选、其余照常入题」——那正是被偏离 **D24** 废掉的过滤形态（会让题内候选数偏离 `OPTION` 全集，进而撞 `minItems = 2` 或使 AC1(b) 的「候选全集」判据红）。与 ADR-003 P5 的分工：P5 是**投影期**校验被推荐候选的 `costs` 用于 `top3_regrets`，本条是**物化期**校验全部候选可入题；两者同因但不同时触发（物化先于投影）。

> **该所有权例外登记为 ADR-001 D21**；「架构选型题不参与 REQ 削弱判定」这一实质收窄单独登记为 **D22**，避免静默掏空 ADR-009 条件 6。

### 2.1 节点自身字段的三类归属（偏离 **D25** / **D26**）

架构选型题**节点自身**的字段按性质分三类，**每类配不同的判据载体**；混成一类会让每种坏法都失去判据。⚠️ **D25 与 D26 互为前置、须同批生效**：**D25** 给 `default_if_silent` 的**写权**（内核）与 C 类四字段的**写权**（Evaluator），**D26** 给它的**值规则**（`default_if_silent` := `recommendation.option`）与 `status` 口径 ⇒ **缺任一条 ⇒ 该字段无写权或无值规则 ⇒ 载体不可实施**。

| 类 | 字段 | **写入者** | 判据载体 | 规则 |
|---|---|---|---|---|
| **A 机械派生** | `id`、`options[]` 的 `option_id`/`label`/`difference`/`consequence`、`deadline_stage`、`default_if_silent` | **内核**（条件化写集 `writer=kernel` ∧ 节点满足 **P7**） | **AC5**（夹具 == 规则输出） | `id` = 重开时按 **P7** 复用既有架构题的 id，否则**从 `C-001` 起**取该图未占用的最小号（**不得 `C-000`**）；覆写用 `set_field`（协议无 `remove_node`）⇒ `pending` 期间 **I12③ 不激活**（`chosen` 无法清空，G2 必然覆写）。`deadline_stage` = `GATE2`。`default_if_silent` := `recommendation.option`（**定义式**，见 D26） |
| **—（不授写权）** | `options[].impact[]`（架构选型题） | **无**（任何角色写它 ⇒ 鉴权失败） | **D22**（架构题 `impact[]` 固定为空）+ I12⑤ | **省略或恒为 `[]`**；条件化写集**不授**该字段（授它等于掏空 D22 的唯一执行手段） |
| **B 事件写入** | `chosen`、`status`、`info_snapshot_hash` | **内核**（`kernel_only_fields`，无条件） | **AC9**（仅凭 `events.jsonl` + `raw/` 可重建）+ **I12⑨** | 内核专属。`status` 的口径见 D26（`defaulted` **仅当** G2 事件 `basis=self_approved`） |
| **C 语义内容** | `recommendation.option`、`recommendation.reason`、`recommendation.flip_condition`、`question`、`decider`、`beneficiary`、`proxy_note` | **S4 Evaluator**（`recommendation` 已在 `roles.evaluator` 内；C 类四字段走条件化写集 `writer=evaluator` ∧ 节点满足 **P7**） | **AC11**（形态 + 引用完整性）+ **I12⑦**（主体准入）+ **AC9**（重放一致） | **不模板化**：由 S4 Evaluator 写，与它已在写的 `recommendation` 同作者、同时点、同一 `kernel_writes` 载荷 ⇒ **零新造文案、单一真源**；代价 = AC5 不再对它们断言「等于规则输出」，改由 AC11/AC9 承担 |

**C 类的判据只到「形态 + 引用 + 准入」，不声称语义正确**（口径见下方范围声明；**2026-12-22 作用域扩展**：值层题——五份夹具中**值层**且带 `recommendation` 的 CHOICE 数，实测 **12**（另有 5 道架构选型题同样带 `recommendation`，合计 **17**）——的 `question`/`reason`/`flip_condition` 与 `decider`/`beneficiary` 适用同一组形态 + 主体准入判据（见 **`ADR-design-008` §4.1**，BL-14 闭合）；`proxy_note` 的 **id 引用子句**仍限 P7）：

| 字段 | 判据（**作用域**：形态/主体准入 = **全部 CHOICE**（2026-12-22 扩展，`ADR-design-008` §4.1）；`proxy_note` **id 引用子句** = 限满足 P7 的 CHOICE） |
|---|---|
| `question`、`recommendation.reason`、`recommendation.flip_condition` | `strip() != ""`；不含未解析占位符（正则 `\{[^}]*\}` 无残留）；文中出现的 `O-\d{3}` / `SH-\d{3}` / `V-\d{3}` / `N-\d{3}` 字面量**必须存在** |
| `decider`、`beneficiary` | ∈ `SH.id`；`decider` 对应 SH 的 `can_express == true` |
| `proxy_note` | `decider == beneficiary` ⇒ 可空；`decider != beneficiary` ⇒ 非空，且**只准引用受益人的 `V-*` / `N-*` id**，被引 id 必须存在且其**主体字段** == `beneficiary`（`N` 用 `subject`、`V` 用 **`attributed_to`** —— `source` 是出处不是主体；出处 = `graph.schema.json` 的 VOICE 分支 `required` 与 NEED 分支 `required`），且**至少引用一个**受益人的 id ⇒ 本条已升为 **I12⑦ 的子句**（不是散文承诺），夹具侧由 `test_landing_order.py` 断言 |

> ⚠️ **`proxy_note` 的 id 引用子句作用域必须限 P7**：既有 **6 条**非空值层题 `proxy_note`（`case2:292/338/384`、`case3:300/346`、`case4:396`）**不含**任何 id ⇒ 全局生效会把它们判红（既有节点迁移归另一 change；AC-C0-8 的禁令只约束 `design-adr010-carrier` 已归档 change 的提交窗口）⇒ 该子句**维持 P7 作用域**。值层题的 `proxy_note` 仍受「`decider != beneficiary` ⇒ 非空」约束（I9，全部 CHOICE）。
> ⚠️ **其余内容的「语义正确性」标 `advisory`**（⚠️ **不得**读成「C 类不受任何判据约束」——形态与引用仍由 AC11/I12⑦⑧ 判，AC9 另保重放一致）——沿用 `docs/architecture/design-e2e-predicates.md` §9.6 的先例，不新造语义；**「不可判定 ≠ 通过」**：S7 发布链上存在未满足的 `[advisory]` 依赖 ⇒ 一律判**不可发布**。**值层题同类字段的形态 + 主体准入判据已由 `ADR-design-008` §4.1 裁决（2026-12-22，BL-14 闭合）**；其 `proxy_note` id 引用子句仍限 P7（同上）。

**写权载体（偏离 D25 的第一项）**：`compiler/domains/design/role_write_allowlist.json` 的写集是**字段级、无节点实例条件**的 ⇒ 表达不了「内核仅对架构题可写」。⇒ 本次落地**新增条件化写集**（数据形状，判定逻辑仍在域实现，遵 ADR-011 §1），**两条**、写入者互斥不重叠：① `writer = kernel` ∧ 节点满足 **P7** ⇒ 内核可写 `id` / `options[]` 的 `option_id`/`label`/`difference`/`consequence` / `deadline_stage` / `default_if_silent`（**不含** `options[].impact[]`：D22 规定架构题 `impact[]` 固定为空 ⇒ 省略即可；**不含** C 类四字段）；② `writer = evaluator` ∧ 节点满足 **P7** ⇒ Evaluator 可写 C 类四字段（`question`/`decider`/`beneficiary`/`proxy_note`；`recommendation` 已在 `roles.evaluator` 内，无条件）。**每个字段只有一个合法写入者**（鉴权模型要求「拒得掉错误的那个」）。**值层题的同名字段维持 specifier / driver 不变**（时序正确，不该被一并改判）。⇒ 该形状的**实现**已由 change `design-e2e-runtime` 落地并归档（2026-12-15）：`compiler/kernel/patch_auth.py` 消费 `conditional_grants`（条件化写集判定），域侧 P7 可执行表达见 `workflow-transformer/design/materialize.py`；本条只把**规格**写死。

## 3. 架构选型题的识别（唯一，三处共用）

> **定义 D** 的**唯一权威表述见 `docs/architecture/design-e2e-predicates.md` P7**（本文不保留副本；副本即漂移源）。

I12①、投影器取载体、`apply_patch` 的**架构题写权判定**（内核 ∧ **P7**，见 D25 的条件化写集），**三者必须共用同一实现**。禁止按「带 `recommendation`」或「`deadline_stage=GATE2`」识别（实测均会误取需求题）。

支持范围：**单架构选型图**。多于一个满足 D ⇒ I12① FAIL → `BLOCKED` 人工裁决（无出路的阻断等于死锁）。多架构并行/跨图不在本文范围。

### 4. 两条新不变量（附加，不改 I0–I11）

| 编号 | 判定 | 激活阶段 |
|---|---|---|
| **I12** | ① 满足定义 D 的 CHOICE 恰有一个（0 ⇒ 见 §6；>1 ⇒ FAIL→BLOCKED）；② `recommendation.option ∈ OPTION.id`；③ `status≠pending` 时 `chosen ∈ OPTION.id` 且属于该题 `options[].option_id`；④ **`chosen` 经 `selected_as` 指向的那个 ADR，其架构决策归属由该 ADR 反查确定**——可机判口径：`chosen --selected_as--> ADR_x`，且**不存在**另一个 OPTION `≠ chosen` 也 `selected_as` 到 `ADR_x`；即「同一 ADR 不得同时选中两个架构候选」；⑤ **`recommendation.option ∉ V_cur(当前图)` 且 `chosen ∉ V_cur(当前图)`**（`V_cur` 的真源见 `docs/architecture/design-e2e-predicates.md` **P2c**；**按当前图求值** ⇒ `rejected_in` 生成后义务**不消失**，reopen 后换选到被违反的候选同样拦下）= ADR-009「I8 > 条件4 > 条件6」优先级在图上的表达。**注意 ⑤ 与披露侧的分工**：本文不再判「题内含被违反候选」——那在 D24 之后是**被强制的配置**；「谁必须进不可选清单」由 **P2**（快照图口径）承担，归 009 条件 4 与 ADR-008 I14；**⑥** `default_if_silent == recommendation.option`（**等式**，非「∉ V_cur」——后者是 ⑤ 的推论；夹具写 `recommendation=O-001` + `default=O-002`（两者都合法）当前**全绿**，等式才咬得住）；**⑦** 主体准入：`decider`/`beneficiary` ∈ `SH.id` 且 `decider` 的 SH `can_express == true`，且 `decider != beneficiary` ⇒ `proxy_note.strip() != ""` **且 `proxy_note` 引用的每个 `V-*`/`N-*` id 必须存在、其主体字段（`N` 的 `subject` / `V` 的 `attributed_to`）== `beneficiary`、且至少引用一个受益人的 id**；**⑧** C 类形态：`question`/`recommendation.reason`/`recommendation.flip_condition` 非空、无未解析占位符、引用的 `O-\d{3}`/`SH-\d{3}`/`V-\d{3}`/`N-\d{3}` 存在；**⑨** 架构题（非 pending）必须有 `info_snapshot_hash`（缺失 ⇒ **FAIL**，见 `ADR-design-008` §3 I14① / AC12；⑨ 保留仅因激活时点差异，G2 之后激活）。**⑥⑦⑧ 的作用域**：⑥ 仍限满足 P7 的 CHOICE；**⑦⑧ 的形态 + 主体准入**自 2026-12-22 起扩至**全部 CHOICE**（值层题同口径，见 `ADR-design-008` §4.1 / AC13）；**⑦ 的 `proxy_note` id 引用子句仍限 P7**（值层题只判「`decider != beneficiary` ⇒ `proxy_note` 非空」，已由 I9 覆盖） | S4 激活 ①② 与 ⑤ 的 `recommendation` 合取项、⑥⑦⑧；`chosen` 合取项与 ③④⑨ 在 G2 之后激活全部（物化即知推荐是否命中被违反候选） |
| **I13** | `∀ ADR --relaxes--> REQ`：**先从图侧独立导出期望集** = **P1** `E_disclose` 在该 REQ 上的投影（`E_disclose` 的**唯一权威定义见 `docs/architecture/design-e2e-predicates.md` P1**；其推导**不按 `strength` 过滤**——硬/软都产出期望；字段名映射 `c.id`↔`choice`、`im.req_id`↔`req` 见 P1），得 `{choice, chosen_option_id, req, effect}`；再要求台账中**按 `c.info_snapshot_hash` 定位的当前有效 `gate_decision` 事件（G1 或 G2；且未因后续 reopen 对该 CHOICE 作废，见真源 **P10** / 偏离 **D30**）**的 `confirmed_conflicts[]` 中存在**逐字段相等**的指纹；`basis` 是否被接受**由 P4 白名单按 REQ 强度裁决**；`REQ.strength` 与 EXT 支撑链**按图重算**，禁止采信台账自报值 | 仅 **S7 终态**（激活阶段见 P5.2） |

**CB5 的修法（v3 → v4）**：v3 在期望集推导里加了 `strength=hard` 过滤，导致「软 REQ 的合法放宽」要么被判 FAIL（字面读）、要么完全无人核验（宽读），两者都与 **P4** 的白名单不一致。v4 **去掉该过滤**，强度差异只在 `basis` 准入这一步体现；软 REQ 缺确认使用独立错误码 **`RELAX_CONFIRMATION_MISSING`**（区别于 `MISSING_ARCH_SELECTION`）。

I13 的期望集**从图导出**，因此拿另一道题的确认无法洗白。

### 5. 校验器入口（CLI 契约）

```
python3 design/validate.py <graph.json> [--stage <S0..S7|G1|G2>] [--events <path>] [--g2-rev <n>]
```

- `--stage` 由调用者显式传入，**不由图内容猜测**（猜会让 I12① 在 S4/S7 行为不一致）；`validate_stage` 由 ADR-003 的重构提供；
- `--stage` 的取值集合**必须含 `G1` 与 `G2`**（I14 在 G1 / G2 / S7 激活，见 P5.2）——沿用 `S0..S7` 会使 I14 在 G1 无处执行、该不变量被静默跳过；
- 未传 `--events` ⇒ I13 记 `skipped(no_events_ledger)` 并在结构化输出中列出；
- 不传新参数时 `validate.py`/`project.py` 行为逐字节不变（保 34 项回归）。

### 6. 缺失语义与 `skipped` 的阻断责任

| 状态 | 判定 |
|---|---|
| S1–S3 无该 CHOICE | 正常 |
| S4 缺 `recommendation.option` | `MISSING_ARCH_RECOMMENDATION`，整次投影中止零写出 |
| **S4 物化时 `recommendation.option ∈ V_cur(当前图)`**（推荐命中被违反候选；`V_cur` = 全部候选是其退化情形） | FAIL **`ARCH_RECOMMENDATION_VIOLATED`** ⇒ 回 **S4 EVALUATE** 重评（阶段内 ≤2 轮后升级人工）；**不 reopen G2、不消耗用户额度、不得降级为 WARN 后任选一项**；重评后仍无合法项（`V_cur = OPTION` 全集）⇒ 走 ADR-009 决策三「需求级冲突」回 G1 |
| **G2 时 `chosen ∈ V_cur(当前图)`** | FAIL `MISSING_ARCH_SELECTION` 的选定分支（同码不同 `affected.reason`，与「缺 `chosen`」区分开）⇒ G2 重新呈现并换选，**不 reopen G2** |
| **S4 物化时该图不存在 `can_express == true` 的 SH**（⇒ 主体无从取） | FAIL **`ARCH_SUBJECT_UNDERIVABLE`** ⇒ 回退 = **回 S1 / G1 补 SH** 或人工裁决（不消耗用户额度）；⚠️ **不是** I12① 的 `BLOCKED`（两者混用会把「无主体」误报成「多架构」） |
| 架构题 `status = defaulted`，但其 G2 事件 `basis ≠ self_approved`（或**未带 `--events`**） | **记 `skipped`**，该题**不可发布**（图内 `defaulted` 与 `silent_default` 不可区分 ⇒ 无台账即未判；**不得**判通过，偏离 D26）。**传递路径**：该 `skipped` 由 **G2 阶段的校验**产生 ⇒ **S7 发布门读该题的 `skipped` 状态**（与 I13 的 `skipped` 同一通道，§6 末行纪律）⇒ 只要有一道架构题处于 `skipped`，S7 即判**不可发布**；判定者 = S7 的发布链校验器（实现属 change `design-gate-machine`） |
| 该图 `OPTION` 节点数 < 2 | 无法物化（schema `options.minItems = 2`）⇒ **不建该题**，按「满足 D 的 CHOICE = 0」走上两行的既有分支，不得凭空补一个假候选凑数 |
| S5/S6/S7 缺该 CHOICE 或其 `chosen` | FAIL `MISSING_ARCH_SELECTION` |
| S5/S7 存在 `options[].difference == "待派生"`（**哨兵未消** ⇒ 物化未完成） | FAIL（**物化未完成**）⇒ 回 **S4 物化**（**不 reopen G2**）；占位期（① 之后、③ 之前）该题的 difference 半边记 `skipped` |
| S7 存在 `relaxes` 但缺对应确认 | FAIL `RELAX_CONFIRMATION_MISSING` |
| **发布链（S7）上 I13 = skipped** | **判为不可发布**；`skipped` 仅允许出现在夹具回归/离线校验，且必须显式标注 |

v3 曾写「S5 的 `relaxes` 写入须引用 G2 事件序号，由 `apply_patch` 校验」——**不可实施**（`relaxes` 只允许 `note`）。v4 改为协议级：`patch-protocol §1/§2` 增「提交批内含 `relaxes` ⇒ 信封必须携带 `g2_rev` 引用」（键集封闭并集与写入者/错误分流见 `ADR-design-001` **D31**）。⚠️ 信封 `g2_rev` 仅指 S5 提交批的 G2 代次；确认事件定位走 **P10**（按 `c.info_snapshot_hash` 定位 G1 或 G2 的有效事件）。

### 7. 权限

**写权按「节点类别」而非「字段」判定**（偏离 **D25**）：**内核**与 **S4 Evaluator** 各有一份**条件化写集**（`writer` ∧ 节点满足 **P7**）—— 内核写 **A 类**（`id` / `options[]` 的 `option_id`/`label`/`difference`/`consequence` / `deadline_stage`）与 `default_if_silent`；**S4 Evaluator 写 C 类**（`recommendation` 与 `question`/`decider`/`beneficiary`/`proxy_note`）⇒ **每个字段只有一个合法写入者**（鉴权模型要求「拒得掉错误的那个」）；**值层题的同名字段维持 specifier / driver**。`chosen` / `status` / `info_snapshot_hash` 仍**内核专属**（allowlist `kernel_only_fields`）。⚠️ **`recommendation` 由 S4 Evaluator 写**（它本就在 S4 写 `assesses` 与 `recommendation`）——本文旧文「`recommendation` 仅内核可写」与 `role_write_allowlist.json` 的现状冲突（allowlist 判 evaluator），本版以 **Evaluator** 为准并同步该数据文件。内核建节点须以 `add_node` 形态写入 `kernel_writes`，以支撑无 LLM 重放（**含 `question`/`proxy_note` 等 C 类内容** ⇒ AC9 覆盖它们）。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| **A″. 内核物化 + 规范化派生 + 全候选入题 + 选择期阻断（选定，第 5 版）** | 采纳 | 零 schema 变更；复用既有 GATE/确认/代次机制；派生规则确定到可重放；且是**唯一**同时满足 `options.minItems = 2`、**P7** 定义 D、**P2b** 与 ADR-001 **D8** 的形状 |
| A′. 内核物化 + 规范化派生 + 物化期**过滤**（v4 曾选定，**本批被反转**） | 反转（登记为 **D24**） | 反转对象 = 第 3 轮审稿 `SF-物化未过滤` 的处置（台账 `.rddf/reviews/ADR-design-010-selection-carrier.md`）。反转依据（三条实测互斥）：① 过滤后 `case2`/`case3`/`case4` 各只剩 1 个候选 ⇒ 撞 schema `minItems=2` 与 P7 `len≥2`，**造不出合法载体**；② 被过滤的候选永远拿不到 `rejected_in` 边 ⇒ 与 **P2b** 互相抵消；③ `E_unselect` 若按当前图求值，S5 后恒空 ⇒ 009 条件 4 与 **I14** 双双真空。I12⑤ 原本要拦的东西（被违反的候选被推荐 / 被选中）**由 A″ 的 `V_cur(当前图)` 完整保留**，判别力未削减 |
| A. 根结构 `selection` | 废弃 | 无对应 ops、S4 无载体、要求预知候选、根为开放对象失去保护 |
| B. Specifier 在 S1 预填 OPTION id | 否决 | S1 早于 S3，真实预知与越权 |
| C. 改 schema 追加 `selects` 边 | 不需要 | 复测确认枚举追加向后兼容（v1 的「无迁移器」理由作废），但 A′ 已达同等判定力 |
| D. 只在投影层造推荐/绑定 | 否决 | 用投影自证投影 |
| E. 新增 `SELECTION` 节点类型 | 否决 | 真实理由是**语义污染**（节点 id 空间、`build_index`、stale 传播、可见范围），非迁移成本 |
| F. 确认不入图、直读台账 | **并入 A′** | 台账已是权威源，图内再抄造成双源漂移与自报面 |
| G. 该题字段由 Driver/Specifier 补写 | 否决 | 时序均早于 S4 且阶段鉴权会拒；也等于把架构候选属性冒充用户价值后果 |

## 后果 / 代价

**正面**：schema 与夹具之外的字节守卫不变；AC9 的两段合取同空间可判；确认核验单一权威源；软 REQ 与硬 REQ 都在 I13 覆盖内且准入规则分离。

**负面**：架构方案选择被建模为 CHOICE（D19），内核获得派生写权（D21）与「不参与削弱判定」的收窄（D22）；五份夹具需在 change 0 补该节点并重算 `SHA256SUMS`。

**风险**：
- 派生文案是机械拼接，展示可读性弱（模板归 `compiler/domains/design/` 声明）；
- I13 仅 S7 激活，绕过信号偏晚；
- 多架构并行不支持，FAIL 后需人工拆分。

## Verification（可勾选验收判据）

- [ ] **AC1(a) schema 基线（落地期判据，不是签批判据）** `graph.schema.json` 的字节基线 = **本文落地 change 首个提交的父提交**；本条约束的是**该 change 的全部提交**都不得改该文件，**不要求**它相对「010 起草时」不变——经 ADR-012 **D23** 授权的 `data_ownership` 增量已在 `66befd0` 落地，故「相对 010 起草时不变」这一读法**自该提交起恒假且不可恢复**，不作候选读法（历史登记见 `.rddf/roadmap.md` BL-1 的裁决）。断言载体 = `compiler/tests/test_landing_order.py` 对 change 0 **每个**提交的 `must_not_contain=[graph.schema.json]`。
- [ ] **AC1(b) change 0 的提交边界（路径集相等 + 解析级内容判据，两者同时成立）**
  1. **路径集相等**：change 0 窗口内**每个**提交的 diff 路径集**都是** {五份 `graph.json`、2 份 plan 夹具、`compiler/fixtures/SHA256SUMS`} 的子集，且**全部提交的并集恰等于**该集合（照 `test_012_frozen_path_set` 的 `assertEqual(sorted(paths), FROZEN)` 形态，**不是** `must_contain` 子集语义——子集语义放行任何额外路径）。窗口 = 首个改主夹具的提交 → 关闭提交之前；窗口内**所有**提交都受此约束（不只改图的那些）。
  2. **解析级内容判据**：① `nodes` 增集恰为「1 个满足 **P7** 定义 D 的 CHOICE」且删集为空；② `edges` 增删集为空，既有边的差异**只**落在 `type == "assesses"` 的 `note` 键；③ **既有节点的字段差异集为空**（给 `OPTION` 增字段一类改动必然命中此条）；④ 比较口径 = **解析 JSON 后按键级差分**，**键序 / 缩进 / 换行不算差异**（`h(g)` 以 `sort_keys` 规范化 ⇒ 重格式化不改 `design_hash`）；⑤ 2 份 plan 夹具：差异只落在 `design_hash` 与 `critical_path.computed_from` 两个键，二者**相对基线均已变化**、按**字符串**互相相等（非空），**且等于当前图的 `h(g)`** —— 具名断言 = `workflow-transformer/design/tests/test_cascade.py::PlanBindingTest.test_plan_bound_to_current_graph`（用 `design/project.py` 的**唯一** `h()`，**不读 `handoff.json`** ⇒ 不受 BL-6 窗口影响）。⚠️ **不得拿 `plan/validate_plan.py` 当这条的载体**：它判的是 `plan.design_hash == handoff.design_hash`（比对**已提交**的 handoff），在窗口内于**纯净树上必红**（2026-12-14 实测 `plan/tests` 4 项红；全系统回归之所以绿，是 `design/run_regression.sh` 先就地重写了 handoff = 自证）。⚠️ **重算的具体流程（2026-12-14 沙箱实测）**：`plan/gen_fixtures.py:8` 的哈希源是**磁盘上的 `design/<case>/handoff.json`** ⇒ 在 BL-6 窗口内**直接跑生成器**会把旧哈希抄进 plan（实测两例都得到 `sha256:a9ffd9b1…` / `sha256:70be2a53…` ≠ `h(g)`），后果是 `validate_plan.py` 反而**变绿**（plan 与旧 handoff 自洽）而 plan↔图的绑定被悄悄破坏 —— **窗口被假绿方式关掉**。⇒ 正确顺序：在**临时树**里先按固定注入串重算 handoff（`PROJECT_CLOCK=1970-01-01T00:00:00Z python3 design/handoff.py design/<case>/graph.json`），再在该临时树跑 `plan/gen_fixtures.py`，把生成的两份 `plan.json` 取回仓库；**仓库内的 `handoff.json` 不得改动**（`ADR-011` AC8 第 6 条）。禁止手改 `design_hash`。
  3. ⚠️ **`SHA256SUMS` 不得作为本条的证据**（清单只含哈希、且本 change 会重算它 ⇒ 既不能证有也不能证无）。⚠️ **本条不用「新增行含 `data_ownership`」这类关键字网**：整文件重格式化会让**所有行**都成为新增行 ⇒ 误红，而 ③「既有节点字段差异集为空」在语义上已完整蕴含它 ⇒ 关键字网只保留给**没有内容判据**的 change A。
  4. **排序约束的承载**：「012 早于 change 0」由 `test_landing_order.py` 的 `CONSTRAINTS` + `prefix_violations` 承担；内容断言与文本网是补充，**不是**唯一强制点。
- [ ] **AC1(c)** `SHA256SUMS` 是**重算**而非**重新生成**：条目**数**与条目**路径集**均不变，仅确实变更的文件其哈希被更新。断言对象 = 清单 diff（未变更条目的哈希被无理由改写 ⇒ 红）。
- [ ] **AC2** I12 反例**六条**：两个满足 D 的 CHOICE、`recommendation.option` 非 OPTION id、`chosen` 不在该题 options 内、**同一 ADR 被两个 OPTION `selected_as`**、**`recommendation.option ∈ V_cur(当前图)`**、**`chosen ∈ V_cur(当前图)`** ⇒ 均 FAIL。⚠️ 后两条必须**在同一张图上补出 `rejected_in` 之后再跑一次仍红**——这是 P2（快照口径）会真空、只有 **P2c**（当前图口径）拦得住的形态；只测「题内含 violated 候选 ⇒ FAIL」是**已被 D24 反转的旧反例**，不得保留。
- [ ] **AC3** 改选场景：推荐 `O-001`、用户选 `O-002`、`selected_as(O-002→ADR)` ⇒ PASS 且 `recommendation` 不被重写。
- [ ] **AC4** I13 反例六条：无台账、指纹不匹配、`basis` 与图内 `status` 冲突、`ext_supported` 与重算不符、确认事件非 `c.info_snapshot_hash` 定位的有效事件（或已因 reopen 对该 CHOICE 作废，见 P10）、**软 REQ 缺确认报 `RELAX_CONFIRMATION_MISSING`**；**正例：软 REQ + `basis=self_approved` 且满足白名单 ⇒ PASS**（CB5 的双向验证）。
- [ ] **AC5 派生确定性**：对同一组图，以**不同数组声明顺序**的 `decomposition`/`mechanisms` 输入按 §2 规范化后 ⇒ 输出字节相同；推荐项自身输出 `"基准项(推荐)"`；夹具手写值必须等于规则输出。**A 类字段**（`id` / `options[]` 四字段 / `deadline_stage` / `default_if_silent`）在夹具中必须**逐字节等于规则输出**：`id` 从 `C-001` 起取该图未占用的最小号（**不得 `C-000`**）、`deadline_stage` = `GATE2`、`default_if_silent` == `recommendation.option`（**等式**，偏离 D26）。**黄金样例** = 五份主夹具的 45 个派生值（15 × `difference` / `label` / `consequence`，逐字节）；✅ **其可执行载体已落地**（2026-12-15，change `design-e2e-runtime` 归档）：`derive.py` / `materialize.py` + `test_derive.py` / `test_materialize.py`（45 值逐字节、A 类字段与夹具一致）。原「change 0 阶段只有人工核对 / 实现落地前不得声称已机器验证」的阶段限定结束。⚠️ **占位期**（§1 ① 之后、③ 之前）`difference` 仍是占位串 ⇒ **本条的 difference 半边记 `skipped`**。
- [ ] **AC6** 识别函数唯一（I12①、投影、鉴权共用一处定义，定义体见 **P7**），且在 `case2`/`case4` 上取到架构题而非需求题。
- [ ] **AC7** 不传新参数时 34 项回归逐字节不变且全绿。
- [ ] **AC8** 阶段感知四条缺失语义分别命中不同错误码；S7 发布链上 `I13=skipped` ⇒ 不可发布。
- [ ] **AC9** 内核 `add_node` 记入 `kernel_writes`，仅凭 `events.jsonl` + `raw/` 可重建该 CHOICE —— **包括 B 类（`chosen`/`status`/`info_snapshot_hash`）与 C 类（`question`/`recommendation.reason`/`flip_condition`/`decider`/`beneficiary`/`proxy_note`）**全部字段**（不是只重建 `options[]`）；C 类内容由 S4 Evaluator 写 ⇒ 与 `recommendation` 同一载荷。
- [ ] **AC11 C 类形态与引用完整性**（**作用域**：`question`/`recommendation.reason`/`recommendation.flip_condition` 的形态、`decider`/`beneficiary` 的主体准入 = **全部 CHOICE**（2026-12-22 由 `ADR-design-008` §4.1 扩至值层题，BL-14 闭合）；`proxy_note` 的 **id 引用子句** = **限满足 P7 的 CHOICE**）：`question` / `recommendation.reason` / `recommendation.flip_condition` **非空**、无未解析占位符（正则 `\{[^}]*\}` 无残留）、文中出现的 `O-\d{3}` / `SH-\d{3}` / `V-\d{3}` / `N-\d{3}` 字面量**必须存在**；`decider` / `beneficiary` ∈ `SH.id` 且 `decider` 对应 SH 的 `can_express == true`；`decider != beneficiary` ⇒ `proxy_note.strip() != ""`（全部 CHOICE，I9 同）；**架构选型题**（P7）另判 `proxy_note` 引用的**每个** `V-*` / `N-*` id **必须存在**、其**主体字段**（`N` 的 `subject` / `V` 的 **`attributed_to`**——`source` 是出处不是主体）**== `beneficiary`**，且**至少引用一个**受益人的 id（= **I12⑦ 子句**，非散文承诺）。**反例自检**：每条各一个合成反例（空串 / 未解析占位符 / 引用不存在的 id / `SH-404` / `can_express=false` 的 decider / 与受益人无关的 `proxy_note`；**且值层题上**的空串 / 占位符 / 悬空引用 / 主体准入各一例）⇒ 必须红。⚠️ **`proxy_note` 的 id 引用子句不得全局化**：既有 **6 条**非空值层题 `proxy_note`（`case2:292/338/384`、`case3:300/346`、`case4:396`）不含 id ⇒ 全局化会把它们判红（既有节点迁移归另一 change；AC-C0-8 的禁令只约束 `design-adr010-carrier` 已归档 change 的提交窗口）。
- [ ] **AC10 候选入题与选择期阻断（取代原「物化过滤生效」）**：含 violated 候选的图（如 `case:966`）中该候选**仍在** `options[]` 内，且 (i) 不落在 `recommendation.option` / `chosen` 上；(ii) 出现在不可选清单（`unselectable[]`；期望集按 **P2** 在**事件快照图**上求值）且 `assesses.note.strip() ≠ ""`；(iii) **补上 `rejected_in` 之后按当前图再跑一次仍判红**（证明走的是 **P2c**，不是会被 `rejected_in` 架空的 P2）。另：某候选 `costs` 为空数组 ⇒ FAIL 并回 S3，不 reopen G2；`V_cur = OPTION` 全集 ⇒ FAIL `ARCH_RECOMMENDATION_VIOLATED` 并回 S4 EVALUATE（不得降级 WARN、不得任选一项）。

## 本文自身的签批判据（「这份 ADR 能否转 `Accepted`」，与上面的 AC 不同类）

> 本小节是 010 的**签批判据**，形态与 `ADR-design-011` 元数据段的先例一致：按**自身前置**判定，**不受** `ADR-design-001` §「本文档自身的签批判据」里「真实模型垂直切片完成」那条约束——该条的作用域是 001 自身；若读成全局规则，则 `010 → change 0 → 垂直切片 → Accepted → 010` 成环。

- [x] **S1** §8 同步清单全部条目完成（含 planner 行）。**证据**：上表 15 行逐行「本批已完成」（allowlist 行 = **数据形状**完成、域实现归 `design-e2e-runtime`；planner 行 = roadmap 侧完成，improvement 措辞同步 = **R3**）。
- [x] **S2** BL-1 / BL-2 / BL-8 已在本文写死（分别是 AC1(a) 基线、AC1(b) 提交边界、§1 候选入题 + **D24**）。
- [x] **S3** 本批全部 BLOCKER 已经过**一次闭合确认**（第 9 轮复审：B2 / B6 闭合、无新 BLOCKER），且审稿台账**追加**了本轮条目。
- [x] **S4** 关联 change `design-adr010-carrier` 已落库且其 AC 与本文改写后的口径一致（第 9 轮复审前修正 `AC-C0-9` 与三处「BL-9 未闭」表述 ⇒ 现已一致）。

**AC 的可判性三态（每条必须落在其中一格，不得留空）**：

> ⚠️ **「三态」= 三类标签**；表中的行数以当前实际为准——本表 3 行 = 3 类（2026-12-15：`[待实现:design-e2e-runtime]` 行已随该 change 归档而消去）。

| 标签 | 含义 | 本文条目 |
|---|---|---|
| `[已可判]` | 断言载体已存在，可红可绿 | AC1(a)(b)(c)、AC3、AC6、AC7、AC9、**AC11 的架构题（P7）半边**（C 类形态与引用完整性；载体 = `test_landing_order.py` 的 I12⑦/⑧ 断言；⚠️ 该载体只校验新增的那一个架构 CHOICE，**不覆盖**值层题扩域半边）、**AC5**（含 `label`/`consequence`/`difference` 全部 45 个黄金值；载体 = `workflow-transformer/design/derive.py` + `test_derive.py`，2026-12-15 由 change `design-e2e-runtime` 落地）、**AC11 的值层题扩域半边**（⚠️ **2026-12-23 上移**：载体 = `workflow-transformer/design/tests/test_gate_predicates.py::AC13ValueLevelShapeTest` —— 值层题正例 + 定向反例，红因 = `I12_SHAPE` / `I12_SUBJECT`；运行时 `evaluate_i12` 遍历**全部 CHOICE**、不以架构题 `hits` 作总开关，仅对 P7 追加 `proxy_note` id 引用子句；载体闭合证据见 `.rddf/reviews/adr-008-ac13-fieldcheck-verify.md`） |
| `[待实现:design-gate-machine]` | 已签但依赖校验器 / 闸门机落地，现无断言载体 | AC2 六条、AC4 全部、AC8 各分支、AC10 的 (i)(iii)（⚠️ 2026-12-23 同步：**AC2 六条 / AC4 / AC8 / AC10 (i)(iii) 保留原状**；**AC11 的值层题扩域半边已上移 `[已可判]`**（见上行）—— 本文其余 AC 的载体核验不在 ADR-008 同步批次范围内） |
| ~~`[未可判:ADR-008]`~~ → **实现待办**（2026-12-23 重分类：ADR-008 已 `Accepted`，结构落点生效） | 原「已签但依赖 ADR-008 结构生效」的条件已满足；现为无持久断言载体的实现项 | AC10 的 (ii) 半边、I13 的「知情」半边（实现待办；与 `[待实现:design-gate-machine]` 同格） |

⚠️ **三态不可合并**：`[未可判:ADR-008]` 只用于**真依赖 008 结构**的条目——台账记录形状归 **ADR-009 条件 6(a)**、校验器 `--events`/`--stage` 归本仓实现，把它们一并标成「只差 008」会在 008 生效后留下一批**永久无人认领**的空洞判据。
⚠️ **不可判定 ≠ 通过**（沿用 §6 末行纪律）：S7 发布链上只要存在 `[未可判:*]` 项未被满足 ⇒ 一律判**不可发布**，不得判「可发布」。
⚠️ **2026-12-23 同步**：ADR-008 已转 `Accepted`（`.rddf/reviews/ADR-design-008-acceptance-review.md`）⇒ 原 `[未可判:ADR-008]` 一类**不再有效**，其条目并入实现待办；「未满足即不可发布」照旧（实现未落前仍阻断，**不是**豁免）。

## 8. 同批原子同步清单（生效前置）
|---|---|---|---|
| `docs/adr/ADR-design-001-e2e-flow.md` | 登记 D19/D20/D21/**D22**；修正 D10 与 D11 归属（D11 改由**另立 ADR-design-012** 承接）；「条件 4/6 优先级图上表达」标注为**已由 I12⑤ 承接**；删除「未决项」中「010 尚未起草」的过期表述；**第 5 版新增**：偏离表登记 **D24**（反转本文 v4 的物化期过滤；一条覆盖 P2 求值图参数 + 新谓词 **P2c** + 全候选入题），并把 **D21** 的「`costs` 为空 ⇒ 不建该候选」改写为「整次物化 FAIL、不得跳过单个候选」（否则与 D24 矛盾 ⇒ 实施方会写出候选数 <2 的题而撞 `minItems = 2`） | architect / builder | **已完成** |
| `docs/adr/ADR-design-003-projector.md` | §2 载体指向本文与定义 D（**P7**）；`MISSING_ARCH_RECOMMENDATION` / `MISSING_OPTION_COSTS` 分工写明（物化期 vs 投影期） | architect / builder | **本批已完成** |
| `docs/adr/ADR-design-011-project-layout.md` | §6/AC7 计数增补（010 条目）——本批实际增项为「共享谓词真源」行，计数 9→10（冲突处置见 011 §6 的留痕段） | architect / builder | **本批已完成** |
| `docs/architecture/design-e2e-patch-protocol.md` | `kernel_writes` 增 `add_node` 形态；`gate_decision` 增 `g2_rev`（D31 修订：事件只写 `rev`、无独立 `g2_rev` 事件字段；信封 `g2_rev` 为条件键，见 `ADR-design-001` **D31**）；新增信封规则「含 `relaxes` 的提交批必须带 `g2_rev`」；§3 鉴权矩阵同步**条件化写集**；**修正两处失效表述**：示例里的 `"id":"C-ARCH"`（违反 `C-[0-9]{3}`）与「`chosen` 取 `options[].option_id`，**不是** `OPTION` 节点 id」（D19 之后 `chosen` **就是** `OPTION.id` ⇒ 该句已成假命题）；落**架构选型题的两步序列**（内核 `add_node` 建骨架 → Evaluator `set_field` 写 `recommendation` + C 类四字段 → 内核 `set_field` 写 `default_if_silent` := `recommendation.option`；**重评时 ③ 与 ② 同批重抄**）与**同一提交只允许一个 `role`** ⇒ ①②③ 是三个信封；**§3 三步序列同步 v6 澄清**：① 的 `options[]` 里 `difference` 改为**占位串 `"待派生"`**（① 不可派生，基准属 ②）、③ 改为**与 `default_if_silent` 同批回填全部 `options[].difference`**、并把「重评时 ③ 必须与 ② 同批重抄」扩为「③ 回填 `default_if_silent` **与全部 `options[].difference`**」；另补 §3 的**中间态规则**（占位期 AC5 的 difference 半边记 `skipped`） | architect / builder | **本批已完成** |
| `docs/architecture/design-e2e-stage-validation.md` | S4/G2 行「允许创建」补内核物化 CHOICE 与派生；`:42` draft 校验措辞修正；**本批新增**：§3.5 G2 侧与 §4 条件 4 写明求值图 = 快照图、判定方 = **P2c**（当前图），消除同文档内并存的两种口径；**第 6 轮补**：阶段矩阵 S4 行的 I12 子集由旧口径 `I12①②` 改为携带规范串（激活阶段切分的**第四个落点**，此前是 B6 的最后一处残留），并纳入守卫 site 列表 | architect / builder | **本批已完成** |
| `docs/adr/ADR-design-008-gate-disclosure.md` | 已起草：披露载体在台账 `gate_decision.disclosed[]`；本文 §1 的「被阻断候选不得静默消失」指向其 `unselectable[]`，I13 的期望集与 008 的 I14 **同源**；**本批新增**：I14 与 §5 失效锚的求值图 = **本事件自己的快照图**、「候选域」措辞二义已写死为 `G` 内 `OPTION` 集合（不新增事件字段）、§6 补「快照图须可由 `events.jsonl` + `raw/` 重建」的新增义务 | architect / builder | **本批已完成** |
| `docs/adr/ADR-design-009-g2-gate.md` | 激活表增 I12/I13（连同 I14 一并归入真源 **P5.2**）；「S5 侧不可闭环」改为「闭环判据在 S7 执行」；显式声明「架构选型题不参与 REQ 削弱判定，值层题 `impact[]` 通道不变」；条件 4 的不可选清单义务与 ADR-008 的依赖写明；**本批新增**：条件 4 的期望集求值图 = 快照图（不按当前图，否则 S5 后恒真空）；**本批新增**：条件 5 增子句（架构题 `status=defaulted` ⇒ G2 事件 `basis` 须 `self_approved`，须带 `--events`，否则记 `skipped`）；决策三增行（架构题代决**仅限 `self_approved`**；`silent_default` **不适用**） | architect / builder | **本批已完成** |
| `docs/architecture/design-e2e-predicates.md` | **本批新增**：P2 定义式加求值图参数 `G` 与其取值指派；新增 **P2c** `V_cur`；§1 总表增 P2c 行并改写 P2 行的引用方；§11 守卫 G-b 扩到缺参旧式、新增 **G-h** | architect / builder | **本批已完成** |
| `compiler/tests/test_predicate_source.py` | **本批新增**：守卫 G-b 扩到带参式（缺参旧式一并禁）、新增 G-h 覆盖 P2c；补三条反例自检（带参副本 / 裸调用不误报 / 谓词行锚点）；**第 6 轮再增第 4 条守卫**（I12 激活阶段的**四处**落点须逐字同形：`i12_activation_violations` + 逐站要求表）与**第 4 条自检**（阶段矩阵回落旧口径、后半句措辞漂移 ⇒ 必须红；已用「故意回落真实文件」验证过它会红） | architect / builder | **本批已完成** |
| `compiler/tests/test_landing_order.py` | **本批新增**：`test_change0_path_set` 由子集语义改**路径集相等**并覆盖 change 0 的**全部**提交；`:389` 与 `:442` 的 `is_artifact_path` 改 `is_delivery_path`（否则「只碰 `handoff.json`」的提交绕过识别，与 ADR-011 AC8 第 6 条冲突）；补合成反例自检；**本批新增**：change 0 的夹具侧判据补 **I12⑥**（`default_if_silent == recommendation.option`）、**I12⑦**（主体准入）、**I12⑧**（C 类形态与引用完整性）、**I12⑨**（架构题必须有 `info_snapshot_hash`），每条各配反例自检 | architect / builder | **本批已完成** |
| `compiler/domains/design/role_write_allowlist.json` | **本批新增**：写集加**两条条件化写集** `conditional_grants` —— ① `writer=kernel` ∧ **P7** ⇒ 内核可写 A 类与 `default_if_silent`（**不含** `options[].impact[]`：D22 规定架构题 `impact[]` 固定为空 ⇒ 省略即可）；② `writer=evaluator` ∧ **P7** ⇒ Evaluator 可写 C 类四字段（`question`/`decider`/`beneficiary`/`proxy_note`；`recommendation` 已在 `roles.evaluator` 内）。值层题维持原写集。⚠️ **本批只登记数据形状**；其**实现**已由 change `design-e2e-runtime` 落地并归档（2026-12-15：`compiler/kernel/patch_auth.py` 消费该条件化写集） | architect / builder | **本批已完成**（数据形状）；✅ 域实现已落地（2026-12-15，change `design-e2e-runtime`） |
| `openspec/changes/archive/2026-12-15-design-adr010-carrier/proposal.md` | **本批新增**：`options[]` = OPTION 全集（不再排除 violated）；`AC-C0-6` 改为「候选入题 + 选择期阻断」；`AC-C0-8` 的提交边界改路径集相等；夹具侧 `status` 不得留 `pending`（命中 I5，见 BL-9） | architect / builder | **本批已完成** |
| `docs/adr/ADR-design-012-data-ownership.md` | 已起草：`OPTION` 层新增 `data_ownership`（必填）⇒ G2 条件 1 升三维（真源 **P9**）；其落地 change 的**排序约束**（必须在 change 0 之前）**已**登记于本文 §8「明确不覆盖」段；**本文 AC1 已在第 5 版按 BL-1 / BL-2 改写**（拆成 (a)(b)(c)，绑定到 `test_landing_order.py` 的具体断言）⇒ 012 §5 的对应引用同批改齐，不留两套口径 | architect / builder | **本批已完成**（已转 `Proposed`） |
| `.rddf/improvements/design-e2e-flow.md`、`.rddf/roadmap.md` | change 0 范围（补 CHOICE 节点 + `assesses.note` + SHA256SUMS 同提交重算；**并按 D24 全候选入题、按 D25/D26 的 A/B/C 三类填字段**）；解除「010 尚未起草」 | architect / builder | **本批已完成**（roadmap `:6` 已含 change 0 范围、仓内已无「010 尚未起草」；improvement 自身的措辞同步登记为 **R3**，归 planner） |
| **本批（第 8–9 轮审稿后的修正）** | ① 四处激活串与 §11 **G-i** 规格串**逐字同形**（含「、⑥⑦⑧」与「③④⑨」）；② 阶段矩阵 S4 行补**两子态**；③ patch-protocol 落**三步序列 + 每步校验的中间态规则**；④ `role_write_allowlist.json` 重建为**单一** `conditional_grants`（kernel / evaluator 互斥，**每字段只有一个写入者**）；⑤ proposal 的字段映射（`V` → `attributed_to`）与「**6 条**非空 `proxy_note`」计数；⑥ 守卫新增：**JSON 无重复键**、**条件化写集单写入者**、**I12⑦ 的 `proxy_note` 引用子句**（各配反例自检） | architect / builder | **本批已完成** |

**明确不覆盖**：**D11 的「数据归属」维度载体**由 **ADR-design-012** 裁决——`OPTION` 层新增 `data_ownership` 字段（必填），属 **schema 增量演进**（此前 ADR-001 把 D11 指派给本文，**已改由 ADR-012 承接**）；本文不代其承诺。⚠️ **排序约束**：ADR-012 的落地 change（schema + 五份夹具补字段）**必须排在 change 0 之前**，否则本文 **AC1(b)** 的提交边界判据（路径集相等 + 既有节点字段差异集为空）会把两个 change 的归因混在一起（详见 ADR-012 §5 与 `test_landing_order.py` 的 `CONSTRAINTS`）。

**清单已完成**（15 行，逐行状态见上表）⇒ 本文于 **2026-12-14 转 `Accepted`**（签批判据 S1–S4 见上一节）。后续同步项（**不构成本文签批的前置**）：**R3** = improvement 自身的措辞同步（归 planner）；**allowlist 条件化写集的域实现** 归 change `design-e2e-runtime`（✅ 2026-12-15 已落地并归档）。⚠️ 本段此前「清单未完成前…本批不转 `Accepted`」的表述已被本条**取代**（原文照留以便追溯）。

## 已知限制

- 支持范围为单架构选型图；多架构/跨图需另立决策。
- ADR-008 已 **`Accepted`**（2026-12-23；`ADR-design-008-gate-disclosure.md`）⇒ 不可选清单与冲突披露的结构落点已定（台账 `gate_decision.disclosed[]` / `unselectable[]`）；⚠️ **2026-12-23 同步**：转正清单所列实现缺口（字段强校验 / I14 `unselectable[]` 核验 / 价值层题文本保真 / 值层题 C 类字段判据等）**已落地**并各有持久断言载体；**剩余缺口** = 真实台账轨迹（`events.jsonl`）仍缺 + §1 B2-重指 / `snapshot_reanchored` 只到「签发方契约面 + 内核签发面」、**缺生产编排接线**（逐条见 `.rddf/reviews/ADR-design-008-verification-sync.md`）。
- **P2c 的求值图分工是本批新增的机制**（偏离 **D24**）：`rejected_in` 生成后，`E_unselect`（快照口径）会收缩而 `V_cur`（当前口径）不会。⇒ 校验器若把两者写成同一个集合，**I12⑤ 会在 S5 之后恒真空**——这条只能靠 `AC2` 后两条反例「补 `rejected_in` 后仍红」来防，散文不构成证据。
- §2.1 的 C 类（`question`/`reason`/`flip_condition`/`decider`/`beneficiary`/`proxy_note`）是**策展输入**：判据只保**准入 + 形态 + 引用 + 重放**，**不保语义正确** —— 口径与本批的范围声明一致（见 §2.1 末段；值层题同类字段的形态+准入判据已由 `ADR-design-008` §4.1 扩至全部 CHOICE，**BL-14** 2026-12-22 闭合）。⚠️ **有一条退化形态判据抓不到**：`decider ≡ beneficiary` 即可让 **I9** 恒绿（等于为了过判据而删掉判据的前提）⇒ 只能靠评审读夹具，此处**点名**，不假装判据覆盖了它。
- **BL-9 已由偏离 D25 / D26 裁决**（§2.1）：写权载体 = allowlist 的**条件化写集**；主体归 S4 作者写 + 三条图侧判据；静默默认 = `recommendation.option`；`status=defaulted` **仅当** G2 事件 `basis=self_approved`（无台账 ⇒ 记 `skipped`）。⇒ 本文的判据面已补齐，**change 0 的实施前置**从「BL-9 未闭」变为「按 D25/D26 落地 + 守卫同步」。
- I13 仅 S7 激活；`relaxes` 无字段承载引用，故无图内早失败。
- **值层题的 `info_snapshot_hash` 缺失曾静默 skipped**（**BL-13**，2026-12-22 闭合）：ADR-008 I14 已增「非 pending 缺 / 悬空 `info_snapshot_hash` ⇒ FAIL」（ADR-008 AC12）。⚠️ 实现状态：I14 的 `I14_NO_EVENT`（非 pending 缺 / 空 / 悬空 hash ⇒ FAIL）**已落地**；**2026-12-23 同步**：② `chosen` 唯一命中（`I14_CHOSEN_NOT_UNIQUE`）与 AC12 的**合成反例矩阵**（值层题 / 架构题各覆盖）**亦已落地**（载体 = `workflow-transformer/design/tests/test_gate_predicates.py::AC12MissingSemanticsMatrixTest`）；**剩余缺口** = 台账侧仍无真实 `events.jsonl` 轨迹（合成覆盖 ≠ 真实台账取证）。本文的 **I12⑨** 只限架构题侧的同名前置。
- **值层题同类字段的判据**（**BL-14**，2026-12-22 闭合）：形态 + 主体准入判据已由 `ADR-design-008` §4.1 **扩至全部 CHOICE**（12 道既有值层题实测 12/12 通过）；`proxy_note` 的 **id 引用子句**仍限 P7（既有 6 条不含 id，迁移归另一 change）。⚠️ 该作用域扩展的决策载于 **`Accepted`** 的 `ADR-design-008` §4.1（2026-12-23 转正）。
- **allowlist 条件化写集的域实现已落地**（2026-12-15，change `design-e2e-runtime` 归档）：消费方 = `compiler/kernel/patch_auth.py`（读 `domains/**` 数据并输出判定），条件化写集测试见 `compiler/tests/test_kernel_patch_auth.py`；域侧 P7 可执行表达见 `workflow-transformer/design/materialize.py`。
- `created_at` 规范化归 ADR-004；handoff 是否 S7 必过归 ADR-005。
