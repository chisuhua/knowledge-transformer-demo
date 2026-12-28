# ADR-knowledge-002 · Unified Layer Stack PoC 的融合拓扑与边界

## 元数据

| 项 | 值 |
|---|---|
| Status | **Draft** |
| Date | 2026-12-24 |
| Author | architect session |
| Parent | `ADR-design-011`（目录边界与单实现，Accepted；本文仅 Extends 其 §1 目录清单以补充 PoC 实验根，不放宽原目录禁令）、`ADR-knowledge-001`（knowledge QA 接地边界，Proposed；关系见决策二） |
| 关联 change | `unified-layer-stack-poc`（**已实施并归档** 2026-12-24；归档目录 `openspec/changes/archive/2026-12-24-unified-layer-stack-poc/`；**单 change 不拆分**，见 improvement `.rddf/improvements/unified-layer-stack-poc.md` D7） |
| AC 映射 | 待 planner 立项后回填 change AC 编号 |
| 审稿报告 | 第 1 轮：`.rddf/reviews/ADR-knowledge-002-unified-layer-poc-architecture.md`；**修订轮：`.rddf/reviews/ADR-knowledge-002-unified-layer-poc-architecture-revision-review.md`**（oracle 3 轮，含 1 轮极窄闭合确认 + critic 1 轮；修订轮 BLOCKER 已逐条闭合并经 oracle 复审确认闭合；当前保持 Draft 待用户决定转 Proposed） |
| 用户裁决 | 2026-12-24：批准把 `poc/unified-layer-stack/` 作为**有界实验根**按本决策五第 2 条登记（沿用本仓「用户裁决」留痕机制，见 `ADR-design-011` 元数据）。**`ADR-design-011` §1 目录唯一清单本轮不修改**（该 ADR 为 Accepted 且审稿预算已尽），扩展留痕落在本行与决策五第 2 条，并以「已知残留」形式记于后果章。**不放宽** `ADR-design-011` 的任何目录禁令、单实现纪律或 `compiler/` / `workflow-transformer/` 职责边界 |
| 关联 ADR（Extends） | 2026-12-28：批准 `ADR-knowledge-006`（Proposed，用户 2026-12-28 批准）**Extends** 本决策五第 2 条目录清单——**增列 `e2e/`**（第二层真实模型对照的专用实验根），并将本条第 2 条**已列但未落地**的 `prompts/`、`config/`、`fixtures/` 落为具体形态（机制契约见 `docs/architecture/knowledge-e2e-live-contract.md`）。**本决策五第 5 条（持久运行产物只落 `compiler/runs/unified-layer-poc/<run_id>/`）不收窄**——第二层零偏离沿用该落点。**本轮不修改本决策正文**，亦不修改 `ADR-design-011` §1、不放宽其任何禁令 |

## 背景与问题

本仓当前有两条各自运行的编译链：`examples/design-e2e/` 把需求编译为设计图与交付包，`examples/knowledge-e2e/` 做 `DOC/PASSAGE/QUESTION/ANSWER` 字面接地问答。两者不共用层栈，也不存在知识库参与 design 编译的受控机制。用户要验证的是：在同一套类 Transformer 分层骨架下，**有领域知识库时结果受知识库约束；无领域知识库时受本地受治理世界知识（`world/` 注册表）约束**，并通过分级门禁决定能否产出正式 `handoff.json`。

research 主文是 L0–L6 共七个编号维度（L0 结构解析 + L1–L6 六个处理层），七维 KT-Gate 与七位 `capability_bitmap`。把两套现有 harness 简单串联或合并为一张大图，都会破坏现有谓词、哈希链与证据语义。已核实的代码事实包括：现有 example design harness 写死 `C-001.chosen="O-001"`，模型 prompt 的 `_build_k2` 不包含 `EXT`，且两个 example harness 都不经过 `compiler/kernel/runner.run()`。

意图与范围边界（已由用户逐项确认）：

- 验证深度为**层职责子集 + 共享 Block 骨架**，不声称复刻全部六视图或全部 K1–K94。
- 统一方式为**控制骨架统一 + 双类型对象流**，不合并 design 与 knowledge 的既有图 schema。
- 未审核模型世界提议走层外 hypothesis side channel，不进 `assess()`，只可辅助隔离草稿；审核进入 `world/` 后才成为外部前提。
- 主验证闭环采用用户批准的**路线 C**：以“知识规则失败 → 结构化反馈 → 有界跨层重编译新候选 → 全规则复验”为主环，辅以固定候选下的知识定向变异保护环和真实 LLM E2E 表现对照。
- PoC 代码与配置放新目录 `poc/unified-layer-stack/`；现有两个 example 主流程不改，原域判定保持唯一实现。
- `docs/research` 原导入快照冻结不改（U3=A）；正式采用的 PoC 合同写在本组新 ADR 与受管机制文档。

## 决策

**唯一决策**：新建一个由新 ADR 组治理的、自包含于 `poc/unified-layer-stack/` 的 Unified Layer Stack PoC：用共享 L0–L6 Block 执行骨架驱动知识对象流与设计对象流两条类型化残差流，通过冻结的跨域 Bundle/Report 连接二者，并以独立的 PoC 分级发布门决定是否产出 example 同级终态 `handoff.json`。

### 一、编号、共享 Block 与双类型对象流

1. **层编号**沿用 research 原义：L0 为结构解析与输入冻结网关（含输入快照、结构解析、运行上下文冻结）；L1–L6 依次对应忠实抽取、概念对齐、关系与论证结构、规范适用、跨源一致性、治理与发布审计。KT-Gate 恒为七维，`capability_bitmap` 恒为七位；L0 KT-Gate=1.0，L1 KT-Gate≥0.3。
2. 每层共享同一执行模板：读取 `effective_gate` → 执行声明的分型视图/确定性工具候选 → 按本 ADR 冻结的 Gate 阈值与角色白名单调用受控只读 Agent 或候选模型 → `LayerNorm` 契约检查 → 仅将通过检查的增量追加到残差流。`LayerNorm` 失败时该层增量不进入正式残差提交、对应未提交目标 `capability_bitmap` 位为 false 并记录错误（正式 Store 提交原子中止，草稿诊断另走隔离通道）；Gate=0 直通且能力位为 false。未编译范围返回 `not_compiled`，不得把非零 Gate、轻量校验或阶段标签当作已编译。
3. 残差包络包含两个显式类型命名空间：`knowledge_objects` 与 `design_objects`。设计节点（如 REQ/OPTION/CHOICE）不伪装成 `observed+verbatim` 源 claim；跨流关联只使用显式 ID/哈希引用。
4. 各层最小职责与模型候选位置：

| 层 | 知识对象流 | 设计对象流 | LayerNorm / 层输出重点 |
|---|---|---|---|
| L0 | 源文档结构解析、不可变 SourceSnapshot、world 视图冻结 | 需求快照解析与确定性 bootstrap 初始图 | 输入/快照哈希、上下文三元时点；Gate=1.0 |
| L1 | 锚定 claim 候选（content_type、provenance、模态/hedge/条件）与确定性锚点核验 | `specifier` 模型产出 NEED/REQ 候选，保留 `origin` 三态 | span/锚点/schema、既有结构校验适配调用；Gate≥0.3 |
| L2 | 受控词表与精确别名的对齐候选，歧义保留 | 需求/驱动术语到 KB 概念的映射候选 | 映射引用闭包、不自动 `sameAs`、置信不高于上游 |
| L3 | 受治理规则签名下的 `reasoning_step` 与论证图快照 | `D-EVAL`（`evaluator`）模型产出 OPTION/DRIVER/CHOICE 推荐候选与 rationale 命题候选 | 原域结构检查、规则签名与前提类型检查；模型禁写 `chosen/status` |
| L4 | 规则/规范适用范围、条件与例外求值（RuleBinding） | 候选 OPTION 的硬规则预检、逐命题义务求值与冻结 `AuthorContext` 预选（决策六） | 预注册义务全集精确闭合；未知不等于通过 |
| L5 | 跨源冲突（进评估图）、过期/撤回/取代投影；**world 冲突首版只产出治理登记事件，不写入评估图**——登记落 **run 内** `derived/governance/world_conflicts.json`（不进 Store、不新建 Store 目录），并作为 ADR-003 的**门禁输入**（未消解冲突命中某目标 ⇒ 该命题无证书，见 ADR-003 的 `world_conflict` PoC 特化） | `D-AUTH`（`author`）模型只按冻结 `AuthorContext` 生成 ADR/DESIGN 等；跨对象冲突与 `relaxes` 一致性检查 | 原域结构检查 + UL 跨域结构检查；K3 回喂有界且按指纹停机 |
| L6 | 纯函数证书/`assess()`、治理投影与使用审计核对 | 纯 GatePolicy、staging 原生链、原子发布或诊断草稿 | `UnifiedRunEnvelope` 与唯一 release manifest |

5. **Gate、模型激活与 `capability_bitmap` 映射表（PoC 阈值策略）**：`capability_bitmap[layer]` 只表示该层相应编译产物在指定范围已编译且通过 LayerNorm，**不**表示业务 Gate 放行；业务不放行由 L6 `GatePolicy` 结果表达。各层条件固定为：

   | 层 | 新模型候选调用的最低 Gate（PoC 策略） | 完整编译能力位 `bit=true` 的全部必要条件 |
   |---|---|---|
   | L0 | 默认无模型；C3 交叉校验仅在配置显式开启时允许且 Gate=1.0 | Gate=1.0，SourceSnapshot 与结构解析产物齐且 L0 LayerNorm 通过 |
   | L1 | `C1/C2` 与 `D-SPEC` 均要求 Gate≥0.5；0.3≤Gate<0.5 只做锚点忠实性轻量回放，不生成新抽取编译位 | Gate≥0.3，所需目标锚定 claim/REQ 输出齐全且锚点/schema LayerNorm 通过；**该层任一所需目标范围未满足（锚定输出不齐、LayerNorm 不过，或新模型抽取未达 0.5 未运行）即该层位 bit=false** |
   | L2 | 只读 Agent 要求 Gate≥0.5；精确词表确定性对齐按配置工具策略 | 本 PoC 完整编译模板要求 Gate≥0.5，且所需对齐产物齐全、LayerNorm 通过 |
   | L3 | `D-EVAL` 与 Agent 要求 Gate≥0.5；论证图完整编译阈值固定为 **Gate≥0.5** | Gate≥0.5，所需关系/`reasoning_step`/论证图快照完整生成且规则签名与结构 LayerNorm 通过；**L3 Gate<0.5（含 0.3、0.49）⇒ L3 bit=false，`assess` 返回 `not_compiled`** |
   | L4 | 默认硬规则/applicability 纯确定性不调模型；如启用候选提示角色须 Gate≥0.5 且只进提示 | 本 PoC 完整编译模板要求 Gate≥0.5，预注册适用规则求值完整执行且 LayerNorm 通过 |
   | L5 | `D-AUTH` 要求 Gate≥0.5（作者局部失败重试同样受此下限约束） | Gate≥0.5，所需设计候选综合产物存在、跨对象检查与 LayerNorm 通过 |
   | L6 | **禁止模型调用** | Gate≥0.5，治理/审计对象生成、纯 `assess` 调用记录与 L6 LayerNorm 完成（业务 Gate 拒绝发布时该层审计本身仍可 compiled，由 GateDecision 表达拒绝） |

   `D-*` 设计平面模型角色与其宿主层执行阈值完全一致；只读 Agent 查询统一要求 Gate≥0.5。任何必需候选全部失败或 LayerNorm 失败，对应目标 bit=false，不得仅凭 Gate 非零或阶段函数返回而置 true。

6. 多视图与模型底座声明必须诚实：PoC 只声明实际运行的视图集合；若只有一个模型底座，只计一个 LLM 抽取视图，非 LLM 视图单独列出，不声称满足 V1/V2 双底座独立性。

### 二、与 `ADR-knowledge-001` 的关系

采用**部分保留 + PoC 作用域特化**，不修改 `ADR-knowledge-001` 的 Status，也不废止现有 `workflow-transformer/knowledge`：

- **保留**：确定性源摄取与候选冻结；模型不得直接写源/候选集；引用结构接地检查通过原域接口复用；禁止用关键词或相似度冒充语义支撑、拒答恰当性的机判。
- **仅在 Unified Layer Stack PoC 内扩展/取代**：`DOC/PASSAGE/QUESTION/ANSWER` 四节点存储上限、S0–S3 作为总生命周期、以及“模型只能是 QA answerer”的角色限制。PoC 的存储、生命周期与证书模型由本组 ADR-002～005 规定。
- 对 legacy `workflow-transformer/knowledge` 与 `examples/knowledge-e2e`，`ADR-knowledge-001` 与 `KG0–KG5` 继续有效；PoC 不得降低其既有回归门禁。

### 三、模型调用白名单的 PoC 特化

research KT-K48 的 `C1–C12` 是知识编译位置枚举，不能自然容纳 design `author`。PoC 显式采用双平面枚举，不谎称原 KT-K48 字面未变：

- **知识平面**：沿用实际映射到的 research 位置，**封闭枚举以运行 manifest 为唯一真源**（首版固定为 `C1/C2/C5/C6/C10`，不发明 `C13`；新增映射须先改 manifest 并同步改写本枚举，不得以「等」开放）；Router、规则求值、`assess()`、状态KT 视图投影与 GatePolicy 禁 LLM。
- **设计平面**：新增显式登记的 `D-SPEC`（L1 specifier）、`D-EVAL`（L3 evaluator）、`D-AUTH`（L5 author）三类正式候选模型角色；`D-WORLD-PROPOSE` 只允许在决策四规定的**层外 hypothesis side channel**运行，不属于正式残差层角色。它们继承 K48 的纪律——枚举白名单、调用可审计、角色读集隔离、输出只进候选；模型 patch 禁止写 `CHOICE.status`、`CHOICE.chosen`、`ADR.status`、`ADR.approved_by` 以及 `verified/resolved_by/grade/world_tier`。上述审批与状态字段全部由决策六的确定性物化器按角色边界写入，映射关系与 prompt 版本在运行 manifest 中固定。

### 四、未审核模型提议的分支级隔离

- `D-WORLD-PROPOSE` 的执行位置是**正式残差流之外的 hypothesis side channel**：由 L5 gap/conflict 事件或显式 hypothesis 实验配置触发，输出只追加到 Store `proposals/` 日志与 run 目录的 `hypothesis_channel` 摘要，**绝不直接写入已接受的 `knowledge_objects` 或 `design_objects` 残差**。（该触发与 ADR-003 的 `world_conflict` PoC 特化**不冲突**：它触发的是**提议**通道，冲突本身仍不进评估图；一旦生成提议，仍由 `T≠∅` 独立判污染。）
- `world_assisted` 干净分支只接收固定版本 `world/` 中 active 且已审核条目，具备申请正式发布的资格；干净分支必要条件**统一写为 `T = ∅`**（含 `injected_proposal_hashes = ∅`，即生成、写入、读取、注入四集合并集全空，与 UL1.5 同一口径），不再以「`D-WORLD-PROPOSE` 调用次数为 0 且 proposal 写/读事件均为空」的枚举表述——该枚举漏 `injected` 维度（零生成/零写/零读但 prompt 注入了提议内容的分支会被误判为干净）。
- 编排器从调用适配器、Store 写入日志、proposal 读取日志与 prompt 组装台账（均非模型自报）确定性计算提议哈希并集：`T = generated_proposal_hashes ∪ proposal_write_hashes ∪ proposal_read_hashes ∪ injected_proposal_hashes`。只要 `T ≠ ∅`（即使提议生成后从未读取或回注），系统即在该次 Gate 求值前把分支归入 `hypothesis_draft` 并派生 `contains_unreviewed_proposal=true`；UL1 从原始事件重算该状态并拒绝任何相反声明。
- 被标记分支整支禁止正式锁定与 release，只可生成隔离诊断草稿。提议若后来经审核进入 `world/`，必须从干净输入重新运行新 run 才具备申请发布资格。

### 五、跨域载体、目录与运行落点

1. 跨域连接的唯一主载体是 sidecar `KnowledgeConstraintBundle`（冻结输入）与 `DesignGroundingReport`（确定性求值回执，禁模型编写）。PoC **不向 design 图注入 `EXT/DRIVER`**，避免图哈希扰动、模型不可见、`non_negotiable` 误升级和双源分歧。
2. 新建目录 `poc/unified-layer-stack/`：包含 `unified_layer_poc/`（编排、层、Store、assess、bridge、gate、适配器、UL 谓词实现）、`schema/`、`prompts/`、`config/`、`fixtures/`、`tests/` 与唯一入口 `run_poc.py`。
   - 本目录是对 ADR-011 目录清单的**有界实验根补充**：不放宽 `compiler/` 与 `workflow-transformer/` 的任何禁令，不修改二者现有代码职责，不允许生产消费者直接依赖 PoC 内部模块。
   - 单实现纪律同样适用于 `poc/`：禁止复制或重写 I0–I14、E2E-G1/E2E-G2/S7、KG0–KG5 及 design/knowledge artifact 投影；新增覆盖 `poc/**/*.py` 的 AST/导入守卫。
3. 调用既有域逻辑采用**一域一个独立子进程适配器**：包装原 CLI/脚本为纯 JSON stdin/stdout，设超时、输出大小上限与退出码分类，设 `PYTHONDONTWRITEBYTECODE=1` 并隔离 cwd/`sys.path`，禁止同进程直接 import 两个域的同名 `validate/project` 模块。
4. PoC prompt 包放在 `poc/unified-layer-stack/prompts/`，走底层显式钉版本 API 链：`load_manifest` + `validate_lockfile` + `resolve_scenario_for_call(path, scenario_id, version=<显式非 retired 版本>)` + `render_prompt`（显式钉到 `retired` 版本会被 `resolve_scenario_for_call` 拒载）；**不使用** `load_runtime_manifest` 或 `kernel.runner.run` 的 `compiler/domains/` 域发现路径。
5. 所有**持久运行产物**只落已 gitignore 的 `compiler/runs/unified-layer-poc/<run_id>/`，不在 `poc/` 下产生未忽略的 run 目录；草稿投影用的短命沙箱由 ADR-004 放在 run 外临时目录并在退出时销毁。
6. **回滚单位**：本组 ADR-002～005、`unified-layer-poc-predicates.md`、`poc/unified-layer-stack/` 及为其新增的专属守卫登记构成一个原子回滚单位，不允许只撤主 ADR 留下悬空子合同。回滚**不得删除或重写已提交的 append-only Store 历史记录**；纯临时测试用 `store_root` 由测试沙箱生命周期清理，长期实验 Store 在回滚后仅作保留审计数据封存。

### 六、候选状态合法物化链与跨层有界重编译闭环（路线 C）

#### 6.1 候选期与发布期状态物化的唯一顺序

为解决原 schema 要求 `CHOICE.status`/`ADR.status`/`approved_by` 必填而模型又禁写这些字段的矛盾，顺序固定为：

1. **L3 候选入库即物化**：模型 `D-EVAL` patch 只提交角色允许的选项/推荐字段。候选接纳器在 `add_node` 落图前对模型新建 CHOICE 确定性补 `status="pending"`、保持 `chosen` 缺省；模型若自行携带 `status/chosen` 字段则整批 patch 拒绝（不静默剥离后放行）。补值后立即过原 JSON schema 与结构检查。
2. **L4 预检与冻结 `AuthorContext`**：L4 对候选 OPTION 求 mandatory RuleBinding 与适用性。对进入 L5 正式候选轨的每个方案，编排器按冻结 `preselection_policy` 生成 `AuthorContext {author_input_option_id, recommendation_ref, selection_policy_hash, precheck_report_hash}`，其中 `author_input_option_id` 的**合法取值空间首版退化为单一绑定**：`preselection_policy` **只能**绑定 `recommendation.option`（字段保留是为将来扩展，首版不接受任何自由取值，**不存在**「显式策略选非推荐候选」的分支）。非法判定写死为：`recommendation.option` 缺失、或不属该架构 CHOICE 的 `options[].option_id` 集合（即原域 `project.py` 拒绝「推荐非 option id」的情形）⇒ 记 `no_preselected_option` 且不进入正式 L5，绝不回退到固定 `O-001` 或 `options[0]`。偏离推荐的候选即使被显式策略选中，也必然在 ADR-005 §二.3 的 staging 四元组处失败，故首版不实现该分支。
3. **L5 author 输入封闭**：`D-AUTH` 只读取冻结的 `AuthorContext.author_input_option_id`、授权 `BundleView` 与 L4 报告；**禁止任何 `chosen → recommendation → O-001` 式隐式回退**。模型新建 ADR 落图前由候选接纳器补 `status="proposed"`、`approved_by="self"`（模型自报这两字段即拒）。若 L4 失败且重试耗尽需生成更丰富草稿诊断，可在 ADR-004 规定的 run 外临时草稿沙箱中以显式 `provisional_draft=true` 上下文跑一次 author 仅供诊断，绝不写回 `official/`。
4. **L6 预门禁前 schema 合法**：pre-gate `official/` 候选图始终满足原 `graph.schema.json`（CHOICE 为 `pending` 且 `chosen` 缺省、ADR 为 `proposed` 且 `approved_by="self"`）；此时不宣称通过要求已决 CHOICE 的全量 `validate()`，发布资格只由 L6 Gate 判定。
5. **staging 正式物化与重算**：L6 预门禁通过后，**先通过 ADR-005 §三 的唯一 P7 CHOICE 前置检查**（发布目标图的 `type=="CHOICE"` 节点集合须恰等于 `expected_choice_ids`；不满足报 `unsupported_choice_set`，不进物化、不进 staging），再进入 staging 并由 PoC 确定性状态物化器写 `CHOICE.chosen=获准 option`、`CHOICE.status="defaulted"`，ADR `status="accepted"` 且所有 ADR 保持 `approved_by="self"`（细节见 ADR-005）。**状态写入后图哈希已改变，必须按 staging 新图哈希重新执行 `assess`、重生成 `DesignGroundingReport` 并重算 `GatePolicy`**，再跑 ADR-004 的原生 example 同级全链；任一不一致即放弃发布。发布图内全部 ADR 必须 `approved_by="self"`，使原生 `handoff.approved_by` 也为 `"self"`。

#### 6.2 路线 C：有界跨层重编译主环

主验收闭环不只“一次生成→放行/拦截”，而是知识约束驱动的有界候选修正：

- **冻结知识边界**：一次修复环内的 `(view_version, registry_version, evaluation_time, KB/世界快照哈希)` 全程不变，避免边改候选边改规则。测试知识版本更新另起新修复环。
- **重入粒度与快照隔离**：每个候选 attempt 从进入点层的冻结前序残差快照新建工作图，旧 attempt 不原地改写。因 L4 候选规则/适用性失败而重入时回到 **L3 候选生成**；仅因 L5 作者一致性/可修复规则失败而重入时可回到 **L5 author 候选生成**（保持已接受的 L3 输入不变）。
- **机判反馈包 `ConstraintFeedback`**：由确定性反馈投影器从失败的 mandatory 规则、命题证书或一致性结果生成，只含 `{target_design_ids, rule_or_proposition_refs, failure_codes, target_paths, authorized_source_refs}`。`authorized_source_refs` 必须是当前模型角色授权 `BundleView` 的子集，经 K3 可见性过滤；不含隐藏 gold、未授权 Store 条目，干净分支也不含任何提议内容。其规范哈希写入 prompt K3 块哈希链。
- **append-only attempt 台账**：所有候选 attempt 快照放 run 目录 `derived/candidates/attempt-<k>/`（run 内派生对象，不进 Store 权威 claims，失败 attempt 永不正式锁定）。每条 attempt 记录 `{attempt_id, parent_candidate_hash, feedback_packet_hash, design_candidate_hash, unresolved_failure_fingerprints, assess_result_hashes, gate_decision_hash}` 并以前一 attempt 哈希链接，形成规范 `candidate_attempt_chain_hash`。每次新候选都用 ADR-003 唯一纯 `assess` 和 ADR-005 唯一纯 `GatePolicy` 对**全部预注册强制规则与必需命题重评**（防止修 A 坏 B），每次独立评估/世界使用按 ADR-003 生成对应 occurrence 审计。
- **停机条件**：`max_candidate_attempts` 在 GatePolicy/run 配置中冻结（默认 3）。停机原因枚举为 `publishable_candidate_found | max_attempts_exhausted | repeated_failure_fingerprint | no_actionable_feedback | evaluation_input_error`。失败指纹为当前未解 mandatory 失败的规范化集合哈希，键只取 `(rule/binding 或 proposition ID, failure_code, target_path)`（**不含 candidate_hash**，以识别换了图但仍卡同一约束的情况）；连续两个 attempt 指纹相同即触发 `repeated_failure_fingerprint` 停机。模型会话数与总预算仍受统一运行预算上限约束。只有获得 `publishable_candidate_found` 的 attempt 可进入 staging 发布；其余进入 ADR-004 诊断草稿。停机原因写入 `gate_decision.reason_codes` 与 attempt 台账；**候选修复环终态证据恰有三种互斥落点**：①未进入 staging 的预门禁/修复环失败对账 `draft/diagnostics.json`（`loop_stop_reason != publishable_candidate_found`）；②发布成功对账 `release/release-manifest.json`（`loop_stop_reason="publishable_candidate_found"` 且 `handoff_publishable=true`）；③预门禁成功后进入 staging、但 post-materialization Gate 或原生链失败的对账 `quarantine/failed-staging-*/QUARANTINE.json`（此处修复环本身确已成功停环，故 `loop_stop_reason` **保持** `"publishable_candidate_found"`，另记 `staging_failure_reason`，最终 `handoff_publishable=false`——修复环结果与发布事务结果分开表达）。三者均记录并核对同一 `candidate_attempt_chain_hash`。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| A. 新 PoC 目录内共享 L0–L6 Block + 双类型对象流 + sidecar Bundle/Report + 有界重编译主环 + 原域适配器 | **采纳** | 满足统一控制骨架、知识约束正向修复与反向拦截的可证伪验证，同时保留两域既有 schema 与唯一判定实现 |
| B. 串联两个现有 example harness 并汇总报告 | 否决 | design harness 写死选项且看不到 EXT；只能顺序拼接，未形成共享层栈，也无法让知识在选择前生效 |
| C. 扩展一张合并 DOC/CLAIM 与 REQ/OPTION 的大图 schema | 否决 | 直接冲撞双方 `additionalProperties:false`、KG/I 谓词与全套哈希交付守卫 |
| D. 直接把 research L0–L6 全部 K 不变量与六视图一次性落地到现有生产目录 | 否决 | 超出 PoC 验证边界，且现有域无对应实现，风险与回归成本不可归因 |

## 后果 / 代价

- **正面**：在不动既有域主流程和 schema 的前提下，获得一个统一层骨架下可运行、可回放、可对比的跨域 PoC；知识库与世界知识两条路径都能用机判门禁和差分实验验证；模型角色与权限显式可审。
- **负面**：需要新写一层 PoC 编排、子进程 JSON 适配器、最小 Store 和证书参考实现，不能靠复用现成 example 三阶段主函数省工；为支持后续演化，manifest、哈希与版本字段较多。
- **风险与缓解**：
  - 层名框架空壳化 → 每层必须有显式输入输出对象、LayerNorm 判据和 capability bit，测试断言层间引用而非仅断言阶段标签。
  - 目录位于原 AST 守卫扫描盲区 → 在 PoC 测试套件中补齐覆盖 `poc/` 的单实现与依赖守卫，并纳入非 live 回归入口。
  - 模型工具读侧越权 → 首轮使用无工具模型调用通道（离线 stub 或 llm-api）并做请求体/K3 canary 反例；不宣称已解决宿主会话读隔离。
  - 委派发布被误当生产批准 → 强制 `publication_scope` 与 `s7_release=not_evaluated` 标识，正式消费方不在 PoC 默认接入范围。
- **已知残留（本轮不修，只登记）**：`ADR-design-011` §1 的目录唯一清单**未登记** `poc/unified-layer-stack/`（该 ADR 为 Accepted 且其审稿预算已尽，本轮经用户裁决**不修改**其正文）。扩展留痕落在本文元数据「用户裁决」行与决策五第 2 条。**触发条件**：若 `poc/` 脱离 PoC 定位成为常驻仓库布局（例如 PoC 转为长期产品目录），则必须回头修订 `ADR-design-011` §1 清单，并按其 Status 行要求另获用户批准开新一轮审稿；触发前本残留只登记不处理。

## Verification（可勾选验收判据）

> 以下为本决策的前瞻验收方法；立项后由 planner 将括号内 AC 占位映射到 change AC 编号。测试均在离线确定性夹具下执行，真实 LLM 仅另作非阻断机制证明的表现对照。

- [ ] AC-MAP-1（架构映射与目录）：`poc/unified-layer-stack/` 目录、入口与模块落点与本 ADR 决策五一致；`compiler/`、`workflow-transformer/`、`examples/` 既有主流程及 schema 在 PoC 基础变更中零 diff（既有专门修复须另案批准）。
- [ ] AC-MAP-2（双类型流与层契约）：对同一配对夹具逐层断言 L0–L6 均产出本 ADR 表中的类型化对象与 LayerNorm 报告，残差流前后哈希满足只追加不改写，且不存在把 design 节点当 verbatim claim 的记录。
- [ ] AC-MAP-3（Gate 阈值、能力位图与模型激活）：分别构造 L3 Gate=`0 / 0.3 / 0.49 / 0.5` 夹具，断言 `<0.5` 时 `D-EVAL` 与 L3 论证图编译均不激活、L3 bit=false 且目标 `assess` 返回 `not_compiled, grade=None`，Gate=0.5 且产物/LayerNorm 全过才 bit=true；另测 L1 在 Gate=0.3 仅轻量回放不生成新模型抽取、Gate<0.5 调 `D-SPEC` 被拒，以及任一 LayerNorm 失败或全部候选失败时对应 bit=false 且正式残差不提交。
- [ ] AC-MAP-4（单实现与适配隔离）：AST 守卫对向 `poc/` 注入一份模拟 I/KG 谓词副本或直接 import 两域裸模块的样本必判红；并行/连续运行 design 与 knowledge 子进程适配无 `sys.modules` 串扰，超时/坏 JSON/非零退出分别返回规定错误码，域目录无新增 `.pyc`。
- [ ] AC-MAP-5（prompt 通道与隔离）：PoC prompt manifest/lockfile/模板任一哈希篡改、未钉版本调用 `resolve_scenario_for_call`（或显式钉 `retired` 版本）必拒载；`poc/` 模板不经 runtime 根白名单误判；未授权 canary 不出现在对应角色的 prompt、请求体与 K3 反馈。
- [ ] AC-MAP-6（模型角色白名单）：所有实际模型调用均在 manifest 声明的 `C*` 或 `D-*` 角色内且携带 prompt/调用哈希；代码反例中模型 patch 写 `CHOICE.status/chosen`、`ADR.status/approved_by` 或 `world_tier` 必被拒绝；`D-WORLD-PROPOSE` 只在 hypothesis side channel 出现，正式 L0–L6 残差调用路径中调用必被拒绝。
- [ ] AC-MAP-7（legacy 回归）：原有 `workflow-transformer/design/tests`、`workflow-transformer/knowledge/tests` 与两个 example 的既有非 live 回归命令通过；legacy knowledge 仍按原 KG0–KG5 判定。
- [ ] AC-MAP-8（候选状态链与 pre-gate schema）：L3 CHOICE 落图即具 `pending`/`chosen` 缺省、L5 ADR 落图即具 `proposed`/`approved_by=self`；pre-gate `official/` 候选图通过原 JSON schema 检查（不宣称全量已决校验）。L5 author 请求上下文不含默认 `O-001` 回退；若 `recommendation.option` 缺失或不属该 CHOICE 的 `options[].option_id` 集合，正式 L5 不启动并给 `no_preselected_option`（首版不存在显式策略偏离分支，配置层也不得提供该取值）。
- [ ] AC-MAP-9（生成即污染与 `D-WORLD-PROPOSE` 隔离）：构造“模型调 `D-WORLD-PROPOSE` 并成功写入 proposal，但后续零读取、零 prompt 注入”的反例，运行仍被判为 `T≠∅`、强制 `hypothesis_draft`/`contains_unreviewed_proposal=true` 且禁止锁定与 release；干净分支断言 **`T = ∅`（含 `injected_proposal_hashes = ∅`）**且 `D-WORLD-PROPOSE` 调用与 proposal 写/读事件全为 0，另构造“零生成/零写/零读但 prompt 注入了提议内容”的反例必须被判为污染分支（防止漏 `injected` 维度）；`assess` 输入类型不含提议引用。
- [ ] AC-MAP-10（路线 C 有界重编译闭环）：在固定模型响应队列下验证：①冲突候选 Turn 0 被 L4 拦截后反馈包只含角色可见锚点/规则引用，Turn 1 候选修正后全 mandatory 规则复验通过并进入发布；②修 A 时故意破坏原本通过的 B 仍被全量复验拦下；③连续候选指纹相同或达 `max_candidate_attempts` 时以规定 `stop_reason` 停机且不进 staging；④根本无解案例在 N 轮内显式以 `max_attempts_exhausted`/`no_actionable_feedback` 停机；⑤各 attempt 候选哈希链与三类互斥终态证据（`diagnostics.json` / `release-manifest.json` / `QUARANTINE.json`）中的 `candidate_attempt_chain_hash` 对账一致且旧 attempt 未被覆盖；⑥两个 staging 失败定向反例——预门禁通过后 post-materialization Gate 因图/报告哈希不一致失败、以及原生 `handoff.json` 已生成但 `check_handoff.py` 失败——均断言 `release/` 不存在、失败现场在 quarantine、`QUARANTINE.json` 链哈希等于实际链、末节点对账 `official/`、最终 `handoff_publishable=false`，且 `loop_stop_reason="publishable_candidate_found"` 与独立 `staging_failure_reason` 分别记录。
