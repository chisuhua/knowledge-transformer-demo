# 查询运行时规格

状态：附属规格
核心架构：《knowledge_transformer_architecture_v3.md》
当前版本：v3.15.3

## 范围

本规格定义查询运行时的最小落地边界：查询路径分支（Simple Fact、D-like、C-like、Conflict E、Cross-document、Exploratory F、Argument Assessment、Thinking G、Session Context）、渐进式检索、`controller_step` 规则控制器的结构输入与确定性控制规则、终止条件与 K52 `stop_reason` 枚举、覆盖度 / 进展 / 陈旧重算口径、回答结构（含 `world_citations` 与文档引用分轨）与档位→措辞映射，以及“停机 / 档位 / 回答资格”三层分离。v3.10 起，C8 放宽为“`citations` 或 `world_citations`，且世界引用必须显式”，回答结构新增与 `citations` 并列分轨的 `world_citations`（K70 / K71）。v3.15.2 起，本规格新增 §4.11 定义查询分支与 MRI（多维检索索引层）的确定性衔接，不改变既有分支、门控或证据资格。

不包含：论证图的节点、边、`assess()` 闭包与档位计算细节（见 `argument_graph_spec`）、世界知识注册表 schema 与信任分级（见 `world_knowledge_spec`）、Router 信号与门控模板（见 `routing_controller_spec`）、会话级临时态与 `intake_inbox` 的数据结构及生命周期（见 `session_and_intake_spec`）、层内抽取算法（见主文档 §4）。世界知识层不是新 Path、不是新档位、不新增 LLM 调用。本规格不新增任何路径（Path A–G 之外不新增 Path）、不把停止条件改写成论证档位、不引入 EIG 或概率打分。本规格与主文档冲突时以主文档为准。

统一摄入接缝（v3.15）：代码/表格源事实仍走 citations，世界知识仍走 world_citations，两者不得冒名。引用须显示实际 doc_hash 与选用的 SourceBinding；缓存只说明文件缓存，不说明公式当前值。直接事实查询与派生答案均校验 required scope，unknown/insufficient 显式附缺口（`structured_intake_spec:§3.7`）。排序与停机不授予证据资格，不增加 Path；未实现或未编译插件能力不得作为已核验结构信号。

## 依赖

- 主文档 §0（设计原则、三条铁律、输入分层、K68 证据纪律）
- 主文档 §2（Router 信号、门控模板、`effective_gate`）
- 主文档 §3.4（C8 最终答案——v3.10 放宽为 `citations` 或 `world_citations` 且世界引用必须显式、C11/C12、禁用清单）
- 主文档 §5（视图与 `capability_bitmap`）
- 主文档 §6（Turn 生命周期）
- 主文档 §7（查询运行时：§7.1–§7.8；§7.9 世界知识层的查询期使用与 `world_citations`）
- 主文档 §9.7（调度信号成本口径）
- 主文档 §10（K1–K94 权威表，特别是 K28 / K29 / K38 / K40 / K43 / K44 / K45–K47 / K48–K54 / K55–K60 / K61–K68；K69–K73；K79–K82；K87–K94 草案）
- 关联规格：`argument_graph_spec`（`assess()`、`AssessResult`、`gaps`、档位与措辞）、`routing_controller_spec`（分支触发与门控）、`session_and_intake_spec`（查询期临时态与收件箱隔离）、`knowledge_store_spec`（current_view、派生标记与 `world/` 注册表存储）、`world_knowledge_spec`（世界知识注册表、`external_premise` 与 `world_citations` 口径）、`dag_retrieval_spec`（MRI 四维投影索引、`seed_localize` / `causal_closure` / `cross_index_join` / `query_with_mri`）

## 核心定义

### 3.1 查询路径分支

| 分支 | 用途 | 读取 | 是否新增 LLM 调用 |
|---|---|---|---|
| Simple Fact Query → Path A | 单点事实查询 | `current_view` 检索 → 锚点核验 → 回答 | 否（仅 C8 组织答案） |
| Structural Query → Path D-like | 结构 / 依赖查询 | `relations + claims + inferred_relations` → 组装图 → 回答 | 否（仅 C8） |
| Compliance Query → Path C-like | 义务 / 合规查询 | `norms + claims` → 检查义务 → 回答 | 否（仅 C8） |
| Conflict Query → Path E | 冲突 / 取代历史查询 | 冲突边 → 裁决历史 → 回答 | 否（仅 C8） |
| Cross-document Query | 跨文档查询 | 多 Turn `current_view` → 显式报告覆盖 | 否（仅 C8） |
| Exploratory Reasoning → Path F | 空白收割 → 假设生成 → 一致性检查 → 探索报告 | gap_manifest + 有界邻居 | 仅 C7 |
| Argument Assessment | 论证档位判定 | `assess(claim_id, view)` → `grade + gaps` | 否（纯规则闭包） |
| Thinking Mode → Path G | 复杂查询轮次循环 | C11 生成 → inner turn → 层栈 → C12 校验 → 规则终止 | 仅 C11 / C12 / C8 |
| Session Context | 指代消解与上下文延续 | `session_state` 只读（`origin=session`、`ephemeral=true`） | 否 |

`Path D-like` / `Path C-like` 是只读查询分支，不是文档编译路径 D / C，不因分支名带 Path 字母而获得编译语义；其门控由 `routing_controller_spec:§4.2` 的查询项模板给出，且不触发 Path G。所有查询分支共用同一 `current_view` 投影，不引入新的存储视图。

### 3.2 渐进式检索

```
规则匹配（L0 信号）
    │ 不足
    ▼
Agent 查询（只读，K28；LLM 驱动时按 C10 约束）
    │ 仍不足
    ▼
C8 LLM 生成答案（只能基于 citations 或 world_citations 断言，世界引用必须显式，不得引入库外事实）
```

任何阶段都不得跳过 `capability_bitmap` 检查；`capability_bitmap=false` 的维度不能被规则匹配或 Agent 查询“补齐”，只能按 K43 声明 `not_compiled`。渐进式检索用于控制成本，不得改变论证档位，不得把 Agent 返回证据直接写成 claim。MRI 启用时，检索候选的定位与闭包扩展按 §4.11 的确定性映射执行；MRI 未启用或不可用时按本节原路径检索。

### 3.3 停机、档位与回答资格分离

三者由不同规则产生，互不替代：

| 事项 | 唯一产生者 | 约束 |
|---|---|---|
| 调度判断（继续 / 停止 / 剪枝 / 路由） | `controller_step` 与 K52 硬规则 | 只读结构信号；不引入 EIG；不写 `claim.status` / `claim.confidence` / 档位（K56） |
| 论证档位 | `assess(claim_id, view)`（`argument_graph_spec:§4.5`） | 仅已编译论证图；经济 / 鲁棒条件不得把 `closed` 改成 `open`，不得把未编译伪装成 `assumed` / `open` |
| 回答资格与措辞 | 证据链、档位、缺口、冲突约束 + §7.2 回答约束 + 档位→措辞表 | 不足信息作为回答结果字段 `evidence_snapshot` / `gaps`，不新增档位或 `stop_reason` |

### 3.4 查询期临时态的只读引用

- `thought_trace`（`origin=thinking`、`ephemeral=true`）：查询期临时轨迹，不进 Knowledge Store、不进 default 视图、不得作为 citation（K51）。
- `session_state`（`origin=session`、`ephemeral=true`）：跨同一会话多次查询的临时上下文，不是 claim / evidence / 论证节点（K61）。
- `intake_inbox`：Knowledge Store 之外的 staging 区；`pending_compile` / `compiling` 不是知识（K67）。
- 失效闭包标记 `stale` / `affected_by_upstream_change` 是派生的只读提示，不是 `claim.status`，不写回档位（K42 / K56 / K64）。
- `world/` 注册表条目与 `world_usage_log/` 不是查询期临时态：它们是 Knowledge Store 内的持久只读注册表与审计日志；世界知识在回答中只能经 `world_citations` 显式引用，`world_ref` 按评估时点固定的 `registry_version` 解析（K70 / K71 / K73）。

## 详细规则

### 4.1 查询分支规则

| 分支 | 触发信号（规则） | 必含动作 | 禁止 / 边界 |
|---|---|---|---|
| Simple Fact（Path A） | `is_query` 且 `complexity_score < threshold_low` | 从 `current_view` 检索；核验 `anchor` 有效；按 citations 回答；若句子依赖世界知识则须同时落入 `world_citations` 并显式归属（K70） | 不得跳过 `capability_bitmap`；空结果必须给出 `absence_reason`（K43）；不得引入库外事实；世界知识不得伪装为文档 citation，也不得填补未编译维度（K43 / K70） |
| Structural（D-like） | `is_structural_query` 且非文档输入 | 读 `relations + claims + inferred_relations`；组装局部结构图；引用 `inferred` 时标 `inferred` 并附 premises 链（K31 / K55） | 不可把 `inferred_relations` 当直接证据；不得绕过推理步做 claim→claim 支持 |
| Compliance（C-like） | `is_compliance_query` 且非文档输入 | 读 `norms + claims`；逐条检查义务；道义类 claim 引用标注 norm 关联（K39） | `capability_bitmap.L4=false` 须声明规范维度未编译，不得回答“没有相关规定”；不得把 `must/should/obligation` 漏标 norm |
| Conflict（Path E） | `is_conflict_query` 或控制器路由 | 读冲突边（含 `world_conflict`）与裁决记录；展示历史与 `resolution_status`；裁决结果标注 `resolved_by`（K40） | `contradiction` / `world_conflict` 不得自动选边，不得由 model 裁决；`resolved_by` 禁止 `model`（K40 / K72）；未解冲突并列双方来源（文档 `citations` + 世界 `world_citations`） |
| Cross-document | 查询需要跨 Turn 聚合 | 检索多个 Turn 的 `current_view`；显式报告“本次回答基于 N 篇文档中的 M 篇已编译目标层” | 不得把未编译维度计入 M；跨文档冲突按 L5 规则处理（K8 / K41） |
| Exploratory（Path F） | `is_exploratory` 或 `gap_harvester` | Step 1 gap harvest → Step 2 C7 假设生成 → Step 3 一致性检查回流 → Step 4 探索报告 | 假设 `content_type=hypothesis`，不进 default 视图（K45）；必填 `gap_ref` / `constraint_summary`（K46）；不得直写库；C7 与验证路径隔离 |
| Argument Assessment | `is_argument_query` 命中 | `assess(claim_id, view)` → 返回 `grade + gaps + trace`；回答附档位与缺口（K59）；`assess()` 内含世界知识分支 `world_check()`，含 `external_premise` 的支持路径不得判 `closed`（K71） | 仅面向已编译论证图；`L3=false` 返回 `availability=not_compiled`、`grade=None`、`gaps` 含 `not_compiled`，不是第七档也不是 `open`（K60）；不得调用 LLM；世界分支只读注册表、不写回 |
| Thinking（Path G） | `is_query` 且 `needs_thinking` | 每轮 Gate `[1.0, 0.3, 0.5, 0.8, 0.3, 0.6, 0.3]`；C11 生成 → 临时 inner turn → 统一层栈 → C12 校验 → `controller_step` | 轮数默认 3、硬上限 5（K52）；未收敛 / 预算耗尽返回当前最佳答案并附 `stop_reason` 与未解决空白；不得无限循环；`speculative` 不得进入最终答案 citation（K53） |
| Session Context | 存在同一会话的 `session_state` | 读 `resolved_references` / `provisional_items` 做指代消解与上下文延续 | 不作为 citation；复用时必须展开 `derived_from` 中的原 claim citations 并说明临时性（K61 / K62）；不得降低门控下限（K26 / K65）或跳过能力位图检查 |

### 4.2 Wikilink 式有界上下文扩展

检索到一条 claim 后，沿 L3 关系边与 L5 `supersedes` 边展开有界邻居（默认 1–2 跳，跳数与预算由版本化配置给定），用于补足回答上下文。扩展结果：

- 只读取 `current_view` 中有效边，沿 `supersedes` 只向旧 claim 追溯历史，不得把被取代 claim 作为现结论引用（K10 / K42）。
- 命中 `stale` / `affected_by_upstream_change` 的节点只作为上下文提示，引用其结论前必须重跑 `assess()`（§4.6）。
- 扩展不改变冲突边状态，不写回图谱，不产生新节点。

### 4.3 结构输入（`controller_step` 可读取的全部输入）

| 结构输入 | 来源 | 可读条件与边界 | 用途 |
|---|---|---|---|
| `grade` / `gaps` / `gaps_count` | `assess(claim_id, current_view)`（`argument_graph_spec:§4.5`） | 仅当目标 claim 在视图中且 `capability_bitmap.L3=true` 且图存在；否则只能记 `unassessed / not_compiled` | 判断分支是否仍有支持、是否需要继续检索 |
| `gap_types` | 同上 | 同 `assess()` 边界；含 `missing_support` / `not_compiled` / `rebuttal_unresolved` / `question_unresolved` / `assumption_unverified` / `circular_support`，以及世界分支缺口 `world_unregistered` / `world_entry_expired` / `world_entry_retracted` / `world_entry_superseded` / `world_entry_unreviewed` / `external_premise_cap` / `world_conflict_unresolved`（K71 / K72） | 决定剪枝、转 Path F 或声明未编译；世界分支缺口按 K43 声明，不得以模型记忆补全 |
| `conflict_count` | `current_view` 中候选 claim / 前提的未消解冲突计数（L5） | 由规则计数，不调 LLM | 未消解冲突时不得继续循环 |
| `coverage` / `coverage_delta` / `added_citations` | 本轮思考步检索与筛选结果 | 规则统计 | 无进展判定（K52） |
| `capability_bitmap` | Turn 元数据 | 规则读取（K4） | 区分“未编译”与“无支持”（K43） |
| `stale` / `affected_by_upstream_change` | 主文档 §7.8 失效闭包派生标记 | 只读派生标记 | 引用的 claim 陈旧时先重跑 `assess()`，不得沿用旧结论（K63） |
| `validation_result` | C12 单步校验（K54） | `supported / unsupported / conflict / off_track` | 单步准入，不是全局剪枝投票 |

不在此表的量不得进入控制器：模型自评（`confidence` / `importance` / `self_score` / 分支排序建议）、C12 全局意见、自然语言“这条不重要 / 不必再查”、`session_state.unverified_assertions`、`thought_trace` 内容、Path F 假设、模型自行生成的世界引用或 `world_tier` / `source_domain` 自评（只能来自注册表读取，K69 / K70）。

### 4.4 确定性控制规则

1. **未解冲突优先：** `round_result.conflict_unresolved`（或 `conflict_count > 0` / `grade=conflicted`）→ 以 `unresolved_conflict` 终止，或由规则路由转 Path E；不得继续循环试图绕过冲突。
2. **未编译不等于无支持：** `arg is None` 或 `arg.availability == "not_compiled"` → 记 `unassessed / not_compiled`，不伪造 `open` 档位，不因“未评估”剪枝，按 K43 声明 `not_compiled`，可转 Path F 或说明该维度未编译。
3. **无进展即停：** `no_progress(round_result)`（本轮无新 citation 且 `coverage_delta=0`）→ 以 `no_progress` 终止。
4. **支持充分即收敛：** `coverage_ok`（C12 supported 步骤存在且 `arg.grade ∈ {supported, closed}`）且 `econ` 且 `robust` → 以 `coverage_met` 终止，进入 `thought_summary` 与 C8 最终回答。
5. **证据足够但调度约束未满足：** `coverage_ok` 但 `econ` 或 `robust` 不成立 → 仍以 `coverage_met` 停止并按真实档位输出 `evidence_snapshot` / `gaps`；调度约束不降级档位、不阻止回答。
6. **无支持且无缺口进展：** `arg.grade ∈ {open, conflicted, retracted}` 且 `gap_count_delta == 0` → 剪枝分支（`structural_no_support`）；不得寄望模型下一轮自我修正。
7. **条件档位条件化继续：** `assumed` → 仅当存在可通过新 citation 解决的缺口（如 `question_unresolved` / `assumption_unverified`）时继续，否则按条件性结论停止。
8. **未达标：** 由 K52 硬上限或 `no_progress` 决定停止；不新增 `stop_reason`。

```python
def controller_step(round_result, target_id, view) -> Decision:
    # 全部输入为结构信号；模型自评 / 置信度自报 / 自然语言不在参数内
    # 每个分支先遵守 K52 硬上限（max_rounds / budget_exhausted）
    if round_result.conflict_unresolved:
        return Decision.stop("unresolved_conflict", route="Path E")
    arg = assess_safe(target_id, view)  # 图未编译或目标不在图 → AssessResult(availability=not_compiled, grade=None)
    if arg is None or arg.availability == "not_compiled":
        return Decision.continue_or_declare("not_compiled")  # 不伪造档位，不伪装 open
    if no_progress(round_result):
        return Decision.stop("no_progress")
    # 调度不重写档位；arg.grade 来自 assess()，控制器只读取
    econ = economic_condition_met(round_result, budget=view.budget)        # coverage_delta + citations / cost
    robust = robust_condition_met(arg, view)                                # conflict_count==0 且无 stale 依赖
    coverage_ok = c12_supported_steps(round_result) and arg.grade in {"supported", "closed"}
    if coverage_ok and econ and robust:
        return Decision.stop("coverage_met")                                # 达标即收敛
    if coverage_ok and (not econ or not robust):
        # 证据已足够回答，按真实档位停止；调度约束不降级档位
        return Decision.stop("coverage_met",
                             payload={"evidence_snapshot": arg.snapshot(),
                                      "gaps": arg.gaps})
    if arg.grade in {"open", "conflicted", "retracted"} and gap_count_delta == 0:
        return Decision.prune("structural_no_support")
    # 未达标时由 K52 硬上限或 no_progress 决定停止；不新增 stop_reason
    return Decision.continue_round(limits=K52)
```

控制器输出（`stop` / `prune` / `route`）只写入 `thought_trace` 控制日志与审计，不写回 `claim.status`、`claim.confidence` 或论证档位（K56）。C11 的 `confidence` / `importance` / `self_score` / 分支排序建议仅写入审计字段（`audit_only=true`）；C12 的四种结论是单步准入，不是全局投票。

### 4.5 终止条件与 `stop_reason`

`stop_reason` 仅允许 K52 枚举：`coverage_met` / `max_rounds` / `budget_exhausted` / `no_progress` / `unresolved_conflict`。

| 条件 | 判定口径 | 终止值 |
|---|---|---|
| 轮数上限 | `max_rounds` 默认 3，硬上限 5（版本化配置不得突破硬上限） | `max_rounds` |
| 预算耗尽 | 本轮累计成本触达 `view.budget` | `budget_exhausted` |
| 无进展 | 本轮无新 citation 且 `coverage_delta == 0` | `no_progress` |
| 覆盖达标 | C12 supported 步骤存在，`grade ∈ {supported, closed}`，`coverage` 达标，且存在至少一条 grounded citation 落到最终答案 | `coverage_met` |
| 冲突未解 | 存在未消解冲突（`conflict_unresolved` / `conflict_count > 0`） | `unresolved_conflict`（可路由 Path E） |
| 挂钟超时 | 查询开始至当前时刻超过版本化配置的 `wall_clock_timeout`（默认由 `view.budget` 派生，不得由 LLM 或运行时模型改写） | `wall_clock_timeout`（强制终止，无论轮数 / 预算 / 覆盖度状态）（P1-23） |

约束：

- 不新增 `undecidable_robust` / `undecidable_economic` 等理由；调度约束不影响终止值的合法集合。
- 预算耗尽可以停止计算，但不能因此证明结论，也不把 `closed` 改成 `open`。
- 已有证据足够回答时，不要求“继续计算一定毫无收益”才准许回答。
- 硬规则不可被结构信号剪枝绕过：剪枝只能更早收敛，不能延长 `max_rounds` / 预算上限。
- 终止后 `thought_summary` 只汇总 `supported` 步骤；未填补空白按 K43 声明 `absence_reason`，或转 Path F 生成假设（K45–K47）。

### 4.6 覆盖度、进展、陈旧重算与调度成本

- **覆盖度与进展：** 由规则统计本轮 `added_citations` 与 `coverage_delta` 得出；阈值来自版本化配置，不得由模型自评或自然语言覆盖。`coverage_ok` 只在该轮存在至少一条 C12 `supported` 思考步且 `assess()` 档位为 `supported` / `closed` 时成立。
- **陈旧结论先重算：** grounded citation 带 `stale` / `affected_by_upstream_change` → 先重跑 `assess()` 再决定继续 / 剪枝，不得直接复用旧档位；引用的前提被取代 / 撤回 / 过期时，回答必须说明 `premise_superseded_removed` / `evidence_expired` 等缺口（K58 / K63 / K64）。
- **调度信号成本原则：** 每次调度判断（停止、剪枝、路由、重算）必须是比它省下或避免的计算更便宜的确定性步骤；不得为决定调度引入新的 LLM 调用、新增一次 `assess()` 全图重算、或对未编译图做近似档位推断。调度可复用与 `view_version` / 评估时点匹配的已有 `assess()` 结果；**必要**的 `assess()` 重算属于查询评估阶段，计入预算，不被成本原则禁止；重算未完成时不得沿用失效档位，也不因缓存暂缺而判论点无支持。所有调度代理量（`coverage_delta`、`gaps_count`、`stale`、`conflict_count`、`capability_bitmap`）从已有结构字段直接读取。
- **`assess()` 边界不变：** 控制器只对已编译论证图调用 `assess()`，不得要求其评估 `thought_trace`（K51）、`session_state`（K61）或 Path F 假设（K45）；它们不是论证节点（K60）。

### 4.7 回答结构与约束

所有查询回答必须满足主文档 §7.2，落在以下结构字段：

```jsonc
{
  "answer_text": "……",
  "citations": [
    { "claim_id": "claim_turn003_042", "anchor": { "doc_id": "…", "section": "…", "span": [0, 0], "quote": "…" } }
  ],
  "world_citations": [
    { "entry_id": "world_units_kw_to_mw", "world_ref": "world:world_units_kw_to_mw@1", "world_tier": "W1 | W2 | W3", "source_domain": "deterministic_tool | public_standard | authoritative_reference | common_knowledge | expert_curated", "source_ref": { "…": "…" }, "as_of": "2026-01-01" }
  ],
  "evidence_snapshot": {
    "grade": "closed | supported | assumed | open | conflicted | retracted | null",
    "availability": "compiled | not_compiled",
    "gaps": [{ "type": "…", "target": "…", "reason": "…" }],
    "conflict_count": 0
  },
  "absence_reason": "not_compiled | not_in_source | asserted_absent | null",
  "cross_doc_coverage": { "documents_total": 0, "documents_compiled": 0 },
  "stop_reason": "coverage_met | max_rounds | budget_exhausted | no_progress | unresolved_conflict | null",
  "resolved_by": null
}
```

规则：

- `capability_bitmap = false` → 回答“未编译该维度”，不得回答“没有相关规定”；空结果必须给出非空 `absence_reason`（K43）。
- 每条断言附带 `claim_id + anchor` citations；若断言使用世界知识，须另带 `world_citations` 并在措辞中显式归属；既无 citation 又无 world_citation 的内容不得成句（C8 v3.10、K53 / K68 / K70）。
- `citations` 与 `world_citations` 并列分轨、不得互相冒名：世界知识条目不得出现在 `citations` 中，文档 claim 不得出现在 `world_citations` 中；只依赖世界知识的句子不得说“根据文档 / 文档规定”（K70）。
- 仅依赖世界知识的断言须按 `world_tier` 措辞：W1/W2 按 `supported` 措辞列出弱环节，W3 按 `assumed` 措辞作条件式 / 一般性陈述；同时依赖文档证据与外部前提的句子在两处分别列出并按档位封顶（W1/W2 → `supported`、W3 → `assumed`，不得 `closed`）决定措辞（K70 / K71）。
- `world_citations` 每项须通过校验：pinned 版本存在、`status=active`、未过期、`review_record` 非空；否则不得引用，按 K43 声明缺口或转 Path F / 审核补全；`world_tier` / `source_domain` 原样取自注册表条目，不得由 C8 重写或升级（K69 / K71）。
- 引用 `inferred` / `reasoning_step` 时标 `inferred` 并附 premises 链与结论路径（K31 / K55）；不得把推理步当直接证据引用。
- 道义类 claim 引用标注 norm 关联（K39）；`unresolved_time` 的 claim 不进 default 视图（K38）。
- 冲突裁决结果标注 `resolved_by` 且禁止 `model`（K40）；`conflict_unresolved` 并列双方来源，不自动选边（K40 / K59）。
- Path F 假设 `content_type=hypothesis` 不进 default 视图（K45），必须标注 `gap_ref` / `constraint_summary`（K46）；`consistency_checked=true` 或 `consistency_conflict` 进 `hypothesis_review`（K47）。
- `thought_trace` 不得作为 citation（K51）；`speculative` 思考步不得直接成句、不得进入最终答案 citation（K53）；C11 与 C12 角色 / 底座隔离，`unsupported` / `conflict` / `off_track` 步骤不得进入下一轮或最终答案证据（K54）。
- 会话临时态不是证据，不得作为 citation（K61）；复用时展开原 claim citations 与档位 `gaps` 并说明临时性；对话断言不得抽为 `verbatim` claim（K62）。
- 引用被取代 / 撤回前提影响的结论前重新 `assess()` 并说明缺口（K58 / K63 / K64）；会话状态不得降低门控下限或跳过能力位图检查（K26 / K65 / K66）。

### 4.8 论证评估分支的回答映射

论证评估分支直接读取 `argument_graph_spec:§4.7` 的档位→措辞表，回答必须附 `grade` 与 `gaps`（K59）：

- `closed`：附 premises / evidence citations，注明“在当前已编译图谱内论证闭合，不等于为真”；不得说“已证明为真 / 绝对正确”。
- `supported`：陈述支持并列出 `gaps` 中弱环节；不得隐去弱环节。
- `assumed`：带条件陈述；不得当作无条件结论。
- `open`：声明“当前图谱缺少支持”并列 `gaps`；不得说“无法推出 / 不成立”。
- `conflicted`：并列双方论证与来源，声明未解决冲突；不得选边或给“更可信”判断。
- `retracted`：说明已撤回 / 被取代并附 supersession 链。
- `availability=not_compiled`（`L3=false` 或目标不在图）：返回 `not_compiled` 缺口并按 K43 声明“该维度未编译”，`grade=null`；不得伪装 `open`，不得当作“无法推出”（K60）。
- `L5=false`：`gaps` 显式声明反驳 / 冲突维度 `not_compiled`，档位封顶 `supported`，不得判 `closed`。
- 论证档位是查询期派生结果（`derived_only=true`），不写回或改写 `claim.status`（K56）。
- v3.10 世界知识补充：支持路径含 `external_premise` 时不得判 `closed`（W1/W2 封顶 `supported`、W3 封顶 `assumed`，并记 `external_premise_cap` 缺口）；外部前提失效 / 未登记 / 过期 / 撤回 / 未审核使所在路径（含整条 AND 路径）失效并记对应 `world_*` 缺口；未消解 `world_conflict` 与未消解反驳统一聚合，攻击档位 ≥ 基支持档位 → `conflicted`，否则降一级并记 `world_conflict_unresolved`，回答须并列 `citations` 与 `world_citations` 双方来源（K71 / K72；详见 `world_knowledge_spec:§4.4–§4.6`）。

### 4.9 路径边界

- 不新增 Path A–G 之外的路径；`is_argument_query` 复用论证评估分支且不新增门控模板；会话上下文复用查询路径但只提供指代消解与上下文延续。
- 停止、剪枝、路由只写入 `thought_trace` 控制日志与审计，不改变论证图、`claim.status`、`claim.confidence` 或发布视图（K56 / K60）。
- `assess()` 仅面向已编译论证图；`capability_bitmap=false` 维度不得被查询期补齐。
- 查询期临时态（`thought_trace`、`session_state`）不进入任何发布视图、`citations` 或论证图；`intake_inbox` 未 `compiled` 的条目不得使旧节点失效或生成 `rebuttal` / `attacks` / `supersedes` 边（K67）。
- 世界知识只能在回答中经 `world_citations` 显式出现，不进入 `citations`、不作为 `evidence`、不填补未编译维度、不得改写文档 claim 或世界条目（K69–K72）。

### 4.10 思考模式数据结构（`thought_trace` JSONC schema）

```jsonc
{
  "thinking_id": "think_20261215_001",
  "query_turn_id": "turn_20261215_010",
  "origin": "thinking",
  "ephemeral": true,
  "trigger": "needs_thinking",
  "signal_snapshot": {
    "complexity_score": 0.82,
    "multi_hop": true,
    "conflict_unresolved": false,
    "retrieval_coverage": 0.41,
    "long_chain_warning": false
  },
  "gate_vector": [1.0, 0.3, 0.5, 0.8, 0.3, 0.6, 0.3],
  "limits": { "max_rounds": 3, "hard_cap_rounds": 5, "budget": "..." },
  "rounds": [
    {
      "round": 1,
      "turn_inner_id": "turn_inner_001",
      "thought_steps": [
        {
          "step_id": "step_001",
          "step_type": "decompose | chain | hypothesize | verify",
          "assertion": "……",
          "based_on": ["claim_turn003_042", "claim_turn005_018"],
          "grounding": "grounded",
          "next_subquestion": "……",
          "validation_result": "supported",
          "validator_note": null
        }
      ],
      "added_citations": 2,
      "coverage_delta": 0.18,
      "stop_reason": null
    }
  ],
  "stop_reason": "coverage_met",
  "thought_summary": "仅汇总 supported 步骤的结构化摘要（不进入正式知识）",
  "final_answer": {
    "via": "C8",
    "citations": ["claim_turn003_042", "claim_turn005_018"],
    "unresolved_gaps": []
  },
  "audit_only": true,
  "created_at": "2026-12-15T15:00:00Z"
}
```

字段约束：

- `origin=thinking`、`ephemeral=true`：查询期临时，不写入 Knowledge Store（K51）。
- `gate_vector` 固定为 `[1.0, 0.3, 0.5, 0.8, 0.3, 0.6, 0.3]`（Path G 内循环）。
- `limits.max_rounds` 默认 3，`hard_cap_rounds` 硬上限 5，版本化配置不得突破（K52）。
- `thought_steps[].grounding` 取值 `grounded | speculative`；`grounded` 必须有有效 `based_on`（K53）。
- `thought_steps[].validation_result` 取值 `supported | unsupported | conflict | off_track`（C12 校验，K54）；仅 `supported` 的步骤可进入下一轮与最终答案证据。
- `final_answer.citations` 只能含 `grounded` 步骤的 `based_on` 引用，不得含 `speculative` 或 `thought_trace` 自身（K53）。
- `stop_reason` 仅允许 K52 枚举：`coverage_met / max_rounds / budget_exhausted / no_progress / unresolved_conflict`。

### 4.11 检索策略与 MRI 衔接

MRI（多维检索索引层，`dag_retrieval_spec`）是可选的物理检索加速层：`seed_localize → causal_closure → cross_index_join → assess(subgraph=…)`。本节定义何时调用 MRI、路由结果如何映射为 MRI 参数、检索结果如何流入 `controller_step`；MRI 内部算法以 `dag_retrieval_spec` 为准，本节不重定义。

**调用时机与生命周期**

- MRI 只在查询分支的“检索”步骤被调用：§3.2 渐进式检索的规则匹配 / Agent 检索，以及 §4.2 有界上下文扩展的候选定位。文档编译（新文档 Turn，Path B / C / D 文档项）不调用 MRI；索引维护（全量构建、增量挂载、剪枝、衰减）由 `dag_retrieval_spec:§4.1` 在编译提交后执行，不属于查询期。
- `query_with_mri(query, layered_view)` 的 `layered_view` 为当前查询固定的 `(base_view_version, overlay_view_version, user_id, query_context)`；输出为 `assess()` 的 `AssessResult`（`grade / gaps / trace`）加 `retrieval_metadata{seed_count, closure_size, retrieval_path, truncated, index_hits}`。
- `retrieval_path` 取值 `mri | mri_seed_only | full_view`，只记录在 `thought_trace` 控制日志；它不是 `controller_step` 的模型可读信号，模型不得改写或据此声明“无结果”。
- `target_claim_id` 由 §4.1 分支判定（Argument Assessment 分支为被评估 claim；其他分支为规则匹配的候选或显式 `query.target_claim_id`），不来自模型自评。

**路由到 MRI 参数映射（确定性）**

Router 只输出 `routing{intent, complexity_score, gate_vector, path_template}`，不选择检索策略；映射由版本化配置 `mri_policy[path_template][branch]` 完成，不使用 LLM，不进入门控计算：

| `path_template` / 查询分支 | MRI 策略 | `max_seeds` | `max_depth` | `max_nodes` | 启用索引维度 |
|---|---|---|---|---|---|
| Path A / Simple Fact | 默认 `off`（跳过 MRI：直接 `current_view` 精确检索 + 锚点回放）；配置显式开启时退化为 `mri_seed_only` | 10 | 0 | 20 | semantic（keyword / 精确键）；不启用 causal、gap |
| Path E / Conflict | `on` | 20 | 2 | 80 | semantic + causal（攻击 / 取代 / 世界冲突边）+ gap |
| Path F / Exploratory | `on`（gap 优先） | 30 | 3 | 150 | semantic + causal + gap |
| Path G / Thinking | `on`（每轮重算） | 20 | 3 | 120 | 四维，按当前轮 `effective_gate` 裁剪 |
| D-like / Structural | `on` | 20 | 4 | 200 | semantic + temporal + causal |
| C-like / Compliance | `on` | 20 | 3 | 120 | semantic + causal + gap |
| Cross-document | `on`（逐 Turn 检索） | 20 / Turn | 3 | 200 | semantic + temporal + causal |
| Argument Assessment | `on`（目标 claim 直接作为种子） | 10 | 5 | 200 | causal + gap（保留 `assess()` 所需前提链） |

- 上表为默认值；调整只经版本化配置并按主文档 §9.5 流程校准。单次请求实际使用的预算与维度掩码须记录在 `retrieval_metadata`；多模板命中按 `routing_controller_spec:§4.3` 合并后，以 §4.1 判定的查询 `branch` 为主键，预算逐项取模板集合中的最大值，模板选择与预算均不得由模型决定。
- 维度裁剪（确定性）：`semantic` 仅在 `capability_bitmap.L1=true` 时可用，否则 MRI 不可用并退化 `full_view`；`causal` 的边类型按有效门控裁剪——L3=0 时跳过 `premise / concludes / depends_on / supports`，L5=0 时跳过 `attacks / supersedes / world_conflict`；L3 与 L5 皆为 0 时跳过 `causal_closure`（`retrieval_path=mri_seed_only`）；`temporal` 仅在 L5>0 或查询带时间约束时启用。裁剪只限制检索范围，不改变 `capability_bitmap` 或门控。

**检索结果流入 `controller_step`**

- 由检索子图计算的 `grade / gaps / gaps_count / gap_types / conflict_count` 进入 §4.3 结构输入表，口径不变；`coverage / coverage_delta / added_citations` 以本轮 `cross_index_join` 返回的子图为统计域，并在控制日志记 `retrieval_path` 与 `truncated`。
- 子图只是 `assess()` 的候选输入；`assess()` 在子图上与在全图上逻辑一致（`argument_graph_spec:§4.5`）。闭包触顶（`max_nodes` / `max_depth`）时记 `retrieval_metadata.truncated=true`，不得把未进入子图的 claim 当作不存在；覆盖度不足时按 §4.4 确定性规则重试 `full_view` 检索，成本计入 §4.6 调度信号成本口径。
- 降级与失效：MRI 未启用、索引水位与 `view_version` 不一致、索引损坏或 L1 未编译时退化 `full_view` 检索（`retrieval_path=full_view`）；退化不改变分支、档位或终止条件，只影响检索成本与 `coverage` 统计域。索引随 `base_view_version` / `overlay_view_version` 推进而失效（`dag_retrieval_spec:§4.4`），不得使用旧版本索引命中。
- 边界：MRI 不新增 Path、不新增 LLM 调用（仍 C1–C12），不改 `claim.status` / `confidence` / 论证档位 / 证据资格（K56 / K80）；衰减只影响种子排序（K82），剪枝只影响因果索引骨架（K81）；索引可从存储重建（K79），检索结果不写回图谱。

### 4.12 view.budget 资源计量口径（P1-24）

`view.budget` 是查询运行时的资源预算，用于 `budget_exhausted` 停机条件与 `wall_clock_timeout` 派生。计量口径由版本化配置决定，不得由 LLM 或运行时模型改写：

- **默认加权公式：** `budget_used = w_token × llm_tokens + w_api × api_call_count + w_time × wall_clock_seconds`，权重 `w_token / w_api / w_time` 来自版本化配置，可按校准结果调整。
- **计量单位：** `llm_tokens` 为 LLM 调用的输入 + 输出 token 总数（含失败、重试与拒答）；`api_call_count` 为所有外部 API 调用次数（含 MRI `query_with_mri`、Agent 查询、世界注册表读取）；`wall_clock_seconds` 为查询开始至当前的挂钟秒数。
- **报告规则：** 每次 `controller_step` 记录 `budget_used` 与 `budget_remaining`；`budget_exhausted` 停止计算但不降级档位、不阻止回答（§4.5 约束第 5 条）。
- **`wall_clock_timeout` 派生：** 默认 `wall_clock_timeout = view.budget / w_time`（若 `w_time > 0`），否则由独立版本化配置给出；不得为 0 或无穷大。
- **边界：** budget 只影响调度与停机，不影响 `assess()` 档位、claim 状态或证据资格（K56）；budget 耗尽不等于"结论不可信"，只表示"本次查询不再消耗更多资源"。

## 不变式引用

| 编号 | 主题（主文档 §10 为权威定义） | 本规格落点 |
|---|---|---|
| K26 | L1 门控下限 0.3 | §4.1 Session Context、§4.7 |
| K28 / K29 | Agent 只读、查询留痕 | §3.2、§4.2 |
| K31 / K55 | 推理步独立成节点、引用附 premises 链 | §4.1 Structural、§4.7 |
| K38 | 相对时间未消歧不进 default 视图 | §4.7 |
| K40 | 冲突不自动选边、`resolved_by` 禁止 model | §4.1 Conflict、§4.7 |
| K43 | `absence_reason` 非空、未编译声明 | §3.2、§4.1、§4.5、§4.7、§4.8 |
| K45–K47 | Path F 假设分层、必填字段、一致性回流 | §4.1 Exploratory、§4.7 |
| K48 | LLM 白名单与禁用位置 | §3.1、§4.3、§4.6 |
| K51 | `thought_trace` 临时隔离 | §3.4、§4.7、§4.9 |
| K52 | 思考循环必终止、`stop_reason` 枚举、硬上限 | §4.3、§4.4、§4.5 |
| K53 | 思考步 grounding 与答案接地 | §4.1 Thinking、§4.7 |
| K54 | C11 / C12 角色隔离与单步准入 | §4.3、§4.4、§4.7 |
| K56 | 档位只算不写 | §3.3、§4.4、§4.8、§4.9 |
| K58 | 聚合与反驳语义（前提失效缺口） | §4.6、§4.7 |
| K59 | 缺口清单必填与档位措辞 | §4.1 Argument Assessment、§4.8 |
| K60 | 论证图派生边界、`not_compiled` | §4.1、§4.6、§4.8、§4.9 |
| K61 / K62 | 会话临时态隔离、会话→知识两通道 | §3.4、§4.1 Session Context、§4.7 |
| K63 / K64 | 失效闭包覆盖论证图边、只标不改 | §4.2、§4.6、§4.7 |
| K65 / K66 | 深度只升不降、结构信号剪枝与硬规则 | §4.1 Session Context、§4.4、§4.5、§4.6、§4.7 |
| K67 | 对话新材料入口隔离 | §3.4、§4.9 |
| K68 | 回答级证据纪律 | §3.3、§4.7 |
| **K69** | 世界知识来源域分层与显式登记 | §4.3、§4.7 |
| **K70** | 世界引用必须显式且与文档引用分轨 | §3.2、§3.4、§4.1、§4.7、§4.9 |
| **K71** | 外部前提绑定与档位封顶 | §4.1、§4.3、§4.7、§4.8 |
| **K72** | 世界—文档冲突显式登记、不自动选边 | §4.1、§4.3、§4.8 |
| **K73** | 世界知识注册表只增不改与可追溯 | §3.4、§4.7 |
| K79 | 索引可从存储完全重建 | §4.11（索引不可用时退化 `full_view` 检索，不依赖索引） |
| K80 | 检索不改变知识语义 | §4.11（MRI 只决定检索子图与预算，不改 claim / 档位 / 证据资格） |
| K81 | 骨架剪枝保持因果可达性 | §4.11（维度裁剪与闭包预算不改变可达性前提） |
| K82 | 衰减不改证据与档位 | §4.11（衰减只影响种子排序） |

## 版本与变更

| 版本 | 日期 | 变更 |
|---|---|---|
| v3.9.0 | 2026-12-16 | 初始版本：按主文档 v3.9 §7 起草查询分支、渐进式检索、`controller_step` 结构输入与确定性规则、K52 终止枚举、覆盖度 / 陈旧重算 / 调度成本口径、回答结构与档位措辞映射。 |
| v3.10.0 | 2026-12-17 | 对齐主文档 v3.10 §3.4 / §7.9 / §10：C8 放宽为 `citations` 或 `world_citations` 且世界引用必须显式；回答结构新增 `world_citations` 并与 `citations` 分轨；世界引用校验与措辞规则；结构输入增加世界分支缺口类型；论证评估补充 `external_premise` 封顶与 `world_conflict`；路径边界与 K69–K73 不变式行。 |
| v3.15.0 | 2026-12-18 | 同步主文档 v3.15 与 structured_intake_spec 公共摄入契约；补充本规格负责的接口接缝，不扩张既有层栈、路径或证据资格。 |
| v3.15.1 | 2026-12-18 | 一行级修复 P1-14：§依赖 中 `K1–K73` 权威表声明更新为 `K1–K94`（补 K87–K94 草案）。 |
| v3.15.2 | 2026-12-18 | P0-01 段落级修复：新增 §4.11 检索策略与 MRI 衔接（调用时机、`path_template` / 分支到 MRI 预算与维度裁剪的确定性映射、Path A 默认跳过 MRI、`retrieval_metadata` 流入 `controller_step`、退化策略）；§3.2 增加衔接指引；依赖补 `dag_retrieval_spec` 与 K79–K82；不变式引用表补 K79–K82。 |
| v3.15.3 | 2026-12-18 | 段落级修复 P1-23/24：§4.5 补 `wall_clock_timeout` 停机条件（挂钟超时强制终止）；新增 §4.12 `view.budget` 资源计量口径定义（加权公式、计量单位、报告规则、`wall_clock_timeout` 派生）。 |

