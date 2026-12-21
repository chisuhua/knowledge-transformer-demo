# ADR-design-004 审稿报告 · `created_at` 的规范化与哈希域边界

## 意图检查点

- 意图来源：用户 2026-12-21「切 architect」确认 my recommendation（① 起草 `ADR-design-007` 并顺势定 004/005；② 收 D31 文档同步 backlog）。
- 范围边界：只裁决 `created_at` 的规范形式 / 规范化入口 / 哈希域 / `run_clock` 契约与落地迁移责任；不改时间来源（归 `ADR-design-003` §4）、不改 `graph.schema.json`/五份主夹具。
- 审查域：其他审查（项目内 `docs/adr` + `docs/architecture`）。

## oracle

- **第 1 轮**（`ses_d679ae422ffeN3q02sjUUDhS4h`）：**REJECT** —— 6 项 must-fix：① 归一与严格校验拆责（`resolve_clock` vs 共享规范串校验；`run_clock` 恢复路径不归一；重复/冲突 fail-closed；`None`/未设置才 `MISSING_CLOCK`、空串与「显式非法+env 合法」`INVALID_CLOCK` 不回退）；② 移出哈希域后的完整性补偿（规范串+同值+对 `run_clock`+全量 `inputs[]`+阴性对照）；③ 受限 RFC 3339 子集与真实日期/拒项/截断顺序；④ 落地含 `ledger.py`/runner/knowledge、代码与交付包分提交；⑤ 历史重放边界；⑥ 措辞（黄金向量对照）。
- **复审**（只验闭合）：**APPROVE**，6 项全部闭合。

## critic（arch 档）

- **第 1 轮**（`ses_d677ee742ffete1Y6XPATwq5wA`）：**REJECT**，1 BLOCKER —— 与已签批 `ADR-design-011` AC8 第 2 条操作上互斥（004 落地后 `handoff.json` 字节不变 ⇒ 关闭提交路径集不可能是「artifacts∪handoff 全集全 M」）；且 `:89` AC6 与 AC8 第 2 条对同一提交给出矛盾判据。另 SHOULD_FIX：同次投影范围、`显式注入`外延、`handoff.py` 第三份 `h` 的地位、NITS `sha256:` 前缀。
- **第 2 轮（复审）**：**APPROVE**，`mergeable: yes`，`scope_exceeded: false`，无新增 BLOCKER。

## 处置

- BLOCKER → 决策 7 增**显式修订 `ADR-design-011` AC8 第 2/6 条**（非静默偏离）：第 2 条判据改为「字节实际发生变化的交付包文件全集、状态全 M」；第 6 条补「handoff 字节变化时并入；不变时不得为凑 M 伪改（可不入）」；按 `ADR-011:153` 先例注明**随 ADR-004 提请用户批准，批准前以 ADR-011 原文为准**；AC6 同步修订后口径。
- SHOULD_FIX/NITS 全部采纳：同次投影范围 = 单次 `check_artifacts` 目录内全部终态 artifact（跨 case 靠固定注入串）；`显式注入`= `clock` 参数、`PROJECT_CLOCK` 于重放模式下已设置且与恢复值不等 ⇒ `INVALID_CLOCK`；`handoff.py` 的 `h` 只作用于图 ⇒ 不纳入剔除规则/对照对；`h(obj)` 补 `sha256:` 前缀。

## 同步落点（architect 已改）

- `docs/adr/ADR-design-004-created-at-normalization.md`（新，Status=`Proposed`）
- `docs/adr/ADR-design-003-projector.md`（§4 时钟条目、AC4、尾指针）
- `docs/architecture/design-e2e-projections.md`（§3 已裁决 / §4 投影重放行）
- `docs/architecture/knowledge-e2e-projections.md`（§3 沿用 / §4 重放行）
- `docs/adr/ADR-design-001-e2e-flow.md`（前置依赖 item1、ADR 清单、风险条、AC6、AC4/AC6 状态行、未决项段）

## 遗留（交用户 / planner）

- **用户批准**：`ADR-design-011` AC8 第 2/6 条修订随 ADR-004 提请用户批准；批准前以 ADR-011 原文为准（落地 change 不得按修订后判据执行）。
- **planner 同批**（architect 写集之外）：`.rddf/roadmap.md:149`（004 已起草/已决）、`.rddf/improvements/design-e2e-flow.md` 的 004 行 / `:170`。
- **落地**（后续 change，backlog: design-e2e-flow 待立项）：`project.py`/`check_artifacts.py`/`ledger.py`（`EVENT_NAMES` 增 `run_clock`）/runner/knowledge 两域 + 交付包刷新提交（独立；按修订后 AC8 判据 55 份 artifacts 全 M，handoff 不变不入）。
