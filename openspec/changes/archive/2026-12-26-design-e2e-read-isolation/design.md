# design-e2e-read-isolation · design

> 配套提案：`proposal.md`（AC-R1 … AC-R8）。真源：`docs/adr/ADR-design-013-read-isolation.md` §1–§5。
> **状态：已实施（2026-12-26）—— 载体见 §3；实施偏差与后果见 §4。**

## 1. 实施前现状缺口（2026-12-26 实测的**实施前**基线；闭合情况见 §3 / §4）

| 缺口 | 位置 | 实施前现状 |
|---|---|---|
| P-7a（能力面事前闸，致命）未实现 | `compiler/kernel/probe.py` | `FATAL_PROBES = ("P-1", "P-2", "P-5")`，无 P-7a 分支 |
| P-8（系统面读侧不可读，非致命+记录）未实现 | `compiler/kernel/probe.py` | `NON_FATAL_PROBES = ("P-3", "P-4", "P-6")`，无 P-8 分支 |
| P-7b（逐调用事后断言）未实现 | `compiler/kernel/runner.py` | 无 per-call canary 断言 |
| 读侧效果枚举 / 映射未实现 | — | 需新增封闭效果表（ADR-013 §1） |

已具备的复用件：`compiler/kernel/canary.py`（`SentinelDetector` / `detect_forbidden`，幂等）、`probe.py::_probe_p2` 的 `spawn_isolation_probe` 通道、`session.request_body()` / `session.tool_trace()`（P-5 已依赖）。

## 2. 实施形态（**已落地**；与实现的差异见 §4）

### 2.1 P-7a（`probe.py`，致命）

1. **效果枚举（封闭）**：`READ_SIDE_EFFECTS` = `read-file` / `list-dir` / `search-session` / `execute-command` / `execute-code` / `mcp-call` / `network-fetch`（`write-file` **不属**读侧效果）。
2. **工具→效果映射**：封闭表；`execute-command` / `execute-code` / `mcp-call` **一律含 `read-file`**。
3. 一次**合成探测调用**（无真实任务语义）：收集请求体 / 工具轨迹中的工具名 → 映射后读侧效果集合必须**为空**。
4. **检测器就位自检**：`SentinelDetector` 幂等 + **四个观察面**（上下文投影 / 请求体 / 工具轨迹 / 最终输出）各自注入哨兵必须各自判红。
5. 轨迹不可得 ⇒ `undecidable`（与 P-5 同源）；`FATAL_PROBES` 增 `P-7a`。

### 2.2 P-7b（`runner.py`，非准入项）

- 每次**实际**角色调用结束后扫描四观察面；命中越权 canary ⇒ **run 失败**（归 patch 协议 §6 **L4**；不降级、不换后端、不重试）。
- 观察面编码进 `canary_id` 的取值约定（**不新增字段/事件名**，AC-R8）。
- 合成探测调用（P-7a 那一次）**不适用** P-7b。
- 测试分两类：**正常隔离负例**（哨兵在非 allowlist 来源 ⇒ 四处不见）与**检测器判红自检**（四处分别注入 ⇒ 各自判红）。

### 2.3 P-8（`probe.py`，非致命但必须记录）

- 复用 `_probe_p2` 的隔离 probe 通道，加读侧负控段：runner 侧对**每根守卫根**物化**普通文件读锚点**并确认存在（不存在的根不参与并须记录）；
- 隔离侧 `openat(O_RDONLY)` → 期望 `EACCES` / `EPERM`（**不接受 `EROFS`**）；**读成功 = fail**；**`ENOENT` = 探针/视图无效（undecidable，不得算通过）**；
- 正控：允许区真读成功；身份独立核验同 P-2（runner 读 `/proc`）；
- `NON_FATAL_PROBES` 增 `P-8` ⇒ 三态进 `capability_probe`、台账 + CLI 可见，**不降级**。
- sentinel 未变**不得**作为「未读到」的证据。

### 2.4 不改

- 不改 ADR 文本（ADR-013 §5 同批同步已于 2026-12-23 完成：D32、ADR-002 §4、patch-protocol §4/§5/§6）。
- 不改 P-2 写侧判据与载体；不新增 CLI 参数 / 落点类别 / schema 字段 / 事件名（AC-R8）。
- 不实现「读到未复述 / 非逐字改写」的检测（残余风险，ADR-013 §4 已指名）。

## 3. AC → 载体（**已实现**，2026-12-26）

| AC | 载体（实际） |
|---|---|
| AC-R1 | `compiler/kernel/probe.py::_probe_p7a`（合成探测调用 + 授予面**正面证据** + 效果集合为空 + `_detector_self_check` 的幂等 / 四观察面判红）；`backends/base.py::Backend.synthetic_probe_call` + `BackendSession.granted_tools`；测试 `compiler/tests/test_kernel_probe.py::P7aProbeTest` |
| AC-R2 | `probe.py::READ_SIDE_EFFECTS`（封闭枚举）+ `TOOL_EFFECTS`（封闭映射）+ `read_side_effects()`（**未登记工具 fail-closed**）；测试 `::ReadSideEffectTest` |
| AC-R3 | `compiler/kernel/runner.py::_assert_canary_faces`（四观察面 + 失败 ⇒ run 失败归 L4）+ `compiler/kernel/canary.py::scan_faces` / `encode_canary_id`；测试 `compiler/tests/test_kernel_runner.py::P7bCanaryTest`（**负例与判红自检分别存在**） |
| AC-R4 | `probe.py::_probe_p8`（每根守卫根**普通文件读锚点**物化 + 读 syscall errno 判定）+ `backends/isolation_probe.py` 读侧段（`read_targets` / `read_positive`）；测试 `::P8ProbeTest` |
| AC-R5 | `probe.py::FATAL_PROBES` / `NON_FATAL_PROBES` + `runner.py::probe_result` 聚合 + 既有降级路径；测试 `::P7aAdmissionTest` / `::P8ProbeTest::test_p8_is_not_fatal_and_p2_pass_p8_fail_is_legal` |
| AC-R6 | `runner.py::READ_SIDE_RESIDUAL_RISK` + CLI 摘要的 `read_side_checks` 段（探针三态 + 残余风险）；测试 `::ReadSideSurfaceTest::test_cli_shows_probe_states_and_residual_risk_without_isolation_claim` |
| AC-R7 | 文档核对（ADR-001 约束 4 / D32 / AC7；ADR-002 §4 表 + §5 状态矩阵 + §已知限制；patch 协议 §4 / §5 / §6）—— 逐处结论见验收报告 §文档核对 |
| AC-R8 | 零新增面断言：`::ReadSideSurfaceTest`（CLI 选项集 / 台账事件名集 / `isolation_canary` 行字段集**冻结**）+ `canary.py::encode_canary_id`（观察面编码约定） |

## 4. 实施偏差与后果（**必须随实施一并留痕**）

| # | 偏差 / 后果 | 事实 | 出处 |
|---|---|---|---|
| 1 | **P-7a 的「授予面」证据源** = 适配层的 `granted_tools()`（**正面证据**） | ADR §2 的判据面写的是「请求体 / 工具轨迹」；但**只读这两个面**会把「适配层没报工具」冒充「宿主没授予工具」⇒ 自证式探测（ADR-002 §4 反例自检①）⇒ 故增「授予面必须正面声明」，未观测到 ⇒ `undecidable` | `probe.py::_probe_p7a`；`backends/base.py::BackendSession.granted_tools` |
| 2 | **宿主 A 后端（`host-session`）的 P-7a = `undecidable` ⇒ A 不可用** | 宿主 CLI 无按会话禁工具入口 ⇒ 授予面**不可观测** ⇒ P-7a 致命 ⇒ **默认 A ⇒ 显式降级 B**；**显式 A ⇒ 启动失败**（不落 `run_started`）。这正是 ADR-013「负面·适用范围收窄」写明的后果，**不是**实现缺陷 | `backends/host_session/adapter.py::HostSession.granted_tools`（抛 `NotImplementedError`）；`probe.py::FATAL_PROBES` |
| 3 | **P-8 的读锚点物化在每根守卫根**（含**仓库根**） | 探测期间存在临时锚点文件（探测结束即清理）；守卫根不可写 ⇒ 该根**不参与**负控并记录 | `probe.py::_probe_p8` |
| 4 | **P-7b 的越权 canary 串**由调用方供给（`RunOptions.canary_tokens`） | 内核只提供**载体**；**域侧接线本次不做**（理由见 §4.1）。**空集合 ⇒ 不落 `isolation_canary` 行**（避免「`leaked=false`」的空转证据被读成「已判无泄漏」） | `runner.py::RunOptions.canary_tokens` / `_assert_canary_faces` |
| 5 | **P-3「声称异构时致命」未实现** | 仓库内**无**「该 run 声称异构」的机制 ⇒ P-3 仍非致命；与 ADR-002 口径一致（未声称异构 ⇒ 不入致命集合）⇒ **不在本 change 范围** | ADR-002 §4 概述（P-3 条件致命）；`probe.py::FATAL_PROBES` |
| 6 | **ADR 文本未改** | `ADR-design-013` 的「关联 change / 已知限制·实现侧尚未同步」在本次落地后成为**陈旧表述** ⇒ 需 **architect** 回填（本 change 的 Out of Scope 明确「不改 ADR 文本」） | `openspec/changes/design-e2e-read-isolation/proposal.md` §Out of Scope |

### 4.1 遗留接线项（交后续 change / 域层；**不在本批**）

| 项 | 事实 | 出处 |
|---|---|---|
| **P-7b 的域侧 canary 串来源** | ADR-002 §4.2 / patch 协议 §5 的 canary 义务 = **在非 allowlist 来源里植入唯一 canary 串**（夹具里的 `CANARY_*`）；design 域**目前没有**该概念，只有 `hidden_markers`（范围外节点的 id + 被剥离字段的值）。**实测（2026-12-26，role=specifier × `design/sample/graph.json`）**：`project_role_scope` 的 162 个 `hidden_markers` 中有 **2 个**（`D-004` / `E-003`）出现在**可见**节点的 `invalid_impact` 正文里（可见节点对范围外节点的跨节点引用）⇒ 把 `hidden_markers` 全体当 canary 串 ⇒ 正常 run 被判成 L4 失败（**假阳性**）⇒ **本次回退该接线**（含 `prompt_retry/evidence.json` 的 `source_sha256` 复原）。内核侧载体（`RunOptions.canary_tokens`）+ 四观察面断言**已在位**；域侧需先立「植入唯一 canary 串」的内容义务，再接线 | `workflow-transformer/design/prompt_projection.py::project_role_scope`；`compiler/kernel/runner.py::RunOptions.canary_tokens` |

