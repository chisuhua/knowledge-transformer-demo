---
name: landing-order-f5ede24-exemption
priority: P1
phase: phase-1
category: core-impl
type: feature
状态: "✅ **已实施并闭合**（2026-12-23 实现提交 `14ed1c8`；本次 2026-12-24 收敛记录） · 原记录：pending"
优先级: P1
主题: design-e2e
依赖: ADR-design-004, ADR-design-011
来源: roadmap（**BL-21**，planner 2026-12-23 处置策略）+ planner 会话诊断（`compiler/tests` 全量门禁长期红）
生成时间: 2026-12-23
---

# landing-order-f5ede24-exemption

**主题**: design-e2e

## 架构依据

- **`ADR-design-011` AC8 第 2 条**（2026-12-22 修订）：候选关闭提交 `C` 的 `git diff-tree` **全路径集**必须**恰为**机判变化集 `E`、状态全为 `M`；「E 之外多出（含未变交付包文件 / 非交付包路径）⇒ 多刷或混入」判红（`compiler/tests/test_landing_order.py::closing_commit_violations`）。该判据的语义是**「每个候选关闭提交都必须纯净」**这一**全称约束** —— 目的在 `git blame` / 审计中可信任「交付包变更 = 投影结果」，不混入治理 / 代码 / 夹具动作。
- **历史提交 `f5ede24dabb8d979aeec838267737ad550da5eb8`**（2026-12-22，`chore(design): refresh the delivery package after created_at normalization`）：它是 `created_at` 规范化后的**交付包刷新提交**，但同提交内**顺带**删了 `.rddf/improvement-suggestions.md` 的一行（下架一个已实现的 improvement 条目）⇒ `E` 无漏刷、状态全 `M`，**交付包判据本身无违规**；违规的是**提交纯净度**（治理面文件混进了刷新提交）。
- **实证**（`git show --name-status --format= f5ede24`）：该提交的非交付包路径改动**恰为 1 个** = `.rddf/improvement-suggestions.md`。
- `ADR-design-004`（`created_at` 规范化）与 `ADR-design-011` AC8 均**未**规定「历史提交例外」这一形态 ⇒ 本项属**判据形态补白**，不改判据方向。
- **roadmap `BL-21`**（planner，2026-12-23）已定处置策略 = **定向豁免 + 显式说明**；明确**不**采用「基线说明」与「历史修复」（理由见 Why）。

## 范围

- **In Scope**
  - `compiler/tests/test_landing_order.py`：在**调用层**（`_validate_closing_commit` 或新增薄封装）引入**按完整 commit sha 的历史 extra 路径白名单**；`closing_commit_violations(paths, expected_set)` 的**判据语义一字不改**。
  - 白名单的**机械断言**（恰好 1 条 / 键为完整 sha / 值路径非交付包 / 名单外不生效）与 **a–e 五类反例自检**。
  - 判据 docstring（或紧邻常量注释）与 roadmap `BL-21` 同步写明豁免语义与边界。
- **Out Scope**
  - 不改 `closing_commit_violations` 的判据口径（仍是「全路径集恰为 `E`」+「状态全 `M`」）。
  - 不改 `U` / `E` 的机算 —— `.rddf/improvement-suggestions.md` **不在 `U`** ⇒ 它**永远不会进入 `E`**；本项只是从 **extra** 比较中剔除一个已核对路径，**不是**「把它算进 `E`」。
  - 不重写 git 历史；不改其他历史提交的判定；不新增 CLI 参数 / 配置文件 / 环境变量开关（常量硬编码在测试内 ⇒ 变更在 code review 中直接可见）。
  - 不动 `compiler/fixtures/` 与交付包内容。

## Why

- 该历史提交使 `compiler/tests` 全量门禁**长期红**（`DeliveryFreshnessTest::test_every_delivery_commit_has_exact_machine_change_set` 恒报「多出 1 个」）⇒ **未来真实回归被淹没**（门禁信号失真）；`compiler/tests` 是本仓多处流程的回归依据。
- 两个替代方案**更差**：**基线说明**（把判定窗口整体前移）⇒ 连带豁免**全部**历史交付提交，判据口径变浑浊，且失去「历史上所有交付提交都干净」的可查性；**历史修复**（rebase 拆分 `f5ede24`）⇒ 重写已共享历史、其它克隆分叉，代价与收益倒挂。
- 因此采用**最小面**的例外：只对**一个 sha 的一个非交付包 extra 路径**开一次口子，且把口子**限制在调用层**（不污染通用判据）⇒ 除该已核对的历史污点外，「每个候选关闭提交都必须纯净」的全称约束**不被改写**。

## What Changes

1. **通用判据语义不变**：`closing_commit_violations(paths, expected_set)` 保持现状（`diff-tree` 全路径集恰为 `E`、状态全 `M`）；新增薄封装（如 `closing_commit_violations_for_commit(sha, paths, expected_set)`）或在 `_validate_closing_commit(sha)` 内**仅当 sha 精确命中白名单时**把允许路径从 **extra** 比较中剔除后再断言 ⇒ **`missing` 与 `status != M` 一律仍走原判据、不得豁免**。
2. **白名单常量**（模块级、硬编码、无配置开关）：

   ```python
   # Historical one-off audit record (BL-21), not a general exemption mechanism.
   # 事实：f5ede24（2026-12-22 交付包刷新）同提交内顺带下架了一个已实现 improvement
   #       ⇒ E 之外恰多出该治理面路径；E 无漏刷、状态全 M（git show --name-status 实证）。
   # 处置：只豁免该 sha 的该 extra 路径；不豁免 missing / status!=M / 其它 extra / 其它提交。
   # 键为**完整 40 位 sha**，以 `git rev-parse --verify f5ede24^{commit}` 核对（短 sha 对照：f5ede24）。
   # ⚠️ 禁止前缀 / 消息 / 路径类别匹配；⚠️ 新增条目须走 planner 决策（roadmap BL-21）。
   # ⚠️ 若历史重写（rebase/squash）导致 sha 变化 ⇒ 豁免失效、测试复红属**预期 fail-closed**；
   #    处置只能是「重新核对新 sha 后走 planner 决策更新」或「确认新历史已无该 extra」。
   HISTORICAL_CLOSING_COMMIT_EXTRA_PATH_ALLOWLIST = {
       "f5ede24dabb8d979aeec838267737ad550da5eb8": {".rddf/improvement-suggestions.md"},
   }
   ```

3. **匹配规则**：**完整 sha 精确相等**（禁前缀 / 消息 / 路径类别匹配）⇒ 名单外提交即使出现同一路径**也不豁免**。
4. **机械断言**（防泛化）：① 白名单**恰好 1 条**；② 键恰为该完整 sha；③ 值恰为 `{".rddf/improvement-suggestions.md"}`；④ 每个值路径满足 `is_delivery_path(path) is False`（豁免**不得**用于交付包路径）；⑤ 白名单为空时行为与现状**完全一致**。
5. **反例自检 a–e**：a) 名单外提交出现同样 extra ⇒ 判红；b) `f5ede24` 命中白名单但仍有 `missing` ⇒ 判红；c) `f5ede24` 命中白名单但有 `status != M` ⇒ 判红；d) `f5ede24` 命中白名单但 extra 含**另一个**未允许路径 ⇒ 判红；e) 白名单为空时行为与现状一致。
6. **证据闭合**：对 `f5ede24` 的实际核对**可复现** —— 其 E 外 extra **恰为** `{".rddf/improvement-suggestions.md"}`、`missing` 为空、状态全 `M`；应用白名单后关闭提交判据结果为空（`git show --name-status --format= f5ede24`）。
7. **文档边界**：判据 docstring（或紧邻常量注释）与 roadmap `BL-21` 同步写明 —— 这是 `f5ede24` 的**一次性历史 extra 路径白名单**；仅豁免该 sha 的该非交付包 extra；**不豁免** missing / status≠M / 其它 extra / 其它提交；sha 因历史重写变化时须走 planner 决策更新；若未来 `is_delivery_path` 口径变化使该路径成为交付包路径 ⇒ 机械断言必须 fail 并触发 planner 决策。
8. **不新增面**：不新增 CLI 参数 / 配置项 / 环境变量开关 / schema 字段 / 落点类别 / 事件名。

## Acceptance

- [ ] **AC1** `python3 -m pytest compiler/tests/test_landing_order.py -q` **全绿**，且 `DeliveryFreshnessTest::test_every_delivery_commit_has_exact_machine_change_set` 对 `f5ede24` **不再失败**。
- [ ] **AC2** `python3 -m pytest compiler/tests -q` 全量通过（**0 failed**）；若出现与本 change 无关的环境失败，必须在提交说明中附**命令 / 失败用例 / 复现条件 / 既有 issue 或 BL 引用**，否则**不得**宣称通过。
- [ ] **AC3** 反例自检 **a–e** 全部落成可执行断言并判红（名单外同路径 / 名单内 missing / 名单内 status≠M / 名单内第二个 extra / 白名单为空时行为不变）。
- [ ] **AC4** 机械断言成立：白名单**恰好 1 条**；键 = `f5ede24dabb8d979aeec838267737ad550da5eb8`（完整 40 位）；值 = `{".rddf/improvement-suggestions.md"}`；每个值路径 `is_delivery_path(path) is False`；匹配为**完整 sha 精确相等**。
- [ ] **AC5** 证据闭合：对 `f5ede24` 的实际核对可复现 —— E 外 extra **恰为**该单一路径、`missing` 为空、状态全 `M`；应用白名单后关闭提交判据结果为空（`git show --name-status --format= f5ede24`）。
- [ ] **AC6** 文档同步：判据 docstring（或紧邻常量注释）与 roadmap `BL-21` **两处**均写明豁免语义与边界（仅豁免该 sha 的该非交付包 extra；不豁免 missing / status≠M / 其它 extra / 其它提交；sha 变化须走 planner 决策；`is_delivery_path` 口径变化须 fail 并触发决策）。
- [ ] **AC7** `closing_commit_violations(paths, expected_set)` 的**判据语义未被改写**（仍是「全路径集恰为 `E`」+「状态全 `M`」）；例外只存在于**调用层** ⇒ 对该函数的既有断言（含其自测）全部保持绿。

## Capabilities

- **新增**：`closing_commit_violations` **调用层**的**定向历史 extra 路径豁免**（完整 sha + 路径对）；豁免名单的机械约束与 a–e 反例自检。
- **不新增**：CLI 参数 / 配置文件 / 环境变量开关 / schema 字段 / 落点类别 / 事件名。
- **边界**：白名单**只对**该 sha 生效；名单**变更**须走 planner 决策（roadmap `BL-21`）。

## Impact

- **收益**：`compiler/tests` 全量门禁信号恢复可信（长期红被消除）⇒ 未来真实回归不再被淹没；`ADR-design-011` AC8 的判据方向与其它三类违规（漏刷 / 状态非 M / HEAD 重投影）**完全不受影响**。
- **风险：豁免被泛化**（后人遇红就往常量里加一行 sha / 改成前缀匹配 / 覆盖多类违规）⇒ 对冲 = 机械断言（恰好 1 条 / 完整 sha / 非交付包路径）+ a–e 反例 + 常量注释首句「not a general exemption mechanism」+「名单变更须走 planner 决策」。
- **风险：历史重写**（rebase / squash）改 sha ⇒ 豁免失效、测试复红 —— 属**预期 fail-closed**（不静默放宽）；处置见 What Changes ②。
- **风险：`is_delivery_path` 口径未来变化**使该路径成为交付包路径 ⇒ 机械断言必须 fail 并触发 planner 决策（**不得**默默保留）。
- **与既有裁决的关系**：不动 `ADR-design-011` AC8 的判据方向；不引入新的准入面；本项是**一次性历史污点的显式登记**，不是常态化豁免机制。
