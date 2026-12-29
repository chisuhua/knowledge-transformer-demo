# unified-layer-orchestration-driver — Design（实施设计指针）

> **字段表 / 判定式 / 白名单一律只给指针，不复制**（`D12`）：契约真源 =
> `docs/architecture/knowledge-e2e-orchestration-driver-contract.md`（§1–§10）、
> `docs/architecture/knowledge-e2e-live-contract.md` §2.2 / §4.1、`docs/adr/ADR-knowledge-007-unified-layer-orchestration-driver.md`。
> 决策项 D1–D12 见 `.rddf/improvements/unified-layer-orchestration-driver.md` 的「固定输入（D 决策）」。

## 1. 目标与边界

按契约 §1.1 / §1.2 交付唯一入口 `run_one_arm` 与唯一接纳器 `apply_candidate_patch`，
装配既有公开函数产出 §2.2 DTO；`gate.py` / `assess.py` / `rules.py` / `ul.py` 零 diff（AC-A5）。

## 2. 文件落点与职责

| 文件 | 职责 |
|---|---|
| `poc/unified-layer-stack/unified_layer_poc/driver.py`（新） | 输入校验（§2 / §1.3 错误码映射）、subject / 规则求值（§2.6）、assess 快照与 context（§2.7）、Gate 聚合（§5.7）、唯一接纳器（§4.4 七步）、per-attempt 状态机（§5.2）、§4.5 补边与 L5 后前置校验、发布链调用（§5.4 / §5.5）、Store 审计（§5.6）、`ul2_evidence`（§5.8） |
| `poc/unified-layer-stack/unified_layer_poc/offline_scenarios.py`（新） | 预注册离线场景（`positive` / `gate-blocked`）+ `OfflineReplayPort`（§7） |
| `poc/unified-layer-stack/unified_layer_poc/adapters/design.py` | 纯增 `DesignAdapter.validate_structure`（既有 7 命令不变） |
| `poc/unified-layer-stack/unified_layer_poc/native_chain.py` | P2 窄扩展：`official_graph` / `probe_graph` / `draft_stop_reason` / `draft_gate_report_hash` / `post_gate_failure`（默认参数下既有输出逐字节不变） |
| `poc/unified-layer-stack/run_poc.py` | 独立 `SCENARIO_REGISTRY`（`offline-arms`）与 `--run-id` / `--case` / `--out` 默认值 / `--live` 前置拦截 / rc 映射 |
| `poc/unified-layer-stack/schema/candidate_patch.schema.json`（新） | `candidate-patch/1` 封闭 object schema |
| `poc/unified-layer-stack/tests/test_driver_*.py`、`test_candidate_patch.py`、`test_offline_arms.py` | AC-A1–AC-A12 / T1–T14 的机器载体 |

## 3. 实施期决策（契约未钉死处的选择）

1. **`id_slots.need` 的复核点**：`apply_candidate_patch(graph, patch_text, role)` 签名不含
   `protocol`（§1.2 冻结），故 `NEED` 的 `id_slots.need` 白名单在 driver 打补丁后复核，
   违反按 `invalid_response_shape / id_slot_mismatch` 记入该次 `calls[]` 失败样本（契约 §4.2
   的语义不变）。其余槽位（`REQ` / `OPTION` / `ADR`）可由图本身派生，留在接纳器内校验。
2. **`layer_runs` 六字段投影**：DTO 条目按 §2.2 六字段（顺序即 L0–L6，无 `layer` 键）；
   内部分层记录保留 `layer` 供 `capability_bitmap` 使用。
3. **重入时未重跑层的记录**：重入 L3 的 attempt 复用 L1 产物（以快照差分重建 `objects_added`），
   重入 L5 的 attempt 复用 L1/L3 产物；均按真实 `layer_gates` 记录（避免能力位图假性归零）。
4. **`gate` 允许 L5 调用**：`recommendation.option` 不在 `allowed_options_by_choice`
   ⇒ 记 `option_not_delegated` 失败并跳过 D-AUTH 调用（§5.2 第 6 步「Gate 允许时」）。
5. **draft_gate_report_hash**：取最终 Gate 决策的规范哈希 `sha256_ref(canonical_json(gate_decision))`。
6. **attempt 快照**：有合法候选的 attempt 写 `derived/candidates/attempt-<k>/graph.json`（pre-gate 形态）。

## 4. 验收对照（AC → 测试落点）

| AC | 测试 |
|---|---|
| AC-A1 / T1 / T2 | `test_driver_inputs.py`（`EntrypointTest` / `T1OnlyL1ActivatedTest` / `InputErrorCodesTest` / `InputMatrixTest`） |
| AC-A2 | `test_driver_inputs.py`（`PortProtocolTest` / `SubjectFormulaTest`）；`test_driver_release.py`（`Ul2QuoteTest`） |
| AC-A3 / T3 / T4 / T5 | `test_candidate_patch.py` |
| AC-A4 / AC-A9 / T8 / T14 | `test_offline_arms.py` |
| AC-A5 | `test_candidate_patch.py`（`graph_structure_invalid`）+ `test_driver_guards.py`（零网络/命名）+ 提交门禁 `test_single_impl.py` |
| AC-A6 | `test_driver_release.py`（`UsageIsolationTest`） |
| AC-A7 / T9 / T10 / T11 | `test_driver_loop.py`（`T11PositiveLoopTest` / `T9T10StopReasonsTest` / `DeterministicEdgesTest`） |
| AC-A8 / T6 / T12 | `test_driver_loop.py`（`T6FailureSemanticsTest` / `T12QuarantineTest`） |
| AC-A10 / T7 | `test_driver_guards.py` |
| AC-A11 / T13 | `test_driver_release.py`（`T13PublishablePathTest`） |
| AC-A12 | `test_driver_loop.py`（preflight / T14 in `test_offline_arms.py`）+ `test_offline_arms.py`（T1–T14 分布的其余项） |
