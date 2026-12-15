# design-e2e-runtime-p2 · design

> 配套提案：`proposal.md`（AC-P2-1…AC-P2-8）。

## 1. 宿主会话 API 的真实形态（实测，2026-12-15）

`opencode api` 的 path 前缀是 **`/api`**（`GET /openapi.json` 可查）：

| 用途 | 端点 | 说明 |
|---|---|---|
| 开新会话（P-1） | `POST /api/session` | 旧实现写 `/session` ⇒ 返回 SPA HTML ⇒ 必挂 |
| 发送上下文 | `POST /api/session/{id}/prompt`，body `{"text": "…"}` | 返回即排队，不等完成 |
| 等会话空闲 | `POST /api/experimental/session/{id}/wait` | **204 No Content**（无 stdout ⇒ 不能用 JSON 解析；只判 rc） |
| 读回回复 | `GET /api/session/{id}/message --param order=desc --param limit=1` | `data[0]`（assistant）的 `content[]` 中 `type=text` 的 `text` |
| P-4 注入观测 | `GET /api/experimental/session/{id}/instructions/entries` | `{"data": [...]}` |
| P-6 并发事实 | `GET /api/session/active` | `{"data": {sid: {...}}}` ⇒ 活跃会话数 |

`collect_patch()` 的「独立通道」= **会话最后一条 assistant 消息的 `text` 片段**（不是共享工作区 / 文件工具）。空回复 ⇒ 抛 `BackendUnavailable`（不得以空串冒充成功）。

## 2. `capability_probe.result` 三态

- `probe.py` 的结果记录加 `state` 字段：`_ok` → `state="pass"`；`_fail` → `state="fail"`；`_undecidable` → `state="undecidable"`（`ok` 保持 False）。
- `runner.probe_result(probes)` 聚合：有致命失败且其中任一是 `fail` ⇒ `"fail"`；致命失败全是 `undecidable` ⇒ `"undecidable"`；无致命失败 ⇒ `"pass"`。
- 旧载体（P-2 的 `restrict_tools/call_tool`）**不改**（属下一批，ADR-002 §4.4 新载体重做）；它当前对「宿主无工具调用 API」产出 `undecidable`（其余 `pass`/`fail`）。
- **A 后端专属**（ADR-002 AC-B6：B 后端无能力探测）：`Backend.capability_probe_applicable`（B = False）⇒ `probe_capabilities` 返回 `{}`、`fatal_failures({}) == []`；B 侧对偶义务 = 记录调用形态（`payload.detail = {"call-shape": backend.probe_capabilities()}`）。

## 2.1 返工轮（critic 第 1 轮 BLOCKER 闭合，2026-12-15）

- **BLOCKER-1**：B 后端不套 A 的致命探测集（`capability_probe_applicable`）+ `resolve_backend(backend_id, **kwargs)` 透传后端构造器参数（`llm-api` 的 `endpoint`/`provider`/`model`；不接受这些参数的后端 ⇒ `ValueError`）；CLI 增 `--endpoint` / `--provider` / `--model`，经 `RunOptions.backend_kwargs` 传入（降级到 `llm-api` 时同样透传）。
- **BLOCKER-2**：`run()` 在 `observe_provider_model()` 之后**调用 `session.collect_patch()`**，**之后**才落 `model_called`（payload 补 `raw_output_hash`）；返回值增 `patch`。`collect_patch` 抛错（如 B 无 endpoint）⇒ CLI 捕获 `KernelError` ⇒ 退出码 **1**（不落 `model_called`）。

## 3. P-4 / P-6 的真实观测接口

`BackendSession.context_injection() -> dict`（`{"sources": [...]}`）与
`Backend.concurrency_fact() -> dict`（`{"active_sessions": N}`）加在基类（默认 `NotImplementedError`）：

- 观测不到 / 抛错 ⇒ `_fail("… not observable: …")`（**非致命**：P-4/P-6 不在 `FATAL_PROBES`，`fatal_failures` 只查致命项）；
- 观测到 ⇒ `ok=True` + detail 带观测事实（不再是常量 `_ok(...)`）；
- HostSession 实现走真实端点；LlmApi 无宿主注入 ⇒ `{"sources": []}`；无会话并发概念 ⇒ `NotImplementedError`（如实记录不可观测）。

## 4. `patch_applied`

`ledger.EVENT_NAMES` 缺协议 §4 的 `patch_applied` ⇒ `append("patch_applied", ...)` 抛 `ValueError`。
新增 `EVENT_PATCH_APPLIED` + `Ledger.record_patch_applied(graph_hash_before, graph_hash_after, ops)`，
payload 形状与 `reconstruct._row_body` / `_apply_event` 兼容（`payload.ops`）。

## 5. runner CLI

`python3 -m kernel.runner --ledger <path> [--run-id <id>] [--backend host-session|llm-api] [--fragments <json array>] [--endpoint <url> --provider <p> --model <m>]`

- 非法 `--backend` ⇒ `resolve_backend` 抛 `ValueError` ⇒ 退出码 **2**（stderr 带合法值——`resolve_backend` 的报错已列）；
- run 失败（probe 不过且显式声明）⇒ 退出码 **1**；
- `KernelError`（如 `collect_patch` 抛 `BackendUnavailable`）⇒ 退出码 **1**；
- 正常 ⇒ 退出码 **0**，stdout 打一行 JSON（`backend` / `backend_source` / `degraded` / `failed`）。
