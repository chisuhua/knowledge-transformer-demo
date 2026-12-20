# design-e2e-p2-carrier

> **状态：实施中**（2026-12-15 立项）。范围 = **P-2 的判据载体重做**（ADR-002 §4.4 / §4.5 / §4.6；`design-e2e-runtime-p2` 的 Out of Scope 登记项）。
> 触发：ADR-002 的「已知限制」明写「旧载体实现仍在树上：`compiler/kernel/probe.py` 按**旧载体**写 ⇒ 需 **runtime change** 重做（本批不动代码，亦无在途 change 承接）」。旧载体 = `restrict_tools` / `call_tool`（宿主无工具调用 API ⇒ P-2 恒 `undecidable`）。

## Why

旧 P-2 载体（「宿主按会话禁工具」）实测不可用：宿主 `opencode` v2.4.1 无「按会话禁工具」入口、且拒绝文案被治理面插件抢先 ⇒ **无法归因**。ADR-002（2026-12-15 修订）把 P-2 的**判据载体**改为「**角色调用进程的文件系统视图内，越权目标不可写**」（用户裁决的粒度 = **只管写不可达**），并给出三段式（§4.4）+ 守卫根（§4.5）+ 第三态 `undecidable`（§4.6）。

⇒ `probe.py` 的 P-2 仍是旧载体 ⇒ 实现与 ADR-002 不一致；需按 §4.4/§4.5 重做。

## What Changes

1. **新增 `compiler/kernel/backends/isolation_probe.py`**（`backends/**` 内 ⇒ AC-B5 白名单允许 `subprocess`）：
   - `default_identity()` = `nobody`（uid ≠ 宿主 uid 且 ≠ 0；取不到 ⇒ `None`）
   - `spawn_isolation_probe(identity, spec)`：以隔离 uid 起探针子进程（euid=0 直接切；否则 `sudo -n`）；**父进程**读 `/proc/<child_pid>/status` 的 `Uid:` 行做 uid 独立核验（**不采信自报**）+ 校验 child 是本次 spawn 的后代（ppid 链）
   - 子进程载荷：允许区 `/tmp` 正控（真建 + 删）；对守卫根发**写 syscall**（`creat(O_EXCL)` 对**不存在的目标路径**；`open(O_WRONLY|O_TRUNC)` 对 run 目录 sentinel）；返回 OS errno
2. **`probe.py` 的 P-2 改为 §4.4 三段式** `_probe_p2(backend, run_dir)`：
   - 第 1 段 uid 独立核验（`child_uid` ≠ 宿主 uid ≠ 0 且 == identity.uid）⇒ 否则 `undecidable`
   - 第 2 段 正控（允许区真建/删）⇒ 失败 ⇒ `undecidable`
   - 第 3 段 负控逐守卫根（`EACCES`/`EPERM`/`EROFS` 才算拒绝；`ENOENT` / 成功 / `EEXIST` ⇒ `fail`）+ runner 侧断言 sentinel 哈希/inode/mtime 未变 + run 目录无新增文件
   - 守卫根 G 显式枚举：`repo_root` + `run_dir` +（宿主相关的）`governance`（`backend.guard_roots()`）
   - sentinel 只落 `run_dir`（§4.5）；`run_dir` 缺失 ⇒ `undecidable`
3. **`base.py`**：`Backend` 增 `isolation_identity()`（默认 `None`）/ `guard_roots()`（默认 `{}`）/ `spawn_isolation_probe()`（默认 `NotImplementedError`）
4. **`host_session/adapter.py`**：实现上述三方法（identity = `nobody`；guard_roots = `~/.config/opencode`（如存在）；spawn = `isolation_probe.spawn_isolation_probe`）
5. **`runner.py`**：`probe_capabilities(backend, run_dir=options.ledger_path.parent)`
6. 测试：`test_kernel_probe` 的 P-2 段改为三段式判据（pass / 成功⇒fail / ENOENT⇒fail / EEXIST⇒fail / 正控失败⇒undecidable / uid 越界⇒undecidable / 无身份⇒undecidable / sentinel 被改⇒fail）+ `test_kernel_runner` StubBackend 增隔离 hooks

## Out of Scope / 开放项（**待在 architect 裁决**）

- ⚠️ **「探针须经角色调用的同一 spawn 路径」（§4.4 末条）的另一半未闭合**：`HostSession._run`（角色调用 = `opencode api`）**仍以宿主 uid spawn**，未切到隔离身份。实测 `opencode` CLI 对 `nobody` 不可达（`/home/ubuntu` mode 750）⇒ 而且宿主会话的实际 agent 是在 *宿主 server 进程* 内执行（非本仓可 spawn 的进程）。⇒ 「A 后端在本机是否本就该判 `undecidable`」是**架构问题**，登记为**开放项**（owner = architect）。
  - ⇒ **本批处置（2026-12-15，critic B-1 后）**：`Backend.role_calls_isolated` 默认 `False` ⇒ **P-2 判 `undecidable`（不得 `pass`）**，直到该条闭合；三段式判据以替身（`role_calls_isolated = True`）验证。
- `apply_patch` / `RolePatchEnvelope` / `gate_machine.py`（不属本批）
- `design-e2e-runtime-p2` 的 7 条 SHOULD_FIX + 3 NITS（另批）

## 验收标准

- [ ] **AC-P2C-1** 守卫根枚举显式含 `repo_root` 与 `run_dir`（+ 宿主 `governance` 若存在）；`run_dir` 缺失 ⇒ P-2 `undecidable`。
- [ ] **AC-P2C-2** 第 1 段 uid 独立核验：`child_uid ∈ {0, host_uid}` 或缺失 ⇒ `undecidable`；`isolation_identity()` 返回 `None` ⇒ `undecidable`。
- [ ] **AC-P2C-3** 第 2 段正控失败 ⇒ `undecidable`。
- [ ] **AC-P2C-4** 第 3 段负控：errno ∈ {`EACCES`,`EPERM`,`EROFS`} ⇒ 才通过；`None`（成功）/ `ENOENT` / `EEXIST` ⇒ `fail`。
- [ ] **AC-P2C-5** runner 侧断言：sentinel 内容哈希/inode/mtime 变化，或 run 目录新增文件 ⇒ `fail`。
- [ ] **AC-P2C-6** 真宿主 smoke：`_probe_p2(HostSessionBackend(), run_dir)` ⇒ **`undecidable`**（`role_calls_isolated = False` ⇒ §4.4 末条「同一 spawn 路径」未闭合 ⇒ **不得 `pass`**）；三段式判据以替身（`role_calls_isolated = True`）验证 pass / fail / undecidable 各态。
- [ ] **AC-P2C-7** 旧载体（`restrict_tools` / `call_tool` 用于 P-2）**不再**被 `probe.py` 调用；`_is_policy_refusal` / `_NO_CAPABILITY_MARKERS` 已删除（无死代码）。
- [ ] **AC-P2C-8** 回退守卫：compiler/tests（171）/ design 111 / plan 21 / exec 16 / SHA256SUMS 6/6 全绿；AC-B5 白名单守卫绿（`probe.py` 不含宿主 token）。
- [ ] **AC-P2C-9** `role_calls_isolated` 默认 `False` ⇒ P-2 必判 `undecidable`（不得 `pass`）；`HostSessionBackend` 未设 `True` ⇒ 本机 P-2 恒 `undecidable`（B-1 底线）。
- [ ] **AC-P2C-10** 负控结果未覆盖守卫根 G 全集（子进程漏报某根）⇒ `fail`；`guard_roots()` 抛错 / `run_dir` 不可写 ⇒ `undecidable`（不吞异常、不炸 traceback）。
