# 验收报告 · live-e2e-runtime-guards（第 2 轮 · 复验通过）

> **判据来源**：`openspec/changes/live-e2e-runtime-guards/proposal.md` § Acceptance（V1–V7）。
> **验收对象**：worktree `/workspace/main/knowledge-tranformer/.rddf/wt/live-e2e-runtime-guards`，分支 `openspec/live-e2e-runtime-guards`，**HEAD = `495b5ca89e060d68dc0e4b99e7a888c5901a6220`**（第 2 轮修复提交；基线 `f403fac`，第 1 轮 tip `af71fca`）。
> **分流判定**：走 `rdd-verifier` skill；`run_verification.sh` 已 stage context（7 条 AC）。
> **判定**：**通过（ac-pass）** —— 无阻塞项。
> **已用轮次**：**2 / 3**（第 1 轮 ac-fail：AC-1 partial / AC-3 fail → builder 提交 `495b5ca` → 本轮复验通过）。

---

## 1. 第 1 轮失败项闭合核对

| 第 1 轮失败项 | 闭合证据 |
|---|---|
| **AC-1（partial）** 四类 `LiveBackendError` 来源缺少离线测试 | `compiler/tests/test_live_common.py::CallLlmApiErrorSourceTests` 新增 4 项：异常 / `result.failed` / 空文本 / 台账 provider-model 非法均抛 `LiveBackendError`；`test_knowledge_example_harness.RuntimeGuardTests.test_backend_error_not_patch_invalid_and_terminates` 验证 knowledge 分类为 `backend_error`、固定四键、终止后续调用；临时 CLI 探针确认 `backend_error` 时 `run_live` 返回 1 |
| **AC-3（fail）** 空串 `run_id` 未被拒绝，design/knowledge 行为不一致 | `examples/knowledge-e2e/harness.py`、`examples/design-e2e/harness.py` 改为 `if run_id is None: new_run_id(...)` 后无条件 `validate_run_id(run_id)`（空串抛 `LiveConfigError`）；`examples/design-e2e/run_live.py` `--run-id` 默认 `None` 并用 `is not None` 校验，空串 exit 2 与 knowledge 对齐；新增 knowledge/design 的 `run_case` 空串拒绝测试与两侧 CLI 空串 exit 2 测试；临时探针确认 knowledge `run_case(run_id="")` 抛 `LiveConfigError` 且未创建目录、design CLI 返回 2 且未调用 config/run |

---

## 2. 逐条判定（AC-1 – AC-7）

| AC | 判定 | 证据摘要 |
|---|---|---|
| **AC-1（V1）** | ✅ **pass** | `harness.py` `except LiveBackendError` 先于 `except Exception`，返回 `backend_error` + 固定 `BACKEND_ERROR/run/llm-api` 四键并直接 `_finalize` 终止；`CallLlmApiErrorSourceTests` 4 项 ok；`RuntimeGuardTests` 与既有 Canary/StageContract 测试 ok；临时探针 CLI exit 1 |
| **AC-2（V2）** | ✅ **pass** | `SessionBudget` 发起即计/0 合法/负数抛错；`resolve_max_sessions` CLI > env > 9；knowledge `budget_exceeded` + `BUDGET_EXCEEDED/run/sessions` + `sessions/max_sessions` + 保留 `graph.json`；design 同一预算实现（失败调用计 1）；相关测试全 ok |
| **AC-3（V3）** | ✅ **pass** | 两个 `run_case` 仅 `run_id is None` 自动生成，显式空串/`/`/`..`/NUL/绝对路径走 `validate_run_id` 拒绝；重复显式 id 抛 `FileExistsError` 且旧文件字节不变/answerer 未调用；default id 唯一；design/knowledge CLI 空串均 exit 2；测试全 ok |
| **AC-4（V4）** | ✅ **pass** | knowledge CLI `--timeout`/`--max-sessions` 可用/透传/非法值 exit 2；缺凭据 exit 2；`--list` 无凭据 exit 0；knowledge 无 `--backend`；design 原 `--backend` 保留；`KnowledgeCliTests` 全 ok |
| **AC-5（V5）** | ✅ **pass** | 新增 `test_design_example_harness.py`；compiler **385 tests OK**（基线 359）；knowledge 61 / design 164 / plan 21 / exec 16 全 OK；`sha256sum -c compiler/fixtures/SHA256SUMS` 全 OK；无 skipped；live 无凭据依赖 |
| **AC-6（V6）** | ✅ **pass** | `git diff --name-only f403fac..495b5ca -- compiler/kernel workflow-transformer` 为 0；既有 design/knowledge 分类分支与测试保持；design 计数统一 `budget.consume()`；proposal Out of Scope 写明示例层不做瞬态重试 |
| **AC-7（V7）** | ✅ **pass** | 两示例 README 更新（选项/失败分类/exit codes/run_id/发起即计）；CLI `--help` 含新选项；`tasks.md` 登记 architect follow-up（`knowledge-e2e-stage-validation.md` §5 表补 `backend_error`/`budget_exceeded` 触发行） |

---

## 3. 执行证据

- `git rev-parse --verify --quiet openspec/live-e2e-runtime-guards`：`495b5ca89e060d68dc0e4b99e7a888c5901a6220`
- `compiler/tests`（worktree）：`Ran 385 tests in 62.737s — OK`
- `workflow-transformer/knowledge/tests`：61 OK；`design/tests`：164 OK；`plan/tests`：21 OK；`exec/tests`：16 OK
- `sha256sum -c compiler/fixtures/SHA256SUMS`：全 OK
- `rddf rdd-verify`：`aggregate exit 0 (states: ['passed'])`
- verdict cache：`.rddf/state/verifier/.ac-verdict-live-e2e-runtime-guards.json`（`verification_state=passed`, `codebase_commit=495b5ca...`, `failed_acs=[]`）
- loop state：`.rddf/state/verifier/live-e2e-runtime-guards.json`（`route=archive-ready`, `verification_state=passed`）

---

## 4. 遗留清扫复核

| 项 | 结果 |
|---|---|
| 新增范围 TODO / FIXME / 临时日志 / 注释代码 | 无（临时探针位于 `/tmp/opencode/verify_ac_probe.py`，不在仓库） |
| 被 skip 的测试 | 无（五套 unittest 输出无 skipped） |
| 未替换的 mock | 测试内 mock 仅离线断言；live 路径仍真实 `call_llm_api` |
| 文档遗留 | `knowledge-e2e-stage-validation.md` §5 表同步已登记 architect follow-up（tasks.md），本 change 不改 arch_paths 文档 |

---

## 5. 结论与下一步

**第 2 轮验收：通过（ac-pass）**，`route=archive-ready`。下一步切回 builder 执行 P3 归档（`phase3_archive.sh live-e2e-runtime-guards`）。
