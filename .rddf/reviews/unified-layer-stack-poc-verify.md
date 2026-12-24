# unified-layer-stack-poc · 验收报告（verifier · P3 前）

- 日期：2026-12-24
- 变更：`openspec/changes/unified-layer-stack-poc/`
- 工作树：`.rddf/wt/unified-layer-stack-poc`（branch `openspec/unified-layer-stack-poc`）
- 判据来源：improvement `## Acceptance` AC-1–AC-15（planner 修订版 AC-14，feedback-20261224-001）+ 本轮用户指令（Task 13 回填后验收）
- 已用轮次：**2**（第 1 轮因 AC-14 回归 runner 隔离 PATH 丢失 venv site-packages 判 `implementation_gap` → builder 修复；第 2 轮全绿）

## 逐条判定（均带工具证据）

| AC | 判定 | 证据 |
|---|---|---|
| AC-1 守卫集/单实现 | pass | `test_guards.py` 4 tests OK；`reports/guards.json` 9 条守卫全 `mutant_detected` + `positive_rc=0`；`scan_hash` 复算一致；`compiler/tests/test_single_impl.py` 16 tests OK |
| AC-2 层契约/Gate/位图 | pass | `run_poc verify --matrix LAYER` rc=0；`capability_bitmap` 7 位、`L3 Gate 0.3/0.49 → assess not_compiled` |
| AC-3 候选状态链 | pass | `--matrix CAND` rc=0；`choice_status=pending`、`adr_status=proposed`、`approved_by=set`、`no_preselected_option` 且不进 L5 |
| AC-4 提议污染 T=∅ | pass | `--matrix POLLUTION` rc=0；3 用例（写后未读/仅注入 均 `hypothesis_draft`；干净分支 `clean`） |
| AC-5 路线 C | pass | `--matrix ROUTEC` rc=0；三类互斥终态路径对账一致 |
| AC-6 证书双叶/确定性 | pass | `--matrix CERT` rc=0；closed/W3 assumed/not_compiled/cycle/过期 + `shuffled_order_identical=true` |
| AC-7 攻击四分支/world_conflict | pass | `--matrix ATTACK` + `--matrix WCONFLICT` rc=0；`world_conflict` 边与冲突索引命中均 `unsupported_conflict_type`；控制目标 `closed` 且 `uncomputed_fields` 含未求值字段 |
| AC-8 策略/纯函数/审计 | pass | `--matrix POLICY` rc=0；策略开/关 `result_hash` 不同、`trace_keys` 含 `assessment_input_hash`；`assess` 纯函数测试在 98 套件内 |
| AC-9 Store/RuleBinding | pass | `--matrix STORE` rc=0；7 目录精确集合、`binding_schema_error_code=SchemaError` |
| AC-10 失败/重放/隔离 | pass | `--matrix FAILURE` rc=0 且产出 `diagnostics.json`/`QUARANTINE.json`、`release_present=false`；`--matrix REPLAY` rc=0；`test_replay.py` 2 tests 跨进程/环境字节一致 + usage 幂等 1 条记录 |
| AC-11 UL 真源/义务全集 | pass | `--matrix UL` rc=0；`UL1–UL6` 6 行正例 pass + 变异失败码；doc/impl/test 编号集合相等（`test_guards`） |
| AC-12 因果可证伪 | pass | `--matrix CAUSAL` rc=0；M0/M2 同 `candidate_graph_hash`、`release_present` 翻转、`assess_results_hash` 变、M1 无关变异 `gate_decision_hash` 不变 |
| AC-13 P7/变异环 | pass | `--matrix P7` rc=0（`unsupported_choice_set`、`staging_entered=false`）；`--matrix MUTATE` rc=0（阈值跨点变、无关不变） |
| AC-14 非 live 回归/零改动面 | pass（按修订 AC-14 语义） | `reports/legacy-regression.log` sha=`sha256:4935358f…`；`design_tests rc=0`、`knowledge_tests rc=0`、`compiler_tests rc=0`、`sha256sum rc=0`；`boundary_diff rc=1` 但差异**仅** `compiler/tests/test_single_impl.py` 3 行新增（0 删除），符合纯增量例外 |
| AC-15 live 报告（非阻塞） | pass | `run --scenario live-world-assisted --live` rc=0；`live-e2e-report.json`：`replay_mode=non_deterministic_model`、`status=skipped`+原因、`cpc=undefined`、`s7_release=not_evaluated`、`denominators/failed_samples/semantic_blind_spots` 齐 |

全量证据：POC `98 tests OK`；16/16 matrix `verify` rc=0；`poc` 下无 `.pyc`/`__pycache__`；`sha256sum -c compiler/fixtures/SHA256SUMS` rc=0。

## 失败项与路由

- 第 1 轮：`test_legacy_regression.py` 回归 runner 的隔离 `PATH` 用了 `Path(sys.executable).resolve()`（venv python symlink 解析后丢 venv site-packages）⇒ `compiler_tests rc=1`（`ModuleNotFoundError: jsonschema`）。分类 `implementation_gap` → 回 builder 修复（改为不 resolve 的 `Path(sys.executable).parent`）。
- 第 2 轮：全绿，无遗留失败项。

## 遗留清扫复核

- 本次范围内无 TODO/FIXME、无 `unittest.skip`、无被 skip 测试、无临时调试日志、无未替换 mock；
- `poc/unified-layer-stack/reports/` 产物为 AC 指定落点（`guards.json`/`legacy-regression.log`/各 matrix 结果/live 报告）；
- 无 `*.pyc`/`__pycache__`；
- 边界目录唯一 diff = `compiler/tests/test_single_impl.py` 纯增量（3 行新增）。
- 备注：`reports/` 当前未列 `.gitignore`（不属本 change 边界目录，归档时由 builder 决定是否入库/忽略）。

## 判定

**PASS**（按修订后 AC-14 语义）。可交 builder 执行 P3 归档（同步产物回主仓 + commit；**不 `git push`**）。
