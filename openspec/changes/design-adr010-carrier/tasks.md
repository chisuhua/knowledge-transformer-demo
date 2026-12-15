# design-adr010-carrier · tasks

> **状态：已实施**（提交 `c4fe6d2`（change 0 落地）+ `09f3f40`（关闭提交），2026-12-14）。
> 判据与证据见 `proposal.md` 的 **AC-C0-1 … AC-C0-9**；逐条验收报告见
> `.rddf/reviews/design-adr010-carrier-verify.md`；实施期发现见
> `.rddf/reviews/design-adr010-carrier-discovery.md`（已闭合）。
>
> ⚠️ **本 change 只交付「数据侧」**：内核物化（`add_node` + 派生 + 条件化写集域实现 +
> 选择期阻断）的**实现**属 change `design-e2e-runtime`；**I12 / I13 的执行**属 change
> `design-gate-machine` ⇒ **`AC-C0-5` / `AC-C0-6` 在本 change 保持未勾选**
> （提案内已就地注明原因，不静默勾选）。
> ✅ **`AC-C0-2`（派生确定性）已收口（2026-12-15）**：派生规则**无实现**阶段已结束 ——
> change `design-e2e-runtime` 已归档并落地机器载体（`workflow-transformer/design/derive.py` +
> `tests/test_derive.py`）；本 change 提案件内已补收口注记并勾选。
> ⚠️ **本路径未启用 rdd-workflow 增强层**（`rdd-builder` / `rdd-verifier`）：本 change 的
> canonical 前置**不满足**（`.rddf/improvements/design-adr010-carrier.md` 与
> `.rddf/state/.planner-handoff.json` 均不存在；`.rddf/state/iteration.json` 不存在 ⇒
> `rdd-verifier` 的 P3 archive gate 未触发）⇒ 按不变式「**不得为走流程而伪造前置条件**」，
> 本文件与提案的收尾由 **builder 内置流程**写。增强层从**下一条 change** 起生效（入口
> = `rdd-arch`，见 `.rddf/roadmap.md` 的 `design-e2e-runtime` 行）。

## 实施步骤（已完成）

- [x] **T1 载体物化（数据侧）**：五份主夹具 `workflow-transformer/design/{sample,case,case2,case3,case4}/graph.json` 各加**恰好一道**满足定义 D（`docs/architecture/design-e2e-predicates.md` **P7**）的架构选型 CHOICE；`options[]` = 该图 **`OPTION` 全集**（**不过滤** = 偏离 **D24**）；`options[].impact[]` 恒为 `[]`（**D22**：架构题不参与 REQ 削弱判定）。
- [x] **T2 A / B / C 三类字段**（ADR-010 §2.1 + 偏离 D25 / D26）：**A 类**（内核派生）`id` 取该图未占用的最小 `C-0NN`（sample `C-003` / case `C-004` / case2 `C-004` / case3 `C-003` / case4 `C-003`）、`deadline_stage = GATE2`、`default_if_silent == recommendation.option`；**B 类**（事件写入）`status = user_chosen`、`chosen` = `selected_as` 边指向 `ADR-001` 的那个 OPTION、`info_snapshot_hash` 非空；**C 类**（S4 作者写）`question` / `recommendation.reason` / `flip_condition` 非空且无未解析占位符、引用的 `O-###` / `SH-###` / `V-###` / `N-###` 全部存在；`decider` / `beneficiary` ∈ `SH.id` 且 `decider.can_express == true`；`decider ≠ beneficiary` 的两图（case2 / case3）的 `proxy_note` **必须引用受益人持有的 `V-*` / `N-*` id**（`N` 看 `subject`、`V` 看 `attributed_to`）。
- [x] **T3 `assesses.note` 补齐**：五图 **12 / 15 / 21 / 12 / 15** 条 `assesses` 边**全部**补非空 `note`（ADR-009 条件 4 的第一合取）；**条数不变**且**除 `note` 外无其他键差异**（既有 `impact` 一律不动）。
- [x] **T4 输入侧级联（同批）**：改 design 图 ⇒ `h(g)` 变 ⇒ plan 层夹具内嵌的 `design_hash` 失效 ⇒ 同批重算 `workflow-transformer/plan/{case2,case4}/plan.json` 的 `design_hash` 与 `critical_path.computed_from`（二者**字符串相等**且等于当前图的 `h(g)`）。⚠️ 流程：先在**临时树**里按固定注入串重算 `handoff.json`，再跑 `plan/gen_fixtures.py`，取回两份 `plan.json`；**仓库内的 `handoff.json` 一律不动**（`ADR-011` AC8 第 6 条）。⚠️ `plan_hash` **刻意保持基线值**（ADR-010 AC1(b) 要求 plan 夹具的差异只落在 `design_hash` 与 `critical_path`）。
- [x] **T5 字节守卫重算**：`compiler/fixtures/SHA256SUMS` 是**重算**不是重新生成 —— 条目数（6）与路径集不变，只更新确实变更的 5 份 `graph.json`；`graph.schema.json` 的哈希**未变**。
- [x] **T6 测试侧同批翻转**（不改产品代码）：`design/tests/test_regression.py::Positive.test_all_cases_pipeline` 由「预期 fail-closed」翻为「**投影成功**」（`returncode == 0` + `recommendation.option` 取自载体 + `top3_regrets ==` 被推荐 OPTION 的 `costs[:3]`），**方法名不改**（34 项基线名集合不得变）；`design/tests/test_projection.py` 的两条「无载体前提」改用**合成的无载体图**（候选标识换自由串）保留判据语义，**未删**；`carrier_graph()` 由「加一道载体」改为「**换掉**夹具自带的那道载体」（否则一道图两道载体 ⇒ P7 阻断）。
- [x] **T7 提交边界（路径集相等）**：change 0 窗口 = **仅 `c4fe6d2`**，其路径集**恰等于** `FROZEN_0`（5 份 `graph.json` + 2 份 plan 夹具 + `SHA256SUMS`，状态全 `M`），不含 `graph.schema.json` / `artifacts/**` / `handoff.json`。⚠️ 因窗口路径集**相等**语义不含测试文件，测试侧翻转（`3354e9d`）**必须落在窗口之外**（夹具提交之前）。
- [x] **T8 关闭提交（独立一次）**：`09f3f40` 触碰**恰好** 60 份交付包路径（`git ls-files` 的 glob 全集：55 artifacts + 5 `handoff.json`），状态全 `M`，不混夹具/代码，内容由固定注入串 `PROJECT_CLOCK=1970-01-01T00:00:00Z` 跑 `project.py` + `handoff.py` **产生**（非手写）⇒ **BL-6 stale 窗口关闭**。
- [x] **T9 投影器确定性修复（实施期发现，用户 2026-12-14 裁决）**：`project.py` 原用**集合**迭代生成 `deal_breakers` ⇒ 迭代顺序随 `PYTHONHASHSEED` 变 ⇒ 跨进程产物字节不一致 ⇒ 激活中的 `ADR-011 AC4(b)` 不满足、关闭提交的内容判据**红且不稳定**（6 跑 5 红 1 绿）。修复 = `for d in hard` → `for d in sorted(hard)`（**一行**，语义不变），提交 `abadd36`，落在 change 0 窗口**之前**。

## 验收结果（逐条对应 proposal 的 AC 判据）

| 判据 | 结果 | 证据 |
|---|---|---|
| **AC-C0-1** 载体 + A/B/C 三类字段 | 绿 | 机器：`compiler/tests/test_landing_order.py::Change0ContentTest::test_fixture_diff_is_only_the_carrier_and_notes`（恰好 1 个 CHOICE / `options[]` == 全集 / 既有节点零差异 / `default_if_silent == rec` / 主体准入 / 三文本形态与引用 / `info_snapshot_hash` 非空 / 未命中硬违反集）。人工：逐图 38–40 项按 §2 规则重算后**逐字节相等**（脚本未提交） |
| **AC-C0-2** 派生确定性 | 绿（收口：机器载体已落地） | change 0 阶段为人工核对（集合语义 + 字典序升序重算后逐字节相等；推荐项自身 = `"基准项(推荐)"`；**空段被夹具实际触发**：`case4` 的 `O-003` → `Δdecomposition: +[] -[quota]`）；2026-12-15 由 `design-e2e-runtime` 落地机器载体：`derive.py` + `test_derive.py`（三条断言覆盖全部子句） |
| **AC-C0-3** `assesses.note` 全非空 + 条数不变 + 无其他键差异 | 绿 | 机器：同上（边差分只允许 `note` 键、空 `note` 即红）；计数 12/15/21/12/15 与基线一致 |
| **AC-C0-4** `SHA256SUMS` 是重算 | 绿 | 机器：清单 diff 只动 5 行、schema 行未变；`sha256sum -c` → 6/6 OK |
| **AC-C0-5** I12 反例六条 | **未勾（阻塞）** | 校验器未实现 I12 ⇒ 属 change `design-gate-machine`。**显式标注为阻塞，未勾作已验证** |
| **AC-C0-6** 候选入题 + 选择期阻断 | **未勾（阻塞）** | (i) 半边已满足（人工核对：被违反候选仍在 `options[]` 内且未落在 `recommendation.option` / `chosen` 上）；(ii) 不可选清单结构属 ADR-008 未生效；(iii) 需 P2c 求值 ⇒ 属 `design-gate-machine` |
| **AC-C0-7** 回归与状态翻转面 | 绿 | 机器：34 项基线名集合不变（`test_data_ownership.py::DataOwnershipRegressionBaselineTest` → OK）；`design/tests` 88 全绿；沙箱 `run_all_system.sh` 五案例各输出 `OK=13/16` 的 artifact 校验段 ⇒ 投影成功后**确实**跑满四级、`check_artifacts.py` **被调用** |
| **AC-C0-8** 提交边界（路径集相等 + 解析级内容判据） | 绿 | 机器：`ChangePathSetTest::test_change0_path_set` → ok（窗口路径集**恰等于** `FROZEN_0`）；`Change0ContentTest` 两条 → ok（逐图内容判据 + plan 夹具只差 `design_hash` 与 `critical_path` 且二者字符串相等） |
| **AC-C0-9** C 类形态与引用完整性 | 绿 | 机器：同上（I12⑦⑧⑨ 子句）；既有 6 条非空 `proxy_note`（值层题）**未被波及**（作用域限 P7；五图 `validate.py` FAIL=0） |

## 交付后的验证总账

```
python3 -m unittest discover -s compiler/tests                   → Ran 87, OK   （连跑 6 次全绿）
python3 -m unittest discover -s workflow-transformer/design/tests → Ran 88, OK
python3 -m unittest discover -s workflow-transformer/plan/tests   → Ran 21, OK
python3 -m unittest discover -s workflow-transformer/exec/tests   → Ran 16, OK
sha256sum -c compiler/fixtures/SHA256SUMS                        → 6/6 OK
沙箱 bash run_all_system.sh                                       → 全系统通过
git diff-tree --no-commit-id --name-status -r c4fe6d2            → 8 个路径 == FROZEN_0，状态全 M
git diff-tree --no-commit-id --name-status -r 09f3f40            → 60 个交付包路径，状态全 M
```

## 未闭项与后续（不属本 change，登记在案）

| 项 | 归属 | 备注 |
|---|---|---|
| ~~**AC-C0-2 的可执行化**（派生规则的实现 + 对夹具逐字节断言 = `ADR-010` **AC5**）~~ | ✅ **已落地并归档（2026-12-15，`design-e2e-runtime`）** | 原待办已闭：architect 批次 `ebc6535` 补齐 ADR-010 §2 ⑥–⑩ 与码位序；`design-e2e-runtime` 落地 `derive.py` + `test_derive.py`（45 黄金值逐字节） |
| **AC-C0-5 / AC-C0-6** | `design-gate-machine` | I12 / I13 执行 + 选择期阻断 |
| ~~条件化写集（`role_write_allowlist.json` 的 `conditional_grants`）的**域实现**~~ | ✅ **已落地并归档（2026-12-15，`design-e2e-runtime`）** | 消费方 `compiler/kernel/patch_auth.py`；本 change 只登记**数据形状** |
| ~~**BL-12**（P1 真源按 `chosen` 当下标取值，是 bug）~~ | **✅ 已修（2026-12-15，architect 批次；commit `ebc6535`）** | 真源 P1 改为「按 `option_id == chosen` 匹配」；引用方记法同步（ADR-008 §4 / AC5）；守卫 **G-j** 的**规格**已写（实现见 change `design-e2e-runtime`）。留痕：`.rddf/reviews/bl16-bl12-truth-source.md` |
| **BL-13 / BL-14**（值层题 `info_snapshot_hash` / C 类字段无内容判据） | architect（ADR-008 侧） | 可合并进 `design-gate-machine` |
| **R3 / R5 / BL-10** | planner / architect | 纯文本同步与守卫覆盖缺口 |
| 投影器确定性缺陷 | **已修**（`abadd36`） | 记录见 `.rddf/reviews/design-adr010-carrier-discovery.md`；建议在 roadmap 登记一行，避免只存在于评审台账 |
