# Knowledge Transformer 总体架构 v3.15

## 0. 设计原则

Knowledge Transformer（KT）不是神经网络 Transformer 的复刻，而是**借用 Transformer 的结构性隐喻**来构建一个知识编译系统。v3 在 v2 基础上整合 Hedge 检测、显式传递推理和跨项目借鉴，形成完整的架构闭环。v3.1 进一步采纳「记忆底座」M 系列不变量的"判定 + 反例 + 报错"三列格式，新增 K34–K44（相对时间消歧、真值隔离、冲突不自动选边、冲突显式登记、状态单调性、缺失语义分离、失效闭包完整性等），并修复 P0–P6 内部一致性问题。v3.2 新增**探索性推理（Path F）**——以 KT 的"已知无知"（负向声明、未解决冲突、缺失语义）为驱动信号，通过 LLM 生成带约束的假设，并回流编译管道验证一致性，实现"编译知识 → 识别空白 → 生成假设 → 验证 → 更新知识"的认知闭环。新增 K45–K47 探索性推理不变量。v3.3 明确 **LLM 调用治理**：新增 §3.4 汇总全部 LLM 调用点（C1–C10 白名单）、统一约束与禁用清单，新增 K48–K50（调用白名单、调用可审计与角色隔离、输出不得越权），并把 Agent 查询激活阈值统一为 Gate ≥ 0.5。v3.4 新增**思考模式（Thinking Mode / Path G）**：面对单次前向不足以给出答案的复杂查询，先进入查询期多轮内循环——每轮思考输出以 `origin=thinking`、`ephemeral=true` 的临时 `thought_trace` 再次进入 L0 与统一层栈，经规则化终止条件收敛后由 C8 输出最终答案；新增 §7.5、C11–C12（§3.4.1）、K51–K54（思考轨迹临时隔离、循环必终止、依据标注与答案接地、生成与校验角色隔离）。v3.5 新增**论证图层（Argument Graph / §7.6）**：把推理步与证据解耦为六类节点、七类边，用只算不写的确定性判定器 `assess()` 做最小不动点闭包，输出六档论证档位与缺口清单；修正源讨论为六类节点、补齐 `conflicted` 产出规则、以最小不动点处理环；新增 K55–K60。v3.6 新增**会话级临时状态（§7.7）**与**论证图与失效闭包的衔接（§7.8）**：同一查询会话内的临时工作状态（`origin=session`、`ephemeral=true`）只用于指代消解与上下文延续，不是证据、不得引用、会话结束即销毁，进入知识库只能经新文档 Turn 或 Path F 人工审核后的新 Turn；把论证图边（`premise` / `concludes` / `depends_on` / `attacks` / `blocks`）纳入 K44 失效闭包投影，并统一 `premise_superseded_removed` 与闭包的派生语义（只标受影响，不写回状态、置信度或档位）；新增 K61–K64。v3.7 补齐**输入侧与控制面**：新增 §0.5 输入文档定位与 claim 分层——"文件是真相"只承诺忠实记录文档所述，不保证文档内容在现实中为真，输入内容按 `content_type` / `modality` / hedge / `status` / 来源元数据分层治理；新增 §2.6 **深度只升不降**——路由由确定性规则给出基准门控，模型只能通过结构化请求提高推理深度，不能借自然语言"这不重要"把核查降级；新增 §7.5.5 思考模式的**结构信号规则控制器**——以 `assess()` 的档位、缺口数、冲突计数等确定性结构信号驱动剪枝与终止，模型自评只作参考、不作剪枝依据，且不改变 `assess()` 只面向已编译论证图的边界；新增 §7.7.7 **对话新材料入口隔离**——多轮对话中的新材料先进入待编译收件箱 `intake_inbox`，经新文档 Turn 与 L0/L1 抽取锚定后才能生成 claim 与证据，口头说法只记为会话级 `unverified_assertions`，不得使旧节点失效，也不得直接生成 `rebuttal` / `attacks` 边；新增 K65–K67。不变量总数为 K1–K67。v3.8 借鉴 ABACUS-1（低成本高智商推理模型方案）的工程纪律、评测口径与调度规则，新增 §0.5 **provenance 类**（`observed` / `computed` / `inferred` / `hypothesized`）与**答案级证据纪律**（无 `evidence` 节点的断言不得以断言语气输出，K68），在 §7.5.5 引入**双条件停机**（经济条件 + 鲁棒条件，缺一返回 `undecidable` + 当前分布），显式写入**调度信号必须比它省下的计算便宜**原则，并在 §9.7 新增 `cost-per-correct` / `overthinking ratio` / `ECE@path` / 调度信号成本四项评测指标；同步新增 §11.3 取舍说明与 §10 K68；拒绝学习型 KL/EIG 统一货币、固定数值天花板（`p_cap=0.6`）、学习型 EIG 调度器与神经网络内核。不变量总数为 K1–K68。v3.9 对 v3.8 语义做核心收紧与边界修复：provenance 仅描述产生方式、不授予证据资格（仅 `observed` 且 `content_type=verbatim`、锚点有效、`status ∈ {verified, asserted}` 的 claim 可按 §7.6.2 成为 `evidence`，`computed` 不因 `replay_log` 取得证据资格，`hypothesized` 须经审核形成新 Turn）；K68 校验回答所采用的完整支持证明；AND 必需前提不可缩小（任一失效使整条 AND 路径失效）；论证闭包与档位投影分离、未消解反驳统一聚合后一次降级；`assess()` 返回 `availability` / `grade` / `gaps` / `trace`（L3 未编译为 `not_compiled`、`grade=null`，不是第七档也不是 `open`）；调度、档位与回答资格分离（不新增 `undecidable_*`，`current_distribution` 改为 `evidence_snapshot` + `gaps`）；claim 状态由 `governance/` 追加治理记录在固定 `view_version` 投影；复核确认查询路径（D-like / C-like 只读分支）与同轮混合输入按项分流；§9.7 评测口径修正（CPC、overthinking ratio、ECE@path、调度信号成本）。不变量总数为 K1–K68。v3.10 新增**世界知识层（World Knowledge Layer，W 层）**：在 §0.5 增加世界知识分层维度（三层信任分级 W1–W3 与五类来源域）；在 §3.4 把 C8 答案生成放宽为"可基于 `citations` 或 `world_citations` 断言，且世界引用必须显式"；在 §7.6 论证图新增第七类节点 `external_premise`（外部前提）与 `world_ref` 绑定、按最弱 `world_tier` 的档位封顶（W1/W2 → `supported`、W3 → `assumed`，使用外部前提的路径不得判 `closed`）；新增附属规格 `specs/world_knowledge_spec.md`；新增世界知识注册表 `world/`（只增不改、`registry_version` 正交投影）、世界—文档冲突登记 `world_conflict`（不自动选边）与失效传播；新增不变量 K69–K73。不变量总数为 K1–K73。v3.11 新增**多租户基座（Multi-Tenant Base）**：Knowledge Store 分裂为共享只读基座 `base/` 与用户私有覆盖层 `overlay/{user_id}/`，视图投影函数扩展为双层组合 `resolve_layered(base_view_version, overlay_view_version, user_id, query_context)`；overlay 可以扩展和冲突登记 base 的 claim，但不得改写、取代或使 base 失效；overlay 之间互不可见；世界知识注册表全局共享；基座升级时对活跃 overlay 执行增量冲突重检测；新增 overlay → base 提升审核通道；新增附属规格 `specs/multi_tenant_spec.md`（v3.11.0）；新增不变量 K74–K78。v3.12 新增**Checkpoint 与恢复机制（草案）**：定义系统状态检查点模型（版本元组 `CheckpointState` = `base_view_version` + `overlay_versions` + `registry_version` + `index_watermarks` + 完整性哈希）、全量与增量检查点、系统级与 overlay 级恢复语义、Turn 提交原子性保证（compiling 丢弃 / sandbox_ready 验证后提交或丢弃）、恢复后索引确定性重建（不调用 LLM）、恢复期间访问控制与多租户恢复交互矩阵；新增附属规格 `specs/checkpoint_recovery_spec.md`（v3.13.0-draft）；新增不变量 K83–K86（草案）。v3.13 新增**代码摄入与静态分析（草案）**：L0-SA 双通道管线（fast/deep）、Code Claim schema 扩展（modality: code_declaration、extraction_confidence、evidence_scope、symbol_hashes）、Code Turn 生命周期适配（L4.5 blast-radius 子层）、编译器验证在 K42 中的定位、跨模态冲突检测与不自动选边、检索层统一排序融合、代码知识评估集设计（五类查询 + 五项新指标）；新增附属规格 `specs/code_intake_spec.md`（v3.14.0-draft）；新增不变量 K87–K91（草案）。v3.15 新增**统一结构化摄入框架（草案）**：以冻结源快照、L0 Dispatch、可插拔确定性 Extractor、多态 Anchor、正交 content_format / claim_kind、范围限定核验及增量依赖契约统一代码与表格；新增 `structured_intake_spec.md`，代码规格改为其代码实例，表格定义 RowClaim / CellRef、表头与单位绑定、公式原文/缓存/复算三轨。修正代码草案的 modality 复用、抽取即 verified、C6 工具归属与 L4.5 新层歧义；公共证明范围不采用强度线性等级，computed 不升级为 observed。新增 K92–K94，收紧 K88/K90/K91；所有附属规格按 v3.15 核心基线同步，保留正式/草案状态。主文档从 v3.13 直接整合原代码 v3.14.0-draft 与统一摄入 v3.15.0-draft，未单独发布主文档 v3.14。不变量编号范围为 K1–K94（含既有保留位；K83–K94 为草案）。

### 0.1 Transformer 类比映射

| Transformer 概念 | KT 对应物 | 关键差异 |
|---|---|---|
| Token | Document / Query | 粒度远大于 token |
| Position Embedding | span + 章节路径 + doc_hash | 位置即证据本体，不是辅助信息 |
| Prefill | L0+L1 全量物化 | 非缓存，是冻结的不可变快照 |
| KV Cache | Claim Store + Edge Store | 追加式、版本化、可审计 |
| Multi-head Attention | 并行异构视图抽取（6 类特征） | 必须跨源异构，否则同错（K22） |
| FFN 升维/降维 | 保留候选与分歧 → Agent 查询 → 裁决塌缩 | 分歧需要表示宽度（K19）；FFN 可调用 Agent |
| Residual Stream | 锚点 + 只增不改 | **主干约束，每层只加不换** |
| LayerNorm | 层间契约校验 | 格式与不变量把关 |
| **GatedDeltaNet 门控** | **每层 Gate 控制处理深度** | **所有路径经同一层栈，门控决定强度** |
| Early Exit | 能力位图 + 负向声明 | 退出单位是每篇文档 |
| Toolformer / Tool-use | FFN 嵌入 Agent 查询 | Agent 只读 + 可审计 |
| **Attention to Gaps** | **已知无知驱动探索性推理（Path F）** | **负向声明 + 未解决冲突 → 假设生成 → 回流验证** |
| **Argument Graph / 论证聚合（AND/OR 闭包）** | **论证图层（§7.6）：推理步节点 + 六档档位判定** | **推理步独立于证据；档位只算不写（K55/K56）** |
| **Working Memory / Scratchpad** | **会话级临时状态（§7.7）：跨查询的指代与上下文** | **仅查询会话期有效、不可引用、结束即销毁（K61/K62）** |
| **Dependency Propagation** | **失效闭包投影（§7.8）：论证图边并入 K44 闭包** | **多跳传播 + 只标受影响，不写回状态/置信度/档位（K63/K64）** |

### 0.2 三条铁律

1. **推理不等于证据** — 所有抽取产物必须有原文锚点，LLM 的输出是假设，不是事实（LLM 调用治理见 §3.4）；思考模式的 `thought_trace` 同样只是推理轨迹，不是证据（K51）；会话级临时状态（§7.7）同样不是证据，不得引用或入账（K61/K62）；论证档位 `closed` 只表示在当前已编译图谱内论证闭合，不等于为真；推理步与假设依赖都不是证据（§7.6、K55–K60）
2. **文件是真相** — 源文档不可变，所有知识都是派生物。这里的"真相"指**关于"文档说了什么"的唯一忠实来源**（从源文档到 claim 的抽取必须保真、锚定、可回溯，K1/K5/K23），不保证文档内容在现实世界中为真；输入文档本身的公信力、时效、口径与主张强度按 §0.5 分层对待，不以"源文档如此"替代对 claim 的治理
3. **人工纠正 patch 化** — 纠错不直接改历史，通过 supersedes 链追加

### 0.3 主干约束：残差流优先

残差流是整套架构最核心的约束。原文锚点始终可回溯，每层只往流上叠加信息，从不替换或覆盖。这个约束比 attention 机制更根本——如果任何一层的产物覆盖了历史产物，整套系统的可审计性就崩溃了。

在 GatedDeltaNet 的类比中，残差流对应的是**选择性记忆**：每层接收完整的残差流，通过 Gate 决定"我要在这个流上做什么"，然后把结果叠加回流中。门控不是"跳过这层"，而是"这层在当前路径下的处理强度是多少"。

### 0.4 术语与缩写表

| 术语/缩写 | 全称 | 定义 |
|---|---|---|
| **KT** | Knowledge Transformer | 本系统的名称，知识编译系统 |
| **Claim** | — | 知识原子单位：一条锚定到原文的、不可变的断言，含 content_type / modality / anchor |
| **Turn** | — | 编译管道的一次完整执行，对应一个输入文档或一次查询；思考模式的 inner turn 是查询期临时 Turn（K51） |
| **Span** | — | 源文档中一段连续的字符位置范围 `[start, end]` |
| **Anchor** | — | 指向不可变源快照的多态定位；文本保留 doc_id / section / span / quote，代码与表格使用格式 selector 和载荷哈希（structured_intake_spec:§3.5） |
| **claimset_hash** | — | 一次 Turn 产出的所有 claim 的内容哈希，落盘后冻结（K21） |
| **doc_hash** | — | 源文档内容的哈希值，用于标识文档版本 |
| **Residual Stream / 残差流** | — | 核心数据流：每层只增不改（K2），保证历史信息永不丢失 |
| **LayerNorm** | Layer Normalization | Transformer 中层间归一化操作；在 KT 中映射为层间契约校验 |
| **Prefill** | — | Transformer 推理的初始阶段（全量处理所有输入 token）；在 KT 中映射为 L0+L1 全量物化 |
| **KV Cache** | Key-Value Cache | Transformer 的键值缓存机制；在 KT 中映射为 Claim Store + Edge Store |
| **FFN** | Feed-Forward Network | Transformer 的前馈网络层；在 KT 中映射为候选保留 → Agent 查询 → 裁决 |
| **Gate Vector / 门控向量** | — | 每层的处理强度配置，值域 [0, 1]，决定处理深度 |
| **supersession / supersedes** | — | 取代关系：新 claim 显式取代旧 claim，旧 claim 保留但不进入当前视图 |
| **Hedge** | — | 语言学概念：表示不确定性或缓和语气的词语（如"可能""似乎""据报道"） |
| **Deontic / 道义** | — | 语言学范畴：表示义务/许可/禁止的模态词（如"应""必须""不得"） |
| **capability_bitmap** | — | 层能力位图：标记每个层是否完成了编译（K3/K4） |
| **Agent** | — | KT 中的只读查询组件，可从 Knowledge Store 检索知识辅助裁决（K28/K29）；若由 LLM 驱动，按 §3.4 C10 约束 |
| **底座 LLM / base model** | — | 承担抽取与裁决的通用大模型；V1 与 V2 必须使用不同底座（K22），裁判模型也必须与生成模型不同底座（K49） |
| **LLM 调用点（C1–C12）** | — | §3.4.1 登记的允许调用 LLM 的位置编号；白名单之外禁止调用（K48） |
| **Thinking Mode / 思考模式** | — | 查询期多轮内循环前向：单次前向不足以回答时，思考步以临时轨迹回流统一层栈，按规则化条件终止后再输出最终答案（§7.5、Path G） |
| **Thought Trace / 思考轨迹** | — | 思考模式的查询期临时结构化步骤序列；`origin=thinking`、`ephemeral=true`，不进 Knowledge Store 与 default 视图，不得作为 citation（K51） |
| **Inner Turn** | — | 思考模式每轮内循环产生的临时 Turn（`turn_inner_*`），过统一层栈与 LayerNorm，但不提交正式发布（K51） |
| **Argument Graph / 论证图** | — | 论证图层的派生结构：七类节点（claim / reasoning_step / evidence / assumption / rebuttal / question / external_premise）+ 七类边（premise / concludes / supports / attacks / depends_on / supersedes / blocks），按 Turn 追加（§7.6） |
| **Argument Grade / 论证档位** | — | 查询期 `assess()` 的确定性输出：`closed / supported / assumed / open / conflicted / retracted`；只算不写，不写回 `claim.status`（§7.6、K56） |
| **Reasoning Step / 推理步** | — | 论证图中的独立节点（`kind=reasoning_step`、`content_type=inferred`），由 L3 `inferred_relations` 展开，带 premises 与 rule（§7.6、K55） |
| **Gap List / 缺口清单** | — | `assess()` 返回的缺口列表 `[{type, target, reason}]`：非 `closed` 档位必须非空（K59）；回流 Path F 的 `gap_ref` 与 `review_queue`（§7.6） |
| **Session State / 会话级临时状态** | — | 同一查询会话内跨多次查询的临时工作状态（指代消解、临时结论摘要、未解决问题、用户会话约束）；`origin=session`、`ephemeral=true`，不是证据、不得引用、会话结束即销毁（§7.7、K61/K62） |
| **失效闭包投影 / Invalidation Closure Projection** | — | 把论证图边（`premise` / `concludes` / `depends_on` / `attacks` / `blocks`）映射为 K44 失效闭包的传播方向，使上游变更沿论证链传播为派生标记 `stale` / `affected_by_upstream_change`；只标受影响，不写回状态或档位（§7.8、K63/K64） |
| **裁判 ≠ 生成者** | — | 语义裁决更换角色与底座，且裁判看不到抽取推理链（§3.4 C4、K49） |
| **GatedDeltaNet** | — | 一种带门控机制的线性 RNN 架构，KT 借其门控思想（非逐层跳过，而是处理深度控制） |
| **Toolformer** | — | 将工具调用能力嵌入语言模型的架构，KT 借其 FFN 内嵌 Agent 查询的思路 |
| **P0–P6** | — | 文档内部一致性审查中发现的 7 个问题的编号（详见改进提案文档） |
| **M0–M20** | — | 「记忆底座」设计文档中的 21 条不变量编号（详见改进提案文档） |
| **Path A–G** | — | 七种预定义门控模板，对应不同意图场景（详见 §2.2） |
| **抽取忠实性 / 内容可信性** | Faithfulness / Veracity | 前者是 KT 的保证：claim 忠实于源文档所述且锚点有效（K1/K5/K23）；后者不是 KT 能保证的：文档内容在现实中是否为真、是否过时或低权威，只能靠来源元数据、hedge、冲突登记与人工审核分层治理（§0.5） |
| **深度只升不降** | — | 控制面原则（§2.6、K65）：基准门控只由 Router 确定性规则给出，模型只能以结构化请求提高某层处理深度，不能通过自然语言或自评把核查降级 |
| **Unverified Assertion / 会话级未验证主张** | — | 用户在对话中口头提供、尚未经文档编译与锚定的说法；仅存于 `session_state.unverified_assertions`（`verified=false`、`can_invalidate=false`、`session_only=true`），不是 claim / evidence，不得使旧节点失效，也不得生成 `rebuttal` / `attacks` 边（§7.7.7、K67） |
| **Intake Inbox / 证据收件箱** | — | 对话中上传/粘贴的新材料在正式编译前的暂存区（`status ∈ {pending_compile, compiling, compiled, rejected}`）；位于 Knowledge Store 之外，入箱不等于证据，只有经新文档 Turn（Path B）完成 L0/L1 抽取与锚定后才产生 claim（§7.7.7、K67） |
| **World Knowledge Layer / 世界知识层（W 层）** | — | Knowledge Store 内的只读注册表 `world/{entry_id}.json`：存放不来自被编译文档、但为理解文档或组织答案所必需、经审核登记的世界知识（单位换算、公开标准条文、确定性工具复算结果、常识性定义）；不是 L0–L6 之外的新层，不增加门控维度，不授予 `evidence` 资格（§7.9、K69/K73） |
| **World Tier / 世界知识信任分级** | — | 世界知识条目的三层信任分级：`W1` 确定性自明（可确定性工具复算或公理化自明）、`W2` 公共权威（可溯源到条目级的标准 / 规范 / 官方发布）、`W3` 一般世界知识（广泛接受但无单一权威、可能有时效性）；由登记规则或审核人核验确定，不由 LLM 填写（§7.9、K69） |
| **world_ref** | — | 世界知识条目的版本固定引用 `world:{entry_id}@{version}`；用于论证图 `external_premise` 节点、回答 `world_citations` 与 `trace`，不随注册表后续修订漂移（§7.9、K71） |
| **External Premise / 外部前提** | — | 论证图第七类节点（`kind=external_premise`），表示该推理步显式依赖一条经登记的 active 世界知识条目；只经 `premise` 边指向 `reasoning_step`，不得作为 `evidence` 或 `supports` 起点；使用它的支持路径不得判 `closed`（§7.6、§7.9、K71） |
| **world_citations** | — | 回答结构与 `citations` 并列且分轨的顶层数组，每项含 `entry_id` / `world_ref` / `world_tier` / `source_domain` / `source_ref` / `as_of`；与文档引用不得互相冒名（§7.2、§7.9、K70） |

### 0.5 输入文档的定位与 claim 分层（v3.7 新增）

**先回答一个根本问题：KT 不能保证输入文档一定是正确的。** "文件是真相"（§0.2 铁律 2）承诺的是**抽取忠实性（faithfulness）**——claim 必须忠实于源文档所述，锚点有效、数字守恒、退化区域不产出 `verbatim`（K1/K5/K23）——它不承诺**内容可信性（veracity）**：源文档可能写错、过时、自相矛盾、带 hedge、只有个人权威，或是故意误导。系统能做的不是"保证输入为真"，而是把两件事分开：**对"文档说了什么"保持唯一忠实来源与可回溯证据链；对"文档说的在现实中是否成立"保持克制、分层标注、登记冲突、交由审核与查询期论证档位表达下界。**

据此，输入内容不是被一视同仁地当作事实，而是按以下维度分层对待：

| 分层维度 | 取值 | 治理规则 |
|---|---|---|
| `content_type` | `verbatim` / `inferred` / `synthesized` / `hypothesis` / `hypothesis_verified` | 只有 `verbatim` 且锚点有效、`status ∈ {verified, asserted}` 的 claim 才能成为证据（`evidence` 节点，§7.6.2）；`inferred` / `synthesized` 只能作为推理产物或组织产物，不能直接充当证据；`hypothesis` 不入 default 视图（K45），`hypothesis_verified` 只来自经一致性检查与人工审核的新 Turn |
| `modality` + `qualifier` | 道义（obligation / permission / prohibition）与陈述（assertion）分轨 | 道义内容走规范轨道而非真值校验轨道（K39）；条件性义务必须带 `condition_ref`（K13）；`qualifier`（如时限、适用范围）随 claim 一起进入比较与推理，不因摘要而丢失 |
| hedge 与语用标记 | `hedge_score`、`hedge_annotations`、`pragmatic_label` | `hedge_score ≥ 0.5` 的 claim 不得抽为 `assertion`，并按 K30 下调置信度、标 `hedge_conflict`，下游引用必须携带 hedge 状态（K34）；V6 标为假设/否定的 claim 触发语用否决（K25） |
| `status` | `asserted` / `verified` / `disputed` / `superseded` / `withdrawn` | claim 保存**创建时内容与初始状态**，后续核验、争议、撤回、取代和人工 patch 作为**追加治理记录**（append-only，绑定新 Turn 与基准视图），`effective_status` 在固定 `view_version`/评估时点投影；历史视图不读取未来事件。输入文档抽取出的 claim 初始为 `asserted`，**不自动等于 `verified`**；`verified` 只能由确定性核验流程或人工审核产生，LLM 不得设置（K42/K50）；K42 约束的是**合法状态转移与终态不可回退**，不是五个状态的强弱排序；`verified ↔ disputed` 的合法转换不代表事件历史回退，单调增长的是治理记录，不是状态本身。 |
| 来源元数据 | `source_authority`、`as_of`、`doc_hash` / `doc_version`、`origin` | 权威分级 `regulation > internal_policy > runbook > personal`，低权威不得自动覆盖高权威（K12）；含"目前/最新"等相对时间的 claim 必须绑定 `as_of`，否则标 `unresolved_time` 且禁入 default 视图（K38）；每次编译绑定 `doc_hash`，历史 Turn 不可改（K21） |
| 冲突与分歧 | `contradiction` / `supersession` / `extension` | 互斥值必须显式登记冲突（K41），未解冲突入 `review_queue`（K8），不自动选边、`resolved_by ≠ model`（K40）；回答并列双方而非强行裁决 |
| 论证档位 | `closed` / `supported` / `assumed` / `open` / `conflicted` / `retracted` | 档位是"当前已编译图谱内能给出的下界"，不是真值赋值；`closed` 只表示论证闭合，不等于为真（§7.6、K56）；回答必须按档位措辞映射并列出缺口（K59） |
| provenance 类 | `observed` / `computed` / `inferred` / `hypothesized` | 描述 claim 与证据的产生方式，**不授予证据资格**：`observed` 为源文档锚定产物（K1/K23），`computed` 为确定性代码运算（算术、集合、规则执行）的产物且必须带可重放记录，`inferred` 为推理步产物（K31/K55），`hypothesized` 为 Path F 假设（K45）。`computed` 仍属派生结论，以 `reasoning_step` 与 `premises` 参与支持链，重放只证明"给定输入按该规则得到该输出"，不证明输入为真，不跳过证据链；**仅** `observed` 且 `content_type=verbatim`、锚点有效、`status ∈ {verified, asserted}` 的 claim 可按 §7.6.2 成为 `evidence` 节点，`computed` 不因 `replay_log` 取得证据资格。`hypothesized` 不得进入论证图作为 `assumption` 或 `evidence`，只能在审核接受并形成新 Turn 后按实际来源参与派生推理（K60/K68） |
| 世界知识分层（v3.10 新增） | `world_tier ∈ {W1, W2, W3}`、`source_domain`（`deterministic_tool` / `public_standard` / `authoritative_reference` / `common_knowledge` / `expert_curated`）、`world_ref`、`world_citations` | 不来自被编译文档、但为理解文档或组织答案所必需的经审核世界知识存于 `world/` 注册表，按 `registry_version` 只增不改（K73）；三层信任分级与五类来源域必须匹配、`source_ref` 按来源域必填、`review_record` 非空，`world_tier` 不由 LLM 填写（K69）。**三条硬边界**：不授予 `evidence` 资格（不得成为 `evidence` 节点或进入 `citations`，只能作为 `external_premise` 外部前提经 `premise` 边参与推理步）；不替代文档（与世界知识冲突的文档 claim 不改写、不标 stale，只登记 `world_conflict` 进 `review_queue`，不自动选边，K72）；不隐式使用（任何使用世界知识的断言必须显式落入 `world_citations` 并以归属世界知识的措辞输出，不得说"根据文档"或"众所周知"，K70）。依赖外部前提的支持路径不得判 `closed`：W1/W2 封顶 `supported`，W3 封顶 `assumed`（K71） |
| 格式与命题类别（v3.15 草案） | `content_format`、`claim_kind` | 格式选择解析器，命题类别描述代码声明/行事实等；`modality` 继续表示道义/陈述，不以 code_declaration 或 table 占用；来源仍是被编译文档，非自动世界知识 |
| 抽取与证明范围（v3.15 草案） | `extraction_confidence`、`evidence_scope`、`normalized_content` | extracted 不等于 verified；核验记录显式对象/范围/工具与输入版本。原文与检索表示分离；scope 以明确蕴含和目标上下文判断，不是强度线性排序。computed/inferred 不因重放取得 observed evidence 资格（K92–K94） |

**输入文档的四个治理动作：** 其一，**不把文档当 oracle**——抽取的是"文档主张"，不是"世界事实"，回答引用必须回到源 claim 与锚点；其二，**置信度与不确定性显式化**——hedge、低权威、相对时间、解析退化都以结构化字段与审计标记保留，不静默抹平；其三，**多源冲突显式登记**——不同文档的说法冲突时登记为冲突边与审核队列，不靠"哪篇更新"自动选边；其四，**低公信来源降格处理**——个人笔记、口头说法、未经编译的材料不得与规范/正式文档同权，更不能作为证据进入论证图（§7.7.7、K67）。查询回答中的档位、缺口与措辞映射（§7.6.4）正是把这套分层传导到最终输出的机制。

**答案级证据纪律（v3.8 新增，v3.9 收紧，K68）：** 上述分层作用到单条 claim，但回答是 claim、证据、推理、冲突的综合输出，还需要在答案组装处设一道天花板。**K68 校验的是回答所采用的完整支持证明（selected support certificate），不是"支持链中存在任意 evidence 节点"这一必要条件。** 原文摘录或"文档主张 X"等直接引用，可凭有效的 L1 `claim` 与锚点成立，不强制编译 L3；派生结论必须展开 `reasoning_step`，**AND 支持的全部必需前提必须有相应有效依据，OR 支持至少需要一条完整支持路径**；路径上的假设、未验证前提、未解冲突与失效约束必须传播到回答措辞与缺口清单，不能因路径上碰巧存在一个 `evidence` 就忽略其他条件。如果回答所采用的完整支持证明无法构造（无证据、必需前提缺失、仅有无关或弱证据），该断言不得以断言语气输出，必须措辞为条件/假设/未成立，附缺口清单（K59），并触发 `not_evidenced` 审计标记。这条规则不是固定数值天花板（不用 `p_cap=0.6` 那样的硬编码），而是基于论证图结构的定性规则，由 `assess()` 与 §7.5.5 规则控制器统一执行，不依赖 LLM 自评分（K66）。它同时约束回答中的"最终结论"与"思考小结"：`thought_summary` 若只以 `hypothesized` 与 `inferred` 为支撑，不得被当作断言进入下一轮或最终回答。

---

## 1. 总体结构

```
                        ┌──────────────────────────────────────────┐
                        │        Router（意图分类 + 门控配置）        │
                        │  Intent → Gate Vector → Layer Plan       │
                        └─────────────────┬────────────────────────┘
                                          │
                    Gate Vector: [1.0, 1.0, 0.8, 0.2, 0.0, 0.5, 0.9]
                    (每层处理强度，0=直通, 1=全量处理)
                                          │
                                          ▼
          ┌───────────────────────────────────────────────────────────────┐
          │              Unified Layer Stack（统一层栈）                    │
          │                                                               │
          │  ┌─────┐   ┌─────┐   ┌─────┐   ┌─────┐   ┌─────┐   ┌─────┐  │
          │  │ L0  │──▶│ L1  │──▶│ L2  │──▶│ L3  │──▶│ L4  │──▶│ L5  │  │
          │  │结构  │   │忠实  │   │归一  │   │关系  │   │规范  │   │一致  │  │
          │  │解析  │   │抽取  │   │对齐  │   │结构  │   │层   │   │性   │  │
          │  └──┬──┘   └──┬──┘   └──┬──┘   └──┬──┘   └──┬──┘   └──┬──┘  │
          │     │         │         │         │         │         │      │
          │     ▼         ▼         ▼         ▼         ▼         ▼      │
          │  ┌──────────────────────────────────────────────────────┐    │
          │  │        Residual Stream（残差流，只增不改）              │    │
          │  │   anchor + claims + concepts + relations + norms     │    │
          │  │   + edges + governance + hedge + inferred_relations  │    │
          │  └──────────────────────┬───────────────────────────────┘    │
          │                         │                                    │
          │  ┌──────────────────────▼───────────────────────────────┐    │
          │  │         LayerNorm（每层出口契约校验）                   │    │
          │  └──────────────────────────────────────────────────────┘    │
          └───────────────────────────────────────────────────────────────┘
                                          │
                                          ▼
          ┌───────────────────────────────────────────────────────────────┐
          │              Knowledge Store (Append-Only)                     │
          │                                                               │
          │   ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐   │
          │   │  Claim Store  │  │  Edge Store  │  │  Document Meta   │   │
          │   │  (不可变事实)  │  │  (冲突/关系) │  │  (能力位图/来源) │   │
          │   └──────────────┘  └──────────────┘  └──────────────────┘   │
          │                                                               │
          │   current_view = resolve(turn_id, query_context)               │
          └───────────────────────────┬───────────────────────────────────┘
                                      │
                                      ▼
          ┌───────────────────────────────────────────────────────────────┐
          │                    Query Runtime                               │
          │   Retrieve → Agent Assemble → Answer → Self-Review → Feedback │
          └───────────────────────────────────────────────────────────────┘
```

---

## 2. Router：意图分类与门控配置

### 2.1 意图分类信号

Router 在 Layer 0 完成意图分类，使用**可计算信号**而非 LLM 自由裁量（Router 属于 §3.4.3 禁用清单，K48）：

| 信号 | 语义 |
|---|---|
| `is_query` | 输入是自然语言问题而非文档 |
| `is_new_document` | 输入是新文档或文档更新 |
| `is_compliance_query` | 查询涉及义务/合规 |
| `is_conflict_query` | 查询涉及冲突/变更 |
| `is_structural_query` | 查询涉及流程/结构 |
| `is_exploratory` | 用户主动请求探索性推理，或 `gap_harvester` 周期触发 |
| `complexity_score` | 文档长度 × 结构复杂度 × 域密度 |
| `needs_thinking` | 单次前向不足的可计算信号（§7.5）；任一命中即进入 Path G（K48/K52） |
| `is_argument_query` | 查询涉及论证评估，路由 §7.6 论证评估分支（复用已编译论证图） |

### 2.2 门控向量（Gate Vector）

Router 输出**每层的门控强度向量**，而非"走哪条路径"。每个维度对应一个 Layer，值域 [0, 1]：

| 门控值 | 语义 | 成本 |
|---|---|---|
| 1.0 | 全量处理：完整抽取 + Agent 查询 + 裁决 | 最高 |
| 0.5–0.9 | 部分处理：仅处理与该路径相关的产物子集 | 中等 |
| 0.1–0.4 | 轻量处理：仅做一致性检查 + LayerNorm 通过 | 低 |
| 0.0 | 直通：不做任何处理，残差流原样通过 | 最低 |

**预定义门控模板：**

```
Path A — Query Fast（简单事实查询）
  触发: is_query=True AND complexity_score < threshold_low
  Gate:  [1.0, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0]
Path B — Compile Full（新文档全量编译）
  触发: is_new_document=True
  Gate:  [1.0, 1.0, 1.0, 1.0, conditional, 1.0, 1.0]
Path C — Normative Targeted（合规定向编译）
  触发: is_compliance_query=True AND is_new_document=True
  Gate:  [1.0, 1.0, 0.3, 0.0, 1.0, 1.0, 0.5]
Path D — Relational Targeted（关系定向编译）
  触发: is_structural_query=True AND is_new_document=True
  Gate:  [1.0, 1.0, 1.0, 1.0, 0.0, 1.0, 0.5]
Path E — Conflict Resolution（冲突裁决）
  触发: is_conflict_query=True
  Gate:  [1.0, 0.3, 0.0, 0.0, 0.0, 1.0, 1.0]
  说明: L1=0.3 做轻量锚点回放（K26），不重新抽取 claim
Path F — Exploratory Reasoning（探索性推理）
  触发: is_exploratory=True（用户主动请求 或 gap_harvester 周期性触发）
  Gate:  [1.0, 0.3, 0.5, 0.5, 0.3, 0.8, 0.3]
  说明: 以 KT 的"已知无知"为驱动，解析探索目标、回放知识边界、做一致性检查后生成探索报告进 hypothesis_queue。
Path G — Thinking Mode（思考模式：查询期内循环前向）
  触发: is_query=True AND needs_thinking（单次前向不足的可计算信号，见 §2.1/§7.5）
  Gate（每轮内循环）: [1.0, 0.3, 0.5, 0.8, 0.3, 0.6, 0.3]
  说明: 把结构化思考步作为查询期临时 inner turn 回流统一层栈。
  终止: 规则控制器（K52）——max_rounds / 预算耗尽 / 无进展 / 覆盖达标 / 冲突未解；结构信号输入（§7.5.5、K66）。
  最终: thought_summary → C8 生成答案（K53）；空白按 K43 声明或转 Path F（K45–K47）。
```

### 2.3 门控向量的可学习性

初期使用预定义模板，后期可基于校准数据自动调整门控阈值。**不变量 K26：L1 的门控值在任何路径下不得低于 0.3（含纯查询路径，至少做轻量锚点回放）。**

### 2.4 条件激活：Layer 4（规范层）

L4 门控由道义标记密度决定是否提升至 0.8 下限（`max(path_gate, 0.8)`），结果只升不降并入 `base_gate[4]`。完整伪代码见 `routing_controller_spec:§4.4`。

### 2.5 Recompile Detector（借鉴 KnowLoom why-rebuild）

文档变更时由 `detect_recompile_needs` 判断哪些层需要新 Turn，未提及的层复用旧产物引用；Recompile 永远产生新 Turn（新 `turn_id` + 新 `claimset_hash`），不就地修改历史 Turn（K21）。完整伪代码与路由边界见 `routing_controller_spec:§4.10`。

### 2.6 控制面原则：深度只升不降（v3.7 新增）

路由必须可复现，因此门控的**基准值只由确定性规则给出**：Router 信号与预定义模板（§2.1/§2.2）、L4 条件激活（§2.4）、版本化阈值配置。基准门控记为 `base_gate`。在此之上，系统只接受**提高**处理深度的请求，不接受任何降低核查强度的输入。

门控合并通过 `effective_gate(base_gate, selected_gate, validated_raise)` 完成，逐层取 `max` 确保只升不降（含 L0 恒为 1.0、L1 ≥ 0.3 断言）。完整伪代码见 `routing_controller_spec:§4.5`。

模型（C11 思考步生成、Agent 查询等）如认为某层核查不足，只能提交结构化 `depth_raise_request`，经规则校验后与基准门控取逐层 `max`；请求必须可审计，并计入预算与 Path G 轮数上限（K52）。`depth_raise_request` 的 JSONC 结构与合法来源校验表见 `routing_controller_spec:§4.6`。禁止降级的四类输入面（自然语言话术、会话约束覆盖、模型自评作为深度依据、规则外路径切换）完整清单同见 `routing_controller_spec:§4.6`。

**不变量 K65 深度只升不降：** 对任意执行，有效门控向量逐层满足 `eff[l] >= base_gate[l]`；`base_gate` 只由确定性 Router 规则与模板配置产生（K48）；任何模型/自然语言/会话输入都不能使门控下降；L0 恒为 1.0、L1 不低于 0.3（K26）；提升请求受预算与轮数上限约束（K52）。

---

## 3. 层内结构：Gate + Multi-View + FFN-Agent + LayerNorm

每一层（L0–L6）的内部结构统一为四个阶段。门控值决定**处理深度**，分三档（与 §2.2 门控语义表一致）：

```
残差流入 → Gate 决策
  ├─ Gate = 0.0      → 直通（仅过 LayerNorm 入口校验）
  ├─ Gate 0.1–0.4    → 轻量处理（一致性检查 + 锚点回放，不触发 Agent 查询）
  └─ Gate ≥ 0.5      → 完整处理：
        Multi-View 抽取 (§3.1) → FFN + Agent 查询 (§3.2)
        → LayerNorm 校验 (§3.3) → 残差流叠加（只增不改）
```

| 门控区间 | 处理模式 | 产物 | 典型场景 |
|---|---|---|---|
| 0.0 | 直通 | 无新产物，仅 LayerNorm 入口校验 | Path A 的 L2–L6 |
| 0.1–0.4 | 轻量处理 | 一致性检查报告 + 锚点回放状态 | Path E 的 L1、Path F 的 L1/L4/L6 |
| 0.5–1.0 | 完整处理 | 完整 claim/edge/norm 等层产物 | Path B/C/D 的大部分层 |

Agent 查询在 Gate ≥ 0.5 时可用；轻量处理不触发 Agent 查询。

### 3.1 Multi-View 抽取：六类异构特征

| 视图类型 | 特征来源 | 产出 | 异构性来源 |
|---|---|---|---|
| **V1: LLM 结构化抽取** | 底座 LLM-1 + 结构化 prompt（§3.4 C1） | 完整 claim（含模态/限定语/锚点） | LLM 语义理解 |
| **V2: LLM 语义抽取** | 底座 LLM-2 + 语义 prompt（§3.4 C2） | claim（侧重关系与隐含语义） | 不同底座 + 不同 prompt |
| **V3: 规则模板抽取器** | 正则/模板/领域词典 | SPO 三元组（天然丢失模态） | 非 LLM，纯符号 |
| **V4: 统计特征抽取** | TF-IDF、NER 频次、关键词共现 | 实体频次分布、主题簇 | 纯统计，无语义 |
| **V5: 结构特征抽取** | 依存句法树、篇章结构解析 | 句子间主从关系、段落逻辑 | 句法/篇章结构 |
| **V6: 语用特征抽取** | 言语行为分类、模态词检测、否定/假设识别、**Hedge 检测** | 断言/承诺/指令分类、hedge_score | 语用学 |

**为什么需要六类？** K22（同源一致不计入佐证）要求跨范式异构。V1+V2 都是 LLM，训练数据和 RLHF 偏好高度重叠。V4（统计）对 LLM 幻觉免疫，V5（结构）看句法不看语义，V6（语用）关注说话行为而非说话内容。

**LLM 边界：** 六类视图中只有 V1、V2 调用 LLM（§3.4 C1/C2），V3–V6 禁用 LLM（§3.4.3）。V1/V2 输出只是候选，须经 LayerNorm 与不变量校验后才能进入残差流。思考模式的思考步生成/校验（§3.4 C11/C12、§7.5）不属于六视图，只存在于查询期临时 `thought_trace`，不进正式知识。

分阶段启用策略、允许丢失集（K20）与分歧处理规则的完整定义见 `knowledge_store_spec:§3.1`。

### 3.2 FFN + Agent 查询：层内知识增强

每层 FFN 可在 Gate ≥ 0.5 时嵌入 Agent 查询动作，从 Knowledge Store（只读，K28）检索相关证据附加到候选集，随后经裁决塌缩（规则优先、语义兜底、判不了进人工队列）叠加到残差流。完整的 FFN+Agent 流程图、查询目标（L1–L6）与 Agent 查询约束见 `routing_controller_spec:§3.2`。

### 3.3 LayerNorm：层间契约校验

每层出口执行四项校验（格式、不变量、不确定性传播、宽度守恒 K19），任一失败则标 `layer_norm_failed` 并进审计队列、不叠加到残差流。完整的四项校验清单见 `knowledge_store_spec:§3.3`。

### 3.4 LLM 调用点、统一约束与禁用清单

KT 中 LLM **不是管道本体**，而是被层内结构白名单化的一个组件：只在 §3.4.1 登记的 12 个调用点（C1–C12）使用，调用点之外一律不得调用 LLM（K48）。所有调用点共同遵守 §3.4.2 的约束与 §3.4.3 的禁用边界。

#### 3.4.1 调用点白名单（C1–C12）

| 编号 | 位置 | 用途概要 |
|---|---|---|
| **C1** | L1 · V1 | 结构化抽取完整 claim |
| **C2** | L1 · V2 | 语义抽取（关系与隐含语义） |
| **C3** | L0 · 解析交叉校验 | 与非 LLM 版面分析器互校验 |
| **C4** | FFN · 裁决塌缩 | 语义分歧裁决（裁判 ≠ 生成者） |
| **C5** | L5 · 冲突检测第二层 | 判断候选对是否真实冲突 |
| **C6** | L5 · 冲突检测第三层 | 深度冲突分析（不得自动选边） |
| **C7** | Path F · 假设生成 | 针对 gap 生成带约束假设 |
| **C8** | 查询期 · 答案生成 | 检索结果组织为自然语言答案（可基于 `citations` 或 `world_citations` 断言；世界引用必须显式，见 §7.9） |
| **C9** | 离线 · 校准探针 | 产出校准假设与分歧信号 |
| **C10** | FFN · Agent 查询 | 只读检索 Knowledge Store 证据 |
| **C11** | 查询期 · 思考步生成 | 复杂查询的结构化思考步 |
| **C12** | 查询期 · 思考步校验 | 校验思考步依据与偏题 |

完整 C1–C12 调用条件、输入/输出约束与模型选择见 `routing_controller_spec:§4.7`。

#### 3.4.2 统一约束（适用于所有 C1–C12）

1. **候选而非事实：** LLM 输出是假设/候选，必须带锚点（C1–C3 的锚点、C8 的 `citations`；使用世界知识时须来自注册表读取的 `world_citations`，不得由模型自评生成）或显式类型标签（`inferred` / `hypothesis`），不得伪装成 `verbatim`（铁律 1、K31、K45、K70）。
2. **白名单制：** 只有 C1–C12 可调用 LLM（K48）；新增调用点必须先登记在本表，并新增对应不变量。
3. **调用可审计：** 每次调用记录 `model_id / base_model / prompt_template / prompt_hash / input_span / output / adoption_decision`（K49），以支撑 K22 与 K29。
4. **角色与底座隔离：** 生成与裁决使用不同角色、不同底座，裁判看不到生成推理链（K49）；V1/V2 同底座一致不计入佐证（K22）。
5. **不可直接写库：** LLM 输出只能进入候选集，必须经 LayerNorm + 不变量校验后由层管道写库（K36）；不得修改历史 Turn（K2/K21）。
6. **不得越权设状态：** `status`、`verified`、`resolved_by`、`absence_reason`、`capability_bitmap`、论证档位 `argument_grade`、世界知识 `world_tier` / `source_domain` 及 `world_citations` 的条目元数据由规则 / 审核流程或注册表读取产生，LLM 不得填写（K40/K42/K43/K50/K56/K69/K70）。
7. **不得提升不确定性：** LLM 不得提升上游 `structure_confidence`；低置信输入只能继承或降低（K23）。
8. **失效降级：** LLM 不可用或超时 → 该候选标 `llm_unavailable` 并记入审计，不可静默跳过或伪造结果；规则能判的仍走规则。
9. **成本约束：** Agent 查询仅在 Gate ≥ 0.5 触发；查询期渐进式检索先规则匹配、再 Agent 查询、最后才调 LLM 生成答案（§7.1）；思考模式按 K52 受 `max_rounds`（默认 3，硬上限 5）与预算约束。
10. **思考步临时性：** C11/C12 的产出只存在于查询期 `thought_trace`（`origin=thinking`、`ephemeral=true`），不进 Knowledge Store、不进 default 视图、不得作为 citation（K51/K53）；思考步必须标注 grounding，且只能作为候选推理，不得升格为 verified claim（铁律 1）。

#### 3.4.3 禁用清单（明确禁止调用 LLM 的位置）

| 位置 | 为什么禁止 | 由谁负责 |
|---|---|---|
| Router 意图分类（§2.1） | 必须可复现、可校准；LLM 自由裁量不可审计 | 可计算信号 + 阈值（K48） |
| 冲突自动裁决 / 选边 | 模型不得做权威判断 | 人工审核 / 确定性规则；`resolved_by ≠ model`（K40） |
| 视图 V3 规则 / V4 统计 / V5 结构 / V6 语用（含 Hedge） | 异构性来源：必须是非 LLM 范式，否则同源同错（K22/K24） | 正则模板词典 / 统计 / 句法分析器 / 语用规则 |
| L3 显式传递推理（`inferred_relations`） | 推理产物必须可重放、可回溯前提 | 四条确定性规则（K31–K33） |
| L4 条件激活 `compute_l4_gate` 与道义标记计数 | 门控必须可判定、可复现 | 词典 / 计数规则（§2.4） |
| 状态转移、失效闭包、能力位图、`absence_reason` | 系统状态必须由结构推导 | 确定性规则（K42/K44/K43/K4） |
| 锚点保真 / 数字守恒 / 置信度推导 | 校准 C 类：不能用 LLM 当 oracle | 规则校验 K1/K5 + 人工抽样 |
| Knowledge Store 写入与历史修改 | 唯一写路径是层管道提交；只增不改 | LayerNorm + Sandbox（K2/K21/K36/K50） |
| 思考循环的终止 / 继续判定 | 循环必须可审计、可终止、可复现 | 规则控制器：轮数 / 预算 / 无进展 / 覆盖 / 冲突（K52） |
| 思考轨迹升格为证据或写入正式知识 | 思考是推理不是证据（铁律 1）；轨迹无源文档锚点 | 查询期临时 `thought_trace`（K51）；空白按 K43 声明或转 Path F（K45–K47） |
| 论证档位判定 / 闭包检查（`assess`，§7.6） | 档位必须确定性、可复现、可解释，且只算不写（不得写回 `claim.status`） | 规则化闭包判定器（K56/K57/K48） |
| 世界知识登记 / 修订 / 撤回 / `world_tier` 判定（§7.9，`world/` 注册表） | 来源域与信任分级须经审核核验，不得由模型自评；注册表只增不改、可追溯 | 人工审核 / 确定性工具复算 / 规则化导入；LLM 只能产出 `world_registry_proposal` 进 `review_queue`（K48/K50/K69/K73） |

非文本摄入插件的 Dispatch、AST/LSP、表格解析与公式引擎均为确定性工具，禁止调用 LLM；C6 仍是 L5 的 LLM 深度冲突分析，不是 rule:compiler 的归属编号。既有文本 C3 职责不扩张，L3 不新增代码行为 LLM 推理。公共契约见 `structured_intake_spec:§3.1–3.3`。

**判定原则：** 能用规则判的不上模型；必须语义判断的换角色换底座（裁判看不到抽取推理链）；判不了的进人工队列。这三句把 LLM 的适用边界压缩到"语义"这一个维度上——LLM 不掌握状态、不掌握写入、不握裁决权，只提供候选与语义判断。

---

## 4. 层定义

所有层共享 Section 3 的内部结构。以下是每层的**特有职责和产出**。

### Layer 0: Input Classification & Structural Parsing

**门控行为：** 所有路径 Gate=1.0（不可降）。

**职责：** 判断输入类型，建立 turn 边界，解析文档结构，标记解析不确定性。思考模式下额外接收 `doc_type=thought_trace` 临时 inner turn（`origin=thinking`、`ephemeral=true`），仅解析 step 结构并派发 `turn_inner_*`，不建立发布边界（K51）。LLM 不得单独决定 structure，差异区域按 K23 下传（§3.4 C3）。

**不变量：** K23（退化区域标记 — L1 不得对标记退化区域产生 verbatim claim）。

完整 JSONC schema 与字段约定见 `knowledge_store_spec:§4.1`。格式 Dispatch、冻结输入与 Extractor 契约见 `structured_intake_spec:§3.2–3.3`；结构候选必须经 L1 接受，插件不直接写库。

---

### Layer 1: Faithfulness Extraction（必需层）

**门控行为：** 最低 Gate=0.3（仅做忠实性验证）。Gate < 0.3 的路径不允许存在（K26）。

**职责：** 从源文档忠实抽取 claim，绑定原文锚点（`anchor` + `origin`），执行 Claim Dedup Hash 去重与 Hedge 交叉校验。六类 Multi-View 并行抽取，FFN Agent 查找历史 turn 中同一实体/同一 span 的已有 claim 以避免重复写入。

**不变量：** K1（锚点保真）、K5（数字守恒）、K21（物化冻结）、K22（同源一致不计入佐证）、K19（宽度守恒）、K20（允许丢失集）、K25（语用否决权）、K30（Hedge 交叉校验）、K34（Hedge 传播）、K35（Claim Dedup Hash）、K38（相对时间消歧）。

完整 JSONC schema 与字段约定见 `knowledge_store_spec:§4.1`。多态锚点与谱系内去重见 `structured_intake_spec:§3.5` / `structured_intake_spec:§6.2`，原 anchor 不改，新快照的相同事实追加 SourceBinding。

---

### Layer 2: Normalization & Alignment

**门控行为：** Gate=0.0 直通；Gate=0.3 仅实体匹配；Gate=1.0 全量。

**职责：** 将 claim 中的概念归一化（canonical name + aliases + hierarchy），建立 claim→concept 对齐边。L0 标记 `structure_confidence < 0.7` 的 claim，对齐结果必须继承低置信度。

**不变量：** 对齐 confidence 不得高于源 claim 置信度；上游低置信度必须向下游传播。

完整 JSONC schema 与字段约定见 `knowledge_store_spec:§4.1`。

---

### Layer 3: Relational Structure + 显式传递推理

**门控行为：** Gate=0.0 直通；Gate ≥ 0.5 构建关系图。

**职责：** 构建 claim 间显式关系（prerequisite / sequence / consequence / argument_for / argument_against），执行传递推理并编译论证图。

**传递推理规则集：**

| 规则 | 形式 | 前提约束 |
|---|---|---|
| 传递闭包 | A→B, B→C ⇒ A→C | 三跳以内 |
| 逆否推理 | A→B ⇒ ¬B→¬A | 仅限确定性关系 |
| 时序传递 | A before B, B before C ⇒ A before C | 时间锚点可验证 |
| 层级传递 | A is_part_of B, B is_part_of C ⇒ A is_part_of C | L2 归一化确认 |

**明确不支持：** 否定传递（A≠B, B≠C ⇏ A≠C）、概率传递（衰减不可控）、跨域类比。

**传递推理约束：**

- **K31 推理标记：** 所有推理产物 `content_type=inferred`，不得为 `verbatim`。推理产物没有原文锚点，但有 `premises` 指向前提。
- **K32 跳数衰减：** 推理链每增一跳，confidence × 0.85。三跳以上 confidence 不得超 0.5，自动标 `long_chain_warning`。
- **K33 跨 Turn 推理审计：** 前提来自不同 Turn 时标 `cross_turn=true`，检查 supersession 边。被取代 Turn 的 claim 作为前提 → 标 `premise_superseded`，进 review_queue。

**L3 不变量：** K31（推理标记）、K32（跳数衰减）、K33（跨 Turn 推理审计）、K55（推理步独立成节点）、K60（论证图派生边界）。

完整 JSONC schema、argument_graph 结构、论证图编译规则（§7.6）与 Agent 传递闭包查询伪代码见 `knowledge_store_spec:§4.1`。

---

### Layer 4: Normative（条件激活）

**门控行为：** 由 Section 2.4 道义标记词密度动态决定。

**职责：** 抽取道义算子（obligation / prohibition / permission）与强度（must / should / may），解析条件性义务的激活条件；条件无法定位时标 `conditional_unresolved`（K13）。

**不变量：** K13（条件性义务必须指向条件定义位置 `condition_ref`，否则标 `conditional_unresolved`）。

完整 JSONC schema 与字段约定见 `knowledge_store_spec:§4.1`。

---

### Layer 5: Cross-document Consistency

**门控行为：** Gate=0.0 跳过；Gate ≥ 0.5 执行三层冲突检测。

**职责：** 跨文档/跨 Turn 一致性检查，通过规则过滤 → 轻量语义 → 深度裁决三层策略检测冲突，登记 contradiction / supersession / extension 边。

**冲突类型处理规则：**

| 类型 | 自动处理 | 条件 |
|---|---|---|
| Supersession | 可以 | 新文档明确写了"取代/废弃"，或高权威源否定低权威源 |
| Contradiction | 不可以 | 必须进人工队列，标 `conflict_unresolved` |
| Extension | 可以 | 纯增量，无冲突 |

**权威分级（source_authority）：** `regulation` > `internal_policy` > `runbook` > `personal`。低权威不能自动取代高权威（K12），只能标 `challenge`。

**论证图联动（v3.5，§7.6）：** L5 的 `contradiction` 边与低权威 `challenge` 生成 `rebuttal` 节点，并以 `attacks` 边指向被反驳的 claim 或推理步；`resolution_status = pending_review` 的未解反驳保持"未解"态，由 `assess()` 计入档位（攻击档位 ≥ 支持档位 → `conflicted`，否则降一档，K58）。Supersession 不删除历史；在论证聚合时，推理步的 AND 必需前提如被取代、撤回或过期，**整条 AND 支持路径失效**（产生 `premise_superseded_removed` / `premise_withdrawn` / `premise_expired` 缺口，K58/K33），不得缩成剩余前提继续支持；目标的其他完整、有效的独立 OR 路径不受影响，新前提替换必须形成新推理步/新 Turn。

**L5 不变量：** K8（冲突入队）、K10（Supersession 显式化）、K12（权威分级）、K39（真值隔离 — NORM 不进 entailment 检测）、K40（冲突不自动选边 — resolver 禁止 model）、K41（冲突显式登记 — 互斥值必须建 CONFLICT）、K42（状态转移合法性与终态不可回退 — 合法转移表与治理记录投影）、K44（失效闭包完整性 — 传递闭包含 2 跳以上）、K58（论证聚合与反驳语义）。

完整 JSONC schema、三层冲突检测策略、Conflict Edge 绑定规则与 claimset_hash 绑定见 `knowledge_store_spec:§4.1`。格式依赖影响分析是 L5 的确定性子步骤（旧称 L4.5，不新增层）；按 structure/behavior/value 类型选择直接影响，再接 K44 论证闭包。跨格式实体重合仅生成候选，确认同谓词/时间/条件/单位及互斥内容后才登记冲突（`structured_intake_spec:§6.1–6.2`）。

---

### Layer 6: Governance & Audit

**门控行为：** Gate=0.0 跳过；Gate ≥ 0.5 执行裁决 + 时效校验。

**职责：** 治理裁决（Sandbox Dry-Run 全通过才提交）、审核队列管理与超时升级，生成 `release_manifest`（含 `capability_bitmap`）。超过 N 天未处理的 `pending_review` 自动升级为 `high_priority`，并在 current_view 中标记"此区域有未解决反馈"（K37）。

**L6 不变量：** K36（Sandbox Dry-Run — LayerNorm 全部通过才提交）、K37（反馈超时 — 未处理自动升级）、K42（状态转移合法性与终态不可回退 — 合法转移表白名单与治理记录投影校验）。

完整 JSONC schema 与字段约定见 `knowledge_store_spec:§4.1`。

---

## 5. Knowledge Store：Append-Only 多版本存储

### 5.1 核心数据结构

```
KnowledgeStore
├── claims/           # 不可变 claim 记录
│   └── {claim_id}.json
├── edges/            # 冲突/关系边
│   └── {edge_id}.json
├── concepts/         # 归一化概念
│   └── {concept_id}.json
├── norms/            # 规范条目
│   └── {norm_id}.json
├── inferred/         # 推理产物
│   └── {inference_id}.json
├── arguments/        # 论证图节点/边（派生，按 Turn 追加）
│   └── {graph_id}.json
├── documents/        # 文档元数据
│   └── {doc_id}.json
├── turns/            # Turn 元数据
│   └── {turn_id}.json
├── governance/       # 追加治理记录（append-only，按 Turn 追加）
│   └── {governance_record_id}.json
├── world/            # 世界知识注册表（v3.10，只增不改，按 registry_version 追加版本与治理记录）
│   └── {entry_id}.json
├── world_usage_log/  # 世界知识使用审计（append-only，K73）
│   └── {usage_id}.json
└── current_view/     # 当前有效视图（计算得出）
    └── active_claims.json
```

### 5.2 版本语义

Knowledge Store 采用 MVCC 追加模式：每个新 Turn 生成新 claimset 并追加 claim 与 edge，历史 claim 永远不可变。取代关系以 supersession edge 表达，`current_view` 在排除被取代 claim 后原子切换。治理记录（`verified` / `disputed` / `withdrawn` / `superseded`）同样 append-only，查询时按 `view_version` 投影得到 `effective_status`。完整的 MVCC 语义、版本化 resolve 接口与治理记录投影规则见 `knowledge_store_spec:§3.3/§4.4/§4.6`。世界知识注册表另以 `registry_version` 独立追加投影，与 `view_version` 正交：修订世界条目不产生新 Turn、不改变 `current_view` 的 `view_version`，也不写回 `claim.status`（§7.9、K73、`world_knowledge_spec:§4.1`）。

### 5.3 视图计算与原子切换

视图计算的核心逻辑（`resolve_current_view` 伪代码）与原子切换机制见 `knowledge_store_spec:§4.4`。

### 5.4 Sandbox Dry-Run

编译产物先写临时目录、LayerNorm 全部通过后才原子提交的机制见 `knowledge_store_spec:§4.7`。

### 5.5 冻结基座与可重算派生

Knowledge Store 中的产物冻结策略不同，必须区分两级：

| 类别 | 层 | 典型产物 | 冻结语义 | 理由 |
|---|---|---|---|---|
| **冻结基座（源级物化）** | L0 + L1 | structure、anchor、verbatim claim、claimset_hash | 落盘即冻结，不可重算（K21）；Recompile 只能产生新 Turn | 唯一直接锚定原文、可逐字核对的证据截面；对应 Transformer 的 prefill（query 无关的 token 级表示） |
| **可重算派生（派生编译产物）** | L2–L6 | concepts / aliases、relation edges、norms、inferred_relations、argument_graph、conflict / supersession edges、release_manifest | 按 Turn 追加；可被新 Turn 重算或取代（追加新记录 + 新边，不改历史）；受门控与 `capability_bitmap` 约束 | 推断依赖全局上下文、门控路径与后续文档；把解释冻结成证据违反铁律 1 |

一句话概括：L0+L1 是「不可重算的源级物化」，L2–L6 是「可重算的派生编译产物」；高层知识照样落库，但不享受（也不该享受）基座的冻结待遇。

派生层不全量物化的理由（证据与解释分离、条件激活成本、可演化性）、重算路径与不落库的查询期临时态（`thought_trace`、`session_state`）详见 `knowledge_store_spec:§3.2`。

---

## 6. Turn 生命周期

### 6.1 新 Turn 进入流程

结构化输入以显式 IntakeManifest 定义原子边界；一次 git commit 可映射为一个 Turn，但不是唯一入口。strict 任一请求单元失败即不提交；partial_with_gaps 冻结成功/失败集合和依赖缺口，整体通过 Sandbox 后一次提交清单及产物，不把旧版本伪装新鲜（`structured_intake_spec:§6.3`）。

```
1. Input Reception  →  接收原始输入（文档/查询/更新），计算 input_hash
2. Routing (L0)     →  意图分类 + 复杂度评分，生成 gate_vector
3. Recompile Detection（仅 document_update）→  比对 input_digests，确定需重算的层
4. Unified Layer Execution（L0→L6 顺序执行）→  每层按 gate 值决定处理强度：
   gate=0.0 直通仅 LayerNorm；gate>0.0 走 Multi-View + FFN+Agent + LayerNorm；
   每层出口叠加到残差流（只增不改）；任一层 LayerNorm FAILED 标记但继续
5. Cross-document Reconciliation (L5)  →  三层冲突检测；Extension / Supersession
   自动处理；Contradiction 进 review_queue
6. Governance (L6)  →  冲突裁决 + 时效校验，生成 release_manifest
7. Commit（Sandbox → Atomic Publish）→  所有产物落盘（append-only），
   原子更新 current_view，通知下游
8. Feedback Registration  →  注册 feedback listener
```

步骤 4 各层的详细条件分支与状态记录字段见 `knowledge_store_spec:§4.3`。

### 6.2 Turn 元数据

Turn 元数据记录每个 Turn 的输入、路由决策、各层执行结果与能力位图。完整 JSONC schema 与字段语义见 `knowledge_store_spec:§4.3`。

> **思考模式的 Inner Turn：** 思考模式的内循环不产生正式 Turn。每轮临时 Turn 以 `turn_id = "turn_inner_*"`、`origin = "thinking"`、`ephemeral = true` 刻画，走 L0–L6 统一层栈与 LayerNorm 后**不执行 Step 7 Commit**、不更新 `current_view`，只记入查询期审计日志；查询结束即失效（K51）。

---

## 7. 查询运行时

### 7.1 查询路径

```
Query Input（+ session_state 指代消解，§7.7；只读临时上下文，不写库） → Intent Classification（复用 Router 信号）
    │
    ├── Simple Fact Query → Path A
    │   retrieve from current_view → verify anchor → answer
    │
    ├── Structural Query → Path D-like
    │   retrieve relations + claims + inferred_relations → assemble graph → answer
    │
    ├── Compliance Query → Path C-like
    │   retrieve norms + claims → check obligations → answer
    │
    ├── Conflict Query → Path E
    │   retrieve edges → show resolution history → answer
    │
    ├── Cross-document Query
    │   retrieve from multiple turns → report coverage
    │
    ├── Exploratory Reasoning → Path F（§7.4）
    │   gap_harvest → hypothesis generation → consistency check → exploration report
    │
    ├── Argument Assessment → 论证图档位判定（§7.6）
    │   assess(claim_id, view) → grade + gaps（读取已编译 argument_graph，规则化闭包，禁 LLM）
    │   上游变更时按失效闭包投影（§7.8）标出受影响节点，复用时重跑 assess
    │
    ├── Thinking Mode → Path G（§7.5）
    │   needs_thinking → round loop（C11 生成思考步 → L0 临时 inner turn → 统一层栈 → C12 校验 → 规则化终止判定）
    │   → thought_summary → C8 最终答案（仅基于 citations，K53）
    │
    └── Session Context → 会话级临时状态（§7.7）
        跨查询读 resolved_references / provisional_items（origin=session, ephemeral=true）
        → 仅用于指代消解与上下文延续；不进入 citations、不写入 Knowledge Store；会话结束销毁（K61/K62）
```

**渐进式检索（借鉴 memU progressive_retrieve）：** 先走规则匹配（L0 信号），不够再调 Agent 查询，最后才调 LLM 生成答案（§3.4 C8：可基于 `citations` 或 `world_citations` 断言，世界引用必须显式；不得引入库外事实）。

### 7.2 回答约束

- `capability_bitmap = false` → 回答"未编译该维度"，不得回答"没有相关规定"
- `conflict_unresolved` → 回答"存在未解决冲突"，附双方来源
- 跨文档查询 → 显式报告"本次回答基于 N 篇文档中的 M 篇已编译目标层"
- 每条回答附带 citations（claim_id + anchor）
- 推理产物引用时标 `inferred`，附 premises 链
- 查询返回空结果 → 必须标注 `absence_reason`（`not_compiled` / `not_in_source` / `asserted_absent`），禁止空响应（K43）
- `unresolved_time` 标记的 claim 不进 default 视图（K38）
- 道义类 claim 的引用必须标注其 norm 关联（K39）
- 冲突裁决结果必须标注 `resolved_by`，禁止 `model`（K40）
- 探索性推理产物（Path F）`content_type=hypothesis`，不进 default 视图，只在 exploratory_view 中可见（K45）
- 每条假设必须标注 `gap_ref`（所填补的空白标识）和 `constraint_summary`（约束来源的已编译知识摘要）（K46）
- 假设若通过一致性检查（L5），标注 `consistency_checked=true`；若检测到冲突，标注 `consistency_conflict` 并进 hypothesis_review（K47）
- LLM 生成的答案（§3.4 C8）可基于检索到的 `citations` 或经注册表校验的 `world_citations` 断言，不得引入库外事实；无 `citation` 且无 `world_citation` 的内容不得成句（K70）
- 回答结构以顶层 `world_citations` 数组与 `citations` 并列且分轨：世界知识条目不得出现在 `citations`，文档 claim 不得出现在 `world_citations`；每项形如 `{entry_id, world_ref, world_tier, source_domain, source_ref, as_of}`，由注册表读取并校验条目 pinned 版本存在、`status=active`、未过期、`review_record` 非空（K69/K70）
- 仅依赖世界知识的句子必须以归属世界知识的措辞显式说明（如"依据世界知识（W2 · public_standard · <source_ref>）"），不得说"根据文档/文档规定"或"众所周知"；同时依赖文档证据与外部前提的句子须在两处分别列出并受档位封顶约束；仅依赖 W3 通用知识的句子须以条件式/一般性陈述措辞（K70/K71）
- 世界知识不能用来填补"文档未编译"的维度（不得把 `not_compiled` 说成"根据世界知识可知该文档如何规定"），文档内容缺失仍按 K43 声明（§7.9）
- 思考模式的 `thought_trace` 是查询期临时轨迹（`origin=thinking`、`ephemeral=true`），不进 Knowledge Store、不进 default 视图，不得作为 citation 引用（K51）
- 思考步必须标注 `grounding`（`grounded` / `speculative`）：`grounded` 必须有有效的 `based_on` 引用；`speculative` 不得直接成句、不得进入最终答案的 citation（K53）
- 思考循环的终止由规则控制器判定，LLM 不得决定继续/终止；未收敛或预算耗尽时，返回当前最佳答案并附 `stop_reason` 与未解决空白（按 K43 声明或转 Path F），不得无限循环（K52）
- 思考步校验（§3.4 C12）与生成（C11）角色/底座隔离，校验者看不到生成推理链；`unsupported` / `conflict` / `off_track` 的步骤不得进入下一轮或最终答案证据（K54）
- 论证评估回答必须附 `grade` 与 `gaps`（K59）：`closed` 附 premises/evidence 并注明”当前图谱内论证闭合，不等于为真”；`supported` 列出弱环节；`assumed` 带条件陈述；`open` 声明缺少支持并列出缺口；`conflicted` 并列双方、不得自动选边（K40）；`retracted` 说明撤回/取代链
- 引用 `reasoning_step` / `inferred` 推理产物时必须附 premises 链与结论路径（K31/K55）；不得把推理步当作直接证据引用
- `capability_bitmap.L3=false`（论证图未编译）→ 返回 `not_compiled` 缺口并按 K43 声明”该维度未编译”，不得当作”无法推出”（K60）；`capability_bitmap.L5=false`（反驳/冲突维度未编译）→ 须在缺口清单中声明该维度未编译，不得据此判 `closed`
- 论证档位是查询期派生结果，不得写回或改写 `claim.status`（K56）；回答不得把 `closed` 说成”已证明为真”
- 会话级临时状态（`origin=session`、`ephemeral=true`）不是证据：不得作为 citation、不得写入 Knowledge Store 或任何发布视图；回答复用会话中先前的临时结论时，必须展开回原 claim citations 与档位 `gaps`，并说明其临时性（K61）
- 用户对话中的断言不构成知识：会话项进入知识库只有两条通道——作为显式归档文档经新文档 Turn（Path B）编译，或作为 Path F 假设经一致性检查与人工审核后产生新 Turn（`content_type=hypothesis_verified`）；不得把对话断言抽为 `verbatim` claim（K62）
- 失效闭包与受影响集合只是派生提示（`stale` / `affected_by_upstream_change`），不得写回 `claim.status`（K42）、`claim.confidence` 或论证档位（K56）；引用被取代/撤回前提影响的结论时必须重新 `assess()`，并说明 `premise_superseded_removed` / `evidence_expired` 等缺口（K58/K63/K64）
- 会话状态可提供指代消解与上下文延续，但不得降低门控下限（K26）或跳过能力位图检查；候选剪枝只接受可计算结构信号（`assess` 档位/缺口、能力位图、冲突计数），不得以模型自评置信度作为剪枝或降级依据（K48）

### 7.3 Wikilink 式上下文扩展（借鉴 ReMe）

检索到一条 claim 后，自动沿关系边（L3）和 supersedes 边（L5）展开有界邻居，提供上下文。

### 7.4 探索性推理（Exploratory Reasoning / Path F）

探索性推理是 KT 从”被动知识编译器”演化为”主动知识演化引擎”的关键机制。其核心洞察是：**KT 的负向声明（K3/K4/K43）精确地标识了”已知无知”的位置，这些位置本身就是创造性推理的最佳起点。** 纯粹的 LLM 开放性推理没有锚点，容易产出与已知事实矛盾的内容；KT 驱动的探索性推理以结构化空白为约束，假设生成即附带验证条件。

**四步流程：** ① Gap Harvest — 收割所有结构化空白（`capability_bitmap=false`、`absence_reason=not_in_source`、`conflict_unresolved`、`unresolved_time`、`long_chain_warning`、关系中介缺失）输出 `gap_manifest`。② Hypothesis Generation（C7）— 对每个 gap 生成带约束的假设（类型：bridge / resolve / extend / temporal），不得与周围 verified claim 矛盾，必标 `gap_ref` + `constraint_summary`（K46）。③ Consistency Check — 假设回流统一层栈（Path F 门控）验证，结果分 `consistency_checked` / `consistency_conflict` / `consistency_partial`（K47）。④ Exploration Report — 汇总产物、影响分析与优先级排序。

完整四步流程细节、探索 JSONC schema 与假设接受后知识更新流程见 `query_runtime_spec:§4.1`。

假设被接受后通过标准编译流程（Path B）作为新 Turn 进入 Knowledge Store，产出 `content_type=hypothesis_verified` 的 claim（K31 精神延伸）。

#### 7.4.4 认知闭环

```
编译知识 → 识别空白 → 生成假设 → 验证假设 → 接受/拒绝
    ↑                                              │
    └──── 更新知识 ← 填补空白 ←─────────────────────┘
```

每一次循环都让知识变得更完整，同时让”已知无知”变得更精确——填补旧空白往往暴露新的、更深层的空白。这和 ReMe 的”Auto Dream 蒸馏”方向相反：ReMe 在已有知识中做压缩，探索性推理在已有知识的边界上做扩张。

### 7.5 思考模式（Thinking Mode / Path G）

思考模式解决的是**单次前向推理不足以给出答案**的复杂查询：多跳依赖、条件分支、需要反复核对证据与规范的场景。与 Path F 向外扩张知识边界不同，思考模式是在**已有知识内部做查询期归纳、串联与自查**——把每一轮结构化思考步作为临时 inner turn 回流 L0 与统一层栈，经规则化终止条件收敛后，再由 C8 输出最终答案。

核心边界（与铁律 1 一致）：**思考是推理，不是证据。** 思考轨迹只在查询期存在（`origin=thinking`、`ephemeral=true`），绝不写入 Knowledge Store，绝不进入 default 视图，绝不能被引用为 citation（K51）。

#### 7.5.1 流程

```
Query Input → needs_thinking?（§2.1 规则信号：complexity_score / 多跳依赖 / conflict_unresolved / 覆盖不足 / long_chain_warning）
    ├── 否 → 走原有路径（Path A–F）
    └── 是 → 进入 Path G 内循环（每轮 Gate = [1.0, 0.3, 0.5, 0.8, 0.3, 0.6, 0.3]）

Round r（初始 r = 1）:
  1. C11 思考步生成
     输入: 原查询 + 前几轮有效 thought_steps + 候选 citations + 未解决空白
     输出: 结构化 thought_step（step_type / assertion / based_on / grounding / next_subquestion）→ thought_trace（origin=thinking，ephemeral=true）
  2. L0 分类为临时 inner turn（doc_type=thought_trace，turn_inner_*，不建立发布边界）
  3. 过统一层栈与 LayerNorm:
     L0 识别轨迹结构
     L1 轻量锚点回放（gate=0.3，K26 下限），确认 based_on 的 claim 锚点仍有效
     L2 概念对齐（gate=0.5），检查思考步中的实体/概念映射
     L3 关系与链式检查（gate=0.8），验证多跳串联是否成立
     L4 轻量规范校验（gate=0.3），确保推断不违反已知义务
     L5 一致性检查（gate=0.6），冲突步不得进入下一轮
     L6 记录审计轨迹（gate=0.3），不生成正式发布
  4. C12 思考步校验（校验 LLM：与 C11 不同角色、不同底座，看不到生成推理链）
     结论: supported / unsupported / conflict / off_track
     仅 supported 的步骤可进入下一轮与最终答案证据（K54）
  5. 规则化终止与剪枝判定（结构信号规则控制器，禁止 LLM 决定，K52/K66）:
     stop_reason ∈ { coverage_met, max_rounds, budget_exhausted, no_progress, unresolved_conflict }
     结构输入: assess() 的 grade/gaps/冲突计数（仅已编译论证图）、本轮 added_citations 与 coverage_delta、
              capability_bitmap、闭包 stale/affected 标记（§7.5.5）
     规则: 轮数上限（默认 3，硬上限 5）/ 预算耗尽 / 无进展（无新 citation 且 coverage_delta=0）/ 覆盖达标 / 冲突未解
     模型自评、置信度自报与 C12 的全局意见不进终止/剪枝控制面（仅审计参考）
     未命中终止 → r ← r + 1，回到 Step 1
  6. 终止后 → thought_summary（仅汇总 supported 步骤）
     → C8 生成最终答案（仅基于 citations，K53）
     → 未填补空白按 K43 声明 absence_reason，或转 Path F 生成假设（K45–K47）
```

#### 7.5.2 数据结构

`thought_trace` 的完整 JSONC schema（含 `signal_snapshot`、`gate_vector`、`rounds[].thought_steps[]`、`final_answer` 等字段）见 `query_runtime_spec:§4.10`。核心字段约束：`origin=thinking`、`ephemeral=true`（K51）；`grounding` 取值 `grounded|speculative`（K53）；`validation_result` 取值 `supported|unsupported|conflict|off_track`（K54）；`stop_reason` 仅允许 K52 枚举。

#### 7.5.3 Path G 与 Path F 的区别

| 维度 | Path F 探索性推理 | Path G 思考模式 |
|---|---|---|
| 目标 | 向外扩张知识边界，产出假设 | 向内组织已有知识，回答复杂查询 |
| 触发 | 用户请求 / 周期性空白收割 | `needs_thinking` 规则信号（§2.1） |
| 输入 | gap_manifest + 有界邻居 | 原查询 + 候选 citations + 前几轮有效思考步 |
| 输出 | hypothesis（待审假设队列） | thought_summary + 最终答案（仅 citations） |
| 生命周期 | 持久化进 hypothesis_queue，等待人工审核 | 查询期临时，`ephemeral=true`，查询结束即失效 |
| 落盘 | 进 hypothesis 存储与探索报告 | 只记审计日志，不进 Knowledge Store / default 视图 |
| 不变量 | K45–K47 | K51–K54 |
| 与知识库关系 | 可能经人工接受后回流为标准 Turn | 永不改写知识库；空白按 K43 声明或转 Path F |

#### 7.5.4 约束与不变量

- **K51 思考轨迹临时隔离：** `thought_trace` 的 `origin=thinking`、`ephemeral=true`；不得写入 Knowledge Store、不得进入 default 视图、不得作为 citation。
- **K52 思考循环必终止：** 轮数受 `max_rounds`（默认 3，硬上限 5）与预算约束；终止由规则控制器判定，LLM 不得决定继续/终止；无进展（无新 citation 且 `coverage_delta=0`）必须停止。
- **K53 思考步依据标注与答案接地：** 每步必须标 `grounding=grounded|speculative`；`grounded` 必须有有效 `based_on`；最终答案的断言必须都能落到 grounded citations，不得无 citation 成句。
- **K54 生成与校验角色隔离：** C11 生成者与 C12 校验者不同角色、不同底座，校验者看不到生成推理链；`unsupported` / `conflict` / `off_track` 的步骤不得进入下一轮，也不得进入最终答案证据。

#### 7.5.5 规则控制器与结构信号（v3.7 新增）

Path G 已有 C11/C12 角色隔离（K54）与规则化终止（K52）。本节把 §7.6 `assess()` 的结构化输出正式接入规则控制器，用于**分支剪枝与终止**：剪枝优先使用结构信号，模型自评只能作为参考，不能作为剪枝依据；同时**不改变 `assess()` 只面向已编译论证图的边界**。

**结构输入**（7 项，全部可确定性读取）与**确定性控制规则**（8 条，含未解冲突优先、无支持且无进展即剪枝、条件档位条件化继续、支持充分即收敛等）及 `controller_step` 伪代码完整定义见 `query_runtime_spec:§4.3–4.4`。核心原则：**停机、档位与回答资格分离（v3.9 收紧）** — 控制器只做调度判断（停止/继续/剪枝），不写回 `claim.status` 或论证档位（K56）；论证档位只由 `assess()` 产生；回答资格由证据链与缺口约束共同决定。`stop_reason` 沿用 K52 已有枚举，不新增 `undecidable_robust` / `undecidable_economic` 等理由。

**模型自评的边界：**
- C11 输出中的 `confidence` / `importance` / `self_score` / 分支排序建议只能写入审计字段（`audit_only=true`），不得作为控制器输入、剪枝依据或门控/深度依据（§2.6、K65）。
- C12 的 `supported / unsupported / conflict / off_track` 是**单步准入**判定（K54），不是"该分支值不值得继续"的全局投票；全局终止与剪枝仍由确定性控制器决定。
- 自然语言"这条不重要 / 不必再查"不是控制输入。

**`assess()` 边界不变：** 控制器只对已编译论证图调用 `assess()`，不得要求 `assess()` 评估 `thought_trace`（K51）、`session_state`（K61）或 Path F 假设（K45）——它们不是论证节点（K60）。控制器输出（stop / prune / route）只写入 `thought_trace` 控制日志与审计，不写回 `claim.status`、`claim.confidence` 或论证档位（K56）。

- **K66 结构信号剪枝：** 思考循环的继续 / 终止 / 剪枝只由确定性结构信号（`assess()` 的 grade / gaps / 冲突计数——仅对已编译论证图；`coverage` / `coverage_delta` / `added_citations`；`capability_bitmap`；闭包 `stale` 标记）与 K52 硬规则决定；模型自评 / 置信度自报 / 自然语言重要性判断只能审计参考，不得作为剪枝或终止依据；`assess()` 仍只面向已编译论证图，L3 未编译或目标不在图中时控制器只能记 `unassessed / not_compiled`，不得伪造 `open` 档位；控制器不写回 `claim.status` 或档位（K56）。

### 7.6 论证图层（Argument Graph，v3.5 新增）

论证图层把"从一个结论推出另一个结论"显式化：**推理步**与**证据**是两类不同的节点；支持、反驳、前提、结论、依赖、取代、阻断是七类有类型的边；一个**只算不写**的确定性判定器 `assess()` 给出论证档位与缺口清单。

三条边界：

- **不是新的一层：** 不增加门控维度、不新增门控模板、不改变 L0–L6 层栈。论证图是 L1/L3/L5 产物的派生结构（按 Turn 追加，属 §5.5 的可重算派生）；`assess()` 是查询期的规则判定器（§7.1 论证评估分支）。
- **档位不写库：** `closed / supported / assumed / open / conflicted / retracted` 是查询期派生结果，不写回 `claim.status`（K56）。`claim.status` 仍由 K42 状态转移表管理（`asserted / verified / disputed / superseded / withdrawn`）——**治理状态**与**论证档位**是两组正交语义。
- **不新增 LLM 调用：** 论证图由 L3 确定性规则与已有关系/冲突边构建（§4 L3/L5）；`assess()` 是纯规则闭包。白名单仍为 C1–C12（§3.4.1），`argument_grade` / `argument_closure` 列入 §3.4.3 禁用清单（K48/K56）。

#### 7.6.1 四件套

| 组成 | 内容 | 位置 |
|---|---|---|
| 结构 | 七类节点（v3.10 新增 `external_premise`）+ 七类边 | Knowledge Store `arguments/`（派生，按 Turn 追加） |
| 判定语义 | 六档档位 + 三条聚合规则 | §7.6.3 |
| 判定过程 | `assess(claim_id, view)` 确定性闭包 | §7.6.4 |
| 可解释输出 | `AssessResult(availability, grade, gaps, trace)` | §7.2 回答约束、K59 |

#### 7.6.2 节点、边与编译

**七类节点（v3.10 新增 `external_premise`）：**

| 节点类型 | 含义 | 来源 | 关键字段 |
|---|---|---|---|
| `claim` | 待评估的论点/断言 | L1 claim | `claim_ref`、`anchor`、`status` |
| `reasoning_step` | 一条推理步骤（独立成节点） | L3 `inferred_relations`（K31–K33） | `inference_id`、`premises`、`rule`、`content_type=inferred` |
| `evidence` | 直接证据（原文锚定的 verbatim claim） | L1 `content_type=verbatim` 的 claim，锚点有效且 `status ∈ {verified, asserted}` | `claim_ref`、`anchor`、`provenance=observed` |
| `assumption` | 显式假设（源文档中的假设性 claim） | L1 claim 且 V6 语用视图标记为假设（`pragmatic_label=hypothesis`，K25）；**不含 Path F 假设（K45）** | `claim_ref`、`condition_summary` |
| `rebuttal` | 反驳/挑战 | L3 `argument_against` 边、L5 `contradiction` / `challenge` 冲突边（`pending_review` 视为未消解） | `source_claim`、`target_claim`、`resolution_status` |
| `question` | 未解决问题/空白 | `review_queue`（K8）、K43 空白声明、`gap_manifest` | `question_ref`、`reason` |
| `external_premise` | 外部前提：推理步显式依赖一条经登记的 world 条目（v3.10 新增） | 推理步记录的显式 `world_ref` 绑定，且该条目 `status=active`、未过期、`review_record` 非空（`world_knowledge_spec:§4.4`，K71） | `world_ref`（`world:{entry_id}@{version}`）、`world_tier`、`source_domain`、`as_of`、`statement` |

**证据资格：** 仅 `provenance=observed` 且 `content_type=verbatim`、锚点有效、`status ∈ {verified, asserted}` 的 claim 可成为 `evidence` 节点；`computed`（附 `replay_log`）仍是派生结论，以 `reasoning_step` 参与支持；`inferred` 只能经 `reasoning_step` 间接参与（铁律 1、K55）；`hypothesized` 不得进入论证图（K45、K60、K68）。`external_premise` **永远不是 evidence**：不满足证据资格、不得作为 `supports` 边起点、不得进入 `citations`，只能经 `premise` 边成为推理步的外部前提（K71）。完整 provenance 语义见 §0.5，世界知识层语义见 §7.9。

**七类边：**

| 边类型 | 方向 | 语义 |
|---|---|---|
| `premise` | claim / evidence / **external_premise** → reasoning_step | 该节点是推理步的前提（`external_premise` 只能走此方向，K71） |
| `concludes` | reasoning_step → claim | 推理步推出目标 claim（结论） |
| `supports` | **evidence** → claim / reasoning_step | 直接证据支持；**禁止 claim→claim 直接 `supports`**（不得绕过推理步把推断当证据，K55） |
| `attacks` | rebuttal → claim / reasoning_step | 反驳指向被攻击的主张或推理步 |
| `depends_on` | claim / reasoning_step → claim / reasoning_step | 该节点依赖上游（`dependent → upstream` 方向；失效闭包 K44/K63 沿反向传播，§7.8） |
| `supersedes` | 新 claim → 旧 claim | 取代（与 L5 supersession 边同源） |
| `blocks` | question → claim / reasoning_step | 未解决问题阻断该主张的完全闭合（作为条件上限） |

**编译与边界：**

- 论证图在 L3 编译时与 `inferred_relations` 同步生成（§4 L3）：每条 `inferred_relations` 展开为一个 `reasoning_step` 节点 + `premise*` 边 + 一条 `concludes` 边；显式 `argument_for` 关系若来源为 `evidence` 节点则落为 `supports` 边，否则经 `reasoning_step` 节点中转（`premise` + `concludes`），禁止 claim→claim 直接 `supports`（K55）；显式 `argument_against` 关系落为 `rebuttal` 节点 + `attacks` 边；L5 的 `contradiction` / `challenge` 边落为 `rebuttal` 节点 + `attacks` 边，`supersession` 边落为 `supersedes` 边。
- 节点与边绑定 `turn_id` + `claimset_hash`，按 Turn 追加，不改历史（K21/K60）；后续 Turn 重算时追加新图，`assess()` 只看 `current_view` 中的最新有效图。
- 若 L3 门控 < 0.5（`capability_bitmap.L3=false`），论证图未编译：`assess()` 返回 `availability="not_compiled"`、`grade=None`、`gaps` 含 `not_compiled`（可用性字段，不是第七档，也不得伪装为 `open` 档位），不得据此断言"无法推出"（K43/K56/K60）。
- Path G 的 `thought_trace` 与 Path F 假设都不进论证图：前者是查询期临时轨迹（K51），后者是假设（K45）。Path G 可以把 `assess()` 输出 `trace` 中的 claim / 边引用作为 grounded 依据（`based_on`，K53）；反过来 `thought_trace` 不能成为论证节点（K60）。
- **`external_premise` 编译边界（v3.10）：** 推理步记录显式声明的 `world_ref` 绑定才可展开为 `external_premise` 节点 + `premise` 边；绑定到未登记、已过期、已撤回或已取代条目的不编译该节点（记 `world_*` 缺口，见 §7.6.5）。`external_premise` 不得成为 `supports` 边起点、不得进入 `citations`、不得由模型生成（只来自注册表读取，K69/K70/K71）。

#### 7.6.3 六档档位与聚合规则

| 档位 | 含义 | 判定条件（规则化） |
|---|---|---|
| `closed` | 在当前图谱内论证闭合 | 所有支撑前提已验证且证据锚点有效，无未消解反驳/阻断、无未验证假设、路径不含 `external_premise`（含则封顶 `supported` / `assumed`，K71） |
| `supported` | 有支持但未闭合 | 存在有效支持链，但至少一个前提/证据为 asserted 或低置信、未被反驳 |
| `assumed` | 条件性成立 | 支撑依赖未验证假设或被未解决问题阻断（作为上限封顶） |
| `open` | 无有效支持 | 无入站支持、前提为空，或仅有循环支持 |
| `conflicted` | 双方并立 | 未消解反驳的攻击档位 ≥ 支持档位（并列，不选边） |
| `retracted` | 已撤回 | 目标 claim `status ∈ {withdrawn, superseded}`（终态，不再聚合） |

**三条聚合规则：**

1. **OR 独立路径 / AND 必需前提：** 一条推理步的 AND 前提集合必须保持完整，**任何必需前提被撤回/取代/失效都会使该条 AND 支持路径整体失效**，产生 `premise_superseded_removed` / `premise_withdrawn` / `premise_expired` 等缺口；不得把"A 且 B 推出 C"缩成"A 推出 C"。若目标还有其他完整、有效的独立 OR 支持路径（包括不同推理步或直接 evidence 支持），仍可按该路径评估。新前提替换必须形成新推理步/新 Turn，不修改旧步骤（铁律 1、K21、K55）。
2. **上限封顶与攻击聚合：** 支撑依赖未验证 `assumption`（`assumption_unverified`）或被未解决问题 `blocks`（`question_unresolved`）→ 档位封顶为 `assumed`，但**只封顶被该条件实际影响的独立支持路径，不得因其他未被采用的路径含假设而一律封顶**；未消解 `rebuttal`（`rebuttal_unresolved`）全部统一聚合后与**未降级的基支持值**比较，不按遍历次数重复降级：若攻击可评估档位 ≥ 基支持档位则判 `conflicted`，否则在 `closed → supported → assumed → open` 上降一级。
3. **与失效闭包同源：** 上述前提失效与 K44 失效闭包沿 `premise → concludes` 传播出的受影响集合是同一事件的两种视图（§7.8、K63）；失效闭包只标受影响，不写回 `claim.status`、置信度或档位（K56、K64）。
4. **外部前提封顶（v3.10 新增）：** 一条支持路径只要含 `external_premise` 节点，**不得判 `closed`**；按该路径所依赖的最弱 `world_tier` 封顶——W1/W2 → `supported`，W3 → `assumed`，并记缺口 `world_unregistered` / `world_entry_expired` / `world_entry_retracted` / `world_entry_superseded` / `world_entry_unreviewed` / `external_premise_cap` 之一或多项（K71）。封顶只作用于实际依赖外部前提的独立支持路径，纯文档证据路径仍按原规则判定（与规则 2 的"只封顶实际影响路径"一致）；未登记的 `world_ref` 不编译为节点且其所在路径失效。世界—文档未消解冲突按未消解反驳并入规则 2（`world_conflict_unresolved`，K72）。

**闭包与档位投影 / 循环处理：** 先固定 `current_view` 与评估时点，先验证证据与前提，再分别计算支持与攻击，**最后一次性投影为六档**。采用**最小不动点（least fixed point）** 迭代：所有节点初始为 `open`，只有从非循环基（evidence / verified 前提）出发的路径才能提升档位，纯循环节点停留 `open` 并记 `circular_support`；同图 + 同视图 → 档位唯一（K57）。降级比较只在 `closed > supported > assumed > open` 上进行；`conflicted` 与 `retracted` 是旁路档位，不参与该序。

> **对源讨论的修正记录：** 源方案写"七节点七边"但只列了六类节点——本架构按**六类节点 + 七类边**落稿；源方案未给出 `conflicted` 的产生规则——本架构明确为"未消解反驳且攻击档位 ≥ 支持档位"；源方案未处理环——本架构用最小不动点防止循环论证充气。v3.10 新增世界知识层后增补第七类节点 `external_premise`（§7.9、K71），边仍为七类。

#### 7.6.4 判定过程：`assess(claim_id, view)`

对代码/表格支持证明的每个必需前提执行范围与上下文校验（`structured_intake_spec:§3.7`）：不足、不可比较或未知产生 evidence_scope 缺口并使对应路径不可用，不新增档位、不写状态。公式复算和类型转换继续经 reasoning_step 与完整 premises 参与，不能冒充 observed evidence；原有 AND/OR 聚合与世界前提封顶不变。直接引文同样不得超出 source scope。

`assess(claim_id, view) -> AssessResult` 是确定性闭包判定器。输入 `claim_id` + `current_view`（含已编译 `argument_graph`）与评估时点；输出 `AssessResult = (availability, grade, gaps, trace)`。禁止调用 LLM（K48/K56）、写回 `claim.status`（K56）、修改图谱（K60）。

**九步契约（先固定视图与时点，再一次性投影为六档；v3.10 新增第 ④ 步世界知识校验）：** ① 编译可用性（`L3=false` → `not_compiled`，`grade=None`）② 验证证据与前提（过期、锚点、verified 状态）③ 必需前提失效 → 整条 AND 路径失效 ④ 世界知识校验（`world_check`：解析 `external_premise` 的 `world_ref` 到 `registry_version`，未登记/过期/撤回/取代/未审核 → 该路径失效并记 `world_*` 缺口；有效 → 按最弱 `world_tier` 计算路径封顶 `supported`/`assumed`，记 `external_premise_cap`；K71）⑤ 支持闭包（最小不动点，纯环不自举）⑥ 基支持值聚合（OR 独立路径择一成立，应用第 ④ 步封顶）⑦ 攻击/阻断统一聚合（与未降级的基支持值比较；含 `world_conflict` 未消解冲突，K72）⑧ 未验证假设封顶其实际影响路径 ⑨ L5 未编译则档位封顶 `supported`；非 `closed` 必有非空 `gaps`（K59）。

完整伪代码与缺口枚举见 `argument_graph_spec:§4.5`；世界知识分支 `world_check()` 的伪代码见 `world_knowledge_spec:§4.5`。

**档位 → 回答措辞映射：**

| grade | 回答必须 | 不得 |
|---|---|---|
| `closed` | 直接陈述，附 premises / evidence citations；注明"在当前已编译图谱内论证闭合，不等于为真" | 说"已证明为真 / 绝对正确" |
| `supported` | 陈述支持结论，同时列出 `gaps` 中的弱环节（未验证证据 / 低置信前提） | 隐去弱环节 |
| `assumed` | 带条件陈述（"在假设 X / 问题 Y 未解决的前提下"） | 当作无条件结论 |
| `open` | 声明"当前图谱缺少支持"并列出 `gaps`（`missing_support` / `circular_support` 等） | 说"无法推出"或"不成立" |
| `conflicted` | 并列双方论证与来源，声明未解决冲突（K40） | 选边、给"更可信"判断 |
| `retracted` | 说明已撤回 / 被取代，附 supersession 链 | 继续作为现结论引用 |

#### 7.6.5 缺口清单、回流与边界

- **缺口清单（Gap List）：** 每次 `assess()` 返回 `gaps: [{type, target, reason}]`；非 `closed` 档位 gaps 必须非空（K59）。缺口同时是 Path F 的 `gap_ref` 候选来源（K46）与 `review_queue` 的登记输入（K8/K37）。世界知识相关缺口类型：`world_unregistered`、`world_entry_expired`、`world_entry_retracted`、`world_entry_superseded`、`world_entry_unreviewed`、`external_premise_cap`、`world_conflict_unresolved`（见 `world_knowledge_spec:§4.5`）。
- **保守下界：** 档位是"当前已编译图谱能给出的下界"，不是真值赋值；`closed` 只表示论证闭合（铁律 1、K56）。不得把档位写回 `claim.status` 或覆盖 K42 状态机（K56）。
- **反游戏化 / 审计：** 判定必须附 `trace`（所用节点/边、聚合路径、失效前提与受影响路径）；论证图与判定日志 append-only，纳入 patch / 审计链（K11/K60）。禁止 LLM 直接改档位或生成"无缺口"结果（K48/K56）。
- **与 Path G / Path F 的边界：** `thought_trace` 不进论证图（K51）；Path F 假设不进论证图（K45）；Path G 可把 `assess()` 输出 `trace` 中的 claim / 边引用作为 grounded 依据（`based_on`，K53）；`assess()` 可把 `open` 缺口推荐给 Path F 作为探索起点。
- **能力位图边界：** L3 未编译（`capability_bitmap.L3=false`）→ 论证图整体未编译，`assess()` 返回 `availability=not_compiled`、`grade=null`、`gaps` 含 `not_compiled`（这是可用性字段，不是第七档，也不是"open 的论点"）；L5 未编译（`capability_bitmap.L5=false`）→ 反驳/冲突维度未编译，gaps 须显式声明该维度 `not_compiled` 且档位封顶 `supported`，不得判 `closed`。两者均按 K43 回答"该维度未编译"，不得伪装成论证结论或断言"无法推出"（K60）。
- **与失效闭包的衔接：** 上游节点变更（被取代/撤回/过期/反驳状态变化）按 §7.8 的投影规则沿论证图边传播为派生受影响标记（K63/K64），`assess()` 在查询期读取 `current_view` 最新图谱重算，不依赖也不写回闭包标记；`premise_superseded_removed`、`evidence_expired` 等缺口与闭包受影响集合同源。

#### 7.6.6 约束与不变量

- **K55 推理步独立成节点：** 推理步必须是独立节点（`kind=reasoning_step`、`content_type=inferred`、非空 premises、无直接原文锚点）；`supports` 只能从 `evidence` 出发，禁止 claim→claim 直接 `supports` / 绕过推理步。
- **K56 档位只算不写：** 档位只存在于查询期 `assess()` 输出（`derived_only=true`），不得写回 `claim.status` 或历史；`argument_grade` / `argument_closure` 位置禁止调用 LLM。
- **K57 闭包最小不动点：** 判定使用最小不动点，循环不充气；同图同视图档位唯一；输出附 `trace`。
- **K58 聚合与反驳语义：** AND 必需前提不可缩小（任一失效使整条 AND 路径失效）；OR 独立路径可择一成立；未验证假设与未解决问题**只封顶其实际影响的独立路径**；未消解反驳统一聚合后与未降级的基支持值比较（不逐条重复降级）；失效闭包与前提失效同源（K63/K64）；`retracted` 终态；闭包与档位投影分开计算。
- **K59 缺口清单必填：** 非 `closed` 档位必须返回非空 `gaps`（含 `type` 与 `target`）；回答按档位措辞表；`conflicted` 不得自动选边。
- **K60 论证图派生边界：** 论证图按 Turn 追加、可重算（§5.5），历史 Turn 不可改（K21）；不得纳入 `thought_trace`（K51）与 Path F 假设（K45）；`capability_bitmap=false` → `not_compiled` 缺口。
- **K71 外部前提绑定与档位封顶（v3.10）：** `external_premise` 只来自推理步记录显式 `world_ref` 绑定到 active 且有效的注册表条目；不得成为 `evidence` 或 `supports` 起点，不得进入 `citations`；依赖外部前提的路径不得判 `closed`，W1/W2 封顶 `supported`、W3 封顶 `assumed`，只封顶实际受影响路径；失效外部前提使所在路径（含整条 AND 路径）失效并记 `world_*` 缺口（`world_knowledge_spec:§4.4–4.5`）。
- **K72 世界—文档冲突显式登记、不自动选边（v3.10）：** 冲突登记为 `world_conflict` 边进 `review_queue`；`resolved_by ≠ model`；未消解时 `assess()` 判 `conflicted` 或降级一级并记 `world_conflict_unresolved`；回答并列双方来源，不自动改写文档 claim 或世界条目。
- **K73 世界知识注册表只增不改、可追溯（v3.10）：** `world/` 只追加版本与治理记录，旧版本不可就地修改；每次修订 `registry_version` 递增并保留 `supersedes` 链；撤回为追加记录而非删除；LLM 只能提议不能写入；每次使用写入 `world_usage_log`（§7.9、`world_knowledge_spec:§4.1–4.2`）。

### 7.7 会话级临时状态（Session-Scoped Ephemeral State，v3.6 新增）

同一查询会话内的多次查询需要共享上下文（"它 / 上述结论"的指代、上一轮的临时摘要、尚未解决的问题、用户在本会话设定的范围），但这类对话产物不是知识、不能成为证据（铁律 1）。§7.7 引入 `session_state`：与 Path G `thought_trace` 同构的查询期临时态，区别在于寿命是整个会话而非单次查询，且只用于指代消解与上下文延续。

#### 7.7.1 定义与边界

- **归属：** 查询运行时（§7），不新增层、不改门控向量、不新增 LLM 调用白名单（仍为 C1–C12）。
- **标识：** `origin="session"`、`ephemeral=true`、`session_id`；`expires_at` 为滑动 TTL（默认 30 分钟，可配置，上限 24 小时）。
- **内容：** `resolved_references`（指代消解结果）、`provisional_items`（临时结论摘要，必须带 `derived_from` 源 claim citations 与 `view_version`）、`open_questions`（未解决缺口）、`user_session_constraints`（用户设定的范围/口径，仅本会话有效）、`unverified_assertions`（用户口头断言，会话级未验证主张，v3.7 新增，见 §7.7.7）。
- **不是：** 不是 claim、不是 evidence、不是论证节点（不进论证图，K60）、不进 Knowledge Store（§5.1）、不进 default 视图、不可被引用为 citation、不包含在任何 Turn / Release 中。
- **与 Path G 的区别：** `thought_trace` 寿命是单次查询，查询结束即销毁（K51）；`session_state` 跨同一会话的多次查询。`thought_trace` 不写入 `session_state`，只能以 grounded 结论 + citations 的形式沉淀为 `provisional_items`（保留 `based_on` 引用）。
- **与 Path F 的区别：** Path F 假设须经一致性检查与审核进入新 Turn（K45/K47）；`session_state` 不产生假设，只记录会话上下文，升格为知识走 §7.7.4 的两条通道。

#### 7.7.2 数据结构

`session_state` 的完整 JSONC schema（含 `resolved_references`、`provisional_items`、`open_questions`、`user_session_constraints`、`unverified_assertions`、`audit` 等字段及约束）见 `session_and_intake_spec:§4.1`。核心标识：`origin=session`、`ephemeral=true`、`session_id`；`expires_at` 为滑动 TTL（默认 30 分钟，上限 24 小时）。

#### 7.7.3 生命周期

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
  ├── 若要升格为知识：仅 §7.7.4 两条通道（收件箱入箱不是第三条通道）
  │
  会话结束 / TTL 过期 / 用户清除 → 整体销毁（不落盘、不可恢复、不进入任何 release）
```

#### 7.7.4 会话 → 知识：唯一两条通道

| 通道 | 触发 | 流程 | 产物 |
|---|---|---|---|
| 通道 A：显式归档文档 | 用户把会话内容整理为文档并显式提交，或上传 / 粘贴新材料 | 新材料 → `intake_inbox`（staging，非 evidence）→ 新文档 → 新 Turn（Path B，§6）→ L0–L6 正常编译与校验 | 正常 claim（含原文锚点） |
| 通道 B：Path F 假设审核 | 会话中的待验证结论形成假设 | Path F（§7.4）→ 一致性检查（K47）→ 人工审核 → 新 Turn | `content_type=hypothesis_verified` 的新 Turn 产物 |

**禁止：** 对话原话直接生成 `verbatim` claim；`session_state` 直接写入 Knowledge Store / `argument_graph` / citations；用会话上下文覆盖历史 claim 或改写状态。**入箱 ≠ 证据：** 新材料进入 `intake_inbox` 只表示"待编译"，在完成新文档 Turn 的 L0/L1 抽取与锚定之前不是 claim、不是 evidence，不得使旧节点失效，也不得直接生成 `rebuttal` / `attacks` 边（§7.7.7、K67）。

#### 7.7.5 剪枝规则（结构信号）

- 只允许结构信号剪枝：`assess()` 的 grade / gaps（§7.6）、`capability_bitmap`、冲突计数、闭包派生标记 `stale`。
- 禁止模型自评分作为剪枝或门控依据；`session_state` 不得降低门控下限（K26）或跳过能力位图检查。
- `unverified_assertions` 不是结构信号，不得参与剪枝、终止或门控判定（K66/K67）。
- `session_state` 可辅助指代消解与候选排序，但所有 citation 必须解析到源 claim；无源 citation 的临时结论不得进入回答断言句（与 K53 同理）。

#### 7.7.6 约束与不变量

- **K61 会话级临时状态隔离：** `origin=session`、`ephemeral=true`；不写入 Knowledge Store / default 视图 / citations / 论证图；会话结束或 TTL 过期即销毁；不得借其写回 `claim.status`、`claim.confidence` 或论证档位。
- **K62 会话 → 知识唯一通道：** 会话内容进入知识库只允许通道 A（归档为文档 → 新 Turn）或通道 B（Path F 假设 → 一致性检查 + 人工审核 → 新 Turn）；禁止对话原话生成 `verbatim` claim；口头断言只能记为会话级 `unverified_assertions`（`verified=false`、`can_invalidate=false`），不得使旧节点失效或直接生成 `rebuttal` / `attacks` 边；复用 `provisional_items` 的回答必须展开 `derived_from` 中的原始 claim citations。

#### 7.7.7 对话中新证据的入口（v3.7 新增）

用户在多轮对话中提供的新材料（粘贴文本、上传文件、给出链接对应的文档）不能直接成为证据，也不能绕过编译链路去改变已有知识的状态。§7.7.7 规定对话新材料的唯一入口：先进入证据收件箱 `intake_inbox`，再经新文档 Turn 的 L0/L1 抽取与锚定生成 claim。

**边界：** `intake_inbox` 位于 Knowledge Store 之外（staging 区），不属于任何 Release / Turn / default 视图；入箱记录不是 claim、不是 evidence、不是论证节点，不进论证图（K60）、不可被引用为 citation。

**数据结构与状态流转：** `intake_inbox` 的完整 JSONC schema（含 `intake_id`、`source_meta`、`status`、`linked_turn_id` 等字段）及四状态流转（`pending_compile → compiling → compiled | rejected`）见 `session_and_intake_spec:§4.5–4.6`。

- **只有 `compiled` 才发布知识：** L0/L1 产生 Sandbox 候选，必要层校验与原子提交完成后才回填 compiled；候选可在 Sandbox 内参与后续编译，但 pending_compile/compiling 的中间态不得影响发布视图、旧 claim 的有效状态或查询引用（K36/K67/K85，structured_intake_spec:§6.3）。
- **口头说法：** 若用户只是在对话中陈述（未提供可编译文档），只写入 `session_state.unverified_assertions`（`verified=false`、`can_invalidate=false`、`session_only=true`），不得写入 `intake_inbox` 的 `compiled` 状态，不得生成 claim，不得使旧节点失效，不得直接生成反驳证据边；只能作为 `open_questions` 或检索/核查方向的提示（hint），不能作为证据参与 `assess()`。
- **同轮混合输入按项分流（v3.9）：** 同一轮消息里既有文件又有口头说明时，**按项处理**：文件项进入 `intake_inbox` 并走新文档 Turn（Path B），口头部分留在 `session_state.unverified_assertions`；口头部分可关联对应 `intake_id` 作为核查/定位提示，但不能成为该文件的内容、claim 或证据，也不新增第三条入知通道。
- **升格路径：** 新材料要成为证据，必须走 §7.7.4 通道 A：以新文档形式进入新 Turn（Path B），由 L0/L1 抽取并锚定；口头说法没有自动升格路径，除非用户将其整理为文档提交（通道 A）或并入 Path F 假设审核（通道 B）。
- **与路径无关：** 该入口不改变任何 Path 的门控向量（K65），不新增 LLM 调用白名单（仍为 C1–C12）；收件箱的解析与编译复用 L0/L1 既有能力。

**不变量：**

- **K67 对话新材料入口隔离：** 对话中出现的新材料只能先进入 `intake_inbox`（`status=pending_compile`，非 evidence），经新文档 Turn 的 L0/L1 抽取与锚定后才能生成 claim；`pending_compile` / `compiling` 的条目不得使旧节点失效、不得触发 K44 闭包、不得生成 `rebuttal` / `attacks` / `supersedes` 边；纯口头说法只能记为会话级 `unverified_assertions`（`verified=false`、`can_invalidate=false`），不得作为证据参与 `assess()`，也不得自动升格为知识。

---

### 7.8 论证图与失效闭包的衔接（Invalidation Closure Projection，v3.6 新增）

K44 原定义只覆盖 `{supports, contradicts, supersedes, prerequisite, sequence, consequence}`，未纳入 v3.5 论证图边；上游 claim 被取代/撤回/过期或证据失效时，论证图中的推理步与结论不会被标出。同时 §7.6.3 的 `premise_superseded_removed` 与 K44 闭包需统一为同一事件。本节给出投影规则，使论证图边并入 K44 闭包，并修正原 K44 伪代码中 `dep.status == "stale"` 与 K42 状态枚举的冲突（`stale` 是派生标记，不是合法 `claim.status`）。

#### 7.8.1 投影原则与边映射

1. **只标不改：** 闭包只输出派生标记 `stale=true` / `affected_by_upstream_change=true`（附 `cause`），不写 `claim.status`（K42）、不写 `claim.confidence`、不写论证档位（K56）。
2. **边映射（canonical 边集不变，扩展投影方向）：**

| 论证图边 | 存储方向 | 变更源 | 闭包传播方向 | 触发事件 |
|---|---|---|---|---|
| `supports` | evidence → claim / reasoning_step | 证据失效/撤回/锚点失效 | evidence → 目标 | `evidence_expired` / `evidence_retracted` / `anchor_invalid` |
| `premise` | claim / evidence → reasoning_step | 前提被取代/撤回/过期 | 前提 → reasoning_step | `superseded` / `withdrawn` / `evidence_expired` |
| `concludes` | reasoning_step → claim | 推理步失效（如前提被移除导致推理步失效） | reasoning_step → 结论 claim | `reasoning_step_invalidated` |
| `depends_on` | dependent → upstream（§7.6.2） | 任一上游变更 | **反向** upstream → dependent（依赖者受影响） | 任意上游变更事件 |
| `attacks` | rebuttal / reasoning_step → claim | 反驳新增/撤回/已解决 | 反驳状态变化 → 目标 claim（受影响，须重跑 `assess`） | `rebuttal_added` / `rebuttal_resolved` / `rebuttal_withdrawn` |
| `blocks` | question → claim | 问题打开/关闭 | 问题状态变化 → 目标 claim（上界变化，须重跑 `assess`） | `question_opened` / `question_resolved` |
| `supersedes` | 新 → 旧 | 旧 claim 被取代即变更源 | 旧 claim 的被依赖者（沿其余边）受影响 | `superseded` |
| canonical 边 | 原 K44 方向 | 同原定义 | supports / contradicts / supersedes / prerequisite / sequence / consequence | 同原定义 |

#### 7.8.2 闭包算法

`invalidation_closure(changed, view)` 采用最小不动点迭代：从变更节点出发，沿 §7.8.1 投影表的边传播派生标记（`stale` / `affected_by_upstream_change` / `derived_only` / `cause`），绝不写回 `claim.status` / `claim.confidence` / 档位。visited 集合保证环终止且不多跳膨胀；闭包按 `claimset_hash` 重算，记录 append-only（K11/K21/K60）。完整伪代码见 `argument_graph_spec:§4.8`。

#### 7.8.3 与 `assess()` 的统一语义

- **`premise_superseded_removed`：** `assess()` 读取 `current_view` 时将该前提视为失效，其所在的 AND 支持路径**整体失效**并报该缺口（撤回/过期分别对应 `premise_withdrawn` / `premise_expired`），不得从 premises 移除后按剩余前提继续支持，目标的其他独立完整 OR 路径不受影响（§7.6.3 规则 1/3、K58）；K44 闭包从该前提沿 `premise → concludes` 得到的受影响集合是同一事件的两种视图。
- **`evidence_expired`：** 证据过期或锚点失效 → 闭包沿 `supports` 标受影响；`assess()` 报 `evidence_expired` 缺口。
- **反驳状态变化：** 新增/撤回/解决仅使目标 claim 被标 `affected_by_upstream_change`（提示重跑），不直接决定 `conflicted` 或降级；档位仍由 `assess()` 的确定性规则计算（K56/K58）。
- **问题开关：** `blocks` 问题打开/关闭 → 闭包标目标受影响（`assumed` 封顶需重算），不写档位。
- **审计要求：** 闭包传播必须覆盖 ≥2 跳依赖；任何依赖节点漏标判 K44/K63 失败。

#### 7.8.4 边界

- 不覆盖 `thought_trace`（K51）与 `session_state`（§7.7）：两者不在论证图中（K60/K61），可读取闭包结果作为派生信号（如复用 stale 项须重查），但不参与闭包传播、不被闭包标记。
- 不覆盖 Path F 假设（K45/K60）。
- 世界知识注册表修订/撤回不沿文档闭包传播：世界条目不是 claim，不进入 K44 闭包传播的方向，也不使文档 claim 标 `stale`（K72）；其影响仅在查询期 `assess()` 的 `world_check()` 中，把绑定该条目的 `external_premise` 所在路径判为失效或重新封顶（§7.6.3 规则 4、§7.9、K71）。世界—文档冲突只登记 `world_conflict` 进 `review_queue`。
- 闭包记录 append-only，纳入审计链；重算不篡改历史（K11/K21）。

#### 7.8.5 约束与不变量

- **K63 失效闭包覆盖论证图边：** K44 闭包边集 = canonical 边 ∪ 论证图投影（premise / concludes / depends_on 反向 / attacks / blocks / supersedes）；必须覆盖 ≥2 跳依赖，任一依赖节点漏标即失败。
- **K64 失效闭包与置信度派生只算不写：** 闭包输出仅为派生标记（`derived_only=true`），不得写 `claim.status`（K42）、`claim.confidence` 或论证档位（K56）；`premise_superseded_removed`、`evidence_expired` 与闭包受影响集合同源（同一事件两种视图）。

---

### 7.9 世界知识层（World Knowledge Layer，v3.10 新增）

查询与论证有时需要文档之外的公开、可核验的世界知识（单位换算、公开标准条文、确定性工具复算、常识性定义）。§7.9 引入**世界知识层（W 层）**：Knowledge Store 内的只读注册表 `world/{entry_id}.json`，存放经审核登记的世界知识条目。完整 schema、登记协议与伪代码见 `world_knowledge_spec`；本节给出主文档级定义与不变量。

#### 7.9.1 边界（三条硬边界）

- **不是新的一层：** 不增加门控维度、不新增门控模板、不改变 L0–L6 层栈与 Path A–G；世界知识条目不是 `claim`、不进入 `claims/`、不进入 `claimset_hash` 的源文档抽取语义、不新增加 LLM 调用白名单（仍为 C1–C12）。
- **不授予证据资格：** 世界知识条目永远不能成为 `evidence` 节点、不得作为 `supports` 边起点、不得进入 `citations`（`citations` 只承载有原文锚点的 claim）；只能作为 `external_premise` 外部前提节点经 `premise` 边参与推理步（K71）。
- **不替代文档：** 文档 claim 与世界知识条目冲突时，不以世界知识自动改写、取代或标 `stale` 文档 claim，只登记 `world_conflict` 进 `review_queue`（K72）。
- **不隐式使用：** 任何使用世界知识的断言必须在回答中显式落入 `world_citations` 并以归属世界知识的措辞输出，不得说"根据文档"或"众所周知"，不得以模型参数记忆充当世界引用（K70）。

#### 7.9.2 信任分级与来源域

| `world_tier` | 定义 | 典型示例 | 档位封顶 |
|---|---|---|---|
| `W1` 确定性自明 | 可确定性工具当场复算，或公理化自明、可形式化验证 | 单位换算、算术、日历、公制前缀 | `supported` |
| `W2` 公共权威 | 有公开可溯源的权威标准 / 规范 / 官方发布，`source_ref` 可定位到条目级 | 公开标准编号与条款、RFC、度量衡定义 | `supported` |
| `W3` 一般世界知识 | 广泛接受但无单一权威出处、可能有时效性的常识 | 常识定义、行业惯例、通用事实 | `assumed` |

`source_domain` 五类：`deterministic_tool`（W1）、`public_standard`（W1 或 W2）、`authoritative_reference`（W2）、`common_knowledge`（W3）、`expert_curated`（W2 或 W3）。`source_domain` 与 `world_tier` 必须匹配；`source_ref` 按来源域必填、`review_record` 非空；`world_tier` 由登记规则或审核人核验确定，**不由 LLM 填写**（K69，完整字段表见 `world_knowledge_spec:§3.3`）。

#### 7.9.3 写入治理与只增不改

- **写入路径：** 仅三类主体可登记世界条目——人工审核（`human`）、确定性工具复算（`rule:deterministic_tool`，附可重放记录）、规则化导入（`rule:registry_import`）。**LLM 只能产出 `world_registry_proposal` 进入 `review_queue`**，不得直接写入 `world/`（K48/K50/K73）。
- **只增不改：** 修订为新增 `version` 递增的条目并 `supersedes` 旧版 `world_ref`；旧版本保留不改；撤回为追加记录而非删除；`valid_until` 过期不自动删除，但 `effective_status` 视为过期（K73）。
- **版本正交：** 注册表以 `registry_version` 独立追加投影，与 `view_version` 正交；修订世界条目不产生新 Turn、不改变 `current_view` 的 `view_version`，不写回 `claim.status`（§5.2、K56/K73）。
- **引用固定：** `world_ref = world:{entry_id}@{version}`，引用固定到版本，不随注册表后续修订漂移；使用旧版本的 `external_premise` 须由新 Turn / 新推理步显式改绑新版（K71）。

#### 7.9.4 查询期使用：`world_citations` 分轨

- C8 可基于 `citations` 或 `world_citations` 断言（§3.4.1、§7.2），**世界引用必须显式**；无 `citation` 且无 `world_citation` 的内容不得成句（K70）。
- 回答结构以顶层 `world_citations` 数组与 `citations` 并列且分轨：世界条目不得出现在 `citations`，文档 claim 不得出现在 `world_citations`；每项 `{entry_id, world_ref, world_tier, source_domain, source_ref, as_of}` 由注册表读取并校验 pinned 版本存在、`status=active`、未过期、`review_record` 非空（K69/K70）。
- 世界知识不得填补"文档未编译"的维度（不得把 `not_compiled` 说成"根据世界知识可知该文档如何规定"），文档内容缺失仍按 K43 声明；`world_citations` 不得由模型自评生成或改写元数据（§3.4.2、K68/K70）。
- 每次在回答或论证图 `trace` 中使用世界条目，都追加一条 `world_usage_log`（`entry_id`、`version`、`turn_id` / `query_turn_id`、用途、结果），append-only（K73，`world_knowledge_spec:§4.7`）。

#### 7.9.5 论证图集成：`external_premise` 与档位封顶

- 推理步记录显式声明的 `world_ref` 绑定可展开为 `external_premise` 节点 + `premise` 边（第七类节点，§7.6.2）；未登记、已过期、已撤回或已取代的条目不得编译为该节点（K71）。
- 路径含 `external_premise` → **不得判 `closed`**；按最弱 `world_tier` 封顶：W1/W2 → `supported`，W3 → `assumed`；只封顶实际依赖该外部前提的独立支持路径（与 K58 一致，§7.6.3 规则 4）。
- `assess()` 在第 ③ 步之后调用 `world_check()`（§7.6.4 九步契约）：解析 `world_ref` 到 `registry_version`，失效 → 该路径（含整条 AND 路径）失效并记 `world_unregistered` / `world_entry_expired` / `world_entry_retracted` / `world_entry_superseded` / `world_entry_unreviewed` 缺口；有效 → 计算封顶并记 `external_premise_cap`（K71，伪代码见 `world_knowledge_spec:§4.5`）。
- **世界—文档冲突：** 冲突登记为 `world_conflict` 边进 `review_queue`；`resolved_by ≠ model`（扩展 K40）；未消解时按未消解反驳聚合（`conflicted` 或降级一级）并记 `world_conflict_unresolved`；回答并列双方来源，不自动选边（K72）。
- 世界条目修订/撤回不沿 K44 文档闭包传播，也不使文档 claim 标 `stale`；影响仅在查询期 `assess()` 的 `world_check()` 中体现（§7.8.4）。

#### 7.9.6 约束与不变量

- **K69 世界知识来源域分层与显式登记：** 每条世界知识必须属于已登记的 `source_domain` 与 `world_tier`（W1/W2/W3）且二者匹配；`source_ref` 按来源域必填、`review_record` 非空；条目只存在于 `world/` 注册表，不是 claim、不进 `claims/`、不进 `citations`。
- **K70 世界引用必须显式且与文档引用分轨：** `world_citations` 与 `citations` 是并列而不互通的数组；任何使用世界知识的断言必须携带 `world_citations` 并在措辞中显式归属；仅依赖世界知识的断言不得说"根据文档"；无 citation 且无 world_citation 的内容不得成句。
- **K71 外部前提绑定与档位封顶：** 见 §7.6.6；`external_premise` 只来自显式 `world_ref` 绑定到 active 且有效的注册表条目，不得成为 `evidence` 或 `supports` 起点；依赖外部前提的路径不得判 `closed`，W1/W2 封顶 `supported`、W3 封顶 `assumed`，只封顶实际受影响路径；失效外部前提使所在路径失效并记 `world_*` 缺口。
- **K72 世界—文档冲突显式登记、不自动选边：** 见 §7.6.6；冲突登记为 `world_conflict` 边进 `review_queue`，`resolved_by ≠ model`，未消解判 `conflicted` 或降级一级并记 `world_conflict_unresolved`，不自动改写文档 claim 或世界条目。
- **K73 世界知识注册表只增不改、可追溯：** 注册表只追加版本与治理记录，旧版本不可就地修改；每次修订 `registry_version` 递增并保留 `supersedes` 链；撤回为追加记录而非删除；LLM 只能提议不能写入（登记与修订仅经人工 / 确定性工具 / 规则化导入）；每次使用写入 `world_usage_log`。

---

## 8. 反馈回路

### 8.1 下游反馈

```
查询产生回答
    │
    ├── 用户标记"回答错误" → correction_request
    │   └── 回溯到 claim 层 → 定位错误 claim → 进 review_queue
    │
    ├── 自动校验发现矛盾 → self_review_signal
    │   └── 回溯到 edge 层 → 标记 conflict_unresolved
    │
    └── 定期审计 → audit_signal
        └── 抽样校验 K1/K5/K22 → 报告忠实性指标
```

### 8.2 反馈传播

```
correction_request
    ├── 抽取错误 → 反馈到 L1 抽取模型配置
    ├── 对齐错误 → 反馈到 L2 归一化规则
    ├── 冲突裁决错误 → 反馈到 L5/L6 裁决策略
    └── 所有反馈记录在 feedback_log/ 中，可审计
```

### 8.3 反馈超时机制

超过 N 天未处理的 correction 自动升级为 `high_priority`，并在 current_view 中标记"此区域有未解决反馈"。

---

## 9. 校准框架

### 9.1 核心定位：高质量 LLM 是探针，不是 Oracle

用高质量 LLM 的输出当"标准答案"来校准 KT，等于用一个没有证据链的系统去校准一个核心价值就是证据链的系统——方向反了。正确定位：**高质量 LLM 产出"假设"，两个假设的分歧是质量信号，不是正确性依据。**

### 9.2 分层校准策略（§3.4 C9：校准探针）

| 层类别 | 示例 | 校准方法 |
|---|---|---|
| **A: 可直接校准** | L0 Router 意图、复杂度评分、门控路径选择 | LLM 输出 + 人工标注 → 直接调参数 |
| **B: 分歧探测** | L5 冲突分类、L2 Alias 合理性、L3 关系类型 | LLM 与 KT 对比 → 分歧进审核队列 |
| **C: 不可校准** | L1 Claim 抽取、L1 锚点保真、L4 道义强度 | 规则校验（K1/K5）+ 人工抽样，不用 LLM oracle |

### 9.3 对抗性输入生成

通过五个维度（意图清晰度、结构复杂度、冲突类型、忠实性压力、门控边界）构造对抗性输入，压力测试 Router 与门控的切换正确性。完整构造方式与测试目标见 `evaluation_spec:§4.2`。

### 9.4 校准快照

每次校准的输入、KT 产物、LLM 产物、人工审核结果均存为校准快照，落盘即冻结，可跨 LLM 版本对比。完整版本化协议见 `evaluation_spec:§4.3`。

### 9.5 门控校准流程

以 200 条混合输入 + 人工标注驱动，通过 Router-vs-LLM-vs-人工的三方对比定位错误类型并迭代阈值至 ≥95% 准确率。完整流程与判定规则见 `evaluation_spec:§4.4`。

### 9.6 黄金查询集

统一摄入的锚点、RowClaim、scope/provenance、重放、格式依赖闭包、原子可见性及代码专项评测见 `structured_intake_spec:§7` / `code_intake_spec:§7`，沿用 A/B/C 分层与人工 gold。按源谱系/模板族隔离校准测试，历史回放禁读未来版本；参考目标不等于已测结果或生产门控阈值。

100 条标准问题 + 期望答案，每次编译后自动回归测试（借鉴 KnowLoom Eval）。完整集构成与维护规则见 `evaluation_spec:§4.5`。

### 9.7 校准指标

| 指标 |
|---|
| 锚点保真率 |
| 数字守恒率 |
| 门控准确率 |
| 跨范式分歧率 |
| Agent 查询命中率 |
| 冲突检测召回率 |
| Hedge 冲突率 |
| 推理链平均长度 |
| 基线幻觉率 |
| 空白收割覆盖率 |
| 假设通过率 / 接受率 / 填补率 / 冲突率 |
| cost-per-correct（v3.9 口径） |
| overthinking ratio（v3.9 口径） |
| ECE@path（v3.9 口径） |
| 调度信号成本 |

完整指标口径、测量方式与适用条件见 `evaluation_spec:§4.6–§4.10`。

---

## 10. 不变量清单（K1–K94）

格式：判定逻辑（伪代码） / 反例变异 / 期望报错。编号间隙（K6/K7/K9/K14–K18）为保留位，待后续扩展使用。

### 锚点与忠实性

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K1** 锚点保真 | `for c in observed_verbatim_claims: assert resolve(c.anchor, fixed_doc_hash).valid; assert exact_source_payload(c.anchor) == c.source_payload; if text_anchor: assert quote == source_span` | 文本 span 偏移；表格坐标漂移或未绑定源版本 | `K1 锚点漂移: 源载荷与版本固定 anchor 不一致` |
| **K5** 数字守恒 | `for c in observed_verbatim_claims: assert source_numbers_preserved(c.source_payload, c.content); assert unit_and_format_context_preserved; derived_conversions require premises and replay` | 72小时变成48小时；万元静默变元；显示舍入替代底值 | `K5 数字/单位不守恒: 原载荷或必要上下文被改变` |
| **K23** 解析不确定性下传 | `for r in L0.uncertainty_regions: for c in L1_output: if source_selectors_overlap(c.anchor, r): assert c.content_type != verbatim` | 文本/OCR/表格退化区域仍产生 verbatim；歧义列映射被当作确定事实 | `K23 退化区域产出 verbatim: claim 源定位处于不确定区域` |

### 多视图与分歧

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K19** 宽度守恒 | `for layer in [L1..L6]: assert len(layer.candidates) >= len(layer.accepted) + len(layer.rejected); assert all(rejected in audit_trail)` | L1 裁决时静默丢弃 2 个低 confidence 候选，不写审计轨迹 | `K19 候选丢失: L1 出口候选数 < 接受 + 拒绝之和` |
| **K20** 允许丢失集 | `for (v_i, v_j) in view_pairs: assert declared_losses(v_i, v_j) ⊆ ALLOWED_LOSS_MAP[v_i.type][v_j.type]; unexpected_divergence = divergences - declared_losses` | V3（规则）丢失 modality 是设计性丢失（OK）；V3 出现 V1 没有的 SPO 是非预期分歧，但被忽略 | `K20 非预期分歧未入队: V3 产出 SPO (X, has, Y) 不在 V1 产物中` |
| **K22** 同源一致不计入佐证 | `corroboration_score = count(distinct base_model AND distinct prompt_template); assert same_source_agreements not in corroboration_score` | V1 + V2 使用同一底座 LLM，一致时 confidence 上调 | `K22 同源一致被误计: V1 和 V2 共享底座，一致不计入佐证` |
| **K24** 跨范式优先 | `if cross_paradigm_agreement(LLM, non_LLM): confidence_boost = HIGH; if same_paradigm_agreement(LLM, LLM): confidence_boost = NONE` | V1(LLM) + V4(统计) 一致 → 和 V1+V2(LLM+LLM) 一致给相同的 boost | `K24 跨范式佐证未优先: V1+V4 一致应高于 V1+V2 一致` |
| **K25** 语用否决权 | `if V6.pragmatic_label in {hypothesis, negation}: assert V1.modality != "assertion" OR V1.flags contains "pragmatic_challenge"` | V6 标记为"假设"，V1 抽取为无条件断言 | `K25 语用否决被忽略: V6 标记 hypothesis 但 V1 抽为 assertion` |

### 版本与不可变性

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K21** Prefill 只读不可重算 | `for turn in historical_turns: assert turn.claimset_hash == original_hash(turn); assert no silent_recomputation(turn)` | 文档更新后，旧 Turn 的 claim 被静默重新抽取 | `K21 历史 Turn 被篡改: turn_002 claimset_hash 已变化` |
| **K8** 冲突入队 | `for pair in detected_conflicts: if not auto_resolvable(pair): assert pair in review_queue; assert pair.status == "conflict_unresolved"` | 检测到矛盾但直接丢弃，不进审核队列 | `K8 冲突未入队: (claim_042, claim_103) 矛盾但未进 review_queue` |

### 层间契约

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K2** 只增不改 | `for layer_output in residual_stream: assert no existing_claim was modified; only append or annotate` | L3 修改了 L1 抽取的 claim 的 content 字段 | `K2 残差流被改写: claim_042 的 content 在 L3 被修改` |
| **K3** 负向声明 | `if path.gate[layer] == 0.0: assert layer not in capability_bitmap OR capability_bitmap[layer] == false; assert excluded contains layer_id` | Path A 跳过 L2–L6 但 capability_bitmap 全标 true | `K3 负向声明缺失: L2 门控=0 但 capability_bitmap 标 true` |
| **K4** 能力位图 | `for doc in compiled_docs: assert doc.capability_bitmap != null; assert len(doc.capability_bitmap) == num_layers` | 文档编译后无 capability_bitmap | `K4 能力位图缺失: doc_legal_2024 无 capability_bitmap` |

### 门控与路径

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K26** L1 门控下限 | `for path in all_paths: assert path.gate_vector[L1] >= 0.3` | 定义一条新路径 L1=0.0 | `K26 L1 门控违规: path_X 的 L1 门控值 0.0 < 0.3` |
| **K27** 直通透明 | `if gate == 0.0: assert layer.productions == []; assert residual_stream unchanged after layer` | Gate=0 的层仍产出了 claim | `K27 直通层产出异常: L3 gate=0 但产出 3 条 relation` |

### 跨文档一致性

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K10** Supersession 显式化 | `for new_claim, old_claim in potential_supersessions: assert not auto_supersede(old_claim); only create supersession_edge with explicit evidence` | 新文档隐含相同主题，自动把旧 claim 标 superseded | `K10 隐式取代: claim_103 被自动 supersede 但无显式证据` |
| **K11** 追加引用链 | `for update in knowledge_store: assert update.type == "append"; assert no historical_claim was modified` | 更新历史 claim 的 content 字段而非创建新 claim + supersedes 边 | `K11 历史 claim 被修改: claim_turn002_017 的 content 字段被就地更新` |
| **K12** 权威分级 | `for edge in supersession_edges: if edge.from.authority < edge.to.authority: assert edge.resolution_status != "auto_resolved"` | 个人笔记（personal）自动取代国标（regulation）中的 claim | `K12 权威倒挂: personal 源自动取代 regulation 源` |
| **K13** 条件性义务 | `for norm in norms: if norm.scope == "conditional": assert norm.condition_ref != null; assert resolve(norm.condition_ref) != null` | 抽取"若发生数据泄露，应在72小时内通知"但 condition_ref 指向空 | `K13 条件未定位: norm_001 条件性义务但 condition_ref 为空` |

### Hedge 检测

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K30** Hedge 交叉校验 | `if V6.hedge_score >= 0.5: assert V1.modality != "assertion"; claim.confidence = min(0.5, extraction_conf - hedge_score * 0.3); claim.flags += "hedge_conflict"` | V6 hedge_score=0.7 但 V1 modality=assertion 且 confidence=0.92 | `K30 Hedge 未降权: claim_042 hedge_score=0.7 但 modality=assertion` |

### 显式传递推理

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K31** 推理标记 | `for r in inferred_relations: assert r.content_type == "inferred"; assert r.premises != []; assert r.anchor_note contains "推理产物"` | 推理产物 content_type 标为 verbatim | `K31 推理标记缺失: infer_005 content_type=verbatim 应为 inferred` |
| **K32** 跳数衰减 | `for chain in inference_chains: chain.confidence = base_conf * (0.85 ^ hop_count); if hop_count > 3: assert chain.confidence <= 0.5; chain.flags += "long_chain_warning"` | 4 跳推理链 confidence 仍为 0.8 | `K32 跳数未衰减: 4 跳推理链 confidence=0.8 超过上限 0.5` |
| **K33** 跨 Turn 推理审计 | `for r in inferred_relations: if r.premises from different turns: r.cross_turn = true; for p in r.premises: if p.superseded: r.flags += "premise_superseded"` | 前提 claim 已被后续 Turn supersede，推理产物未标记 | `K33 前提已失效: infer_005 的前提 claim_017_103 已被 superseded` |

### Agent 查询

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K28** Agent 只读 | `for agent_query in traces: assert agent_query.operation == "read"; assert no write/delete in agent_query` | Agent 查询过程中修改了 Knowledge Store 中的 claim | `K28 Agent 越权写入: agent_query_L3_005 执行了 write 操作` |
| **K29** Agent 可审计 | `for agent_query in executions: assert agent_query in trace_log; assert trace_log contains (query, result, adoption_decision)` | Agent 查询的结果未被记录 | `K29 Agent 查询未审计: L5 agent_query 无 trace 记录` |

### Claim 去重与 Sandbox（v3.1 补编号）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K34** Hedge 传播 | `if claim.hedge_annotations != []: assert claim.flags contains "hedge_conflict"; downstream references must carry hedge status` | hedge_conflict claim 被下游引用时未携带 hedge 标注 | `K34 Hedge 传播断裂: claim_042 有 hedge_conflict 但引用未标注` |
| **K35** Claim Dedup Hash | `for new_claim in L1_output: dedup_hash = sha256(content + anchor + modality); if dedup_hash in existing_hashes: skip_write(new_claim)` | 同一文档两次编译产生完全相同的 claim | `K35 重复 claim 跳过: dedup_hash=sha256:c4a8... 已存在` |
| **K36** Sandbox Dry-Run | `before commit: assert all(layer.status == "pass" for layer in compiled_layers); if any FAILED: discard sandbox, do not publish` | L1 LayerNorm 失败但 L2–L6 产物仍提交 | `K36 Sandbox 拒绝提交: L1 LayerNorm 失败，Turn 产物未落盘` |
| **K37** 反馈超时 | `for item in review_queue: if now() - item.created_at > TIMEOUT_DAYS: item.priority = "high"; current_view.flags += "unresolved_feedback_region"` | correction_request 超 30 天未处理，priority 仍为 normal | `K37 反馈超时未升级: review_001 已 35 天未处理` |

### 相对时间与真值隔离（v3.1 借鉴 M 系列）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K38** 相对时间消歧 | `if claim.content matches /目前\|今年\|最新\|当前\|近期/: assert claim.as_of == source_doc.issued_at; else: claim.flags += "unresolved_time"; if "unresolved_time" in flags: assert claim not in default_view` | 2019 文档"目前主流是 CUDA"抽取后 as_of=null，进 default 视图 | `K38 相对时间未解析: claim 含"目前"但 as_of 未绑定，禁止进 default 视图` |
| **K39** 真值隔离 | `for node in conflict_detection_input: assert node.type != "norm" OR node not in entailment_check; if claim.modality in {must,should,obligation}: assert has_corresponding_norm(claim)` | "必须在72小时内通知"建成 ASSERT 送进 L5 做真伪冲突检测 | `K39 范畴错误: 道义内容位于真值校验轨道` |
| **K40** 冲突不自动选边 | `for edge in resolved_conflicts: assert edge.resolved_by in {human, rule:authority, rule:recency, rule:non_negotiable}; assert edge.resolved_by != "model"` | L5 深度裁决直接输出"claim_A 正确"并写入 resolution | `K40 越权裁决: edge_001 的 resolved_by 为 model` |
| **K41** 冲突显式登记 | `group claims by (subject, predicate); if count(distinct mutually_exclusive_values) > 1: assert exists CONFLICT where members == group.claim_ids` | "阈值上限100" + "阈值上限200" 两篇文档同一主题无 CONFLICT | `K41 未登记冲突: (阈值上限, value) 互斥值 [100,200] 无 CONFLICT` |
| **K42** 状态转移合法性与终态不可回退 | `assert (current_status, target_status) in VALID_TRANSITIONS; if current_status in {superseded, withdrawn}: assert no outgoing status_change; eff = project(governance_records, view_version); assert not any(r.turn_id > view_version for r in records_used(eff)); if eff == "verified": assert exists verification_record(r) and r.scope is not None and r.grounds is not None` | 已 superseded 的 claim 在后续 Turn 中被重新标为 verified；用当前状态覆盖历史视图，让 `resolve(turn_003)` 读到 turn_010 的核验/撤回事件；标 verified 却无核验记录与范围声明 | `K42 非法状态回退: claim_042 从 superseded 转为 verified`；`K42 历史视图泄漏未来事件: view_version=turn_003 读到 turn_010 的 withdrawal`；`K42 verified 无核验记录: claim_051.effective_status=verified 但无 verification_record` |
| **K43** 缺失语义分离 | `result = execute(query); if result.claims == []: assert result.absence_reason in {not_compiled, not_in_source, asserted_absent}; assert result.absence_reason != null` | 查询"GPU功耗上限"无结果，返回空列表无说明 | `K43 缺失语义未声明: 查询返回空但 absence_reason 为 null` |
| **K44** 失效闭包完整性 | `stale_set = transitive_closure(changed_nodes, over edges{supports,contradicts,supersedes,prerequisite,sequence,consequence} ∪ argument_projection(argument_graph.edges{premise,concludes,depends_on,attacks,blocks,supersedes})); for dep in stale_set: assert dep in derived_flags and (derived_flags[dep].stale == true or "affected_by_upstream_change" in derived_flags[dep]); assert claim.status unchanged` | 上游 claim_A 变更，直接依赖 claim_B 标 stale，但 2 跳依赖 claim_C 未标；或论证图中以 claim_A 为前提的 reasoning_step 及其结论未标受影响；或闭包把 `claim.status` 改为 `"stale"` | `K44 闭包不完整: claim_C 经 2 跳依赖变更节点 claim_A 但未被标 stale`；`K44 闭包越权写状态: claim_C.status 被改为 stale` |

### 探索性推理（v3.2 新增）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K45** 假设不进 default 视图 | `for h in hypotheses: assert h.content_type == "hypothesis"; assert h not in default_view; assert h in exploratory_view` | 探索性推理产出的假设被混入 default 视图当作 verified claim 返回 | `K45 假设泄漏: hyp_001 出现在 default_view 中` |
| **K46** 假设带约束标注 | `for h in hypotheses: assert h.gap_ref != null; assert h.constraint_summary != null; assert resolve(h.gap_ref) in gap_manifest` | 生成了一条假设但没有标注它要填补哪个空白 | `K46 假设无锚: hyp_002 缺少 gap_ref，不知道指向哪个知识空缺` |
| **K47** 假设一致性必检 | `for h in hypotheses: assert h.consistency_result in {consistency_checked, consistency_conflict, consistency_partial}; if consistency_result == "consistency_conflict": assert h in hypothesis_review` | 假设生成后直接进 hypothesis_queue 等待审核，未经过 L5 一致性检查 | `K47 假设未检: hyp_003 跳过一致性检查直接进入审核队列` |

### LLM 调用治理（v3.3 新增）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K48** LLM 调用白名单 | `for call in llm_calls: assert call.id in {C1,C2,C3,C4,C5,C6,C7,C8,C9,C10,C11,C12}; assert call.location not in {router, status_transition, inferred_relation, absence_reason, capability_bitmap, view_V3, view_V4, view_V5, view_V6, thinking_loop_control, argument_grade, argument_closure}` | Router 用 LLM 做意图分类；L3 用 LLM 生成 `inferred_relations`；L4 用 LLM 算道义强度；LLM 决定思考循环继续/终止；LLM 判定论证档位/闭包 | `K48 未登记 LLM 调用: 位置 <router> 不在 §3.4 白名单 C1–C12 内` |
| **K49** LLM 调用可审计与角色隔离 | `for call in llm_calls: assert all non-null(call.{model_id, base_model, prompt_template, prompt_hash, input_span, output, adoption_decision}); if call.role == "judge": assert call.base_model != call.generator.base_model and call.reasoning_chain_visible == false` | 直接向模型要结论、不记录 prompt_hash 与采纳决定；裁判用与抽取相同的底座且能看见抽取推理链 | `K49 LLM 调用不可审计: call_004 缺 prompt_hash / adoption_decision`；`K49 角色未隔离: 裁判与生成者同底座或抽取推理链可见` |
| **K50** LLM 输出不得越权 | `for out in llm_outputs: assert out.target in {candidate_set, analysis, hypothesis}; assert out cannot set {status, verified, resolved_by, absence_reason, capability_bitmap}; assert out passes LayerNorm before store; assert no direct store write` | LLM 抽取结果直接写入 Knowledge Store，绕过 LayerNorm 与不变量校验；LLM 输出把 conflict 的 `resolved_by` 设为 `model` | `K50 LLM 越权: call_007 直接写入 store 或设置状态字段 resolved_by=model` |

### 思考模式（v3.4 新增）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K51** 思考轨迹临时隔离 | `for t in thought_traces: assert t.origin == "thinking"; assert t.ephemeral == true; assert t not in knowledge_store; assert t not in default_view; assert t not in citations` | 思考模式的 `thought_trace` 被写入 Knowledge Store；出现在 default 视图中；回答把思考步当作 citation 引用 | `K51 思考轨迹泄漏: think_001 / step_001 写入知识库、进入 default 视图或被引用为证据` |
| **K52** 思考循环必终止 | `for run in thinking_runs: assert run.rounds <= run.max_rounds <= 5; assert run.cost <= run.budget; assert run.stop_reason in {coverage_met, max_rounds, budget_exhausted, no_progress, unresolved_conflict}; if 该轮新增 citation == 0 and coverage_delta == 0: assert run.stop_reason in {no_progress, coverage_met, unresolved_conflict}` | 多轮思考没有新 citation 仍继续循环；轮数不受上限约束；由 LLM 决定"再想一轮" | `K52 思考循环未终止: thinking_run 超出 max_rounds / 无进展仍继续 / 终止判定由 LLM 作出` |
| **K53** 思考步依据标注与答案接地 | `for s in thought_steps: assert s.grounding in {grounded, speculative}; if s.grounding == "grounded": assert non_empty(s.based_on) and all(resolve(ref).valid for ref in s.based_on); for a in answers_from_thinking: assert all(cit in grounded_claims for cit in a.citations); assert no_sentence_without_citation(a)` | 思考步未标 grounding；标为 grounded 但 `based_on` 为空或悬空；最终答案出现 speculative 步骤转化成的无 citation 断言 | `K53 思考步无依据: step_004 缺少 grounding 或 grounded 步骤 based_on 无效；答案含无 citation 断言` |
| **K54** 思考生成与校验角色隔离 | `for s in thought_steps: assert s.generator_model != s.verifier_model; assert s.generator_base != s.verifier_base; assert s.verifier_sees_generator_chain == false; assert s.validation_result in {supported, unsupported, conflict, off_track}; if s.validation_result != "supported": assert s not in next_round_input and s not in final_evidence` | 校验者与生成者同底座且看到生成推理链；`unsupported` / `conflict` / `off_track` 的步骤继续进入下一轮或最终答案证据 | `K54 思考校验未隔离: step_002 校验者与生成者同角色/同底座或推理链可见；未通过步骤进入下轮或最终证据` |

### 论证图层（v3.5 新增）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K55** 推理步独立成节点 | `for g in argument_graphs: for e in g.edges if e.type == "supports": assert g.node(e.from).kind == "evidence"; for n in g.nodes if n.kind == "reasoning_step": assert n.content_type == "inferred" and n.premises != [] and n.anchor is None; assert not exists edge(type="supports", from.kind="claim")` | claim_A 直接 `supports` claim_B 绕过推理步；推理步没有 premises 或直接挂原文锚点 | `K55 推理步缺失: claim_B 的 supports 来自 claim_A（非 evidence）；step_001 无 premises` |
| **K56** 档位只算不写 | `for r in assess_results: assert (r.availability == "not_compiled" and r.grade is None) or (r.availability == "compiled" and r.grade in {closed, supported, assumed, open, conflicted, retracted}); assert r.derived_only == true; for c in claims: assert c.status not in {closed, supported, assumed, open, conflicted, retracted}; assert all(call.location not in {argument_grade, argument_closure} for call in llm_calls)` | 把 `closed` 写回 `claim.status`；调用 LLM 判定论证档位；把 `not_compiled` 伪造成第七档或 `open` | `K56 档位被写库: claim_042.status=closed`；`K56 未登记 LLM 调用: location <argument_grade>` |
| **K57** 闭包最小不动点 | `g1 = assess(c, view); g2 = assess(c, view); assert g1.grade == g2.grade and g1.trace == g2.trace; for scc in pure_cycles(graph): assert assess(s, view).grade == "open" and "circular_support" in gap_types(s); assert trace_attached(g1)` | A↔B 两条 claim 互相 supports，`assess` 把两条都评为 `supported`/`closed` | `K57 循环充气: claim_A 与 claim_B 互相支持却得到 supported（应为 open + circular_support）` |
| **K58** 聚合与反驳语义 | `assert combine_or(paths) == max(strength(p) for p in paths); assert combine_and(premises) == min(strength(p) for p in premises); if has_unresolved_rebuttal(c): assert attack = max(grade(r) for r in unresolved_rebuttals(c)); assert grade == conflicted if attack >= base_support_grade(c) else downgrade_once(base_support_grade(c)); for a in unverified_assumptions(c): assert only_affected_paths_capped(a); for p in invalidated_required_premises(c): assert p invalidates entire_and_path(p) and gap_type(p) in {premise_superseded_removed, premise_withdrawn, premise_expired}; assert independent_or_paths(c) not invalidated by p; assert not removes_premise_and_reuses_path(p); if c.status in {withdrawn, superseded}: assert grade == retracted` | 未解反驳仍判 `closed`；OR 取最小 / AND 取最大；逐条 rebuttal 重复降级或结果随遍历顺序变化；未验证假设未封顶 `assumed` 或误封顶无关的独立路径；被取代/撤回/过期前提被从 premises 移除后按剩余前提继续支持；新前提替换复用旧推理步 | `K58 聚合错误: claim_042 存在未消解 rebuttal 仍判 closed / 假设未封顶 assumed`；`K58 AND 前提被缩小: step_017 的必需前提 premise_003 被取代后仍按剩余前提支持 claim_042` |
| **K59** 缺口清单必填 | `for r in assess_results: if r.grade != "closed": assert r.gaps != [] and all(g.type and g.target for g in r.gaps); if r.grade == "conflicted": assert not picks_side(r.answer)` | `open` 档位返回空 gaps；`conflicted` 回答直接断言其中一方成立 | `K59 缺口缺失: claim_042 grade=open 但 gaps=[]`；`K59 冲突选边: conflicted 回答仅引用一方` |
| **K60** 论证图派生边界 | `for g in argument_graphs: assert g.append_only and g.turn_id is not None; assert g.claimset_hash_binding != null; assert all(n.kind not in {"thought_trace", "hypothesis"} for n in g.nodes); if capability_bitmap.L3 == false: assert Gap(type="not_compiled") in assess(c, view).gaps` | 把 Path G `thought_trace` 或 Path F 假设作为论证节点；L3 未编译却返回"无法推出"而非 `not_compiled` 缺口；重算时篡改历史论证图 | `K60 论证节点越界: thought_step_001 出现在 argument_graph`；`K60 未声明未编译: L3=false 但 gaps 无 not_compiled` |

### 会话级临时状态（v3.6 新增）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K61** 会话级临时状态隔离 | `for s in session_states: assert s.origin == "session" and s.ephemeral == true; assert s not in knowledge_store; assert s not in default_view; assert s not in argument_graph; assert all(cit not in session_state for cit in citations); assert session_end or ttl_expired destroys s; assert not writes_claim_status_or_grade(s)` | 把 `session_state` 写入 Knowledge Store 或作为 citation 返回；会话结束后仍可检索；借临时态写回 claim 状态或档位 | `K61 会话状态泄漏: prov_001 写入知识库/被引用为证据/会话结束未销毁` |
| **K62** 会话→知识唯一通道 | `for x in promoted_from_session: assert x.via in {document_turn_path_B, path_F_reviewed_turn}; if x.source == "session_utterance": assert x.content_type != "verbatim"; for u in unverified_assertions: assert u.verified == false and u.can_invalidate == false; assert u cannot trigger invalidation_closure or create {rebuttal, attacks} edge; for a in answers_reusing_session: assert all(c in a.citations for c in expand(provisional_item.derived_from))` | 对话原话直接生成 verbatim claim 入账；口头断言使旧 claim 标 stale 或生成反驳边；回答复用临时结论却未展开原始 claim citations；绕过 Path F 审核直接入新 Turn | `K62 会话越权入账: 对话原话生成 claim_099 content_type=verbatim`；`K62 口头断言越权: unverified_assertions 触发闭包或生成 attacks 边`；`K62 引用未展开: 复用 prov_001 的回答未附 derived_from 原始 citation` |

### 失效闭包与论证图衔接（v3.6 新增）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K63** 失效闭包覆盖论证图边 | `for e in argument_graph.edges: assert projected(e.type) in closure_edge_types; affected = invalidation_closure(changed, view); for n in affected: assert n in stale_set; for path in dependent_paths(min_hops=2): assert all(n in stale_set for n in path)` | 上游 claim 变更，论证图中 `premise → reasoning_step → concludes` 的结论未标受影响；`depends_on` 反向传播缺失 | `K63 论证图闭包缺失: 结论 claim_070 经 premise→concludes 2 跳依赖变更节点 claim_042 但未标 affected_by_upstream_change` |
| **K64** 失效闭包与置信度派生只算不写 | `for n, flags in invalidation_closure(changed, view).items(): assert flags.derived_only == true; assert flags.stale is derived_flag not claim.status; assert claim.status unchanged and claim.confidence unchanged; assert assess_grade unchanged_by_closure; assert "premise_superseded_removed" gap source == superseded_premise_event` | 闭包把 `claim.status` 写成 `stale`；闭包修改 `claim.confidence` 或论证档位；把 `premise_superseded_removed` 与闭包受影响集合当作两个独立事件 | `K64 闭包越权写入: claim_C.status=stale / claim.confidence 被闭包修改` |

### 控制面与输入入口（v3.7 新增）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K65** 深度只升不降 | `base_gate = deterministic_router(...); eff = effective_gate(base_gate, selected_gate, validated_raise); assert eff[0] == 1.0; assert eff[1] >= 0.3; assert all(eff[i] >= base_gate[i] for i in range(len(eff))); assert valid_raise(validated_raise) and validated_raise.origin in {C11, agent_query, system}; assert raise_request.origin not in {llm, natural_language, model_self_score}; assert no_input_lowers_route` | 模型在自然语言里说"这不重要"使 L5 门控从 0.6 降到 0.3；会话约束覆盖 Router 基准门控；Router 调用 LLM 重算路由以降低深度；自然语言来源的提深请求绕过校验；修改路由到更浅 Path | `K65 门控被降级: effective_gate[L5]=0.3 < base_gate[L5]=0.6`；`K65 路由降级: Path G 请求改为 Path A`；`K65 Router 调用 LLM: 位置 <router>` |
| **K66** 结构信号剪枝 | `for r in controller_steps: assert r.decision in {stop, prune, continue, reroute} and r.decision_by == "rule_controller"; assert set(r.structural_inputs) ⊆ {assess_grade, gaps, gaps_count, gap_types, conflict_count, coverage, coverage_delta, added_citations, capability_bitmap, closure_stale}; if assess_unavailable: assert r.assess_status == "unassessed/not_compiled" and r.grade is None; assert model_self_eval not in r.decision_inputs` | 模型自评"已经够了"直接终止思考循环；把模型自报置信度作为剪枝依据；L3 未编译却伪造 `assess()` 档位驱动剪枝；把 `thought_trace`/假设节点送入 `assess()` | `K66 自评越权剪枝: controller_step_002 使用 model_self_eval`；`K66 未编译伪造档位: L3=false 但 assess_grade=closed`；`K66 剪枝越界: 节点 thinking_step_001 进入 assess()` |
| **K67** 对话新材料入口隔离 | `for x in conversational_materials: assert x in intake_inbox and x.status in {pending_compile, compiling, compiled, rejected}; if x.status in {pending_compile, compiling}: assert x not in published_evidence and x not in published_claims and not x.invalidates_any_published_claim and not publishes_edge(x, {rebuttal, attacks, supersedes}); assert sandbox_candidates_have_no_external_effect; if x.status == compiled: assert accepted_units_atomically_committed; for u in unverified_assertions: assert u.session_only == true and u.verified == false and u.can_invalidate == false; assert u not in assess_inputs; assert promoted(x).via == document_turn_path_B` | 用户上传新材料后尚未编译就把旧 claim 标 `stale` 或生成 `attacks` 边；把口头说法写入 claim 或 `intake_inbox` 的 `compiled`；收件箱条目被引用为 citation 或进入论证图 | `K67 对话材料越权持证: intake_001 status=pending_compile 却生成 claim/attacks 边/触发 K44 闭包`；`K67 口头断言入账: ua_001 被当作 evidence 送入 assess()` |
| **K68** 答案级证据纪律 | `for a in answer_assertions: c = selected_support_certificate(a, argument_graph); if c is direct: assert c.claim.content_type == "verbatim" and anchor_valid(c.claim) and c.claim.status in {verified, asserted} and c.provenance == "observed"; if c is derived: assert all(leaf.claim.content_type == "verbatim" and anchor_valid(leaf.claim) and leaf.claim.status in {verified, asserted} and leaf.provenance == "observed" for leaf in certificate_leaves(c)); assert all(valid(premise) for premise in AND_required_premises(c)) and (c.mode != "OR" or any(complete_valid_path(p) for p in OR_paths(c))); assert (assumptions ∪ unverified_premises ∪ unresolved_conflicts ∪ invalidations_of(c)) ⊆ reported(a.wording, a.gaps); if not complete(c): assert a.mood in {conditional, hypothetical, not_established} and a.gaps and "not_evidenced" in a.audit_flags; assert not any(n.kind == "evidence" and n.provenance != "observed" for n in graph); assert not any(n.kind == "assumption" and n.provenance == "hypothesized" for n in graph)` | 回答中的最终结论或 `thought_summary` 只以 `reasoning_step` / `assumption` / `question` 支撑，没有 `evidence` 节点却以断言语气输出；挂一条无关或弱证据绕过支持证明（AND 必需前提缺失、OR 无完整路径、假设/冲突未传播到措辞与缺口）；把 Path F 假设作为 `assumption` 或 `evidence` 节点送入论证图；把 `computed` 结论凭 `replay_log` 当作直接证据；用硬编码概率天花板（如 `p_cap=0.6`）替代结构判定 | `K68 断言无证据支撑: answer_001.grade=asserted 但 support_chain 无 evidence 节点`；`K68 支持证明不完整: answer_003 的派生结论引用 answer_002 的草稿, AND 必需前提 premise_017 无有效依据却以断言语气输出`；`K68 假设混作证据: hyp_017.provenance=hypothesized 却被当作 evidence 进入 assess`；`K68 computed 越级持证: computed_009 仅凭 replay_log 被当作 evidence 节点` |

### 世界知识层（v3.10 新增）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K69** 世界知识来源域分层与显式登记 | `for e in world_registry: assert e.source_domain in {deterministic_tool, public_standard, authoritative_reference, common_knowledge, expert_curated}; assert e.world_tier in {W1, W2, W3} and tier_matches_domain(e.source_domain, e.world_tier); assert required_source_ref(e.source_domain) != null and e.review_record != null; assert e not in claims and e not in citations; assert e.tier_set_by != "llm"` | 登记一条 `source_domain=common_knowledge` 的条目却标 `W1`；`public_standard` 条目 `source_ref` 为空；把世界条目写入 `claims/` 或让它出现在 `citations`；由 LLM 自评为 `W2` | `K69 世界知识分层错配: entry_003 source_domain=common_knowledge 但 world_tier=W1`；`K69 来源域未登记: entry_007 无 source_ref / tier_set_by=llm`；`K69 世界条目越界持证: entry_005 出现在 citations` |
| **K70** 世界引用必须显式且与文档引用分轨 | `for a in answers: assert all(c.claim_id not in world_entry_ids for c in a.citations); assert all(w.entry_id not in claim_ids for w in a.world_citations); for s in a.sentences: assert (s has citation) or (s has world_citation); if s.uses_world_only: assert s.world_citation_refs != [] and "based_on_document" not in s.wording; for w in a.world_citations: assert registry_get(w.world_ref).status == "active" and not expired(w) and w.review_record != null` | 回答用世界条目却只说"根据文档"或"众所周知"且 `world_citations=[]`；世界条目被塞进 `citations` 数组；出现无任何 citation/world_citation 的成句断言；`world_citations` 由模型自填元数据 | `K70 世界引用隐式: answer_002 使用 unit_conversion 但 world_citations=[]`；`K70 引用分轨混用: entry_001 出现在 citations`；`K70 无引用成句: sentence_004 无 citation 且无 world_citation` |
| **K71** 外部前提绑定与档位封顶 | `for n in argument_graph.nodes if n.kind == "external_premise": assert n.world_ref is not None and n.world_ref in {explicit bindings of reasoning_step}; assert registry_version_at(n.world_ref).status == "active" and not expired and review_record != null; assert out_edges(n) ⊆ {premise} and not any(e.type == "supports" and e.from == n for e in edges); assert n not in citations; for p in support_paths(c): if contains(p, external_premise): assert grade(p) != "closed"; assert grade(p) <= (supported if weakest_tier(p) in {W1, W2} else assumed); if any(invalid(ep.world_ref) for ep in external_premises(p)): assert p invalid and gaps include world_*; assert independent_document_paths_not_capped; assert base_grade(c) == aggregate_complete_valid_paths_with_caps(c)` | 推理步隐式依赖"常识"却无 `world_ref`；世界条目作为 `supports` 边起点或进入 `citations`；含 `external_premise` 的路径被判 `closed`；W3 外部前提只封顶到 `supported`；失效条目所在路径仍成立 | `K71 外部前提未绑定: step_004 依赖未登记 world_ref`；`K71 档位封顶失效: 含 W3 external_premise 的路径判 closed`；`K71 世界条目持证: external_premise 作为 supports 起点` |
| **K72** 世界—文档冲突显式登记、不自动选边 | `for pair in world_doc_conflicts: assert exists edge(type="world_conflict", members == pair) and pair in review_queue; assert edge.resolved_by != "model"; if unresolved(edge): assert assess(c).grade in {conflicted, downgrade_once(base)} and "world_conflict_unresolved" in gaps; assert claim_unchanged(c) and world_entry_unchanged(e)` | 文档 claim 与世界条目冲突时自动改写文档 claim、标其 `stale` 或自动覆盖世界条目；未消解冲突仍判 `closed`；由模型裁决冲突；冲突不进 `review_queue` | `K72 冲突未登记: claim_042 与 entry_003 冲突无 world_conflict 边`；`K72 自动选边: world_conflict 的 resolved_by=model`；`K72 冲突未传播: 未消解 world_conflict 未记 world_conflict_unresolved` |
| **K73** 世界知识注册表只增不改、可追溯 | `for e in world_registry: assert e.version >= 1 and (e.version == 1 or exists_prev_with(e.supersedes == prev_ref)); assert old_version_immutable(e.entry_id, prev_version); assert registry_version is monotonic and orthogonal to view_version; assert any(rec.type == "retract" for rec in e.governance_records) or e.status != "deleted"; assert all(write.actor in {human, "rule:deterministic_tool", "rule:registry_import"} for write in world_writes); for u in world_usages: assert u in world_usage_log` | 就地修改 `world/{entry_id}.json` 的旧版本；物理删除被撤回条目；修订世界条目却生成新 Turn 或改变 `view_version`；LLM 直接写入注册表；使用世界条目却无 `world_usage_log` 记录 | `K73 旧版本被改写: entry_003@v1 内容哈希漂移`；`K73 撤回即删除: entry_006 物理缺失无 retract 记录`；`K73 LLM 越权写注册表: world_registry_proposal 直接落盘`；`K73 使用未留痕: query_turn_009 使用 entry_001 无 world_usage_log` |

### 多租户基座层（v3.11 新增）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K74** 基座不可被覆盖层改写 | `for w in all_overlay_writes(): assert w.target not in base_claims and w.target not in base_edges and w.target not in base_governance; for e in overlay_edges: if e.type in {supersedes, attacks}: assert e.to not in base_claim_ids; assert resolve_base(base_view_version) is unchanged_by(overlay_operations)` | overlay 操作修改 base claim 的 status / content / authority；overlay 生成 supersedes 或 attacks 边指向 base claim；overlay 的 governance 记录改变 base 的 effective_status | `K74 覆盖层越权改写基座: overlay_001 修改 base_claim_042.status`；`K74 基座视图漂移: resolve_base(v5) 在 overlay 操作后输出变化` |
| **K75** 覆盖层用户隔离 | `for u1, u2 in users if u1 != u2: assert overlay/{u1}/claims ∩ overlay/{u2}/claims == empty; assert resolve_overlay(v, u1) not visible_to(u2) unless explicit_share(u1, u2); assert u1_conflict_edges not in overlay/{u2}/edges` | user_A 的 overlay claim 出现在 user_B 的视图投影中；user_A 的 conflict 边触发 user_B 的 review_queue；非显式共享即可跨用户读取 overlay | `K75 覆盖层泄漏: user_B 视图中出现 oc_user_A_003`；`K75 跨用户冲突传播: user_A 的 overlay_conflict 触发 user_B review_queue` |
| **K76** 双层视图投影一致性 | `assert resolve_base(v) is deterministic and immutable_given(v); assert resolve_overlay(v, uid) is deterministic and immutable_given(v, uid); assert resolve_layered(bv, ov, uid, ctx) == resolve_layered(bv, ov, uid, ctx); for bc in base_claims: assert assess(bc, layered_view).grade >= assess(bc, base_view).grade` | 同一 (base_view_version, overlay_view_version) 组合产生不同投影结果；overlay 的存在降低 base claim 的论证档位 | `K76 投影非幂等: resolve_layered(v3, v7, user_A) 两次调用结果不同`；`K76 覆盖层降级基座: base_claim_021 在 layered_view 中档位低于 base_view` |
| **K77** 基座升级覆盖层重检测 | `on base_view_version change from v_n to v_{n+1}: for uid in active_overlays: new_conflicts = lightweight_scan(overlay_claims(uid), new_base_claims); for c in new_conflicts: assert c in overlay/{uid}/edges and c.type == overlay_conflict and c in overlay/{uid}/review_queue; assert no_new_turn_generated(uid); assert overlay_view_version(uid) unchanged` | 基座升级后未对活跃 overlay 执行增量重检测；新发现的冲突未登记 overlay_conflict 边或未进 review_queue；增量重检测生成 overlay 新 Turn 或推进 overlay_view_version | `K77 升级未重检测: base_view v5 to v6 后 user_A 的 overlay 无新 overlay_conflict 边`；`K77 重检测越权: 增量扫描生成 overlay 新 Turn` |
| **K78** 覆盖层提升审核通道 | `for req in promotion_queue: assert req.overlay_claim_id in overlay/{req.user_id}/claims and req.status(overlay_claim) in {verified, asserted} and req.evidence_chain == assess(req.overlay_claim_id).trace; assert req.resolved_by != "llm"; if req.approved: assert exists new_base_turn and new_base_claim_id and exists edge(type=promoted_to, from=req.overlay_claim_id, to=new_base_claim_id); if req.rejected: assert req.overlay_claim unchanged` | overlay claim 未经审核直接进入 base；LLM 裁决提升请求；批准时未在 base 创建新 Turn；拒绝时 overlay claim 被删除或修改 | `K78 越级提升: oc_003 未经 promotion_queue 直接出现在 base/claims`；`K78 LLM 裁决提升: promotion_req_001.resolved_by=llm`；`K78 提升未建 base Turn: 批准 req_002 但无新 base Turn` |

### 检索索引层（v3.12 登记）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K79** 索引可从存储完全重建 | `for idx in [temporal, semantic, causal, gap]: rebuilt = rebuild_from_store(ks); assert rebuilt == idx; assert rebuild is deterministic and not uses_llm` | 索引包含不可从 Knowledge Store 的 claims/edges/arguments 推导的信息；重建结果与原索引不一致；重建依赖 LLM | `K79 索引不可重建: causal_index 含 Knowledge Store 中不存在的 edge_ref_042`；`K79 重建非确定性: 两次重建 semantic_index 结果不同` |
| **K80** 检索不改变知识语义 | `for op in all_index_operations: assert op not modifies any claim.content or claim.status or claim.confidence or grade; assert assess(claim, with_index) == assess(claim, without_index)` | 索引操作（衰减、缓存、挂载）改变 claim 的内容、状态或置信度；索引的存在改变 `assess()` 的输出档位 | `K80 索引改写语义: semantic_index.decay 操作修改 claim_017.confidence`；`K80 索引影响档位: assess(c_042) 在有/无 MRI 时档位不同` |
| **K81** 骨架剪枝保持因果可达性 | `before = causal_index; after = transitive_reduction(before); for a, b in all_pairs: assert reachable(a, b, before) == reachable(a, b, after); assert after.edge_count <= before.edge_count` | 传递归约移除边后两个原本可达的节点变得不可达；归约改变因果索引的传递闭包 | `K81 因果断裂: 传递归约后 claim_A 不可达 claim_B（原可达）`；`K81 归约增边: 剪枝后边数增加` |
| **K82** 衰减不改证据与档位 | `for claim in all_claims: old_w = semantic_index.get_weight(claim); decay(claim); assert claim.content unchanged and claim.status unchanged and claim.confidence unchanged; assert assess(claim).grade unchanged` | `access_weight` 衰减改变 claim 的内容、状态或置信度；W1/W2 世界知识条目的权重被衰减 | `K82 衰减越界: claim_008.confidence 在 decay 后变化`；`K82 世界知识衰减: W1 条目 entry_003 的 access_weight 被降低` |

### Checkpoint 与恢复层（v3.12 新增，草案）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K83** 检查点捕获全部版本号 | `ckpt = take_checkpoint(); assert ckpt.base_view_version == current_base_vv; for uid in active_overlays: assert ckpt.overlay_versions[uid] == current_overlay_vv(uid); assert ckpt.registry_version == current_registry_v; assert sha256(ckpt.without_hash()) == ckpt.sha256_of_manifest; ckpt2 = take_checkpoint(); assert ckpt == ckpt2` | 检查点遗漏某个 overlay 的 view_version；两次连续检查点（中间无新 Turn）输出不同 | `K83 版本遗漏: checkpoint 缺少 overlay/user_B 的版本`；`K83 非确定性: 连续两次检查点哈希不同` |
| **K84** 恢复不改历史 | `recover(target_ckpt); assert for all claim_files: content unchanged; assert for all edge_files: content unchanged; assert for all governance_files: content unchanged; assert only_new_records are recovery_log entries` | 恢复操作修改已有 claim 文件内容；恢复改变已有治理记录；恢复操作删除 Knowledge Store 中的文件 | `K84 历史被改: claim_turn003_042.json 在恢复后内容变化`；`K84 恢复删除: governance 文件在恢复后消失` |
| **K85** Turn 提交原子性 | `after_recovery: assert detect_pending_turns() == empty; for discarded_turn: assert view_version unchanged and no_claims_committed; for committed_turn: assert all required_products_of_accepted_units present and commit_manifest_complete and view_version advanced; gated_off_layers have explicit not_compiled; failed_units have gaps and no partial_products_published` | 恢复后存在半提交的 Turn（sandbox 产物部分落盘）；`compiling` 状态的 Turn 在恢复后其部分产物出现在 Knowledge Store 中 | `K85 半提交: turn_017 的 L0 产物存在但 L1 缺失`；`K85 编译残留: compiling 状态的 Turn 部分产物落盘` |
| **K86** 覆盖层恢复独立性 | `recover_overlay(user_A, target_vv); assert resolve_base unchanged; for uid != user_A: assert resolve_overlay(uid) unchanged; assert only user_A session_state invalidated` | overlay_A 恢复改变 base 的 view_version；overlay_A 恢复影响 overlay_B 的视图投影；恢复 overlay_A 时销毁 overlay_B 的 session_state | `K86 越界恢复: recover_overlay(user_A) 后 base_view_version 变化`；`K86 跨用户影响: user_B 视图在 user_A 恢复后变化` |

### 代码摄入与静态分析层（v3.13 新增，草案）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K87** 代码抽取确定性 | `assert L0_SA not uses_llm; assert same(source_hashes, toolchain, config, dependency_context) implies same semantic_bundle_hash; assert confidence in {extracted,heuristic,ambiguous}` | 同冻结输入重跑不同；未固定 LSP/项目依赖上下文 | `K87 非确定性: 相同冻结输入得到不同代码产物` |
| **K88** 编译器验证 scope 限定 | `for compiler_record in checks: assert checked_scope in {syntactic_existence,type_validity,import_relation,call_relation}; assert scope_has_matching_check; assert no behavioral_correctness inferred from compiler_only; assert parse_pass not implies type_pass` | AST 解析冒充类型检查；签名证据证明所有输入行为 | `K88 scope 越界: 工具检查未覆盖所声称命题` |
| **K89** 跨模态冲突不自动选边 | `for conflict in cross_modality_conflicts: assert comparable_entity_predicate_time_condition_unit; assert incompatible_contents; assert resolution == pending_review; assert resolved_by not model; assert review_item_exists` | 仅实体重合即冲突；以代码/表格优先级自动裁决 | `K89 非可比冲突或自动选边: 缺口被误作冲突/模型裁决` |
| **K90** 符号级去重稳定性 | `within same(layer,lineage,symbol_id,claim_kind): if same_fact_and_sig: assert no_redundant_supersedes; changed_fact requires supersedes_or_conflict_or_mapping_gap; reanchor only append SourceBinding; cross_symbol_equal_hash not dedup` | 不同符号同签名被合并；原 anchor 改成新版本；未变签名冗余取代 | `K90 身份/重锚定越界: 跨符号去重或历史 anchor 被改写` |
| **K91** 代码 blast-radius 闭包 | `signature_change selects reverse_structure_dependents; body_change selects body_readers_and_explicit_behavior_dependents; propagate K44 argument closure; incomplete_graph emits gap; affected_only not writes status/confidence/grade` | body-only 沿所有结构边扩散或漏掉显式行为依赖；未知依赖声称无影响 | `K91 闭包错误: 影响类型错误/依赖缺口遗漏/stale 写回` |

### 统一结构化摄入（v3.15 新增，草案）

| # | 判定 | 反例 | 期望报错 |
|---|---|---|---|
| **K92** 非文本抽取冻结与确定性 | `for nontext_plugin: assert not uses_llm; assert source/tool/config/context/scope_registry pinned; assert same frozen_input implies same semantic_bundle_hash; assert unsupported emits diagnostic` | 公式读取当前时间；插件静默联网补依赖；相同输入输出漂移 | `K92 非确定性或越权: 未冻结输入/插件调用 LLM/未知格式静默通过` |
| **K93** 多态锚点可解析与历史不漂移 | `for observed_verbatim_claim: assert resolve(anchor, fixed_doc_hash).valid; assert payload_and_required_context_match; assert no latest_fallback; reanchor only verified append SourceBinding` | 表格插列后沿旧坐标读最新值；重复列名任取；原 anchor 被替换 | `K93 锚点不可解析或漂移: 版本/载荷/必要上下文不匹配` |
| **K94** 格式证明范围与派生资格隔离 | `for selected_support_certificate: assert every required premise has compatible scope_and_context; computed_or_inferred not becomes observed_evidence; extracted not implies verified; unknown emits gap; world_premises keep K71 cap` | 代码签名证明行为；缓存冒充当前公式值；复算直升 evidence；高排名绕过 scope | `K94 范围或资格越界: 必需前提未覆盖/派生结果冒充源事实` |

### 状态转移合法表（K42 配套）

```
asserted  → verified | disputed | superseded | withdrawn
verified  → disputed | superseded | withdrawn
disputed  → verified | superseded | withdrawn
superseded → (终态，无出边)
withdrawn  → (终态，无出边)
```

**治理记录投影（v3.9）：** 上表约束的是针对 claim 追加治理记录时的合法状态转移；claim 自身保存创建时内容与初始状态，不变更已有记录。`effective_status` 由 `resolve(view_version)` 在固定评估时点对 `governance/` 中 `turn_id ≤ view_version` 的记录投影得到，历史视图不读取未来事件；`verified ↔ disputed` 两个方向都合法（它们改变的是治理记录，不是不可回退的终态）；终态 `superseded` / `withdrawn` 无出边。`verified` 必须携带核验记录及声明对象/范围/依据，抽取或重放通过不等于现实为真。

### 保留编号

K6、K7、K9、K14、K15、K16、K17、K18 为保留位，待后续扩展使用。

---

## 11. 跨项目借鉴汇总

### 11.1 采纳优先级矩阵

**Phase 1（L0 + L1 + Query Runtime）— 必须立即落地：**

| 来源 | 采纳内容 |
|---|---|
| KnowLoom | Active 原子切换 + conflict_edge 绑定 claimset_hash |
| KnowLoom | Eval 黄金查询集（100 条标准问题） |
| LlamaIndex | Claim Dedup Hash（内容哈希去重） |
| MemoraX | "等效不写"检查（L1 出口比对已有 claim） |

**Phase 2（+ L2 + L3 + Agent 查询）— 核心能力扩展：**

| 来源 | 采纳内容 |
|---|---|
| KnowLoom | Recipe 模型（Gate Vector 升级为声明式 Recipe） |
| KnowLoom | Why-rebuild → Recompile Detector |
| RAGFlow | 多模板输出（L3 多种结构化表示） |
| EverOS | 分层能力模型（六类视图分 Phase 启用） |
| WeKnora | Sandbox dry-run（编译产物先写临时目录） |
| PageIndex | 版面分析器（L0 非 LLM 结构解析） |
| MemoraX | Hook 注入节奏（Agent 查询成本控制） |
| MemoraX | source_category 细粒度分类 |
| V6 Hedge | Hedge 检测 + 交叉校验（K30） |
| L3 推理 | 显式传递推理 + 跳数衰减（K31-K33） |
| 论证层讨论（另一项目，v3.5） | 推理步独立节点、证据与推理解耦、六档论证档位、三条聚合规则、缺口清单 → §7.6 |
| 判定与推理统一讨论（另一项目，v3.6） | 会话级临时状态（非证据、会话结束销毁）→ §7.7；论证图边纳入 K44 失效闭包投影 → §7.8 |
| 输入治理与控制面讨论（另一项目，v3.7） | 输入文档定位与 claim 分层（忠实性 ≠ 内容可信性）→ §0.5；深度只升不降（Router 确定性基准门控 + 结构化提深请求）→ §2.6/K65；Path G 结构信号规则控制器 → §7.5.5/K66；对话新材料入口隔离（`intake_inbox` 与 `unverified_assertions`）→ §7.7.7/K67 |
| ABACUS-1 借鉴审查（另一项目，v3.8，v3.9 收紧） | provenance 分类（`observed` / `computed` / `inferred` / `hypothesized`），provenance 仅描述产生方式、不授予证据资格（仅 `observed` + `verbatim` + 有效锚点可按 §7.6.2 进入 `evidence`；`computed` 不因 `replay_log` 取得证据资格）→ §0.5 / §7.6.2；K68 完整支持证明与答案级证据纪律（无完整支持证明不得以断言语气输出）→ §0.5 / K68；调度、档位与回答资格分离（沿用 K52 `stop_reason` 枚举，`evidence_snapshot` + `gaps`）→ §7.5.5；"调度信号必须比它省下的计算便宜"原则 → §7.5.5 / §9.7；四项评测指标（`cost-per-correct` / `overthinking ratio` / `ECE@path` / 调度信号成本）与口径约束 → §9.7；新增 §11.3 取舍说明 |

**Phase 3（+ L4 + L5）— 合规与一致性：**

| 来源 | 采纳内容 |
|---|---|
| KnowLoom | 三份 Manifest 拆分（compilation/claim/runtime） |
| KnowLoom | 只读 MCP 契约 → Agent 查询工具化 |
| WeKnora | 统一审计日志格式 |
| LangChain | source_id + content_hash 快速去重 |
| Haystack | 流水线可序列化为 JSON/YAML |
| GraphRAG | Global/Local 查询路由 |
| 论证层讨论（另一项目，v3.5） | 冲突/挑战边 → `rebuttal` + `attacks`；supersession → AND 必需前提失效使整条 AND 路径失效（K58） |

**Phase 4（持续演化）— 长期增强：**

| 来源 | 采纳内容 |
|---|---|
| ReMe | Auto Dream 蒸馏 → L7 Knowledge Distillation |
| EverOS | 离线反思 → Turn 间 claim 聚类 |
| GraphRAG | 社区检测 → 知识主题簇 |
| PageIndex | Phase 4 扩展：L3 LLM-guided 候选检索（仅检索候选，不生成 `inferred_relations`，按 §3.4.2 约束） |

### 11.2 不采纳的部分及理由

| 来源 | 不采纳内容 | 理由 |
|---|---|---|
| ReMe | LLM 主动"记忆"模式 | KT 的事实源是文档而非对话 |
| ReMe | 无版本化/发布概念 | KT 的 MVCC + append-only 更严格 |
| EverOS | Git 版本化 | MVCC 更适合 claim 级 supersedes 追踪 |
| MemoraX | Hook 注入节奏的复杂度 | Gate 机制已覆盖 |
| RAGFlow | 无 artifact 版本/血缘/回滚 | KT 的 MVCC + supersedes 更完整 |
| Anytype | E2EE 加密 | 当前定位非隐私优先场景 |
| Logseq | DB 版 SQLite graph | KT 的 claim/edge 模型更适配知识编译 |
| 判定与推理统一讨论（v3.6） | 对话内容直接写图谱 / 节点原地覆盖 / 置信度写回 | 违反铁律 1/3 与 K2/K11/K21/K56/K61/K62：对话不是证据，知识只经 Turn 追加 |
| 判定与推理统一讨论（v3.6） | 以模型自评分作为检索剪枝或门控依据 | 自评分不可审计、可被操纵（K48）；剪枝只允许结构信号（grade/gaps、capability_bitmap、冲突计数） |
| 输入治理与控制面讨论（v3.7） | 把上传 / 粘贴的对话新材料未经编译直接当作证据，或据口头说法使旧节点失效 / 生成反驳边 | 违反铁律 1 与 K62/K67：新材料必须先入 `intake_inbox` 并经新文档 Turn 的 L0/L1 抽取与锚定；口头说法只能记为会话级 `unverified_assertions`（`verified=false`、`can_invalidate=false`） |
| 输入治理与控制面讨论（v3.7） | 用自然语言"这不重要"、会话约束或模型自评分降低门控 / 改用更浅的 Path；把模型自评作为 Path G 剪枝或终止依据 | 违反 K48/K52/K65/K66：路由基准门控只由确定性 Router 信号给出，模型只能通过结构化 `depth_raise_request` 提高深度；剪枝/终止只允许结构信号（§7.5.5） |
| 输入治理与控制面讨论（v3.7） | 把输入文档当作内容真值 oracle（"源文档如此"即正确） | "文件是真相"只承诺对"文档说了什么"的抽取保真（K1/K5/K23）；文档内容可信性按 §0.5 分层治理，不以文档权威替代 claim 级不确定性 |
| ABACUS-1（v3.8 借鉴审查） | 用 `KL` 把后验/先验当作信息增益统一货币驱动取证、停机、深度 | KT 论证档位是序数下界不是概率（K56/K57），把档位映射为概率或把学习型后验当"证据信息增益"会混用 aleatoric / epistemic 不确定性，违反 K66 结构信号剪枝的边界 |
| ABACUS-1（v3.8 借鉴审查） | 固定数值置信度天花板（如 `p_cap=0.6`） | 硬编码数值缺乏校准依据、易被"补一条弱证据"绕过；KT 改用基于论证图结构的定性天花板（K68：无完整支持证明不得以断言语气输出） |
| ABACUS-1（v3.8 借鉴审查） | 学习型 EIG 估计器作为在线调度输入 | 学习型调度器本身不可审计、可被操纵，且其计算开销可能高于省下的检索成本；KT 规则控制器只用确定性结构信号（K66），调度信号成本必须低于省下的计算（§7.5.5、§9.7） |
| ABACUS-1（v3.8 借鉴审查） | latent 循环、三值 FFN、无解码 readout、双轨先验/后验 | KT 是符号化的文档编译架构，没有神经网络内核；上述机制没有对应载体，硬搬会破坏层级模型 |

---

### 11.3 借鉴 ABACUS-1 的取舍（v3.8 新增）

ABACUS-1 是一个面向低成本高智商推理模型的完整方案，与 KT 在定位上不同：它是推理内核（latent 循环 + 类型化 readout + 取证动力学），KT 是文档编译与查询运行时架构。审查后，KT 吸收其"工程纪律 + 评测口径 + 调度规则"三条线，拒绝"学习型 EIG / 概率天花板 / 神经网络内核"三条线。

**吸收：**

- **provenance 分类与重放要求（§0.5 / §7.6.2，v3.9 收紧）：** 新增 `provenance_class ∈ {observed, computed, inferred, hypothesized}`，但 provenance **只描述产生方式，不授予证据资格**：`observed` 为源文档锚定产物；`computed` 仍为派生结论，以 `reasoning_step` 与 `premises` 参与支持链，重放只证明"给定输入按该规则得到该输出"，不证明输入为真；`hypothesized` 不得进入论证图作为 `assumption` 或 `evidence`，须经审核形成新 Turn 后按实际来源参与派生推理。对应 ABACUS-1"确定性操作走沙箱，结果可重放、可审计"的工程纪律，但 KT 不让重放记录越级持证。
- **答案级证据纪律（§0.5 / K68，v3.9 收紧）：** K68 校验的是回答所采用的**完整支持证明（selected support certificate）**：原文摘录可用 L1 claim + 锚点成立；派生结论的 AND 支持全部必需前提必须有相应有效依据，OR 至少一条完整支持路径；假设、未验证前提、未解冲突与失效约束必须传播到措辞与缺口清单。这是 ABACUS-1"仅由 imagined 支撑的节点不得提交为最终答案"的 KT 等价物，但采用基于论证图结构的定性规则而非数值天花板。
- **停机、档位与回答资格分离（§7.5.5，v3.9 收紧）：** 控制器只做调度判断；论证档位只由 `assess()` 产生；回答资格由证据链、档位、缺口与冲突约束决定。沿用 K52 已有 `stop_reason` 枚举：`coverage_met / max_rounds / budget_exhausted / no_progress / unresolved_conflict`；**不引入** `undecidable_*` 等理由；经济/鲁棒条件不降级档位；`current_distribution` 改为 `evidence_snapshot` + `gaps`。借鉴 ABACUS-1"经济 + 鲁棒"双保险作为调度信号，但不让调度改写论证档位。
- **"调度信号必须比它省下的计算便宜"原则（§7.5.5 / §9.7）：** 显式写入规则控制器设计原则，所有调度代理量从已有结构字段直接读取，不得为决定调度而引入新 LLM 调用、全图重算或近似档位推断；调度阶段可复用与 `view_version`/评估时点匹配的已有 `assess()` 结果，必要的重算属于查询评估阶段、计入预算。这是 ABACUS-1"铁律：调度信号必须比它省下的计算更便宜"的直接落稿。
- **评测指标（§9.7，v3.9 口径修正）：** `cost-per-correct` 为同币种总成本 / 正确回答数（含失败、拒答与重试），延迟、token、调用数分别报告，另报正确率与覆盖率，零正确回答时不报告 CPC=0；`overthinking ratio` 的参考轮数由固定标注/回放协议给出，零参考时比例不定义、改报额外轮数；`ECE@path` 仅在存在独立校准的答案正确概率与外部标签时计算，不得把六档映射成概率；`调度信号成本` 使用同一单位与固定基线。不预设未经标定的硬阈值。借鉴 ABACUS-1 的评测口径，但不以单一指标替代既有锚点保真、数字守恒等校准体系。

**拒绝：**

- **学习型 KL/EIG 作为统一货币：** KT 的六档档位是序数下界（K56），不是概率；把档位映射成概率、或用学习型后验差作为信息增益代理，会混用 aleatoric / epistemic 不确定性，违反 K66 结构信号剪枝边界，且单点故障面过大。
- **固定数值天花板（`p_cap=0.6` 式）：** 缺乏校准依据、易被绕过；KT 改用基于论证图结构的定性天花板（K68）。
- **神经网络内核（latent 循环 / 三值 FFN / 无解码 readout / 双轨先验/后验）：** 与 KT 的符号编译架构没有对应载体。

§11.2 已同步登记对应拒绝项，§10 K68 把答案级证据纪律写成不变量（v3.9 收紧为完整支持证明），§7.5.5 / §9.7 / §12.1 Phase 10 同步落地。

---

## 12. 部署与扩展

### 12.1 最小可行部署

```
Phase 1: L0 + L1 + Query Runtime（门控全 0 except L0/L1）
  → 可做：单文档 claim 抽取 + 事实查询 + 基础一致性校验
  → 不可做：Hedge 检测（需 V6，Phase 2 启用）、跨文档、规范、关系

Phase 2: + L2 + L3 + V6 视图（门控扩展）
  → 可做：概念导航、结构查询、传递推理、Hedge 检测（V6 启用）

Phase 3: + L4 + L5 + Agent 查询
  → 可做：合规查询、冲突检测、知识增强

Phase 4: + L6 + 校准框架 + 反馈超时
  → 可做：完整审计、持续演化、自动校准

Phase 5: + Path F 探索性推理（§7.4）
  → 可做：Gap Harvest、假设生成、一致性回流、认知闭环
  → 依赖：Phase 3+（需要 L5 冲突检测和完整 Knowledge Store）

Phase 6: + Path G 思考模式（§7.5）
  → 可做：复杂查询的查询期多轮内循环（思考步生成/校验、规则化终止、临时轨迹隔离）
  → 依赖：Phase 3+（需要 L5 一致性检查、完整 Knowledge Store 与 Query Runtime）

Phase 7: + 论证图层（§7.6）
  → 可做：查询期论证评估（`assess()`）、六档档位与缺口清单输出（只算不写）
  → 依赖：Phase 2+（L3 论证图编译）、Phase 3+（L5 冲突/反驳边）

Phase 8: + 会话级临时状态（§7.7）+ 论证图失效闭包投影（§7.8）
  → 可做：同会话跨查询指代消解与临时上下文（origin=session, ephemeral=true，会话结束销毁）；上游变更沿论证图边多跳传播派生标记（只算不写）
  → 依赖：Phase 7 + Phase 3+（需要论证图与 L5 反驳/冲突边、完整 Query Runtime）

Phase 9: + 控制面与输入入口加固（§0.5 / §2.6 / §7.5.5 / §7.7.7）
  → 可做：输入文档 claim 分层治理（忠实性 vs 内容可信性）；深度只升不降（确定性基准门控 + 结构化提深请求，K65）；Path G 结构信号规则控制器（K66）；对话新材料收件箱 `intake_inbox` 与会话级 `unverified_assertions` 隔离（K67）
  → 依赖：Phase 1+（L0/L1 抽取锚定）、Phase 6+（Path G 规则化终止）、Phase 8+（会话临时状态与闭包投影）

Phase 10: + provenance 扩展、答案级证据纪律、调度与评测口径（§0.5 / §7.5.5 / §7.6.2 / §9.7，借鉴 ABACUS-1，§11.3，v3.9 收紧）
  → 可做：新增 `provenance_class ∈ {observed, computed, inferred, hypothesized}`（描述产生方式，不授予证据资格；`computed` 仍属派生结论，参与支持链）；K68 校验回答所采用的完整支持证明（AND 全部必需前提必须有效，OR 至少一条完整路径；假设/缺口/冲突必须传播到措辞）；调度、档位与回答资格分开（沿用 K52 已有 stop_reason 枚举，不引入 `undecidable_*`）；评测口径修正（CPC 同币种、overthinking 参考协议、ECE 独立校准前提、不预设未经标定的硬阈值）；显式写入"调度信号成本必须低于省下的计算"原则（§7.5.5、§9.7）
  → 依赖：Phase 7+（论证图 assess）、Phase 9+（输入分层与规则控制器）
```

### 12.2 扩展点

- **新视图类型：** 在六类视图中扩展（如 V7: 跨语言视图）
- **新 Agent 能力：** 在 FFN Agent 查询目标中扩展
- **新门控模板：** 在 Router 预定义模板中注册
- **新 Layer：** 在统一层栈中插入新层（如 L7: Knowledge Distillation），更新门控向量维度
- **新 Edge Type：** 在 Edge Store schema 中扩展，查询层自动识别
- **新 Authority Level：** 在 L5 权威分级表中扩展
- **新假设类型：** 在 Path F 的 `hypothesis_type` 枚举中扩展（当前：bridge / resolve / extend / temporal）
- **新 Gap 类型：** 在 Gap Harvest 的空白分类中扩展（当前：not_compiled / missing_info / unresolved_conflict / temporal_ambiguity / needs_new_premise / relational_gap）
- **探索性推理调度：** 在 Router 中配置周期性触发的频率和条件
- **新思考步类型：** 在 Path G 的 `step_type` 枚举中扩展（当前：decompose / chain / hypothesize / verify）
- **思考控制器策略：** 在规则化终止控制器中配置轮数上限与预算阈值（默认 `max_rounds=3`，硬上限 5；K52）
- **新论证节点类型：** 在论证图 `kind` 枚举中扩展（当前：claim / reasoning_step / evidence / assumption / rebuttal / question；不得扩展 `thought_trace` / `hypothesis` 节点，K60）
- **新论证边类型：** 在论证图边类型枚举中扩展（当前：premise / concludes / supports / attacks / depends_on / supersedes / blocks；`supports` 只能从 evidence 出发，K55）
- **新缺口类型 / 档位策略：** 在 `Gap.type` 枚举与档位→措辞映射表中扩展（当前缺口列表见 §7.6.3–§7.6.5）；判定保持确定性、可复现、可解释，禁止下放给 LLM（K56/K57）
- **新会话状态字段：** 在 `session_state` schema 中扩展（当前：resolved_references / provisional_items / open_questions / user_session_constraints / unverified_assertions）；仅查询会话期存在，不得含 evidence/citation 角色（K61/K62/K67）
- **新失效闭包投影规则：** 在 §7.8.1 投影表中为新增论证图/知识边类型登记传播方向与触发事件；闭包只输出派生标记，不得写回状态、置信度或档位（K63/K64）
- **新收件箱来源类型：** 在 `intake_inbox.received_via` 枚举中扩展（当前：conversation / upload / paste / link）；仅 staging 登记，编译与锚定仍只走新文档 Turn 的 L0/L1（K67）
- **提深请求与控制信号：** 在 `depth_raise_request` 字段与 §7.5.5 规则控制器结构信号集合中扩展；只允许提高推理深度（K65），结构信号集合的扩展不得引入模型自评或自然语言输入（K66）
- **新 provenance 类（v3.8，v3.9 收紧）：** 在 `claim.provenance_class` 枚举中扩展（当前：observed / computed / inferred / hypothesized）；新类必须明确其产生方式，**不授予证据资格**，且与 K68 的完整支持证明判定如何衔接（K60/K68）。`computed` 仍为派生结论，参与 `reasoning_step` 支持链，不得仅凭 `replay_log` 越级充当证据。
- **调度与评测口径（v3.8，v3.9 收紧）：** 在 §7.5.5 规则控制器的经济条件 / 鲁棒条件配置中调整阈值；参数变更必须保持 K66 结构信号输入集合不变，且调度开销低于其省下的计算。评测指标（§9.7）中 CPC 必须使用同币种、overthinking 必须给出固定标注/回放协议、ECE 仅在具备独立校准前提时计算；**不预设未经标定的硬阈值**。
- **世界知识分层与来源域（v3.10）：** 在 `world_tier` 枚举（当前：W1 / W2 / W3）与 `source_domain` 枚举（当前：deterministic_tool / public_standard / authoritative_reference / common_knowledge / expert_curated）中扩展；新枚举值必须同时登记其判定口径、`required_source_ref` 与档位封顶映射（K69/K71），`tier_set_by` 不得为 `llm`。
- **外部前提节点（v3.10）：** 论证图 `kind` 枚举新增第七类节点 `external_premise`（当前七类节点、七类边）；只能经 `premise` 边参与推理步且必须绑定 `world_ref`，不得成为 `evidence`、不得作为 `supports` 起点、不得进入 `citations`（K71）。
- **世界引用字段（v3.10）：** 回答结构新增 `world_citations` 平行数组（`entry_id` + `world_tier` + `source_domain` + `source_ref`），与 `citations` 分轨；只能由运行时按注册表条目填充，模型不得自填元数据（K70）。
- **世界—文档冲突边（v3.10）：** 在论证图 / Knowledge Store 冲突边类型中新增 `world_conflict`；不自动选边、`resolved_by ≠ model`，未消解时进 `review_queue` 并产出 `world_conflict_unresolved` 缺口（K72，沿用 K40）。
- **多租户基座与覆盖层（v3.11）：** Knowledge Store 新增 `base/` + `overlay/{user_id}/` 双层结构；`resolve_layered()` 双层视图投影；overlay 只能扩展 / 冲突登记 base、不得改写；覆盖层之间隔离（K74/K75）；基座升级时增量重检测（K77）；overlay → base 提升走审核通道（K78）。
- **多维检索索引层（v3.12 草案）：** 在统一论证图之上构建四个物理投影索引（时序 / 语义 / 因果 / 缺口）；检索走“种子定位 → 因果闭包 → 跨索引联合”三步算法；索引是派生物、可从 Knowledge Store 完全重建（K79）；骨架剪枝保持因果可达性（K81）；衰减不改证据与档位（K82）。

---

## 13. 与 Transformer / GatedDeltaNet 的最终映射

| Transformer / GatedDeltaNet | KT | 成立条件 | 失效风险 |
|---|---|---|---|
| 位置编码 | span + section + doc_hash | 位置即证据本体 | 位置丢失 = 证据丢失 |
| Multi-head attn（6 头） | 六类异构视图抽取 | 跨源跨范式（K22/K24） | 同源同错 |
| concat + 投影 | 视图合并/裁决 | 裁判≠生成者 | 自我确认 |
| FFN 升/降维 | 候选保留 → Agent 查询 → 裁决塌缩 | 宽度守恒（K19）+ Agent 只读（K28） | 过早塌缩 / Agent 越权 |
| **GatedDeltaNet 门控** | **每层 Gate 控制处理深度** | **所有路径经同一层栈** | **门控配置错误 = 该层产物不可靠** |
| **Delta rule 选择性记忆** | **残差流 + 只增不改** | **每层只加不换** | **历史被覆盖** |
| 残差流 | 锚点 + 累积产物 | 主干约束 | 静默丢失 |
| LayerNorm | 层间契约校验 | 每层出口过校验 | 裸传错误 |
| prefill/KV cache | L0+L1 物化（冻结基座）；L2–L6 为可重算派生（§5.5） | 基座冻结、不可重算（K21）；派生层按 Turn 追加并允许重算 | 静默重抽 / 把推断冻结成证据 |
| 动态深度 | Gate Vector + 条件激活 | 意图分类准确 | 错误路由 |
| Early exit | 能力位图 + 负向声明 | absence ≠ evidence | 误读缺失 |
| Attention mask | 权威分级 + 门控屏蔽 | 低权威不覆盖高权威 | 权威倒挂 |
| **Toolformer / Tool-use** | **FFN 嵌入 Agent 查询** | **Agent 只读 + 可审计** | **Agent 越权写入** |
| **Attention to Gaps** | **已知无知驱动探索性推理（Path F）** | **负向声明 + 未解决冲突 → 假设生成 → 回流验证（K45–K47）** | **假设泄漏到 default 视图** |
| **Test-time compute / 自适应深度** | **Thinking Mode（Path G）查询期内循环前向** | **规则化终止（K52）+ 临时轨迹隔离（K51）** | **自我强化循环 / 成本失控** |
| **论证聚合（AND/OR 闭包）** | **论证图层：推理步节点 + 六档档位判定（§7.6）** | **推理步独立（K55）+ 档位只算不写（K56）+ 缺口可解释（K59）** | **claim→claim 直连混淆证据与推理 / 循环论证充气 / 档位被当成真值** |
| **Working Memory / Scratchpad** | **会话级临时状态（§7.7）** | **跨查询指代与上下文、会话结束销毁（K61/K62）** | **对话被当作证据 / 临时态入账** |
| **依赖传播（DAG invalidation）** | **论证图失效闭包投影（§7.8）** | **多跳传播 + 只标受影响不写回（K63/K64）** | **漏标 2 跳依赖 / 闭包改写状态与档位** |
| **门控单调性（只升不降）** | **深度只升不降（§2.6）** | **Router 确定性基准门控 + 结构化 `depth_raise_request` 取 max（K65）** | **自然语言/模型自评/会话约束把核查降级** |
| **输入校验（Input validation）** | **证据收件箱 `intake_inbox` + 会话级 `unverified_assertions`（§7.7.7）** | **新材料先入箱、经新文档 Turn 的 L0/L1 抽取锚定才成 claim；口头说法 `can_invalidate=false`（K67）** | **对话材料未编译即当证据 / 口头说法使旧节点失效** |

**映射表补充说明：** prefill/KV cache 仅对应 L0+L1 源级物化（冻结不可重算，K21），L2–L6 为 query/context 相关可重算派生（§5.5）。论证图层是 L1/L3/L5 派生结构 + 查询期确定性判定器，非新一层、不改门控（K56）；会话级临时状态非知识（K62）；失效闭包为派生信号非状态机（K64）；"文件是真相"= 抽取忠实（K1/K5/K23），不承诺文档内容为真（§0.5）；对话新材料经 `intake_inbox` → 新文档 Turn 才生成 claim（K67）。

### v3.1 → v3.2

| 变更项 | v3.1 | v3.2 | 理由 |
|---|---|---|---|
| 探索性推理（Path F） | 无 | 完整四步流程：Gap Harvest → 假设生成 → 一致性检查 → 探索报告 | 以"已知无知"驱动创造性推理，形成认知闭环 |
| 门控模板 | 5 个（A–E） | 6 个（A–F） | Path F 门控 `[1.0, 0.3, 0.5, 0.5, 0.3, 0.8, 0.3]` |
| Router 信号 | 6 个意图信号 | + `is_exploratory` | 支持用户主动请求和周期性触发 |
| 查询路径 | 5 类 | 6 类（+ Exploratory Reasoning） | 新增探索性推理查询类型 |
| 不变量数量 | K1–K44（44 条） | K1–K47（47 条，新增 3 条） | K45 假设不进 default 视图 / K46 假设带约束标注 / K47 假设一致性必检 |
| 校准指标 | 9 项 | + 6 项探索性推理指标 | 空白收割覆盖率、假设通过率、接受率、填补率、冲突率 |
| 部署阶段 | Phase 1–4 | + Phase 5（探索性推理） | 依赖 Phase 3+（L5 冲突检测 + 完整 Knowledge Store） |
| 扩展点 | 6 个 | + 3 个（假设类型、Gap 类型、调度配置） | Path F 的可扩展维度 |
| 回答约束 | 8 条 | + 3 条探索性推理约束 | 假设 `content_type=hypothesis`、`gap_ref` 必填、一致性必检 |
| Transformer 映射 | 12 行 | + "Attention to Gaps" | 已知无知 → 假设生成 → 回流验证 |

### v3.2 → v3.3

| 变更项 | v3.2 | v3.3 | 理由 |
|---|---|---|---|
| LLM 调用治理 | 调用位置散落在各层描述中 | 新增 §3.4：调用点白名单 C1–C10（§3.4.1）+ 统一约束 9 条（§3.4.2）+ 禁用清单（§3.4.3） | 把"LLM 在哪儿被调用、做什么、受什么约束"集中到一处，可审计、可检查 |
| 不变量数量 | K1–K47（47 条） | K1–K50（50 条，新增 3 条） | K48 调用白名单 / K49 调用可审计与角色隔离 / K50 输出不得越权 |
| Agent 查询阈值 | §3 写 Gate ≥ 0.5，§3.2 写 Gate ≥ 0.3 | 统一为 Gate ≥ 0.5（§3.2 修正，与 §3 一致） | 消除同一文档内的阈值冲突 |
| Agent 的 LLM 边界 | 未说明 Agent 查询是否可调用 LLM | §3.4 C10：Agent 若由 LLM 驱动只允许只读检索、只追加 evidence、不得裁决、不得绕过 LayerNorm | 关闭"Agent 是否属于 LLM 调用"的模糊地带（K28/K29/K48/K50） |
| 术语表 | 无"底座 LLM / 裁判≠生成者 / 调用点"条目 | §0.4 新增 3 条术语 | 术语与 §3.4 的 C1–C10 编号对齐 |
| 各层交叉引用 | 无 | §0.2、§2.1、§3.1、§3.2、§4 L0/L5、§7.1/§7.2/§7.4、§9.2、§11.1 均标注对应 C 编号或禁用说明 | 保证正文与 §3.4 单一事实源一致 |

### v3.3 → v3.4

| 变更项 | v3.3 | v3.4 | 理由 |
|---|---|---|---|
| 思考模式 | 无（单次前向出答案） | 新增 Path G + §7.5：查询期多轮内循环，思考步作为临时 inner turn 回流 L0 与统一层栈，规则化终止后由 C8 输出最终答案 | 应对单次前向不足以回答的复杂查询（多跳、覆盖不足、未解冲突） |
| LLM 调用白名单 | C1–C10 | C1–C12（+ C11 思考步生成 / C12 思考步校验） | 思考步的生成与校验需在 §3.4 登记并受统一约束 |
| 统一约束 | 9 条 | 10 条（+ 思考步临时性） | C11/C12 产出只存在于查询期临时 `thought_trace` |
| 禁用清单 | — | + 思考循环终止判定交给 LLM；思考轨迹升格为证据或写入正式知识 | 终止必须可审计可复现；铁律 1 |
| 不变量数量 | K1–K50（50 条） | K1–K54（54 条，新增 4 条） | K51 轨迹临时隔离 / K52 循环必终止 / K53 依据标注与答案接地 / K54 生成校验角色隔离 |
| Router 信号 | 7 个 | + `needs_thinking` | 用可计算信号触发 Path G，禁止 LLM 决定（K48/K52） |
| 门控模板 | 6 个（A–F） | 7 个（A–G） | Path G 每轮门控 `[1.0, 0.3, 0.5, 0.8, 0.3, 0.6, 0.3]` |
| L0 / Turn 生命周期 | Turn 只来自源文档/查询 | L0 接收 `doc_type=thought_trace` 的临时 inner turn（`turn_inner_*`、`origin=thinking`、`ephemeral=true`），不执行 Commit | 思考轨迹需经统一层栈但不进入发布流程（K51） |
| 查询运行时 | §7.1–§7.4 | §7.1 增加 Path G 分支；§7.2 增加 K51–K54 回答约束；新增 §7.5 | 查询期思考的流程、数据结构与 Path F 边界 |
| 术语表 | 无思考模式相关条目 | §0.4 新增 Thinking Mode / Thought Trace / Inner Turn 三条 | 术语与 §7.5 对齐 |
| 部署阶段 | Phase 1–5 | + Phase 6（思考模式） | 依赖 Phase 3+（L5 一致性 + 完整 Knowledge Store + Query Runtime） |
| 扩展点 | 9 个 | + 2 个（思考步类型、思考控制器策略） | Path G 的可扩展维度 |
| Transformer 映射 | 含 Attention to Gaps | + "Test-time compute / 自适应深度" | 查询期内循环前向对应 test-time compute |
| 冻结基座 vs 可重算派生 | §5 仅描述 Turn 级 append-only；§13 仅列「prefill → L0+L1」 | 新增 §5.5：冻结基座（L0+L1，源级物化）与可重算派生（L2–L6，派生编译产物）两级冻结策略；§13 映射行与说明同步 | 解释为何只有 L0+L1 物化，同时明确 L2–L5 高层知识仍落库为派生记录 |

### v3.4 → v3.5

| 变更项 | v3.4 | v3.5 | 理由 |
|---|---|---|---|
| 论证图层 | 无（L3 `argument_structures` 仅占位；结论推出结论只走 L3 四条确定性推理与 Path G） | 新增 §7.6 论证图层（Argument Graph）：六类节点（claim / reasoning_step / evidence / assumption / rebuttal / question）+ 七类边（premise / concludes / supports / attacks / depends_on / supersedes / blocks）+ 六档档位（closed / supported / assumed / open / conflicted / retracted）+ `assess(claim_id, view)` 确定性闭包 + 缺口清单；不是新的一层，不改门控向量、不新增模板、不新增 LLM 调用 | 把“怎么从一个结论推出另一个结论”显式化：推理步独立于证据，推理链可审计，论证档位可解释 |
| 对源讨论的修正 | 源讨论写“七节点七边”但只列六类节点；未定义 `conflicted` 产出规则；未处理环 | 落稿为六类节点 + 七类边；`conflicted` 明确定义为“未消解反驳且攻击档位 ≥ 支持档位”；环用最小不动点处理（纯环停留 `open` + `circular_support`） | 修正规范不一致与论证漏洞，防止循环论证充气 |
| L3 产出 | `"argument_structures": [...]` 占位 | `"argument_graph": {...}`（graph_id / turn_id / claimset_hash_binding / nodes / edges）；每条 `inferred_relations` 展开为 `reasoning_step` + `premise*` + `concludes`；`supports` 只从 evidence 出发 | 推理步独立成节点（K55），论证图成为可查询的派生结构 |
| L5 联动 | 冲突边仅用于状态与队列 | `contradiction` / 低权威 `challenge` → `rebuttal` + `attacks`；未解反驳参与档位判定；`supersession` → 被取代前提移除（K58） | 反驳与取代进入论证聚合语义 |
| 聚合语义 | 无 | OR 取最大 / AND 取最小；未验证假设与未解决问题封顶 `assumed`；未消解反驳判 `conflicted` 或降一级；被取代前提移除；`retracted` 终态 | 为六档档位提供唯一、可复现的判定规则（K58） |
| 缺口清单 | 无 | `assess()` 输出 `(grade, gaps, trace)`；非 `closed` 档位 gaps 必填（type + target）；缺口回流 Path F `gap_ref` 与 `review_queue` | 缺口可解释、可回流（K59、K46、K8/K37） |
| 不变量数量 | K1–K54（54 条） | K1–K60（60 条，新增 6 条） | K55 推理步独立 / K56 档位只算不写 / K57 最小不动点 / K58 聚合与反驳语义 / K59 缺口必填 / K60 派生边界 |
| LLM 治理 | 白名单 C1–C12；禁用清单不含论证判定 | 白名单不变（C1–C12）；统一约束第 6 条补 `argument_grade`；禁用清单新增“论证档位判定 / 闭包检查（`assess`）”；K48 禁用位置 + `argument_grade, argument_closure` | 档位必须确定性、可复现、可审计（K56/K57/K48） |
| Router 信号 | 8 个 | + `is_argument_query` | 用可计算关键词信号路由到论证评估分支（不新增门控模板） |
| 查询路径与回答约束 | §7.1–§7.5 | §7.1 增加 Argument Assessment 分支（`assess()` 读已编译论证图）；§7.2 增加 4 条论证回答约束（增补 grade/gaps 必附、premises 链、not_compiled 声明、档位不写回） | 论证评估在查询期只读进行，回答按档位措辞表 |
| Knowledge Store / Turn | §5.1 无 arguments/；§5.5 派生产物不含论证图；§6.2 元数据无论证计数 | §5.1 新增 `arguments/{graph_id}.json`；§5.5 派生产物新增 `argument_graph`；§6.2 L3 执行行与 compilation 新增 `argument_graph_nodes` / `argument_graph_edges` | 论证图属可重算派生、按 Turn 追加（K60/K21） |
| 术语表 | 无 Argument Graph / Argument Grade / Reasoning Step / Gap List | §0.4 新增 4 条术语 | 术语与 §7.6 对齐 |
| 部署阶段 | Phase 1–6 | + Phase 7（论证图层） | 依赖 Phase 2+（L3 论证图编译）、Phase 3+（L5 冲突/反驳边） |
| 扩展点 | 11 个 | + 3 个（论证节点类型、论证边类型、缺口类型/档位策略） | 论证图的可扩展维度 |
| Transformer 映射 | 含 Test-time compute | + “论证聚合（AND/OR 闭包）”行 + “论证图层不是新的一层”说明 | 论证图层是 L1/L3/L5 派生结构 + 查询期确定性判定器 |

### v3.5 → v3.6

| 变更项 | v3.5 | v3.6 | 理由 |
|---|---|---|---|
| 会话级临时状态 | 查询之间无跨查询上下文（仅 Path G 单次查询 `thought_trace`，K51） | 新增 §7.7：`origin=session`、`ephemeral=true`、`session_id`、TTL；`resolved_references` / `provisional_items` / `open_questions` / `user_session_constraints`；会话结束销毁 | 支持同会话跨查询指代消解与上下文延续，同时守住“对话不是证据” |
| 会话→知识通道 | 未明确 | 仅两条：显式归档文档 → 新 Turn（Path B）；Path F 假设 → 一致性检查 + 人工审核 → 新 Turn（`hypothesis_verified`）；禁止对话原话生成 `verbatim` claim | 单一写入通道，防止会话污染知识库（K62） |
| 论证图与失效闭包衔接 | K44 仅覆盖 `{supports,contradicts,supersedes,prerequisite,sequence,consequence}`；论证图边未纳入；`premise_superseded_removed` 与闭包未关联 | 新增 §7.8 投影：`premise` / `concludes` / `depends_on`（反向）/ `attacks` / `blocks` / `supersedes` 映射为传播方向与触发事件；§7.6.3 规则 3 与 §7.6.5 同步衔接 | 上游变更可沿论证链多跳传播；消除论证图边闭包盲区（K63） |
| K44 修订 | `dep.status == "stale"`（与 K42 状态枚举冲突） | 闭包边集扩为 canonical ∪ 论证图投影；标记改为派生标记 `stale` / `affected_by_upstream_change`，不写 `claim.status` / `claim.confidence` / 档位 | 消除 `stale` 伪造 K42 状态的语义冲突（K64） |
| 失效闭包语义 | 仅标 stale | 只算不写（`derived_only`）；`premise_superseded_removed`、`evidence_expired` 与闭包受影响集合同源；闭包记录 append-only | 与 K42/K56/K21 一致 |
| 不变量数量 | K1–K60（60 条） | K1–K64（64 条，新增 4 条） | K61 会话状态隔离 / K62 会话→知识唯一通道 / K63 闭包覆盖论证图边 / K64 闭包只算不写 |
| 查询路径与回答约束 | §7.1 论证评估分支；§7.2 论证约束 | §7.1 Query Input 增加 `session_state` 指代消解（只读）与 Session Context 分支；§7.2 新增 4 条约束（会话态非证据、对话不入知识、闭包只标受影响、会话态不得降低门控/禁自评分） | 把会话级临时状态与闭包投影落到查询路径和回答约束 |
| L3 / §7.6 交叉引用 | `depends_on` 无闭包方向说明；§7.6.3 规则 3 未提闭包 | `depends_on` 注明 dependent → upstream、闭包反向传播；§7.6.3 规则 3、§7.6.4 注释、§7.6.5 增加衔接说明 | 论证图与闭包单一语义 |
| 术语表 | 无 Session State / 失效闭包投影 | §0.4 新增 2 条 | 术语与 §7.7/§7.8 对齐 |
| 铁律 1 / 映射表 | 未显式覆盖会话态 | §0.2 铁律 1 补会话级临时状态非证据；§0.1 映射表 +2 行 | 统一叙述 |
| 部署阶段 | Phase 1–7 | + Phase 8（会话级临时状态 + 论证图失效闭包投影） | 依赖 Phase 7 + Phase 3+ |
| 扩展点 | 14 个 | + 2 个（会话状态字段、失效闭包投影规则） | §7.7/§7.8 的可扩展维度 |
| Transformer 映射 | 含论证聚合行 | + Working Memory / Scratchpad、依赖传播（DAG invalidation）两行 + 两段说明 | 查询时会话工作记忆与派生失效传播的对应 |
| 对讨论的取舍 | 评估结论：不采纳对话直写图谱/改置信度/自动晋升 | 采纳查询会话级 ephemeral 状态与结构信号剪枝；不采纳对话直写图谱、节点原地覆盖、置信度写回、模型自评分剪枝（§11.2） | 守住铁律 1/3 与 K48/K56/K61/K62 |

### v3.6 → v3.7

| 变更项 | v3.6 | v3.7 | 理由 |
|---|---|---|---|
| 输入文档定位与 claim 分层 | "文件是真相"未区分抽取忠实性与内容可信性；claim 分层维度散落各层 | 新增 §0.5：明确 KT 不保证输入文档为真，只保证"文档说了什么"的忠实记录（K1/K5/K23）；按 `content_type` / `modality`+`qualifier` / hedge+语用 / `status` / 来源元数据 / 冲突登记 / 论证档位下界分层治理；四个治理动作（不当 oracle、不确定性显式化、冲突登记、低公信降格）；§0.2 铁律 2 措辞修订；L1 claim 示例补 `status` | 回答"怎么保证输入文档正确"：抽取保真 ≠ 内容为真；不同 claim 按来源与证据强度区别对待 |
| 深度只升不降 | Router 禁用 LLM，但未显式约束模型/自然语言不得降低核查深度 | 新增 §2.6：`base_gate` 仅由确定性 Router 信号 + 模板 + 阈值配置得出；模型只能提交结构化 `depth_raise_request`，`effective_gate` 逐层取 `max`；自然语言/会话约束/模型自评分不得降门控或改用更浅 Path；§2.2 Path G 终止行同步结构信号输入 | 把"模型只能申请加深，不能靠'这不重要'降级"写成显式控制面约束（K65） |
| Path G 结构信号规则控制器 | 规则化终止已存在，但剪枝/继续依据未集中定义 | 新增 §7.5.5：以 `assess()` 档位、缺口数、冲突计数（仅已编译论证图）、`capability_bitmap`、闭包 `stale` 为结构输入；给出确定性控制规则与 `controller_step()`；模型自评/C12 全局意见仅审计参考；不改变 `assess()` 只面向已编译论证图的边界（未编译 → `unassessed/not_compiled`，不伪造档位）；§7.5.1 步骤 5 同步 | 剪枝优先结构信号，自评只作参考，不作剪枝依据（K66） |
| 对话新材料入口 | 会话升格仅写两条通道，未定义"对话中新材料"的暂存与生命周期 | 新增 §7.7.7：`intake_inbox`（staging，Knowledge Store 之外，字段 `intake_id` / `received_via` / `source_meta` / `status` / `linked_turn_id`）；状态 `pending_compile → compiling → compiled / rejected`；仅 `compiled`（新文档 Turn 的 L0/L1 抽取锚定后）才生成 claim；口头说法只记 `session_state.unverified_assertions`（`verified=false`、`can_invalidate=false`、`session_only=true`） | 对话新材料不等于证据：未编译不得使旧节点失效或生成反驳边；口头说法不得触发 K44 闭包（K67） |
| §7.7 会话状态与通道修订 | `session_state` 无口头断言字段；通道 A 仅"归档文档"；K62 未覆盖口头断言越权 | `session_state` 新增 `unverified_assertions`；§7.7.1 内容列表同步；§7.7.3 生命周期区分口头断言（仅记 `unverified_assertions`）与上传/粘贴新材料（入 `intake_inbox` → 新文档 Turn Path B → L0/L1 → claim）；§7.7.4 通道 A 纳入上传/粘贴新材料并注明"入箱 ≠ 证据"；§7.7.5 明确 `unverified_assertions` 非结构信号；K62 判定/反例/期望报错补口头断言越权 | 把对话入口与既有会话状态、两条通道对齐，消除"口头断言可写成 clarification / 直接生成反驳"的歧义 |
| 不变量数量 | K1–K64（64 条） | K1–K67（67 条，新增 3 条） | K65 深度只升不降 / K66 结构信号剪枝 / K67 对话新材料入口隔离 |
| 术语表 | 无抽取忠实性/内容可信性、深度只升不降、Unverified Assertion、Intake Inbox | §0.4 新增 4 条 | 术语与 §0.5 / §2.6 / §7.7.7 对齐 |
| 部署阶段 | Phase 1–8 | + Phase 9（控制面与输入入口加固） | 依赖 Phase 1+、Phase 6+、Phase 8+ |
| 扩展点 | 16 个 | + 2 类（收件箱来源类型、提深请求与控制信号），并更新会话状态字段列表 | §0.5/§2.6/§7.5.5/§7.7.7 的可扩展维度 |
| Transformer 映射 | 含失效闭包行 | + 门控单调性、输入校验两行 + "文件是真相"与"对话新材料不是即席证据"两段说明 | 控制面与输入侧对应的结构隐喻 |
| 对讨论的取舍 | — | 采纳输入分层、深度只升不降、结构信号剪枝、对话新材料入口隔离；不采纳"把上传/口头材料直接当证据""用自然语言或自评降级/剪枝""把输入文档当真值 oracle"（§11.2） | 守住铁律 1 与 K1/K48/K62/K65/K66/K67 |

### v3.7 → v3.8（ABACUS-1 借鉴审查）

| 变更项 | v3.7 | v3.8 | 理由 |
|---|---|---|---|
| provenance 分类（§0.5 / §7.6.2） | 分层维度未显式区分"确定性代码运算产物"与"源文档抽取产物" | 新增 `provenance_class ∈ {observed, computed, inferred, hypothesized}`；`computed` 作为 `evidence` 必须附 `replay_log` + 输入指纹，否则降级为 `inferred`；`hypothesized` 不得作 `evidence`（K45/K60） | 借鉴 ABACUS-1"确定性操作走沙箱，结果直接写入确定性轨"；KT 的 L1/L3 既有确定性计算能力，但其产物需要与源文档锚定产物同等可重放、可审计 |
| 答案级证据纪律（§0.5 / §10 K68） | 分层作用到单条 claim，但无回答级天花板 | 新增不变量 K68：回答的最终结论或 `thought_summary`，若其论证支持链中没有任何 `evidence` 节点（`provenance ∈ {observed, computed}`），不得以断言语气输出，只能措辞为条件/假设/未成立，必须附缺口清单（K59） | 借鉴 ABACUS-1"仅由 imagined 支撑的节点不得提交为最终答案"，但采用基于论证图结构的定性规则而非 `p_cap=0.6` 式的数值天花板（数值天花板缺校准依据、易被弱证据绕过） |
| 双条件停机（§7.5.5） | "支持充分即收敛" 为单一条件（`coverage_met` + `grade ∈ {supported, closed}`） | 拆分为经济条件（`coverage_delta` / `added_citations` / 成本预算）+ 鲁棒条件（`conflict_count == 0`、`source_authority` 下界、无 `stale` 依赖），缺一返回 `undecidable` + 当前分布摘要，转 Path E 或登记为 `open_question`；`controller_step()` 伪代码同步 | 借鉴 ABACUS-1"经济条件 + 鲁棒条件"双保险；代理量全部来自 §7.5.5 结构信号（K66），不依赖学习型 EIG 估计器（违反 K48/K66） |
| 调度信号成本原则（§7.5.5 / §9.7） | 规则控制器设计原则未显式要求"调度信号比省下的计算便宜" | 显式写入：控制器每一次调度判断本身必须是比它省下或避免的计算更便宜的确定性步骤；不得为决定调度而引入新 LLM 调用、全图重算或近似档位推断；所有调度代理量从已有结构字段直接读取 | 借鉴 ABACUS-1"铁律：调度信号必须比它省下的计算更便宜"，与 K66 结构信号剪枝、K65 深度只升不降对齐 |
| 评测指标（§9.7） | 校准指标以锚点保真、门控准确率、跨范式分歧率、假设通过率为主 | 新增四项：`cost-per-correct`（每正确答案端到端成本）、`overthinking ratio`（Path G 实际轮数 / 最小必要轮数）、`ECE@path`（路径级校准误差，不假设逐步置信度独立相乘）、`调度信号成本`（规则控制器开销 vs 避免的计算） | 借鉴 ABACUS-1 评测口径；不替代既有校准体系 |
| 不变量数量 | K1–K67（67 条） | K1–K68（68 条，新增 1 条） | K68 答案级证据纪律 |
| 借鉴汇总 | §11.1 / §11.2 | 新增 §11.3 借鉴 ABACUS-1 的取舍；§11.2 同步登记四条拒绝项（学习型 KL/EIG 统一货币 / 数值天花板 / 学习型 EIG 调度器 / latent 循环与三值 FFN） | 把"吸收什么 / 拒绝什么"写到单一事实源 |
| 部署阶段 | Phase 1–9 | + Phase 10（provenance 扩展与双条件停机） | 依赖 Phase 7+（论证图 assess）、Phase 9+（输入分层与规则控制器） |
| 扩展点 | 18 个 | + 2 个（provenance 类、双条件停机阈值） | §0.5 / §7.5.5 / §7.6.2 的可扩展维度 |
| 拒绝照搬的部分 | — | 学习型 KL/EIG 统一货币（KT 档位是序数下界不是概率，映射为概率会混用 aleatoric / epistemic）；固定数值天花板 `p_cap=0.6`（缺校准依据、易被绕过）；学习型 EIG 估计器作为在线调度输入（不可审计、可被操纵，违反 K48/K66）；latent 循环 / 三值 FFN / 无解码 readout / 双轨先验-后验（KT 是符号编译架构，没有对应载体） | 守住 K48/K56/K66 与 KT 的层级模型 |

### v3.8 → v3.9（核心语义收紧与边界修复）

| 变更项 | v3.8 | v3.9 | 理由 |
|---|---|---|---|
| provenance 语义（§0.5） | `observed`/`computed` 都允许成为 `evidence` 节点，`computed` 带 `replay_log` + 输入指纹即可 | provenance 描述产生方式，**不授予证据资格**；`computed` 仍属派生结论，以 `reasoning_step` 与 `premises` 参与支持链，重放只证明"给定输入按该规则得到该输出"，不证明输入为真；`hypothesized` 不得进入论证图作为 `assumption` 或 `evidence`，须经审核形成新 Turn 后按实际来源参与派生推理 | 恢复证据与派生边界：计算可重放 ≠ 计算结论成为直接证据；防止重放记录越级持证 |
| 答案级证据纪律 K68（§0.5/§10 K68） | "支持链中存在任意 `evidence` 节点"作为必要条件 | 校验**回答所采用的完整支持证明**：原文摘录可用 L1 claim + 锚点；派生结论 AND 支持的全部必需前提必须有相应有效依据，OR 至少一条完整路径；假设/缺口/冲突必须传播到措辞 | 从必要条件收紧到完整支持证明，防止"挂一条无关证据绕过天花板" |
| AND 前提失效语义（§7.6.3/K58） | 失效前提从支持集移除，剩余前提为空时退化为 `open` | AND 必需前提不可缩小：任一失效使整条 AND 路径失效，产生 `premise_superseded_removed` / `premise_withdrawn` / `premise_expired` 缺口；OR 独立路径不受影响；新前提替换必须形成新推理步/新 Turn | "A∧B⇒C，B 失效"不得缩成"A⇒C"；保持原推理规则的语义完整性 |
| 论证闭包与档位投影（§7.6.3/§7.6.4/K57/K58） | 先单调提升、再逐条 rebuttal 降级；闭包与档位投影混合 | 先固定 `current_view` 与评估时点，先验证证据与前提，再分别计算支持强度与攻击/阻断事实，**最后一次性投影为六档**；未消解反驳**统一聚合**后与未降级的基支持值比较，不按遍历次数重复降级；纯环不自举；排序只用于使 trace 稳定 | 消除 rebuttal 枚举顺序敏感性；防止证据过期后闭包保留高档位 |
| `assess()` 返回值（§7.6.4） | L3 未编译返回 `("open", [not_compiled], ...)` | 返回 `AssessResult(availability, grade, gaps, trace)`；图未编译时 `availability=not_compiled`、`grade=null`、`gaps=[not_compiled]`，这是可用性字段，不是第七档 | 区分"未评估"与"评估后无支持"；不伪造 `open` 档位 |
| 停机、档位与回答资格分离（§7.5.5/K52/K66） | 双条件停机：经济条件 + 鲁棒条件，缺一返回 `undecidable` + `current_distribution`；经济/鲁棒条件会强设 `assumed`/`open` 档位 | 三件事分开：调度判断只决定是否继续计算；档位只由 `assess()` 产生；回答资格由证据链、档位、缺口与冲突约束决定。沿用 K52 已有 `stop_reason` 枚举：`coverage_met / max_rounds / budget_exhausted / no_progress / unresolved_conflict`，**不新增** `undecidable_*`；经济/鲁棒条件不降级档位；`current_distribution` 改为 `evidence_snapshot` + `gaps` | 预算耗尽不能证明结论；调度不改档位；控制面不引入未登记的 stop_reason |
| 调度成本原则（§7.5.5） | 调度信号必须比省下的计算便宜 | 调度阶段可复用与 `view_version`/评估时点匹配的已有 `assess()` 结果；必要的 `assess()` 重算属于查询评估阶段、计入预算；重算未完成时不得沿用失效档位，也不因缓存暂缺判论点无支持 | 调和"廉价调度"与"陈旧结论先重算"的矛盾 |
| 门控合并（§2.6/K65） | `effective_gate(base_gate, raise_request)`，C11 raise 与 K65 禁止 llm 来源存在措辞冲突 | `effective_gate(base_gate, selected_gate, validated_raise)`；同一执行内逐维 `max(current_gate, selected_gate, validated_raise)`；允许经校验、受预算约束的 C11 结构化提深申请，禁止自然语言、模型自评分直接控制或降低门控；新查询从自身基准重新建立门控 | 解决 K65 与 §2.6 的合同矛盾；明确一次执行内的门控单调性 |
| 治理事件与历史视图（§0.5/§5.1/§5.2/§7.6.3/L5/L6/§10 K42） | K42 约束状态转移"单调不可回退" | claim 保存创建时内容与初始状态，后续核验、争议、撤回、取代和 patch 作为**追加治理记录**（append-only，存入 `governance/`），`effective_status` 在固定 `view_version`/评估时点投影；K42 改为"合法状态转移与终态不可回退"，不是五个状态的强弱排序；历史视图不读取未来事件 | 统一不可变 claim 与状态变化的合同；verified 必须有核验记录与范围声明；抽取/重放通过不证明现实真 |
| 评测口径（§9.7） | `cost-per-correct` 混合延迟/token/调用数/轮数与正确判定；`overthinking ratio` 阈值 `< 2.0`；`ECE@path` 阈值 `< 0.05` | CPC 使用**同币种总成本 / 正确回答数**（含失败、拒答、重试），延迟/token/调用数**分别报告**，另报正确率与覆盖率；零正确回答时不报告 CPC=0。overthinking 参考轮数由**固定标注/回放协议**给出，零参考时比例不定义、改报额外轮数。ECE 仅在存在独立校准的答案正确概率与外部标签时计算；不得把六档映射成概率；无概率输出或外部标签时标为不适用；**不预设未经标定的硬阈值** | 量纲一致性；档位是序数下界不是概率（K56）；阈值需独立校准 |
| 查询路径（§7.1，复核确认，正文沿用） | §7.1 已含 D-like / C-like 只读查询分支，路由描述集中在文档项 B/C/D 与查询项 A/E/F/G | 复核确认保留既有查询分支：Simple Fact A、Structural Query D-like、Compliance Query C-like、Conflict E、跨文档、Exploratory F、Argument Assessment、Thinking G；D-like/C-like 是只读查询分支，不等同于文档编译 C/D，也不必触发 Path G（§7.1 正文未改动） | 避免把结构/合规查询误判为必须进入思考模式 |
| 输入项分流（§2.1/§2.6/§7.7.3/§7.7.7） | §7.7.7 已分别规定上传入 `intake_inbox` 与口头入 `unverified_assertions`，但未明示同轮混合输入按项分流 | 同轮混合输入**按项处理**：文件入 `intake_inbox` → 文档 Turn，口头部分留在 `unverified_assertions`；后者可关联 `intake_id` 作为核查提示，不能成为文件的内容或证据；不新增第三条入知通道（§7.7.7 补充对应说明） | 与"对话不是证据"边界对齐 |

> 注：标注“复核确认，正文沿用”的行，其语义在 v3.8（或更早）正文中已存在，v3.9 未重写对应正文；其余各行的 v3.9 描述均有对应正文修改。

### v3.9 → v3.10（世界知识层与外部前提）

| 变更项 | v3.9 | v3.10 | 理由 |
|---|---|---|---|
| 世界知识分层（§0.5） | 输入分层仅有 `content_type` / `modality` / hedge / `status` / 来源元数据与 provenance 维度，无世界知识维度 | 新增世界知识分层维度：三层信任分级 W1–W3（deterministic / authoritative / common）与五类来源域（deterministic_tool / public_standard / authoritative_reference / common_knowledge / expert_curated）；世界条目存于 `world/` 注册表并按 `registry_version` 追加修订，不入 `claims/`、不充当 `evidence`（K69） | 理解文档所必需的公共知识需要显式来源与可信度分级，同时不破坏“文件是真相”（铁律 2） |
| C8 答案生成（§3.4） | 断言必须落在 `citations` 的文档证据上 | 放宽为“可基于 `citations` 或 `world_citations` 断言，且世界引用必须显式”（`entry_id` + `world_tier` + `source_domain` + `source_ref`）；无任何引用的成句断言不允许（K70） | 允许合法的世界知识使用，但禁止隐式引用或以“众所周知”等措辞替代出处 |
| 论证图节点（§7.6/§7.9） | 六类节点（claim / reasoning_step / evidence / assumption / rebuttal / question）+ 七类边 | 新增第七类节点 `external_premise`，必须绑定 `world_ref = world:{entry_id}@{version}`，只能经 `premise` 边参与推理步；按路径最弱 `world_tier` 封顶（W1/W2 → `supported`、W3 → `assumed`），含外部前提的路径不得判 `closed`（K71） | 世界知识只能作为外部前提，不授予证据资格；档位封顶防止常识被当作闭合证明 |
| 世界—文档冲突（§7.9） | 仅有文档间 conflict 边 | 新增 `world_conflict` 边与 `world_conflict_unresolved` 缺口；不自动选边、`resolved_by ≠ model`，文档 claim 与世界条目互不改写，进 `review_queue`（K72） | 沿用 K40 冲突不自动选边，避免世界知识自动改写文档 claim |
| W 层写治理（§7.9） | — | 注册表只增不改；写入者仅 human / `rule:deterministic_tool` / `rule:registry_import`，LLM 仅可提议；`registry_version` 与 `view_version` 正交；使用条目须记入 `world_usage_log`（K73） | 与 K21/K42 只增不改及治理记录投影一致；世界知识不改变文档视图 |
| 附属规格（§14） | 6 份附属规格，均为 v3.9.0 | 新增 `specs/world_knowledge_spec.md`（v3.10.0），共 7 份附属规格；全部规格同步升至 v3.10.0 | 世界知识语义独立成规格并与主文档同步发布 |
| 不变量数量 | K1–K68（68 条） | K1–K73（73 条，新增 5 条：K69–K73） | 世界知识分层与显式登记、显式世界引用与分轨、外部前提绑定与封顶、冲突登记不选边、注册表只增不改 |

### v3.10 → v3.11（多租户基座与覆盖层）

| 变更项 | v3.10 | v3.11 | 理由 |
|---|---|---|---|
| Knowledge Store 结构（§5） | 单一全局 Knowledge Store，一个 current_view | 分裂为共享只读基座 base/ 与用户私有覆盖层 overlay/{user_id}/；世界知识注册表 world/ 全局共享；双层视图投影 resolve_layered() | 巨量文档基座 + 多用户叠加场景需要存储分层与视图组合 |
| 编译语义（§6） | 单用户 Turn 序列 | overlay Turn ID 与 claim_id 空间隔离；overlay 编译沿用 L0–L6 全栈但落盘到 overlay/{user_id}/；overlay 不得生成 supersedes / attacks 边指向 base（K74） | 保持编译管道不变，只改落盘位置与跨层约束 |
| 视图投影（§5.3） | resolve(view_version) 单一投影 | resolve_layered(base_view_version, overlay_view_version, user_id, query_context) 双层组合；overlay 不降低 base 档位（K76） | 组合视图须保持 base 的论证完整性 |
| 基座演进（§5.2） | view_version 推进 | 基座升级时对活跃 overlay 执行增量冲突重检测，不重编译、不生成新 Turn（K77） | 基座升级不能静默破坏 overlay 的一致性 |
| 提升审核（§7.7.7 延伸） | 会话材料只经 intake_inbox 两条通道 | 新增 overlay → base 提升审核通道 promotion_queue；批准时在 base 创建新 Turn；LLM 不得裁决（K78） | overlay 知识提升到基座需要与文档编译同等的审核纪律 |
| 附属规格（§14） | 7 份附属规格，均为 v3.10.0 | 新增 specs/multi_tenant_spec.md（v3.11.0），共 8 份正式附属规格 + 1 份草案（dag_retrieval_spec.md） | 多租户语义独立成规格 |
| 不变量数量 | K1–K73（73 条） | K1–K78（78 条，新增 5 条：K74–K78） | 基座不可改写、覆盖层隔离、双层视图一致性、升级重检测、提升审核 |

### v3.11 → v3.12（Checkpoint 与恢复机制草案 + 检索不变量登记）

| 变更项 | v3.11 | v3.12 | 理由 |
|---|---|---|---|
| 检索不变量（§10） | K79–K82 仅在 dag_retrieval_spec 草案中 | 正式登记到主文档 §10（K79–K82） | 检索索引层的四条不变量需要在主文档中可引用 |
| Checkpoint 与恢复（新增） | — | 新增 checkpoint_recovery_spec（v3.13.0-draft）：版本元组检查点、系统级 / overlay 级恢复、Turn 原子性、索引重建 | append-only 存储 + 索引可重建 → 恢复 = 版本指针回退 + 中间态清理 + 索引重建 |
| 恢复不变量（§10） | K1–K78（78 条） | K1–K86（86 条，新增 K83–K86 草案：检查点完整捕获、恢复不改历史、Turn 原子性、overlay 恢复独立性） | Checkpoint 与恢复的核心安全保证 |
| 附属规格（§14） | 8 份正式 + 1 份草案 | 8 份正式 + 2 份草案（新增 checkpoint_recovery_spec v3.13.0-draft） | Checkpoint 语义独立成规格 |
| 不变量数量 | K1–K78（78 条） | K1–K86（86 条，新增 8 条：K79–K82 登记、K83–K86 草案） | 检索索引可重建/不改语义/骨架可达/衰减不写 + 检查点完整/恢复不改/原子性/隔离恢复 |

### v3.12 → v3.13（代码摄入与静态分析草案）

| 变更项 | v3.12 | v3.13 | 理由 |
|---|---|---|---|
| 代码摄入（新增） | — | 新增 code_intake_spec（v3.14.0-draft）：L0-SA 双通道、Code Claim schema、Code Turn 生命周期、blast-radius、检索融合、评估集 | 软件项目的代码是重要知识源，需要确定性抽取而非 LLM 重新推断 |
| 代码不变量（§10） | K1–K86（86 条） | K1–K91（91 条，新增 K87–K91 草案：代码确定性、scope 限定、跨模态不选边、符号去重、blast-radius 闭包） | 代码摄入的核心治理约束 |
| 附属规格（§14） | 8 份正式 + 2 份草案 | 8 份正式 + 3 份草案（新增 code_intake_spec v3.14.0-draft） | 代码摄入语义独立成规格 |
| 不变量数量 | K1–K86（86 条） | K1–K91（91 条，新增 5 条：K87–K91 草案） | 代码抽取确定性、编译器 scope、跨模态冲突、符号去重、blast-radius 闭包 |

### v3.13 → v3.15（统一摄入与代码/表格实例草案）

主文档直接整合原代码 v3.14.0-draft 和统一摄入 v3.15.0-draft，不单独发布主文档 v3.14；所有附属规格 core_version 对齐 v3.15，正式与草案状态保持分离。

| 变更项 | 原状态 | v3.15 | 理由 |
|---|---|---|---|
| 公共摄入 | 代码专用字段，表格未落规格 | 新增 structured_intake_spec，代码成为实例，表格定义完整首期契约 | 公共抽象与格式细节分层 |
| 证明与维度 | modality/C6/verified/L4.5 含歧义 | 格式、命题类别、道义模态正交；抽取/核验与 scope 分离；L5 内部影响步骤 | 保持既有层栈与证据纪律 |
| 增量与原子性 | 签名/body 粗分与文件失败隔离 | 精确 SourceBinding、按影响类型依赖、冻结 accepted/failed units 原子提交 | 不漂移、不伪装新鲜、不半发布 |
| 不变量 | K1–K91（含保留位） | K1–K94（含保留位），新增 K92–K94 并修正 K1/K5/K23/K67/K85/K87–K91 | 公共确定性、多态锚点及证明范围约束 |
| 附属规格 | 8 份正式 + 3 份草案 | 8 份正式 v3.15.0 + 4 份草案 v3.15.0-draft；全部指纹重算 | 统一核心基线，草案不等于实现 |

---

## 14. 版本变更历史（完）

### v1 → v3.1 早期演进摘要

| 版本跨度 | 核心变更 | 理由 |
|---|---|---|
| v1 → v2 | 统一层栈 + Gate 门控（取代不同 Path 走不同层子集）；Multi-View 3→6 类（+统计/结构/语用）；FFN + Agent 查询；完整校准框架 | 残差流要求所有信息可回溯；K22 需跨范式异构；层内需历史知识辅助裁决 |
| v2 → v3 | V6 + Hedge 检测（K30）；L3 显式传递推理 + Agent 闭包（K31–K33）；14 个项目逐项审查（38 借鉴点）；Recompile / Dedup Hash / Sandbox / Conflict Edge 绑定 / 反馈超时 | 防止 hedge 静默丢失；支持链式推理；避免重复造轮子 |
| v3 → v3.1 | 不变量格式升级为判定伪代码 + 反例 + 期望报错；K33→K44（+11 条，含 K38 相对时间/K39 真值隔离/K40 冲突不选边/K42 状态单调/K43 缺失语义/K44 失效闭包）；P0 Path E/K26 矛盾修复；P5 Recompile 边界明确 | M 系列三列格式更可操作；覆盖相对时间、真值隔离、状态机等 |

> 详细变更记录见前版本的主文档。v3.1 之后的完整变更表（v3.1→v3.10）保留在下方。

---

### 附属规格索引（v3.15：8 份正式 + 4 份草案）

主文档 v3.9 起采用"1 份主架构文档 + 附属规格"的结构，v3.15 起为"1 份主架构文档 + 8 份正式附属规格 + 4 份草案"：主文档保留总体架构、关键不变式（§10 为唯一权威）与版本索引；详细 schema、闭包规则、控制器细节、世界知识语义、多租户基座与评测口径由附属规格承载。附属规格版本格式为 `v<core_version>.<spec_revision>`：主文档核心架构或不变式升级时同步升级 `core_version`，仅修订附属规格自身细节时递增 `spec_revision`。主文档与附属规格语义冲突时以主文档为准；各规格的逐章索引见附录 A。

| 附属规格 | 职责 | 当前版本 | 主文档关联章节 |
|---|---|---|---|
| `specs/knowledge_store_spec.md`（Knowledge Store 规格） | L0–L6 产物字段、Claim / Document / Turn 记录、CurrentView 投影、事件与治理记录 `effective_status` 投影、Sandbox 与提交、`world/` 注册表与 `registry_version` 正交投影 | v3.15.3 | §0、§1、§4、§5、§6.2、§7.9、§10 |
| `specs/argument_graph_spec.md`（论证图规格） | 节点与边、证据资格、AND / OR 支持聚合与最小不动点、反驳 / 假设聚合、`assess()`、缺口清单与 trace、档位 → 回答措辞映射、`external_premise` 与档位封顶 | v3.15.0 | §0、§4（L3 / L5）、§5、§6、§7.6、§7.8、§7.9、§10 |
| `specs/query_runtime_spec.md`（查询运行时规格） | 查询分支、渐进式检索、`controller_step` 结构输入与确定性规则、终止条件与 `stop_reason`、回答结构与约束、`world_citations` 分轨、§4.11 检索策略与 MRI 衔接 | v3.15.3 | §0、§2、§3.4、§5、§6、§7（§7.1–§7.9）、§9.7、§10 |
| `specs/routing_controller_spec.md`（Routing 与 Controller 规格） | Router 信号、Path A–G 门控模板、多信号合并、门控合并公式、`depth_raise_request` 校验、C1–C12 白名单与禁用位置（含 C8 世界引用口径） | v3.15.2 | §0、§2、§3、§7.1、§7.4、§7.5、§7.9、§10 |
| `specs/session_and_intake_spec.md`（会话与收件箱规格） | `session_state` 生命周期与销毁、`intake_inbox` 状态流转、`unverified_assertions` 隔离、混合输入按项分流、会话 → 知识的唯一两条通道、世界注册表与会话隔离 | v3.15.2 | §0、§3.4、§4、§5、§6、§7.4、§7.6、§7.7、§7.8、§7.9、§10 |
| `specs/evaluation_spec.md`（评测与校准规格） | 分层校准（A / B / C）、对抗性输入、校准快照与黄金查询集、门控校准流程、§9.7 指标口径（含 CPC / overthinking / ECE@path / 调度信号成本）、§4.14 世界引用与外部前提评测口径 | v3.15.4 | §0、§2、§3.4、§7.5–§7.6、§7.9、§9、§10 |
| `specs/world_knowledge_spec.md`（世界知识规格） | 世界知识注册表条目 schema、三层信任分级 W1–W3 与五类来源域、登记 / 修订 / 撤回治理、`world_citations` 分轨、`external_premise` 与档位封顶、世界—文档冲突登记与失效传播、K69–K73 落地约束 | v3.15.0 | §0（§0.5）、§3.4、§7.2、§7.6、§7.8、§7.9、§10 |
| `specs/multi_tenant_spec.md`（多租户基座规格） | 双层 Knowledge Store（`base/` + `overlay/{user_id}/`）、`resolve_layered()` 双层视图投影、overlay 编译与冲突语义、基座升级增量重检测、访问控制与显式共享、overlay → base 提升审核、K74–K78 落地约束 | v3.15.1 | §0（§0.5）、§5、§6、§7、§10 |
| `specs/dag_retrieval_spec.md`（多维检索索引层规格，**草案**） | 四维投影索引模型（时序 / 语义 / 因果 / 缺口）、种子定位算法、因果闭包检索、跨索引联合查询、骨架剪枝传递归约、检索优先级衰减、多级缓存、与 `assess()` 的行接、K79–K82 落地约束 | v3.15.1-draft | §5、§7（§7.1–§7.6）、§10 |
| `specs/checkpoint_recovery_spec.md`（Checkpoint 与恢复规格，**草案**） | 检查点状态元组（版本元组 + 索引标记 + 完整性哈希）、全量与增量检查点、系统级与 overlay 级恢复、索引确定性重建、未完成 Turn 处理、恢复访问控制、多租户恢复交互矩阵、K83–K86 落地约束 | v3.15.3-draft | §5、§6、§7.7、§10 |
| `specs/code_intake_spec.md`（代码摄入与静态分析规格，**草案**） | L0-SA 双通道管线、Code Claim schema、Code Turn 生命周期、blast-radius 分析、跨模态冲突、检索统一排序、评估集设计、K87–K91 落地约束 | v3.16.0-draft | §0、§4、§5、§6、§7.6、§9、§10 |
| `specs/structured_intake_spec.md`（结构化内容统一摄入规格，**草案**） | L0 Dispatch/Extractor、统一 Claim 包络、多态 Anchor、scope/provenance、代码/表格实例、RowClaim/CellRef、公式三轨、增量依赖、原子提交、评测与 K92–K94 | v3.16.4-draft | §0.5、§3.4、§4、§5、§6、§7.6、§9、§10 |

附属规格发布指纹（当前版本基线，SHA-256；附属规格任何修订都须同步更新本表与 `specs/SHA256SUMS.txt`）：

| 附属规格 | SHA-256 |
|---|---|
| `specs/knowledge_store_spec.md` | `c7313df6813f837db432caccbb53868c0ebb7d3af654520540f3c4a49a73a5b1` |
| `specs/argument_graph_spec.md` | `9edfa0d469b3dec5b99c6c5d4a9b3bd09bf02fee753c369ebc21caca7f686dc0` |
| `specs/query_runtime_spec.md` | `bf8fdfcd4b081481c8bea27b2b0e278000d682cfa7063f4db78671059382c8c8` |
| `specs/routing_controller_spec.md` | `32e1053ede8352457fbfe6b7af5dc78a9438cac10e15988513dd5b8587010104` |
| `specs/session_and_intake_spec.md` | `178b36785eb902566a458f19eb8fd5af82ec70b804ee018ff33db29eda26af7e` |
| `specs/evaluation_spec.md` | `49de85fc14533486bb89c816169c0de88a97fd8daecf3ca629a19877b96b6ac1` |
| `specs/world_knowledge_spec.md` | `88b61ec669221f8b9f73bbb8804c8fa243830abc01de117dfdb96c73e939275b` |
| `specs/multi_tenant_spec.md` | `234705a7be128ccb132ea5b84ec436b1a35aa082acb97061c13b2a1c1fd15c3c` |
| `specs/dag_retrieval_spec.md` | `f7662bde2675e3e7e2f9faf90f2a8220dfa649f018a5719ac35a96c3d9daa6b4` |
| `specs/checkpoint_recovery_spec.md` | `01f6cdf9d485e2151282ab0fb4b71a5b7579c132127d4545630e12dcc887e0d6` |
| `specs/code_intake_spec.md` | `8d95e2ffb9aa0b8415591d5d4dd8d4412e2ee44419178e423d78d5f80ad7f1d8` |
| `specs/structured_intake_spec.md` | `8af3fc195f3fc5e164a23ba63d168f8ab4e4fe68e426801c9afb17db73a2afe5` |

---

## 附录 A：附属规格章节索引

本附录汇总十二份附属规格（`specs/` 下，8 份正式规格与 4 份草案，各规格当前版本见 A.1 总览表）的章节标题，仅用于定位，不引入新语义、不重复定义任何规则。

引用约定：引用附属规格章节写作 `规格名:§章节`，例如 `knowledge_store_spec:§4.4`、`argument_graph_spec:§4.5`；未编号的顶层章节直接写名称，例如 `knowledge_store_spec:§范围`。不变式 K1–K94 的唯一权威定义在主文档 §10，附属规格只引用不重定义。主文档与附属规格语义冲突时以主文档为准。

### A.1 附属规格总览

| 规格文件 | 规格名称 | 当前版本 | 定位 |
|---|---|---|---|
| `specs/knowledge_store_spec.md` | Knowledge Store 规格 | v3.15.3 | 存储目录、L0–L6 产物字段、Claim / Document / Turn 记录、CurrentView 投影、事件结构与治理记录 `effective_status` 投影、`world/` 注册表与 `registry_version` 正交投影 |
| `specs/argument_graph_spec.md` | 论证图规格 | v3.15.0 | 七类节点（含 `external_premise`）与七类边、证据资格、AND / OR 支持聚合、反驳 / 假设聚合、`assess()` 判定、档位与缺口、外部前提档位封顶、回答措辞映射 |
| `specs/query_runtime_spec.md` | 查询运行时规格 | v3.15.3 | 查询路径分支、渐进式检索、`controller_step` 结构输入与确定性规则、终止条件与 `stop_reason`、回答结构与约束、`world_citations` 分轨 |
| `specs/routing_controller_spec.md` | Routing 与 Controller 规格 | v3.15.2 | Router 信号清单、Path A–G 门控模板、多信号合并、门控合并公式、`depth_raise_request` 校验、C1–C12 白名单与禁用位置（含 C8 世界引用口径） |
| `specs/session_and_intake_spec.md` | 会话与收件箱规格 | v3.15.2 | `session_state` 生命周期与销毁、`intake_inbox` 状态流转、`unverified_assertions` 隔离、混合输入按项分流、会话 → 知识的唯一两条通道、世界注册表与会话隔离 |
| `specs/evaluation_spec.md` | 评测与校准规格 | v3.15.4 | 分层校准（A / B / C）、对抗性输入、校准快照与黄金查询集、门控校准流程、§9.7 全部指标口径（含 CPC / overthinking / ECE@path / 调度信号成本）、§4.14 世界引用与外部前提评测口径 |
| `specs/world_knowledge_spec.md` | 世界知识规格 | v3.15.0 | 世界知识注册表条目 schema、三层信任分级 W1–W3 与五类来源域、登记 / 修订 / 撤回治理、`world_citations` 分轨、`external_premise` 与档位封顶、世界—文档冲突登记与失效传播、K69–K73 落地约束 |
| `specs/multi_tenant_spec.md` | 多租户基座规格 | v3.15.1 | 双层 Knowledge Store、`resolve_layered()` 双层视图投影、overlay 编译与冲突语义、基座升级增量重检测、访问控制、overlay → base 提升审核、K74–K78 落地约束 |
| `specs/dag_retrieval_spec.md`（草案） | 多维检索索引层规格 | v3.15.1-draft | 四维投影索引（时序 / 语义 / 因果 / 缺口）、种子定位、因果闭包、跨索引联合、骨架剪枝、衰减与缓存、K79–K82 落地约束 |
| `specs/checkpoint_recovery_spec.md`（草案） | Checkpoint 与恢复规格 | v3.15.3-draft | 检查点状态元组、全量/增量检查点、系统级/overlay 级恢复、索引重建、未完成 Turn 处理、恢复访问控制、多租户恢复交互矩阵、K83–K86 落地约束 |
| `specs/code_intake_spec.md`（草案） | 代码摄入与静态分析规格 | v3.16.0-draft | L0-SA 双通道、Code Claim schema、Code Turn 生命周期、blast-radius、跨模态冲突、检索融合、评估集、K87–K91 落地约束 |
| `specs/structured_intake_spec.md`（草案） | 结构化内容统一摄入规格 | v3.16.4-draft | 公共插件/包络/锚点/范围、代码与表格实例、公式/依赖/原子提交、统一评测、K92–K94 |

> 各规格完整章节标题见对应规格文件（`specs/*.md`）内目录；主文档不再逐章列出。

