---
name: adr-governance-debt
priority: P1
phase: phase-1
category: governance
type: feature
状态: pending
主题: design-e2e
依赖: ADR-design-001, ADR-design-009, ADR-design-003, ADR-design-008
来源: 2026-12-25 文档审查（docs/architecture + docs/adr 全量审查）的"短期做"条目
生成时间: 2026-12-25
roadmap_ref:
  project_id: design-e2e
  phase: phase-1
---

# adr-governance-debt

**主题**: design-e2e

> **状态**：待批准（2026-12-25）。
> 本提案只处理**决策层元数据与形态一致性**；**不改动任何已裁定的技术决策内容**。
> 2026-12-25 已先行完成的部分（死链修复 + 两个机械守卫 + README 刷新）见 §What Changes 的"已完成"标注。

## 架构依据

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
| 6 | **裁决 `ADR-design-001` / `ADR-design-009` 的 `Status`**：分别对账签批判据与实际证据 → 转 `Accepted` 或在元数据中显式声明"下游可引用性" | `docs/adr/` + 审稿留痕 | ⬜ **待办** |
| 7 | **`ADR-design-001` 偏离表职责收缩**：D25/D26/D30/D31/D32 等已成型的独立决策拆出为独立 ADR 或机制文档；D 表回归"仅记录偏离" | `docs/adr/` | ⬜ **待办** |
| 8 | `ADR-design-003` / `ADR-design-008` 补独立「后果 / 代价」章 | `docs/adr/` | ⬜ **待办** |
| 9 | `ADR-design-003` Verification 章时点对账；`ADR-design-008` §已知限制中"无真实 events.jsonl 台账"陈述修正为"无含 `gate_decision` 的真实台账" | `docs/adr/` | ⬜ **待办** |
| 10 | `design-e2e-predicates.md` §11 补登记 G-k（闭合 R7） | `docs/architecture/` | ⬜ **待办** |
| 11 | 扩展 `test_adr_metadata.py`：新增"`Status` 与下游权威引用一致性"判据（`Status=Draft` 却被他文引为权威定义 ⇒ 判红） | `compiler/tests/` | ⬜ **待办**（依赖 #6 先落定语义） |

**顺序约束**：#6 必须先于 #11（否则守卫无从判定"何为状态失配"）；#7 必须在 #6 之后（拆表会改变 ADR-001 的元数据）；#9/#10 彼此独立，可并行。

**#6 的裁决前置**（不可跳过、不可由本提案代决）：
- `ADR-design-001` 转 `Accepted` 需核对：真实模型垂直切片证据是否满足其自订签批判据（`design-e2e-vertical-slice` 已归档 + 3 例 live 证据在库）。
- `ADR-design-009` 转 `Accepted` 需核对：其 AC1–AC8 是否被 `design-gate-machine`（已归档，verifier 18/18 pass）满足，及其"被 ADR-010 阻塞"的 AC7 S5 半边现状。
- **两项裁决权归 architect**（ADR 自述的签批判据写明"真实模型垂直切片是阻塞转 Accepted 的硬前置"，而"是否满足"是 architect 判定），本提案只负责**把证据摆齐并让分歧可见**。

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

- [ ] `ADR-design-001` 的 `Status` 与其签批判据完成对账，处置结论（转 `Accepted` / 显式声明可引用性）写入 ADR 元数据并留审稿痕迹；`ADR-design-009` 同。
- [ ] `docs/architecture/design-e2e-stage-validation.md` 对 `ADR-design-009` 的"权威定义"引用与该 ADR 的 `Status` 不再矛盾（要么 ADR 转正，要么该引用改述其性质）。
- [ ] `ADR-design-001` 偏离表中已成型的独立决策已拆出为独立 ADR/机制文档；D 表剩余行均为"偏离事实"且单行长度不再超过可读阈值；`compiler/tests/test_predicate_source.py` 的 D 锚点随之更新且该守卫全绿。
- [ ] `ADR-design-003` 与 `ADR-design-008` 各有独立「后果 / 代价」章。
- [ ] `ADR-design-003` 的「各 AC 前置依赖与当前可验收性」表已对账当前实现状态（至少 AC1/AC2 两行不再写"未实现"）。
- [ ] `ADR-design-008` §已知限制中关于真实台账的陈述已修正为与证据一致的表述。
- [ ] `docs/architecture/design-e2e-predicates.md` §11 已登记 G-k，且 §11 守卫编号集合与 `compiler/tests/test_predicate_source.py` 实现的编号集合相等（由守卫断言，非人工核对）。
- [ ] `compiler/tests/test_adr_metadata.py` 新增"`Status` 与下游权威引用一致性"判据，且该判据具备反例自检（构造一个"被引为权威却仍为 Draft"的样例即判红）。
- [ ] 全部既有守卫与回归仍全绿：`compiler/tests`、`design/knowledge/plan/exec/tests`、`poc/unified-layer-stack/tests`、`sha256sum -c`（fixtures + research 快照）。
- [ ] 本提案每一条 AC 在 `.rddf/reviews/` 留有工具证据（不以"看起来做完了"为完成判据）。

## metis 结论

> 本提案在起草时未经独立 metis 复审（metis 是 planner 侧固定审查者，且其必读输入 `rdd-planner` 流程尚未在本仓启用）。下列条目为**起草者自检**，供批准前参考：
> - **隐藏意图**：真实目标不是"把 ADR 状态改好看"，而是**让"某 ADR 是否可被引用"成为机器可判的事实**，而非读者推断。⇒ 任何把"批量刷 Status"写成验收项的做法都应被拦下。
> - **歧义**：`ADR-design-001` 与 `ADR-design-002` 的签批判据相似（都提"真实模型垂直切片"），但一条是泛指、一条专指 A 后端形态。⇒ 混判会让 `ADR-002` 被误转正。**须分别裁决，此为 P0 风险。**
> - **AI slop 风险**：批量把 `Draft` 改 `Accepted` 以"消除不一致"；给偏离表换一种更长更整齐的排版（不拆内容）；新增泛化文档框架层（"ADR 元数据 schema v2"）—— 三者都应被拒。
> - **缺失的验收标准**：D 表拆分后的"可读阈值"未定量（建议：单行 ≤ 500 字符，超出即须拆行或拆篇）；`Status` 与"可引用性"二者的关系未在提案内定死（须由 #6 的裁决回填）。
> - **边界情况**：某 ADR 无「关联 change」（纯否定性决策，如 `ADR-design-005`）⇒ 守卫第 2 条须容错（当前实现已容错：字段缺失不判红，但字段存在却指空须判红）。
> - **建议修改**：P0 ① 显式写入"#6 分别裁决、不得批量"；P0 ② #7 与守卫锚点改动绑为同一 change；P1 ③ 定量可读阈值；P1 ④ #11 守卫的语义依赖 #6 结论，须写成"回填"而非"并行"。

## 复审处置（metis → 草稿）

- 待批准后由 planner 侧 metis 复审，回填本节。
