# D31 遗留 backlog 文档同步记录（2026-12-21，architect）

> 来源：`.rddf/reviews/D31-envelope-g2-rev.md`「遗留（backlog，scope_exceeded）」段（D31 裁决收口时未改的四项）。本轮 architect 批次顺手收口。

| # | 项 | 处置 |
|---|---|---|
| 1 | `docs/adr/ADR-design-008-gate-disclosure.md` §1 / AC1 的 `gate_decision` 字段清单 | 核对：AC1 列 `snapshot_hash`/`covers[]`/`disclosed[]`/`unselectable[]`/`expected_hash`/`rev`，与本仓事件形状（只写 `rev`、无独立 `g2_rev` 事件字段）一致 ⇒ **无需改动**（记录核对结论） |
| 2 | `docs/adr/ADR-design-010-selection-carrier.md:227` 写「`gate_decision` 增 `g2_rev`」 | 改为附注「（D31 修订：事件只写 `rev`、无独立 `g2_rev` 事件字段；信封 `g2_rev` 为条件键，见 `ADR-design-001` **D31**）」 |
| 3 | `docs/adr/ADR-design-011-project-layout.md:136` 的同类表述 | 同款 D31 附注（事件只写 `rev`；信封 `g2_rev` 条件键见 D31） |
| 4 | `docs/architecture/design-e2e-stage-validation.md` §2 S5 行（D31 新增提交前拒批阻断点与回退去向） | S5 行失败回退列补：「**D31 新增提交前拒批**：提交批含 `relaxes` 但信封缺/非法 `g2_rev`（或台账无有效 `gate_decision(gate=G2)` 事件）⇒ 域侧校验拒批（不回喂 K3）；回退去向 = 按 `ADR-design-009` 决策三 reopen 序列回 G2 取得有效 `gate_decision` 后再提交」 |
| 5 | `ADR-design-011` §1 目录边界（D31 局部偏离已登记在 D31 本身） | 维持：只由 `ADR-design-001` **D31** 登记局部偏离，不改 ADR-011 §1 正文（D31 归属列已列 ADR-011 §1） |

守卫：`test_predicate_source` / `test_single_impl` / `test_prompt_guards` 46 tests OK。
