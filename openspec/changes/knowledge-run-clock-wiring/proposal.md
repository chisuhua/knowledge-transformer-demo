# knowledge-run-clock-wiring

> **状态：已立项，待实施**（2026-12-28，planner）。
> 来源：`docs/architecture/knowledge-e2e-projections.md` §3.1 偏离登记（剩余修法 = knowledge 域接线）+ `.rddf/reviews/ADR-compiler-002-knowledge-001-acceptance-review.md` 遗留队列 ②。
> 上游依据：`ADR-design-004`（`Accepted`，2026-12-22）决策 7/D8 + AC5/AC7；`ADR-design-003` §4 / AC4；`ADR-knowledge-001`（`Accepted`，2026-12-28）AC1 + §已知限制「偏离登记（内核接缝）」；`docs/architecture/design-e2e-patch-protocol.md` §4。
> 改进提案：`.rddf/improvements/knowledge-run-clock-wiring.md`（已起草，metis 1 轮已折入）。

## Why

`examples/knowledge-e2e/harness.py` 只把时钟写进 `run.json.environment.clock`（:528）与 `events.jsonl` 末行 `run_finished.clock`（:536），**不写 `run_clock` 台账事件** ⇒ 「仅凭 `events.jsonl` 重放不足以恢复时钟，须并读 `run.json`」。

内核 `compiler/kernel/ledger.py` 的 `EVENT_NAMES` 自 `design-created-at-normalization`（2026-12-22）起**已含** `run_clock`（:28,43）；`workflow-transformer/knowledge/project.py::resolve_clock(clock=None, *, restored=None)`（:85-109）已具备与 `ADR-design-004` 对齐的恢复/冲突口径 ⇒ 剩余缺口只是 **knowledge 示例未接线**（`knowledge-e2e-projections.md` §3.1）。

文档已自相矛盾：§3.1 登记「未接线」，而 `examples/knowledge-e2e/README.md:45` 已写「录像重放：…从 `run_clock` 恢复同一规范时钟串 ⇒ 逐字节一致」。不修则：偏离登记长期挂账、文档互相矛盾、`ADR-knowledge-001` AC1「已登记偏离」只剩这一处尾巴。

## What Changes

1. **`examples/knowledge-e2e/harness.py`**：
   - `run_case` 写恰一条 `run_clock` 事件：`events.jsonl` **首行**，形状 `{"run_id": "<run_id>", "event": "run_clock", "payload": {"clock": "<canonical>", "source": "injected"}}`（`Ledger.append` envelope；读侧兼容 `payload.clock` / 顶层 `clock`）；**六类终止路径**（`ok` / `config_error` / `budget_exceeded` / `patch_invalid` / `validation_failure` / `backend_error`）均含该首行（集中写入点，避免早退路径漏写）。
   - `harness.resolve_clock(clock=None, *, restored=None)` 扩展 `restored` 关键字并**只委托** `kg_project.resolve_clock`（不复制正则 / 校验逻辑）；时钟解析失败发生在 `out_dir.mkdir`（:363）之前（不留空 run 目录）。
   - 新增只读辅助（建议名 `clock_from_events(events_path)`，以 `design.md` 定稿为准）：仅凭 `events.jsonl` 返回规范时钟串；0 条 / >1 条 / 非规范 / 缺 `payload.clock` ⇒ `ConfigError`。
   - `environment` 显式传入且含 `clock` 时与解析时钟对账（不等 ⇒ `ConfigError`，`mkdir` 之前）。
   - `replay_recording(run_dir)` 校验：台账含 `run_clock` 时恰一条 + canonical + `run_id == run_dir.name` + 与 `run_finished.clock` 一致，违例 ⇒ `ConfigError`；无 `run_clock` 的旧 run 放行（legacy 兼容）。
   - 保留 `run_finished.clock`；`run_clock.payload.clock == run.json.environment.clock == run_finished.clock`。
2. **`examples/knowledge-e2e/run_live.py`**：仅确认既有调用（:78 `environment_fingerprint(cfg, clock=harness.resolve_clock())`）与新对账通过；**无新 CLI 参数**（`--clock` 是 design 域概念，不引入 knowledge）。
3. **`examples/knowledge-e2e/README.md`**：与新行为一致，并注明旧 run 边界（无 `run_clock`、仅有 `run_finished.clock`）。
4. **测试**（`compiler/tests/test_knowledge_example_harness.py` 为主）：AC-1..AC-6 的机器载体。
5. **文档交接（architect 显式交付项）**：`docs/architecture/knowledge-e2e-projections.md` §3.1 偏离登记改写/消除；`docs/adr/ADR-knowledge-001-deterministic-grounding.md` 已知限制时点注追加「剩余偏离已由 `knowledge-run-clock-wiring` 消除」（architect 提交；在此前不得声称偏离已消除）。

## Out of Scope

- **不改 `compiler/kernel/**`**（`EVENT_NAMES` 已含 `run_clock`；不复制内核 `_resolve_run_clock` 进 harness）。
- **不改 `workflow-transformer/knowledge/**`** 判定逻辑（`project.py::resolve_clock` 已支持 `restored` 关键字参数，直接用）。
- **不新增 CLI 参数 / resume 通道 / 新事件名 / 新 schema 字段**；`run_case` 不读既有台账（`out_dir.mkdir(exist_ok=False)`，新 run 无既有 `events.jsonl`）。
- **不重写旧 `examples/knowledge-e2e/{runs,evidence}/**`**（已入库证据，字节不变）。
- **不让时钟参与图重建 / 产物字节**（knowledge 产物无 `created_at`，时钟对图重放无计算作用；校验一致性即可）。
- **不改 design 域行为**；不改既有 ADR 决策正文（architect 只加时点注）。
- `docs/adr/**`、`docs/architecture/**` 的同步不在 builder 写集（architect 交接项，见 What Changes 5）。

## 固定输入（D 决策；metis 1 轮折入）

| # | 决策 |
|---|---|
| D1 | `run_clock` 行形状 = `Ledger.append` envelope：`{"run_id": "<run_id>", "event": "run_clock", "payload": {"clock": "<canonical>", "source": "injected"}}`；位置 = `events.jsonl` **首行**，全文件恰一条；`source` 现阶段恒 `"injected"`（无 resume 写入路径，字段保留为对齐 envelope；读侧接受字符串即可、不要求出现 `restored`） |
| D2 | 「从事件恢复」入口 = 只读辅助 `clock_from_events(events_path)`（建议名，`design.md` 定稿；0/多/非规范/缺 `payload.clock` ⇒ `ConfigError`）+ `harness.resolve_clock(clock=None, *, restored=None)` 委托 `kg_project.resolve_clock`；**`run_case` 不读既有台账、不引入 resume** |
| D3 | `run_finished.clock` **保留**；三载体同值：`run_clock.payload.clock == run.json.environment.clock == run_finished.clock`；显式 `environment` 含 `clock` 时须与解析值相等（不等 ⇒ `ConfigError`） |
| D4 | 错误类型映射：`run_case` 时钟解析失败沿 `ProjectionError`（`MISSING_CLOCK` / `INVALID_CLOCK`，发生在 `out_dir.mkdir` 之前）；台账校验失败（replay / 恢复辅助 / `environment` 对账）统一 `ConfigError`（与既有 replay 错误 :324/:331/:342 一致） |
| D5 | knowledge 域沿用 `kg_project.resolve_clock` 的**归一后比较**（显式 / env 等价非规范串可过）；与内核 `_resolve_run_clock`（`compiler/kernel/runner.py:64-92`）精确串比较的差异为**有意**（测试固化并写入 `design.md`）；`restored` 本身必须 canonical（不归一） |
| D6 | `replay_recording` 校验：有 `run_clock` ⇒ 恰一条 + canonical + `run_id == run_dir.name` + 与 `run_finished.clock` 一致，违例 ⇒ `ConfigError`；无 `run_clock`（旧 run）⇒ 放行（legacy），既有 `ReplayTests` 字节一致断言保持；时钟不参与图重建 |
| D7 | 不复制内核 `_resolve_run_clock`、不改 `compiler/kernel/**`、不改 `workflow-transformer/knowledge/project.py`、不新增 CLI 参数、不新增事件名/字段（只用既有 `run_clock`）、不重写旧 `runs/` / `evidence/` |
| D8 | 文档同步：builder 改 `examples/knowledge-e2e/README.md`；architect 同步 `docs/architecture/knowledge-e2e-projections.md` §3.1 + `ADR-knowledge-001` 已知限制时点注（显式交接项；change 归档后由 architect 提交并在 roadmap 记指针） |

## metis 结论（1 轮，2026-12-28）

> metis 输出为**材料**非判据；已折进本稿的要点（P0 4 条 → D1–D4；P1 4 条 → D5–D8 / AC 拆条；P2 验证命令 → AC-6；P3 防御句 → D7 / Out of Scope）。

- **隐藏意图**：完成标志是消除 §3.1 偏离登记（当前文档自相矛盾）；隐含验收期待 = 仅凭 `events.jsonl`（不并读 `run.json`）即可恢复时钟。
- **P0 已折**：行形状/位置/全路径（D1）；恢复入口与「`run_case` 不读既有台账」（D2）；`run_finished.clock` 保留 + 三载体一致（D3）；错误类型映射（D4）。
- **P1 已折**：与内核比较口径差异为有意（D5）；replay 校验 + 旧 run 边界（D6）；测试清单逐条落进 AC-1..AC-6；文档同步归属（D8 / AC-7）。
- **P3 已折**：不复制内核规则、不改 kernel / `knowledge/project.py`、不新增 CLI 参数、不重写旧证据（D7 / Out of Scope）。

## 验收标准

> **总则**：断言对象 = 事件行 JSON / 错误类型与 `code` / 返回值 / 文件字节 / diff 路径集；每条可复现（命令见 AC-6）。

- [ ] **AC-1 `run_clock` 写入（恰一条 + 首行 + 全路径）**：新 run 的 `events.jsonl` 首行为 `{"run_id": "<run_id>", "event": "run_clock", "payload": {"clock": "<canonical>", "source": "injected"}}`（键集合与顺序按 envelope）；全文件 `run_clock` 恰一条；`clock` 满足 `kg_project.is_canonical_clock`；**六类终止路径**（`ok` / `config_error` / `budget_exceeded` / `patch_invalid` / `validation_failure` / `backend_error`）均含该首行（至少测试覆盖 `ok` + `config_error` 早退 + `budget_exceeded`）。
- [ ] **AC-2 三载体一致 + `environment` 对账**：同一 run 的 `run_clock.payload.clock == run.json.environment.clock == run_finished.clock`（`run_finished.clock` 保留）；`run_case(..., environment={... "clock": X})` 中 `X != 解析时钟` ⇒ `ConfigError` 且不创建 run 目录；相等正常；`run_live.py` 既有调用路径通过。
- [ ] **AC-3 恢复入口**：只读辅助（建议 `clock_from_events(events_path)`）仅凭 `events.jsonl` 返回规范时钟串；0 条 / >1 条 / 非规范 / 缺 `payload.clock` ⇒ `ConfigError`；`harness.resolve_clock(clock=None, *, restored=None)` 委托 `kg_project.resolve_clock`（不复制规则）：restored 单独成功；restored + 显式 / env 归一后相等成功；不等 / 空串 ⇒ `ProjectionError(INVALID_CLOCK)`；无 restored 且无 env ⇒ `ProjectionError(MISSING_CLOCK)` 且发生在 `out_dir.mkdir` 之前（`RUNS_ROOT` 不新增目录）。
- [ ] **AC-4 口径差异固化**：显式 / env 为非规范但可归一的等价串（如 `2030-01-02T03:04:05+00:00`）配 restored 规范串 ⇒ 接受并返回 restored；restored 本身非规范（如 `+00:00`）⇒ 拒；该差异（knowledge 域归一后比较 vs 内核 `_resolve_run_clock` 精确串比较）为**有意**，测试固化并在 `design.md` 记录一句。
- [ ] **AC-5 `replay_recording` 校验 + 旧 run 边界**：含 `run_clock` 的台账经 `replay_recording(run_dir)` 校验恰一条 + canonical + `run_id == run_dir.name` + 与 `run_finished.clock` 一致，四个篡改反例（重复 / 非规范 / `run_id` 不符 / 与 `run_finished.clock` 不一致）各自 ⇒ `ConfigError`；无 `run_clock` 的旧 run 放行（legacy 兼容）且既有 `ReplayTests` 字节一致断言通过；旧 `examples/knowledge-e2e/{runs,evidence}/**` 字节不变（`git diff --name-only` 为空）；时钟不参与图重建。
- [ ] **AC-6 范围守卫与回归**：`compiler/kernel/**` 零 diff、`workflow-transformer/knowledge/project.py` 零 diff、`run_live.py --help` 选项集不变（无新 CLI 参数）、无新事件名；复现命令全绿：`python3 -m pytest compiler/tests --ignore=compiler/tests/live_e2e_test.py -q`、`python3 -m pytest workflow-transformer/design/tests workflow-transformer/knowledge/tests workflow-transformer/plan/tests workflow-transformer/exec/tests poc/unified-layer-stack/tests -q`、`sha256sum -c compiler/fixtures/SHA256SUMS`（仓库根）、`python3 -m pytest compiler/tests/test_doc_terminology.py -q`（若本轮触及 docs）。
- [ ] **AC-7 文档与交接**：builder 更新 `examples/knowledge-e2e/README.md`（新行为 + 旧 run 无 `run_clock` 边界）；architect 交接项已登记（§3.1 改写 + `ADR-knowledge-001` 已知限制时点注追加「剩余偏离已由 `knowledge-run-clock-wiring` 消除」），architect 提交后在 roadmap 记指针；architect 完成前不得声称偏离已消除。
- [ ] **AC-8 遗留清扫**：本 change 范围内无 TODO / 半截实现 / 注释掉的代码 / 临时调试日志 / 被 skip 的测试 / 未替换的 mock / 临时 fallback；范围外既存登记项只记录不清理。
