# adr-governance-debt

**ac_sharing**: full
**source_improvement**: adr-governance-debt
**siblings**: []

## Why

这四条缺陷有一个共同后果：**读者无法从 ADR 本身判断"这份文档能不能信"**。

- `Status: Draft` + 下游引用为"权威定义" ⇒ 读者若信 `Status` 则不敢引用，若信下游引用则不信 `Status`。**两个信号互相矛盾**。
- 偏离表超载 ⇒ 读者要判断某条偏离是"细节"还是"独立决策"，必须逐行读 4000 字符，**认知成本超过读正文**。
- G-k 悬空 ⇒ 守卫清单不是可信的守卫台账，改代码的人会以为 G-k 不受规格约束。
- `ADR-design-003` 的"当前不可验收"表 ⇒ 读者据此判断该 ADR 不可用，而实际早已落地，**结论完全相反**。

按本仓既有判据（`docs/architecture/design-e2e-predicates.md` §0 记录的失败模式："同一谓词在 3–4 份文档里各写一遍，改一处，另几处静默保持旧口径"），这四条是**同一失败模式在元数据层的重演**：同一事实（某 ADR 是否生效、某项是否落地）在多处各写一遍且互不一致。⇒ 处置原则一致：**收敛到单一权威表述 + 用机器守卫锁住**。

已有先例：本仓对谓词层做过同构处置（定义式收敛到真源 + `test_predicate_source.py` 机械守卫），本次是把该方法论**推广到元数据层**。

> **审查时点记载（2026-12-25）**：下列 4 条缺陷中，第 1 条已由 Gate G2 裁决（`02714a0`：`ADR-design-001` / `ADR-design-009` 均转 `Accepted`）闭合，第 3、4 条已由批次 A（`e287eba` / `c39d206`）闭合；**仅第 2 条（偏离表超载）仍开放**（见 #7）。下列正文保留审查时点原貌。

本仓 ADR 承担**唯一决策真源**职责，因此其 `Status` 与「关联 change」不是装饰字段，而是下游引用者的信任依据。但 2026-12-25 全量审查发现四类缺陷，全部属于**元数据层**而非决策层：

1. **`Status` 与实际权威性脱节**：`ADR-design-001` / `ADR-design-009` 至今为 `Draft`，但其"关联 change"早已全部归档落地；更关键的是，下游机制文档 `docs/architecture/design-e2e-stage-validation.md` §3.6 与 §4 **明确把 `ADR-design-009` 决策二当作"权威定义"引用**（原文：「本节的**权威定义**是 `ADR-design-009` 决策二的条件 6」）。⇒ **一份被下游当作权威真源引用的 ADR，自身仍标 `Draft`**。
   - 评审边界：`ADR-design-001` §本文档自身的签批判据说「真实模型垂直切片完成」是转 `Accepted` 的硬前置，而 `design-e2e-vertical-slice` 已于 2026-12-20 归档、3 例 live 证据在库（`examples/design-e2e/evidence/vertical-slice-20261220/`）。但 `ADR-design-002` 的转正硬前置是**另一条**（A 后端 `host-session` 形态的合规取证，roadmap BL-19，**未闭合**）。⇒ 两条前置**不可混为一谈**，必须分别裁决。

2. **偏离登记表超载**：`ADR-design-001` 的 D1–D32 偏离表已膨胀到 D31 单行 3981 字符、D29 2786 字符。偏离表本应承载"与源方案的偏离"，现在实际承载了**独立决策的完整推导**（如 D31 `g2_rev` 条件键、D25/D26 字段归属三分类）。这既是可读性问题，也是**偏离表与 ADR 正文的职责边界失守**。

3. **守卫编号悬空**：`docs/architecture/design-e2e-predicates.md` §11 守卫清单列 G-a…G-l（G-l 为 P10 定义式），但 `compiler/tests/test_predicate_source.py` 额外实现了 **G-k**（P7 代码侧单实现判据）。**代码里有、规格里没有** ⇒ 编号在规格侧悬空。该缺口已被 `.rddf/reviews/design-p7-single-impl-verify.md` 登记为 **R7**（owner: architect），至今未闭合。

4. **形态漂移**：`ADR-design-003`（投影器处置）与 `ADR-design-008`（闸门披露）**缺独立「后果 / 代价」章**，其余 17 篇均有。`ADR-design-003` 更严重：其 Verification 章的「各 AC 前置依赖与当前可验收性」表停留在 2026-12-11 时点，仍写「AC1 否 —— 未实现 runner」，而 runner 早已落地（`compiler/kernel/runner.py`）、454 项 compiler 测试全绿。
   - 附带事实错误：`ADR-design-008` §已知限制称「全库仍不存在真实 `events.jsonl` 台账」，但 `examples/design-e2e/evidence/vertical-slice-20261220/*/events.jsonl` 已入库（54 文件，`git ls-files` 可查）。

## What Changes

**In Scope**:

- `ADR-design-001` / `ADR-design-009` 的 `Status` 裁决（转正或显式标注"下游可引用"），及其签批判据与实际证据的对账。
- `ADR-design-001` D1–D32 偏离表的**职责收缩**：把已成型的独立决策拆出为独立 ADR 或机制文档，偏离表回归"仅记录偏离"本职。
- `ADR-design-003` / `ADR-design-008` 补齐独立「后果 / 代价」章。
- `ADR-design-003` Verification 章的时点对账；`ADR-design-008` §已知限制中已被推翻的事实陈述修正。
- `docs/architecture/design-e2e-predicates.md` §11 补登记 G-k（闭合 R7）。

**Out of Scope**:

- 任何**技术决策内容**的改写（谓词定义、闸门条件、字段归属、偏离裁断本身一律不动）。
- `ADR-design-002` 的 A 后端取证（roadmap BL-19，独立事项，仍归 architect 判定权）。
- `docs/research/` 快照的内容变更（其完整性已由 `test_research_snapshot_integrity.py` 守护）。
- ADR 的**新增**（本提案不新增决策）。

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
- [ ] `ADR-design-001` 偏离表中已成型的独立决策已迁入机制文档（不新建 ADR）；D 表剩余行均为"偏离事实"且**单行 ≤ 500 字符（由守卫断言）**；D 编号不重排；迁移文本不用谓词定义式；`compiler/tests/test_predicate_source.py` 的 D 锚点同批更新且 `test_predicate_source.py` 全绿。
- [ ] `ADR-design-003` 与 `ADR-design-008` 各有独立「后果 / 代价」章。✅ 已满足（`e287eba`）
- [ ] `ADR-design-003` 的「各 AC 前置依赖与当前可验收性」表已对账当前实现状态（至少 AC1/AC2 两行不再写"未实现"）。✅ 已满足（`e287eba`）
- [ ] `ADR-design-008` §已知限制中关于真实台账的陈述已修正为与证据一致的表述。✅ 已满足（`e287eba`）
- [ ] `docs/architecture/design-e2e-predicates.md` §11 已登记 G-k，且 §11 守卫编号集合与 `compiler/tests/test_predicate_source.py` 实现的编号集合相等（由守卫断言，非人工核对）。✅ 已满足（`e287eba` / `c39d206`）
- [ ] `compiler/tests/test_adr_metadata.py` 新增"`Status` 与下游权威引用一致性"判据（口径按主体「#11 实施规格」），带反例自检（构造"被引为权威却仍为 Draft"即判红）与扫描集非空断言。
- [ ] `compiler/tests/test_adr_metadata.py` 的必备章断言已扩展包含 `## 后果 / 代价`（闭合 objective D3 的机器证据），并具备反例自检。
- [ ] 全部既有守卫与回归仍全绿：`compiler/tests`、`design/knowledge/plan/exec/tests`、`poc/unified-layer-stack/tests`、两处 `sha256sum -c`（`compiler/fixtures/SHA256SUMS` 7 份；research 侧仅覆盖 `docs/research/specs/*.md` 12 份 + 主文档指纹表与 `SHA256SUMS.txt` —— **其余 research 正文无字节守卫**，不得称"全快照由机器锁死"）。
- [ ] 本提案每一条 AC 在 `.rddf/reviews/` 留有工具证据，并在报告内逐条绑定 AC ↔ 报告 ↔ commit 三元组（不以"看起来做完了"为完成判据）。

