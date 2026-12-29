---
id: phase-1
kind: phase
status: active
phase_refs: []
主题: design-e2e
---

## 概述

`design-e2e` 主链路（ADR-design-001–012 落地）的阶段骨架；change 表见 `.rddf/roadmap.md`。

## 状态

- change：已归档 26 个（列表见 `.rddf/roadmap.md` §Change 表 与 `openspec/changes/archive/`）+ **2 个已立项待实施**（`unified-layer-orchestration-driver` = change-A、`unified-layer-live-e2e-harness` = change-B，均 2026-12-29 planner Gate G1；⚠️ change-B 的实施以 change-A 已交付并归档为前提）；`knowledge-run-clock-wiring` 于 2026-12-28 归档（impl `fc4220a` / verify `a6bdf48` / archive `4d4dbbc` / architect 文档同步 `70c7e8c`）；`design-e2e-flow` umbrella 提案已于 2026-12-26 收口
- 残留 / backlog：`BL-5`（已闭合 2026-12-26：`design-e2e-counterexample-graphs` 重建三份反例图并断言指定缺陷码，归档 `84f8bf0`，verify 6/6 AC pass）、`BL-19`（ADR-design-002 转正取证）、`BL-20`（已闭合 2026-12-27：`ADR-design-013` 读侧隔离两个 change 已实施并归档，ADR 已 `Accepted` `ff00a30`）—— 见 `.rddf/roadmap.md` §backlog
- 外部待决（ADR 未 `Accepted`）：`ADR-design-002`（`Proposed`）；`ADR-knowledge-002`–`005`（`Draft`）；其余 `Accepted`（`ADR-compiler-001` 已于 2026-12-28 转正 `5b389d2`，见 `.rddf/reviews/ADR-compiler-001-acceptance-review.md`；`ADR-design-012` 已于 2026-12-28 转正 `b246b9a`，见 `.rddf/reviews/ADR-design-012-acceptance-review.md`）
