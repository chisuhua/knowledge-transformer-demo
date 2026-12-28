# ADR-knowledge-001 · knowledge 域的形态与接地判定边界

## 元数据

| 项 | 值 |
|---|---|
| Status | **`Accepted`**（2026-12-28 转正批次；起草审稿闭合 —— oracle 1 轮（`REJECT` → 全部处置）+ critic 4 轮（第 1 轮 `REJECT`（4 BLOCKER）→ 第 2 轮 B1–B4 闭合 / 新 B5 `REJECT` → 第 3 轮 B5 闭合 / 新 B6 `REJECT`（第 3、4 轮经用户逐轮批准）→ 第 4 轮 B6 闭合、`APPROVE` / `mergeable: yes` / 零 BLOCKER）⇒ BLOCKER 全闭且经复审确认闭合；关联 change `knowledge-qa-e2e` 已实施并归档（2026-12-19），门禁侧配套 `compiler-gate-domain-param` 已先于本 change 落地。**Verification 复选框：2026-12-28 同步批次勾选 1/6（AC2 已勾；AC1 / AC3–AC6 仍未勾，见 Verification 章）；change 级验收 ≠ 本文 Verification 全通过（Accepted = 决策生效）**；转正审稿见 `.rddf/reviews/ADR-compiler-002-knowledge-001-acceptance-review.md`；AC2 同步审稿见 `.rddf/reviews/ADR-knowledge-001-ac2-verification-sync.md`） |
| Date | 2026-12-19；2026-12-28 转正批次；2026-12-28 AC2 Verification 同步批次 |
| Author | architect session（本仓库） |
| Parent | `ADR-design-011`（目录边界与单实现铁律）、`ADR-compiler-001`（Prompt 制品层）、`docs/architecture/prompt-artifact-layer.md`（机制真源） |
| 与既有决策的关系 | **不取代**既有决策；由 `ADR-design-011` §1 的目录边界**推导**而来，并复用 `ADR-design-003` 的固定时钟裁决 |
| 关联 change | `knowledge-qa-e2e`（**已实施并归档** 2026-12-19；归档目录 `openspec/changes/archive/2026-12-19-knowledge-qa-e2e/`；impl `a01f4af` / `ef071b7`（分支内 master 同步 merge `4f502c0`、分支 deferral 提交 `4959f37`）；主干验收任务勾选 `e0e64ae`；archive `6106521`；verify `.rddf/reviews/knowledge-qa-e2e-verify.md`（报告入库 commit `5f2aa31`，系事后补提交归档时遗漏的报告、非验收执行提交；第 2 轮离线复验 HEAD `4959f37` 通过）；先后顺序经 `BASE = 50a04f4`（门禁 change archive 提交）印证）。⚠️ 本 ADR 的门禁侧配套 change = `compiler-gate-domain-param`（`ADR-compiler-002`），**已先于**本 change 落地（2026-12-19）⇒ 顺序约束已满足 |
| AC 映射 | 本文 Verification 章 **AC1–AC6** ⇒ change `knowledge-qa-e2e` 的验收项：**AC1→V1**、**AC2→V2a+V2b+V2c**、**AC3→V3**、**AC4→V4a+V4b**、**AC5→V5**、**AC6→V6**；另 **V7** 覆盖 `ADR-compiler-002` AC3/AC5，**V8–V15** 为本轮 metis 复审补入的审计面（change 级：`knowledge-qa-e2e` V1–V15 通过；**change 级 ≠ 本文 Verification 全通过**；本文复选框：2026-12-28 同步批次后 AC2 已勾选（1/6），其余 AC1 / AC3–AC6 保持 `[ ]`（见 `.rddf/reviews/ADR-knowledge-001-ac2-verification-sync.md`）；逐项证据/边界见转正报告） |
| 审稿报告 | `.rddf/reviews/knowledge-domain-architecture.md`（本批 2 篇 ADR + 4 篇机制文档**一并审**，报告合一）；转正（2026-12-28）：`.rddf/reviews/ADR-compiler-002-knowledge-001-acceptance-review.md`；AC2 同步（2026-12-28）：`.rddf/reviews/ADR-knowledge-001-ac2-verification-sync.md` |
| 验收证据 | `knowledge-qa-e2e`：verify `.rddf/reviews/knowledge-qa-e2e-verify.md`（报告入库 commit `5f2aa31`，系事后补提交归档时遗漏的报告、非验收执行提交；**V1–V15 通过（离线口径）**，第 2 轮离线复验 HEAD `4959f37`、已用轮次 2/3；§8 另记 `rdd-verifier` 20 AC pass，报告记 `codebase_commit=94f85ce`）；`compiler-gate-domain-param`：verify `.rddf/reviews/compiler-gate-domain-param-verify.md`（报告提交 `1a1a2ce`；**`G1–G7` 全 pass**） |
| 审查域 | 其他审查（本文是**项目内**架构文档，不属 `~/.config/opencode/` 治理面） |

## 背景与问题

本仓已有一条完整编译链：design 域把一句话需求编译成架构文档与决策，plan 域编译成实施计划，exec 域落到实施与独立验证。其**核心主张**是「模型不参与判定」：模型只产结构化 patch（`ops`），「这份图自洽吗」全部由确定性代码回答（见 `README.md` §1）。

现在要求新增一个能力：**知识库问答**——输入一份或多份文档，用户提问，系统依据文档内容回答。这个需求看起来像 RAG，但它在本仓语境里的价值不是「做个 RAG」，而是**第二个域的垂直切片**：它检验 `ADR-design-011` 立下的「`compiler/kernel/` 维度无关、域实现可插拔」是不是真的（README §3 的核心主张至今只由 design 一个域证明过）。

真正的难题有三个，逐一摆清：

1. **接地性怎么判？** RAG 最常见的失败是模型「引用了看起来相关、但不是原文」的内容，或引用外部知识，或干脆拒答了本可回答的问题。这三者的共同点是**语义判定**。若用词面代理指标（关键词重叠率、长度比、同义词表）去「判定」，那是**伪称机判**——比明写「不可判」更坏，因为它让不可判的东西看起来被管住了。
2. **自由文本的「相等」有多种口径。** 子串 / 等长切片 / 空白折叠 / 大小写折叠 / Unicode NFC-NFD / JSON 转义解码前后——每种口径都自洽，实现者各挑一个 ⇒ 谓词在不同实现下含义不同 ⇒ 「机判」名存实亡。
3. **模型能碰什么，决定了哪些失败模式可达。** 若模型能创建文档/片段节点，它就能把外部文档引入本次运行，「禁外部知识」就必须在语义层判——那不可判。反之，若模型只能引用**已存在且本次投影给它**的片段，则「外部知识」在**结构上**就不可达 ⇒ 剩下的不可判部分被压到最小。

⇒ 这三条决定了本文的决策不是「选一个 RAG 框架」，而是**划定判定面**：哪些能判、怎么判；哪些判不了，就明写判不了。

## 决策

**唯一决策**：knowledge 域采用「**确定性摄取 + 确定性检索 + 模型只产答案与引用 + 确定性接地判定**」的形态；接地性判据限定为**结构与字面判据**（引用可达 / 逐字保真 / 候选集闭包 / 题答一一对应），「答案是否被引文支撑」与「拒答是否恰当」**显式声明为不可机判的盲区**。

以下三部分是该决策的组成部分，**不是三个可独立回滚的决策**（决策二由决策一导出，决策三是决策一在目录上的落点）：

### 决策一 · 四段职责划分

| 段 | 责任人 | 可确定性 | 产出 |
|---|---|---|---|
| **摄取** | 编排层（**无模型**） | 纯确定性 | `DOC` / `PASSAGE` 节点 + `contains` 边 |
| **检索** | 编排层（**无模型**） | 纯确定性 | `QUESTION` 节点 + **冻结**的 `candidates` |
| **回答** | 模型角色 `answerer`（**按题调用**） | 模型 | `ANSWER` 节点 + `citations[]` + `answered_by` 边 |
| **判定** | 域实现（**无模型**） | 纯确定性 | 逐条谓词判定（KG0–KG5）与失败项 |

**关键点：检索不交给模型。** 若让模型自己挑引用哪些片段，「引用是否来自模型有权看到的片段」这一判据（KG4）就无从成立——模型选什么都是「有权看到的」。⇒ 候选集必须由模型之外的确定性过程给定并**冻结进图**（否则重试轮次的判据范围会漂移，谓词不稳定、失败分类不可复现）。

**关键点：回答按题调用。** 一次调用只投影**该题**的候选集与问题文本 ⇒ 读集是最小可见范围。代价：KG5 的全局量词（「每题恰一个答案」「每个答案恰归属一题」）在逐题作答过程中**必然为假**（其余题还没答）⇒ KG5 带**求值范围**（单题半边 / 全图半边），全局半边延至终态判定（口径见 `knowledge-e2e-stage-validation.md` §2.1）。

**关键点：摄取与检索都是确定性前置**，与 design 域的 `SH-001` / `V-001` 前置同型——它们不是模型语义职责，不该消耗模型预算，也不该让模型有改写余地。

### 决策二 · 接地性判据的边界（判什么 / 明写不判什么）

**判**（全部纯结构或纯字面，判定式见 `docs/architecture/knowledge-e2e-predicates.md`）：

| 判据 | 判什么 |
|---|---|
| **KG0** | 切片与原文错位（摄取保真）——一切接地判定的地基 |
| **KG1** | 答案形态闭包：`answered`/`unanswerable` 二分，引用数与拒答理由的有无，矛盾形态 |
| **KG2** | 引用可达：被引片段存在、归属唯一 |
| **KG3** | 引用逐字保真：摘录是被引片段的**精确码点**子串 |
| **KG4** | 候选集闭包：被引片段在**本次投影给该题**的候选集内 |
| **KG5** | 题答一一对应：双向唯一，无漏答、无多答、无孤儿。**带求值范围**：单题半边（单次调用可判）/ 全图半边（终态判） |

**明写不判**（盲区登记，不得用弱代理指标冒充）：

- **答案与引文的语义支持关系**——「这段引文是否支撑这句话」是语义判定；
- **拒答是否恰当（含误拒）**——「该答却拒 / 该拒却答」需要判定「文档是否覆盖了这个问题」，而覆盖度是语义判定。⚠️ **误拒是本域已知且接受的代价**：召回不足时模型改口拒答 ⇒ 全部谓词全绿（空引用 ⇒ 相关谓词空集恒真）⇒ 系统**无信号**；
- **候选集是否足够（召回质量）**——属检索质量问题，不是引用合法性问题。⚠️ 仅在模型**强行作答**时部分可见（集外引用被 KG3 / KG4 拦下）；**不得**表述为「召回不足不会静默损失」。

**明写不设**「答案的引文必须出现在某输入文档中」这条谓词：它与 KG3 重复且**判别力更弱**（外部文档的原文逐字抄进 `quote` 时会通过）。「禁外部知识」的可机判部分落在**写鉴权**——模型角色不得创建 `DOC`/`PASSAGE`/`QUESTION`、不得写 `contains` 边 ⇒ 外部文档在结构上不可达；不可判部分落在上面的盲区。

### 决策三 · 落点与登记

| 对象 | 落点 | 依据 |
|---|---|---|
| 域实现（判定 / artifact 投影 / 失败项 / 检索） | `workflow-transformer/knowledge/` | `ADR-design-011` §1：`workflow-transformer/` = 域实现目录 |
| 声明式域包（读集 allowlist / **写集 allowlist** / 受保护字段 / prompt 包） | `compiler/domains/knowledge/`（**只 `.json`/`.yaml`**，prompt 包下另允许 `.md`/`.txt`）；**文件清单以域契约 §4.3 为唯一真源**（4 项），本文不复制清单 | `ADR-design-011` AC2(iii) |
| 端到端示例（编排） | `examples/knowledge-e2e/` | 与 `examples/design-e2e/` 同形 |
| 判定式真源 | `docs/architecture/knowledge-e2e-predicates.md` | 谓词唯一真源纪律（`design-e2e-predicates.md` §0） |
| 域契约 / 阶段矩阵 / 投影 | `docs/architecture/knowledge-e2e-{patch-protocol,stage-validation,projections}.md` | 与 design 域三篇同型 |
| prompt 制品层 | 复用 `compiler/kernel/prompt/`（**零改动**） | `ADR-compiler-001` |

⚠️ **落点是推导结果，不是自由选项**：`ADR-design-011` §1 已把「域实现唯一一份」「`domains/**` 只放数据」「`kernel/` 维度无关」定为铁律 ⇒ knowledge 域的落点**只有一处合法**。本文仍列出被否的落点备选（见选项表）以留痕，不是为了开放选择。

⚠️ **新架构文档的登记落点**：`ADR-design-011` §6 的同步清单是 `design-projection-hardening` 那一批的**原子切换清单**（已封闭）⇒ **不**把 knowledge 的文档追加进去；登记落点是本文的决策三 + `README.md` §3 目录地图。

⚠️ **`README.md` 更新属 builder 动作**：`README.md` 不在 `.rddf/config/arch-docs.json` 的 `arch_paths` 内 ⇒ architect 无写权（先例：`ADR-design-011` §6 把 `.gitignore` 一行标为「builder 动作」）。⇒ 本文只登记落点，落盘归 change 的 builder。

### 决策四 · 门禁登记另立决策

go-live 门禁的域登记从 design 硬编码改为**按域参数化**，横跨 `compiler/` 与所有域（不止 knowledge）⇒ **不并入本文**，另立 `docs/adr/ADR-compiler-002-domain-parametrized-golive-gate.md`（独立、可独立回滚）。

### 回滚路径（本文决策的回退）

本文决策的回退是**平凡且可判**的（因为本轮只新增目录与文档，不改既有实现）：

| 步骤 | 动作 | 可判据 |
|---|---|---|
| 1 | 移除 `examples/knowledge-e2e/`、`workflow-transformer/knowledge/`、`compiler/domains/knowledge/` 三个新增目录 | `git status` 无本域新增路径；既有测试仍全绿 |
| 2 | 删除本文与 4 篇机制文档（`docs/adr/ADR-knowledge-001-*.md`、`docs/architecture/knowledge-e2e-*.md`） | `docs/architecture/` 与 `docs/adr/` 回到本轮前的内容集 |
| 3 | 若第 2 篇 ADR 已落地 ⇒ 按 `ADR-compiler-002` 的 Verification **AC4** 写死的顺序回退（**先**停用/移除 knowledge manifest，**再**回退参数化表） | **顺序搞反**（先回退表、knowledge manifest 仍在）会被 AC2 的双向对账**报出**（不静默） |

⚠️ **本域回滚不触碰既有实现** ⇒ 无需数据迁移、无需回滚 `compiler/kernel/**`（本轮零改动）。⚠️ 若日后 knowledge 已进入 go-live 范围（场景标 `active`），则回滚**必须**先把它降回 `draft` —— 该情形的回滚顺序由 `ADR-compiler-002` 的 AC4 统一约束，本文不另立。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| 1. **形态 A：模型直读全文回答**（无检索、无引用） | 否决 | 接地性**无从判定**：无法确定「这句话依据哪段原文」⇒ 退回「模型输出不可验证」，与全仓命题正面冲突 |
| 2. **形态 B：确定性检索 + 模型作答 + 引用接地判定** | **采纳** | 接地性判据落在结构与字面层 ⇒ 纯确定性可判；模型**强行作答**时集外引用变成**可见失败**（⚠️ 模型改口拒答时**仍不可见**，见 §后果/代价）；完全复用 `compiler/kernel/**` |
| 3. **形态 C：纯确定性抽取式问答**（无模型） | 否决 | 能力上限过低：无法处理归纳、多跳、需改写措辞的问题；且用不上「模型产 patch + 确定性判定」这套已建成的运行时，复用收益为零 |
| 4. **形态 D：把知识库问答做成 design 域的新输入形态**（复用 design 的图与判定） | 否决 | design 域图 schema **封闭**（节点 `additionalProperties: false`、边类型枚举固定），且「产物 = ADR / 架构文档」与「产物 = 答案」语义错位；`raw_requirement` 是单串、`VOICE.span` 只对单串保真 ⇒ 多文档无载体 |
| 5. **落点备选：另立顶层 `knowledge/`** | 否决 | 违反 `ADR-design-011` §1（顶层目录只有 `workflow-transformer/` = 域实现 + `compiler/` = 维度无关运行时） |
| 6. **落点备选：域实现放 `compiler/domains/knowledge/`** | 否决 | 违反 `ADR-design-011` AC2(iii)：`domains/**` 不得存在任何 `.py` |
| 7. **判据备选：用「语义支持度」指标替代盲区登记** | 否决 | **伪称机判**：词面代理会把「引用了相关段落但结论不成立」判为通过，比明写不可判更坏 |

## 后果 / 代价

**正面**

- 接地性有了**可执行的**判据：每条 KG* 有正例与定向反例，可机判、可回喂、可复算。
- 「不可判」被**显式登记**而非隐藏：读者知道这套系统保证什么、不保证什么。
- 域实现零改动复用 `compiler/kernel/**` ⇒ 「内核维度无关」从单域主张变成**双域证据**。
- 与 design 域同构 ⇒ 仓内既有读者可对照理解；示例编排层的形状（run 目录、台账、证据提升、失败分类）可复用。

**负面**

- **能力上限被「候选集」锁住**：模型只能引用召回的片段 ⇒ 召回不足时它**在候选集内无解**。这是为可判定性付的价。
- 拒答质量不可控：模型可能误拒（明明有答案却拒），系统看不出来。
- 答案正文的无据断言抓不到：接地性只管「引用逐字来自原文」，不管「引文支撑答案」。
- 端到端示例需要一套新的夹具文档与用例（合成数据），增加维护面。

**风险**

| 风险 | 缓解 |
|---|---|
| 实施时把「语义支持」偷偷实现成关键词重叠 ⇒ 伪称机判 | 盲区登记在真源 §10，并列为**红线**：真源出现代理指标即按 BLOCKER 处置 |
| 实施时把 K2 投影改成「投影全部片段」以提高召回 ⇒ KG4 恒真、判别力归零 | 读集收窄判据写进域契约 §4.2；断言落点 = `compiler/tests/` 侧域包契约测试 + 示例层 canary 断言（**不是** go-live 门禁） |
| 实施时把 `QUESTION.candidates` 留成每次现算 ⇒ 重试轮次判据漂移、失败分类不可复现 | 候选集冻结进图（真源 §2.3）；KG4 的判据对象是**图内两个集合的关系** |
| 门禁登记漏做 ⇒ `compiler/tests/test_prompt_rollout_gate.py` 的两处硬编码域集合测试变红 | 另立 `ADR-compiler-002`，本文 §「决策四」只留指针 |

## Verification（可勾选验收判据）

> 前瞻判据：每条都可在实施后**实测**，不是已跑完的日志。

> ⚠️ 2026-12-28 转正注：以下判据文本与复选框保持不变（AC1–AC6 均未勾）；`Accepted` = 决策生效，change 级验收（V1–V15 通过）≠ 本文 Verification 全通过；逐 AC 的支撑证据与未覆盖边界见 `.rddf/reviews/ADR-compiler-002-knowledge-001-acceptance-review.md`。AC1 子条括号内「EVENT_NAMES 无此名」为历史前提（见已知限制时点注），AC2 的 KG4/KG3 反例旧归因差已在真源裁定并见转正报告矩阵；均不改判据原文与勾选状态。

> ⚠️ 2026-12-28 AC2 Verification 同步注：按勾选口径（`[x]` = 有持久断言载体且当前实现满足）修正 **AC2 判据措辞**并勾选 AC2 —— 原句「KG4 必须有一条『外部文档的逐字原文被塞进 `quote`、但 `passage_id` 指向输入集内另一片段』的反例且必红」经 oracle+critic `APPROVE` 裁定为**归因错位**（该样本红在 KG3，不证明 KG4 判别力；`.rddf/reviews/knowledge-e2e-predicates-s12-kg4-counterexample.md`），真源 §12 已分两行（`docs/architecture/knowledge-e2e-predicates.md:238-239`：KG3 文本包含对抗 + KG4 专属越界反例）；现按真源改写为两条独立反例。证据：`workflow-transformer/knowledge/tests/test_validate.py`（`ValidateV2Tests` / `ReverseSelfCheckTests`）；其余 AC1 / AC3–AC6 保持 `[ ]`；逐条证据与边界见 `.rddf/reviews/ADR-knowledge-001-ac2-verification-sync.md`。上引 2026-12-28 转正注「AC1–AC6 均未勾 / 不改判据原文与勾选状态」为转正时点陈述，保留不改写。

- [ ] **AC1（内核零改动 + design 零改动）**：`git diff --name-only -- compiler/kernel/**` 为空；`workflow-transformer/design/**`、`compiler/domains/design/**` 的 diff 为空；knowledge 侧**只新增目录**（`workflow-transformer/knowledge/`、`compiler/domains/knowledge/`、`examples/knowledge-e2e/`）与文档。⇒ 这是「内核维度无关」在本域的**可证伪**判据。
  - ⚠️ **已登记偏离**：`run_clock` 台账事件**写不进**既有内核（`ledger.py` 的 `EVENT_NAMES` 无此名且未知事件抛错）⇒ 本域以 `PROJECT_CLOCK` 注入 + `run.json` 记录时钟（见 `knowledge-e2e-projections.md` §3.1）。该偏离**不违反** AC1（AC1 冻结的是 kernel **改动**，不是「kernel 现有能力」）⇒ 但**不得**声称本域满足通用协议 §4 的 `run_clock` 条款。
- [x] **AC2（每条谓词有正例与定向反例）**：KG0–KG5 各有 ≥1 条正例（基线图上谓词为真）与 ≥1 条定向反例（一处变异使其为假）；其中须有两条**独立**反例：**① KG3 文本包含对抗** —— 「外部文档的逐字原文被塞进 `quote`、但 `passage_id` 指向候选集（`C_q`）内另一片段」⇒ 必红（红在 KG3、不红 KG4；若通过说明 KG3 实现成了文本包含判定）；**② KG4 专属越界反例** —— 同一基线图含 `p1`（在 `C_q` 内）与 `p2`（存在但不在 `C_q`），引用指向 `p2` 且 `quote` 逐字取自 `p2.text` ⇒ **只有 KG4 红**（期望码 = KG4 的越界码），KG2 / KG3 须绿（若通过说明 KG4 漏掉候选集闭包判定；②不可由①替代）。✓ 2026-12-28 同步批次落地：`workflow-transformer/knowledge/tests/test_validate.py::ValidateV2Tests::test_kg3_text_containment_adversarial`（①，仅 `KG_CITATION_NOT_VERBATIM` 红、`KG_CITATION_OUT_OF_SCOPE` 不红）、`ValidateV2Tests::test_kg4_out_of_scope_but_exists_and_verbatim`（②，`KG_CITATION_OUT_OF_SCOPE` 红，`KG_CITATION_UNRESOLVED` / `KG_CITATION_NOT_VERBATIM` 不红）；KG0–KG5 基线全绿正例 `CoordinateTests::test_quote_equals_whole_passage_green`（`validate_graph` = `S3_GROUND` 全谓词）、KG0 正例 `ValidateV2Tests::test_kg0_pass`、定向反例见 `ValidateV2Tests`、反向自检见 `ReverseSelfCheckTests`（含 `test_kg3_reverse_text_containment` / `test_kg4_reverse`）。
  - 另须有**一条阴性对照**：候选集为空 + 模型输出 `unanswerable` ⇒ 全部 `KG*` **全绿**（断言「谓词抓不住误拒」这件事被显式登记）。✓ 2026-12-28 同步批次：`ValidateV2Tests::test_v2c_unanswerable_empty_candidates_all_green`。
- [ ] **AC3（模型不能引入外部文档）**：knowledge 域的角色写集断言——`answerer` 的可写节点仅 `ANSWER`、可写边仅 `answered_by`；`DOC` / `PASSAGE` / `QUESTION` / `contains` 落在受保护清单内。断言可执行（读域包 + 断言写集），不是文字描述。
  - ⚠️ **断言对象**：域契约 **§4.3** 的声明式包文件集合中的 **#2（写集 allowlist）+ #3（受保护字段清单）**；该小节是**文件集合的唯一真源**，本文**不复制清单**（复制即产生第二份清单 ⇒ 漂移）。两份均为**纯数据**文件，本轮**落地**。
  - ⚠️ **断言落点** = **`compiler/tests/` 侧的域包契约测试** + **示例层 canary 断言**（模型输出里若出现 `DOC` / `PASSAGE` / `QUESTION` / `contains` ⇒ 断言红）。**不是** go-live 门禁（knowledge 未声明 go-live 范围；门禁亦不判域谓词，见 `ADR-compiler-002` 决策五）。
  - ⚠️ **内核鉴权执行器不适用于本域**：`patch_auth.py` 的默认 allowlist 路径硬编码 design、`arch_choice` 为必传参数、且只消费 `fields` 不消费 `edges` ⇒ knowledge 的写集校验**全部由域实现承担**（见域契约 §4.4）⇒ AC3 的断言因此是**域内自证 + 契约测试**，不是内核强制。
- [ ] **AC4（回喂闭环与失败分类）**：构造一条 KG3 失败（摘录非原文）⇒ K3 重试反馈块非空且含该失败项 ⇒ 重试后修正 ⇒ 终态全绿；构造一条**重试环内不可修**的失败 ⇒ 终态为**未收敛且失败分类非空**（不得「看起来成功」）。
- [ ] **AC5（对抗路径）**：用例「文档未覆盖该问题」必须收敛，且每题 `status == "unanswerable"`、`citations == []`、`refusal_reason` 非空；用例「模型引用未召回片段」必须红在 KG4 且码为 `KG_CITATION_OUT_OF_SCOPE`（与「引用不存在的 id」的 `KG_CITATION_UNRESOLVED` **分码**）。
- [ ] **AC6（不可机判项的诚实登记）**：knowledge 域的机制文档与实现中**不存在**任何语义支持性 / 拒答恰当性的代理指标（关键词重叠率、长度比、同义词表等）；真源 §10 的三条盲区在位，且「误拒不可见」这一条被**显式写明**（不得表述为「召回不足不会静默损失」）；域契约 **§6** 的失败码表与真源编号一一对应且冻结。

## 已知限制

- 本文不裁决切片 1 / 切片 2 的范围切分、文件改动清单、测试写法与 fixture 内容——这些属 `openspec/changes/` 的 `proposal.md` / `design.md` / `tasks.md`。
- 本文不裁决 `ADR-design-004` 归属的时间戳规范化（沿用其未决状态），因此 knowledge 域**不得**声称「同图重放逐字节一致」。（⚠️ `ADR-design-004` **尚未落盘**，`docs/adr/` 下无该文件 ⇒ 按「未裁决」处理。⚠️ 2026-12-28 时点注：`ADR-design-004` 已落盘并于 2026-12-22 `Accepted`（`cbf72d4`；`docs/adr/ADR-design-004-created-at-normalization.md`），其落地 change `design-created-at-normalization` 亦已实施并归档（AC1–AC9 pass，含 AC7 knowledge 项，见 `.rddf/reviews/design-created-at-normalization-verify.md`）：knowledge 的 `project.py` / `harness.py` **已纳入**同一时钟规范化与 `created_at` 哈希域规则（`workflow-transformer/knowledge/project.py:38-41,85-86`、`examples/knowledge-e2e/harness.py:186-188`；`docs/architecture/knowledge-e2e-projections.md:42`），上句「尚未落盘 / 未裁决」的时点前提已过时；现行重放承诺口径以 `knowledge-e2e-projections.md:42,63` 为准（同图 + 同一规范时钟串 ⇒ 逐字节一致，含旧 run 边界，不扩及语义支持或误拒盲区）；本条原文保留不改写。）
- **偏离登记（内核接缝）**：`run_clock` 台账事件写不进既有内核（`ledger.py` 的 `EVENT_NAMES` 无此名 + 未知事件抛错）⇒ 本域以 `PROJECT_CLOCK` 注入 + `run.json` 记录时钟（`knowledge-e2e-projections.md` §3.1）；代价是「仅凭 `events.jsonl` 重放」不足以恢复时钟。**不在本切片内修**（修它要动 `compiler/kernel/**`，与 AC1 冲突）。⚠️ 2026-12-28 时点注：上句「`ledger.py` 的 `EVENT_NAMES` 无此名 / 写不进既有内核」为切片前历史前提；内核 `EVENT_NAMES` 自 `design-created-at-normalization`（2026-12-22）起**已含** `run_clock`（`compiler/kernel/ledger.py:28,43`），**剩余偏离仅是 knowledge 示例未接线**（`examples/knowledge-e2e/harness.py:528,536` 仍写 `run.json` 与 `run_finished.clock`，不写 `run_clock` 台账事件），故「仅凭 `events.jsonl` 重放恢复时钟须并读 `run.json`」的代价仍成立（`knowledge-e2e-projections.md:44-57` 已登记该偏离及「本 ADR 文本同步为范围外后续项」，本注即履行该文本同步）；原文保留不改写。⚠️ 2026-12-28 时点注（后续）：剩余偏离已由 change `knowledge-run-clock-wiring` 消除（impl `fc4220a`；verify `.rddf/reviews/knowledge-run-clock-wiring-verify.md` 8/8 AC pass；归档 `openspec/changes/archive/2026-12-28-knowledge-run-clock-wiring/`）：`examples/knowledge-e2e/harness.py` 的 `run_case` 已写 `events.jsonl` 首行 `run_clock`（`Ledger.append` envelope 形状），`run_case` 本身仍从 `PROJECT_CLOCK` 解析、不读既有台账；恢复入口为 `clock_from_events`（仅凭 `events.jsonl` 校验并返回规范时钟串）与 `resolve_clock(..., restored=...)`（仅委托 `kg_project.resolve_clock`），`replay_recording` 对含 `run_clock` 的台账调用 `clock_from_events(..., run_id=run_dir.name)` 并对存在的带 `clock` 字段的 `run_finished` 行对账、对无 `run_clock` 的旧 run 仅 legacy 放行图重放；**对含 `run_clock` 的新 run**，「仅凭 `events.jsonl` 重放恢复时钟须并读 `run.json`」的代价不再成立（旧 run 无 `run_clock` 时 `clock_from_events` 仍报 `ConfigError`）；`knowledge-e2e-projections.md` §3.1 已同步；原文保留不改写。
- **偏离登记（鉴权执行点）**：内核的 `patch_auth.py` 默认 allowlist 路径硬编码 design、`arch_choice` 必传、且只消费 `fields` 不消费 `edges` ⇒ knowledge 的写集校验**全部由域实现承担**，**不走**内核 `apply_patch` 鉴权路径（`knowledge-e2e-patch-protocol.md` §4.4）。⇒ 本域的写集保证是「域内自证 + 契约测试」，不是内核强制。
- **已知且接受的代价（误拒不可见）**：召回不足时模型改口拒答 ⇒ 全部 `KG*` 全绿 ⇒ 系统**无信号**（真源 §10 盲区 2 / 3 / 4）。⇒ 本域**没有**「召回不足不会静默损失」这个保证，不得在任何文档、报告或对外表述中声称有。
- **守卫覆盖面缺口（另案登记，不属本轮）**：既有的 `compiler/tests/test_predicate_source.py` 只对 **design 域的谓词编号**（`P*`）与 **D 编号**做「定义式唯一 / 只引不改」的机械守卫 ⇒ 本批 4 个 BLOCKER（含「KG5 求值范围出现第二份定义式」「KG1 与 KG2 蕴含关系写错」）**全部漏网**于该守卫。⇒ 「把 `KG*` 纳入「定义式唯一」守卫」登记为**后续改进项**（与「每条 `KG*` 的反例夹具」一并落 change 的 tasks），本轮**不**改 `compiler/tests/`（超出本 ADR 的范围，且属 builder 动作）。⚠️ 2026-12-28 时点注：`test_predicate_source.py` 本身仍只守 design `P*`/D 编号（字面仍成立），但「KG* 定义式唯一机械守卫」后续项①**已落地**——由 `knowledge-qa-e2e` V13 以独立文件 `compiler/tests/test_knowledge_predicate_source.py` 交付并通过（定义标题副本扫描 + 实现侧 KG 编号集合 == 真源 + 反向自检）；该守卫管「定义式不复制/编号对齐」，不判公式内容等价（如蕴含方向）；原文保留不改写。
- 本文**未**声明 knowledge 域进入 go-live 范围。域登记与门禁参数化见 `ADR-compiler-002`；在 knowledge 域具备域artifact 投影器、读集 allowlist、结构化失败项接口与端到端证据之前，其场景保持 `draft`、门禁矩阵记 `N/A`。⚠️ 2026-12-28 时点注：`knowledge-qa-e2e`（2026-12-19 已归档）已交付域实现 / artifact 投影 / allowlist / 失败项与端到端示例并通过验收（V1–V15），但 **go-live 仍未声明** —— 门禁登记仍只含 `manifest` 一项、场景保持 `draft`（`test_prompt_rollout_gate.py::test_knowledge_active_scenario_is_rejected`）；原文保留不改写。
