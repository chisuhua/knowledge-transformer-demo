# Unified Layer Stack PoC · 跨域机判谓词真源（草案）

> 配套决策：`docs/adr/ADR-knowledge-002-unified-layer-poc-architecture.md`、`ADR-knowledge-003-unified-layer-certificate-assess.md`、`ADR-knowledge-004-unified-layer-store-lifecycle.md`、`ADR-knowledge-005-unified-layer-gate-verification.md`（均 Draft）。
> 性质：机制文档（**草案**，随 ADR-knowledge-005 双审闭合后生效），不是决策文档，不引入超出配套 ADR 的方向性选择。
> 用途：Unified Layer Stack PoC 全部新增跨域机判谓词 `UL1–UL6` 的**唯一定义真源**。ADR、其他机制文档和代码注释只引用编号与本文链接，不保留第二份判定式；PoC 代码全局只允许一份实现。
> 范围边界：本文件**不定义也不复制** `KG0–KG5`、design `I0–I14` / `P1–P10` / E2E-G1/E2E-G2/S7、原 design/knowledge artifact 投影或 `assess()` PoC 双叶证书内部代数。它们分别由既有真源/原实现或 `ADR-knowledge-003` 的唯一参考实现负责。`UL1–UL6` 只调用它们的**结果与证据哈希**或公开接口。

## 1. 编号总表与变更纪律

| 编号 | 名称 | 判定对象 | 失败含义 | 消费方 |
|---|---|---|---|---|
| `UL1` | `namespace_and_branch_isolation` 模式命名空间与分支污染隔离 | 运行 manifest、Bundle 来源、评估输入、Gate 正向依据与上下文注入台账 | 模式越权读取非授权命名空间、模型提议混入证书/正向锁定依据、提议草稿分支请求正式发布，或注入台账与实际上下文不一致 | GatePolicy、跨模式矩阵 |
| `UL2` | `role_context_pack_closure` 角色轮次上下文闭包 | 指定角色第 n 轮 `BundleView`、prompt 块与模型/报告声明的引用或 binding ID | 输出引用了不属于该轮冻结可见视图的 ID，或 prompt/重试块包含超出该视图的条目（不含 quote 逐字本身，后者委托原域） | Bridge、报告校验、UL4 |
| `UL3` | `rule_authority_and_obligation_closure` 规则绑定权威与义务全集闭合 | `GatePolicy` 冻结义务全集、`RuleBinding` 登记表与实际 `constraint_results` | expected 义务缺失/重复/未求值、mandatory 非 pass、模型候选或未审核绑定参与 veto/放行、伪造已审核参数哈希，或实际结果自报冒充源求值 | GatePolicy |
| `UL4` | `gate_release_consistency` Gate 重算与发布产物一致性 | 源义务/证书重算、原域调用结果、staging/release 文件树与 `UnifiedRunEnvelope` | envelope 自报 Gate 与重算不符、部分义务授权却整包发布、release 哈希链断裂、或 `handoff_publishable=false` 时 release 残留正式 handoff | 提交器、独立验收 |
| `UL5` | `proposition_certificate_alignment` 命题—证书—目标绑定 | Gate 要求的命题描述、目标设计快照、纯 `assess` 重算结果与锁定后 design 图 | 用无关命题证书顶替、证书结果与当前快照重算不符、或发布四元组 / 选项归属不一致 | GatePolicy、提交器 |
| `UL6` | `deterministic_replay` 固定输入确定性重放 | 两次相同完整 manifest、输入快照与固定模型响应的运行确定性载荷 | 非 `telemetry` 的 layer/证书/约束/Gate/envelope 主体或幂等审计键不一致 | 离线重放测试 |

**编号纪律**：

1. `UL*` 编号只增不改；修改任何谓词判定式必须新增编号并在上表登记，旧编号语义不得原地改写。
2. 实现文件中的 `UL*` 编号集合必须与本文 §1 表完全相等；测试守卫检查“文档有实现无 / 实现有文档无”均判红。
3. 每条 `UL*` 必须配一条通过正例和至少一条定向变异反例；反例须仅改变该谓词针对的条件，并能被该编号具体捕获。
4. 禁止在谓词中使用关键词重叠、embedding 相似度或模型自评来代理语义支持、拒答恰当性或检索完备性。

## 2. 公共输入、哈希与状态口径

- **哈希**：PoC 跨域对象使用完整 SHA-256，格式为 `sha256:<64 hex>`；design 原生 `h()` 单独记为 `native_design_hash`。规范化 JSON 采用 UTF-8、`sort_keys=True`、紧凑分隔符且保留原始 Unicode 码点（与 PoC canonical 序列化配置一致，具体参数固定进 manifest）。
- **快照上下文**：`context` 的字段集与 `frozen_snapshot` 的内容清单**以 ADR-003 §四为唯一真源**（本文件不另列第二份枚举——两处各自封闭枚举必然漂移；ADR-003 §四含 `certificate_policy` 逐命题策略项与 `proposition_policy_ref`）。函数不得读取系统墙钟。
- **状态集合**：`constraint_results` 的结果枚举固定为 `{pass, fail, unknown, error}`；`not_applicable` 不得写入该集合或作为某条 mandatory 规则的 `pass` 替身，仅可作为 baseline 模式的“知识门禁”总体标识，或按 UL3 写入独立的 `applicability_results`。论证档位比较按 ADR-003 的显式允许集合与旁路规则，不做字符串字典序或大小号比较。
- **重算原则**：谓词消费的所有输入哈希必须从所引用的实际对象字节重新计算核对；envelope、BundleView 或 Report 内自报的哈希不直接采信。

## 3. 判定式（唯一真源）

记：

- `M` = 已校验 `input_manifest`；`ModeAllowedSources(M)` 为模式与分支允许读取的命名空间集合：`baseline` → `{}`，`kb_constrained` → `{kb_namespace(M)}`，`world_assisted` 干净分支 → `{world_namespace(M)}`，`hypothesis_draft` → `{world_namespace(M), proposals_namespace(M)}`（视其声明的基源而定，但一旦含 proposals 即触发分支污染）。命名空间标识包含 Store 逻辑域而非可变路径。
- `ActualViewRefs` = 从本轮**真实落盘的 prompt 渲染输入（含 K2 与 K3）和 system/request 载荷**解析出的候选/上下文条目 ID 集合；`ExpectedViewRefs(role, turn, bundle)` 为 Bridge 按角色/阶段 allowlist 对 `KnowledgeConstraintBundle` 求得的子集 ID 集合。

### UL1 `namespace_and_branch_isolation`

满足当且仅当以下合取全部为真：

1. `actual_read_requests` 中每条读取请求的逻辑命名空间（由 Store 访问适配器读取日志记录，不取模型自报）都属于 `ModeAllowedSources(M)`。
2. 送入 `assess` 的冻结图快照不含任何 `proposals/` 条目 ID、proposal ledger 引用或 `provenance=hypothesized` 节点；正式支持证书不含 `proposal_id`。
3. 对每个用于正向 `allowed=true` 的依据对象，其来源命名空间均属于该模式允许用于正式依据的集合（`hypothesis_draft` 中 proposals 命名空间不属于正向锁定依据）。
4. 从非模型自报的原始事件台账分别重算四个集合：`generated_proposal_hashes`（所有 `D-WORLD-PROPOSE` 调用适配器解析出的提议内容哈希）、`proposal_write_hashes`（Store `proposals/` 追加事件内容哈希）、`proposal_read_hashes`（proposal 读取返回内容哈希）和 `injected_proposal_hashes`（prompt/context 组装事件注入的未审核提议内容哈希），各自与运行状态记录一致。令 `T` 为这四者的并集；**只要 `T ≠ ∅`**（哪怕只生成或写入而零读取零注入），`branch_kind` 就必须为 `"hypothesis_draft"`、`contains_unreviewed_proposal` 为 true，且该 run 分支的 `gate_decision.handoff_publishable == false`、不存在任何正式锁定写入事件。
5. 干净分支必须满足 `T = ∅` 且 `D-WORLD-PROPOSE` 调用事件数为 0，同时 `contains_unreviewed_proposal=false`；`D-WORLD-PROPOSE` 只出现在 hypothesis side channel 事件类型中，正式 L0–L6 残差层调用台账里出现该角色即判失败。

### UL2 `role_context_pack_closure`

对给定 `(run_id, role, attempt)`：

1. `RenderedPromptContextRefs`（从实际渲染器输入快照中记录的结构化上下文条目索引提取，**不用文本正则猜语义**）满足 `RenderedPromptContextRefs ⊆ ExpectedViewRefs(role, attempt, bundle)`，且渲染器记录的每个条目内容哈希等于 Bundle 中对应条目哈希。
2. `ActualViewRefs` 与 `RenderedPromptContextRefs` 一致，且实际发送给后端的请求体里包含的上下文本块哈希列表与渲染记录一致。
3. 模型输出或 Bridge 报告中声明的“来自知识/世界上下文”的 `referenced_context_ids`（及硬校验所消费的 context 条目引用）满足 `referenced_context_ids ⊆ ExpectedViewRefs(role, attempt, bundle)`。
4. 对报告/结论中携带的文本 quote：将其原样交由既有知识域锚点/引用检查接口（KG2/KG3 或源 span resolver 的同一实现）验证；本文不重写逐字判定式。对 world 条目引用，由证书实现验证其属于 `world_citations` 集合而非 document citation。
5. 任何重试产生的下一轮 `ExpectedViewRefs` 仍是同一冻结 Bundle 的授权子集，不能因前一轮失败自动扩大可见范围。

### UL3 `rule_authority_and_obligation_closure`

设 `FrozenMandatoryPool` 为 `GatePolicy` 在运行前冻结的 mandatory 绑定全集（含预期 `rule_version`、参数与绑定哈希）。适用性先于义务闭合求值：先按冻结 `scope` 规则、冻结上下文与候选结构通过唯一确定性 `applicability` 求值器得到每个绑定的回执 `{binding_id, applicability, scope_hash, reason_code}`（`applicability ∈ {applicable, not_applicable, unknown, error}`）。该选项的 `ExpectedB` 为 `FrozenMandatoryPool` 中回执严格等于 `applicable` 的绑定子集；`ActualB` 为对这些绑定**由唯一 RuleBinding 求值器重新执行**所得结果多重集（每项含 `binding_id, rule_version, params_hash, result, source_anchor_hash`）：

1. **适用性合法性**：只有判别字段齐全、类型合法且规则 scope 条件被确定性求值为不满足时，才允许返回 `not_applicable`；`target_path` 或 scope 判别字段缺失、类型不符、条件未知或求值异常必须返回 `unknown` 或 `error` 并阻断锁定，**不得**借 `not_applicable` 排除。`not_applicable` 回执只写入独立的 `applicability_results` 集合，绝不作为 `constraint_results` 的 `pass` 替身。回执集合必须由当前输入重新求值核对一致，且对任一被排除绑定满足：该绑定的 `applicability` 回执属于合法 `not_applicable` 且不在 `ExpectedB`；对适用性或排除合法性无法确认者一律保留在阻断集合中。
2. **集合闭合**：`keys(ActualB)` 与 `ExpectedB` 构成**一一对应双射**（每个 expected ID 恰一条有效结果，无缺失、无重复）。每个实际结果的 `rule_version`、`params_hash`、`source_anchor_hash` 与登记表中该绑定当前有效版本逐项相等。
3. **绑定权威**：凡用于硬门禁的 `fail` 或 `pass` 结果，其绑定 `binding_status ∈ {registered, human_approved}`。`binding_status=candidate`（含 LLM 提议）或未出现在登记表中的绑定不得进入 mandatory 求值结果；伪造已审核 ID 但参数哈希不同产生输入硬错误而非忽略。
4. **求值结果独立**：被门禁消费的 `constraint_results` 必须由当前 design 图快照哈希重新调用唯一求值器生成并等于存储结果哈希；不采信模型 payload 或 envelope 自报的 `result` 字段。
5. **判定合取**：对 `ExpectedB` 中每条 mandatory 规则，`result == "pass"` 才为真；`fail/unknown/error` 均为不通过。`FrozenMandatoryPool` 中处于合法 `not_applicable` 回执状态的绑定不参加该选项的本次合取，但其排除理由必须在 Gate 报告中显式列出。`mandatory=false` 规则的 `fail` 只进入诊断 warning/gap 集合，不参与 `allowed` 合取。

### UL4 `gate_release_consistency`

令 `PreGate` 为从冻结义务、纯 `assess` 重算结果与 UL3 结果确定性计算的预门禁输出（包含每个 `choice_id` 的唯一获准 `proposed_option_id` 或 null），`NativeChain` 为 staging 中原 example 同级命令链的实际退出码与报告哈希集合，`ReleaseAuth` 计算式为：

```text
ReleaseAuth = all_expected_choices_have_unique_authorized_option
              AND pre_gate_all_policy_conditions_true
              AND post_materialization_gate_all_policy_conditions_true
              AND staging_candidate_graph_hash == report_bound_graph_hash
              AND staging_candidate_graph_hash == post_assess_design_snapshot_hash
              AND native_chain_all_exit_codes_zero_and_reports_consistent
              AND usage_log_receipts_complete
```

其中 `pre_gate` 在 ADR-002 §6.1 的未锁 `official/` 候选图上计算；`post_materialization_gate` 必须在 staging 写完 `chosen/defaulted` 与 ADR `accepted/self` 之后，对**新 staging 图哈希**重新运行 `assess`、重生成 Report 并重算 `GatePolicy` 得到。满足当且仅当：

1. envelope 中 `gate_decision` 的每项 `{choice_id, proposed_option_id, allowed}` 及整体 `handoff_publishable` 等于按上述规则重算的结果；任一 expected CHOICE 未获授权、未出现或出现多个获准选项时，`handoff_publishable` 必为 `false`（首版全有或全无）。
2. 若 `handoff_publishable=false`：**`release/` 目录必须不存在**；run 根下除 `quarantine/` 外不存在任何名为 `handoff.json` 的文件（失败 staging 中脚本曾写出的 `handoff.json` 只能随整个失败目录迁入 `quarantine/`）；对未进入 staging 的失败分支，`draft/` 下只存在单个 `diagnostics.json`（无子目录 artifacts），且含 `diagnostic=true`、`publishable=false`、`synthetic_selection=true`、`candidate_graph_hash`（等于 `official/` 图哈希）、`candidate_attempt_chain_hash`、`projection_graph_hash` 和非 `publishable_candidate_found` 的 `loop_stop_reason`（该非发布停环约束**只**适用于未进 staging 的草稿，不套到 quarantine）。`official/` 候选图中所有已生成 CHOICE 保持 `pending` 且 `chosen` 缺省、ADR 保持 `proposed` 且 `approved_by="self"`，并通过原 JSON schema。
3. 若 `handoff_publishable=true`：`release/` 目录由一次原子 rename 产生，包含 `release-manifest.json`、完整原生产物集与 `handoff.json`；`release-manifest.json` 记录的 native handoff 完整 SHA-256、`native_design_hash`、Bundle/Report 哈希与实际文件字节重算一致，`loop_stop_reason=="publishable_candidate_found"`，并声明 `publication_scope="example_equivalent_handoff"` 与 `s7_release.status="not_evaluated"`。发布图中**全部 ADR** 均为 `status="accepted", approved_by="self"`，且 `release/handoff.json.approved_by == "self"`。
4. 候选 attempt 链完整性：从 `derived/candidates/attempt-*` 的实际候选文件字节重算每个 `design_candidate_hash` 与前向 `parent_candidate_hash` 链接；对规范 attempt 记录序列算出的 `candidate_attempt_chain_hash` 必须与**当前唯一终态证据文件**对账：未进 staging 的失败对账 `draft/diagnostics.json`，发布成功对账 `release/release-manifest.json`，而进入 staging 后（post-materialization Gate 或原生命令）失败的运行对账 `quarantine/failed-staging-*/QUARANTINE.json`（attempt 台账可记录此前多个失败候选，但进入本次 staging 的末 attempt 唯一，且其状态物化前候选哈希等于 `official/` 图哈希）。链断、跳号、旧 attempt 被覆盖、末节点与 `official/` 不符、三个终态文件同时并存冲突或对账文件缺 `candidate_attempt_chain_hash`/`loop_stop_reason` 均判失败；quarantine 还必须同时满足 `loop_stop_reason` 等于台账实际停环原因、`staging_failure_reason` 指向本次 post-Gate 或失败原生命令且最终 `handoff_publishable=false`。
5. `existing_domain_checks` 的每条记录指向实际执行的命令名、退出码与输出报告字节哈希；重新读取对应报告文件计算哈希与记录一致。quarantine 中允许保留失败 staging 的原始文件，但必须有同级 `QUARANTINE.json` 记录失败命令与图哈希，且不得位于 `release/`。

### UL5 `proposition_certificate_alignment`

设 GatePolicy 对该选项声明的必需命题集合为 `ReqProps(choice_id, option_id)`：

1. 对 `ReqProps` 中每个命题 `p`，用 ADR-003 的唯一纯函数 `assess` 在**当前候选/ staging 图对应的完整冻结论证快照**上重算得到 `A_p`，envelope/报告中引用的该命题结果哈希等于 `H(A_p)`，且评估目标 ID 恰等于 `p.proposition_id`（禁止其它命题结果替代）。`UL5` 不重新定义证书内部闭包，只调用该接口并核对目标与哈希。
2. `A_p` 序列化结构严格符合 ADR-003 DTO：线上最终档位字段仅为 `grade`（不得同时存在 `final_grade` 键），显式含 `citations/world_citations/unresolved_rebuttal_count/unresolved_world_conflict_count`。命题策略判定按 ADR-005 §二.2 重算：`A_p.availability="compiled"`、`A_p.grade ∈ allowed_grades(p)`、`A_p.selected_base_certificate` 非空且按证书实际叶重算满足 verified/external/world-only 政策、`A_p.unresolved_rebuttal_count == 0` 且 `A_p.unresolved_world_conflict_count == 0`（直接取 `A_p` 字段核对，不在 UL5 自写边筛选重数）、L5 条件满足策略。
3. 在发布 staging 正式写入后，对唯一 P7 架构选型 CHOICE 满足：令该 choice 的 `options[].option_id` 集合为 `OptSpace(choice)`，则 `proposed_option ∈ OptSpace(choice)` 且
   `proposed_option == recommendation.option == chosen == selected_as_source_for_linked_ADR`；
   其中 `selected_as_source_for_linked_ADR` 指由该方案对应 ADR 的 `selected_as` 边指向的唯一源 OPTION ID；图中全部 OPTION 均恰有 `selected_as` 或 `rejected_in` 归属。非架构 CHOICE（若存在）只要求按原域规则完成决议且满足其已声明的知识义务，不要求 `selected_as` 四元组。
4. 若 staging 图在 `assess` 或 Gate 计算完成后发生任何字节/结构变化，则旧评估与 Gate 引用哈希不匹配当前图哈希，提交必须拒绝。

### UL6 `deterministic_replay`

给定完整相同的 `input_manifest`、逐字节相同的输入快照集、相同的固定模型响应集与同一版本 PoC 代码：

1. 独立运行两次得到的以下确定性主体 canonical 字节完全一致：`layer_runs` 的对象引用/输入输出哈希/LayerNorm 结果（剔除纯耗时段）、`constraint_results` 规范化集合、`assess_results` 及其证书/trace、重算 `GateDecision`、`DesignGroundingReport` 与 `UnifiedRunEnvelope` 去除 `telemetry` 后的主体。
2. 对相同 `(assessment_occurrence_id, world_ref)` 的 usage log `usage_id` 两次完全一致，第二次原子 `put_if_absent` 返回已存在 receipt 而不新增第二条记录；`assess()` 两次返回值字节一致。
3. 模型响应注入器记录的响应内容哈希与每次请求关联的 prompt/请求哈希对应同一固定响应映射键；若实际请求 prompt 因非预期状态漂移而变化，即使测试试图复用旧响应，也记录为输入不一致而非判重放通过。
4. 本谓词仅适用于离线固定响应重放模式；真实 LLM 新鲜采样运行不适用逐字节重放，而在报告中标注 `replay_mode="non_deterministic_model"`。

## 4. 引用与调用原域实现的边界表

| 检查项 | 唯一负责方 | `UL` 如何使用 |
|---|---|---|
| 源 span / PASSAGE 逐字 quote、原 KG 候选闭包 | `workflow-transformer/knowledge/` 原 KG0–KG5 实现（经子进程适配器调用） | UL2 传快照/图并消费返回码与失败项哈希；不在 PoC 重写切片或逐字算法 |
| design schema、I0–I11、I12–I14（不在本 PoC S7 范围）、P7、原生artifact 投影与 J1–J7 | `workflow-transformer/design/` 原 `validate.py` / `project.py` / `check_artifacts.py` / `handoff.py` / `check_handoff.py` | UL4 读取子进程真实退出码与报告字节哈希；UL5 只补跨域所需的 `chosen∈options` 与四元组一致条件（并标明是 PoC 额外跨对象一致性条件） |
| 证书代数、K68 PoC 双叶特化、局部 cap、攻击聚合 | ADR-003 唯一纯函数 `assess` 实现 | UL5 按目标调用并核对重算哈希，不复制闭包伪代码 |
| `world_ref` active/审核/过期解析 | ADR-003 快照解析器与 `world_check` 同一模块 | 各 UL 消费解析结果，不另写过期/版本判断 |
| `UL1–UL6` 判定式 | 本文件为定义唯一真源，`poc/unified-layer-stack/` 指定模块为唯一代码实现 | AST 守卫检查无第二定义副本 |

## 5. 反例最小对照（指导性测试索引，正式测试在 PoC `tests/`）

以下只是测试索引，判定式仍以 §3 为准：

- `UL1`：正例 = 干净 `world_assisted` 分支 `D-WORLD-PROPOSE` 调用与提议生成/写/读/注入事件全为 0；反例 = ①prompt 组装事件含一个 proposal hash 但 envelope 把 `contains_unreviewed_proposal` 手改为 false 且请求发布；②模型调 `D-WORLD-PROPOSE` 并成功写入一条提议但随后零读取、零注入，运行仍尝试申请正式发布（期望因 `T≠∅` 被拒）。
- `UL2`：正例 = evaluator 只引用该轮 `BundleView` 中存在的 ID；反例 = 模型输出引用同 Bundle 内但未投影给 evaluator 的另一条目 ID（即使该 ID 在 Store 中真实存在）。
- `UL3`：正例 = expected 3 条适用 mandatory 规则恰 3 条 pass（另有 1 条绑定具独立合法 `not_applicable` 回执且不造成义务缺失）；反例 = ①删除其中 1 条 pass 结果或改为 `unknown`；②把一个 scope 实际适用（或判别字段缺失应得 `unknown`）的 mandatory 绑定伪标 `not_applicable` 并从 `ExpectedB` 排除，期望仍判失败。
- `UL4`：正例 = 全绿 staging（含物化后重算）原子 rename 后 manifest 与 `handoff.approved_by=="self"` 均吻合；反例 = ①在 `handoff_publishable=false` 时往 `release/` 放入合法 `handoff.json`；②在 `handoff_publishable=false` 时仅创建一个空 `release/` 目录；③双 ADR 图中首个 ADR 为 `proposed` 或 `approved_by="human"`、第二个 ADR 为 `accepted/self` 却请求 release；④篡改 attempt 链中间记录使 `candidate_attempt_chain_hash` 不符；⑤预门禁通过后 post-materialization Gate 因图/报告哈希不一致失败、或原生 `handoff.json` 已生成但 `check_handoff` 失败后，`QUARANTINE.json` 缺链哈希/停环原因、或错把链哈希写进 `diagnostics.json` 而 `QUARANTINE.json` 不记，期望均判失败（两类正例在失败分支须以 `QUARANTINE.json` 对账且 `loop_stop_reason=publishable_candidate_found`、`handoff_publishable=false`）。
- `UL5`：正例 = 命题 p 重算哈希一致且四元组相等；反例 = ①用同一图中另一命题的高档证书替换 p 的结果；②staging 写 `chosen` 后不同步 `selected_as`；③在 DTO 中同时塞入 `grade` 与 `final_grade` 或自报两个冲突计数与 `assess` 输出不符，期望 schema/重算检查判失败。
- `UL6`：正例 = 相同录制响应重放两次 canonical 主体相等；反例 = 非确定性字典/set 迭代顺序进入输出列表且未排序，导致第二次字节不同。
