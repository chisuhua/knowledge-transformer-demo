---
name: doc-layer-semantics
priority: P2
phase: phase-1
category: governance
type: feature
状态: pending
主题: design-e2e
依赖: ADR-design-001, ADR-design-011, ADR-knowledge-002
来源: 2026-12-25 文档审查（docs/architecture + docs/adr + docs/research 全量审查）的"结构性建议"条目
生成时间: 2026-12-25
roadmap_ref:
  project_id: design-e2e
  phase: phase-1
---

# doc-layer-semantics

**主题**: design-e2e

> **状态**：待批准（2026-12-25）。
> 本提案处理**文档层级与术语边界**的结构性问题，**不触碰任何已裁定技术决策**，
> 与 `adr-governance-debt`（元数据层）互补但**不重叠**。
> 2026-12-25 已先行完成的部分（research 索引 + 术语对照 + 快照完整性守卫）见 §What Changes。

## 架构依据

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

## 范围

- **In Scope**
  - 在 `docs/` 下确立**三层的官方地位与边界**（调研参考 / 决策 / 机制真源），并写明"冲突时以谁为准"。
  - 确立**跨层引用规则**：research → ADR 引用须登记编号映射；ADR → 机制文档引用须用编号而非复述定义式；机制文档 → ADR 引用须用编号。
  - **术语对照表**（跨层同名异义词：Gate / G1-G2 / K1-K3 / KG / UL / 投影 / 证书 / created_at），并让 `Gate` 与 `G1/G2` 在跨层语境下强制带限定前缀（如 `KT-Gate` vs `E2E-G2`）。
  - **research 快照的冻结语义与可验证基线**（已部分完成）。
  - **research 结论的吸收台账**：哪些 research 结论已被 ADR 吸收（可枚举）、哪些仍是开放项（多租户 / checkpoint / MRI / 结构化摄入 / 本体路线）。
- **Out of Scope**
  - 任何 ADR 的技术决策内容（与 `adr-governance-debt` 划清：该提案管元数据，本提案管层级与术语）。
  - **不把 research 结论搬进主线**。多租户、checkpoint/恢复、MRI 检索、结构化摄入仍停在调研/规格态。
  - 不改动 research 快照的**内容**（其字节完整性由守卫锁死）。
  - 不新建 ADR（层级与术语是文档治理约定，不是技术决策）。

## Why

前两条缺陷的共同点是：**"某段文字能不能信、以谁为准"没有客观答案，只能靠读者在三个体系之间来回比对**。

对 KT 团队：把 research 主文的 K68 当作已生效约束来实现，而主线 ADR 从未吸收它；或在主线里看到 `Gate` 就按 research 的七维门控理解，而主线语义是人工闸门。**两种误读都会产出"看起来对、实际错"的东西**——而这正是本仓 ADR-001 §背景所指的失败模式（"改了 kernel 却没改 contract"的前置：认知层没有单一真源）。

第三条缺陷的教训是本仓反复出现的模式：**声明了守卫但没有实现 ⇒ 等于没有守卫**。本仓已有两个正面先例（`test_predicate_source.py` 管定义式唯一、`test_landing_order.py` 管落地顺序），它们证明"用机器而非纪律来维持文档纪律"在本仓是可行的、可复制的。

结构性投入的回报是：**新增文档时"放哪层、能不能引、术语怎么写"不需要每次重新讨论**。当前每新增一份文档都在重复这场讨论（本次审查即为实例）。

## What Changes

| # | 处置 | 载体 | 状态 |
|---|---|---|---|
| 1 | `docs/research/README.md`：research 定位声明、19 份文件分层索引、与 ADR/architecture 的关系图、已知漂移 R1–R5、跨体系术语对照表、使用纪律、后续演进入口 | `docs/research/` | ✅ **已完成**（commit `49efd93`） |
| 2 | research 快照纳入版本控制 + 补齐 `specs/SHA256SUMS.txt` + 修正主文档失配指纹表 | `docs/research/` | ✅ **已完成**（commit `49efd93`） |
| 3 | `compiler/tests/test_research_snapshot_integrity.py`：快照字节完整性 + 主文档指纹表与 `SHA256SUMS.txt` 逐条一致 | `compiler/tests/` | ✅ **已完成**（commit `49efd93`） |
| 4 | **三层的官方地位声明**（新增 `docs/README.md` 或在根 `README.md` 增设一节）：每层的职责、权威性、冲突裁决顺序、允许的引用方向 | `docs/README.md` | ⬜ **待办** |
| 5 | **跨层引用规则** + **编号映射台账**：`research` 结论 → 已被哪篇 ADR 吸收（含 PoC 特化声明）；未吸收项显式登记为开放项 | `docs/README.md` 或 `docs/research/README.md` 增节 | ⬜ **待办** |
| 6 | **术语对照表升格为受管文档**（现暂置于 `docs/research/README.md` §4）：升为 `docs/architecture/doc-terminology.md`，纳入 `docs/architecture/`（受 `arch_paths` 管辖），并被引用方以链接而非复述方式引用 | `docs/architecture/` | ⬜ **待办** |
| 7 | **跨层术语的限定前缀约定**：`KT-Gate` / `E2E-G2` / `KT-K1`（不变量）vs `Prompt-K1`（分层块）/ `KG0` / `UL1`；在术语对照表落地后，对**跨层文档**中裸用的 `Gate`/`G1`/`G2`/`K1-K3` 做一次性收敛 | `docs/architecture/` + `docs/adr/` + `docs/research/` | ⬜ **待办** |
| 8 | **守卫扩展**：新增「跨层术语限定前缀」判据（跨层文档裸用受管术语 ⇒ 判红），与既有守卫并列 | `compiler/tests/` | ⬜ **待办**（依赖 #6/#7 先落定） |
| 9 | **research 开放项台账**：多租户 base/overlay、checkpoint/恢复、MRI 检索、结构化/代码摄入、本体 A/B/C 路线 —— 逐项登记当前状态与"是否值得吸收"的待决口径 | `docs/research/README.md` 或独立台账 | ⬜ **待办** |

**顺序约束**：#4 → #5 → #6 → #7 → #8；#9 独立可并行。#8 依赖 #6/#7 的最终词表。

**关键前置裁决（不可跳过）**：#7 的前缀约定会**改动既有 ADR 正文措辞**。这触及 ADR 文字，需先确认"术语加限定前缀"是否算"技术决策变更"。本提案的立场是：**限定前缀不改变任何判定式或条件，只消除指代歧义**，属文档治理；但由于会改 ADR 正文，须经 architect 确认并留审稿痕迹（与 `adr-governance-debt` #7 的偏离表拆分同属"动 ADR 正文但不动决策"的动作，建议**两提案的 ADR 正文改动合并到同一批**执行，避免两次扰动）。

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

- [ ] `docs/README.md`（或根 README 增设节）声明三层地位：每层职责、权威性、冲突裁决顺序、允许的引用方向，且与 `docs/research/README.md` §2 无矛盾。
- [ ] 跨层引用规则成文，且含"research 结论 → ADR"编号映射台账（至少覆盖 `ADR-knowledge-002`–`005` 吸收的 research 条款）。
- [ ] 术语对照表升格为 `docs/architecture/doc-terminology.md`，受 `arch_paths` 管辖；`docs/research/README.md` §4 改为链接该文档而非维护副本（避免两处副本再次漂移）。
- [ ] 术语对照表覆盖且**显式消解**：`Gate`（KT 七维门控 vs E2E 闸门）、`G1`/`G2`（E2E 闸门 vs ADR-knowledge-003 测试组编号）、`K1`/`K2`/`K3`（Prompt 分层块 vs research K1–K94 不变量）、`KG0`–`KG5`、`UL1`–`UL6`、投影（三义）、证书（K68 支持证书 vs PoC 双叶证书）、`created_at` 哈希域。
- [ ] 跨层文档中裸用的受管术语已按限定前缀收敛（`KT-Gate` / `E2E-G2` / `Prompt-K1` 等），且**判定式与条件一字未改**（以 diff 自检确认）。
- [ ] `compiler/tests/` 新增「跨层术语限定」守卫：跨层文档裸用受管术语 ⇒ 判红；且守卫带反例自检（构造一处裸用即判红）。
- [ ] research 开放项台账登记完毕（多租户 / checkpoint / MRI / 结构化+代码摄入 / 本体 A·B·C 路线），每项含"当前状态 + 是否值得吸收的待决口径"。
- [ ] 既有全部守卫与回归仍全绿：`compiler/tests`、`design/knowledge/plan/exec/tests`、`poc/unified-layer-stack/tests`、`sha256sum -c`（fixtures + research 快照）。
- [ ] `docs/research/` 快照字节未变（由 `test_research_snapshot_integrity.py` 保证）；若 #5/#9 的台账需增补，写在 `docs/research/README.md`（导航层）而非快照正文。
- [ ] 本提案每条 AC 在 `.rddf/reviews/` 留工具证据。

## metis 结论

> 本提案起草时未经独立 metis 复审（metis 属 planner 侧固定审查者，尚未在本仓启用）。下列为**起草者自检**：
> - **隐藏意图**：真实目标不是"写一份好看的文档规范"，而是**让跨层误读在机器层不可发生**。⇒ 任何把交付物写成"一份 Markdown 规范"而不带守卫的方案都应被拒。
> - **歧义**：术语限定前缀是否算"技术决策变更"（影响是否须 architect 裁决）；research 冻结是否永久（是否留解冻通道）；编号映射台账放在 `docs/README.md` 还是 `docs/research/README.md`（后者更贴近，但会改动已提交的 research 导航层）。
> - **AI slop 风险**：写一份没人读的 `docs/README.md` 规范（无守卫配套）；造通用"文档 lint 框架"（本仓已有 3 个守卫族，再造第 4 个通用框架是过度抽象）；把术语对照表写成两处副本（本次审查刚修完 research 指纹表的双副本漂移，不应重犯）。
> - **缺失的验收标准**："受管术语"的确切词表边界；跨层文档的判定口径（哪些目录算"跨层"）；限定前缀的字面风格（连字符 vs 点号）；收敛 diff 的可接受范围。
> - **边界情况**：ADR 正文里描述他篇 ADR 时引用的术语（如 `ADR-design-008` 提"Gate"）是否也要收敛（可能造成大范围 diff）⇒ 须明确"收敛只针对跨层引用点，不改叙述性用法"，否则爆炸。
> - **建议修改**：P0 ① 明确"跨层引用点"的可判定口径（建议：出现在"引用他层条款"的语句中，而非叙述性描述）；P0 ② 术语表单一副本 + 链接引用，禁止副本；P0 ③ 守卫范围锁定为单一判据，禁止扩成风格检查器；P1 ④ 与 `adr-governance-debt` #7 合并执行 ADR 正文改动批次。

## 复审处置（metis → 草稿）

- 待批准后由 planner 侧 metis 复审，回填本节。
