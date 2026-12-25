# 多租户基座规格

状态：附属规格
核心架构：《knowledge_transformer_architecture_v3.md》
当前版本：v3.15.1

## 范围

本规格定义多租户基座（Multi-Tenant Base）的完整语义：共享只读基座 `base/` 与用户私有覆盖层 `overlay/{user_id}/` 的双层 Knowledge Store 模型、双层视图投影函数 `resolve_layered()`、overlay 对 base 的扩展 / 冲突 / 隔离语义、基座升级时的 overlay 重检测、访问控制边界，以及 overlay 提升到基座的审核通道。

明确边界：多租户基座不是新的编译层，不增加门控维度、不改变 L0–L6 统一层栈与 Path A–G，不新增 LLM 调用白名单（仍为 C1–C12），不改变单用户场景下的编译语义（Turn 生命周期、`claimset_hash`、治理记录投影均不变）。双层模型只在存储与视图投影层面引入 base / overlay 分层；编译产物仍走原有管道，只是落盘位置从单一 `claims/` 分裂为 `base/claims/` 与 `overlay/{user_id}/claims/`。与主文档冲突时以主文档为准。

统一摄入接缝（v3.15）：SourceSnapshot、去重键、SourceBinding、工具输入和依赖边均携带 layer/lineage，插件、影响分析与索引重建先应用可见性过滤（`structured_intake_spec:§3.2`、`structured_intake_spec:§6.2`）。同名符号/主键不能跨 overlay 去重；overlay 对 base 只能登记冲突，不得取代或使 base 失效。新格式不改变提升审核通道，源/公式依赖也不得绕过跨层权限。

## 依赖

- 主文档 §0（三条铁律、术语、§0.5 输入定位与 claim 分层）
- 主文档 §5（Knowledge Store append-only 多版本存储、MVCC、`view_version`）
- 主文档 §6（Turn 生命周期）
- 主文档 §7（查询运行时、§7.7 会话级临时状态）
- 主文档 §10（K74–K78 的权威定义；并引用 K1 / K5 / K11 / K12 / K21 / K23 / K37 / K40 / K42 / K55 / K56 / K60 / K61 / K62 / K67 / K68 / K69–K73）
- 关联规格：`knowledge_store_spec`（存储目录、Turn、视图投影、治理记录）、`session_and_intake_spec`（会话隔离、收件箱）、`world_knowledge_spec`（世界知识注册表与 overlay 的交互）、`argument_graph_spec`（论证图在双层上的组合评估）、`evaluation_spec`（多租户评测口径）

## 核心定义

### 3.1 双层 Knowledge Store 模型

Knowledge Store 从单一存储分裂为两个正交层级：

```
KnowledgeStore
├── base/                    # 共享只读基座（批量 prefill 或人工审核后落盘）
│   ├── claims/              # 不可变 claim 记录（base_claim_id）
│   ├── edges/               # 冲突/关系边（base_edge_id）
│   ├── concepts/            # 归一化概念
│   ├── norms/               # 规范条目
│   ├── inferred/            # 推理产物
│   ├── arguments/           # 论证图节点/边（按 base Turn 追加）
│   ├── documents/           # 文档元数据
│   ├── turns/               # Turn 元数据（base Turn 序列）
│   ├── governance/          # 追加治理记录
│   ├── world/               # 世界知识注册表（全局共享）
│   ├── world_usage_log/     # 世界知识使用审计
│   └── current_view/        # base 有效视图（由 base_view_version 投影）
├── overlay/{user_id}/       # 用户私有覆盖层
│   ├── claims/              # 用户编译产出的 claim（overlay_claim_id）
│   ├── edges/               # 用户编译产出的边（overlay_edge_id）
│   ├── concepts/            # 用户概念归一化（与 base 共享索引、独立记录）
│   ├── arguments/           # 用户论证图节点/边
│   ├── turns/               # 用户 Turn 序列
│   ├── governance/          # 用户治理记录
│   ├── promotion_queue/     # overlay → base 提升审核队列
│   └── current_view/        # overlay 有效视图（由 overlay_view_version 投影）
└── resolve_layered(base_view_version, overlay_view_version, user_id, query_context)
```

三条硬边界：

- **基座不可被覆盖层改写：** overlay 的任何操作（编译、治理、提升提议）都不得修改、删除或使 base 中的 claim、edge、Turn 或治理记录失效（K74）。overlay 可以与 base 的 claim 生成 `conflict` 边，但这只记录在 overlay 的 edges 中，不改变 base 的 `effective_status`。
- **覆盖层隔离：** 不同用户的 overlay 互不可见、互不影响（K75）。user_A 的编译产物不出现在 user_B 的视图中，user_A 的 `conflict` 边不触发 user_B 的 `review_queue`。唯一例外是显式共享机制（§4.5）。
- **世界知识注册表全局共享：** `world/` 与 `world_usage_log/` 不分裂到 overlay 层级，所有用户共享同一份世界知识注册表。overlay 只能读取、不能写入世界知识条目。

### 3.2 双层视图投影函数 `resolve_layered()`

查询时的视图投影从单一 `resolve(view_version)` 扩展为双层组合：

```
resolve_layered(base_view_version, overlay_view_version, user_id, query_context):
    base_view = resolve_base(base_view_version)
    overlay_view = resolve_overlay(overlay_view_version, user_id)
    
    # 组合有效 claim 集合
    effective_claims = base_view.active_claims ∪ overlay_view.active_claims
    
    # overlay 对 base 的冲突标记：overlay 中与 base claim 存在 conflict 边的 base claim，
    # 在 effective_claims 上附加 flag `overlay_conflict_with = overlay_claim_id`，
    # 但不改变 base claim 的 effective_status
    
    # 组合有效边集合
    effective_edges = base_view.active_edges ∪ overlay_view.active_edges
    
    # 组合论证图
    effective_argument_graph = merge_graphs(
        base_view.argument_graph,
        overlay_view.argument_graph
    )
    
    return LayeredView(
        base_view_version, overlay_view_version, user_id,
        effective_claims, effective_edges,
        effective_argument_graph,
        world_registry,  # 全局共享
        query_context
    )
```

关键语义：

- `base_view.active_claims`：在 `base_view_version` 时点的 `effective_status` 投影，沿用 §5.3 的 `resolve_current_view` 逻辑。
- `overlay_view.active_claims`：在 `overlay_view_version` 时点的投影，逻辑相同但作用域为 `overlay/{user_id}/`。
- `merge_graphs()`：将 base 论证图和 overlay 论证图的节点与边取并集；overlay 中引用 base `claim_id` 的 `premise` / `depends_on` / `supports` 边跨层连接有效；不生成新的论证图记录，只在查询时组合。
- `assess()` 在 `LayeredView` 上执行：输入是组合后的论证图，输出档位、缺口与 trace 的逻辑不变（K56/K57），但 trace 中需标注每个节点的来源层级（`layer: base | overlay:{user_id}`）。

### 3.3 overlay 编译语义

overlay 的 Turn 生命周期与 base 完全一致（L0–L6 全栈编译），但有以下差异：

- **Turn ID 空间隔离：** overlay 的 `turn_id` 格式为 `overlay_{user_id}_{seq}`，与 base 的 `turn_id` 不重叠。
- **claim_id 空间隔离：** overlay 的 `claim_id` 格式为 `oc_{user_id}_{seq}`，与 base 的 `claim_id` 不重叠。
- **跨层引用：** overlay 的 claim 可以通过 `depends_on` / `premise` / `conflict` 边引用 base 的 `claim_id`；但 base 的 claim 不得引用 overlay 的任何 ID（K74）。
- **L5 跨文档一致性检查：** overlay 编译时，L5 的三层冲突检测范围扩展为 `base_view.active_claims ∪ overlay_view.active_claims`。overlay 新 claim 与 base claim 的冲突登记为 `overlay_conflict` 边（存于 overlay 的 edges），不自动选边、进 overlay 的 `review_queue`（K40 / K72）。
- **Claim Dedup（L1）：** overlay 的 L1 去重范围限定为 `overlay/{user_id}/claims/`，不与 base 做内容级去重（避免 overlay claim 因 base 已有相同内容而被静默丢弃）。但 overlay claim 可以显式引用 base claim 的 `claim_id` 作为 `supersedes` 或 `extends` 边。

### 3.4 基座版本演进与 overlay 重检测

基座不是静态的。新的批量灌入、基座级 claim 撤回或取代，都会推进 `base_view_version`。当基座升级时：

- **overlay 不自动迁移：** overlay 的 `claim_id`、`edge_id`、`turn_id` 保持不变，overlay 的 `overlay_view_version` 不受影响。
- **增量冲突重检测：** 基座升级后，系统对每个有活跃 overlay 的用户执行一次**增量重检测**——将 overlay 的 `active_claims` 与新 base 的 `active_claims` 做一次 L5 轻量语义冲突扫描，新发现的冲突登记为 `overlay_conflict` 边并追加到 overlay 的 `review_queue`（K77）。
- **不重编译 overlay：** 增量重检测只生成新边，不重新编译 overlay 的 L0–L6 产物，不生成新 Turn。
- **用户可选择重新编译：** 用户可以通过显式操作（上传原始文档 → `intake_inbox` → 新 overlay Turn）触发 overlay 的完全重编译，但这走标准的 Turn 生命周期，不是自动过程。

### 3.5 `assess()` 的双层分支

`assess()` 在 `LayeredView` 上的执行逻辑：

```
assess(claim_id, layered_view):
    if claim_id in base_view.active_claims:
        graph = layered_view.effective_argument_graph
    elif claim_id in overlay_view.active_claims:
        graph = layered_view.effective_argument_graph
    else:
        return AssessResult(not_compiled, null, [not_compiled], [])
    
    # 标准 assess 逻辑（K56/K57）
    result = standard_assess(claim_id, graph)
    
    # 附加：标注 trace 中每个节点的来源层级
    for node in result.trace:
        node.layer = "base" if node.id in base_claim_ids else f"overlay:{user_id}"
    
    # 附加：如果支撑路径包含 overlay_conflict 边
    for path in result.support_paths:
        if any(edge.type == "overlay_conflict" for edge in path.edges):
            result.gaps.append("overlay_base_conflict")
            # 含 overlay_conflict 的路径不得判 closed（K76）
            if result.grade == "closed":
                result.grade = "conflicted"
    
    return result
```

## 详细规则

### 4.1 访问控制

| 操作 | base | overlay/{self} | overlay/{other} |
|---|---|---|---|
| 读取 claim / edge / 论证图 | 允许 | 允许 | 仅当显式共享（§4.5） |
| 写入 claim / edge | 仅经审核通道（§4.6） | 允许（经 Turn 生命周期） | 禁止 |
| 写入 governance 记录 | 仅经审核通道 | 允许 | 禁止 |
| 推进 view_version | 仅基座管理员 | 允许（自己的 overlay） | 禁止 |
| 读取世界知识注册表 | 允许 | 允许 | 允许 |
| 写入世界知识注册表 | 仅按 K73 写入治理 | 禁止 | 禁止 |

### 4.2 overlay 对 base 的约束边界

overlay 允许的操作：

- **扩展：** overlay claim 可以通过 `depends_on` / `premise` 边引用 base claim，形成跨层推理链。
- **冲突登记：** overlay claim 可以与 base claim 生成 `overlay_conflict` 边，进 overlay 的 `review_queue`。
- **标注：** overlay 可以对 base claim 追加结构化备注（存入 overlay 的 governance，不影响 base）。

overlay 禁止的操作：

- 修改 base claim 的内容、`status`、`authority` 或 `provenance_class`。
- 生成 `supersedes` 边指向 base claim（overlay 不能取代 base）。
- 生成 `attacks` 边指向 base claim 的证据节点（overlay 不能攻击 base 的证据）。
- 使 base claim 的 `effective_status` 发生任何变化。
- 使 base 的论证图节点或边失效。

### 4.3 视图一致性（K76）

`resolve_layered()` 的组合视图必须满足以下一致性约束：

- **base 视图稳定性：** 对于固定的 `base_view_version`，无论 overlay 如何变化，`resolve_base(base_view_version)` 的输出不变。
- **overlay 视图稳定性：** 对于固定的 `overlay_view_version` 和 `user_id`，`resolve_overlay(overlay_view_version, user_id)` 的输出不变。
- **组合幂等性：** 同一对 `(base_view_version, overlay_view_version)` 的组合结果唯一确定，不依赖组合顺序。
- **无隐式降级：** overlay 的存在不得降低 base claim 的论证档位。`assess(base_claim_id, layered_view)` 的档位 ≥ `assess(base_claim_id, base_view)` 的档位——overlay 只能扩展支撑、不能削弱 base 的已有论证。

### 4.4 基座升级时的 overlay 处理（K77）

当 `base_view_version` 从 `v_n` 推进到 `v_{n+1}` 时：

```
on_base_upgrade(old_base_version, new_base_version):
    for user_id in active_overlay_users():
        new_conflicts = lightweight_conflict_scan(
            overlay_claims = resolve_overlay(current_overlay_version, user_id).active_claims,
            new_base_claims = resolve_base(new_base_version).active_claims
        )
        for conflict in new_conflicts:
            append_edge(overlay/{user_id}/edges, conflict)
            append_to_review_queue(overlay/{user_id}/review_queue, conflict)
        log_overlay_rebase_event(user_id, old_base_version, new_base_version, len(new_conflicts))
```

- 增量重检测是确定性操作（规则过滤 + 轻量语义），不调用 LLM。
- 不改变 overlay 的 `overlay_view_version`。
- 不生成 overlay 的新 Turn。

### 4.5 显式共享机制

用户可以显式将自己 overlay 的部分或全部内容共享给其他用户：

- **共享粒度：** 可以共享单个 claim、一组 claim（按 `turn_id` 或 `concept_id` 筛选）、或整个 overlay。
- **共享表示：** 共享目标用户的 overlay 中出现一个 `shared_from = {source_user_id, overlay_claim_ids}` 的只读投影，不参与目标用户的编译，不生成目标用户的 Turn。
- **共享撤回：** 源用户撤回共享后，目标用户的只读投影消失，不影响目标用户自己的 overlay 编译产物。
- **不跨层提升：** 共享的 overlay claim 不自动进入 base，仍需走 §4.6 的审核通道。

### 4.6 overlay → base 提升审核（K78）

overlay 的 claim 提升到 base 的唯一通道：

```
promotion_request(overlay_claim_id, user_id):
    assert overlay_claim_id in overlay/{user_id}/claims
    assert status(overlay_claim_id) in {verified, asserted}
    request = PromotionRequest(
        overlay_claim_id,
        user_id,
        derived_from = overlay_claim.derived_from,  # 源文档引用
        evidence_chain = assess(overlay_claim_id).trace,
        submitted_at = now()
    )
    append_to(promotion_queue, request)  # 位于 overlay/{user_id}/promotion_queue/
    # 审核由人类或确定性规则完成，LLM 不得裁决（K40 延伸）
```

审核结果：

- **批准：** 在 base 中创建新 Turn，将 overlay claim 的内容（经 L0–L6 重编译）写入 `base/claims/`，生成新的 `base_claim_id`。原 overlay claim 追加 `promoted_to = base_claim_id` 边。
- **拒绝：** 追加拒绝记录，overlay claim 不受影响，仍可继续在 overlay 中使用。
- **待定：** 保持在 `promotion_queue` 中，不改变任何 claim 状态。

**持久化与检查点（P1-20）：** `promotion_queue` 位于 overlay 持久存储中，`checkpoint_recovery_spec:§3.1` 的 `CheckpointState.promotion_queue_snapshot` 捕获其状态快照；崩溃恢复时，若状态为 `approved` 但尚未创建 base Turn，恢复流程按 `checkpoint_recovery_spec:§3.4` 幂等重放，不丢失已批准的请求。

### 4.7 与世界知识层的交互

- overlay 可以引用 `world/{entry_id}` 作为 `external_premise`，语义与 base 一致（K71）。
- overlay 不得写入或修改 `world/` 注册表（K73 的写入者白名单不包含 overlay 用户）。
- overlay 与 base 的世界知识引用共享同一份 `world_usage_log`。
- overlay 的 `overlay_conflict` 边可以登记在 overlay claim 与 world entry 之间（K72 延伸）。

### 4.8 K74–K78 落地约束

| 不变量 | 本规格落点 |
|---|---|
| **K74** 基座不可被覆盖层改写 | §3.1（三条硬边界）、§4.2（overlay 禁止操作清单） |
| **K75** 覆盖层用户隔离 | §3.1（overlay 目录结构）、§4.1（访问控制表）、§4.5（显式共享） |
| **K76** 双层视图投影一致性 | §3.2（`resolve_layered()` 语义）、§4.3（一致性约束） |
| **K77** 基座升级覆盖层重检测 | §3.4（增量重检测）、§4.4（`on_base_upgrade` 伪代码） |
| **K78** 覆盖层提升审核通道 | §4.6（`promotion_request` 流程） |

## 不变式引用

| # | 主题（主文档 §10 为权威定义） | 本规格落点 |
|---|---|---|
| K1 / K5 / K23 | 锚点保真、数字守恒、抽取忠实 | §3.3（overlay 编译沿用 L0–L6） |
| K11 / K21 | 闭包完整性、历史不可改 | §3.1（base 不可变）、§3.4（overlay 不重编译） |
| K12 | 权威分级、低权威不得自动取代高权威 | §4.2（overlay 不得生成 supersedes 边指向 base） |
| K37 | 反馈超时自动升级 | §4.4（增量重检测不阻塞查询） |
| K40 / K72 | 冲突不自动选边、世界—文档冲突显式登记 | §3.3（L5 冲突检测）、§4.7（世界知识交互） |
| K42 | 合法状态转移与终态不可回退 | §4.2（overlay 不改 base 的 effective_status） |
| K55 / K56 / K57 | 论证图派生边界、档位只算不写、最小不动点 | §3.5（`assess()` 双层分支） |
| K60 | 论证图按 Turn 追加、可重算 | §3.3（overlay Turn 隔离） |
| K61 / K62 | 会话态隔离、两条通道 | §3.1（overlay 不是会话态） |
| K67 | 对话材料入口隔离 | §4.6（提升审核走 `intake_inbox` 重编译） |
| K68 | 答案级证据纪律 | §3.5（`assess()` trace 标注来源层级） |
| K69–K73 | 世界知识分层与治理 | §4.7（overlay 只读世界知识） |

## 版本与变更

| 版本 | 日期 | 变更 |
|---|---|---|
| v3.11.0 | 2026-12-17 | 初始版本：base / overlay 双层 Knowledge Store 模型、`resolve_layered()` 双层视图投影、overlay 编译与冲突语义、基座升级增量重检测、访问控制与显式共享、overlay → base 提升审核、K74–K78 落地约束。 |
| v3.15.0 | 2026-12-18 | 同步主文档 v3.15 与 structured_intake_spec 公共摄入契约；补充本规格负责的接口接缝，不扩张既有层栈、路径或证据资格。 |
| v3.15.1 | 2026-12-18 | 段落级修复 P1-20：§4.6 补 `promotion_queue` 持久化与检查点指针（`CheckpointState.promotion_queue_snapshot` 捕获状态，恢复时幂等重放已批准请求）。 |

