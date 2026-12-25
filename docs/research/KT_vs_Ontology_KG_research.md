# 本体论与知识图谱调研及 KT 深度对比

> 调研日期：2026-12-18
> 对比对象：`knowledge_transformer_architecture_v3.md`（v3.15）及 `specs/` 12 份附属规格
> 说明：本文是调研与对比文档，不修改任何架构规格；文中的"建议"仅作参考，不代表 KT 现状。

---

## 0. 摘要

KT（Knowledge Transformer）在数据模型上是一套**以原文锚定的不可变 claim 为中心的编译式知识系统**：claim 是 ABox 式断言，论证图是推理结构，世界知识层是受治理的背景知识注册表，全链路 append-only 并带版本投影。本体论（ontology）提供的是**TBox 式的术语与公理层**，知识图谱（knowledge graph）提供的是**实例断言与图结构**。二者在 KT 中的对应物存在但不是形式化的：L2 `concepts/` 是轻量分类，L3 的四种确定性传递规则 + `assess()` 最小不动点闭包是受限推理，`world/` 是实例级背景知识而非公理。

三个核心判断：

1. **KT 在"证据纪律、冲突治理、版本追溯、LLM 治理"四个维度上显著强于主流 KG 构建方案**（包括 GraphRAG 家族和 LLM 抽取式 KG）。这是 KT 的差异化价值，不应为套用本体标准而削弱。
2. **KT 在"形式语义、标准互操作、本体复用、类/属性公理约束"四个维度上缺位**。缺位本身不是缺陷（KT 的定位是"文档知识编译 + 审计"，不是"开放世界语义网"），但如果未来需要跨系统交换、外部 Schema 约束、形式化一致性检查，就需要一层可选的本体/TBox 接口。
3. **本体与 KG 社区近年在 LLM 时代的核心命题——LLM 抽取的 KG 如何可信、如何溯源、如何处理冲突——恰好是 KT 已经用 K1–K94 回答过的问题。** KT 的方法论值得反向输出；同时可借鉴 OWL 2 EL/RL、SHACL、PROV-O、本体匹配、社区摘要等成熟工程件。

---

## 1. 调研：本体论（Ontology）

### 1.1 从哲学到形式化本体

"本体论"（ontology）一词源自哲学，研究"存在什么"（what exists）。计算机科学借用了这个词，含义不同：Gruber（1993）的经典定义是"**对共享概念化的形式化、显式规约**（a formal, explicit specification of a shared conceptualization）"。在信息系统语境下，本体不是"世界的终极真理"，而是一套**机器可读、可推理、可共享的领域词汇与规则**。

需要区分四个层次（由弱到强）：

| 层次 | 内容 | 形式化程度 |
|---|---|---|
| 受控词表 / 词汇表（vocabulary） | 术语集合 | 最低 |
| 分类法 / 分类体系（taxonomy） | 术语 + 上下位关系（broader/narrower） | 低 |
| 本体（ontology） | 类、属性、关系 + 公理（如 disjoint、cardinality、domain/range） | 高 |
| 逻辑理论（logical theory） | 一阶/描述逻辑形式化的完整公理系统 | 最高 |

### 1.2 形式定义与组成：TBox / ABox、描述逻辑、开放世界

在描述逻辑（Description Logic, DL）视角下，一个知识库分为两部分：

- **TBox（Terminology，术语层）**：类（classes）、属性（properties）、公理（axioms）——定义"领域里有哪些种类的东西、它们如何关联、有哪些约束"。例如 `Employee ⊑ Person`、`Contract ⊑ ∃hasCustomer.Customer`、`Employee ⊓ Contractor ⊑ ⊥`（互斥）。
- **ABox（Assertions，断言层）**：个体（individuals）与事实——"这个员工叫张三"、"这份合同属于客户 A"。RDF 三元组 `(subject, predicate, object)` 是典型表示。

二者合起来才是 knowledge base。**只建实例链接、没有 TBox 约束的图，被业界形容为 "a fact store with no grammar"**——能做查询，不能做一致性检查与蕴含推理。

描述逻辑的关键语义特征：

- **开放世界假设（OWA）**：未被声明为真的即视为"未知"，而非"假"。因此"查询不到"≠"不存在"。
- **无唯一名称假设（UNA，UNA 不默认成立）**：两个不同 URI 可能指同一实体，需要显式 `owl:sameAs`。
- **单调推理**：新增事实不会推翻已有蕴含（除非触发不一致）。

### 1.3 标准栈

- **RDF / RDFS**：RDF 用 (s, p, o) 三元组与 URI 全局标识符表达事实；RDFS 提供 `rdfs:label`、`subClassOf`、`subPropertyOf`、`domain`、`range` 等轻量词汇。
- **OWL 2**（W3C，2009/2012 第二版）：基于描述逻辑的 Web 本体语言，支持类表达式（交/并/补/存在量词/全称量词/基数约束）、属性特征（函数性、对称性、传递性、逆属性）、`disjointWith`、`equivalentClass`、个体同一性/差异性等。语义有 Direct Semantics 与 RDF-Based Semantics 两套。
- **OWL 2 Profile（可计算性取舍）**：
  - **EL**：面向超大 class/property 层次（如 SNOMED CT），构造以存在量词 + 交为主（另有 hasValue、self 等受限构造），支持多项式时间推理，分类任务 PTIME-complete。
  - **QL**：面向海量实例数据与查询，可改写为关系数据库查询，数据复杂度 AC0。
  - **RL**：面向规则化推理（RDF(S)/规则引擎可近似实现），本体一致性 PTIME-complete。
- **SHACL**（Shapes Constraint Language）：对 RDF 图做"形状"校验（基数、数据类型、必填、取值域），不是推理而是验证。
- **SPARQL**：RDF 查询语言（含 SPARQL 1.1 更新与 entailment regime）。
- **SKOS**：受控词表/分类法的轻量发布标准（`broader`/`narrower`/`prefLabel`/`altLabel`）。
- **PROV-O**：W3C 溯源本体，三大核心类 `Entity`（实体）、`Activity`（活动）、`Agent`（代理），核心属性 `wasGeneratedBy`、`used`、`wasDerivedFrom`、`wasAttributedTo`；支持 qualified provenance（带时间/角色的限定形式）与 Bundle（对 provenance 的 provenance）。

### 1.4 上层本体与本体工程方法

- **上层本体（upper ontology）**：提供跨领域顶层范畴。**BFO**（Basic Formal Ontology，continuant/occurrent 二分，生物医学广泛使用）、**DOLCE**（描述性本体，认知/语言学导向）、**SUMO**（形式化大而全）是三大代表。上层本体的价值是约束领域本体的类划分方式（endurant/perdurant、quality、role 等），避免"类爆炸"与语义漂移。
- **本体工程方法**：METHONTOLOGY、NeOn（面向复用与协同的网络化方法）、OntoClean（用元属性如 rigidity/identity 校验分类）、以及以**能力问题（competency questions）**反推本体范围的做法。工程落地路径通常是：确定能力问题 → 复用已有本体 → 建轻量本体 → 用数据驱动迭代 → 进入本体治理（版本、变更评审）。
- 常见领域本体例子：金融 **FIBO**、医疗 **SNOMED CT**、**Schema.org**、**Wikidata** 的类层次。

### 1.5 LLM 时代：本体驱动 / 本体感知的知识图谱构建

2024–2025 年的新方向是把 LLM 与本体放在同一条流水线：**LLM-guided ontology-driven KG construction**、**ontology-aware prompting**。做法通常是：先有一个领域本体（或由 LLM 提出候选本体），再让 LLM 在类/关系约束下抽取实例，最后用本体约束做校验。其核心担忧是：LLM 可能产出本体之外的类型、虚构边、丢失来源；所以人类审核与形式约束仍是必要环节。

---

## 2. 调研：知识图谱（Knowledge Graph）

### 2.1 定义与两种物理模型

知识图谱（KG）是**以图结构组织的、带语义描述的知识库**：节点表示实体/概念，边表示关系，边上可带属性；常与本体结合（本体提供 schema，图提供实例）。"知识图谱"一词因 Google（2012）普及，学术语境更强调**实体、关系、类型与语义标注**。

两种主流物理模型：

| 维度 | RDF 图（语义网系） | 属性图（Property Graph） |
|---|---|---|
| 数据单元 | 三元组 (s, p, o) | 节点 + 带属性的边 |
| 标识 | URI 全局标识 | 内部 id |
| schema | RDFS/OWL 本体 + 推理 | 可选 schema，多为应用侧约束 |
| 查询 | SPARQL | Cypher / GQL |
| 序列化 | Turtle / N-Triples / JSON-LD | 各家私有格式 |
| 强项 | 标准、互操作、推理 | 路径遍历、属性、开发效率 |
| 代表 | Wikidata、DBpedia、Schema.org | Neo4j、TigerGraph |

### 2.2 知识图谱构建流水线

主流文献将 KG 构建拆为：**本体/模式设计 → 实体识别与链接 → 关系抽取 → 实体消解（entity resolution / coreference）→ 质量校验与融合 → 发布与演化**。数据源分文本、半结构化、结构化三类；现代方法高度依赖 LLM/NLP 抽取。难点集中在：增量更新、跨源实体消解、质量评估、溯源与版本管理（"Construction of Knowledge Graphs: State and Challenges"，arXiv:2302.11509）。

### 2.3 推理、查询与嵌入

- **推理**：OWL 推理机（如 HermiT、Pellet、ELK）、规则引擎（RDFox 等）、DL 查询重写（OWL QL → SQL）。
- **查询**：SPARQL / Cypher / GQL；图遍历、子图匹配、路径查询。
- **知识图谱嵌入（KGE）**：TransE、RotatE 等把实体/关系映射到向量空间，用于链路预测、补全；是统计性的、非确定性的，与符号推理互补而非替代。
- **时序 KG**：四元组 `(s, p, o, t)`、有效期区间、时间图；与"交易时间 vs 有效时间"双时态建模相关。

### 2.4 溯源、可信与质量

PROV-O 是溯源交换的事实标准；SHACL 是 RDF 数据质量校验的标准。质量维度通常包括准确性、覆盖度、一致性、时效性、来源可信度。学术界在 KG 的**冲突处理、belief revision、对不一致的容忍（paraconsistent / annotated logic）**上有研究，但工程落地仍以"登记冲突 + 人工裁决"为主。

### 2.5 LLM 时代的图谱增强：KG + LLM 与 GraphRAG

Pan 等人的路线图（"Unifying Large Language Models and Knowledge Graphs: A Roadmap"，arXiv:2306.08302）把二者关系分为三类：

1. **KG-enhanced LLM**：用 KG 做预训练注入、推理期检索增强、可解释性支撑；
2. **LLM-augmented KG**：用 LLM 做嵌入、补全、构建、graph-to-text、问答；
3. **Synergized LLM+KGs**：双向增强的协同系统。

**GraphRAG** 是近两年最受关注的工程形态（Microsoft Research GraphRAG、LightRAG、HippoRAG 等）：LLM 从私有语料抽取实体与关系建图 → 做层次化社区检测 → 为每个社区生成摘要报告 → 查询时结合图与摘要。它把"多跳、全局主题理解"从平面向量检索的短板中拉出来，代价是建图成本高、抽取质量取决于 LLM、缺严格的来源锚定与冲突语义。GraphRAG 综述（arXiv:2501.13958）也指出该领域的评估与工程规范仍在早期。

---

## 3. 对比框架与总览

对比采用 14 个维度。对每一维，先给 KT 的现状（引用规格），再给本体/KG 的对照。

| # | 维度 | 本体 / 知识图谱 | KT（v3.15） | KT 强弱 |
|---|---|---|---|---|
| 1 | 定位 | 语义模型 / 实例图，偏 schema 与数据管理 | 文档知识编译 + 证据审计 + 论证评估 | 不同赛道 |
| 2 | 知识原子 | 三元组 / 节点-边 | 不可变 claim（锚定原文）+ edge + 论证图节点 | KT 更强证据绑定 |
| 3 | Schema / TBox | OWL 本体、RDFS、SHACL、上层本体 | L2 `concepts`（canonical_name/aliases/hierarchy），**无形式化公理** | KG/本体强 |
| 4 | 语义假设 | OWA（开放世界）、无唯一名称 | 过程性"已编译/未编译"分离 + `absence_reason` 三态 | 各有适用面 |
| 5 | 推理 | DL 推理机、规则、蕴含 | L3 四种确定性传递规则 + `assess()` 最小不动点 AND/OR | KG 表达力强；KT 更可控 |
| 6 | 不确定性 | OWL 无；KGE 概率性 | hedge、confidence、六档 grade、provenance 类 | KT 显著更强 |
| 7 | 溯源 | PROV-O（实体/活动/代理） | anchor(span+quote/selector+payload hash) + Turn + claimset_hash + 治理记录 | KT 更强（字符级）；标准性弱 |
| 8 | 冲突/修订 | 不一致即全局不一致；人工/规则修订 | 显式 conflict 边、不自动选边、`resolved_by≠model`、失效闭包只标不改 | KT 显著更强 |
| 9 | 版本/时间 | 时序 KG、双时态、四元组 | append-only MVCC、view_version、registry_version 正交、as_of | KT 强；缺有效时间区间推理 |
| 10 | 质量校验 | SHACL、质量维度 | LayerNorm + K1–K94 + Sandbox + CAS 原子提交 | KT 流程强；SHACL 标准化 |
| 11 | 检索/查询 | SPARQL/Cypher/遍历/子图 | MRI 四投影索引 + Path A–G + assess() | KT 的纪律强；查询语言缺位 |
| 12 | 多租户 | named graph / RDF dataset | base/overlay 双层、overlay 互不可见、升级重检 | KT 语义更细 |
| 13 | 互操作/标准 | RDF/OWL/SPARQL/PROV-O/JSON-LD | 自有 JSON 目录 + 内部 ID | 明显缺位 |
| 14 | LLM 治理 | LLM 自由抽取（GraphRAG 等） | C1–C12 白名单、角色/底座隔离、LLM 输出非证据、规则控制器 | KT 显著更强 |

---

## 4. 逐维度深度分析

### 4.1 TBox / ABox：本体是"类与公理"，KT 是"断言 + 轻量分类"

本体区分 TBox（类、属性、公理）与 ABox（个体断言）。KT 的 `claims/` 是 ABox：每条 claim 带 `content_type`、`modality`、`anchor`、`status`、`confidence` 等，是"一个已锚定的断言"。KT 没有 TBox 的对应物：

- **L2 `concepts/`**：只有 `canonical_name`、`aliases`、`hierarchy{parent, children}`（`knowledge_store_spec:§4.1` L2 行）。这是**分类法**（taxonomy）级别，没有类公理（无 disjoint、无基数、无 domain/range、无属性特征），也没有形式语义。
- **L4 `norms/`**：道义条目（obligation/prohibition/permission），是规范轨道内容，不是本体公理。
- **`world/` 注册表**：条目是 `statement` 级的世界知识（单位换算、标准条文、定义），按 W1–W3 分级（`world_knowledge_spec:§4.1`）。它最接近"共享背景知识"，但仍是**实例化的 statement 注册表**，没有类/属性结构，也没有公理。

因此，KT 目前是"事实图谱 + 论证图 + 分类法 + 背景条目"，不是"本体 + 知识图谱"的组合。它没有类层次的推理（例如"A 是 B 的子类，B 被禁用，则 A 被禁用"只能靠 L4/L3 的规则脚本表达，不能靠本体分类地表达），也没有属性约束来阻止"给一个人填了字符串类型的属性"这类错误——这类约束目前由 LayerNorm/不变量以外的方式承担，没有形式化的 shape。

**影响**：这不妨碍 KT 现有目标（文档忠实抽取与论证评估），但限制了"跨系统共享同一语义模型"的能力，也使得"概念层"的校验（如两个 concept 被声明互斥却又同时挂在同一 claim 上）无法形式化拦截。

### 4.2 语义假设：OWA 与 KT 的"已编译 / 未编译"分离

OWL 默认 OWA：查询不到不等于假；推理机只能在已有公理下做蕴含。KT 的做法不同，但精神相通：KT 的"缺失语义"是显式三态的——`not_compiled` / `not_in_source` / `asserted_absent`（主文档 §7.2 与 K43），并明确"`capability_bitmap=false` → 回答'未编译该维度'，不得回答'没有相关规定'"。这实际上比 OWA 的"未知就是未知"更可操作：区分"没编译""源里没有""源里明确说没有"。

反过来说，KT **不是** OWA 意义上的逻辑系统：它没有"从公理蕴含出新事实"的机制，也没有 UNA 处理；L2 的 alias 归一化是名称匹配，不是 `owl:sameAs` 语义。如果引入本体，需要决定是"KT 的 `not_compiled` 语义优先、本体仅作约束校验"，而不是让 OWL 的 OWA 默认把未编译维度说成开放。KT 现有设计已经明确这一点（能力位图 + 缺口清单），这是一个应当保持的边界。

### 4.3 推理：DL 推理机 vs KT 的确定性规则 + 最小不动点闭包

OWL 的推理是**蕴含（entailment）**：从 TBox 公理 + ABox 事实推导出未显式声明的事实（分类、实例检查、一致性检查）。表达力随本体呈现爆炸性增长（OWL DL 为 N2EXPTIME-complete，EL/QL/RL 为工程可接受的多项式/低复杂度片段）。

KT 的推理是克制且可审计的：

- **L3 四种确定性传递规则**：传递闭包、逆否推理、时序传递、层级传递（主文档 §4 Layer 3）。明确**不支持**否定传递、概率传递、跨域类比。
- **每条推理产物必须 `content_type=inferred`**（K31），带 `premises` 链，跳数衰减（K32），跨 Turn 审计（K33）。
- **论证图层 `assess()`**：对已编译论证图做最小不动点闭包，AND 必需前提不可缩小、OR 独立路径取最高，输出 `closed/supported/assumed/open/conflicted/retracted` 六档 + 缺口清单（`argument_graph_spec:§4.3`）。**只算不写**（K56）。
- **推理步独立成节点**（K55），禁止 claim→claim 直接 `supports`，必须经过 `reasoning_step`——推理是显式的第一类公民，而不是隐式蕴含。

对照：OWL 推理的结果是"真值蕴含"，没有档位、没有 provenance 标注、没有"前提被撤回则整条 AND 路径失效"的局部化处理；DL 的不一致是全局的（一个矛盾使 ontology inconsistent），而 KT 的冲突是局部登记（矛盾不自动选边，K40），并用失效闭包投影（§7.8 / K44）标出受影响节点而不写回状态。**KT 在"冲突的局部化、审计性、可解释性"上优于教科书的 DL 语义；在"推理表达力与形式保证"上弱于 DL。**

可借鉴点：把 L3 的确定性规则子集映射为 **OWL 2 RL / SHACL Rules** 的声明式规则（Datalog 风格），得到一个"可与外部交换、可用现成规则引擎独立校验"的规则集；但权威判定仍是 KT 自己的确定性实现（理由：规则要携带 KT 的 provenance/档位语义，OWL RL 表达不了）。

### 4.4 不确定性：KG 的缺口正是 KT 的强项

本体/OWL 是二值逻辑：事实要么为真要么不为真（不一致则整个 KB 爆掉），没有置信度、没有 hedge、没有"来源权威等级"。KGE 虽然能给出概率，但那是统计补全分数，不可解释、不可审计，不能当证据。

KT 的不确定性是结构化、可传播、可审计的：`hedge_score`、`hedge_annotations`、`confidence_bounds{source, structure, extraction}`、`content_type`、`provenance` 类（observed/computed/inferred/hypothesized）、`status` 五态 + `effective_status` 投影、六档论证档位、缺口清单、`world_tier` W1–W3。这些在 KG/本体文献中通常只被笼统归为 "trust/provenance" 或 "fuzzy ontology"，很少有成体系的规格级定义。**这是 KT 可以反向输出给 KG 社区的核心设计。**

### 4.5 溯源：PROV-O 与 KT 的 anchor 模型

PROV-O 的三元组是：`Entity`（被生成物）—`wasGeneratedBy`→ `Activity`（过程）—`wasAssociatedWith`→ `Agent`；`Entity`—`wasDerivedFrom`→ `Entity`；`Activity`—`used`→ `Entity`。它是**过程级**溯源：回答了"谁在什么时候用什么生成了什么"。

KT 的溯源有两级且更细：

- **字符级锚点**：`anchor{doc_id, section, span, quote}`（或代码/表格的 selector + payload hash，`structured_intake_spec:§3.5`），并通过 `claimset_hash`、`doc_hash` 冻结（K21）——这比 PROV-O 的 Entity 粒度细得多，是"可逐字核对的证据截面"。
- **过程级**：`Turn`（编译管道的一次执行）≈ Activity；源文档 ≈ Entity；抽取器/Agent ≈ Agent；`claimset_hash_binding`、治理记录的 `base_view_version` 等提供版本绑定。

**映射**（建议的兼容层，不改变 KT 内部结构）：

| KT 概念 | PROV-O 对应 |
|---|---|
| `document` (doc_id, doc_hash) | `prov:Entity` |
| `Turn` (turn_id, claimset_hash) | `prov:Activity` |
| `claim` | `prov:Entity`，`prov:wasGeneratedBy` Turn |
| `reasoning_step` / `inferred_relations` | `prov:Entity`，`prov:wasDerivedFrom` premises |
| extractor / agent / LLM 调用点（C1–C12） | `prov:Agent` / `prov:SoftwareAgent` |
| `supersedes` | 可映射为 `prov:wasDerivedFrom` + 版本备注，或独立关系 |
| 治理记录（verified/disputed/withdrawn） | `prov:Activity` + `prov:wasAssociatedWith` operator |

KT 现有字段已足够导出 JSON-LD/PROV-O 视图；缺的是"标准化词表与可交换序列化"这一层。

### 4.6 冲突与修订：DL 的全局不一致 vs KT 的局部冲突登记

OWL 的 inconsistency 是全局的：一个 `disjointWith` 被违反，整个本体不可满足，推理机通常拒绝或标记 inconsistency。实务中要么在建模时回避、要么交给 belief revision 研究，工程上难以"局部容忍冲突"。

KT 的选择是：**冲突本身就是一等公民**。矛盾值必须显式登记 `contradiction` 边（K41），进入 `review_queue`，`resolved_by ∈ {human, rule:authority, rule:recency, rule:non_negotiable}`、**永不为 `model`**（K40）；低权威不得自动取代高权威（K12）；未解反驳按反驳语义聚合（≥支持档位 → `conflicted`，否则降一档，K58）；`supersession` 只在不显式声明或高权威否定低权威时自动处理（K10）；失效闭包沿论证边传播只标 `stale` / `affected_by_upstream_change`，不写回 status/confidence/grade（§7.8 / K63/K64）。

这套语义在 KG/本体社区是稀缺的：DL 没有"局部未解冲突 + 档位降级"的标准化语义；KG 构建系统多把冲突当"数据清洗"处理，直接覆盖或丢弃。KT 的"冲突不自动选边 + 档位表达下界"是更适合审计与监管场景的设计。

### 4.7 版本与时间：MVCC 视图 vs 时序/双时态 KG

时序 KG 的研究关注 `valid time`（事实在现实中何时成立）与 `transaction time`（系统何时记录），四元组/区间标注是常见方案。KT 的版本模型是**系统内的 MVCC 快照**：`view_version` 由 Turn 推进，`effective_status(claim, view_version)` 按 `base_view_version` 投影（历史视图不读取未来事件，K42 精神）；`registry_version` 与 `view_version` 正交（世界知识修订不产生 Turn、不改 current_view）；`as_of` 与 `effective_date` 用于内容时间（K38 相对时间消歧）。

KT 的时间建模强在**可回溯与隔离**（append-only、Sandbox、CAS、checkpoint、多租户 overlay 视图），弱在**有效时间区间与时间推理**：它没有"这个事实在 2024-01 到 2024-06 成立"的结构化区间语义，只有 `as_of` 标量与 `effective_date`；时序传递仅限"时间锚点可验证"的 before 关系。若未来需要"某规范在时间线上哪一版适用"，可借鉴双时态模型，在 claim 上增加 `valid_from`/`valid_to` 与交易时间（`turn_id` 已隐含），同时不要破坏 append-only。

### 4.8 检索与查询：SPARQL/Cypher vs KT 的 MRI 四投影 + Path A–G

KG 的检索是"查询语言 + 图遍历"：SPARQL 精确匹配 RDF 图模式，Cypher 做路径/模式匹配；GraphRAG 则用 LLM 抽取图 + 社区摘要做"全局 sensemaking"。

KT 的检索层是 **MRI（多维检索索引层）**：在统一论证图上建四个正交物理投影索引——时序（temporal）、语义（semantic）、因果（causal）、缺口（gap）；检索流程是"种子定位 → 因果闭包 → 跨索引联合 → `assess(subgraph=…)`"（`dag_retrieval_spec:§3.1`、`query_runtime_spec:§4.11`），返回 `retrieval_metadata{seed_count, closure_size, retrieval_path, truncated, index_hits}`；查询按 Path A–G 分流，且每条回答必须附 citations/world_citations、档位与缺口（§7.2）。

对照结论：KT 检索的**证据纪律**比 GraphRAG 严格得多（GraphRAG 的社区摘要由 LLM 生成、不保证 anchor，且没有冲突语义）；GraphRAG 的**全局主题摘要**则是 KT 当前没有的能力——KT 的检索以 claim 为中心，缺少"整个语料的主题/社区级汇总"这一层。可借鉴点：为 KT 增加"社区摘要"式的派生视图，但必须标 `synthesized`（不进证据链、不能作为 citation），只作为查询导航提示，避免污染证据资格。

### 4.9 LLM 治理：KT 的 C1–C12 白名单远严于主流 KG 构建

LLM 时代的 KG 构建（GraphRAG、LLM-guided ontology KG）普遍把 LLM 直接当作抽取器：LLM 抽出的三元组直接进图，质量靠 prompt、few-shot、事后评估。结果是"LLM 幻觉直接变成图里的事实"。

KT 对此有系统性的治理：

- **LLM 调用点白名单 C1–C12**（主文档 §3.4.1），白名单外禁止调用（K48）；
- **角色/底座隔离**：裁判 ≠ 生成者，V1/V2 不同底座（K22），C4/K49；
- **LLM 输出是假设不是事实**：`hypothesized` 不得进论证图（K60/K68），`inferred` 必须标 `content_type` 与 premises；
- **规则化控制器**：终止/剪枝由结构信号决定，模型自评只能参考（§7.5.5、K66）；
- **答案级证据纪律**：无完整支持证明不得以断言语气输出（K68）；
- **世界知识不由 LLM 填写 tier**（K69），LLM 只能产出 `world_registry_proposal` 进 review_queue。

这套治理是 KT 相对整个 KG/LLM 社区最超前的部分。可反向借鉴给 KG 构建流水线：把"LLM 抽取 → 图"改为"LLM 提议 → 锚定校验 → 审核 → 入库"。

### 4.10 互操作与标准：KT 最大的结构性缺口

KT 的存储是自有 JSON 目录（`claims/`、`edges/`、`arguments/`、`governance/`、`world/` …），ID 是内部字符串（`claim_turn003_042`），序列化是 JSONC，没有 URI、没有 RDF/OWL/SPARQL 接口，也没有本体复用或本体对齐（L2 只有 `aliases` 名称归一，不是 `owl:sameAs` 等价语义）。这带来三个限制：

1. **无法与外部 KG/本体直接交换**：不能把 KT 的概念层接到 FIBO/SNOMED/Schema.org，也不能把外部本体约束导入 KT。
2. **无法做跨系统实体对齐**：`concepts/` 是 KT 内生的，没有与外部 URI 的映射。
3. **缺少标准查询接口**：外部系统只能调 KT 的 API（若实现），不能 SPARQL 查询。

这是否是问题取决于 KT 的定位：如果 KT 是"自包含的文档知识编译系统"，内部 ID 足够且更简单；如果 KT 要成为"可集成的知识基础设施"，就需要一层标准导出/导入接口。可行方案是**内部 JSON 为权威，导出层做 RDF/JSON-LD/PROV-O 映射**——不改变现有不变量与规格语义。

### 4.11 质量校验：LayerNorm / K 不变量 vs SHACL

SHACL 是"用 shape 描述 RDF 图必须满足的形状"，用于数据质量校验。KT 的对应物更强但也更耦合：

- **LayerNorm**：层间契约校验（格式 + 不变量），失败则整个 Turn 丢弃（K36）；
- **K1–K94 不变量**：覆盖锚点、数字守恒、多视图分歧、版本不可变、门控、跨文档一致性、失效闭包等；
- **Sandbox + CAS 原子提交**：先写临时目录、LayerNorm 全过才原子提交（`knowledge_store_spec:§4.7`）；
- **`partial_with_gaps`**：单元级失败隔离。

SHACL 的优势是：标准、可共享、可独立验证（外部工具可跑同一套 shape）。KT 的 LayerNorm 是流程内的、与不变量 K 编号耦合的。可借鉴点：对"形状类"约束（如 claim 必含 anchor、quote 必须等于 span 内容、modality 取值合法、world entry 必含 review_record）写一份等价的 SHACL shapes，作为**独立的第二意见校验**（不替代权威 LayerNorm）。

### 4.12 多租户与权限：base/overlay vs named graph

KG 系统常用 named graph / RDF dataset 做数据分区与访问控制，但很少有规格化的多租户语义。KT 的 multi-tenant 规格定义了双层：共享只读基座 `base/` + 用户私有覆盖层 `overlay/{user_id}/`，overlay 可扩展/冲突登记但不可改写或使 base 失效；overlay 之间互不可见；基座升级时对活跃 overlay 做增量冲突重检测；overlay → base 有提升审核通道（K74–K78）。这比 named graph 更细、更可审计。

---

## 5. KT 的独特设计（对本体/KG 社区有反向借鉴价值）

1. **逐字锚定 + 锚点保真**：`anchor.quote` 必须逐字等于冻结源版本的 span（K1），数字守恒（K5）；没有别的 KG 体系把"文档说了什么"与"文档说的对不对"分得这么清（§0.5 的 faithfulness vs veracity）。
2. **证据资格是显式判定的，不是"在库里就是证据"**：只有 `observed` + `verbatim` + 锚点有效 + `status ∈ {verified, asserted}` 的 claim 才能成为 argument graph 的 `evidence` 节点（K68）；推理步、假设、世界知识都不是 evidence。
3. **档位只算不写**：`assess()` 的六档是查询期派生、不写回 claim.status（K56），避免"一次推理结论污染事实层"。
4. **冲突不自动选边**：`resolved_by` 永不等于 `model`（K40），未解冲突并列呈现。
5. **失效闭包只标不改**：上游变更沿论证边传播为 `stale` / `affected_by_upstream_change` 派生标记，不改状态、不改置信度、不改档位（K63/K64）。
6. **治理记录投影**：claim 文件只保存创建时初始状态；后续 `verified/disputed/withdrawn/superseded` 全是 append-only 治理记录，按 `view_version` 投影（K42）。
7. **世界知识的信任分级**：W1/W2/W3 三分，且用于 `external_premise` 的档位封顶（W1/W2 → 最多 `supported`，W3 → 最多 `assumed`，不得 `closed`）。
8. **LLM 角色隔离 + 白名单 + 规则控制器**：生成 ≠ 校验、裁判 ≠ 抽取、模型自评不作剪枝依据。
9. **Sandbox + CAS + checkpoint 的工程闭环**：多租户、恢复、幂等回填。

这九点中，至少 1–6 在 KG/本体工程文献中缺乏同等级别的标准化表述，是 KT 可以沉淀为方法论输出的部分。

---

## 6. 引入本体论/知识图谱的可行借鉴（建议清单）

以下建议按"投入/收益"排序，均为可选增强，不要求修改现有不变量。

| 优先级 | 建议 | 做法 | 风险 / 边界 |
|---|---|---|---|
| 中 | **A. 轻量 TBox 接口** | 从 L2 `concepts` + L4 `norms` 抽取类/关系/约束，用 OWL 2 EL 或 SHACL 表达；TBox 单独文件、版本化 | 不得让 OWL 语义改写 KT 的 `not_compiled`/冲突语义；TBox 是派生视图 |
| 中 | **B. 规则声明化** | 把 L3 四种传递规则 + `assess()` 的 AND/OR 闭包写成 OWL 2 RL / SHACL Rules 声明；用现成规则引擎做独立交叉校验 | 权威判定仍是 KT 确定性实现；规则引擎结果只作第二意见 |
| 中 | **C. 标准导出层** | 导出 JSON-LD/RDF：claim→Entity、Turn→Activity、reasoning_step→wasDerivedFrom、agent→Agent；concept 映射 SKOS/owl:Class；提供只读 SPARQL endpoint | 内部 JSON 为权威；导出是只读派生，不影响 K 不变量 |
| 中 | **D. 本体对齐 / 复用** | 给 `concepts` 增加 external URI / `skos:exactMatch` / `owl:sameAs` 映射；导入 Schema.org/FIBO/领域本体做参考词表 | alias 归一 ≠ 形式等价；`sameAs` 需谨慎（错误对齐会传播错误） |
| 中 | **E. SHACL 形状作为第二校验** | 对形状类不变量（anchor 必填、quote 逐字、modality 枚举、world review_record 非空）写 SHACL shapes，与 LayerNorm 并行跑 | 不替代 LayerNorm；失败处理沿用 Sandbox 丢弃语义 |
| 低 | **F. 实体消解/匹配** | 引入 ontology matching 的置信度与人工审核工作流；把 L2 对齐结果挂 review_queue | 不要自动合并实体；沿用"冲突不自动选边" |
| 低 | **G. 社区摘要式全局检索** | 借鉴 GraphRAG 的社区检测 + 摘要，作为 `synthesized` 派生视图，仅导航用 | 摘要不得进证据链/citations；不得当 claim |
| 低 | **H. 本体演化治理** | 用与世界知识注册表相同的"proposal → review_queue → 人工审批 → 新版本"流程管理 TBox 演化；LLM 只提议 | 不进 K42 五状态表；独立版本线 |
| 低 | **I. 双时态建模** | 在 claim 上增加 `valid_from`/`valid_to` 与交易时间（`turn_id` 已隐含），支持时间区间查询 | 保持 append-only；区间冲突仍走冲突登记 |

**不建议**：

- 不要用 OWL DL 推理机替代 KT 的确定性算子来判断证据资格或档位——DL 的"蕴含为真"无法表达 KT 的 provenance/档位/缺口语义；
- 不要把 OWA 的"未知即可能"当作 `not_compiled` 的同义词——KT 要求显式声明未编译维度，而不是开放地猜测；
- 不要让 LLM 直接把抽取结果写进 `claims/`（这恰是 GraphRAG 等方案的通病）——KT 的白名单/锚定/审核流程必须保留。

---

## 7. 结论

用一句话概括：**本体论/知识图谱回答的是"知识如何以类和关系的形式被共享与推理"，KT 回答的是"知识如何从文档中被忠实编译、审计、治理并在冲突下保持诚实"。** 二者不是替代关系，而是互补：

- KT 的 ABox-like claim 层、TBox 缺失、标准互操作缺位，是"可补的接口问题"，补法应是**可选导出/映射层**，而不是把 KT 改造成语义网本体库。
- KT 的证据纪律、冲突治理、版本与审计、LLM 治理是 KG/本体社区明显稀缺的能力，应当保留并可作为方法论输出。
- 若只做一件事：**做 C（标准导出层）+ A（轻量 TBox）的 MVP**——这能以最小代价打开与既有 KG/本体生态的互操作，同时不触碰 KT 的不变量与核心语义。

---

## 8. 参考来源

- W3C OWL 2 概览：https://www.w3.org/OWL/
- W3C OWL 2 Profiles（EL/QL/RL 复杂度与限制）：https://www.w3.org/TR/owl2-profiles/
- W3C PROV-O：https://www.w3.org/TR/prov-o/
- Ontology vs Knowledge Graph（TBox/ABox、推理、取舍）：https://atlan.com/know/ai-agent/knowledge-graph/ontology-vs-knowledge-graph/
- "Construction of Knowledge Graphs: State and Challenges"（arXiv:2302.11509）：https://arxiv.org/abs/2302.11509
- Pan et al., "Unifying Large Language Models and Knowledge Graphs: A Roadmap"（arXiv:2306.08302）：https://arxiv.org/abs/2306.08302
- GraphRAG 综述（arXiv:2501.13958）：https://arxiv.org/abs/2501.13958
- Microsoft Research GraphRAG 博客：https://www.microsoft.com/en-us/research/blog/graphrag-unlocking-llm-discovery-on-narrative-private-data/
- Keet, "An Introduction to Ontology Engineering"：https://people.cs.uct.ac.za/~mkeet/files/OEbookV1.pdf
- "Ontology-Aware Prompting for Knowledge Graph Construction"：https://papers.dice-research.org/2026/SEMANTiCs_Ontology_Aware_KGC/public.pdf
- "LLM-Guided Ontology-Driven Knowledge Graph Construction"：https://hal.science/hal-05740878v1/file/main.pdf
- 对比基线文档：`knowledge_transformer_architecture_v3.md`（v3.15）、`specs/knowledge_store_spec.md`、`specs/argument_graph_spec.md`、`specs/world_knowledge_spec.md`、`specs/dag_retrieval_spec.md`、`specs/query_runtime_spec.md`、`specs/multi_tenant_spec.md`

