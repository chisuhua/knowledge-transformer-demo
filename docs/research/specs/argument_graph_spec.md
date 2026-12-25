# 论证图规格

状态：附属规格
核心架构：《knowledge_transformer_architecture_v3.md》
当前版本：v3.15.0

## 范围

本规格定义论证图（Argument Graph）的最小完整语义：节点与边的类型与字段、编译边界、AND / OR 支持聚合、最小不动点、反驳 / 阻断 / 假设的封顶与降级、`assess()` 确定性判定、`not_compiled` 可用性接口、缺口清单与 `trace`、档位到回答措辞映射，以及与失效闭包的衔接。v3.10 新增第七类节点 `external_premise`（外部前提，绑定经登记的世界知识条目 `world_ref`）与档位封顶规则（W1/W2 → `supported`、W3 → `assumed`，含外部前提的路径不得判 `closed`），`world_check()` 插入 `assess()` 第 ③ 步之后（K71）。

明确边界：论证档位只算不写、不调用 LLM、不引入概率层、不新增第七档；`not_compiled` 是可用性字段而非档位；`external_premise` 永不具证据资格、不得作为 `supports` 起点。本规格不定义 L3 / L5 抽取算法、不定义查询控制器的调度策略（见 `query_runtime_spec`）、不定义会话与收件箱（见 `session_and_intake_spec`）、不定义世界知识注册表 schema（见 `world_knowledge_spec`）。与主文档冲突时以主文档为准。

统一摄入接缝（v3.15）：代码与表格的 evidence 仍须 observed、verbatim、有效锚点及合法投影状态；normalized_content、类型转换和公式复算不自动取得证据资格。对完整支持证明每个必需前提执行 `structured_intake_spec:§3.7` 的 scope_check，直接引文也不得越界。scope 不足/未知输出缺口并使相应路径不可用；不新增档位、不改变 AND/OR 必需前提、不改 status/confidence。公式计算经 reasoning_step 与全部 premises 参与；世界规则经 external_premise 并保留 K71 封顶。格式依赖先按 impact_kind 选直接对象，再按原 K44 论证边闭包（`structured_intake_spec:§6.1`）。

## 依赖

- 主文档 §0（三条铁律、术语、输入分层、K68 证据纪律）
- 主文档 §4 L3 / L5（关系、推断、冲突边与论证图编译）
- 主文档 §5（Claim / CurrentView / 派生记录与 append-only）
- 主文档 §6（Turn 与 `claimset_hash` 绑定）
- 主文档 §7.6（论证图与 `assess()` 权威定义）
- 主文档 §7.8（失效闭包投影）
- 主文档 §7.9（世界知识层、`external_premise` 与档位封顶）
- 主文档 §10（K55–K60、K63–K64、K44、K45、K51、K21、K1、K5；K69–K73）
- 关联规格：`knowledge_store_spec`（claim / view / 治理状态字段）、`query_runtime_spec`（控制器读取结构信号与措辞落地）、`session_and_intake_spec`（`thought_trace` / `session_state` / 假设的隔离边界）、`world_knowledge_spec`（世界知识注册表、`external_premise` 与 `world_check()` 伪代码）

## 核心定义

### 3.1 论证图的对象与边界

论证图是从已编译论证结构导出的派生记录，绑定 `turn_id` 与 `claimset_hash_binding`，按 Turn 追加、可重算，不改历史（K21 / K60）。它不是新层，不改门控向量，不新增 LLM 调用白名单。

### 3.2 证据资格

只有同时满足以下条件的 claim 才能成为 `evidence` 节点：

- `provenance = observed`
- `content_type = verbatim`
- 锚点在固定源版本有效：文本分支校验 `anchor.quote == read_source(doc_id, span)`；代码/表格分支校验多态 resolver 返回 valid、源载荷/payload_hash 与必需上下文匹配，不要求文本 span/quote（K1/K93，structured_intake_spec:§3.5）
- `status ∈ {verified, asserted}`

仅有 `provenance=observed` 不足以成为证据，还必须核验 `content_type` 与锚点。确定性计算产物（`provenance=computed`，附 `replay_log` 与输入指纹）仍是派生结论，只能经 `reasoning_step` + `premises` 参与支持链，不因重放日志升级为证据。`content_type=inferred` 只能经 `reasoning_step` 间接参与支持。Path F 假设（`provenance=hypothesized`）不得进入论证图作为 `assumption` 或 `evidence`，只能在审核接受并形成新 Turn 后按实际来源参与派生推理（K45 / K60 / K68）。`external_premise`（v3.10 新增）**永远不是 evidence**：世界知识条目不具备证据资格，不得作为 `supports` 边起点、不得进入 `citations`，只能经 `premise` 边成为 `reasoning_step` 的外部前提（§7.9、K71）。

### 3.3 七类节点与七类边（v3.10 新增 `external_premise`）

七类节点：`claim`、`reasoning_step`、`evidence`、`assumption`、`rebuttal`、`question`、`external_premise`（v3.10 新增，外部前提：推理步显式依赖一条经登记的世界知识条目）。七类边：`premise`、`concludes`、`supports`、`attacks`、`depends_on`、`supersedes`、`blocks`。逐项定义见 §4.1。

### 3.4 六档与可用性

六档：`closed`、`supported`、`assumed`、`open`、`conflicted`、`retracted`。可用性字段：`availability ∈ {compiled, not_compiled}`。`not_compiled` 时 `grade=None`，不得伪装为 `open` 或第七档（K56）。

档位序仅用于降级比较：`closed > supported > assumed > open`；`conflicted` 与 `retracted` 为旁路档位，不参与该序。

**外部前提档位封顶（v3.10）：** 一条支持路径只要含 `external_premise` 节点，**不得判 `closed`**；按该路径所依赖的最弱 `world_tier` 封顶——W1/W2 → `supported`，W3 → `assumed`，并记 `external_premise_cap` 缺口（K71）。封顶只作用于实际依赖外部前提的独立支持路径，纯文档证据路径仍按原规则判定。

### 3.5 判定接口

```python
AssessResult = (availability, grade, gaps, trace)
```

判定是确定性闭包（纯规则），不调用 LLM，只读 `current_view`，不写回 `claim.status`、`claim.confidence` 或图谱（K56 / K60）。

## 详细规则

### 4.1 节点、边 schema 与语义

**节点：**

| 节点类型 | 含义 | 来源 | 关键字段 |
|---|---|---|---|
| `claim` | 待评估的论点 / 断言 | L1 claim | `claim_ref`、`anchor`、`status` |
| `reasoning_step` | 一条推理步骤（独立成节点） | L3 `inferred_relations`（K31–K33） | `inference_id`、`premises`、`rule`、`content_type=inferred` |
| `evidence` | 直接证据（原文锚定的 verbatim claim） | L1 `content_type=verbatim` 且锚点有效、`status ∈ {verified, asserted}` 的 claim | `claim_ref`、`anchor`、`provenance=observed` |
| `assumption` | 显式假设（源文档中的假设性 claim） | L1 claim 且 V6 语用视图标记为假设（`pragmatic_label=hypothesis`，K25）；不含 Path F 假设（K45） | `claim_ref`、`condition_summary` |
| `rebuttal` | 反驳 / 挑战 | L3 `argument_against` 边、L5 `contradiction` / `challenge` 冲突边（`pending_review` 视为未消解） | `source_claim`、`target_claim`、`resolution_status` |
| `question` | 未解决问题 / 空白 | `review_queue`（K8）、K43 空白声明、`gap_manifest` | `question_ref`、`reason` |
| `external_premise` | 外部前提（v3.10 新增）：经登记的世界知识条目，由推理步显式 `world_ref` 绑定 | 世界知识注册表 `world/{entry_id}.json` 的 active 版本（§7.9，K71） | `world_ref`、`world_tier`、`source_domain`、`as_of`、`statement` |

**边：**

| 边类型 | 方向 | 语义 |
|---|---|---|
| `premise` | claim / evidence / external_premise → reasoning_step | 该节点是推理步的前提（`external_premise` 只经 `premise` 进入推理步） |
| `concludes` | reasoning_step → claim | 推理步推出目标 claim |
| `supports` | evidence → claim / reasoning_step | 直接证据支持；禁止 claim→claim 直接 `supports`（不得绕过推理步，K55） |
| `attacks` | rebuttal → claim / reasoning_step | 反驳指向被攻击的主张或推理步 |
| `depends_on` | claim / reasoning_step → claim / reasoning_step | 节点依赖上游（`dependent → upstream` 方向；失效闭包沿反向传播，§4.9） |
| `supersedes` | 新 claim → 旧 claim | 取代（与 L5 supersession 边同源） |
| `blocks` | question → claim / reasoning_step | 未解决问题阻断该主张的完全闭合（作为上限封顶） |

节点 / 边记录最小结构：

```jsonc
{
  "graph_id": "arg_turn003_001",
  "turn_id": "turn_20261215_003",
  "claimset_hash_binding": "sha256:b7e1...",
  "append_only": true,
  "nodes": [
    { "node_id": "n_001", "kind": "claim", "claim_ref": "claim_turn003_042", "anchor": { "...": "..." }, "status": "asserted" },
    { "node_id": "n_002", "kind": "evidence", "claim_ref": "claim_turn003_011", "anchor": { "...": "..." }, "provenance": "observed" },
    { "node_id": "n_003", "kind": "reasoning_step", "inference_id": "infer_005", "premises": ["n_002"], "rule": "transitive_closure", "content_type": "inferred", "anchor": null },
    { "node_id": "n_004", "kind": "external_premise", "world_ref": "world:world_units_kw_to_mw@1", "world_tier": "W1", "source_domain": "deterministic_tool", "as_of": "2026-01-01", "statement": "1 千瓦（kW）等于 0.001 兆瓦（MW）" }
  ],
  "edges": [
    { "edge_id": "ae_001", "type": "premise", "from": "n_002", "to": "n_003" },
    { "edge_id": "ae_002", "type": "concludes", "from": "n_003", "to": "n_001" },
    { "edge_id": "ae_003", "type": "premise", "from": "n_004", "to": "n_003" }
  ]
}
```

### 4.2 编译与 Turn 边界

- 论证图在 L3 编译时与 `inferred_relations` 同步生成：每条 `inferred_relations` 展开为一个 `reasoning_step` 节点 + `premise*` 边 + 一条 `concludes` 边。
- 显式 `argument_for` 关系若来源为 `evidence` 节点则落为 `supports` 边，否则经 `reasoning_step` 节点中转（`premise` + `concludes`），禁止 claim→claim 直接 `supports`（K55）。
- 显式 `argument_against` 关系落为 `rebuttal` 节点 + `attacks` 边。
- L5 的 `contradiction` / `challenge` 边落为 `rebuttal` 节点 + `attacks` 边，`supersession` 边落为 `supersedes` 边。
- 节点与边绑定 `turn_id` + `claimset_hash`，按 Turn 追加，不改历史（K21 / K60）；后续 Turn 重算时追加新图，`assess()` 只读取 `current_view` 中的最新有效图。
- 若 L3 门控 < 0.5（`capability_bitmap.L3=false`）或图缺失，论证图未编译：`assess()` 返回 `availability="not_compiled"`、`grade=None`、`gaps` 含 `not_compiled`；不得据此断言"无法推出"（K43 / K56 / K60）。
- L5 未编译（`capability_bitmap.L5=false`）时，反驳 / 冲突维度未编译，`gaps` 须显式声明 `not_compiled`（目标 `L5_rebuttal_dimension`），档位封顶 `supported`，不得判 `closed`。
- **`external_premise` 编译边界（v3.10）：** 只有推理步记录显式声明的 `world_ref` 才展开为 `external_premise` 节点 + `premise` 边；解析时按 `view.registry_version` 读取世界知识注册表投影，要求 pinned 版本存在、`status=active`、未过期、`review_record` 非空。不满足者不生成节点，并在 `assess()` 的 `world_check()` 阶段记对应 `world_*` 缺口、令所在路径失效（§4.5，K71）。世界知识条目不得不经显式绑定进入论证图，也不得由 LLM 生成或自评层级（K69）。
- **注册表版本绑定：** 论证图节点的 `external_premise` 固定 `world_ref`（含 pinned 版本），不随注册表修订漂移；`registry_version` 与 `view_version` 正交，`assess()` 读取评估时点固定的 `registry_version` 投影（K42 精神、K73）。
- Path G 的 `thought_trace` 与 Path F 假设都不进论证图：前者是查询期临时轨迹（K51），后者是假设（K45）。Path G 可以把 `assess()` 输出 `trace` 中的 claim / 边引用作为 grounded 依据（`based_on`，K53）；`thought_trace` 不能成为论证节点（K60）。

### 4.3 支持聚合：最小不动点与 AND / OR

- **最小不动点（least fixed point）：** 所有节点初始为 `open`，按规则单调提升；只有能从非循环基（evidence / verified 前提）出发的路径才能提升档位；纯循环互相支撑的节点停留在 `open`，并记缺口 `circular_support`（K57）。
- **OR 独立路径：** 目标存在多条独立支持路径时，取有效独立路径中的最高支持值；一条路径失效不影响其他完整、有效的独立 OR 路径。
- **AND 必需前提：** 一条推理步的 AND 前提集合必须保持完整。任何必需前提被撤回 / 取代 / 过期 / 失效，都会使该条 AND 支持路径整体失效，产生 `premise_superseded_removed` / `premise_withdrawn` / `premise_expired` 等缺口；不得把"A 且 B 推出 C"缩成"A 推出 C"，也不得移除前提后复用旧推理步。新前提替换必须形成新推理步 / 新 Turn（铁律 1、K21、K55、K58）。
- **外部前提与 AND / OR（v3.10）：** `external_premise` 作为推理步的前提参与 AND / OR 语义。AND 路径上任一必需 `external_premise` 失效（未登记 / 过期 / 撤回 / 取代 / 未审核）→ 整条 AND 路径失效并记对应 `world_*` 缺口；OR 路径中仅封顶实际依赖外部前提的独立路径（最弱 `world_tier ∈ {W1, W2}` → 封顶 `supported`，含 W3 → 封顶 `assumed`，均不得判 `closed`），纯文档证据的独立路径不受影响。封顶在支持闭包阶段按路径施加（`world_check()` 的 `path_caps`），先于反驳聚合（K71）。
- **闭包与档位投影分开：** 先固定 `current_view` 与评估时点，验证证据与前提（过期、锚点、verified 状态、前提失效），再分别计算支持强度与攻击 / 阻断事实，最后一次性投影为六档。v3.10 起验证阶段还包含 `world_check()`：固定 `registry_version`，校验 `external_premise` 绑定条目的有效性并产出路径失效集与路径封顶（§4.5）。
- **同图同视图唯一：** 同一图 + 同一视图 → 档位唯一确定；唯一性取决于算子与单调性，不取决于遍历顺序（Gauss-Seidel 或并行遍历）。排序只用于使 `trace` 序列稳定，不作为闭包正确性的前提（K57）。

### 4.4 反驳、阻断与假设聚合

- **上限封顶：** 支撑依赖未验证 `assumption`（`assumption_unverified`）或被未解决问题 `blocks`（`question_unresolved`）→ 档位封顶为 `assumed`；只封顶被该条件实际影响的独立支持路径，不得因其他未被采用的路径含假设而一律封顶（K58）。
- **未消解反驳：** 所有未消解 `rebuttal`（`rebuttal_unresolved`）统一聚合后与**未降级的基支持值**比较，不按遍历次数重复降级：
  - 若攻击可评估档位 ≥ 基支持档位 → `conflicted`（并列，不选边）；
  - 否则在 `closed → supported → assumed → open` 上降一级（`downgrade_one`）。
- `conflicted` 与 `retracted` 是旁路档位，不参与降级序；`assumed` 是 `open` 之上的封顶档。
- 目标 claim 的 `status ∈ {withdrawn, superseded}` 时输出 `retracted`，终态不再聚合，缺口 `retracted_or_superseded`。
- **世界—文档冲突（v3.10）：** 未消解的 `world_conflict` 边（世界知识条目 ↔ 文档 claim）并入未消解反驳统一聚合：与未降级基支持值比较，攻击可评估档位 ≥ 基支持档位 → `conflicted`（并列，不选边），否则降一级；缺口 `world_conflict_unresolved`。`resolved_by ≠ model`，不得自动改写文档 claim 或世界条目（K72）；回答须并列 `citations` 与 `world_citations` 双方来源。外部前提封顶先于本聚合施加（§4.3，K71）。
- **封顶与旁路档位：** 外部前提封顶（`supported` / `assumed`）只在 `closed → supported → assumed → open` 序上生效；`conflicted` 与 `retracted` 为旁路档位，不被封顶拉回序内，仍按各自语义输出。

### 4.5 `assess()` 判定过程

```python
def assess(claim_id, view) -> AssessResult:
    """
    输入: claim_id + current_view（含已编译 argument_graph 与 registry_version 投影）与评估时点
    输出: AssessResult = (availability, grade, gaps, trace)
    禁止: 调用 LLM（K48/K56）；写回 claim.status（K56）；修改图谱（K60）
    v3.10: 步骤 3.5 的 world_check() 见 world_knowledge_spec §4.5
    """
    # 1. 可用性: 图未编译时返回 availability=not_compiled, grade=None; 非第七档
    if view.capability_bitmap.L3 is False or graph_missing(claim_id, view):
        return AssessResult(availability="not_compiled", grade=None,
                            gaps=[Gap("not_compiled", claim_id)], trace=Trace(...))
    l5_uncompiled = view.capability_bitmap.L5 is False

    target = view.node(claim_id)
    if target.status in {"withdrawn", "superseded"}:
        return AssessResult(availability="compiled", grade="retracted",
                            gaps=[Gap("retracted_or_superseded", claim_id)], trace=Trace(...))

    # 2. 验证证据与前提
    gaps: list[Gap] = []
    valid_evidence: set[str] = set()
    for e in evidence_nodes(view):
        if is_expired(e):
            gaps.append(Gap("evidence_expired", e.id))
        elif not (e.status in {"verified", "asserted"} and anchor_valid(e)):
            gaps.append(Gap("evidence_unverified", e.id))
        else:
            valid_evidence.add(e.id)

    # 2.5 scope 兼容性校验 (structured_intake_spec:§3.7)
    for e_id in list(valid_evidence):
        e = view.node(e_id)
        sc = scope_check(e, e.required_predicates if hasattr(e, 'required_predicates') else [], view.context)
        if sc != "compatible":
            gaps.append(Gap(f"evidence_scope_{sc}", e_id))
            valid_evidence.discard(e_id)

    # 3. 必需前提失效 → 整条 AND 支持路径失效；OR 独立路径不受影响
    invalidated_paths: set[str] = set()
    for rs in reasoning_steps(view):
        for p in rs.required_premises:
            if p.status in {"withdrawn", "superseded"}:
                gaps.append(Gap("premise_superseded_removed", p.id))
                invalidated_paths.add(path_id(rs))
            elif is_expired(p):
                gaps.append(Gap("premise_expired", p.id))
                invalidated_paths.add(path_id(rs))

    # 3.5 世界知识分支 (v3.10): 校验 external_premise 绑定 (pinned 版本 / active / 未过期 / 已审核);
    #     失效路径并入 invalidated_paths; 按最弱 world_tier 产出路径封顶 ext_caps
    #     定义见 world_knowledge_spec §4.5; 只读 registry_version 投影, 不调用 LLM, 不写回
    ext_invalid, ext_caps, ext_gaps = world_check(claim_id, view, gaps)
    invalidated_paths |= ext_invalid
    gaps += ext_gaps

    # 4. 支持闭包: 最小不动点; 纯环不自举; 失效路径不参与提升;
    #    含 external_premise 的路径按 ext_caps 封顶 (W1/W2 → supported, W3 → assumed), 不得判 closed
    support_values, closure_gaps = least_fixed_point(
        view.subgraph(claim_id),
        valid_evidence=valid_evidence,
        invalidated_paths=invalidated_paths,
        path_caps=ext_caps,
        initial="open", on_cycle="circular_support")
    gaps += closure_gaps
    gaps += [Gap("external_premise_cap", pid) for pid in ext_caps]

    # 5. 目标基支持值: 所有完整、有效的独立支持路径聚合
    base_support, support_gaps = aggregate_target_support(
        claim_id, view, support_values, invalidated_paths)
    gaps += support_gaps

    # 6. 攻击/阻断统一聚合, 与未降级基支持值比较 (v3.10: 未消解 world_conflict 并入)
    wc_unresolved = unresolved_world_conflicts(claim_id, view)
    attacks = [grade_of(r.attack) for r in unresolved_rebuttals(claim_id, view)] \
            + [grade_of(wc.attack) for wc in wc_unresolved]
    if attacks and max(attacks) >= base_support:
        grade = "conflicted"
        gaps += [Gap("rebuttal_unresolved", r.id) for r in unresolved_rebuttals(claim_id, view)]
    else:
        grade = downgrade_one(base_support) if attacks else base_support
        gaps += [Gap("rebuttal_unresolved", r.id) for r in unresolved_rebuttals(claim_id, view)]
    gaps += [Gap("world_conflict_unresolved", wc.id) for wc in wc_unresolved]

    for q in blocking_questions(claim_id, view):
        grade = cap(grade, "assumed")
        gaps.append(Gap("question_unresolved", q.id))

    # 7. 未验证假设只封顶其实际影响的独立路径
    for a in unverified_assumptions_on_target(claim_id, view, support_values):
        grade = cap(grade, "assumed")
        gaps.append(Gap("assumption_unverified", a.id))

    # 8. L5 未编译则反驳维度未编译, 档位封顶 supported
    if l5_uncompiled:
        grade = cap(grade, "supported")
        gaps.append(Gap("not_compiled", "L5_rebuttal_dimension"))

    if grade != "closed":
        assert gaps and all(g.type and g.target for g in gaps)
    return AssessResult(availability="compiled", grade=grade, gaps=gaps,
                        trace=Trace(steps=..., edges=..., invalidated_paths=...))
```

规则补充：

- `assess()` 必须确定性可重放；同一 `claim_id` + 同一 `view` 两次调用得到相同 `grade` 与 `trace`（K57）。
- 非 `closed` 档位 `gaps` 必须非空且每项含 `type` 与 `target`（K59）。
- 档位是当前已编译图谱能给出的保守下界，不是真值赋值；`closed` 只表示论证闭合，不等于为真。
- **世界知识分支（v3.10）：** `world_check()`（步骤 3.5）位于必需前提失效之后、支持闭包之前；它只读固定 `registry_version` 的注册表投影与 `external_premise` 节点，不调用 LLM、不改写 `claim.status` 或图谱。返回的失效路径并入 `invalidated_paths`，`path_caps` 传入 `least_fixed_point` 作为按路径封顶并在存在封顶时记 `external_premise_cap` 缺口（K71）。
- **外部前提封顶口径：** 含 `external_premise` 的支持路径一律不得判 `closed`——最弱 `world_tier ∈ {W1, W2}` 封顶 `supported`，含 `W3` 封顶 `assumed`；只封顶实际依赖外部前提的独立支持路径（K58 / K71）。
- **世界—文档冲突：** 未消解 `world_conflict` 并入步骤 6 的攻击聚合（攻击档位 ≥ 基支持 → `conflicted`，否则降一级），缺口 `world_conflict_unresolved`，`resolved_by ≠ model`（K72）。
- `assess()` 的 `trace` 须记录所用 `external_premise` 的 `world_ref`、封顶步骤与全部 `world_*` 缺口；同一 `registry_version` 投影下结果可重放一致（K57 / K73）。

### 4.6 缺口清单与 trace 稳定性

- 缺口项结构：`Gap(type, target, reason)`；常见类型包括 `not_compiled`、`missing_support`、`circular_support`、`evidence_expired`、`evidence_unverified`、`premise_superseded_removed`、`premise_withdrawn`、`premise_expired`、`rebuttal_unresolved`、`question_unresolved`、`assumption_unverified`、`retracted_or_superseded`、`not_compiled`（L5 维度）。
- v3.10 新增世界知识缺口类型（由 `world_check()` 与步骤 6 产出）：`world_unregistered`、`world_entry_expired`、`world_entry_retracted`、`world_entry_superseded`、`world_entry_unreviewed`、`external_premise_cap`、`world_conflict_unresolved`；`target` 取对应的 `world_ref` 或路径标识（`external_premise_cap`）。
- `trace` 记录所用节点 / 边、聚合路径、失效前提与受影响路径，以及降级 / 封顶步骤；v3.10 起还须记录 `external_premise` 的 `world_ref` 与封顶 / 失效步骤；序列按稳定排序键排列，保证跨运行一致（K57）。
- 缺口清单是 Path F 的 `gap_ref` 候选来源与 `review_queue` 登记输入，但 `assess()` 本身不写库、不入队。
- 判定日志与论证图 append-only，纳入 patch / 审计链；禁止 LLM 改写档位或生成"无缺口"结果（K48 / K56 / K60）。

### 4.7 档位 → 回答措辞映射

| grade | 回答必须 | 不得 |
|---|---|---|
| `closed` | 直接陈述，附 premises / evidence citations；注明"在当前已编译图谱内论证闭合，不等于为真"（v3.10：本档只可能来自不含 `external_premise` 的纯文档路径） | 说"已证明为真 / 绝对正确" |
| `supported` | 陈述支持结论，同时列出 `gaps` 中的弱环节（未验证证据 / 低置信前提）；用到外部前提时列 `world_citations` 并说明 `world_tier` / `source_domain` | 隐去弱环节 |
| `assumed` | 带条件陈述（"在假设 X / 问题 Y 未解决的前提下"）；外部前提为 W3 时以条件式 / 一般性陈述措辞并显式归属世界知识 | 当作无条件结论 |
| `open` | 声明"当前图谱缺少支持"并列出 `gaps`（`missing_support` / `circular_support` 等） | 说"无法推出"或"不成立" |
| `conflicted` | 并列双方论证与来源，声明未解决冲突（K40） | 选边、给"更可信"判断 |
| `retracted` | 说明已撤回 / 被取代，附 supersession 链 | 继续作为现结论引用 |

`availability="not_compiled"` 时回答必须声明该维度未编译（`not_compiled` 缺口），不得使用六档措辞，也不得说"无法推出"（K43 / K56 / K60）。

v3.10 补充（K70–K72）：任何用到 `external_premise` 或世界知识的回答必须显式写入 `world_citations`（`world_ref` + `world_tier` + `source_domain` + `source_ref`），不得混入 `citations`；仅依赖世界知识的断言不得说"根据文档"；含 `external_premise` 的路径不得按 `closed` 措辞输出；`world_conflict_unresolved` 导致的 `conflicted` 须并列 `citations` 与 `world_citations` 双方来源，不选边。

### 4.8 与失效闭包的衔接

- 上游节点变更（被取代 / 撤回 / 过期 / 反驳状态变化）沿论证图边传播为派生受影响标记；论证图边映射：`premise`、`concludes`、`depends_on`、`attacks`、`blocks`、`supersedes` 全部纳入闭包投影（K63）。
- 闭包只写派生标记：`stale=true`、`affected_by_upstream_change=true`、`derived_only=true`、`cause{node,event,edge}`；不得写回 `claim.status`、`claim.confidence` 或论证档位（K44 / K64）。
- `premise_superseded_removed` / `premise_withdrawn` / `premise_expired` 与失效闭包沿 `premise → concludes` 传播出的受影响集合是同一事件的两种视图；`assess()` 查询期读取 `current_view` 最新图谱重算，不依赖也不写回闭包标记（K58 / K63 / K64）。
- 闭包覆盖至少 2 跳依赖；`depends_on` 按 `dependent → upstream` 反向传播。
- 闭包不覆盖 `thought_trace`、`session_state` 与 Path F 假设。
- **世界知识条目变更：** 世界条目的 retracted / superseded / expired 事件不进入文档 K44 闭包，不沿 external_premise/premise/concludes 给文档 claim 标 stale（主文档 §7.8.4）。在固定 registry_version 下由 world_check() 使实际依赖的支持路径失效或封顶，并在 trace/gaps 记录 world_ref 与原因；不影响其他独立文档路径，不改文档 claim 或世界条目本体。注册表自身按治理记录投影，世界—文档冲突仅显式登记进 review_queue，不自动选边（K71–K73）。

**闭包算法伪代码：**

```python
def invalidation_closure(changed, view):
    # changed: [{"node": id, "event": "superseded" | "withdrawn" | "evidence_expired" | ...}]
    # 返回值是派生标记集合，绝不写回 claim.status / claim.confidence / argument grade
    affected = {}  # node_id -> derived flags
    frontier = [(c["node"], c["event"]) for c in changed]
    while frontier:
        node, event = frontier.pop()
        for nbr, edge_type in dependents_of(node, view):  # §4.8 投影表
            if nbr in affected:
                continue
            affected[nbr] = {
                "stale": True,
                "affected_by_upstream_change": True,
                "derived_only": True,
                "cause": {"node": node, "event": event, "edge": edge_type},
            }
            frontier.append((nbr, "upstream_change"))
    return affected  # 最小不动点；visited 集合保证环终止；审计记录 append-only
```

最小不动点与 visited 集合保证环终止且不多跳膨胀；闭包按 `claimset_hash` 重算，记录 append-only（K11/K21/K60）。

### 4.9 K55–K60 与 K69–K73 落地约束

- **K55：** `reasoning_step` 必须是独立节点（`kind=reasoning_step`、`content_type=inferred`、非空 `premises`、无直接原文锚点）；`supports` 只能从 `evidence` 出发，禁止 claim→claim 直接 `supports`。
- **K56：** 档位只存在于查询期 `assess()` 输出（`derived_only=true`），不得写回 `claim.status` 或历史；`argument_grade` / `argument_closure` 位置禁止调用 LLM。
- **K57：** 判定使用最小不动点，循环不充气；同图同视图档位唯一；输出附 `trace`。
- **K58：** AND 必需前提不可缩小；OR 独立路径可择一成立；未验证假设与未解决问题只封顶实际影响的独立路径；未消解反驳统一聚合后与未降级基支持值比较，不逐条重复降级；`retracted` 终态。
- **K59：** 非 `closed` 必须返回非空 `gaps`（含 `type` 与 `target`）；回答按措辞表；`conflicted` 不得自动选边。
- **K60：** 论证图按 Turn 追加、可重算，历史 Turn 不可改；不得纳入 `thought_trace`（K51）与 Path F 假设（K45）；`capability_bitmap=false` → `not_compiled` 缺口。
- **K69（v3.10）：** 只有 `source_domain` 与 `world_tier` 匹配、`source_ref` 按来源域必填、`review_record` 非空的注册表条目才可被 `external_premise` 绑定；`world_tier` 不由 LLM 填写；世界知识条目不是 claim、不进 `citations`。
- **K70（v3.10）：** 世界引用必须显式且与 `citations` 分轨：用到世界知识的回答须写 `world_citations` 并显式归属来源；不得混入 `citations`，不得以"根据文档"冒名。
- **K71（v3.10）：** `external_premise` 只由显式 `world_ref` 绑定到 active、未过期、已审核的 pinned 条目；不得成为 `evidence` 或 `supports` 起点；含 `external_premise` 的路径不得判 `closed`，最弱 `world_tier` W1/W2 → `supported`、W3 → `assumed`，只封顶实际受影响路径；失效前提使所在路径（含整条 AND 路径）失效并记 `world_*` 缺口（§4.5 步骤 3.5）。
- **K72（v3.10）：** `world_conflict` 边进 `review_queue`，`resolved_by ≠ model`；未消解时并入反驳聚合（`conflicted` 或降一级，缺口 `world_conflict_unresolved`）；回答并列双方来源，不自动改写文档 claim 或世界条目。
- **K73（v3.10）：** 注册表只增不改：`world_ref` 固定版本、不漂移；`registry_version` 单调递增且与 `view_version` 正交；`world_check()` 只读评估时点 `registry_version` 投影；世界条目写入仅经人工 / 确定性工具 / 规则化导入，LLM 只提议；每次使用写 `world_usage_log`（append-only）。完整 schema 与治理见 `world_knowledge_spec`。

## 不变式引用

| 编号 | 主题（主文档 §10 为权威定义） | 本规格落点 |
|---|---|---|
| K1 / K5 / K68 | 锚点保真、数字守恒、答案级证据纪律 | §3.2、§4.5 |
| K21 | Prefill 只读不可重算、历史 Turn 不可改 | §3.1、§4.2 |
| K43 | 缺失语义分离（未编译不等于无规定） | §4.2、§4.7 |
| K44 / K63 / K64 | 失效闭包完整性、覆盖论证图边、只算不写 | §4.8 |
| K45 / K51 | 假设不进 default 视图、思考轨迹临时隔离 | §3.2、§4.2 |
| K55 | 推理步独立成节点、supports 仅来自 evidence | §3.2、§4.1、§4.2、§4.9 |
| K56 | 档位只算不写、`not_compiled` 非第七档 | §3.4、§3.5、§4.5、§4.9 |
| K57 | 闭包最小不动点、同图同视图唯一、trace 稳定 | §4.3、§4.5、§4.6 |
| K58 | 聚合与反驳语义、AND 前提不可缩小 | §4.3、§4.4、§4.8 |
| K59 | 缺口清单必填、conflicted 不选边 | §4.5、§4.6、§4.7 |
| K60 | 论证图派生边界、append-only、未编译缺口 | §3.1、§4.2、§4.9 |
| K69 | 世界知识来源域分层与显式登记 | §3.2、§4.1、§4.2、§4.9 |
| K70 | 世界引用显式且与文档引用分轨 | §4.7、§4.9 |
| K71 | 外部前提绑定与档位封顶 | §3.2、§3.3、§3.4、§4.1、§4.2、§4.3、§4.4、§4.5、§4.9 |
| K72 | 世界—文档冲突显式登记、不自动选边 | §4.4、§4.5、§4.7、§4.8、§4.9 |
| K73 | 世界知识注册表只增不改、可追溯 | §4.2、§4.5、§4.8、§4.9 |

## 版本与变更

| 版本 | 日期 | 变更 |
|---|---|---|
| v3.9.0 | 2026-12-16 | 初始版本，对齐主文档 v3.9 §7.6 / §7.8：六类节点与七类边、证据资格、AND/OR 与最小不动点聚合、反驳与封顶规则、`assess()` 伪代码、档位措辞表、缺口与 trace、闭包衔接。 |
| v3.10.0 | 2026-12-17 | 对齐主文档 v3.10 §7.9 / §10（K69–K73）：新增第七类节点 `external_premise` 与 `premise` 边方向、外部前提编译边界与注册表版本绑定、AND/OR 下的外部前提失效与按路径封顶（W1/W2 → `supported`、W3 → `assumed`，不得判 `closed`）、`assess()` 插入步骤 3.5 `world_check()`、`world_conflict` 并入反驳聚合、7 个世界缺口类型、档位措辞表世界引用补充、闭包对世界条目变更的投影、§4.9 增补 K69–K73 落地约束。 |
| v3.15.0 | 2026-12-18 | 同步主文档 v3.15 与 structured_intake_spec 公共摄入契约；补充本规格负责的接口接缝，不扩张既有层栈、路径或证据资格。 |

