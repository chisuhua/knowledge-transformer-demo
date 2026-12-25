# 世界知识规格

状态：附属规格
核心架构：《knowledge_transformer_architecture_v3.md》
当前版本：v3.15.0

## 范围

本规格定义世界知识层（World Knowledge Layer，W 层）的最小完整语义：世界知识注册表条目 schema、三层信任分级（W1–W3）与五类来源域、登记 / 修订 / 撤回治理、查询期显式世界引用 `world_citations` 与文档引用分轨、论证图 `external_premise` 外部前提节点与档位封顶、世界知识与文档冲突登记，以及失效与撤回的传播口径。

明确边界：世界知识层不是 L0–L6 之外的第八层，不增加门控维度、不改变统一层栈与 Path A–G，不新增 LLM 调用白名单（仍为 C1–C12），不授予 `evidence` 资格（世界知识条目永远不能成为 `evidence` 节点，也不进入 `supports` 边），不写回 `claim.status` 或论证档位。世界知识条目与文档 claim 是两类记录：条目存于 `world/` 注册表并按 `registry_version` 追加修订；文档 claim 仍由 L1 抽取、锚定、按 Turn 追加（铁律 2 不变——关于"文档说了什么"的唯一忠实来源仍是源文档）。本规格不定义查询控制器的调度策略（见 `query_runtime_spec`）、不定义论证图聚合与缺口细节（见 `argument_graph_spec`）、不定义会话与收件箱（见 `session_and_intake_spec`）。与主文档冲突时以主文档为准。

统一摄入接缝（v3.15）：代码、表格、公式原文属于被编译文档，不因工具解析自动归为 W1 或进入 world/。源内复算是 computed reasoning，不是 observed evidence，也不自动登记世界条目；需使用登记的单位/领域规则时显式 world_ref、world_citations 与 K71 档位封顶（`structured_intake_spec:§3.6`、`structured_intake_spec:§5.4–5.5`）。现有人工/规则注册表写路径不变。

## 依赖

- 主文档 §0（三条铁律、术语、§0.5 输入定位与 claim 分层——世界知识分层为其中新增一行）
- 主文档 §3.4（C8 答案生成、"citations 或 world_citations 且世界引用必须显式"、统一约束、禁用清单）
- 主文档 §7.2（回答约束）、§7.6（论证图与 `assess()`）、§7.8（失效闭包）
- 主文档 §10（K69–K73 的权威定义；并引用 K40 / K42 / K48 / K50 / K56 / K58 / K59 / K63 / K64 / K68）
- 关联规格：`argument_graph_spec`（节点、缺口、档位封顶与 `assess()` 分支）、`query_runtime_spec`（回答结构 `world_citations` 字段）、`knowledge_store_spec`（存储目录 `world/` 与 `registry_version`）、`routing_controller_spec`（C8 约束）、`evaluation_spec`（世界引用校准）

## 核心定义

### 3.1 世界知识层的对象与边界

W 层是 Knowledge Store 内的**只读注册表** `world/{entry_id}.json`：存放不来自被编译文档、但为理解文档或组织答案所必需、且经审核登记的世界知识（例如单位换算、公开标准条文、确定性工具复算结果、常识性定义）。它不是新的一层：不进 L0–L6 层栈、不改门控向量、不产生 `claim`、不进入 `claimset_hash` 的源文档抽取语义；条目按 `registry_version` 追加修订，遵循 append-only 与治理记录投影（K73）。

三条硬边界：

- **不授予证据资格：** 世界知识条目不得成为 `evidence` 节点，不得进入 `citations`（`citations` 只承载具有原文锚点的 claim）；它只能作为 `external_premise` 外部前提节点经 `premise` 边参与推理步。
- **不替代文档：** 文档 claim 与世界知识条目冲突时，不以世界知识自动改写、取代或标 stale 文档 claim，只能登记 `world_conflict` 进 `review_queue`（K72）。
- **不隐式使用：** 任何回答中使用世界知识都必须显式落入 `world_citations`（`entry_id` + `world_tier` + `source_domain` + `source_ref`），不得把世界知识伪装为文档内容，也不得以"显然如此""众所周知"等无出处措辞代替（K70）。

### 3.2 三层信任分级（world_tier）

| 层级 | 名称 | 定义 | 示例 | 论证档位封顶 |
|---|---|---|---|---|
| **W1** | 确定性自明（deterministic） | 可由确定性工具当场复算，或公理化自明、可形式化验证，误差为零 | 单位换算、算术、日历、公制前缀、逻辑恒等式 | `supported` |
| **W2** | 公共权威（authoritative） | 有公开可溯源的权威标准 / 规范 / 官方发布，`source_ref` 可定位到条目级 | 公开标准编号与条款、RFC、度量衡定义、公开法规条文、权威工具书条目 | `supported` |
| **W3** | 一般世界知识（common） | 广泛接受但无单一权威出处、可能有时效性的常识或综述性知识 | 常识定义、行业惯例、公开的通用事实 | `assumed` |

封顶语义：一条支持路径只要使用 `external_premise` 节点，无论 W1/W2/W3，**都不得判 `closed`**；路径上最弱层级为 W1/W2 时封顶 `supported`，含 W3 时封顶 `assumed`。封顶只作用于实际依赖该外部前提的独立支持路径，纯文档证据路径仍可按原规则判 `closed`（与 K58"只封顶实际影响的独立路径"一致）。

### 3.3 五类来源域（source_domain）

| source_domain | 说明 | 允许的 world_tier | source_ref 要求 |
|---|---|---|---|
| `deterministic_tool` | 确定性工具 / 代码运算 / 公理库的产物 | W1 | 工具名 + 输入 + 可重放记录或复算脚本 |
| `public_standard` | 公开标准、规范、官方发布、定义性条文 | W1（可形式化证明时）或 W2 | 标准编号 / 条款号 / 公开 URL |
| `authoritative_reference` | 权威参考书、工具书、官方文档 | W2 | 版本 + 条目号或章节 / 公开 URL |
| `common_knowledge` | 一般性常识、广泛接受的定义 | W3 | 出处说明或 `source_note`（可为空但必须说明理由） |
| `expert_curated` | 经人工审核整理、可追溯的专家条目 | W2 或 W3 | 审核记录 ID + 整理依据 |

`source_domain` 与 `world_tier` 必须匹配上表；不匹配的登记被拒绝。`world_tier` 不由 LLM 填写，由登记规则或审核人依据来源域与 `source_ref` 核验后确定（K69）。

### 3.4 world_ref 与 external_premise

- **`world_ref`：** 形如 `world:{entry_id}@{version}` 的稳定引用，出现在论证图 `external_premise` 节点、回答 `world_citations` 与 `trace` 中；引用固定到版本，不随注册表后续修订漂移。
- **`external_premise`：** 论证图的第七类节点（v3.10 新增），表示"该推理步依赖一条经登记的世界知识条目作为外部前提"。它只能通过 `premise` 边指向 `reasoning_step`（或作为推理步的结论目标由 `concludes` 指向）；**不得作为 `evidence` 节点，不得作为 `supports` 边起点，不得成为 `citations` 的引用对象**。
- **显式绑定：** 外部前提必须由推理步记录显式声明的 `world_ref` 绑定引入，不允许从模型参数记忆或"常识推断"隐式生成；未登记、已过期、已撤回或已取代的条目不得编译为 `external_premise` 节点（K71）。

### 3.5 判定接口（世界知识分支）

```python
WorldCheckResult = (invalidated_paths, path_caps, gaps)
```

世界知识分支只读注册表与当前 `registry_version`，不调用 LLM、不写回论证图或 `claim.status`；由 `assess()` 在支持闭包与档位投影之间调用（见 `argument_graph_spec:§4.5`）。

## 详细规则

### 4.1 注册表条目 schema

```jsonc
{
  "entry_id": "world_units_kw_to_mw",
  "version": 1,
  "statement": "1 千瓦（kW）等于 0.001 兆瓦（MW）",
  "source_domain": "deterministic_tool",
  "world_tier": "W1",
  "source_ref": {
    "tool": "unit_converter",
    "input": "1 kW -> MW",
    "replay": "sha256:…",          // deterministic_tool 必填
    "url": null,                    // public_standard / authoritative_reference 必填
    "standard_id": null,
    "section": null
  },
  "source_note": null,              // common_knowledge 无 URL 时说明理由
  "as_of": "2026-01-01",
  "valid_until": null,             // null 表示在当前 registry_version 内长期有效
  "scope": "global",               // 适用范围 / 限定条件，空则默认全局
  "status": "active",              // active | superseded | retracted
  "registry_version": 3,
  "review_record": {
    "review_id": "world_review_0004",
    "reviewer": "human | rule:deterministic_tool | human:<id>",
    "reviewed_at": "2026-01-02",
    "basis": "按单位定义复算一致"
  },
  "supersedes": null               // 新版指向旧版的 world_ref；首版为 null
}
```

必含字段：`entry_id`、`version`、`statement`、`source_domain`、`world_tier`、`source_ref`、`as_of`、`status`、`registry_version`、`review_record`。`statement` 必须是自足的规范陈述（不依赖其他条目的上下文才能理解）；`entry_id` 全局唯一且不随版本改变；`version` 单调递增；`source_ref` 的必填项由 `source_domain` 决定（§3.3 表）。条目记录与 `claims/` 下的 claim 物理隔离，不参与 K1/K5 锚点语义，也不得被 `citations` 引用。

### 4.2 登记、修订与撤回（只增不改）

- **写入路径：** 世界知识条目只能由三类主体登记——人工审核（`human`）、确定性工具（`rule:deterministic_tool` / 工具复算产出的可重放记录）、规则化导入（`rule:registry_import`）。**LLM 只能产出 `world_registry_proposal` 进入 `review_queue`**，不得直接写入 `world/`；登记不是 LLM 调用点，白名单仍为 C1–C12（K48 / K50 / K73）。
- **修订：** 新增一条 `version` 递增的条目，`supersedes` 指向旧版 `world_ref`，同时在 `world/` 追加 `supersedes` 边；旧版本保留不改（K73）。使用旧版本的 `external_premise` 不会自动漂移，须由新 Turn / 新推理步显式改绑新版。
- **撤回：** 追加一条新的治理记录把 `status` 置为 `retracted`（不改旧记录本体）；撤回后的条目不得再被编译或引用，依赖它的外部前提路径在 `assess()` 中失效并产生 `world_entry_retracted` 缺口。
- **有效性：** `valid_until` 过期时条目不自动删除，但其 `effective_status` 视为过期；重新核实需追加新版本条目（K73）。
- **版本绑定：** 每次登记 / 修订 / 撤回使 `registry_version` 递增一次；查询评估在固定 `registry_version` 下读取注册表投影（与 `view_version` 正交），历史评估不读取未来注册表变更（K42 精神）。

### 4.3 查询期使用与 `world_citations`（K70）

C8 放宽后的唯一口径：**答案可以基于 `citations` 或 `world_citations` 断言，但世界引用必须显式。** 落地规则：

- 回答结构新增顶层字段 `world_citations`，与 `citations` 并列且分轨；每项形如
  `{ "entry_id": "…", "world_ref": "world:{entry_id}@{version}", "world_tier": "W1|W2|W3", "source_domain": "…", "source_ref": {…}, "as_of": "…" }`。
- 世界知识条目**不得**出现在 `citations` 数组中；文档 claim **不得**出现在 `world_citations` 中。两类引用不得互相冒名。
- 仅依赖世界知识的句子，措辞必须显式归属，例如"依据世界知识（W2 · `public_standard` · `<source_ref>`），……"；不得说"根据文档""文档规定"，也不得省略引用出处。
- 同时依赖文档证据与外部前提的句子，须在两处分别列出（`citations` + `world_citations`），并按档位封顶（§4.4）决定措辞；只依赖 W3 通用知识的句子，须以条件式/一般性陈述措辞（对应 `assumed` 封顶），不得当作无条件结论。
- 引用前必须校验：条目的 pinned 版本存在、`status=active`、未过期、`review_record` 非空；任一不满足则不得引用，须按 K43 声明缺口或转由 Path F / 审核补全。
- 世界知识不能用来填补"文档未编译"的维度（不得把 `not_compiled` 说成"根据世界知识可知该文档如何规定"）：它对文档内容的缺失只能按 K43 声明，除非该文档 claim 确实存在且另有 `citations`。
- C8 仍受统一约束 §3.4.2 与 K68 约束：`world_citations` 不得由模型自评生成，必须来自注册表读取；`world_tier` / `source_domain` 原样取自条目，不得由 C8 重写或升级。

**回答字段示例片段：**

```jsonc
{
  "answer_text": "依据世界知识（W1 · deterministic_tool · 1 kW = 0.001 MW），该设备额定功率为 2.5 MW；文档 A 报告其功率为 2500 kW。",
  "citations": [
    { "claim_id": "claim_turn003_042", "anchor": { "doc_id": "doc_A", "section": "2.1", "span": [10, 42], "quote": "额定功率 2500 kW" } }
  ],
  "world_citations": [
    { "entry_id": "world_units_kw_to_mw", "world_ref": "world:world_units_kw_to_mw@1", "world_tier": "W1", "source_domain": "deterministic_tool", "source_ref": { "tool": "unit_converter", "replay": "sha256:…" }, "as_of": "2026-01-01" }
  ]
}
```

### 4.4 论证图集成：`external_premise` 与档位封顶（K71）

论证图节点扩为**七类**（在 `argument_graph_spec:§3.3` 的六类基础上新增 `external_premise`），边仍为七类：

| 节点类型 | 含义 | 来源 | 关键字段 |
|---|---|---|---|
| `external_premise` | 外部前提（世界知识条目） | 注册表 `world/{entry_id}.json` 的 active 版本，经推理步显式 `world_ref` 绑定 | `world_ref`、`world_tier`、`source_domain`、`as_of`、`statement` |

- `external_premise` 只与 `premise` 边相连（→ `reasoning_step`），或作为 `concludes` 的目标；不得有入站 `supports`，不得作为 `supports` 的起点，不得被 `attacks` 以外的边以外语义改写（`attacks` 可由反驳指向它，语义同其他前提）。
- **编译门槛：** 只有 pinned 版本存在、`status=active`、未过期、`review_record` 非空的条目才能编译为 `external_premise`；否则不生成节点，并在引用它的推理步路径上记录缺口（`world_unregistered` / `world_entry_expired` / `world_entry_retracted` / `world_entry_superseded` / `world_entry_unreviewed`）。
- **档位封顶（只封顶实际受影响路径）：**
  - 路径上存在 `external_premise` 且最弱 `world_tier ∈ {W1, W2}` → 该路径支持值封顶 `supported`，不得判 `closed`；
  - 路径上存在 `world_tier = W3` → 该路径封顶 `assumed`；
  - 仅文档证据 / 推理步的独立 OR 路径不受封顶影响，仍可判 `closed`；
  - AND 路径上若任一必需 `external_premise` 失效（过期 / 撤回 / 取代 / 未审核），整条 AND 路径失效（同 K58 的 AND 必需前提规则），产生对应 `world_*` 缺口。
- **与反驳聚合的顺序：** 外部前提封顶作用于支持闭包计算阶段（各路径的支持值），再进入「未消解反驳统一聚合、与未降级基支持值比较」步骤；`conflicted` / `retracted` 旁路档位不参与封顶序。
- **与 K68 的关系：** 理由支持证明的叶节点允许出现 `external_premise`（它不满足 `evidence` 资格，但可作为显式前提计入证书），该断言必须携带 `world_citations` 并以归属世界知识的措辞输出；**不得**把仅由 `external_premise` 支撑的断言以"文档证据表明"语气输出。

### 4.5 `assess()` 的 世界知识分支 伪代码

```python
def world_check(claim_id, view, gaps):
    """
    输入: claim_id + current_view（含已编译 argument_graph 与 registry_version 投影）
    输出: (invalidated_paths, path_caps, gaps)
    只读注册表；不调用 LLM；不写回 claim.status 或图谱
    """
    invalidated: set[str] = set()
    caps: dict[str, str] = {}
    for ep in external_premises(view.subgraph(claim_id)):
        entry = world_registry.resolve(ep.world_ref, registry_version=view.registry_version)
        if entry is None:
            gaps.append(Gap("world_unregistered", ep.world_ref))
            invalidated.add(path_id(ep)); continue
        if entry.status == "retracted":
            gaps.append(Gap("world_entry_retracted", ep.world_ref))
            invalidated.add(path_id(ep)); continue
        if entry.status == "superseded" or entry.version != ep.pinned_version:
            gaps.append(Gap("world_entry_superseded", ep.world_ref))
            invalidated.add(path_id(ep)); continue
        if is_expired(entry, view.registry_version):
            gaps.append(Gap("world_entry_expired", ep.world_ref))
            invalidated.add(path_id(ep)); continue
        if entry.review_record is None:
            gaps.append(Gap("world_entry_unreviewed", ep.world_ref))
            invalidated.add(path_id(ep)); continue
        path_cap = "assumed" if entry.world_tier == "W3" else "supported"
        caps[path_id(ep)] = weaker(caps.get(path_id(ep), "closed"), path_cap)
    return invalidated, caps, gaps


# 在 argument_graph_spec:§4.5 的 assess() 中插入：
#   步骤 3 之后、支持闭包（步骤 4）之前：
#     ext_invalid, ext_caps, ext_gaps = world_check(claim_id, view, gaps)
#     invalidated_paths |= ext_invalid
#     gaps += ext_gaps
#   支持闭包与基支持聚合（步骤 4–5）按路径应用 ext_caps：
#     for pid in affected_paths: support_values[pid] = cap(support_values[pid], ext_caps[pid])
#     for pid in ext_caps: gaps.append(Gap("external_premise_cap", pid))
#   世界-文档未解冲突（§4.6）并入 rebuttal 聚合：
#     unresolved_world_conflicts(claim_id, view) → grade 按 §4.4 反驳语义（conflicted / downgrade_one），
#       gap 为 world_conflict_unresolved
```

规则补充：

- `world_check` 的缺口项与 `argument_graph_spec:§4.6` 的 `Gap(type, target, reason)` 同构；新增缺口类型：`world_unregistered`、`world_entry_expired`、`world_entry_retracted`、`world_entry_superseded`、`world_entry_unreviewed`、`external_premise_cap`、`world_conflict_unresolved`。
- 同一 `claim_id` + 同一 `view`（含同一 `registry_version` 投影）→ 结果唯一确定、可重放（K57 同精神）；世界知识分支只读，不引入新的 LLM 调用，不改变 §3.4.1 白名单。
- 外部前提失效只写入 `gaps` 与 `trace`，不写回 `claim.status`、`claim.confidence` 或论证图（K56 / K60 / K64）。

### 4.6 世界—文档冲突（K72）

- **登记：** 当 active 世界知识条目与文档 claim 在语义上互斥时（可由 L5 冲突检测候选或人工发现），在 `edges/` 追加 `world_conflict` 边：`{ from: "world:{entry_id}@{version}", to: claim_id, status: "pending_review", detected_by: … }`，并进 `review_queue`。它不修改文档 claim 的 `status`，也不改变 `claimset_hash`。
- **处置：** 与 K40 一致，冲突不得由模型裁决；`resolved_by ∈ {human, rule:authority, rule:recency, rule:non_negotiable}`，禁止 `model`。处置结果只追加治理记录与边状态，不改写任一原始记录。
- **对评估的影响：** 未消解的 `world_conflict` 在 `assess()` 中按未消解反驳处理（§4.5 伪代码末条）：攻击档位 ≥ 基支持档位 → `conflicted`，否则支持值降一级，缺口 `world_conflict_unresolved`；回答必须并列文档 citation 与世界 `world_citation` 双方来源，不得自动选边。
- **偏好：** 系统不预设"文档优先于世界知识"或反之；权威相对关系只能由人工或已登记规则在具体冲突上裁决，不设全局默认优先级。

### 4.7 失效与撤回传播

- **评估期重算：** 世界条目被撤回 / 取代 / 过期后，依赖它的 `external_premise` 路径在下一次 `assess()` 时失效并产生 `world_*` 缺口；不依赖闭包标记，也不写回历史。
- **文档闭包边界：** 世界注册表条目不是文档 claim，其状态变化不作为 K44 / K63 文档失效闭包的变更源，也不沿 `external_premise → reasoning_step → claim` 传播 `stale` 或 `affected_by_upstream_change` 标记（主文档 §7.8.4）。在固定 `registry_version` 下，由 `world_check()` 解析 pinned `world_ref`，只使实际依赖该条目的支持路径失效或重新封顶，并在 `trace` / `gaps` 中记录 `world_ref` 与原因；独立文档支持路径及 claim 本体保持不变（K58 / K64 / K71 / K72）。
- **答案重检：** 回答引用 `world_citations` 时必须在评估时点重检条目状态；过期 / 撤回 / 取代条目不得作为有效前提出现在新回答的 `world_citations` 中；若注册表变更使旧结论的支持路径受影响，须重跑 `assess()` 并说明缺口，而不是依赖文档 stale 标记（K58 / K64 / K71）。
- **使用审计：** 每次在回答或论证图 trace 中使用世界条目，都追加一条 `world_usage_log`（`entry_id`、`version`、`turn_id` / `query_turn_id`、用途、结果）；日志 append-only，用于校验 K73 与评估覆盖率。

### 4.8 K69–K73 落地约束

- **K69 世界知识来源域分层与显式登记：** 每条世界知识必须属于已登记的 `source_domain` 与 `world_tier`（W1/W2/W3）且二者匹配；`source_ref` 按来源域必填、`review_record` 非空；条目只存在于 `world/` 注册表，不是 claim、不进 `claims/`、不进 `citations`。
- **K70 世界引用必须显式且与文档引用分轨：** `world_citations` 与 `citations` 是并列而不互通的数组；任何使用世界知识的断言必须携带 `world_citations` 并在措辞中显式归属；仅依赖世界知识的断言不得说"根据文档"；无 citation 且无 world_citation 的内容不得成句。
- **K71 外部前提绑定与档位封顶：** `external_premise` 只来自显式 `world_ref` 绑定到 active 且有效的注册表条目；不得成为 `evidence` 或 `supports` 起点；依赖外部前提的路径不得判 `closed`，W1/W2 封顶 `supported`、W3 封顶 `assumed`，只封顶实际受影响路径；失效外部前提使所在路径（含整条 AND 路径）失效并记 `world_*` 缺口。
- **K72 世界—文档冲突显式登记、不自动选边：** 冲突登记为 `world_conflict` 边进 `review_queue`；`resolved_by ≠ model`；未消解时 `assess()` 判 `conflicted` 或降级一级并记 `world_conflict_unresolved`；回答并列双方来源，不自动改写文档 claim 或世界条目。
- **K73 世界知识注册表只增不改、可追溯：** 注册表只追加版本与治理记录，旧版本不可就地修改；每次修订 `registry_version` 递增并保留 `supersedes` 链；撤回为追加记录而非删除；LLM 只能提议不能写入（登记与修订仅经人工 / 确定性工具 / 规则化导入）；每次使用写入 `world_usage_log`。

## 不变式引用

| 编号 | 主题（主文档 §10 为权威定义） | 本规格落点 |
|---|---|---|
| K1 / K5 / K68 | 锚点保真、数字守恒、答案级证据纪律 | §3.1、§4.3、§4.4 |
| K21 / K42 | 历史不可改、状态按固定视图投影 | §4.2、§4.7 |
| K40 | 冲突不自动选边、`resolved_by ≠ model` | §4.6 |
| K43 | 缺失语义分离（未编译不等于无规定） | §4.3、§4.5 |
| K44 / K63 / K64 | 文档失效闭包边界：世界注册表变更不传播文档 stale，依赖路径只读重评 | §4.7 |
| K48 / K50 | LLM 调用白名单、LLM 输出不得越权写库 | §4.2、§4.3 |
| K56 | 档位只算不写、`not_compiled` 非第七档 | §3.5、§4.4、§4.5 |
| K57 | 最小不动点、同图同视图唯一、trace 稳定 | §4.5 |
| K58 | 聚合与反驳语义、AND 前提不可缩小、只封顶受影响路径 | §3.2、§4.4、§4.5 |
| K59 | 缺口清单必填、`conflicted` 不选边 | §4.5、§4.6 |
| K60 | 论证图派生边界、append-only | §4.4、§4.5 |
| **K69** | 世界知识来源域分层与显式登记 | §3.2、§3.3、§4.1、§4.2 |
| **K70** | 世界引用必须显式且与文档引用分轨 | §3.4、§4.3 |
| **K71** | 外部前提绑定与档位封顶 | §3.2、§3.4、§4.4、§4.5 |
| **K72** | 世界—文档冲突显式登记、不自动选边 | §4.6 |
| **K73** | 世界知识注册表只增不改与可追溯 | §4.1、§4.2、§4.7 |

## 版本与变更

| 版本 | 日期 | 变更 |
|---|---|---|
| v3.10.0 | 2026-12-17 | 初始版本，对齐主文档 v3.10：世界知识注册表（3 层信任分级 W1–W3、5 类来源域）、条目 schema 与只增不改治理、`world_citations` 与文档引用分轨、论证图 `external_premise` 外部前提节点与档位封顶、世界—文档冲突登记、失效传播与 `world_usage_log`、K69–K73 落地约束。 |
| v3.15.0 | 2026-12-18 | 同步主文档 v3.15 与 structured_intake_spec 公共摄入契约；补充本规格负责的接口接缝，不扩张既有层栈、路径或证据资格。 |

