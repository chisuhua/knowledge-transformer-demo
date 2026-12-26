# design-e2e-counterexample-graphs · 验收报告

> **执行者**：build agent（**角色内建的 verifier 契约 · 本地验收路径**）。
> **判据来源**：`openspec/changes/design-e2e-counterexample-graphs/proposal.md` 的 `## 验收标准` 段（AC-BL5-1 … AC-BL5-6，共 6 条）。
> **实施提交**：`4c75b80`（9 files changed, 1493 insertions(+), 310 deletions(-)）。
> **分流判定**：**未走 `rdd-verifier` skill** —— `rddf rdd-verify --dry-run` → `No eligible changes to verify (empty queue)`（该 change 的 disk status 非 `in_worktree/completed` ⇒ P3 archive gate 未触发）⇒ 本地验收 1–5 步。`openspec list` → `design-e2e-counterexample-graphs ✓ Complete`（tasks 9/9 勾选）。
> **判定**：**通过（ac-pass）** —— 无阻塞项。**已用轮次：1 / 3**。

---

## 一、结论

| 判定 | 条数 | AC |
|---|---|---|
| **pass** | **6** | AC-BL5-1 … AC-BL5-6 |
| fail | 0 | — |
| 不可判定 | 0 | — |

**整体：通过。** 零 fail、零不可判定。

---

## 二、逐条判定 + 证据

### AC-BL5-1 schema 通过 —— pass

- 证据（三图逐一 `validate.py`，stdout 摘录）：
  - `sample/graph-pregate.json` → `[ OK ] Schema: 图结构通过 graph.schema.json`
  - `sample/graph-broken.json` → `[ OK ] Schema: 图结构通过 graph.schema.json`
  - `case/graph-nodegate.json` → `[ OK ] Schema: 图结构通过 graph.schema.json`
  - 三图 stdout 均**无** `[FAIL] Schema`。
- 证据（可执行断言）：`pytest compiler/tests/test_counterexample_graphs.py -q` → **5 passed**（含 `test_schema_passes`，断言 `[ OK ] Schema` 在场且无 `[FAIL] Schema`）。

### AC-BL5-2 指定 FAIL 唯一 —— pass

- 证据（三图 `rc=1`，`FAIL=1`，不变量 == 清单）：
  - `sample/graph-pregate.json` → `[FAIL] I5 归属性: CHOICE C-002 仍为 pending，关键选择未归属`
  - `sample/graph-broken.json` → `[FAIL] I10 可测性: DRIVER D-001 不可客观验证，必须给出代理指标（proxy）`
  - `case/graph-nodegate.json` → `[FAIL] I7 约束一致性: CHOICE C-002 选定 b 会削弱硬需求 R-002（…），但没有任何 ADR 记录放宽它`
  - 每图 `结果: 未通过  (FAIL=1, WARN=0)`；`rc=1`。
- 证据：`test_exactly_one_designated_fail`（断言 `len(fails)==1`、不变量名相等、消息含 target `C-002` / `D-001`）。

### AC-BL5-3 断言对象 = 缺陷码（run_regression §3 反例自检）—— pass

- 正控（`bash workflow-transformer/design/run_regression.sh`）：第三节三条输出均 `[ OK ] <图> 被指定缺陷拦截：<指定前缀>`，整脚本「全部通过」。
- 反例自检（从真实 `run_regression.sh` 抽取 `assert_counterexample` 函数体驱动，**不改实现**；合成图在 `/tmp/opencode/bl5verify/`）：
  - 仍 schema 红（`OPTION.data_ownership` 缺键）→ `[FAIL] … 被 schema 提前拦（不是指定缺陷）`，`rc=1`
  - 双缺陷（`C-002` pending + `D-001` 不可验）→ `[FAIL] … 的 [FAIL] 行数 = 2（应恰 1）`，`rc=1`
  - 直接通过（`sample/graph.json`）→ `[FAIL] … 本应被拦截，却通过了`，`rc=1`
  - 正控（`sample/graph-pregate.json`）→ `[ OK ] …`，`rc=0`
- ⇒ 三种坏法全部非零退出（判据非恒真）。

### AC-BL5-4 反例自检 —— pass

- 证据：`pytest compiler/tests/test_counterexample_graphs.py -q` → **5 passed**：
  - `test_main_fixtures_are_clean_control`（无缺陷主夹具 rc=0 且 0 条 FAIL）
  - `test_parse_fails_selfcheck`（合成 FAIL 串命中、无 FAIL 串为空）
  - `test_single_point_mutation_from_current_base`（从当前主夹具按单点变异重建后与盘上文件逐字节相等）

### AC-BL5-5 回归 —— pass

verifier 独立重跑：

| 命令 | 结果 |
|---|---|
| `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests --ignore=compiler/tests/live_e2e_test.py -q` | **486 passed, 2 subtests passed**（90.18s） |
| `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest workflow-transformer/{design,knowledge,plan,exec}/tests poc/unified-layer-stack/tests -q` | **656 passed, 111 subtests passed**（87.26s） |
| `sha256sum -c compiler/fixtures/SHA256SUMS` | **7/7 OK** |
| `openspec validate design-e2e-counterexample-graphs` | valid（`skip_specs` 提示为 INFO） |

### AC-BL5-6 不触碰 —— pass

- 证据：`git diff --stat 91ef2ae 4c75b80 -- <5 主夹具> compiler/fixtures/SHA256SUMS workflow-transformer/design/schema/graph.schema.json workflow-transformer/design/validate.py 'workflow-transformer/design/*/artifacts' 'workflow-transformer/design/*/handoff.json'` → **空输出**（零 diff）。
- 证据（改动路径集）：`git diff --name-status 91ef2ae 4c75b80` = 9 个路径 —— 3 反例图、`run_regression.sh`、`compiler/tests/test_counterexample_graphs.py`、`openspec/changes/design-e2e-counterexample-graphs/{.openspec.yaml,proposal.md,design.md,tasks.md}`。

---

## 三、边界 / 遗留清扫

- `git status --short`：**空**（工作区干净）。
- diff 内无 `TODO` / `FIXME` / `XXX` / `breakpoint(` / `pdb.set_trace` / 调 `.pyc` 监督外的 `print(` 残留（grep 0 命中）。
- 合成测试图落在 `/tmp/opencode/bl5verify/`（仓外），未入库。
- 已登记的非本 change 残留：`workflow-transformer/设计编译器架构方案.md` 的「注入 8 处缺陷」历史陈述未改（`design.md` §3.3 明列为 Out of Scope；该文档整体为历史方案快照）。
- 门禁注记：实施轮首次 `git commit` 因 `design/__pycache__`（运行 `run_regression.sh` 未设 `PYTHONDONTWRITEBYTECODE`）触发 `poc/unified-layer-stack/tests/test_adapters.py` 断言红；已清掉本轮生成的 `__.pyc` 目录后重试提交成功（非实现缺陷；commit-gate 的 verify_commands 自带该环境变量）。

---

## 四、遗留（不属本 change）

- `roadmap` **BL-5** 行的「实施完成」标记 → planner（本 change 归档后）。
- 后续无阻塞项；`BL-19`（host-session 取证）仍受宿主能力阻塞。
