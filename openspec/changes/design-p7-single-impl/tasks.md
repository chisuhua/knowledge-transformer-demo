# design-p7-single-impl · tasks

> 范围 = **P7 谓词单实现收敛 + 代码侧守卫 G-k 补判别力**。逐条验收证据见 `proposal.md` 的 AC-P0-1…AC-P0-10。
> 提交纪律：**实施一个提交**（逻辑改动 + 守卫 + 夹具同批）；**收口一个提交**（验收报告 + 本文件回填）；**不得**混入夹具 / 产物 / schema 路径。

## Tasks

- [x] Task 1: 反例夹具先行（红）—— `design/tests/test_materialize.py` 加 3 条合成图用例（`len=1` 命中 / `len=2` 一中一不中 / `len=2` 全命中）+ 两侧一致性断言；**跑一次确认旧实现下 case 1/2 红** ✅（红因 = materialize 侧旧口径；project 侧判定正确）
- [x] Task 2: 守卫 G-k 先行（红）—— `compiler/tests/test_predicate_source.py` 加 AST 级 `find_p7_decision_sites_in_code()` + 断言 + **反例自检**；**跑一次确认红** ✅（红因 = 站点 2 处：`materialize.py:32` `any` + `project.py:106` `all`；反例自检绿 ⇒ 判据非空转）
- [x] Task 3: 实现收敛 —— `design/materialize.py` 删除本地 `is_arch_choice` 判定式，`find_arch_choice` 转调 `project.find_arch_choice`（保持「第一个匹配或 `None`」语义）
- [x] Task 4: 转绿 —— `test_materialize.py` 与 `test_predicate_source.py` 全绿；`design/tests` 全量绿（**111 OK**）
- [x] Task 5: 全量回归 —— `compiler/tests` **141 OK** / `design/tests` **111 OK** / `plan/tests` **21 OK** / `exec/tests` **16 OK**；`sha256sum -c compiler/fixtures/SHA256SUMS` **6/6 OK**
- [x] Task 6: 落地顺序守卫复核 —— `compiler/tests/test_landing_order.py` 全量绿（**43 OK**）、`DeliveryFreshnessTest` **不 skip**、`order_violations` 为空（**不触碰 `PROJ_FILES`** ⇒ change A 落点不变）
- [x] Task 7: 零产物影响核对 —— `git diff --stat` 只含 **4 个文件**（`materialize.py` / `test_predicate_source.py` / `test_materialize.py` / `test_derive.py`）；无夹具 / 产物 / schema
- [x] Task 8: 提交 + 验收报告 —— 实施提交 `aff24ce`；验收报告 `.rddf/reviews/design-p7-single-impl-verify.md`（AC-P0-1…AC-P0-10 **10 条全 pass** + critic 逐条处置 + 遗留清扫 + 已用轮次）

## 追加任务（critic 第 1 轮 SHOULD_FIX 处置，2026-12-15）

> critic 结论 `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / **零 BLOCKER** ⇒ **不触发复审**（评审预算规则：只有 BLOCKER 触发返工与复审；SHOULD_FIX 记 notes 或直接放行）。
> 但其中多条是**真实缺陷** ⇒ 本 change 内修掉；需 architect 的登记为遗留（R6–R10）。

- [x] Task 9 (SF-1): `materialize.py` docstring **逐字复述定义式** ⇒ 改为**编号引用**（真源 §12 纪律 1：引用方只改编号）
- [x] Task 10 (SF-2): G-k 扫描集含交付/夹具载荷树 ⇒ 收窄为**域实现模块** + 新增 `test_p7_scan_set_excludes_fixture_payloads`
- [x] Task 11 (SF-3i): `test_derive.py::arch_pairs` 的**行级旧口径副本** ⇒ 改为转调 `project.find_arch_choice`；回归 45 黄金值 + 15 行非空自检
- [x] Task 12 (SF-4): `len ≥ 2` 半边由**文本正则**改 **AST 级**（`Compare`+`GtE`+常量 2+`len(...)`）⇒ docstring 同形文本不再满足该断言
- [x] Task 13 (SF-5): 「站点恰好 1 处」判据**收紧**到「成员于某集合的 `In` 比较」⇒ 合法成员判（`== chosen`）不再被误报
- [x] Task 14 (SF-6): 反例自检改为**从真实实现派生**（变异 `all(`→`any(`、`>= 2`→`>= 1`）⇒ 一次性实验升级为常驻证据
- [x] Task 15 (SF-7): R2（取用策略未收敛）加**机判标记**（`# 未决项 R2`）+ G-k ④ 断言 ⇒ 未决项不退化为纯散文登记
- [x] Task 16 (SF-3ii / R8): G-k 的**已知边界**（形态检测器 ≠ 完备重复检测器）逐字写进守卫 docstring + proposal「已知边界」段
- [x] Task 17 (NIT-1): proposal 的 R1 补「`project.py` 导入期 `sys.path.insert` 全局副作用」
- [x] Task 18 (NIT-3): `test_predicate_source.py` 文件 docstring 的「G-a…G-h」更正为「G-a…G-j」+ 注明 G-k 为仓内自有
- [x] Task 19: 遗留登记补登 **R6**（ADR-010 指针失准）/ **R7**（真源 §11 未登记 G-k）/ **R8**（G-k 非完备重复检测器）/ **R9**（`project.py:95` 既有定义式副本）/ **R10**（`n["type"]` KeyError 差异）⇒ 交 architect / planner
