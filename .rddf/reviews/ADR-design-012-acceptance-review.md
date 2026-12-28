# ADR-design-012 · 转正批次（Status `Proposed` → `Accepted`）· 审稿报告

> **对象**：`docs/adr/ADR-design-012-data-ownership.md` 的**元数据行**（Status / Date / 关联 change / AC 映射 / 审稿报告 / 新增验收证据）+ Verification 转正注（含硬前置口径修正）。
> **批次性质**：**转正批次（不重审已闭合的起草决策）**。起草审稿档案 = `.rddf/reviews/ADR-design-012-data-ownership.md`；关联 change `design-adr012-data-ownership`（2026-12-15 归档；D7 判红 → 由 `design-e2e-counterexample-graphs` 于 2026-12-26 闭合）；AC5/AC7 的机判载体 `design-gate-machine`（2026-12-21 归档，18/18 AC pass）。对照先例：`.rddf/reviews/ADR-compiler-001-acceptance-review.md` / `ADR-design-013-acceptance-review.md` / `ADR-design-004-005-007-acceptance-review.md`。
> **审稿链**：oracle 第 1 轮 `REJECT`（2 BLOCKER + 5 SHOULD_FIX + 2 NITS；**转正资格、口径裁定与 ADR diff 成立，REJECT 仅针对报告事实/移交**）→ 逐条修（未开 oracle 复审；闭合由 critic 复核）→ critic 第 1 轮（`arch` + `archive` 双档：`APPROVE` / `mergeable: yes` / `scope_exceeded: false` / 零 BLOCKER / 零 SHOULD_FIX / 1 NIT）。
> **落盘状态**：工作树（待与 ADR 改动**同一提交**落盘）。

## 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | 用户指令「按你建议的顺序继续推进」；建议顺序第 ④ 项 = `ADR-design-012` 单篇转正批次。起草审稿已闭合（critic 复审 `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / 零 BLOCKER；oracle 1 轮 `REJECT` 未给最终 `APPROVE`，不虚标）；关联 change `design-adr012-data-ownership` 已实施并归档；Status 行自书的「真实模型垂直切片硬前置」为口径误记，本批按先例裁定并回填。 |
| 是否问用户 | **否** —— 队列建议已获用户按序推进授权；转正资格与口径裁定无 ≥2 种合理解读（先例已裁定，见「口径裁定」）。 |
| metis 是否先行 | **否** —— 意图已定；可枚举边界（转正资格 / AC 逐项证据边界 / 移交行号）交 oracle 对抗式裁定。 |
| oracle 判定行原文 | 第 1 轮：`判定: REJECT`（「`ADR-design-012` 转 `Accepted` 的**资格与口径裁定不受否定**；本次 REJECT 仅针对新建转正报告的 2 个事实/完整性缺陷（AC1 证据误标提交锚点与识别机制；移交清单漏登 3 处本批直接变 stale 的 `Proposed` 行），与先例 `ADR-compiler-001` / `ADR-design-013` 同类。」） |
| critic 判定行原文 | 第 1 轮（`arch` + `archive` 双档）：`# 审查结论：APPROVE`，`mergeable: yes`，`scope_exceeded: false`；**BLOCKERS：无**；**SHOULD_FIX：无**；**NITS：1**（Status 行元数据膨胀，沿 `ADR-design-004-005-007` 先例记录不阻断） |
| 范围边界（硬） | **不改**决策正文 / 选项对比表 / 「后果 / 代价」章原文 / Verification 判据文本与复选框（AC1–AC7 全部保持 `[ ]`；`Accepted` = 决策生效，change 级验收 ≠ 本文 Verification 全通过）；不改其他 ADR（`ADR-design-002` 仍 `Proposed`，BL-19；`ADR-knowledge-002`–`005` 仍 `Draft`）；不新建 openspec change；不重开已归档 change 文本（`design-adr012-data-ownership` 的 proposal D7 保留 `[ ]` 历史；`design-gate-machine` / 归档报告不重开）；不重写起草审稿档案；不碰 README / roadmap / improvements（属 builder / planner 写集，列移交）。 |

## 转正资格核对

| ADR | 起草审稿闭合（引用审稿档案原文） | 关联 change 归档 + 验收 | 转正前置 | 判定 |
|---|---|---|---|---|
| `ADR-design-012` | `.rddf/reviews/ADR-design-012-data-ownership.md`：oracle 1 轮 `REJECT`（R1–R8 + 漏两个替代方案 E/F → 全部处置，v2）；critic 第 1 轮（arch 档）`REJECT` / `mergeable: no` / `scope_exceeded: true`（3 BLOCKER（B1–B3）+ SHOULD_FIX（SF1–SF7）+ NIT1–NIT5 → 全部处置，v3）；critic **复审**（第 2 轮，唯一一次复审）**`APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: false` / 零 BLOCKER**，B1/B2/B3 全闭合；复审 SF1–SF7 / NIT1–NIT3 同批处置；复审后自查 X1–X9（未再开审稿轮，落盘 / 登记 backlog：X1 顺序回改、X2 24 OPTION + 首次建立、X3 handoff owner、X4 allowlist 下游义务、X5/X6 级联两版、X7 反例图假绿 → BL-5、X8 路径集补 `test_single_impl.py`、X9 补建 `tasks.md`）。预算已用尽（oracle 1 + critic 1 + 复审 1）；**oracle 未给最终 `APPROVE`，不虚标** | `design-adr012-data-ownership` 已实施并归档（2026-12-15；归档包 `openspec/changes/archive/2026-12-15-design-adr012-data-ownership/`；实现 `66befd0`（14 文件）/ 归档 `8f3ff10`）；change 级 D1–D10：D1–D6、D8–D10 `[x]`（内联证据：守卫、`sha256sum -c` 6/6、语义差分 8/8、沙箱 71/71）；**D7 判红**（三份反例图自始 schema 拦截的既存缺陷，非本 change 引入；归档 proposal 保持 `[ ]`）→ 由后续 change `design-e2e-counterexample-graphs` 闭合（2026-12-26 归档；实现 `4c75b80` / 归档 `84f8bf0`；verify `.rddf/reviews/design-e2e-counterexample-graphs-verify.md` **AC-BL5-1…6 全 pass**）。AC5/AC7 的机判载体 `design-gate-machine` 已实施并归档（2026-12-21；verify `.rddf/reviews/design-gate-machine-verify.md` **AC-1…AC-18 全 pass**；归档提交 `2671c24`） | ADR 正文无独立「签批判据」小节或硬前置行（元数据表无 `硬前置` 行）；原 Status 行「`ADR-001` 规定真实模型垂直切片是转 `Accepted` 的硬前置」经口径裁定不成立（自指判据、非全局门槛；见「口径裁定」）；且真实模型垂直切片已由 `design-e2e-vertical-slice` 完成并归档（2026-12-20，见 `ADR-design-001:195` 转正注）⇒ 无未满足硬前置 | **成立**（`Accepted` = 决策生效；Verification 复选框保持 `[ ]`） |

## 口径裁定：原 Status 行的「真实模型垂直切片硬前置」

- **原文**（转正前 `Status` 行末）：「⚠️ **未转 `Accepted`**：`ADR-001` 规定真实模型垂直切片是转 `Accepted` 的硬前置」。
- **裁定**：该条是 **`ADR-design-001` 自身 5 条签批判据之一**（`docs/adr/ADR-design-001-e2e-flow.md:191`「真实模型垂直切片完成（**阻塞转 Accepted 的硬前置**）」；同文 `:182` 标题即「**本文档自身的签批判据**」），**不是**全局转正门槛。先例已两次裁定：
  - `.rddf/reviews/ADR-design-004-005-007-acceptance-review.md:33`：「三份均不与 ADR-001 自指的「真实模型垂直切片」签批判据冲突（ADR-011:7 / ADR-010:202 / roadmap:153 先例：该条为 ADR-001 自身判据、非全局规则）」；
  - `.rddf/reviews/ADR-design-013-acceptance-review.md:27`：「「真实模型垂直切片」是 ADR-001 自身签批判据而非全局转正门槛（先例 `ADR-design-004-005-007-acceptance-review.md` 已裁定；ADR-004 零实施亦可 `Accepted`）」。
  - 旁证：`.rddf/roadmap.md:166` 同口径（「该条是 `ADR-001` 自身的自指签批判据」）。
- **事实侧**：该切片本身**已完成并归档** —— change `design-e2e-vertical-slice`（归档目录 `openspec/changes/archive/2026-12-20-design-e2e-vertical-slice/`；3 例 live 证据 `examples/design-e2e/evidence/vertical-slice-20261220/`；见 `ADR-design-001` 转正批次 `.rddf/reviews/ADR-design-001-acceptance-review.md:25`）。⇒ **无论按自指口径，还是按 `ADR-design-001:195` 已知限制注末句「该原则不变」的强读法，本批前置均已满足**。
- **处置**：转正批次改 `Status` 行（`Accepted`）并在 Verification 转正注写明口径修正 + 切片的归档事实；`ADR-design-001` 原文不改。

## oracle 第 1 轮（`REJECT`）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **BLOCKER-1** | AC1 证据行把 `abadd36` 误标为「projection-hardening 末提交」，并误述 `A` 的识别口径（代码实为「change 0 之前最后一个 M/R 改 `PROJ_FILES` 的提交」）；`§5 :107` 行号偏 1；「012 早于 change A」缺直接依据 | **已修**：AC1 行改 `A=abadd36`（`identify_steps()` 顺序锚点返回值，2026-12-14 17:11；实为 change 0 前的 BL-15 投影器确定性修复提交，**非** change A 末提交；change A 自身 C1–C7 = `bdc5ccf`…`b33d653`，末提交 `b33d653` 2026-12-13，见 `design-projection-hardening/proposal.md:3` / `ADR-design-003-acceptance-review.md:48`）；边界 ② 如实描述 `identify_steps()` 机制（`:232,257-261`，`A` = change 0 之前最后一个改 `PROJ_FILES` 的提交；`:21` docstring「首次」为滞后注释）与 `("A","0")` 实际断言 `abadd36` 早于 `c4fe6d2`（`b33d653` 亦早于两者）；补直接依据 `design-projection-hardening/proposal.md:5` + `ADR-design-011-project-layout.md:137-138`；`:107` → `:108`（并注 `:125-126`） | AC1 行 |
| **BLOCKER-2** | 移交清单漏登 3 处本批直接变 stale 的活跃 `Proposed` 行 | **已修**：增列 `.rddf/roadmap.md:163`（`## 外部待决（architect）` 下未划除括注「**012** 为 `Proposed` 且其 change **已实施**」）、`.rddf/improvements/design-e2e-flow.md:44`（归属列 `Status \`Proposed\``）与 `:172`（「012…为 `Proposed`」）；BL-5 残留顺带同步行补 `design-e2e-flow.md:52`；注 `.rddf/roadmap.md:31` / `:138` 已记 2026-12-26 闭合无需重改；加防主语混淆注（`design-e2e-flow.md:43` 010 `Draft`、`roadmap.md:164` 011 尾注等属其他 ADR 既存残留，不混入；归档 proposal `:3/:18` 冻结不改） | 遗留段 |
| **SHOULD_FIX-1** | AC4「含前者」措辞与第二项不对称（D23 取舍列是 `OPTION 层新增 data_ownership` 同义表述，非逐字 `OPTION.data_ownership`） | **已改**为「含前者的同义表述（…亦非逐字 `OPTION.data_ownership`）」 | AC4 行 |
| **SHOULD_FIX-2** | AC2 需补 `properties` 键集合无相等断言；「反例/正例 2 项」应点名 `DataOwnershipCounterExampleTest` 并注非 AC2 负例载体 | **已改**：AC2 边界补「`properties` 恰 8 键在 schema 盘上成立，但持久测试只断言 `required` 8 键与 `properties['data_ownership']` 深等于，无 `set(properties)` 键集合相等断言」；证据格点名 `DataOwnershipCounterExampleTest`（D7/D8 子进程回归，只断 rc≠0 且 FAIL 非空 / 主夹具 rc=0）非 AC2 负例载体（指定缺陷码断言已由 `test_counterexample_graphs.py` 承担） | AC2 行 |
| **SHOULD_FIX-3** | AC3 自检引用错名（`test_g_l_reverse_selfcheck` 测 G-l/P10）；「全仓副本 0」范围应写 `docs/` | **已改**：改引 `test_selfcheck_copy_is_detected`（G-g 专项自检 `test_predicate_source.py:707-709`）；「全仓」→「`docs/` 扫描内（`iter_doc_files` 仅遍历 `DOCS.rglob("*.md")`）」 | AC3 行 |
| **SHOULD_FIX-4** | AC5/AC7 的 `AC-1` 应注明是 verify 编号、对应提案 `A3 G2 正例与反例`；AC5 缺口来源写准 | **已改**：AC5/AC7 标 `AC-1` ↔ 归档 `proposal.md:70` 的 `A3 G2 正例与反例`（`design-gate-machine-verify.md:23`）；AC5 边界 ② 写明 `A3` 正文明文要求「两维全同而第三维不同 ⇒ 条件 1 通过」，verify `AC-1` 摘要只标「P9 边界」，现行持久测试无该正例子句断言 | AC5 / AC7 行 |
| **SHOULD_FIX-5** | 口径裁定需正面回应 `ADR-design-001:195` 强读法 + 补 `roadmap.md:166` 旁证；时点注补 ADR `:174` 风险段尾句 | **已改**：口径裁定补「无论按自指口径还是按 `:195` 强读法，本批前置均已满足」+ `roadmap.md:166`；时点注列 `:174`「实施仍待独立 change」为保留未改的正文时点原文（D7 已由 `design-e2e-counterexample-graphs` 完成，与元数据回填一致） | 口径裁定段 / 时点注 |
| **NIT-1** | 「在仓内仅出现于 ADR 文本」被本报告自指命中 | **已改**为「在代码与测试中 0 命中（仅 ADR `:193` 判据与本报告引述出现）」 | AC7 行 |
| **NIT-2** | ADR 元数据 `:11` 可选补 `design-gate-machine` 归档 `2671c24` | 不补（保持 ADR 最小 diff；报告已记 `2671c24`） | — |

## critic 第 1 轮（`arch` + `archive` 双档）

**结论原文**：`# 审查结论：APPROVE`，`mergeable: yes`，`scope_exceeded: false`。

- **arch 档（转正决策方向）**：无 BLOCKER。口径裁定成立且有据 —— `ADR-design-001:182`「本文档自身的签批判据」标题 + `:191` 自指判据；先例 `.rddf/reviews/ADR-design-004-005-007-acceptance-review.md:33` 与 `ADR-design-013-acceptance-review.md:27` 均已裁定非全局门槛；旁证 `.rddf/roadmap.md:166` 在盘；事实侧切片归档经 `ADR-design-001:195` 转正注确认。「oracle 未给最终 APPROVE（不虚标）」与「Verification 复选框保持 `[ ]`、Accepted = 决策生效」两条表述如实；diff 未触碰决策正文 / 选项对比表 / 后果章 / Verification 判据文本（仅元数据行 + 章首转正注，`git status` 仅 2 文件）—— 不构成冲突 ADR / 伪决策 / 越权。
- **archive 档（上轮 BLOCKER 闭合 + delta 一致性）**：两条 oracle BLOCKER 均闭合，逐条抽核报告事实与盘上证据一致 —— **BLOCKER-1 闭合**（AC1 行已改 `A=abadd36` 为 `identify_steps()` 顺序锚点口径；实读 `compiler/tests/test_landing_order.py:224-263` 确认 `:253-261`、`:21` docstring 滞后；直接依据 `design-projection-hardening/proposal.md:3,5` 在盘；`ADR-design-012:108`/`:125-126` 字面张力如实登记）；**BLOCKER-2 闭合**（移交 3+1 处逐一核实：`.rddf/roadmap.md:163`、`.rddf/improvements/design-e2e-flow.md:44,172`、`:52` 存在且主语准确；防主语混淆注属实）。报告事实抽核：`test_data_ownership.py:89-97`（required 8 键 + properties 深等于，无 `set(properties)` 相等断言）、`:219-236`（CounterExampleTest 只断 rc≠0/FAIL 非空）、`test_predicate_source.py:248-250`（`DOCS.rglob("*.md")`）与 `:701-709`（G-g 自检）、`design-gate-machine/proposal.md:70` A3 明文 vs `design-gate-machine-verify.md:23` AC-1 摘要、AC5 第三维正例缺口、AC7「账务…」0 命中、AC4 D23 分布、`ADR-design-009:36` P9 指针、D7 闭合 verify 6/6 pass —— 全部一致。
- **BLOCKER**：无。**SHOULD_FIX**：无。**NITS**：1（`docs/adr/ADR-design-012-data-ownership.md:7` Status 单行承载起草审稿史 + 转正批次 + 口径误记说明，膨胀加重；属全仓既有惯例，继承非引入，记录即可，不阻断）。
- **验证建议（critic 披露）**：critic 本轮 shell 权限中段被拒，提交哈希/时序未能独立复核 —— 该时序已由本批 architect 以 `git log` 实核（见「验证（本批）」）；「228 passed + 16 subtests」亦为本批 architect 实跑结果。复核通过后 ADR 与本报告同一提交落盘（已满足）。

## Verification AC ↔ change AC 实质映射与证据边界

> **结论边界**：本文 Verification 复选框**保持 `[ ]`**（AC1–AC7 0/7 勾）。`Accepted` = 决策生效，change 级验收（`design-adr012-data-ownership` D1–D10〔D7 由 `design-e2e-counterexample-graphs` 闭合〕、`design-gate-machine` AC-1）**不等于**本文 Verification 已逐条勾选；如未来要勾选，按先例另立 verification-sync 批次（先补重缺口 / 对账判据差，仅勾满足项）。

| ADR AC | change 验收项 | change 级证据（报告 / 测试 / 本批实测） | 未覆盖子句 / 边界（复选框保持 `[ ]`） |
|---|---|---|---|
| **AC1** 落地顺序 + 级联可判定 | `design-adr012-data-ownership` D5/D9 + `compiler/tests/test_landing_order.py` | 实现 `66befd0`（14 文件 = schema + 8 图 + 2 plan 夹具 + `SHA256SUMS` + 2 测试；语义差分 8/8，见归档 proposal D5）；本批 `pytest compiler/tests/test_landing_order.py compiler/tests/test_single_impl.py` → **72 passed**：`CONSTRAINTS = [("012","0"),("A","0"),("0","reproj")]`、`GROUPS = [["012","A"],["0"],["reproj"]]`（`test_hard_order_constraints_hold` / `test_prefix_property_holds`）、`test_012_frozen_path_set`（路径集 == `FROZEN_012`）、`test_input_side_cascade_is_in_the_same_commit`；`identify_steps()` 实测：`012=66befd0`（2026-12-13 16:04）、`A=abadd36`（**顺序锚点**，2026-12-14 17:11；实为 change 0 前的 BL-15 投影器确定性修复提交，**非** change A 末提交；change A 自身 C1–C7 = `bdc5ccf`…`b33d653`，末提交 `b33d653` 2026-12-13，见 `design-projection-hardening/proposal.md:3` / `ADR-design-003-acceptance-review.md:48`）、`0=c4fe6d2`（adr010-carrier，2026-12-14 17:13）、`reproj=09f3f40`（2026-12-14 17:14，晚于 change 0）；提交序 `66befd0` < `bdc5ccf`…`b33d653` < `abadd36` < `c4fe6d2` < `09f3f40`（本批 `git log` 实核） | ① AC1 字面「早于 change `design-adr010-carrier` 的提交、早于 change `design-projection-hardening` 的提交」与 §5 `:108`（「012 与 change A 之间的相对次序未被任何 AC 约束」，并列 `:125-126`）/ 守卫 `test_012_and_A_order_is_not_constrained` 存在**字面张力**；「`66befd0` 早于 change A」另由 `design-projection-hardening/proposal.md:5`（本 change 须排在 012 之后）与 `ADR-design-011-project-layout.md:137-138`（`66befd0` 已开 stale 窗口、投影在 change A 落地当天才显形）支撑；② `identify_steps()` 机制：`012` = 首次新增 `SHA256SUMS`（`:231`）；`0` = 排除 012 后首次 M/R 改五份主夹具（`:233`）；`A` = **change 0 之前最后一个** M/R 改 `PROJ_FILES` 的提交（`:232,257-261`；`:21` docstring 写「首次」为滞后注释，以 `:253-256` 实现为准），故本例锚在改了 `project.py` 的 `abadd36`，`("A","0")` 实际断言 `abadd36` 早于 `c4fe6d2`（`b33d653` 亦早于两者）；③ `09f3f40` 晚于 change 0（事实满足），`DeliveryFreshnessTest` 另属 ADR-011 AC8 判据 |
| **AC2** schema 形状 + 取值覆盖 | `design-adr012-data-ownership` D1–D4 + `compiler/tests/test_data_ownership.py` | 本批 `pytest compiler/tests/test_data_ownership.py` → **19 passed**：`DataOwnershipSchemaTest` 5 项（`required` 恰 8 键、`properties` 子 schema 深等于、`additionalProperties` 仍 `false`、其他分支未新增）、`DataOwnershipNegativeTest` 5 项（删键 → `required`；`[]` → `minItems`；`[""]` → `minLength`；`test_negative_cases_really_fire` 负例自检）、`DataOwnershipFixtureTest` 5 项（24 OPTION 全覆盖、值质量 lint、占位黑名单、case4 中心库 vs 本地库不同、每份主夹具 ≥2 个不同集合）、`DataOwnershipRegressionBaselineTest` 2 项、`DataOwnershipCounterExampleTest` 2 项（D7/D8 子进程回归：只断 rc≠0 且 FAIL 非空 / 主夹具 rc=0；**非 AC2 的 schema / lint 负例载体**）；`sha256sum -c` 6/6（归档 proposal D6） | ① 负向「值为 `["无"]` ⇒ 夹具 lint 红」的持久载体为 `test_lint_rejects_placeholder`（断言占位黑名单含该值，**非**在构造图上跑 lint 断言失败）⇒ 属自检式断言；② 值质量 lint 为测试内联（`test_values_pass_the_lint`），无独立 lint 实现 / 调用入口（ADR §已知限制 明示不规定实现位置）；③ 覆盖绑定 8 份图（5 主夹具 + 3 反例图）共 24 个 OPTION 节点；④ `properties` 键集合恰 8 键在 schema 盘上成立（`graph.schema.json:405-445`），但持久测试只断言 `required` 8 键与 `properties['data_ownership']` 深等于（`test_data_ownership.py:89-97`），无 `set(properties)` 键集合相等断言；指定缺陷码断言已由 `compiler/tests/test_counterexample_graphs.py`（BL-5 闭合，verify 6/6 pass）承担 |
| **AC3** P9 只留指针 | `design-adr012-data-ownership` + `compiler/tests/test_predicate_source.py` G-g 守卫 | `ADR-design-009:36` 与 `docs/architecture/design-e2e-stage-validation.md:111` 均只留 P9 指针（本批复读）；`compiler/tests/test_predicate_source.py` 本批 **33 passed**：`test_no_definition_copies_outside_truth_source`（`docs/` 扫描内副本 0——`iter_doc_files` 仅遍历 `DOCS.rglob("*.md")`，`:248-250`）、`test_all_guarded_forms_actually_present_in_truth_source`、`test_selfcheck_copy_is_detected`（G-g 专项自检 `:707-709`）等；G-g 禁写集见 `GUARDED_FORMS["G-g"]` | 「载体规格不算副本」口径（真源 §11 G-g 注 + ADR-012 §2）：引用方提 `data_ownership` 必填 / `minItems` 属载体规格、允许（非副本）。AC3 自身无独立持久测试指名（由 G-g 批量守卫覆盖） |
| **AC4** ADR-001 D23 / D11 | `design-adr012-data-ownership` | `docs/adr/ADR-design-001-e2e-flow.md:69` D23 行（归属 = `ADR-design-012`；取舍列含「G2 条件 1 升为三维析取…第三维载体 = `OPTION` 层新增 `data_ownership` 字段（必填、`minItems ≥ 1`）…三维同一判定口径（集合相等比较）」；理由列含「源方案把维度写在 OPTION 层，但 OPTION 行与 DESIGN 行无对应字段（内部不一致）」）；`:57` D11 行归属列「**已由 ADR-design-012 闭合**（D23 为其替代条目）」；本批复读 | ① AC4 字面要求「其**取舍列**同时含『载体 = `OPTION.data_ownership`（必填）』与『**源方案无载体定义**』两项」——D23 取舍列含前者的**同义表述**（`第三维载体 = OPTION 层新增 data_ownership 字段（必填、minItems ≥ 1）`，亦非逐字 `OPTION.data_ownership`），**不含**「源方案无载体定义」字面（同义表述在**理由列**「无对应字段（内部不一致）」）⇒ **未同列字面命中**（语义满足）；② 无持久机判断言锚定 D23 / D11（仅 `test_predicate_source.py` 的 D 编号登记 / 行宽守卫覆盖）⇒ 证据为逐行读 + 守卫间接覆盖 |
| **AC5** 正反成对（G2 条件 1 三维） | `design-gate-machine` AC-1（verify 编号，对应归档 proposal `A3 G2 正例与反例`；change 级 pass） | `workflow-transformer/design/gate_predicates.py:187-194` `structural_difference(o1, o2)` 遍历三维集合相等比较；`evaluate_g2`（`:779-782`）条件 1 以 `any(structural_difference(a, b))` 判定；`workflow-transformer/design/tests/test_gate_predicates.py` 本批 **87 passed + 16 subtests**：`test_g2_structural_difference_fail`（`O-002 = O-001` ⇒ 三维全同 ⇒ `G2_COND1_STRUCTURAL_DIFF`）、`test_g2_minimal_positive_passes`（`decomposition` 不同 ⇒ 通过）、`test_p9_normalization_boundaries`（顺序 / 重复相等；大小写 / 空白不等） | ① **无直接持久测试**覆盖「前两维完全相同、第三维不同 ⇒ 条件 1 通过」（本批 grep：`test_gate_predicates.py` 的 OPTION 夹具 `_g2_graph` / `_matrix_fixture("arch")` / `_cond6_graph` 均靠 `decomposition` 差异；无仅 `data_ownership` 不同的正例）；② `design-gate-machine` 的 verify 报告 AC-1（`design-gate-machine-verify.md:23`，主题「A3 G2 正例与反例（P9 边界）」）判 pass，而归档 proposal `A3`（`proposal.md:70`）**明文要求**「两维全同而第三维不同 ⇒ 条件 1 通过」——现行持久测试无该正例子句的断言 ⇒ 缺口登记、不重开已归档 change；③ `test_p9_normalization_boundaries` 仅在 `decomposition` 维断言规范化边界（第三维同口径由实现结构保证、无逐维参数化断言） |
| **AC6** 不新增 I 编号 | `design-adr012-data-ownership` | 本批静态核对：`grep -oE '\bI[0-9]+\b' workflow-transformer/design/validate.py workflow-transformer/design/gate_predicates.py` ⇒ **仅 `I0`–`I14`**（无新增编号）；`validate.py:568` 全量入口 I0–I11；`gate_predicates.py` I12/I13/I14 判定器与 `_ACTIVATION` 表（`:332-345`）；schema 子集校验 = AC2 的 `DataOwnershipSchemaTest`（负向同 `DataOwnershipNegativeTest`） | ① 无单一持久断言把「I0–I14 集合」钉死（`test_s7_activation.py` 只断言 I13/I14 行与无 `not_wired`；`activation_subset` 表覆盖 I0–I14 行但无集合相等断言）⇒ 证据为静态 grep + 间接断言；② schema 结构约束不占 I 编号（ADR §7 / AC6 口径） |
| **AC7** 只做集合相等比较（写死常量对） | `design-gate-machine` AC-1（verify 编号，对应归档 proposal `A3 G2 正例与反例`；change 级 pass） | `structural_difference` 纯 `set` 比较（`gate_predicates.py:187-194`），无任何语义归并；`test_p9_normalization_boundaries`（`:100-109`）证明无大小写 / 空白归一、顺序 / 重复不影响相等 | **AC7 明文要求的写死常量对** `["账务数据归账务服务"]` 与 `["账务服务持有账务数据"]` 在**代码与测试中 0 命中**（本批 grep：仅 ADR `:193` 判据与本报告引述出现；测试内无该常量对）⇒ 「判据不做语义归并」的行为有实现与相邻断言，但**该写死常量对的持久测试未落** ⇒ 保持 `[ ]` |

**辅助事实（非直接 AC 映射）**：`design-projection-hardening`（2026-12-15 归档）与 `design-adr010-carrier`（2026-12-15 归档，实现 `c4fe6d2` / 关闭 `09f3f40`）是 AC1 顺序约束涉及的后续 change；`design-e2e-counterexample-graphs` 是 D7 闭合载体（BL-5）；`design-e2e-vertical-slice`（2026-12-20 归档）是口径裁定引用的事实。`design-adr012-data-ownership` 归档 proposal 的 D7 保持 `[ ]`（历史冻结，不重开）。

## 带日期时点注（原文不改写，仅追加 / 元数据事实回填）

- 本批**未改** ADR 正文的历史叙述（背景 F1–F7、v1 被否原因表、§5 的 BL-3 / BL-4 / BL-7 修订段、已知限制的 BL-7 划除等保留原文）。
- 元数据「关联 change」「AC 映射」「验收证据」为转正批次事实回填（原关联 change 行只列单个 change；新加 D7 闭合 change 与 AC5/AC7 机判 change 的指针）。
- `Status` 行原「⚠️ 未转 `Accepted`：`ADR-001` 规定真实模型垂直切片是转 `Accepted` 的硬前置」被改写为 `Accepted` 并说明口径误记（见本报告「口径裁定」；`ADR-design-001` 原文不改）。
- Verification 章判据文本内嵌的「被 change `design-gate-machine` 阻塞」为起草时点表述，保留原文（该 change 已归档）；Verification 转正注追加于章首。
- ADR 正文风险段 `:174` 尾句「实施仍待独立 change」为**保留未改的正文时点原文**（本批不改后果 / 风险章）；其 D7 实施已由 `design-e2e-counterexample-graphs` 完成，与元数据「关联 change」回填一致、不构成转正后无交代的矛盾。

## 验证（本批）

| 项 | 命令 | 结果 |
|---|---|---|
| 文档 / 元数据 / 相关守卫 | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_doc_terminology.py compiler/tests/test_adr_metadata.py compiler/tests/test_predicate_source.py compiler/tests/test_single_impl.py compiler/tests/test_data_ownership.py compiler/tests/test_landing_order.py workflow-transformer/design/tests/test_gate_predicates.py -q -p no:cacheprovider` | **228 passed + 16 subtests passed**（本批 architect 实跑） |
| 分项计数 | 同上（逐文件） | `test_doc_terminology.py` 10 / `test_adr_metadata.py` 7 / `test_predicate_source.py` 33 / `test_data_ownership.py` 19 / `test_gate_predicates.py` 87 + 16 subtests / `test_landing_order.py` 56 / `test_single_impl.py` 16 |
| 改动范围 | `git status --porcelain` / `git diff --stat` | 仅 ADR-design-012（M）+ 本报告（新建）；决策正文 / 选项对比表 / 后果章 / Verification 判据文本与复选框零 diff |
| 复选框计数 | `grep -c '^- \[ \] \*\*AC' docs/adr/ADR-design-012-data-ownership.md` | **7**（AC1–AC7 全 `[ ]`） |
| 提交事实核对 | `git log`（`66befd0` / `8f3ff10` / `4c75b80` / `84f8bf0` / `2671c24` / `09f3f40` / `bdc5ccf`…`b33d653` / `abadd36` / `c4fe6d2`） | 主题与角色标签属实（`66befd0` 实现 14 文件、`8f3ff10` 归档批、`4c75b80` BL-5 实现、`84f8bf0` 归档、`2671c24` gate 归档、`09f3f40` 重投影关闭提交；`abadd36` 为 BL-15 字节确定性修复、非 change A 末提交） |

## 遗留（移交 / 本批不改）

- **builder（README 状态表）**：`README.md:132`（§4 决策记录表）把 `ADR-design-012` 标为 `Proposed` ⇒ 转正后需同步为 `Accepted`（README 不在 architect 写集；按前例 `ccadd29` / `55233ee` / `f244315` 由 builder 处理）。
- **planner（roadmap / improvements）**：
  - `.rddf/roadmap/phases/phase-1.md:17` 「外部待决（ADR 未 `Accepted`）」行含 `ADR-design-012`（`Proposed`）⇒ 移出 / 改 `Accepted` 并指向本报告（**只动 ADR-design-012**，保留 `ADR-design-002` `Proposed` 与 knowledge `Draft`）；
  - `.rddf/improvements/design-gate-machine.md:26` 写 `ADR-design-012`（`Proposed`，载体已落地）⇒ 同步 `Accepted`；
  - `.rddf/roadmap.md:163`（`## 外部待决（architect）` 下未划除括注）写「**012** 为 `Proposed` 且其 change **已实施**」⇒ 同步 `Accepted`；
  - `.rddf/improvements/design-e2e-flow.md:44`（归属列 `Status \`Proposed\``）与 `:172`（「**012**（数据归属载体）为 `Proposed` 且其 change **已实施**」）⇒ 同步 `Accepted`（`design-e2e-flow` umbrella 已收口，移交主语为 planner / improvement owner；属本批 Status 翻转直接造成的活跃文本矛盾）；
  - 以下为**非本批所造**的 BL-5 残留（`design-e2e-counterexample-graphs` 已于 2026-12-26 归档并 6/6 pass）⇒ 顺带同步：`.rddf/roadmap/phases/phase-1.md:16`、`.rddf/roadmap.md:13`、`.rddf/improvements/design-e2e-flow.md:52`（D7 判红尾注）；`.rddf/roadmap.md:31` 与 `:138`（BL-5 主行）已记 2026-12-26 闭合，**无需重改**；
  - ⚠️ **防主语混淆**：附近其他旧状态（如 `.rddf/improvements/design-e2e-flow.md:43` 的 010 `Draft`、`.rddf/roadmap.md:164` 的 011「只差 Status 转换」尾注）属**其他 ADR 的既存残留、非本批造成**，不混入本批移交；归档 proposal（`design-adr012-data-ownership/proposal.md:3`、`design-gate-machine/proposal.md:18`）中的 `Proposed`、历史交接 `.rddf/handoffs/2026-12-13-change0-next-session.md:36` 与起草审稿档案末尾的 `Proposed` 表述均为冻结历史，**不改**。
- **ADR 其余 Verification 未勾项**（AC1–AC7 共 7 项，全部保持 `[ ]`）：逐项边界见上表（重点：AC4 字面未同列命中、AC5 第三维单独正例缺持久测试、AC7 写死常量对未落测试、AC6 无集合钉死断言、AC2 占位 lint 为自检式）；如需勾选另立 verification-sync / test-only 批次（不得直接勾）。
- **后续队列**：`ADR-design-002` 仍 `Proposed`（BL-19 `host-session` 取证未闭合）；`ADR-knowledge-002`–`005` 仍 `Draft`（低优先级）。
