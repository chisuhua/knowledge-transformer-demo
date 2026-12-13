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

## 当前状态

**未落地**（实现属 change `design-e2e-runtime` / `design-gate-machine`）。本目录当前只有本说明。
