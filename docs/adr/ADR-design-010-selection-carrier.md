# ADR-design-010 · 选择与确认的机判载体：由内核物化的「架构选型 CHOICE」

## 元数据

| 项 | 值 |
|---|---|
| Status | Draft（第 4 版；v1 根结构、v2 字段所有权、v3 派生规格与 I13 适用域均经复审否决） |
| Date | 2026-12-13 |
| Author | architect session（本仓库） |
| Parent | `ADR-design-001`（D10/D19/D20/D21/D22、约束 2/5/7、AC9）、`ADR-design-003`（P3/P5）、`ADR-design-009`（条件 4/6、决策三白名单） |
| 关联 change | `design-adr010-carrier`（`blocked`） |
| AC 映射 | 本文 Verification 章 AC1–AC10 |
| 审稿报告 | `.rddf/reviews/ADR-design-010-selection-carrier.md` |
| 谓词真源 | `docs/architecture/design-e2e-predicates.md` — 本文涉及的判定式（定义 D / `E_disclose` / `E_unselect` / `basis` 白名单 / 阶段激活表）**一律只引用编号 P1–P8，不重述定义式** |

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
- **v3** 派生规则不确定 + I13 适用域与 ADR-009 白名单不闭合（见下）。

## 决策

由**内核在 S4 末尾物化一道「架构选型 CHOICE」**，`options[].option_id` 直接取 `OPTION.id`，四字段按**规范化的确定性规则**派生；被硬驱动因子判 violated 的候选**在物化时即被过滤**；确认记录**不入图**，由校验器经 `--events` 直读台账核验。全程零 schema 变更。

### 1. 物化时机

| 时机 | 动作 |
|---|---|
| **S4 末（单次内核动作）** | `add_node` 创建该 CHOICE（`status=pending`）＋ 写入派生的 `options[]` ＋ 写 `recommendation.option` |
| G2 | 写 `chosen`（∈ `OPTION.id`）与 `status` |

候选集合的登记不单独设「S3 末」步骤（无载体、重放不可见），统一并入 S4 这一次内核写入。

**物化过滤（解 I12⑤ 与物化口径未对齐）**：

纳入 `options[]` 的候选 = `OPTION \ π_o(E_unselect)`（**补集在 `OPTION` 节点集合内取**），其中 `E_unselect` 的**唯一权威定义见 `docs/architecture/design-e2e-predicates.md` P2**。S4 时刻 `rejected_in` 边尚不存在 ⇒ 该子句不生效 ⇒ 等价于「被硬驱动因子判 violated 的候选不建候选项」。

- 被排除的候选**不静默消失**：必须由 ADR-009 条件 4 的「不可选清单」列出；该展示面结构属 **ADR-008**（已补入 §7 同步清单）。
- 全部候选均被排除 ⇒ 走 ADR-009 决策三的「需求级冲突」：回 G1 谈范围，不得强行入选。

### 2. 字段派生规范（规范化到可重放）

| 字段 | 规则 | 非空保证 |
|---|---|---|
| `option_id` | `OPTION.id` | 必然 |
| `label` | `"{OPTION.id} · {instance} · {style}"` | 含 id ⇒ **同题内必然唯一** |
| `difference` | ① 两段分别计算并**分段输出**，不合并成一个集合：`"Δdecomposition: +[A] -[B]; Δmechanisms: +[C] -[D]"`；② 集合元素按**字典序升序**排列；③ 去重取集合语义；④ 空段仍输出 `+[] -[]`，不得省略；⑤ **相对推荐项自身**时输出 `"基准项(推荐)"`，不使用「结构等价」文案（后者会掩盖「两个候选真的等价」这一应当报错的状态） | 满足 `minLength:2` |
| `consequence` | `"代价: " + costs 按数组原序以 "; " 连接`（不排序、不去重，保留声明顺序） | `costs` 非空才建项（见下） |
| `impact[]` | 固定为 `[]`（架构候选对硬需求的削弱由 `assesses` 表达，不在 impact 重复） | — |

**`costs` 为空的处理**：`costs` 是 schema 必填，真实缺陷形态是**空数组**。此时**不建该候选项并报 `MISSING_OPTION_COSTS` = FAIL**，回退方向 = **回 S3 由 Architect 补 `costs`**（阶段内重试 ≤2 轮后升级人工），**不 reopen G2、不消耗用户额度**，也不得降级为 WARN 后静默少一个候选。与 ADR-003 P5 的分工：P5 是**投影期**校验被推荐候选的 `costs` 用于 `top3_regrets`，本条是**物化期**校验全部候选可入题；两者同因但不同时触发（物化先于投影）。

> 该所有权例外登记为 ADR-001 **D21**；「架构选型题不参与 REQ 削弱判定」这一实质收窄单独登记为 **D22**，避免静默掏空 ADR-009 条件 6。

### 3. 架构选型题的识别（唯一，三处共用）

> **定义 D** 的**唯一权威表述见 `docs/architecture/design-e2e-predicates.md` P7**（本文不保留副本；副本即漂移源）。

I12①、投影器取载体、`apply_patch` 的内核专属写权判定，**三者必须共用同一实现**。禁止按「带 `recommendation`」或「`deadline_stage=GATE2`」识别（实测均会误取需求题）。

支持范围：**单架构选型图**。多于一个满足 D ⇒ I12① FAIL → `BLOCKED` 人工裁决（无出路的阻断等于死锁）。多架构并行/跨图不在本文范围。

### 4. 两条新不变量（附加，不改 I0–I11）

| 编号 | 判定 | 激活阶段 |
|---|---|---|
| **I12** | ① 满足定义 D 的 CHOICE 恰有一个（0 ⇒ 见 §6；>1 ⇒ FAIL→BLOCKED）；② `recommendation.option ∈ OPTION.id`；③ `status≠pending` 时 `chosen ∈ OPTION.id` 且属于该题 `options[].option_id`；④ **`chosen` 经 `selected_as` 指向的那个 ADR，其架构决策归属由该 ADR 反查确定**——可机判口径：`chosen --selected_as--> ADR_x`，且**不存在**另一个 OPTION `≠ chosen` 也 `selected_as` 到 `ADR_x`；即「同一 ADR 不得同时选中两个架构候选」；⑤ 该题 `options[]` 不含被 violated 硬驱动因子命中的 OPTION（= ADR-009「I8 > 条件4 > 条件6」优先级在图上的表达） | S4 激活 ①②；G2 之后激活全部 |
| **I13** | `∀ ADR --relaxes--> REQ`：**先从图侧独立导出期望集** = **P1** `E_disclose` 在该 REQ 上的投影（`E_disclose` 的**唯一权威定义见 `docs/architecture/design-e2e-predicates.md` P1**；其推导**不按 `strength` 过滤**——硬/软都产出期望；字段名映射 `c.id`↔`choice`、`im.req_id`↔`req` 见 P1），得 `{choice, chosen_option_id, req, effect}`；再要求台账当前有效 `g2_rev` 的 `confirmed_conflicts[]` 中存在**逐字段相等**的指纹；`basis` 是否被接受**由 P4 白名单按 REQ 强度裁决**；`REQ.strength` 与 EXT 支撑链**按图重算**，禁止采信台账自报值 | 仅 **S7 终态**（激活阶段见 P5.2） |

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
| S5/S6/S7 缺该 CHOICE 或其 `chosen` | FAIL `MISSING_ARCH_SELECTION` |
| S7 存在 `relaxes` 但缺对应确认 | FAIL `RELAX_CONFIRMATION_MISSING` |
| **发布链（S7）上 I13 = skipped** | **判为不可发布**；`skipped` 仅允许出现在夹具回归/离线校验，且必须显式标注 |

v3 曾写「S5 的 `relaxes` 写入须引用 G2 事件序号，由 `apply_patch` 校验」——**不可实施**（`relaxes` 只允许 `note`）。v4 改为协议级：`patch-protocol §2` 增「提交批内含 `relaxes` ⇒ 信封必须携带 `g2_rev` 引用」。

### 7. 权限

该 CHOICE 的创建、四个派生字段、`recommendation`、`chosen`、`status` **仅内核可写**；其他角色触及即鉴权失败。内核建节点须以 `add_node` 形态写入 `kernel_writes`，以支撑无 LLM 重放。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| **A′. 内核物化 + 规范化派生 + 物化期过滤（选定）** | 采纳 | 零 schema 变更；复用既有 GATE/确认/代次机制；派生规则确定到可重放 |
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

- [ ] **AC1** 采纳时 `graph.schema.json` 字节不变；change 0 时五份 `graph.json` 仅新增该 CHOICE，`SHA256SUMS` 随该次提交重算。
- [ ] **AC2** I12 反例五条：两个满足 D 的 CHOICE、`recommendation.option` 非 OPTION id、`chosen` 不在该题 options 内、**同一 ADR 被两个 OPTION `selected_as`**、题内含 violated 候选 ⇒ 均 FAIL。
- [ ] **AC3** 改选场景：推荐 `O-001`、用户选 `O-002`、`selected_as(O-002→ADR)` ⇒ PASS 且 `recommendation` 不被重写。
- [ ] **AC4** I13 反例六条：无台账、指纹不匹配、`basis` 与图内 `status` 冲突、`ext_supported` 与重算不符、非当前 `g2_rev`、**软 REQ 缺确认报 `RELAX_CONFIRMATION_MISSING`**；**正例：软 REQ + `basis=self_approved` 且满足白名单 ⇒ PASS**（CB5 的双向验证）。
- [ ] **AC5 派生确定性**：对同一组图，以**不同数组声明顺序**的 `decomposition`/`mechanisms` 输入按 §2 规范化后 ⇒ 输出字节相同；推荐项自身输出 `"基准项(推荐)"`；夹具手写值必须等于规则输出。
- [ ] **AC6** 识别函数唯一（I12①、投影、鉴权共用一处定义，定义体见 **P7**），且在 `case2`/`case4` 上取到架构题而非需求题。
- [ ] **AC7** 不传新参数时 34 项回归逐字节不变且全绿。
- [ ] **AC8** 阶段感知四条缺失语义分别命中不同错误码；S7 发布链上 `I13=skipped` ⇒ 不可发布。
- [ ] **AC9** 内核 `add_node` 记入 `kernel_writes`，仅凭 `events.jsonl` + `raw/` 可重建该 CHOICE。
- [ ] **AC10** 物化过滤生效：含 violated 候选的图（如 `case:966`）中该候选**不在** `options[]`，且出现在不可选清单；`costs` 为空 ⇒ FAIL 并回 S3，不 reopen G2。

## 8. 同批原子同步清单（生效前置）

| 文件 | 需要的改动 | 角色 | 状态 |
|---|---|---|---|
| `docs/adr/ADR-design-001-e2e-flow.md` | 登记 D19/D20/D21/**D22**（**本批已完成**）；修正 D10；把 **D11 的归属由「本文」改为「另立 ADR-design-012」**（**本批已完成**）；「条件 4/6 优先级图上表达」标注为**已由 I12⑤ 承接**（**本批已完成**）；剩余：删除「未决项」中「010 尚未起草」的过期表述（**本批已完成**） | architect | **本批已完成** |
| `docs/adr/ADR-design-009-g2-gate.md` | 激活表增 I12/I13（连同 I14 一并归入真源 **P5.2**）；「S5 侧不可闭环」改为「闭环判据在 S7 执行」；显式声明「架构选型题不参与 REQ 削弱判定，值层题 `impact[]` 通道不变」（写入条件 6 行）；条件 4 的不可选清单义务与 ADR-008 的依赖写明 | architect | **本批已完成** |
| `docs/adr/ADR-design-003-projector.md` | §2 载体指向本文与定义 D（**P7**）；`MISSING_ARCH_RECOMMENDATION` / `MISSING_OPTION_COSTS` 分工写明（物化期 vs 投影期） | architect | **本批已完成** |
| `docs/adr/ADR-design-011-project-layout.md` | §6/AC7 计数增补（010 条目）——本批实际增项为「共享谓词真源」行，计数 9→10（冲突处置见 011 §6 的留痕段） | architect | **本批已完成** |
| `docs/architecture/design-e2e-patch-protocol.md` | `kernel_writes` 增 `add_node` 形态；`gate_decision` 增 `g2_rev`；新增信封规则「含 `relaxes` 的提交批必须带 `g2_rev`」 | architect | **本批已完成** |
| `docs/architecture/design-e2e-stage-validation.md` | S4/G2 行「允许创建」补内核物化 CHOICE 与派生；`:42` draft 校验措辞修正 | architect | **本批已完成** |
| `docs/adr/ADR-design-008-gate-disclosure.md` | 已起草：披露载体在台账 `gate_decision.disclosed[]`；本文 §1 的「被排除候选不得静默消失」指向其 `unselectable[]`，I13 的期望集与 008 的 I14 **同源** | architect | **本批已完成** |
| `docs/adr/ADR-design-012-data-ownership.md` | 已起草：`OPTION` 层新增 `data_ownership`（必填）⇒ G2 条件 1 升三维（真源 **P9**）；其落地 change 的**排序约束**（必须在 change 0 之前）**已**登记于本文 §8「明确不覆盖」段；**本文 AC1 文本不改**（其字面读法问题登记为 backlog，见 ADR-012 §5 与 `.rddf/roadmap.md` 的 BL-1 / BL-2） | architect | **本批已完成**（已转 `Proposed`） |
| `.rddf/improvements/design-e2e-flow.md`、`.rddf/roadmap.md` | change 0 范围（补 CHOICE 节点 + `assesses.note` + SHA256SUMS 同提交重算）；解除「010 尚未起草」 | planner | **待 planner 批次** |

**明确不覆盖**：**D11 的「数据归属」维度载体**由 **ADR-design-012** 裁决——`OPTION` 层新增 `data_ownership` 字段（必填），属 **schema 增量演进**（此前 ADR-001 把 D11 指派给本文，**已改由 ADR-012 承接**）；本文不代其承诺。⚠️ **排序约束**：ADR-012 的落地 change（schema + 五份夹具补字段）**必须排在 change 0 之前**，否则本文 AC1 的「change 0 时五份 `graph.json` 仅新增该 CHOICE」失真（详见 ADR-012 §5）。

**清单未完成前，本文保持 `Draft`，change 0 与 change A 维持 `blocked`。**

## 已知限制

- 支持范围为单架构选型图；多架构/跨图需另立决策。
- ADR-008 已起草（`ADR-design-008-gate-disclosure.md`，Draft）⇒ 不可选清单与冲突披露的结构落点已定（台账 `gate_decision.disclosed[]` / `unselectable[]`）；但两文均为 Draft，故本文 §1 的过滤义务与 I13 的「知情」半边**在两者生效前仍只有 hash 级校验**。
- I13 仅 S7 激活；`relaxes` 无字段承载引用，故无图内早失败。
- `created_at` 规范化归 ADR-004；handoff 是否 S7 必过归 ADR-005。
