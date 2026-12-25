# Knowledge Store 规格

状态：附属规格
核心架构：《knowledge_transformer_architecture_v3.md》
当前版本：v3.15.3

## 范围

本规格定义 Knowledge Store 的最小落地边界：L0–L6 产物的字段约定、Document / Claim / Turn 记录、CurrentView 投影、supersession / conflict / patch 事件结构、治理记录与 `effective_status` 投影，以及 K42 的合法状态转移与终态规则。v3.10 新增世界知识注册表 `world/` 与 `world_usage_log/` 的存储位置、`registry_version` 与 `view_version` 正交的投影口径、`world_conflict` 边结构（K69–K73；schema 与治理细节见 `world_knowledge_spec`）。

不包含：L0–L6 的架构语义与抽取算法（见主文档 §4）、论证档位计算（见 `argument_graph_spec`）、查询期临时态生命周期（见 `session_and_intake_spec`）、世界知识条目 schema 与信任分级（见 `world_knowledge_spec`）、多租户、访问控制、存储引擎、运维、SLO、容灾与部署方案。本规格与主文档冲突时以主文档为准。

统一摄入接缝（v3.15）：代码与表格继续由现有层管道写入，不另建状态机。SourceSnapshot、content_format / claim_kind、多态 anchor、追加 SourceBinding 和冻结工具配置见 `structured_intake_spec:§3.2–3.5`；SourceBinding 必须随 Turn 持久追加并在固定视图校验，不改历史 claim 的 anchor，也不计独立佐证。保存 ExtractionBundle / replay_manifest / accepted与failed units 的提交清单（`structured_intake_spec:§6.3`），L0/L1 候选不等于已发布知识。原字段兼容文本适配器；新公共字段由统一规格定义。

## 依赖

- 主文档 §0（设计原则、术语、输入分层与 K68 证据纪律）
- 主文档 §1（统一层栈与残差流位置）
- 主文档 §4（L0–L6 层定义与各层产物字段）
- 主文档 §5（Append-Only 多版本存储、MVCC、视图计算、Sandbox、冻结基座与可重算派生）
- 主文档 §6.2（Turn 元数据）
- 主文档 §7.9（世界知识层：`world/` 注册表、`registry_version` 正交）
- 主文档 §10（K1–K94 不变量权威表，特别是 K2 / K3 / K4 / K8 / K10 / K11 / K12 / K13 / K21 / K30 / K35 / K36 / K37 / K38 / K42 / K44；K69–K73；K87–K94 草案）
- 关联规格：`argument_graph_spec`（论证图与档位的派生边界）、`session_and_intake_spec`（不落库的查询期临时态、`intake_inbox`）、`world_knowledge_spec`（世界知识注册表 schema、信任分级与治理）

## 核心定义

### 3.1 存储目录

```
KnowledgeStore
├── claims/{claim_id}.json          # 不可变 claim 记录（创建时内容 + 初始状态）
├── edges/{edge_id}.json            # 冲突 / 关系 / supersession 边
├── concepts/{concept_id}.json      # 归一化概念
├── norms/{norm_id}.json            # 规范条目
├── inferred/{inference_id}.json    # 推理产物
├── arguments/{graph_id}.json       # 论证图节点 / 边（派生，按 Turn 追加）
├── documents/{doc_id}.json         # 文档元数据
├── turns/{turn_id}.json            # Turn 元数据
├── governance/{record_id}.json     # 追加治理记录（append-only）
├── world/{entry_id}.json           # 世界知识注册表条目（v3.10，按 version 追加修订，只增不改；见 world_knowledge_spec）
├── world_usage_log/{log_id}.json   # 世界知识使用审计日志（v3.10，append-only）
└── current_view/active_claims.json # 当前有效视图（计算得出，可重建）
```

`current_view/` 是派生视图而非事实源；任何写入只能追加到 `claims/`、`edges/`、`concepts/`、`norms/`、`inferred/`、`arguments/`、`documents/`、`turns/`、`governance/`、`world/`、`world_usage_log/`，不得就地修改既有记录（K2 / K11）。`world/` 与 `world_usage_log/` 的写入主体受限：世界知识条目只能经人工审核、确定性工具或规则化导入追加（LLM 只能提议），每次引用世界条目追加一条使用日志（K73，详见 `world_knowledge_spec:§4.2`）。

### 3.2 冻结基座与可重算派生

| 类别 | 层 | 典型产物 | 冻结语义 |
|---|---|---|---|
| 冻结基座（源级物化） | L0 + L1 | structure、anchor、verbatim claim、claimset_hash | 落盘即冻结，不可重算；Recompile 只能产生新 Turn，跳过层复用引用（K21） |
| 可重算派生 | L2–L6 | concepts / aliases、relation edges、norms、inferred_relations、argument_graph、conflict / supersession edges、release_manifest | 按 Turn 追加；可被新 Turn 重算或取代（追加新记录 + 新边，不改历史）；受门控与 `capability_bitmap` 约束 |

不落库的查询期临时态：Path G 的 `thought_trace`（K51）与会话级 `session_state`（K61）不属于任何一级；`intake_inbox`（K67）位于 Knowledge Store 之外（详见 `session_and_intake_spec`）。

世界知识注册表 `world/`（v3.10）也不属于 L0–L6 任何一层，不进统一层栈、不改门控向量、不进入 `claimset_hash` 的源文档抽取语义；它是独立的只读注册表，按 `version` 追加修订并按 `registry_version` 投影（K73；详见 `world_knowledge_spec`）。世界条目不是 claim，不写入 `claims/`，不参与 K1 / K5 锚点与数字守恒语义，也不得被 `citations` 引用（K69 / K70）。

### 3.3 版本与投影

- 每个 Turn 产生新的 `claimset_hash`；新 claims / edges / 治理记录绑定 `turn_id`。
- `view_version` 是某一 Turn 之后的知识视图时点；`effective_status` 由固定 `view_version` 对 `governance/` 中 `turn_id ≤ view_version` 的记录投影得到，历史视图不读取未来事件（K42）。
- 状态不是强度排序；`verified ↔ disputed` 双向均合法；`superseded` / `withdrawn` 是终态，无出边（K42）。
- **`registry_version`（v3.10）：** 世界知识注册表每次登记 / 修订 / 撤回使其单调递增；它与 `view_version` 正交——`view_version` 锚定知识视图时点（Turn），`registry_version` 锚定世界知识注册表投影时点。`assess()` 在评估时点固定的 `registry_version` 投影下解析 `external_premise` 的 `world_ref`，历史评估不读取未来注册表变更（K42 精神、K73）。`registry_version` 与 `world_usage_log/` 均为追加记录、可重放。

### 3.4 证据资格字段

只有 `provenance=observed`、`content_type=verbatim`、锚点有效且 `status ∈ {verified, asserted}` 的 claim 才可作为论证图中的 `evidence` 节点。`computed`、`inferred` 不因计算或重放日志升级为证据；`hypothesized` 不进入论证图，须经人工审核后形成新 Turn 的 `hypothesis_verified` claim（K45 / K55 / K68、主文档 §7.6.2）。

世界知识条目（v3.10）**永远不具证据资格**：它不写入 `claims/`、不是 `evidence` 节点、不得作为 `supports` 边起点、不得进入 `citations`；只能经 `premise` 边成为 `reasoning_step` 的 `external_premise` 外部前提，并在回答中落入独立的 `world_citations` 数组（K70 / K71）。

## 详细规则

### 4.1 L0–L6 产物字段约定

| 层 | 必含字段 | 约束 / 说明 |
|---|---|---|
| L0 | `turn_id`、`input_type`（`document \| query \| document_update`）、`source_doc_id`、`doc_hash`、`structure{sections[], tables[], uncertainty_regions[{span,type,confidence}]}`、`routing{intent, complexity_score, gate_vector, path_template}` | L0 门控恒 1.0；退化区域 `table_degraded` 下传（K23）；不确定区域不得产出 `verbatim` |
| L1 | `claims[]`、`claimset_hash`；每条 claim 字段见 §4.2 | L1 门控 ≥ 0.3（K26）；锚点保真（K1）、数字守恒（K5）、去重哈希（K35）；`hedge_conflict` 依据 K30 与主文档 §4 L1 处理 |
| L2 | `normalized_concepts[{concept_id, canonical_name, aliases[], hierarchy{parent, children[]}}]`、`alignment_edges[{from_claim, to_concept, alignment_type, confidence}]` | Gate=0.0 直通；0.3 仅实体对齐；1.0 全量；不确定性下传（`structure_confidence < 0.7` 时继承） |
| L3 | `relations[]`、`inferred_relations[]`、`process_graphs`、`temporal_sequences`、`argument_graph{graph_id, turn_id, claimset_hash_binding, nodes[], edges[]}` | Gate=0.0 直通；≥0.5 建关系图；每条 `inferred_relations` 独立成 `reasoning_step` 节点并满足 K31–K33 / K55 / K60 |
| L4 | `norms[{norm_id, claim_ref, deontic_operator, strength, subject, action, condition_ref, condition_status, scope, effective_date, source_authority}]` | Gate 由 `compute_l4_gate` 条件激活（主文档 §2.4）；条件性义务 `condition_ref` 非空且可解析（K13）；道义内容不进真值冲突轨道（K39） |
| L5 | `conflict_edges[]`、`review_queue` 相关条目 | 三层检测；`resolved_by` 不得为 model（K40）；互斥值显式登记 CONFLICT（K41）；低权威不得自动取代高权威（K12）；显式 supersession（K10） |
| L6 | `governance_decisions`、`review_queue[{item_id,type,target_claim,reason,priority,created_at,escalation_deadline}]`、`release_manifest{turn_id, claimset_hash, accepted_claims, pending_review, conflicts_resolved, conflicts_unresolved, capability_bitmap, excluded, pending_review_items, inherited_layers}` | 超时条目升级为 high 并在当前视图标记未解决反馈区域（K37）；`release_manifest` 记录能力位图与继承层 |

层产物必须随残差流只增不改（K2）；门控为 0.0 的层不产出记录，`capability_bitmap` 显式标未编译，`excluded` 记录层与原因（K3 / K4 / K27）。

### 4.2 Claim 记录 schema

```jsonc
{
  "claim_id": "claim_turn003_042",
  "turn_id": "turn_20261215_003",
  "content": "数据处理者应当在七十二小时内通知监管机构",
  "normalized_content": "数据处理者应当在72小时内通知监管机构",
  "content_type": "verbatim",
  "status": "asserted",
  "anchor": {
    "doc_id": "doc_legal_2024_v2",
    "section": "3.2.1",
    "span": [450, 498],
    "quote": "数据处理者应当在七十二小时内通知监管机构"
  },
  "modality": "obligation",
  "qualifier": "72小时内",
  "as_of": "2024-06-01",
  "origin": {
    "source_doc": "doc_legal_2024_v2",
    "section_path": "第三章 > 3.2 数据泄露 > 3.2.1",
    "doc_version": "v2"
  },
  "confidence": 0.92,
  "confidence_bounds": {
    "source_confidence": 0.95,
    "structure_confidence": 0.88,
    "extraction_confidence": 0.92
  },
  "view_disagreements": [],
  "hedge_annotations": [],
  "agent_query_trace": {
    "query": "entity=数据处理者, action=通知监管机构",
    "historical_hits": 2,
    "duplicates_found": 0
  },
  "claim_dedup_hash": "sha256:c4a8..."
}
```

规则：

- `status` 字段在 claim 文件中只保存创建时初始状态（通常为 `asserted`）；后续状态一律由治理记录投影得到，不得就地改写该字段（K2 / K11 / K42）。
- `content_type` 取值受主文档 §0.5 输入分层约束：`hypothesis` 属探索性假设，不进 default 视图（K45）；`hypothesis_verified` 仅由经审核的新 Turn 产出；推断内容须标 `inferred`（K31）。
- 对 observed/verbatim 源事实，文本 anchor 的 quote 必须逐字等于固定源版本 span 处内容；代码/表格等多态 anchor 则必须由格式 resolver 在固定 doc_hash 下解析，校验源载荷、payload_hash 及所有必要上下文，不要求伪造文本 span/quote（K1/K93，structured_intake_spec:§3.5）。数字、单位与格式上下文必须忠实于源载荷，派生换算另带 premises/replay（K5）；退化区域不得产 verbatim（K23）。
- 相对时间表述（目前 / 今年 / 最新 / 当前 / 近期）须绑定 `as_of = source_doc.issued_at`，否则标 `unresolved_time` 且不进 default 视图（K38）。
- `hedge_score ≥ 0.5` 的交叉校验以主文档 §10 K30 为权威判定，标 `hedge_conflict` 并向下游传播 hedge 状态（K30 / K34）；规格不另行定义不同公式。
- `claim_dedup_hash = sha256(content + anchor + modality)`，已存在相同哈希则跳过写入（K35）。
- 条件性义务对应 claim 的规范条目须定位 `condition_ref`（K13）。

### 4.3 Document 与 Turn 记录

Document 记录最小字段：`doc_id`、`doc_hash`、`issued_at`、`source_authority`（`regulation | internal_policy | runbook | personal`）、`turn_id`、`version`、`input_type`。`issued_at` 是相对时间绑定与时效校验的依据（K38）；`source_authority` 用于权威分级（K12）。

Turn 元数据 schema：

```jsonc
{
  "turn_id": "turn_20261215_003",
  "parent_turn_id": null,
  "input_type": "document",
  "input_hash": "sha256:a3f2...",
  "routing": {
    "intent": "compile_full",
    "path_template": "B",
    "gate_vector": [1.0, 1.0, 1.0, 1.0, 0.8, 1.0, 1.0],
    "gate_source": "template_B + deontic_override_L4"
  },
  "layer_execution": {
    "L0": { "gate": 1.0, "status": "success", "agent_queries": 0 },
    "L1": { "gate": 1.0, "status": "success", "agent_queries": 12, "claims_produced": 42 },
    "L2": { "gate": 1.0, "status": "success", "agent_queries": 8 },
    "L3": { "gate": 1.0, "status": "success", "agent_queries": 5, "inferred_relations": 3, "argument_graph_nodes": 4, "argument_graph_edges": 3 },
    "L4": { "gate": 0.8, "status": "success", "agent_queries": 3, "gate_override": "deontic_density" },
    "L5": { "gate": 1.0, "status": "success", "agent_queries": 15, "conflicts_detected": 3 },
    "L6": { "gate": 1.0, "status": "partial", "pending_review": 1 }
  },
  "compilation": {
    "claimset_hash": "sha256:b7e1...",
    "claims_produced": 42,
    "claims_accepted": 40,
    "claims_rejected": 2,
    "edges_produced": 8,
    "conflicts_detected": 3,
    "conflicts_resolved": 2,
    "conflicts_unresolved": 1,
    "hedge_conflicts": 1,
    "inferred_relations": 3,
    "argument_graph_nodes": 4,
    "argument_graph_edges": 3
  },
  "capability_bitmap": {
    "L0": true, "L1": true, "L2": true, "L3": true,
    "L4": true, "L5": true, "L6": true
  },
  "excluded": {},
  "created_at": "2026-12-15T10:00:00Z",
  "claimset_version": 1
}
```

规则：

- `capability_bitmap` 对每个已编译文档非空且长度等于层数（K4）；门控 0.0 或跳过的层标明未编译并记入 `excluded`（K3）。
- 任一层 LayerNorm FAILED 时，Turn 记录保留失败状态但不提交 Sandbox 产物（K36，见 §4.7）。
- Inner Turn（思考内循环）不产生正式 Turn 记录，仅查询审计，不更新 `current_view`（K51）。
- Recompile 产生新 `turn_id` 与新 `claimset_hash`，跳过层以 `inherited_layers` 复用旧产物引用；不得修改历史 Turn（K21）。

### 4.4 CurrentView 与视图解析

`current_view` 是计算得出、可重建的结构：

```jsonc
{
  "view_version": "turn_20261215_003",
  "claims": ["claim_turn003_042", "..."],
  "computed_at": "2026-12-15T10:00:05Z",
  "based_on_turns": ["turn_20261215_001", "turn_20261215_002", "turn_20261215_003"],
  "unresolved_conflicts": 1,
  "flags": ["unresolved_feedback_region"]
}
```

解析函数：

```python
def resolve_current_view(store: KnowledgeStore) -> CurrentView:
    all_claims = store.list_claims()
    superseded_ids = set()

    for edge in store.list_edges(type="supersession"):
        if edge.resolution_status in ("auto_resolved", "manually_resolved"):
            superseded_ids.add(edge.to.claim_id)

    active_claims = [c for c in all_claims if c.claim_id not in superseded_ids]

    for edge in store.list_edges(type="contradiction"):
        if edge.resolution_status == "pending_review":
            mark_conflict_unresolved(active_claims, edge)

    return CurrentView(
        claims=active_claims,
        computed_at=now(),
        based_on_turns=store.list_turn_ids(),
        unresolved_conflicts=count_unresolved(store)
    )
```

视图语义：

- `resolve(turn_id=None)` → 最新有效视图；`resolve(turn_id="turn_017")` → 该 Turn 时点的知识状态；`resolve(turn_id="turn_003", include_superseded=True)` → 含被取代历史。
- 固定 `view_version` 时，只投影 `turn_id ≤ view_version` 的治理记录，不得读取未来事件；`effective_status` 与 active 集合均由该投影决定（K42）。
- `supersession` 边状态为 `auto_resolved` / `manually_resolved` 时旧 claim 退出 active；`withdrawn` 投影后同样不进入 active 引用。
- `contradiction` 边 `pending_review` 时标记 `conflict_unresolved`，不自动选边（K8 / K40）。
- `current_view` 更新必须原子化，校验 supersession 链完整性后才切换；它是可重建缓存，不是事实源。

### 4.5 Supersession / Conflict / Patch 事件结构

冲突与关系边统一记录在 `edges/{edge_id}.json`：

```jsonc
{
  "edge_id": "edge_001",
  "type": "contradiction | supersession | extension | world_conflict",
  "from": { "turn": "turn_003", "claim_id": "claim_turn003_042" },
  "to":   { "turn": "turn_017", "claim_id": "claim_turn017_103" },
  "evidence": "turn003: '阈值100' vs turn017: '阈值200'",
  "resolution_status": "auto_resolved | pending_review | manually_resolved",
  "resolved_by": null,
  "resolution_evidence": null,
  "claimset_hash_binding": "sha256:b7e1..."
}
```

`type=world_conflict` 的 `from` 为 `world_ref`（如 `"world:world_units_kw_to_mw@1"`）而非 claim 引用，`to` 仍为 `claim_id`；`evidence` 记录双方陈述。

规则：

- `type=supersession` 只在文档明确"取代 / 废弃"或高权威源否定低权威源时允许自动处理；不得隐式取代（K10）。
- `type=contradiction` 不可自动裁决，进入 review_queue，状态 `conflict_unresolved`（K8）；`resolved_by ∈ {human, rule:authority, rule:recency, rule:non_negotiable}`，永不为 `model`（K40）。
- `type=extension` 为纯增量，可自动处理。
- `type=world_conflict`（v3.10）：由 L5 冲突检测候选或人工发现时登记，进 `review_queue`；`resolved_by ∈ {human, rule:authority, rule:recency, rule:non_negotiable}`，禁止 `model`（K40 / K72）；未消解时在 `assess()` 中按未消解反驳处理并产生 `world_conflict_unresolved` 缺口；不得自动改写文档 claim 的 `status`、`claimset_hash` 或世界条目，回答须并列 `citations` 与 `world_citations` 双方来源（K72；详见 `world_knowledge_spec:§4.6`）。
- 低权威不得自动取代高权威（K12），只能标 `challenge`。
- 边绑定 `claimset_hash_binding`；目标 claim 被新 Turn 取代时边自动标 `stale`。
- 互斥值组必须存在显式 CONFLICT 登记（K41）。
- 状态变化的追加治理记录写入 `governance/`，不得改写边或 claim 文件；patch 同样以追加记录表达，若纠正涉及 claim 内容，必须通过新 Turn 的新 claim + supersession 边落地，不得修改历史 claim（K2 / K11 / K21）。

### 4.6 治理记录与 `effective_status` 投影

```jsonc
{
  "record_id": "gov_001",
  "claim_id": "claim_turn003_042",
  "turn_id": "turn_20261215_010",
  "base_view_version": "turn_20261215_009",
  "action": "verified | disputed | withdrawn | superseded | patch",
  "operator": "human | rule:authority | rule:recency | rule:non_negotiable",
  "reason": "依据与说明",
  "scope": "核验对象与范围（verified 必填）",
  "grounds": ["依据列表（verified 必填）"],
  "created_at": "2026-12-15T11:00:00Z"
}
```

投影规则：

- claim 文件只保存创建时内容与初始 `status`；后续 `verified` / `disputed` / `withdrawn` / `superseded` / patch 一律追加治理记录。
- 每条记录绑定 `turn_id` 与其依据的 `base_view_version`；`effective_status(claim, view_version) = project(governance_records where turn_id ≤ view_version)`，历史视图不读取未来事件（K42）。
- `verified` 必须携带核验记录且 `scope`、`grounds` 非空；抽取或重放通过不等于现实为真，标 `verified` 而无核验记录即违反 K42。
- 合法状态转移（K42 配套表）：

```
asserted  → verified | disputed | superseded | withdrawn
verified  → disputed | superseded | withdrawn
disputed  → verified | superseded | withdrawn
superseded → (终态，无出边)
withdrawn  → (终态，无出边)
```

- K42 约束合法转移与终态不可回退，不定义五个状态的强弱排序；`verified ↔ disputed` 双向合法（改变的是追加记录，历史不回退）。
- 终态 `superseded` / `withdrawn` 无出边；任何试图从终态转出的记录被拒绝。
- 反馈队列条目超时 `> TIMEOUT_DAYS` 升级 `priority=high`，并在当前视图 `flags` 加 `unresolved_feedback_region`（K37）。
- 世界知识条目（v3.10）的登记 / 修订 / 撤回由注册表自身的 `version` 递增与 `supersedes` 链跟踪（详见 `world_knowledge_spec:§4.2`），**不进** `governance/` 下 K42 的五个 claim 状态转移表；`governance/` 只承载 claim 的状态事件；`world_usage_log/` 为独立 append-only 审计日志（K73）。

### 4.7 Sandbox 与提交

- Turn 产物先写临时 Sandbox；所有已编译层 LayerNorm 通过后才原子提交到 Knowledge Store（K36）。
- 任一层 LayerNorm FAILED：整个 Turn 产物丢弃，不发布部分结果，不更新 `current_view`（K36）。
- **K36 与 `partial_with_gaps` 的作用域区分：** K36 的 LayerNorm 是**层间契约校验**（层级作用域）；`partial_with_gaps` 是**单元级**失败隔离（`structured_intake_spec:§6.3`）。某层存在 `failed_units`（带缺口单元）不使该层 LayerNorm 判 FAILED，不触发"整个 Turn 产物丢弃"；仅当层的契约校验本身 FAILED，或策略为 `strict` 且任一 requested unit 失败时，才整体丢弃。
- 提交采用 compare-and-swap（CAS）语义：仅当 `expected_view_version == current_view_version` 时才追加记录并原子切换 `current_view`（校验 supersession 链完整性），否则不提交并进入重检测；CAS 唯一定义见 `structured_intake_spec:§7.4(c)`。门控 0.0 层不产生记录（K27）。
- **Commit receipt 原子性（P1-21）：** `commit_receipt` 的写入与 `current_view` 的切换是单次 CAS 操作的一部分；要么两者都成功（产物 + 回执 + 视图版本原子切换），要么两者都不发生。`commit_receipt` 存在即表示提交已成功，`checkpoint_recovery_spec:§3.4` 据此幂等回填 intake，不重复提交。该规则唯一定义于此，其他规格只做交叉引用。
- `partial_with_gaps` 策略下（`structured_intake_spec:§6.3`）：Sandbox 校验通过后，`accepted_units` 的产物整体提交，`failed_units` 的推导以 `gap_dependency_on_failed_unit` 标记发布但不作为完整结论使用；`release_manifest` 须显式列出 `accepted_units`、`failed_units` 和 `gaps`。此做法与 append-only（K2/K21）一致，已成功产出的 claim 不因同 Turn 内其他单元的失败而被扣留。

### 4.8 查询期临时态不落库

- Path G `thought_trace`：`origin=thinking`、`ephemeral=true`，不进 Knowledge Store、default 视图或 citations（K51）。
- `session_state`：`origin=session`、`ephemeral=true`，不进 Knowledge Store、default 视图、论证图，不得作为 citation（K61）。
- `intake_inbox` 条目位于 Knowledge Store 之外的 staging；仅当新文档 Turn 完成抽取与锚定（`status=compiled`）才生成 claim；`pending_compile` / `compiling` 不触发闭包、不改旧节点、不生成 `rebuttal` / `attacks` / `supersedes` 边（K67）。
- `world/` 注册表条目与 `world_usage_log/` 不属于查询期临时态：它们是 Knowledge Store 内的持久只读注册表与审计日志；回答中使用世界知识必须在 `world_citations` 中显式出现（K70）；`world_ref` 按评估时点固定的 `registry_version` 解析，不随 `session_state` 漂移（K71 / K73）。

## 不变式引用

| 编号 | 主题（主文档 §10 为权威定义） | 本规格落点 |
|---|---|---|
| K1 / K5 / K23 | 锚点保真、数字守恒、解析不确定性下传 | §4.1、§4.2 |
| K2 / K11 / K21 | 只增不改、追加引用链、Prefill 只读不可重算 | §3.1、§4.2、§4.3、§4.5 |
| K3 / K4 / K27 | 负向声明、能力位图、直通透明 | §4.1、§4.3 |
| K8 / K10 / K12 / K13 / K40 / K41 | 冲突入队、Supersession 显式化、权威分级、条件性义务、冲突不自动选边、冲突显式登记 | §4.1、§4.5 |
| K30 / K34 / K35 / K38 | Hedge 交叉校验与传播、Claim 去重、相对时间消歧 | §4.1、§4.2 |
| K36 / K37 | Sandbox Dry-Run、反馈超时 | §4.6、§4.7 |
| K42 | 状态转移合法性与终态不可回退、治理记录投影 | §3.3、§4.3–§4.6 |
| K44 | 失效闭包完整性（闭包只写派生标记，不改 claim 状态） | §3.1、§4.4 |
| K45 / K51 / K55 / K61 / K67 / K68 | 假设不进 default、情景隔离、推理步、会话状态、收件箱、答案级证据纪律 | §3.2、§3.4、§4.8 |
| **K69** | 世界知识来源域分层与显式登记 | §3.1、§3.2 |
| **K70** | 世界引用必须显式且与文档引用分轨 | §3.4、§4.8 |
| **K71** | 外部前提绑定与档位封顶 | §3.4、§3.3 |
| **K72** | 世界—文档冲突显式登记、不自动选边 | §4.5 |
| **K73** | 世界知识注册表只增不改与可追溯 | §3.1、§3.3、§4.6 |

## 版本与变更

| 版本 | 日期 | 变更 |
|---|---|---|
| v3.9.0 | 2026-12-16 | 初始版本，对齐主文档 v3.9：固定 L0–L6 字段、claim / Turn / current_view schema、事件与治理记录投影、K42 转移表、冻结基座边界与查询期临时态不落库声明。 |
| v3.10.0 | 2026-12-17 | 对齐主文档 v3.10 §7.9 / §10：`world/` 与 `world_usage_log/` 存储位置、写入主体约束、`registry_version` 与 `view_version` 正交投影、世界条目非证据资格声明、`world_conflict` 边类型与规则、注册表治理与 K42 状态表的边界、查询期临时态不含世界注册表、K69–K73 落点。 |
| v3.15.0 | 2026-12-18 | 同步主文档 v3.15 与 structured_intake_spec 公共摄入契约；补充本规格负责的接口接缝，不扩张既有层栈、路径或证据资格。 |
| v3.15.1 | 2026-12-18 | 一行级修复 P1-14：§依赖 中 `K1–K73` 权威表声明更新为 `K1–K94`（补 K87–K94 草案）。 |
| v3.15.2 | 2026-12-18 | 段落级修复：P1-10 §4.7 显式区分 K36（层间契约校验，层级作用域）与 `partial_with_gaps`（单元级失败隔离）的作用域；P1-11 §4.7 提交条件统一为 CAS 术语并指向 `structured_intake_spec:§7.4(c)`。 |
| v3.15.3 | 2026-12-18 | 段落级修复 P1-21：§4.7 补 commit receipt 原子性定义（写入与 `current_view` 切换为单次 CAS 操作，唯一定义于此）。 |

