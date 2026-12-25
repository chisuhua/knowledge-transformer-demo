# ADR-design-009 · 转正批次（Status `Draft` → `Accepted`）· 审稿报告

> **对象**：`docs/adr/ADR-design-009-g2-gate.md` 的元数据（Status / 关联 change / 硬前置 / AC 映射 / 审稿报告 / 验收证据）、时点注（Verification 章、已知限制）。
> **批次性质**：转正裁决（不重审已闭合的起草决策；不改决策正文 / 选项对比表 / Verification 判据文本与复选框）。
> **审稿链**：oracle 第 1 轮 `REJECT` → 逐条修 → critic（见下）。
> **独立裁决**：本批与 `ADR-design-001` 分别对账、分别成报告（`ADR-design-001-acceptance-review.md`），不合并结论（improvement `adr-governance-debt` #6「分别对账、不得批量」）。
> **判据口径**：本文无独立「签批判据」小节 ⇒ 转正判据取 **Verification AC1–AC8 的落地证据对账 + 硬前置现状**。**`Accepted` = 决策生效，不等于 Verification 全通过；AC 复选框保持 `[ ]`。**

## 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | `ADR-design-009` 的 Status 仍 `Draft`，但其验证载体 change（`design-gate-machine` 等）已归档、硬前置 `ADR-design-010` 已 `Accepted` 并落地；本批对账 AC1–AC8 覆盖度与硬前置现状并裁决 `Draft → Accepted`。范围 = 元数据 / 时点注 / 本报告；不改决策正文与判据文本。 |
| 是否问用户 | **否** —— 用户口令「切 architect 并按你建议的顺序推进」已选定本批（P0 / Gate G2），意图来源=用户选择，无二义性。 |
| metis 是否先行 | **否** —— 意图已定；覆盖度边界交 oracle 判定。 |
| oracle 判定行原文 | 第 1 轮 `判定: REJECT`（BLOCKER 1 = 本 ADR 的 Status 超额宣称；BLOCKER 3 = 报告指针/入库）→ 修后见下「oracle 第 1 轮处置」 |

## 硬前置现状

| 项 | 证据 | 判定 |
|---|---|---|
| `ADR-design-010` | **已 `Accepted` 2026-12-14**；`design-adr010-carrier` 2026-12-15 归档（`.rddf/reviews/design-adr010-carrier-verify.md`） | 满足 |
| 原阻塞：S5 侧 `relaxes`→确认记录的引用闭环（I13；闭环判据在 S7 执行） | 机制 / I13 / S7 / D31 已随 `design-s7-release-gate`（2026-12-21 归档，11/11 pass）落地（`.rddf/reviews/design-s7-release-gate-verify.md`）。**口径限定**：正例仅合成台账可达，真实通路（`examples/design-e2e`）无 G1/G2 阶段 ⇒ **该路径无端到端真实取证**（verify 报告备注） | 已解除（带口径限定） |
| 条件 6(b) 的正式口径 | `adr-008-cond6b-rawdir-verify.md`（条件 6(b) 正式口径：`disclosed[]` 四元组与事件快照图上的 `E_disclose` 期望集相等 ⇒ `G2_COND6_B`） | 满足 |

## 逐 AC 覆盖与未覆盖子句（转正判据对账）

> 证据来源：`.rddf/reviews/design-gate-machine-verify.md`（18/18 pass，change 级）、`.rddf/reviews/design-s7-release-gate-verify.md`（11/11 pass，change 级）、`adr-008-cond6b-rawdir-verify.md`、`design-adr010-carrier-verify.md`。**change 级 AC pass ≠ 本文 Verification 全通过**；下列「未覆盖 / 边界」即不得视为已验的子句。

| AC | 覆盖证据（change 级） | 未覆盖 / 边界 |
|---|---|---|
| AC1 最小完整合法 G2 图通过 + OPTION 非 stale | `design-gate-machine` A3（`test_gate_predicates.py` 等，18/18 组内 AC-1） | 另有「条件 1 三维反例 / P9 规范化边界」子句在 change 级覆盖；非本文逐字对照 |
| AC2 无 DRIVER 阻断 + 缺 assesses / 重复冲突 / 空白 note/disposition / chosen 未命中 | `design-gate-machine` A3（AC-1、AC-2 组） | — |
| AC3 条件 6 正反例 | `design-gate-machine` A4（AC-2 组，18/18）；**正式 (b) 口径**见 `adr-008-cond6b-rawdir-verify.md` | **12-21 报告的 A4 是 008 降级口径**（只验 `info_snapshot_hash` 非空且等于 `snapshot_hash`；见 change proposal）；`test_gate_predicates.py:681-684` 只断言不出现 `G2_COND6_B` 而非整门 pass ⇒ **部分覆盖** |
| AC4 Author 本地缺陷不 reopen / `S3→S4→G2` 序列重入 / 仅 `Invalidated(c)` 确认作废并重确认 / stale 清零 | `design-gate-machine` 仓内 P10 / stale 单测（`test_gate_e2e.py` 等） | **无完整断言载体**：`compiler/kernel/gate_machine.py:91-123` 只记 outcome/rev/计数；`test_gate_e2e.py:38-75` 仅单测 P10 / stale 函数 ⇒ **序列重入与「本地缺陷不 reopen」未端到端直测**（部分） |
| AC5 reopen 计数按 G1 冻结周期计 / 回 G1 重置 / 两次用尽 → BLOCKED 或回 G1 | `design-gate-machine` AC-5（终态 BLOCKED）、AC-16（计数 / 幂等）见 verify 报告 | — |
| AC6 激活子集字段含 I12 / I13 / I14 激活结果与阶段 | `design-gate-machine` AC-6（change AC6）+ `design-s7-release-gate` AC-1（S7 接线）联合覆盖（`gate_predicates.py:377-405` 含 I12–14 与 stage） | 由 change AC6 + S7 AC1 联合覆盖（非单一 AC 承载） |
| AC7 `relaxes` 白名单：hard 仅 `user_chosen`、soft `user_chosen\|self_approved`、EXT / `silent_default` 拒绝 | `design-gate-machine` AC-7（change AC-9 组，`test_ac7_basis_table`）；S5 侧闭环经 I13 / `design-s7-release-gate` 与 `adr-008-cond6b-rawdir-verify.md` | S5 侧正例仅合成台账，真实通路无 G1/G2 未取证 |
| AC8 条件 4/6 优先级：violated 候选即使有确认记录仍不得被推荐 / `selected_as` | `design-gate-machine` AC-8（`test_g2_condition4_priority_even_with_confirmation` 等） | — |

## oracle 第 1 轮（`REJECT`）· 逐条处置（本 ADR 部分）

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **BLOCKER-1** | 009 Status「AC1–AC8 已…落地验证」超额：18/18 + 11/11 是 change 级结果；AC4 无断言载体；AC3 是 008 降级口径需补引 `adr-008-cond6b-rawdir-verify.md` 且 `test_gate_predicates.py:681-684` 仅断言无 `G2_COND6_B`；AC6 由 change AC6 + S7 AC1 联合覆盖；AC7 白名单本体由 change AC-9 覆盖。⇒ 可按「决策生效 ≠ Verification 全过」转正，但 Status 须删「AC1–AC8 已落地验证」、逐条写明未覆盖子句、保持 `[ ]` | **已修**：Status 改为「转正判据 = AC1–AC8 落地证据对账 + 硬前置现状；Accepted = 决策生效，不等于 Verification 全通过；复选框保持 `[ ]`」；未覆盖子句逐条写入本报告 §逐 AC 覆盖与未覆盖子句（AC3 / AC4 明确标部分覆盖，AC6 联合覆盖，AC7 真实通路限定）；`adr-008-cond6b-rawdir-verify.md` 已入验收证据行 | `ADR-design-009` Status / 验收证据；本报告 |
| **BLOCKER-3** | 报告指针悬空（`ADR-design-001-009-acceptance-review.md` 不存在且未经 critic） | **已修**：改为本报告（与本 ADR 改动同一提交落盘）并经 critic | `ADR-design-009` Status / 审稿报告；本报告 |
| SHOULD_FIX | 硬前置行「已解除」后紧跟未删的现在时「— 仅阻塞…」自相矛盾 | **已修**：改「— **原阻塞**：…」+「2026-12-25 转正时已解除」；不再有并存的现在时阻塞陈述 | `ADR-design-009` 硬前置行 |
| SHOULD_FIX | 「S5 闭环已落地」须限定「机制 / I13 / S7 / D31 已落地，正例仅合成台账，真实通路无 G1/G2 未取证」 | **已修**：硬前置行与已知限制转正注均加入口径限定，并引 `design-s7-release-gate-verify.md` 备注 | `ADR-design-009` 硬前置 / 已知限制 |
| SHOULD_FIX | 「AC7 的 S5 半边」旧称更正为 I13 | **已修**：已知限制该行改写为「（I13；旧称『AC7 的 S5 半边』）」 | `ADR-design-009` 已知限制 |
| SHOULD_FIX | 元数据对齐 003/007/008：`关联 change` 补 `design-s7-release-gate`；`AC 映射` 去「立项后」未来时并写实质映射；增 `验收证据` 行 | **已修**：关联 change 补 `design-s7-release-gate`；AC 映射改实质映射 + 指向本报告；新增验收证据行 | `ADR-design-009` 元数据 |
| NITS | Verification 章时点注需指向本报告 | **已修** | `ADR-design-009` Verification 注 |

## 已排除的替代方案

- 把 change 级 18/18 + 11/11 直接写成「ADR AC 全通过」：混淆 change 级验收与 ADR Verification（已修；`Accepted = 决策生效`）。
- 为通过转正而修改 Verification 判据文本或勾选复选框：越出转正批次范围（复选框保持 `[ ]`）。
- 把两条 ADR 合并成一份批次结论：`adr-governance-debt` #6 要求分别对账、不得批量 ⇒ 本报告独立成篇。

## critic 第 1 轮（arch 档 · `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: true` / BLOCKER 零）

**判定行原文**：「`profile: arch（ADR-design-001 / ADR-design-009 转正批次，两篇分别裁决）` … `# 审查结论：APPROVE_WITH_CONDITIONS` / `mergeable: yes（无 BLOCKER；条件见第 2 节）` / `scope_exceeded: true`」

**分别结论（ADR-009）原文**：「**ADR-design-009：APPROVE**。oracle 第 1 轮 BLOCKER-1 已闭合：Status 不再有「AC1–AC8 已落地验证」超额宣称，改为「证据对账 + 硬前置现状」并显式写「Accepted = 决策生效、复选框保持 `[ ]`」（diff 确认复选框未动）；未覆盖子句逐条点名（AC3 降级口径 + `test_gate_predicates.py:681-684` 仅断言无 `G2_COND6_B`、AC4 无断言载体、AC6 联合覆盖、AC7 真实通路限定）。硬前置行「原阻塞→已解除 + 口径限定」消除了时态矛盾。所引 verify 报告（gate-machine 18/18、s7-release-gate 11/11、cond6b、adr010-carrier）全部在库已入库（我已核）。判据充分性：009 无自订签批判据小节，其权威性已被 `stage-validation` §3.6 明示（「不一致时以 ADR-009 为准」），D1 判据正是消除「被引为权威却标 Draft」——转正成立。」

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| SHOULD_FIX（提交前条件） | 工作区还有 4 个声明范围外文件（`.rddf/roadmap.md`、`.rddf/improvement-approved.md`、`.rddf/improvement-suggestions.md`、`.rddf/improvements/landing-order-f5ede24-exemption.md`）；本批提交只含 4 个声明文件，4 个 `.rddf` 文件拆独立提交 | **已执行**：本批提交只暂存并提交 4 个声明文件；4 个 `.rddf` 文件为会话前既存未提交工作，未触碰、未提交；其中 `.rddf/roadmap.md` 的 Objectives `_(none)_` 与 `objective-doc-governance-path.md` 的 `status: active` 矛盾登记为遗留、交 planner 处置 | 提交边界；本报告 |
| NITS | 报告「critic 第 1 轮」待回填：请原样引用判定行，勿摘要化 | **已回填**：判定行与分别结论按原文引用（见上） | 本报告 |

**无 BLOCKER** ⇒ 不触发复审；`scope_exceeded: true` 项不进入返工队列。
