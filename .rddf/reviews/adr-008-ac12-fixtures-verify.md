# ADR-design-008 AC12 合成反例矩阵 + AC3/AC4/AC6 夹具 · 实现验收报告（builder）

> 关联决策：`docs/adr/ADR-design-008-gate-disclosure.md`（Accepted 2026-12-23；§3 I14、AC3/AC4/AC6、AC12）
> 范围：① AC12 缺失语义合成反例矩阵（值层题 + 架构选型题同口径）；② AC3/AC4/AC6 正例夹具（合成夹具，不动五份主夹具）。
> 执行人：builder（主会话）

## 一、判据来源

- ADR-008 AC12：缺失语义优先级（全局输入不可用 ⇒ `skipped`；进入逐题求值后 ①② 失败 ⇒ FAIL，禁止降级 skipped）；非 pending CHOICE 缺 `info_snapshot_hash`（缺失 / 空串 / 悬空）、指向**存在**事件但快照图不可重建（按事件粒度 FAIL）、`chosen` 零命中 / 双命中 ⇒ I14 FAIL；值层题与架构题同口径；合成反例矩阵覆盖「缺字段 / 空串 / 悬空 hash / 事件存在但快照图不可重建 / `chosen` 零命中 / `chosen` 双命中 / `pending` 对照例」。
- ADR-008 AC3：软 REQ 冲突必须披露且 `verdict=soft_disclose`。
- ADR-008 AC4：EXT 支撑冲突必须披露、`verdict=blocked_disclose`、且被确认引用时 I13 FAIL。
- ADR-008 AC6：`case` 的 C-002（GATE1 已决、削弱 hard R-002）由 G1 事件满足 I14；G2 事件不含它 ⇒ 不判漏披露。

## 二、实现改动

| 文件 | 改动 |
|---|---|
| `workflow-transformer/design/tests/test_gate_predicates.py` | 新增 `AC12MissingSemanticsMatrixTest`：`_matrix_fixture(kind)` 构造值层题 / 架构选型题两套可重建快照夹具；9 条矩阵用例（正例对照、缺字段、空串、悬空 hash、事件存在但快照图不可重建（断言非 skipped + `GRAPH_HASH_MISMATCH`）、chosen 零命中、chosen 双命中、pending 不判（含缺 hash 仍不判）、全局输入不可用 ⇒ skipped）；新增 `AC3AC4FixturesTest`（2：软 REQ ⇒ `soft_disclose` + I14/I13 通过；EXT 支撑 ⇒ `blocked_disclose` + I14 通过 + I13 `I13_BASIS_REJECTED`）；新增 `AC6CrossGateBindingTest`（1：G1 事件满足 C-002、G2 事件不含它 ⇒ I14 通过；反例把 C-002 指到 G2 事件 ⇒ 判漏披露） |

## 三、逐条判定 + 证据

| 判据 | 判定 | 证据 |
|---|---|---|
| AC12 矩阵 · 值层题与架构题各覆盖 | pass | `AC12MissingSemanticsMatrixTest` 各用例以 `subTest(kind=value/arch)` 双跑 |
| AC12 缺字段 / 空串 / 悬空 hash ⇒ FAIL（非 skipped） | pass | `test_missing_info_snapshot_hash_fails` / `test_empty_info_snapshot_hash_fails` / `test_dangling_info_snapshot_hash_fails`（`I14_NO_EVENT`） |
| AC12 事件存在但快照图不可重建 ⇒ 按事件粒度 FAIL | pass | `test_event_exists_but_snapshot_unreconstructable_fails_per_event`（`GRAPH_HASH_MISMATCH`，`status != skipped`） |
| AC12 chosen 零命中 / 双命中 ⇒ FAIL | pass | `test_chosen_zero_hit_fails` / `test_chosen_double_hit_fails`（`I14_CHOSEN_NOT_UNIQUE`） |
| AC12 pending 对照例（不判） | pass | `test_pending_control_not_judged`（含缺 `info_snapshot_hash` 仍不判） |
| AC12 全局输入不可用 ⇒ skipped | pass | `test_global_input_unavailable_is_skipped`（`None` / `[]` ⇒ `no_events_ledger`） |
| AC3 软 REQ 冲突 ⇒ `soft_disclose` | pass | `test_ac3_soft_disclose_verdict_and_i13_pass` |
| AC4 EXT 支撑冲突 ⇒ `blocked_disclose` + I13 FAIL | pass | `test_ac4_ext_supported_blocked_disclose_and_i13_fails`（`I13_BASIS_REJECTED`） |
| AC6 G1 事件满足 C-002 / G2 事件不含它不判漏披露 | pass | `AC6CrossGateBindingTest.test_c002_satisfied_by_g1_event_g2_event_does_not_own_it`（正例 + 反例） |
| 既有行为不回归 | pass | design tests 429 passed / 46 subtests（改前 417） |

## 四、夹具评估（为何不改五份主夹具）

- 五份主夹具（`sample` / `case` / `case2` / `case3` / `case4`）受 `compiler/fixtures/SHA256SUMS` 字节守卫与 `test_landing_order` / `test_data_ownership` 保护；改动会连带 45 个派生黄金值、投影/台账 golden 与 schema 守卫（ADR-011 AC3）。
- 因此本批按 AC12 的「**合成反例矩阵**（不得只靠五份夹具全绿自证）」口径，用**测试内合成夹具**补齐 AC3/AC4/AC6 的正例与反例；五份主夹具保持字节不变。
- 残留（已记录，不改判据）：五份主夹具仍无「已选选项削弱软 REQ / EXT-REQ」的正例与 `case` 的 G1/G2 跨闸台账夹具；ADR-008 Verification 复选框仍未勾（勾选属 architect）。

## 五、回归实测

- `workflow-transformer/design/tests`：**429 passed, 46 subtests passed**（改前 417 / 30）
- `compiler/tests`：本批未改 compiler 侧代码（上一批全量 446 passed / 2 known fails 不变）
- 证据新鲜度：本批未改 `EVIDENCE_SOURCES` 内文件

## 六、遗留（ADR-008 转正清单仍项）

- §1 B2-重指 / `snapshot_reanchored` 生产接线

## 七、遗留清扫（本次范围）

- 无 TODO / 临时日志 / 被 skip 的测试 / 未替换 mock / 注释掉的代码。
- 未改 schema / 五份主夹具 / 主夹具字节（`compiler/fixtures/SHA256SUMS` 不变）。
