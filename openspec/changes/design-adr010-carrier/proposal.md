# design-adr010-carrier

> **状态：`blocked`** — 三道门：
> 1. `ADR-design-010` 仍为 `Draft`（本轮**不**推 Status：其审稿额度已尽、BLOCKER 闭合未经复审确认，按「用落地红灯判分」的方针处理）；
> 2. **必须排在 change `design-adr012-data-ownership` 之后**（否则本 change 的提交 diff 会夹带第三维补齐 ⇒ ADR-010 的 AC1(b) 字面读法失真）；
> 3. **必须排在 change `design-projection-hardening` 之后**（否则投影器已按 P3 fail-closed 实现，而夹具里还没有载体 ⇒ `Positive.test_all_cases_pipeline` 的 DecisionMatrix 步骤会**真红**而非「预期阻塞红」；见 ADR-003 AC7 与 AC7′ 的状态翻转）。
>
> **本提案不修改 `graph.schema.json`**（那是 `design-adr012-data-ownership` 的范围）。

## Why

`ADR-design-010` 裁决了「选择与确认的机判载体」：**内核在 S4 物化一道「架构选型 CHOICE」**，其 `options[].option_id` 直接取 `OPTION.id`，四个字段按确定性规则派生；被硬驱动因子判 `violated` 的候选在物化时即被过滤；确认记录不入图，由校验器经 `--events` 直读台账。

没有这个载体 ⇒ `ADR-001` 的 AC9「选择一致」恒真、ADR-009 条件 6「G2 冻结了用户批准的候选」不可证明、`relaxes` 无字段引用用户确认 ⇒ E2E 的整条闸门链建在流沙上。

**本 change 只做「数据侧」**：五份夹具补上该载体（与 ADR-010 §2 的派生规则**逐字节**一致），使投影器与闸门机能有真实输入可读。**内核物化的实现**属 change `design-e2e-runtime` / `design-gate-machine`。

## What Changes

1. **五份夹具** `workflow-transformer/design/{sample,case,case2,case3,case4}/graph.json` 各新增**恰好一道**架构选型 CHOICE：
   - `options[].option_id` = 该图全部 OPTION 的 id（**排除**被 `assesses(d→o).impact=violated ∧ d.kind=constraint` 命中的候选）；
   - `recommendation.option` ∈ `OPTION.id`；
   - `label` / `difference` / `consequence` **等于** ADR-010 §2 派生规则的输出（逐字节）；`impact[]` 固定为 `[]`；
   - `status` / `chosen` 由内核在 G2 写入 ⇒ 夹具侧留 `pending`。
2. **五份夹具的 `assesses` 边补 `note`**：12 / 15 / 21 / 12 / 15 条边全部补非空 `note`（ADR-009 条件 4 的第一合取要求 `note.strip() ≠ ""`；当前**全部缺失**）。
3. **`compiler/fixtures/SHA256SUMS` 重算**：条目相对仓库根，覆盖五份夹具 + 权威 schema `workflow-transformer/design/schema/graph.schema.json` + `compiler/fixtures/**`（ADR-011 §5 三类来源，缺一则守卫平凡满足）。

## Out of Scope

- **不改 `graph.schema.json`**（`OPTION.data_ownership` 增量属 `design-adr012-data-ownership`）。
- **不实现内核物化**（`add_node` + 派生 + 物化期过滤的实现属 `design-e2e-runtime` / `design-gate-machine`）。
- **不改投影器**（`project.py` 的 P1/P2/P3/P5 属 `design-projection-hardening`）。
- **不改 I0–I11 的语义**；新增的 I12 / I13 属 ADR-010，其**执行**属 `design-gate-machine`。
- **不改 `DESIGN.data_flow`** 的取值词表（ADR-012 明示不裁决）。
- 不改 plan / exec 两维。

## 验收标准

- [ ] **AC-C0-1** 五份夹具各含**恰好一道**满足定义 D 的 CHOICE（`docs/architecture/design-e2e-predicates.md` **P7**）；其 `options[].option_id` 集合 == 该图「OPTION 全集 − 被 violated 硬驱动因子命中的候选」；`recommendation.option` ∈ `OPTION.id`；`label`/`difference`/`consequence` 与 ADR-010 §2 派生输出**逐字节相等**；`impact[]` == `[]`。断言对象 = **夹具内容**。
- [ ] **AC-C0-2** **派生确定性**：对同一组图，把 `decomposition` / `mechanisms` 的数组声明顺序**颠倒**后按 §2 规范化 ⇒ 派生输出**逐字节相同**；推荐项自身输出 `"基准项(推荐)"`；空段仍输出 `+[] -[]`。断言对象 = **派生输出**。
- [ ] **AC-C0-3** 五份夹具的 `assesses` 边（12 / 15 / 21 / 12 / 15 条）**全部**带非空 `note`。断言对象 = **夹具内容**。
- [ ] **AC-C0-4** `SHA256SUMS` 是**重算**而非**重新生成**：以**已提交**的清单为基线逐条比对，只有**确实变更**的条目其哈希被更新，**条目数不变**（除新增/删除条目外不得增删），条目路径相对仓库根。断言对象 = **清单 diff**（`git diff` 的增删行数 == 实际变更文件的条数）。**反例**：实现方「重新生成一份清单」⇒ 未变更条目的哈希被无理由改写 ⇒ 红。
- [ ] **AC-C0-5** **I12 反例五条**（两个满足 D 的 CHOICE / `recommendation.option` 非 `OPTION.id` / `chosen` 不在该题 `options` 内 / 同一 ADR 被两个 OPTION `selected_as` / 题内含 violated 候选）⇒ 均 FAIL。断言对象 = **校验器输出**（实现方到位前本条**被 change `design-gate-machine` 阻塞**，须显式标注）。
- [ ] **AC-C0-6** **物化期过滤**：含 violated 候选的图（`case` 图的对应 OPTION）该候选**不在** `options[]`，且出现在**不可选清单**；某候选 `costs` 为空数组 ⇒ FAIL `MISSING_OPTION_COSTS` 并**回 S3**（不 reopen G2、不消耗用户额度、不得降级为 WARN）。
- [ ] **AC-C0-7** **回归**：34 项测试的**名称集合**不变；`Negative`(22) + `Contract`(8) + `LedgerGuards`(2) 全绿；**因 change `design-projection-hardening` 已先行落地**，`Positive.test_all_cases_pipeline` 的 DecisionMatrix 步骤**成功**（ADR-003 **AC7′**），且其产物**等于**被推荐 OPTION 的 `costs` 前 3 项（不足 3 条取全部，**无套话**）。
- [ ] **AC-C0-8** **提交边界**：本 change 的提交 diff **只含**五份 `graph.json`、**2 份 plan 夹具**（`workflow-transformer/plan/{case2,case4}/plan.json` 的 `design_hash` + `critical_path.computed_from` **重算**）与 `compiler/fixtures/SHA256SUMS`；**不含** `graph.schema.json`、**不含**任何 `data_ownership` 字段、**不含** `artifacts/**`。断言对象 = **提交 diff**（`git diff --name-status`）。
  > ⚠️ **plan 夹具为何必须在路径集内**（2026-12-13 实施期实测，X6）：本 change 改 design 图 ⇒ `h(g)` 变 ⇒ plan 层夹具内嵌的 `design_hash` 失效 ⇒ plan 层回归报「计划的 design_hash 与当前设计不一致，需重算」⇒ **输入侧级联必须与夹具改动同批**，否则仓库停在红态。**不含 `artifacts/**` 的理由**：产物属**输出侧级联**，只能在**载体落地后**由独立提交重投影（载体正是在本 change 落地）⇒ 归第 5 步（见 `.rddf/roadmap.md` 的「落地顺序」；其在 `ADR-011` AC8 下的归属见 **BL-4**）。

## Impact

- **代码**：**零**（本 change 不写任何 `.py`）。
- **夹具**：五份 `graph.json`（新增一道 CHOICE + 补 `assesses.note`）+ `SHA256SUMS`。
- **schema**：**零改动**。
- **产物**：五案例 × 11 份 = **55 份** artifact 会因夹具变化而与源图脱节 ⇒ **重投影提交必须排在本 change 之后**（载体落地 ⇒ 投影恢复成功 ⇒ 重投影才写得出产物；在载体落地前，`ADR-003` AC3 规定投影**整次中止、零 artifact 写出** ⇒ 重投影会是空提交）；该提交的**归属**（`ADR-011` AC8 现挂在 change A 名下，与此冲突）见 `.rddf/roadmap.md` 的 **BL-4**（待 architect 裁决）。
- **风险**：夹具手写值与派生规则**不一致** ⇒ 投影器读到的不是规则产物 ⇒ 判据失效。**缓解**：AC-C0-1/AC-C0-2 的逐字节断言。
