# design-e2e-counterexample-graphs · tasks

> 判据见 `proposal.md`（AC-BL5-1 … AC-BL5-6）；设计见 `design.md`。

## 实施步骤

- [x] **T1 重建三份反例图**（从当前主夹具 + 单点缺陷，`design.md` §2 表）：
  - [x] `workflow-transformer/design/sample/graph-pregate.json`（`C-002` → pending，去 `chosen`）
  - [x] `workflow-transformer/design/sample/graph-broken.json`（`D-001.measurement.verifiable=false`、`proxy=""`）
  - [x] `workflow-transformer/design/case/graph-nodegate.json`（删 `ADR-001 --relaxes--> R-002`）
- [x] **T2 `run_regression.sh` 第三节收紧**：`assert_counterexample` 断言退出码 + schema OK + FAIL 恰 1 条 + 指定缺陷码前缀。
- [x] **T3 新增 `compiler/tests/test_counterexample_graphs.py`**（schema 通过 / 唯一指定 FAIL / 单点变异等价 / 主夹具对照 + 解析器反例自检）。
- [x] **T4 验证**：`validate.py` 三图实测、`run_regression.sh` 第三节、`pytest compiler/tests` 全量、`workflow-transformer/{design,knowledge,plan,exec}/tests`、`poc/unified-layer-stack/tests`、`sha256sum -c compiler/fixtures/SHA256SUMS`。
- [x] **T5 零 diff 核对**（AC-BL5-6）：`git diff <base> -- <5 主夹具> compiler/fixtures/SHA256SUMS <schema> validate.py artifacts handoff.json` 为空。
- [x] **T6 提交 + 交接**：本 change 提交；roadmap BL-5 行标记实施完成（planner）。
