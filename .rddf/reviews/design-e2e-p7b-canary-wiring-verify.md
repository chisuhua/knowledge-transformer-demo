# design-e2e-p7b-canary-wiring · 验收报告（AC-R9-1 … AC-R9-10）

| 项 | 值 |
|---|---|
| change | `openspec/changes/design-e2e-p7b-canary-wiring/`（proposal + design + tasks） |
| 实现 | commit `355febe`（`feat(p7b): wire domain-side canary tokens into prompt_retry`） |
| 判据来源 | ① 用户口令（按顺序推进并自主切换）/ ② `proposal.md` `## 验收标准` 的 **AC-R9-1 … AC-R9-10**（= `ADR-design-013` §2「P-7b 域侧 canary 串来源」+ AC-R9） |
| 验收路径 | **本地验收**（`rddf rdd-verify --dry-run` ⇒ `No eligible changes to verify (empty queue)`；`.rddf/state/iteration.json` 不存在 ⇒ rdd-verifier skill 前置不成立，走「verifier 产出契约」1–5 步） |
| 已用轮次 | 1（本轮 PASS，无返工） |
| 结论 | **10/10 AC PASS**；无遗留失败项 |

## 1. 验证顺序与总体结果

| 步 | 项 | 命令 | 结果 |
|---|---|---|---|
| 1 | 静态检查（语法/编译） | `python3 -m py_compile` 改动源文件；`openspec validate design-e2e-p7b-canary-wiring --strict` | 源文件编译通过；openspec **valid**（`skip_specs: true`：zero deltas accepted） |
| 2 | 单元测试 | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests --ignore=compiler/tests/live_e2e_test.py -q` | **531 passed, 6 subtests passed**（133.44s） |
| 2 | 域/邻域回归 | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest workflow-transformer/design/tests workflow-transformer/knowledge/tests workflow-transformer/plan/tests workflow-transformer/exec/tests poc/unified-layer-stack/tests -q` | **669 passed, 117 subtests passed**（109.43s） |
| 2 | 夹具校验和 | `sha256sum -c compiler/fixtures/SHA256SUMS` | **7/7 OK**（权威图 / schema 零改动） |
| 3 | 集成 / 端到端 | `test_prompt_retry_canary.py` + `test_canary_tokens.py` 等定向 verbose 跑 | **63 passed, 6 subtests passed**（23.11s，含本地 stub HTTP server 的真实 `llm-api` 后端 CLI 端到端） |
| 4 | 边界与错误路径 | 见 §2 AC-R9-2/6/7/9 的专用用例（11/12 边界、超 3 位 id、非 canary reason、problems 型 L4、空集合、run_dir 复用） | 全 PASS |
| 5 | 遗留清扫复核 | 见 §3 | 通过（无新增遗留） |

## 2. 逐条 AC 判定 + 证据

- [x] **AC-R9-1**（派生集合 ⊆ `hidden_markers`、纯函数确定性、写集按来源排除）— **PASS**
  - 证据：`workflow-transformer/design/tests/test_canary_tokens.py::DerivationSubsetTests` 全 PASS（verbose 输出）：`test_six_roles_derived_is_subset_of_hidden_markers_and_deterministic`（六角色 × `sample/graph.json`：derived ⊆ hidden_markers 且两次相等）、`test_project_role_scope_return_shape_is_unchanged`、`test_same_text_value_excluded_by_source_not_globally`、`test_write_set_excludes_field_source_with_list_index_wildcard`、`test_write_set_wildcard_matches_nested_list_field`、`test_conditional_grant_with_writer_role_counts_kernel_grant_does_not`、`test_kernel_only_fields_are_not_excluded`。
  - 复算（只读探针，verifier 运行）：`specifier hidden=162/derived=47`、`driver 140/64`、`architect 132/57`、`evaluator 99/47`、`author 88/41`、`auditor 196/103`，六者 `subset=True`；样本图 8 个 `CHOICE.options[].consequence` 值在 driver 派生集合中命中 **0**（`[]` 下标通配按来源排除生效）。
  - 载体：`prompt_projection.py::derive_canary_tokens` / `_project_scope_with_entries` / `_write_specs_for_role` / `_source_writable`。

- [x] **AC-R9-2**（资格规则机判 + 门槛锁定）— **PASS**
  - 证据：`test_canary_tokens.py::EligibilityRuleTests` 全 PASS：`test_id_pattern_matches_schema_truth`（`_CANARY_ID_PATTERN` 与 `schema/common.schema.json#/$defs/id.pattern` 逐字相等）、`test_public_id_pattern_and_nonstandard_ids`（`N-1000` / `OPTION-9` 不匹配 id 正则；超 3 位长 id `N-1000-EXTENDED-ID` 入选；`N-001` 排除）、`test_schema_enum_values_are_excluded`（`constraint_break` 16 字符、`proxy_stated` 12 字符均排除；schema 枚举实测 64 个）、`test_length_boundary_11_12_and_min_len_lock`（11 排除 / 12 入选；`_CANARY_MIN_LEN >= 12`；默认参数 == 常量；`min_len=11` 抛 `ValueError`；上调合法）、`test_corpus_collision_is_substring_case_sensitive_one_direction`（`token in corpus` 方向 / 大小写敏感）。

- [x] **AC-R9-3**（碰撞语料构成 + 禁用两面 + 同函数渲染 + 无模块级 kernel import）— **PASS**
  - 证据：`compiler/tests/test_prompt_retry_canary.py`：`test_corpus_contains_rendered_prompt_and_config_without_observations`（语料以 raw 快照开头 = `_prepare_prompt` 渲染字节；含 K1/D1 替换后文本/D2 替换后 `运行：design-1-1；尝试：1`/K2 定界符/配置值 endpoint·scenario_id·stage·role·clock·run_id；不含 `S1_NEED.statement` / `run-fixture` / `raw_output_hash`）、`test_retry_attempt_recomputes_and_carries_k3_block_in_corpus`（两次 attempt 派生调用 == 2；第 2 轮语料含 `<<<RETRY_FEEDBACK>>>`、`<<<END_RETRY_FEEDBACK>>>` 与 `"code"`/`"target"`/`"field"`/`"reason"`/`I1_COVERAGE`）、`test_forbidden_faces_in_corpus_swallow_leak_mutation`（把 `final_output` 并入语料 ⇒ 泄漏被吞 ⇒ rc=0 假绿，证明禁令有判别力）、`test_render_call_shared_by_prepare_prompt_and_prompt_retry`（AST：`_prepare_prompt` 与 `prompt_retry.py` 均调 `render_call`；`prompt_retry.py` 不直调 `render_prompt`、模块级无 kernel import），均 PASS。既有 `test_prompt_retry.py::RetryLoopTests::test_module_has_no_module_level_kernel_import` PASS。

- [x] **AC-R9-4**（`hidden_markers` 语义不变）— **PASS**
  - 证据：`workflow-transformer/design/tests/test_prompt_projection.py`（16 项 PASS）+ `test_failure_marker_safety.py`（6 项 PASS）全绿；`test_canary_tokens.py::test_project_role_scope_return_shape_is_unchanged` 断言返回键集仍为 `{"k2","visible_targets","hidden_markers"}`；`filter_failure_items` / `filter_visible_failures` 代码未改（diff 仅新增 helper 与 `derive_canary_tokens`）。

- [x] **AC-R9-5**（夹具哨兵义务保留 + 写入禁区）— **PASS**
  - 证据：`test_prompt_retry_canary.py::CorpusAndSurfaceGuardTests::test_authority_graphs_carry_no_injected_sentinel` PASS（`sample/graph.json` 与 `case/graph.json` 无 `CANARY` / `LEAK-` 注入；二者在 `compiler/fixtures/SHA256SUMS` 内）；`sha256sum -c compiler/fixtures/SHA256SUMS` 7/7 OK（权威图零变更）；全部端到端夹具图 / `run_dir` 写在 `tempfile.TemporaryDirectory()` 内；`design.md` §2.3 写明义务与禁区。

- [x] **AC-R9-6**（编排层传 tokens + 消费 `failed=True` + `run_dir` 隔离）— **PASS**
  - 证据：`FatalConsumptionTests::test_failed_true_any_reason_is_fatal_without_validate_or_retry`（`validate_graph` 0 次、`produce_failure_items` 若被调用即抛错、`calls == [1]` ⇒ attempts == 1、`PromptRunFatal` 携带任意非 canary reason）、`::test_problems_type_l4_with_all_leaked_false_still_fatal`（台账四行 `leaked=false` + reason 不含 "canary" 仍致命）、`::test_main_returns_one_on_prompt_run_fatal`（`main()` 返回 1 + reason 写 stderr + 无 stdout 摘要）；`WiringE2ETests::test_leak_mutation_in_final_output_fails_l4_and_cli_nonzero`（CLI rc=1、stderr 含 `L4`/`final_output`、`run_started` 仅 1 条、handler 请求 1 次、无 `specifier-2.prompt.txt`、raw 无 K3 块）、`::test_run_dir_reuse_does_not_duplicate_run_started`（同 run_dir 两次 CLI：2 条 `run_started` 的 run_id = `design-1-1` / `design-2-1`，无重名），均 PASS。
  - 载体：`prompt_retry.py::PromptRunFatal` / `build_domain_attempt_fn` / `main` / `_next_invocation_index`。

- [x] **AC-R9-7**（空集合不落行 + 显式记录）— **PASS**
  - 证据：`WiringE2ETests::test_empty_token_set_no_canary_rows_and_stderr_notice` PASS（极小图 + specifier：rc=0、`isolation_canary` 行 0 条、stderr 含固定标记 `CANARY_EMPTY_NOTICE = "canary-empty: derived canary token set is empty; isolation_canary not asserted"`）；kernel 既有 `test_kernel_runner.py::P7bCanaryTest::test_no_canary_tokens_means_no_empty_evidence`（空集合不落伪造 `leaked=false` 行）在 531 passed 内通过；无新增台账字段（`ledger.py` 零 diff）。

- [x] **AC-R9-8**（不新增 CLI 参数 / schema 字段 / 事件名）— **PASS**
  - 证据：`CorpusAndSurfaceGuardTests::test_cli_option_set_is_frozen` PASS（`prompt_retry.py --help` 选项集 == `{--graph,--endpoint,--role,--allowlist,--scenario-id,--stage,--max-attempts,--run-dir,--clock}`）；`git diff HEAD~1 --stat -- workflow-transformer/design/schema compiler/kernel/ledger.py` 为空（schema 与事件名零 diff）；`git diff HEAD~1 -- workflow-transformer/design/prompt_retry.py | grep add_argument` 无变更；`test_kernel_runner.py::ReadSideSurfaceTest::test_ledger_event_names_are_frozen` / `::test_isolation_canary_row_has_no_new_fields` 在全量回归内 PASS；`test_prompt_retry_canary.py` 正例断言 `isolation_canary` payload 键集 == `{role, canary_id, leaked}`。

- [x] **AC-R9-9**（端到端证据：正例零误报 + 泄漏 mutation 必红 + 判别力）— **PASS**
  - 证据：`WiringE2ETests::test_s1_patch_fixture_is_schema_valid_and_nonempty`（`S1_NEED` 经 `graph.schema.json` + registry 校验 0 error；`origin=stated`；新 id `N-005` 不在 case 图；ops 非空；**不是** `{"ops": []}`）、`::test_positive_s1_response_has_zero_false_positive`（本地 stub HTTP 返回该 S1 patch ⇒ CLI rc=0、attempts=1、`isolation_canary` 四行全 `leaked=false`、canary_id 集 == 四个 `non_allowlist:<face>`、派生集合非空）、`::test_leak_mutation_in_final_output_fails_l4_and_cli_nonzero`（`final_output` 含派生后未剔除 token ⇒ `leaked=true`（仅 final_output 面）/ L4 / CLI rc=1）、`::test_unwired_canary_tokens_turns_leak_green`（`derive_canary_tokens` 置空 ⇒ 同泄漏用例 rc=0 且无 `isolation_canary` 行 ⇒ 回假绿，证明「去掉接线必红」）。全部 PASS。
  - 口径说明（如实）：端到端经 `llm-api`（B 后端）+ **本地 stub HTTP server** 的真实 `runner.run()` / CLI 通路；`prompt_retry` 不应用 patch（模块边界），夹具 patch 本身按 graph schema 校验合法。

- [x] **AC-R9-10**（证据新鲜度）— **PASS**
  - 证据：`compiler/tests/test_prompt_retry_e2e.py::RetryE2ETests::test_evidence_artifact_matches_reproducible_run` PASS；`test_prompt_retry_gate.py::RetryGateTests::test_retry_status_is_derived_from_evidence` PASS；verifier 复算 `prompt_golive_gate._evidence_state(ROOT, "design") == ('fresh', '证据新鲜')`、`retry_status == 'enabled'`；`evidence.json` 的 `source_sha256` 26 项（新增 `role_write_allowlist.json` + `design/schema/*.schema.json` 12 个文件）与 `EVIDENCE_SOURCES` 覆盖自锁测试一致。

## 3. 遗留清扫复核

| 项 | 方法 | 结果 |
|---|---|---|
| 新增 TODO / FIXME / `breakpoint` / `pdb` / `skipTest` / `@unittest.skip` | `grep -nE 'TODO\|FIXME\|XXX\|breakpoint\(\|pdb\|skipTest\|@unittest.skip'` 扫改动源/测试文件 | **none** |
| 新增临时调试日志 | 扫 `prompt_projection.py` / `runner.py` 的 `print(` | `runner.py` 的 5 处均为既有 CLI 输出（`main()` 的 stdout 摘要 / stderr 报错），**非本次新增**；`prompt_projection.py` 无 |
| 注释掉的代码 / 半截实现 | 通读 `git diff HEAD~1` 全量 diff + 新测试文件 | 无；`PromptRunFatal` / `CANARY_EMPTY_NOTICE` / `_next_invocation_index` 均有调用点与测试 |
| 未替换的 mock | 扫新测试 | 仅本地 `HTTPServer` stub（与既有 `test_prompt_retry_cli.py` 同款），无遗留 mock |
| 被 skip 的测试 | 全量 pytest 输出 | 0 skipped |
| 生成物 / 越界写入 | `find ... __pycache__` 已清理；`git status --short` | 工作树干净；权威图 `sha256sum` 7/7 OK |
| 文档/契约同步 | `openspec validate --strict`；tasks 勾选 | valid；`tasks.md` **10/10** 已勾；`design.md` 状态 = 已实施 |

## 4. 失败项与路由建议

- 无。10/10 AC PASS，无需打回 builder / planner。
- 备注（非阻塞）：`prompt_retry.py` 的注入契约由 3 参扩为 `run_one(attempt, k3, scope, graph)`（既有 4 处测试替身已同步），已在 `design.md` §4 偏差 #1 留痕。
- 备注（非阻塞）：ADR-013 / ADR-002 的「关联 change / AC 映射」回填属 architect 角色收口（本 change Out of Scope），后续由 architect 完成。

## 5. 复核命令（可重跑）

```bash
env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests --ignore=compiler/tests/live_e2e_test.py -q
env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest workflow-transformer/design/tests workflow-transformer/knowledge/tests workflow-transformer/plan/tests workflow-transformer/exec/tests poc/unified-layer-stack/tests -q
sha256sum -c compiler/fixtures/SHA256SUMS
openspec validate design-e2e-p7b-canary-wiring --strict
```
