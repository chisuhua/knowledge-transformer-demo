# design-e2e-p2-carrier · tasks

> 判据见 `proposal.md` 的 AC-P2C-1…AC-P2C-8。

## Tasks

- [x] Task 1: 新增 `compiler/kernel/backends/isolation_probe.py`（`default_identity` / `spawn_isolation_probe` / `/proc/<pid>/status` uid 核验 / 后代校验 / 子进程 syscall 载荷）
- [x] Task 2: `base.py` 增 `isolation_identity()` / `guard_roots()` / `spawn_isolation_probe()`；`host_session/adapter.py` 实现三者
- [x] Task 3: `probe.py` 的 P-2 改为 `_probe_p2(backend, run_dir)` 三段式；守卫根显式枚举；sentinel 只落 run 目录；删旧载体 helper
- [x] Task 4: `runner.py` 传 `run_dir=options.ledger_path.parent` 给 `probe_capabilities`
- [x] Task 5: 测试 —— `test_kernel_probe` P-2 段改三段式判据（+7 → 20）/ `test_kernel_runner` StubBackend 增隔离 hooks
- [x] Task 6: 真宿主 smoke —— `_probe_p2(HostSessionBackend(), run_dir)` ⇒ `pass`（uid=65534，guard_roots 3）
- [x] Task 7: 回归 —— compiler/tests **169 OK** / design 111 / plan 21 / exec 16 / sha256 6/6；AC-B5 白名单守卫绿
