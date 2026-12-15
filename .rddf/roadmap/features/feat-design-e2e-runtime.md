---
id: feat-design-e2e-runtime
kind: feature
status: done
phase_refs: [phase-1]
主题: design-e2e-runtime
---

## 概述

`design-e2e-runtime` 的 feature fragment（roadmap 主题索引）。主题值 `design-e2e-runtime` 是 `docs/architecture/design-e2e-patch-protocol.md` / ADR 侧对「内核物化 + 执行后端」这条线的命名，同时是 `.rddf/improvements/design-e2e-runtime.md` 的 `主题` 字段来源。

## 跨阶段拆分

### phase-1

`design-e2e` 主链路（`phase-1`）中的实施项：change `design-e2e-runtime` 已归档（2026-12-15，归档包 `openspec/changes/archive/2026-12-15-design-e2e-runtime/`）。

## 验收标准

- [x] 内核能物化架构选型题（ADR-010 AC5 / AC9 / AC11 有机器载体：`derive.py` / `materialize.py` / `reconstruct.py`）
- [x] 执行后端适配层与读集 allowlist 落地（`design-e2e-runtime` 验收 9/9 pass，见 `.rddf/reviews/design-e2e-runtime-verify.md`）

> 真实宿主会话的 run（ADR-002 AC-B2 / S4）已按用户 2026-12-15 裁决拆出为独立取证项 **BL-19**，不在本 feature 的验收项内。
