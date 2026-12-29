---
name: unified-layer-orchestration-driver
priority: P1
phase: phase-1
category: core-impl
type: feature
状态: "✅ **已完成并归档**（2026-12-29 归档） · 原记录：已立项，待实施（2026-12-29，planner）"
主题: design-e2e
依赖: ADR-knowledge-007, ADR-knowledge-006, ADR-knowledge-002, ADR-knowledge-003, ADR-knowledge-004, ADR-knowledge-005, ADR-design-011
来源: 用户 2026-12-28 范围裁决 ①–⑧ + 跨边界裁决 (a)–(d) + critic 第 1 轮后全 attempt 审计裁决；ADR-knowledge-007（Proposed，commit `b50e22e`）
生成时间: 2026-12-29
roadmap_ref:
  project_id: design-e2e
  phase: phase-1
---

# unified-layer-orchestration-driver

**主题**: design-e2e

> **状态**：已立项（2026-12-29，planner Gate G1 批准）—— 改进提案 + `openspec/changes/unified-layer-orchestration-driver/proposal.md`（metis 1 轮 gap 分析已折入）；`design.md` / `tasks.md` 由 builder / P0 生成。
> **性质**：change-A（ADR-knowledge-007 唯一实施落地）。全部验收为离线确定性；真实 LLM 通道归 change-B（ADR-knowledge-006）。

## 架构依据

| 依据 | 取什么 |
|---|---|
| `ADR-knowledge-007`（`Proposed`，`b50e22e`） | change-A 唯一编排驱动决策：新增 `unified_layer_poc/driver.py`（唯一入口 `run_one_arm` + 唯一接纳器 `apply_candidate_patch`）+ PoC 侧 `schema/candidate_patch.schema.json` + `offline-arms` 场景 + `native_chain.py` 纯增可选参数；`gate.py`/`assess.py`/`rules.py`/`ul.py` 零改；不装配 `UnifiedRunEnvelope`、不调 `ul.evaluate_predicate` |
| `docs/architecture/knowledge-e2e-orchestration-driver-contract.md` | change-A 入口、输入契约、`model_port` 协议、唯一接纳器、失败分类、per-attempt 状态机、发布链 P2 窄扩展、CLI、守卫边界与 T1–T14 的**唯一真源** |
| `docs/architecture/knowledge-e2e-live-contract.md` §2.2 | 返回 DTO 字段名与结构的唯一真源（change-B 消费面）；3 处最小勘误（`期望收据数` 公式、`invalid_response_shape` → `verdict="unparseable"`、`calls[]`/`release_result` 路径以 `work_dir` 为基准）已含在 base `b50e22e` |
| `ADR-knowledge-006`（`Proposed`，`72faba7`） | change-B 真实 LLM 对照；change-A 的前置产物契约与边界（`e2e/provider.py` 注入 `model_port`） |
| `ADR-knowledge-002/003/004/005`（`Draft`） | 复用既有 `assess` / Store / Gate / UL；`DRIVER` 窄化取代登记；R-α seed 拓扑；全 attempt 世界使用审计（遵循 ADR-002:121、ADR-003 §五） |
| `ADR-design-011`（`Accepted`） | 目录边界与单实现纪律；新模块落 `poc/unified-layer-stack/unified_layer_poc/` 内、不开新顶层目录 |

## 固定输入（D 决策）

> 封闭表，实施方不得自行另选；需改 ADR 判定式者属 `design_drift`，按 `rddf feedback add --kind ac-fail` 停手上报。

| # | 决策 | 定案 |
|---|---|---|
| **D1** | 立项 base SHA | **`b50e22e`**（前置文档基线：ADR-007 + 驱动契约 + `knowledge-e2e-live-contract.md` 3 处勘误 + 审稿报告已提交）。实施窗口内 `gate.py`/`assess.py`/`rules.py`/`ul.py` 相对 base **零 diff**；`docs/adr` 与 `docs/architecture` 零 diff |
| **D2** | 改动白名单（契约 §8） | 新增 `unified_layer_poc/driver.py`、`unified_layer_poc/offline_scenarios.py`、`schema/candidate_patch.schema.json`、`poc/unified-layer-stack/tests/`（新测试）；纯增 `unified_layer_poc/adapters/design.py`（新增 `validate_structure` 子进程方法，既有 7 命令不变）、`unified_layer_poc/native_chain.py`（P2 纯增 5 个可选参数：`official_graph`/`probe_graph`/`draft_stop_reason`/`draft_gate_report_hash`/`post_gate_failure`，默认参数下既有输出逐字节不变）、`run_poc.py`（`SCENARIO_REGISTRY` 接线）。不新开顶层目录 |
| **D3** | 入口与接纳器签名 | `run_one_arm(*, seed_input: dict, bundle_view: dict, model_port: object, work_dir: str \| pathlib.Path) -> dict`；`apply_candidate_patch(*, graph: dict, patch_text: str, role: str) -> dict`（返回封闭键 `{ok, graph, failure_class, reject_reason}`）；均仅关键字调用 |
| **D4** | 确定性派生 | `run_id` = `"run-" + sha256_hex(canonical_json({seed_graph_sha256, requirement_sha256, arm, case_id}))[:16]`；`call_id` = `f"{run_id}:a{attempt}:{layer}:{seq}"`；`mode = protocol.arm`；冻结 `evaluation_time` 时钟；不读 `RDDF_LIVE` |
| **D5** | CLI 契约 | `python3 poc/unified-layer-stack/run_poc.py run --scenario offline-arms [--out <dir>] [--run-id <id>] [--case <case_id>]`；`offline-arms` 缺 `--out` 默认 `compiler/runs/unified-layer-poc`（其它 scenario 缺 `--out` 仍 rc=2）；`<out>/<run_id>` 已存在 ⇒ rc=2；`offline-arms --live` ⇒ rc=2（在既有 `--live` 分支前拦截）；退出码 published=0 / 未发布=3 / 输入非法=2 / 内部异常=1；**不生成** `live-e2e-report.json`；`MATRIX_REGISTRY` 与显式 `registry=` 注入语义不变 |
| **D6** | 世界使用审计 | **全 attempt 审计**（ADR-knowledge-002:121 / ADR-knowledge-003 §五）：对每个已执行 `assess` 的 attempt 的 pre-gate 结果（`attempt_index=k`）以及物化后 `post_materialization` 重算结果写 `Store.put_if_absent("world_usage_log", occurrence, world_ref, uses=[{purpose, result}], assessment_input_hash=..., result_hash=...)`；`期望收据数` 按 `live-contract` §2.2 勘误公式对全部 attempt 求和 |
| **D7** | 已登记窄化 / 已知残留 | `DRIVER` 允许 `D-EVAL` 提交候选（窄化取代 ADR-knowledge-002:93 / ADR-knowledge-004:89 在本驱动路径的适用，第一层不变）；`seed_graph` R-α 读法（预声明 `CHOICE.options[]` 槽位 + `DESIGN`/`ELEM`/`MS` 骨架，`D-EVAL` 只为已声明 `option_id` 建 `OPTION` 并写 `recommendation`）；无合法候选全失败终态为 DTO-only（三落点枚举外）；`quote_verified` 只核到冻结 `Bundle`/`BundleView` 锚点一致性；诊断 author 旁路首版不实现；`reports/guards.json` gitignored |
| **D8** | 验收分层 | 全部验收为**离线确定性**（stub 或 `OfflineReplayPort`；不需凭据、不触网、不写仓库数据目录）；真实 LLM 通道、凭据、报告 schema、`e2e/` 归 change-B（ADR-knowledge-006） |
| **D9** | DTO 嵌套元素键集（metis P0，按真源优先级定案） | 顶层键封闭 = `knowledge-e2e-live-contract.md` §2.2 的 14 键；嵌套按该表投影：`constraint_results[]` = §2.2 的 5 键（`recomputed_result` / `target_path` 仅内部失败记录，**不进 DTO**）；`assess_results[]` = `gate.build_assess_result_entry` 输出（`AssessResult` 封闭字段 + `proposition_id` / `target_id` / `result_hash`，不少于 §2.2 所列 7 字段）；`layer_runs[]` = §2.2 的 6 字段；`attempt_chain` = `recompile.attempt_chain(records)` 返回的 `{records, candidate_attempt_chain_hash}`（`parent_attempt_chain_hash` 由该函数注入，`records` 不预注入；record = `AttemptRecord.to_dict()` + `loop_stop_reason`）；`reject_reason` **不进 DTO**（仅接纳器返回值与单测）。契约 §2.6 与 §2.2 的字面冲突按 ADR-007 头部「DTO 以 live-contract §2.2 为准」处理（如需改契约文字属 architect 勘误，不在本 change 写集）；`constraint_results` 排序按 `binding_id` 升序 |
| **D10** | 终止态与 preflight 判定（metis P0） | 「有合法候选」= 本次 run **存在任一次被接纳的候选**（取最后合法候选图，pre-gate 形态）；attempt 0 有候选而后续 attempt 失败（含 `evaluation_input_error`）⇒ 走 draft 分支（`draft_stop_reason` 为对应 `STOP_REASONS`，如 `evaluation_input_error`）；无合法候选全失败 ⇒ DTO-only。preflight 冲突谓词 = `work_dir/release` 或 `work_dir/derived/candidates/attempt-0` 已存在 ⇒ 返回失败形态 DTO（**不抛异常**、`calls=[]`、旧现场字节完全不变），与 CLI `<out>/<run_id>` 已存在 ⇒ rc=2 是两个判定点 |
| **D11** | 契约歧义钉死（metis P1/P2） | `store_root` 必填（缺 ⇒ `seed_input_invalid`；离线默认仅由 `offline_scenarios` 构造 `protocol` 时写入）；`refines` 必须由 `D-SPEC` 模型 patch 提交（driver 不补；offline 正例夹具必须含）；`native_chain_results` 只映射 `evidence.get("native_chain")`（缺失/空 ⇒ `[]`，**不得**取 `candidate_native_chain_commands` probe 链）；quarantine / `post_gate_failure` / 原生链失败 ⇒ `loop_stop_reason="publishable_candidate_found"`，draft（`knowledge_blocked=True`）⇒ 非 `publishable_candidate_found` 的 `STOP_REASONS`；`native_inject_failure` 非法值 ⇒ `seed_input_invalid`（同时透传 `inject_failure` 至 probe 链）；`--out` 默认值 `compiler/runs/unified-layer-poc` 解析基准 = 仓库根；`offline-arms` 单次调用跑**单臂单 case**（`--case` 枚举：正例发布（默认）、`gate-blocked` 等；未知 `--case` ⇒ rc=2）；`OfflineReplayPort` 队列耗尽 ⇒ 端口违约（抛异常 ⇒ rc=1）；端口 `failure_class != null` 且 `error_record_path = null` ⇒ 违约；`response_raw_path = null` 时 `response_raw_sha256` 必须 `null` |
| **D12** | 测试反 slop 约束（metis P1） | 正例 / T12 / T13 必须走**真实** `native_chain`（不得 mock `execute_release_flow` / `DesignAdapter`）；端口返回 patch **文本**，spy 证明 `apply_candidate_patch` 每次被调用；`gate_decision` 必须由 `GatePolicy.evaluate_option` 返回值构造（spy 调用次数 = `len(expected_choice_ids)`）；每用例临时空目录现场构造，断言具体机码/字段/恒等式，禁止共享可变 fixture，禁止 `except Exception: pass` 吞异常；设计文档（design.md）不复制契约字段表/判定式（只指针） |

## 范围

**In Scope**

1. **唯一编排驱动** `unified_layer_poc/driver.py`：`run_one_arm`（per-attempt 状态机：基图按入口 → L0/L2 确定性层 → 按入口调模型 → 模型/内容失败处理 → L4 预检 → L5 `D-AUTH` → L6 全量重评 → 发布判定与终态 → attempt 台账 → 失败归一化）；`apply_candidate_patch`（唯一接纳器：`unparseable_response` / `invalid_response_shape`、R-α 角色允许集、禁写字段、id 槽位绑定、补值、原图 schema + 隔离子进程 `validate_structure`）；每 attempt 重算候选派生 `subject` 与 `frozen_snapshot`（含 `design_snapshot_hash`）；§4.5 确定性补边（`selected_as`/`rejected_in`/`specifies`/`realizes`/`verifies`/`drives`/`serves` 幂等）与 L5 后前置校验；`ul2_evidence` 组装与逐次核对；全 attempt `world_usage_log` 写入与 `usage_log_receipts` 实读；preflight。
2. **离线场景与端口** `unified_layer_poc/offline_scenarios.py`：预注册 `seed_input` / `bundle_view` / 场景端口；`OfflineReplayPort` 返回 patch **文本** + 回执文件（写文件的端口角色，driver 不自建默认端口）。
3. **发布链 P2 窄扩展** `unified_layer_poc/native_chain.py`：纯增 5 个可选参数 + `post_gate_failure` 空 `native_chain` 结构 + `official_candidate_graph_hash` 按 `official_graph` 计算。
4. **结构校验适配** `unified_layer_poc/adapters/design.py`：纯增 `validate_structure` 子进程方法（临时 `graph.json` 写系统临时目录并在 `finally` 删除）。
5. **CLI 接线** `run_poc.py`：独立 `SCENARIO_REGISTRY` + `offline-arms` 分支（`--run-id`/`--case`、`--live` 前置拦截、rc 映射、`--out` 默认值）；`MATRIX_REGISTRY` 不动。
6. **Schema** `poc/unified-layer-stack/schema/candidate_patch.schema.json`（closed object，`patch_version = "candidate-patch/1"`）。
7. **测试** `poc/unified-layer-stack/tests/`：AC-A1–AC-A12 的机器载体 + 契约 §9 T1–T14；`test_guards.py` 的 9 条 `GUARD_IDS` 不动。
8. **文档栏**：本 change 实施窗口不改 `docs/adr/**` 与 `docs/architecture/**`（已在 base 提交）。

**Out of Scope**

- 真实 LLM 通道、provider、凭据、`e2e/provider.py`、`live-e2e-report.json` 报告 schema、`e2e/` 实验根 → change-B（ADR-knowledge-006）
- 修改 `gate.py` / `assess.py` / `rules.py` / `ul.py`（单实现纪律；相对 base 零 diff）
- 修改 `docs/adr/ADR-knowledge-002/003/004/005/006/007` 正文、`docs/architecture/unified-layer-poc-predicates.md`
- 修改 `poc/unified-layer-stack/tests/test_guards.py` 的 9 条 `GUARD_IDS`；修改归档提案 `openspec/changes/archive/2026-12-24-unified-layer-stack-poc/proposal.md`
- 联网、`LlmApiBackend` / `examples/live_common.py` 复用、`driver.py` 自带默认端口、`offline-arms` 直接返回预构造候选图
- 装配 `UnifiedRunEnvelope`（`envelope_hash=None`）与在 `run_one_arm` 内调用 `ul.evaluate_predicate`
- 诊断 author 旁路（`provisional_draft=true`）
- 第一层矩阵改造（仍注入预构造候选图）

## 关键场景

- GIVEN 合法 `seed_input`/`bundle_view` + 注入 stub 端口，WHEN 调用 `run_one_arm`，THEN 返回 DTO 顶层键集恰等于 `knowledge-e2e-live-contract.md` §2.2 且可 JSON 序列化；两独立子进程（不同 `PYTHONHASHSEED`/TZ/LANG）+ 两全新 `work_dir` 的 `{相对路径: sha256}` 字典完全相等且非空。
- GIVEN Turn 0 规则失败 → Turn 1 修复，WHEN Route C 循环，THEN `release_present=true`；同指纹连续两次 ⇒ `repeated_failure_fingerprint`（`len(records)==2`）；逐 attempt 不同失败 ⇒ `max_attempts_exhausted`（`len(records)==max_candidate_attempts`）；仅 L5 失败 ⇒ 重入 L5 且重跑 L4 precheck。
- GIVEN 模型返回非法 JSON / 形状非法 / 端口 `failure_class`，WHEN 接纳或失败处理，THEN 失败形态 DTO，spy 断言 `assess.assess` 与 `rules.evaluate` 调用次数 0（不 fail-open）；入参图深比较不变。
- GIVEN 有合法候选但未发布 / `knowledge_blocked` / `post_gate_failure`，WHEN 发布链，THEN `draft/diagnostics.json` 或 `quarantine/.../QUARANTINE.json`，`release/` 不存在，`native_chain_results=[]`（staging 实跑时才非空）。
- GIVEN 同 `work_dir` 二次运行，WHEN preflight，THEN 在任何模型调用/文件覆盖前拒绝（二次运行 `calls` 为空、旧 `release/` 字节不变）。
- GIVEN 合法发布路径（含 world 依赖用例），WHEN 完成 run，THEN `len(native_chain_results)==7` 且全 `exit_code==0`、`len(usage_log_receipts)==期望收据数`（>0）、`evaluate_predicate("UL2", ul2_evidence)["passed"] is True` 且 `referenced_context_ids` 非空。

## Why

- `ADR-knowledge-006`（change-B 真实 LLM 对照）的实跑验收依赖 change-A 提供「需求 → 模型 → 候选图 → 层残差 → `assess` → `GatePolicy` → 原生发布」的可运行驱动；不交付 change-A，change-B 只能记 `not_verified`。
- 仓内只有零件：`orchestrator.py` 无 run 入口；`LayerRunner.run_layer` 消费预给 delta；`matrices.py` 只加载预构造候选图；`RecompileLoop` 是模拟骨架（伪造 `design_candidate_hash`、空视图过滤反馈、预吃 `failure_sequence`）；`gate.Materializer`、`native_chain.execute_release_flow`、`store.Store` 已有零件但无人装配。
- 不先冻结「唯一装配 + 唯一接纳器 + 端口协议」，就会写出第二套规则/证书/Gate 副本（撞单实现纪律），或让 stub 直接返回预构造候选图（重演第一层语义空洞），或让驱动自己联网/读凭据/写 raw（撞守卫）。

## What Changes

- 新增 `driver.py`：按契约 §6 装配表调用既有公开函数（`bridge.validate_bundle_view`/`validate_bundle`/`build_report`、`layers.compute_effective_gate`/`model_role_activation`/`LayerRunner.run_layer`/`capability_bitmap`/`residual_append`、`rules.evaluate`/`validate_rule_binding`/`can_veto`、`GatePolicy.applicability_pass`/`evaluate_option`/`four_tuple_consistent`/`Materializer.materialize`、`assess.assess`/`snapshot_content_hash`/`compute_assessment_input_hash`/`build_assess_result_entry`、`native_chain.execute_release_flow`（P2）、`recompile.next_reentry_layer`/`failure_fingerprint`/`feedback_packet`/`attempt_chain`/`STOP_REASONS`、`orchestrator.next_occurrence_slot`、`store.Store`）；**不**调 `RecompileLoop.run()`、`gate.build_unified_run_envelope`、`ul.evaluate_predicate`；不得复制 `matrices._knowledge_gate`。
- 新增 `offline_scenarios.py`：预注册离线场景（正例发布 + `gate-blocked` 等负例）与 `OfflineReplayPort`（队列返回 patch 文本、写请求/响应回执）。
- `native_chain.py` 纯增可选参数（`official_graph` / `probe_graph` / `draft_stop_reason` / `draft_gate_report_hash` / `post_gate_failure`），默认参数下既有行为与第一层输出逐字节不变；`official/graph.json` 恒存 pre-gate 图，staging 用物化图；`post_gate_failure` 时写空 `native_chain` 结构。
- `adapters/design.py` 纯增 `validate_structure` 子进程方法；`run_poc.py` 增 `SCENARIO_REGISTRY` + `offline-arms`；新增 `schema/candidate_patch.schema.json`。
- 测试：AC-A1–AC-A12 + T1–T14 机器载体；不引入 `UL1–UL6` 之外的 `UL[0-9]+` 字面量；遵守 `test_single_impl.py` 语义判定与 `test_guards.py` 守卫（无网络 import、Gate-like 函数不调 `.exists()`、无 `.get(..., 默认值)`）。

## Capabilities

- 确定性离线编排驱动：`run_one_arm` 一次调用完成「种子输入 → 模型 patch → 候选图 → 层残差 → assess → GatePolicy → 原生发布」并返回 §2.2 DTO。
- 唯一候选 patch 接纳器：schema 封闭校验 + R-α 角色字段白名单 + id 槽位绑定 + 禁写字段整批拒收 + ADR 补值 + 原图 schema 与隔离结构校验。
- Route C 有界 per-attempt 状态机：每 attempt 重算候选派生 `subject`/`frozen_snapshot`（`design_snapshot_hash`），真实重评、多 attempt 快照、`attempt_chain`、`STOP_REASONS` 停机。
- `offline-arms` CLI 场景与 `OfflineReplayPort`：patch 文本强制过接纳器；确定性可复算；`--live` 拒绝。
- 全 attempt `world_usage_log` 审计与 `ul2_evidence` 组装（逐次核对，端口违约向上抛）。

## Impact

- 新模块进入 `test_guards.py::_runtime_files()` 扫描面（`scan_hash` 变化属预期；9 条 `GUARD_IDS` 不变且全绿）；`compiler/tests/test_single_impl.py` 必跑。
- 既有 `gate.py`/`assess.py`/`rules.py`/`ul.py` 零 diff ⇒ 不产生第二套判定；`native_chain.py` 默认参数输出逐字节不变。
- `seed_input.protocol` 与 `assess_inputs` 显式化大量冻结输入，离线夹具需新造；多 attempt 与全 attempt 审计使测试复杂度上升。
- 风险缓解：`layered / guard` 正向断言 + 反例；端口违约向上抛（rc=1）不伪装模型失败；`Store` root 限制在 `work_dir` 内或 `<work_dir>.parent/store` 子树；`reports/guards.json` gitignored 不入提交。

## Acceptance

> 逐条对应 ADR-knowledge-007「Verification（可勾选验收判据）」的 AC-A1–AC-A12（细节以 ADR 与机制契约为准）；已并入 metis 1 轮 gap 分析的边界断言，仍归入对应 AC 编号。正例 / T12 / T13 走**真实** `native_chain`（见 D12）。

- [ ] **AC-A1（入口、DTO 与错误分类）**：`run_one_arm` 签名冻结；返回顶层键集恰等于 `knowledge-e2e-live-contract.md` §2.2 的 14 键且可 JSON 序列化；嵌套元素键集按 D9（`constraint_results[]` 5 键等）；5 个 `StructuredInputError.code` 各配具体反例，并覆盖输入非法矩阵：`max_candidate_attempts` ∈ {`True`, `0`, `"3"`}、`layer_gates` 为 `bool`/越界、`meta_vars` 非白名单键或值含臂名、`preselection_policy` 非法、`id_slots` 与 `seed_graph` 不一致、`seed_graph` 含 NEED/REQ/OPTION/DRIVER/ADR / CHOICE 数 ≠1 / `options<2` / 含禁边（`selected_as`/`relaxes`/`expresses`/`serves`）/ 不过 schema、`bundle_view.bundle_hash != protocol.bundle.bundle_hash`、`store_root` 缺失（D11）；`BridgeSchemaError`/`SchemaError`/`ValueError`/`KeyError` 一律翻译为 `StructuredInputError`（不得原样逃逸）；端口违约矩阵（抛异常 / 返回键集多缺键 / 字段类型错 / `usage` 非全 int / `failure_class` 不在 provider 9 类 / `failure_class` 与 `content` 矛盾 / 返回路径越界含 `../` 与 symlink）⇒ 全向上抛、rc=1、不记成 `calls[]` 失败样本；`requirement_path` 指向不存在路径仍成功（不读文件）。
- [ ] **AC-A2（model_port 协议与数据流恒等式）**：`model_port.call` 签名与 `call_meta`（含 `requirement_snapshot`/`base_graph`/`author_context`/`l4_precheck`/`feedback_packet` 及 null 条件）/ 返回封闭键表一致；driver 调用前后端口返回文件字节不变（driver 不写 raw）；`meta_vars` 白名单键且值不含臂名；`DTO.rendered_context_refs == sorted(set(各次端口返回 rendered_context_refs 的并集))` 且不从 `content` 文本正则提取；入参不可变（`seed_input`/`bundle_view` 深比较不变）；`call_meta.base_graph` 为深拷贝（端口修改它不影响 driver 后续/哈希）；`ul2_evidence` **逐次核对**：单次返回 `set(actual_view_refs) != set(rendered_context_refs)`、`render_block_hashes != request_block_hashes`、`content_hash_mismatches != []`、或 `rendered_context_refs ⊄ expected_view_refs` ⇒ 即使并集/拼接「看起来对」也必须向上抛（端口违约，rc=1），禁止并集抵消；AST/运行时探针证明新模块无网络 import、不读凭据 env；`RDDF_LIVE=1` 与凭据 env 置位后结果/产物字节不变。
- [ ] **AC-A3（唯一接纳器正反例矩阵）**：正例（`D-SPEC` add NEED/REQ 且 REQ `strength="hard"`、`D-EVAL` add OPTION（id ∈ CHOICE.options）+ update CHOICE `recommendation` 完整对象、`D-EVAL` 提交 `DRIVER` 正例被接受、`D-AUTH` add ADR）过接纳器且补值正确（ADR `proposed`/`self`；CHOICE 保持 `pending`/`chosen` 缺省）；操作顺序 `add_nodes → update_nodes → add_edges` 可观测（先 add 后 update 同 id 不报 missing）、数组「保留原序 + patch 顺序追加」、同 `(from,to,type)` 边幂等不重复（`serves.how` 保留原值）；负例矩阵（非 JSON / JSON 非 object / 多键缺键 / `role` 不符 / `base_graph_hash` 不符 / 重复 add ID / update 目标缺失或重复 / 改 `id`·`type` / `REQ.strength="soft"` / update REQ `strength` / 禁写字段 / 违禁边类型 / 边缺条件必填 / 悬空引用 / 空 patch / 补值后违原图 schema 或结构检查）全部 `ok=False`、`graph is None`、入参图深比较不变、`failure_class` 对应 `unparseable_response` / `invalid_response_shape`。
- [ ] **AC-A4（offline-arms 确定性与正反态）**：两个独立子进程（不同 `PYTHONHASHSEED`/TZ/LANG）+ 两个全新 `work_dir` 跑同一输入 ⇒ `{相对路径: 文件 sha256}` 字典完全相等且非空；持久化产物不含绝对 `work_dir`/临时目录名/时间戳/随机值；至少覆盖 published（rc=0）与 gate-blocked（rc=3）两态；产物 `*.json` 文件列表非空且顶层键与 `knowledge-e2e-live-contract.md` §8.6 禁键交集为空（若含 `replay_mode` 值 ≠ `non_deterministic_model`）。
- [ ] **AC-A5（零改造边界与 `native_chain` 窄扩展）**：`gate.py`/`assess.py`/`rules.py`/`ul.py` 相对 base `b50e22e` **零 diff**、`GatePolicy` 签名不变；改动/新增文件不越出契约 §8 白名单（`driver.py`、`offline_scenarios.py`、`adapters/design.py` 纯增、`native_chain.py` 纯增可选参数、`run_poc.py`、`schema/candidate_patch.schema.json`、测试）；不新开顶层目录；`native_chain.py` **默认参数**下既有测试与第一层矩阵输出逐字节不变；`official/graph.json` 恒存 pre-gate 图、staging 用物化图、`report_hash` 取 post-materialization 重算值、`official_candidate_graph_hash` 按 `official_graph` 计算（缺省按 `graph`）；`EXPECTED_MATRICES` 与既有测试全绿；9 条 `GUARD_IDS` 不变且全绿；不改既有 ADR 正文、不改 `docs/architecture/unified-layer-poc-predicates.md`。
- [ ] **AC-A6（Store 隔离与 usage 实算）**：所有 `Store` 实例 root 解析在 `work_dir` 内或其 `store/` 同父子树；`usage_log_receipts` 由本次 `(occurrence, world_ref)` 键集合从 Store 实读（不混入前次/他样本），覆盖全部已执行 `assess` 的 attempt 与物化后重算（`attempt_index` 入 occurrence 键；不同 attempt 同一 `world_ref` 各计一条），重复 `put_if_absent` 幂等；`result_hash`/`assessment_input_hash` 与 `assess_raw` 同源；预置他样本/前次 run 干扰记录后仍只返回本次键集合；`len(usage_log_receipts) == 期望收据数`（公式按 `knowledge-e2e-live-contract.md` §2.2 勘误）；`work_dir` 与声明 `store_root` 之外的持久仓库目录/外部持久 Store 字节哈希不变（系统临时沙箱退出即销毁）。
- [ ] **AC-A7（Route C 有界环与真实重评）**：固定响应队列下：① Turn 0 规则失败 → Turn 1 修复后发布（`release_present=true`）；② Turn 1 修好 A 但破坏原本通过的 B ⇒ 仍被拦；③ 仅 L5 失败 ⇒ 重入 L5 且重跑 L4 precheck（且本 attempt 仅第 6 步调一次 `D-AUTH`；L4 结论变化 ⇒ 升级重入 L3）；④ 连续相同指纹 ⇒ `repeated_failure_fingerprint`（`len(records)==2`）；⑤ 逐 attempt 不同失败 ⇒ `max_attempts_exhausted`（`len(records)==max_candidate_attempts`）；⑥ 候选图变化确实改变**规则求值结果**且 `design_snapshot_hash` 进入 `assessment_input_hash`/`result_hash`（非静态重放；证书档位按冻结 `argument_graph` 不随候选变化）；⑦ `max_candidate_attempts=1` 首 attempt 失败 ⇒ `max_attempts_exhausted`（非 `repeated_failure_fingerprint`）；attempt 0 L1 模型失败后重入 L3 无 L3 入口快照 ⇒ 基图回 `seed_graph` 重跑 L1+L3；⑧ `subject` 逐键公式反例（hard/soft/none REQ、recommendation 有/无、四列表空/非空；`sources` 仅来自 `bundle_view` 可见记录，缺 `source_hash`/`anchor` 条目不写入，**不**从 `binding.source_ref` 自抄）；⑨ L5 后拓扑前置校验反例（缺 NEED `refines` 出边 / REQ 无 `realizes` 入边 / `ELEM.source_reqs != realizes` 出边集合 / `len(DESIGN.mitigations) < len(ADR.consequences.negative)` / `DRIVER` 无 `derives|conditions|obligates` 入边 / NEED 无 `serves` 入边）⇒ 记 `{layer:"L5", failure_code:"native_topology:<code>"}` 走 Route C、**不进 quarantine**；旧 attempt 快照不被覆盖，`attempt_chain` 与 `recompile.attempt_chain` 同口径（records 不预注入 `parent_attempt_chain_hash`）。
- [ ] **AC-A8（失败语义与发布链边界）**：port 失败 / 空响应 / 非法 patch ⇒ 结构化失败 DTO（无候选不继续 assess：spy 断言 `assess.assess` 与 `rules.evaluate` 调用次数 0）；`assess` 领域错误（world 冲突/中间节点攻击）捕获 ⇒ Gate 阻断不抛；`unsupported_choice_set` / `no_preselected_option` 不进 staging；有合法候选但未发布 ⇒ `draft/diagnostics.json` 且 `release_result.loop_stop_reason ∈ STOP_REASONS` 去掉 `publishable_candidate_found`（含反例：attempt 0 有候选 → attempt 1 系统性失败 ⇒ draft，`draft_stop_reason="evaluation_input_error"`）；`knowledge_blocked` 的 `probe_graph` 为临时物化副本（推荐 option 缺失回退 `options[0]`、`status="defaulted"`、ADR `accepted`/`self`）且不写回 `work_dir`；`post_gate_failure` 与 `knowledge_blocked` 下 `native_chain_results=[]`；`native_inject_failure="check_handoff"` 与 post-materialization 不一致均进 quarantine（`release/` 不存在、`release_result.release_present=false`、`loop_stop_reason="publishable_candidate_found"`、`QUARANTINE.json` 含 `staging_failure_reason`）；`post_materialization_conditions_ok` / `post_release_check_handoff_ok` / `handoff_schema_check_ok` 正例均 `True`，反例覆盖 post Gate 不 publishable / grade 劣化 / `report_hash` 不一致（至少一类进 `post_gate_failure` 机读码）；`gate_reason_codes` 纯度（传输/解析/内容失败码不得出现；无 Gate 求值 ⇒ `[]`；停机码只入 attempt 台账与 `release_result.loop_stop_reason`）；无候选失败不写 `official/graph.json` 与 `draft/diagnostics.json` 且完全不触碰 `official/`；`compiled_target_ids=[]` ⇒ `not_compiled`/`grade=None` 不当通过；`expected_choice_ids=[]` ⇒ `handoff_publishable=False`（不得 `all([])` 真空真）。
- [ ] **AC-A9（CLI 契约）**：`run --scenario offline-arms --out <dir>`：缺 `--out` 解析为默认 `compiler/runs/unified-layer-poc`（解析基准 = 仓库根，默认值测试断言解析结果绝对路径，真跑传临时目录）；未知 scenario=2、未知 `--case`=2、目录已存在=2（`<out>/<run_id>` 为文件或目录均 rc=2）、`--run-id` 含路径穿越字符=2、`offline-arms --live`=2（任何写盘前）、published=0、未发布（含 `gate-blocked` case，产 draft 且 `loop_stop_reason != publishable_candidate_found`）=3；`--out` 已存在但无 `<run_id>` 子目录 ⇒ 允许复用且父目录自动创建；`--run-id` 指定时目录名 = 该 id；`SCENARIO_REGISTRY` 不破坏 `MATRIX_REGISTRY` 断言与显式 `registry=` 注入语义；`RDDF_LIVE` 不被读取；不生成 `live-e2e-report.json`。
- [ ] **AC-A10（守卫兼容）**：新模块在 `_runtime_files()` 内且不新增/不改 9 条守卫；`test_single_impl.py` 语义判定实际扫到 `driver.py`；9 条守卫 mutant 自检各自仍红；Gate-like 函数名不调 `.exists()`/`.is_file()`/`.is_dir()`；无 `.get(..., 默认值)` 的未求值字段写法；新测试不引入 `UL1–UL6` 之外的 `UL[0-9]+` 字面量；无域模块同进程 import；`pytest compiler/tests/test_single_impl.py` 与 `poc/unified-layer-stack/tests/test_guards.py` 全绿（`reports/guards.json` 由测试自动重写、不入提交）。
- [ ] **AC-A11（change-B 消费冒烟）**：按 `knowledge-e2e-live-contract.md` §2.2 字段级对账（无悬空引用，同该契约 §9 T14 口径）；`ul2_evidence` 含 `ul.py:70-88` 所需全部字段；`gate_decision` 的 `per_choice` 非空且 `handoff_publishable` 与 `reason_codes` 按机制契约 §5.7 聚合（spy 证明 `GatePolicy.evaluate_option` 调用次数 = `len(expected_choice_ids)`）；`release_result` 恰 8 键；`native_chain_results` 元素为 `{command, exit_code, report_sha256}`；`layer_runs` 完整（L0–L6 七条、顺序固定、每条含 §2.2 六字段；被激活且产出节点的层 `objects_added` 非空；无候选 ⇒ `[]`）；发布正例断言 `len(native_chain_results)==7` 且全 `exit_code==0`、`evaluate_predicate("UL2", ul2_evidence)["passed"] is True` 且 `referenced_context_ids` 非空；`official/graph.json` 逐字段等于 pre-gate 候选图（CHOICE `pending`/无 `chosen`、ADR `proposed`/`self`），`release/release-manifest.json` 的 `report_hash` = post-materialization 重算值且 `graph_hash` 绑定物化图，`official_candidate_graph_hash` 按 `official_graph` 计算。
- [ ] **AC-A12（判据自测样例与 preflight）**：机制契约 §9 的 **T1–T14** 全部按期望结论通过；同 `work_dir` 二次运行由 preflight 在任何模型调用/文件覆盖前拒绝（冲突谓词：`work_dir/release` 或 `work_dir/derived/candidates/attempt-0` 已存在 ⇒ 返回失败形态 DTO 非抛异常、二次运行 `calls` 为空、`release/` 旧字节不变；与 CLI `<out>/<run_id>` 已存在 rc=2 为两个判定点）；所有 AC 均以字段/恒等式/反例断言，不单凭 `rc=0` 或文件存在。

## metis 结论（1 轮，2026-12-29）

> metis 输出为**材料**非判据；以下为已折进本稿的要点（P0 7 条 → D9–D12 + AC 补强；P1 8 条 → D11/AC 补强；P2 4 条 → D9/D11 + 注记）。
> **批准状态**：planner Gate G1 已于 **2026-12-29** 批准本稿（用户明示「批准」）⇒ 本稿 + D1–D12 固定输入 + AC-A1–AC-A12 为本 change 的**封闭实施合同**；实施方不得自行另选（需改 ADR 判定式者属 `design_drift`，按 `rddf feedback add --kind ac-fail` 停手上报）。

- **隐藏意图**：真正完成标志是 change-B 能「不看 driver 源码、只凭契约」实现 `e2e/provider.py` 并直接消费 DTO；候选必须真实驱动判定（同一 `seed_input`/`bundle_view` 下不同 patch ⇒ 不同规则结果与哈希）；失败现场可审计且不假绿；字节级确定性（产物不得含绝对路径/临时目录名/迭代序/墙钟/随机值）；零破坏（第一层逐字节不变、9 守卫全绿、四文件零 diff）；可原子回滚的单 change；不引入第二真源。
- **歧义（已钉）**：`constraint_results` 5 vs 7 键 → D9（§2.2 胜出，DTO 5 键）；嵌套元素是否封闭 → D9；有合法候选 vs 无候选判定时刻与 `evaluation_input_error` 归属 → D10；preflight 冲突谓词与返回形态 → D10；`offline-arms` 单臂单 case 与 `--case` 枚举 → D11；`--out` 默认解析基准 = 仓库根 → D11；`reject_reason` 不进 DTO → D9；`native_chain_results` 只读 `evidence["native_chain"]` → D11；`attempt_chain` 结构与 `parent_attempt_chain_hash` 不重复注入 → D9；`store_root` 必填 → D11；`refines` 必须由模型 patch 提供 → D11；quarantine/draft 的 `loop_stop_reason` 拆句 → D11；`native_inject_failure` 非法值 ⇒ `seed_input_invalid` → D11；`OfflineReplayPort` 队列耗尽 ⇒ 端口违约 → D11。
- **AI slop 风险（已折进 D12/AC）**：假绿（mock 发布链）→ D12 正例/T12/T13 走真实 `native_chain`；stub 直接返回预构造候选图 → D12 patch 文本 + spy `apply_candidate_patch`；`RecompileLoop` 包壳 → AC-A7 指纹/重入/真实 `bundle_view`；第二套判定 → AC-A11 spy `evaluate_option`；范围膨胀 → 契约 §8 白名单；过度设计 → D8/范围；测试 slop → D12；第二真源 → D12 设计文档只指针；吞异常假绿 → AC-A1 端口违约向上抛。
- **P0 缺失 AC（已补）**：M1 `official/graph.json` vs 物化图分离 + `report_hash` 来源（AC-A5/A11）；M2 `post_materialization_conditions_ok` 正反例（AC-A8）；M3 `ul2_evidence` 单次核对违例必须抛（AC-A2）；M4 端口违约矩阵（AC-A1）；M5 输入非法矩阵 + 异常翻译（AC-A1）；M6 入参不可变/深拷贝（AC-A2）；真实 `native_chain` 与 patch 文本（D12/AC-A11）。
- **P1 缺失 AC（已补）**：M7 `subject` 逐键公式（AC-A7⑧）；M8 `gate_reason_codes` 纯度（AC-A8）；M9 `usage_log_receipts` 反假绿（AC-A6）；M10 `layer_runs` 完整性（AC-A11）；M11 接纳器顺序/幂等/DRIVER 正例（AC-A3）；M12 L5 后拓扑前置校验反例（AC-A7⑨）；M13 CLI case 级契约（AC-A9）；M14 preflight 覆盖度（AC-A12）；M15 守卫 mutant 自检（AC-A10）。
- **P2**：`requirement_path` 不读文件（AC-A1）；`RDDF_LIVE`/凭据 env 对照（AC-A2）；`constraint_results` 排序按 `binding_id`（D9）；端口返回路径 sha256 不复算（引用即可，D11 注）。
- **ADR 状态**：`ADR-knowledge-007` 为 `Proposed`；沿用第一层先例（`unified-layer-stack-poc` 立项时依赖 `ADR-knowledge-002`–`005` 均 `Draft`）⇒ 无需先转 `Accepted`，状态注按 `Proposed` 引用。

## 复审处置（metis → 草稿）

| metis 建议 | 处置 | 落点 |
|---|---|---|
| P0-1 official/graph.json vs 物化图分离断言 | 采纳 | AC-A5、AC-A11 |
| P0-2 DTO 嵌套元素键集 + 真源裁决 | 采纳（按 ADR-007 头部 DTO 真源 = live-contract §2.2） | D9、AC-A1、AC-A3、AC-A11 |
| P0-3 有候选 vs 无候选判定时刻 + `evaluation_input_error` 归属 | 采纳 | D10、AC-A8 |
| P0-4 preflight 冲突谓词与返回形态 | 采纳 | D10、AC-A12 |
| P0-5 `ul2_evidence` 单次核对违例必抛 | 采纳 | AC-A2 |
| P0-6 端口违约矩阵 | 采纳 | AC-A1、AC-A2 |
| P0-7 真实 `native_chain` + patch 文本 + spy | 采纳 | D12、AC-A11 |
| P1-8 输入非法矩阵 + 异常翻译 | 采纳 | AC-A1 |
| P1-9 入参不可变 + `base_graph` 深拷贝 | 采纳 | AC-A2 |
| P1-10 subject/gate_reason_codes/usage/layer_runs/三 bool | 采纳 | AC-A6、AC-A7⑧、AC-A8、AC-A11 |
| P1-11 歧义钉进 D 表（`refines`/DRIVER 正例/`reject_reason`/`attempt_chain`/`store_root`/`--out` 基准/`--case`/`native_chain_results`/loop_stop_reason 拆句） | 采纳 | D9、D11、AC-A3、AC-A9 |
| P1-12 probe_graph 物化副本 + 空 native_chain 结构 | 采纳 | AC-A8 |
| P1-13 `max_candidate_attempts=1` / attempt 0 L1 失败回 seed_graph / 重入 L5 仅一次 D-AUTH / L4 结论变化升级 L3 | 采纳 | AC-A7③⑦ |
| P1-14 守卫扫描集 + mutant 自检 | 采纳 | AC-A10 |
| P1-15 测试反 slop 约束 | 采纳 | D12 |
| P2-16 次要边界（`native_inject_failure` 非法值 / 队列耗尽 / 排序 / sha256 不复算） | 采纳 | D11、D9 |
| P2-17 `requirement_path` 不读 / env 对照 | 采纳 | AC-A1、AC-A2 |
| P2-18 design.md 不复制字段表 | 采纳 | D12 |
| P2-19 ADR 状态 Proposed | 沿用先例（第一层依赖 Draft ADR 立项） | metis 结论注 |
| **Gate G1 批准（2026-12-29，planner）** | **批准**（用户明示「批准」） | 本稿 + D1–D12 + AC-A1–AC-A12 冻结为实施合同；`openspec/changes/unified-layer-orchestration-driver/proposal.md` 由本稿逐节抽取生成；`.rddf/improvement-approved.md`「已批准提案」段追加记录；roadmap Change 表 + phase-1 状态同步 |
