# design-e2e-read-isolation

> **状态：已立项，待实施**（2026-12-26，planner）。
> 触发：roadmap **BL-20 剩余**（`ADR-design-013` 已起草 `Proposed`，读侧载体与判据形态已定；实现尚未立项）。
> 上游依据：`docs/adr/ADR-design-013-read-isolation.md` §1–§5 与 `## Verification`（**AC-R1 … AC-R8**）。

## Why

`ADR-design-002` §4 的能力探测 P-1…P-6 只覆盖**写侧**（P-2）与宿主能力，**无读侧判据**。现状（2026-12-26 实测）：

- `compiler/kernel/probe.py::FATAL_PROBES = ("P-1", "P-2", "P-5")`、`NON_FATAL_PROBES = ("P-3", "P-4", "P-6")` —— **没有 P-7a / P-8**；
- **没有 P-7b** 的逐调用 read-side canary 断言；
- ⇒ `ADR-design-013` 定的「能力面事前闸（P-7a，致命）+ 逐调用事后断言（P-7b）+ 系统面载体（P-8，非致命但必须记录）」全部**未实现**；
- ⇒ 「不挂读侧工具」的义务**不可观测**，读侧开放项实际仍悬置（BL-20 剩余）。

## What Changes

1. **`compiler/kernel/probe.py`**：新增 **P-7a**（能力面事前闸，**致命** ⇒ 进 `FATAL_PROBES`，与 P-5 同源：轨迹不可得 ⇒ `undecidable`）与 **P-8**（系统面读侧不可读，**非致命但必须记录** ⇒ 进 `NON_FATAL_PROBES`，三态入 `capability_probe`）；
2. **`compiler/kernel/runner.py`**：每次**实际**角色调用结束后做 **P-7b**（四个观察面 canary 断言）；失败 ⇒ **该 run 失败**（不降级、不换后端、不回喂重试；归 patch 协议 §6 的 **L4**）；
3. **效果枚举与映射（§1 封闭清单）**：宿主工具/端点 → `read-file` / `list-dir` / `search-session` / `execute-command` / `execute-code` / `mcp-call` / `network-fetch`（`execute-*` / `mcp-call` 一律含 `read-file`）；`write-file` 不属读侧效果；
4. **`canary_id` 观察面编码约定**（不新增字段，AC-R8）：四观察面 `上下文投影 / 请求体 / 工具轨迹 / 最终输出`；
5. **测试**：AC-R1 … AC-R8 的机器载体；「正常隔离负例」与「检测器判红自检」**两类测试分别存在**（不得混为一谈）。

## Out of Scope

- **不改** ADR 文本（`ADR-design-013` §5 的同批同步已于 2026-12-23 由 architect 完成：ADR-001 偏离 **D32** 已登记、ADR-002 §4 增 P-7a/P-7b/P-8、patch 协议 §4/§5/§6 已同步）。
- **不落实**「读到未复述 / 非逐字改写」的检测（用户 2026-12-15 裁决粒度不变；`ADR-design-013` §4 已指名其为残余风险）。
- **不改** P-1…P-6 的判据，不改 P-2（写侧）载体。
- **不新增** CLI 参数、落点类别、schema 字段或事件名（AC-R8）。

## 验收标准

- [ ] **AC-R1** P-7a 判据：合成探测调用的请求体 / 工具轨迹中**读侧效果集合为空**（§1 封闭枚举）；canary 检测器**幂等**且**四个观察面各自可判红**。
- [ ] **AC-R2** §1 的效果枚举**封闭**且映射规则可机判：每个宿主工具 → 效果集合；`execute-command` / `execute-code` / `mcp-call` **一律含 `read-file`**；`role_read_allowlist.json` 只管上下文读集与 canary 来源、**不是**工具能力清单。
- [ ] **AC-R3** P-7b：每次实际调用后四处（上下文投影 / 请求体 / 工具轨迹 / 最终输出）无越权 canary；否则判**该 run 失败**（不降级、不换后端、不回喂重试；归 **L4**）；「正常隔离负例」与「检测器判红自检」两类测试**分别存在**。
- [ ] **AC-R4** P-8 读侧负控：每根守卫根的**普通文件读锚点**由 runner 物化并确认存在；`openat(O_RDONLY)` 得 `EACCES` / `EPERM`（**不接受 `EROFS`**）；**读成功 = fail**；`ENOENT` 归判据无效（不得算通过）；sentinel 未变**不得**作为「未读到」的证据。
- [ ] **AC-R5** 准入真源一致：致命集合 = P-1 / P-2 / P-5 / **P-7a**（声称异构时 + P-3）；「A 通过」= **全部致命项均 `pass`**；P-7a `fail`/`undecidable` ⇒ 默认 A **显式降级 B** / 显式 A **启动失败**；P-8 ≠ `pass` **不降级**且台账 + CLI 可见；合法组合 `P-2=pass` & `P-8=fail`。
- [ ] **AC-R6** 表述禁令：台账字段语义 / CLI 输出 / 文档结论**不得**把「P-7a（+P-7b / P-8）通过」表述为「读侧已隔离」；残余风险表述必在。
- [ ] **AC-R7** 同批同步核对：ADR-001（约束 4 + 偏离 D32 + canary 断言面）、ADR-002（§4 / §5 状态矩阵 / AC-B3·B4·B6·B7·B9）、`design-e2e-patch-protocol`（§4 事件位 + §5 + §6 L4 映射）**无残留**「无判据 / 待另立 / 开放项」当前态表述。
- [ ] **AC-R8** 零新增面：P-7a / P-7b 复用 `compiler/kernel/canary.py` 与 P-5 轨迹；P-8 复用 §4.4 探针通道；**不新增** CLI 参数、落点类别、schema 字段或事件名（P-7b 的观察面以 `canary_id` 编码约定记录）。
