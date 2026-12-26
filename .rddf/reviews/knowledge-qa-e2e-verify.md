# 验收报告 · knowledge-qa-e2e（第 2 轮 · 复验通过）

> **判据来源**：`openspec/changes/knowledge-qa-e2e/proposal.md` § Acceptance（V1–V15）；
> 对应 `ADR-knowledge-001` AC1–AC6、`ADR-compiler-002` AC3/AC5。
> **验收对象**：worktree `/workspace/main/knowledge-tranformer/.rddf/wt/knowledge-qa-e2e`，
> 分支 `openspec/knowledge-qa-e2e`，**HEAD = `4959f37`**（含 merge `4f502c0` ← master `545e943`），
> **BASE = `50a04f4`**。
> **分流判定**：未走 `rdd-verifier` skill —— `rddf rdd-verify --dry-run` 仍返回 `No eligible changes`
> （`tasks.md` 仅剩 Task 16 未勾；`.rddf/state/iteration.json` 不存在；P3 archive gate 未触发）
> ⇒ 走本地验收（角色内建 1–5 步）。
> **判定**：**通过（ac-pass）** —— 无阻塞项。
> **已用轮次**：**2 / 3**（第 1 轮 ac-fail → builder 修复提交 `ef071b7` + architect 补齐真源 `545e943` / 合并 `4f502c0` + design deferral 更新 `4959f37` → 本轮复验）。

---

## 1. 编译 / 静态检查

| 判据 | 命令（workdir = worktree） | 结果 |
|---|---|---|
| 语法告警（compiler） | `python3 -W error::SyntaxWarning -m unittest discover -s compiler/tests` | ✅ 351 tests OK |
| 语法告警（knowledge） | `python3 -W error::SyntaxWarning -m unittest discover -s workflow-transformer/knowledge/tests` | ✅ 61 tests OK |
| openspec 结构 | `openspec validate knowledge-qa-e2e` | ✅ valid（`skip_specs: true`） |
| pyflakes（本次新增/修改文件） | `python3 -m pyflakes workflow-transformer/knowledge/*.py examples/knowledge-e2e/*.py compiler/tests/test_knowledge_*.py` | ✅ 无输出（第 1 轮 8 条告警已清零） |
| pyflakes（`test_prompt_rollout_gate.py`） | 同上（含该文件） | ⚠️ 4 条告警（与 BASE 相同，非本次引入，不在本 change 范围） |

## 2. 单元测试与回归

| 套件 | 结果 | skip（`-v`） |
|---|---|---|
| knowledge | ✅ 61 tests OK（第 1 轮 46 → +15） | 0 |
| compiler | ✅ 351 tests OK（第 1 轮 327 → +24；BASE 295） | 0 |
| design | ✅ 164 tests OK | 0 |
| plan | ✅ 21 tests OK | 0 |
| exec | ✅ 16 tests OK | 0 |
| 字节守卫 | ✅ `sha256sum -c compiler/fixtures/SHA256SUMS` 7/7 OK | — |
| 用例数不低于基线 | ✅（compiler 351 ≥ 295；其余套件与 BASE 一致） | — |
| 无新增 skip | ✅ 全部套件 skipped=0（BASE：0） | — |

## 3. 集成 / 端到端

**示例层（真跑）**：`PROJECT_CLOCK=1970-01-01T00:00:00Z` 下对 3 个夹具执行 `harness.run_case`
（`RUNS_ROOT` 重定向到 `/tmp/opencode/r2-kg-runs`）：

```
doc-multi => ok sessions= 2   replay byte-equal: True | snapshot: True
doc-single => ok sessions= 1  replay byte-equal: True | snapshot: True
doc-unanswerable => ok sessions= 1  replay byte-equal: True | snapshot: True
```

- 三夹具均收敛 `ok`；证据目录含 `input_snapshot.json` / `raw/*.txt` / `events.jsonl` / `graph.json`；
- 录播重放（`replay_recording`：input_snapshot + events.jsonl accepted ops + raw/）与记录 `graph.json` **逐字节一致**（无 LLM 调用）。

**live 运行器**：
- `python3 examples/knowledge-e2e/run_live.py --list` → exit 0，列出 3 个 case ✅
- 缺凭据（四变量均未设）→ stderr 报 `live example requires credentials; fail (not skip). missing: ...`，exit 2 ✅
- **live 凭据注记**：本环境无 `E2E_LLM_*` 凭据 ⇒ 真实模型调用路径**未执行**（按要求：缺凭据 fail-not-skip，不作为 CI 依赖）。live 路径已接线至内核 `llm-api` 后端（`harness.make_live_answerer` / `_call_live_model`），本轮仅做静态核对（`--list` / 缺凭据分支）。

## 4. 逐条判定（V1–V15）

| 判据 | 判定 | 证据 |
|---|---|---|
| **V1** 内核/design 零改动 + 只新增目录（tracked + untracked 两侧） | ✅ 通过 | `git diff --name-only 50a04f4...HEAD -- compiler/kernel workflow-transformer/design compiler/domains/design` 空；`git ls-files --others --exclude-standard -- ...` 空；变更限于 3 个新增目录 + `compiler/tests/**` + `compiler/fixtures/{README.md,SHA256SUMS}` + `README.md` + `openspec/changes/knowledge-qa-e2e/**` + `.rddf/plans/knowledge-qa-e2e.md`，另含 architect 合入的 `docs/architecture/knowledge-e2e-predicates.md`（`545e943`，V2b deferral 收口，非实现代码） |
| **V2a** 每条谓词正例+定向反例（①–⑥） | ✅ 通过 | `workflow-transformer/knowledge/tests/test_validate.py`：KG0–KG5 正/反例（`base_graph()` 一处变异、公开入口 `validate_stage`/`validate_graph`、精确码 + 非目标码断言）；反例表在 `tasks.md` §V2a；**⑥ 反向自检** `ReverseSelfCheckTests::test_kg0_ingest_reverse / test_kg0_ambiguous_reverse / test_kg1_reverse / test_kg2_reverse / test_kg3_reverse_text_containment / test_kg4_reverse / test_kg5_reverse` 全部 ok（错实现 ⇒ 反例断言必 AssertionError） |
| **V2b** KG4 专属反例 + 文本包含对抗 | ✅ 通过 | `test_kg4_out_of_scope_but_exists_and_verbatim`（p2 存在不在 C_q、quote 取自 p2 ⇒ 仅 `KG_CITATION_OUT_OF_SCOPE` 红，KG2/KG3 绿）；`test_kg3_text_containment_adversarial`（quote 取 p2 但 passage_id=p1 ⇒ 仅 `KG_CITATION_NOT_VERBATIM` 红）；真源 §12 已含「KG4 专属反例（候选集闭包判别力）」行 + 改名「文本包含判定守卫（KG3 逐字口径）」（`docs/architecture/knowledge-e2e-predicates.md:238-239`，oracle+critic APPROVE，见 `.rddf/reviews/knowledge-e2e-predicates-s12-kg4-counterexample.md`） |
| **V2c** KG5 反例 + 误拒阴性对照成对 | ✅ 通过 | `test_kg5_two_answers_same_question`、`test_kg5_answer_without_in_edge`、`test_v2c_unanswerable_empty_candidates_all_green`（全绿）、`test_v2c_same_graph_answered_is_kg1_red` |
| **V3** 模型不能引入外部文档 | ✅ 通过 | 域包契约：`test_knowledge_domain_contract.py::test_v3_write_allowlist_scope / test_v3_protected_fields_cover_required / test_v3_read_scope_narrows_to_candidates` ok；**示例层 canary 断言**：`test_knowledge_example_harness.py::CanaryTests`（`test_reject_doc_node`、`test_reject_passage_and_question_nodes`、`test_reject_contains_edge`）ok ⇒ 模型输出 DOC/PASSAGE/QUESTION 节点或 contains 边被拒（`patch_invalid`，图未变） |
| **V4a** K3 重试反馈块字节级断言 | ✅ 通过 | `test_knowledge_example_harness.py::RetryTests::test_v4a_k3_feedback_bytes_attempt_and_clean_final` ok：第 1 轮逐字不匹配 → 第 2 轮 prompt 字节含 `attempt: 2` + `failure_feedback` + 四键（code/target/field/reason）且逐键非空 + `KG_CITATION_NOT_VERBATIM`；attempt 递增 [1,2]；K2 候选集外片段 id 不出现；修正后终态 KG0–KG5 全 pass；`test_prompt_projection.py::test_render_prompt_*` |
| **V4b** 两类不可修各自分类 | ✅ 通过 | `test_v4b_retry_exhaustion_validation_failure_keeps_distribution`（持续错误摘录 ⇒ `validation_failure`，sessions=3，`KG_CITATION_NOT_VERBATIM` 计数 ≥3，failure_items 四键非空）；`test_v4b_config_error_zero_sessions`（0 问题 ⇒ `config_error`，sessions=0，answerer 未调用）；`test_v4b_ingest_defect_internal_error_zero_sessions`（重复 contains ⇒ `internal_error` / `KG0_INGEST_AMBIGUOUS`，sessions=0）；`run_live.py` live 路径已接线（内核对 `llm-api` 后端） |
| **V5** 对抗路径只判形态 / 盲区登记 / 越界码真图 | ✅ 通过 | 形态判据测试同 V2c/V2b；盲区显式登记在真源 §10（含「误拒是本域已接受的代价」「不可见」）；越界码由「存在但不在候选集」真图构造（`test_kg4_out_of_scope_but_exists_and_verbatim`）；未将误拒写成已证明拒答正确 |
| **V6** 不可机判项的机械守卫 | ✅ 通过 | `compiler/tests/test_knowledge_no_proxy_metrics.py`：词表扫描 + **AST 守卫**（`scan_ast`）+ 红/绿测试（`test_ast_red_on_proxy_metric_identifier` / `test_ast_green_on_clean_code`）+ 反向自检（`test_reverse_self_check_text`）+ **文档断言**（`test_truth_source_blind_spot_registration_in_place`：真源 §10 含「盲区登记」「显式盲区」「语义支持」「误拒」「不可见」）；knowledge 实现与 harness 均无命中 |
| **V7** 登记档位与门禁边界 | ✅ 通过 | `DOMAIN_TABLE["knowledge"]` 仅 `manifest` 一项（`test_domain_gate_registry.py::test_knowledge_registers_manifest_only` ok）；`test_prompt_rollout_gate.py::test_undeclared_domains_are_not_a` 现含 `knowledge`（五项全 N/A + 理由含「未声明 go-live」）；`test_knowledge_active_scenario_is_rejected`（置 active ⇒ active_gate_violations 报 `knowledge/...`）；运行态手工复核：`domain_matrix(ROOT,"knowledge")` 五项全 N/A、`reasons` 全含「未声明 go-live」、`active_gate_violations(ROOT)==[]`；登记行无 KG 判定谓词（`test_domain_gate_registry.py::GateAbsorbsNoDomainPredicateTests` ok） |
| **V8** 投影 / 哈希链 / stale / fail-closed / 接缝字段 | ✅ 通过 | `test_project.py`：`test_hash_chain_recomputable_per_question`（逐题条目哈希可复算、inputs 对齐）；`test_fail_closed_*`（缺 citations/refusal_reason/start）；`test_mark_stale_after_upstream_change` + `test_mark_stale_only_affected_question`（上游变化 ⇒ stale；未受影响题 fresh）；`test_sentinel_seam_fields_pass_through`（哨兵 start=7/end=13 逐字段透传、候选集逐项相等、台账含摘录/片段 id/区间/拒答理由列、`documents_digest` 透传）；`test_unanswerable_refusal_reason_passes_through` |
| **V9** 图外对账与三类重放 | ✅ 通过 | `test_reconcile_input_snapshot_ok_and_tamper_red`（快照原始字节哈希 vs 图内 DOC.sha256；篡改后报违规；图内 KG0 仍绿；图内 sha 被改也报）；`ReplayTests`：`test_recording_replay_is_byte_identical_without_llm`（录播重放逐字节一致）、`test_recording_replay_requires_snapshot_and_raw`（缺快照/raw 被拒）、`test_projection_replay_scope_normalized_equal`（投影重放规范化相等、无 `created_at` 字节承诺）、`test_live_rerun_compares_predicate_results_only`（答案文本不同但 KG0–KG5 判定一致）；`ExampleCasesTests::test_all_example_cases_converge` 断言证据目录含 `input_snapshot.json` |
| **V10** 坐标口径守卫全表 | ✅ 通过 | `test_validate.py::CoordinateTests`：CRLF+行尾空格绿、全角 vs 半角空格红、NFC vs NFD 红、组合字符绿、emoji 绿、JSON 转义绿、空 quote 红、单字符/纯标点绿、quote==全文绿、跨片段红、同文多处绿、两文档同文绿、重叠/覆盖不全绿 |
| **V11** S2 阶段契约 + 单题/全图求值范围 | ✅ 通过 | ② `test_kg5_single_scope_only_out_edge_count` + `test_kg5_whole_scope_catches_unanswered_question`；① `StageContractTests`：`test_one_answer_one_edge_passes`、`test_zero_answer_violates`、`test_two_answers_violate`、`test_two_incoming_edges_violate`、`test_harness_phase_contract_missing_classification`（harness 路径分类 `phase_contract_missing`） |
| **V12** 域包契约测试 | ✅ 通过 | `test_knowledge_domain_contract.py`：4 项集合+prompts、无 design 专属键、`load_runtime_manifest` 校验（domain=knowledge/draft）、lockfile；`test_prompt_manifest.py::test_all_registered_domain_lockfiles_have_history_baseline`（登记集合含 knowledge，lockfile 已提交） |
| **V13** `KG*` 定义式唯一性守卫 | ✅ 通过 | `test_knowledge_predicate_source.py`：`test_doc_side_no_definition_copy_outside_truth`、`test_reverse_self_check_detects_synthetic_copy`（真实调用 `scan_text_for_marker`）、`test_guard_goes_red_on_real_docs_tree_copy`（临时 docs 树放合成副本 ⇒ 命中）、`test_scan_scope_excludes_code_for_doc_guard`（`.py` 中同形文本不扫出）、`test_impl_side_kg_number_set_matches_truth_table`（实现侧 KG 编号集合 == 真源总表 KG0–KG5） |
| **V14** schema 字节守卫落点 + 反向测试 | ✅ 通过 | `compiler/fixtures/SHA256SUMS` 含 knowledge schema 原件行 + `compiler/fixtures/README.md` 第 3 行登记；`test_knowledge_schema_guard.py::test_sha256sums_contains_knowledge_schema_original`、`test_no_schema_copy_in_examples_or_fixtures`、`test_reverse_detects_copy`（temp 树分别放 examples/compiler fixtures 副本 ⇒ `has_copy_under` 报出）、`test_reverse_original_path_not_flagged`（原件不被误报） |
| **V15** 命令与基线 + 文档同步 | ✅ 通过 | ① 四套测试+字节守卫全绿，用例数 351≥295，skip=0；② 缺凭据 fail-not-skip 已验证（exit 2）；③ 文档：根 `README.md` §3 目录地图已更新；两篇 ADR 的关联 change / AC 映射已存在（`docs/adr/ADR-knowledge-001...:12-13`、`ADR-compiler-002...:12-13`）；真源 §12 的 KG4 专属反例已补齐（`docs/architecture/knowledge-e2e-predicates.md:239`，经 `4f502c0` 合入分支）；`design.md` §5 三个 deferral 均标 **已闭合** |

## 5. 第 1 轮失败项闭合核对

| 第 1 轮失败项 | 闭合证据 |
|---|---|
| 3 个 `case.json` docs 路径错误（端到端失败） | 路径改为 `../../docs/...`；§3 三夹具均 `ok`，录播重放逐字节一致 |
| V4a 缺失（无 prompt 渲染 / fake answerer 不产生 K3 失败 / 无测试） | `prompt_projection.render_prompt` + `RetryTests::test_v4a_*` 通过 |
| V4b 缺失（无分类测试 / live 未接线） | `test_v4b_*` 三项通过；`run_live.py` 实现 `--list/--case/--all/--promote-evidence` 并接内核 `llm-api` 后端 |
| V3 示例层 canary 断言缺失 | `CanaryTests` 3 项通过 |
| V6 缺 AST / 缺文档盲区断言 | AST 红绿测试 + `test_truth_source_blind_spot_registration_in_place` 通过 |
| V7 knowledge 专属断言缺失 | `test_knowledge_registers_manifest_only`、`test_undeclared_domains_are_not_a`（含 knowledge）、`test_knowledge_active_scenario_is_rejected` 通过 |
| V8 缺 stale / 缺哨兵式接缝断言 | `project.mark_stale` + `test_mark_stale_*`、`test_sentinel_seam_fields_pass_through` 通过 |
| V9 缺对账 / 重放 | `reconcile_input_snapshot` + `test_reconcile_input_snapshot_ok_and_tamper_red`、`ReplayTests` 4 项通过 |
| V11 缺阶段契约测试 | `StageContractTests` 5 项通过 |
| V2a⑥ / V13 / V14 反向自检缺失或空转 | `ReverseSelfCheckTests` 7 项 + V13/V14 真实调用守卫的反向测试通过 |
| V15③ 真源 §12 KG4 反例缺失（architect deferral） | architect 提交 `545e943`（oracle+critic APPROVE）→ `4f502c0` 合入；`design.md` §5 标已闭合（`4959f37`） |
| 遗留清扫（pyflakes 8 条告警） | 新增/修改文件 `pyflakes` 无输出 |

## 6. 遗留清扫结果

| 项 | 结果 |
|---|---|
| TODO / FIXME / HACK | 新增范围内无命中 |
| 被 skip 的测试 | 全部套件 skipped=0；新增测试无 skip |
| 临时调试输出 / pdb / breakpoint | 无（仅 `run_live.py` CLI print） |
| 注释掉的代码 | 无 |
| 未替换的 mock | `default_fake_answerer` 为离线桩（显式命名/文档）；live 路径已接线 |
| 临时 fallback | `PROJECT_CLOCK` 环境变量注入（登记偏离，见 `knowledge-e2e-projections.md` §3.1）；无其他兜底 |
| 非阻塞观察 | `examples/knowledge-e2e/prompts/` 为空目录（未入 git；域模板在 `compiler/domains/knowledge/prompts/templates/`）；`test_prompt_rollout_gate.py` 4 条 pyflakes 告警为 BASE 既有 |

## 7. 已用轮次

2 / 3（第 2 轮复验通过）。

## 8. 归档门补记（rdd-verifier skill）

- Task 16 勾选（commit `94f85ce`）后 `rddf rdd-verify --dry-run` 列出 `knowledge-qa-e2e`（分流三条件命中）。
- 按 `rdd-verifier` skill 的 LLM Verification Protocol 执行：20 条 AC（V1–V15，含 V2b 子项展开）全部 `pass`，
  写出 `.rddf/state/verifier/.ac-verdict-knowledge-qa-e2e.json`（`codebase_commit=94f85ce…`、`verification_state=passed`、`failed_acs=[]`）
  与 `.rddf/state/verifier/.ac-verification.jsonl` 审计行。
- `rddf rdd-verify` 消费缓存：`aggregate exit 0 (states: ['passed'])`；loop 状态
  `.rddf/state/verifier/knowledge-qa-e2e.json` → `route=archive-ready`、`codebase_commit_at_last_run=94f85ce…`。
- 说明：`.rddf/state/iteration.json` 在本仓不存在 ⇒ `archive_gate` 的 verifier 契约元数据仍走 legacy fallback 告警（与前一 change 同形态）；verdict cache 已就位。
