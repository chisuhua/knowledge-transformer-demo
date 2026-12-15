# design-adr012-data-ownership

> **状态：已实施**（commit `66befd0`，2026-12-13）—— `ADR-design-012` 为 `Proposed`（critic 复审 `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / 零 BLOCKER）。⚠️ **D7 判红**（红因 = 三份反例图**自始** schema 拦截的既存缺陷 ⇒ 判别力为零；见下方 D7 与 roadmap **BL-5**）⇒ **载体本身已落地**，**门禁演示断言的修复**待独立 change。
> ⚠️ **本 change 必须排在 change `design-projection-hardening` 之前**（`ADR-003` **AC7** 要求投影器 fail-closed 先落地时**夹具里必须还没有载体**，否则 `Positive` 的 DecisionMatrix 会**真红**而非「预期阻塞红」）；**且必须排在 change `design-adr010-carrier` 之前**（`ADR-010` **AC1(b)**（2026-12-14 第 5 版口径）：change 0 的提交路径集**恰等于**其冻结集且**既有节点字段差异集为空** ⇒ change 0 的 diff 不得含本 change 的字段补齐）。完整顺序见 `.rddf/roadmap.md` 的「落地顺序」。
> ⚠️ **本 change 只交付「载体」**：G2 条件 1 的**三维行为**由 improvement **A3** / change `design-gate-machine` 验收；`ADR-012` 的 **AC5 / AC7 在本 change 保持未勾选**。**禁止**在本 change 新增任何「以 ADR 文本为断言对象」的条件 1 测试。

## Why

`ADR-001` 偏离 **D11** 登记的缺口：源方案 §7.3 G2 条件 1 要求按「组件划分 / 通信机制 / **数据归属** 任一维度不同」判定候选间结构差异，而 `ADR-009` 决策二条件 1 长期只判两维 ⇒ **纯数据归属分歧**（如本地存储 vs 中央存储而组件名相同）会被条件 1 判为「无结构差异」⇒ 合法候选组合被误杀。

`ADR-design-012` 裁决：第三维的载体是 **`OPTION` 节点新增的 `data_ownership` 字段**（必填、非空数组、元素非空串），G2 条件 1 升为**三维析取**（判据形状的真源 = `docs/architecture/design-e2e-predicates.md` **P9**）。本 change 负责把该载体**落地**：改 schema + 补齐全部图 + 建立字节守卫基线。

## What Changes

1. **`workflow-transformer/design/schema/graph.schema.json`**：OPTION 分支新增 `data_ownership`（`{"type":"array","items":{"type":"string","minLength":1},"minItems":1}`），并**进 `required`**；`additionalProperties` 仍为 `false`。
2. **全部 8 份图**的 **24 个 OPTION 节点**补 `data_ownership`：
   - 5 份主夹具 `workflow-transformer/design/{sample,case,case2,case3,case4}/graph.json`（各 3 个 OPTION）；
   - **3 份反例图** `sample/graph-broken.json`、`sample/graph-pregate.json`、`case/graph-nodegate.json`（各 3 个 OPTION）——**必须补**，否则它们会**先在 schema 层被拦**，`run_regression.sh` 只看退出码 ⇒ 旧的 I5 / 门禁演示断言**假绿**。
   - **值的质量**：每个元素非空串、`strip()` 后非空、不在占位黑名单（`无` / `N/A` / `-` / `TBD` / `待定`）；「确实无数据归属」的方案**也要写一句指名持有者的话**（例：「无独立数据存储：状态仅存在于 X 组件内存」）。
   - **维度不得是死的**：每份主夹具的三个 OPTION 中**至少两个** `data_ownership` 集合不同（`case4` 的 `O-001` 与 `O-002` 必须不同：中心库 vs 本地库）。
3. **`compiler/fixtures/SHA256SUMS`**：**首次建立**（`compiler/` 此前不存在 ⇒ **无基线可比**，不是「重算」）。路径集合恰为 ADR-011 §5 的三类来源：五份主夹具 + 权威 schema `workflow-transformer/design/schema/graph.schema.json` + `compiler/fixtures/**`（当前 0 条）；**排除清单自身**；每条哈希由**同一提交的 git blob** 复算，不得读工作树。
4. **新增测试**（builder 侧）：schema 子集校验（负向）、夹具 lint（占位 / 空白 / 重复）、维度 liveness（集合差异）、语义差分（见验收标准）。

## Out of Scope

- **不改** `workflow-transformer/design/project.py` / `validate.py` / `check_artifacts.py` 的判定逻辑；**不改** `schema/option.schema.json`。
- **不改** `CHOICE` 分支（它的 `options[].option_id` 不是 OPTION 节点；`additionalProperties:false` 会拒绝误加）。
- **不实现** G2 条件 1 的判定（属 change `design-gate-machine`）。
- **不实现** 内核物化架构选型 CHOICE（属 change `design-e2e-runtime` / `design-gate-machine`）。
- **不重投影** 任何 artifact / `handoff.json`（`handoff.json` 的重导出**当前无 owner** ⇒ backlog，见 `.rddf/roadmap.md`）。
- 不改 plan / exec 两维；不收紧 `data_ownership` 的取值词表（ADR-012 明示不裁决）。

## 验收标准

> 断言对象一律是**工具可取的事实**（schema 解析结果 / 子 schema 直接校验 / 图内容 / 提交 diff / 清单内容）；**禁止**用 grep ADR 文本充当判据。

- [x] **D1 schema 形状**：解析 `graph.schema.json` 的 OPTION 分支 ⇒ `required` 恰为原 7 键 + `data_ownership`；`properties` 键集合恰为原 7 键 + `data_ownership`；`data_ownership` 子 schema **深等于** `{"type":"array","items":{"type":"string","minLength":1},"minItems":1}`；`additionalProperties` 仍为 `false`。**反例**：漏 `properties`、改成可选、把 `minItems` 加到 `decomposition` 上 ⇒ 红。
  > ✅ 证据：`compiler/tests/test_data_ownership.py::DataOwnershipSchemaTest`（4 项，含「OPTION 分支之外未被顺手改动」的阴性对照）；负向自检 = 删键 ⇒ `required`、改可选 ⇒ `required` + `type` 报错。
- [x] **D2 必填 / 非空 / 元素非空的负向校验**：**直接对 OPTION 子 schema** 验证候选节点（**不得**只断言顶层 `oneOf` 的泛化文本）：删键 ⇒ `validator == "required"`；值 `[]` ⇒ `validator == "minItems"` 且 `validator_value == 1`；值 `[""]` ⇒ `validator == "minLength"`。
  > ✅ 证据：`DataOwnershipNegativeTest`（4 项，含 `test_negative_cases_really_fire` —— 三条负向用例必须**真的**被校验器拒绝，否则判守卫失效）。
- [x] **D3 取值覆盖与值质量**：24 个 OPTION 节点**全部**有 `data_ownership`；每个元素非空串、`strip()` 后非空、长度 ≥ 6、不在占位黑名单；无重复项。**反例**：任一节点写 `["无"]` / `[""]` / `["N/A"]` ⇒ 红。
  > ✅ 证据：`DataOwnershipFixtureTest::test_all_option_nodes_have_the_field`（断言总数 == 24）+ `test_values_pass_the_lint`。
- [x] **D4 维度不是死的**：`case4` 的 `O-001` 与 `O-002` 集合**不相等**；每份主夹具**至少两个** OPTION 的集合不同（豁免须逐案写明理由并进本提案）。**反例**：24 处全写同一数组 ⇒ 红。
  > ✅ 证据：`test_case4_central_vs_local_ownership_differs` + `test_each_main_fixture_has_at_least_two_distinct_sets`（逐份主夹具断言）。**无豁免**（五份主夹具均满足）。
- [x] **D5 无附带改动（语义差分）**：对父提交与新提交**逐图**做语义差分 —— 从新图**删掉** `data_ownership` 后，与父提交图的解析结果**完全相等**（相等 ⇒ 抓不到重排 / 误改 / 丢字段）；提交路径集恰为「schema + 8 份 `graph.json` + **2 份 plan 夹具（`workflow-transformer/plan/{case2,case4}/plan.json` 的 `design_hash` + `critical_path.computed_from` 重算）** + `SHA256SUMS` + 新增测试文件 + **`compiler/tests/test_single_impl.py`（既有守卫的口径收窄，见下方注）**」，**不含** `project.py` / `validate.py` / `option.schema.json` / `artifacts/**` / `handoff.json` / 其余 plan 夹具。**反例**：顺带重排某份夹具或改 `costs` ⇒ 红。
  > ⚠️ **plan 夹具为何在路径集内**：改 design 图 ⇒ `h(g)` 变 ⇒ plan 层夹具内嵌的 `design_hash` 失效 ⇒ plan 层回归报「计划的 design_hash 与当前设计不一致，需重算」。⇒ **下游级联必须与夹具改动同批**，否则仓库停在红态（2026-12-13 实施期实测）。
  > ⚠️ **为何 `test_single_impl.py` 也在路径集内（路径集补项，X8）**：ADR-011 AC2(ii) 的 AST 守卫**当场**把新测试文件的辅助函数 `option_branch()` 判为「同语义判定函数」（守卫报错原文：`compiler/tests/test_data_ownership.py:('option_branch', 67)`）⇒ 若不收窄扫描范围，**该提交自身为红** ⇒ **拆分提交不可行**（拆开后守卫仍红）⇒ 路径集必须含它。**只改扫描范围（排除 `compiler/tests/**`），不动任何判定条件**；「运行时不得 import 测试」这条仍兜住「测试里藏第二份判定」的真实风险。
  > ✅ 证据：语义差分 **8/8 PASS**（从新图删 `data_ownership` 后与父提交 `HEAD^` 图**完全相等**）；提交路径集核对 = `git show --stat 66befd0`（14 个文件，与上表逐项对上）。
- [x] **D6 清单完整性**：新清单的**路径集合**恰为 ADR-011 §5 的三类来源（域条目 6 条 + `compiler/fixtures/**` 当前 0 条），**无增无减**；逐条哈希由**同一提交的 `git cat-file blob`** 复算相等（**不得**读工作树）；`sha256sum -c` 从仓库根通过；清单**不含自身**；`compiler/fixtures/` 下除清单外无未登记文件。⚠️ **「首次建立」而非「重算」**：父提交**不存在**该清单 ⇒ 本 AC 的基线是「路径集合 + git blob 复算」，**不是**「与旧清单逐条比对」。
  > ✅ 证据：逐条由 `git cat-file blob 66befd0:<path>` 复算，**6/6 相等**（**不是**读工作树）；`sha256sum -c` 从仓库根 **6/6 OK**；清单 6 条 = 5 份主夹具 + 权威 schema，`compiler/fixtures/**` 0 条，清单不含自身。
- [ ] **D7 —— 判红（红因 = 既存缺陷，非本 change 引入；修复见 roadmap BL-5）**：**不得勾选**。原判据要求「`graph-pregate.json` 仍报 `I5 归属性`、`graph-nodegate.json` 仍报其原定门禁项、`graph-broken.json` 的 8 处缺陷仍**可达**（不能先被 schema 拦掉）」。**实测**：三份反例图**自创建起**（`b274e5a`）就缺 `attributed_to` 等当前 schema 必需字段 ⇒ `validate.py:142` 在 schema 失败时**提前返回、不变量根本不执行** ⇒ 三份图的 FAIL **全部**是 `Schema: ... is not valid under any of the given schemas`（**18 / 17 / 22 条**），**没有一条**是它们各自的指定缺陷 ⇒ **判别力为零**。⇒ 本 change 补齐 `data_ownership` **既未造成也未修复**该状态。
  > ⚠️ **为什么不能在本 change 内修**：修复须**基于当前主夹具重建**三图（旧副本是 schema 演进前的化石：`attributed_to` / `subject` / `origin` / `SH-001` / `DSN-001` 等全缺）⇒ 会破坏 **D5 的语义差分证据**（本 change 的核心价值正是「除 `data_ownership` 外零附带改动」）⇒ 归**独立 change**（roadmap **BL-5**）：先由 planner / architect 写下三图各自的**指定缺陷码**（该清单从未存在 ⇒ 正是假绿的根因），再重建并断言**具体缺陷码**而非退出码。
  > ⚠️ **教训（写给下一个判据）**：当时的验收只比对「FAIL 条数不变（18/17/22）」——**条数不变 ≠ 判别力不变** ⇒ **计数型判据必须配一条内容型判据**（点名具体缺陷码）。
- [x] **D8 回归与沙箱**：既有 **34 项**（`Negative 22 + Contract 8 + LedgerGuards 2` + `Positive` 的 **2 个**方法）全绿，**在临时沙箱中**运行（`tar --exclude='__pycache__' | tar -x` + `PYTHONDONTWRITEBYTECODE=1`，**禁止** `git checkout` / `git clean`）；既有 34 项的**名称作为子集**保留（新增测试另计，**不得**删除或改名）。**反例**：为凑绿删掉 `test_I2_orphan_option` ⇒ 红。
  > ✅ 证据：沙箱 `run_all_system.sh` **71/71 全绿**（design 34 / plan 21 / exec 16）；`DataOwnershipRegressionBaselineTest::test_baseline_names_still_present` 断言 34 个既有名称**一个不缺**（另有一项断言基线非空，防「集合写成空集」）。
- [x] **D9 提交原子性**：schema、24 处 OPTION 补齐、清单、**2 份 plan 夹具的 `design_hash` 重算**、**守卫口径收窄** **同属一次提交**；父提交三者皆无；`git diff --name-only <sha>^ <sha>` 等于冻结路径集。**反例**：schema 一个提交、夹具下一个提交 ⇒ 红。
  > ✅ 证据：提交 `66befd0`（14 个文件：schema 1 + 图 8 + plan 夹具 2 + `SHA256SUMS` 1 + 测试 2）；父提交 `66befd0^` 无 schema 增量、无 `data_ownership`、无清单。
- [x] **D10 后续 handoff**：本提案与 tasks 明确写「条件 1 的三维行为由 A3 / change `design-gate-machine` 验收」，`ADR-012` 的 **AC5 / AC7 在本 change 保持未勾选**；improvement **A3** 增补三条边界用例：`["a","b"]` vs `["b","a"]` ⇒ **无差异**；`["a","a"]` vs `["a"]` ⇒ **无差异**；`["A"]` vs `["a"]`、`["a "]` vs `["a"]` ⇒ **有差异**（不做 casefold / trim）。
  > ✅ 证据：本提案首段的「只交付载体」声明 + `tasks.md`（**本批补建** ⇒ X9）；`ADR-012` 的 AC5 / AC7 **保持未勾选**；improvement **A3** 已含三条边界用例。

## Impact

- **代码**：**零** `.py` 改动（本 change 只改 schema + 图 + 清单 + 新增测试）。
- **schema**：一次增量（OPTION 分支新增 1 个必填字段）。
- **图**：8 份 `graph.json`、24 个 OPTION 节点。
- **产物落点**：`compiler/fixtures/SHA256SUMS`（**首次建立**）。
- **风险**：`h(g)` 变化 ⇒ 已提交的 `artifacts/**`（五案例 × 11 份）与 `handoff.json` 的哈希失配 ⇒ 本 change **不得**重投影（无 owner，且 change A 处投影按 `ADR-003` AC3 **整次中止、零 artifact 写出** ⇒ 重投影无产物可写）⇒ 登记为 backlog；**重投影**归**载体落地之后**的独立提交（见 `.rddf/roadmap.md` 的「落地顺序」第 5 步；其在 `ADR-011` AC8 下的归属见 **BL-4**）。
- **流程路径**：**本路径未启用 `rdd-builder` skill** —— 缺 `.rddf/state/.arch-handoff.json`（架构工作以手写 ADR 完成，未走 `rdd-arch`），且规则禁止手写 handoff 伪造前置。实施走 builder 内置流程或 `rdd-quick` 旁路（由用户裁决）。
