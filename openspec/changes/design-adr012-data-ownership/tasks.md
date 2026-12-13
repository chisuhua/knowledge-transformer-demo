# design-adr012-data-ownership · tasks

> **状态：已实施**（提交 `66befd0`，2026-12-13）。判据与证据见 `proposal.md` 的 **D1–D10**。
>
> ⚠️ **本 change 只交付「载体」**：G2 条件 1 的**三维行为**（判定口径 = `docs/architecture/design-e2e-predicates.md` **P9**）由 improvement **A3** / change `design-gate-machine` 验收 ⇒ `ADR-012` 的 **AC5 / AC7 在本 change 保持未勾选**。
> ⚠️ **D7 判红**（红因 = 三份反例图**自始** schema 拦截的既存缺陷 ⇒ 判别力为零）⇒ 修复归独立 change，见 `.rddf/roadmap.md` 的 **BL-5**。

## 实施步骤（已完成）

- [x] **T1 schema 增量**：`workflow-transformer/design/schema/graph.schema.json` 的 **OPTION 分支**新增 `data_ownership`（`{"type":"array","items":{"type":"string","minLength":1},"minItems":1}`）并进 `required`；`additionalProperties` 仍为 `false`；**其余分支零改动**。
- [x] **T2 夹具补齐**：**全部 8 份图 / 24 个 OPTION 节点**补 `data_ownership`（5 份主夹具 15 个 + **3 份反例图 9 个**）。反例图**必须**补 —— 否则它们会**先在 schema 层被拦**，旧的门禁演示断言**假绿**。
- [x] **T3 输入侧级联（同批）**：改 design 图 ⇒ `h(g)` 变 ⇒ plan 层夹具内嵌的 `design_hash` 失效 ⇒ 同批重算 `workflow-transformer/plan/{case2,case4}/plan.json` 的 `design_hash` 与 `critical_path.computed_from`（否则 plan 层回归报「计划的 design_hash 与当前设计不一致，需重算」）。
- [x] **T4 字节守卫基线首次建立**：`compiler/fixtures/SHA256SUMS`（`compiler/` 此前不存在 ⇒ **无基线可比**，不是「重算」）。路径集合 = ADR-011 §5 的三类来源（五份主夹具 + 权威 schema + `compiler/fixtures/**` 当前 0 条），**排除清单自身**，每条哈希由**同一提交的 git blob** 复算。
- [x] **T5 可执行断言**：`compiler/tests/test_data_ownership.py`（D1–D4 / D7 / D8，含**反例自检**：删键 ⇒ `required`、`[]` ⇒ `minItems`、`[""]` ⇒ `minLength`、占位值 ⇒ lint、集合全同 ⇒ 维度是死的）+ `compiler/tests/test_single_impl.py` 的 **AC2(ii) 扫描范围收窄**（排除 `compiler/tests/**`：测试辅助函数天然会提到域词汇，但**不是运行时判定**；「运行时不得 import 测试」仍兜住真实风险）。

## 验收结果（逐条对应 proposal 的 D 判据）

| 判据 | 结果 | 证据 |
|---|---|---|
| D1 schema 形状 | 绿 | `DataOwnershipSchemaTest`（4 项） |
| D2 必填 / 非空 / 元素非空（负向） | 绿 | `DataOwnershipNegativeTest`（4 项，含负例自检） |
| D3 覆盖与值质量 | 绿 | 24/24 节点；lint 全过 |
| D4 维度不是死的 | 绿 | `case4` `O-001 ≠ O-002`；五份主夹具各 ≥ 2 个不同集合；**无豁免** |
| D5 无附带改动（语义差分） | 绿 | 8/8 图：从新图删 `data_ownership` 后与父提交图**完全相等**；提交路径集逐项对上（14 个文件） |
| D6 清单完整性 | 绿 | 逐条 `git cat-file blob` 复算 6/6；`sha256sum -c` 6/6 |
| **D7 反例图判别力** | **红** | 三份反例图**自始** schema 拦截 ⇒ 不变量从未执行 ⇒ 判别力为零（既存缺陷，非本 change 引入）⇒ **BL-5** |
| D8 回归与沙箱 | 绿 | 沙箱 `run_all_system.sh` **71/71**（design 34 / plan 21 / exec 16）；34 个既有名称**一个不缺** |
| D9 提交原子性 | 绿 | `66befd0` 单提交含 schema + 8 图 + 2 plan 夹具 + 清单 + 测试；父提交三者皆无 |
| D10 后续 handoff | 绿 | 本文件 + `proposal.md` 首段声明；`ADR-012` AC5 / AC7 保持未勾选；improvement A3 已含三条边界用例 |

## 未随本 change 落地（不得静默消失）

- **`artifacts/**` 与 `handoff.json` 的重投影**：**不在本 change**（`h(g)` 变 ⇒ 失配）⇒ 归**载体落地之后**的独立提交；`handoff.json` 的重导出**当前无 owner** ⇒ 仍在 backlog。
- **守卫测试总数**：39 项（含本 change 新增的 16 项 + `test_single_impl.py` 的既有项）。
- **本 change 不引入 I 编号**：只新增**一条 schema 结构约束**（ADR-012 §7 的口径），不新增可机判不变量。
