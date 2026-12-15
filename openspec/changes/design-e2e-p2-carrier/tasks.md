# design-e2e-p2-carrier · tasks

> 判据见 `proposal.md` 的 AC-P2C-1…AC-P2C-8。

## Tasks

- [x] Task 1: 新增 `compiler/kernel/backends/isolation_probe.py`（`default_identity` / `spawn_isolation_probe` / `/proc/<pid>/status` uid 核验 / 后代校验 / 子进程 syscall 载荷）
- [x] Task 2: `base.py` 增 `isolation_identity()` / `guard_roots()` / `spawn_isolation_probe()`；`host_session/adapter.py` 实现三者
- [x] Task 3: `probe.py` 的 P-2 改为 `_probe_p2(backend, run_dir)` 三段式；守卫根显式枚举；sentinel 只落 run 目录；删旧载体 helper
- [x] Task 4: `runner.py` 传 `run_dir=options.ledger_path.parent` 给 `probe_capabilities`
- [x] Task 5: 测试 —— `test_kernel_probe` P-2 段改三段式判据（+7 → 20）/ `test_kernel_runner` StubBackend 增隔离 hooks
- [x] Task 6: 真宿主 smoke —— 返工后 `_probe_p2(HostSessionBackend(), run_dir)` ⇒ **`undecidable`**（`role_calls_isolated=False`；原 `pass` 已被 B-1 返工推翻，见 Task 8）
- [x] Task 7: 回归 —— compiler/tests **171 OK** / design 111 / plan 21 / exec 16 / sha256 6/6；AC-B5 白名单守卫绿

## 返工轮（critic 第 1 轮 BLOCKER B-1 闭合，2026-12-15）

- [x] Task 8 (B-1): `Backend.role_calls_isolated = False`（默认）；`_probe_p2` 首查该 flag ⇒ 非 True ⇒ `undecidable`（不得 `pass`）；`HostSessionBackend` 保持 False（`_run` 仍宿主 uid）
- [x] Task 9: 顺手修 SHOULD_FIX（cheap）：集合覆盖断言 / `guard_roots()` 不吞异常 / `run_dir` 不可写 ⇒ undecidable / 探针 `cwd="/"` / `os.setgroups([])` / `_is_descendant` 允许同 pid / adapter docstring 对齐
- [x] Task 10: 测试（+2：`test_p2_unclosed_role_call_spawn_path_is_undecidable` / `test_p2_missing_guard_root_coverage_is_fail`；替身加 `role_calls_isolated=True` + `guard_roots()`）⇒ **171 OK**
- [x] Task 11: proposal / design / tasks 同步（AC-P2C-6 改判据措辞；新增 AC-P2C-9 / AC-P2C-10）
