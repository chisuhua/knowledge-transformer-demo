# Unified Layer Stack PoC · 可运行编排驱动（change-A）· 机制契约

> 配套决策：`docs/adr/ADR-knowledge-007-unified-layer-orchestration-driver.md`（Proposed）。
> 性质：**机制文档**（不是决策文档）。本文是 change-A 的入口、输入契约、模型端口协议、候选 patch 接纳器、失败映射、CLI 与判据自测样例的**唯一真源**；决策项只在 ADR 正文。
> 真源边界：**返回 DTO 的字段名与结构以 `docs/architecture/knowledge-e2e-live-contract.md` §2.2 为准**（本文不复制其字段表）；调用侧报告 schema（`live-e2e-report.json`）归 ADR-knowledge-006 / change-B，不在本文范围。
> 适用范围：change-A「可运行编排驱动」。change-B（ADR-knowledge-006）是唯一消费者：其 `e2e/provider.py` 实现本文 §3 的 `model_port` 协议并注入。

## 1. 入口、返回与错误分类

### 1.1 唯一函数入口

```python
def run_one_arm(
    *,
    seed_input: dict,
    bundle_view: dict,
    model_port: object,
    work_dir: str | pathlib.Path,
) -> dict
```

- 唯一实现：`unified_layer_poc/driver.py::run_one_arm`。
- 参数名写死为 `seed_input` / `bundle_view` / `model_port` / `work_dir`（仅关键字调用）。
- 返回值为 `dict`，**顶层键集合恰等于** `knowledge-e2e-live-contract.md` §2.2 的 DTO 键集合（`candidate_graph`、`attempt_chain`、`layer_runs`、`constraint_results`、`applicability_results`、`assess_results`、`gate_decision`、`gate_reason_codes`、`native_chain_results`、`release_result`、`usage_log_receipts`、`ul2_evidence`、`rendered_context_refs`、`calls`）。多键 / 少键判红（此处列举为封闭校验说明；若与 §2.2 漂移，以 `knowledge-e2e-live-contract.md` §2.2 为准，由 AC-A1 抓红）。
- 返回值必须可 `json.dumps`（无 Path / Enum / dataclass 实例）。

### 1.2 唯一接纳器入口

```python
def apply_candidate_patch(
    *,
    graph: dict,
    patch_text: str,
    role: str,
) -> dict
```

- 返回**封闭键**：`{ok: bool, graph: dict | None, failure_class: str | None, reject_reason: str | None}`。
- 成功：`ok=True`、`graph` = 补值后新图（深拷贝，不改入参）、`failure_class=None`、`reject_reason=None`。
- 失败：`ok=False`、`graph=None`、`failure_class ∈ {unparseable_response, invalid_response_shape}`、`reject_reason` 为机读短码（`schema_invalid` / `role_mismatch` / `base_graph_hash_mismatch` / `forbidden_field` / `unknown_node_type` / `duplicate_id` / `update_target_missing` / `dangling_ref` / `edge_type_forbidden` / `empty_patch` / `id_slot_mismatch` / `graph_schema_invalid` / `graph_structure_invalid`）。

### 1.3 错误分类（四类，互不混用）

| 类别 | 触发 | driver 行为 | CLI 映射 |
|---|---|---|---|
| **输入非法** | `seed_input` / `bundle_view` / `work_dir` 不满足 §2 / §3 / §8 的校验，或哈希不符 | 抛 `unified_layer_poc.assess.StructuredInputError`；`code ∈ {seed_input_invalid, seed_hash_mismatch, bundle_view_invalid, work_dir_invalid, work_dir_escape}` | rc=2 |
| **候选 / 命题门禁不通过** | 领域错误：`assess` 的 `StructuredInputError`（`unsupported_conflict_type` / `unsupported_attack_target`）与 `gate.Materializer` 的 `StructuredInputError`（`unsupported_choice_set` / `no_preselected_option` / `four_tuple_mismatch`） | **捕获**，转失败形态 DTO：`handoff_publishable=false`、不进 staging | rc=3 |
| **模型 / 内容失败** | provider 返回 9 类 `failure_class`（§5.1）；接纳器 2 类（`unparseable_response` / `invalid_response_shape`） | 失败形态 DTO；`calls[].failure_class` 记 11 类枚举之一；`gate_reason_codes` 只放 Gate 原因码（无 Gate 求值 ⇒ `[]`） | rc=3（未发布） |
| **端口违约** | `model_port.call` 抛异常 / 返回非封闭键集 / 字段类型不符 / `failure_class` 不在 provider 9 类 / 返回路径解析越界 / 单次调用台账字段不满足 §5.8 逐次核对 | **向上抛**（internal error），不伪装成模型失败样本 | rc=1 |

**输入校验点 → `StructuredInputError.code` 映射**：

| 校验点 | `code` |
|---|---|
| `seed_input` 顶层键 ≠ 封闭集；`protocol` / `gate_policy` / `assess_inputs` / `bundle` / `seed_graph` 结构或取值非法；`layer_gates` 非法；`max_candidate_attempts` 非 `int`、`bool`、≤0；`preselection_policy` 非唯一合法值；`seed_graph` 不满足 §2.4 的 R-α 种子约束 | `seed_input_invalid` |
| `requirement_sha256` / `seed_graph_sha256` 与对应规范内容哈希不符 | `seed_hash_mismatch` |
| `bundle_view` 未过 `bridge.validate_bundle_view`，或 `bundle_view["bundle_hash"] != protocol["bundle"]["bundle_hash"]`，或 `view_version` / `registry_version` 与 `protocol` 不符 | `bundle_view_invalid` |
| `work_dir` 无法创建 / 非目录 | `work_dir_invalid` |
| `work_dir` 或 `store_root` 解析后越界（§2.8）或含路径逃逸 | `work_dir_escape` |

> `bridge.validate_bundle_view` 的 `BridgeSchemaError`、`rules.validate_rule_binding` 的 `SchemaError`、`GatePolicy(...)` 的 `ValueError`/`KeyError` 在校验阶段一律翻译为上述 `StructuredInputError`（不得以原始异常逃逸）。

## 2. 输入契约

### 2.1 `seed_input`（封闭顶层键）

| 键 | 类型 | 约束 |
|---|---|---|
| `case_id` | string | 协议 case 标识 |
| `requirement_path` | string | 处理前需求快照的文件路径（只读记录；driver 不依赖其可读性） |
| `requirement_snapshot` | object | 封闭 3 键：`{requirement_id, text, hard_constraints}`（`hard_constraints` 为 `[string]`） |
| `requirement_sha256` | string | `sha256:<64hex>` = `sha256_ref(canonical_json(requirement_snapshot))` |
| `seed_graph` | object | 处理前共享种子图（设计图；最小拓扑见 §2.4，**不含任何模型候选**） |
| `seed_graph_sha256` | string | `sha256:<64hex>` = `sha256_ref(canonical_json(seed_graph))` |
| `protocol` | object | 冻结运行协议（§2.2） |

### 2.2 `protocol`（封闭键）

| 键 | 类型 | 约束 |
|---|---|---|
| `arm` | enum | `baseline` / `kb_constrained` / `world_assisted`（干净第二层三臂；不跑 `hypothesis_draft` 演示分支）；`mode = arm` |
| `meta_vars` | object | 白名单键 `run_label` / `instance`；值不得出现 `(?i)(baseline|world_assisted|kb_constrained)`，且作为独立标识不得出现 `(?i)(?<![A-Za-z0-9_])(kb|world)(?![A-Za-z0-9_])`；同轮三臂一致由调用方保证 |
| `view_version` | int | 与 `bundle_view.view_version` 一致 |
| `registry_version` | int | 与 `bundle_view.registry_version` 一致 |
| `evaluation_time` | string | 冻结时钟；`Store(clock=...)` 用 `lambda: evaluation_time` |
| `timezone` | string | 冻结时区 |
| `max_candidate_attempts` | int ≥ 1（**排除 `bool`**） | Route C 上限（默认 3） |
| `gate_policy` | object | 封闭 5 键，对应 `GatePolicy(...)` 的 5 个关键字参数：`expected_mandatory_binding_ids` / `required_propositions` / `expected_choice_ids` / `expected_params_hashes` / `allowed_options_by_choice` |
| `preselection_policy` | object | 封闭 1 键：`{"author_input_binding": "recommendation.option"}`（唯一合法值） |
| `layer_gates` | object | 封闭键 `L1` / `L2` / `L3` / `L5`，值为 `[0,1]` 数值（非 `bool`）；喂 `layers.compute_effective_gate`（`{"layer_gates": ...}`）；`L0`/`L4`/`L6` 由 `compute_effective_gate` 固定为 1.0 / `gate_applicable=false` |
| `bundle` | object | 完整冻结 `KnowledgeConstraintBundle`：过 `bridge.validate_bundle`，且重算 `bundle_hash` 与 `bundle_view["bundle_hash"]` 一致；`bridge.build_report` 与规则绑定查找的唯一来源 |
| `store_root` | string | 隔离 Store 根（§2.8 越界校验）；离线默认 `<work_dir>/store` |
| `native_inject_failure` | string \| null | `null` 或 `native_chain.INJECTABLE_FAILURES` 之一（离线确定性故障注入输入，计入冻结协议） |
| `assess_inputs` | object | 封闭 4 键：`argument_graph`（`{nodes: {id: node}, support_edges: [...]}`）、`assess_scope`（object）、`visible_namespaces`（`[string]`）、`unresolved_world_conflicts`（`[object]`，默认 `[]`） |
| `id_slots` | object | 封闭 3 键：`need`（`[string]` ≥1，`D-SPEC` 可建 NEED 的 id 白名单）、`req`（`[string]` ≥1，必须等于 `seed_graph` 全部 `ELEM.source_reqs` ∪ `MS.verifies_reqs` 去重升序）、`adr`（`[string]` 恰 1 条，必须等于 `seed_graph` 唯一 `DESIGN.adr_ref`）；不一致 ⇒ `seed_input_invalid` |

### 2.3 `bundle_view`

- 由调用方（change-B）按臂预过滤后传入；driver **不再过滤、不改写**（只读）。
- 须通过 `bridge.validate_bundle_view` 且与 `protocol["bundle"]` 同 `bundle_hash`。
- 上下文引用串格式（全链统一，change-A 台账与 change-B 渲染器共用）：`claim:<claim_id>` / `world:<world_ref>` / `rule:<rule_id>`。
- `expected_view_refs` = 由 `bundle_view` 的 `claims` / `world_entries` / `rule_bindings` 按上述格式确定性生成的集合（喂 `ul2_evidence`）。

### 2.4 `seed_graph` 的最小拓扑（R-α 读法，用户裁决）

`seed_graph` 由 L0 确定性 bootstrap 提供，**不是**完整候选图；必须满足：

- 节点：`SH` ≥1、`VOICE` ≥1、`CHOICE` **恰 1** 条（其 id 必须等于 `gate_policy.expected_choice_ids` 的唯一元素，即 `gate_policy.expected_choice_ids == [该 CHOICE.id]`（空集 / 超集 ⇒ `seed_input_invalid`）；`status="pending"`、`chosen` 缺省）、`DESIGN` **恰 1** 条（`adr_ref` 预声明目标 ADR id 槽位；`decomposition` 覆盖全部 `ELEM`；`mitigations` 列表就绪）、`ELEM` ≥1（`source_reqs` 为预声明 REQ id 槽位）、`MS` ≥1（`verifies_reqs` 为预声明 REQ id 槽位）；**不得含** `NEED` / `REQ` / `OPTION` / `DRIVER` / `ADR` 任何一条。
- `CHOICE.options[]` 槽位：每个元素含 `{option_id, label, consequence, difference}`，且 `len ≥ 2`；option_id 集合即 D-EVAL 可建 OPTION 节点的 id 白名单。
- `id_slots` 绑定（§2.2）：`req` = `ELEM.source_reqs` ∪ `MS.verifies_reqs` 去重升序（≥1）；`adr` = `[DESIGN.adr_ref]`；`need` ≥1 条为 D-SPEC 可建 NEED 的 id 白名单。
- 边：仅 `seed_graph` 现存节点间的合法 `ETYPE` 边——`decomposes`（DESIGN→ELEM）、`justifies`（DESIGN→ELEM），以及可选的 `composes` / `depends_on` / `exposes` / `consumes`（ELEM→ELEM）；**不得含** `selected_as` / `rejected_in` / `specifies` / `realizes` / `verifies` / `drives`（由 driver 在 L5 后确定性补，§4.5）与 `relaxes`（全路径禁写）。**不得**出现 `expresses` / `serves`（其端点节点在 `seed_graph` 尚不存在，会违反 `ETYPE` 端点检查）。
- `seed_graph` 必须通过原图 `graph.schema.json` 校验（仅 schema，**不**做 `validate_structure` 引用检查——`ELEM.source_reqs`/`MS.verifies_reqs` 等槽位在 seed 阶段指向尚未存在的 REQ 是有意为之，由 D-SPEC 建出对应 id 的 REQ 后在 §4.4/§4.5 校验闭合）；否则 `seed_input_invalid`。

### 2.5 确定性派生

- `run_id` := `"run-" + sha256_hex(canonical_json({"seed_graph_sha256": …, "requirement_sha256": …, "arm": …, "case_id": …}))[:16]`（不得用随机 UUID / 临时目录名）。
- `attempt` 从 **0** 起；`call_id` := `f"{run_id}:a{attempt}:{layer}:{seq}"`（`seq` 为同 `(attempt, layer)` 调用序号，从 0 起）。
- `mode` := `protocol["arm"]`。
- `native_inject_failure` 透传 `execute_release_flow(inject_failure=...)`。

### 2.6 规则求值 subject（候选派生，每 attempt 重算）

`subject` 封闭键：`opt`（4 键）、`req`（3 键）、`ref`、`sources`。每次 attempt 由**当前候选图**与 `bundle_view` 确定性重算（不得用与候选无关的静态值）：

| subject 键 | 来源 / 规则 |
|---|---|
| 推荐 id `R` | `CHOICE.recommendation.option`（无 ⇒ `null`） |
| `opt.modality` | `R` 非空、在 `CHOICE.options[]` 中存在、对应 `OPTION` 节点存在且 `decomposition`/`mechanisms`/`costs`/`data_ownership` 四个列表全非空 ⇒ `"asserted"`；否则 `"assumed"` |
| `opt.hedge` | `not (R 非空且四列表全非空)`（bool） |
| `opt.conditions` | `[]`（恒定；候选图 schema 无该字段） |
| `opt.claim_ids` | `[]`（恒定；模型不写知识引用） |
| `req.necessity` | 任一 `REQ` 节点 `strength=="hard"` ⇒ `"hard"`；有 `REQ` 但无 hard ⇒ `"soft"`；无 `REQ` ⇒ `"none"` |
| `req.priority` | `req.necessity == "hard"` ⇒ `"hard"`，否则 `"soft"` |
| `req.constraints` | `REQ` 节点 `kind` 值去重升序列表 |
| `ref` | `R` 非空且其 OPTION 节点与 `CHOICE.options[]` 行都存在 ⇒ `true`，否则 `false` |
| `sources` | 仅从 `bundle_view` 可见记录构造：`claims` 中同时含 `source_hash`/`anchor`/`quote` 的条目 → `sources[claim_id] = {source_hash, anchor, quote}`；`world_entries` 同理 → `sources[world_ref]`（缺任一字段的条目**不写入**，使其绑定求值自然落 `source_not_found`/`unknown`，**不从 `binding.source_ref` 自抄**） |

- 规则绑定来源：`protocol["bundle"]["rule_bindings"]` 中 `rule_id ∈ gate_policy.expected_mandatory_binding_ids` 的条目，且须 `rules.validate_rule_binding` 通过、`rules.can_veto(binding)` 为真（`binding_status ∈ {registered, human_approved}`）。缺失/非权威 ⇒ 不进入 `constraint_results`（由 `GatePolicy` 的缺失语义判定）。
- `rules.evaluate(binding, subject, reference_checker=...)`：`reference_checker(ref)` := `ref in (候选图节点 id 集合 ∪ protocol.bundle claims claim_id 集合 ∪ world_entries world_ref 集合)`。
- 结果转为封闭 dict：`{binding_id, rule_version, params_hash, source_anchor_hash, result, recomputed_result, target_path}`（`recomputed_result == result`；`RuleResult` dataclass 不得直接进 JSON）。
- `applicability_results` = `GatePolicy.applicability_pass(bindings, subject)`。
- `baseline` 臂按协议给定 `gate_policy`（通常空义务/空命题）走同一路径；`knowledge_gate` 标识如需使用则由 `orchestrator.knowledge_gate_identifier(mode, gate_decision)` 导出（DTO 不含该键）。

### 2.7 `assess` 快照与 context 投影（每 attempt 重算）

对每个 `gate_policy.required_propositions[].proposition_id`（命题 `p`）：

- `frozen_snapshot`（`REQUIRED_SNAPSHOT_FIELDS` 全在 + `design_snapshot_hash`）：
  - `compiled_target_ids`：**当且仅当该 attempt 的 `capability_bitmap["L3"]` 为 `true` 时**取「全部必需命题 `proposition_id` 的升序列表」，否则 `[]`（命题统一按 L3 编译位过滤，`ADR-knowledge-003:58`）；
  - `arguments_graph`：`protocol["assess_inputs"]["argument_graph"]`（`nodes` 必须为按节点 ID 索引的 dict）；
  - `claims_projection`：由 `bundle_view["claims"]` 按 `claim_id` 建 dict，字段取 `{content_type, provenance, effective_status, source_hash, anchor, quote}`；
  - `world_registry_projection`：由 `bundle_view["world_entries"]` 按 `world_ref` 建 dict，字段取 `{status, world_tier, review_record, valid_until, as_of, registry_version, source_ref, source_hash, anchor, quote}`（不存在的字段不补造）；
  - `rules_projection`：`{}`；
  - `unresolved_world_conflicts`：`protocol["assess_inputs"]["unresolved_world_conflicts"]`；
  - `evaluator_version`：`"poc-assess/0.1"`；
  - `scope`：`protocol["assess_inputs"]["assess_scope"]`（键名映射 `assess_scope → scope`）；
  - `visible_namespaces`：`protocol["assess_inputs"]["visible_namespaces"]`；
  - `design_snapshot_hash`：`sha256_ref(canonical_json(current_design_graph))`（`canonicalize_snapshot` 保留额外键并纳入哈希 ⇒ 零改 `assess.py` 即绑定当前候选图）；
  - `frozen_snapshot_hash`：`assess.snapshot_content_hash(snap)`（最后计算）。
- `context`（`REQUIRED_CONTEXT_FIELDS` 全在）：
  - `view_version` / `registry_version` / `evaluation_time` / `timezone` 取 `protocol`；
  - `visible_context_hash` = `sha256_ref(canonical_json({"view_hash": bundle_view["view_hash"], "design_snapshot_hash": design_snapshot_hash}))`；
  - `certificate_policy` = 由 `gate_policy.required_propositions[]` 中对应命题的策略项**同源**提取：`{allowed_grades (list), allow_external, allow_world_only, min_document_leaf_count, require_all_document_leaves_verified}`（不得用全局另一份策略）；
  - `proposition_policy_ref` = `"prop:" + proposition_id`（string）。
- 调用唯一 `assess.assess(target_id=p, frozen_snapshot, context)`：领域错误（`unsupported_conflict_type` / `unsupported_attack_target`）捕获 ⇒ 该命题无证书、不可锁 ⇒ 走 §1.3 第 2 类（失败 DTO）。
- `assess_results`（DTO 字段）= `[gate.build_assess_result_entry(proposition_id=p, target_id=p, assessment_result=res, result_hash=sha256_ref(canonical_json(res)))]`（按 `proposition_id` 升序，list）；**内部**喂 `GatePolicy.evaluate_option` 的 `assess_results` 是 `{proposition_id: res}` 的 **dict**（原始 `assess` 结果，非 DTO list），两者分开构造（见 §5.7）。

### 2.8 `work_dir` 与 `store_root`

- `work_dir` 必须是已存在或可创建目录；driver 的产物只落在 `work_dir` 下（系统临时沙箱例外，见 §4.4 第 6 步）。
- 目录布局（相对 `work_dir`）：`official/`、`staging/`、`draft/`、`quarantine/`（`execute_release_flow` 既有布局）＋ `derived/candidates/attempt-<k>/graph.json`（append-only 候选快照）。
- `store_root` 越界校验（`work_dir_escape`）：`store_root.resolve()` 必须满足 `is_relative_to(work_dir.resolve())` **或** `is_relative_to(work_dir.resolve().parent / "store")`（后者承载 change-B 的 `<live_run_dir>/work/store/<sample_key>`）；symlink 逃逸检查用 `resolve()` 后前缀比对。
- 路径基准：`calls[]` 内 `request_path` / `response_raw_path` / `error_record_path` 与 `release_result` 的 `handoff_path` / `release_manifest_path` 一律**相对 `work_dir`**（`knowledge-e2e-live-contract.md` §3.1 例外注）。

## 3. `model_port` 协议

### 3.1 调用签名

```python
result = model_port.call(
    *,
    role=...,        # "D-SPEC" | "D-EVAL" | "D-AUTH"
    layer=...,       # "L1" | "L3" | "L5"（须满足 layers.MODEL_ROLE_BY_LAYER[layer] == role）
    bundle_view=..., # 只读；port 不得修改
    call_meta=...,   # 封闭 11 键（见下）
)
```

### 3.2 `call_meta`（封闭 11 键）

| 键 | 类型 | 约束 |
|---|---|---|
| `call_id` | string | 由 §2.5 派生 |
| `case_id` | string | `seed_input["case_id"]` |
| `arm` | enum | `baseline` / `kb_constrained` / `world_assisted`（**仅**台账/分派，不得进入 prompt 模板变量） |
| `attempt` | int | ≥ 0（当前 attempt 序号） |
| `phase` | enum | 首版恒 `"candidate"`（诊断 author 旁路首版不实现） |
| `meta_vars` | object | = `protocol["meta_vars"]` |
| `requirement_snapshot` | object | 恒非空；= `seed_input["requirement_snapshot"]` |
| `base_graph` | object | 当前工作候选图的**深拷贝**快照（调用前） |
| `author_context` | object \| null | 非 L5 调用为 `null`；L5 调用为冻结对象：`{author_input_option_id, recommendation_ref, selection_policy_hash, precheck_report_hash}` |
| `l4_precheck` | object \| null | 尚未执行 L4 时为 `null`；否则 `{constraint_results, applicability_results, precheck_report_hash}` |
| `feedback_packet` | object \| null | 首 attempt 为 `null`；后续 attempt 为 `recompile.feedback_packet(failures, bundle_view)` 的 5 键结果 |

### 3.3 返回（封闭键）

| 键 | 类型 | 约束 |
|---|---|---|
| `content` | string \| null | 响应正文；失败为 null |
| `http_status` | int \| null | 无响应为 null |
| `observed_model` | string \| null | 响应 `data.model`；缺失 ⇒ `"unverified"` |
| `usage` | object \| null | `{prompt_tokens, completion_tokens, total_tokens}`（全 int）；缺失 ⇒ null |
| `failure_class` | string \| null | provider 9 类之一（§5.1）；成功为 null |
| `request_path` | string | 必有；相对 `work_dir` |
| `request_sha256` | string | 必有 |
| `response_raw_path` | string \| null | 收到响应才有；相对 `work_dir` |
| `response_raw_sha256` | string \| null | 同上 |
| `error_record_path` | string \| null | `failure_class != null` 时必有（脱敏后错误信息；相对 `work_dir`） |
| `prompt_hash` | string | 必有（change-B 渲染器给出） |
| `context_hash` | string | 必有 |
| `rendered_context_refs` | [string] | §2.3 格式 |
| `actual_view_refs` | [string] | §2.3 格式 |
| `render_block_hashes` | [string] | 顺序固定 |
| `request_block_hashes` | [string] | 顺序固定 |
| `content_hash_mismatches` | [string] | 空列表 = 无不一致 |
| `latency_ms` | int | ≥ 0 |
| `cost_minor` | int | ≥ 0（最小货币单位） |
| `cost_complete` | bool | usage 完整可算价 ⇒ true |

- **单点写入**：`request_path` 与 `response_raw_path` 指向的文件**只由 provider 写**；driver 只引用路径与哈希，不写 raw、不读凭据 env、不联网。
- **prompt 渲染归属**：渲染（钉版本链）与 `prompt_hash` / `context_hash` / `rendered_context_refs` / 块哈希全部由 change-B 的 provider 产出；driver 只传 `role` / `layer` / `bundle_view` / `call_meta`。
- **端口违约**：`model_port.call` 抛异常、返回键集不为上表、字段类型不符、`failure_class` 不在 §5.1 provider 9 类、或返回路径解析越出 `work_dir` ⇒ 按 §1.3 第 4 类（internal error 向上抛）。

## 4. 候选 patch 接纳器（唯一）

### 4.1 schema 与键

- schema 文件：`poc/unified-layer-stack/schema/candidate_patch.schema.json`（PoC 侧新增，closed object）。
- 顶层键（全必填）：`patch_version`（固定 `"candidate-patch/1"`）、`role`、`base_graph_hash`（`sha256_ref(canonical_json(当前图))`）、`add_nodes`、`update_nodes`、`add_edges`。
- `add_nodes` 元素：`{id, type, ...允许字段}`（`id` 在 patch 内唯一且不与现有节点冲突）；`update_nodes` 元素：`{id, fields}`（目标必须存在、同 ID 不重复；`fields` **浅替换顶层字段**，不得含 `id` / `type`）；`add_edges` 元素：`{from, to, type}` + 可选 `impact` / `how` / `note`（按图 schema 条件必填）。
- 操作应用顺序固定：`add_nodes` → `update_nodes` → `add_edges`；节点/边数组顺序：保留原序 + 按 patch 顺序追加。

### 4.2 角色允许集（R-α 读法：CHOICE 由 `seed_graph` 提供，不允许新建 CHOICE）

| `role` | 允许 `add_nodes` 类型 | `update_nodes` 允许字段 |
|---|---|---|
| `D-SPEC` | `NEED`（`statement` / `inference_basis` / `confidence` / `falsifier` / `origin` / `subject`）；`REQ`（`statement` / `kind` / `acceptance` / `strength`，且 `strength` **仅允许 `"hard"`**） | `NEED`：`statement` / `inference_basis` / `confidence` / `falsifier` / `origin` / `subject`；`REQ`：`statement` / `kind` / `acceptance`（**禁改 `strength`**） |
| `D-EVAL` | `OPTION`（`instance` / `style` / `decomposition` / `mechanisms` / `costs` / `data_ownership`；其 `id` 必须等于 `seed_graph` 的 `CHOICE.options[].option_id` 之一）；`DRIVER`（`kind` / `metric` / `target` / `weight` / `source_ref` / `measurement`） | `OPTION` / `DRIVER`：同各自 add 字段；`CHOICE`：**仅** `recommendation`，且须为完整对象 `{option, reason, flip_condition}` |
| `D-AUTH` | `ADR`（`context` / `decision` / `consequences` / `supersedes`） | `ADR`：`context` / `decision` / `consequences` / `supersedes` |

- 节点 id 绑定（R-α）：`D-SPEC` 新建 NEED 的 `id` ∈ `protocol["id_slots"]["need"]`；新建 REQ 的 `id` ∈ `protocol["id_slots"]["req"]`；`D-EVAL` 新建 OPTION 的 `id` ∈ `CHOICE.options[].option_id`；`D-AUTH` 新建 ADR 的 `id` ∈ `protocol["id_slots"]["adr"]`（等于 `DESIGN.adr_ref`）。违反 ⇒ `invalid_response_shape`（`reject_reason="id_slot_mismatch"`）。
- 边类型按角色白名单（**同时**须满足原域 `ETYPE` 端点对，`§4.4` 第 6 步校验）：`D-SPEC` ∈ {`expresses`, `refines`, `conflicts_with`}；`D-EVAL` ∈ {`derives`, `conditions`, `constrains`, `assesses`, `claims`, `serves`, `tensions`}；`D-AUTH` = ∅。
- driver 确定性补边（非模型写，§4.5）：`selected_as`、`rejected_in`、`specifies`、`realizes`、`verifies`、`drives`、`serves`（获选 OPTION→全部 NEED）。
- 其余边类型全路径禁写（含 `relaxes`、`obligates`、`supersedes`、`invalidates`、`traverses`、`decomposes`、`justifies`、`composes`、`depends_on`、`exposes`、`consumes`）。
- `DRIVER` 允许 `D-EVAL` 提交：**窄化取代** `ADR-knowledge-002:93` / `ADR-knowledge-004:89`「PoC 不生成/修改 design DRIVER」在本驱动路径的适用（第一层不变；登记于 ADR-knowledge-007）。

### 4.3 禁写字段（任角色、任操作出现即整批拒绝）

`status`、`chosen`、`approved_by`、`world_tier`、`world_ref`、`review_record`、`valid_until`、`as_of`、`rule_bindings`、`certificate`、`assess_result`、`grade`、`handoff_publishable`、`allowed`、`lockable`、`gate_decision`、`specifies`、`selected_as`、`rejected_in`、`relaxes`（后四者为边/字段名）以及 `update_nodes.fields` 内的 `id` / `type`。

### 4.4 接纳器步骤（顺序固定）

1. `json.loads(patch_text)` 失败 ⇒ `ok=False`、`failure_class="unparseable_response"`。
2. 解析成功但**不是 JSON object** ⇒ `invalid_response_shape`。
3. `candidate_patch.schema.json` 封闭校验（多键即拒）、`role` 等于调用 role、`base_graph_hash` 等于当前图哈希 ⇒ 违反即 `invalid_response_shape`（`reject_reason ∈ {schema_invalid, role_mismatch, base_graph_hash_mismatch}`）。
4. 禁写字段 / 越权节点类型 / 节点 id 槽位不符（§4.2 绑定） / 重复 `add_nodes` ID / `update_nodes` 目标缺失或重复 / `fields` 含 `id`·`type` / 非白名单边类型 / 端点不存在或不在补丁后图中 / 空 patch（三类操作全空）⇒ `invalid_response_shape`。
5. 确定性补值：新增 `ADR` 节点补 `status="proposed"`、`approved_by="self"`（模型自报这些字段已在第 4 步整批拒绝，不静默剥离）。`CHOICE` 恒为 `seed_graph` 既有节点（`status="pending"`、`chosen` 缺省），本步骤不新建 CHOICE。
6. 补值后校验：① 原图 `graph.schema.json` 校验（jsonschema + `referencing.Registry` 同时装载 `workflow-transformer/design/schema/graph.schema.json` 与 `common.schema.json`，**不 import 域模块**）；② 结构/端点/`ETYPE` 检查经隔离子进程调 design `validate.validate_structure`（`unified_layer_poc/adapters/design.py` 纯增 `validate_structure` 子进程方法，既有 7 命令不变；临时 `graph.json` 写系统临时目录并在 `finally` 删除）。任一失败 ⇒ `invalid_response_shape`（`graph_schema_invalid` / `graph_structure_invalid`）。
7. 全部通过 ⇒ 返回新图（深拷贝；入参 `graph` 不被修改）。

### 4.5 driver 在 L5 后的确定性补边与前置校验（非模型写）

`D-AUTH` 产物接纳后、进入 L6 前，driver 按冻结规则对候选图补以下边（全部须满足原域 `ETYPE`；**若同 `(from, to, type)` 边已由模型提交则以既有边为准、不重复追加（幂等）**；补后仍须过原图 schema + `validate_structure`）：

- `selected_as`：`from` = `AuthorContext.author_input_option_id` 对应 OPTION，`to` = 目标 `ADR.id`（`ETYPE`: OPTION→ADR；恰 1 条，满足 `four_tuple_consistent` 唯一 `selected_as` 源）；
- `rejected_in`：`from` = `CHOICE.options` 中未被选中的每个 OPTION，`to` = 目标 `ADR.id`，`note` 固定 `"not_selected_by_delegated_policy"`（`len ≥ 1`：`CHOICE.options ≥ 2` 且恰选 1）；
- `specifies`：`from` = 目标 `ADR.id`，`to` = `DESIGN.id`；
- `realizes`：对每个 `ELEM` 节点，`from` = `ELEM.id`，`to` = 其 `source_reqs` 中的每个 REQ id；
- `verifies`：对每个 `MS` 节点，`from` = `MS.id`，`to` = 其 `verifies_reqs` 中的每个 REQ id；
- `drives`：`from` = 目标 `ADR.id`，`to` = 全部 `MS.id`；
- `serves`：`from` = 获选 OPTION，`to` = 全部 `NEED.id`，固定携带 `how=\"delegated_policy_serves_need\"`（`graph.schema.json` 对 `serves` 条件必填 `how`，`minLength: 4`；若模型已提交同 `(from,to,type)` 边则按幂等保留原 `how`；覆盖每个 NEED ⇒ `check_artifacts` 的 `served >= g_need`）。

**L5 后前置校验（进 L6 前；失败记为 `{layer:"L5", failure_code:"native_topology:<code>", target_path:""}` 走 Route C 重入，不进原生 quarantine）**：每个 NEED 有 `refines` 出边；每个 REQ 有 `realizes` 入边；每个 ELEM 的 `source_reqs` 等于其 `realizes` 出边目标集合；每个 `DESIGN` 有 `specifies` 入边且 `len(DESIGN.mitigations) >= len(ADR.consequences.negative)`；`DESIGN.decomposition` 的 `element_id` 覆盖全部 `ELEM`；每个 `DRIVER` 有 `derives`/`conditions`/`obligates` 入边；每个 NEED 有 `serves` 入边；候选图过 `validate_structure`（`ETYPE`/引用完整性）。

## 5. 流程、失败映射与 DTO

### 5.1 失败分类归属（11 类封闭枚举，与 `knowledge-e2e-live-contract.md` §6.1 同一枚举）

| 类别 | `failure_class` | 归属 |
|---|---|---|
| 传输 / 协议 | `timeout`、`rate_limited`、`auth_failed`、`endpoint_unreachable`、`http_5xx`、`empty_response`、`context_length_exceeded`、`content_refused`、`unexpected_tool_call` | provider（`model_port` 返回） |
| 内容解析 | `unparseable_response` | change-A 接纳器 |
| 内容形状 | `invalid_response_shape` | change-A 接纳器 |

- `verdict` 归属（用户裁决，`knowledge-e2e-live-contract.md` §4.3 勘误）：`invalid_response_shape` 归 `verdict="unparseable"`（不计入 `judged_samples`，计入 `failed`）。
- 模型调用失败 / patch 不可接纳：**不得 fail-open**（不得吞成空图继续 `assess`）；该 attempt 记失败，`calls[]` 元素带 `failure_class`，`candidate_graph` 不更新。

### 5.2 per-attempt 状态机（唯一时序；**禁止调用 `RecompileLoop.run()`**）

仅复用 `recompile` 纯函数：`next_reentry_layer`、`failure_fingerprint`、`feedback_packet`（传真实 `bundle_view`，不得传 `_EMPTY_BUNDLE_VIEW`）、`attempt_chain`、`STOP_REASONS`。`attempt` 循环：`k = 0 … max_candidate_attempts - 1`：

1. **基图（按入口）**：`k == 0` ⇒ `seed_graph` 深拷贝（初始入口：跑激活的 L1 `D-SPEC` → L3 `D-EVAL`）；重入 L3 ⇒ 冻结的 L3 入口快照（含此前已接受的 L1 产物；**不重调 `D-SPEC`**，只跑 L3 `D-EVAL`）；重入 L5 ⇒ 冻结的 L5 入口快照（保持已接受的 L3 输入；本 attempt 仅在第 6 步调一次 `D-AUTH`，先经第 5 步 L4 precheck 重跑）。若需重入 L3 而不存在 L3 入口快照（如 attempt 0 的 L1 模型失败）⇒ 基图回到 `seed_graph`，重跑激活的 L1+L3。
2. **L0/L2 确定性层**（不调模型）。
3. **按入口层调用模型**（仅当 `model_role_activation(layer, layer_gates[layer])["allowed"]`）：
   - `k == 0` 或「从 `seed_graph` 重入」：`D-SPEC`（L1）→ 接纳器 → `D-EVAL`（L3）→ 接纳器；
   - 重入 L3（有 L3 入口快照）：跳过 `D-SPEC`，只 `D-EVAL`（L3）→ 接纳器；
   - 重入 L5：跳过 `D-SPEC`/`D-EVAL`（**本步不调模型**），转第 5 步重跑 L4 precheck，由第 6 步冻结 `AuthorContext` 并**唯一调用一次** `D-AUTH` → 接纳器 → §4.5 补边。
   - 每次调用组装 `calls[]` 记录（封闭键见 `knowledge-e2e-live-contract.md` §4.1 `calls[]` 元素），`failure_class` ∈ 11 枚举之一。
   - 每层调用 `LayerRunner.run_layer(layer=…, effective_gate=…, objects_added=…, delta=…, parent_residual_chain_hash=上一层链哈希)`；`objects_added` 每项含 `{kind, id, content_hash, provenance}`（被激活层若产出节点非空则 `objects_added` 不得为空）。
4. **模型/内容失败处理**：
   - 系统性 3 类（`auth_failed` / `endpoint_unreachable` / `context_length_exceeded`）⇒ 立即停机 `evaluation_input_error`；
   - 其余模型/内容失败（8 类）⇒ 生成失败记录 `{layer:"L6", failure_code:"model_failure:<failure_class>", target_path:""}`（`layer="L6"` 使 `next_reentry_layer` 归 `other` ⇒ 重入 L3；attempt 0 的 L1 失败按第 1 步落到 `seed_graph` 重跑），进**第 8 步**的停机/反馈判断；该失败路径不进入 L4 规则求值或 `assess`。
5. **L4 预检**：对候选取值 `rules.evaluate`（§2.6）+ `GatePolicy.applicability_pass` → `constraint_results` / `applicability_results`；失败集合归一化为 `{layer:"L4", rule_id, failure_code, target_path}`（含 `result` 非 `pass` 与适用性失败）。
6. **L5**：所需设计候选综合产物存在且 Gate 允许时：冻结 `AuthorContext`（`preselection_policy` 仅绑定 `recommendation.option`；`recommendation.option` 缺失或不在 `CHOICE.options[].option_id` ⇒ `no_preselected_option` ⇒ 门禁不通过、不进 L5/L6 重算）；`D-AUTH` 调用；`D-AUTH` patch 落图 + §4.5 补边。
7. **L6 全量重评**：对全部预注册强制规则与必需命题重新执行 `rules.evaluate` / `assess.assess` / `GatePolicy.evaluate_option`（防「修 A 坏 B」）；随后执行 §4.5 的 L5 后前置校验（失败按 `layer:"L5"` 记入失败集）。
8. **发布判定与终态**：
   - 全部 expected choice 的 `evaluate_option.allowed` 为真且 L5 后前置校验全过 ⇒ `loop_stop_reason="publishable_candidate_found"` ⇒ `gate.Materializer.materialize` → post-materialization 重算（§5.5；不满足则以 `post_gate_failure` 进 quarantine）→ `execute_release_flow(official_graph=<pre-gate 图>, graph=<物化图>, report_hash=<post 重算 report_hash>, …)`；
   - 否则按失败集判断：`next_reentry_layer(failures)`（混合/L4 ⇒ L3；仅 L5 ⇒ L5 且重跑 L4 precheck，若 L4 结论变化升级 L3）；指纹连续相同 ⇒ `repeated_failure_fingerprint`；反馈不可执行 ⇒ `no_actionable_feedback`；预算耗尽 ⇒ `max_attempts_exhausted`；
   - **最终停机且「有合法候选但未获发布许可」** ⇒ 调一次 `execute_release_flow(knowledge_blocked=True, official_graph=<最后一次合法 pre-gate 候选图>, probe_graph=<按冻结规则做确定性临时物化的副本：CHOICE.chosen=推荐 option（非法则 options[0]）、status="defaulted"，ADR accepted/self>, draft_stop_reason=<最终 loop_stop_reason，∈ STOP_REASONS 且 ≠ publishable_candidate_found>, draft_gate_report_hash=<本次 Gate 报告规范哈希>, inject_failure=native_inject_failure, …)` ⇒ 产 `draft/diagnostics.json`；无合法候选 ⇒ 按 §5.3 规则不调用。
9. **attempt 台账**：每 attempt 一条记录；元素 = `recompile.AttemptRecord.to_dict()` 键 + `parent_attempt_chain_hash` + `loop_stop_reason`（满足 `ADR-knowledge-002:122`）；`attempt_chain` 由 `recompile.attempt_chain(records)` 生成。有合法候选 ⇒ 写 `<work_dir>/derived/candidates/attempt-<k>/graph.json`（状态物化前候选图）；无合法候选失败调用不写 `graph.json`（`design_candidate_hash` 记基图哈希）。
10. 失败 dict 归一化：规则/适用性失败 `{layer:"L4"|"L5", rule_id|binding_id, failure_code, target_path}`；命题失败 `{layer:"L6", proposition_id, failure_code, target_path:""}`；模型/内容失败 `{layer:"L6", failure_code:"model_failure:<failure_class>", target_path:""}`；L5 后拓扑校验失败 `{layer:"L5", failure_code:"native_topology:<code>", target_path:""}`。

### 5.3 失败形态 DTO

无合法候选 / 未获发布许可时，`run_one_arm` 仍返回完整 DTO：

| 键 | 失败形态取值 |
|---|---|
| `candidate_graph` | 无候选 ⇒ `null`；有候选但未获发布 ⇒ 最终候选图（pre-gate 形态） |
| `attempt_chain` | `recompile.attempt_chain(records)` 返回（`records` 可为 `[]`） |
| `layer_runs` | 无候选 ⇒ `[]`；否则**最后一次 attempt** 的 L0–L6 完整条目 |
| `constraint_results` / `applicability_results` / `assess_results` | 无候选 ⇒ `[]`；否则最后一次 attempt 的结果 |
| `gate_decision` | 有 Gate 求值 ⇒ `{handoff_publishable, reason_codes, per_choice}`（§5.7）；无候选 ⇒ `{handoff_publishable: false, reason_codes: [], per_choice: []}` |
| `gate_reason_codes` | = `gate_decision.reason_codes`（无 Gate 求值 ⇒ `[]`；**不**混入传输/解析失败码） |
| `native_chain_results` | 仅当 `evidence` 含**非空** `native_chain.commands`（实际跑了 staging 原生链）时 = 其映射（§5.4）；否则（含 `knowledge_blocked` 与 `post_gate_failure` 原生链前拦截）为 `[]` |
| `release_result` | 8 键映射（§5.4）；无候选时全 `false`/`null` |
| `usage_log_receipts` | 本次 run 的 Store 实读收据（§5.6；可为 `[]`） |
| `ul2_evidence` | §5.8 组装（无候选时各列表为空） |
| `rendered_context_refs` | 已完成调用 `rendered_context_refs` 的并集（去重升序） |
| `calls` | 全部尝试调用台账（每项 = `knowledge-e2e-live-contract.md` §4.1 `calls[]` 元素封闭键） |

**无合法候选的特殊规则**：不写 `official/graph.json`、不产 `draft/diagnostics.json`、不进 staging、`native_chain_results=[]`、`release_result` 路径键为 `null`、`release/` 绝不出现。**有合法候选但未发布**：按 §5.2 第 8 步调 `execute_release_flow(knowledge_blocked=True, …)` 产 `draft/diagnostics.json`，`release_result.loop_stop_reason` = 该文件的 `loop_stop_reason`（∈ `STOP_REASONS` 且 ≠ `publishable_candidate_found`）。

### 5.4 `release_result`（封闭 8 键）与发布链（P2 窄扩展）

`release_result` 键（与 `knowledge-e2e-live-contract.md` §2.2 一致；**不含** `staging_failure_reason`；此处枚举为封闭校验说明，漂移以 §2.2 为准并靠 AC-A11 抓红）：`{release_present, handoff_path, handoff_sha256, release_manifest_path, loop_stop_reason, post_release_check_handoff_ok, handoff_schema_check_ok, post_materialization_conditions_ok}`：

- `release_present` ← `evidence["release_present"]`；`handoff_sha256` ← `evidence["native_handoff_sha256"]`；
- `handoff_path` = `"release/handoff.json"`（仅 `release_present` 时，否则 `null`）；`release_manifest_path` = `"release/release-manifest.json"`（同上）；相对 `work_dir`；
- `loop_stop_reason`：release ⇒ `evidence["release_manifest"]["loop_stop_reason"]`；quarantine ⇒ `evidence["quarantine"]["record"]["loop_stop_reason"]`；draft ⇒ `evidence["draft_diagnostics"]["loop_stop_reason"]`（有候选未发布）；无候选 ⇒ `null`；
- `post_release_check_handoff_ok` ← `(evidence.get("post_release_check_handoff") or {}).get("ok", False)`；
- `handoff_schema_check_ok` ← `(evidence.get("handoff_schema_check") or {}).get("ok", False)`；
- `post_materialization_conditions_ok` ← §5.5 的判定（未物化 ⇒ `false`）；
- `native_chain_results` 元素映射：`{command, exit_code, report_sha256}`（`exit_code ← returncode`；`report_sha256 ← stdout_sha256`，按命令顺序）；**仅当** `evidence` 含非空 `native_chain.commands` 时映射，否则（含 `knowledge_blocked`、`post_gate_failure` 原生链前拦截）⇒ `[]`；
- `staging_failure_reason` 不在 `release_result`：验收从 `<work_dir>/quarantine/failed-staging-*/QUARANTINE.json` 读取断言。

**P2 窄扩展（`native_chain.py` 纯增可选参数；默认参数下既有行为与第一层输出逐字节不变，用户裁决 (a)）**：

- `official_graph: dict | None = None`：写入 `official/graph.json` 的图；缺省 = `graph`。driver 传 pre-gate 图（`pending`/`proposed`），staging 用物化图 `graph`。
- `probe_graph: dict | None = None`：仅 `knowledge_blocked=True` 时沙箱探测用图；缺省 = `graph`（driver 传按冻结规则做临时选择后的物化副本，使 `synthetic_selection=true` 名副其实）。
- `draft_stop_reason: str | None = None`：`knowledge_blocked` 时写 `draft/diagnostics.json.loop_stop_reason`；缺省保持既有值；**合法非空集 = `recompile.STOP_REASONS` 去掉 `publishable_candidate_found`**（满足 `ul.py:218` 的 `draft_loop_stop_reason_invalid` 判据）。
- `draft_gate_report_hash: str | None = None`：同上，缺省保持既有常量（driver 传真实 Gate 报告哈希）。
- `post_gate_failure: str | None = None`：非 null ⇒ 原生链前按 staging 失败处理：`quarantine_staging` + `QUARANTINE.json`（`failed_command="post-gate"`、`staging_failure_reason=post_gate_failure`、`loop_stop_reason="publishable_candidate_found"`、`handoff_publishable=false`）。
- `report_hash` 入 `release-manifest.json` 的值 = **post-materialization 重算的** `DesignGroundingReport.report_hash`（`graph_hash` 绑定 staging 物化图哈希）；`envelope_hash` 传 `None`（change-A 首版不装配 `UnifiedRunEnvelope`；理由见 ADR-knowledge-007）。
- `official/graph.json` 恒为 pre-gate 图（`CHOICE pending`、`ADR proposed/self`）；`official_candidate_graph_hash` 在传入 `official_graph` 时按 `official_graph` 计算（缺省仍按 `graph`，默认输出不变）；`post_gate_failure` 分支在 `evidence` 写入空 `native_chain = {"commands": [], "ok": False, "failed_command": "post-gate", "failure_reason": post_gate_failure}`，使 `native_chain_results` 恒为 `[]` 且不触发 `KeyError`。

### 5.5 `post_materialization_conditions_ok`（写死公式）

物化图 `M = Materializer.materialize(candidate_graph)` 后，driver 必须：

1. 重新 `assess` 全部必需命题（快照重建、`design_snapshot_hash = sha256_ref(canonical_json(M))`）并重算 `GatePolicy`；
2. 条件 = `gate_decision_post.handoff_publishable is True` ∧ 对每个必需命题 post 结果 `grade ∈ allowed_grades` 且不劣于 pre-gate（`_grade_min` 比较同源）∧ `report_post.graph_hash == sha256_ref(canonical_json(M))` ∧ `report_post` 自洽（`report_post.report_hash` 等于以同一输入重算 `bridge.build_report` 的返回值；**不**要求等于 pre-gate 的 `report_hash`）。

任一不满足 ⇒ `post_materialization_conditions_ok=false`，以 `post_gate_failure=<固定机读码>`（如 `post_gate_assess_mismatch` / `post_gate_report_mismatch`）调 `execute_release_flow`（P2 参数）进入 quarantine。

### 5.6 Store 与 `usage_log_receipts`（实算）

- `Store` 根 = `protocol["store_root"]`（§2.8 越界校验）；`clock = lambda: protocol["evaluation_time"]`。
- occurrence：`orchestrator.next_occurrence_slot(run_id=…, attempt_index=k, stage ∈ {pre_gate, post_materialization}, target_id=p, proposition_id=p, bundle_hash=bundle_view["bundle_hash"], certificate_policy_hash=sha256_ref(canonical_json(certificate_policy)))`。
- 审计面（**全 attempt 审计**，落实 `ADR-knowledge-003` §五「不得漏记」与 `ADR-knowledge-002:121`「每次独立评估/世界使用按 ADR-003 生成对应 occurrence 审计」）：对**每个已执行 `assess` 的 attempt**（`stage="pre_gate"`，`attempt_index=k` 落 occurrence 键）的每个必需命题的 `assess` 结果 `assess_raw`，以及若发生物化则对 post-materialization 重算结果（`stage="post_materialization"`），对其 `world_citations` 中每个 `world_ref` 调 `Store.put_if_absent("world_usage_log", occurrence, world_ref, uses=[{"purpose": "assess_world_citation", "result": f"{stage}:{proposition_id}:{assess_raw['availability']}"}], assessment_input_hash=assess_raw["trace"]["assessment_input_hash"], result_hash=sha256_ref(canonical_json(assess_raw)))`（`uses` 元素为 `store.schema.json` 封闭 `{purpose, result}` 非空字符串；`result_hash` 与 §2.7 `build_assess_result_entry` 同源公式；同 `(occurrence, world_ref)` 重放幂等不增记录）。
- `usage_log_receipts` = 按本次 run 的 `(occurrence, world_ref)` 键集合从 Store 实读回的记录（按 `usage_id` 升序；不混入他样本/前次 run 的记录）。
- **`期望收据数`**（与 `knowledge-e2e-live-contract.md` §2.2 的勘误同步）= 上述 `(occurrence, world_ref)` 去重键集合的大小：等价式 `Σ_{k ∈ 已执行 assess 的 attempt} Σ_{p ∈ required_propositions} |set(assess_result_{k, pre_gate}(p)["world_citations"])| + (若物化) Σ_{p ∈ required_propositions} |set(assess_result_{post_materialization}(p)["world_citations"])|`（同 `(occurrence, world_ref)` 去重；`attempt_index` 已在 occurrence 键内 ⇒ 不同 attempt 的同一 `world_ref` 各计一条；无物化则只计 `pre_gate` 各项）。
- 禁止常量/自报 `true`；T13 断言 `len(usage_log_receipts) == 期望收据数`（期望 >0 时非空）。

### 5.7 `gate_decision` 聚合

- `per_choice` = 对 `sorted(gate_policy.expected_choice_ids)` 逐个调用 `GatePolicy.evaluate_option(option=<该 choice 的 CHOICE.recommendation.option>, constraint_results=<归一化 constraint_results>, assess_results=<{proposition_id: 原始 assess 结果 dict}>, choice_id=<choice_id>, applicability_results=<applicability_results>, bindings=<权威绑定列表>, subject=<§2.6 subject>)` 的返回列表（**参数名为 `option`**；`assess_results` 传 dict 而非 §2.7 DTO list）。
- `handoff_publishable` = `bool(per_choice) and all(row["allowed"] is True for row in per_choice) and {row["choice_id"] …} == set(expected_choice_ids)`。
- `reason_codes` = 全部 `per_choice[].reason_codes` 的去重升序；`gate_reason_codes` = `reason_codes`。

### 5.8 `ul2_evidence` 组装（唯一数据源）

- **逐次核对（聚合前，每次端口返回各一次）**：`set(actual_view_refs_i) == set(rendered_context_refs_i)`、`render_block_hashes_i == request_block_hashes_i`、`content_hash_mismatches_i == []`、`set(rendered_context_refs_i) ⊆ expected_view_refs`；任一违例 ⇒ 按 §1.3 第 4 类**端口违约向上抛**（不得用并集抵消掩盖单次错配）。
- driver 在内存保留**每次端口返回**的 `rendered_context_refs` / `actual_view_refs` / `render_block_hashes` / `request_block_hashes` / `content_hash_mismatches`（不依赖 `calls[]` 回取）。
- `expected_view_refs` = §2.3 集合；`rendered_context_refs` / `actual_view_refs` = 各次并集（去重升序）；`render_block_hashes` / `request_block_hashes` = 各次列表按调用时序**直接拼接**（不去重不重排）；`content_hash_mismatches` = 各次拼接。
- `referenced_context_ids` = 本次 run 参与求值的权威 `RuleBinding.source_ref` 转换的 `claim:<id>` / `world:<ref>` 去重升序。
- `quote_verified` = 对 `referenced_context_ids` 中每个条目，核对其在 `bundle_view` 中对应记录存在且 `source_hash` / `anchor` / `quote` 与对应绑定 `source_ref` 完全一致；`referenced_context_ids == []` 时 `quote_verified = true`（此时必须先断言 `referenced_context_ids == []` 这一可观察事实；错 quote / 未授权 ref 的反例必须为 `false`）。
- change-A **不**在 `run_one_arm` 内调用 `ul.evaluate_predicate`（只返回证据包；由测试与 change-B 经唯一 `ul.evaluate_predicate("UL2", …)` 判定）。
- 诚实边界：`quote_verified` 只核到冻结 `Bundle`/`BundleView` 锚点一致性，不冒充原源切片核验（登记于 ADR-knowledge-007 已知残留）。

## 6. 装配顺序与唯一复用（不得复制判定）

| 步 | 调用（既有公开函数） | 产出 |
|---|---|---|
| 输入冻结 | `bridge.validate_bundle_view`、`bridge.validate_bundle`、`canonical.canonical_json`/`sha256_ref`/`sha256_hex` | 校验 + 哈希 |
| 层门控 | `layers.compute_effective_gate`、`layers.model_role_activation` | `effective_gate` 与角色激活 |
| 模型调用 | `model_port.call` → `driver.apply_candidate_patch` | 候选图 + `calls[]` |
| 层执行 | `layers.LayerRunner.run_layer`（显式传 `parent_residual_chain_hash`）、`layers.capability_bitmap`、`layers.residual_append` | `layer_runs`（L0–L6） |
| 规则/适用性 | `rules.evaluate`（含 `reference_checker`）、`rules.validate_rule_binding`、`rules.can_veto`、`GatePolicy.applicability_pass` | `constraint_results` / `applicability_results` |
| 证书 | `assess.assess`、`assess.snapshot_content_hash`、`assess.compute_assessment_input_hash`、`gate.build_assess_result_entry` | `assess_results` |
| Gate | `gate.GatePolicy.evaluate_option`、`orchestrator.knowledge_gate_identifier` | `gate_decision` |
| 发布 | `gate.four_tuple_consistent`、`gate.Materializer.materialize`、`native_chain.execute_release_flow`（P2 参数） | `release_result` + `native_chain_results` |
| 重编译纯函数 | `recompile.next_reentry_layer`、`recompile.failure_fingerprint`、`recompile.feedback_packet`、`recompile.attempt_chain`、`recompile.STOP_REASONS` | `attempt_chain` + 停机原因（**禁止** `RecompileLoop.run()`） |
| 报告 | `bridge.build_report`（用 `protocol["bundle"]`；pre-gate 与 post-materialization 各算一次） | report / `report_hash` |
| 台账 | `orchestrator.next_occurrence_slot`、`store.Store`（`put_if_absent`、`usage_records`） | `usage_log_receipts` |

- **唯一装配**：driver 不得复制 `matrices._knowledge_gate` 等私有装配，不得重写规则/证书/门禁判定。
- **不装配 `UnifiedRunEnvelope`**：change-A 首版 `run_one_arm` 不调 `gate.build_unified_run_envelope` / `orchestrator.build_run_envelope`；`execute_release_flow(envelope_hash=None)`（DTO 与 `published` 谓词均不消费 envelope；`input_manifest` 所需 prompt 制品哈希按用户裁决归 change-B，不得编造）。
- **不改写 UL 判定**：driver 不调用 `ul.evaluate_predicate`；UL 谓词验证由 AC 测试与 change-B 调用唯一 `evaluate_predicate`。

## 7. 命令行（`offline-arms`）

- 唯一形态：`python3 poc/unified-layer-stack/run_poc.py run --scenario offline-arms --out <dir> [--run-id <id>] [--case <case_id>]`。
- `--out`：`offline-arms` **缺 `--out` 时用默认值 `compiler/runs/unified-layer-poc`**（用户裁决 ⑦；其它子命令/scenario 的缺 `--out` 仍为 rc=2）；显式传入允许任意目录（pytest 传 `tmp_path`）；产物落 `<out>/<run_id>/`；`<out>/<run_id>` 已存在 ⇒ 拒绝（rc=2）。
- `--run-id` 可选（默认由 §2.5 `run_id`）；`--case` 可选（选择预注册离线场景：默认正例发布场景；负例如 `gate-blocked`）。
- 运行时分派：新增独立 `SCENARIO_REGISTRY` 处理 `offline-arms`；显式 `registry=` 注入优先语义不变（保 `tests/test_cli_contract.py`）；`MATRIX_REGISTRY` 与 `EXPECTED_MATRICES` 断言不动。
- 离线端口：新增 `unified_layer_poc/offline_scenarios.py`（在既有包内，不新开目录）：导出预注册离线场景（`seed_input`、`bundle_view`、场景端口）与 `OfflineReplayPort`。`OfflineReplayPort` 扮演**端口**角色（不是 driver 的默认端口）：按队列返回结构化 patch **文本**与端口元数据；所有 patch 文本同样经 `apply_candidate_patch` 接纳；它在 `work_dir` 下写请求/响应回执文件并返回相对 `work_dir` 的真实路径与哈希（写文件的是端口，不违「driver 不自建端口 / 不写 raw」）。
- `driver.py` **绝不自建默认端口**（`model_port` 必传）；测试 stub 只在测试内实现。
- `offline-arms` 带 `--live` ⇒ **rc=2**（在既有 `--live` 拦截分支之前显式拒绝）。
- 退出码（D5 语义）：发布成功（`release_present=true`）⇒ `Outcome.PUBLISHED`(rc=0)；驱动正常跑完但未发布（Gate 阻断 / 修复未成功 / 无候选）⇒ `Outcome.GATE_BLOCKED`(rc=3)；输入/参数非法 / 未知 scenario / 目录已存在 ⇒ 2；内部异常（含端口违约）⇒ 1。`--live` 分支仍归 change-B 的 `live-arms`。
- 产物：**不生成** `live-e2e-report.json`；只落驱动目录树（§2.8）；产物 `*.json` 顶层键不得命中 `knowledge-e2e-live-contract.md` §8.6 的 live 专有禁键（若含 `replay_mode`，值不得为 `non_deterministic_model`）；`RDDF_LIVE` 不被读取。
- **preflight（任何模型调用与文件覆盖之前）**：输入校验 → `release/` 与 `attempt-0` 目标冲突预检 → 初始化 Store；冲突 ⇒ 失败形态 DTO（不写/不改旧现场）。

## 8. 守卫与边界

- **前置文档基线提交（用户裁决 (b) 的落地顺序，必须遵守）**：`knowledge-e2e-live-contract.md` 三处勘误 + **本契约与 ADR-knowledge-007 的文档提交**属于 change-A 立项**之前**的前置文档基线，必须在 change-A 立项 base SHA 与实施期运行 `test_guards.py` **之前 commit 落库**（保证 `git diff -- docs/architecture docs/adr` 为空，从而 `boundary_diff_zero` 扫描面零 `-` 行；`AC-A5` 的改动/新增白名单仅约束「change-A 立项 base SHA 之后」的实施改动/新增文件）。不改 `test_guards.py`、不动 9 条 `GUARD_IDS`。
- 新模块在 `test_guards.py::_runtime_files()` 扫描面内 ⇒ 不得 import `socket`/`urllib`/`http`/`requests`/`httpx`/`aiohttp`/`ftplib`/`smtplib`/`telnetlib`/`xmlrpc`。
- 命名：`driver.py` 不得定义 `ul<数字>_*`（`^ul\d+(?:_|$)`；`build_ul2_evidence` 合规、`ul2_evidence` 函数名违规）；不得定义 `^(?:check_)?(?:kg\d+|i\d+|g[12])(?:_|$)` 原生谓词名；Gate-like 函数名（含 `gate`/`allowed`/`publishable`/`lockable`/`authoriz` 子串）内不得调用 `.exists()`/`.is_file()`/`.is_dir()`（存在性检查放非 Gate-like 命名的 IO helper）。
- 不得写 `.get("unresolved_world_conflict_count", <默认值>)`（`test_guards.py:139-155` 判红）；直接按既有字段访问，未求值字段用 `assess` 原样输出。
- `compiler/tests/test_single_impl.py` 的 `check_semantic_judge` 同样扫描新 `driver.py`：函数体内出现 `CHOICE`/`OPTION`/`REQ`/`DRIVER`/`NEED`/`selected_as`/`relaxes` 等 token 时，`return` **不得**返回 `_BOOLISH` 节点（`Name`/`Attribute`/`Call`/`Compare`/`BoolOp`/`UnaryOp`/`Constant`）——即 `return result_dict`（`Name`）与 `return dict(...)`（`Call`）都会判红；只允许 `return {…}` dict **字面量**或裸 `return`（无表达式，`ret.value` 为 AST `None`）；**`return None` 的 `ret.value` 是 `ast.Constant(value=None)`，属 `_BOOLISH`，同样判红**，需返回空结果时写 `return {}` 或拆到不含域 token 的 helper；要把局部 dict 返回出去须先内联为字面量或拆到不含域 token 的 helper；禁 `sys.path` 引用；禁 `design`/`exec_kernel`/`plan_kernel` import。
- 允许新增/纯增的文件（白名单）：`unified_layer_poc/driver.py`（新）、`unified_layer_poc/offline_scenarios.py`（新）、`unified_layer_poc/adapters/design.py`（纯增 `validate_structure` 子进程方法）、`unified_layer_poc/native_chain.py`（P2 纯增可选参数，默认输出不变）、`run_poc.py`（接线）、`schema/candidate_patch.schema.json`（新）、`poc/unified-layer-stack/tests/`（新增测试）；**不变**：`gate.py`/`assess.py`/`rules.py`/`ul.py`；不改归档提案、不改 ADR-knowledge-002/003/004/005 正文、不改 `docs/architecture/unified-layer-poc-predicates.md`、不新开顶层目录。
- 既有 9 条 `GUARD_IDS` 不动；`scan_hash` 随新模块变化属预期；`poc/unified-layer-stack/reports/guards.json` 为 gitignored 文件并由 `GuardSelfTest.setUpClass` 自动重写（不入提交）。
- 新测试源码不引入 `UL1–UL6` 之外的 `UL[0-9]+` 字面量（含注释/docstring）；`UL2` 等既有编号可写。
- 必跑：`python3 -m pytest compiler/tests/test_single_impl.py`（与 `.rddf/commit-gate.json` 对齐）、`python3 -m pytest poc/unified-layer-stack/tests/test_guards.py poc/unified-layer-stack/tests/test_cli_contract.py -q`，以及仓库完整提交门禁命令。

## 9. 判据反向攻击自测样例（T1–T14）

| # | 构造 | 期望结论 |
|---|---|---|
| T1 | 合法 `seed_input` + 协议仅激活 L1（`layer_gates` 使 L1≥0.5、L3/L5<0.5）+ stub 成功 patch | `run_one_arm` 返回 DTO 全键集、可 JSON 序列化；`calls` **恰 1 条**成功调用（`failure_class=null`）；`attempt_chain` ≥1 条 |
| T2 | 5 个输入 code 各一反例：顶层键多余 / `requirement_sha256` 不符 / `bundle_view` 缺键 / `work_dir` 不可建 / `store_root` 逃出 `work_dir` 且不在 `<work_dir>.parent/store` 下（含 symlink） | 分别抛 `seed_input_invalid` / `seed_hash_mismatch` / `bundle_view_invalid` / `work_dir_invalid` / `work_dir_escape` |
| T3 | patch 文本非 JSON | `apply_candidate_patch` ⇒ `ok=False`、`graph is None`、`unparseable_response`；入参 `graph` 深比较不变 |
| T4 | patch JSON 非 object；或缺键/多键；或 `role` 不符；或 `base_graph_hash` 不符 | `invalid_response_shape`（`reject_reason` 对应短码）；`graph is None`；入参不变 |
| T5 | 正例：`D-SPEC` add NEED/REQ（REQ `strength="hard"`）、`D-EVAL` add OPTION（id ∈ CHOICE.options）+ update CHOICE `recommendation`（完整对象）、`D-AUTH` add ADR | 过接纳器；新 ADR 补 `status="proposed"`/`approved_by="self"`；CHOICE 仍 `pending`/`chosen` 缺省；补值后过原图 schema；负例（REQ `strength="soft"`、update REQ `strength`、禁写字段、重复 ID、改 `id`/`type`、悬空边、边缺条件必填、违禁边类型、空 patch）⇒ `invalid_response_shape` |
| T6 | stub 返回 `failure_class="empty_response"` / `"unexpected_tool_call"` / 非法 JSON `content` | 分别记入 `calls[].failure_class`；无候选 ⇒ 失败形态 DTO；spy 断言 `assess.assess` 与 `rules.evaluate` 调用次数为 0（不 fail-open） |
| T7 | 守卫探针 | 新模块无网络 import；`e2e` 不进 `sys.modules`、socket=0；`test_single_impl` 语义判定检查通过 |
| T8 | 两个独立子进程（不同 `PYTHONHASHSEED`/`TZ`/`LANG`）+ 两个全新 `work_dir` 跑同一输入 | 两个 `{相对路径: 文件 sha256}` 字典完全相等且非空；全部 JSON 文件顶层键与 §8.6 禁键交集为空（若含 `replay_mode` 值 ≠ `non_deterministic_model`） |
| T9 | Turn 0 规则失败；Turn 1 相同失败指纹 | `loop_stop_reason="repeated_failure_fingerprint"`；`len(attempt_chain["records"])==2`；链哈希 = `recompile.attempt_chain` 同口径；旧 attempt 快照不被覆盖 |
| T10 | 逐 attempt 不同可执行失败（规则错 `rule_id` 逐次不同） | `loop_stop_reason="max_attempts_exhausted"`；`len(records)==max_candidate_attempts` |
| T11 | ① Turn 0 规则失败 → Turn 1 修复后发布（`release_present=true`）；② Turn 1 修好 A 但破坏原本通过的 B ⇒ 仍被拦；③ 仅 L5 失败 ⇒ 重入 L5 且重跑 L4 precheck | 三种场景断言对应 `release_present` / `loop_stop_reason` / `calls` 中角色调用序列 |
| T12 | ① `native_inject_failure="check_handoff"`；② post-materialization 不一致（固定反例） | quarantine：`release/` 不存在、`release_result.release_present=false`、`loop_stop_reason="publishable_candidate_found"`、`QUARANTINE.json` 有 `staging_failure_reason`（② 指向 post-gate 码） |
| T13 | 合法发布路径（含 world 依赖用例） | `release_present=true`、`handoff_publishable=true`、`len(native_chain_results)==7` 且全 `exit_code==0`、`len(usage_log_receipts)==期望收据数`（>0）、`evaluate_predicate("UL2", ul2_evidence)["passed"] is True` 且 `referenced_context_ids` 非空（空集口径仅单独单测，不作正例） |
| T14 | 同 `work_dir` 二次运行（`release/` 已存在） | preflight 即拒：返回失败形态 DTO、不覆盖 `release/` 与 `attempt-0`、二次运行的 `calls` 为空（spy 模型调用 0 次） |

## 10. 验收分层

- change-A 全部验收均为**离线确定性**（stub/`OfflineReplayPort` + 固定 `seed_input`；不需凭据、不触网、不写仓库数据目录）。
- 真实 LLM 调用、报告 schema、凭据与凭据前缀、`e2e/` 实验根归 change-B（ADR-knowledge-006）；change-A 不宣称「第二层已可运行」。
