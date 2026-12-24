# unified-layer-stack-poc · 验收报告（verifier · 审计修复后重验）

- 日期：2026-12-24
- 变更：`openspec/changes/archive/2026-12-24-unified-layer-stack-poc/`（已归档包；AC 合同**未变**）
- 工作树：主仓 `master`（`poc/unified-layer-stack/` 原地修复；归档 worktree/branch 见「遗留」段）
- 判据来源：improvement `## Acceptance` AC-1–AC-15（planner 修订版 AC-14，feedback-20261224-001）+ 归档 `proposal.md` 的 AC 清单逐条字段要求
- 已用轮次：**3**（第 1 轮：回归 runner 隔离 PATH 丢 venv site-packages → `implementation_gap`；第 2 轮：全绿但**属漏检**；第 3 轮：审计修复后重验 ⇒ 本报告）

## 更正声明（必读）

**第 2 轮的 `PASS` 结论作废。** 归档后的一致性审计发现 6 项 P0 缺口，第 2 轮验收**未逐条核对
AC 必填字段的位置与断言**，因此给出的是**假阳性**。本报告是修复后的**第 3 轮重验**：

- 实现侧已把 6 项 P0 全部补齐（提交见本报告「修复清单」段）；
- AC 合同（`proposal.md` / `design.md`）**未改** ⇒ 本轮**不需要 reopen，也不需要开 follow-up change**：
  变的是实现向已归档 AC 的**符合度**，不是合同本身；
- 归档记录（`.rddf/improvements/unified-layer-stack-poc.md` 状态行、`.rddf/roadmap.md` 行、
  `.rddf/improvement-approved.md`）已同步为本轮实测数据。

## 逐条判定（均带工具证据）

| AC | 判定 | 证据 |
|---|---|---|
| AC-1 守卫集/单实现 | pass | `poc/unified-layer-stack/reports/guards.json`：9 条守卫 `positive_rc=0` 且 `mutant_detected=true`；`scan_hash` 复算一致；`compiler/tests/test_single_impl.py` 边界扫描全绿（16 tests OK） |
| AC-2 层契约/Gate/位图 | pass | `--matrix LAYER` rc=0；`capability_bitmap` 七位全 true；`layer_bits`：L3@0.3/0.49 ⇒ false、L3@0.5 ⇒ true、L1@0.3/0.49 ⇒ false（`lightweight_replay`）、L1@0.5 ⇒ true；`l3_low_gate_assess` = `not_compiled/None`；`dspec_activation`：0.3/0.49 ⇒ `model_role_gate_below_threshold`、0.5 ⇒ allowed；`manifest_declared_models` = `["D-AUTH","D-EVAL","D-SPEC"]`（`C*` 恰为 manifest 声明集合） |
| AC-3 候选状态链 | pass | `--matrix CAND` rc=0；`choice_status=pending`、`adr_status=proposed`、`adr_approved_by=self`、`no_preselected_option_error=no_preselected_option`、`entered_l5=false` |
| AC-4 提议污染 T=∅ | pass | `--matrix POLLUTION` rc=0；三条分支：clean（`T=∅`、`D-WORLD-PROPOSE` 调用 0、写/读事件 0、`handoff_publishable=true`、`release_present=true`）、generated_unread（`hypothesis_draft`、调用 1、禁止锁定与 release）、injected_only（仅注入 ⇒ 同样 `hypothesis_draft`、禁止发布）；顶层必填字段与主用例一致 |
| AC-5 路线 C | pass | `--matrix ROUTEC` rc=0；三类互斥终态（`draft/diagnostics.json` / `release/release-manifest.json` / `quarantine/failed-staging-*/QUARANTINE.json`）；`max_attempts_exhausted`（3 attempts）与 `no_actionable_feedback` 两个停机用例均命中；失败分支 `release_present=false` |
| AC-6 证书双叶/确定性 | pass | `--matrix CERT` rc=0；`pure_doc_closed=closed`、`and_satisfied=closed`、`and_expired_invalidates_route=open`（`required_premises` 保留 `w1=invalid`，同快照对照命题 `p2` 仍 `closed` ⇒ 失效只限所属 AND 路径）、`w1_supported=supported`、`w3_assumed=assumed`、`expired=open`、`not_compiled` ⇒ `availability=not_compiled/grade=None`、`cycle=open`；`shuffled_order_identical=true` |
| AC-7 攻击四分支/world_conflict | pass | `--matrix ATTACK` rc=0；①无攻击 ⇒ `closed`（不被空攻击集降级）②两条弱反驳 ⇒ `supported`（合计只降一级，`unresolved_rebuttal_count=2`）③同强度反驳 ⇒ `conflicted` + 双方证人齐 ④`base_support=open` ⇒ `grade=open`（**非** conflicted）、`unresolved_rebuttal_count=1`、`unresolved_world_conflict_count=0` 且带「未求值」标记；`--matrix WCONFLICT` rc=0：图内 `world_conflict` 边与冲突索引命中均 `unsupported_conflict_type`、控制目标 `closed` |
| AC-8 策略/纯函数/审计 | pass | `--matrix POLICY` rc=0；`allow_external` 开/关 ⇒ `assessment_input_hash`、`result_hash`、`usage_id` 三者**互不相同**（策略进入评估输入与审计键）；`trace_keys` 含 `assessment_input_hash` 与 `proposition_policy_ref`；`assess` 纯函数由 AC-1 守卫 `assess_pure_io_time`（AST + 运行时探针 + 跨环境字节一致）覆盖 |
| AC-9 Store/RuleBinding | pass | `--matrix STORE` rc=0；`store_dirs` 精确 7 目录集合；`binding_schema_error_code=SchemaError`（未知顶层键在 schema 阶段硬拒） |
| AC-10 失败/重放/隔离 | pass | `--matrix FAILURE` rc=0：`release_present=false`、失败现场 `quarantine/failed-staging-check_handoff`（`loop_stop_reason=publishable_candidate_found` 与 `staging_failure_reason=handoff_approved_by_broken` 正交）、`bare_artifacts_in_run=[]`（run 内无裸 `handoff.json` / `draft/graph.json` / `draft/artifacts/`）；`--matrix REPLAY` rc=0：同一冻结输入两次装配 `envelope_hash` 字节一致（`replay_identical=true`）；`tests/test_replay.py` 跨进程/跨 `PYTHONHASHSEED`/`TZ`/`LANG`/cwd 字节一致 + usage 幂等 1 条记录 |
| AC-11 UL 真源/义务全集 | pass | `--matrix UL` rc=0；`UL1–UL6` 6 行正例全 pass + 定向变异各自报出具体码；`obligation_variants` 8 条（缺失/重复/unknown/error/伪 N/A ⇒ 必红；合法 N/A 排除 ⇒ 仍绿；弱反驳与世界纯证书 ⇒ 不可锁）逐条命中期望 |
| AC-12 因果可证伪 | pass | `--matrix CAUSAL` rc=0；M0/M1/M2 **同一** `candidate_graph_hash`；`m0_release_present=true`、`m1_release_present=true`、`m2_release_present=false`（`m0_m2_publish_flips=true`、`m0_m2_assess_differ=true`）；M2 `candidate_native_chain_green=true` ⇒ **候选本身全绿、只因知识规则被拦**；阴性对照 `unrelated_mutation_keeps_decision=true`；四处单点失败注入（`validate`/`check_artifacts`/`check_ledgers`/`check_handoff`）全部 `release_present=false` + 失败现场进 quarantine；发布终态：`release/` 文件集合与 `examples/design-e2e/evidence/vertical-slice-20261220/notes-offline` 的原生终态集合**逐项相等**（14 项）、发布后对 `release/` 再跑未修改 `check_handoff` rc=0、`handoff.schema.json` 校验通过、`s7_release=not_evaluated` 只在 `release-manifest.json`（原生 `handoff.json` 内不含 `s7_release`/`not_evaluated`，`approved_by=self`） |
| AC-13 P7/变异环 | pass | `--matrix P7` rc=0（`unsupported_choice_set`、`staging_entered=false`、`release_present=false`）；`--matrix MUTATE` rc=0，7 个变异场景逐条命中期望：近阈值跨点翻转、远阈值不变、撤回无关规则不变、撤回唯一 AND 支撑规则 ⇒ `missing_constraint_result`、新增 scope 不适用同名规则 ⇒ 不变且 N/A 回执独立记录、W1→W3 ⇒ `supported`→`assumed` 且默认门禁转草稿、检索池词面干扰不变 |
| AC-14 非 live 回归/零改动面 | pass | `poc/unified-layer-stack/reports/legacy-regression.log`：design_tests rc=0、knowledge_tests rc=0、compiler_tests rc=0、sha256sum rc=0、boundary_diff rc=0（边界目录**零 diff**）；摘要行取 unittest 的**最后一行结果**（stderr 优先，单行化） |
| AC-15 live 报告（非阻塞） | pass（skipped） | `run --scenario live-world-assisted --live` rc=0；`live-e2e-report.json`：`replay_mode=non_deterministic_model`、`status=skipped` + `skip_reason`、`cpc=undefined`、`s7_release=not_evaluated`、`denominators`/`failed_samples`/`semantic_blind_spots` 齐；**已知残留显式登记**：`known_residuals` 含 `live_backend_not_wired_in_poc`、`live_backend_wired=false` |

**全量证据**：POC `119 tests OK`（原 98）；16/16 matrix `verify` rc=0；AC-14 五条命令全 rc=0；`poc` 下无 `.pyc`/`__pycache__` 残留于受检目录；边界目录零 diff。

## 第 2 轮审计的 6 项 P0 → 本轮闭合情况

| P0 | 缺口 | 闭合方式（本轮修复） |
|---|---|---|
| 1 | AC-12 M1 实际不发布（`claim_map` 与图节点不匹配 ⇒ `assess` grade=open ⇒ `proposition_not_lockable`） | 修正知识夹具：命题 `p1` 的文档叶 `c1` 进入图（`premises`）且在 `claims_projection` 有记录 ⇒ M1 可授权可发布；矩阵断言新增 `m1_release_present` / `m1_publishable` |
| 2 | `UnifiedRunEnvelope` 整块缺失 | 新增 `gate.py::build_unified_run_envelope`（顶层键封闭、`envelope_hash`、`telemetry` 出哈希域）+ `orchestrator.py::build_run_envelope`（D11 落点）+ `tests/test_envelope.py`；矩阵（CAUSAL/REPLAY）落真实 envelope |
| 3 | AC-12 native chain 未接线（合成哈希） | 新增 `unified_layer_poc/native_chain.py`：跑未修改的 7 条原生命令、真实 staging→release 原子提升、真实 quarantine、真实 manifest/handoff 字节哈希；`tests/test_native_chain.py` 覆盖 |
| 4 | AC-2 L1 Gate=0.3 语义缺失 | `GATE_THRESHOLDS[L1]=0.5`；新增 `lightweight_replay` 分支（0.3≤Gate<0.5 只回放、bit=false、不生成新抽取编译位）与 `model_role_activation`/`assert_model_role_allowed`（Gate<0.5 拒 `D-SPEC`）；`C*` 枚举固定为 manifest 声明集合 |
| 5 | AC-4/5/6/7/8/11/13 必填字段嵌套在 `cases[]`；缺 required cases | 各矩阵顶层补齐 AC 必填字段（取自主用例，`primary_case_id` 标注，顶层与主用例逐字段一致，由 `tests/test_matrices.py` 断言）；补齐 CERT 的 AND/过期前提、ATTACK 四分支（含两条弱反驳）、ROUTEC 的 `max_attempts_exhausted`/`no_actionable_feedback`、MUTATE 的 7 个场景、POLLUTION 的 `D-WORLD-PROPOSE` 调用计数、UL 的 8 条义务/可锁变异 |
| 6 | 先前 verifier PASS 属漏检 | 本报告为更正后的第 3 轮重验；逐条 AC 重新核对必填字段位置与断言 |

## 修复清单（本次改动落点）

- `unified_layer_poc/assess.py`：新增 `compute_assessment_input_hash()`（design.md §D5 落点），`assess()` 改走该唯一入口。
- `unified_layer_poc/layers.py`：L1 Gate 阈值与轻量回放、模型角色激活判定、`C*` 枚举。
- `unified_layer_poc/gate.py`：`UnifiedRunEnvelope` 构造与哈希（§3 落点）。
- `unified_layer_poc/orchestrator.py`：run 级 envelope 装配（D11 落点）+ `knowledge_gate_identifier()`。
- `unified_layer_poc/native_chain.py`（新）：真实原生命令链、单点失败注入、staging→release / quarantine、example 终态对齐、原生 schema 校验。
- `unified_layer_poc/recompile.py`：`failure_sequence`（逐 attempt 演化）+ `no_actionable_feedback` 停机。
- `unified_layer_poc/matrices.py`：全部矩阵的必填字段、required cases、知识夹具修正、真实发布证据。
- `unified_layer_poc/live_report.py`：`known_residuals` + `live_backend_wired`（AC-15 残留显式登记）。
- `unified_layer_poc/adapters/design.py`：输出哈希前的**路径别名归一化**（绝对路径不得进入哈希域）。
- `tests/`：`test_envelope.py`（新）、`test_native_chain.py`（新）、`test_layers.py`、`test_matrices.py`、`test_live_report.py`、`test_legacy_regression.py`（摘要取最后一行结果、单行化）。
- `tests/fixtures/matrices/candidate_graph.json`：候选图改为**可过原域全套校验**的真实设计图（pre-gate 态：CHOICE `pending`/无 `chosen`、ADR `proposed`/`approved_by=self`）。
- `.gitignore`：`poc/unified-layer-stack/reports/`（验收产物不入库）。
- `.rddf/plans/unified-layer-stack-poc.md`：修 Task 8 标题漂移 / Task 13 Step 1 的 `assertEqual(returncode,0)` / Task 1 Step 3 的「默认 registry 为空」三处表述漂移。

## 失败项与路由建议

- 本轮**无遗留失败项**：15 条 AC 全部 pass（含 AC-15 非阻塞层按 `skipped` 记）。
- 第 2 轮的唯一失败项（回归 runner 隔离 PATH 丢 venv site-packages）已在第 1 轮修复且本轮复验通过。

## 遗留清扫复核

- 本次范围内：无 TODO/FIXME、无 `unittest.skip`、无被 skip 测试、无临时调试日志、无未替换 mock；未使用 import 已清（`matrices.py`/`store.py`/`ul.py`/`test_assess.py`/`test_matrices.py`）。
- 守卫 `poc_no_native_predicate_copy` / `boundary_diff_zero` 仍全绿（新代码未引入原域判定副本，未触碰边界目录）。
- `reports/` 产物为 AC 指定落点，已加入 `.gitignore`（不入库）。

## 已知残留（不在本轮范围）

1. **未 `git push`**：全部改动仍在本地 `master`（领先 `origin/master` 9 个提交）⇒ 待用户确认后推送。
2. **AC-15 live 后端未接线**：`RDDF_LIVE=1` 仍固定 `skipped`（已显式登记在 `known_residuals`）。
3. **归档 worktree/分支已清理**（用户 2026-12-24 确认）：`.rddf/wt/unified-layer-stack-poc` 与分支
   `openspec/unified-layer-stack-poc` 已删除。清理前取证：分支无 master 未含的提交；
   worktree 未提交的源码改动已全部在 master（`compiler/tests/test_single_impl.py` 与 master
   逐字节相同、`design.md`/`proposal.md` 逐字节相同、归档前 `tasks.md` 保留为
   `tasks.md.archived-snapshot`）；唯一独有内容是可再生的 `reports/` 验收产物。

## 判定

**PASS**（第 3 轮重验；AC-1–AC-15 逐条带证据）。**取代**本报告第 2 轮的假阳性结论。
`git push` 待用户确认。
