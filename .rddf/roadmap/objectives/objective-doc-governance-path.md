---
id: objective-doc-governance-path
status: completed
created: 2026-12-25
last_revised: 2026-12-26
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
| D2 | `ADR-design-001` 偏离表回归本职（只记偏离），已成型的独立决策各自成篇；10 行受管 D 缩为 5 列指针行、D 表单行 ≤ 500 字符 | 偏离表行长度上限断言（单行 ≤ 500 **字符**，守卫断言）+ `test_predicate_source.py` 的 D 锚点同批核验（**`D_TABLE` 路径不变**，按 `.rddf/reviews/ADR-design-001-d-table-split-ruling.md` §2.4）且全绿 |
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
| `ADR-design-001`（design E2E 执行架构：确定性 runner + 可插拔 RoleExecutor；偏离登记真源；§本文档自身的签批判据） | `Accepted`（2026-12-25 转正，commit `02714a0`；原记录为 `Draft`；其偏离表 D1–D32 是全仓唯一偏离登记真源） | 偏离表拆分必须与其 D 编号锚点同批改（`test_predicate_source.py` 锚定 `ADR-design-001`）⇒ D2 不得与守卫改动分离 |
| `ADR-design-009`（G2 闸门强度：逐子句激活 + 有界回退；条件 1/4/6 的**权威定义**所在） | `Accepted`（2026-12-25 转正，commit `02714a0`；原记录为 `Draft`；`docs/architecture/design-e2e-stage-validation.md` §3.6/§4 称其为"权威定义"） | D1 的裁决**不得**与 `ADR-design-002` 混判：009 的自订签批判据是"真实模型垂直切片"，002 的是"A 后端 `host-session` 形态合规取证"（roadmap BL-19，未闭合）⇒ 两条前置分别裁决 |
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

**Gate 当前状态（2026-12-26 planner 更新）**：**G1 Go**（planner 批准两份 improvement）· **G2 Go**（architect 裁决 001/009 转 `Accepted`，`02714a0`）· **G3 Go**（词表边界定稿）· **G4 Go**（走拆批分支：批 1 = `adr-governance-debt` #7 → 批 2 = `doc-layer-semantics` #7 纯前缀，`67585f8`）· **批 1 已交付并归档**（落点裁决 `d2d83ef`；实现 `5fdd905`（#7 迁移 + #11/#12 守卫）；verifier 验收 **11/11 AC pass**，报告 `.rddf/reviews/adr-governance-debt-verify.md`；归档 `77df60a` → `openspec/changes/archive/2026-12-26-adr-governance-debt/`）· **G5 批 1 已过**（verifier 回归：compiler 471 passed + 1 既有环境依赖 `live_e2e` 红；design/knowledge/plan/exec 537 passed；poc 119 passed；fixtures 7/7、research 12/12）· **批 2 已交付并归档**（builder 分支 `openspec/doc-layer-semantics`：`8c9effc` #4/#5/#6/#9/#10 → `f7ccfa5` #7 限定前缀收敛 + #8 守卫 → `bd12b40` 守卫口径收紧；verifier 验收 **11/11 AC pass**，报告 `.rddf/reviews/doc-layer-semantics-verify.md`；归档 `30ee9b7` → `openspec/changes/archive/2026-12-26-doc-layer-semantics/`；worktree/分支已清理）· **G5 批 2 已过**（verifier 回归：compiler 481 passed + 1 既有环境依赖 `live_e2e` 红；design/knowledge/plan/exec 537 passed；poc 119 passed；fixtures 7/7、research 12/12；G4 批 2 自证：8 文件剥白名单前缀后与改前字节相等、代码/夹具/schema 零 diff）· **G6 Go**（D1–D8 全满足，各 AC 在 `.rddf/reviews/` 有工具证据）⇒ **objective 完成（2026-12-26，status=completed）**。

**Decision Gate 的一律口径**：Go/No-Go 由**证据**决定，不由"觉得差不多了"决定；每个 Gate 的判据都可机检或可留审稿痕迹。

## 10. next_sprint_candidates

> 2026-12-26 planner 更新（G4 批 2 归档 + G6 Go）：objective 已完成，无剩余实施批次/候选。

N/A — objective 已于 2026-12-26 完成（G4 批 2 交付归档；G6 Go；台账见 §11）。

## 11. 跟踪台账（append-only）
| Sprint | kind | 内容 | Decision/调整 | 原因 |
|--------|------|------|---------------|------|
| sprint-2026-12 | sprint-review | objective 创建 | — | initial |
| sprint-2026-12 | scope-change | 2026-12-25 全量文档审查出"立刻做 3 项 + 短期做 3 项 + 结构性 3 项"；"立刻做"已落地（commit `49efd93`：死链修复 + `test_adr_metadata.py` + `test_research_snapshot_integrity.py` + research 纳入版本控制 + README 刷新）；"短期做"落 `adr-governance-debt`，"结构性"落 `doc-layer-semantics`，两份均过 brainstorm HARD-GATE 并 attach 到 `design-e2e/phase-1` | 保留 #6/#7 于提案内、由 architect 裁决后开工；objective 承接 D1–D8 判据与 G1–G6 闸口 | 审查结论从"给建议"转为"可跟踪的路径"，需可机检的 done-when 与显式 Gate |
| sprint-2026-12 | sprint-review | 批次 A 完成并提交（commit `e287eba`）：`ADR-design-003` / `ADR-design-008` 各补独立「后果 / 代价」章；`ADR-design-003`「各 AC 的前置依赖与当前可验收性」表按落地实现重写；`ADR-design-008` 台账表述精确化为「无含 `gate_decision` 事件的真实 `events.jsonl` 台账」；§11 守卫编号 ↔ 代码实现编号双向相等断言落地（`compiler/tests/test_predicate_source.py`）；全量回归全绿（compiler 465 / design 436 / knowledge 64 / plan 21 / exec 16 + poc 119；fixtures SHA 7/7、research SHA 12/12） | —（无 Gate 决策；G1 待 architect 批准两份 improvement） | 批次 A 完成，按 append-only 规则留痕 |
| sprint-2026-12 | go-decision | Gate G2 go：architect 对 `ADR-design-001` / `ADR-design-009` 分别裁决，两篇均转 `Accepted`（`02714a0`；审稿报告 `.rddf/reviews/ADR-design-001-acceptance-review.md` / `ADR-design-009-acceptance-review.md`；oracle 第 1 轮 REJECT → 修正 → critic APPROVE_WITH_CONDITIONS / mergeable yes / 零 BLOCKER）；`adr-governance-debt` #6 完成 | G2 Go；#11 的语义输入已定（`Status` 可机判）；001 按 5 条签批判据对账（第 3 条按演进口径）、009 以 AC1–AC8 覆盖度 + 硬前置现状（AC 复选框保持 `[ ]`，Accepted = 决策生效 ≠ Verification 全通过） | objective §9.2 G2 判据 = architect 已就 001/009 给出书面裁决口径；两份分别裁决（不得混判 `ADR-design-002` 的 BL-19） |
| sprint-2026-12 | go-decision | Gate G3 + G4 go：architect 裁决词表边界（受管术语 10 组 + 限定写法、裸写与跨层引用点机检口径、豁免区、knowledge 族 `G1`/`G2` 唯一例外）；确认限定前缀不改决策语义；ADR 正文改动拆两批（批 1 = `adr-governance-debt` #7 迁入机制文档且 D 锚点同批迁；批 2 = `doc-layer-semantics` #7 纯前缀）；oracle 3 轮 REJECT → REJECT → APPROVE（`67585f8`；报告 `.rddf/reviews/doc-layer-g3-g4-ruling.md`） | G3/G4 Go；`doc-layer-semantics` #6–#8 解锁（按 G3 词表与算法实施）；批序 = `adr-governance-debt` #6（已完成）→ 批 1 → 批 2；不再要求两提案合并同批 | objective §9.2 G3/G4 判据；G4 走「拆两批」分支以消除与自证条件的冲突 |
| sprint-2026-12 | go-decision | Gate G1 go：planner 批准 `adr-governance-debt`（P1）与 `doc-layer-semantics`（P2）；两份均过 brainstorm HARD-GATE（实测 exit 0）并经 metis 1 轮独立复审（批量覆盖两份，session `ses_d52bf6779ffehIpZTSYka9WcIc`），P0 5 项 + P1/P2 结论已折进各自「metis 结论」「复审处置」段；`.rddf/improvement-approved.md` 已记；状态 = 已批准待 rdd-builder P0 | G1 Go；两提案进入 rdd-builder P0（生成 openspec proposal）；`adr-governance-debt` #7（G4 批 1，机制文档落点待 architect 钉死）先于 `doc-layer-semantics` #7（批 2）；无 Gate 依赖项（#11/#12、#4/#5/#9/#10）可先行 | objective §9.2 G1 判据（brainstorm HARD-GATE + planner 批准）；并更正前一条台账「G1 待 architect 批准」的口径误记（G1 批准权在 planner，architect 裁决对应 G2） |
| sprint-2026-12 | scope-change | architect 落点裁决 `d2d83ef`（`.rddf/reviews/ADR-design-001-d-table-split-ruling.md`：G4 批 1 = `adr-governance-debt` #7 的 10 行受管 D（单行 > 500 **字符**：D18/D21/D23/D24/D25/D26/D29/D30/D31/D32）逐 D 落点 = `design-e2e-predicates.md`（D23/D24/D30）+ `design-e2e-patch-protocol.md`（其余 7 行；不含 stage-validation）；5 列指针行 + 合并补缺 + 冻结 `patch-protocol` `## 1.`–`## 7.` 编号 + `D_TABLE` 路径不变；oracle 3 轮 + critic arch 档 APPROVE）；planner 按该裁决 §4 同步 improvement #7 规格 / AC 注 / What Changes 状态、objective D2 判据与证据（commit 本次提交）。 | 裁决生效：`D_TABLE` 不迁指向，按 §2.4 同批核验；受管规则收敛为纯行宽 | 裁决 §4 交接清单（5 项）；架构落点已闭，交 builder 实施 `adr-governance-debt` #7 |
| sprint-2026-12 | sprint-review | G4 批 1 交付收口：architect 落点裁决 `d2d83ef` → builder 实施 `5fdd905`（ADR-001 10 行受管 D 迁入机制文档 + 行宽守卫；#11/#12 守卫随分支合入）→ verifier 验收 11/11 AC pass（`.rddf/reviews/adr-governance-debt-verify.md`；回归 compiler 471 passed + 1 已知环境依赖 `live_e2e` 红、design/knowledge/plan/exec 537 passed、poc 119 passed、SHA fixtures 7/7 / research 12/12）→ 归档 `77df60a`（`openspec/changes/archive/2026-12-26-adr-governance-debt/`；`master` 快进 `5fdd905`；`openspec/adr-governance-debt` 分支已删）；planner 同步：objective Gate 状态 / §10 候选仅留 `doc-layer-semantics` #7/#8 / `doc-layer-semantics` #7/#8 解锁注 | G4 批 1 闭；批 2（`doc-layer-semantics` #7/#8）解锁为唯一剩余实施批次 | 归档后按 §9.2 / §11 append-only 规则回填；`.rddf/improvements/adr-governance-debt.md` 状态终态 + `improvement-approved.md` 移入「已实施」（见本次提交） |
| sprint-2026-12 | go-decision | G4 批 2 交付收口 + G6 Go：builder 在分支 `openspec/doc-layer-semantics` 提交 `8c9effc`（#4/#5/#6/#9/#10）→ 合 master `cf09e10` → `f7ccfa5`（#7 限定前缀收敛 + #8 守卫）→ `bd12b40`（守卫口径收紧）；verifier 验收 11/11 AC pass（`.rddf/reviews/doc-layer-semantics-verify.md`；回归 compiler 481 passed + 1 已知环境依赖 `live_e2e` 红、design/knowledge/plan/exec 537 passed、poc 119 passed、SHA fixtures 7/7 / research 12/12）；归档 `30ee9b7`（`openspec/changes/archive/2026-12-26-doc-layer-semantics/`；`openspec/doc-layer-semantics` 分支/worktree 已清理）；G6 判据评估 D1–D8 全满足（D1 `test_adr_metadata` Draft 引用守卫、D2 D 表行宽/锚点守卫、D3 必备章断言、D4 §11 集合相等、D5 `docs/README.md` 三层总纲、D6 术语表 + 跨层裸写守卫、D7 快照完整性守卫、D8 开放项台账） | G4 批 2 闭；G5 批 2 过；G6 Go，objective 完成（2026-12-26，status=completed） | 归档后按 §9.2 / §11 append-only 规则回填；`improvement-approved.md` 移入「已实施」（见本次提交） |
