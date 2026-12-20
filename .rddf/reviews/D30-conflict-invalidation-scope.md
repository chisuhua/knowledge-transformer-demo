# D30 审稿报告 · 决策冲突 reopen 的确认失效范围（P10 `Invalidated(c)`）

## 意图检查点

- 意图来源：用户 2026-12-20 裁决 D1「交 architect 先裁决」—— 解决 `ADR-design-009` 决策三「旧 `confirmed_conflicts` 全部作废」与 `ADR-design-008` §5 第 3 行 / AC7「只重确认受影响 CHOICE」的冲突（improvement `design-gate-machine` A19）。
- 范围边界：只裁决确认作废 / 重确认范围与 `Invalidated(c)` 定义；不改 I13/I14 激活阶段、不改 stale 定义、不改 ADR-008 其余内容。
- 审查域：其他审查（项目内架构文档 `docs/adr` + `docs/architecture`）。

## oracle 第 1 轮（审查模式）

session `ses_d6bbbd8c6ffeGry9PEnSuLWITb` — 判定：`REJECT`（方向成立，但草案把「本闸绑定集」与「确认沿用」混为一谈，且受影响判据漏确认准入/披露文本、同步面遗漏）。

must-fix：
1. 拆两条正交规则：本闸绑定集（本事件写 `chosen/status` 的 CHOICE ∪ 失效需重确认者）≠ 确认沿用集（旧闸已决且未失效者保留旧指针与旧确认）。
2. 用按 CHOICE 自包含的 `Invalidated(c)` 替代 `Affected` 公式（基线取 `c.info_snapshot_hash` 绑定的历史事件 `ev_old`）。
3. 同批澄清 I13 的确认定位规则（按 `c.info_snapshot_hash` 定位当前有效 `gate_decision` 事件，G1 或 G2）。
4. 补齐 6+2 处原子同步 + 新谓词落 `predicates.md`（ADR 只留指针）。

## oracle 复审（只验闭合）

session `ses_d6bb84271ffeV1bH3vTypPAVkf` — 判定：`REJECT`。前 3 类已闭合（新 G2 快照逃逸假绿 / I13 与 ADR-010 冲突 / 受影响判据漏确认准入与披露文本），余 3 项落点与登记缺口：
- 4a 规则 A/B/E 无规范落点（B2-一致性 / I14 / patch-protocol 三处未列同步）
- 4b 漏登 ADR-001 偏离条目（违反 predicates §12.4「先登 D 条目再写本文」）
- 4c P10 缺单源守卫、编号区间 P1–P9 未同步

处置：按 oracle 建议逐项补齐（ADR-001 新增 D30 + `:82` P1–P10；predicates §10b P10 + §1 总表 + G-l 守卫 + P6 收窄；ADR-008 §1/§3/§5、ADR-009 决策三/AC4、ADR-010 I13/AC4、patch-protocol §4、stage-validation §2 同步；5 处头部 P1–P10）。oracle 预算已用尽（1 轮 + 1 复审），不再第三轮；剩余闭合项交 critic 复核（见下）。

## critic（arch 档，1 轮）

session `ses_d6bb082ddffe1flp9avHXRjI31` — **APPROVE_WITH_CONDITIONS**（`mergeable: yes`，`scope_exceeded: false`，无 BLOCKER）。

SHOULD_FIX（已按建议钉死）：
1. §10b ②–⑤ 五条件的求值图未写明 → 补「②–⑤ 求值图」行：按当前图（reopen 签发新事件时的图态）求值，不得按 `ev_old` 快照图求值（否则 ②③ 恒等 = 死条件）。
2. 本闸绑定集与 B2-一致性的 `status ≠ pending` 不相容 → 绑定集补 `∩ c.status ≠ pending`；写明 `gate_decision.kernel_writes` 不含 `status→pending` 写。
NITS：`E_disclose(c)` 投影记法 → 已在「②–⑤ 求值图」行显式给出。

## 遗留（交 builder 实施，architect 写集之外）

- `compiler/README.md:26`、`compiler/domains/design/role_write_allowlist.json:5` 的 `P1–P9` → `P1–P10`。
- `compiler/tests/test_predicate_source.py` 的 `GUARDED_FORMS` 补 G-l（P10 定义式 + 五条件析取体禁写）及反向自检。

## 同步落点

- `docs/adr/ADR-design-001-e2e-flow.md`（D30、P1–P10）
- `docs/adr/ADR-design-008-gate-disclosure.md`（§1 B2 一致性/重指、§3 I14 注、§5 两行、悬空引用修正）
- `docs/adr/ADR-design-009-g2-gate.md`（决策三、AC4、头 P1–P10）
- `docs/adr/ADR-design-010-selection-carrier.md`（I13、AC4、§6 信封注、头 P1–P10）
- `docs/architecture/design-e2e-predicates.md`（§1 总表 P10、§10b P10、§11 G-l、P6）
- `docs/architecture/design-e2e-patch-protocol.md`（§4 gate_decision / 失效锚 / 信封注）
- `docs/architecture/design-e2e-stage-validation.md`（头 P1–P10、§2 G2 行）
