# live-e2e-runtime-guards

**ac_sharing**: full
**source_improvement**: live-e2e-runtime-guards
**siblings**: []

## Why

2026-12-19 的 live 运行记录与代码路径暴露了三类运行时缺口：

- **后端错误会被误分类**：`examples/knowledge-e2e/harness.py` 的 answerer 调用包在 `except Exception` 中；HTTP 失败、空响应、台账 `provider`/`model` 非法等 `LiveBackendError` 会落成 `patch_invalid`，把「模型输出格式问题」与「后端/环境问题」混为一谈。首次 live 失败的 3 次 `patch_invalid` 与真实的 JSON 解析失败混在同一分类里，排障时无法区分。
- **knowledge 没有全局调用预算**：design 有 `E2E_MAX_SESSIONS` / `--max-sessions` 与 `max_sessions` 截断；knowledge 只限制单题 `max_attempts`，没有全局 session 上限，也不记录 `max_sessions`。本次正常跑了 4 个 session（2+1+1）；一旦模型持续输出畸形，可能按题目数量 × 重试次数继续消耗调用。
- **run 目录复用有混写风险**：knowledge `run_case` 使用 `exist_ok=True`；同一 `run_id` 重跑可能混入旧 `raw/` 与旧事件，而 design 使用 `exist_ok=False` 拒绝覆盖。design 的默认命名 `<case>-<ts>-<pid>` 在同进程同秒仍会碰撞。
- **CLI 能力不一致**：design 有 `--timeout` / `--max-sessions`，knowledge 没有；未来新示例若照抄任一侧都会继续分叉。

这些缺口不改变模型/域判定本身，但会直接影响**成本控制、失败归因与运行可复现性**；拆成独立提案可与证据留存改进解耦，便于单独评审和回滚。

| 依据 | 取什么 |
|---|---|
| `ADR-design-001` | E2E runner / 角色执行 / 自检与重放边界；本改进只把既有失败处理口径在 knowledge 示例对齐 |
| `ADR-design-002` | session 计数口径（一次调用 = 一个 session，重试 = 新 session）与后端声明机制；预算上限按此口径计。⚠️ 示例层不实现瞬态重试（见范围/Out of Scope 的显式偏离口径） |
| `ADR-knowledge-001` | knowledge 为第二域，示例层复用同一确定性判定与失败分类口径 |
| `docs/architecture/design-e2e-stage-validation.md`、`docs/architecture/knowledge-e2e-stage-validation.md` §5 表 | 阶段失败/回退与失败分类的既有口径；`knowledge-e2e-stage-validation.md` §5 词表已含 `backend_error` / `budget_exceeded`，但触发行缺失（需同步，见 Impact） |
| `examples/live_common.py`（已落地的共享层，未提交基线） | 现有配置加载、`call_llm_api` 与失败异常 `LiveBackendError` 的基线 |

**不构成开工前置**：以上 ADR 均为既有决策，本改进**不修改**其 Decision / AC；无需 oracle/critic 架构审稿，验证以离线测试 + 既有 live 冒烟为准。

## What Changes

**In Scope**:

- **`examples/live_common.py`（共享运行时 helper）**：
   - 统一定义 `BudgetExceeded`（或复用并导出同一异常类，design 的本地异常改别名引用）与简单 `SessionBudget(max_sessions)`：`sessions` 计数 + `consume()`（**发起即计**；超限抛 `BudgetExceeded`，不发起调用）；
   - 上限来源：`E2E_MAX_SESSIONS`（缺省 9，与 design 现有默认一致）与 CLI `--max-sessions`；优先级 CLI > env > 默认；`max_sessions=0` 合法（首次调用前即超限），负数/非整数视为配置错误；
   - 新增 `new_run_id(case_id)`：UTC 时间戳 + pid + 短 uuid/counter（含 case_id），保证同进程同秒连续调用不碰撞；校验显式 `run_id`（拒绝 `/`、`..`、`\0`、绝对路径与空串）。
   - 保持 `call_llm_api` 对 `LiveBackendError` 的既有抛出语义（调用失败 / 空文本 / 台账 provider-model 非法）。
- **`examples/knowledge-e2e/harness.py`**：
   - `run_case` 对 answerer 异常分流：`LiveBackendError` ⇒ `classification="backend_error"`（`failure_items` 固定 `{code:"BACKEND_ERROR", target:"run", field:"llm-api", reason:...}`，与 design 对齐），并**立即终止整个 run、不再调用后续题目**；`patch_invalid` 仍只对应 JSON/patch 解析失败；
   - 接入 `SessionBudget`：每次 answerer 调用前先 `consume()`（成功/失败都计）；`run.json.model_calls` 记录 `sessions` 与 `max_sessions`；超限终止并落 `classification="budget_exceeded"`、`failure_items` 固定 `{code:"BUDGET_EXCEEDED", target:"run", field:"sessions", reason:...}`、保留已完成题的 graph/artifacts、`sessions == max_sessions`；
   - `run_case(run_id=None)` 时用共享 `new_run_id(...)` 生成；`run_case` 禁止静默复用已有 `run_dir`（`mkdir(exist_ok=False)` / 等价保护）；
   - **live 路径的 id 一致性**：`run_live.py` 在任何 `make_live_answerer(run_id_prefix=...)` 之前确定 run_id（显式 `--run-id` 或共享 `new_run_id`），同一值同时传给 answerer 前缀与 `run_case`；`--all` 时每个 case 有独立后缀/id，且共享同一生成规则。
- **`examples/design-e2e/harness.py` / `run_live.py`**：
   - 默认 run_id 改用共享 `new_run_id`（消除同进程同秒 pid 碰撞）；
   - session 计数改为与共享 `SessionBudget` 一致的「发起即计」口径（原「成功后 +1」按本项修正，测试断言失败调用也消耗预算）；异常类型改为共享 `BudgetExceeded`；
   - 显式 `--run-id` 非法/撞目录时的退出码与提示与 knowledge 对齐。
- **两个 `run_live.py` 的 CLI 对齐**：
   - knowledge 的 `run_live.py` 补齐 `--timeout`、`--max-sessions`（与 design 同名同义；`--run-id`/`--promote-evidence`/`--case`/`--all`/`--max-attempts` 保持兼容）；
   - 非法参数值（`--timeout <= 0`、`--max-sessions` 负数/非整数）、run_id 非法/目录已存在 ⇒ 配置/参数错误 exit 2；缺凭据仍 exit 2；`--list` 在读凭据之前返回 0；
   - 明确 `--backend` 不纳入 knowledge（保持 llm-api 显式单路径）；`--list + 缺凭据` 不得失败。
- **离线测试**：
   - `compiler/tests/test_live_common.py`：`SessionBudget` 计数/超限不调用、默认与显式上限/优先级、`new_run_id` 唯一性与非法 id 拒绝；
   - `compiler/tests/test_knowledge_example_harness.py`：四类 `LiveBackendError` 来源（异常 / `result.failed` / 空文本 / 台账 provider-model 非法）均 → `backend_error`（非 `patch_invalid`）；`patch_invalid` 不误伤；超预算时调用次数受限且 `sessions == max_sessions`；`max_sessions=0`、负数/非整数配置；重复 `run_id` 被拒且旧文件字节不变、answerer 未被调用；`--all` 每 case 预算重置；
   - 新增 `compiler/tests/test_design_example_harness.py`：design 现有预算/分类/run_id 行为回归（含「发起即计」修正确认）；
   - CLI 机判测试：子进程 `--help` 含 `--timeout`/`--max-sessions`；mock `load_llm_config` 验证 `--timeout` 透传；`--max-sessions` 传入 `run_case`；非法值/缺凭据 exit 2；`--list` 无凭据 exit 0。
- **文档同步**：
   - 两个示例 README 与 `--help` 文案补充选项与失败分类说明；
   - `docs/architecture/knowledge-e2e-stage-validation.md` §5 表补 `backend_error` / `budget_exceeded` 触发行（arch_paths 属 architect：登记为 architect 同步项或在验收记录写明 follow-up 归属）。

**Out of Scope**:

- 证据字段与 prompt/raw 落盘（环境指纹、时间戳、prompt_hash/raw_hash、raw 清单等）→ 见独立提案 `live-e2e-evidence-hardening`；
- `compiler/kernel/**` 任何改动（含 `llm-api` adapter 采集 `usage`/token）；
- `workflow-transformer/**` 与 `compiler/domains/**` 的判定逻辑、prompt 内容；
- 改变 `patch_invalid` / `validation_failure` / `phase_contract_missing` 等既有分类的判定语义（只补 `backend_error` 与预算终止）；
- 瞬态后端错误重试策略（示例层统一终止；若需按 ADR-design-002 §5 做瞬态分流，另案）；
- `design-e2e-vertical-slice` 拟建的 `compiler/live/` 套件；本提案只服务 `examples/`，共享 helper 设计为可被 `compiler/live/` 复用；
- CI 依赖真实 LLM 凭据；live 运行仍为显式动作。

## Capabilities

- **C1 失败可正确归因**：`backend_error` 与 `patch_invalid` / 契约/校验失败清晰分离，重试与排障方向可靠。
- **C2 成本可控**：session 预算跨示例统一可配置、可断言、超限即停。
- **C3 运行可复现**：run 目录不静默复用，默认 run_id 不碰撞，避免旧产物混写；CLI 选项跨示例一致。
- **C4 共享基础设施可复用**：后续新增示例直接获得预算/异常分类/run_id/CLI 约定，不再复制逻辑；helper 设计可供 `compiler/live/` 复用。

## Impact

- **触及文件**：`examples/live_common.py`、`examples/design-e2e/{harness.py,run_live.py,README.md}`、`examples/knowledge-e2e/{harness.py,run_live.py,README.md}`、`compiler/tests/test_live_common.py`、`compiler/tests/test_knowledge_example_harness.py`、`compiler/tests/test_design_example_harness.py`。
- **不改**：`compiler/kernel/**`、`compiler/domains/**`、`workflow-transformer/**` 的判定与实现；既有 ADR 决策内容与 Status；domain patch/prompt 语义。
- **兼容性**：knowledge 新增 `backend_error` 分类（新增值，不删除既有分类）；`run_id` 防覆盖会让「依赖旧行为覆盖同 run_id」的脚本显式失败，需改用新 run_id（属预期收紧）；design session 计数改为发起即计（行为修正，测试须确认）；`docs/architecture/knowledge-e2e-stage-validation.md` §5 表同步归 architect。
- **风险**：① `docs/architecture/...stage-validation.md` §5 表触发行未补会留下文档漂移 ⇒ 验收必须登记归属；② 预算默认值 9 需与 design 保持一致，避免两示例行为分叉；③ 「发起即计」若实现放错位置会漏算失败成本 ⇒ 测试要覆盖失败调用；④ 与 `design-e2e-vertical-slice` 并存时 helper 可复用，但该 change 需决定是否遵循同一预算/run_id 口径。
- **回滚**：回退共享预算/run_id helper 与两个 harness/CLI 的调用点即可恢复原行为；已生成的旧 run 目录不受影响。

## Acceptance

- [ ] **V1（backend_error 分类与终止）** 桩触发的 `LiveBackendError` 各来源（异常 / `result.failed` / 空文本 / 台账 provider-model 非法）均使 knowledge `classification == "backend_error"`、`failure_items` 含固定四键（`code="BACKEND_ERROR"`、`target="run"`、`field="llm-api"`、非空 `reason`）；不落 `patch_invalid`；终止后不再调用后续题目；CLI 退出码为 1（case 失败）；JSON/patch 解析失败仍为 `patch_invalid`；离线测试覆盖。
- [ ] **V2（session 预算）** 预算 scope = 每 `run_case`（`--all` 每 case 重置）；计数为「发起即计」（失败调用也计，design 与 knowledge 一致）；恰好等于上限允许、第 N+1 次不发请求；超限立即终止并落 `classification="budget_exceeded"`、固定 `failure_items`（`BUDGET_EXCEEDED` / `run` / `sessions`）、保留已完成图/产物、`model_calls.sessions == max_sessions` 且 `model_calls.max_sessions` 可见；`max_sessions=0` 合法（0 次调用即 budget_exceeded）；负数/非整数 env 归 `config_error` 且 0 次调用；CLI 优先于 env；离线测试断言 answerer 调用次数 ≤ 上限。
- [ ] **V3（run_id 防覆盖与命名）** 显式重复 `run_id` → 第二次运行被拒（抛出/报错），旧 `run.json`/`raw/`/`events.jsonl` 字节不变、answerer 未被调用、无新 ledger；`run_id` 含 `/`、`..`、`\0`、绝对路径或空串被拒（不得逃逸 `RUNS_ROOT`/`EVIDENCE_ROOT`）；同进程连续两次默认 `new_run_id` 不同（含同秒场景）；`--all` 多用例 id 互不碰撞且各自独立；无显式 id 时 live answerer 前缀与 `run_case` 使用的 run_id 一致；CLI 非法/冲突退出码 design/knowledge 一致（exit 2）；离线测试覆盖。
- [ ] **V4（CLI 对齐与机判）** knowledge `run_live.py` 支持 `--timeout` 与 `--max-sessions`（`--help` 可见；`--timeout` 透传 `load_llm_config(timeout=...)`；`--max-sessions` 传入 `run_case`）；非法值（`--timeout <= 0`、负数/非整数 `--max-sessions`）exit 2；缺凭据 exit 2（fail-not-skip）；`--list` 即使缺凭据也 exit 0；knowledge 保持无 `--backend`；design 现有 `--backend` 行为不变；测试用子进程/mock 覆盖。
- [ ] **V5（测试落点与基线）** 新增 `compiler/tests/test_design_example_harness.py` 与上述 CLI/预算/分类/run_id 测试；`compiler/tests` 全绿且用例数不低于合并后当前实际基线（含已提交的 `test_live_common.py` 等，不写死数字）；`workflow-transformer/knowledge/tests` 61、design 164、plan 21、exec 16 全绿；`sha256sum -c compiler/fixtures/SHA256SUMS` 全 OK；无新增 skip；live 不进入 CI 默认路径。
- [ ] **V6（既有语义不回归）** design 的 `budget_exceeded` / `patch_invalid` / `phase_contract_missing` / `validation_failure` 既有分类行为不变（计数口径按 V2 修正是显式变更，需测试确认）；knowledge 的 `config_error` / `internal_error` / `phase_contract_missing` 既有分类仍绿；改动不涉及 `compiler/kernel/**` 与 `workflow-transformer/**` 判定实现；示例层不做瞬态重试的偏离口径写入 README/提案（不修改 ADR 决策）。
- [ ] **V7（文档同步登记）** 两个示例 README 与 CLI `--help` 已更新；`docs/architecture/knowledge-e2e-stage-validation.md` §5 表补 `backend_error` / `budget_exceeded` 触发行的事项已明确登记归属（architect 同步或 follow-up 记录，不得静默缺省）。

