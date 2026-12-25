---
name: adr-governance-debt
priority: P1
phase: phase-1
category: governance
type: feature
状态: "✅ **已完成并归档**（2026-12-26 归档） · 原记录：✅ **已批准（2026-12-25）**；待 rdd-builder P0 生成 openspec proposal · 原记录：pending"
主题: design-e2e
依赖: ADR-design-001, ADR-design-009, ADR-design-003, ADR-design-008
来源: 2026-12-25 文档审查（docs/architecture + docs/adr 全量审查）的"短期做"条目
生成时间: 2026-12-25
roadmap_ref:
  project_id: design-e2e
  phase: phase-1
last_feedback_id: feedback-20261225-001
last_feedback_at: '2026-12-25T13:23:58+00:00'
feedback_status: noted
---

# adr-governance-debt

**主题**: design-e2e

> **状态**：已批准（2026-12-25，planner Gate G1）；待 rdd-builder P0 生成 openspec proposal。
> 本提案只处理**决策层元数据与形态一致性**；**不改动任何已裁定的技术决策内容**。
> 已先行完成的部分（死链修复 + 两个机械守卫 + README 刷新 + 批次 A + Gate G2 裁决）见 §What Changes 的 ✅ 标注与 commit。

## 架构依据

> **审查时点记载（2026-12-25）**：下列 4 条缺陷中，第 1 条已由 Gate G2 裁决（`02714a0`：`ADR-design-001` / `ADR-design-009` 均转 `Accepted`）闭合，第 3、4 条已由批次 A（`e287eba` / `c39d206`）闭合；**仅第 2 条（偏离表超载）仍开放**（见 #7）。下列正文保留审查时点原貌。

本仓 ADR 承担**唯一决策真源**职责，因此其 `Status` 与「关联 change」不是装饰字段，而是下游引用者的信任依据。但 2026-12-25 全量审查发现四类缺陷，全部属于**元数据层**而非决策层：

1. **`Status` 与实际权威性脱节**：`ADR-design-001` / `ADR-design-009` 至今为 `Draft`，但其"关联 change"早已全部归档落地；更关键的是，下游机制文档 `docs/architecture/design-e2e-stage-validation.md` §3.6 与 §4 **明确把 `ADR-design-009` 决策二当作"权威定义"引用**（原文：「本节的**权威定义**是 `ADR-design-009` 决策二的条件 6」）。⇒ **一份被下游当作权威真源引用的 ADR，自身仍标 `Draft`**。
   - 评审边界：`ADR-design-001` §本文档自身的签批判据说「真实模型垂直切片完成」是转 `Accepted` 的硬前置，而 `design-e2e-vertical-slice` 已于 2026-12-20 归档、3 例 live 证据在库（`examples/design-e2e/evidence/vertical-slice-20261220/`）。但 `ADR-design-002` 的转正硬前置是**另一条**（A 后端 `host-session` 形态的合规取证，roadmap BL-19，**未闭合**）。⇒ 两条前置**不可混为一谈**，必须分别裁决。

2. **偏离登记表超载**：`ADR-design-001` 的 D1–D32 偏离表已膨胀到 D31 单行 3981 字符、D29 2786 字符。偏离表本应承载"与源方案的偏离"，现在实际承载了**独立决策的完整推导**（如 D31 `g2_rev` 条件键、D25/D26 字段归属三分类）。这既是可读性问题，也是**偏离表与 ADR 正文的职责边界失守**。

3. **守卫编号悬空**：`docs/architecture/design-e2e-predicates.md` §11 守卫清单列 G-a…G-l（G-l 为 P10 定义式），但 `compiler/tests/test_predicate_source.py` 额外实现了 **G-k**（P7 代码侧单实现判据）。**代码里有、规格里没有** ⇒ 编号在规格侧悬空。该缺口已被 `.rddf/reviews/design-p7-single-impl-verify.md` 登记为 **R7**（owner: architect），至今未闭合。

4. **形态漂移**：`ADR-design-003`（投影器处置）与 `ADR-design-008`（闸门披露）**缺独立「后果 / 代价」章**，其余 17 篇均有。`ADR-design-003` 更严重：其 Verification 章的「各 AC 前置依赖与当前可验收性」表停留在 2026-12-11 时点，仍写「AC1 否 —— 未实现 runner」，而 runner 早已落地（`compiler/kernel/runner.py`）、454 项 compiler 测试全绿。
   - 附带事实错误：`ADR-design-008` §已知限制称「全库仍不存在真实 `events.jsonl` 台账」，但 `examples/design-e2e/evidence/vertical-slice-20261220/*/events.jsonl` 已入库（54 文件，`git ls-files` 可查）。

## 范围

- **In Scope**
  - `ADR-design-001` / `ADR-design-009` 的 `Status` 裁决（转正或显式标注"下游可引用"），及其签批判据与实际证据的对账。
  - `ADR-design-001` D1–D32 偏离表的**职责收缩**：把已成型的独立决策拆出为独立 ADR 或机制文档，偏离表回归"仅记录偏离"本职。
  - `ADR-design-003` / `ADR-design-008` 补齐独立「后果 / 代价」章。
  - `ADR-design-003` Verification 章的时点对账；`ADR-design-008` §已知限制中已被推翻的事实陈述修正。
  - `docs/architecture/design-e2e-predicates.md` §11 补登记 G-k（闭合 R7）。
- **Out of Scope**
  - 任何**技术决策内容**的改写（谓词定义、闸门条件、字段归属、偏离裁断本身一律不动）。
  - `ADR-design-002` 的 A 后端取证（roadmap BL-19，独立事项，仍归 architect 判定权）。
  - `docs/research/` 快照的内容变更（其完整性已由 `test_research_snapshot_integrity.py` 守护）。
  - ADR 的**新增**（本提案不新增决策）。

## Why

这四条缺陷有一个共同后果：**读者无法从 ADR 本身判断"这份文档能不能信"**。

- `Status: Draft` + 下游引用为"权威定义" ⇒ 读者若信 `Status` 则不敢引用，若信下游引用则不信 `Status`。**两个信号互相矛盾**。
- 偏离表超载 ⇒ 读者要判断某条偏离是"细节"还是"独立决策"，必须逐行读 4000 字符，**认知成本超过读正文**。
- G-k 悬空 ⇒ 守卫清单不是可信的守卫台账，改代码的人会以为 G-k 不受规格约束。
- `ADR-design-003` 的"当前不可验收"表 ⇒ 读者据此判断该 ADR 不可用，而实际早已落地，**结论完全相反**。

按本仓既有判据（`docs/architecture/design-e2e-predicates.md` §0 记录的失败模式："同一谓词在 3–4 份文档里各写一遍，改一处，另几处静默保持旧口径"），这四条是**同一失败模式在元数据层的重演**：同一事实（某 ADR 是否生效、某项是否落地）在多处各写一遍且互不一致。⇒ 处置原则一致：**收敛到单一权威表述 + 用机器守卫锁住**。

已有先例：本仓对谓词层做过同构处置（定义式收敛到真源 + `test_predicate_source.py` 机械守卫），本次是把该方法论**推广到元数据层**。

## What Changes

| # | 处置 | 载体 | 状态 |
|---|---|---|---|
| 1 | 6 处 change 路径死链 → 指向实际归档目录 | `docs/adr/*.md` | ✅ **已完成**（2026-12-25，commit `49efd93`） |
| 2 | `ADR-design-001` / `ADR-design-009` 的「关联 change」由 `backlog:` 改为实际归档清单 | `docs/adr/*.md` | ✅ **已完成**（commit `49efd93`） |
| 3 | 新增 `compiler/tests/test_adr_metadata.py`：change 路径死链 / 关联 change 指向不存在 change / ADR 缺必备元数据 | `compiler/tests/` | ✅ **已完成**（commit `49efd93`） |
| 4 | 新增 `compiler/tests/test_research_snapshot_integrity.py`：快照字节完整性 + 主文档指纹表与 `SHA256SUMS.txt` 逐条一致 | `compiler/tests/` | ✅ **已完成**（commit `49efd93`） |
| 5 | README：ADR 表补至 19 篇并校正状态、测试基线更新为实测、目录地图补 `docs/research/`、修正两条被推翻的已知边界 | `README.md` | ✅ **已完成**（commit `49efd93`） |
| 6 | **裁决 `ADR-design-001` / `ADR-design-009` 的 `Status`**：分别对账签批判据与实际证据 → 两篇均转 `Accepted` | `docs/adr/` + 审稿留痕 | ✅ **已完成**（2026-12-25，Gate G2；commit `02714a0`；审稿报告 `.rddf/reviews/ADR-design-001-acceptance-review.md` / `ADR-design-009-acceptance-review.md`） |
| 7 | **`ADR-design-001` 偏离表职责收缩**（G4 批 1）：10 行受管 D 迁入机制文档（**`design-e2e-predicates.md`** / **`design-e2e-patch-protocol.md`**，**不含 `design-e2e-stage-validation.md`**；不新建 ADR）；D 表回归"仅记录偏离" | `docs/adr/` + `docs/architecture/` | ⬜ **待办**（落点已由 architect 裁决 `d2d83ef`；规格见下「#7 实施规格」） |
| 8 | `ADR-design-003` / `ADR-design-008` 补独立「后果 / 代价」章 | `docs/adr/` | ✅ **已完成**（2026-12-25，批次 A，commit `e287eba`） |
| 9 | `ADR-design-003` Verification 章时点对账；`ADR-design-008` §已知限制中"无真实 events.jsonl 台账"陈述修正为"无含 `gate_decision` 的真实台账" | `docs/adr/` | ✅ **已完成**（2026-12-25，批次 A，commit `e287eba`） |
| 10 | `design-e2e-predicates.md` §11 补登记 G-k（闭合 R7），并把 §11 编号集合 ↔ 代码实现编号集合的双向相等做成断言 | `docs/architecture/` + `compiler/tests/` | ✅ **已完成**（2026-12-25，`e287eba` + 相等断言 `c39d206`） |
| 11 | 扩展 `test_adr_metadata.py`：新增"`Status` 与下游权威引用一致性"判据（`Status=Draft` 却被他文引为权威定义 ⇒ 判红） | `compiler/tests/` | ⬜ **待办**（G2 已裁决 `02714a0`，依赖已解除；口径见下「#11 实施规格」） |
| 12 | 扩展 `test_adr_metadata.py` 的必备章断言：`## 后果 / 代价` 纳入必备章（闭合 objective D3 的机器证据；批次 A 只补了章节，`test_required_sections_present` 现仍只查 4 项） | `compiler/tests/` | ⬜ **待办** |

**顺序约束**：#11 的判定口径依赖 #6 的裁决结论（✅ 已裁决 `02714a0`）；#7 与 `test_predicate_source.py` 的 `D_TABLE` 锚点核验**同批**（按裁决 §2.4：**`D_TABLE` 路径不变**，不迁指向）；#12 独立（可随 #11 同批）；#8–#10 已完成。

**#7 实施规格**（对齐 G4 裁决 + metis 复审 + **architect 落点裁决 `d2d83ef`**；细则以 `.rddf/reviews/ADR-design-001-d-table-split-ruling.md` §1–§2 为准）：

- **落点已钉死**（architect，`d2d83ef`，oracle 3 轮 + critic arch 档 APPROVE）：`docs/architecture/design-e2e-predicates.md` = D23 / D24 / D30；`docs/architecture/design-e2e-patch-protocol.md` = D18 / D21 / D25 / D26 / D29 / D31 / D32；**`design-e2e-stage-validation.md` 不作落点**；**不新建 ADR、不新造文档层**。
- **受管 D 编号判定规则（已收敛为纯行宽）**：**单行 > 500 字符**（Unicode 字符数 `len(line)`，非字节）⇒ 受管；**弃用**「或承载独立决策推导」第二析取支（不可机判）。**受管清单 = 10 行**：D18 / D21 / D23 / D24 / D25 / D26 / D29 / D30 / D31 / D32；其余 22 行留表（原 16 候选为 UTF-8 字节口径；D27 / D28 / D11 / D19 / D10 / D17 字节超阈但字符未超 ⇒ 留表）。迁移清单须在实施 change 的 `design.md` 穷举并逐条标去留。
- **D 编号不重排、不复用**；受管 D 行缩为**一行 5 列指针**（保留 D 编号 + 一句偏离事实 + 细节指针 + 一句理由 + 原归属；≤500 字符、剥离行内代码后恰 6 个 `|`；模板见裁决 §2.1）。
- **合并补缺**（不整行追加；已覆盖条款不重复写正文；历史/作废陈述不迁入现行区）；**冻结 `patch-protocol` 的 `## 1.`–`## 7.` 编号**（新增落点只写既有节内列表条/段落，不新增 `##` 节）。
- 迁移文本**不得**复制谓词定义式（改用谓词编号指针；**禁写集不止 `GUARDED_FORMS`**：另含 G-i / G-j / G-k；全绿清单见裁决 §2.8）。
- **`D_TABLE` 锚点**：**路径不变**（仍指 `ADR-design-001-e2e-flow.md`）—— 指针行以 `| D<n> |` 开头使 `D_ROW_RE` 原样匹配、`registered_d_numbers()` 仍为 D1–D32；「同批迁移」按裁决 §2.4 解释为同批核验 `test_d_table_non_empty` / `test_referenced_d_numbers_are_registered` 全绿（不改指向、不做多文件并集）。
- **行宽上限由守卫断言**（单行 ≤ 500 字符；边界 500 绿 / 501 红；带反例自检与受检集非空；不占 G-x 编号、不改 §11 表 / `implemented_guard_ids()`）。
- builder 在 `.rddf/reviews/` 交**逐 D 条款对照表**（原 D 子句 ↔ 落点小节 / 既有已覆盖位置 / 不迁理由），作为「不改决策内容」的可审证据。

**#11 实施规格**（对齐 metis 复审）：

- 单一条判据（**不得**扩为通用 ADR 元数据 lint）：`Status` 为 `Draft` 的 ADR 被他文以「权威定义 / 权威真源 / 唯一权威 / 以…为准」等触发短语引用 ⇒ 判红。
- **Status 解析**：只读 ADR 元数据表 `Status` 行首个状态 token（不全文搜索）。
- **合法中间态**：`Proposed` 被下游引用不判红（objective §9.1 容错口径）；`ADR-knowledge-002..005` 仍 `Draft` 且被 `docs/research/README.md` 称「唯一通道」是否按权威引用处理须在实施前定口径并写入测试注释。
- **自检**：正例（构造「被引为权威却仍 `Draft`」⇒ 红）/ 负例（`Accepted` 被引 ⇒ 绿；非触发短语提及 ⇒ 绿）/ 扫描集非空断言（防恒绿）。

**#6 的裁决前置（✅ 已由 architect 于 2026-12-25 裁决，commit `02714a0`）**：
- `ADR-design-001` / `ADR-design-009` 的签批判据对账与转正结论见上表 #6；审查时点记载保留在上方 §架构依据 引注内。

## Capabilities

- **ADR 元数据的单一权威判定**：任一 ADR 的 `Status`、权威性、可引用性由一处表述，下游引用不再需要读者自行判断。
- **偏离表回归本职**：`ADR-design-001` 的 D 表只留偏离事实，独立决策各自成篇 ⇒ 偏离表可被快速通读。
- **守卫台账可信**：§11 清单 = 代码实现的真集；新增/删除守卫必须同步改规格（由 #11 的守卫锁住）。
- **"某项是否落地"不再靠读者推断**：Verification 章的时点对账由本次修正固定，且此后由 #11 类守卫维持。

## Impact

**正面**
- 消除"信 Status 还是信下游引用"的二义性。
- 偏离表可读性提升；ADR-001 的维护成本下降。
- 元数据层从"靠人读"转为"靠机器判"，后续同类漂移当场拦截。

**风险与代价（须诚实登记）**
- **#7 拆表触及 ADR-001 的正文**：偏离登记是 `ADR-design-001` 独有的偏离登记真源（`compiler/tests/test_predicate_source.py` 的 `D_TABLE` 锚定它）。拆分须**同步改守卫锚点**，否则 `test_predicate_source.py` 的 D 编号校验会判红。⇒ #7 的实施必须与守卫改动同批。
- **#6 可能暴露真实缺口**：若 `ADR-design-001`/`009` 的签批判据实际未被满足，转正会被否，转而需要在 ADR 中显式声明下游可引用性 —— 这会**增加**文档而非减少，需要预先接受"裁决可能不通过"。
- **元数据修正不改变任何运行时行为** ⇒ 全部改动可回归验证，无生产风险。

**对不在本提案范围的影响**：无。`ADR-design-002` 的 BL-19 取证、`docs/research/` 快照内容均不受影响。

## Acceptance

> AC 复选框沿用本仓惯例保持 `[ ]`（既有归档提案同样不勾）；每条 AC 的完成证据落 `.rddf/reviews/` 并绑 commit。**已完成**的 AC 以「✅ 已满足」标注。

- [ ] `ADR-design-001` 的 `Status` 与其签批判据完成对账，处置结论写入 ADR 元数据并留审稿痕迹；`ADR-design-009` 同。✅ 已满足（2026-12-25，`02714a0`；`.rddf/reviews/ADR-design-001-acceptance-review.md` / `ADR-design-009-acceptance-review.md`）
- [ ] `docs/architecture/design-e2e-stage-validation.md` 对 `ADR-design-009` 的"权威定义"引用与该 ADR 的 `Status` 不再矛盾。✅ 已满足（`009` 已转 `Accepted`，`02714a0`）
- [ ] `ADR-design-001` 偏离表中已成型的独立决策已迁入机制文档（不新建 ADR）；D 表剩余行均为"偏离事实"且**单行 ≤ 500 字符（由守卫断言）**；D 编号不重排；迁移文本不用谓词定义式；`compiler/tests/test_predicate_source.py` 的 D 锚点同批更新且 `test_predicate_source.py` 全绿。（**注（2026-12-26，按 architect 裁决 `d2d83ef`）**：受管 = 单行 > 500 **字符**的 10 行（D18 / D21 / D23 / D24 / D25 / D26 / D29 / D30 / D31 / D32），逐 D 落点见裁决 §1.3；受管行缩为**一行 5 列指针**（保留一句偏离事实 + 归属 + 细节指针，模板见裁决 §2.1）；「D 锚点同批更新」= **`D_TABLE` 路径不变**、同批核验 `D_ROW_RE` 仍匹配（裁决 §2.4）。）
- [ ] `ADR-design-003` 与 `ADR-design-008` 各有独立「后果 / 代价」章。✅ 已满足（`e287eba`）
- [ ] `ADR-design-003` 的「各 AC 前置依赖与当前可验收性」表已对账当前实现状态（至少 AC1/AC2 两行不再写"未实现"）。✅ 已满足（`e287eba`）
- [ ] `ADR-design-008` §已知限制中关于真实台账的陈述已修正为与证据一致的表述。✅ 已满足（`e287eba`）
- [ ] `docs/architecture/design-e2e-predicates.md` §11 已登记 G-k，且 §11 守卫编号集合与 `compiler/tests/test_predicate_source.py` 实现的编号集合相等（由守卫断言，非人工核对）。✅ 已满足（`e287eba` / `c39d206`）
- [ ] `compiler/tests/test_adr_metadata.py` 新增"`Status` 与下游权威引用一致性"判据（口径按主体「#11 实施规格」），带反例自检（构造"被引为权威却仍为 Draft"即判红）与扫描集非空断言。
- [ ] `compiler/tests/test_adr_metadata.py` 的必备章断言已扩展包含 `## 后果 / 代价`（闭合 objective D3 的机器证据），并具备反例自检。
- [ ] 全部既有守卫与回归仍全绿：`compiler/tests`、`design/knowledge/plan/exec/tests`、`poc/unified-layer-stack/tests`、两处 `sha256sum -c`（`compiler/fixtures/SHA256SUMS` 7 份；research 侧仅覆盖 `docs/research/specs/*.md` 12 份 + 主文档指纹表与 `SHA256SUMS.txt` —— **其余 research 正文无字节守卫**，不得称"全快照由机器锁死"）。
- [ ] 本提案每一条 AC 在 `.rddf/reviews/` 留有工具证据，并在报告内逐条绑定 AC ↔ 报告 ↔ commit 三元组（不以"看起来做完了"为完成判据）。

## metis 结论

> metis 独立复审（2026-12-25，planner Gate G1 前，1 轮，session `ses_d52bf6779ffehIpZTSYka9WcIc`，覆盖本轮两份 improvement：`adr-governance-debt` / `doc-layer-semantics`）。逐条处置见「复审处置」段。

- **隐藏意图**：真实目标不是把 ADR 状态改整齐，而是让「某 ADR 是否生效、可被引用」成为**单一且可机判的事实**（任何批量改 `Status` 的做法都应被拦）；D 表拆分后偏离登记仍是**唯一真源且可追溯**（D 编号不丢、跨文档引用不悬空）；improvement 本身是执行合同，须与仓库现状同步。
- **歧义**：草稿把 #6/#8/#9/#10 标「待办」与现状冲突（实已完成）；#7 范围写「D25/D26/D30/D31/D32 等」不可判定、载体写「独立 ADR 或机制文档」与 G4 裁决（只迁机制文档）冲突、可读阈值未定量、未指迁入哪份机制文档；#11「下游权威引用」缺触发短语 / 扫描范围 / `Status` 解析 / 合法中间态的可机检定义。
- **AI slop 风险**：#11 扩张成通用 ADR 元数据 lint（应锁死单一条判据）；#7 退化成重排版 D 表或新造偏离登记文档层；重编号全部 D 行（破坏 D 编号稳定性）；把已完成项再次列为本期工作量。
- **缺失的验收标准**：缺「状态回填」类 AC；**objective D3 的机器证据无归属**（`test_adr_metadata.py` 必备章断言仍只查 4 项，本提案无条目负责扩到「后果 / 代价」）；#7 缺定量行宽阈值 / 受管 D 穷举清单 / 迁移落点 / D 编号不重排 / 守卫断言；#11 缺触发模式 / Status 解析 / 合法中间态矩阵 / 正·负·空集自检；AC 中 research 快照表述超额（守卫只锁 `specs/*.md` 12 份 + 主文档指纹表）。
- **边界情况**：#7 迁移文本若含定义式会撞 G-a…G-l 禁写集；`D_TABLE` 正则以表格行形态为正则锚；#11 的 `Status` 行形态多样（带说明语），须锚定元数据表 `Status` 行首个状态 token（`ADR-design-012` / `ADR-knowledge-002` 正文均含 `Status` 字样）；`Proposed` 被引须容错、`ADR-knowledge-002..005` 仍 `Draft` 且被称「唯一通道」有首日误红风险；扫描集需非空断言（防恒绿）。
- **建议修改**：P0-1 独立复审取代自检、正文改审查时点、已完成项回填；P0-2 #7 对齐 G4 并钉死落点口径；P0-3 #7 定量阈值 + D 编号不重排 + 定义式改指针 + 锚点同批 + 守卫断言；P0-4 新增 AC 扩必备章断言（闭合 D3）；P0-5 #11 先定口径再实施；P1-6 收窄 research 快照表述；P1-7 AC 绑报告与 commit、把「同批」写进顺序约束；P2-8 objective §11 补 G2 台账行并清理 §10 已完成项（planner 侧）。

## 复审处置（metis → 草稿）

- **P0-1 采纳**：本节已替换为本次独立复审摘要（原「起草者自检」段删除）；§架构依据 加「审查时点记载」注；What Changes #6/#8/#9/#10 标 ✅ 并绑 commit / 审稿报告；AC 复选框按本仓惯例保持 `[ ]`、完成证据落 `.rddf/reviews/`。
- **P0-2 采纳（部分交 architect）**：#7 删去「或独立 ADR」，写死「只迁入机制文档、不新建 ADR」；「等」改为**判定规则 + 候选穷举**（行宽 > 500 字符或承载独立决策推导；2026-12-25 实测候选 16 行）；**具体落点文件由 architect 在批 1 开工前钉死**（G4 裁决只定「迁入机制文档」，未定具体文件；planner 不代裁归属）。
- **P0-3 采纳**：#7 写入单行 ≤ 500 字符阈值且**由守卫断言**；D 编号不重排不复用；迁移文本用谓词编号指针替代定义式；`D_TABLE` 锚点同批迁移并保持 `test_predicate_source.py` 全绿。
- **P0-4 采纳**：新增 #12（扩展 `test_adr_metadata.py` 必备章断言纳入 `## 后果 / 代价`）及对应 AC，闭合 objective D3 的机器证据缺口。
- **P0-5 采纳**：#11 增「实施规格」（触发短语 / `Status` 行首 token 解析 / 合法中间态矩阵 / 正例·负例·空集自检 / 单判据不扩张），实施前须先定口径。
- **P1-6 采纳**：AC 中 research 快照表述收窄为「`specs/*.md` 12 份 + 主文档指纹表 / `SHA256SUMS.txt`」，并声明其余正文无字节守卫。
- **P1-7 采纳**：AC 绑定 `.rddf/reviews/` 报告与 commit；「#7 与 D 锚点同批」写入顺序约束。
- **P2-8 采纳**：本次批准同批补 objective §11 的 G2 台账行并清理 §10 已完成项。
- **2026-12-26 同步（architect 落点裁决 `d2d83ef` 后）**：#7 按其 §4 同步——落点钉死（predicates = D23/D24/D30；patch-protocol = D18/D21/D25/D26/D29/D31/D32；不含 stage-validation）、受管判定收敛为**纯行宽**（单行 > 500 **字符**；10 行）、AC 补注指针行形态、`D_TABLE` 路径不变（裁决 §2.4）、What Changes #7 状态更新。裁决经 oracle 3 轮（REJECT → REJECT → APPROVE）+ critic arch 档 APPROVE。

## Feedback

### feedback-20261225-001

- **source**: rdd-builder
- **kind**: blocked
- **created_at**: 2026-12-25T13:23:58+00:00
- **resolution**: open

#### Body

实施 #11/#12 已完成（commit 2a2da40，7 passed），#7 受阻：G4 批 1 需 architect 先钉死机制文档落点（G4 裁决只定「迁入机制文档」，未定具体文件：候选 design-e2e-predicates.md / design-e2e-patch-protocol.md / design-e2e-stage-validation.md）。drift 后按改进提案「#7 实施规格」重写 Task。
