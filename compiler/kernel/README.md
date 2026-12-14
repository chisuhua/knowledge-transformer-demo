# compiler/kernel/ · 维度无关的 E2E 运行时

> 配套决策：`docs/adr/ADR-design-011-project-layout.md` §1

## 装什么

runner、`RolePatchEnvelope`、`apply_patch` 的鉴权执行器、`events.jsonl` 与重放、GATE 状态机骨架、结构化错误码信封、canonical hash 的自带副本。

## 禁什么（AC6）

**不得出现任何 design 域词汇**：`assesses` / `CHOICE` / `OPTION` / `REQ` / `DRIVER` / `serves` / `relaxes` …。
原因：泛化到 plan / exec 时，通用层会把 design 语义带走。

## 唯一允许「读 `domains/**` 并输出判定」的两个文件（AC2(iv) 白名单）

- `compiler/kernel/patch_auth.py`
- `compiler/kernel/gate_machine.py`

新增须改 ADR-011。这两个文件**未落地**前，白名单是**空集**——**空集恒真**，故守卫测试必须自带**反例自检**（见 `compiler/tests/test_single_impl.py`）。

## 宿主适配层（`ADR-design-002` §3）

`backends/<backend_id>/` **只放宿主相关调用**（开会话 / 投喂 allowlist 上下文 / 从独立 stdout 通道取回 patch /
按会话禁工具 / 观测真实 provider-model / 提供请求体与工具轨迹）。**协议与状态机仍留本目录其余部分**；
宿主 SDK 类型**不得**出现在本目录其余部分（白名单判据见 `ADR-design-002` AC-B5）。

## 当前状态

**部分落地**（change `design-e2e-runtime`，2026-12-15）：本目录已有台账与重放（`ledger.py`）、结构化错误码（`errors.py`）、能力探测（`probe.py`）、隔离哨兵（`canary.py`）、patch 鉴权（`patch_auth.py`）、run 编排（`runner.py`）与两个后端适配层（`backends/`）。

**未落地**：`gate_machine.py`（G1/G2 状态机骨架）—— 归 change `design-gate-machine`。
