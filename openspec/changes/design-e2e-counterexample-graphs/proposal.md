# design-e2e-counterexample-graphs

> **状态：实施中**（2026-12-26 立项）。范围 = **BL-5 实施**：重建三份反例图并断言指定缺陷码。
> 触发：roadmap backlog **BL-5** —— 三份反例图（`sample/graph-pregate.json` / `sample/graph-broken.json` / `case/graph-nodegate.json`）自创建起（`b274e5a`）就缺当前 schema 必需字段 ⇒ `validate.py` 在 schema 层提前返回、不变量从不执行 ⇒ `run_regression.sh` 第三节只判退出码 ⇒ **门禁演示断言自始假绿**（`ADR-design-012` 的 **D7 判红**）。
> 上游依据：`ADR-design-012` §「指定缺陷码清单（BL-5 闭合，2026-12-22）」（`222cb9b`，审查记录 `.rddf/reviews/bl3-bl5-bl18-closure.md`）已写下三图的**单点缺陷 + 指定缺陷码**；本 change 只做实施。

## Why

- `workflow-transformer/design/run_regression.sh` 第三节对三份反例图只判断「退出码非零」。
- 现状（2026-12-26 实测）：三图的 FAIL 全部是 `[FAIL] Schema: nodes/N: ... is not valid under any of the given schemas`（同一份旧时代化石图，缺 `attributed_to`、`data_ownership` 等字段）⇒ **没有任何一条是各自指定缺陷** ⇒ 判别力为零。
- 因此「反例图必须被拦截」这一门禁演示断言长期**假绿**；`ADR-design-012` 的 D7 因此判红（红因是既存缺陷，非 012 引入；修复归本独立 change）。

## What Changes

1. **重建三份反例图**（基于**当前**主夹具 + **单点缺陷**，不是给旧副本打补丁）：

| 反例图 | 基线 | 注入的单点缺陷 | 指定缺陷码（唯一 FAIL） |
|---|---|---|---|
| `workflow-transformer/design/sample/graph-pregate.json` | `sample/graph.json` | `C-002`（GATE2 值层 CHOICE）置 `status=pending` 并去掉 `chosen` | `I5 归属性` — `CHOICE C-002 仍为 pending，关键选择未归属` |
| `workflow-transformer/design/case/graph-nodegate.json` | `case/graph.json` | 删除 `ADR-001 --relaxes--> R-002` 边 | `I7 约束一致性` — `CHOICE C-002 选定 b 会削弱硬需求 R-002（…），但没有任何 ADR 记录放宽它` |
| `workflow-transformer/design/sample/graph-broken.json` | `sample/graph.json` | `D-001` 的 `measurement` 置 `verifiable=false` 且 `proxy=""` | `I10 可测性` — `DRIVER D-001 不可客观验证，必须给出代理指标（proxy）` |

2. **`run_regression.sh` 第三节收紧**：由「只看退出码」改为**断言指定 FAIL 段**（并断言 schema 通过）——不符（仍 schema 红 / 多 FAIL / 反而通过）⇒ 非零退出。
3. **新增可执行断言** `compiler/tests/test_counterexample_graphs.py`：
   - 每张图：rc≠0；`[FAIL]` 恰 1 条且 = 指定不变量 + 指定 target；`[ OK ] Schema` 在场（不得再被 schema 提前拦）；
   - **反例自检**（防恒真）：对主夹具（无缺陷）跑同一判据断言必须不命中；且断言「无缺陷版本 validates clean」。
4. **文档同步**（仅本 change 范围内的事实陈述）：`workflow-transformer/design/README.md` 中对三份反例图的描述（如仍称「注入 8 处缺陷」）改为单点缺陷口径。

## Out of Scope

- **不改** 5 份主夹具（`sample/graph.json`、`case*/graph.json`）与 `compiler/fixtures/SHA256SUMS`（反例图不在 ADR-011 §5 的清单内）。
- **不改** `graph.schema.json`、`validate.py` 判据、任何不变量定义。
- **不改** `artifacts/**` / `handoff.json` / 任何投影产物。
- 不恢复 `graph-broken` 的「8 处缺陷」多缺陷形态（ADR-012 明文：只要求各自单点缺陷；若要恢复须另行逐条指定缺陷码）。

## 验收标准

- [ ] **AC-BL5-1 schema 通过**：三份反例图均通过 `graph.schema.json`（`validate.py` 输出含 `[ OK ] Schema` 且无 `[FAIL] Schema`）。
- [ ] **AC-BL5-2 指定 FAIL 唯一**：三图 rc≠0 且 `[FAIL]` 恰 1 条，等于清单指定的不变量与 target（pregate → `I5 归属性` / `C-002`；nodegate → `I7 约束一致性` / `C-002`；broken → `I10 可测性` / `D-001`）。
- [ ] **AC-BL5-3 断言对象 = 缺陷码**：`run_regression.sh` 第三节逐图断言指定 FAIL 段（非退出码）；对「仍 schema 红」「多 FAIL」「直接通过」三种坏法均非零退出（反例自检）。
- [ ] **AC-BL5-4 反例自检**：`compiler/tests/test_counterexample_graphs.py` 的判据对主夹具（无缺陷）必须不命中；对合成缺陷串必须命中（防空判据）。
- [ ] **AC-BL5-5 回归**：`compiler/tests`、`workflow-transformer/{design,knowledge,plan,exec}/tests`、`poc/unified-layer-stack/tests` 全绿；`sha256sum -c compiler/fixtures/SHA256SUMS` 7/7 OK。
- [ ] **AC-BL5-6 不触碰**：5 主夹具与 `SHA256SUMS` 零 diff；`graph.schema.json` / `validate.py` 零 diff；`artifacts/**`、`handoff.json` 零 diff。
