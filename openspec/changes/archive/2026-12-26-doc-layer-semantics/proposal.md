# doc-layer-semantics

**ac_sharing**: full
**source_improvement**: doc-layer-semantics
**siblings**: []

## Why

前两条缺陷的共同点是：**"某段文字能不能信、以谁为准"没有客观答案，只能靠读者在三个体系之间来回比对**。

对 KT 团队：把 research 主文的 K68 当作已生效约束来实现，而主线 ADR 从未吸收它；或在主线里看到 `Gate` 就按 research 的七维门控理解，而主线语义是人工闸门。**两种误读都会产出"看起来对、实际错"的东西**——而这正是本仓 ADR-001 §背景所指的失败模式（"改了 kernel 却没改 contract"的前置：认知层没有单一真源）。

第三条缺陷的教训是本仓反复出现的模式：**声明了守卫但没有实现 ⇒ 等于没有守卫**。本仓已有两个正面先例（`test_predicate_source.py` 管定义式唯一、`test_landing_order.py` 管落地顺序），它们证明"用机器而非纪律来维持文档纪律"在本仓是可行的、可复制的。

结构性投入的回报是：**新增文档时"放哪层、能不能引、术语怎么写"不需要每次重新讨论**。当前每新增一份文档都在重复这场讨论（本次审查即为实例）。

本仓同时存在三套文档体系，**边界只存在于读者认知中，从未被写下来**：

| 层 | 位置 | 实际内容 | 官方地位 |
|---|---|---|---|
| 调研参考 | `docs/research/`（19 份 + `specs/` 12 份） | KT 知识编译系统架构总纲 v3.15、K1–K94 不变量、12 份附属规格、本体/KG 对比研究 | **未定义**（无任何文档声明它是什么） |
| 决策 | `docs/adr/`（19 篇） | 裁了什么、放弃了什么、代价是什么 | 事实上的决策真源 |
| 机制真源 | `docs/architecture/`（10 篇） | 判定式唯一所在、字段契约、事件台账 | 事实上的机制真源 |

2026-12-25 审查实测到的三处具体后果：

1. **research 与主线是两个不同对象，但无人明说**。research 讲 KT（知识编译成论证图），主线讲编译器运行时与门禁协议。二者唯一交点是 Unified Layer Stack PoC（`ADR-knowledge-002`）。审查中实测：`docs/adr/**` 全域仅 **1 处**提及 `docs/research`（`ADR-knowledge-002` 第 29 行），而 `ADR-knowledge-003` 整篇直接引用 research 主文的 K68 与 `world_knowledge_spec.md:159` 作决策依据。⇒ **引用方向是单向的（主线引 research），但反向关系无任何声明**。

2. **同名异义术语跨体系并存，且已在同一族 ADR 内部撞车**：
   - `G1`/`G2`：`ADR-knowledge-003` 用作**纯函数测试组编号**（G1 双叶与 OR 隔离、G2 AND 不缩小），而 `ADR-knowledge-005` 用作 design-e2e 的**人工审批闸门**，主线 `ADR-design-009` 定义的 G2 是**闸门**。⇒ 同一 ADR 族内两种含义。
   - `K1`/`K2`/`K3`：`prompt-artifact-layer.md` 的**分层块**（协议/上下文/重试反馈）vs research 的 **K1–K94 不变量**。`knowledge-e2e-stage-validation.md` §0 与 `knowledge-e2e-predicates.md` §7 都写了"KG\* 与 K1/K2/K3 无关"的声明，但**没有任何文档声明 prompt 的 K1/K2/K3 与 research 的 K1–K94 无关**。
   - `Gate`：research 的**七维处理深度门控向量**（L0 恒 1.0、L1 ≥ 0.3）vs 主线的 **G1/G2 审批闸门**。`ADR-knowledge-002` 同时使用两者。

3. **research 快照的完整性承诺形同虚设**：主文档 `knowledge_transformer_architecture_v3.md` §1778 声明"附属规格任何修订都须同步更新本表与 `specs/SHA256SUMS.txt`"，实测：① `specs/SHA256SUMS.txt` **从不存在**；② 表内 12 个 SHA-256 **12/12 全部与磁盘字节失配**；③ 整个 `docs/research/` 未纳入版本控制（`git ls-files` 为空）。⇒ 一套自我声明的守卫从未生效。

## What Changes

**In Scope**:

- 在 `docs/` 下确立**三层的官方地位与边界**（调研参考 / 决策 / 机制真源），并写明"冲突时以谁为准"。
- 确立**跨层引用规则**：research → ADR 引用须登记编号映射；ADR → 机制文档引用须用编号而非复述定义式；机制文档 → ADR 引用须用编号。
- **术语对照表**（跨层同名异义词：Gate / G1-G2 / K1-K3 / KG / UL / 投影 / 证书 / created_at），并让 `Gate` 与 `G1/G2` 在跨层语境下强制带限定前缀（如 `KT-Gate` vs `E2E-G2`）。
- **research 快照的冻结语义与可验证基线**（已部分完成）。
- **research 结论的吸收台账**：哪些 research 结论已被 ADR 吸收（可枚举）、哪些仍是开放项（多租户 / checkpoint / MRI / 结构化摄入 / 本体路线）。

**Out of Scope**:

- 任何 ADR 的技术决策内容（与 `adr-governance-debt` 划清：该提案管元数据，本提案管层级与术语）。
- **不把 research 结论搬进主线**。多租户、checkpoint/恢复、MRI 检索、结构化摄入仍停在调研/规格态。
- 不改动 research 快照的**内容**（其字节完整性由守卫锁死）。
- 不新建 ADR（层级与术语是文档治理约定，不是技术决策）。

## Capabilities

- **单层权威**：任何人查一份文档，能立刻知道它是理由、决策、还是机制。
- **跨层引用可机检**：引用方向、编号映射、术语限定都能被守卫判定，而非靠约定。
- **术语歧义在源头消除**：`G1`/`Gate`/`K1` 不再需要"看上下文猜"。
- **research 开放项可见**：不吸收是显式决策（有台账），而不是沉默的遗忘。
- **可复制性**：本提案的"声明 + 守卫"模式可直接套用到未来新增的文档体系。

## Impact

**正面**
- 新增文档的位置与引用方式不再逐次讨论。
- 跨层误读（KT 语义 vs 编译链语义）从"靠小心"变为"靠守卫"。
- research 的价值显式化：**它是可用的思想来源，但有明确边界**。

**风险与代价（须诚实登记）**
- **#7 会改动既有 ADR 正文措辞**：即便不改决策，也会产生 diff 噪音，且若限定前缀选词不当可能与既有术语冲突 ⇒ 须先在术语对照表内定稿词表，再一次性收敛。
- **守卫越多，维护成本越高**：本仓已有 3 个文档守卫族（本提案再加 1 个）。⇒ 须确保新守卫不与既有守卫重叠（既有：定义式唯一 / 落地顺序 / ADR 元数据 / 快照完整性）。#8 须严格限定在"跨层术语限定"这一个判据上，**不得扩成通用文档风格检查器**。
- **research 快照冻结 ⇒ 未来想改 research 内容需要显式解冻流程**：这是本提案**故意引入**的摩擦，目的是让 research 的改动成为显式决策而非顺手编辑。
- **可能催生"把 research 全搬进主线"的诉求**：本提案明确反对（见 §范围 Out of Scope）。若后续确需吸收某条 research 结论，正确路径是**立 ADR 吸收**，而不是降低层级边界。

**对运行时行为的影响**：无。全部为文档层改动，可完整回归验证。

## Acceptance

> AC 复选框沿用本仓惯例保持 `[ ]`；每条 AC 的完成证据落 `.rddf/reviews/` 并绑 commit。

- [ ] `docs/README.md`（**唯一落点**）声明三层地位：每层职责、权威性、**冲突裁决顺序唯一**（`docs/adr` > `docs/architecture` > `docs/research`）、允许的引用方向，且与 `docs/research/README.md` §2 逐条无矛盾。
- [ ] 跨层引用规则成文，且含"research 结论 → ADR"编号映射台账（**单一副本**在 `docs/research/README.md`，`docs/README.md` 只链接），至少覆盖 `ADR-knowledge-002`–`005` 吸收的 research 条款。
- [ ] 术语对照表升格为 `docs/architecture/doc-terminology.md`（受 `arch_paths` 管辖，过既有守卫：`iter_doc_files` 扫描 / 表格列数一致 / 不含谓词定义式）；`docs/research/README.md` §4 改为链接该文档而非维护副本；G3.2 豁免描述同步。
- [ ] 术语对照表覆盖且**显式消解**（按 G3.1 全 10 组 + 限定写法）：`Gate`（KT 七维门控 / PoC 业务门 / E2E 闸门）、`G1`/`G2`（E2E 闸门 vs `ADR-knowledge-003` 测试组编号）、`K1`–`K3`（Prompt 分层块 vs research K1–K94 不变量）、`KG0`–`KG5`、`UL1`–`UL6`、投影（三义）、证书（KT 支持证书 vs PoC 双叶证书）、`created_at`（散文限定，不写点号路径）。
- [ ] 跨层文档中裸用的受管术语已按 G3.1/G3.2 收敛（`KT-Gate` / `PoC-Gate` / `E2E-G1`·`E2E-G2` / `KT-test-G1`·`G2` / `Prompt-K1`–`K3` / `KT-K<n>` / 中文限定形 / `created_at` 散文限定）；`docs/research/**` 未改；**G4 批 2 自证可机判**：`docs/adr/*.md` + `docs/architecture/*.md` 的 diff 剥去白名单限定前缀后与改前**字节相等**，且代码 / 夹具 / `graph.schema.json` 零 diff。
- [ ] `compiler/tests/` 新增「跨层术语限定」守卫（**G3.2 算法**：先豁免 → 逐字剔白名单限定形 → 搜裸写；knowledge 族 `G1`/`G2` 无条件专项规则；范围仅 `docs/adr/*.md` + `docs/architecture/*.md`），带**正例 / 负例 / 幂等（对已限定文本复跑命中 0）/ 空集（扫描集非空）**四类自检，且**不得**扩为通用文档风格检查器。
- [ ] research 开放项台账登记完毕（多租户 base/overlay、checkpoint/恢复、MRI 检索、结构化+代码摄入、本体 A/B/C 路线），每项含「当前状态 + 待决口径」字段（只登记未决，不代做吸收决策）。
- [ ] `docs/research/README.md` §3 的 R1 / R4 现状表述已补「已修」注（与 #2 已完成自洽）。
- [ ] 既有全部守卫与回归仍全绿：`compiler/tests`、`design/knowledge/plan/exec/tests`、`poc/unified-layer-stack/tests`、两处 `sha256sum -c`（`compiler/fixtures/SHA256SUMS` 7 份；research 侧仅 `docs/research/specs/*.md` 12 份 + 主文档指纹表与 `SHA256SUMS.txt`）。
- [ ] `docs/research/` 快照字节未变 —— **限定**：`specs/*.md` 12 份 + 主文档指纹表受 `test_research_snapshot_integrity.py` 字节守卫；**主文档正文与其余 6 份 `.md` 无字节守卫**（G3.4 已明示，不得称"全快照由机器锁死"）；#5/#9/#10 的增补只写 `docs/research/README.md`（导航层）不写进快照正文。
- [ ] 本提案每条 AC 在 `.rddf/reviews/` 留工具证据，并逐条绑定 AC ↔ 报告 ↔ commit 三元组。

