# ADR-knowledge-003 · Unified Layer PoC 支持证书与确定性评估合同

## 元数据

| 项 | 值 |
|---|---|
| Status | **Draft** |
| Date | 2026-12-24 |
| Author | architect session |
| Parent | `ADR-knowledge-002-unified-layer-poc-architecture`（Draft） |
| 关联 change | `unified-layer-stack-poc`（**已实施并归档** 2026-12-24；归档目录 `openspec/changes/archive/2026-12-24-unified-layer-stack-poc/`；**单 change 不拆分**，见 improvement `.rddf/improvements/unified-layer-stack-poc.md` D7） |
| AC 映射 | 待 planner 立项后回填 change AC 编号 |
| 审稿报告 | 第 1 轮：`.rddf/reviews/ADR-knowledge-003-unified-layer-certificate-assess.md`；**修订轮：`.rddf/reviews/ADR-knowledge-003-unified-layer-certificate-assess-revision-review.md`**（oracle 3 轮，含 1 轮极窄闭合确认 + critic 1 轮；修订轮 BLOCKER 已逐条闭合并经 oracle 复审确认闭合；当前保持 Draft 待用户决定转 Proposed） |

## 背景与问题

research 的主文 KT-K68（`knowledge_transformer_architecture_v3.md:1279`）要求派生支持KT 支持证书的所有叶满足 `observed+verbatim+有效锚点+asserted|verified`；而 `world_knowledge_spec.md:159` 允许 `external_premise` 作为证明叶并按 KT-K71 封顶。按“主文优先”原字面两者冲突。此外，规格伪代码在 OR 聚合后对目标统一压假设/阻断，与本应“只影响实际路径”的正文相反；世界过期判断伪代码把整数 `registry_version` 传给日期过期函数；按单一KT 支持证书输出引用会漏掉 `conflicted` 要求的冲突另一方来源。

由于用户已把世界知识参与 design 编译并进入分级门禁作为首期核心模式，外部前提能否进入证明KT 支持证书必须在 Unified Layer PoC 首期就裁决。同时，现有仓库只有 KG0–KG5，**没有** research `assess()` 的实现；本 ADR 定义的是一个基于冻结 research 语义、在 PoC 内新建的确定性参考实现，不得表述为“调用原 knowledge 已验证的 assess”。

意图与范围边界：

- 证书支持知识对象流与设计 rationale 命题，但不证明自然语言自由文本的语义等价。
- 未审核模型世界提议与 `hypothesized` 永不进入评估图。
- `assess()` 必须纯函数、确定性、无 LLM、无 I/O 副作用；锁定业务门槛放在独立 `GatePolicy`（与 ADR-005 衔接）。

## 决策

**唯一决策**：在 Unified Layer PoC 作用域内定义带显式双叶 sum type 的支持证书、唯一顺序的确定性证书与档位聚合算法、策略感知的证人选择以及自包含内容寻址快照输入；并将对 K68 的特化明文登记为 PoC 合同。

### 一、双叶证书代数与 K68 PoC 特化

显式声明如下规范关系：

> **本 PoC 在其评估作用域内，将 KT-K68 的 `certificate_leaves` 校验特化为按叶类型分派校验。AND 必需前提完整、缺口传播、禁止 `hypothesized` 进入图与证据等其余约束不变。此处不修改、也不声称原 research KT-K68 字面未变。**

```text
ProofLeaf =
    DocumentObservedLeaf { claim_id, anchor, effective_status, scope_proof }
  | ReviewedExternalPremiseLeaf { world_ref, registry_snapshot_hash, review_proof }

SupportCertificate {
  derivation, document_leaves, external_leaves,
  reasoning_steps,          // 每项含 rule_id + rule_version 与规范 premise 顺序
  path_base, applied_caps
}
```

- `DocumentObservedLeaf`：必须满足 `provenance=observed`、`content_type=verbatim`、固定源锚点有效、`effective_status ∈ {asserted, verified}` 且 scope 与当前上下文兼容。`verified` 只能来自固定 `view_version` 下带非空 `scope/grounds` 的核验记录治理投影；抽取成功、LayerNorm 或 replay 成功均不自动产生 verified。
- `ReviewedExternalPremiseLeaf`：只能来自固定 `registry_version` 下解析到 active、已审核（`review_record` 非空）、未过期且未被取代的 `world_ref` 条目；不得成为 `evidence`、不得作为 `supports` 起点、不得进入文档 `citations`。外部过期判断签名固定为 `is_expired(entry, evaluation_time, timezone)`。
- 每个 `reasoning_step.rule_id + rule_version` 必须命中快照内冻结的**受治理规则注册表**，并通过前提数量、类型与结论签名校验；模型自造规则名不得生成证书。`RuleBinding` 的确定性求值回执若参与派生，只能作为携带规则版本与输入引用、可重放核验的中间 `reasoning_step` 出现在推导结构中，**不得充当叶节点**；派生树的叶只能是上述两类 `ProofLeaf`。
- 图入口校验采用显式类型白名单，遇到 `hypothesized` 节点、proposal ledger 引用或未支持的节点/攻击类型直接返回结构化输入错误，不静默丢弃。**首版另显式拒绝 `world_conflict` 边**，报 `unsupported_conflict_type`（与下文的 `unsupported_attack_target` 同构的结构化输入错误），并按 §二 的 `world_conflict` PoC 特化块处理。

### 二、唯一聚合顺序

区分路径本征值、局部 cap 后的 `path_base`、OR 聚合后的 `base_support` 与目标攻击/L5 处理后的最终档位（局部推导记号 `final_grade`；序列化输出字段唯一名称为 **`grade`**，不存在第二个线上字段 `final_grade`）。档位有序关系仅为 `closed > supported > assumed > open`；`conflicted` 与 `retracted` 为旁路档位，不参与数值序比较。算法步骤固定为：

1. 校验快照自包含哈希、`compiled_target_ids` 与目标状态。L3 未编译或目标不在 `compiled_target_ids` 返回 `availability="not_compiled", grade=None` 和非空 `not_compiled` gap；目标 `withdrawn/superseded` 返回 `compiled/retracted`。
2. 在固定快照上校验文档叶、scope、必需前提、规则签名与外部前提。失效必需前提记为 `invalid_premise` 诊断并保留在 `required_premises` 中，**禁止从 AND 前提集合删除后缩小复用**。
3. 用最小不动点枚举完整候选支持证书：AND 需全部必需前提齐备；纯无基循环不产生证书，最终无完整路径时返回 `open + circular_support`。禁止在中间 OR 提前只留单条路径，以免丢失后续 AND 组合后的不同 cap 分支。
4. 对每条完整路径按 AND 聚合后施加该路径实际依赖的局部 cap 得 `path_base`：`asserted` 未核验文档路径最高 `supported` 并记 `evidence_asserted`；外部前提路径按最弱 `world_tier` 封顶（W1/W2→`supported`、W3→`assumed`）并记 `external_premise_cap`；纯 verified 文档路径不受外部 cap 污染。路径聚合器必须为每个使路径低于 `closed` 的具体来源累积对应原因缺口，不得出现因 `AND` 聚合得非 `closed` 却无来源 gap 的情况。
5. `base_support = max(path_base(p))`（无完整路径则 `open`），冻结全部达到该值的 `top_base_paths`。图已编译但无完整支持路径时返回 `open + missing_support`，不进入攻击强弱比较。
6. 在 `top_base_paths` 内先用 `certificate_policy` 过滤（如 `allow_external`、`require_all_document_leaves_verified`），再按全序键 `(path_base 降序, 不同 pinned world_ref 数升序, canonical_certificate_hash 升序)` 选唯一 `selected_base_certificate`：
   - `canonical_certificate_hash` 覆盖叶类型与 ID、源锚点、`pinned world_ref`、`rule_id/version` 与完整 AND/OR 推导结构；结构相同者先去重。
   - 若无符合 policy 的 top-base 路径，返回 `selected_base_certificate=null` 并记录 Gate 原因 `no_policy_eligible_certificate`；不得退选较低 base 路径冒充目标基支持。
7. 随后对直接指向本次 `target_id` 的全部未消解 `rebuttal/world_conflict` 统一聚合一次（**PoC 首版该集合只含 `rebuttal`**：`world_conflict` 边被入口拒绝，其计数维度未求值，见 §二 的 `world_conflict` PoC 特化块）：攻击强度取攻击源在同一闭包中、已施加路径 cap 但未做目标攻击降级的 `base` 值，**禁止递归调用攻击源的最终 `assess()`**。唯一判定规则写死为**四分支穷尽且互斥**（顺序固定）：

   ```text
   if base_support == open:                       grade = open                        // 跳过攻击强弱比较
   elif 攻击集为空:                                grade = base_support                // 无攻击不降级
   elif 存在未消解攻击且其强度 >= base_support:      grade = conflicted
   else:                                          grade = downgrade_one(base_support) // 全部弱攻击合计只降一级
   ```

   - 「攻击集为空」分支是**必需**的：否则 `base_support="closed"` 的纯 verified 路径会被空攻击集误降一级（与 AC-MAP-1 的 `closed` 正例冲突）。
   - `base_support == "open"`（步骤 5 的无完整路径分支）时**跳过强弱比较、保持 `grade="open"`**——此时不存在可被反驳的支持主张，而 `conflicted` 是旁路档位，不得由无支持强度的比较产生；但两个未消解攻击计数、冲突证人与缺口**照常产出**。
   - 「弱攻击合计只降一级」是全部弱攻击的**合计**效果，不是每条各降一级。
   - 挂在中间 `reasoning_step` 或证据叶上的攻击在 PoC 首版不在支持图内静默忽略，而是在编译校验时拒绝并返回 `unsupported_attack_target`；它们作为显式未支持测试契约登记。
8. 最后施加 L5 可用性 cap：L5 未编译时仅 `closed → supported` 并附 `not_compiled`（L5 维度）缺口；`supported/assumed/open` 保持有序值，`conflicted/retracted` 不被拉回有序序。

**PoC 特化（`world_conflict`，对冻结 research KT-K72 合同）**：

> **本 PoC 在其评估作用域内不实现世界—文档冲突的攻击强度派生。** 未消解 `world_conflict` 不进入评估图：评估图入口对 `world_conflict` 边显式拒绝并返回 `unsupported_conflict_type`；冲突只在 **run 内治理登记**（`derived/governance/world_conflicts.json`）侧记录（登记动作仍遵守 KT-K72 的 `resolved_by ≠ model` 与不自动选边；**不进 Store、不进 `review_queue`**——该队列仍只KT 视图投影 `proposals/status=proposed`），不进PoC 双叶证书计算、不参与档位判定。此为对冻结 research KT-K72 合同的**显式 PoC 收窄**，不是原合同字面未变。

- **失败语义（必须诚实声明，两条路径分别写死）**：
   1. **图构造错误路径**：评估图中出现 `world_conflict` **边** ⇒ 入口硬拒 ⇒ 该次 `assess()` 返回结构化输入错误 `unsupported_conflict_type`（**不是**伪造的 `open`/`closed`）。
   2. **正常治理路径**（冲突已按 ADR-002 登记、**不在**评估图内）：登记结果以**未消解世界冲突索引**（`unresolved_world_conflicts[]`，逐项含 `conflict_id` / `world_ref` / `target_claim_id` / `registry_version` / `detected_by` / `review_status`）进入 `frozen_snapshot` 的**独立门禁输入**（见 §四）。该索引**不是论证边**：不进入档位计算、不进入第 7 步的攻击聚合、**不进入两个未消解攻击计数**。当 `assess(target_id, …)` 的目标命中该索引 ⇒ 返回结构化输入错误 `unsupported_conflict_type`（含 `conflict_id`）⇒ 该命题**无证书** ⇒ 门禁该命题不可锁 ⇒ 不进 staging、不出 `release/`。
   3. 因此 `world_assisted` 分支在**受未消解冲突影响的目标**上**产不出证书**（fail-closed）；未受冲突影响的目标不受影响。冲突登记本身**不产生** `world_usage_log` 记录（见下）。
- **登记事实源与持久化范围（写死）**：冲突登记的唯一权威落点是 **run 内**治理登记（`derived/governance/world_conflicts.json`，由 ADR-002 决策一 L5 的 world 冲突检测产出、ADR-004 决策四列为 run 内派生对象）；**不进 Store、不新建 Store 目录**，`proposals/` 提案队列与 `review_queue` 也不兼收冲突（`review_queue` 仍只投影 `proposals/status=proposed`）。**代价（已知残留）**：未消解冲突**不跨 run 继承**——后续 run 重新读取 Store 时看不到上一 run 登记的未消解冲突。触发该扩展的条件是「未消解冲突必须跨 run 继承并可被人工处置」，届时须另立 ADR 扩展 Store 合同（本轮不扩）。
- **恒空/未求值字段（保留形状，不删字段）**：`unresolved_world_conflict_count` 首版**结构性恒为 0**（该维度**未求值**，不是「已求值为 0」——未消解冲突以门禁输入形式处理，不进攻击集合）；`conflict_witnesses[]` 的 `world_citation_refs` 首版恒空、`claim_or_world_ref` 永不取 `world_ref`；`world_conflict_unresolved` 缺口类型首版不产出。保留这些字段与 `AssessResult` 顶层键形状是为冻结契约与未来扩展；删除字段属破坏性 DTO 变更，且会连带改写谓词真源的判定式。
- **世界使用审计面**：冲突登记只在治理报告留痕，**不进入** `world_usage_log` 的派生面（该日志由 §五 从 `assess()` 输出的 `world_citations ∪ trace.world_refs ∪ flatten(conflict_witnesses[*].world_citation_refs)` 派生，PoC 首版第三项为空）。冻结合同的措辞是「在回答或论证图 trace 中使用世界条目」才追加使用记录；冲突登记既不进论证图 trace 也不进回答，故不产生记录。本特化显式登记该边界，避免被读成「已登记冲突但使用日志漏记」。
- **已知残留与未来落点**：若将来要在保留「冲突阻断发布」语义的同时支持冲突强度派生，正确落点**不是**把人工授权的强度塞进本 ADR 的纯函数强度比较（那会让「闭合派生的 pre-attack base」与「边上授权的裸档位」两种不可比来源混入同一次 `max_attack` 比较），也**不是**把冲突强度直接写进 `AssessResult`（那会把 DTO 顶层键集合扩大并连带改写消费方），而是**在 Gate 层冻结未消解世界冲突集合**（进入 `GatePolicy` manifest）并作为独立的发布前置条件评估。该扩展须另立 ADR，不得原地改写本文判定式。
- **被否决的选项 b 的完整代价（记录用户裁决依据）**：除上述「两种攻击强度来源不可比」外，选项 b 还要求 PoC **自建一条带授权语义的登记写路径**（谁可写 `attack_base`、如何审核、如何留痕来源与理由、四档枚举校验），以及处理存量边无该字段的迁移口径——这是一整套治理授权机制，与「PoC 只验证层栈与门禁」的定位不相称。

### 三、输出结构、引用与 trace

```text
AssessResult {
  availability,                  // "compiled" | "not_compiled"
  grade,                         // 唯一线上最终档位字段（局部别名 final_grade := grade 仅限伪代码局部变量）
  gaps,                          // Gap{type, target, reason}[]
  citations[],                   // 文档引用分轨（按下方规则确定性生成）
  world_citations[],             // 世界引用分轨（按下方规则确定性生成）
  selected_base_certificate,     // 可为 null
  conflict_witnesses[],          // 参与目标攻击的双方证明摘要（每项字段固定，见下）
  unresolved_rebuttal_count,     // 第 7 步直接作用于 target 的未消解 rebuttal 去重计数
  unresolved_world_conflict_count, // 第 7 步并入同一聚合的未消解 world_conflict 去重计数
  trace                          // 全量校验、失效路径、cap、OR、攻击与选择步骤，稳定排序
}
```

- 序列化 schema 对上述键集合封闭（拒绝同时存在 `grade` 与 `final_grade`、缺 `grade` 或缺两个计数/引用字段的 DTO）。
- `conflict_witnesses[]` 每项字段固定为 `{claim_or_world_ref, role, base, citation_refs, world_citation_refs}`，其中 `role ∈ {support, attack}`、`citation_refs` / `world_citation_refs` 为规范化去重后的引用 ID 数组。**PoC 首版该数组只由图内 `rebuttal` 产生**（`world_conflict` 被入口拒绝），故 `claim_or_world_ref` 恒为 claim ID、`world_citation_refs` 恒空——这是 §二 的 K72 PoC 特化下的恒空字段，不是「漏填」。
- `unresolved_rebuttal_count` 与 `unresolved_world_conflict_count` 由第 7 步**同一个攻击筛选与去重集合**直接产出（来源分别为目标 rebuttal 集与目标 world_conflict 集），GatePolicy 只读取该字段，**不得自行按边类型或文本再数一遍攻击**。PoC 首版 `world_conflict` 集恒空 ⇒ `unresolved_world_conflict_count` 结构性恒为 0（**未求值**，非「已求值为 0」，见 §二 的 K72 PoC 特化）。
- 普通结论的文档 `citations` 只由 `selected_base_certificate.document_leaves` 派生，`world_citations` 只由其实际 `external_leaves` 派生。
- 当序列化 `grade="conflicted"` 或结果包含未消解 `world_conflict` 时，`citations` / `world_citations` 还须并入实际 `conflict_witnesses` 双方的文档引用与世界引用（并集规范化去重），不得只展示支持一方。（PoC 首版后一分支不可达：`world_conflict` 边被入口拒绝。）
- `trace` 包含完整评估诊断，不裁剪成“只含被选证书”；**且必须固定包含 `assessment_input_hash` 与 `proposition_policy_ref`**（策略指纹）——否则两种策略在产出**完全相同**的档位、证书与引用时（如纯文档图上切换 `allow_external`），`H(A_p)` 会相同，门禁将无法检出策略漂移（`trace` 属 `AssessResult` 的一部分，故不新增顶层键）。`trace` 中涉及的所有**已解析** `world_ref` 另由外层收集进使用审计（见 §五）——**含已解析到条目但因过期/撤回/取代而失效的引用**（用途标 `evaluated_invalid`）；只有完全未进入 trace 与证书的检索未命中项不写使用记录。
- 非 `closed` 档位（含 `supported`）均须带非空且类型化的 `gaps`；每个 `Gap` 字段固定为 `{type, target, reason}` 三元，杜绝缺参构造。`availability` 枚举仅为 `compiled | not_compiled`。

### 四、纯函数接口与自包含快照

`assess(target_id, frozen_snapshot, context)` 为纯函数，不读墙钟、不读写 Store/ledger、不调用 LLM。`frozen_snapshot` 内容寻址且至少包含：

- 完整相关论证图（不经过带 `max_depth/max_nodes` 截断的检索子图）与显式 `compiled_target_ids`；
- **未消解世界冲突索引** `unresolved_world_conflicts[]`（逐项 `conflict_id` / `world_ref` / `target_claim_id` / `registry_version` / `detected_by` / `review_status`；来源为 run 内治理登记，见 §二 的 K72 PoC 特化块）。它是**门禁输入**，**不是论证边**：不进入档位计算、不进入第 7 步的攻击聚合、不进入两个未消解攻击计数；仅用于在 `assess(target_id, …)` 命中时返回结构化输入错误 `unsupported_conflict_type`；
- 源锚点校验材料与源哈希、固定 `view_version` 的治理投影、规则注册表投影、固定 `registry_version` 的 world 注册表投影；
- 评估可见范围（scope/permissions 材料）、规则/证书求值器版本。

`context` 显式携带 `view_version`、`registry_version`、`evaluation_time`、`timezone`、`visible_context_hash` 与 `certificate_policy`（**逐命题冻结策略对象**：取值逐字段同源于 ADR-005 §二.1 `required_propositions[]` 中该目标命题对应的策略项，并附 `proposition_policy_ref` 指向该命题）；`result_hash` 仅由规范化的确定性输出计算，不含耗时、墙钟或日志回执。对输入缺字段或快照哈希不符，返回结构化输入错误而非伪造 `open`。**本文 §四 是 `context` 字段集与快照内容清单的唯一真源**，其他文档只引用不另列第二份枚举（避免两处封闭枚举漂移）。

### 五、与 Gate、提交和 world 使用审计的边界

- `assess()` 只输出档位、证书、冲突证人与缺口，不内置是否锁定 design 选择的政策。锁定由 `GatePolicy`（ADR-005）按完整谓词判定。
- `assess()` 不直接写 `world_usage_log`。外层以纯函数返回的 `world_citations ∪ trace.world_refs ∪ flatten(conflict_witnesses[*].world_citation_refs)` 生成规范化使用意图，按 `(assessment_occurrence_id, world_ref)` 聚合成一条记录（多用途放有序 `uses[]`）：
  - `assessment_occurrence_id` 由 run 内评估槽位确定性生成；
  - `usage_id = H(assessment_occurrence_id, world_ref, assessment_input_hash, result_hash)`，其中 `assessment_input_hash` 覆盖 **`target_id` + 规范化 `frozen_snapshot` + 完整规范化 `context`（含 `certificate_policy` 与 `proposition_policy_ref`）+ 评估器版本**（评估时点与时区已在 `context` 内，不另列）；该哈希**必须回填进 `trace`**（见 §三），使策略指纹成为 `H(A_p)` 的一部分。策略变更即形成新的评估输入与新的使用审计键，不复用旧证人；
  - 外层通过原子 `put_if_absent` / outbox 写入并返回 receipt。相同输入槽位重放不增记录；同一缓存结果被新的独立消费事件使用时可记新的消费 occurrence，但不得漏记。
  - 日志写入失败或 receipt 不齐时，外层 Gate 不得锁定或发布；`assess()` 自身从不读取 usage log。
- 任何用于正式提交的评估与门禁决策均绑定 `design_snapshot_hash`；正式图若发生变化（包括 ADR-002 路线 C 产生新候选 attempt，或 staging 状态物化后图哈希改变），旧评估/门禁结果作废，必须以新的 `assessment_occurrence_id` 和当前快照重算（CAS 语义由 PoC 编排提交器执行）。纯函数不保留跨候选 attempt 的可变缓存。
- **`certificate_policy` 的同源绑定与漂移检出**：策略是**评估输入**而非全局配置（`assess()` 不读全局可变配置，策略必须随 `context` 显式传入）。发布路径上由 `GatePolicy` 用**自己 `required_propositions[]` 中的逐命题策略**重跑 `assess`（ADR-005 §一规定门禁只读纯 `assess` 重算结果，§三规定物化后必须按新图重算）。由于 `assessment_input_hash` 已纳入 `context` 全量并回填进 `trace`（§三），**策略不同 ⇒ `assessment_input_hash` 不同 ⇒ `H(A_p)` 不同**（即使两策略产出完全相同的档位、证书与引用）⇒ envelope 自报结果若是在**另一份策略**下算出的，重算哈希必然不匹配 ⇒ 被门禁拒绝。策略漂移即表现为重算不匹配，**不需要**在 `AssessResult` 中另设顶层策略字段（顶层键集合保持封闭不变）。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| A. 双叶 sum type + K68 PoC 特化声明 + 先基支持证人后目标攻击的纯函数流程 | **采纳** | 同时承载文档证据与世界外部前提、保持引用分轨和局部 cap，消除原伪代码顺序歧义且可终止 |
| B. 原 K68 字面不变，外部前提不进证书 | 否决（作为本期 world 主分支方案） | 与 world 模式需要证书档位进入分级门禁的用户目标冲突；世界分支只能退回纯假设草稿 |
| C. 把 `external_premise` 转为 evidence 或合并 citations/world_citations | 否决 | 违反 K68/K70 证据资格与分轨纪律，污染文档证据来源 |
| D. 原样照搬规格伪代码（OR 后全局压档、递归 assess 求攻击档位、截断子图评估） | 否决 | 产生路径污染、相互攻击重入/旁路档位比较和漏反驳升档风险 |

## 后果 / 代价

- **正面**：世界模式与知识库模式可共用同一套证书结构和纯函数评估器；证书选择对调用方 witness policy 可解释且可复现；冲突双方来源和完整 trace 不丢失；外部使用审计与纯函数解耦。
- **负面**：相比 research 标准四元组 `AssessResult`，PoC 返回结构增加了 `selected_base_certificate` 与 `conflict_witnesses`；全图最小不动点枚举在图增大时成本高，且只支持目标级攻击收窄了冲突表达范围。
- **风险与缓解**：
  - 模型或上游伪造核验状态 → 治理投影只接受非空 scope/grounds 且 operator 合法的记录，测试核验记录来源。
  - 大图性能膨胀 → PoC 限制相关图规模并记录节点/路径计数；超出预算返回结构化资源错误，绝不改用截断子图冒充全图等价。
  - 日志重复或漏记 → 使用确定性 occurrence 与规范化唯一键及 `put_if_absent` 原子语义，用重放、缓存命中和写失败测试覆盖。

## Verification（可勾选验收判据）

> 立项后回填 change AC 编号；以下 KT-test-G1–G8 均以离线纯函数测试和黄金快照执行，另配 AST/依赖检查确认 `assess` 模块无 LLM、Store 写入与墙钟调用。

- [ ] AC-MAP-1（KT-test-G1 双叶与 OR 隔离）：同一主张分别具备全 verified 纯文档、W1/W2、W3 三条独立路径且 L5 已编译无攻击时，分别得 `closed/supported/assumed`；W3 不污染纯文档路径，文档与世界引用严格分轨，W1/W2 是否可锁只由后续 GatePolicy 决定。
- [ ] AC-MAP-2（KT-test-G2 AND 不缩小与未编译区分）：一条 AND 含过期 W1、另一条含 W3、另有完整纯文档路径时，过期只使所属 AND 整路失效且 `required_premises` 未被删改，纯文档路径为 `closed`；L3 或目标未编译为 `not_compiled, grade=None`，已编译无完整路径才为 `open`。
- [ ] AC-MAP-3（G3 环与排列确定性）：纯循环为 `open+circular_support` 且不自举；旁挂独立完整路径时结果不受循环污染；对同一图随机打乱节点/边声明顺序，多次运行的 grade、证书、gaps 与 trace 字节一致。
- [ ] AC-MAP-4（G4 攻击聚合与双方引用）：**四分支各一断言**——①无攻击且纯 verified 文档路径 ⇒ `grade="closed"`（**不被空攻击集误降级**）；②两条较弱未消解反驳合计只降一级且输出非空 gaps；③一条强度不低于 `base_support` 的反驳使结果为 `conflicted`，双方 `conflict_witnesses` 及其引用全部出现在输出引用汇总中，且 `conflicted` 不被后续 L5 cap 改写；④**open-base 反例**：目标无任何完整支持路径（`base_support="open"`）且存在一条攻击源同样无完整路径的未消解反驳时，断言 `grade="open"`（**非** `conflicted`）、`unresolved_rebuttal_count == 1`、`unresolved_world_conflict_count == 0`（**未求值**，非「已求值为 0」）、`conflict_witnesses` 与缺口照常产出。
- [ ] AC-MAP-5（G5 策略感知选证人）：`asserted` 文档 supported 与 `verified` 文档+W1 supported 并列时，`require_all_document_leaves_verified` 策略选择后者而禁外部策略选择前者；同前提不同 `rule_version` 的两条路径得到不同证书哈希且最终选择唯一；无合规 top-base 证人时返回 null 而非退选低档路径。
- [ ] AC-MAP-6（G6 状态投影与 L5）：asserted-only 路径最高 `supported` 且带 `evidence_asserted`；追加合法核验记录后新 `view_version` 可提升且旧快照重放结果不变；L5 未编译不出 `closed`，L5 已编译切换与冲突旁路档保持规则一致。
- [ ] AC-MAP-7（G7 纯函数与审计原子性）：静态扫描/运行探针确认 `assess` 不访问墙钟、Store、日志或 LLM；单次使用两个 `world_ref` 的评估在相同 occurrence 重放两次后每个 `world_ref` 恰一条记录；模拟日志写失败时外层 receipt 校验必失败，独立消费 occurrence 不被错误合并。
- [ ] AC-MAP-8（G8 入口拒绝与 DTO/Gate 字段一致性）：图中混入 `hypothesized`、premise/citation 指向 proposal ledger、挂载中间节点攻击、混入 `world_conflict` 边或截断快照哈希不符时均返回规定结构化错误；快照输入不完整时不产生伪造 `open/closed`。增加 `AssessResult → GatePolicy` 黄金 DTO 测试：线上 JSON 仅含 `grade`（无 `final_grade` 别名）并显式含 `citations/world_citations/unresolved_rebuttal_count/unresolved_world_conflict_count`，多字段并存、缺字段或调用方自行重数攻击导致不一致均被 schema/重算检查拒绝。**两个 `world_conflict` 反例**：①图中直接混入 `world_conflict` 边 ⇒ 入口返回 `unsupported_conflict_type`、**无 `AssessResult`**（错误路径不产出 DTO，门禁不得构造计数字段）；②图内**完全无边**、但 run 内治理登记存在命中该目标的未消解冲突索引项 ⇒ `assess` 对该目标返回 `unsupported_conflict_type`（含 `conflict_id`）、**同样无 `AssessResult`**、该命题无证书、门禁不可锁、不进 staging 且 `release/` 不存在。**「恒 0 / 未求值」只在成功路径断言**（错误路径没有 DTO 可断言）：在同一快照中另设一个**未命中索引的纯文档控制目标**，其成功 `AssessResult.unresolved_world_conflict_count == 0` 且标「未求值」；并在无其它世界使用的夹具中断言**仅登记冲突不产生 `world_usage_log` 记录**。**策略通道断言**：在 AC-MAP-5 的双路径夹具上，同一快照在两种 `certificate_policy`（允许外部 vs 禁止外部）下得不同 `selected_base_certificate` 且各自可重放；另构造**策略不同但档位、证书、引用完全相同**的纯文档图反例，断言两者的 `assessment_input_hash` 与 `H(A_p)` **均不同**、门禁拒绝由另一策略产生的 envelope 结果；同 `(occurrence, world_ref)` 在**同一策略**下重放 ⇒ `usage_id` 不变且记录不增；在**不同策略**下 ⇒ `usage_id` 不同（旧审计键不被复用）。
