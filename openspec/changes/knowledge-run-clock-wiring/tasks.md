# knowledge-run-clock-wiring · tasks

- [x] T1 `harness.resolve_clock(clock=None, *, restored=None)` 委托 `kg_project.resolve_clock`；新增 `clock_from_events(events_path, *, run_id=None)`（恰一条 / canonical / run_id 匹配 / `ConfigError`）
- [x] T2 `run_case`：`run_id` 校验 + `environment.clock` 对账（不等 ⇒ `ConfigError`，`mkdir` 之前）+ `events = [run_clock 首行]` 初始化（所有终止路径携带）
- [x] T3 `replay_recording`：有 `run_clock` ⇒ 校验（恰一条 / canonical / `run_id == run_dir.name` / 与 `run_finished.clock` 一致）；无 `run_clock` ⇒ legacy 放行；时钟不参与图重建
- [x] T4 测试：`compiler/tests/test_knowledge_example_harness.py` 新增 `RunClockTests`（AC-1..AC-5）
- [x] T5 `examples/knowledge-e2e/README.md` 同步新行为 + 旧 run 边界（无 `run_clock` 仅 `run_finished.clock`）
- [x] T6 验证：compiler/tests（含 doc-terminology）、design/knowledge/plan/exec/poc 测试、`sha256sum -c compiler/fixtures/SHA256SUMS`；范围守卫（kernel / `knowledge/project.py` / 旧 `runs`+`evidence` 零 diff、无新 CLI 参数）
- [x] T7 登记 architect 交接项（§3.1 + ADR-knowledge-001 已知限制时点注）待 architect 提交
