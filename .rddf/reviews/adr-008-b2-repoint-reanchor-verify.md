# ADR-design-008 §1 B2-重指 / §5 snapshot_reanchored 生产接线 · 实现验收报告（builder）

> 关联决策：`docs/adr/ADR-design-008-gate-disclosure.md`（Accepted 2026-12-23；§1 B2-重指、§5 失效锚表）；`docs/architecture/design-e2e-patch-protocol.md` §4（`snapshot_reanchored` 事件）
> 范围：① `snapshot_reanchored` 进入内核台账事件名与状态机签发面；② 设计域生产入口：`repoint_writes` / `snapshot_change_plan` / `record_snapshot_change`（消费 `invalidated_choices`，P10）；③ 事件读取兼容核侧 `payload` 包装（事件名在行级）。
> 执行人：builder（主会话）

## 一、判据来源

- ADR-008 §1 B2-重指：`rev` 递增（`expected_hash` 变化）时，内核必须把本事件绑定的 CHOICE（= 本事件 `kernel_writes` 写 `chosen/status` 者 ∪ `Invalidated(c)`，P10）的 `info_snapshot_hash` 改写为新事件的 `snapshot_hash`（未受影响者保留旧指针与旧确认）。
- ADR-008 §5 失效锚表：`graph_hash` 变、`expected_hash` 不变 ⇒ 仅重渲染 + 台账追加 `snapshot_reanchored`，**不重确认**；`expected_hash` 变 ⇒ `rev` 递增 + 按 §1 重指 `info_snapshot_hash` + 仅 `Invalidated(c)` 的 CHOICE 确认作废并重确认。
- 真源 P10「本闸绑定集」：`ev_new.covers = (本事件 kernel_writes 写 chosen/status 的 CHOICE ∪ Invalidated(c) 的旧闸 CHOICE) ∩ status ≠ pending`；内核仅把该集合的 `info_snapshot_hash` 重指为 `ev_new.snapshot_hash`。
- patch-protocol §4：`{"event":"snapshot_reanchored","gate":…,"rev":…,"snapshot_hash":…,"expected_hash":…,"reason":"graph_hash_changed"}`。
- 转正报告遗留清单：`info_snapshot_hash` 重指（§1 B2-重指）与 `snapshot_reanchored` 未见生产接线（`invalidated_choices` 调用仅在测试）。

## 二、实现改动

| 文件 | 改动 |
|---|---|
| `compiler/kernel/ledger.py` | `EVENT_SNAPSHOT_REANCHORED = "snapshot_reanchored"`；`EVENT_NAMES` 增该事件名（台账接受该事件） |
| `compiler/kernel/gate_machine.py` | `GateMachine.record_snapshot_reanchored(gate, rev, snapshot_hash, expected_hash, reason="graph_hash_changed")`：签发 `snapshot_reanchored` 事件（不改 rev / 计数，重放不受影响） |
| `workflow-transformer/design/gate_predicates.py` | ① `_event_body(row)`：统一事件体解析（核侧 `payload` 包装时事件名在行级 ⇒ `setdefault("event", row["event"])`），替换 `invalidated_choices` / `_resolve_valid_event` / `_gate_decision_field_violations` / `evaluate_g2` 的四处内联解析；② `_latest_gate_decision(events, gate)`；③ `repoint_writes(covers, snapshot_hash)`（B2-重指写入生成）；④ `snapshot_change_plan(events, graph, *, gate, new_snapshot_hash, new_graph_hash, kernel_writes=None)`：`noop` / `reanchor`（`snapshot_reanchored` 载荷，不重确认）/ `rev_increment`（rev+1、`covers` 按 P10、`repoint_writes`），内部消费 `invalidated_choices`；⑤ `record_snapshot_change(ledger, …)`：把 `reanchor` 追加到台账（`ledger` 只需 `events()` / `append()`） |
| `workflow-transformer/design/tests/test_gate_e2e.py` | 新增 `SnapshotReanchorWiringTest`（7）：仅 `graph_hash` 变 ⇒ `reanchor`（rev 不变、无 `repoint_writes`）；图/锚未变 ⇒ `noop`；`expected_hash` 变 ⇒ `rev_increment` 且只重指 `Invalidated(c)`（`C-002`）；`kernel_writes` 写 `chosen/status` 者并入 `covers`；rev 递增 + 重指后 `evaluate_i14` 端到端通过（C-001 保留 s1、C-002 重指 s2）；`record_snapshot_change` 向真实 `kernel.ledger.Ledger` 追加 `snapshot_reanchored`；核侧 `payload` 包装事件可被 I14 读取（重指后通过） |
| `compiler/tests/test_gate_machine.py` | 新增 `test_record_snapshot_reanchored`：事件名 / 载荷字段 / 台账可接受 / 重放 rev 不受影响 |

## 三、逐条判定 + 证据

| 判据 | 判定 | 证据 |
|---|---|---|
| `graph_hash` 变、`expected_hash` 不变 ⇒ 只重锚（不 rev、不重确认） | pass | `test_graph_hash_only_change_reanchors_without_reconfirm`（`action=reanchor`、`rev=1`、无 `repoint_writes`） |
| `expected_hash` 变 ⇒ rev+1 + 重指绑定 CHOICE 的 `info_snapshot_hash` | pass | `test_rev_increment_repoints_only_invalidated_choices`（`rev=2`、`covers=["C-002"]`、`repoint_writes=[{node:C-002, field:info_snapshot_hash, value:s2}]`） |
| 绑定集 = 本事件写 chosen/status 者 ∪ Invalidated(c)，∩ status≠pending（P10） | pass | `test_kernel_writes_chosen_status_join_covers`；`test_rev_increment_repoints_only_invalidated_choices`（未受影响 C-001 不重指） |
| 重指后端到端满足 I14（未受影响者保留旧指针） | pass | `test_rev_increment_repoint_makes_i14_pass_end_to_end`（`by_id["C-001"]["info_snapshot_hash"]=="sha256:s1"`、`C-002=="sha256:s2"`、`evaluate_i14.ok`） |
| `snapshot_reanchored` 进台账事件名 / 状态机签发 | pass | `test_record_snapshot_change_appends_reanchored_to_kernel_ledger`；`compiler/tests/test_gate_machine.py::test_record_snapshot_reanchored` |
| `invalidated_choices` 有生产调用方（非仅测试） | pass | `snapshot_change_plan`（生产函数）调用 `invalidated_choices`；`record_snapshot_change` 调 `snapshot_change_plan` |
| 核侧 `payload` 包装事件可被 I14 读取 | pass | `test_kernel_payload_wrapped_events_are_read_by_i14`（`_event_body` 修复前会 `I14_NO_EVENT`） |
| 既有行为不回归 | pass | design tests 436 passed / 46 subtests（改前 429）；compiler 447 passed（改前 446） |

## 四、回归实测

- `workflow-transformer/design/tests`：**436 passed, 46 subtests passed**（改前 429）
- `compiler/tests`：**447 passed, 2 subtests passed, 2 failed**（2 项为已知非本批：`live_e2e_test` 缺 `E2E_LLM_*`；`test_landing_order` 历史提交 `f5ede24`）
- 证据新鲜度：本批未改 `EVIDENCE_SOURCES` 内文件

## 五、边界与残留

- 本仓**无生产 gate_decision 签发编排器**（`gate_decision` 载荷仍由签发方组装；`GateMachine.decide(payload=…)` 为内核签发面）⇒ 本批交付的是**签发方契约面**：`snapshot_change_plan` / `record_snapshot_change` 给出 rev / covers / repoint_writes，内核 `Ledger` / `GateMachine` 接受并签发 `snapshot_reanchored`。调用方接入（runner / 签发编排）不在本仓既有生产路径内，未虚构调用点。
- `reanchor` 事件的 `snapshot_hash` 取既有 `gate_decision` 的值（rev 不变；示例见 patch-protocol §4）；`expected_hash` 为新图重算值（相等）。

## 六、遗留清扫（本次范围）

- 无 TODO / 临时日志 / 被 skip 的测试 / 未替换 mock / 注释掉的代码。
- 未改 schema / 五份主夹具 / 架构文档。
