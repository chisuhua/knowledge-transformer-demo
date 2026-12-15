# design-adr010-carrier

> **状态：已实施**（提交 `c4fe6d2`（change 0 落地）+ `09f3f40`（关闭提交），2026-12-14）—— `ADR-design-010` 已 `Accepted`。实施步骤与逐条验收结果见 `tasks.md`；验收报告见 `.rddf/reviews/design-adr010-carrier-verify.md`。
> ⚠️ **本 change 只交付「数据侧」**：内核物化（`add_node` + 派生 + 条件化写集域实现 + 选择期阻断）的**实现**属 change `design-e2e-runtime`，**I12 / I13 的执行**属 change `design-gate-machine` ⇒ **`AC-C0-5` / `AC-C0-6` 保持未勾选**（已就地注明原因，不静默勾选）。
> ✅ **`AC-C0-2` 已收口（2026-12-15）**：可执行载体随 change `design-e2e-runtime` 落地并归档（`workflow-transformer/design/derive.py` + `tests/test_derive.py`：声明顺序无关、推荐项整值、空段输出均有断言）；原「尚无实现 / 人工核对」阶段结束。
> ⚠️ **实施期发现已闭合**：投影器原用集合迭代生成 `deal_breakers` ⇒ 跨进程产物字节不一致 ⇒ 激活中的 `ADR-011 AC4(b)` 不满足、关闭提交内容判据红且不稳定；经用户 2026-12-14 裁决以**一行**确定性修复（`abadd36`）闭合，见 `.rddf/reviews/design-adr010-carrier-discovery.md`。
>
> ~~**状态：`blocked`** — 剩余两道门：~~ ~~1. ✅ **已解除**：`ADR-design-010` 已于 **2026-12-14 转 `Accepted`**（第 9 轮复审确认 BLOCKER 全闭 + 签批判据 S1–S4 全满足）⇒ 本 change 的判据面齐备。~~ ~~2. **BL-9 已由偏离 `D25` / `D26` 裁决**（010 §2.1）：A 类（`id`/`options[]` 四字段/`deadline_stage`/`default_if_silent`）= 规则输出；B 类（`chosen`/`status`/`info_snapshot_hash`）= 事件写入；C 类（`question`/`reason`/`flip_condition`/`decider`/`beneficiary`/`proxy_note`）= **S4 作者写**，判据只保**准入 + 形态 + 引用 + 重放**。⇒ 本 change 的夹具须按这三类填值，且由 **AC-C0-9** 与 `test_landing_order.py` 的夹具侧判据（I12⑥⑦⑧⑨）兜住。⚠️ **写权载体**（allowlist 的**条件化写集**）的**实现**属 change `design-e2e-runtime`，不阻塞本 change（数据侧只登记形状）。~~
>
> **已满足的前置（不再作为门禁，改由机器判据守）**：本 change 排在 `design-adr012-data-ownership`（`66befd0`）与 `design-projection-hardening`（`bdc5ccf`…`b33d653`）之后 —— 该先后关系现由 `compiler/tests/test_landing_order.py` 的 `CONSTRAINTS` + `prefix_violations` 断言，不靠本提案的散文。

## Why

`ADR-design-010`（第 5 版）裁决了「选择与确认的机判载体」：**内核在 S4 物化一道「架构选型 CHOICE」**，其 `options[].option_id` **直接取 `OPTION.id` 且 = `OPTION` 全集（不做物化期过滤，偏离 D24）**，四个字段按确定性规则派生；被硬约束违反的候选**留在题内、在选择期被阻断**（`recommendation` / `chosen` 均不得命中 `V_cur(当前图)`，真源 **P2c**），并由 ADR-008 的不可选清单披露；确认记录不入图，由校验器经 `--events` 直读台账。

没有这个载体 ⇒ `ADR-001` 的 AC9「选择一致」恒真、ADR-009 条件 6「G2 冻结了用户批准的候选」不可证明、`relaxes` 无字段引用用户确认 ⇒ E2E 的整条闸门链建在流沙上。

**本 change 只做「数据侧」**：五份夹具补上该载体（与 ADR-010 §2 的派生规则**逐字节**一致），使投影器与闸门机能有真实输入可读。**内核物化的实现**属 change `design-e2e-runtime` / `design-gate-machine`。

## What Changes

1. **五份夹具** `workflow-transformer/design/{sample,case,case2,case3,case4}/graph.json` 各新增**恰好一道**架构选型 CHOICE：
   - `options[].option_id` = 该图 **`OPTION` 全集**（**不排除** violated 候选；理由见 010 §1 的三条互斥依据与偏离 **D24**）；
   - `recommendation.option` ∈ `OPTION.id` 且 `∉ V_cur(当前图)`；
   - `label` / `difference` / `consequence` **等于** ADR-010 §2 派生规则的输出（逐字节）；`impact[]` 固定为 `[]`；
   - **节点自身的其余字段**（`question`/`deadline_stage`/`default_if_silent`/`decider`/`beneficiary`/`proxy_note`，以及 `id` 的 `C-0NN` 形态）：**BL-9 已闭** ⇒ 取值来源见 **010 §2.1 的 A/B/C 三类归属**（A 类判据 = AC5；B 类 = I12⑨ / AC9；C 类 = **AC11** + **I12⑦⑧** + AC9）。
2. **五份夹具的 `assesses` 边补 `note`**：12 / 15 / 21 / 12 / 15 条边全部补非空 `note`（ADR-009 条件 4 的第一合取要求 `note.strip() ≠ ""`；当前**全部缺失**）。
3. **两份 plan 夹具同批重算**（输入侧级联）：`workflow-transformer/plan/{case2,case4}/plan.json` 的 `design_hash` 与 `critical_path.computed_from`（字符串相等口径，见 AC-C0-8）。
4. **`compiler/fixtures/SHA256SUMS` 重算**：条目相对仓库根，覆盖五份夹具 + 权威 schema `workflow-transformer/design/schema/graph.schema.json` + `compiler/fixtures/**`（ADR-011 §5 三类来源，缺一则守卫平凡满足）。⚠️ 它是**重算**，且**不得**充当 AC-C0-8 的证据。

## Out of Scope

- **不改 `graph.schema.json`**（`OPTION.data_ownership` 增量属 `design-adr012-data-ownership`）。
- **不实现内核物化**（`add_node` + 派生 + **选择期阻断**的实现属 `design-e2e-runtime` / `design-gate-machine`）。
- **不改投影器**（`project.py` 的 P1/P2/P3/P5 属 `design-projection-hardening`）。
- **不改 I0–I11 的语义**；新增的 I12 / I13 属 ADR-010，其**执行**属 `design-gate-machine`。
- **不改 `DESIGN.data_flow`** 的取值词表（ADR-012 明示不裁决）。
- 不改 plan / exec 两维。

## 验收标准

- [x] **AC-C0-1** 五份夹具各含**恰好一道**满足定义 D 的 CHOICE（`docs/architecture/design-e2e-predicates.md` **P7**）；其 `options[].option_id` 集合 == 该图 **`OPTION` 全集**（**不做过滤**，偏离 **D24**）；`recommendation.option` ∈ `OPTION.id` 且不在当前图的硬违反集内（真源 **P2c**）；`label`/`difference`/`consequence` 与 ADR-010 §2 派生输出**逐字节相等**；`impact[]` == `[]`。断言对象 = **夹具内容**。**追加**（按 010 §2.1 的三类归属）：
  - **A 类**：`id` 从 `C-001` 起取该图未占用的最小号（**不得 `C-000`**）、`deadline_stage` = `GATE2`、`default_if_silent` == `recommendation.option`（**等式**）；`options[]` 四字段逐字节等于 §2 派生输出；
  - **B 类**：`status` ∈ {`user_chosen`,`defaulted`}（`defaulted` **仅当** G2 事件 `basis=self_approved`；图内不可区分 ⇒ 校验须带 `--events`）、`chosen` ∈ 该题 `options[].option_id`、`info_snapshot_hash` 非空；
  - **C 类**：`question`/`recommendation.reason`/`flip_condition` 非空、无未解析占位符、引用的 `O-\\d{3}`/`SH-\\d{3}`/`V-\\d{3}`/`N-\\d{3}` 全部存在；`decider`/`beneficiary` ∈ `SH.id` 且 `decider` 的 SH `can_express == true`；`decider != beneficiary` ⇒ `proxy_note.strip() != ""`，且其引用的**每个** `V-*`/`N-*` id **必须存在**、其**主体字段**（`N` 的 `subject` / `V` 的 **`attributed_to`**）**== `beneficiary`**，且**至少引用一个**受益人的 id。
断言对象 = **夹具内容**。
  > ⚠️ **夹具侧 `status` / `chosen` 不得留 `pending`**（原提案此处写「留 `pending`」是错的，2026-12-14 实测）：夹具是终态快照，`validate.py` 的 **I5** 对 `status=pending` 的 CHOICE 直接判 FAIL ⇒ `Positive.test_all_cases_validate_clean` 五案例全红（把该题改成 `user_chosen` + `chosen` 即 FAIL=0）。终态取值与 §2 未覆盖的六个字段**已由 D25/D26 裁决**（010 §2.1 的 A/B/C 三类归属）⇒ 本条**可判**：判据 = AC5（A 类）+ I12⑨ / AC9（B 类）+ **AC11 + I12⑥⑦⑧**（C 类）。
- [x] **AC-C0-2** **派生确定性**：对同一组图，把 `decomposition` / `mechanisms` 的数组声明顺序**颠倒**后按 §2 规范化 ⇒ 派生输出**逐字节相同**；推荐项自身输出 `"基准项(推荐)"`；空段仍输出 `+[] -[]`。断言对象 = **派生输出**。
  > ✅ **收口补记（2026-12-15）**：本条在 change 0 阶段只有人工核对（集合语义 + 字典序升序重算后逐字节相等；推荐项自身 = `"基准项(推荐)"`；空段被夹具实际触发：`case4` 的 `O-003` → `Δdecomposition: +[] -[quota]`）；机器载体已由 change `design-e2e-runtime` 落地并归档：`workflow-transformer/design/derive.py` + `tests/test_derive.py`（`test_declaration_order_does_not_change_output` / `test_recommendation_row_is_whole_value` / `test_empty_dimension_still_emits_segment`）。
- [x] **AC-C0-3** 五份夹具的 `assesses` 边（12 / 15 / 21 / 12 / 15 条）**全部**带非空 `note`。断言对象 = **夹具内容**。⚠️ **计数必须配内容**：同时断言「`assesses` 边的**条数**与改动前相同、且**除 `note` 外无其他键差异**」——只数条数挡不住「删一条补一条」或顺手加别的合法键（条数不变 ≠ 判别力不变，见 roadmap **BL-5** 的教训）。
- [x] **AC-C0-4** `SHA256SUMS` 是**重算**而非**重新生成**：以**已提交**的清单为基线逐条比对，只有**确实变更**的条目其哈希被更新，**条目数与条目路径集均不变**，条目路径相对仓库根。断言对象 = **清单 diff**。**反例**：实现方「重新生成一份清单」⇒ 未变更条目的哈希被无理由改写 ⇒ 红。⚠️ 本清单**不得**充当 AC-C0-8 的证据（只有哈希、且本 change 会重算它 ⇒ 既不能证有也不能证无）。
- [ ] **AC-C0-5** **I12 反例六条**（两个满足 D 的 CHOICE / `recommendation.option` 非 `OPTION.id` / `chosen` 不在该题 `options` 内 / 同一 ADR 被两个 OPTION `selected_as` / **`recommendation.option` 命中 P2c** / **`chosen` 命中 P2c**）⇒ 均 FAIL。⚠️ 后两条须**在同一张图补出 `rejected_in` 之后再跑一次仍红**——证明用的是 **P2c**（当前图口径）而非会被 `rejected_in` 架空的 **P2**。原第 5 条反例「题内含 violated 候选 ⇒ FAIL」已被偏离 **D24** 反转，**不得保留**。断言对象 = **校验器输出**（实现方到位前本条**被 change `design-gate-machine` 阻塞**，须显式标注）。
  > ⚠️ **保持未勾选（2026-12-14）**：校验器尚未实现 **I12**（`validate.py` 未动）⇒ 本条**被 change `design-gate-machine` 阻塞**，**显式标注为阻塞，不勾作已验证**。
- [ ] **AC-C0-6** **候选入题 + 选择期阻断**（取代原「物化期过滤」）：含 violated 候选的图（`case` / `case2` / `case3` / `case4`）该候选**仍在** `options[]` 内，且 (i) 不落在 `recommendation.option` / `chosen` 上；(ii) 出现在**不可选清单**且 `assesses.note.strip() ≠ ""`；(iii) 补 `rejected_in` 后按当前图再跑仍判红。另：某候选 `costs` 为空数组 ⇒ FAIL `MISSING_OPTION_COSTS` 并**回 S3**（不 reopen G2、不消耗用户额度、不得降级为 WARN）；硬违反集覆盖全部候选 ⇒ FAIL `ARCH_RECOMMENDATION_VIOLATED` 并**回 S4 EVALUATE**（不消耗用户额度、不得任选一项）。
  > ⚠️ **保持未勾选（2026-12-14）**：(i) 半边**已满足**（人工核对：被违反候选仍在 `options[]` 内，且未落在 `recommendation.option` / `chosen` 上）；(ii) 不可选清单结构属 **ADR-008** 未生效；(iii) 「补 `rejected_in` 后按当前图再跑仍判红」需 **P2c** 求值 ⇒ 执行属 change `design-gate-machine`。⇒ 本条**不是**「已机器验证」。
- [x] **AC-C0-7** **回归与状态翻转面**（比原提案列得更宽，2026-12-14 实测）：
  1. 34 项基线测试的**名称集合**不变（`Negative` 22 + `Contract` 8 + `LedgerGuards` 2 + `Positive` 2）；非 `Positive` 的 32 项全绿；
  2. `Positive.test_all_cases_pipeline` 的 DecisionMatrix 步骤由「预期 fail-closed」**翻成成功**（ADR-003 **AC7′**），且产物**等于**被推荐 OPTION 的 `costs` 前 3 项（不足 3 条取全部，**无套话**）；**方法名不得改**；
  3. ⚠️ **另有两条以「夹具无载体」为前提的测试同时失效**，必须同批改写（它们**不在** 34 项基线名集合内）：`test_projection.py:204 test_fixtures_have_no_carrier_and_abort_with_zero_artifacts`、`test_projection.py:218 test_no_carrier_reason_is_reported`。改写方向 = 改用**合成的无载体图**（把该图的架构题候选标识换成自由串）以**保留原判据语义**，**不得**直接删（`openspec/changes/design-projection-hardening/proposal.md:46` 把它们记为 change A 的 AC 证据，须同步注记）；
  4. `design/run_all.sh` 的三态判定须自动落到「投影成功 ⇒ 跑满四级」分支（`:25-30`），并复核该分支里 `check_artifacts.py` **真的被调用**（不是被 `set -e` 静默跳过）。
- [x] **AC-C0-9** **C 类形态与引用完整性**（010 **AC11**，作用域限满足 P7 的 CHOICE）：架构题的 `question`/`recommendation.reason`/`recommendation.flip_condition` 非空、无未解析占位符（`\{[^}]*\}`）、引用的 `O-\\d{3}`/`SH-\\d{3}`/`V-\\d{3}`/`N-\\d{3}` 全部存在；`decider`/`beneficiary` ∈ `SH.id` 且 `decider` 的 SH `can_express == true`；`decider != beneficiary` ⇒ `proxy_note.strip() != ""`，且其引用的**每个** `V-*`/`N-*` id **必须存在**、其**主体字段**（`N` 的 `subject` / `V` 的 **`attributed_to`**——`source` 是出处不是主体）**== `beneficiary`**，且**至少引用一个**受益人的 id；反例：与受益人无关的 `proxy_note` / 引用不存在的 id ⇒ 必须红（= **I12⑦ 子句**）。**反例自检**：每条各一个合成反例（空串 / 未解析占位符 / 引用不存在的 id / `SH-404` / `can_express=false` 的 decider / 代决无 `proxy_note`）⇒ 必须红；**阴性对照**：既有 **6 条**非空 `proxy_note`（`case2:292/338/384`、`case3:300/346`、`case4:396`）**不受该判据约束** ⇒ 五图全量 validate 不得因此变红。
- [x] **AC-C0-8** **提交边界（路径集相等 + 解析级内容判据，两者同时成立）**：本 change 窗口内**每个**提交的路径集都是 {五份 `graph.json`、2 份 plan 夹具、`compiler/fixtures/SHA256SUMS`} 的子集、且**并集恰等于**该集合（**不是** `must_contain` 子集语义），并**覆盖窗口内所有提交**（不只改图的那些）；逐提交满足：不含 `graph.schema.json`；**既有节点的字段差异集为空**（任何 `data_ownership` 类补齐都命中此条）；`edges` 增删集为空且差异只落在 `assesses` 边的 `note` 键；`nodes` 增集恰为 1 个满足 D 的 CHOICE 且删集为空；**新增 CHOICE 的 `recommendation` 与 `chosen` 均不得命中当前图口径的硬违反候选集**（真源 **P2c**，与 I12⑤ 同判据）；plan 夹具差异只落在 `design_hash` 与 `critical_path.computed_from`，二者相对基线均已变、按**字符串**互相相等（`computed_from == design_hash`）、**且等于当前图的 `h(g)`** —— 具名断言 = `design/tests/test_cascade.py::PlanBindingTest`（用 `project.h` 的唯一实现、**不读 `handoff.json`**）；⚠️ **不得**拿 `plan/validate_plan.py` 当载体：它判 `plan.design_hash == handoff.design_hash`，在 BL-6 窗口内于纯净树上**必红**（实测 `plan/tests` 4 项红）；⚠️ **重算流程与陷阱（2026-12-14 沙箱实测）**：`plan/gen_fixtures.py:8` 读磁盘上的 `design/<case>/handoff.json` ⇒ 窗口内直接跑生成器会把**旧哈希**抄进 plan（实测两例都得 `sha256:a9ffd9b1…` / `sha256:70be2a53…` ≠ `h(g)`），且 `validate_plan` 会因此**假绿**；正确做法是在临时树先按固定注入串重算 handoff 再跑生成器，取回两份 `plan.json`，**仓库内 `handoff.json` 不动**（AC8 第 6 条）；**禁止手改哈希**；不含 `artifacts/**` 与 `handoff.json`。断言对象 = **提交 diff**（`git diff-tree --no-commit-id --name-status -r <sha>`；⚠️ 不带 rev 的 `git diff` 是「工作树 vs 索引」⇒ 恒空 ⇒ 判据恒假）+ **解析后的 JSON 键级差分**。**追加内容判据**（010 §2.1 / I12⑥⑦⑧⑨）：新增的架构题必须满足 `default_if_silent == recommendation.option`（⑥）、主体 ∈ `SH.id` 且 `decider.can_express == true`（⑦）、三个 C 类文本非空且引用的 id 存在（⑧）、`info_snapshot_hash` 非空（⑨）；⚠️ ⑦⑧ 的作用域**限该架构题**，不得波及既有节点（既有 **6 条**非空 `proxy_note` 不含 id ⇒ 全局化即死锁）。
  > ⚠️ **plan 夹具为何必须在路径集内**（2026-12-13 实施期实测，X6）：本 change 改 design 图 ⇒ `h(g)` 变 ⇒ plan 层夹具内嵌的 `design_hash` 失效 ⇒ plan 层回归报「计划的 design_hash 与当前设计不一致，需重算」⇒ **输入侧级联必须与夹具改动同批**，否则仓库停在红态。**不含 `artifacts/**` / `handoff.json` 的理由**：产物属**输出侧级联**，只能在**载体落地后**由**恰好一个**独立关闭提交重投影（`ADR-011` **AC8** 第 2/6 条，即 roadmap **BL-6** 的关闭提交；载体正是在本 change 落地）。

## Impact

- **代码**：**投影器 / 校验器 / 台账零改动**；仅测试侧必须同批改 —— `design/tests/test_projection.py` 的两条「夹具无载体」前提（AC-C0-7 第 3 项）与 `design/tests/test_regression.py::Positive.test_all_cases_pipeline` 的断言体（方法名不变）。`design/run_all.sh` 只复核、预期不改（其三分支已覆盖「投影成功 ⇒ 跑满四级」）。
- **夹具**：五份 `graph.json`（新增一道 CHOICE + 补既有 `assesses` 边的 `note`）+ 2 份 plan 夹具（输入侧级联）+ `SHA256SUMS`（重算）。
- **schema**：**零改动**。
- **产物**：交付包 = 五案例 × 11 份 artifacts **+ 5 份 `handoff.json` = 60 份**（口径按 `ADR-design-011` **AC8** 第 5/6 条，以 `git ls-files` 的 glob 全集为准、不写死数字）会因夹具变化而与源图脱节 ⇒ **重投影提交必须排在本 change 之后**（载体落地 ⇒ 投影恢复成功 ⇒ 才写得出产物；载体落地前 `ADR-003` AC3 规定投影**整次中止、零 artifact 写出** ⇒ 重投影会是空提交）。✅ 该提交**归属已裁决**（roadmap **BL-4**）：`handoff.json` **并入**该独立关闭提交，**不得**并入 change 0 或 change A ⇒ 本 change 的路径集里出现 `handoff.json` 即判红。
- **风险**：① 夹具手写值与派生规则**不一致** ⇒ 投影器读到的不是规则产物 ⇒ 判据失效。缓解 = AC-C0-1/AC-C0-2 的逐字节断言。② **C 类内容由策展人（或 S4 Evaluator）书面判断** ⇒ 判据只保准入 + 形态 + 引用，不保语义正确；唯一抓不到的退化形态是 `decider ≡ beneficiary`（会让 I9 恒绿）⇒ 已在 010 已知限制点名，只能靠评审读夹具。
