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

- change `compiler-prompt-layer`：Prompt 制品层内核机制（`compiler/kernel/prompt/`）+ design 域声明式 prompt 包 + runner/ledger 接线 + 守卫与夹具迁移（待立项，awaiting rdd-builder P0）。
- change `compiler-prompt-domain-rollout`：域落地与 go-live 前置（K2 上下文投影器、K3 结构化失败项接口、read allowlist 对齐、plan/exec 场景包、go-live 门禁）—— roadmap 登记 backlog，依赖 `compiler-prompt-layer` 落地。

## 验收标准

- [ ] `ADR-compiler-001` AC1–AC9 由两个 change 覆盖：AC1 / AC3 / AC4 / AC6 / AC7 / AC8 + AC2 前半 + AC5 的变量边界与 K3 字节归属 → `compiler-prompt-layer`；AC2 后半（plan/exec 场景包实测「新增域不改内核源码」）/ AC5 的 K2 权威与 K3 可见性 / AC9 → `compiler-prompt-domain-rollout`
- [ ] 既有回归不倒退（compiler/tests 174、design/tests 111、plan/tests 21、exec/tests 16；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6）
