# Routing 与 Controller 规格

状态：附属规格
核心架构：《knowledge_transformer_architecture_v3.md》
当前版本：v3.15.2

## 范围

本规格定义意图路由、门控配置与 LLM 调用边界的落地规则：Router 可计算信号、Path A–G 模板选择与多信号合并、`effective_gate` 门控合并、L4 条件激活、`depth_raise_request` 的合法来源与校验、C1–C12 白名单详细约束与禁用位置，以及 Path F 入口的路由部分。v3.10 起，世界知识层不新增门控维度、不新增 LLM 调用（白名单仍为 C1–C12）、不新增 Router 信号；C8 的输入 / 输出口径放宽为 `citations` 或 `world_citations` 且世界引用必须显式，世界知识登记 / 修订 / 撤回列入禁用 LLM 位置（K69–K73）。

不包含：查询期的 `controller_step`、终止条件与回答措辞（见 `query_runtime_spec`）、世界知识注册表 schema 与信任分级（见 `world_knowledge_spec`）、层内抽取与 LayerNorm 算法（见主文档 §3、§4）、论证图档位计算（见 `argument_graph_spec`）、会话与收件箱的数据结构（见 `session_and_intake_spec`）。本规格不宣称 Path A–G 构成单一深浅序；路由器只输出每层门控强度向量，不输出“走哪条路径”的单一排序。本规格与主文档冲突时以主文档为准。

统一摄入接缝（v3.15）：L0 Dispatch 以冻结规则选择格式插件，不新增 Router Gate 或 Path。非文本 Extractor 禁止调用 LLM，文本原有 C3 互校验不作为插件逃逸口（`structured_intake_spec:§3.1–3.3`）。C6 仍是 L5 的 LLM 深度冲突分析，rule:parser / rule:compiler / rule:formula_engine 是独立非 LLM 核验操作者，不是 C6 子调用。代码行为解释只能在现有合法候选抽取位置进行，L3 不新增 LLM；插件缺口不授权降低门控。

## 依赖

- 主文档 §0（设计原则、三条铁律、输入分层）
- 主文档 §2（Router 信号、Gate 模板、Gate 可学习性、L4 条件激活、Recompile Detector、控制面原则）
- 主文档 §3（层内结构、C1–C12 白名单、统一约束与禁用清单、§3.4 C8 放宽为 `citations` 或 `world_citations` 且世界引用必须显式、K48–K50）
- 主文档 §7.1（查询路径总览、渐进式检索）、§7.4（Path F 入口）、§7.5（Path G 触发）、§7.9（世界知识层）
- 主文档 §10（K1–K94 权威表，特别是 K26 / K48 / K49 / K50 / K51 / K52 / K54 / K65 / K66；K69–K73；K87–K94 草案）
- 关联规格：`query_runtime_spec`（查询分支执行与 `controller_step`）、`argument_graph_spec`（`assess()` 边界）、`session_and_intake_spec`（`session_state` 不得降门控）、`world_knowledge_spec`（世界知识注册表与写入 / 引用边界）

## 核心定义

### 3.1 路由边界

Router 在 Layer 0 完成意图分类。所有信号均为**可计算信号**（关键词、路径、哈希、数值阈值、结构标记），Router 属于禁用 LLM 位置（K48）。路由只输出 `routing{intent, complexity_score, gate_vector, path_template}` 与逐层门控强度，不输出对文档内容的判断，不写库，不决定论证档位。

### 3.2 基准门控与有效门控

- `base_gate`：仅由确定性 Router 信号、预定义模板、L4 条件激活与版本化阈值配置得出。
- `selected_gate`：同一查询 / 编译中按适用分支选定的模板门控；多模板命中时按 §4.3 合并。
- `validated_raise`：经规则校验、受预算约束的结构化 `depth_raise_request`。
- `effective_gate = effective_gate(base_gate, selected_gate, validated_raise)`：逐层取 `max`，只升不降（K65）。

### 3.3 模板与分支不是同一概念

Path A–G 是门控模板；查询分支（Simple Fact、D-like、C-like、Conflict E、Cross-document、Exploratory F、Argument Assessment、Thinking G、Session Context）由 `query_runtime_spec:§3.1` 定义。`D-like` / `C-like` 是只读查询分支，不是文档编译路径 C / D，也不是新模板；如为其配置独立 `selected_gate`，必须来自版本化配置并满足 L0=1.0、L1≥0.3，且不据此宣称 A–G 的单维深度序。

### 3.4 LLM 白名单边界

只有 C1–C12 可调用 LLM（K48）；调用点之外一律不调用。LLM 输出是候选或分析，不直接写库（K50），不得设置 `status`、`verified`、`resolved_by`、`absence_reason`、`capability_bitmap`、论证档位或 `world_tier` / `source_domain` / `world_ref`（K40 / K42 / K43 / K50 / K56 / K69 / K70），不得提升上游不确定性（K23）。LLM 不得直接写入 `world/` 注册表，只能产出 `world_registry_proposal` 进 `review_queue`（K50 / K73）。

## 详细规则

### 4.1 Router 信号清单

| 信号 | 来源 | 判定 |
|---|---|---|
| `is_query` | 输入是自然语言问题而非文档 | 无 `doc_hash`、无文件路径、有问号 / 疑问词 |
| `is_new_document` | 输入是新文档或文档更新 | 有文件路径、有 `doc_hash` 变化 |
| `is_compliance_query` | 查询涉及义务 / 合规 | 关键词：`应 / 须 / 必须 / 合规 / 违反 / 义务` |
| `is_conflict_query` | 查询涉及冲突 / 变更 | 关键词：`冲突 / 矛盾 / 取代 / 变更 / 历史 / 版本` |
| `is_structural_query` | 查询涉及流程 / 结构 | 关键词：`流程 / 步骤 / 架构 / 依赖 / 拓扑` |
| `is_exploratory` | 用户主动请求探索性推理，或系统周期性触发 | 关键词：`假设 / 探索 / 如果 / 可能性 / 研究议程`；或由 `gap_harvester` 自动触发 |
| `complexity_score` | 文档长度 × 结构复杂度 × 域密度 | 数值阈值（版本化配置 `threshold_low` / `threshold_high`） |
| `needs_thinking` | 单次前向不足的可计算信号 | `complexity_score ≥ threshold_high`、多跳依赖查询、`conflict_unresolved`、检索覆盖度低于阈值、`long_chain_warning`，任一命中即进入 Path G；规则信号判定，禁止 LLM 决定（K48 / K52） |
| `is_argument_query` | 查询涉及论证评估 / 结论成立 / 依据 / 反驳 | 关键词：`为什么 / 依据 / 支持 / 反驳 / 能否推出 / 成立吗 / 结论`；命中则路由论证评估分支（复用已编译论证图，不新增门控模板） |

信号判定全部来自输入结构、关键词匹配、结构元数据与版本化阈值；`unverified_assertions`、模型自评、会话约束与自然语言指令不得改变任一信号的结果。世界知识层（v3.10）不新增 Router 信号、不新增门控维度：Path A–G 模板与 `effective_gate` 公式保持七维不变，世界知识不改变任何层的门控强度（K69）。

### 4.2 Path A–G 门控模板

| 模板 | 触发（确定性条件） | Gate `[L0, L1, L2, L3, L4, L5, L6]` | 说明 |
|---|---|---|---|
| Path A — Query Fast | `is_query=True AND complexity_score < threshold_low` | `[1.0, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0]` | 简单事实查询；L1=0.3 仅做轻度锚点回放 |
| Path B — Compile Full | `is_new_document=True` | `[1.0, 1.0, 1.0, 1.0, conditional, 1.0, 1.0]` | 新文档全量编译；L4 由 `compute_l4_gate` 条件激活 |
| Path C — Normative Targeted | `is_compliance_query=True AND is_new_document=True` | `[1.0, 1.0, 0.3, 0.0, 1.0, 1.0, 0.5]` | 合规定向编译 |
| Path D — Relational Targeted | `is_structural_query=True AND is_new_document=True` | `[1.0, 1.0, 1.0, 1.0, 0.0, 1.0, 0.5]` | 关系定向编译 |
| Path E — Conflict Resolution | `is_conflict_query=True` | `[1.0, 0.3, 0.0, 0.0, 0.0, 1.0, 1.0]` | L1=0.3 轻量锚点回放（K26），不重新抽取 claim |
| Path F — Exploratory Reasoning | `is_exploratory=True`（用户请求或 `gap_harvester` 周期性触发） | `[1.0, 0.3, 0.5, 0.5, 0.3, 0.8, 0.3]` | 以结构化空白为驱动；L6=0.3 只生成探索报告，进 `hypothesis_queue` |
| Path G — Thinking Mode | `is_query=True AND needs_thinking` | 每轮 `[1.0, 0.3, 0.5, 0.8, 0.3, 0.6, 0.3]` | 查询期内循环；轮数默认 3、硬上限 5（K52）；不变量 K51–K54 |

模板说明：

- L0 恒为 1.0，不可降；L1 任何路径不低于 0.3（K26）。
- Path B 的 L4 为 `conditional`：由 §4.4 `compute_l4_gate` 在文档分析后确定，不得由模型或自然语言决定。
- 模板阈值（`threshold_low` / `threshold_high` 等）只来自版本化配置；校准调整阈值按主文档 §9.5 流程进行，运行时不得由模型改写。
- 论证评估分支（`is_argument_query`）不新增模板：它复用当前查询已适用的门控模板与已编译论证图，只改变回答分支，不提高或降低模板本身。
- 模板与分支到检索策略的映射（是否启用 MRI、`max_seeds` / `max_depth` / `max_nodes` 预算与可用索引维度）由 `query_runtime_spec:§4.11` 的确定性配置给出；路由只输出 `intent / complexity_score / gate_vector / path_template`，不选择检索策略、不接触索引，检索结果也不得回改门控。

### 4.3 多信号命中的合并规则

1. **触发集合：** 对输入按 §4.2 逐条求值，得到命中的模板集合 `T`（可有多个，例如新文档同时命中 B、C、D；查询同时命中 A、E）。
2. **禁止优先级裁剪：** 不因命中“更深”或“更靠后的”模板而丢弃其他命中模板；不将“命中集合”解释为单一总序。
3. **逐层取 max 合并：** `selected_gate[l] = max_{t ∈ T} t.gate[l]`（`t.gate[l]` 对 `conditional` 取其未激活初值 0.0，L4 统一由 §4.4 处理）。
4. **`base_gate` 建立：** `base_gate = selected_gate`；若 `T` 为空，使用版本化配置的确定性默认门控，必须满足 L0=1.0、L1≥0.3；默认值不得由模型或自然语言决定。
5. **L4 条件激活：** `base_gate[4] = compute_l4_gate(base_gate[4], doc_analysis)`。
6. **最终门控：** `effective_gate(base_gate, selected_gate, validated_raise)`，结果必须满足 §4.5 的合并公式与断言。
7. **升级与回退：** 改为更深模板只能来自确定性信号或版本化配置，且只能发生在执行前或新轮次开始前（如查询命中 `needs_thinking` 升级为 Path G，或冲突升级为 Path E）；执行中不得回退已提升的层，不得由模型判断改走浅模板。新查询从自身基准重新建立门控，不继承上一查询的提升。
8. **日志：** 每次路由记录信号快照、命中模板集合 `T`、`base_gate`、`selected_gate`、`validated_raise` 与最终 `effective_gate`，以支撑审计与 §9.7 门控准确率校准。

### 4.4 L4 条件激活

```python
def compute_l4_gate(path_gate: float, doc_analysis: DocAnalysis) -> float:
    deontic_markers = count_deontic_markers(doc_analysis.text)
    # 应/应当/必须/须/不得/禁止/严禁/可/宜/宜于
    if deontic_markers.density >= DEONTIC_THRESHOLD:
        return max(path_gate, 0.8)
    return path_gate
```

道义标记计数与阈值比较由规则 / 词典完成（禁用 LLM）；`max(path_gate, 0.8)` 只升不降，结果并入 `base_gate[4]` 后再进入 `effective_gate`。

### 4.5 门控合并公式

```python
def effective_gate(base_gate, selected_gate=None, validated_raise=None) -> list[float]:
    # base_gate: 仅由 Router 确定性信号 + 模板 + 阈值配置得出（禁止 LLM，K48）
    # selected_gate: 同一查询/编译中按适用分支选择的模板门控（文档项 B/C/D，查询项 A/D-like/C-like/E/F/G）
    # validated_raise: 经校验、受预算约束的结构化 depth_raise_request（允许 C11/agent 来源；禁止自然语言与模型自评分）
    eff = list(base_gate)
    if selected_gate is not None:
        for l in range(len(eff)):
            eff[l] = max(eff[l], selected_gate[l])
    if validated_raise is not None:
        for layer, g in validated_raise.requested_gate.items():
            eff[layer] = max(eff[layer], g)   # 只升不降
    assert eff[0] == 1.0                      # L0 永不降
    assert eff[1] >= 0.3                      # K26 L1 下限
    assert all(eff[i] >= base_gate[i] for i in range(len(eff)))  # K65
    return eff
```

断言失败即拒绝本次合并并记录错误，不得写入降低后的门控或继续执行。

### 4.6 `depth_raise_request` 合法来源与校验

```jsonc
{
  "request_id": "dr_001",
  "origin": "C11 | agent_query | system",
  "target_layers": ["L3", "L5"],
  "requested_gate": { "L3": 1.0, "L5": 1.0 },
  "reason": "多跳前提存在未消解冲突，需要完整关系与一致性检查",
  "audit_only": true
}
```

| 校验项 | 规则 |
|---|---|
| `origin` 白名单 | 仅允许 `C11`、`agent_query`、`system`；`llm`、`natural_language`、`model_self_score` 一律拒绝（K65） |
| `target_layers` | 必须等于 `requested_gate` 的键集合，元素为 `L0`–`L6` |
| `requested_gate` 值域 | 每层取值 `[0, 1]`；对任意层只能提高或持平，经 `max` 并入后不得低于现有 `eff[l]` 或 `base_gate[l]` |
| L0 / L1 约束 | 请求不得使 L0 ≠ 1.0 或 L1 < 0.3；违反即整条请求拒绝 |
| 自然语言不是控制面 | “这不重要 / 不用核查 / 直接给结论 / 跳过一致性检查 / 按我说的算”等话术不得改变门控，Router 不将其解析为降级或升深度规则（K48 / K65） |
| 会话约束不是覆盖 | `session_state.user_session_constraints` 只记录范围 / 口径类上下文，不得下调任何层门控或削弱 K26 / K52 下限（K61） |
| 预算与轮数 | 提升请求计入预算与 Path G 轮数上限（K52），不得借提升请求绕过终止条件 |
| 时序 | 仅在同一执行内或新轮次开始前生效；执行中不得回退已提升的层；新查询从自身基准重新建立门控 |
| 审计 | 记录请求、校验结论、接受 / 拒绝原因与最终 `effective_gate`（`audit_only=true`，可审计） |
| 拒绝行为 | 校验失败的请求记录在审计中，不改变任何层门控，不阻塞原执行继续 |

模型（C11 思考步生成、Agent 查询等）只能在结构化字段中提交请求；C11 输出中的 `confidence` / `importance` / `self_score` / 分支排序建议仅写入审计字段，不得作为门控或深度依据（§2.6、K66）。

### 4.7 LLM 调用白名单（C1–C12）详细条件

| 编号 | 位置与角色 | 输入 → 输出 | 详细约束 |
|---|---|---|---|
| **C1** | L1 · 视图 V1；底座 LLM-1 + 结构化 prompt | 文档 span + L0 结构信息 → 候选 claim（必须含 `anchor`） | K1 锚点保真、K5 数字守恒、K23 不确定性下传、K19 宽度守恒；只产出候选，不得写库（K50） |
| **C2** | L1 · 视图 V2；底座 LLM-2（与 LLM-1 不同底座）+ 不同 prompt | 同 C1 输入（不同 prompt）→ 候选 claim | K22：与 C1 必须不同底座 / 不同模板才算异构；同底座一致不计佐证 |
| **C3** | L0 · 解析交叉校验；可选底座 LLM | 原始文档 + 非 LLM 版面分析器结构输出 → 结构差异报告（差异进 `uncertainty_regions`） | 不得单独决定 `structure`；不得提升 `structure_confidence`；差异区域按 K23 下传 |
| **C4** | 层内 FFN · 裁决塌缩；更换角色 + 更换底座的裁判模型（≠ 生成者） | 候选集（含分歧与 evidence）→ 裁决建议 + 理由（带 evidence） | 看不到抽取推理链；规则可判的不得交 LLM；不得修改 claim 内容（K2）；不得设置 `status=verified` 或 `resolved_by`（K40）；被否候选保留审计轨迹（K19）；判不了进人工队列（K49） |
| **C5** | L5 · 冲突检测第二层；专用小模型（非底座） | 规则过滤后的候选对 → 冲突 / 非冲突判断 + 置信 | 只做筛选，不做裁决；输出仅作为第三层输入；不得改写 claim |
| **C6** | L5 · 冲突检测第三层；完整底座 + 完整上下文 | 候选对 + 各自锚点 + 相关冲突历史 → 冲突类型建议 + 证据链 | 只输出分析，不得自动选边：`resolved_by` 禁止 model（K40）；Contradiction 必须进人工队列（K8 / K41）；Supersession 须显式证据（K10） |
| **C7** | Path F Step 2 · 假设生成；与验证路径隔离的生成 LLM | gap + 1–2 跳有界邻居中的已编译知识 → hypothesis（`content_type=hypothesis`，含 `gap_ref` / `constraint_summary` / `hypothesis_type`） | 不得与周围 verified claim 矛盾；K45 不进 default 视图；K46 必填 `gap_ref` / `constraint_summary`；K47 必须回流一致性检查；不得直写入库 |
| **C8** | 查询期 · 最终答案生成；生成用 LLM | 当前查询 + 检索到的 claims / edges / norms（带 citations）+ 已校验的 active 世界知识条目（带 `world_ref` / `world_tier` / `source_domain` / `source_ref`）+（若有）`thought_summary` → 答案文本 + citations + world_citations | 只能基于 citations 或 world_citations 断言，世界引用必须显式且与文档引用分轨（K70）；世界知识不得伪装为文档内容，文档 claim 不得进入 world_citations；`world_tier` / `source_domain` 原样取自注册表，不得重写或升级；W3 只能作条件式 / 一般性陈述；不得引入库外事实（无 citation 且无 world_citation 不成句）；遵守主文档 §7.2 全部回答约束（K38 / K40 / K43 / K45 等）；引用 `disputed` / `withdrawn` / `superseded` 必须标注；空结果声明 `absence_reason`（K43）；`speculative` 步骤不得作 citation（K53） |
| **C9** | 离线 · 校准探针；高质量 LLM（外部探针，不参与运行时） | 校准集输入 → 探针输出 | 不是 oracle；仅 A 类直接校准、B 类分歧探测；C 类禁止（L1 抽取 / 锚点保真 / 道义强度）；输出存为冻结的校准快照（主文档 §9） |
| **C10** | FFN · Agent 查询（若由 LLM 驱动）；LLM 工具调用 / 只读检索 | 查询词 + 只读 API → evidence 列表（附 confidence） | 只读（K28）；query / result / adoption 全记录（K29）；只追加到候选集 evidence，不参与裁决；低 confidence 降权；不得绕过 LayerNorm（K50）；仅在 Gate ≥ 0.5 触发 |
| **C11** | 查询期 · 思考步生成（Path G）；思考生成 LLM（与 C12 不同角色、不同底座） | 当前查询 + 前几轮有效 thought_steps + 检索到的候选 citations + 未解决空白 → 结构化 thought_step（`step_type` / `assertion` / `based_on` / `grounding=grounded\|speculative` / `next_subquestion`） | 仅存在于查询期临时 `thought_trace`，不进 Knowledge Store / default 视图（K51）；每步必须标 grounding，`grounded` 必须有有效 `based_on`（K53）；不得无 citation 断言；不得直写库（K50）；受轮数 / 预算 / 无进展终止控制（K52） |
| **C12** | 查询期 · 思考步校验（Path G）；校验 LLM（≠ C11 生成者角色与底座） | 单个 thought_step（结构化）+ 其 `based_on` 的 claims / edges / norms + 查询目标（不含自由推理链）→ 校验结论（`supported` / `unsupported` / `conflict` / `off_track`）+ 证据 | 只校验不改写、不得引入新事实；与 C11 角色 / 底座隔离（K49 / K54）；未通过步骤不得进入下一轮、不得进入最终答案证据（K54）；不参与循环终止判定（K52），不是全局剪枝投票 |

所有 C1–C12 共同遵守：

- 每次调用记录 `model_id / base_model / prompt_template / prompt_hash / input_span / output / adoption_decision`（K49）。
- 生成与裁决 / 校验角色与底座隔离，裁判 / 校验者看不到生成推理链（K49 / K54）；V1 / V2 同底座一致不计入佐证（K22）。
- LLM 不可用或超时 → 该候选标 `llm_unavailable` 并记入审计，不得静默跳过或伪造结果；规则能判的仍走规则。
- 成本：Agent 查询仅在 Gate ≥ 0.5 触发；查询期渐进式检索先规则匹配、再 Agent 查询、最后才 C8；思考模式受 K52 `max_rounds` 与预算约束。
- 不得越权设置 `status`、`verified`、`resolved_by`、`absence_reason`、`capability_bitmap`、`argument_grade`（K40 / K42 / K43 / K50 / K56）。

### 4.8 禁用 LLM 位置

| 位置 | 负责者 |
|---|---|
| Router 意图分类（§4.1–§4.3） | 可计算信号 + 阈值（K48 / K65） |
| 冲突自动裁决 / 选边 | 人工审核 / 确定性规则；`resolved_by ≠ model`（K40） |
| 视图 V3 规则 / V4 统计 / V5 结构 / V6 语用（含 Hedge） | 正则模板词典 / 统计 / 句法分析器 / 语用规则（K22 / K24） |
| L3 显式传递推理（`inferred_relations`） | 四条确定性规则（K31–K33） |
| L4 条件激活与道义标记计数 | 词典 / 计数规则（§4.4） |
| 状态转移、失效闭包、能力位图、`absence_reason` | 确定性规则（K42 / K44 / K43 / K4） |
| 锚点保真 / 数字守恒 / 置信度推导 | 规则校验 K1 / K5 + 人工抽样 |
| Knowledge Store 写入与历史修改 | LayerNorm + Sandbox，只增不改（K2 / K21 / K36 / K50） |
| 思考循环的终止 / 继续判定 | 规则控制器（K52，见 `query_runtime_spec:§4.4`） |
| 思考轨迹升格为证据或写入正式知识 | 查询期临时 `thought_trace`（K51）；空白按 K43 声明或转 Path F |
| 论证档位判定 / 闭包检查（`assess`） | 规则化闭包判定器（K56 / K57 / K48） |
| 世界知识登记 / 修订 / 撤回（写入 `world/`） | 人工审核 / `rule:deterministic_tool` / `rule:registry_import`；LLM 只能产出 `world_registry_proposal` 进 `review_queue`（K50 / K73） |
| 世界引用生成与 `world_tier` / `source_domain` / `world_ref` 填写 | 注册表读取 + `world_check()` 确定性规则（K69 / K70 / K71） |
| 世界—文档冲突裁决（`world_conflict`） | 人工审核 / 确定性规则；`resolved_by ≠ model`（K40 / K72） |

判定原则：能用规则判的不上模型；必须语义判断的换角色换底座（裁判看不到抽取推理链）；判不了的进人工队列。

### 4.9 Path F 入口路由边界

- 触发：`is_exploratory=True`（关键词或 `gap_harvester` 周期性触发），门控 `[1.0, 0.3, 0.5, 0.5, 0.3, 0.8, 0.3]`。
- 入口四步：Step 1 gap harvest（`not_compiled` / `missing_info` / `unresolved_conflict` / `temporal_ambiguity` / `needs_new_premise` / `relational_gap`）→ Step 2 C7 假设生成 → Step 3 一致性检查回流统一层栈 → Step 4 探索报告。
- C7 只在 Step 2 调用，与验证路径隔离；假设对象 `content_type=hypothesis`，含 `gap_ref`、`constraint_summary`、`hypothesis_type`，不进 default 视图（K45–K47）。
- 假设不进入论证图（`argument_graph_spec:§4.2`），不得作为 `assumption` 或 `evidence`；接受假设必须由人工审核后走标准编译 Path B 形成新 Turn，产物 `content_type=hypothesis_verified`（K45 / K60）。
- `gap_harvester` 可周期性触发，但不得改变门控向量、不新增 LLM 调用（仅 C7），也不新增入知通道。

### 4.10 Recompile Detector 的路由边界

文档变更时由 `detect_recompile_needs(old_manifest, new_doc)` 判断哪些层需要新 Turn：`anchor_regions_changed` → L1；`deontic_markers_changed` → L4；`structure_changed` → L0；未提及的层可跳过并在新 Turn 的 `release_manifest` 标注 `inherited_layers`。Recompile 永远产生新 Turn（新 `turn_id` + 新 `claimset_hash`），不就地修改历史 Turn（K21）。Recompile 检测为确定性规则，不调用 LLM。

## 不变式引用

| 编号 | 主题（主文档 §10 为权威定义） | 本规格落点 |
|---|---|---|
| K2 / K21 | 不改写历史 Turn、Recompile 产生新 Turn | §4.7、§4.10 |
| K4 | `capability_bitmap` 规则决定 | §3.4、§4.8 |
| K19 | 宽度守恒、被否候选留审计 | §4.7 |
| K22 / K23 / K24 | 异构视图、不确定性不可提升、视图禁 LLM | §3.4、§4.7、§4.8 |
| K26 | L1 门控下限 0.3 | §3.2、§4.2、§4.5、§4.6 |
| K28 / K29 | Agent 只读与留痕 | §4.7 C10 |
| K31–K33 | L3 确定性传递推理 | §4.8 |
| K36 / K50 | 唯一写路径、LLM 不直接写库、不越权设状态 | §3.4、§4.7 |
| K40 / K42 / K43 | 冲突不自动选边、状态机、缺失语义 | §3.4、§4.7、§4.8 |
| K45–K47 | Path F 入口与假设约束 | §4.7 C7、§4.9 |
| K48 / K49 | 白名单与禁用位置、调用审计与角色隔离 | §3.1、§3.4、§4.7、§4.8 |
| K51–K54 | thought_trace 隔离、循环终止、grounding、C11/C12 隔离 | §4.2、§4.7 C11/C12、§4.8 |
| K56 / K57 | 档位只算不写、闭包最小不动点 | §3.4、§4.8 |
| K61 | 会话约束不得降门控或削弱下限 | §4.6 |
| K65 | 深度只升不降、`base_gate` 仅确定性、`raise_request` 来源校验 | §3.2、§4.2、§4.3、§4.5、§4.6 |
| K66 | 模型自评仅审计、结构信号剪枝 | §4.6 |
| K67 | 对话新材料入口隔离（不改变门控、不新增通道） | §4.9 |
| **K69** | 世界知识来源域分层与显式登记 | §3.4、§4.1、§4.8 |
| **K70** | 世界引用必须显式且与文档引用分轨 | §3.4、§4.7 C8、§4.8 |
| **K71** | 外部前提绑定与档位封顶（世界分支只读注册表） | §3.4、§4.8 |
| **K72** | 世界—文档冲突显式登记、不自动选边 | §4.7 C6、§4.8 |
| **K73** | 世界知识注册表只增不改与可追溯 | §3.4、§4.8 |

## 版本与变更

| 版本 | 日期 | 变更 |
|---|---|---|
| v3.9.0 | 2026-12-16 | 初始版本：按主文档 v3.9 §2/§3.4 起草 Router 信号、A–G 模板与多信号 max 合并、L4 条件激活、`effective_gate` 公式、`depth_raise_request` 校验、C1–C12 详细条件与禁用清单、Path F 入口与 Recompile 路由边界。 |
| v3.10.0 | 2026-12-17 | 对齐主文档 v3.10 §3.4 / §7.9 / §10：C8 口径放宽为 `citations` 或 `world_citations` 且世界引用必须显式并分轨；LLM 边界补世界条目不可越权写入 / 不可填 `world_tier`；声明世界层不新增门控维度、Router 信号与 LLM 调用；禁用位置表增世界登记 / 世界引用 / `world_conflict` 裁决三行；K69–K73 不变式行。 |
| v3.15.0 | 2026-12-18 | 同步主文档 v3.15 与 structured_intake_spec 公共摄入契约；补充本规格负责的接口接缝，不扩张既有层栈、路径或证据资格。 |
| v3.15.1 | 2026-12-18 | 一行级修复 P1-14：§依赖 中 `K1–K73` 权威表声明更新为 `K1–K94`（补 K87–K94 草案）。 |
| v3.15.2 | 2026-12-18 | P0-01 段落级修复：§4.2 模板说明补“路由结果（`gate_vector` / `path_template`）到 MRI 参数的映射由 `query_runtime_spec:§4.11` 定义，路由不选择检索策略”。 |

