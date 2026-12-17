---
id: feat-compiler-prompt-layer
kind: feature
status: active
phase_refs: [phase-1]
主题: compiler-prompt-layer
---

## 概述

`compiler-prompt-layer` 的 feature fragment（roadmap 主题索引）。主题值 `compiler-prompt-layer` 是 `ADR-compiler-001` 对「Prompt 统一制品层」这条线的命名，同时是 `.rddf/improvements/compiler-prompt-layer.md` 的 `**主题**` 字段来源。

## 跨阶段拆分

### phase-1

`design-e2e` 主链路（`phase-1`）中的实施项：

- change `compiler-prompt-layer`：Prompt 制品层内核机制（`compiler/kernel/prompt/`）+ design 域声明式 prompt 包 + runner/ledger 接线 + 守卫与夹具迁移。**已归档**（2026-12-17，归档包 `openspec/changes/archive/2026-12-17-compiler-prompt-layer/`；合入 `5678fc0`、归档提交 `66693d0`；AC1–AC11 全 pass，critic 第 2 轮 `mergeable: yes`）。
- change `compiler-prompt-domain-rollout`：域落地与 go-live 前置（K2 上下文投影器、K3 结构化失败项接口、read allowlist 对齐、plan/exec 场景包、go-live 门禁）。**已归档**（2026-12-18，归档包 `openspec/changes/archive/2026-12-18-compiler-prompt-domain-rollout/`；合入 `93fb124`、归档提交 `2fa1392`；R1–R7（AC1–AC7）全 pass，critic 第 2 轮 `mergeable: yes`；R4 `compiler/kernel/**` 零 diff）。

## 验收标准

- [x] `compiler-prompt-layer` 侧：AC1 / AC3 / AC4 / AC6 / AC7 / AC8 + AC2 前半 + AC5 的变量边界与 K3 字节归属已落地并验收（2026-12-17，AC1–AC11 全 pass）。
- [x] `compiler-prompt-domain-rollout` 侧：AC2 后半（plan/exec 场景包实测「新增域不改内核源码」）/ AC5 的 K2 权威与 K3 可见性 / AC9（2026-12-18，R1–R7 全 pass）。
- [x] 既有回归不倒退（compiler/tests 258、design/tests 126、plan/tests 21、exec/tests 16；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6；2026-12-18 验证）。
