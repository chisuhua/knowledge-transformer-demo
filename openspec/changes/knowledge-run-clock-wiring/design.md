# knowledge-run-clock-wiring · design

> 上游：`proposal.md` 固定输入 D1–D8（metis 1 轮已折入）。本文件只钉死实现口径，不重开决策方向。
> 写集边界：本 change 只动 `examples/knowledge-e2e/{harness.py,README.md}` 与 `compiler/tests/test_knowledge_example_harness.py`；`docs/adr/**`、`docs/architecture/**` 为 architect 交接项（D8）。

## 1. 文件与改动点

| 文件 | 改动 |
|---|---|
| `examples/knowledge-e2e/harness.py` | `_RUN_CLOCK_SOURCE` 常量、`resolve_clock(clock=None, *, restored=None)` 扩展、新增 `clock_from_events(events_path, *, run_id=None)`、`run_case` 时钟解析 + `environment` 对账 + `run_clock` 首行写入、`replay_recording` 台账时钟校验 |
| `examples/knowledge-e2e/README.md` | §三类重放边界 / §证据 行同步新行为与旧 run 边界 |
| `compiler/tests/test_knowledge_example_harness.py` | 新增 `RunClockTests(HarnessTestBase)`（AC-1..AC-5 机器载体） |
| `examples/knowledge-e2e/run_live.py` | 不改功能（其 :78 用 `harness.resolve_clock()` 生成 `environment`，与 `run_case` 解析值天然一致；对账由 AC-2 测试覆盖） |

## 2. `run_clock` 事件（D1）

- 位置：`events.jsonl` **首行**；全文件恰一条 `run_clock`。
- 形状（键集合与顺序按 `compiler/kernel/ledger.py::Ledger.append` envelope）：

```json
{"run_id": "<run_id>", "event": "run_clock", "payload": {"clock": "<canonical>", "source": "injected"}}
```

- 写入点：`run_case` 在 `run_id` 校验、`out_dir.mkdir` 之后立即以 `events = [run_clock_row]` 初始化；所有 `_finalize` 分支都传 `events=events` ⇒ 六类终止路径（`ok` / `config_error` / `budget_exceeded` / `patch_invalid` / `validation_failure` / `backend_error`；含 `config_error` 的 `max_sessions` 非法与 `load_case` 失败两条早退、以及 `internal_error`）都有首行。
- `source` 现阶段恒 `"injected"`（无 resume 写入路径）；读侧接受任意字符串或缺失（不要求出现 `"restored"`）。
- `run_finished.clock` **保留**；`_finalize` 不改形状。三载体同值：`run_clock.payload.clock == run.json.environment.clock == run_finished.clock`（`environment is None` 时写 `{"clock": clock}`）。

## 3. 时钟解析与恢复入口（D2 / D4 / D5）

- `harness.resolve_clock(clock=None, *, restored=None) -> str`：直接委托 `workflow-transformer/knowledge/project.py::resolve_clock(clock, restored=restored)`（不复制正则 / 校验）；错误类型沿用 `ProjectionError`（`MISSING_CLOCK` / `INVALID_CLOCK`）。无参调用向后兼容（既有调用点 :357 / run_live.py:78）。
- 新增只读辅助 `clock_from_events(events_path, *, run_id=None) -> str`：
  - 逐行解析 `events.jsonl`；收集 `event == "run_clock"` 的行；
  - 恰一条，否则 `ConfigError`（0 条 / >1 条）；
  - 读 `payload.clock`（兼容顶层 `clock`）；须 `kg_project.is_canonical_clock`，否则 `ConfigError`；
  - `run_id` 传入时要求行内 `run_id == run_id`（缺失或不符 ⇒ `ConfigError`）；
  - 坏 JSON 行 ⇒ `ConfigError`。
- `run_case` **不读既有台账**（`out_dir.mkdir(exist_ok=False)`，无 resume 路径，不新增 CLI 参数）。
- 口径差异（有意，D5）：`kg_project.resolve_clock` 对显式 / env 先 `_normalize_clock` 再与 `restored` 比较（等价偏移串如 `+00:00` 可过）；内核 `_resolve_run_clock`（`compiler/kernel/runner.py:64-92`）为精确串比较、且要求注入串 canonical。knowledge 域沿用前者；`restored` 本身必须 canonical（不归一）。测试固化该差异。

## 4. `environment` 对账（D3 / D4）

- `run_case(..., environment=...)` 中若 `"clock" in environment` 且 `environment["clock"] != clock` ⇒ `ConfigError`，判定发生在 `out_dir.mkdir` **之前**（不创建 run 目录）。
- 相等或 `environment` 不含 `clock` / 为 `None` ⇒ 正常；`_finalize` 仍写 `dict(environment)`（`None` 时 `{"clock": clock}`）。

## 5. `replay_recording` 校验与旧 run 边界（D6）

- `replay_recording(run_dir)` 读入全部事件（先读后校验，再重建 graph）：
  - 有 `run_clock` 行 ⇒ `clock_from_events(events_path, run_id=run_dir.name)` 校验（恰一条 / canonical / `run_id` 匹配）；若存在 `run_finished` 行且带 `clock` ⇒ 必须与恢复值一致；违例 ⇒ `ConfigError`；
  - 无 `run_clock` 行（旧 run）⇒ 放行（legacy 兼容），保持既有重建行为与字节一致断言；
  - 时钟不参与图重建（knowledge 产物无 `created_at`，`project.py::h` 仅防御性剔键）。
- 旧 `examples/knowledge-e2e/{runs,evidence}/**` 字节不变（不重写历史）。

## 6. 测试映射（AC-1..AC-5）

| AC | 测试（`compiler/tests/test_knowledge_example_harness.py`） |
|---|---|
| AC-1 | `test_run_clock_first_event_ok_run`（首行精确 dict / 恰一条 / canonical）；`test_run_clock_on_early_config_error`（`max_sessions=-1`）；`test_run_clock_on_budget_exceeded`（`max_sessions=1`）；`test_run_clock_on_backend_error`（answerer 抛 `LiveBackendError`） |
| AC-2 | `test_run_clock_three_carriers_equal`；`test_environment_clock_mismatch_rejected_before_mkdir`；`test_environment_clock_equal_accepted` |
| AC-3 | `test_clock_from_events_roundtrip`；`test_clock_from_events_rejects_missing_duplicate_noncanonical_bad_payload`；`test_resolve_clock_restored_and_conflicts`（env 清空 / 相等 / 不等 / 空串）；`test_run_case_missing_clock_leaves_no_run_dir` |
| AC-4 | `test_resolve_clock_normalizes_explicit_before_compare`（`+00:00` 等价）；`test_resolve_clock_rejects_noncanonical_restored` |
| AC-5 | `test_replay_recording_rejects_tampered_run_clock`（重复 / 非规范 / `run_id` 不符 / 与 `run_finished.clock` 不一致）；`test_replay_recording_accepts_legacy_without_run_clock` |

## 7. 交接与守卫（D7 / D8）

- 不改：`compiler/kernel/**`、`workflow-transformer/knowledge/**`、design 域、旧 `runs/` / `evidence/`、CLI 参数、事件名集合。
- architect 交接项（另提交）：`docs/architecture/knowledge-e2e-projections.md` §3.1 偏离登记改写/消除；`docs/adr/ADR-knowledge-001-deterministic-grounding.md` 已知限制「偏离登记（内核接缝）」时点注追加「剩余偏离已由 `knowledge-run-clock-wiring` 消除」。
- 验证命令：`python3 -m pytest compiler/tests --ignore=compiler/tests/live_e2e_test.py -q`；`python3 -m pytest workflow-transformer/design/tests workflow-transformer/knowledge/tests workflow-transformer/plan/tests workflow-transformer/exec/tests poc/unified-layer-stack/tests -q`；`sha256sum -c compiler/fixtures/SHA256SUMS`；`python3 -m pytest compiler/tests/test_doc_terminology.py -q`。
