# design-e2e-runtime-p2 · 验收报告

> **执行者**：verifier 角色（**本地验收路径**，1–5 步）。
> **判据来源**：`openspec/changes/design-e2e-runtime-p2/proposal.md` 的 `## 验收标准` 段（AC-P2-1 … AC-P2-8，共 8 条）。
> **实施提交**：`0d84a4c`（14 files changed, 579 insertions(+), 23 deletions(-)）。
> **架构审稿**：critic 第 1 轮（`review_profile: build`）—— 见 §四。
> ⚠️ **未走 `rdd-verifier` skill**：分流条件不满足 —— `rddf rdd-verify --dry-run` ⇒ `No eligible changes to verify (empty queue)`；本仓无 `.rddf/state/iteration.json`（从未走 rdd-builder 记账）⇒ 按「verifier 产出契约」走**本地验收 1–5 步**；判据来源取 proposal 的 `## 验收标准` 段。
> ⚠️ **额外门（`iteration.json` 的 `tasks_done == tasks_total > 0`）在本仓不适用**：本仓无 `iteration.json` ⇒ 等价载体 = `openspec/changes/design-e2e-runtime-p2/tasks.md` 的 checkbox（Task 1–8 全部勾选）。

---

## 一、结论

| 判定 | 条数 | 说明 |
|---|---|---|
| AC **pass** | **8** | AC-P2-1 … AC-P2-8（逐条见 §二） |
| **critic BLOCKER**（第 1 轮） | 2 | B-1 / B-2（见 §四）⇒ 已返工闭合 |
| 不可判定 | 0 | — |

**第 1 轮（2026-12-15）**：AC 8/8 pass，但 critic（`build` 档）判 **REJECT / mergeable: no**（2 BLOCKER）⇒ **不通过**，路由回 builder 返工（见 §三）。
**第 2 轮（返工后复核，2026-12-15）**：builder 返工提交 `f63e473` → critic 第 2 轮复审 **APPROVE / mergeable: yes / 无 BLOCKER** ⇒ **整体：通过**（见 §八）。

---

## 二、逐条判定 + 证据

### AC-P2-1 `start_session` path = `/api/session` —— pass

- 证据（代码）：`compiler/kernel/backends/host_session/adapter.py:142` ⇒ `"api", "post", "/api/session", "--data", …`；全文无裸 `"/session"` 调用（`grep` 无命中）。
- 证据（判据）：`test_kernel_backends.HostSessionAdapterTest.test_start_session_uses_api_prefix ... ok`（断言 `"/api/session" in calls[0]` 且 `"/session" not in calls[0]`）；`test_start_session_rejects_non_json_response ... ok`（非 JSON ⇒ `BackendUnavailable`）。
- 证据（真实宿主）：2026-12-15 实测 `HostSessionBackend().start_session()` ⇒ 取得 `session_id=ses_d867a0d77ffeojJAafiDtkZWtx`（随后已 `opencode api delete` 清理，rc=0）；同时实测响应形状 = `{"data": {"id": …}}` ⇒ 已修解析（不是 `info`/顶层 `id`）。

### AC-P2-2 `HostSession.collect_patch()` 走 prompt → wait → message —— pass

- 证据（代码）：`host_session/adapter.py:63-87`（`_check_proc(prompt)` → `_check_proc(wait)` → `_json_from_proc(message, order=desc, limit=1)` → 取 `type=text` 片段拼接）。
- 证据（判据）：`test_collect_patch_walks_prompt_wait_message_and_reads_text ... ok`（断言调用序列 `/prompt` → `/wait` → `/message` 且返回 `{patch-json}`，reasoning 片段被排除）；`test_collect_patch_raises_when_no_assistant_text ... ok`（无 assistant 文本 ⇒ `BackendUnavailable`，不以空串冒充成功）。
- ⚠️ 真实宿主上的 `collect_patch` **未跑**（会触发真实模型调用 ⇒ 未擅自执行）；以 fake runner 的调用序列表述判据。

### AC-P2-3 `LlmApiSession.collect_patch()` 真实调用 opener —— pass

- 证据（代码）：`llm_api/adapter.py:32-60`（缺 endpoint ⇒ `BackendUnavailable`；POST `_endpoint`，body `{"model", "messages": [{"role":"user","content": <fragments>}]}`；解析 `choices[0].message.content` / `text` / `content`；无文本 ⇒ `BackendUnavailable`）。
- 证据（判据）：`test_collect_patch_posts_fragments_and_returns_text ... ok`（fake opener 断言 URL 与 body 含 fragments）；`test_collect_patch_requires_endpoint ... ok`；`test_collect_patch_raises_on_empty_content ... ok`。

### AC-P2-4 P-4 / P-6 流经 adapter 方法（非常量 `_ok`）—— pass

- 证据（代码）：`kernel/probe.py:89-114`（`session.context_injection()` / `backend.concurrency_fact()`；异常 ⇒ `_fail(...)` 带 detail）；`backends/base.py:49`、`:71`（新抽象方法，默认 `NotImplementedError`）；`host_session/adapter.py:89-109`（`instructions/entries` / `session/active`）；`llm_api/adapter.py`（`context_injection` 返回 `{"sources": []}`；`concurrency_fact` 抛 `NotImplementedError`）。
- 证据（判据）：`test_p4_observes_context_injection_not_constant ... ok`、`test_p4_flags_design_artifact_injection ... ok`、`test_p6_observes_concurrency_fact_not_constant ... ok`、`test_non_fatal_probe_failures_are_not_fatal ... ok`（`FATAL_PROBES` 仍 = `("P-1","P-2","P-5")`）。
- 证据（非恒真）：`FakeBackend`（无观测方法）下 P-4 / P-6 的 `ok=False` 且 detail 非空 ⇒ 观测不到不会被当成通过。
- 证据（真实宿主）：`context_injection()` ⇒ `{'sources': []}`；`concurrency_fact()` ⇒ `{'active_sessions': 5}`。

### AC-P2-5 `patch_applied` 可写台账 + reconstruct 兼容 —— pass

- 证据（代码）：`kernel/ledger.py:23` `EVENT_PATCH_APPLIED = "patch_applied"`；`:32` 进 `EVENT_NAMES`；`:75-84` `record_patch_applied` 写 `{graph_hash_before, graph_hash_after, ops}`（payload 包装）。
- 证据（判据）：`test_patch_applied_event_is_recorded ... ok`（断言事件名 + payload 三字段）。
- 证据（兼容性）：`workflow-transformer/design/reconstruct.py` 的 `_row_body` 优先取 `payload`（`payload.ops` 被 `_apply_event` 消费）⇒ 与既有台账形状一致；`design/tests/test_reconstruct.py` 仍 111 OK。

### AC-P2-6 `runner.main(argv)` CLI —— pass

- 证据（代码）：`kernel/runner.py` `main(argv)` + `__main__`；参数 `--ledger`（required）/ `--run-id` / `--backend` / `--fragments`（JSON 数组）；非法 `--backend` ⇒ `resolve_backend` 抛 `ValueError` ⇒ **2**（stderr 带合法值）；`failed` ⇒ **1**；正常 ⇒ **0** + stdout 一行 JSON。
- 证据（判据）：`test_cli_main_runs_and_writes_ledger ... ok`（rc=0，台账首事件 = `capability_probe`，`run_id=run-cli`）；`test_cli_main_rejects_illegal_backend ... ok`（rc=2，stderr 含 `host-session`）；`test_cli_main_returns_1_when_failed ... ok`。

### AC-P2-7 `capability_probe.result` 三态聚合 —— pass

- 证据（代码）：`kernel/runner.py:28-42` `probe_result(probes)`（无致命 ⇒ `pass`；致命里有 `fail` ⇒ `fail`；致命全 `undecidable` ⇒ `undecidable`）；`:67` 与 `:78` 两处 `payload={"result": probe_result(probes), …}`；`probe.py` 的 `_ok`/`_fail`/`_undecidable` 带 `state`。
- 证据（判据）：`test_probe_result_aggregates_three_states ... ok`（4 种组合，含 fail 优先于 undecidable）；`test_undecidable_probe_is_recorded_as_undecidable ... ok`（旧载体「宿主无工具调用 API」⇒ P-2 `state=undecidable` ⇒ `capability_probe.payload.result == "undecidable"` 且 run failed）；`test_states_are_recorded ... ok`。
- 证据（回归）：既有 `test_probe_failure_is_recorded_before_start` 仍 `fail`（P-1 抛异常 ⇒ `_fail`）。

### AC-P2-8 既有守卫不回退 —— pass

| 测试集 | 结果 | 基线（实施前） |
|---|---|---|
| `compiler/tests` | **159 OK** | 141（+18：backends 7 / probe 5 / runner 5 / ledger 1） |
| `workflow-transformer/design/tests` | **111 OK** | 111 |
| `workflow-transformer/plan/tests` | **21 OK** | 21 |
| `workflow-transformer/exec/tests` | **16 OK** | 16 |
| `sha256sum -c compiler/fixtures/SHA256SUMS` | **6/6 OK** | 6/6 |

- 证据：于 `0d84a4c`（HEAD）上逐条重跑；`git status --short` 为空（工作树干净）。
- 证据（改动范围）：`git show --stat 0d84a4c` ⇒ 仅 `compiler/kernel/**` 6 文件 + `compiler/tests/**` 4 文件 + `openspec/changes/design-e2e-runtime-p2/**` 4 文件 ⇒ 未触域实现 / 夹具 / schema / ADR。

---

## 三、失败项与路由建议

**失败分类：`implementation_gap`**（实现与已签批 ADR-002 AC-B6 / §5 的契约不一致 / 台账事实与协议 §4 不一致；**不是** `proposal_drift`）。

| # | 失败项 | 证据 | 路由 |
|---|---|---|---|
| **B-1** | `--backend llm-api` **结构性不可用**：`run()` 对任何后端都跑 P-1…P-6 的致命集（`runner.py:59-74`、`probe.py:13`），而 B 侧 `call_tool` 恒返回 `{"refused": False, "reason": "llm-api-has-no-tool-channel"}` ⇒ 命中 `_NO_CAPABILITY_MARKERS` ⇒ P-2 `undecidable` ⇒ `ok=False` ⇒ 致命 ⇒ **CLI 恒 exit 1**。与 ADR-002 AC-B6「**A 后端专属**；B 后端无能力探测 ⇒ 对偶义务 = 记录调用形态」+ B 适配器自述「P-1/P-2/P-4/P-5 在 B 侧不适用」双冲突。第二重：`resolve_backend()` 无参构造 ⇒ B 的 `endpoint=""` ⇒ `collect_patch` 必抛「未配置 endpoint」⇒ CLI 无 endpoint/model 注入口。 | critic §1 BLOCKER-1；`compiler/kernel/runner.py:59-74`；`compiler/kernel/probe.py:13,19`；`compiler/kernel/backends/llm_api/adapter.py:3-5,35,78-80`；`compiler/kernel/backends/registry.py:31` | **回 builder**（第 1 轮返工）：B 侧不套 A 的致命探测集（或按后端分域）；CLI 补 endpoint/model 注入通路 |
| **B-2** | 台账记入**一次未发生**的模型调用；`collect_patch` **无调用方** ⇒ G2 在运行链路上未闭合：`run()` 只做 `start_session → feed → observe_provider_model` 后直接 `append(EVENT_MODEL_CALLED)`（`runner.py:83-90`）—— 全程不调用 `collect_patch`。⇒ 落盘的是 `model_called{backend:llm-api, session_id:"api-XXXX", provider:unknown, model:unknown}`。违反 patch 协议 §4「台账 = 重放与审计的唯一凭据」+ ADR-002 §5/AC-B8「记录真实 provider/model 后才允许声称异构」。proposal 的 `Out of Scope` 登记了 `apply_patch`/`RolePatchEnvelope`，却**未**登记「本批不接线 `collect_patch`」。 | critic §1 BLOCKER-2；`compiler/kernel/runner.py:83-90`；`docs/architecture/design-e2e-patch-protocol.md:70-72,114` | **回 builder**（第 1 轮返工）：要么在真实调用（`collect_patch`）之后才落 `model_called`，要么本批不落并把「接线 `collect_patch`」登记进 `Out of Scope` |

- **已用轮次**：verifier 本地验收 **1 轮**；critic **1 轮**（本 change 预算 2 轮 ⇒ 剩 **1 轮**，**只验 BLOCKER 闭合**）。
- **路由**：回 **builder** 返工（用户口令 `scripts/role-switch.sh builder --by user --session "$OPENCODE_SESSION_ID"`）。返工后须**复审**（critic 第 2 轮，只交上轮 BLOCKER 闭合证据 + 本轮 diff；写 `## review_profile` 继承第 1 轮：build）。
- **后续**：已按此路由返工 ⇒ 见 §八（第 2 轮复核，通过）。

---

## 四、critic 第 1 轮 finding 的逐条处置

**判定行原文**：`profile: build` / `# 审查结论：REJECT` / `mergeable: no` / `scope_exceeded: false`

### 4.1 BLOCKER（2 条，见 §三 —— 阻塞，回 builder 返工）

| # | 摘要 |
|---|---|
| **BLOCKER-1** | B 后端被套用 A 的致命探测集 ⇒ `--backend llm-api` 恒 exit 1（与 AC-B6 冲突）；且无 endpoint/model 注入口 |
| **BLOCKER-2** | `run()` 不调 `collect_patch` 却落 `model_called`（记入未发生的调用）⇒ 台账失真 + G2 链路未闭合 |

**处置**：**未处置（阻塞）** —— 由 builder 在返工轮修（本轮 verifier 只判，不改实现）；返工后交 critic 第 2 轮复审（预算剩 1 轮，只验 BLOCKER 闭合）。

### 4.2 SHOULD_FIX（7 条，记录放行，交下一批 / 部分移交 architect）

| # | 摘要 | 归属 |
|---|---|---|
| SF-1 | `ok` / `state` 双口径（`fatal_failures` 读 `ok`、`probe_result` 读 `state`）；协议 §4 的**逐项** `capability_probe{probe, result}` 形状未落（实现落的是聚合事件、三态藏在 `detail`）⇒ §4.6「`undecidable` 单列统计」无法从台账字段直接统计 | 下一批（builder） |
| SF-2 | P-4 的判定条件**不可达** —— `contains_design_artifact` 无生产适配器产出（只有测试 fake）；`sources` 只记 key 不记内容 ⇒ ADR-002 §4 P-4「注入内容不含设计产物」永远无法被判定；真实宿主 `instructions/entries` → `{"data": []}` 而宿主确注入 `AGENTS.md` ⇒ 有「谎报无注入」风险 | 下一批（builder） |
| SF-3 | `design.md:24`「旧载体…当前只会产出 `pass`/`fail`」与本批实现矛盾（旧载体 P-2 已产 `undecidable`） | 下一批（builder 顺手改） |
| SF-4 | 「独立 stdout 通道」载体替换未登记（协议 §5 / ADR-002 §3③ / compiler README 仍写 stdout 通道；本批 A 后端改为「最后一条 assistant 消息 text」）⇒ 偏离须登记 | **移交 architect**（budget 偏离登记，builder 不得自改冻结术语） |
| SF-5 | 「观测不到」记 `fail` 而非 `undecidable`（基类契约写「如实记不可观测」）；`llm_api.adapter` 的 `context_injection` 返回 `{"sources": []}` 是硬编码 | 下一批（builder） |
| SF-6 | B 侧对偶义务「记录调用参数与结果」只到一半 —— `request_body()` 返回 `{"fragments","endpoint"}`，不是实际发出的 `{"model","messages"}` | 下一批（builder） |
| SF-7 | 「模型无产出」与「后端不可用」共用 `BackendUnavailable` ⇒ L4/L5 分流不可判别 | 下一批（builder） |

### 4.3 NITS（3 条，记录）

1. `host_session/adapter.py:77-89`：`order=desc&limit=1` 只看最后一条消息（若宿主在其后追加其它类型消息 ⇒ 直接 `BackendUnavailable`；应回扫取最后一条 assistant）。
2. `host_session/adapter.py:143-152`：响应形状已测得 `{"data":{"id":…}}`，仍留 `info` / 顶层 `id` 两层历史分支（建议注明取舍）。
3. `runner.py:113`（CLI `--fragments`）：无 allowlist 闸门的任意内容注入口（建议标注为调试入口或加投影闸门）。

---

## 五、遗留清扫

| 项 | 结果 |
|---|---|
| TODO / FIXME | 无（`grep` 改了 `compiler/kernel/**` 与 `compiler/tests/test_kernel_*.py` ⇒ 无命中） |
| 注释掉的代码 | 无 |
| 临时调试日志 | 无 —— `runner.py` 的 4 处 `print` 是 CLI 的正式输出 / stderr 错误信息（非调试残留） |
| 被 skip 的测试 | 无（`grep` 无 `@unittest.skip` / `skipTest`） |
| 未替换的 mock | 无新增 mock —— 测试替身沿用既有 fake runner / fake opener 模式 |
| 半截实现 | ⚠️ **`patch_applied` 只加 ledger API，`run()` 里未发** —— proposal / design 已写明「`apply_patch` / `RolePatchEnvelope` 属 Out of Scope」⇒ **登记为下一批**（不是静默尾巴）；⚠️ **P-2 旧载体未改** —— Out of Scope 已写「属下一批」；⚠️ **`collect_patch` 未在真实宿主跑** —— 独占模型调用，未擅自执行 |
| 临时 fallback | 无 |

---

## 六、已用轮次

- **verifier（本地验收）**：**2 轮**（第 1 轮不通过 → 返工 → 第 2 轮复核通过）。
- **critic**：**2 轮**（第 1 轮 `build` 档 REJECT → 第 2 轮复审 APPROVE；本 change 预算 2 轮，**已用尽**）。
- 未触发 halt。

---

## 七、Out of Scope（已登记，不属本 change 验收范围）

- ADR-002 §4.4 的 P-2 **新载体**（写不可达三段式 / 守卫根 / uid 独立核验）—— 下一批；
- `apply_patch` / `RolePatchEnvelope` 完整链路；`gate_machine.py`（归 `design-gate-machine`）；
- 域实现 / 夹具 / schema 的任何改动。

---

## 八、第 2 轮复核（返工后，2026-12-15）

**返工提交**：`f63e473`（10 files，+138/−12）—— `compiler/kernel/{backends/base.py,backends/llm_api/adapter.py,backends/registry.py,probe.py,runner.py}` + 3 个测试文件 + `design.md` / `tasks.md`。

### 8.1 两个 BLOCKER 的闭合复核

| # | 闭合点 | 证据 | 判定 |
|---|---|---|---|
| **B-1** | B 后端不套 A 致命探测集 + endpoint/model 注入口 | `backends/base.py:65`（`capability_probe_applicable = True`）+ `llm_api/adapter.py:88`（B = `False`）⇒ `probe.py:50-51` 返 `{}` / `fatal_failures({}) == []`；`runner.py:30-34` `_probe_detail` 对 B 记 `{"call-shape": …}`；`registry.py` `resolve_backend(backend_id, **kwargs)` + `RunOptions.backend_kwargs` + CLI `--endpoint/--provider/--model`；判据 `test_kernel_probe.test_b_backend_has_no_capability_probe ... ok`、`test_kernel_backends.test_backend_kwargs_are_passed_through / ..._rejected_... ... ok`、`test_kernel_runner.test_llm_api_backend_is_not_subject_to_host_probe_set ... ok` | ✅ 闭合 |
| **B-2** | `model_called` 只在真实 `collect_patch` 之后落 + `collect_patch` 已接线 | `runner.py:96-109`：`start_session → feed → observe_provider_model → collect_patch()` **之后**才 `append(EVENT_MODEL_CALLED)`（payload 补 `raw_output_hash`；返回值增 `patch`）；`collect_patch` 抛错 ⇒ CLI 捕获 `KernelError` ⇒ exit 1（不落 `model_called`）；判据 `test_kernel_runner.test_model_called_records_real_collect_patch_output ... ok`、`test_cli_reports_collect_patch_failure ... ok` | ✅ 闭合 |

### 8.2 critic 第 2 轮复审

判定行原文：`profile: build` / `# 审查结论：APPROVE` / `mergeable: yes` / `scope_exceeded: false`。
- 逐条：**B-1 闭合 / B-2 闭合**；**本轮新增 diff 未引入新 BLOCKER**。
- 无新增 SHOULD_FIX（按复审约定不新开）；上一轮 7 条 SHOULD_FIX + 3 NITS 仍挂下一批（SF-4 移交 architect）。
- 复审提出两条**非阻断建议**（记录，不属本轮）：
  1. `runner.py:86-87` 降级到 `llm-api` 时的 kwargs 透传**当前不可达**（默认 `host-session` 不接受 kwargs ⇒ 带 kwargs 时直接 exit 2）—— 事实记录；
  2. `llm_api/adapter.py` 的传输异常（`URLError`/`HTTPError`）未包成 `KernelError`（未捕获异常退出码仍 1，但 stderr 是 traceback）—— 与已登记 SF-7 同族。

### 8.3 回归证据（于 `f63e473` 重跑）

| 集 | 结果 |
|---|---|
| `compiler/tests` | **165 OK**（159 + 6） |
| `workflow-transformer/design/tests` | 111 OK |
| `workflow-transformer/plan/tests` | 21 OK |
| `workflow-transformer/exec/tests` | 16 OK |
| `sha256sum -c compiler/fixtures/SHA256SUMS` | 6/6 OK |
| `openspec validate design-e2e-runtime-p2` | 有效 |

### 8.4 结论

**第 2 轮复核：通过** —— AC-P2-1…8 8/8 pass；critic 2 BLOCKER 闭合 + 复审 APPROVE；无 fail、无不可判定。
未闭合的仅是**已登记的下一批事项**（critic 第 1 轮 7 条 SHOULD_FIX + 3 NITS + 复审 2 条建议；SF-4 移交 architect）；Out of Scope 的 ADR-002 §4.4 P-2 新载体重做属**下一批**。
