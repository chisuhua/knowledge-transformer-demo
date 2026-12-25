---
id: objective-doc-governance-path
status: active
created: 2026-12-25
last_revised: 2026-12-25
review_by: 2027-03-25
owner: rdd-planner
priority: P2
manual_deps: []
supersedes: null
theme: design-e2e
---

# Objective: objective-doc-governance-path

## 1. 驱动诊断（Why now）

2026-12-25 对 `docs/architecture`（10 篇）+ `docs/adr`（19 篇）+ `docs/research`（19 份）做了全量审查。结论不是"文档写得不好"，而是**文档纪律的机器化程度不均匀**：

- 本仓在**机制层**已有成熟的守卫范式（`test_predicate_source.py` 管判定式唯一、`test_landing_order.py` 管落地顺序、`test_knowledge_predicate_source.py` 管 KG 定义式），这套范式已被证明可复制。
- 但在**元数据层与层级层**几乎无守卫：ADR 的「关联 change」路径在 change 归档后失效（实测 6 处死链）、`ADR-design-001`/`009` 仍标 `Draft` 却被下游当作"权威定义"引用、research 快照自称的指纹机制 **12/12 全失配**且承诺的 `SHA256SUMS.txt` 从未存在。
- 更关键的是：**三份文档体系（调研参考 / 决策 / 机制真源）的边界只存在于读者认知中**，跨层同名异义术语（`Gate` / `G1`-`G2` / `K1`-`K3`）已在同一族 ADR 内部撞车（`ADR-knowledge-003` 的测试组编号 vs `ADR-knowledge-005` 的审批闸门）。

**为什么是现在**：
1. 2026-12-25 已完成"立刻做"部分（死链修复 + 2 个新守卫 + research 纳入版本控制 + README 刷新，commit `49efd93`），**范式已被验证**，继续推进的边际成本低。
2. `ADR-design-001`/`009` 的 `Status` 脱节会随下游引用增多而**放大**——现在每多一处"权威定义"引用，未来裁决的返工面就大一分。
3. 术语歧义一旦渗入实现层（把 KT 七维门控当 E2E 审批闸门），修复成本从"改文档"升级为"改代码 + 改守卫 + 回归"。

**为什么不是现在全部做完**：#6（ADR `Status` 裁决）与 #7（偏离表拆分）会改动 ADR 正文且需 architect 裁决权属，必须分批、留审稿痕迹，不能一次性横扫。

## 2. 目标愿景 + 完成判据

**愿景**：把本仓的文档纪律从"靠人读、靠人记得"迁移到"靠机器判"，并让三份文档体系的层级边界显式化、可判定。

**Done-when（全部满足才算本 objective 完成）**：

| # | 完成判据 | 可机检证据 |
|---|---|---|
| D1 | ADR 的 `Status` 与其实际权威性一致：不存在"被下游引为权威定义却仍标 Draft"的 ADR | `test_adr_metadata.py` 的"Status ↔ 下游引用一致性"判据全绿 |
| D2 | `ADR-design-001` 偏离表回归本职（只记偏离），已成型的独立决策各自成篇；D 表单行不再超可读阈值 | 偏离表行长度上限断言 + `test_predicate_source.py` 的 D 锚点随迁同步且全绿 |
| D3 | ADR 形态统一：19/19 篇均具备独立「后果 / 代价」章 | `test_adr_metadata.py` 的必备章断言扩展后全绿 |
| D4 | 守卫台账可信：§11 清单编号集合 == 代码实现编号集合 | 集合相等断言（双向）全绿 |
| D5 | 三层文档地位成文，冲突裁决顺序唯一、引用方向明确 | `docs/README.md`（或根 README 一节）存在且与 `docs/research/README.md` 无矛盾 |
| D6 | 跨层术语唯一词表：`Gate`/`G1`-`G2`/`K1`-`K3`/`KG`/`UL`/投影/证书/`created_at` 各有唯一定义与限定前缀 | `docs/architecture/doc-terminology.md` 存在 + 跨层裸用守卫全绿 |
| D7 | research 快照字节冻结 + 完整性可证 | `test_research_snapshot_integrity.py` 全绿（快照已纳入版本控制） |
| D8 | research 开放项显式登记（多租户 / checkpoint / MRI / 结构化+代码摄入 / 本体路线），不吸收是显式决策 | 开放项台账存在且逐项有状态与待决口径 |

**非目标（明确排除）**：不把 research 结论搬进主线；不新增技术决策 ADR；不改任何判定式或闸门条件；不新建通用文档 lint 框架。

## 3. 架构依据

本 objective 的每一步都必须落在既有决策之上，不新造机制。依据链：

| 依据 | 状态 | 对本 objective 的约束 |
|---|---|---|
| `ADR-design-001`（design E2E 执行架构：确定性 runner + 可插拔 RoleExecutor；偏离登记真源；§本文档自身的签批判据） | `Draft`（其偏离表 D1–D32 是全仓唯一偏离登记真源） | 偏离表拆分必须与其 D 编号锚点同批改（`test_predicate_source.py` 锚定 `ADR-design-001`）⇒ D2 不得与守卫改动分离 |
| `ADR-design-009`（G2 闸门强度：逐子句激活 + 有界回退；条件 1/4/6 的**权威定义**所在） | `Draft`（但 `docs/architecture/design-e2e-stage-validation.md` §3.6/§4 已称其为"权威定义"） | D1 的裁决**不得**与 `ADR-design-002` 混判：009 的自订签批判据是"真实模型垂直切片"，002 的是"A 后端 `host-session` 形态合规取证"（roadmap BL-19，未闭合）⇒ 两条前置分别裁决 |
| `ADR-design-011`（目录边界；§6 同步清单的登记落点规则） | `Accepted` | 新增 `docs/architecture/doc-terminology.md` 落在 `arch_paths` 内，符合既有目录边界，无需新决策 |
| `ADR-knowledge-002`（Unified Layer PoC 拓扑与边界；**唯一**把 research 吸收进决策的通道；§背景记载 `docs/research` 冻结不改 U3=A） | `Draft` | 跨层引用的合法通道只有 002–005 这一族 ⇒ D5/D6 的映射台账以该族为起点；research 内容冻结 ⇒ 台账写在导航层（`docs/research/README.md`），不写进快照 |
| `ADR-design-008`（闸门披露；§已知限制曾称"全库无真实 `events.jsonl` 台账"） | `Accepted` | D3 附带的"事实陈述修正"须与该 ADR 的已知限制一并核正（真实台账存在但无 `gate_decision` 事件） |
| `docs/architecture/design-e2e-predicates.md` §11 守卫清单 | — | D4 的"清单 == 实现"是本 objective 的机械基座；G-k 悬空（R7）的闭合在此 |
| `docs/architecture/knowledge-e2e-stage-validation.md` §0 | — | 已记录本仓失败模式："同一谓词在 3–4 份文档各写一遍，改一处另几处静默保持旧口径"⇒ 本 objective 是该模式在元数据/层级层的同构处置 |

**决策权属声明**：D1（`Status` 裁决）与 D2（偏离表拆分）触及 ADR 正文，**裁决权归 architect**（ADR 自述"真实模型垂直切片是阻塞转 Accepted 的硬前置"，是否满足由 architect 判定）。本 objective 负责把证据摆齐、把分歧显式化、把不可逆的措辞改动排进可审批次，**不代裁**。

## 9. 目标依赖与 Decision Gate

### 9.1 前置 objective 依赖

无（本仓无前置 objective；`manual_deps` 为空）。但存在**外部前置**：

- **architect 裁决**（D1/D2）：`ADR-design-001` 与 `ADR-design-009` 的 `Status` 裁决结论，是 #6 与 #11 的输入。**未裁决前，D1/D2 不得开工**。
- **BL-19 取证**（`ADR-design-002` 转正硬前置）**不阻塞**本 objective —— 但若 BL-19 长期不闭合，`ADR-design-002` 会长期停留 `Proposed`，D1 的守卫须容错"Proposed 态但确有下游引用"这一合法中间态（否则守卫会长期误报）。

### 9.2 Go / No-Go Decision Gate

| Gate | 时点 | 判据 | No-Go 时的动作 |
|---|---|---|---|
| **G1** | 提案批准前 | 两份 improvement（`adr-governance-debt` / `doc-layer-semantics`）通过 brainstorm HARD-GATE 且经 planner 批准 | 退回补 §metis 结论与复审处置节 |
| **G2** | `adr-governance-debt` #6 开工前 | architect 已就 001/009 给出书面裁决口径（转正 / 显式声明可引用性） | 阻塞 #6；#7–#10 可先行（不依赖 #6） |
| **G3** | `doc-layer-semantics` #6（术语表升格）开工前 | 词表边界定稿（哪些词受管、跨层引用点如何判定） | 阻塞 #6–#8；#4/#5/#9 可先行 |
| **G4** | 两个提案的 ADR 正文改动批次合并前 | architect 确认"加限定前缀不改决策语义"，且与 `adr-governance-debt` #7 的偏离表拆分同批 | 若 architect 认为两者冲突 ⇒ 拆成两批，先做偏离表拆分 |
| **G5** | 每批次合入前 | 该批涉及的守卫全部全绿（含新守卫的反例自检），且既有回归（`compiler/tests` / 四域 tests / `poc` / 两处 `sha256sum -c`）全绿 | 退回本批次 |
| **G6** | 本 objective 关闭前 | D1–D8 全满足，且每个 AC 在 `.rddf/reviews/` 有工具证据 | 延长 objective（`status` 保持 `active`，追加 §11 台账行） |

**Decision Gate 的一律口径**：Go/No-Go 由**证据**决定，不由"觉得差不多了"决定；每个 Gate 的判据都可机检或可留审稿痕迹。

## 10. next_sprint_candidates

- `adr-governance-debt` #6（architect 裁决 `ADR-design-001`/`009` 的 `Status`）—— **依赖 G2**
- `adr-governance-debt` #7（`ADR-design-001` 偏离表职责收缩，与守卫 D 锚点同批）—— 依赖 G2
- `adr-governance-debt` #8–#10（ADR-003/008 补后果章 + Verification 时点对账 + 事实陈述修正 + §11 登记 G-k）—— **无 Gate 依赖，可立即开工**
- `adr-governance-debt` #11（`Status` ↔ 下游引用一致性守卫）—— 依赖 #6 的裁决语义
- `doc-layer-semantics` #4/#5（层级地位声明 + 跨层引用规则与编号映射台账）—— **可立即开工**
- `doc-layer-semantics` #6–#8（术语表升格 + 限定前缀收敛 + 守卫）—— 依赖 G3，且需与 #7 合并 ADR 正文改动批次（G4）
- `doc-layer-semantics` #9（research 开放项台账）—— 可立即开工

**排期原则**：无 Gate 依赖的项优先（#8–#10、#4/#5、#9）⇒ 先把"不依赖裁决"的确定收益落袋，把依赖 architect 裁决的部分隔离，避免 objective 被单一裁决卡死。

## 11. 跟踪台账（append-only）
| Sprint | kind | 内容 | Decision/调整 | 原因 |
|--------|------|------|---------------|------|
| sprint-2026-12 | sprint-review | objective 创建 | — | initial |
| sprint-2026-12 | scope-change | 2026-12-25 全量文档审查出"立刻做 3 项 + 短期做 3 项 + 结构性 3 项"；"立刻做"已落地（commit `49efd93`：死链修复 + `test_adr_metadata.py` + `test_research_snapshot_integrity.py` + research 纳入版本控制 + README 刷新）；"短期做"落 `adr-governance-debt`，"结构性"落 `doc-layer-semantics`，两份均过 brainstorm HARD-GATE 并 attach 到 `design-e2e/phase-1` | 保留 #6/#7 于提案内、由 architect 裁决后开工；objective 承接 D1–D8 判据与 G1–G6 闸口 | 审查结论从"给建议"转为"可跟踪的路径"，需可机检的 done-when 与显式 Gate |
| sprint-2026-12 | sprint-review | 批次 A 完成并提交（commit `e287eba`）：`ADR-design-003` / `ADR-design-008` 各补独立「后果 / 代价」章；`ADR-design-003`「各 AC 的前置依赖与当前可验收性」表按落地实现重写；`ADR-design-008` 台账表述精确化为「无含 `gate_decision` 事件的真实 `events.jsonl` 台账」；§11 守卫编号 ↔ 代码实现编号双向相等断言落地（`compiler/tests/test_predicate_source.py`）；全量回归全绿（compiler 465 / design 436 / knowledge 64 / plan 21 / exec 16 + poc 119；fixtures SHA 7/7、research SHA 12/12） | —（无 Gate 决策；G1 待 architect 批准两份 improvement） | 批次 A 完成，按 append-only 规则留痕 |
