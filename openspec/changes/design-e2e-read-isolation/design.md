# design-e2e-read-isolation · design

> 配套提案：`proposal.md`（AC-R1 … AC-R8）。真源：`docs/adr/ADR-design-013-read-isolation.md` §1–§5。
> **状态：设计骨架（2026-12-26 立项）—— 实施未开始。**

## 1. 现状缺口（2026-12-26 实测）

| 缺口 | 位置 | 现状 |
|---|---|---|
| P-7a（能力面事前闸，致命）未实现 | `compiler/kernel/probe.py` | `FATAL_PROBES = ("P-1", "P-2", "P-5")`，无 P-7a 分支 |
| P-8（系统面读侧不可读，非致命+记录）未实现 | `compiler/kernel/probe.py` | `NON_FATAL_PROBES = ("P-3", "P-4", "P-6")`，无 P-8 分支 |
| P-7b（逐调用事后断言）未实现 | `compiler/kernel/runner.py` | 无 per-call canary 断言 |
| 读侧效果枚举 / 映射未实现 | — | 需新增封闭效果表（ADR-013 §1） |

已具备的复用件：`compiler/kernel/canary.py`（`SentinelDetector` / `detect_forbidden`，幂等）、`probe.py::_probe_p2` 的 `spawn_isolation_probe` 通道、`session.request_body()` / `session.tool_trace()`（P-5 已依赖）。

## 2. 实施形态（草案）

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

## 3. AC → 载体（待实现）

| AC | 载体（预期） |
|---|---|
| AC-R1 | `probe.py::_probe_p7a` + canary 幂等/四观察面自检测试 |
| AC-R2 | 效果枚举常量 + 映射表 + 测试（`execute-*`/`mcp-call` 含 `read-file`） |
| AC-R3 | `runner.py` per-call 断言 + 两类测试（负例/自检） |
| AC-R4 | `_probe_p8` 读侧负控 + errno 判定测试（含 `EROFS` 拒绝、`ENOENT` 无效） |
| AC-R5 | `FATAL_PROBES` / `NON_FATAL_PROBES` 更新 + 状态矩阵测试 |
| AC-R6 | 文案约束断言（CLI/台账字段语义不得称「读侧已隔离」） |
| AC-R7 | 文档引用核对（ADR-001 D32 / ADR-002 §4 / patch-protocol） |
| AC-R8 | 无新增面断言（零新 CLI/字段/事件名） |
