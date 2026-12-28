---
name: knowledge-run-clock-wiring
priority: P1
phase: phase-1
category: core-impl
type: feature
状态: "✅ **已完成并归档**（2026-12-28 归档；impl `fc4220a` / verify `a6bdf48` / archive `4d4dbbc`） · 原记录：已立项，待实施（2026-12-28，planner）"
主题: design-e2e
依赖: ADR-design-003, ADR-design-004, ADR-knowledge-001
来源: docs/architecture/knowledge-e2e-projections.md §3.1 偏离登记（剩余修法 = knowledge 域接线）+ .rddf/reviews/ADR-compiler-002-knowledge-001-acceptance-review.md 遗留队列 ②
生成时间: 2026-12-28
roadmap_ref:
  project_id: design-e2e
  phase: phase-1
---

# knowledge-run-clock-wiring

**主题**: design-e2e

> **状态**：已立项（2026-12-28，planner）—— 改进提案 + `openspec/changes/knowledge-run-clock-wiring/proposal.md`（metis 1 轮 gap 分析已折入）；`design.md` / `tasks.md` 由 builder / P0 生成。
> **性质**：接线类小 change（不改决策方向）；`compiler/kernel/**` 已含 `run_clock`（`design-created-at-normalization`，2026-12-22），本 change 只补 knowledge 示例接线与恢复/校验。

## metis 结论（1 轮，2026-12-28）

> metis 输出为**材料**非判据；已折进本稿的要点（P0 4 条 → 固定输入 D1–D4；P1 4 条 → D5–D8 / AC 拆条；P2 验证命令 → AC-6；P3 防御句 → D7 / Out of Scope）。

- **隐藏意图**：完成标志是消除 `knowledge-e2e-projections.md` §3.1 的偏离登记（当前文档自相矛盾：§3.1 说未接线、`examples/knowledge-e2e/README.md:45` 已声称从 `run_clock` 恢复）；且要证明「仅凭 `events.jsonl` 可恢复时钟」，不是只往文件里塞一行事件。
- **P0 已折**：`run_clock` 行形状与位置写死（D1）；恢复/校验入口钉死且不引入 resume/新 CLI（D2）；`run_finished.clock` 保留 + 三载体一致（D3）；错误类型映射（D4）。
- **P1 已折**：knowledge 域与内核 `_resolve_run_clock` 的归一比较差异为有意并测试固化（D5）；`replay_recording` 校验 + 旧 run legacy 放行（D6）；测试清单逐条落进 AC-1..AC-6；文档同步归属 builder / architect 分工（D8 / AC-7）。
- **P3 已折**：不复制内核规则、不改 kernel / `knowledge/project.py`、不新增 CLI 参数、不重写旧 `runs/` / `evidence/`（D7 / Out of Scope）。

## 架构依据

| 依据 | 取什么 |
|---|---|
| `ADR-design-004`（`Accepted`，2026-12-22） | `run_clock` 契约（决策 7/D8：`Ledger.append` envelope、`payload.clock/source`、同 `run_id` 恰一条、非规范拒、与注入/env 冲突 fail-closed）；`resolve_clock` 归一 vs `is_canonical_clock` 严格校验拆责；`knowledge` 同规则（AC7） |
| `ADR-design-003` §4 / AC4 | 强制时钟（`PROJECT_CLOCK` / 显式注入）；无注入且无 `run_clock` ⇒ 失败；不回退挂钟 |
| `ADR-knowledge-001`（`Accepted`，2026-12-28） | AC1（内核零改动，本 change 不碰 kernel）；已知限制「偏离登记（内核接缝）」（本 change 消除其剩余部分） |
| `docs/architecture/knowledge-e2e-projections.md` §3.1 | 偏离登记与「剩余修法 = knowledge 域接线」；已注明内核 `EVENT_NAMES` 已含 `run_clock` |
| `docs/architecture/design-e2e-patch-protocol.md` §4 | `run_clock` 事件形状（`source: injected\|restored`）与 artifact 时钟不得从 `ts` 推导 |

## 范围

**In Scope**

1. **`examples/knowledge-e2e/harness.py`**
   - `run_case` 写恰一条 `run_clock` 事件：`events.jsonl` 首行，形状 `{"run_id": "<run_id>", "event": "run_clock", "payload": {"clock": "<canonical>", "source": "injected"}}`；所有终止路径均含该首行（`ok` / `config_error` / `budget_exceeded` / `patch_invalid` / `validation_failure` / `backend_error`）。
   - `harness.resolve_clock(clock=None, *, restored=None)` 委托 `workflow-transformer/knowledge/project.py::resolve_clock`（不复制规则）；时钟解析失败发生在 `out_dir.mkdir` 之前。
   - 新增只读辅助（建议名 `clock_from_events(events_path)`，以 `design.md` 定稿为准）：仅凭 `events.jsonl` 返回规范时钟串；0 条 / >1 条 / 非规范 / 缺 `payload.clock` ⇒ `ConfigError`。
   - `environment` 显式传含 `clock` 时与解析时钟对账（不等 ⇒ `ConfigError`）。
   - `replay_recording(run_dir)` 校验：含 `run_clock` 时恰一条 + canonical + `run_id == run_dir.name` + 与 `run_finished.clock` 一致，违例 `ConfigError`；无 `run_clock` 的旧 run 放行（legacy 兼容）。
   - 保留 `run_finished.clock`，与 `run_clock.payload.clock` / `run.json.environment.clock` 三处一致。
2. **`examples/knowledge-e2e/run_live.py`**：仅确认既有调用与对账通过；无新 CLI 参数（功能改动不是目标）。
3. **`examples/knowledge-e2e/README.md`**：与新行为一致，并注明旧 run 边界（无 `run_clock`、仅有 `run_finished.clock`）。
4. **测试**（`compiler/tests/test_knowledge_example_harness.py` 为主）：AC-1..AC-6 的机器载体。
5. **文档交接（architect 显式交付项，不是 builder 写集）**：`docs/architecture/knowledge-e2e-projections.md` §3.1 偏离登记改写/消除；`docs/adr/ADR-knowledge-001-deterministic-grounding.md` 已知限制时点注追加「剩余偏离已由 `knowledge-run-clock-wiring` 消除」。本 change 登记该指针，不越权改写。

**Out of Scope**

- `compiler/kernel/**` 任何改动（`EVENT_NAMES` 已含 `run_clock`；不复制 `_resolve_run_clock` 进 harness）。
- `workflow-transformer/knowledge/**` 判定逻辑 (`project.py::resolve_clock` 已有 `restored` 关键字参数，无需改）。
- 新增 CLI 参数（`--clock` 是 design 域概念，不引入 knowledge）、resume 通道 / 新事件名 / 新 schema 字段。
- 重写旧 `examples/knowledge-e2e/{runs,evidence}/**`（已入库证据，字节不变）。
- 让时钟参与图重建 / 产物字节（knowledge 产物无 `created_at`，时钟对图重放无计算作用）。
- design 域行为。

## Why

`knowledge-e2e-projections.md` §3.1 显式登记了 knowledge 域的时钟载体偏离：`examples/knowledge-e2e/harness.py` 只把时钟写进 `run.json.environment.clock` 与 `events.jsonl` 末行 `run_finished.clock`，不写 `run_clock` 台账事件；代价是「仅凭 `events.jsonl` 重放不足以恢复时钟，须并读 `run.json`」。内核 `EVENT_NAMES` 自 `design-created-at-normalization`（2026-12-22）已含 `run_clock`，剩余缺口只是示例未接线；同时 `examples/knowledge-e2e/README.md:45` 已写明「从 `run_clock` 恢复」，与 §3.1 现状自相矛盾。不修则：偏离登记长期挂账、文档互相矛盾、`ADR-knowledge-001` AC1 的「已登记偏离」只剩这一处尾巴。

## What Changes

1. **写入**：`run_case` 在 `events.jsonl` 首行写恰一条 `run_clock`（`Ledger.append` envelope 形状，`source: "injected"`），所有终止路径统一由 `_finalize` 前置或在 `events` 初始化处保证；保留 `run_finished.clock` 并保证与 `run.json.environment.clock` 同值。
2. **恢复/校验**：新增只读辅助从 `events.jsonl` 恢复规范时钟串（`ConfigError` fail-closed）；`harness.resolve_clock` 扩展 `restored` 关键字并委托 `kg_project.resolve_clock`（冲突/非规范/缺失口径与 `ADR-design-004` 对齐）；`replay_recording` 对新 run 做台账时钟校验、旧 run（无 `run_clock`）放行；`environment.clock` 显式传入时对账。
3. **文档**：`examples/knowledge-e2e/README.md` 同步新行为 + 旧 run 边界；architect 同步 §3.1 与 ADR 时点注（登记为交接项）。
4. **测试**：写入/早退路径、三载体一致、恢复四态（单独/相等/冲突/缺失）、归一差异固化、replay 违例四反例、旧 run 兼容、旧证据字节不变、范围守卫（kernel / `knowledge/project.py` 零 diff、无新 CLI 选项）。

## Acceptance

> **总则**：断言对象 = 事件行 JSON / 错误类型与 `code` / 返回值 / 文件字节 / diff 路径集；每条可复现（命令见 AC-6）。

- [ ] **AC-1 `run_clock` 写入（恰一条 + 首行 + 全路径）**：新 run 的 `events.jsonl` 首行为 `{"run_id": "<run_id>", "event": "run_clock", "payload": {"clock": "<canonical>", "source": "injected"}}`（键集合与顺序按 envelope）；全文件 `run_clock` 恰一条；`clock` 满足 `kg_project.is_canonical_clock`；**六类终止路径**（`ok` / `config_error` / `budget_exceeded` / `patch_invalid` / `validation_failure` / `backend_error`）均含该首行（至少测试覆盖 `ok` + `config_error` 早退 + `budget_exceeded`）。
- [ ] **AC-2 三载体一致 + `environment` 对账**：同一 run 的 `run_clock.payload.clock == run.json.environment.clock == run_finished.clock`（`run_finished.clock` 保留）；`run_case(..., environment={... "clock": X})` 中 `X != 解析时钟` ⇒ `ConfigError` 且不创建 run 目录；相等正常；`run_live.py` 既有调用路径通过。
- [ ] **AC-3 恢复入口**：只读辅助（建议 `clock_from_events(events_path)`）仅凭 `events.jsonl` 返回规范时钟串；0 条 / >1 条 / 非规范 / 缺 `payload.clock` ⇒ `ConfigError`；`harness.resolve_clock(clock=None, *, restored=None)` 委托 `kg_project.resolve_clock`（不复制规则）：restored 单独成功；restored + 显式/env 归一后相等成功；不等 / 空串 ⇒ `ProjectionError(INVALID_CLOCK)`；无 restored 且无 env ⇒ `ProjectionError(MISSING_CLOCK)` 且发生在 `out_dir.mkdir` 之前（`RUNS_ROOT` 不新增目录）。
- [ ] **AC-4 口径差异固化**：显式/env 为非规范但可归一的等价串（如 `2030-01-02T03:04:05+00:00`）配 restored 规范串 ⇒ 接受并返回 restored；restored 本身非规范（如 `+00:00`）⇒ 拒；该差异（knowledge 域归一后比较 vs 内核 `_resolve_run_clock` 精确串比较）为**有意**，测试固化并在 `design.md` 记录一句。
- [ ] **AC-5 `replay_recording` 校验 + 旧 run 边界**：含 `run_clock` 的台账经 `replay_recording(run_dir)` 校验恰一条 + canonical + `run_id == run_dir.name` + 与 `run_finished.clock` 一致，四个篡改反例（重复 / 非规范 / `run_id` 不符 / 与 `run_finished.clock` 不一致）各自 ⇒ `ConfigError`；无 `run_clock` 的旧 run 放行（legacy 兼容）且既有 `ReplayTests` 字节一致断言通过；旧 `examples/knowledge-e2e/{runs,evidence}/**` 字节不变（`git diff --name-only` 为空）；时钟不参与图重建。
- [ ] **AC-6 范围守卫与回归**：`compiler/kernel/**` 零 diff、`workflow-transformer/knowledge/project.py` 零 diff、`run_live.py --help` 选项集不变（无新 CLI 参数）、无新事件名；复现命令全绿：`python3 -m pytest compiler/tests --ignore=compiler/tests/live_e2e_test.py -q`、`python3 -m pytest workflow-transformer/design/tests workflow-transformer/knowledge/tests workflow-transformer/plan/tests workflow-transformer/exec/tests poc/unified-layer-stack/tests -q`、`sha256sum -c compiler/fixtures/SHA256SUMS`（仓库根）、`python3 -m pytest compiler/tests/test_doc_terminology.py -q`（若本轮触及 docs）。
- [ ] **AC-7 文档与交接**：builder 更新 `examples/knowledge-e2e/README.md`（新行为 + 旧 run 无 `run_clock` 边界）；architect 交接项已登记（`§3.1` 改写 + `ADR-knowledge-001` 已知限制时点注追加「剩余偏离已由 `knowledge-run-clock-wiring` 消除」），architect 提交后在 roadmap 记指针；architect 完成前不得声称偏离已消除。
- [ ] **AC-8 遗留清扫**：本 change 范围内无 TODO / 半截实现 / 注释掉的代码 / 临时调试日志 / 被 skip 的测试 / 未替换的 mock / 临时 fallback；范围外既存登记项只记录不清理。

## Capabilities

- **C1 时钟载体对齐**：knowledge run 的时钟有独立台账事件载体（`run_clock`），与 design 域同形。
- **C2 仅凭台账可恢复**：第三方只读 `events.jsonl` 即可恢复规范时钟串并做冲突 fail-closed 判定，不再依赖 `run.json`。
- **C3 向后兼容**：旧 run / evidence 不重写、仍可重放；`run_finished.clock` 与 `run.json.environment.clock` 保留。

## Impact

- **触及文件**：`examples/knowledge-e2e/harness.py`、`examples/knowledge-e2e/README.md`、`compiler/tests/test_knowledge_example_harness.py`；`examples/knowledge-e2e/run_live.py` 仅确认对账（预期零功能改动）。
- **不改**：`compiler/kernel/**`、`workflow-transformer/knowledge/**`、design 域、旧 `runs/` / `evidence/`、CLI 参数、事件名集合。
- **交接（architect）**：`docs/architecture/knowledge-e2e-projections.md` §3.1、`docs/adr/ADR-knowledge-001-deterministic-grounding.md` 已知限制时点注。
- **风险**：① 六类终止路径若有一类漏写 `run_clock` 首行 ⇒ AC-1 要求覆盖早退路径并集中写入点；② 旧 run 兼容误写成「全部要求 run_clock」会破既有 `ReplayTests` ⇒ AC-5 明确 legacy 放行判据；③ `environment` 显式时钟对账若遗漏会回到静默不一致 ⇒ AC-2 编号断言。
- **回滚**：回退 harness 与测试改动即可；旧产物未受影响。
