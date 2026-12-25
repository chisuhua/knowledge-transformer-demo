# 多维检索索引层规格（草案）

状态：附属规格（草案）
核心架构：《knowledge_transformer_architecture_v3.md》
当前版本：v3.15.1-draft

## 范围

本规格定义多维检索索引层（Multi-dimensional Retrieval Index，MRI）的完整语义：在统一论证图之上构建四个正交物理投影索引（时序索引、语义索引、因果索引、缺口索引），定义"种子定位 → 因果闭包 → 跨索引联合"三步检索算法，以及索引维护规则（增量挂载、骨架剪枝、衰减与热点缓存）。

明确边界：MRI 是**物理层优化**，不改变 Knowledge Store 的逻辑语义。索引是派生物，可从 Knowledge Store 完全重建，不引入新 claim、不改变 `claim.status`、不改变论证档位、不修改 `assess()` 的输入输出契约。MRI 不增加门控维度、不改变 L0–L6 统一层栈与 Path A–G、不新增 LLM 调用白名单（仍为 C1–C12）。与主文档冲突时以主文档为准。

**与 DAG 记忆检索架构的关系：** 本规格借鉴了"多维 DAG 记忆检索"设计中的种子定位 + 因果闭包 + 跨图联合查询范式，但做了以下关键改造：（1）不将论证图拆分为多个独立 DAG，而是在统一论证图上建四个物理投影索引，保持跨维度连接的完整性；（2）记忆衰减机制被限定为"检索优先级调整"，不改变置信度或证据资格；（3）所有检索结果必须保留 KT 的证据纪律（K68）、来源层级标注（K76）与档位只算不写约束（K56）。

统一摄入接缝（v3.15）：各格式 normalized_content 接入语义索引，引用回到原载荷与版本绑定；插件配置、SourceBinding 与依赖记录须持久化以供 K79 重建（`structured_intake_spec:§3.3–3.5`）。四因子/多通道融合仅作经校准的候选排序，scope/provenance 资格由完整支持证明校验（`structured_intake_spec:§6.4`）。代码 extracted 不固定最高证据分、不自动等同 W1、不新增免衰减特权；索引不改 claim/status/grade，未解析依赖不能假装因果闭包完整。

## 依赖

- 主文档 §0（三条铁律、术语、§0.5 输入定位与 claim 分层）
- 主文档 §5（Knowledge Store 存储目录、MVCC、`view_version`）
- 主文档 §7（查询运行时、Path A–G 查询路径）
- 主文档 §7.6（论证图、`assess()`、缺口清单）
- 主文档 §10（K79–K82 的权威定义；并引用 K1 / K5 / K21 / K44 / K55 / K56 / K57 / K60 / K68）
- 关联规格：`knowledge_store_spec`（存储目录结构）、`argument_graph_spec`（论证图节点与边、`assess()` 契约）、`multi_tenant_spec`（双层视图投影、overlay 隔离）、`world_knowledge_spec`（世界知识引用与外部前提）、`query_runtime_spec`（§4.11 检索策略与 MRI 衔接）、`routing_controller_spec`（`path_template` / `gate_vector` 输出）

## 核心定义

### 3.1 四维投影索引模型

MRI 在 Knowledge Store 的统一论证图之上构建四个正交物理索引。每个索引都是论证图的**只读投影**，不存储独立的 claim 或 edge 副本，只存储引用和检索加速结构。

```
MultiDimensionalRetrievalIndex
├── temporal/          # 时序索引
│   ├── turn_sequence  # 按 turn_id + view_version 排序的邻接表
│   ├── claim_timeline # claim 创建时间戳索引（支持范围查询）
│   └── version_slices # 按 base_view_version / overlay_view_version 的快照边界
├── semantic/          # 语义索引
│   ├── claim_embeddings  # L1 verbatim claim 的 embedding 向量（ANN 检索）
│   ├── concept_clusters  # L2 concept 的聚类索引
│   └── world_entry_index # 世界知识条目的语义索引（只读）
├── causal/            # 因果索引
│   ├── support_skeleton  # premise / concludes / depends_on 链的传递归约骨架
│   ├── conflict_graph    # attacks / rebuttal / world_conflict 边的邻接表
│   └── supersedes_chain  # supersedes 链的快速遍历结构
└── gap/               # 缺口索引
    ├── gap_registry      # Gap 清单的反向索引（按 gap_type 聚合）
    ├── unresolved_edges  # 未消解冲突 / 假设 / 外部前提的聚合视图
    └── review_queue_index# review_queue 条目的优先级索引
```

三条硬边界：

- **索引是派生物：** 四个索引可从 Knowledge Store 的 `claims/` + `edges/` + `arguments/` 完全重建，不持有任何不可从源恢复的信息（K79）。重建是确定性操作，不调用 LLM。
- **索引不改语义：** 索引操作（挂载、剪枝、衰减、缓存）不改变 claim 的内容、状态、治理记录或论证档位。索引只在查询路径上做物理加速（K80）。
- **索引尊重隔离：** 在多租户场景下，语义索引按 `layer: base | overlay:{user_id}` 分区，不同用户的 overlay embedding 互不可见（K75 延伸）。

### 3.2 种子定位算法（Seed Localization）

当查询到达时，第一步是在全量 Knowledge Store 中找到与查询最相关的"种子节点"：

```
seed_localize(query, layered_view, max_seeds=20):
    candidates = []
    
    # ① 语义粗筛：对 query 做 embedding，在 semantic/ 索引中做 ANN 检索
    query_embedding = deterministic_embed(query.text)  # 确定性 embedding 工具
    ann_hits = semantic_index.ann_search(
        query_embedding,
        filter = { layer: "base" } ∪ { layer: f"overlay:{current_user_id}" },
        top_k = max_seeds * 3
    )
    for hit in ann_hits:
        candidates.append(SeedNode(
            node_id = hit.claim_id,
            layer = hit.layer,
            score = hit.similarity,
            source = "semantic"
        ))
    
    # ② 全文精筛：对 query 关键词做倒排索引布尔检索
    keyword_hits = semantic_index.keyword_search(
        query.keywords,
        filter = same_layer_filter
    )
    for hit in keyword_hits:
        merge_or_add(candidates, hit)
    
    # ③ 结构化过滤：按查询意图缩小候选范围
    if query.intent in {compliance, conflict}:
        candidates = filter_by_gap_type(candidates, query.relevant_gap_types)
    if query.temporal_constraint:
        candidates = filter_by_time_range(candidates, query.temporal_constraint)
    
    # ④ 去重与排序
    return sort_by_composite_score(candidates, top_k=max_seeds)
```

关键约束：

- `deterministic_embed()` 是确定性工具（`rule:deterministic_tool`），不是 LLM 调用。
- embedding 只对 L1 verbatim claim 和 L2 concept 计算，不对 `reasoning_step` / `assumption` / `hypothesis` 计算（这些是派生产物，不是证据）。
- embedding 输入为 `claim.normalized_content`（确定性检索表示），不是 `claim.content`（源载荷无损表示）；全量重建和增量挂载均遵守此规则（`structured_intake_spec:§3.4`）。
- 种子节点的 `layer` 标注来自 `multi_tenant_spec` 的双层视图，确保 base 与 overlay 来源可区分。

### 3.3 因果闭包检索（Causal Closure Retrieval）

以种子节点为起点，沿论证图的边做拓扑遍历，构建"最小闭包子图"：

```
causal_closure(seed_nodes, layered_view, max_depth=5, max_nodes=200):
    closure = SubGraph()
    queue = PriorityQueue()
    
    for seed in seed_nodes:
        queue.push(seed, priority=seed.score)
    
    while not queue.empty() and closure.size() < max_nodes:
        node = queue.pop()
        if node in closure: continue
        closure.add_node(node)
        
        # 沿因果索引的边扩展
        neighbors = causal_index.get_neighbors(
            node.id,
            edge_types = {premise, concludes, depends_on, supports, attacks, supersedes},
            direction = both  # 向上追溯原因，向下推导结果
        )
        
        for neighbor in neighbors:
            # 衰减因子：每多一跳，优先级递减
            decayed_priority = node.priority * edge_weight(neighbor.edge) * (0.8 ** depth)
            if neighbor not in closure:
                queue.push(neighbor, priority=decayed_priority)
        
        # 跨索引联合：如果 node 在 gap/ 索引中有未消解冲突
        if gap_index.has_unresolved(node.id):
            for conflict_node in gap_index.get_conflict_neighbors(node.id):
                queue.push(conflict_node, priority=decayed_priority * 0.9)
    
    # 附加：在闭包子图上标注每个节点的来源层级
    for node in closure.nodes:
        node.layer = resolve_layer(node.id, layered_view)
    
    return closure
```

关键约束：

- 闭包遍历走的是**因果索引**（传递归约后的骨架），不是原始论证图，避免冗余边导致遍历爆炸（K81）。
- `edge_weight()` 是确定性函数，基于边类型和关联 claim 的 `authority` 层级计算，不依赖 LLM。
- 衰减因子只影响遍历优先级，不改变闭包内节点的任何语义属性。
- 闭包子图是 `assess()` 的输入候选集——`assess()` 在闭包上执行时，逻辑不变（K56/K57），只是作用域从"全图"缩小到"相关子图"。

### 3.4 跨索引联合查询（Cross-Index Join）

当查询涉及多个维度时（如"Alice 为什么放弃了昨天的项目"），系统在闭包检索过程中执行跨索引联合：

```
cross_index_join(query, closure, layered_view):
    # 从查询中抽取多维度约束
    entity_refs = semantic_index.resolve_entities(query.entities)
    temporal_refs = temporal_index.resolve_time_refs(query.temporal_constraints)
    gap_refs = gap_index.resolve_gap_refs(query.gap_hints)
    
    # 在闭包内做联合过滤
    joined = closure.nodes
    if entity_refs:
        joined = joined ∩ semantic_index.nodes_with_concepts(entity_refs)
    if temporal_refs:
        joined = joined ∩ temporal_index.nodes_in_range(temporal_refs)
    if gap_refs:
        joined = joined ∪ gap_index.nodes_with_gaps(gap_refs)  # 扩大而非缩小
    
    return SubGraph(joined, closure.edges_within(joined))
```

### 3.5 与 `assess()` 的衔接

MRI 的输出（经过因果闭包 + 跨索引联合的子图）直接作为 `assess()` 的输入：

```
query_with_mri(query, layered_view):
    # ① 种子定位
    seeds = seed_localize(query, layered_view)
    
    # ② 因果闭包
    closure = causal_closure(seeds, layered_view)
    
    # ③ 跨索引联合
    relevant_subgraph = cross_index_join(query, closure, layered_view)
    
    # ④ 在相关子图上执行 assess()——逻辑不变
    result = assess(query.target_claim_id, layered_view,
                    subgraph = relevant_subgraph)
    
    # ⑤ 附加检索元数据到 trace
    result.retrieval_metadata = RetrievalMetadata(
        seed_count = len(seeds),
        closure_size = closure.size(),
        retrieval_path = "mri",
        index_hits = { semantic: ..., temporal: ..., causal: ..., gap: ... }
    )
    
    return result
```

当 MRI 未启用（如小文档库、或 Path A 简单事实查询），`assess()` 仍在全图上执行，逻辑完全不变。MRI 是可选的物理加速层，不是语义层。

查询运行时的接入契约（何时调用 MRI、`path_template` / `effective_gate` 到预算与维度裁剪的确定性映射、`retrieval_metadata` 如何流入 `controller_step`、不可用时的退化）由 `query_runtime_spec:§4.11` 定义；本规格只定义 `query_with_mri` 的能力与语义，不决定调用时机。Path A（Simple Fact）默认跳过 MRI，直接以 `current_view` 做精确检索与锚点回放。

## 详细规则

### 4.1 索引构建与增量挂载

索引在以下时机构建或更新：

- **全量构建：** 首次部署或索引损坏后，从 Knowledge Store 全量重建。确定性操作，可断点续传。
- **增量挂载：** 新 Turn 提交后，对该 Turn 产生的 claims 和 edges 做增量索引更新——新 claim 插入 `temporal/` 和 `semantic/`，新 edge 插入 `causal/` 和 `gap/`。增量操作不阻塞查询（读写解耦）。
- **骨架剪枝（离线）：** 定期对 `causal/` 的 `support_skeleton` 执行传递归约——如果 A→B→C 已存在，移除 A→C 的冗余直连边。剪枝后骨架的最长路径长度不变，但边数最小化（K81）。
- **衰减刷新（离线）：** 对 `semantic/` 的 embedding 做访问频率统计，长期未命中的 claim 的 ANN 检索权重适度衰减（不改变 claim 本身）。

### 4.2 骨架剪枝的传递归约算法

```
transitive_reduction(causal_index):
    for node in topological_sort(causal_index):
        direct_successors = causal_index.get_successors(node, depth=1)
        for succ in direct_successors:
            # 检查 succ 是否可通过其他路径从 node 到达
            indirect_paths = causal_index.find_paths(node, succ, min_length=2, max_length=5)
            if indirect_paths:
                causal_index.mark_redundant(node, succ)  # 标记但不删除
    
    # 冗余边在查询时被跳过，物理删除在下次全量构建时执行
    return causal_index.without_redundant()
```

关键约束：

- 传递归约只作用于 `causal/` 索引，不修改 Knowledge Store 的 `edges/` 目录。
- 归约不改变因果可达性——任意两个节点之间的可达关系在归约前后一致。
- 归约是确定性操作，不依赖 LLM。

### 4.3 检索优先级衰减

`semantic/` 索引中的 embedding 向量附带 `access_weight` 标量：

```
on_index_hit(claim_id):
    semantic_index.update_weight(claim_id, current_weight * 1.1)  # 命中增强

periodic_decay():
    for claim_id in semantic_index.all_ids():
        semantic_index.update_weight(claim_id, current_weight * 0.995)  # 周期衰减
        # 下限：weight ≥ 0.1（永远不完全消失）
```

关键约束：

- 衰减只影响 ANN 检索时的排序优先级，不改变 `claim.confidence`、`claim.status` 或论证档位。
- W1/W2 世界知识条目的 `access_weight` 不参与衰减（确定性 / 权威知识不应因使用频率而被）。
- 衰减是可选的——部署时可选择关闭，此时所有 claim 的 `access_weight = 1.0`。

### 4.4 多级缓存

对于高频访问的"热点子图"（如当前活跃查询的因果闭包、核心用户画像的概念聚类），在内存中建立 L1/L2 缓存：

- **L1 缓存：** 最近一次查询的因果闭包子图，内存驻留，TTL 与 `session_state` 一致。
- **L2 缓存：** 高频概念聚类的 embedding 向量，内存驻留，TTL 按访问频率动态调整。
- 缓存失效：当 `base_view_version` 或 `overlay_view_version` 推进时，L1/L2 缓存全量失效并重建。

### 4.5 K79–K82 落地约束

| 不变量 | 本规格落点 |
|---|---|
| **K79** 索引可从存储完全重建 | §3.1（三条硬边界）、§4.1（全量构建） |
| **K80** 检索不改变知识语义 | §3.2–§3.5（种子/闭包/联合/assess 衔接的只读约束） |
| **K81** 骨架剪枝保持因果可达性 | §4.2（传递归约算法）、§4.1（骨架剪枝约束） |
| **K82** 衰减不改证据与档位 | §4.3（衰减约束清单） |

## 不变式引用

| # | 主题（主文档 §10 为权威定义） | 本规格落点 |
|---|---|---|
| K1 / K5 | 锚点保真、数字守恒 | §3.5（assess 衔接不改 claim） |
| K21 | 历史不可改 | §4.1（索引不改 Knowledge Store） |
| K44 | 失效闭包完整性 | §3.3（因果闭包覆盖多跳依赖） |
| K55 / K56 / K57 | 论证图派生边界、档位只算不写、最小不动点 | §3.5（assess 逻辑不变） |
| K60 | 论证图按 Turn 追加、可重算 | §4.1（索引从 Turn 产物增量构建） |
| K68 | 答案级证据纪律 | §3.2（种子只对 verbatim claim 计算 embedding） |
| K75 | 覆盖层用户隔离 | §3.1（语义索引按 layer 分区） |

## 版本与变更

| 版本 | 日期 | 变更 |
|---|---|---|
| v3.12.0-draft | 2026-12-17 | 初始草案：四维投影索引模型（时序 / 语义 / 因果 / 缺口）、种子定位算法、因果闭包检索、跨索引联合查询、骨架剪枝传递归约、检索优先级衰减、多级缓存、与 `assess()` 的衔接、K79–K82 落地约束。借鉴"多维 DAG 记忆检索"的种子 + 闭包 + 跨图联合范式，改造为统一论证图上的物理投影索引。 |
| v3.15.0-draft | 2026-12-18 | 同步主文档 v3.15 与 structured_intake_spec 公共摄入契约；补充本规格负责的接口接缝，不扩张既有层栈、路径或证据资格。 |
| v3.15.1-draft | 2026-12-18 | P0-01 段落级修复：§3.5 补查询运行时接入契约指针（`query_runtime_spec:§4.11`）、Path A 默认跳过 MRI；依赖补 `query_runtime_spec` 与 `routing_controller_spec`。 |

