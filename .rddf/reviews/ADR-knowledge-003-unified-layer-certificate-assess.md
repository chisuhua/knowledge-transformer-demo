# 审稿报告 · ADR-knowledge-003-unified-layer-certificate-assess

## 1. 结论与版本指纹

- **受审对象**：`docs/adr/ADR-knowledge-003-unified-layer-certificate-assess.md`
- **审稿档位**：`arch`
- **当前 Status**：`Draft`（按用户要求保留）
- **oracle 最终结果**：`APPROVE`（标准复审轮）
- **critic 第 1 轮判定行原文**：
  - `# 审查结论：APPROVE_WITH_CONDITIONS`
  - `mergeable: yes`
  - `scope_exceeded: false`
- **版本指纹与审稿后差异证明**：
  - critic 评审时 SHA-256：`2162a154bb20fa37a8c648acc2bf88b93ca88da3520a152eb695f6763ca02dab`
  - 当前落盘 SHA-256：`e43e92717c7f801fd088c8e6403d6110a22b68963cf318c1675c8e910d24a94f`
  - 回代验证：仅还原元数据 `审稿报告` 指针占位行后哈希与评审时哈希一致（`True`），决策正文零改动。

## 2. 意图检查点与 oracle 轮次记录

- **意图来源**：用户在 Unified PoC 总体问题中确认世界知识参与首期编译并进入分级门禁（因此 K68/K71 证书叶冲突必须本期解决），并选择未审核模型提议独立通道不进 `assess`。metis 曾提示 K68/K71 不应扩成大重构、只需 PoC 受限双叶与 K71 封顶；architect 在 prompt 选项中一次误述“未审核提议封顶 assumed”后，已主动向用户指出 K45/K60/K68 禁止 hypothesized 入图并经用户确认改为“独立假设通道不进 assess”。
- **oracle 第 1 轮（提案级审查）**：`判定: REJECT`。7 项 P0：K68 特化未明写、聚合顺序/攻击递归/旁路档歧义、trace 只留被选证书与冲突引用冲突、选证人非全序且不感知 policy、Gate 只查 min_grade 放走私冲突、快照非自包含、usage log 范围与幂等键不全。
- **oracle 第 2 轮（标准复审，只验 P0 闭合）**：`判定: APPROVE`。逐行确认 7 项 P0 全部闭合（`ADR-003:35-52,56-68,63-84,98-103`、`ADR-005:45-66`、`unified-layer-poc-predicates.md:71-79,104` 等），未引入第二算法真源。非阻塞观察：`grade` 与 `final_grade` 命名需统一、`citations/world_citations` 显式入结构。
- **oracle 后同步说明**：在随后 ADR-002 oracle 提出 B4 后，architect 对 ADR-003 做了序列化字段收口（补显式 `citations/world_citations/unresolved_rebuttal_count/unresolved_world_conflict_count`、严格封闭 DTO 禁止 `final_grade` 别名、计数由第 7 步同一集合输出）及两处交叉说明（`RuleBinding` 回执只能作中间 reasoning_step、路线 C 新 attempt 以新 occurrence 重评）。这些增量已明确写入 critic 上下文并由 critic 对**评审时完整文本**审查（critic 0 BLOCKER）。因 oracle 复审已 APPROVE 且预算规则限制不为非决策同步再开常规 oracle，本轮未额外申请 oracle 重审；在 ADR 转 `Proposed`/`Accepted` 前，若用户希望消除这一程序间隙，可批准一次仅核对上述 DTO 增量行的 oracle 确认。

## 3. critic 第 1 轮完整誊写

profile: arch
# 审查结论：APPROVE_WITH_CONDITIONS
mergeable: yes
scope_exceeded: false

## 1. 必须修复 (BLOCKERS)

无。已核查的契约面：ADR-002（路线 C 重评/occurrence、L3<0.5 ⇒ `not_compiled`，ADR-knowledge-002:58,119）、ADR-004（`world_usage_log` 仅外层 `put_if_absent` 写、governance verified 需非空 scope/grounds，ADR-knowledge-004:41,44,108）、ADR-005（DTO 消费 `grade`/两计数/`selected_base_certificate`，ADR-knowledge-005:56-59）、谓词真源 UL5 §3.2（unified-layer-poc-predicates.md:97）、冻结 research 对照（K68 knowledge_transformer_architecture_v3.md:1279；world_knowledge_spec.md:159 确认 external_premise 叶冲突框架属实；argument_graph_spec.md:222-231 伪代码缺陷描述属实）。未发现与已签批 ADR 的冲突、缺备选/回滚（选项对比表 ADR-knowledge-003:114-121，回滚单位由 ADR-002:98 覆盖）、自相矛盾至不可判，或伪决策。K68 PoC 特化已显式声明（ADR-knowledge-003:35）且与 ADR-002「PoC 作用域特化、不改冻结文本」的同构做法一致（ADR-knowledge-002:28,69-73），不构成未走流程冲突。代码事实核查通过：仓内无 research `assess`（仅 `workflow-transformer/design/mk.py:62` 的同名无关函数），「新建参考实现」表述诚实。

## 2. 应该修复 (SHOULD_FIX)

- ADR-knowledge-003:63 `certificate_policy` 的输入通道未定义 — §二.6 的策略过滤（`allow_external`、`require_all_document_leaves_verified`）直接决定 `selected_base_certificate`、citations 分轨与 G5 验收，但 §四 的纯函数签名 `assess(target_id, frozen_snapshot, context)`（:96）与快照/context 内容枚举（:99-100）均未声明该策略的携带位置，:109 的 `assessment_input_hash` 覆盖清单（图/视图/规则/时点/评估器版本）也不含策略。而 ADR-005:53 将这两个字段定义为 GatePolicy manifest 的**逐命题**字段 — 同名不同处、未绑定同源。实现方只能猜「放 context 还是快照」，且影响 usage_id 的稳定性。这是决策内自含快照声明与策略相关输出之间的接口缺口，建议：显式声明 `certificate_policy` 为逐命题冻结输入（落在 context 或快照之一）、纳入 §四 自包含清单与 `assessment_input_hash` 覆盖、并写明其取值同源于 ADR-005 §二.1 的逐命题字段。值得改但不阻断（「至少包含」的开放措辞使其可多种方式满足，不构成文本自相矛盾）。
- ADR-knowledge-003:62 vs :66 无完整路径时的攻击比较二义 — 步骤 5 明写「无完整支持路径时返回 `open + missing_support`，不进入攻击强弱比较」；但步骤 7 字面规则「max_attack >= base_support ⇒ conflicted」在 base=open 且攻击源 base 亦为 open（同样无完整路径）时成立 ⇒ `conflicted`，与步骤 5 的显式结论冲突。两个读取都可实现（步骤 7 例外 carving 未写明），且 G4（:139）没有 open-base 反例覆盖。建议在步骤 7 显式写明「base_support=open 时跳过比较、保持 open（计数与证人照常产出）」，并给 G4 补一条该案例断言。不判 BLOCKER：步骤 5 已对该情形给出显式结论，仔细阅读可裁决。
- ADR-knowledge-003:66 world_conflict 的攻击强度未定义 — 步骤 7 规定攻击强度取「攻击源在同一闭包中的 base 值」，该定义对 rebuttal（图内节点）可计算，但 K72 的 world_conflict 是「世界条目 ↔ 文档 claim」的边（world_knowledge_spec.md:60、argument_graph_spec.md:144）：当冲突对方是世界条目时它不是图内支持节点、无 base 可取。冻结 research 伪代码用的是边携带的 `grade_of(wc.attack)`（argument_graph_spec.md:224），本文改为节点 base 却未给 world 分支的替代口径。目标含未消解 world_conflict 的档位计算因此不可确定实现。建议写明 world_conflict 的强度来源（如取对方文档 claim 的 base，或显式登记 PoC 特化口径）。G4/M9（ADR-knowledge-005:107）均未覆盖纯 world_conflict 的强度分支。

## 3. 建议 (NITS)

- ADR-knowledge-003:80 `conflict_witnesses[]` 仅描述为「双方证明摘要」，未列字段构成；schema 封闭（:87）只锁顶层键。实现时可再细化，不阻断。
- ADR-knowledge-003:91 「trace 中涉及的所有**已解析** world_ref」未明确失效（过期/撤回/取代）但已解析到条目的引用是否进使用审计；按 §五 :107 的 `trace.world_refs` 并集口径大概率包含，建议一句话澄清。

## 4. 验证建议

- （推断，未验证）黄金快照反例：目标无任何完整支持路径 + 一条未消解 rebuttal（其攻击源同样无完整路径）→ 断言 `grade=open + missing_support`、两计数非空、非 `conflicted`（覆盖 SHOULD_FIX 第 2 条）。
- （推断，未验证）纯 world_conflict 夹具（无 rebuttal 边）：目标为文档 claim、对方为 active W2 条目 → 断言步骤 7 有确定强度口径与 `conflicted`/降级结果（覆盖 SHOULD_FIX 第 3 条）。
- （推断，未验证）同快照、不同 certificate_policy 两次调用 → `selected_base_certificate` 不同且各自可重放；并把策略纳入 `assessment_input_hash` 后验证同 `(occurrence, world_ref)` 的 `usage_id` 跨策略变更稳定（覆盖 SHOULD_FIX 第 1 条）。
- 交给 build/verifier 常规项：G1–G8 按本文 Verification 执行；AST 守卫确认 assess 模块无 LLM/Store 写/墙钟调用。

## 4. SHOULD_FIX 处置与 planner 落地前强制收口项

按预算规则不触发返工与复审，放行当前 `mergeable: yes` 文本。但下列 3 条涉及确定性算法输入/真值分支，**必须在实现编码前落进 change `design.md` 与 AC**（建议 planner 原样吸收以下具体口径；若涉及改变证书聚合政策方向，应由用户确认后补一次窄 ADR 文本修订）：

1. **`certificate_policy` 输入通道（建议定案）**：由于 `assess(target_id, ...)` 按单一目标调用，在 `context` 中新增显式字段 `context.certificate_policy`（值逐字段复制自 `GatePolicy.required_propositions[]` 中该目标命题对应的策略对象）及 `context.proposition_policy_ref`；同时列入 §四自包含快照/context 清单，并把规范化 `certificate_policy` 哈希纳入 `assessment_input_hash`（从而改变 witness policy 形成新的评估输入与新的 usage 审计键，不复用旧证人）。`assess` 不读全局可变配置。
2. **`base_support == "open"` 的攻击分支（建议定案）**：在步骤 7 明写“若 `base_support == "open"`（步骤 5 无完整路径分支），跳过 `max_attack >= base_support` 比较并保持 `grade="open"`，但仍照常计算并输出两个未消解攻击计数、冲突证人及缺口；G4 增加 `open-base + open-attack` 反例断言为 `open` 而非 `conflicted`”。
3. **`world_conflict` 攻击强度口径（须明确选定一种，不得留双解）**：建议 PoC 显式规则：若 world_conflict 边关联了已编译的反驳 `reasoning_step/claim` 节点，则取其同一闭包 pre-attack base 值；若对方仅为无推导节点的 `world_ref` 条目，则用该冲突登记中经确定性规则/人工审核写入的显式 `attack_base` 字段（取值限有序四档，登记时校验来源与理由，缺省不得默认为 closed），并在 trace 记 `attack_strength_source`。更保守的简化方案是首版**不支持 `world_conflict` 边进入评估图**（与中间节点攻击一样在入口显式报 `unsupported_conflict_type`，world 冲突只做登记报告、不进证书计算），若选择简化方案可彻底消除无节点强度来源缺口。**请用户在 planner 定稿前拍板采用“显式 `attack_base` 字段”还是“首版显式不支持 world_conflict 进图”。**
4. **NITS 收口**：`conflict_witnesses[]` 每项字段在 schema 阶段定为 `{claim_or_world_ref, role: support|attack, base, citation_refs, world_citation_refs}`；`trace.world_refs` 明确包含 trace 中已解析但因过期/撤回/取代而失效的世界条目引用（用途 `uses[]` 标 `evaluated_invalid`），只有完全未进入 trace/证书的检索未命中项不写使用记录。
5. **程序间隙**：上文 §2 说明的 oracle 后 DTO 同步行已通过 critic 0 BLOCKER；若用户要求 ADR 转 Proposed 前严格满足“最终字节均经 oracle 看过”，可在用户批准下一次窄核验预算时一并核对本节修订后的最终文本。
