# design-e2e-runtime-p2 · tasks

> 范围 = **真 E2E 链路批次**四项缺口（G1–G4）+ `capability_probe.result` 三态（G5）。
> 判据见 `proposal.md` 的 AC-P2-1…AC-P2-8。

## Tasks

- [x] Task 1: 宿主适配器 path 修正（G1）—— `host_session/adapter.py` 的 `start_session` 改 `/api/session`；新增 `_json_from_proc` / `_check_proc` 助手
- [x] Task 2: `collect_patch` 两处（G2）—— host_session 走 `prompt → wait → message` 读回 assistant 文本；llm_api 真实 POST opener 取回文本；空回复 / 缺 endpoint ⇒ `BackendUnavailable`
- [x] Task 3: P-4 / P-6 真实观测（G3）—— `base.py` 增 `BackendSession.context_injection()` / `Backend.concurrency_fact()`；`probe.py` 改为流经 adapter 方法（观测不到 ⇒ `ok=False`，非致命）
- [x] Task 4: 三态 `capability_probe.result`（G5）—— `probe.py` 结果加 `state`（`pass` / `fail` / `undecidable`）；`runner.probe_result()` 聚合；旧载体「宿主无工具调用 API」判 `undecidable`
- [x] Task 5: `patch_applied` 事件（G4）—— `ledger.EVENT_PATCH_APPLIED` + `Ledger.record_patch_applied(...)`
- [x] Task 6: runner CLI（G4）—— `runner.main(argv)` + `__main__`（`--ledger` / `--run-id` / `--backend` / `--fragments`；非法 backend ⇒ 2；failed ⇒ 1；正常 ⇒ 0）
- [x] Task 7: 测试 —— `test_kernel_backends`（+9）、`test_kernel_probe`（+5）、`test_kernel_runner`（+5）、`test_kernel_ledger`（+1）⇒ compiler/tests **159 OK**
- [x] Task 8: 回归（AC-P2-8）—— design 111 / plan 21 / exec 16 / sha256sum 6/6 全绿

## 返工轮（critic 第 1 轮 BLOCKER 闭合，2026-12-15）

- [x] Task 9 (BLOCKER-1): B 后端不套 A 的致命探测集 —— `Backend.capability_probe_applicable`（B = False）；`probe_capabilities` 返 `{}`、`fatal_failures({}) == []`；`payload.detail = {"call-shape": ...}`
- [x] Task 10 (BLOCKER-1): 后端参数注入 —— `resolve_backend(backend_id, **kwargs)` 透传；`RunOptions.backend_kwargs`；CLI `--endpoint` / `--provider` / `--model`
- [x] Task 11 (BLOCKER-2): `run()` 接线 `session.collect_patch()`（之后才落 `model_called`，payload 补 `raw_output_hash`；返回值增 `patch`）；CLI 捕获 `KernelError` ⇒ 退出码 1
- [x] Task 12: 测试（+6：probe 1 / backends 2 / runner 3）⇒ compiler/tests **165 OK**；design 111 / plan 21 / exec 16 / sha 6/6
