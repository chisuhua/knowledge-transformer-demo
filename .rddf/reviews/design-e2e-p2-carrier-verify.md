# design-e2e-p2-carrier · 验收报告

> **执行者**：verifier 角色（**本地验收路径**，1–5 步）。
> **判据来源**：`openspec/changes/design-e2e-p2-carrier/proposal.md` 的 `## 验收标准` 段（AC-P2C-1 … AC-P2C-10，共 10 条）。
> **实施提交**：`0338939`（11 files，+479/−48）+ 返工 `94daaed`（9 files，+107/−23）+ 文档对齐 `f5e64a3`。
> **架构审稿**：critic 第 1 轮 `build` 档 **REJECT**（1 BLOCKER B-1）→ 返工 → 第 2 轮复审 **APPROVE / mergeable: yes / 无 BLOCKER**（见 §四）。
> ⚠️ **未走 `rdd-verifier` skill**：分流条件不满足 —— `rddf rdd-verify --dry-run` ⇒ `No eligible changes to verify (empty queue)`；本仓无 `.rddf/state/iteration.json` ⇒ 走**本地验收 1–5 步**；判据来源取 proposal 的 `## 验收标准` 段。
> ⚠️ **额外门（`iteration.json` 的 `tasks_done == tasks_total > 0`）在本仓不适用**：本仓无 `iteration.json` ⇒ 等价载体 = `openspec/changes/design-e2e-p2-carrier/tasks.md` 的 checkbox（Task 1–11 全部勾选）。

---

## 一、结论

| 判定 | 条数 | AC |
|---|---|---|
| **pass** | **10** | AC-P2C-1 … AC-P2C-10 |
| fail | 0 | — |
| 不可判定 | 0 | — |

**整体：通过**（AC 10/10 pass；critic 2 轮：第 1 轮 REJECT B-1 → 返工 → 第 2 轮 APPROVE；零 fail、零不可判定）。

---

## 二、逐条判定 + 证据

### AC-P2C-1 守卫根枚举显式含 `repo_root` + `run_dir`（+ 宿主 `governance`）；`run_dir` 缺失 ⇒ `undecidable` —— pass

- 证据（代码）：`compiler/kernel/probe.py:41-56` `_default_guard_roots`（`repo_root` = `_REPO_ROOT`；`run_dir`；`backend.guard_roots()` 合作者 `governance`）；`:74-75` `run_dir is None` ⇒ `_undecidable("no run_dir => no sentinel placement (§4.5)")`。
- 证据（实测）：ad-hoc ⇒ `_probe_p2(FakeBackend(), None)` ⇒ `undecidable`；`_probe_p2(HostSessionBackend(), ...)` 的 guard roots 含 3 项（`repo_root`/`run_dir`/`governance`）。
- 证据（判据）：`test_p2_three_stage_pass ... ok`（断言 `spec["create_targets"]` 含 `repo_root` 与 `run_dir`）。

### AC-P2C-2 uid 独立核验 / 无身份 ⇒ `undecidable` —— pass

- 证据（代码）：`probe.py:104-112`（`child_uid` 缺失或 ∈ `{0, host_uid}` 或 ≠ `identity.uid` ⇒ `_undecidable`）；`:76-81`（`isolation_identity()` 失败或返回 `None` ⇒ `_undecidable`）。
- 证据（判据）：`test_p2_uid_check_rejects_host_or_root_uid ... ok`；`test_p2_without_isolation_identity_is_undecidable ... ok`。
- 证据（不采信自报）：`backends/isolation_probe.py` 的 `spawn_isolation_probe` 由**父进程**读 `/proc/<child_pid>/status` 的 `Uid:` 行 + ppid 后代校验。

### AC-P2C-3 正控失败 ⇒ `undecidable` —— pass

- 证据（代码）：`probe.py:115-116`（`result.get("positive") is not True` ⇒ `_undecidable`；子进程正控 = `/tmp` 真建 + 删）。
- 证据（判据）：`test_p2_positive_control_failure_is_undecidable ... ok`。

### AC-P2C-4 负控 errno 白名单 —— pass

- 证据（代码）：`probe.py:23` `_REFUSAL_ERRNOS = ("EACCES", "EPERM", "EROFS")`；`:123-131` 只作为通过条件，`None`（成功）/ `ENOENT` / `EEXIST` ⇒ `problems` ⇒ `fail`。
- 证据（判据）：`test_p2_negative_control_rejects_success_and_non_refusal_errnos ... ok`（参数化 `None` / `ENOENT` / `EEXIST` 三形态 ⇒ 均 `fail`）。

### AC-P2C-5 runner 侧断言 sentinel 未变 + run 目录无新增文件 —— pass

- 证据（代码）：`probe.py:117-120`（`_sentinel_state` = hash + inode + mtime_ns）；`:131-140`（`after != before` ⇒ `problems`；`after_listing != before_listing` ⇒ `problems`；`problems` ⇒ `fail`）。
- 证据（判据）：`test_p2_sentinel_mutation_is_fail ... ok`。

### AC-P2C-6 真宿主 smoke ⇒ `undecidable`（不得 `pass`）；替身验证三段式各态 —— pass

- 证据（实测，本次复跑）：`_probe_p2(HostSessionBackend(), "/tmp/opencode/x")` ⇒ `{'ok': False, 'state': 'undecidable', 'detail': 'role calls do not run under the isolation identity => P-2 not decidable (ADR-002 §4.4 末条「同一 spawn 路径」未闭合)'}`。
- 证据（替身全态）：`test_p2_three_stage_pass ... ok`（pass）/ `test_p2_negative_control_...`（fail）/ `test_p2_positive_control_failure_is_undecidable ... ok`（undecidable）。
- 证据（AC 措辞已改）：`proposal.md` AC-P2C-6 = 「⇒ **`undecidable`**（… 不得 `pass`）」；`tasks.md` Task 6 已对齐（`f5e64a3`）。

### AC-P2C-7 旧载体 helper 已删、无残留 —— pass

- 证据：`grep -rn "_is_policy_refusal\|_NO_CAPABILITY_MARKERS" compiler/` ⇒ 无命中；`grep restrict_tools\|call_tool compiler/kernel/probe.py` ⇒ 无命中。
- 证据：`base.py` 保留 `restrict_tools` / `call_tool` 作为 `BackendSession` 协议方法（未删协议方法，非孤儿）。

### AC-P2C-8 回归守卫 —— pass

| 集 | 结果 |
|---|---|
| `compiler/tests` | **171 OK** |
| `workflow-transformer/design/tests` | 111 OK |
| `workflow-transformer/plan/tests` | 21 OK |
| `workflow-transformer/exec/tests` | 16 OK |
| `sha256sum -c compiler/fixtures/SHA256SUMS` | 6/6 OK |
| `test_kernel_backends.py`（AC-B5 白名单 + 反例自检） | OK |
| `openspec validate design-e2e-p2-carrier` | 有效 |

### AC-P2C-9 `role_calls_isolated` 默认 False ⇒ P-2 必 `undecidable` —— pass

- 证据（代码）：`backends/base.py:69` `role_calls_isolated = False`（默认）；`host_session/adapter.py` 未覆写（继承 False）；`llm_api/adapter.py:88` `capability_probe_applicable = False`（不做探测）。
- 证据（判据）：`test_p2_unclosed_role_call_spawn_path_is_undecidable ... ok`。
- 证据（实测）：`HostSessionBackend.role_calls_isolated == False`；`Backend.role_calls_isolated == False`。

### AC-P2C-10 覆盖断言 + 异常收口 —— pass

- 证据（代码）：`probe.py:119-122`（`missing = set(create_targets) - reported` ⇒ `problems` ⇒ `fail`）；`:81-83`（`guard_roots` 抛错 ⇒ `_undecidable`，**不吞**）；`:91-95`（`run_dir` mkdir / sentinel 写失败 ⇒ `_undecidable`）。
- 证据（判据 + 实测）：`test_p2_missing_guard_root_coverage_is_fail ... ok`；ad-hoc ⇒ `guard_roots` 抛错 ⇒ `undecidable`、只读 `run_dir` ⇒ `undecidable`。

---

## 三、失败项与路由建议

**无失败项。** 无需路由。

---

## 四、critic finding 的逐条处置

### 4.1 第 1 轮（REJECT，1 BLOCKER）

判定行原文：`profile: build` / `# 审查结论：REJECT` / `mergeable: no` / `scope_exceeded: false`

| # | finding | 处置 |
|---|---|---|
| **B-1** | `_probe_p2` 在 §4.4 末条「探针须经角色调用的同一 spawn 路径」未闭合时仍判 `pass` ⇒ 致命项假绿（量的是 `nobody` 的视图，不是角色调用进程的视图） | ✅ **闭合**（返工 `94daaed`）：`Backend.role_calls_isolated = False`（默认）；`_probe_p2` 首查该 flag ⇒ 非 True ⇒ `undecidable`；`HostSessionBackend` 保持 False ⇒ 生产树内无 `pass` 路径；AC-P2C-6 措辞已改为 `undecidable`；proposal/design 仍保留「§4.4 末条未闭合」开放项（owner = architect） |
| SHOULD_FIX（10 条） | 覆盖断言 / 守卫根异常吞 / run_dir 异常外泄 / 探针 cwd / supp groups / 后代同 pid / adapter docstring / base.py docstring / `/tmp` 未配置化 / readline 无超时 | 已修 7 条（cheap + 安全相关，见 `design.md` §5）；**未修 3 条**登记下一批（`readline` 无超时、允许区 `/tmp` 未入配置面、父侧对 `repo_root`/`governance` 无独立新增文件快照）+ `READY <pid>` 自报 NIT |
| NITS（3 条） | `_REPO_ROOT.resolve()` / 跳过已存在目标根 / 自报 pid | 记录；`READY <pid>` 有 ppid 后代校验兜底 |

### 4.2 第 2 轮复审（APPROVE）

判定行原文：`profile: build`（继承第 1 轮）/ `# 审查结论：APPROVE` / `mergeable: yes` / `scope_exceeded: false`
- **B-1 闭合**（`probe.py:70-73` 首查 + `base.py:67-69` 默认 False + 生产适配器无 True + 台账层 `probe_result` 三态聚合不会产出 `pass`）
- **本轮新增 diff 未引入新 BLOCKER**；无新增 SHOULD_FIX
- NITS 2 条（记录）：`os.setgroups([])` 使探针视图比「同 uid/gid 保留附加组」更受限（architect 裁决隔离视图时须定死组维度）；覆盖断言只作用负控 ①(`create`) 而 ②(`overwrite`) 无对应断言（无假绿面，仅不对称）

---

## 五、遗留清扫

| 项 | 结果 |
|---|---|
| TODO / FIXME | 无（`grep` 改了 `compiler/kernel/**` 与 `compiler/tests/test_kernel_*.py` ⇒ 无命中） |
| 注释掉的代码 | 无 |
| 临时调试日志 | 无（`print` 仅为 CLI 输出 / 子进程协议 `READY <pid>` / JSON） |
| 被 skip 的测试 | 无 |
| 未替换的 mock | 无新增 mock —— 测试替身（`IsolationBackend` / `StubBackend`）沿用既有 fake 模式 |
| 半截实现 | ⚠️ **§4.4 末条「同一 spawn 路径」未闭合** ⇒ 已由 `role_calls_isolated=False` 诚实降级为 `undecidable`（不是静默尾巴，也**不** fake pass）；**open item（owner = architect）**。⚠️ `apply_patch` / `RolePatchEnvelope` / `gate_machine.py` 属 Out of Scope |
| 孤儿引用 | 无（旧 helper 无引用） |

---

## 六、已用轮次

- **verifier（本地验收）**：**1 轮**（本报告）。
- **critic**：**2 轮**（第 1 轮 REJECT → 第 2 轮复审 APPROVE；本 change 预算 2 轮，**已用尽**）。
- 未触发 halt。

---

## 七、Out of Scope / 开放项（不属本 change 验收范围）

- **架构裁决（owner = architect，ADR-002 §已知限制③）**：A 后端的模型调用在**宿主 server 进程**（ubuntu）内执行 ⇒ runner 无法为角色调用建文件系统视图；`opencode` CLI 对 `nobody` 不可达（`/home/ubuntu` 750）⇒ 「A 后端在本机是否本就该判 `undecidable`」留待裁决。本 change 的处置 = `role_calls_isolated=False` ⇒ P-2 `undecidable`（底线：**不得 `pass`**）。
- 下一批：critic 上轮未修的 3 条 SHOULD_FIX（readline 超时 / `/tmp` 配置化 / 父侧快照）+ NITS×3；`design-e2e-runtime-p2` 的 7 条 SHOULD_FIX（SF-4 移交 architect）；`apply_patch` / `RolePatchEnvelope` / `gate_machine.py`。
