# ADR-design-001 · 转正批次（Status `Draft` → `Accepted`）· 审稿报告

> **对象**：`docs/adr/ADR-design-001-e2e-flow.md` 的元数据（Status / 关联 change / AC 映射 / 审稿报告 / 验收证据）、签批判据复选框、时点注（各 AC 可验收性表、已知限制）与最小状态同步（ADR-009 / 010 现状行）。
> **批次性质**：转正裁决（不重审已闭合的起草决策；不改决策正文 / 选项对比表 / Verification 判据文本与复选框 / 偏离表 D1–D32）。
> **审稿链**：oracle 第 1 轮 `REJECT` → 逐条修 → critic（见下）。
> **独立裁决**：本批与 `ADR-design-009` 分别对账、分别成报告（`ADR-design-009-acceptance-review.md`），不合并结论；`ADR-design-002` 的 BL-19（A 后端 host-session 合规取证）未闭合，不参与本文判定。

## 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | `ADR-design-001` 的 Status 仍 `Draft`，但其关联 change 已全部归档、5 条签批判据中的硬前置（真实模型垂直切片）已完成；本批按其自订 5 条签批判据逐项对账并裁决 `Draft → Accepted`。范围 = 元数据 / 时点注 / 本报告；不改决策正文与判据文本。 |
| 是否问用户 | **否** —— 用户口令「切 architect 并按你建议的顺序推进」已选定本批（P0 / Gate G2），意图来源=用户选择，无二义性。 |
| metis 是否先行 | **否** —— 意图已定；可枚举边界（第 3 条字面张力、时点注形态）交 oracle 判定。 |
| oracle 判定行原文 | 第 1 轮 `判定: REJECT`（3 BLOCKER，其中本 ADR 专属为 BLOCKER 2；BLOCKER 1 归 009、BLOCKER 3 为报告/入库）→ 修后见下「oracle 第 1 轮处置」 |

## 证据对账（ADR-001 自身 5 条签批判据）

| # | 签批判据 | 证据 | 判定 |
|---|---|---|---|
| 1 | 偏离登记表覆盖全部与源方案的冲突，且每条有归属 | `docs/adr/ADR-design-001-e2e-flow.md` D1–D32 共 32 行、去重 32、每行「归属」列非空（机械核验 0 空行）；D 编号一致性由 `compiler/tests/test_predicate_source.py` 的 D 锚点守卫锁住 | 满足 |
| 2 | 每个延后校验项都有回退去向（阻断→回退→复算→用户确认） | `docs/architecture/design-e2e-stage-validation.md` §2 阶段表「失败回退到」列逐阶段给出（S1.5→S1；G1→S1(rev+1)；S3 I6 盲区→再跑 S3 / 回 S1；S5→S4/G2/G1；S6→S5/G2；S7→S6/S5/G1）；复算与重新确认规则见 `design-e2e-patch-protocol.md` §4「失效锚与重锚事件」（`expected_hash` 变 ⇒ `rev` 递增 + 仅 `Invalidated(c)`（P10）的 CHOICE 确认作废并重确认、未受影响者保留旧确认）。**残留**：`stage-validation.md` §2 S6 行（`realizes`/I4 → 回 S5 补 DESIGN 分解）未显式写「用户是否需重新确认」子句 ⇒ 记遗留（去向与重确认总则在协议 §4），不否决本判据 | 满足（有残留注） |
| 3 | GATE 条件全部可由「图字段 + 边」判定，不引用投影产物 | `ADR-design-009` 决策二逐条条件以图字段 / 边 + 台账事件判定（起草审稿 critic 第 3 轮 B3 闭合：「新谓词只引用图内字段与边，不引用投影产物」）；`design-e2e-stage-validation.md` §3.5：条件 4 判定方 = 图遍历期望集，被判定方 = GATE 内渲染展示面（走投影路径），两者走不同路径。**口径：非原字面满足** —— `ADR-design-008`/`010` 之后条件 4 期望集与条件 5 `basis` 已超出「仅图字段 + 边」字面；按演进口径满足：**期望集独立源自图 / 台账、不由投影自证**。字面措辞为 008/009/010 之前写法（起草审稿 critic 第 3 轮建议 5 已记 backlog） | 满足（演进口径，非原字面） |
| 4 | oracle 与 critic 的 BLOCKER 全部闭合 | 起草审稿 `.rddf/reviews/ADR-design-001-e2e-flow.md`：oracle 4 轮（末轮 `APPROVE`）；critic 3 轮（末轮 `APPROVE_WITH_CONDITIONS` / `mergeable: yes`）；「审查阶段收口：无未闭合 BLOCKER」；2 条 `scope_exceeded` 建议记 backlog。**本转正批次**：oracle → critic 结论见下（或本报告末段） | 满足（起草审稿）；本批见下 |
| 5 | 真实模型垂直切片完成（阻塞转 `Accepted` 的硬前置） | 归档 change `openspec/changes/archive/2026-12-20-design-e2e-vertical-slice/`；`examples/design-e2e/evidence/vertical-slice-20261220/`：3 例（`notes-offline` / `budget-multi-option` / `conflicting-constraints`）均 `outcome=converged`、`environment.provider=commandcode`、`model=deepseek/deepseek-v4.1-flash`、`backend=llm-api`；`git ls-files` 该目录 54 个已入库文件 | 满足 |

## Verification AC 覆盖与未覆盖子句（提示，不构成转正判据）

> 逐 AC 完整映射见各归档 change 验收报告；此处只点名**未覆盖 / 无载体**项，防被读成已验收。Verification 复选框保持 `[ ]`（`Accepted` = 决策生效，非 Verification 全通过）。

- AC1–AC7、AC9：分别由 `design-e2e-runtime` / `design-gate-machine` / `design-s7-release-gate` / `design-e2e-vertical-slice` 等归档 change 部分覆盖（详见各 change 验收报告；如 `design-e2e-vertical-slice` 的 AC-1 覆盖垂直切片、AC-3 覆盖端到端产物）。
- **AC8 语义哨兵**、**AC10 六类对抗**：对应 change 明确 **Out of Scope**（`openspec/changes/archive/2026-12-21-design-s7-release-gate/proposal.md` 的 Out of Scope：「六类对抗、语义哨兵、`check_e2e` 的其余检查项（只做发布链接线）」）⇒ **无完整验收载体**，不得视为已验。

## oracle 第 1 轮（`REJECT`）· 逐条处置（本 ADR 部分）

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **BLOCKER-2** | 001 第 3 条 `[x]` 口径注不成立：条件 4 清单、条件 5 `basis` 已超出「仅图字段 + 边」字面；且注中「GATE 内渲染展示面（均非投影产物）」与 `stage-validation` §3.5「展示面走投影路径」冲突。二选一：(a) 按偏离登记（D8/D9/D26）与后续 Accepted ADR 的演进口径判满足并改注，删「展示面非投影产物」；(b) 保留 `[ ]` 另案改判据字面 | **已修（选 a）**：注改为「**非原字面满足**，按演进口径判定：判定对象为图字段/边 + 台账事件；**期望集独立源自图/台账、不由投影自证**；条件 4 判定方=图遍历期望集、被判定方=GATE 内渲染展示面（走投影路径），两者走不同路径」；删「展示面非投影产物」。第 4 条补「**起草审稿**」限定，「本转正批次」以本报告 critic 结论为准 | `ADR-design-001` 签批判据注 |
| **BLOCKER-3** | 报告指针悬空：`ADR-design-001-009-acceptance-review.md` 不存在且未经 critic；`design-e2e-vertical-slice-verify.md` 未入库 | **已修**：改为本报告（与本 ADR 改动同一提交落盘）并经 critic；删除对未入库 verify 文件的引用，改引已归档 change 目录 + `examples/design-e2e/evidence/vertical-slice-20261220/`（54 个已入库文件 + run.json 的 provider/model/outcome 字段） | `ADR-design-001` Status / 审稿报告 / 已知限制；本报告 |
| SHOULD_FIX | 001 #2 仅证「失败回退到」列，未逐项证四元组（如 S6 `realizes`→S5 未写重确认）；应补引 `patch-protocol.md:115` 说明复算与确认规则 | **已修**：签批判据 #2 注补引协议 §4 的 `expected_hash` / `Invalidated(c)` 重确认规则；S6 残留登记于本报告（不改 `stage-validation.md` 正文） | `ADR-design-001` 签批判据注；本报告证据表 #2 |
| SHOULD_FIX | 元数据对齐 003/007/008：AC 映射去「立项后」未来时并写实质映射；增 `验收证据` 行；`关联 change`「6 个」实列 7 个且漏 `design-s7-release-gate`；001:35「009 Draft」、:38「010 仍是硬前置」做最小状态同步 | **已修**：AC 映射改实质映射 + 指向本报告；新增验收证据行；关联 change 去计数并补 `design-s7-release-gate` + 同族项；ADR-009 行改「已 `Accepted` 2026-12-25」；010 行改「曾是硬前置（已 `Accepted` 并落地）」 | `ADR-design-001` 元数据 / 背景段 |
| SHOULD_FIX | 时点注/删除线形式合规；但 001:166/193「见 `.rddf/reviews/`」过泛——AC8 语义哨兵、AC10 六类对抗被相关 change 排除，应点名未覆盖 AC | **已修**：时点注改为指向本报告并点名 AC8 / AC10 无完整验收载体；已知限制第 2 条改指本报告 | `ADR-design-001` 各 AC 可验收性表注 / 已知限制 |

## 已排除的替代方案

- 以 `bad=0` 脚本 + change pass 率直接全勾 Verification 复选框：混淆形式证据与逐 AC 验收（不作为转正方式；转正不改复选框）。
- 保留第 3 条 `[ ]` 并修改判据字面：越出本次范围（判据字面修改须另案），故取演进口径 + 明写「非原字面满足」。
- 引未入库的 `design-e2e-vertical-slice-verify.md` 作证据：不满足可审计入库要求 ⇒ 改引已归档 change + 已入库 evidence 目录。

## critic 第 1 轮（arch 档 · `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: true` / BLOCKER 零）

**判定行原文**：「`profile: arch（ADR-design-001 / ADR-design-009 转正批次，两篇分别裁决）` … `# 审查结论：APPROVE_WITH_CONDITIONS` / `mergeable: yes（无 BLOCKER；条件见第 2 节）` / `scope_exceeded: true`」

**分别结论（ADR-001）原文**：「**ADR-design-001：APPROVE**。5 条签批判据逐项对账成立：#5 硬前置证据我已实核（3 例目录在库、`run.json` 含 `outcome=converged` / `provider=commandcode` / `model=deepseek/deepseek-v4.1-flash`，54 文件已入库）；#3「非原字面满足」演进口径与 `design-e2e-stage-validation.md` §3.5（:64「判定方=当前图遍历、被判定方=走投影路径、两者必须走不同路径」）一致，且显式标注不冒充字面满足——诚实、可审计；#2 的 S6 残留如实登记。时点注/删除线均保留原文并注明「不构成转正判据」，不会被读成未刷新已验收。未越界改决策正文/偏离表/Verification 复选框。」

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| SHOULD_FIX（提交前条件） | 工作区还有 4 个声明范围外文件（`.rddf/roadmap.md`、`.rddf/improvement-approved.md`、`.rddf/improvement-suggestions.md`、`.rddf/improvements/landing-order-f5ede24-exemption.md`）；本批提交只含 4 个声明文件，4 个 `.rddf` 文件拆独立提交 | **已执行**：本批提交只暂存并提交 4 个声明文件；4 个 `.rddf` 文件为会话前既存未提交工作，未触碰、未提交；其中 `.rddf/roadmap.md` 的 Objectives `_(none)_` 与 `objective-doc-governance-path.md` 的 `status: active` 矛盾登记为遗留、交 planner 处置 | 提交边界；本报告 |
| NITS | 报告「critic 第 1 轮」待回填：请原样引用判定行，勿摘要化 | **已回填**：判定行与分别结论按原文引用（见上） | 本报告 |

**无 BLOCKER** ⇒ 不触发复审；`scope_exceeded: true` 项不进入返工队列。
