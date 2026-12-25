# ADR-knowledge-005 · Unified Layer PoC 分级 Gate、UL 谓词与验证矩阵

## 元数据

| 项 | 值 |
|---|---|
| Status | **Draft** |
| Date | 2026-12-24 |
| Author | architect session |
| Parent | `ADR-knowledge-002-unified-layer-poc-architecture`（Draft）、`ADR-knowledge-003-unified-layer-certificate-assess`（Draft）、`ADR-knowledge-004-unified-layer-store-lifecycle`（Draft） |
| 关联 change | `unified-layer-stack-poc`（**已实施并归档** 2026-12-24；归档目录 `openspec/changes/archive/2026-12-24-unified-layer-stack-poc/`；**单 change 不拆分**，见 improvement `.rddf/improvements/unified-layer-stack-poc.md` D7） |
| AC 映射 | 待 planner 立项后回填 change AC 编号 |
| 审稿报告 | 第 1 轮：`.rddf/reviews/ADR-knowledge-005-unified-layer-gate-verification.md`；**修订轮：`.rddf/reviews/ADR-knowledge-005-unified-layer-gate-verification-revision-review.md`**（oracle 3 轮，含 1 轮极窄闭合确认 + critic 1 轮；修订轮 BLOCKER 已逐条闭合并经 oracle 复审确认闭合；当前保持 Draft 待用户决定转 Proposed） |
| 关联谓词真源 | `docs/architecture/unified-layer-poc-predicates.md`（草案，唯一判定式真源） |

## 背景与问题

本 PoC 的最终产出不是一句文档问答，而是带设计图、设计产物和可选 `handoff.json` 的编译结果。要证明“知识确实约束了编译”而不能只多产出一份报告，门禁必须绑定精确的选项身份、预注册义务全集和原域检查结果，同时保持物理发布原子性。

代码核实给出三个硬约束：

- `CHOICE.status` 枚举为 `pending | user_chosen | defaulted`，普通 `validate()` 的 I5 并未完整核对 `chosen` 属于 `options`；`project.resolve_arch_selection`（`project.py:176-199`）取 `recommendation.option`，候选归属又由 `selected_as/rejected_in` 决定。
- `CHOICE.chosen/status` 与 `ADR.status` 在正式域清单中为 kernel-only，`check_handoff.py` J4 要求至少一条 ADR 为 `accepted`；`ADR.approved_by` 枚举仅为 `human | self`。
- 原生 S7 需要完整 E2E-G1/E2E-G2 事件台账、快照与 I12–I14；当前 `examples/design-e2e` 明确只覆盖 example 终态链，不覆盖 E2E-G1/E2E-G2/S7。

用户已明确选择：发布对齐 **example 同级终态链**、明确标 `s7_release=not_evaluated`；自动运行采用**诚实委派策略状态**（不伪造 `user_chosen` 或 `human`）；以**预注册跨模式差异矩阵**证明约束有效；验收保留语义盲区，不用词面代理伪机判。

## 决策

**唯一决策**：Unified Layer PoC 采用纯函数、按预注册义务全集计算的 `GatePolicy` 驱动一个全有或全无的发布单元，以诚实委派策略写正式锁定/接受状态，通过 staging→原子 release 产出 example 同级终态 `handoff.json`，并以分离的 `UL1–UL6` 跨域谓词真源与双层验证矩阵作为验收依据。

### 一、权威运行包络 `UnifiedRunEnvelope`

`UnifiedRunEnvelope` 是 canonical JSON 证据投影（带完整 SHA-256 `envelope_hash`），至少包含：

- `schema_version`、`run_id`、`mode`（`baseline | kb_constrained | world_assisted`；提议草稿子分支另带 `branch_kind="hypothesis_draft"`）与 `input_manifest`：需求输入哈希、KB 快照哈希与 `view_version`、`registry_version`、`evaluation_time/timezone`、Bundle/上下文包哈希、规则绑定与算子注册表哈希、`GatePolicy` 哈希、prompt manifest/lockfile/模板哈希、模型角色映射、provider/model/请求参数、代码版本与委派策略引用。
- `layer_runs[L0..L6]`：每层 `effective_gate`、实际执行的视图/确定性工具/白名单模型角色与调用哈希、输入输出引用及哈希、LayerNorm 报告、残差新增对象引用、`capability_bitmap` 对应位与失败原因。
- `constraint_results[]`（binding ID、规则版本、源锚点、目标节点/选项、结果 `pass/fail/unknown/error`、机码 reason）、`assess_results[]`（目标命题、`availability`、`grade`、gaps、`selected_base_certificate` 引用）与 `DesignGroundingReport` 哈希。
- `hypothesis_channel` 单独摘要（提议 ID/哈希、数量、`admissible_for_lock=false`、`contains_unreviewed_proposal`）；不进入评估证书。
- `existing_domain_checks`：调用原 design/knowledge 校验、投影、检查与导出脚本得到的命令、退出码与报告完整哈希（只存结果引用，不在 envelope 重写其判定式）。
- `gate_decision`：按 `(choice_id, proposed_option_id)` 记录的授权与 reason_codes、整体 `handoff_publishable`、`publication_scope="example_equivalent_handoff"`、`s7_release={"status":"not_evaluated","reason":"poc_scope"}`。
- `artifacts`：draft 诊断包引用与 release 产物/manifest 引用（未发布时 release 引用为 `null`），以及固定 `semantic_blind_spots` 清单。
- `telemetry`（墙钟时间、延迟、token、金额等非确定性运行指标）独立于 `result_hash`/`envelope_hash` 计算。

`GatePolicy` 计算只能读取冻结输入、确定性规则求值、纯 `assess` 重算结果与原域实际检查输出；**不得把 envelope 内自报的 `assess_results` 或现有文件存在性当作放行输入**。

### 二、纯函数 `GatePolicy` 与预注册义务全集

`GatePolicy` 由版本化配置和求值代码组成（配置纯数据，代码在 PoC 单实现模块）：

1. **冻结义务全集与适用性前置**：`GatePolicy` manifest 在运行前冻结并哈希以下集合：
   - `expected_mandatory_binding_ids`（含预期规则版本、绑定参数/哈希与 scope 条件，构成 `FrozenMandatoryPool`）；
   - `required_propositions[]`（命题 ID、关联的 `choice_id/proposed_option_id`、策略要求的 `allowed_grades` 显式集合、`allow_external`、`allow_world_only`、`min_document_leaf_count`、`require_all_document_leaves_verified`、`allow_l5_uncompiled`）；
   - 发布所需 `expected_choice_ids` 与各 choice 允许的委派选项映射策略、发布委派授权。
   - 适用性先于义务闭合求值：先由唯一确定性 `applicability` 求值器按冻结 scope、冻结上下文与候选结构给出回执。只有判别字段齐全、类型合法且 scope 条件确定不满足时才可判 `not_applicable`，其回执写入独立 `applicability_results` 集合、从该选项的 `ExpectedB` 排除且**不得**写入 `constraint_results` 冒充 `pass`；`target_path`/判别字段缺失、类型不符、条件未知或异常一律为 `unknown/error` 并阻断。剩余 `ExpectedB` 中每个 expected 义务必须恰有一条有效结果且只有 `pass` 通过；缺失、重复、`fail/unknown/error` 均不通过。`applicability` 回执同样由当前输入重算核对，排除项理由在 Gate 报告中显式列出；不得因运行臂不同临时改 scope 规则。
2. **单命题可锁谓词**：令 `r` 为对命题 `p` 调用 ADR-003 唯一 `assess` 返回的严格 DTO（其最终线上字段唯一为 `r.grade`，本节若写局部变量 `final_grade` 仅指 `r.grade` 的局部别名，**禁止**序列化第二个字段）。**若 `assess` 返回结构化输入错误（如 ADR-003 的 `unsupported_conflict_type`、`unsupported_attack_target` 或快照哈希不符），则该命题没有 `r` ⇒ 本谓词不满足 ⇒ 该选项不获授权 ⇒ `handoff_publishable=false` 且不进入 release staging；门禁不得读取或构造一个伪造的 `AssessResult`。** 命题 `p` 满足当且仅当：
   - `r.availability == "compiled"` 且 `r.grade ∈ policy.allowed_grades(p)`；
   - `r.selected_base_certificate != null`，并按该证书重算验证文档必要叶 verified 要求、`allow_external/allow_world_only` 与 `min_document_leaf_count`（防止纯外部路径在“文档叶全 verified”上空集恒真）；
   - `r.unresolved_rebuttal_count == 0` 且 `r.unresolved_world_conflict_count == 0`（两个计数直接读取 `assess` 第 7 步同一攻击集合的输出字段，GatePolicy 不自行重数；即使弱攻击降级后 `r.grade` 仍为 `supported` 也不锁）；
   - L5 编译状态满足 `allow_l5_uncompiled`。
   - 默认建议基线：普通知识约束命题 `allowed_grades={closed, supported}` 且 `require_all_document_leaves_verified=true`；W3 的 `assumed` 默认不在允许集内。允许纯世界前提的命题须显式配置 `allow_world_only=true`。这些默认值属于 policy 版本的一部分，不在运行中按臂修改。
3. **选项与发布判定**：
   - 每个候选选项先得到精确的 `{choice_id, proposed_option_id, allowed, reason_codes}`，其 `allowed` 为该选项关联的全部冻结 mandatory 规则与必需命题通过、且原 design 结构前置允许该选项。
   - **发布以整个 handoff 为单位**：仅当所有 `expected_choice_ids` 都存在唯一被授权的 `(choice_id, proposed_option_id)`、且输入设计快照与本轮 `DesignGroundingReport` 绑定图哈希一致时，才进入 release staging；否则只做草稿诊断，不进入 release staging。
   - **锁定四元组一致**：为保证未修改的 `project.py`（取 `recommendation.option`）与图锁定及 `selected_as` 不产生分叉，staging 正式发布前必须机判满足 `proposed_option == recommendation.option == chosen == 指向对应 ADR 的 selected_as 源 OPTION`，且该 `proposed_option` 属于该架构 CHOICE `options[].option_id`，所有 OPTION 均有 `selected_as/rejected_in` 归属。**首版发布目标图只允许 `project.resolve_arch_selection` 可处理的唯一 P7 架构选型 CHOICE**：发布目标图中 `type=="CHOICE"` 的节点集合必须**恰等于** `expected_choice_ids`（基数为 1，且该节点是 P7 架构选型）；图中携带任何额外的非架构 CHOICE 都不进入 staging。**这是对原域能力的显式 PoC 收窄**（原域允许多 CHOICE 流程，见选项 F）。首版不支持“推荐 A 但锁 B 后复用旧artifact 投影”，也不自动回退选择次优选项。
   - 若 staging 中原生链任一步失败，最终 `handoff_publishable=false`。最终发布许可由“预门禁 + 原生检查结果 + 图哈希一致”计算；`release/handoff.json` 的物理存在性只作发布后的 UL4 双向对账断言。

### 三、诚实委派策略状态与提交权限

用户已批准自动 PoC 使用显式委派策略，合同固定如下：

- 冻结 `input_manifest.delegation` 记录 `kind="delegated_poc_policy"`、`policy_version`、`policy_hash`、`authorized_scope`（仅本 PoC run、绑定冻结输入与预注册 GatePolicy）。
- 候选期物化由 ADR-002 §6.1 规定（CHOICE 落图即 `pending/chosen` 缺省、ADR 落图即 `proposed/approved_by=self`，模型写这些字段一律拒）。预门禁通过后，由 PoC 内唯一的确定性状态物化器在 staging 图上执行写入（模型 patch 无此权限，物化器代码不放在 `compiler/kernel`）：
  - 对每个获准 CHOICE 写 `chosen = 获准 option_id`，`status = "defaulted"`（**禁止写 `user_chosen`**）；
  - 发布图内**全部** ADR 统一写 `status = "accepted"`（kernel-only 语义在本 PoC 物化器中显式实现）并保持/写 `approved_by = "self"`（**禁止写 `human`**）；首版不允许 release 图中残留 `proposed` 或 `human` 的 ADR，因为原生 `handoff.py` 直接取首个 ADR 的 `approved_by` 导出。
- **staging 前置检查（唯一 P7 CHOICE 约束）**：物化器在写入任何状态**之前**，先对候选图断言 `type=="CHOICE"` 的节点集合恰等于 `expected_choice_ids`（基数为 1 且该节点是 P7 架构选型）。不满足即返回结构化错误 `unsupported_choice_set`，**不进入物化、不进入 staging**（因此不会走到「多余 CHOICE 保持 `pending` ⇒ 原域 I5 失败 ⇒ 迟到的 staging 失败隔离」路径）。理由：原域 I5 要求全部 CHOICE 非 `pending` 且有 `chosen`，而本物化器只对 P7 四元组路径授权 ⇒ 额外的非架构 CHOICE 在首版没有合法物化路径，故在入口即拒。
- 状态物化改变了 staging 图字节与图哈希，因此**必须在物化后按 staging 新图重算 `assess`、重生成 `DesignGroundingReport` 并重算 `GatePolicy`**，确认仍满足预门禁与四元组一致后，才运行原生 example 同级全链。
- envelope 与 release manifest 必须记录 `decision_authority="delegated_poc_policy"`、`delegation_policy_hash` 与 `s7_release=not_evaluated`，不得表述为真实人工批准；`release/handoff.json.approved_by` 必须等于 `"self"`。
- 委派状态**不得用于自动构造 `relaxes` 去放宽 hard 或 EXT 支撑的 REQ**；涉及此类结构冲突时原域检查或 UL4 直接阻断发布。
- 所有发布状态写入与原生脚本都在 staging 完成；staging 失败按 ADR-004 隔离 quarantine，不在原地留下半正式 `release/`。

### 四、`UL1–UL6` 谓词与原域检查分工

判定式唯一真源为 `docs/architecture/unified-layer-poc-predicates.md`；PoC 代码只有一份对应实现，本 ADR 只引用编号与职责，不复制第二份判定式。

| 编号 | 新增跨域职责 | 显式委托而非重写的既有检查 |
|---|---|---|
| `UL1` | 模式/命名空间读权、proposal 不进证书或正向锁定依据、`T = 生成 ∪ 写入 ∪ 读取 ∪ 注入提议哈希` 的非空即污染（含零注入零回读）、干净分支零 `D-WORLD-PROPOSE`/proposal 写读事件 | 文档/世界引用分轨由唯一证书实现检查 |
| `UL2` | 某角色某轮实际可见 `BundleView` 成员闭包：引用的候选/binding ID 在该轮冻结上下文包内，且 prompt/重试块不超出该可见视图 | 逐字 quote 与源候选闭包调用原 KG2–KG4 / 锚点 resolver |
| `UL3` | 硬规则绑定权威与**预注册义务全集精确闭合**（expected 集合与实际结果一一对应；模型伪造 fail/pass 无效；非 mandatory 不 veto） | 具体字面/数值算子由唯一 RuleBinding 求值器执行 |
| `UL4` | 从源义务、证书结果与原域检查确定性重算 `(choice,option)` 授权和整体 `handoff_publishable` 并与 envelope 一致；检查发布 ADR 全为 `accepted/self` 且 `handoff.approved_by=="self"`、候选 attempt 链与图哈希一致、release 外无正式 handoff 残留（quarantine 除外） | 原 `validate/project/check_*/handoff` 的 pass/fail 直接取原子调用真实报告 |
| `UL5` | 证书目标与 Gate 要求命题绑定（防命题顶替）、发布四元组一致及 `chosen ∈ options`、证书由 `assess` 对当前 staging 图相关命题重算一致 | 证书代数内部规则由 ADR-003 唯一 `assess` 实现执行 |
| `UL6` | 相同完整 manifest 与相同固定模型响应下，重放得到字节一致的确定性载荷（layer/证书/约束/Gate/envelope 主体） | 原投影自身字节一致性由原 `check_artifacts` 等脚本检查 |

所有 `UL*` 状态断言都必须依据持久输入、ledger 和重算结果判定，不能只信任被测 envelope 自报字段。规则结果或证书状态枚举集合显式列出，禁止用字符串大小排序。

> **UL5.3 的「非架构 CHOICE（若存在）」条款在谓词真源中保持原样不变**：在首版「唯一 P7」约束下该条款恒不触发（发布目标图中不会有非架构 CHOICE），保留它是为将来支持多 CHOICE 时不必改写判定式、并作为扩展钩子。本次修订**不新增 `UL` 编号、不改写 `UL1–UL6` 的任何判定式**；`UL4` 的 `native_chain_all_exit_codes_zero_and_reports_consistent` 同时保留为该约束的原域兜底（多余 CHOICE 保持 `pending` 会使原域 I5 失败 ⇒ 原生链非零 ⇒ `handoff_publishable=false`）。

### 五、双层验证矩阵与语义盲区

**第一层：固定响应注入的确定性约束门禁矩阵（证明门禁机制因果）**。通过离线 stub/响应注入器对相同预构造或录制候选模型响应喂入不同受控知识输入，零外部 LLM 调用执行。至少覆盖：

- `M0` 基线（无受治理 KB/world，知识门禁 `not_applicable`）：兼容补丁可按 example 同级链发布；对原 design 规则允许但违反业务知识的补丁，基线可发布而 M2 被拦。
- `M1` KB 支持：KB 已绑定硬规则与已验证证据支持候选 → 可授权、四元组一致、staging 全链绿并原子生成 `release/handoff.json`。
- `M2` KB 硬冲突：与 M0 相同的候选坏补丁，在 draft 临时沙箱中原 design 全套校验与投影检查均绿，仅因知识 `fail` 导致不发布且无 `release/handoff.json`。
- `M3` 强制规则 `unknown/error` 阻断，目标/类型/绑定缺失绝不空真放行。
- `M4` World W1/W2 外部前提：证书最高 `supported`，`world_citations` 非空，策略显式允许外部/纯世界前提时可发布；`M5` W3 封顶 `assumed`，默认策略只可草稿。
- `M6` 仅模型未审核提议：`hypothesis_draft` 污染标记与 `admissible_for_lock=false` 生效，提议不进 `assess`；即使模型自信使用提议内容而不写 ID，干净重跑前仍不得发布。
- `M7` 跨模式越权引用与 canary 泄漏均被拦截；`M8` 知识全 pass 但原域任一检查（含 `check_handoff`）失败时 `release/` 不出现。
- `M9` world 撤回/取代/评估时点过期阻断依赖路径，旧快照重放不变，usage log 失败阻断发布。
- `M10` 缺失/重复 expected 义务或无关命题证书顶替阻断；`M11` 模型伪造未审核 fail/pass 均无效，非 mandatory fail 仅提示；`M12` 证书删减 AND 前提、隐藏 W3 外部前提、或提交时 BundleView/Report/图哈希变化均被重算/CAS 拦截。

**第二层：真实 LLM 编译 E2E 与表现对照（证明可运行与表现关联）**。使用无工具 llm-api（或明确批准的等价无工具通道）运行 `baseline / kb_constrained / world_assisted` 干净分支，及单独的 `hypothesis_draft` 演示分支。所有臂使用同一业务语境配对 fixture（同一语义规则分别以 KB 文档锚定 claim 和 world W1/W2 条目表达，另设各自独有/冲突规则；不用 AlphaNote/BetaSync 硬套 design）。预注册重复次数、模型与参数、预算和失败分母（数值写在实验协议，不在 ADR 虚构）。

- 报告发布率、硬规则违规率、引用闭包率、档位分布、阻断原因分布、任务 gold 正确率、人工 rubric 语义质量与 CPC（同币种总成本/正确发布运行数，失败/草稿/拒答成本计入分子，0 正确时标 undefined），延迟/token/调用次数分列。
- 第二层结果称为**真实模型端到端表现对照**，不单独宣称知识对语义质量的严格因果提升；若后续需加强归因，可增加同格式惰性绑定 placebo 臂（P1）。

**路线 C 知识定向变异保护环（固定候选、只变知识，全部离线确定性）**：

- 数值阈值刚好跨过候选值（如上限 0.5→0.25，候选值 0.3）⇒ 对应规则判定按预期翻转；阈值改到远离候选值（如 0.5→0.9）⇒ 判定不变。
- 撤回当前方案未引用的无关规则 ⇒ 判定不变；撤回唯一 AND 支撑规则 ⇒ 依赖路径失效（有独立完整 OR 支撑时不受影响，与 ADR-003 对齐）。
- 新增同名但 `scope` 不适用于本案例设备/地区的规则 ⇒ 判定不变且合法 N/A 回执独立记录；把实际适用规则的 `world_tier` 由 W1 改为 W3 ⇒ 外部路径由 `supported` 变 `assumed` 且默认门禁转草稿。
- 向检索池注入多条词面相近但条件不同的干扰文档 ⇒ 对已冻结 `RuleBinding` 与已编译候选的确定性求值判定不变（检索排序自身的变化另作检索指标报告，不混入门禁因果断言）。

**语义盲区显式保留**：ADR/DESIGN 自然语言是否在语义上被知识支撑、模型潜在记忆是否影响了基线构思、未召回知识是否遗漏、不选某方案的语义恰当性——一律不设关键词或相似度机判谓词，以预注册人工 gold/rubric 统计评估并与 UL 结果分栏报告。即使 UL 全绿且原域链全绿，也只宣称“结构、引用、已绑定规则、证书与门禁闭环通过”。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| A. 预注册义务全集 + 完整证书谓词 + 四元组一致 + 整 handoff staging 原子发布 + UL/原域分工 + 双层矩阵 | **采纳** | 可确定性证明约束生效，保持现有原域实现唯一，输出物理状态与报告一致且不夸大语义证明 |
| B. 逐 CHOICE 独立正式发布或自动回退次优选项 | 否决（首版） | 现有全量 validate/project/handoff 是整图链；部分发布或暗换选项会制造投影不一致与额外分支 |
| C. 只看 `min_grade>=supported` 放行锁定 | 否决 | 弱反驳降级后仍 supported 会带冲突锁定；纯外部/未核验叶也可能空真通过文档验证条件 |
| D. 在 UL1/UL2 内重写 KG 逐字、引用分轨或 I0–I11 | 否决 | 与现有域谓词形成第二真源，违反 ADR-011/单实现纪律 |
| E. 首版强制接入原生 S7 后才允许 example 同级 handoff 落盘 | 未采纳（经用户裁决） | 超出用户选定的“与现有 design E2E 例子同级”范围；以强制 `s7_release=not_evaluated` 和限定命名诚实收口，S7 留后续独立 change |
| F. 首版允许发布目标图携带非架构 CHOICE（按原域规则决议、通过原校验即可） | 否决（首版） | 原域 I5 要求全部 CHOICE 非 `pending` 且有 `chosen`，而唯一确定性物化器只对 P7 四元组路径授权 ⇒ 额外 CHOICE **没有合法物化路径**；原域 I2 只要求 **ADR 与 OPTION** 节点有 `selected_as`/`rejected_in` 归属（CHOICE 不在其列），`project.find_arch_choice` 又以「`options[].option_id` 全部命中 `OPTION.id`」识别 P7 ⇒ 支持多 CHOICE 需要**另定非 P7 的授权与物化映射**（哪些 CHOICE 被授权、其决议状态由谁物化、如何与 `expected_choice_ids` 对齐），且「获准 CHOICE」将出现两种自洽读法。首版按「唯一 P7」收窄（前置检查 + 原域 I5 兜底），多 CHOICE 留后续独立扩展 |

## 后果 / 代价

- **正面**：锁定与发布都有精确对象身份、来源与重算证据；机器可判与语义不可判边界清晰；跨模式差分矩阵能真正证伪“约束没生效”；不复制既有域谓词或伪称 S7。
- **负面**：首版只支持单架构方案选项四元组一致和整 handoff 全有或全无发布；当推荐与用户改选不同需重新跑作者阶段而非直接复用旧投影；冻结义务清单需要随 fixture 和 GatePolicy 一起维护。
- **风险与缓解**：
  - 委派策略被误读成人工批准 → 所有状态写值（defaulted/self）和 envelope 标识都明示委派，消费者契约检查强制读取这些字段。
  - 预注册义务配置漏写 → fixture 评审与清单 schema 检查强制 GatePolicy 义务与目标用例显式声明，测试专门注入漏项验证非空真。
  - 真实模型实验随机波动误导结论 → 机制证明全部落在第一层固定响应注入矩阵；第二层只作带分母的统计对照并公开成本与盲区。

## Verification（可勾选验收判据）

> 立项后回填 change AC 编号；所有 AC 给出命令、退出码与文件哈希证据。谓词编号定义以 `docs/architecture/unified-layer-poc-predicates.md` 为唯一真源，守卫检查编号集合与唯一实现一致。

- [ ] AC-MAP-1（UL 真源与单实现守卫）：`UL1–UL6` 在真源文档、实现和测试中集合完全相等且只增不改；每个编号具备一条正例与定向变异反例；在 UL 实现中注入 KG 逐字或 I0–I11 判定副本时守卫判红，原域调用适配器被正确触发。
- [ ] AC-MAP-2（预注册义务全集）：对适用 mandatory 义务与 required proposition 分别做缺失、重复、`unknown`、`error` 变异，结果均不得 `allowed`；一条具判别字段齐全且 scope 确实不满足的合法 `not_applicable` 绑定可从 `ExpectedB` 排除并在报告列出理由，而把 scope 实际适用或判别字段缺失的 mandatory 绑定伪标 `not_applicable` 必判失败；增加一条非 mandatory 失败规则不改变原可发布结果；模型伪造已审核 fail/pass 分别不能否决 M1 或放行 M2。
- [ ] AC-MAP-3（策略感知锁定谓词与 DTO 消费）：直接消费 ADR-003 真实 `AssessResult` DTO（仅 `grade`、无 `final_grade` 别名；计数与引用字段齐全）时，弱反驳降级后仍 `r.grade=supported` 但 `r.unresolved_rebuttal_count>0` 时不可锁；纯外部证书在 `allow_world_only=false` 时不可锁、为 true 且其余条件满足时可锁；W3 在默认 `allowed_grades={closed,supported}` 下只出草稿；L5 未编译按策略显式判定。
- [ ] AC-MAP-4（M0/M1/M2 可证伪差分）：M0 中原域合法的坏补丁可发布且知识门禁为 `not_applicable`；M1 知识支持补丁发布成功且引用精确；M2 同一坏补丁在 draft 临时沙箱中原 design 校验/投影检查全绿，却因知识规则被拦，`release/` 与任何裸 `handoff.json` 均不存在。
- [ ] AC-MAP-5（世界、提议污染与模式隔离 M4–M7）：W1/W2 路径不判 `closed` 且策略允许时可发布、W3 不高于 `assumed` 且默认不可发布；模型调用 `D-WORLD-PROPOSE` 生成提议后即使零读取/零注入或模型不引用 proposal ID，所在分支仍被 `T≠∅` 判为 `hypothesis_draft` 而不能发布；干净新 run 在提议审核入 `world/` 后可重评，干净分支零提议生成/写/读；跨模式引用与 prompt canary 越权反例均被拦截。
- [ ] AC-MAP-6（原域链失败与原子发布 M8）：对 `validate` 或 `check_artifacts`、`check_ledgers`、`check_handoff` 分别注入一次失败（含 staging 已生成 handoff 后检查失败的场景），断言 `release/` 不存在（单独在失败态手工创建空 `release/` 目录的 UL4 反例也必判失败）、失败目录在 quarantine 且 `QUARANTINE.json` 中 `candidate_attempt_chain_hash` 与实际链一致、链末对账 `official/`、`loop_stop_reason`（修复环成功进入 staging 时为 `publishable_candidate_found`）与独立 `staging_failure_reason` 分别记录且最终 `handoff_publishable=false`、envelope 与文件状态对账一致；另覆盖 post-materialization Gate 图/报告哈希不一致在 staging 失败后进入 quarantine 的对称断言；全绿对照组一次原子出现完整 release。
- [ ] AC-MAP-7（委派状态、四元组与多 ADR 防逃逸 M12）：pre-gate 候选图 JSON schema 合法且保持 `pending/proposed`；发布成功图中 `CHOICE.status` 全为 `defaulted`（无伪造 `user_chosen`）、全部 ADR 为 `status=accepted, approved_by=self` 且 `release/handoff.json.approved_by=="self"`，`proposed_option == recommendation.option == chosen == selected_as` 成立。**唯一 P7 反例**：候选图携带 1 个额外的非架构 CHOICE 时，物化器前置检查报 `unsupported_choice_set` 且**不进入物化与 staging**（`release/` 不存在、无 staging 目录残留），原域 I5 兜底路径不被触发。双 ADR 反例（首个 ADR `proposed` 或 `approved_by=human`、第二个 ADR `accepted/self`）必拒；四元组任一不等、构造 hard/EXT `relaxes`、物化后未按新 staging 图重算或提交前图哈希改变、PoC 双叶证书删减前提/隐藏 W3 时均拒绝且 `release/` 不存在。
- [ ] AC-MAP-8（报告语义边界、重放与 E2E 分层）：M9–M10 及证书前提/引用篡改均按预期失败；相同 manifest 与录制模型响应两次运行确定性主体字节一致（UL6）且日志幂等；真实 LLM 运行报告强制包含 `s7_release=not_evaluated`、固定 `semantic_blind_spots`、各指标明确分母与 CPC（含 0 正确 undefined 分支），且不把 UL 全绿表述为自由文本语义已被完全证明。
- [ ] AC-MAP-9（路线 C 知识定向变异保护环）：在固定候选 design 图与固定求值器下逐项执行决策五的知识定向变异：近阈值跨点变异使规则预期翻转、远阈值变异不变；撤回无关规则不变、撤回唯一 AND 支撑规则使依赖路径失效；非适用 scope 规则新增不变且 N/A 回执独立；W1→W3 tier 变化使路径由 supported 变 assumed 并转草稿；检索池词面干扰文档不改动已冻结规则对固定候选的求值结果。
