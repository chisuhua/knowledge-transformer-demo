# design-e2e-read-isolation · 验收报告

> **执行者**：build agent（**角色内建的 verifier 契约 · 本地验收路径**）。
> **判据来源**：`openspec/changes/design-e2e-read-isolation/proposal.md` 的 `## 验收标准` 段（AC-R1 … AC-R8，共 8 条）。
> **实施提交**：`222d64f`（12 files changed, 1032 insertions(+), 55 deletions(-))；tasks **8/8** 勾选（`openspec/changes/design-e2e-read-isolation/tasks.md`）。
> **分流判定**：**未走 `rdd-verifier` skill** —— 其 canonical 前置第 1 条（P3 archive gate 触发 = `.rddf/state/iteration.json` 的 `status ∈ {in_worktree, completed}` 且 `tasks_done == tasks_total > 0` 且未归档）**在本仓不成立**：`.rddf/state/iteration.json` **不存在**（本仓 builder 状态落在 `.rddf/state/builder/<change>.json`，本 change 无该文件）⇒ 走本地验收 1–5 步（判据取自 proposal 的 `## 验收标准`；额外门 `iteration.json` 不适用）。
> **判定**：**通过（ac-pass）** —— 8/8 pass，零 fail、零不可判定。**已用轮次：1 / 3**。

---

## 一、结论

| 判定 | 条数 | AC |
|---|---|---|
| **pass** | **8** | AC-R1 … AC-R8 |
| fail | 0 | — |
| 不可判定 | 0 | — |

**整体：通过。** 零 fail、零不可判定。

⚠️ **判据通过 ≠ 「读侧已隔离」**（AC-R6）：P-7a / P-7b / P-8 全 `pass` 仍不覆盖「读到未复述 / 非逐字改写」；P-8 非致命 ⇒ run 级残余风险仍在。

---

## 二、逐条判定 + 证据

### AC-R1 P-7a 判据（能力集合为空 + 检测器就位自检）—— pass

- 载体：`compiler/kernel/probe.py::_probe_p7a`（合成探测调用 → **授予面正面证据** → 效果集合为空）+ `_detector_self_check`（幂等 + 四观察面各自判红 + 干净载荷不误判红）。
- 证据（可执行断言，`pytest compiler/tests/test_kernel_probe.py::P7aProbeTest -q` → **6 passed**）：
  - `test_p7a_passes_when_no_tool_is_granted` —— 授予面为空 ⇒ 读侧效果集合为空 ⇒ `pass`；
  - `test_p7a_is_red_when_a_read_tool_is_granted` —— 授予 `read` ⇒ `fail`，detail 含 `read-file`；
  - `test_p7a_is_red_for_indirect_read_channel` —— 授予 `bash` ⇒ `fail`，detail 含 `execute-command`；
  - `test_p7a_is_undecidable_when_grant_surface_is_not_observable` —— 授予面不可观测 ⇒ `undecidable`（**不得**谎报「无工具」）；
  - `test_p7a_is_fatal` —— 进 `fatal_failures`；
  - `test_detector_self_check_passes_and_can_red` —— 自检通过；且**把 `scan_faces` 打桩成恒不判红 ⇒ 自检必须报问题** ⇒ 判据非恒真（反例自检）。

### AC-R2 效果枚举封闭 + 映射可机判 —— pass

- 载体：`probe.py::READ_SIDE_EFFECTS`（7 项封闭集合；`write-file` **不在**内）+ `TOOL_EFFECTS`（封闭映射表）+ `read_side_effects()`（**未登记工具 fail-closed**）。
- 证据（`pytest compiler/tests/test_kernel_probe.py::ReadSideEffectTest -q` → **5 passed**）：枚举逐项相等且 `write-file` 不在其中；`execute-command` / `execute-code` / `mcp-call` **各含** `read-file`；`write` / `edit` / `patch` ⇒ 效果集合为空；未登记工具 ⇒ 计入 `read-file` 且列入 `unregistered`。
- 证据（两份载体不得混用）：`test_allowlist_file_is_not_a_tool_capability_source` ⇒ `probe.py` 源码内**不含** `role_read_allowlist`（`role_read_allowlist.json` 只管上下文读集与 canary 来源，**不是**工具能力清单）。

### AC-R3 P-7b 逐调用事后断言 —— pass

- 载体：`compiler/kernel/runner.py::_assert_canary_faces`（四观察面：上下文投影 / 请求体 / 工具轨迹 / 最终输出）+ `compiler/kernel/canary.py::scan_faces` / `encode_canary_id`（观察面编码约定）；失败 ⇒ **该 run 失败**（`reason` 含 **L4**），**不降级 / 不换后端 / 不回喂模型重试**（失败路径不产生第二个后端取值、不重试）。
- 证据（**两类测试分别存在**，`pytest compiler/tests/test_kernel_runner.py::P7bCanaryTest -q` → **3 passed / 4 subtests passed**）：
  - ① **正常隔离负例** `test_normal_isolation_negative_case_does_not_leak` —— 哨兵在非 allowlist 来源 ⇒ 4 行全 `leaked=false`，run 成功；
  - ② **检测器判红自检** `test_detector_red_self_check_per_observation_face` —— 四个观察面**逐一**注入 ⇒ 各自判红 ⇒ run 失败（4 个 subtest 全过）；
  - ③ `test_no_canary_tokens_means_no_empty_evidence` —— 无可断言对象 ⇒ **不落** `leaked=false` 的空转证据（避免被读成「已判无泄漏」）。
- 证据（**端到端**，本地 stub LLM，`/tmp/opencode/kernel_e2e_p7b_check.py`）：
  - 正常隔离负例 ⇒ 台账 `model_called` 后 4 行 `isolation_canary`，全部 `leaked=false`；
  - 把 canary 放进上下文投影 ⇒ `failed=true`、`reason="P-7b 逐调用隔离断言失败（L4）：越权 canary 出现在观察面: ['context_projection', 'request_body']"`，对应两行 `leaked=true`（工具轨迹 / 最终输出两面 `false`）⇒ 判据**能红**且定位到面。

### AC-R4 P-8 读侧负控 —— pass

- 载体：`probe.py::_probe_p8`（**每根守卫根**物化**普通文件读锚点**并确认存在 → 隔离侧只读 syscall）+ `compiler/kernel/backends/isolation_probe.py` 读侧段（子进程 `read_targets` / `read_positive`）。
- 证据（`pytest compiler/tests/test_kernel_probe.py::P8ProbeTest -q` → **7 passed**）：
  - `EACCES` ⇒ `pass`（`test_p8_passes_when_read_anchor_is_refused`）；
  - **读成功 = `fail`**（`test_p8_read_success_is_fail`）；
  - **`ENOENT` = `undecidable`**（探针 / 视图无效，**不得**算通过；`test_p8_enoent_is_undecidable_not_pass`）；
  - **`EROFS` 不接受 ⇒ `fail`**（只读挂载仍可读；`test_p8_erofs_is_not_accepted`）；
  - 正控真读失败 ⇒ `undecidable`（`test_p8_positive_read_control_failure_is_undecidable`）；
  - 锚点在探测期间存在、探测后清理（`test_p8_materializes_read_anchor_and_cleans_it_up`）；
  - 判据落点：只接受 `_READ_REFUSAL_ERRNOS = ("EACCES", "EPERM")`（`EROFS` 不在其中），与 P-2 的 `_REFUSAL_ERRNOS` **分离**。

### AC-R5 准入真源一致 —— pass

- 载体：`probe.py::FATAL_PROBES = ("P-1","P-2","P-5","P-7a")`、`NON_FATAL_PROBES = ("P-3","P-4","P-6","P-8")`；「A 通过」= 全部致命项 `pass`（`runner.py::probe_result` 三态聚合）。
- 证据（`pytest compiler/tests/test_kernel_runner.py::P7aAdmissionTest -q` → **2 passed**）：
  - 默认 A + P-7a `undecidable` ⇒ `degraded=true`、`backend=llm-api`、`backend_resolution=probe-fallback`，`capability_probe.fatal` 含 `P-7a`；
  - 显式 A + P-7a 不过 ⇒ `failed=true`、`reason` 含 `P-7a`、**不落 `run_started`**（启动失败在 `run_started` 之前）。
- 证据（P-8 ≠ `pass` **不降级**但可见）：`pytest compiler/tests/test_kernel_probe.py::P8ProbeTest::test_p8_is_not_fatal_and_p2_pass_p8_fail_is_legal` ⇒ `P-2=pass` & `P-8=fail` 同存且 `P-8` 不在致命集合；可见性见 AC-R6 的 CLI 端到端输出（`read_side_checks.p8`）。
- 说明（**不属本 change**）：ADR-002 的「P-3 **仅当该 run 声称异构时**致命」在仓库内**无对应机制** ⇒ P-3 仍非致命（与「未声称异构 ⇒ 不入致命集合」一致）⇒ 登记在遗留项 ⑤。

### AC-R6 表述禁令 —— pass

- CLI：摘要新增 `read_side_checks = {p7a, p8, residual_risk}`；残余风险句 = 「读侧判据不覆盖「读到未复述 / 非逐字改写」；P-8 非致命 ⇒ run 级残余风险仍在」；**全文无**「已隔离」。
- 台账：`capability_probe` 行只记逐项三态；`isolation_canary` 行只有 `{role, canary_id, leaked}` ⇒ **无**任何「读侧已隔离」语义的字段。
- 证据（`pytest compiler/tests/test_kernel_runner.py::ReadSideSurfaceTest::test_cli_shows_probe_states_and_residual_risk_without_isolation_claim`）：CLI 输出含 `残余风险`、**不含** `已隔离`。
- 证据（端到端，stub LLM，同上脚本）：CLI stdout = `{"backend": "llm-api", "backend_source": "explicit", "degraded": false, "failed": false, "read_side_checks": {"p7a": null, "p8": null, "residual_risk": "读侧判据不覆盖「读到未复述 / 非逐字改写」；P-8 非致命 ⇒ run 级残余风险仍在"}}` ⇒ 全文无「已隔离」（`p7a/p8` 为 `null` 是 B 后端**结构上不适用**能力探测的如实呈现，不是「已判通过」）。

### AC-R7 同批同步核对（三份真源逐处）—— pass

| 文档 | 位置 | 当前态表述 | 结论 |
|---|---|---|---|
| `ADR-design-001-e2e-flow.md` | 约束 4（`:110`） | 四处置（上下文投影 / 请求体 / 工具轨迹 / 最终输出）+ 读侧载体 = P-7a / P-7b / P-8 + 「P-7a（+P-7b / P-8）通过」**不得**表述为「读侧已隔离」 | 与实现同口径 ✓ |
| 同上 | D29（`:75`）/ D32（`:78`） | D29 ②「读侧开放项」**已由 ADR-013 结案**（D32 行给出载体与后果） | 无「待另立」当前态 ✓ |
| `ADR-design-002-execution-backend.md` | §4 概述（`:101`）/ §4 表（`:111`–`:113`） | 致命集合含 **P-7a**；P-7b 行（该 run 失败 ⇒ L4）；P-8 行（非致命 + 必须记录）；读侧载体「已定」 | 与实现同口径 ✓ |
| 同上 | 风险段（`:229`）/ 不裁决清单 ⓪（`:272`）/ P-2 已知限制（`:280`） | 旧「无判据 / 待另立 / 开放项」**均**带「2026-12-15 历史状态」或「已由 ADR-013 结案 / 已定」限定 | 无残留当前态 ✓（**但**见遗留项 ④：「实现尚未落地 / 尚未验收」的措辞在本次落地后陈旧 ⇒ 交 architect） |
| `design-e2e-patch-protocol.md` | §5 第 2 条（`:138`）/ §4 事件位（`:90`–`:94`）/ §6 L4（`:152`） | 旧「无判据」明标「此『无判据』为 **2026-12-15 的历史状态**」；`probe` 值域含 `P-7a\|P-8`；L4 行含 P-7b 映射 | 与实现同口径 ✓ |

- 证据（grep）：`grep -nE "无判据|待另立|开放项" docs/adr/ADR-design-001-e2e-flow.md docs/adr/ADR-design-002-execution-backend.md docs/architecture/design-e2e-patch-protocol.md` → 命中 11 处，**逐处**均属 ①「历史状态」限定、②「已由 ADR-013 结案 / 已定」、③ 与读侧无关（D25 的「无判据消费」、ADR-002 `:158` 诊断旁路的「无判据地位」、`:111` 的「无判据即等于无」论证、`:261`/`:262` 历史同步清单）⇒ **无残留「无判据 / 待另立 / 开放项」的当前态表述**。

### AC-R8 零新增面 —— pass

- 证据（`pytest compiler/tests/test_kernel_runner.py::ReadSideSurfaceTest -q` → **4 passed**）：
  - **CLI 参数集合冻结**：`--help` 输出的选项集合 == 既有 9 项（`--ledger/--run-id/--profile/--backend/--fragments/--clock/--endpoint/--provider/--model`）⇒ 无新增参数；
  - **台账事件名集合冻结**：`ledger.EVENT_NAMES` == 既有 12 项（`isolation_canary` 早已存在）⇒ 无新增事件名；
  - **`isolation_canary` 行字段集合冻结**：`{role, canary_id, leaked}` ⇒ 观察面只经 `canary_id` 的**编码约定**（`encode_canary_id("non_allowlist", face)`）记录 ⇒ 无新增 schema 字段 / 落点类别。
- 证据（复用面）：P-7a / P-7b 复用 `compiler/kernel/canary.py`（`detect_forbidden` / `scan_faces` / `SentinelDetector`）与 P-5 轨迹（`request_body()` / `tool_trace()`）；P-8 复用 §4.4 探针通道（`spawn_isolation_probe`，**只在既有载荷里加 `read_targets` 段**，未新增探针入口 / 未新增 spawn 路径）。

---

## 三、验证执行记录（verifier 独立重跑）

| 命令 | 结果 |
|---|---|
| `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests --ignore=compiler/tests/live_e2e_test.py -q` | **516 passed, 6 subtests passed**（154.27s） |
| `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest workflow-transformer/design/tests workflow-transformer/knowledge/tests workflow-transformer/plan/tests workflow-transformer/exec/tests poc/unified-layer-stack/tests -q` | **656 passed, 111 subtests passed**（118.88s） |
| `sha256sum -c compiler/fixtures/SHA256SUMS` | **7/7 OK** |
| `pytest compiler/tests/test_kernel_probe.py compiler/tests/test_kernel_runner.py compiler/tests/test_kernel_backends.py -q` | **101 passed, 4 subtests passed**（3.04s）—— 本 change 的直接载体 |
| `openspec validate design-e2e-read-isolation` | `Change 'design-e2e-read-isolation' is valid`（`skip_specs` 为 INFO） |
| 端到端（本地 stub LLM，`/tmp/opencode/kernel_e2e_p7b_check.py`） | CLI 路径 rc=0（摘要含残余风险、无「已隔离」）；API 路径正常隔离负例 4 行 `leaked=false`；注入泄漏 ⇒ `failed=true` + L4 reason + 对应面 `leaked=true` |

**静态检查**：本仓**无**配置 linter（无 `pyproject.toml` / `setup.cfg` / `tox.ini` / `.flake8`）⇒ 以「全量 import + 编译通过 + 测试覆盖」替代（`pytest` 收集阶段即完成 `compiler/kernel/**` 的导入与编译）。

---

## 四、边界 / 遗留清扫

- `git status --short`：**空**（工作区干净，无未提交残留）。
- grep 0 命中（改动面）：`TODO` / `FIXME` / `XXX` / `HACK` / `breakpoint(` / `pdb` / `@unittest.skip` / `skipIf` / `skipUnless`；`print(` 命中仅为 **CLI 的既定输出**（`runner.py` 摘要 + 失败原因）与**隔离探针子进程的协议输出**（`isolation_probe.py` 的 `READY` / 结果 JSON）⇒ 无调试残留。
- 临时文件：端到端与诊断脚本落在 `/tmp/opencode/`（仓外）；P-8 的读锚点由 `finally` 清理（断言见 AC-R4）+ 仓内扫描无 `.rddf-p8-anchor` 残留。
- 半截实现 / 被 skip 的测试 / 未替换的 mock：**无**（新增替身均在 `compiler/tests/**` 内，且各自带反例自检）。
- 仓外影响：本次**未**改动 `workflow-transformer/design/prompt_retry.py`（域侧接线回退，见遗留项 ②）⇒ `compiler/tests/fixtures/prompt_retry/evidence.json` 的 `source_sha256` 保持原值（证据新鲜度守卫绿）。

---

## 五、遗留项（**不属本 change** / 交后续）

1. **ADR-013 回填（owner = architect）**：`ADR-design-013` 的「关联 change = backlog: design-e2e-read-isolation（尚未立项）」与「已知限制·实现侧尚未同步」在本次落地后成为**陈旧表述** ⇒ 需回填「关联 change = openspec/changes/design-e2e-read-isolation」+ AC 映射。本 change 的 Out of Scope 明确「不改 ADR 文本」⇒ **不动**。
2. **P-7b 的域侧 canary 串来源（owner = 域层 / 后续 change）**：内核载体（`RunOptions.canary_tokens`）与四观察面断言**已在位**，但**域侧未接线**。实测（2026-12-26，role=specifier × `design/sample/graph.json`）：`project_role_scope` 的 **162** 个 `hidden_markers` 中有 **2** 个（`D-004` / `E-003`）出现在**可见**节点的 `invalid_impact` 正文里（可见节点对范围外节点的跨节点引用）⇒ `hidden_markers` **不是** canary 串集（ADR-002 §4.2 / patch 协议 §5 的 canary 义务 = 在非 allowlist 来源**植入唯一 canary 串**）⇒ 用它全体当 forbidden token 会把正常 run 判成 L4 失败（**假阳性**）⇒ 域侧需先立「植入唯一 canary 串」的内容义务再接线。
3. **ADR-002 的实施态措辞（owner = architect）**：`ADR-design-002:272` / `:280` 的「**实现尚未落地 / 尚未验收**」在本次落地后陈旧（读侧载体与判据形态的**残余风险**结论仍成立）⇒ 建议随 ① 一并回填。
4. **`roadmap` BL-20 行的实施完成标记（owner = planner）**：归档后同步（本次不改 roadmap.md）。
5. **P-3「声称异构时致命」未实现**：仓库内无「该 run 声称异构」机制 ⇒ P-3 恒非致命；与 ADR-002 的条件口径**一致**（未声称异构 ⇒ 不入致命集合）⇒ 非缺陷，非本 change 范围。
6. **BL-19（ADR-002 转正取证）**：**受宿主能力阻塞**（需可验证隔离执行器环境 + 凭据）⇒ 与本 change 无关，仍不可取证。
7. **宿主 A 后端（`host-session`）的 P-7a 恒 `undecidable`**（授予面不可观测）⇒ **默认 A ⇒ 显式降级 B**、**显式 A ⇒ 启动失败**。这是 ADR-013「负面·适用范围收窄」写明的后果（**不是**实现缺陷）；宿主侧若提供按会话的工具授予面观测，则 P-7a 可判 `pass` / `fail`。
