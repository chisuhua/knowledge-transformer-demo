# 会话与收件箱规格

状态：附属规格
核心架构：《knowledge_transformer_architecture_v3.md》
当前版本：v3.15.2

## 范围

本规格定义查询期“会话级临时态”与“新材料入口”的最小落地边界：`session_state` 的数据结构、字段约束、生命周期与销毁；`unverified_assertions`（用户口头断言）的字段与隔离规则；`intake_inbox`（对话新材料证据收件箱）的数据结构、状态流转与入箱语义；同一轮混合输入按项分流规则；口头主张与文档材料的隔离边界；会话内容升格为知识的唯一两条通道；以及 `session_state` 与 `thought_trace`（Path G）、Path F 假设、失效闭包的边界差异；并明确会话临时态与世界知识注册表（`world/` 与 `world_usage_log/`，K69–K73）的隔离边界：世界知识是 Knowledge Store 内的持久只读注册表，不是会话临时态，不经会话通道升格，也不得写入 `session_state`。

不包含：Knowledge Store 的目录、记录与投影（见 `knowledge_store_spec`）、论证图节点 / 边 / `assess()`（见 `argument_graph_spec`）、查询分支与控制器（见 `query_runtime_spec`）、Router 与门控（见 `routing_controller_spec`）、世界知识注册表条目结构、分层、来源域与 `world_check`（见 `world_knowledge_spec`）、L0/L1 抽取与锚定算法（见主文档 §4）。本规格不新增第三条入知通道，不允许口头主张直接无效化旧节点或形成 `rebuttal` / `attacks` 边；多租户、访问控制、存储引擎、运维与部署不在本规格范围内。本规格与主文档冲突时以主文档为准。

统一摄入接缝（v3.15）：上传的代码、原生工作簿和 CSV 仍是通道 A 的文档材料，不新增入知通道；口头主张仍隔离。公共 manifest 与格式 Dispatch 见 `structured_intake_spec:§3.2–3.3`。L0/L1 仅生成 Sandbox 候选，compiled 仅在已接受集合完成全部必要层校验与原子提交后成立（`structured_intake_spec:§6.3`）；编译期间的候选边不得影响发布视图。partial_with_gaps 只可发布冻结成功/失败清单及整体校验通过的产物，旧版本不得伪装新鲜。

## 依赖

- 主文档 §0（设计原则、三条铁律、输入分层与 K68 证据纪律）
- 主文档 §3.4（C1–C12 白名单与禁用位置）
- 主文档 §4（L0 / L1 抽取、锚定与 claim 的 `content_type` / `status` 分层）
- 主文档 §5（Append-Only、`current_view`、Turn 与派生边界）
- 主文档 §6（Turn 生命周期、Path B 新文档 Turn）
- 主文档 §7.4（Path F 假设生成、一致性检查与审核）
- 主文档 §7.6（`assess()` 档位与缺口）
- 主文档 §7.7（会话级临时状态、两条通道、剪枝规则、对话新证据入口）
- 主文档 §7.8（失效闭包投影与派生标记）
- 主文档 §7.9（世界知识层、`external_premise` 绑定、`world_citations` 与 `world_check`）
- 主文档 §10（K1–K94 不变量权威表，特别是 K1 / K26 / K42 / K44 / K45 / K47 / K51 / K53 / K56 / K60 / K61 / K62 / K63 / K64 / K65 / K66 / K67 / K68 / K69 / K70 / K71 / K72 / K73；K87–K94 草案）
- 关联规格：`knowledge_store_spec`（Turn 元数据、CurrentView、治理记录与 `effective_status` 投影）、`argument_graph_spec`（论证图派生边界与 `assess` 输出）、`query_runtime_spec`（查询分支、`controller_step` 与回答资格）、`routing_controller_spec`（门控下限、模板与白名单）、`world_knowledge_spec`（世界知识注册表、分层、来源域、`world_citations` 与档位封顶）

## 核心定义

### 3.1 `session_state` 的归属与边界

`session_state` 是查询运行时的会话级临时态，与 Path G `thought_trace` 同构：不新增层、不改门控向量、不新增 LLM 调用白名单（仍为 C1–C12）。其标识为 `origin="session"`、`ephemeral=true`、`session_id`，`expires_at` 为滑动 TTL（默认 30 分钟，可配置，上限 24 小时）。

`session_state` 不是 claim、不是 evidence、不是论证节点：不进论证图（K60）、不进 Knowledge Store（§5.1）、不进 default 视图、不可被引用为 citation、不包含在任何 Turn / Release 中。它只用于指代消解与上下文延续。世界知识注册表条目（`world/`）不属于 `session_state`：世界条目是 Knowledge Store 内的持久只读注册表（`origin` 不受会话约束，不随会话销毁），只能在回答中经 `world_citations` 显式引用，不得写入 `session_state` 当作 claim、evidence 或 citation（K69 / K70 / K73）。

### 3.2 `intake_inbox` 的归属与边界

`intake_inbox` 位于 Knowledge Store 之外（staging 区），不属于任何 Release / Turn / default 视图；入箱记录不是 claim、不是 evidence、不是论证节点，不进论证图（K60）、不可被引用为 citation。入箱只表示“待编译”，不表示“已成为知识”。

### 3.3 `unverified_assertions` 的归属与边界

`unverified_assertions` 是 `session_state` 的子集合，用于记录用户在对话中口头陈述、但未提供可编译文档的主张。它的语义是“会话级未验证主张”：`verified=false`、`can_invalidate=false`、`session_only=true`，只能作为 `open_questions` 或检索 / 核查方向的提示（hint），不能作为证据参与 `assess()`，不得使旧节点失效，不得直接生成 `rebuttal` / `attacks` 边。

### 3.4 会话 → 知识的唯一两条通道

| 通道 | 触发 | 流程 | 产物 |
|---|---|---|---|
| 通道 A：显式归档文档 | 用户把会话内容整理为文档并显式提交，或上传 / 粘贴新材料 | 新材料 → `intake_inbox`（staging，非 evidence）→ 新文档 → 新 Turn（Path B，§6）→ L0–L6 正常编译与校验 | 正常 claim（含原文锚点，K1） |
| 通道 B：Path F 假设审核 | 会话中的待验证结论形成假设 | Path F（§7.4）→ 一致性检查（K47）→ 人工审核 → 新 Turn | `content_type=hypothesis_verified` 的新 Turn 产物 |

禁止：对话原话直接生成 `verbatim` claim；`session_state` 直接写入 Knowledge Store / `argument_graph` / citations；用会话上下文覆盖历史 claim 或改写状态。收件箱入箱本身不是第三条通道，只是通道 A 的前置 staging。

### 3.5 三者边界速查

| 对象 | 寿命 | 是否可成为 citation | 是否进论证图 | 是否可影响旧 claim 状态 | 能否升格为知识 |
|---|---|---|---|---|---|
| `thought_trace`（Path G） | 单次查询，查询结束即销毁（K51） | 否 | 否 | 否 | 否；只可以 grounded 结论 + citations 沉淀为 `provisional_items` |
| `session_state` | 整个会话（滑动 TTL） | 否 | 否 | 否 | 仅经 §3.4 两条通道，且本身不直接入库 |
| `intake_inbox` | 至编译完成 / 被拒（staging） | 否 | 否 | **仅 `compiled` 后的新 Turn claim 可以**；`pending_compile` / `compiling` 不可以 | 通道 A：新文档 Turn 的 L0/L1 抽取与锚定 |
| `world/` 注册表条目与 `world_usage_log/`（v3.10） | 持久（`registry_version` 单调递增，append-only） | 否（`world_citations` 是并列分轨引用，不是证据，不进 `citations`） | 否（经 `premise` 边成为 `external_premise`，非证据节点） | 否；仅按 K72 显式登记 `world_conflict` 进 `review_queue`，不自动改写旧 claim | 否；独立注册表，不经 §3.4 两条通道，写入仅经人工 / `rule:deterministic_tool` / `rule:registry_import` |
| Path F 假设 | 生成直到审核 / 拒绝 | 否（审核前） | 否（K45 / K60） | 审核前否 | 通道 B：审核通过后形成新 Turn 的 `hypothesis_verified` claim |

## 详细规则

### 4.1 `session_state` 数据结构

```jsonc
{
  "session_id": "sess_9f2a...",
  "origin": "session",
  "ephemeral": true,
  "created_at": "2026-12-15T10:00:00Z",
  "expires_at": "2026-12-15T10:30:00Z",
  "resolved_references": [
    {
      "ref_id": "ref_001",
      "mention": "它的失效闭包",
      "resolved_to": "claim_turn003_042",
      "resolved_kind": "claim",
      "view_version": "release_v5",
      "confidence": 0.9
    }
  ],
  "provisional_items": [
    {
      "item_id": "prov_001",
      "kind": "summary | comparison | tentative_conclusion | clarification",
      "summary": "claim_042 的失效闭包覆盖 2 跳依赖",
      "derived_from": ["claim_turn003_042", "rel_001"],
      "view_version": "release_v5",
      "stale": false
    }
  ],
  "open_questions": [
    {
      "q_id": "sq_001",
      "text": "L4 规范层是否已编译？",
      "related_claims": ["claim_turn003_042"],
      "gap_ref": "gap_manifest:..."
    }
  ],
  "user_session_constraints": [
    { "key": "jurisdiction", "value": "CN", "scope": "session_only" }
  ],
  "unverified_assertions": [
    {
      "ua_id": "ua_001",
      "text": "新版规范已经取消了提前通知要求",
      "source": "user_utterance",
      "verified": false,
      "can_invalidate": false,
      "session_only": true,
      "audit_only": true
    }
  ],
  "audit": { "turns": ["query_001", "query_002"], "llm_calls": ["C8"] }
}
```

### 4.2 `session_state` 字段约束

| 字段 | 必含 | 约束 |
|---|---|---|
| `session_id` | 是 | 会话唯一标识；生命周期内稳定 |
| `origin` | 是 | 恒为 `"session"`；不得改为其他来源 |
| `ephemeral` | 是 | 恒为 `true` |
| `created_at` / `expires_at` | 是 | `expires_at` 为滑动 TTL（默认 30 分钟，可配置，上限 24 小时）；每次有效访问顺延 |
| `resolved_references[]` | 否 | 指代消解结果；`resolved_to` 必须解析到已存在对象，`resolved_kind` 标明对象类别，必须携带解析时 `view_version`；`confidence` 仅作会话内候选排序参考，不作为证据置信度 |
| `provisional_items[]` | 否 | 临时结论摘要；`kind ∈ {summary, comparison, tentative_conclusion, clarification}`；**必须**带非空 `derived_from`（源 claim / 关系 citations）与 `view_version`；复用时必须展开 `derived_from` 中的原始 claim citations |
| `open_questions[]` | 否 | 未解决缺口；`related_claims[]` 可选；`gap_ref` 指向缺口清单标识时仅作引用，不改变缺口权威定义 |
| `user_session_constraints[]` | 否 | 用户设定的范围 / 口径；`scope` 恒为 `"session_only"`；仅本会话生效，不得覆盖文档 `as_of`、权限层级或门控下限 |
| `unverified_assertions[]` | 否 | 见 §4.7；固定 `verified=false`、`can_invalidate=false`、`session_only=true` |
| `audit` | 是 | `turns[]` 记录本会话涉及的查询 Turn / 查询标识；`llm_calls[]` 记录实际发生的白名单调用类别（C1–C12 子集） |

`session_state` 不得承载：claim 记录、evidence 节点、论证图节点 / 边、档位（grade）、`claim.status` 写入目标、`capability_bitmap` 修改目标、世界知识条目及其 `world_tier` / `source_domain` / `world_ref` 字段（世界引用由回答的 `world_citations` 另行承载，不是 `session_state` 字段，K69 / K70）。

### 4.3 生命周期与销毁

```
会话开始 → session_state = 空（origin=session, ephemeral=true）
  │
  ├── 查询 N 进入：读取 session_state 做指代消解（resolved_references）+ 上下文延续（provisional_items，只读）
  │      └── 不得作为 citation；复用时回答必须展开 derived_from 中的原始 claim citations
  │
  ├── 查询 N 产出临时结论 → 写入 provisional_items（必须带 derived_from + view_version）
  │      ├── 上游 claim 变更 → 按 K44 闭包投影标 stale / affected_by_upstream_change（§7.8）
  │      └── 复用 stale 项不得作为结论，必须重跑查询 / assess
  │
  ├── 用户在对话中的口头断言 → 不写 claim（K62/K67），仅记为 unverified_assertions
  │      └── verified=false / can_invalidate=false / session_only=true；不得使旧节点失效，不得生成 rebuttal/attacks 边
  │
  ├── 用户上传 / 粘贴新材料 → intake_inbox（staging，status=pending_compile，非 evidence）
  │      └── 新文档 Turn（Path B）→ L0/L1 抽取并锚定 → 生成新 claim → 才可进入 L5 冲突判定 / 论证图 / 闭包
  │
  ├── 若要升格为知识：仅 §3.4 两条通道（收件箱入箱不是第三条通道）
  │
  会话结束 / TTL 过期 / 用户清除 → 整体销毁（不落盘、不可恢复、不进入任何 release）
```

销毁规则：

1. 会话结束、TTL 过期或用户主动清除 → `session_state` 整体销毁；不落盘、不可恢复、不进入任何 Release，不得被后续查询读取。
2. 销毁是整会话粒度的，不支持“把某条 `provisional_item` 保留进下一会话”；要跨会话保留，只能走 §3.4 通道 A 或通道 B。
3. 查询期临时态不写回 `claim.status`、`claim.confidence` 或论证档位（K56 / K61）。
4. `thought_trace` 不写入 `session_state`；只能以 grounded 结论 + citations 的形式沉淀为 `provisional_items`（保留 `based_on` 引用）。
5. 世界知识注册表条目（`world/`）与 `world_usage_log/` 不随会话销毁：会话中引用过的世界知识不因会话结束而撤销，也不因会话而登记；`session_state` 销毁不影响 `registry_version`、任何世界条目或已追加的使用日志（K73）。

### 4.4 复用与陈旧规则

- **指代消解：** 进入查询 N 时读取 `resolved_references` 解析“它 / 上述结论”等指代；解析结果必须指向真实存在的 claim / 概念 / 关系 / 文档对象，并携带 `view_version`。
- **上下文延续：** 读取 `provisional_items` 只读；复用其内容的回答必须展开 `derived_from` 中的原始 claim citations；`provisional_items` 本身不得作为 citation。
- **陈旧重算：** 上游 claim 变更时，按 K44 闭包投影把受影响的 `provisional_items` 标 `stale=true` / `affected_by_upstream_change=true`；复用 `stale=true` 项不得直接作为结论，必须重跑查询或 `assess()`。
- **无源结论禁止入答：** 无源 citation 的临时结论不得进入回答断言句（与 K53 同理）；`open_questions` 只能作为缺口提示展示，不得表述为已成立结论。
- **约束字段限制：** `user_session_constraints` 可影响查询口径（如法域、术语偏好），但不得降低 K26 门控下限、不得跳过 `capability_bitmap` 检查、不得改变 `effective_status` 投影、不得覆盖文档原文锚定事实。

### 4.5 `intake_inbox` 数据结构

```jsonc
{
  "intake_id": "intake_001",
  "session_id": "sess_9f2a...",
  "received_via": "conversation",          // conversation | upload | paste | link
  "source_meta": {
    "doc_hash": "sha256:9d12...",          // 内容哈希，用于去重与版本定位
    "doc_version": "v3",
    "source_authority": 0.7,
    "as_of": "2026-12-10",
    "origin_note": "用户上传的新版规范"
  },
  "status": "pending_compile",             // pending_compile | compiling | compiled | rejected
  "linked_turn_id": null,                  // 编译完成后回填新文档 Turn id
  "created_at": "2026-12-15T10:05:00Z"
}
```

字段约束：

| 字段 | 必含 | 约束 |
|---|---|---|
| `intake_id` | 是 | 收件条目唯一标识 |
| `session_id` | 是 | 来源会话；用于关联 `session_state`，不表示入箱内容进入 `session_state` |
| `received_via` | 是 | 枚举 `conversation \| upload \| paste \| link` |
| `source_meta.doc_hash` | 是 | 内容哈希（sha256），用于去重与版本定位；去重命中不改变“仍须走新文档 Turn 编译”的规则 |
| `source_meta.doc_version` | 否 | 来源文档版本标识，若用户提供 |
| `source_meta.source_authority` | 否 | 来源权威提示值；不自动替代文档权威层级，正式权威判定仍在 claim / L5 处理中按主文档规则进行 |
| `source_meta.as_of` | 否 | 文档声称的生效 / 发布时点；仅作元数据，相对时间判定仍受 K38 约束 |
| `source_meta.origin_note` | 否 | 来源备注（如“用户上传的新版规范”） |
| `status` | 是 | 枚举 `pending_compile \| compiling \| compiled \| rejected` |
| `linked_turn_id` | 是 | 编译前为 `null`；`compiled` 时回填新文档 Turn id |
| `created_at` | 是 | 入箱时间 |

### 4.6 `intake_inbox` 状态流转

```
pending_compile ──新文档 Turn（Path B）开始──▶ compiling ──必要层校验 + 原子提交完成──▶ compiled
       │                                                   │
       └── 格式不可解析 / 空内容 / 被用户取消 ──▶ rejected  └── 抽取失败 ──▶ rejected（记录原因，不产生 claim）
```

| 当前状态 | 转移事件 | 目标状态 | 附加条件 / 副作用 |
|---|---|---|---|
| `pending_compile` | 新文档 Turn（Path B）开始 | `compiling` | 记录对应 Turn 启动；不得产生 claim |
| `pending_compile` | 格式不可解析 / 空内容 / 用户取消 | `rejected` | 记录原因；不产生 claim；不影响任何旧 claim |
| `compiling` | 必要层校验与原子提交完成 | `compiled` | 回填 `linked_turn_id`；已接受产物整体发布，claim 带真实锚点（K1/K36/K85） |
| `compiling` | 抽取失败 / 必要层校验失败 / strict 单元失败 | `rejected` | 记录原因；不发布 claim，不推进视图；partial_with_gaps 仅整体清单通过后可 compiled |
| `compiling` | 挂钟超时（版本化配置，默认由 `view.budget` 或全局 `intake_timeout` 决定） | `pending_compile` | 回滚至待编译状态；Sandbox 丢弃、`view_version` 不变、不产生 claim；记录 `interrupted` 原因供审计与重试（P1-22） |
| `compiled` | — | 终态 | 只有此状态产出知识 |
| `rejected` | — | 终态 | 条目保留原因供审计；不参与知识视图 |

关键语义：

1. **只有 `compiled` 才发布知识：** L0/L1 形成带真实锚点的 Sandbox 候选，可在未提交 Sandbox 内进入后续 L5、论证图编译与闭包候选计算；必要层校验及原子提交完成后，才成为发布视图中的 claim（K1/K36/K85）。
2. **`pending_compile` / `compiling` 阶段的外部效果禁止：** 候选不得修改旧 claim 的有效状态，不得把中间态闭包或 `rebuttal` / `attacks` / `supersedes` 边暴露到发布视图，不得在查询期作为 evidence 或 citation。Sandbox 内编译候选不是提前发布（K67）。
3. **入箱即编译前提：** 无论 `received_via` 为何（`conversation` / `upload` / `paste` / `link`），正式知识产物都只能来自新文档 Turn 的 L0/L1 抽取与锚定；收件箱的解析与编译复用 L0/L1 既有能力。
4. **与路径无关：** 该入口不改变任何 Path 的门控向量（K65），不新增 LLM 调用白名单（仍为 C1–C12）。

### 4.7 `unverified_assertions` 字段与约束

```jsonc
{
  "ua_id": "ua_001",
  "text": "新版规范已经取消了提前通知要求",
  "source": "user_utterance",
  "verified": false,
  "can_invalidate": false,
  "session_only": true,
  "audit_only": true
}
```

| 字段 | 必含 | 固定值 / 约束 |
|---|---|---|
| `ua_id` | 是 | 会话内唯一标识 |
| `text` | 是 | 用户口头陈述的原文摘要或转写 |
| `source` | 是 | 恒为 `"user_utterance"`（会话内口头来源） |
| `verified` | 是 | 恒为 `false`；不得由查询运行时或 LLM 改为 `true` |
| `can_invalidate` | 是 | 恒为 `false`；不得触发旧节点失效 |
| `session_only` | 是 | 恒为 `true`；随会话销毁 |
| `audit_only` | 是 | 恒为 `true`；仅供审计与提示，不作为结构信号 |

禁止用途：

- 不得写入 `intake_inbox` 的 `compiled` 状态，不得生成 claim（包括 `verbatim` / `inferred` / `hypothesized`）。
- 不得写入 Knowledge Store、default 视图、论证图、citations。
- 不得使旧节点失效，不得触发 K44 闭包，不得直接生成 `rebuttal` / `attacks` / `supersedes` 边。
- 不得作为证据参与 `assess()`；不得作为 `evidence` / `premise` 节点。
- 不得作为结构信号参与剪枝、终止或门控判定（K66 / K67）；不得降低门控下限（K26）。
- 只能作为 `open_questions` 或检索 / 核查方向的提示（hint）；可作为 `open_questions` 的来源注记，但问题本身不是 claim。
- 不得用口头断言冒充世界知识引用或 `world_citations` 条目；世界知识只能来自 `world/` 注册表并按 K69 / K70 显式引用。

### 4.8 同轮混合输入按项分流

同一轮消息里既有文件又有口头说明时，**按项处理**：

```jsonc
// 伪代码：同轮消息按项分流
for item in turn_message.items:
    if item.kind in {"file", "paste_document", "link_document"}:
        # 文件项 → intake_inbox（pending_compile）→ 新文档 Turn（Path B）
        intake = intake_inbox.create(
            session_id=session.session_id,
            received_via=item.channel,          # upload | paste | link | conversation
            source_meta=extract_meta(item),
            status="pending_compile",
            linked_turn_id=None
        )
        schedule_new_document_turn(intake)      # Path B；此后按 §4.6 状态流转
    elif item.kind == "utterance":
        # 口头部分 → session_state.unverified_assertions
        ua = session.add_unverified_assertion(
            text=item.text,
            source="user_utterance",
            verified=False,
            can_invalidate=False,
            session_only=True,
            audit_only=True
        )
        # 可关联对应 intake_id 作为核查/定位提示
        if item.refers_to_intake_id is not None:
            ua.hint_intake_id = item.refers_to_intake_id
        # 口头部分不得成为该文件的内容、claim 或证据
```

规则：

1. **文件项**进入 `intake_inbox` 并走新文档 Turn（Path B）；**口头部分**留在 `session_state.unverified_assertions`。
2. 口头部分可关联对应 `intake_id` 作为核查 / 定位提示，但不能成为该文件的内容、claim 或证据；不得把口头文本拼入文件内容再抽取。
3. 不新增第三条入知通道；分流后文件项仍按通道 A 的唯一路径编译，口头部分仍无自动升格路径。
4. 若同一轮既有文件项又有口头断言指向旧 claim 的否定，口头断言不得使旧 claim 失效或生成 `rebuttal` / `attacks` 边；文件候选只在 Sandbox 内按正常 L5 / 论证图规则编译，完成 `compiled` 后才发布其冲突判定及相关治理记录。
5. 逐项处理不得因某一项 `rejected` 而把同轮其他项改道或自动升级；每项的 `intake_id` / `ua_id` 独立审计。

### 4.9 口头主张与文档材料的隔离边界

| 维度 | 口头主张（`unverified_assertions`） | 文档材料（`intake_inbox` → 新 Turn） |
|---|---|---|
| 入口 | 直接写入 `session_state` | 先入 `intake_inbox`（`pending_compile`） |
| 是否要求锚点 | 无原文锚点，不得伪造锚点 | 编译后 claim 必须带真实锚点（K1） |
| 是否可产生 claim | 否 | 是（L0/L1 在 Sandbox 内抽取候选；`compiled` 后才发布） |
| 是否可使旧节点失效 | 否（`can_invalidate=false`） | 仅 `compiled` 后的新 claim 经 L5 / K44 闭包规则可以 |
| 是否可生成 `rebuttal` / `attacks` / `supersedes` 边 | 否 | 仅 `compiled` 后的新 claim 按正常论证图 / 冲突规则可以 |
| 是否可参与 `assess()` | 否 | 是（作为证据资格合格的 claim 经论证图引用） |
| 是否可作为 citation | 否 | 是（指向新 claim 及其锚点） |
| 是否可作为结构信号 | 否（K66 / K67） | `capability_bitmap` 等结构信号照常适用 |
| 升格路径 | 无自动升格；须用户整理为文档（通道 A）或并入 Path F 假设审核（通道 B） | 通道 A（已经在新 Turn 中编译）或通道 B（Path F 审核后新 Turn） |

### 4.10 会话 → 知识：唯一两条通道的落地判定

| 输入形态 | 允许的落地方式 | 禁止的做法 |
|---|---|---|
| 用户在对话中整理并显式提交的会话文档 | 通道 A：作为新文档提交 → 新文档 Turn（Path B）→ L0/L1 抽取与锚定 → 正常 claim | 把会话原文直接写成 `verbatim` claim；把 `provisional_items` 直接写入 Knowledge Store |
| 用户上传 / 粘贴 / 链接的新材料 | 通道 A：`intake_inbox`（staging，非 evidence）→ 新文档 Turn（Path B）→ L0/L1 抽取与锚定 → 正常 claim | 入箱即视为 evidence；`pending_compile` / `compiling` 阶段触发闭包或生成反驳边 |
| 会话中的待验证结论形成假设 | 通道 B：Path F（§7.4）→ 一致性检查（K47）→ 人工审核 → 新 Turn → `content_type=hypothesis_verified` | 把 `session_state` 直接写入 `argument_graph` 或作为 assumption / evidence 节点 |
| 用户口头断言 | 仅记为 `session_state.unverified_assertions`；可作提示 | 写 claim、写 Knowledge Store、使旧节点失效、生成 `rebuttal` / `attacks` 边、作为 `assess()` 证据 |
| 回答期使用已登记世界知识（`world_citations`） | 不升格为知识：仅在回答中以 `world_citations` 显式引用；世界条目由注册表写入路径（人工 / `rule:deterministic_tool` / `rule:registry_import`）维护（K69 / K70 / K73） | 把世界引用写入 `session_state` 当作 claim / citation / evidence；经会话通道入库；由 LLM 直接写入 `world/` 注册表 |

**入箱 ≠ 证据：** 新材料进入 `intake_inbox` 只表示“待编译”，在完成新文档 Turn 的必要层校验与原子提交之前不是已发布 claim、不是可引用 evidence，不得使旧节点失效，也不得直接生成 `rebuttal` / `attacks` 边。

### 4.11 剪枝与结构信号边界

- 只允许结构信号剪枝：`assess()` 的 grade / gaps（主文档 §7.6）、`capability_bitmap`、冲突计数、闭包派生标记 `stale`。
- 禁止模型自评分作为剪枝或门控依据；`session_state` 不得降低门控下限（K26）或跳过能力位图检查。
- `unverified_assertions` 不是结构信号，不得参与剪枝、终止或门控判定（K66 / K67）；`audit_only=true` 不得被解释为可用于控制流的标记。
- 世界知识条目不是会话结构信号：`world_citations` 与 `world_*` 缺口不进入剪枝、终止或门控判定；世界缺口只按 `assess()` 的 `gaps` 处理（`world_knowledge_spec:§4.5`），`session_state` 不得放宽或跳过世界条目校验（K69 / K70）。
- `session_state` 可辅助指代消解与候选排序，但所有 citation 必须解析到源 claim；无源 citation 的临时结论不得进入回答断言句（与 K53 同理）。
- 剪枝 / 终止判据只能读取已编译图谱与结构字段；未编译的 L3 / L5 不得被当作“无支持”或“无反驳”来剪枝。

### 4.12 与 Path F、`thought_trace`、失效闭包的边界差异

| 对比项 | `session_state` | `thought_trace`（Path G） | Path F 假设 |
|---|---|---|---|
| 寿命 | 整个会话（滑动 TTL，≤ 24h） | 单次查询，查询结束即销毁（K51） | 生成直到审核 / 拒绝 |
| 是否在论证图 | 否（K60 / K61） | 否（K51） | 否（K45 / K60） |
| 是否可作 citation | 否 | 否 | 审核前否 |
| 产生产物 | 指代、临时摘要、未解决问题、会话约束、口头断言 | 推理轮次与校验结果 | `hypothesized` 假设 |
| 升格方式 | 仅经 §3.4 两条通道 | 仅可沉淀为 `provisional_items`，不得直接升格 | 一致性检查 + 人工审核 → 新 Turn → `hypothesis_verified` |
| 是否参与 K44 闭包传播 | 否；可读闭包结果（`stale` 信号） | 否 | 否 |
| 是否可被闭包标记 | 不标记 `provisional_items` 外的状态；复用 stale 项须重查 | 否 | 否 |

`session_state` 能记录 `provisional_items` 与 `open_questions`，但不产生假设；Path F 假设必须由 Path F 入口生成并走一致性检查与审核（K45 / K47）。`thought_trace` 不写入 `session_state`，只能以 grounded 结论 + citations 的形式沉淀为 `provisional_items`（保留 `based_on` 引用）。

### 4.13 与失效闭包（K44 / K63 / K64）的衔接

- 闭包不覆盖 `thought_trace`（K51）与 `session_state`（§7.7）：两者不在论证图中（K60 / K61），可读取闭包结果作为派生信号（如复用 stale 项须重查），但不参与闭包传播、不被闭包标记。
- 闭包不覆盖 Path F 假设（K45 / K60）。
- 闭包输出仅为派生标记（`derived_only=true`），不得写 `claim.status`（K42）、`claim.confidence` 或论证档位（K56）；`session_state` 同理不得借 `provisional_items.stale` 写回任何 claim 状态。
- `intake_inbox` 的 `pending_compile` / `compiling` 条目不得进入闭包传播；只有 `compiled` 后的新 claim 按正常 K44 / K63 规则参与。

### 4.14 关键判定表（允许 / 禁止）

| 操作 | 判定 | 依据 |
|---|---|---|
| 把 `session_state` 写入 Knowledge Store | 禁止 | K61 |
| 把 `provisional_items` 作为 citation 输出 | 禁止；必须展开 `derived_from` 原始 claim citations | K62 |
| 在回答中断言无源 citation 的临时结论 | 禁止 | K53 / K61 |
| 用 `session_state` 降低门控下限或跳过 `capability_bitmap` | 禁止 | K26 / K66 |
| 用 `unverified_assertions` 触发失效闭包 | 禁止 | K62 / K67 |
| 由口头断言生成 `rebuttal` / `attacks` / `supersedes` 边 | 禁止 | K62 / K67 |
| 把 `pending_compile` 条目当作 evidence 参与 `assess()` | 禁止 | K67 |
| 在新文档 Turn 开始前把 intake 标 `compiled` | 禁止 | K67 / K1 |
| 会话结束 / TTL 过期后继续读取 `session_state` | 禁止 | K61 |
| 将 `session_state` 中尚未审核的结论直接转 `hypothesis_verified` | 禁止；必须走通道 B | K45 / K47 / K62 |
| 在同一轮里把口头文本并入文件项内容 | 禁止 | §7.7.7 按项分流 / K67 |

## 不变式引用

| 编号 | 主题（主文档 §10 为权威定义） | 本规格落点 |
|---|---|---|
| K1 | 锚点保真 | §4.6（`compiled` 后的 claim 须带真实锚点） |
| K26 | L1 门控下限 | §4.4、§4.11（`session_state` 不得降低门控下限） |
| K42 | 合法状态转移 | §4.13（不得借会话状态写回 `claim.status`） |
| K44 | 失效闭包 | §4.13（会话态不参与传播，只读结果） |
| K45 | Path F 假设不得进入论证图 | §3.5、§4.12（审核前假设边界） |
| K47 | Path F 一致性检查与审核 | §3.4、§4.12（通道 B） |
| K51 | `thought_trace` 隔离 | §3.5、§4.3、§4.12（单次查询销毁，不写入 `session_state`） |
| K53 | 回答 grounding | §4.4、§4.11、§4.14（无源结论禁止入答） |
| K56 | 档位只算不写 | §4.3、§4.13 |
| K60 | 论证图派生边界 | §3.1、§3.2、§4.12（`session_state` 与 intake 不进论证图） |
| K61 | 会话级临时状态隔离 | §3.1、§4.1–§4.3、§4.14 |
| K62 | 会话 → 知识唯一两条通道 | §3.4、§4.10、§4.14 |
| K63 | 失效闭包覆盖论证图边 | §4.13 |
| K64 | 失效闭包与置信度派生只算不写 | §4.13 |
| K65 | 深度只升不降 | §4.6（入口不改门控向量） |
| K66 | 结构剪枝信号限定 | §4.7、§4.11 |
| K67 | 对话新材料入口隔离 | §3.2、§3.3、§4.5–§4.9、§4.14 |
| K68 | 回答级证据纪律 | §4.4（提示不得替代证据） |
| K69 | 世界知识来源域分层与显式登记 | §3.1、§4.2、§4.10、§4.11 |
| K70 | 世界引用必须显式且与文档引用分轨 | §3.1、§4.10、§4.11 |
| K71 | 外部前提绑定与档位封顶 | §3.1、§4.10 |
| K72 | 世界—文档冲突显式登记、不自动选边 | §3.5（仅显式登记 `world_conflict` 边） |
| K73 | 世界知识注册表只增不改与可追溯 | §3.1、§3.5、§4.3 |

## 版本与变更

| 版本 | 日期 | 变更 |
|---|---|---|
| v3.9.0 | 2026-12-16 | 初始版本：从主架构 v3.9 §7.7 / §7.7.7 拆出会话级临时态、`intake_inbox`、口头断言隔离、混合输入按项分流与两条升格通道的落地规格 |
| v3.10.0 | 2026-12-17 | 对齐主文档 v3.10 §7.9 / §10（K69–K73）：明确 `world/` 注册表与 `world_usage_log/` 不是会话临时态、不随会话销毁、不得写入 `session_state`（世界引用仅经回答 `world_citations` 显式承载）；在边界速查、字段约束、禁止用途、销毁规则、落地判定表、剪枝边界与不变式引用中补入世界知识隔离边界。 |
| v3.15.0 | 2026-12-18 | 同步主文档 v3.15 与 structured_intake_spec 公共摄入契约；补充本规格负责的接口接缝，不扩张既有层栈、路径或证据资格。 |
| v3.15.1 | 2026-12-18 | 一行级修复 P1-14：§依赖 中 `K1–K73` 权威表声明更新为 `K1–K94`（补 K87–K94 草案）。 |
| v3.15.2 | 2026-12-18 | 段落级修复 P1-22：§4.6 `intake_inbox` 状态机补 compiling 超时转移（挂钟超时 → `pending_compile` 回滚，记录 `interrupted` 原因）。 |

