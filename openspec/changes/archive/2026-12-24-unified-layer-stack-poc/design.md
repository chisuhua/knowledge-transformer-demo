# unified-layer-stack-poc · 设计文档（实施级定案）

> **归属**：本文件由**执行该 change 的 agent（build / builder 角色）**撰写，是 `rdd-builder` P1 的 `design.md`（技能边界：`rdd-builder` **不**生成 design.md）。
> **上游真源**：`docs/adr/ADR-knowledge-00{2,3,4,5}-*.md`（均 `Draft`，修订轮 oracle 3 轮 + critic 1 轮闭合）+ `docs/architecture/unified-layer-poc-predicates.md`（`UL1–UL6` 唯一判定式真源）+ `.rddf/improvements/unified-layer-stack-poc.md`（固定输入 D1–D8 + AC-1–AC-15）。
> **纪律**：本文件**只定实施口径**，**不复制** `UL1–UL6` 判定式与 `assess` 的证书代数（复制即第二真源，违反 `ADR-design-011` 单实现纪律）。凡与上游 ADR 冲突，以 ADR 为准；本文件与 ADR 冲突 ⇒ 属 `design_drift`，**必须停手上报**，不得静默选边。
> **AC 映射**：AC 编号见 improvement 的 `## Acceptance`（15 条）；本文件每个 D 条目末尾标注它服务的 AC。

## 1. 目标与非目标

**目标**：在 `poc/unified-layer-stack/` 内实现一个**自包含、可证伪、可重放**的 Unified Layer Stack PoC——同一 L0–L6 骨架下，`kb_constrained` 与 `world_assisted` 两条路径用受治理知识约束 design 编译，并由分级门禁决定能否产出与 `examples/design-e2e` 同级终态的 `handoff.json`。

**非目标**（与 improvement D4/D8 一致）：不改 `docs/research/`、不改 4 篇 ADR 正文、不改 `ADR-design-011`、不改 `ADR-knowledge-001`、不改 `compiler/` / `workflow-transformer/` / `examples/` 的生产代码与 schema；不实现原生 S7/G1/G2/I12–I14；不做多架构 CHOICE；不做 `preselection_policy` 偏离分支；不实现 `world_conflict` 冲突派生档位；不引入第三方依赖。

## 2. 架构概览

```
输入 (需求快照 + KB 视图 / world registry 视图)
  └─ L0 结构解析与输入冻结 ──────────────► SourceSnapshot / world 视图冻结 (registry_version)
       └─ L1 忠实抽取 ─► L2 概念对齐 ─► L3 论证图与候选 ─► L4 规则求值与适用性
            └─ L5 跨源一致性（含 world 冲突登记）──► L6 纯函数 assess + GatePolicy + 原子发布
                 ▲                                          │
                 └──── 路线 C：有界跨层重编译主环（失败 → 结构化反馈 → 新 attempt）◄─┘
```

- **两条对象流**：`knowledge_objects`（KB claim / world 外部前提 / 规则绑定）与 `design_objects`（REQ / OPTION / CHOICE / ADR）。跨流只经显式 ID/哈希引用（`ADR-002` §一.3）。
- **唯一跨域载体**：`KnowledgeConstraintBundle`（冻结输入）→ 角色/阶段可见 `BundleView` → prompt K2 块 → 模型输出候选图 → 确定性求值 → `DesignGroundingReport` → Gate。**不写 `EXT`/`DRIVER`**。
- **三条主环**：①离线固定响应矩阵（第一层，阻塞验收）；②路线 C 有界重编译（知识定向变异保护环）；③真实无工具 LLM 对照（第二层，**非阻塞**）。

## 3. 模块与落点表

| 模块 | 落点 | 职责 | 契约指针（只引用） |
|---|---|---|---|
| 编排与 CLI | `poc/unified-layer-stack/run_poc.py` + `unified_layer_poc/orchestrator.py` | `verify` / `run` 子命令、退出码契约（D5）、阶段编排、三终态路由 | `ADR-002` §五、§六；D5 |
| 层执行 | `unified_layer_poc/layers.py` | L0–L6 共享 Block 模板、`effective_gate` 读取、`LayerNorm` 契约检查、能力位 | `ADR-002` §一.2、§五.5 |
| 最小 Store | `unified_layer_poc/store.py` + `schema/store.schema.json` | 7 目录合同、原子写、`put_if_absent`、视图投影 | `ADR-004` §一、§二 |
| 纯函数证书 | `unified_layer_poc/assess.py` | 双叶证书、四分支聚合、证人选择、封闭 DTO、`trace` 策略指纹 | `ADR-003` §一–§四 |
| 规则求值 | `unified_layer_poc/rules.py` | `RuleBinding` 12 键封闭求值、算子白名单、`unknown`/`error` 语义 | `ADR-004` §三.2；`ADR-005` §二.1 |
| 门禁 | `unified_layer_poc/gate.py` | `UnifiedRunEnvelope`、`GatePolicy`、单命题可锁谓词、四元组、唯一 P7 前置检查 | `ADR-005` §一–§三 |
| 跨域桥接 | `unified_layer_poc/bridge.py` | `Bundle`/`BundleView`/`Report` 单向哈希链、可见性过滤 | `ADR-004` §三.1、§五 |
| 子进程适配器 | `unified_layer_poc/adapters/{design,knowledge}.py` | 原域 CLI 包装、JSON stdin/stdout、超时/上限/退出码分类 | `ADR-002` §五.3；`ADR-004` §五 |
| UL 谓词实现 | `unified_layer_poc/ul.py` | `UL1–UL6` 唯一实现（判定式只读真源） | `docs/architecture/unified-layer-poc-predicates.md` |
| 有界重编译 | `unified_layer_poc/recompile.py` | 路线 C 主环、attempt 台账、反馈包、三终态证据 | `ADR-002` §6.2 |
| 守卫 | `poc/unified-layer-stack/tests/test_guards*.py` | 9 条结构守卫 + 「关掉它必须红」自检 | `ADR-002` §五.2；AC-1 |
| 既有守卫扩展 | `compiler/tests/test_single_impl.py`（**纯增量**） | 扫描面扩到 `poc/**/*.py` | `ADR-011` §1；AC-1/AC-14 |

## 4. D 表：实现级歧义定案

> 需求 improvement 的 **D8** 把 12 组「两种读法都自洽」的歧义交给 `design.md` 钉死。下表逐条给出**唯一口径** + **落点** + **服务的 AC**。凡与上游 ADR 冲突 ⇒ `design_drift`。

### D1 `effective_gate` 的来源

**口径**：`effective_gate` 是**该层的输入**，由编排器按 `ADR-002` §五.5 的阈值策略**从冻结输入确定性计算**后注入该层；**不是**上一层派生，**不是**模型自报。
- 有模型候选的层：`effective_gate` = 该层候选调用的实测 Gate（确定性 Gate 求值器输出）。
- 纯确定性层（L0 结构解析、L4 规则求值、L6 门禁）：`effective_gate` 记 `1.0`（无候选即无 Gate 门），并记 `gate_applicable=false`。
**落点**：`layers.py::compute_effective_gate(layer, frozen_inputs)`；`layer_runs[layer].effective_gate` / `.gate_applicable`。
**AC**：AC-2。

### D2 层位 Gate 不足时的产物形态

**口径**：层**仍然执行到"读 Gate 并据此跳过模型调用"为止**，并**保留** `layer_runs[layer]` 条目（可观测性要求：`UnifiedRunEnvelope` 必须有 `layer_runs[L0..L6]`）；该条目记 `status="skipped_low_gate"` + `objects_added=[]` + 失败原因 `gate_below_threshold`；`capability_bitmap[layer]=false`；该层**不产生任何增量对象**；受影响目标按 `ADR-002` §五.5 返回 `not_compiled`（L3 为 `availability="not_compiled", grade=None`）。
**落点**：`layers.py::run_layer()` 的早退分支 + `layer_runs` 构造。
**AC**：AC-2、AC-6。

### D3 `LayerNorm` 校验哪些字段

**口径**：每层统一校验 **4 项通用契约** + **层特有项**：
1. **对象类型**：增量对象符合该层输出契约的类型与字段集；
2. **引用可解析**：新增对象的全部引用 ID 能在「本层输入 ∪ 前序残差」中解析；
3. **哈希链可复算**：`residual_chain_hash` 按 D4 可复算一致；
4. **追加语义**：只追加，不改写既有残差对象。
层特有项：L1 = 锚点/span/schema 通过；L2 = 对齐不产生 `sameAs` 断言（不高于上游置信）；L3 = 规则签名 + 前提类型 + 禁止写 `CHOICE.status/chosen` 与 `ADR.status/approved_by`；L4 = 算子在白名单内 + 必填字段齐；L5 = `world_tier`/`verified`/`resolved_by`/`grade` 未被模型写入；L6 = envelope 结构与哈希域（`telemetry` 在哈希域外）。
**落点**：`layers.py::layer_norm_report(layer, delta, context)`；报告落 `layer_runs[layer].layer_norm_report_hash`。
**AC**：AC-2、AC-3。

### D4 残差流哈希链算法

**口径**：`object_ref = {kind, id, content_hash, provenance}`；`residual_chain_hash_{n+1} = sha256(canonical_json(residual_chain_hash_n) || canonical_json(object_ref))`（两段规范 JSON 字节直接拼接，不加分隔符）；起点 `residual_chain_hash_0 = sha256(canonical_json({"input_manifest_hash": <manifest 哈希>}))`；**完整 SHA-256，不截断**（原域 16 位 `h()` 只作 `native_design_hash` 单独记，不参与本链）。
**落点**：`layers.py::append_to_residual()`；`layer_runs[layer].residual_chain_hash`。
**AC**：AC-2、AC-11。

### D5 canonical JSON 与 `result_hash` 的定义

**口径**：
- canonical JSON = `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`；参数固定进 `input_manifest.canonical_json_params`。
- `H(A_p)` ≡ `sha256(canonical_json(AssessResult 全量（含 `trace`）))`。
- **`result_hash` 是 `AssessResult` 之外的字段**（由 envelope / Report 携带），值 = `H(A_p)`；**`AssessResult` 内部不含 `result_hash`**（避免自引用）。⇒ `ADR-003` §三 的 10 个顶层键**就是**完整集合，不再增删。
- `assessment_input_hash` = `sha256(canonical_json({"target_id", "frozen_snapshot_hash", "context", "evaluator_version"}))`（`frozen_snapshot` 内容寻址 ⇒ 用其哈希；`context` 全量含 `certificate_policy`/`proposition_policy_ref`/`timezone`/`evaluation_time`）。
**落点**：`assess.py::canonical_json()` / `assess.py::compute_assessment_input_hash()`；`gate.py` 消费。
**AC**：AC-8、AC-11、AC-12。

### D6 `assessment_occurrence_id` 的生成输入

**口径**：`assessment_occurrence_id = sha256(canonical_json({"run_id", "attempt_index", "stage", "target_id", "proposition_id", "bundle_hash"}))[:32]`。`stage ∈ {"pre_gate", "post_materialization"}` ⇒ **同一命题在预门禁与 staging 物化后的两次评估是两个不同 occurrence**（这是 D5/D6 与 ADR-003 §五「相同输入槽位重放不增记录」不冲突的关键：物化改变了图 ⇒ 输入不同 ⇒ 新的 occurrence）。
**落点**：`orchestrator.py::next_occurrence_slot()`。
**AC**：AC-8、AC-11。

### D7 `Bundle` / `BundleView` / `Report` 的绑定与封闭规则

**口径**：
- **封闭规则**：三者各自有 JSON Schema（`additionalProperties: false`），**字段清单的唯一真源在 `poc/unified-layer-stack/schema/`**；本表只列**契约必需**（即 AC 断言的必填字段），schema 不得与之冲突；schema 变更须同步本表（同一 PR）。
- **必绑哈希**：`KnowledgeConstraintBundle` → `source_snapshot_hash` + `world_snapshot_hash` + `rules_hash` + `view_version` + `registry_version` + `bundle_hash`；`BundleView` → `bundle_hash` + `allowed_namespaces_hash` + `role` + `phase` + `view_hash`；`DesignGroundingReport` → `bundle_hash` + `graph_hash` + `assessment_input_hash`（列表）+ `constraint_results_hash` + `report_hash`。
- **不绑定**：`visible_context_hash`（属 `context`，不进 Report）；`telemetry`（在任何哈希域外）。
- `Report` **禁模型编写**（只能由确定性求值器产生）；`Bundle`/`BundleView` 是**冻结输入**（只读）。
**落点**：`schema/{bundle,bundle_view,design_grounding_report}.schema.json` + `bridge.py`。
**AC**：AC-3、AC-6、AC-11。

### D8 `world_conflict` 的目标命中口径

**口径**：**登记时**（L5 冲突检测产出登记时）沿支持前提闭包把冲突涉及的目标展开成 `target_proposition_ids[]`，冻结进登记项；**运行期不做闭包展开**（避免 assess 内做图遍历）。命中判定 = `assess` 的 `target_id ∈ target_proposition_ids`。**不是** claim ID 与命题 ID 直接相等（两者不同 ID 空间），**不是**运行时沿前提闭包命中。
**落点**：`orchestrator.py` 的 L5 登记器 + `assess.py::conflict_index_hit()`。
**AC**：AC-7。

### D9 多命题共享目标 / 同命题多策略引用的键

**口径**：
- occurrence 键 = `(assessment_occurrence_id, world_ref)`（ADR-003 §五已定）；occurrence 内含 `target_id` 与 `proposition_id` ⇒ **两个命题共享同一 target ⇒ 两个不同 occurrence ⇒ 两条 usage 记录**（各 occurrence 一条）。
- 同一 occurrence 内**重复**的 `world_ref` ⇒ 合并为**一条**多用途记录（`uses[]` 有序去重）。
- 同一命题被多个 `(choice_id, option_id)` 引用 ⇒ **一个** occurrence（occurrence 不含 choice/option），但 `GatePolicy` 侧对每个 `(choice_id, option_id)` 组合各判一次可锁谓词；策略不同的两次评估 ⇒ **两个** occurrence（`context.certificate_policy` 不同 ⇒ `assessment_input_hash` 不同 ⇒ occurrence 输入不同 ⇒ occurrence_id 必含 `certificate_policy` 哈希）。
⇒ **修正 D6**：occurrence 的生成输入**追加** `certificate_policy_hash`。
**落点**：`orchestrator.py::next_occurrence_slot()` + `assess.py` 的 usage 聚合。
**AC**：AC-8、AC-11。

### D10 attempt 粒度与重入层级

**口径**：
- **attempt = 一个新候选 design 图**（`attempt_index` 递增）。单角色 **prompt 重试**在 attempt 内部（记 `role_retry_count`），**不**产生新 attempt、**不**消耗 `max_candidate_attempts`。
- 混合失败（L4 类 + L5 类同时出现）⇒ 重入**最早失败层**：含 L4 类失败 ⇒ 重入 **L3 候选生成**；仅 L5 类失败 ⇒ 重入 **L5 author 候选生成**。
- 仅 L5 重入**必须重跑 L4 预检**（L4 预检须对同一候选仍成立）；若 L4 预检结论改变 ⇒ 视为 L4 类失败 ⇒ 升级为重入 L3。
- `repeated_failure_fingerprint` 的「连续两个 attempt」**把初始候选算作第 1 个**（attempt 0 参与比较）⇒ attempt 0 与 attempt 1 指纹相同即触发。
- 诊断用 `provisional_draft=true` 的 author 调用：**不**消耗 `max_candidate_attempts`（它不是候选），但受独立预算 `max_diagnostic_author_calls`（默认 **1**）约束；其输出**只**进 run 外临时草稿沙箱、**绝不**写回 `official/`。
**落点**：`recompile.py::classify_failures()` / `recompile.py::next_reentry_layer()` / `recompile.py::attempt_chain()`。
**AC**：AC-5、AC-12。

### D11 `not_applicable` 的载体

**口径**（ADR-005 §二.1 已定，此处只定落点）：
- **逐规则** N/A ⇒ 独立集合 `applicability_results[]`（每项 `{binding_id, applicability, scope_hash, reason_code}`）；**不**进 `constraint_results`；**不**充当任何 mandatory 规则的 `pass` 替身。
- **baseline 模式的知识门禁总体标识** ⇒ `gate_decision.knowledge_gate = "not_applicable"`（envelope 顶层）。
- 两者都**不**进 `constraint_results`；`constraint_results` 的结果枚举固定 `{pass, fail, unknown, error}`。
**落点**：`gate.py::applicability_pass()` + `unified_layer_poc/orchestrator.py` 的 envelope 构造。
**AC**：AC-11、AC-12。

### D12 子进程适配器的错误分类码

**口径**：枚举固定 6 类 —— `timeout` / `nonzero_exit` / `bad_json` / `stdout_polluted` / `output_too_large` / `spawn_failed`。
- 任一类 ⇒ 该层 `layer_runs[layer].status="failed"` + `failure_code=<上述之一>`；**PoC 首版不自动重试**（避免与 `max_candidate_attempts` 混算）；重试只由路线 C 的 attempt 机制显式发起。
- `timeout` 额外计入 `subprocess_timeouts` 计数；`spawn_failed` 与 `nonzero_exit` **不**合并（前者是环境故障、后者是被测命令的真实失败）。
- 适配器必须设 `PYTHONDONTWRITEBYTECODE=1`、隔离 `cwd`、清空 `PYTHONPATH`；域目录出现 `.pyc` ⇒ 适配器守卫失败（AC-1 的 `native_adapter_really_called` 守卫覆盖）。
**落点**：`adapters/base.py::classify_failure()`。
**AC**：AC-10、AC-11。

### D13 `required_support` 的首版语义（与 ADR-004 §三.2 一致）

**口径**：恒 `null`；非 `null` ⇒ schema 阶段结构化「不支持」错误（**不是** `unknown`）。支持强度只由 ADR-005 的 `allowed_grades`（命题级）与 `require_all_document_leaves_verified`（叶级）决定。
**落点**：`schema/rule_binding.schema.json`（`additionalProperties:false` + `const:null`）+ `rules.py` 的加载期校验。
**AC**：AC-9。

### D14 论证图模型（AND / OR / 叶）

**口径**（ADR-003 §二.2–§二.4 的 PoC 最小可实现形态）：
- `arguments_graph.nodes[id] = {"type": "claim"|"external_premise", "premises": [ids]}` —— 节点自身的
  `premises` 是 **AND** 集（全部必须成立，路径 cap 取最弱）。
- `arguments_graph.support_edges = [{"from", "to", "type": "supports"}]` —— 指向同一 `to` 的多条边是
  **OR** 备选（各自独立完整路径）。
- **叶** = 无 `premises` 且无入边的节点；其证据取 `claims_projection`（须 `observed`+`verbatim`+
  `effective_status ∈ {asserted, verified}`）或 `world_registry_projection`（须 `active`+已审核+
  未过期+未取代）。
- **被评估目标自身的 claim/world 记录不是支持叶**（它是被评估对象）。
- 环 ⇒ 该前提分支 `circular_support`，不得自举。
- **攻击边**：`support_edges` 内 `type == "attacks"` 的边（`{"from", "to", "resolved"}`）表示对 `to` 的攻击；`resolved` 缺省视为 `false`（未消解）。只有 `to == 被评估目标` 的**未消解**攻击参与聚合；攻击源**去重**后计入 `unresolved_rebuttal_count`；挂在目标闭包**中间节点**上的攻击 ⇒ `unsupported_attack_target`（不静默忽略）。
- **攻击强度** = 攻击源在同一闭包中的 **pre-attack base**（由 `_complete_paths(attacker)` 求得，**不**递归调用攻击源的 `assess()`、**不**对攻击源施加目标侧的攻击降级）。

**`required_premises` 住在 `trace` 内**（不是 DTO 顶层键）——`AssessResult` 顶层键**恰好 10 个**
（§5.1），失效前提必须**保留**在 `trace.required_premises` 中并同时产出 `invalid_premise` gap
（ADR-003 §二.2）。

**落点**：`assess.py::_complete_paths()` / `assess.py::_required_premises()`。
**AC**：AC-6、AC-7。

## 5. 契约细则（字段级）

### 5.1 `AssessResult` 顶层键（**封闭，恰好 10 个**，不增不删）

`availability` / `grade` / `gaps` / `citations` / `world_citations` / `selected_base_certificate` / `conflict_witnesses` / `unresolved_rebuttal_count` / `unresolved_world_conflict_count` / `trace`。
（`ADR-003` §三已定；本文件只确认**不增**策略字段——策略指纹走 `trace`。）

### 5.2 `conflict_witnesses[]` 每项（**固定 5 键**）

`{claim_or_world_ref, role, base, citation_refs, world_citation_refs}`；`role ∈ {support, attack}`；首版 `world_citation_refs` 恒空、`claim_or_world_ref` 恒为 claim ID（world_conflict 不进图）。

### 5.3 `trace` 必含键

`assessment_input_hash` / `proposition_policy_ref` / `canonical_certificate_hash` / `applied_caps` / `path_trace` / `attack_trace` / `conflict_index_hit`（布尔）/ `uncomputed_fields`（本 PoC 内恒含 `unresolved_world_conflict_count`）。 / `required_premises`（**住在 `trace` 内**——DTO 顶层键恰好 10 个，不含该字段；ADR-003 §二.2）。
⇒ **「未求值」的机判标记**：`trace.uncomputed_fields` 显式列出**未求值**的字段名（首版 = `["unresolved_world_conflict_count"]`）；成功路径必须有该标记且值非空，错误路径无 DTO。AC-7/AC-8 断言它。


### 5.3b `assess()` 快照规范化与证书唯一选择（Task 3 深化定案）

- **快照规范化（AC-6「字节一致」的前提）**：`frozen_snapshot_hash` 必须对**声明顺序**不敏感——
  `canonicalize_snapshot()` 把语义为集合的数组排成规范序：`compiled_target_ids` / `visible_namespaces` 升序、
  `arguments_graph.support_edges` 按规范 JSON 字节排序、`nodes[*].premises` 升序、`unresolved_world_conflicts`
  按规范 JSON 字节排序。**只改枚举顺序，不改图本身** ⇒ 不改任何档位结论。
  调用方生成快照时用 `snapshot_content_hash()`（与 `assess()` 同口径）。
  ⇒ 打乱节点/边声明顺序 ⇒ 同一 `frozen_snapshot_hash` ⇒ 同一 `assessment_input_hash` ⇒ **trace 字节一致**。
- **内容敏感性边界**：规范化**只**抹平顺序，不抹平内容——改任一字段仍必须改变哈希（有测试钉住）。
- **ADR-003 §二.3 步骤 6（策略过滤 + 全序键）**：先冻结 `top_base_paths`（`path_base == base_support` 的路径），
  再在其中按 `certificate_policy` 过滤（`allow_external` / `allow_world_only` / `min_document_leaf_count` /
  `require_all_document_leaves_verified`；`allowed_grades` 属**门禁层**，不在此过滤），
  最后按全序键 `（path_base 降序, 不同 pinned world_ref 数升序, canonical_certificate_hash 升序）`
  取**唯一** `selected_base_certificate`；末位是证书内容哈希 ⇒ 选择**不依赖声明顺序**。
  无合格路径 ⇒ `selected_base_certificate = null` + gap `no_policy_eligible_certificate`。
- **cap gap 必须逐源产出**（ADR-003 §二.4）：使所选路径低于 `closed` 的**每个**来源都要有 gap——
  asserted 文档叶 ⇒ `evidence_asserted`；外部前提按 `world_tier` 封顶 ⇒ `external_premise_cap`。
  只对**被选中的路径**产出（未入选路径的 cap 不进 gaps）。
- **DTO 单一真源**：`schema/assess_result.schema.json`（closed，`additionalProperties:false`）
  是顶层 10 键与 `trace` 键集的唯一真源；`assess()` 每次产出后用 `Draft202012Validator` 自校验，
  违例 ⇒ `result_schema_violation` 结构化输入错误（**不**放行半成品 DTO）。

### 5.4 `RuleBinding` 顶层键（**精确 12 个**）

`rule_id` / `rule_version` / `binding_status` / `source_ref` / `target_path` / `operator` / `selector` / `expected` / `scope` / `mandatory` / `required_support` / `on_unknown`。
`source_ref` 子结构封闭 `{claim_id|world_ref（互斥 oneOf）, source_hash, anchor, quote}`；`selector ∈ {scalar, list_all, list_none}`；`scope` 承载条件与适用范围（原「scope/condition」合并）；`on_unknown="block"` 固定。

### 5.4b `RuleBinding` 求值口径（Task 5 定案）

- **键集合封闭 vs 取值域判定分层**：顶层**恰好 12 个键**（schema `additionalProperties:false`）⇒ 未知顶层键 = **结构错误 `SchemaError`**（schema 阶段硬拒，**不是**业务 `unknown`）；而 `operator` / `selector` 的**取值域由求值器判定**（不在 schema 层枚举硬拒）——否则 ADR-004 §三.2「算子未登记 ⇒ `unknown`」这条规则将不可达。
- **`unknown` 与 `error` 分流**（ADR-004 §三.2）：目标路径不存在 / 不在白名单 / 类型不符 / 来源哈希或锚点失效 / `operator` 或 `selector` 未登记 / 必需评估未编译 ⇒ `unknown`；工具执行异常（如引用检查器抛错）⇒ `error`。
- **白名单目标路径**：`opt.{modality,hedge,conditions,claim_ids}` / `req.{necessity,priority,constraints}` / `ref`。
- **`mandatory` 的阻断判定与 scope 适用性归门禁层**（UL3 的 `applicability_results` 与义务合取，Task 9）；本模块只出事实（`pass`/`fail`/`unknown`/`error`）与硬门禁资格 `can_veto()`（`candidate` 只进提示/诊断通道）。
- **哈希口径**：`params_hash` = 除 `rule_id` 外整条绑定的 canonical SHA-256；`source_anchor_hash` = `source_ref` 的 `{source_hash, anchor, quote}` 的 canonical SHA-256（两者均为 `sha256:<64 hex>`）。
- **来源校验的适用性**：仅当 subject 带 `sources` 投影时才校验来源哈希/锚点；无投影 ⇒ 该项**不适用**（不判 unknown），有投影但缺该条目 ⇒ `unknown`（`source_not_found`）。

### 5.5 `GatePolicy` manifest 冻结集

`expected_mandatory_binding_ids` / `required_propositions[]` / `expected_choice_ids` + 各 choice 的委派选项映射策略 + 发布委派授权；`recommended_route` 来自 planner handoff；`allowed_grades` 为**显式集合**（禁字符串大小比较）。

### 5.6 `UnifiedRunEnvelope` 顶层键

见 ADR-005 §一；**额外**固定：`gate_decision.knowledge_gate`（D11）、`layer_runs[L0..L6]`（每项含 `effective_gate`/`gate_applicable`/`status`/`objects_added`/`residual_chain_hash`/`layer_norm_report_hash`/`failure_code`）、`assess_results[]`（每项含 `proposition_id`/`target_id`/`availability`/`grade`/`gaps`/`selected_base_certificate` 引用 + **`result_hash`**（= `H(A_p)`，D5））、`constraint_results[]`、`applicability_results[]`、`hypothesis_channel`、`existing_domain_checks`、`gate_decision`、`artifacts`、`telemetry`（**哈希域外**）。

### 5.7 Store 记录字段（唯一真源 = `poc/unified-layer-stack/schema/store.schema.json`）

四类记录的字段清单在 schema 文件里（closed schema，`additionalProperties: false`，写入前用 `Draft202012Validator` 校验 —— 与 `workflow-transformer/design/validate.py`、`check_artifacts.py`、`workflow-transformer/knowledge/validate.py` 同一做法；`jsonschema` 是本仓**既有**依赖，不是新增）。

| 记录 | 落点 | 关键字段 |
|---|---|---|
| `claim` | `claims/{claim_id}.json` | `claim_id`/`content_type`/`provenance`/`modality`/`hedge`/`conditions`/`initial_status`（**不可变**：同内容重复写幂等，不同内容覆盖 ⇒ `StoreError`） |
| `governance_event` | `governance/{event_id}.json` | `event_id`/`claim_id`/`type ∈ {verified,withdrawn,superseded}`/`operator ∈ {human, rule:*}`（**禁 `model`**）/`base_view_version`/`turn_id`/`review_record`/`scope`/`grounds`/`at`（**append-only**） |
| `turn` | `turns/{turn_id}.json` | `turn_id`/`view_version`/`parent_view_version`/`claimset_hash`/`source_snapshot_hash`/`written_at`/**`claim_ids`** |
| `usage_record` | `world_usage_log/{sha256(occurrence‖world_ref)}.json` | `usage_id`（= `sha256:` + H(occurrence, world_ref, assessment_input_hash, result_hash)）/`assessment_occurrence_id`/`world_ref`/`assessment_input_hash`/`result_hash`/`uses[]`/`at` |

- **`claim_ids` 是对 ADR-004 §一 `turns/` 字段清单的 PoC 最小扩展**：视图投影需要「某 claim 在哪个 view 出现」的关联，而 `claimset_hash` 单靠哈希**无法还原成员**；不登记该字段则 `project_effective_status(view_version)` 只能返回「有治理事件的 claim」，无法投影完整有效视图。扩展**只增不改**，不放松 ADR-004 的任何约束（`turns/` 仍是 append-only 的批次元数据）。
- **时钟必须注入**：`Store(root, clock)` 的 `clock=None` ⇒ `StoreError`（ADR-design-004：禁 `DEFAULT_CLOCK` 静默回退）；`written_at`/`at` 取注入值 ⇒ 同一输入两次提交的字节可复算。
- **哈希字段格式**：记录内哈希字段一律 `sha256:<64 hex>`（`sha256_ref`）；原域 16 位截断 `h()` 另存 `native_design_hash`，**两者不混用**（ADR-004 AC-MAP-4）。

### 5.8 提议污染判定 `T = ∅`（Task 8 定案）

- **四集合并集**：`T = generated_proposal_hashes ∪ proposal_write_hashes ∪ proposal_read_hashes ∪ injected_proposal_hashes`
  （ADR-002 §7；四集合来自适配器调用台账 / Store 写入日志 / proposal 读取日志 / prompt 组装台账，**非模型自报**）。
- **判定**：`T = ∅ ⇒ branch_kind = "clean"`、`contains_unreviewed_proposal = false`；
  `T ≠ ∅ ⇒ branch_kind = "hypothesis_draft"`、`contains_unreviewed_proposal = true`，
  **即使提议生成后从未被读取或回注**；`injected` 维度**不可省**——零生成/零写/零读但 prompt 注入 ⇒ 仍污染。
- **`branch_kind` 取值域**：`{"clean", "hypothesis_draft"}`。ADR-005 §二只钉死了草稿子分支的取值
  （`branch_kind="hypothesis_draft"`）；干净分支取 `"clean"` 是本 PoC 的落盘取值，便于 `POLLUTION` matrix 自描述。
- **落点**：`unified_layer_poc/orchestrator.py::pollution_verdict()`；矩阵注册与落盘在 Task 11。

## 6. 失败隔离与三终态
- 预门禁/修复环失败 ⇒ 唯一产物 `draft/diagnostics.json`（`diagnostic=true`/`publishable=false`/`synthetic_selection=true`/`candidate_graph_hash`/`candidate_attempt_chain_hash`/`loop_stop_reason` ≠ `publishable_candidate_found`）。
- 进入 staging 后失败 ⇒ `staging/` 整体移入 `quarantine/failed-staging-*/`，同级 `QUARANTINE.json` 记 `candidate_attempt_chain_hash` / `loop_stop_reason`（**恒** `publishable_candidate_found`）/ `staging_failure_reason` / 失败命令 / `official/` 图哈希 / `handoff_publishable=false`。
- 成功 ⇒ staging 内原子 rename 为 `release/`；`release/` 在任何失败分支**从不出现**；`release-manifest.json` 记 native handoff 完整 SHA-256 / `native_design_hash` / Bundle/Report 哈希 / `candidate_attempt_chain_hash` / `loop_stop_reason` / `publication_scope="example_equivalent_handoff"` / `s7_release={"status":"not_evaluated","reason":"poc_scope"}`。
- 诊断沙箱在 run 目录**之外**（系统临时目录），退出即销毁；run 内不留裸 `draft/graph.json`、裸 `draft/artifacts/`、裸 `handoff.json`。

## 7. 验证策略：AC ↔ 测试 ↔ 守卫

| AC | 载体（`--matrix` / 命令） | 主守卫 |
|---|---|---|
| AC-1 | `verify --matrix STRUCT` | 9 条结构守卫 + 自检 + `mapping_coverage_no_orphan` |
| AC-2 | `verify --matrix LAYER` | D1/D2/D3/D4 的产物形态断言 |
| AC-3 | `verify --matrix CAND` | 候选状态链 + schema 合法 |
| AC-4 | `verify --matrix POLLUTION` | `T = ∅`（含 injected）三反例 |
| AC-5 | `verify --matrix ROUTEC` | D10 的 attempt/重入/三终态 |
| AC-6 | `verify --matrix CERT` | 双叶/OR/AND/环/确定性 |
| AC-7 | `verify --matrix ATTACK` + `--matrix WCONFLICT` | 四分支 + 双反例 + `trace.uncomputed_fields` |
| AC-8 | `verify --matrix POLICY` | 策略指纹（`trace` + `assessment_input_hash`）+ DTO 封闭 + 使用审计 |
| AC-9 | `verify --matrix STORE` | 目录精确集合 + 治理投影双夹具 + RuleBinding 封闭性 |
| AC-10 | `verify --matrix FAILURE` + `--matrix REPLAY` | 三终态 + 幂等 + 模式隔离 |
| AC-11 | `verify --matrix UL` | UL 编号集合三方相等 + 义务全集 + 可锁谓词 |
| AC-12 | `verify --matrix CAUSAL` | 同候选差分（M0/M2）+ 阴性对照 + 原生链终态对齐 |
| AC-13 | `verify --matrix P7` + `--matrix MUTATE` | 唯一 P7 前置拒绝 + 变异环 |
| AC-14 | 三域 unittest + `sha256sum -c` + `git diff --exit-code` | 零改动面 + 单命令可触发 |
| AC-15 | `run --live`（**非阻塞**） | `replay_mode` / 分母 / CPC `undefined` 分支 |

**守卫的「关掉它测试必须红」自检**：每条守卫须有一个**故意失效**的变异样本（注入违规实现 / 改判据 / 改字段名），断言守卫**变红**且报出**具体**错误码；禁止只断言「非零退出」。

## 8. 实施顺序（6 阶段，依赖硬序）

1. **阶段① 骨架与基础设施**：`run_poc.py`（`verify`/`run` + 退出码 D5）+ 最小 Store（7 目录 + 原子写 + 视图投影）。
2. **阶段② 证书与规则**：快照冻结 + `assess`（双叶 + D5 哈希口径 + D8 索引门禁输入）+ 四分支聚合 + `RuleBinding` 12 键求值。
3. **阶段③ 门禁与桥接**：`Bundle`/`BundleView`/`Report` 链 + 子进程适配器（D12）+ `GatePolicy` + 状态物化 + staging 原子链 + 唯一 P7 前置检查。
4. **阶段④ 谓词与守卫**：`UL1–UL6` 实现 + 9 条结构守卫 + `compiler/tests/test_single_impl.py` 扫描面**纯增量**扩展。
5. **阶段⑤ 离线矩阵与路线 C**：第一层固定响应矩阵（G1–G8 + M0/M1/M2/M8 + 因果可证伪）+ 路线 C 主环与变异环。
6. **阶段⑥ 重放 / 回归 / 对照**：确定性重放与幂等键 + 三域非 live 回归总门禁 + 第二层真实 LLM 对照（非阻塞）。

**每阶段的出口**：该阶段对应的 `--matrix` 全绿 + 该阶段的守卫自检红 ⇒ 才进下一阶段；任一阶段红 ⇒ 停在该阶段（不跳阶段）。

## 9. 遗留与残留（实施期不得静默处理）

1. **未消解 world 冲突不跨 run 继承**（improvement D1）：run 内登记，下一 run 读不到 ⇒ 未来若需跨 run 继承须另立 ADR 扩 Store 合同。
2. **`review_status` 取值域**：登记项固定 `pending_review`（沿用 K72 边 status 域；首版恒为未消解）—— 只在本文件定，**不**改 ADR-003。
3. **`required_support` 首版恒 `null`**（D13）：将来若启用须另立决策。
4. **多架构 CHOICE / `preselection_policy` 偏离分支 / `world_conflict` 冲突派生档位**：均**不做**（improvement D1/D2），实现时若发现需要 ⇒ `design_drift`，停手上报。
5. **原域 S7/G1/G2/I12–I14**：不实现，`s7_release=not_evaluated` 如实标注。
6. **语义盲区**：自然语言语义是否被知识支撑、模型潜在记忆、未召回知识、未选方案是否恰当 —— 一律**不**设词面机判，只按预注册人工 gold/rubric 统计，与 UL 结果分栏（AC-12/AC-15 的报告字段已固定）。
