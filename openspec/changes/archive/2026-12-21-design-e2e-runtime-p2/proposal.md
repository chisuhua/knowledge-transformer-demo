# design-e2e-runtime-p2

> **状态：实施中**（2026-12-15 立项）。范围 = **真 E2E 链路批次**的四个已登记缺口 + `capability_probe.result` 三态。
> 触发：`design-p7-single-impl` 的 Out of Scope 已登记「真 E2E 链路批次」（`compiler/kernel/**` 四项）；ADR-002（2026-12-15 P-2 载体改写）亦登记「`runner.py:52,63` 只发 `pass|fail` ⇒ 需 runtime change 重做」。

## Why

| # | 缺口 | 位置 | 后果 |
|---|---|---|---|
| G1 | `start_session` 调 `api post /session`（**缺 `/api` 前缀**） | `compiler/kernel/backends/host_session/adapter.py:84` | 实测 `/session` 是 SPA HTML（非 JSON）⇒ P-1 必挂 ⇒ 默认后端永不通过探测 |
| G2 | 两处 `collect_patch()` 恒返回 `""` | `host_session/adapter.py:39-41`、`llm_api/adapter.py:31-32` | 真 E2E 拿不到 patch（模型输出永远为空） |
| G3 | P-4 / P-6 硬编码 `_ok(...)`（不做任何探测） | `compiler/kernel/probe.py:79`、`:91` | ADR-002 AC-B6 的「恒真通过 ⇒ 红」反例自检不覆盖这两项 |
| G4 | `ledger.EVENT_NAMES` 缺 `patch_applied`；`runner.py` 无 CLI 入口 | `compiler/kernel/ledger.py:25-31`、`compiler/kernel/runner.py` | 协议 §4 已定义的 `patch_applied` 无法写入台账；无法从命令行跑 run |
| G5 | `capability_probe.result` 只有 `pass\|fail` | `runner.py:52,63` | 与 ADR-002 §4.6 / patch 协议 §4 的 `pass\|fail\|undecidable` 三态不符 |

## What Changes

1. **host_session adapter**：`start_session` 路径改 `/api/session`；`collect_patch` 走「prompt → wait → message list」读回 assistant 文本（独立通道 = 会话消息文本，不从共享工作区取）。
2. **llm_api adapter**：`collect_patch` 真实调用 `opener` 并取回文本；缺 endpoint ⇒ `BackendUnavailable`。
3. **probe.py**：P-4 / P-6 改为**真实观测**（`session.context_injection()` / `backend.concurrency_fact()`；观测不到 ⇒ `ok=False` + detail，非致命）；每项结果带 `state`（`pass` / `fail` / `undecidable`）。
4. **ledger.py**：新增 `EVENT_PATCH_APPLIED` 并进 `EVENT_NAMES` + `Ledger.record_patch_applied(...)`。
5. **runner.py**：新增 `main(argv)` CLI + `__main__`；`capability_probe.result` 按三态聚合（`pass` / `fail` / `undecidable`）。

## Out of Scope

- **不改** ADR-002 §4.4 的 P-2 **新载体**实现（写不可达三段式 / 守卫根 / uid 独立核验）—— 属**下一批**（`probe.py` 的 P-2 仍为旧载体，ADR-002「已知限制」已登记）。
- **不改** `gate_machine.py`（归 `design-gate-machine`）；**不实现** `apply_patch` / `RolePatchEnvelope` 完整链路。
- **不改**域实现（`workflow-transformer/**`）、夹具、schema。

## 验收标准

- [ ] **AC-P2-1** `HostSessionBackend.start_session` 调用的 path 是 `/api/session`（fake runner 断言 args 含 `/api/session` 且**没有**裸 `/session`；反例：改回 `/session` ⇒ 断言红）。
- [ ] **AC-P2-2** `HostSession.collect_patch()` 走 `prompt → wait → message` 三步（fake runner 断言调用序列）并返回最后一条 assistant 消息的 `text` 片段拼接；无 assistant 文本 ⇒ `BackendUnavailable`。
- [ ] **AC-P2-3** `LlmApiSession.collect_patch()` 真实调用 opener（fake opener 断言发出 POST 且 body 含 fragments），返回文本；无 endpoint / 无文本 ⇒ `BackendUnavailable`。
- [ ] **AC-P2-4** `probe_capabilities` 的 P-4 / P-6 流经 adapter 方法（不是常量 `_ok`）：观测成功 ⇒ `ok=True` 且 detail 带观测事实；观测抛错 ⇒ `ok=False`；两者均**非致命**（不在 `FATAL_PROBES`）。
- [ ] **AC-P2-5** `ledger.EVENT_NAMES` 含 `patch_applied`；`Ledger.record_patch_applied` 写入 `{graph_hash_before, graph_hash_after, ops}` 且 `reconstruct` 可消费（payload 包装兼容）。
- [ ] **AC-P2-6** `runner.main(argv)` 可解析 `--ledger` / `--run-id` / `--backend` / `--fragments`；非法 `--backend` ⇒ 退出码 2 且 stderr 含合法值；正常 run ⇒ 退出码 0 且 ledger 写入；failed ⇒ 退出码 1。
- [ ] **AC-P2-7** `capability_probe.result` 按三态聚合：无致命失败 ⇒ `pass`；任一致命 `fail` ⇒ `fail`；否则致命 `undecidable` ⇒ `undecidable`。
- [ ] **AC-P2-8** 既有守卫不回退：`compiler/tests`（141 + 新增）全绿；design/plan/exec 测试与 `sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 不变。
