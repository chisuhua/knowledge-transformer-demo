# ADR-design-005 审稿报告 · `handoff` 与 J1–J7 是否并入 S7

## 意图检查点

- 意图来源：用户 2026-12-21「切 architect」确认 recommendation（① 起草 `ADR-design-007` 并顺势定 004/005）。
- 范围边界：只裁决 J1–J7 是否并入 S7（及 `check_e2e` 是否纳入）；不改 handoff 字段集/`check_handoff.py` 判据本体；不改已归档的 `design-s7-release-gate` 的 S7 接口。
- 审查域：其他审查（项目内 `docs/adr` + `docs/architecture`）。

## oracle

- **第 1 轮**（`ses_d679ae3f8ffe1A0kN4Vth2hOJh`）：**REJECT** —— 方向（S7 不并入 J1–J7）成立，但 must-fix：① 决策 3/AC5 写全脚本路径（仅 `check_e2e.py`；不得删 `harness.py` 既有独立 handoff 校验）；② AC4 扩充同步集合（stage-validation S7 行+脚注、projections §1 handoff + §6 `DRIVER.measurement`、ADR-001、planner 台账）；③ AC1/AC5 用无 handoff 隔离目录正例；④ AC3 逐项列全 J1–J7；⑤ 选项 B 论据修正（承认可内存导出）。
- **复审**（只验闭合）：**APPROVE**，6 项全部闭合。

## critic（arch 档）

- **第 1 轮**（`ses_d677ee734ffeApy2wp7OPnivZF`）：**APPROVE**，`mergeable: yes`，`scope_exceeded: false`，无 BLOCKER。
- SHOULD_FIX 已处置：`ADR-design-001:190` 未决项段的 005 残留已同步更新；planner 同批项（roadmap:149 / improvement 005 行 / `:170`）已在 AC4 声明归属 planner。

## 处置

- 保留「**S7 不并入 J1–J7**」（S7 = I0–I11 全量 + P5.2 激活的 I12/I13/I14；J1–J7 独立 `check_handoff.py`，不进入 S7 报告 / `release_gate.blockers`）。
- 明确「不纳入」仅指 `workflow-transformer/design/check_e2e.py`；`examples/design-e2e/harness.py` 的独立 `handoff.py → check_handoff.py` 保持，失败不转写为 S7 blockers。
- AC1/AC5 用「复制到无 handoff.json 的隔离目录」正例；AC3 逐项列全 J1–J7（J2 两子句、J4 三条、J7 走完整 `check()` 路径）。

## 同步落点（architect 已改）

- `docs/adr/ADR-design-005-handoff-s7-gate.md`（新，Status=`Proposed`）
- `docs/architecture/design-e2e-stage-validation.md`（§2 S7 行 + J1–J7 脚注：不并入）
- `docs/architecture/design-e2e-projections.md`（§1 handoff 行「非 S7 必过」、§6 `DRIVER.measurement` 行「必须到达 handoff，与是否进入 S7 无关」）
- `docs/adr/ADR-design-001-e2e-flow.md`（范围边界、ADR 清单、前置依赖、未决项段）

## 遗留（交 planner）

- **planner 同批**（architect 写集之外）：`.rddf/improvements/design-e2e-flow.md` 的 005 行（已裁决、不并入 S7、handoff 消费时独立必验）与 `:170`；`.rddf/roadmap.md:149`（005 已起草/已决）。
