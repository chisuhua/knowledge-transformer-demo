# Checkpoint 与恢复机制规格（草案）

状态：附属规格（草案）
核心架构：《knowledge_transformer_architecture_v3.md》
当前版本：v3.15.3-draft

## 范围

本规格定义 Knowledge Transformer 的 Checkpoint 与恢复机制（Checkpoint & Recovery，C&R）的完整语义：系统状态检查点模型（版本元组 + 索引标记 + 完整性校验）、恢复操作语义（确定性版本回退 + 索引重建 + 多租户隔离恢复）、Turn 提交原子性保证、以及与多租户基座（`base/` + `overlay/{user_id}/`）和多维检索索引层（MRI）的衔接。

明确边界：C&R 是**运维安全网**，不改变 Knowledge Store 的逻辑语义、不引入新 claim、不改变 `claim.status`、不改变论证档位、不修改 `assess()` 的输入输出契约。C&R 不增加门控维度、不改变 L0–L6 统一层栈与 Path A–G、不新增 LLM 调用白名单（仍为 C1–C12）。恢复操作是纯确定性过程，不调用 LLM。与主文档冲突时以主文档为准。

**与既有架构的关系：** KT 的 append-only 存储（K21）与索引可重建（K79）使 C&R 的核心思路极其简洁——Knowledge Store 的物理文件只增不改，因此"回滚"不是撤销文件变更，而是**恢复 `view_version` 指针到历史值**；索引可以从任意 `view_version` 重建，因此恢复后索引一致性由重建保证，不需要单独恢复索引状态。多租户场景下，base 与每个 overlay 的 `view_version` 独立管理，恢复粒度自然延伸到每个租户。

统一摄入接缝（v3.15）：恢复按既有版本元组和 Turn 指针执行。结构化 Turn 的 source hashes、插件/配置版本、accepted/failed units 与提交清单属于可校验的持久记录（`structured_intake_spec:§3.2–3.3`、`structured_intake_spec:§6.3`），不是新增独立版本维度。compiling 的候选不进入发布视图；sandbox_ready 按完整清单整体提交或不提交，不允许半发布。索引使用目标视图下的 SourceBinding/依赖记录和冻结配置重建，历史锚点不可回写，不调用 LLM。

## 依赖

- 主文档 §0（三条铁律、术语、§0.5 输入定位与 claim 分层）
- 主文档 §5（Knowledge Store append-only 多版本存储、MVCC、`view_version`、Sandbox）
- 主文档 §6（Turn 生命周期、编译管道）
- 主文档 §7.7（会话级临时状态、`session_state` 生命周期）
- 主文档 §10（K83–K86 的权威定义；并引用 K2 / K3 / K21 / K42 / K55 / K60 / K61 / K62 / K74 / K75 / K76 / K77 / K79 / K80）
- 关联规格：`knowledge_store_spec`（存储目录、Turn、`view_version`、Sandbox 与提交、`current_view/`）、`multi_tenant_spec`（双层视图投影、`base_view_version` / `overlay_view_version`、overlay 隔离）、`dag_retrieval_spec`（四维索引、索引可从存储完全重建 K79）、`session_and_intake_spec`（会话态不落库、`intake_inbox` 状态流转）、`world_knowledge_spec`（`registry_version` 正交投影）

## 核心定义

### 3.1 检查点状态元组（Checkpoint State Tuple）

系统在任一时刻的一致性状态由一个**版本元组**完全描述：

```
CheckpointState ::= {
    # 基座版本（所有租户共享）
    base_view_version:      turn_id | null,      # base 的最新有效 Turn 时点
    registry_version:       int,                  # world/ 注册表的版本号
    
    # 覆盖层版本（每用户独立）
    overlay_versions: {
        user_id: overlay_view_version: turn_id | null
    },
    
    # Turn 提交状态（用于检测 mid-Turn 崩溃）
    pending_turns: [
        { turn_id, layer: "base" | "overlay:{user_id}", status: "compiling" | "sandbox_ready" }
    ],
    
    # 提升审核队列快照（P1-20：overlay→base promotion 的持久化状态）
    promotion_queue_snapshot: [
        { overlay_claim_id, user_id, status: "pending" | "approved" | "rejected", submitted_at: ISO8601 }
    ],
    
    # 索引标记（派生，用于验证而非恢复）
    index_watermarks: {
        temporal_high_water:  turn_id | null,     # temporal/ 索引覆盖到的最新 Turn
        semantic_high_water:  turn_id | null,     # semantic/ 索引覆盖到的最新 Turn
        causal_high_water:    turn_id | null,     # causal/ 索引覆盖到的最新 Turn
        gap_high_water:       turn_id | null      # gap/ 索引覆盖到的最新 Turn
    },
    
    # 元数据
    checkpoint_id:          str,                  # 唯一标识（如 "ckpt_20261217_001"）
    created_at:             ISO8601,
    sha256_of_manifest:     str                   # 对以上字段的确定性哈希
}
```

三条硬边界：

- **检查点只记版本号，不记数据副本：** `CheckpointState` 只存储 `view_version` 指针和索引水位标记，不复制 Knowledge Store 的 claim / edge / governance 文件。append-only 存储保证历史文件永不丢失（K21），检查点只需记住"到哪个 Turn 为止是有效的"。
- **检查点是确定性快照：** 给定 Knowledge Store 的当前物理状态，`take_checkpoint()` 的输出唯一确定，不依赖调用时序、不依赖 LLM、不依赖内存状态。两次连续调用（中间无新 Turn）产出相同的 `CheckpointState`（K83）。
- **索引标记只用于验证，不用于恢复：** `index_watermarks` 记录各索引覆盖到的最新 Turn，用于恢复后验证索引是否需要同步。索引本身不是检查点的恢复对象——它们从 Knowledge Store 完全重建（K79）。

### 3.2 检查点操作语义

#### 3.2.1 全量检查点（Full Checkpoint）

```
take_full_checkpoint() -> CheckpointState:
    # ① 采集 base 版本
    base_vv = latest_committed_turn_id("base")
    reg_v = current_registry_version()
    
    # ② 采集所有活跃 overlay 版本
    overlay_vv = {}
    for user_id in active_overlay_users():
        overlay_vv[user_id] = latest_committed_turn_id(f"overlay/{user_id}")
    
    # ③ 检测未完成的 Turn（mid-Turn 崩溃的残余）
    pending = detect_pending_turns()
    # pending_turns: 尚无持久提交回执的 sandbox Turn
    # 历史 Turn 不在当前投影中不等于未提交；回执存在但 intake 未回填另行对账
    
    # ④ 采集索引水位
    watermarks = collect_index_watermarks()
    
    # ⑤ 组装并哈希
    state = CheckpointState(
        base_view_version = base_vv,
        registry_version = reg_v,
        overlay_versions = overlay_vv,
        pending_turns = pending,
        index_watermarks = watermarks,
        checkpoint_id = generate_checkpoint_id(),
        created_at = now()
    )
    state.sha256_of_manifest = deterministic_hash(state.without_hash())
    
    # ⑥ 持久化
    append_to(checkpoint_log, state)  # append-only 检查点日志
    
    return state
```

**Checkpoint fence（并发一致性）：** `take_full_checkpoint()` 开始时即设置 barrier——在 barrier 解除前，所有后续到达的 Turn 请求（base 或 overlay）均排队等待，不得进入 `compiling` 状态；barrier 在 checkpoint 完成后解除。该规则唯一定义于 `structured_intake_spec:§7.4(e)`，本规格只做交叉引用，不重定义。

#### 3.2.2 增量检查点（Incremental Checkpoint）

当只有单个 overlay 推进了 `overlay_view_version`（最常见的场景），只需记录变化部分：

```
take_incremental_checkpoint(scope: "overlay:{user_id}") -> CheckpointState:
    # 只采集指定 overlay 的版本，其余字段继承上一次全量检查点
    prev = latest_full_checkpoint()
    overlay_vv = latest_committed_turn_id(f"overlay/{scope.user_id}")
    
    state = prev.copy_with(
        overlay_versions = prev.overlay_versions | {scope.user_id: overlay_vv},
        index_watermarks = collect_index_watermarks(),
        checkpoint_id = generate_checkpoint_id(),
        created_at = now()
    )
    state.sha256_of_manifest = deterministic_hash(state.without_hash())
    append_to(checkpoint_log, state)
    return state
```

#### 3.2.3 检查点触发时机

| 触发条件 | 检查点类型 | 说明 |
|---|---|---|
| 系统启动完成 | 全量 | 确认启动后的一致性基线 |
| base Turn 提交成功 | 全量 | base 版本推进影响所有租户 |
| `registry_version` 推进 | 全量 | 世界知识注册表变更影响全局 |
| overlay Turn 提交成功 | 增量（该 overlay） | 只记录该 overlay 的版本推进 |
| 基座升级增量重检测完成（K77） | 全量 | 重检测可能产生新 overlay_conflict 边 |
| 管理员显式触发 | 全量 | 运维操作 |
| 周期性（可配置间隔） | 全量 | 兜底保护 |

### 3.3 恢复操作语义（Recovery）

恢复的核心思路：**不是撤销数据，而是恢复版本指针 + 清理中间态 + 重建索引。**

#### 3.3.1 系统级恢复（Full System Recovery）

```
recover_system(target_checkpoint_id) -> RecoveryResult:
    # ① 加载目标检查点
    target = load_checkpoint(target_checkpoint_id)
    assert target.sha256_of_manifest == deterministic_hash(target.without_hash())
    
    # ② 恢复 base view_version
    #    append-only 存储保证 target.base_view_version 及之前的所有文件仍存在（K21）
    #    只需将 current_view/ 重新投影到 target.base_view_version
    rebuild_current_view("base", target.base_view_version)
    
    # ③ 恢复 world/ 注册表视图
    rebuild_registry_view(target.registry_version)
    
    # ④ 恢复每个 overlay 的 view_version
    for user_id, overlay_vv in target.overlay_versions:
        rebuild_current_view(f"overlay/{user_id}", overlay_vv)
    
    # ⑤ 按持久提交回执辨认残留，而不是把历史不可见 Turn 当成未提交
    #    包含检查点之外的当前 sandbox 与提交后尚未回填的 intake
    pending = deduplicate_turns(
        target.pending_turns + detect_pending_turns() + detect_intake_reconciliation_turns()
    )
    for item in stable_dependency_order(pending):
        handle_incomplete_turn(item)  # §3.4，旧检查点条目须重检当前回执/状态
    
    # ⑥ 冻结处理后的实际视图元组；不使用物理目录中最新历史 Turn
    #    恢复提交可能推进视图，原 target 检查点保持不可变
    final_state = read_current_version_tuple()
    final_state.index_watermarks = expected_watermarks(final_state)
    rebuild_all_indexes(final_state)
    
    # ⑦ 销毁所有 session_state（会话态不落库，但内存中可能有残余）
    invalidate_all_sessions()
    post_recovery_validation(final_state)
    
    # ⑧ 记录请求检查点与实际最终版本（append-only，不改变历史）
    append_recovery_event(target_checkpoint_id, RecoveryResult(
        requested_versions = target.version_tuple,
        final_versions = final_state.version_tuple,
        incomplete_turns_handled = len(pending),
        indexes_rebuilt = true
    ))
    
    return RecoveryResult(success = true, final_versions = final_state.version_tuple)
```

#### 3.3.2 Overlay 级恢复（Per-Overlay Recovery）

单个用户的 overlay 可以独立恢复，不影响 base 和其他 overlay（K86）：

```
recover_overlay(user_id, target_overlay_version) -> RecoveryResult:
    assert target_overlay_version <= latest_checkpoint.overlay_versions[user_id]
    
    # ① 恢复该 overlay 的 view_version
    rebuild_current_view(f"overlay/{user_id}", target_overlay_version)
    
    # ② 仅对账和处理本 overlay 的当前残留，不处理其他租户
    for pending in stable_dependency_order(detect_recovery_turns(f"overlay:{user_id}")):
        handle_incomplete_turn(pending)
    final_overlay_version = current_view_version(f"overlay/{user_id}")
    # 语义索引按 layer 分区（dag_retrieval_spec §3.1），按实际最终版本重建本用户分区
    rebuild_overlay_indexes(user_id, final_overlay_version)
    
    # ③ 不触碰 base 和其他 overlay
    #    assert: resolve_base(current) unchanged
    #    assert: for other_uid != user_id: resolve_overlay(other_uid, current) unchanged
    
    # ④ 销毁该用户的 session_state
    invalidate_user_sessions(user_id)
    
    # ⑤ 记录请求版本与实际最终版本
    append_recovery_event(f"overlay:{user_id}", RecoveryResult(
        overlay_requested_version = target_overlay_version,
        overlay_restored_to = final_overlay_version,
        base_affected = false,
        other_overlays_affected = false
    ))
    
    return RecoveryResult(success = true)
```

#### 3.3.3 索引重建（Index Rebuild）

索引重建是恢复的最后一步，也是最耗时的一步。按依赖顺序执行：

```
rebuild_all_indexes(checkpoint_state):
    # ① 清空现有索引（物理删除，不是标记）
    purge_indexes()
    
    # ② 按 Turn 拓扑序重建
    #    base Turns 先于 overlay Turns（overlay 可能跨层引用 base）
    all_turns = topological_sort(
        base_turns_up_to(checkpoint_state.base_view_version) +
        all_overlay_turns_up_to(checkpoint_state.overlay_versions)
    )
    
    for turn in all_turns:
        claims = load_claims_for_turn(turn.id)
        edges = load_edges_for_turn(turn.id)
        
        # temporal/：追加 Turn 序列与 claim 时间戳
        temporal_index.append(turn, claims)
        
        # semantic/：对 L1 verbatim claim 和 L2 concept 计算 embedding
        for claim in claims:
            if claim.content_type in {verbatim, concept}:
                embedding = deterministic_embed(claim.content)
                semantic_index.insert(claim, embedding, layer=claim.layer)
        
        # causal/：追加边到因果索引
        for edge in edges:
            causal_index.insert(edge)
        
        # gap/：追加缺口相关边
        gap_edges = [e for e in edges if e.type in {attacks, rebuttal, world_conflict, overlay_conflict}]
        for edge in gap_edges:
            gap_index.insert(edge)
    
    # ③ 骨架剪枝（传递归约，dag_retrieval_spec §4.2）
    transitive_reduction(causal_index)
    
    # ④ 验证索引水位与检查点一致
    assert collect_index_watermarks() >= checkpoint_state.index_watermarks
    
    # ⑤ 刷新多级缓存
    invalidate_caches()
```

关键约束：

- 重建是**确定性操作**，不调用 LLM，可断点续传。
- `deterministic_embed()` 是确定性工具（`rule:deterministic_tool`），同一 claim 内容的 embedding 在不同时间计算结果一致。
- 重建尊重双层隔离：`semantic/` 索引按 `layer: base | overlay:{user_id}` 分区（K75 延伸）。

### 3.4 未完成 Turn 的处理（Incomplete Turn Handling）

Turn 提交可能因进程崩溃、磁盘满等原因中断。恢复时必须清理这些中间态：

```
handle_incomplete_turn(pending: PendingTurn):
    turn_id = pending.turn_id
    layer = pending.layer  # "base" | "overlay:{user_id}"
    
    receipt = read_commit_receipt(layer, turn_id)
    if receipt is not None:
        # 提交已成功但 intake 回填中断：不重复提交、不重推进视图
        backfill_intake_idempotently(turn_id, status="compiled", linked_turn_id=turn_id)
        append_recovery_log_once(layer, turn_id, action="reconciled", reason="commit_receipt")
        return
    
    status = read_pending_status(layer, turn_id)  # 不信任检查点中的旧状态
    if status == "sandbox_ready" and verify_sandbox_integrity(layer, turn_id) \
            and frozen_parent_and_context_match_current_view(layer, turn_id):
        # 验证固定源/工具/清单及父视图、base/registry 上下文后整体提交
        commit_sandbox_idempotently(layer, turn_id)  # 原子产物 + 清单 + 持久提交回执
        backfill_intake_idempotently(turn_id, status="compiled", linked_turn_id=turn_id)
        action = "committed"
    else:
        # compiling、不完整或父版本不匹配：只丢弃未提交 sandbox
        discard_sandbox(layer, turn_id)
        reset_intake_if_compiling(turn_id, status="pending_compile", linked_turn_id=null)
        # 不提交文档治理产物、不推进 view_version，原 source 保留以便重新编译
        action = "discarded"
    
    append_recovery_log_once(layer, turn_id, action=action, reason="recovery")
```

关键约束：

- **CAS 提交校验：** `frozen_parent_and_context_match_current_view(layer, turn_id)` 即 CAS 谓词——冻结的 `expected_view_version` 及父视图 / base / registry 上下文须等于当前视图，才允许提交；其语义与 `structured_intake_spec:§7.4(c)` 的 CAS、`knowledge_store_spec:§4.7` 的提交条件统一（统一使用 CAS 术语，不另立第二套语义）。
- **Turn 原子性：** 恢复后，任何 Turn 要么按冻结清单完整提交 accepted units 中启用或合法继承的必要产物、治理记录与覆盖清单，要么完全无影响（sandbox 丢弃、view_version 不变）。Gate 禁用层明确 not_compiled，不要求伪造 L0–L6 全部高层产物；partial_with_gaps 的失败单元必须附缺口且无半产物发布，清单与视图单次原子切换（K36/K85，structured_intake_spec:§6.3）。
- **不修改已有记录：** 恢复操作本身只追加治理记录（`action: recovery_discard` 或 `action: recovery_commit`），不修改、不删除任何已有的 claim / edge / governance 文件（K21）。
- **Commit receipt 原子性（P1-21）：** `commit_receipt` 的写入与 `view_version` 的推进是单次 CAS 操作的一部分；要么两者都成功（产物 + 回执 + 视图版本原子切换），要么两者都不发生。`commit_receipt` 存在即表示提交已成功，恢复时据此幂等回填 intake，不重复提交。该规则唯一定义于 `knowledge_store_spec:§4.7`，本规格只做交叉引用。
- **不调用 LLM：** 恢复判定（sandbox 完整性验证）是确定性规则，不进入 C1–C12 白名单中的任何 LLM 调用点。

### 3.5 检查点存储结构

检查点数据存储在 Knowledge Store 之外的独立目录，避免与知识数据耦合：

```
CheckpointStore
├── checkpoints/
│   ├── ckpt_20261217_001.json    # 全量检查点
│   ├── ckpt_20261217_002.json    # 增量检查点
│   └── ...
├── recovery_log.jsonl            # 恢复事件追加日志（append-only）
└── checkpoint_manifest.jsonl     # 检查点摘要索引（checkpoint_id → 类型 + 时间 + 版本元组）
```

存储约束：

- `checkpoints/` 目录的文件一旦写入不可修改（与 Knowledge Store 的 append-only 纪律一致）。
- `recovery_log.jsonl` 只追加，不修改历史记录。
- 检查点文件可以独立于 Knowledge Store 备份——只需版本号和哈希，不含知识数据。
- 检查点文件可安全删除（删除旧检查点不影响 Knowledge Store 完整性），但建议保留最近 N 个全量检查点。

## 详细规则

### 4.1 检查点完整性验证

任何恢复操作开始前，必须先验证目标检查点的完整性：

```
verify_checkpoint(checkpoint_id) -> bool:
    ckpt = load_checkpoint(checkpoint_id)
    
    # ① 哈希校验
    if ckpt.sha256_of_manifest != deterministic_hash(ckpt.without_hash()):
        return false, "manifest hash mismatch"
    
    # ② 版本存在性校验：检查点引用的 view_version 在 Knowledge Store 中确实存在
    if not turn_exists("base", ckpt.base_view_version):
        return false, f"base turn {ckpt.base_view_version} not found"
    for user_id, overlay_vv in ckpt.overlay_versions:
        if not turn_exists(f"overlay/{user_id}", overlay_vv):
            return false, f"overlay turn {overlay_vv} for {user_id} not found"
    
    # ③ 版本单调性：检查点的 base_view_version 不得晚于 Knowledge Store 的最新 base Turn
    if ckpt.base_view_version > latest_base_turn():
        return false, "checkpoint references future base turn"
    
    return true
```

### 4.2 恢复期间的访问控制

恢复操作需要特权身份，普通 overlay 用户不得触发系统级恢复：

| 恢复操作 | 允许的执行者 |
|---|---|
| 全量系统恢复 | 系统管理员 |
| base 版本回退 | 系统管理员（base 升级出错时） |
| overlay 级恢复（自我） | overlay 所属用户 |
| overlay 级恢复（他人） | 系统管理员 |
| 检查点创建 | 系统自动 + 系统管理员显式触发 |
| 检查点删除 | 系统管理员（保留策略） |

### 4.3 恢复与多租户的交互

| 场景 | 恢复行为 | 约束 |
|---|---|---|
| base 版本回退到 `v_n` | 所有 overlay 的 `base_view_version` 投影变为 `v_n`；overlay 自身的 `overlay_view_version` 不变；需重新执行 K77 增量重检测 | 回退 base 不改 overlay 的编译产物（K74）；`resolve_layered` 的 base 侧投影变为 `v_n`（K76） |
| overlay_A 回退 | 只影响 overlay_A 的 `overlay_view_version`；base 和其他 overlay 不变 | K75 隔离保证 |
| 世界知识注册表回退 | `registry_version` 回退到目标值；所有引用 `world_ref` 的论证图 `external_premise` 节点的绑定版本不变（`world_ref` 是版本固定引用 K71） | 回退注册表不改变已有论证图的结构 |
| 全系统恢复到检查点 C | base + 所有 overlay + registry 恢复到 C 的版本元组 | 恢复后执行一次全量索引重建 |

### 4.4 恢复后的验证清单

恢复操作完成后，系统自动执行以下验证：

```
post_recovery_validation(checkpoint_state):
    # ① 视图一致性
    assert resolve_base(checkpoint_state.base_view_version) is consistent
    for user_id, overlay_vv in checkpoint_state.overlay_versions:
        assert resolve_overlay(overlay_vv, user_id) is consistent
    
    # ② 双层视图幂等性（K76）
    for user_id in active_overlays:
        layered = resolve_layered(
            checkpoint_state.base_view_version,
            checkpoint_state.overlay_versions[user_id],
            user_id, null
        )
        assert layered is deterministic
    
    # ③ 索引一致性（K79 验证）
    for index in [temporal, semantic, causal, gap]:
        assert index.watermark >= checkpoint_state.index_watermarks[index]
    
    # ④ 无悬挂 Turn
    assert detect_pending_turns() == empty
    
    # ⑤ 治理记录完整性
    # 恢复产生的 recovery_commit / recovery_discard 记录格式合规
    for record in recovery_log_since(checkpoint_state.created_at):
        assert record.format_valid and record.operator in {system, admin}
```

### 4.5 与其他规格的衔接

| 关联规格 | 衔接点 |
|---|---|
| `knowledge_store_spec` | `view_version` 投影（§3.3）、Sandbox 原子提交（§3.5）、`current_view/` 重建 |
| `multi_tenant_spec` | `resolve_layered()` 双层投影恢复（§3.2）、overlay 隔离恢复（§3.3.2）、K77 增量重检测在 base 回退后需重执行 |
| `dag_retrieval_spec` | 索引从 Knowledge Store 完全重建（§3.3.3）、索引水位验证（K79）、骨架剪枝在重建后重执行 |
| `session_and_intake_spec` | 恢复销毁所有 `session_state`（K61/K62）；pending_compile 保持不变；有提交回执或恢复提交成功的 Turn 幂等回填 compiled/linked_turn_id；只有丢弃未提交 sandbox 的 compiling 条目回退 pending_compile，无 intake 的 Turn 回填为空操作 |
| `world_knowledge_spec` | `registry_version` 正交恢复（§4.3）；`world_ref` 版本固定引用不受注册表回退影响（K71） |
| `argument_graph_spec` | 恢复后 `assess()` 在新投影的 `view_version` 上执行，档位重算（K56/K57）；恢复不改变 `assess()` 逻辑 |

### 4.6 K83–K86 落地约束

| 不变量 | 本规格落点 |
|---|---|
| **K83** 检查点捕获全部版本号 | §3.1（`CheckpointState` 元组）、§3.2（`take_full_checkpoint()` 采集全部版本） |
| **K84** 恢复不改历史 | §3.3（恢复只恢复版本指针 + 追加治理记录）、§3.4（`handle_incomplete_turn` 追加记录不删除） |
| **K85** Turn 提交原子性 | §3.4（`compiling` 丢弃、`sandbox_ready` 验证后提交或丢弃）、§3.3.1（恢复后无悬挂 Turn） |
| **K86** 覆盖层恢复独立性 | §3.3.2（`recover_overlay` 不影响 base 和其他 overlay）、§4.3（恢复交互矩阵） |

## 不变式引用

| # | 主题（主文档 §10 为权威定义） | 本规格落点 |
|---|---|---|
| K2 / K3 | 残差流只增不改、capability_bitmap 完整 | §3.3（恢复不修改历史文件） |
| K21 | 历史不可改 | §3.1（检查点不复制数据）、§3.3（恢复只追加治理记录）、§3.4（Turn 处理只追加记录） |
| K42 | 合法状态转移与终态不可回退 | §3.3（恢复不改变已有 claim 的 effective_status，只恢复 view_version 投影） |
| K55 / K56 / K57 | 论证图派生边界、档位只算不写 | §4.5（恢复后 `assess()` 逻辑不变，在新投影上重算） |
| K60 | 论证图按 Turn 追加、可重算 | §3.3.3（索引重建按 Turn 拓扑序追加） |
| K61 / K62 | 会话态隔离、两条通道 | §3.3.1（恢复销毁所有 session_state） |
| K74 | 基座不可被覆盖层改写 | §3.3.2（overlay 恢复不触碰 base） |
| K75 | 覆盖层用户隔离 | §3.3.2（overlay 恢复不影响其他 overlay）、§3.3.3（索引按 layer 分区重建） |
| K76 | 双层视图投影一致性 | §4.4（恢复后验证 `resolve_layered` 幂等性） |
| K77 | 基座升级覆盖层重检测 | §4.3（base 回退后需重执行增量重检测） |
| K79 | 索引可从存储完全重建 | §3.3.3（`rebuild_all_indexes` 确定性重建）、§4.4（索引水位验证） |
| K80 | 检索不改变知识语义 | §3.3.3（索引重建不修改 Knowledge Store） |

## 版本与变更

| 版本 | 日期 | 变更 |
|---|---|---|
| v3.13.0-draft | 2026-12-17 | 初始草案：检查点状态元组（版本元组 + 索引标记 + 完整性哈希）、全量与增量检查点、系统级与 overlay 级恢复、索引确定性重建、未完成 Turn 处理（编译丢弃 / sandbox 验证提交）、恢复期间访问控制、多租户恢复交互矩阵、恢复后验证清单、K83–K86 落地约束。核心设计思路：append-only 存储 + 索引可重建 → 恢复 = 版本指针回退 + 中间态清理 + 索引重建。 |
| v3.15.0-draft | 2026-12-18 | 同步主文档 v3.15 与 structured_intake_spec 公共摄入契约；补充本规格负责的接口接缝，不扩张既有层栈、路径或证据资格。 |
| v3.15.1-draft | 2026-12-18 | 段落级修复 P1-11：§3.4 `frozen_parent_and_context_match_current_view` 明确为 CAS 谓词，语义与 `structured_intake_spec:§7.4(c)`、`knowledge_store_spec:§4.7` 统一。 |
| v3.15.2-draft | 2026-12-18 | 段落级修复 P1-17：§3.2.1 补 checkpoint fence 交叉引用指针（规则唯一定义于 `structured_intake_spec:§7.4(e)`），声明 barrier 设置与解除时机。 |
| v3.15.3-draft | 2026-12-18 | 段落级修复 P1-20/21：§3.1 `CheckpointState` 元组新增 `promotion_queue_snapshot` 字段（捕获 overlay→base 提升审核队列的持久化状态）；§3.4 补 commit receipt 原子性交叉引用指针（唯一定义于 `knowledge_store_spec:§4.7`）。 |

