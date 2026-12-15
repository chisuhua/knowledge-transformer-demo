# design-projection-hardening · tasks

> **状态：已实施**（实施提交 C1–C7：`bdc5ccf`…`b33d653`）。逐条验收证据见 `proposal.md` 的 AC-A1…AC-A10。
> 本文件为归档收口补记（原路径未生成 tasks.md；实施计划见 `.rddf/plans/design-projection-hardening.md`）。
> ⚠️ 两条部分满足项（AC-A4 的 `serves` 缺 `how` 归 schema 拦截；AC-A10 的 E2E 运行前后差分半句随 `design-e2e-runtime` 落地）已在提案内就地注明，不静默勾选。

## Tasks

- [x] Task 1: 时钟注入（P4）
- [x] Task 2: P3 fail-closed —— 投影器不得自己选推荐
- [x] Task 3: P1 / P2 —— 缺失即失败，不填套话
- [x] Task 4: P5 —— `top3_regrets` 取被推荐候选的 `costs`
- [x] Task 5: `check_artifacts.py` 两条判定解耦
- [x] Task 6: `validate` 拆分 + `validate_stage`
- [x] Task 7: `project_stage` / `project_diagnose` 与阶段能力矩阵
- [x] Task 8: 回归同步 + 提交纪律 + AC-A8
