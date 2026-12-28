# knowledge-run-clock-wiring · 验收报告

> **判据来源**：`openspec/changes/knowledge-run-clock-wiring/proposal.md` 的 `## 验收标准`（AC-1–AC-8）。
> **实现锚点**：`fc4220a`（impl，branch `master`）；立项提交 `75cf1b8`（planner）；基线 = `75cf1b8`。
> **验证主体**：主会话本地验收（`rddf rdd-verify --dry-run` 无 eligible change——`.rddf/state/iteration.json` 不存在，走本地验收先例）。
> **已用轮次**：1 / 3（无失败重试）。

## 结论

**8 / 8 AC 通过**（AC-1–AC-8）。无失败项；AC-7 的 architect 交接项（§3.1 + `ADR-knowledge-001` 已知限制时点注）为**已登记待 architect 提交**的显式后续，不属 builder 写集。

| AC | 判定 | 核心证据 |
|---|---|---|
| AC-1 `run_clock` 写入（恰一条 + 首行 + 全路径） | **pass** | `examples/knowledge-e2e/harness.py:405-409`（`events = [{"run_id", "event":"run_clock", "payload":{"clock","source":"injected"}}]`，`mkdir` 后初始化、所有 `_finish` 均传 `events=events`）；`pytest -k RunClock` 15 passed；ad-hoc 六路径实测（`ok` / `config_error` / `budget_exceeded` / `backend_error` / `patch_invalid` / `validation_failure`）均 `first=run_clock`、`n_clock=1`、首行精确等于约定形状；`compiler/tests/test_knowledge_example_harness.py::RunClockTests` 覆盖 ok / config_error(`max_sessions=-1`) / budget_exceeded / backend_error |
| AC-2 三载体一致 + `environment` 对账 | **pass** | `test_run_clock_three_carriers_equal`（`run_clock.payload.clock == run.json.environment.clock == run_finished.clock`）；`test_environment_clock_mismatch_rejected_before_mkdir`（`ConfigError` 且 `RUNS_ROOT` 无新目录）；`test_environment_clock_equal_accepted`；`KnowledgeCliTests` 既有 run_live 调用路径通过（未改 `run_live.py`） |
| AC-3 恢复入口 | **pass** | `harness.py:186-212`：`resolve_clock(clock=None, *, restored=None)` 委托 `kg_project.resolve_clock`；`clock_from_events(events_path, *, run_id=None)`；`test_clock_from_events_roundtrip`、`test_clock_from_events_rejects_invalid_ledgers`（missing/duplicate/noncanonical/bad_payload/run_id_mismatch；顶层 `clock` 兼容）、`test_resolve_clock_restored_and_conflicts`（env 清除成功 / 相等 / 不等 / 空串 ⇒ `INVALID_CLOCK`）、`test_run_case_missing_clock_leaves_no_run_dir`（`MISSING_CLOCK` + 无目录）|
| AC-4 口径差异固化 | **pass** | `test_resolve_clock_normalizes_explicit_before_compare`（`+00:00` 等价串归一后接受 restored）；`test_resolve_clock_rejects_noncanonical_restored`（`+00:00` restored ⇒ `INVALID_CLOCK`）；`design.md` §3 记录与内核 `_resolve_run_clock` 精确串比较的差异为有意 |
| AC-5 `replay_recording` 校验 + 旧 run 边界 | **pass** | `harness.py:344-389`（校验在 `:366-384`）：有 `run_clock` ⇒ `clock_from_events(..., run_id=run_dir.name)` + `run_finished.clock` 一致性；无 `run_clock` ⇒ 跳过校验；`test_replay_recording_rejects_tampered_run_clock`（重复 / 非规范 / `run_id` 不符 / `run_finished.clock` 不一致，各自 `ConfigError`）；`test_replay_recording_accepts_legacy_without_run_clock`（去 `run_clock` 后重放逐字节等于 `graph.json`）；既有 `ReplayTests` 通过；`git diff --name-only 75cf1b8 fc4220a -- examples/knowledge-e2e/runs examples/knowledge-e2e/evidence` 为空 |
| AC-6 范围守卫与回归 | **pass** | `git diff --name-only 75cf1b8 fc4220a -- compiler/kernel workflow-transformer/knowledge` 空；`run_live.py --help` 选项集无 `--clock`/新参数；`compiler/tests`（含 `test_doc_terminology.py`）548 passed；design/knowledge/plan/exec/poc **669 passed**（117 subtests）；`sha256sum -c compiler/fixtures/SHA256SUMS` rc=0 |
| AC-7 文档与交接 | **pass**（builder 部分；architect 后续已登记） | `examples/knowledge-e2e/README.md:45` 已更新（`run_clock` 首行形状 + 旧 run 无 `run_clock` 仍可重放）；architect 交接项登记于 `proposal.md` AC-7 / `design.md` §7 / `.rddf/roadmap.md` 新行（含「architect 同批 / 后续同步 §3.1 与 ADR 时点注」）；roadmap 未声称偏离已消除（§3.1 仍为当前态） |
| AC-8 遗留清扫 | **pass** | 本次改动范围（`examples/knowledge-e2e/{harness.py,README.md}`、`compiler/tests/test_knowledge_example_harness.py`、change 文档）grep 无 TODO / FIXME / 注释掉代码 / 临时调试日志 / skip 测试 / 未替换 mock；`proposal.md` 内的 `TODO` 字样属 AC-8 文本本身 |

## 复现命令

```bash
python3 -m pytest compiler/tests --ignore=compiler/tests/live_e2e_test.py -q   # 548 passed, 11 subtests
python3 -m pytest compiler/tests/test_knowledge_example_harness.py -q -k RunClock  # 15 passed, 5 subtests
python3 -m pytest workflow-transformer/design/tests workflow-transformer/knowledge/tests workflow-transformer/plan/tests workflow-transformer/exec/tests poc/unified-layer-stack/tests -q  # 669 passed, 117 subtests
sha256sum -c compiler/fixtures/SHA256SUMS                                            # rc=0
git diff --name-only 75cf1b8 fc4220a -- examples/knowledge-e2e/runs examples/knowledge-e2e/evidence compiler/kernel workflow-transformer/knowledge  # 空
```

## 观察（不阻断）

- 验收期间 `python3 examples/knowledge-e2e/run_live.py --help`（未设 `PYTHONDONTWRITEBYTECODE=1`）在 `examples/` 与 `workflow-transformer/knowledge/__pycache__/` 生成 7 个 `.pyc`，触发 `poc/unified-layer-stack/tests/test_adapters.py::test_knowledge_adapter_validates_and_projects_via_subprocess` 的 `*.pyc == []` 断言；删除这些本轮生成的未跟踪缓存后该套件复跑 669 passed。非实现缺陷；后续跑 `run_live.py` 建议带 `PYTHONDONTWRITEBYTECODE=1`。
- 归档前 `openspec validate knowledge-run-clock-wiring` 已通过（`skip_specs: true`，零 delta）。
- `clock_from_events` 对顶层 `clock` 的兼容形态已有测试；`run_id` 校验仅在传入时生效（`replay_recording` 传 `run_dir.name`）。

## 遗留清扫复核

- 本次范围内无 TODO / 半截实现 / 注释掉的代码 / 临时调试日志 / 被 skip 的测试 / 未替换的 mock / 临时 fallback。
- 范围外既存项只记录不清理：`docs/architecture/knowledge-e2e-projections.md` §3.1 与 `ADR-knowledge-001` 已知限制时点注的同步 = architect 交接项（AC-7 已登记，未由 builder 改写）。

## 路由建议

- 无失败项 ⇒ archive-ready。
- 后续（不在本 change 的 builder 写集）：architect 提交 §3.1 + `ADR-knowledge-001` 已知限制时点注同步 → planner 更新 roadmap 行（记归档提交与 architect 指针）。
