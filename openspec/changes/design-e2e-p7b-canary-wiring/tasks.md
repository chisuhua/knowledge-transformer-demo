# design-e2e-p7b-canary-wiring · tasks

> 判据见 `proposal.md`（AC-R9-1 … AC-R9-10）；设计见 `design.md`。**状态：已实施（2026-12-27）**。
> 验收证据见 `.rddf/reviews/design-e2e-p7b-canary-wiring-verify.md`。

## 实施步骤

- [x] **T1 派生纯函数与同源 helper**（AC-R9-1 / AC-R9-4）：`prompt_projection.py` 新增 `_project_scope_with_entries`（`project_role_scope` 复用、返回形状不变）与 `derive_canary_tokens`（纯函数、确定性、`⊆ hidden_markers`）；写集按节点 / 字段来源排除（`node_types` + `fields` 的 `[]` 下标通配 + `conditional_grants[writer==role]`；`kernel_only_fields` 不排除）。
      载体：`workflow-transformer/design/prompt_projection.py`。
- [x] **T2 资格规则机判**（AC-R9-2）：`_CANARY_ID_PATTERN`（与 schema `$defs.id.pattern` 一致）、schema 枚举入参排除、长度门槛 `_CANARY_MIN_LEN = 12`（只许上调，下调抛 `ValueError`）；11/12 边界与 `N-1000` / `OPTION-9` 用例。
      载体：`prompt_projection.py`；测试 `workflow-transformer/design/tests/test_canary_tokens.py`。
- [x] **T3 渲染同源与碰撞语料**（AC-R9-3）：`kernel/runner.py::render_call`（`_prepare_prompt` 复用 + 写快照）；`prompt_retry.py::_canary_corpus` = 渲染后 prompt（K1 + D1/D2〔替换 call_meta〕+ K2 + 实际 K3 块）+ 合法配置值；禁用 `final_output` / `tool_trace`；`prompt_retry.py` 无模块级 kernel import。
      载体：`compiler/kernel/runner.py`、`workflow-transformer/design/prompt_retry.py`。
- [x] **T4 接线与每 attempt 重算**（AC-R9-6）：`build_domain_attempt_fn` 的 `run_one(attempt, k3, scope, graph)`；`main.run_one` 每 attempt 调 `derive_canary_tokens`（schema 枚举来自 `design/schema/*.schema.json`、写集来自 `role_write_allowlist.json`）并传 `RunOptions.canary_tokens`。
      载体：`workflow-transformer/design/prompt_retry.py`。
- [x] **T5 消费 `failed=True` 与 `run_dir` 隔离**（AC-R9-6）：`PromptRunFatal`；不调 `validate_graph` / `produce_failure_items`、不回喂 K3、不续轮；`main()` 固定 `return 1` + stderr；`_next_invocation_index`（`run_id = design-<N>-<attempt>`，同 `run_dir` 重跑不重名 `run_started`）。
      载体：`prompt_retry.py`。
- [x] **T6 空集合显式记录**（AC-R9-7）：`CANARY_EMPTY_NOTICE` 写 stderr；不落 `isolation_canary` 行；run 非致命继续；不新增台账字段。
      载体：`prompt_retry.py`。
- [x] **T7 零新增面**（AC-R9-8）：不新增 CLI 参数 / schema 字段 / 事件名；`isolation_canary` payload 仍 `{role, canary_id, leaked}`。
      载体：`test_prompt_retry_canary.py::SurfaceFrozenTests`。
- [x] **T8 端到端证据与判别力**（AC-R9-9）：真实 S1 合法非空 patch（含新增 NEED + 必填 `origin` + 正常新 id）正例 ⇒ 零误报（派生集合非空 + 四行 `leaked=false`）；泄漏 mutation ⇒ `leaked=true` / L4 / CLI rc=1；`canary_tokens` 置空 ⇒ 泄漏用例回到假绿。
      载体：`compiler/tests/test_prompt_retry_canary.py`。
- [x] **T9 证据新鲜度**（AC-R9-10）：`EVIDENCE_SOURCES` 并入 `role_write_allowlist.json` + `design/schema/*.schema.json`；`evidence.json` 按既有生成器重算。
      载体：`compiler/tests/test_prompt_retry_e2e.py`、`compiler/tests/fixtures/prompt_retry/evidence.json`。
- [x] **T10 杂项与验证**：修 `prompt_retry.py` docstring（`run_one(attempt, k3, scope, graph)`）；`compiler/tests` + `workflow-transformer/*/tests` + `poc/unified-layer-stack/tests` + `sha256sum -c compiler/fixtures/SHA256SUMS` 全绿；逐条 AC 证据入 `.rddf/reviews/design-e2e-p7b-canary-wiring-verify.md`。
