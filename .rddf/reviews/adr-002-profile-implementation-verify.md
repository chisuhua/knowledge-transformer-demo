# ADR-design-002 profile-scoped 默认 · 实现验收报告（builder 角色内建 verifier）

> 关联决策：`docs/adr/ADR-design-002-execution-backend.md`（2026-12-23 scope 修订，commit `379c5dd`；审稿 `.rddf/reviews/ADR-design-002-plugin-profile-revision.md`）
> 范围：ADR-002 §1 profile 表 / §5 状态矩阵 / AC-B1、B4 的**可执行载体**（`compiler/kernel/` + 调用方）+ AC-B9 仍待 runtime 登记项
> 执行人：builder（主会话，非被派发后端）
> 结论：**已实现条款通过**；未覆盖项见「遗留」

## 一、判据来源（按优先级）

1. 用户 2026-12-23 裁决：接受 oracle 建议 ②+③（`plugin` profile 默认 B；`standalone`/`host-isolated` 默认 A；暂不翻转全局默认 A）。
2. `docs/adr/ADR-design-002-execution-backend.md` §1（profile 必填 / 部署拓扑定义）、§5 状态矩阵（六类合法组合）、AC-B1（台账字段）、AC-B4（可观测差异 + 显式降级 + 合法组合穷举）。
3. AC-B9（`T` / M / N 登记属 runtime 交付物—未实施，不宣称通过）；AC-B2/S4（真实宿主 run，BL-19 未闭合）。

## 二、实现改动（本批）

| 文件 | 改动 |
|---|---|
| `compiler/kernel/backends/registry.py` | 新增 `KNOWN_PROFILES`（`standalone` / `host-isolated` / `plugin`）、`PROFILE_DEFAULT_BACKENDS`（plugin→`llm-api`，其余→`host-session`）、`known_profiles()`、`validate_profile()`（缺失/非法 ⇒ `ValueError`）、`default_backend_for_profile()`；`DEFAULT_BACKEND` 保留（相容既有引用） |
| `compiler/kernel/ledger.py` | `Ledger.append` 支持行级 `profile` / `backend_resolution`（ADR-002 §5 状态矩阵字段，仅 `run_started` 使用） |
| `compiler/kernel/runner.py` | `RunOptions.profile`（`run()` 入口 `validate_profile`；缺失/非法在写台账前 fail）；默认后端按 profile 取；`run_started` 记 `profile` + `backend_resolution`；`run()` 返回增 `profile` / `backend_resolution`；`degraded` 仅 `probe-fallback`；显式 A 探测不过 ⇒ 启动失败（不落 `run_started`，只落 `capability_probe`）；新增 `selection_violations(started, probe_rows)` 纯函数校验 §5 状态矩阵合法组合（其余组合非空 ⇒ 违规） |
| `compiler/tests/test_kernel_runner.py` | `_options` 补 `profile="standalone"`；4 处 CLI 调用补 `--profile standalone`；新增 `ProfileSelectionTest`（9 条：profile 必填 / 非法 / plugin 默认 B / 默认 A 通过 / probe-fallback / 显式 A 失败不落 run_started / 显式 B / 静默回退负控 / plugin 带 A probe 负控 / 六类合法矩阵行） |
| `compiler/tests/test_kernel_backends.py` | 新增 `ProfileDefaultsTest`（known_profiles / profile 默认后端 / 校验） |
| `compiler/tests/test_prompt_runner.py`、`test_prompt_retry_e2e.py`、`test_prompt_rollout_gate.py`（未改：只 `_prepare_prompt`）、`live_e2e_test.py` | 调用方补 `profile="standalone"` |
| `examples/live_common.py`、`workflow-transformer/design/prompt_retry.py` | 显式 `llm-api` 调用方补 `profile="standalone"` |
| `compiler/tests/fixtures/prompt_retry/evidence.json` | 因 `prompt_retry.py` 改动重生成（`RDDF_WRITE_EVIDENCE=1`，证据新鲜度守卫要求） |

## 三、逐条判定 + 证据

| 判据 | 判定 | 证据 |
|---|---|---|
| profile 必填（缺失/非法 ⇒ 启动即失败，不写台账） | pass | `test_profile_is_required` / `test_unknown_profile_fails_at_start`（断言 `ValueError` 且 ledger 未创建）；`ProfileDefaultsTest.test_profile_validation` |
| profile 默认后端：standalone/host-isolated → A；plugin → B | pass | `ProfileDefaultsTest.test_profile_default_backends`；`test_plugin_defaults_to_llm_api_without_a_probe`（`backend=llm-api`、`backend_source=default`、`backend_resolution=profile-default`、`degraded=False`、probe 的 `probed_backend=llm-api`）；`test_standalone_default_a_pass_is_profile_default` |
| 默认 A 探测不过 → probe-fallback（`degraded=True`） | pass | `test_standalone_default_a_failure_is_probe_fallback`（`backend_resolution=probe-fallback`、`degraded=True`、`selection_violations == []`） |
| 显式 A 探测不过 → fail，**不落 `run_started`**（只 `capability_probe`） | pass | `test_explicit_a_failure_never_writes_run_started`（events == `["capability_probe"]`） |
| 显式 B → `backend_source=explicit` / `backend_resolution=explicit` | pass | `test_explicit_b_is_explicit_resolution` |
| 合法组合穷举，其余 FAIL（堵 `standalone` + default + llm-api + profile-default + 无 probe） | pass | `test_selection_violations_reject_silent_fallback_combo` / `..._reject_plugin_with_a_probe` / `..._accept_legal_matrix_rows`（6 行合法全过） |
| `run_started` 行级字段 `profile` / `backend_resolution` | pass | `test_plugin_defaults_to_llm_api_without_a_probe` / `test_standalone_default_a_pass_is_profile_default` 断言 `started["profile"]` / `started["backend_resolution"]` |
| AC-B1（`backend` 只落台账不进信封；既有字段不变） | pass（不变） | 既有 `test_kernel_runner` / `test_kernel_ledger` / `test_domain_gate_registry` 全绿；未改信封键集 |
| AC-B11（同一 run 一个 backend）| pass（不变） | `test_backend_is_single_valued_per_run`；`Ledger` 混用守卫未改 |
| 既有回退路径不回归 | pass | `test_default_backend_degradation_is_visible` / `test_explicit_backend_failure_is_reported` / `test_undecidable_probe_is_recorded_as_undecidable` |
| **AC-B9**（`T` / M / N 登记、覆盖度≥50%、有效性窗口） | **未实施（不在本批）** | 属 runtime/planner 交付物（ADR-002 AC-B9 原文），本批只落可判的 profile 默认与来源矩阵 |
| **AC-B2 / S4**（A 适用 profile 真实默认 A run） | **未闭合（BL-19）** | 需真实宿主环境（本机 `opencode` 无可用隔离执行启动器 ⇒ P-2 `undecidable`）；不宣称通过 |

## 四、回归实测

| 套件 | 结果 |
|---|---|
| `python3 -m pytest compiler/tests -q` | **435 passed, 2 subtests passed, 2 failed** —— 2 failed 均为**已知非本批**：`live_e2e_test.py::LiveLlmApiE2ETest::test_real_llm_run_end_to_end`（缺 `E2E_LLM_*` 环境变量，设计为 fail 非 skip）、`test_landing_order.py::DeliveryFreshnessTest::test_every_delivery_commit_has_exact_machine_change_set`（历史提交 `f5ede24` 混入 `.rddf/improvement-suggestions.md`） |
| `python3 -m pytest workflow-transformer/design/tests -q` | **388 passed, 30 subtests passed** |
| 受影响子集（kernel runner/backends/ledger + prompt retry/gate/rollout + domain gate registry） | **132 passed** |
| 证据新鲜度 | `compiler/tests/fixtures/prompt_retry/evidence.json` 已按机制重生成（`RDDF_WRITE_EVIDENCE=1`；`source_sha256` 随 `prompt_retry.py` 更新） |

## 五、遗留清扫（本次范围）

- 本次改动无 TODO / 临时日志 / 注释掉的代码 / 被 skip 的测试 / 未替换的 mock。
- `DEFAULT_BACKEND = "host-session"` 保留（既有测试与引用断言 `resolve_backend(None)` 行为；runner 已不再用它取默认）。
- 未改 `compiler/kernel/probe.py` / 适配器（P-2 规则未动；`role_calls_isolated=False` 现状不变）。
- 遗留（后续 / 非本批）：AC-B9 的 `T` / M / N 登记（planner/runtime）；BL-19 真实宿主 run；`examples/live_common.py` / `prompt_retry.py` 的 `profile="standalone"` 仅为显式 `llm-api` 调用的分类（未做 profile 参数化 CLI）。
