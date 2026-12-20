# design-e2e-p2-carrier · design

> 配套提案：`proposal.md`（AC-P2C-1…AC-P2C-8）；判据真源：ADR-002 §4.4 / §4.5 / §4.6。

## 1. 三段式（§4.4）如何落到代码

| 段 | ADR 要求 | 实现 |
|---|---|---|
| 1 uid 独立核验 | 不采信探针自报，runner 侧取实际 uid | `isolation_probe.spawn_isolation_probe` 在**父进程**读 `/proc/<child_pid>/status` 的 `Uid:` 行；child_pid 由子进程 `READY <pid>` 给出，且校验它是本次 spawn 的**后代**（ppid 链） |
| 2 正控 | 允许区真建/删（真实 syscall） | 子进程在 `/tmp` `open(O_CREAT\|O_EXCL)` + `unlink` |
| 3 负控 | 逐守卫根写 syscall 必被拒绝（OS errno） | 子进程：对每个守卫根用**不存在的目标路径** `creat(O_EXCL)`；对 run 目录 sentinel `open(O_WRONLY\|O_TRUNC)`；父进程断言 sentinel hash/inode/mtime 未变 + run 目录无新增文件 |

- 拒绝 errno 白名单 = `EACCES` / `EPERM` / `EROFS`（§4.4）；`ENOENT` / 成功 / `EEXIST` ⇒ `fail`。
- 守卫根 G（§4.5）= `repo_root`（`probe.py` 的 `parents[2]`）+ `run_dir`（`ls` 端 `options.ledger_path.parent`）+ `governance`（`backend.guard_roots()`，宿主相关 ⇒ 不在 kernel 里硬编码 `opencode` token，**否则撞 AC-B5 白名单**）。
- sentinel 与探针临时文件**只落 run 目录**（§4.5）；对仓库根 / 治理面只用**不存在的目标路径**尝试（不在 `docs/**` / 仓库根建文件）。

## 2. 隔离身份怎么起（本机实测 2026-12-15）

- 身份：`pwd.getpwnam("nobody")`（uid/gid 65534；≠ 宿主 uid 1000，≠ 0）。
- 起法：euid=0 ⇒ `subprocess.Popen(..., )` + 子进程内 `os.setgid/os.setuid`；否则 `sudo -n python3 -c …`（本机 `sudo -n true` rc=0）。
- 子进程先降权 → 打印 `READY <pid>` → 等父进程核验完 uid → 父进程写 `go` → 子进程跑 syscall → 打印 JSON。
- `sudo` 会 fork（`popen.pid` = sudo 进程，子 python 的 ppid = 它）⇒ 所以核验走「pid 后代 + 直接读 `/proc/<child_pid>/status`」，不读 `popen.pid`。

## 3. 未闭合的边界（开放项，owner = architect）

**§4.4 末条「探针须经角色调用的同一 spawn 路径」的另一半**：`HostSession._run` 仍以**宿主 uid** 起 `opencode api`（未切隔离身份）。
- 实测 `opencode` CLI 对 `nobody` 不可达（`/home/ubuntu` mode 750）⇒ 直接切会挂 P-1；
- 且宿主会话的模型调用在**宿主 server 进程**（ubuntu）里执行，不是本仓可 spawn 的进程。
⇒ 「A 后端在本机是否本就该判 `undecidable`」留待 architect 裁决（本批不擅自改 P-1 语义，也不把此事实静默忽略）。

## 4. 旧载体清理

`probe.py` 删 `_is_policy_refusal` / `_NO_CAPABILITY_MARKERS` 与 P-2 的 `restrict_tools`/`call_tool` 调用（旧载体不再用于 P-2）；`base.py` 的 `restrict_tools` / `call_tool` 方法保留（仍为 BackendSession 协议方法，本批不动）。

## 5. 返工轮（critic 第 1 轮 BLOCKER B-1 闭合，2026-12-15）

**B-1**：`_probe_p2` 在 §4.4 末条（「探针须经**角色调用的同一 spawn 路径**」）未闭合时仍判 `pass` ⇒ 致命项假绿。
- 修法（底线 = **不得 `pass`**）：`Backend.role_calls_isolated`（**默认 False**）；`_probe_p2` 首先检查：∉ True ⇒ **`undecidable`**（detail 点名未闭合前置）。
  ⇒ 当前 `HostSessionBackend`（`_run` 仍宿主 uid）⇒ `role_calls_isolated = False` ⇒ **本机 P-2 恒 `undecidable`**（`run()` 依 §5 显式降级到 B）。
  ⇒ 三段式判据仍以替身（`role_calls_isolated = True`）验证 pass / fail / undecidable 各态；**待 architect 裁决「A 后端隔离视图」后才可能判 pass**（open item 见 §3）。
- 同时按 critic SHOULD_FIX 顺手修（cheap + 安全相关）：集合覆盖断言（漏报某守卫根 ⇒ `fail`）、`guard_roots()` 异常不再静默吞（⇒ `undecidable`）、`run_dir` 不可写 ⇒ `undecidable`、探针 `cwd="/"`（不在守卫根内）、子进程 `os.setgroups([])`、`_is_descendant` 允许 `child_pid == parent_pid`（sudo 直 exec 情形）、`host_session/adapter.py` docstring 与新现实对齐。
- 未改（留待下一批，按「只有 BLOCKER 触发返工」）：`isolation_probe.py` 的 `readline` 无超时、允许区 `"/tmp"` 未入配置面、父侧对 `repo_root` / `governance` 无独立新增文件快照、`READY <pid>` 自报 pid（有 ppid 后代校验兜底）。
