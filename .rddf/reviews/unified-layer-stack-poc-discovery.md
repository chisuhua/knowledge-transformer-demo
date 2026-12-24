# unified-layer-stack-poc · 实施发现（builder · Task 13 收尾前）

- 日期：2026-12-24
- 范围：P2 Task 13 / AC-14 全量回归门禁

## 发现 1 · AC-14① 的 `PROJECT_CLOCK` 前缀与既有 design 测试冲突

命令（AC-14① 原文）：

```bash
PYTHONDONTWRITEBYTECODE=1 PROJECT_CLOCK=1970-01-01T00:00:00Z \
  python3 -m unittest discover -s workflow-transformer/design/tests
```

结果：`Ran 436 tests ... FAILED (errors=2)`，两条错误集中在
`test_projection.ClockRestoreTest.test_project_passes_restored_through` 与
`test_restored_alone_is_accepted`：`project.resolve_clock(restored=...)` 在
`PROJECT_CLOCK` 环境变量已被设置且与 `restored` 不一致时按设计抛 `INVALID_CLOCK`。

不设 `PROJECT_CLOCK` 时同一套测试 `Ran 64 tests ... OK`。
⇒ 命令前缀与既有测试的时钟冲突约定相撞；修复方式二选一，均在 builder 边界之外：

- 修改 `workflow-transformer/design/tests`（违反 AC-14⑤ 零改动面禁令）；
- 修订 AC-14①（去掉 `PROJECT_CLOCK=` 前缀，或改由测试显式注入）。

## 发现 2 · AC-14③ `compiler/tests` 不是可导入包

命令（AC-14③ 原文）：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s compiler/tests -t .
```

结果：`ImportError: Start directory is not importable:
'.../compiler/tests'`（`compiler/` 与 `compiler/tests/` 均无 `__init__.py`）。
在主仓同样复现（非本 worktree 引入）。

⇒ 修复需要新增 `compiler/__init__.py` / `compiler/tests/__init__.py`（违反 AC-14⑤
零改动面禁令），或修订 AC-14③ 的调用方式（如 `discover -s compiler/tests -t
compiler/tests` / 直接按文件跑）。

## 发现 3 · AC-14⑤ 字面命令与「`test_single_impl.py` 纯增量例外」不可同时成立

Task 9 Step 5 要求 `compiler/tests/test_single_impl.py` 做**纯增量**扫描面扩展
（本次为 3 行新增、0 行删除），AC-14⑤ 也明文把它列为唯一例外；但 AC-14⑤ 的字面命令
`git diff --exit-code -- compiler workflow-transformer examples docs/adr
docs/architecture docs/research` 在该文件有新增时**必然返回非零**。

⇒ `tests/test_legacy_regression.py::test_zero_diff_outside_poc` 已按例外语义实现
（只接受该路径的纯增行，任何删除行或其它路径 diff 必红）；
AC-14⑤ 的字面命令需要 verifier/planner 按例外语义核对，或修订其命令写法。

## 已完成的 Task 13 产物（不含上述阻塞项的验收结论）

- `run_poc.py`：`run --live` 分支（缺凭据/后端未接线 ⇒ `status="skipped"` + 原因，rc=0）。
- `unified_layer_poc/live_report.py`：`replay_mode` / `denominators` / `failed_samples` /
  `cpc`（0 正确 ⇒ `"undefined"`） / `semantic_blind_spots` / `s7_release="not_evaluated"`。
- `tests/test_live_report.py`、`tests/test_legacy_regression.py`（含单命令触发入口
  `run_legacy_regression()`，如实记录每条命令 rc 到 `reports/legacy-regression.log`，
  不伪造全绿）。
- `tests/test_legacy_regression.py` 在默认单测中只跑零改动面判定（全量三域回归由
  verifier 独立跑一次，避免单测内跑全量）。

## 结论

Task 1–12 已完成并全绿（96 tests，含 guards 9 条 + UL 6 条）。
Task 13 的实现产物已就绪但其 AC-14 验收受上述 3 条 **plan/边界级阻塞** 影响，
建议：planner 修订 AC-14 的 ①③⑤ 命令表述（或批准边界目录例外），再交 verifier 终验。
