# 审稿报告 · ADR-knowledge-002-unified-layer-poc-architecture

## 1. 结论与版本指纹

- **受审对象**：`docs/adr/ADR-knowledge-002-unified-layer-poc-architecture.md`
- **审稿档位（review_profile）**：`arch`
- **当前 Status**：`Draft`（按用户指令“起草 4 篇 Draft ADR”保留，未擅自转 Proposed/Accepted）
- **oracle 最终结果**：`APPROVE`（见下方轮次记录）
- **critic 第 1 轮结果（判定行原文）**：
  - `# 审查结论：APPROVE_WITH_CONDITIONS`
  - `mergeable: yes`
  - `scope_exceeded: false`
  - `BLOCKERS`：无
- **版本指纹与审稿后差异证明**：
  - critic 评审时文件 SHA-256：`32154db35adb1c42818760b7fe52c6c2df4498a4a4727c14877e96f772800fb7`
  - 审稿报告落盘后文件当前 SHA-256：`b55bbab4e7658f235aa3dd5222c7b5d77487d8d015157027bd5fc39996ec442f`
  - 机械核验：仅把元数据 `审稿报告` 一行替换为原占位行后，SHA-256 回代值与评审时哈希完全一致（`True`），证明决策正文零改动。

## 2. 意图检查点、metis 与 oracle 前置记录

### 意图检查点（用户裁决记录）

本组 ADR 动笔前，对仅靠模型不能假设的用户意图逐项通过 `question` 工具确认，用户明确选择了：

1. 层数口径：L0 为 research L0（结构解析与输入冻结网关）+ L1–L6 六层处理；保留七维 Gate 与七位能力位图。
2. 知识库约束方式：分层组合（冻结候选/逐字引用 + 确定性规则/shape 硬校验 + 支持档位参与锁定/发布门禁）。
3. 世界知识来源与未审核模型提议：注册表 + 模型提议；随后确认未审核提议走独立假设通道不进 `assess`、只可出草稿，审核入 `world/` 后作为正式外部前提。
4. 门禁强度与草稿：分级门控；门禁不通过不锁正式 CHOICE/不产正式 handoff，用户选择“隔离草稿沙箱完整投影”。
5. 重构与融合深度：新起 PoC 目录做编排重构 + 适配器（不改写原 example harness 主流程）；“控制骨架统一 + 双类型对象流”；“层职责子集 + 共享 Block 骨架”。
6. 约束可证伪与范围裁决：预注册跨模式差异矩阵；发布采用 **example 同级终态链**且 `s7_release=not_evaluated`；自动运行采用诚实委派策略状态；扩展最小权威 Store、派生图在 run 内可重建。
7. `ADR-knowledge-001`：用户允许作历史或部分保留；本稿采用“legacy 域继续有效 + PoC 作用域部分扩展/取代”，保留候选冻结、引用结构接地与语义盲区纪律。
8. U3=A：`docs/research` 原导入快照冻结不改；闭环验证采用用户确认的**路线 C**（有界重编译主环 + 知识变异保护环 + 真实 LLM E2E 表现对照）。

### metis（材料，非判据）

调用 1 轮 metis 对目标做 gap 分析，产出六节参考材料。关键采纳项：旧十题/玩具 QA 语料与 design 业务语境需配对；未审核提议隔离与门禁空真；草稿与发布物理隔离；prompt 可见性与宿主文件读隔离区分；预注册跨模式差异矩阵。其中属于用户权威的问题全部回到上方意图检查点询问用户，不把 metis 猜测当用户意图。metis 无判定行（属正常契约）。

### oracle 轮次与预算例外留痕

1. **提案前意图咨询/预审阶段**：独立 oracle 曾对本方向原始提案给过 `判定: REJECT`（针对当时未闭合的 Store/草稿/RuleBinding 等提案，不是否决融合方向）；随后用户补齐意图并明确新 PoC 目标。
2. **本篇 ADR-002 正式 Draft 第 1 轮（oracle 初审）**：判定行 `判定: REJECT`，提出 5 项 BLOCKER（B1 候选 `pending/proposed` 物化链与 author 回退、B2 `approved_by` 多 ADR 逃逸、B3 Gate 阈值与 capability bit 映射、B4 `grade/final_grade` 与攻击计数字段不一、B5 `D-WORLD-PROPOSE` 位置与生成即污染）+ 非阻塞回滚/prompt API 建议。
3. **本篇 ADR-002 第 2 轮（标准 oracle 复审）**：判定行 `判定: REJECT`，确认 B1–B5 已闭合，仅剩路线 C “预门禁成功后 staging 失败”的三终态链根落在 `QUARANTINE.json` 未闭合。
4. **合并极窄预算例外（用户显式批准）**：用户批准一次合并 oracle 调用只核验 ADR-005 第 30 行补丁与本篇 staging 失败三终态补丁。该次 oracle 判定行原文 `判定: APPROVE`，明确核验项②闭合（引用 `ADR-002:120`、`ADR-004:98-101`、谓词真源 `:87,89` 及两处 AC/反例），`### 下一步` 原文：“将核验项 ①、②对应的 ADR-005 与 ADR-002 oracle 保留 BLOCKER 均标记为闭合；本轮无需进一步文档补丁。后续按既有 AC 执行实现与测试即可，本判定不代表 PoC 实现或测试已经执行。”

## 3. critic 第 1 轮完整誊写

> 以下判定与 findings 按 critic 输出誊写（仅去掉工具外层包装）。

profile: arch
# 审查结论：APPROVE_WITH_CONDITIONS
mergeable: yes
scope_exceeded: false

## 1. 必须修复 (BLOCKERS)

未发现 arch 档四类 BLOCKER。核对范围与结论如下：

- **与已签批 ADR 冲突**：`ADR-design-011`（Accepted）的实质禁令（`workflow-transformer/` 禁新增 E2E 运行时代码、`compiler/` 边界、投影/不变量单实现、`domains/**` 无 `.py`）均未被放宽——`ADR-knowledge-002:93-94` 明确不放宽二者禁令并把单实现纪律延伸到 `poc/`；运行产物按 `:97` 全部落 `compiler/runs/`，与 011 §3/§4 的 run 目录纪律一致。代码前提抽查属实：`graph.schema.json:186,264`（CHOICE `status` 必填、引用 `choiceStatus`）、`project.py:176-199`（取 `recommendation.option`、多 P7 阻断、推荐非 option id 阻断）、`handoff.py:67`（取首个 ADR `approved_by`）、`check_handoff.py:82`（J4 至少一条 accepted）——`§6.1` 物化链与 ADR-005 §三对这些事实的应对（补 `pending/proposed+self` → staging 物化 `defaulted/accepted+self` → 按新图重算）与字段枚举相符，未冻错契约。
- **取舍/回滚**：`:122-129` 选项表覆盖 A–D 四案并给出否决理由；`:131-139` 有独立后果/代价章；`:98` 回滚单位原子且禁止删除 append-only Store 历史；`:141-154` Verification 为前瞻可勾选判据（非实测日志）。
- **路线 C 闭环自查**：三终态链根（`ADR-002:120` ①draft/②release/③quarantine）与 `ADR-004:95,100-101`、UL4 §3.4（predicates `:87-90`）一致，quarantine 中 `loop_stop_reason` 保持 `publishable_candidate_found` + 独立 `staging_failure_reason` 的正交表达在四处表述一致；失败指纹三键且不含 candidate_hash（`:120`）语义可判；`T` 四集合并集（`:86`）与 UL1.4（predicates `:47`）、AC-MAP-9、ADR-005 §一 `hypothesis_channel` 一致；停机枚举五值（`:120`）与 UL4.2 的 draft 侧 `loop_stop_reason != publishable_candidate_found` 约束相容。未发现把未决问题写成已决的伪决策（`s7_release=not_evaluated`、语义盲区、双层矩阵分母「不在 ADR 虚构」均为显式收窄）。

## 2. 应该修复 (SHOULD_FIX)

- **`ADR-knowledge-002:10,93` — Extends `ADR-design-011` §1 缺少对 011 侧的修订留痕**。`ADR-design-011:152` 明文：「审稿预算已耗尽……不触碰任何判据的松紧；若日后确需改判据，须另获用户批准开新一轮审稿」，且本仓先例（011 元数据 `:15-16` 两条「用户裁决」）把对 Accepted ADR 目录清单的窄扩展（`compiler/kernel/prompt/`、`domains/prompts/`）以**落进 011 自身元数据的用户裁决条目**方式登记。本 ADR 在 `:21-27` 记录了用户对本 ADR 自身范围的逐项确认，但没有把「向 011 §1 唯一清单增补顶层 `poc/` 实验根」登记为对 011 的经批准窄修订——只读 011 的实施方会看到 `poc/` 在「唯一清单」之外。改法（不阻断合并）：在本文元数据或决策五补一条显式登记「经用户批准对 ADR-design-011 §1 的窄扩展（日期/范围），不放宽其禁令」，或将该裁决条目补进 011 元数据，使修订链可审计。
- **`ADR-knowledge-002:107` — `preselection_policy` 偏离 `recommendation.option` 时与 staging 四元组的关系未裁决**。§6.1.2 允许「由显式策略从有效候选确定（默认绑定 `recommendation.option`）」，而 `ADR-005:65` 强制 staging 四元组 `proposed_option == recommendation.option == chosen == selected_as` 且「不支持推荐 A 但锁 B」。若某显式策略选中非推荐候选，该候选**必然**死在 staging——文档未说明这种策略是首版禁止（应配置期拒绝）还是允许但注定失败。实施方无法据此决定是否要实现策略偏离分支。建议补一句：首版 `preselection_policy` 的合法取值空间是否退化为「必须绑定 `recommendation.option`（或其非法 ⇒ `no_preselected_option`）」。
- **`ADR-knowledge-002:85` 与 `:153`（AC-MAP-9）— 干净分支必要条件漏列 `injected` 维度**。`:85` 的干净分支条件枚举为「`D-WORLD-PROPOSE` 调用次数为 0 且 proposal 写/读事件均为空」，但 `:86` 的 `T` 并集含 `injected_proposal_hashes`，UL1.5（predicates `:48`）要求干净分支 `T=∅`。按 `:85` 字面实现干净分支正断言会漏掉「零生成/零写/零读但 prompt 注入了提议内容」的分支（该分支会被 `:86` 重分类为 hypothesis_draft，行为仍安全，但正例断言弱于真源）。建议把 `:85` 与 AC-MAP-9 的干净分支条件改为引用 `T=∅`（或补 `injected_proposal_hashes=∅`），与 UL1.5 对齐。

## 3. 建议 (NITS)

- **`ADR-knowledge-002:79`**：「沿用实际映射到的 research `C1/C2/C5/C6/C10` 等位置」的「等」使知识平面枚举在 ADR 层开放；虽 `:80` 已声明「映射关系在运行 manifest 中固定」，建议改为「封闭枚举以 manifest 为唯一真源」的明确句式，避免 AC-MAP-6 的 `C*` 判定口径在实现期再解释。
- **`ADR-knowledge-002:56`**：L1 行「相应新抽取范围 bit=false」与「`capability_bitmap` 恒为七位」（`:36`，每层一位）的粒度措辞略有张力（一位如何同时表达「确定性范围已编译、模型抽取范围未编译」）；按 `:63`「任何必需候选全部失败 ⇒ bit=false」的收口可唯一解读，但建议把 L1 行措辞统一为「该层任一所需目标范围失败 ⇒ 层位 false」。

## 4. 验证建议

- （推断，未验证）staging 图直接物化 `accepted/defaulted` 后跑原 example 同级链：已 grep 确认 `check_ledgers.py` 中无 `status/G1/G2/accepted` 引用，但请实跑一次「手工物化状态的合法候选图 → validate → project → check_artifacts → ledger → check_ledgers → handoff → check_handoff」全链，确认无任何一步要求状态迁移来自 G1/G2 内核事件（若要求，则 `§6.1.5` 发布路径会死在原生命令而非知识门禁）。
- 按 AC-MAP-3 构造 L3 Gate=0/0.3/0.49/0.5 夹具与 AC-MAP-10 的两个 staging 失败定向反例，验证判据可执行性（属 planner 立项后 verifier 范围）。
- 对本组四 ADR + predicates 做一次交叉一致性脚本核对之外的**人工**抽查：`ADR-002:120` 三终态字段集 vs `ADR-004:95,100` vs UL4.2/3.4 的字段名逐一对齐（`candidate_attempt_chain_hash`/`loop_stop_reason`/`staging_failure_reason`/`handoff_publishable`），确认无字段名漂移（本轮人工抽查一致）。

## 4. 对上述 critic 验证建议 1 的实跑回应（architect 只读沙箱验证）

**critic 标注“推断，未验证”的第一项已由 architect 在系统临时沙箱补跑**（未修改仓库代码或夹具）：

- 沙箱目录：`/tmp/opencode/uls-chain-check-x11nnm6_`（位于 AGENTS.md 指定的 `/tmp/opencode/`）。
- 源夹具：只复制现有 `workflow-transformer/design/sample/graph.json` 与 `workflow-transformer/design/case/graph.json` 到临时目录，调用未修改的原脚本并设 `PYTHONDONTWRITEBYTECODE=1`。
- 结果：
  1. pre-gate 模拟（CHOICE 改 `pending` 并去 `chosen`、ADR 改 `proposed`/`approved_by=self`）：通过域 `validate_structure`（`fails=0`，退出码 0）。
  2. staging 委派物化模拟（CHOICE `chosen` 对齐 `selected_as` 候选且 `status=defaulted`、ADR `status=accepted, approved_by=self`）：`sample` 与 `case` 两组都完整跑通 `validate.py → project.py → check_artifacts.py → ledger.py → check_ledgers.py → handoff.py → check_handoff.py` **7/7 退出码 0**，`handoff.json.approved_by == "self"`。
- 结论：现有 example 同级终态脚本链**不要求** `defaulted/accepted` 必须来自 G1/G2 事件，ADR-002 §6.1.5 与 ADR-004 staging 发布链在现有脚本上可执行（仅限 example 同级链，不代表 S7 已通过）。这只是对既有原域脚本可接合性的沙箱验证，**不代表 Unified PoC 已实现或通过测试**。

## 5. SHOULD_FIX / NITS 处置（按预算规则不触发返工，交立项前吸收）

按“只有 BLOCKER 触发返工与复审”的规则，本篇 `mergeable: yes` 直接放行并保持已审正文哈希。下列条目**必须在 planner 起草 change `design.md`/AC 或下一轮经批准的窄修订中吸收，不得在实现时自行猜解**：

| 来源 | 建议落点与推荐吸收口径（供 planner 采用） |
|---|---|
| SHOULD_FIX-1（011 修订留痕） | 在下一次变更批次前，由用户确认是否按本仓先例在 `ADR-design-011` 元数据补一条“用户裁决：允许 `poc/unified-layer-stack/` 作为有界实验根（2026-12-24），不放宽其余目录/单实现禁令”的窄扩展记录；改 011 元数据属于对 Accepted ADR 的补充登记，需用户显式确认后由 architect 落盘。若不在 011 落字，至少 planner 的 proposal/design 必须显式引用本条用户裁决与本报告。 |
| SHOULD_FIX-2（`preselection_policy` 偏离四元组） | 首版建议直接收敛为：`preselection_policy` 只绑定 `recommendation.option`（非法则 `no_preselected_option`，不进入正式 L5），去掉“显式策略选非推荐候选”的空转分支。 |
| SHOULD_FIX-3（干净分支漏 `injected`） | 干净分支正断言统一写为 `T = ∅`（包含 `injected_proposal_hashes=∅`），与 UL1.5 完全同一口径。 |
| NITS（`C*`“等”字、L1 层位粒度） | 在 `design.md` 固定封闭 `C*` 映射枚举（manifest 为唯一来源）；L1 位图条件统一写为“该层任一所需目标范围未满足即层位 false”。 |
