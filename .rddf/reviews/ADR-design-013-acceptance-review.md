# ADR-design-013 · 转正批次（Status `Proposed` → `Accepted`）· 审稿报告

> **对象**：`docs/adr/ADR-design-013-read-isolation.md` 的**元数据行**（Status / Date / 审稿报告 / 验收证据 / AC 映射）+ **带日期时点注**（§5 同批同步表后、后果/代价 增补「负面」行末、Verification 标题下）。
> **批次性质**：**转正批次（不重审已闭合的起草决策）**。对照先例：`.rddf/reviews/ADR-design-003-acceptance-review.md`（`b19827a`）、`.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`（`cbf72d4`）、`.rddf/reviews/ADR-design-001-acceptance-review.md` / `ADR-design-009-acceptance-review.md`（`02714a0`）。
> **审稿链**：oracle 第 1 轮（`REJECT`，2 BLOCKER + 3 SHOULD_FIX + 3 NITS）→ 逐条修 → oracle 复审（只验闭合，`APPROVE`，无新 BLOCKER）→ critic 第 1 轮（arch + archive 双档：`APPROVE_WITH_CONDITIONS` / `APPROVE`，`mergeable: yes`，`scope_exceeded: false`，BLOCKER 零，1 NITS 登记不阻断）。
> **落盘状态**：工作树（待与 `docs/adr/ADR-design-013-read-isolation.md` 改动**同一提交**落盘）。

## 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | 用户在「下一步建议」中选定**第 2 项 = 为 ADR-013 转正做双审**。`ADR-design-013` 起草双审与 2026-12-27 增补审稿均零 BLOCKER 闭合，两个关联 change（`design-e2e-read-isolation` 8/8；`design-e2e-p7b-canary-wiring` 10/10）已实施并归档，§5 同批同步已落盘，但 `Status` 仍 `Proposed`。本批执行 `Status → Accepted` + 元数据行回填 + 陈旧时点表述的带日期时点注。 |
| 是否问用户 | **否** —— 意图来源 = 用户明确选定第 2 项；无二义性。 |
| metis 是否先行 | **否** —— 意图已定；可枚举边界（审稿轮数转述 / AC 映射精度 / 门槛 12 的 live 口径 / 时点注落点）交 oracle 对抗式裁定。 |
| oracle 判定行原文 | 第 1 轮：`判定: REJECT`（「`Accepted` 转正方向与资格**不阻塞**；本次 REJECT 仅针对下列 2 项元数据/时点注的事实与映射准确性 BLOCKER」）；复审：`判定: APPROVE`（「第 1 轮 `REJECT` 针对的是元数据映射、§5 同步注事实及转正报告证据矩阵，不否定 `Accepted` 转正资格；本轮仅核对上述 finding 的落盘闭合情况。」；「未引入新 BLOCKER」） |
| critic 判定行原文 | 第 1 轮（arch + archive 双档）：arch 档 `APPROVE_WITH_CONDITIONS` / archive 档 `APPROVE`，`mergeable: yes`，`scope_exceeded: false`，BLOCKER 零（1 NITS：Status 行元数据膨胀，沿 ADR-003 先例登记不阻断）。转正成立：ADR-013 自定前置（双审闭合 + §5 同批同步）逐项核实闭合且未虚标 oracle 结论；`Accepted` 边界无超额宣称（复选框 9/9 未勾、AC-R3 加严差与 AC-R9 ⑨ stub 非 live 口径如实登记、ADR-002 仍 `Proposed` 零改动）；时点注未改写任何原文；引用的提交（`88a1f27`/`7f89f49`/`5fc511b`）与归档 change 判据文本逐一抽核无虚构。 |
| 范围边界（硬） | **不改**决策正文 / 选项对比表 / 后果章原文 / Verification 判据文本与复选框（AC-R1–AC-R9 保持 `[ ]`）；**不改** `ADR-design-002` 的 `Status`（仍 `Proposed`，转正判定权归 ADR-002）；不新建 openspec change；不重开 P-7a/P-7b/P-8 判据形态与 D29/D32 裁决粒度（用户 2026-12-15 裁决不变）。**采用 oracle 读法**：允许在后果章原句之后**追加带日期时点注**（不改写、不删除原文），与 ADR-003 时点注先例一致。 |

## 转正资格核对（ADR-013 自定前置 = oracle + critic 双审闭合 + §5 同批同步闭合）

| 要件 | 证据 | 判定 |
|---|---|---|
| 起草审稿闭合 | `.rddf/reviews/ADR-design-013-read-isolation.md`：oracle 第 1 轮 / 复审轮 1 均 `REJECT`；复审轮 2 因预算（oracle 1 + 复审 1 + critic 1）用尽未开；critic 第 1 轮 `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / 零 BLOCKER（3 SHOULD_FIX + 2 NITS 全闭合）；critic 独立复核 oracle 复审轮 1 未闭合项已闭合（`§七` 冲突缺席检查 10/10、文档守卫 63 passed） | 成立（未把 oracle 写成 APPROVE） |
| 增补审稿闭合（2026-12-27 增补口径） | `.rddf/reviews/ADR-design-013-canary-source.md`：oracle 1 轮 `REJECT` → 逐条修订（10 条 finding 全部处置）；critic 1 轮 `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / 零 BLOCKER（S1–S3 落文档、N1–N2 落文档、N3 移交实现并在 change `AC-R9-2` 的 schema id 正则一致性测试落地）；用户 2026-12-27 确认方案 C 双轨 | 成立 |
| §5 同批同步闭合 | 两批 5 行 / 3 个目标文件均在盘：起草批随 `88a1f27` 落盘（ADR-001 偏离表 D32、ADR-002 §4 表 P-7a/P-7b/P-8 行 + §4.2 + AC-B7 + §已知限制、patch 协议 §4/§5/§6）并经 change `design-e2e-read-isolation` 的 AC-R7 复核；增补批（第 4–5 行）随 `7f89f49` 同批落盘并经增补审稿核对；ADR-002 已知限制的后续实施态已于转正前回填（`5fc511b`）；ADR-002 Status 仍 `Proposed` | 成立 |
| 关联 change 归档 + AC 事实 | `openspec/changes/archive/2026-12-26-design-e2e-read-isolation/`（impl `222d64f` / verify `187315f` / archive `cd6a6ee`；change 级 8/8）；`openspec/changes/archive/2026-12-27-design-e2e-p7b-canary-wiring/`（impl `355febe` / verify `cf8c11b` / archive `26bc034`；change 级 10/10）；两份归档包与 verify 报告均在库 | 成立（逐 AC 边界见下节） |
| 特别裁定：AC-R9-9 用本地 stub HTTP 而非真实模型 live | **不构成转正 BLOCKER**（oracle 裁定四理由）：① ADR-013 自定 Accepted 前置不含 live 模型；② Verification 勾选口径明写「转正不依赖勾选率」；③ 「真实模型垂直切片」是 ADR-001 自身签批判据而非全局转正门槛（先例 `ADR-design-004-005-007-acceptance-review.md` 已裁定；ADR-004 零实施亦可 `Accepted`）；④ 本批硬边界禁止改 §2 资格规则③ / AC-R9 ⑨ 判据原文。⇒ 放行的是「决策生效」，**不等于** AC-R9 ⑨ 在 real-live 读法下已满足；不带 stub/夹具限定的「真实 S1 正常产出零误报已实测」属超宣称（已在「验收证据」行与 AC 映射行如实登记「真实模型 live 调用未执行 ⇒ 门槛 12 仍为起步值」） | 放行（如实登记缺口） |

## oracle 第 1 轮（REJECT）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **BLOCKER-1** | 拟改 5（§5 表后时点注）计数误引：§5 表是 **2 批**（起草批 3 行 + 增补批 2 行 = 5 行 / 3 个目标文件），不是「三轮回」；且 change `AC-R9-4` 只核 `hidden_markers` 语义不变（代码回归），不是第 4–5 行增补批文档同步的复核证据 | **已按 oracle 给定文本整体替换**：写明「两批同批同步（2026-12-23 起草批 3 行 + 2026-12-27 增补批 2 行，共 5 行 / 3 个目标文件）」，起草批引 `88a1f27` + AC-R7 复核，增补批引 `7f89f49` + 增补审稿核对，明注「`AC-R9-4` 仅核 `hidden_markers` 语义不变，不作文档同步复核证据」；补 AC-R7 文本「ADR-002 §6 失败分流」落点笔误说明（真源在 patch 协议 §6，判据原文不改） | `ADR-design-013` §5 表后 blockquote |
| **BLOCKER-2** | 元数据 `AC 映射` 行「AC-R1–AC-R8 1:1 对应（已逐条取证）」/「AC-R9-1…AC-R9-10 逐条对应」与现行判据文本实质出入：① AC-R3 在归档 change（`cd6a6ee`，2026-12-26）后的 `7f89f49`（2026-12-27）增补了「夹具层植入哨兵**经派生** / 内核自检不得单独充当夹具层负例」限定，该限定不在归档 change AC-R3 判据内且无持久测试单独覆盖；② AC-R9 为 ①–⑨ 共 9 子句，change AC-R9-10 是 `evidence.json` 哈希新鲜度（非 ①–⑨ 之一）；AC-R9 ⑨ 正例非 live | **已按 oracle 给定文本整体替换**：改为「AC-R1–AC-R8 基本对应（change 级 8/8 pass）」+ AC-R3 加严差与未单独覆盖说明（复选框保持 `[ ]`）+ 「AC-R9 ①–⑨ ↔ AC-R9-1…AC-R9-9，AC-R9-10 ↔ §2 哈希新鲜度」+ AC-R9 ⑨ 取证口径 = schema 合法非空 S1 patch 夹具经本地 stub HTTP（真实 `llm-api` / `runner.run()` / CLI 通路）、非真实模型 live | `ADR-design-013` 元数据 `AC 映射` 行 |
| **SHOULD_FIX-1**（提交前必办） | 转正报告与 ADR 同一提交落盘；报告须含「逐 AC 支撑证据与未覆盖边界」矩阵（7 项），否则 Status/审稿报告/Verification 注对报告的引用成空头指针 | **已落**：本报告随 ADR 改动同一提交；下节「Verification AC ↔ change AC 实质映射与证据边界」逐条写入 7 项清单（并明写复选框保持 `[ ]`） | 本报告（下节）+ 同一提交 |
| **SHOULD_FIX-2** | 拟改 4 的「去掉接线必反绿」措辞自相矛盾（实际断言是 `rc == 0`、零 `isolation_canary` 行） | **已改为**「去掉接线（canary_tokens 置空）⇒ 同泄漏用例回假绿（rc=0、零 isolation_canary 行，证明判红非恒真）」；其余（`187315f`/`cf8c11b`、8/8 与 10/10 为 change 级、stub 口径、`[ ]` 保留、门槛 12 起步值）保留 | `ADR-design-013` 元数据 `验收证据` 行 |
| **SHOULD_FIX-3** | planner 写集陈旧状态（`.rddf/roadmap.md` 两行仍写 `ADR-design-013（Proposed）`；BL-20 行仍写 `Status=Proposed`、审稿「oracle×2 + critic×1」漏增补审稿、中段「实现未落地」未划除；`.rddf/improvements/design-e2e-flow.md` 仍写 BL-20 未立项） | **已登记移交**（本批不改 planner 写集，沿用 ADR-003 / 004-005-007 先例移交制）：见下节「遗留（移交 planner）」 | 本报告 + 移交 planner |
| **NIT-1** | 拟改 6/7 在分号链中段插入带句号注会破坏 ③ 语义 | **已采纳**：把 ②、④ 两条时点注**合并为一条**置于 `- **负面**` 整行句末（①–④ 原句一字未动） | `ADR-design-013` 后果/代价 增补「负面」行末 |
| **NIT-2** | 拟改 8 顺带消歧 `:162`「载体未落地」 | **已采纳**：Verification 转正注末补「上引『勾选口径』括号内『载体未落地』为起草时点表述（内核与 B 侧接线载体已落地，但未覆盖子句与复选框勾选口径不变）」 | `ADR-design-013` Verification 标题下 blockquote |
| **NIT-3** | Status 行精度 | **已采纳**：补「（复审轮 1 未闭合项经 critic 独立复核闭合）」，与起草报告对齐 | `ADR-design-013` Status 行 |
| 读法分歧（后果章加注） | 范围边界写「不改后果章」又拟在负面行加时点注 | **采用 oracle 读法**：只**追加带日期时点注**、不改写/不删除原文（原句逐字保留） | 本报告「范围边界（硬）」行 + 负面行末 |

## oracle 复审（只验闭合）

**判定行原文**：`判定: APPROVE`

**逐项闭合结论（原文摘录）**：

- **BLOCKER-1：闭合。** `docs/adr/ADR-design-013-read-isolation.md:114` 已写明两批同步（起草批 3 行 + 增补批 2 行 = 5 行 / 3 个目标文件）、`88a1f27` + AC-R7 复核、`7f89f49` + 增补审稿核对，并明确 `AC-R9-4` 仅核 `hidden_markers` 语义不变、不作同步复核证据；亦含 `5fc511b` 已知限制回填、「architect」为归属列及 AC-R7「§6 失败分流」按 patch 协议 §6 解释的说明。经 `git show` 核对，`88a1f27`、`7f89f49`、`5fc511b` 的改动内容与所述一致；归档 change `AC-R9-4` 与 AC-R7 报告落点亦相符。
- **BLOCKER-2：闭合。** ADR `:12` 已改为 AC-R1–AC-R8「基本对应」（change 级 8/8），如实登记 AC-R3 在 `cd6a6ee` 归档后由 `7f89f49` 加严且未由持久测试单独覆盖；已核对 `7f89f49` diff，加严句确为该提交新增，归档 change `proposal.md:35` 无此句。AC-R9 ①–⑨ ↔ `AC-R9-1…AC-R9-9`、`AC-R9-10` ↔ §2 哈希新鲜度及 AC-R9 ⑨ 本地 stub HTTP 夹具口径（非真实模型 live）均已写明，与归档 `proposal.md:67-76`、verify 报告 `:54-55` 一致。
- **SHOULD_FIX-1（矩阵是否兑现）：兑现 / 闭合。** 本报告「Verification AC ↔ change AC 实质映射与证据边界」矩阵已建立，指定的 7 个映射项全部覆盖（其中 AC-R9 组按 ①–⑧ / ⑨ / `AC-R9-10` 拆为 3 个子行，共 9 个表格数据行），逐项列出支撑证据与未覆盖边界，并明写复选框保持 `[ ]`。报告已在工作树落盘，明记与 ADR 改动同一提交落盘。
- **SHOULD_FIX-2：闭合。** ADR `:13`「验收证据」行已改为「去掉接线（canary_tokens 置空）⇒ 同泄漏用例回假绿（rc=0、零 isolation_canary 行，证明判红非恒真）」；与 `compiler/tests/test_prompt_retry_canary.py:338-358` 的 `rc == 0`、零 `isolation_canary` 行断言一致。
- **SHOULD_FIX-3：闭合。** 报告「遗留（移交 planner / 后续，本批不改）」段已登记 `.rddf/roadmap.md:32`、`:33`、BL-20（`:152`）及 `.rddf/improvements/design-e2e-flow.md:20` 的陈旧表述；三处原文均已抽核吻合。上述文件均未修改。
- **NIT-1：闭合。** ADR `:160` 将 ②、④ 时点注合并为一条追加在增补「负面」整行句末；diff 确认 ①–④ 原句逐字未动。
- **NIT-2：闭合。** ADR `:167` 已补「载体未落地」为起草时点表述的消歧句，并保留未覆盖子句与勾选口径不变说明。
- **NIT-3：闭合。** ADR `:7` Status 行已含「复审轮 1 未闭合项经 critic 独立复核闭合」（内层以 `〔〕` 嵌套避免双圆括号），与起草审稿报告 `:124` 的 critic 独立复核记录一致。
- **复选框与判据零改动及其余基线：闭合。** diff 未触碰 Verification 任何判据行，AC-R1–AC-R9 仍为 `- [ ]`（ADR `:169-177`）；`Status` 为 `Accepted`（`:7`）、`Date` 已追加转正批次（`:8`）、审稿报告行齐列三份报告且文件均存在（`:14`）、`验收证据` 行在位（`:13`）。`git status --short` 仅 ADR-013（`M`）与新报告（`??`）；ADR-002 零工作树改动且 `Status` 仍 `Proposed`。75 passed 为调用方已跑结果且与本报告验证段一致（复审只读核对，未重跑 pytest）。
- **是否引入新 BLOCKER：未引入新 BLOCKER。** 报告 `:15`、`:16`、`:45` 的「待回填」分别对应本轮 oracle 复审及后续 critic，属既定审稿流程占位，不是当前闭合缺陷。

## critic 第 1 轮（arch + archive 档，per-change 预算 2 轮 · 轮 1）

**判定行原文**：

> critic 第 1 轮（arch + archive 双档）判定：arch 档 `APPROVE_WITH_CONDITIONS` / archive 档 `APPROVE`，`mergeable: yes`，`scope_exceeded: false`，BLOCKER 零（1 NITS：Status 行元数据膨胀，沿 ADR-003 先例登记不阻断）。转正成立：ADR-013 自定前置（双审闭合 + §5 同批同步）逐项核实闭合且未虚标 oracle 结论；`Accepted` 边界无超额宣称（复选框 9/9 未勾、AC-R3 加严差与 AC-R9 ⑨ stub 非 live 口径如实登记、ADR-002 仍 `Proposed` 零改动）；时点注未改写任何原文；引用的提交（`88a1f27`/`7f89f49`/`5fc511b`）与归档 change 判据文本逐一抽核无虚构。

**BLOCKER**：零（arch 四类 + archive 两类判据逐项核对均不命中：冲突已签批 ADR / 决策缺据 / 自相矛盾 / 伪决策 均不命中）。

**SHOULD_FIX**：零。重点核查通过：
- AC-R3 加严差：现行 AC-R3 确含 `7f89f49` 增补的夹具层派生限定；归档 change proposal 中无此句（grep 证实）⇒「change 级 8/8 不覆盖现行子句、复选框保持 `[ ]`」登记准确；
- AC-R9 子句映射：①–⑨ ↔ AC-R9-1…9、AC-R9-10 ↔ §2 哈希新鲜度（归档 propose 证实）；AC-R9-4 仅核 `hidden_markers` 语义不变。

**NITS（登记不阻断，本批不处置）**：
1. `ADR-design-013:7` Status 单行承载完整审稿轮数史 + 归档哈希 + 双指针（约 450 字符），属「元数据头膨胀」形态 —— 与 `ADR-design-003` 转正批 critic 轮登记的同一 NIT 同源（该轮记录：「后续转正可收敛为一句话 + 指针」）；本库先例一致容忍，仅登记；后续转正批次可考虑收敛。
2. `:16` critic 判定行占位〔待回填〕—— 本回合已回填。

**验证建议（已照办）**：同一提交只含 `docs/adr/ADR-design-013-read-isolation.md`（M）+ `.rddf/reviews/ADR-design-013-acceptance-review.md`（??）；提交前复跑守卫（75 passed）；planner 移交项（roadmap 32/33 行、BL-20 行、improvements/design-e2e-flow.md:20）不顺手改。

**预算**：本 change critic 已用 1 轮（上限 2 轮）；零 BLOCKER ⇒ 不进复审，直接收口。

## Verification AC ↔ change AC 实质映射与证据边界

> **结论边界**：`.rddf/reviews/design-e2e-read-isolation-verify.md`（change 级 8/8 pass）与 `.rddf/reviews/design-e2e-p7b-canary-wiring-verify.md`（change 级 10/10 pass）是 **change 级 AC** 的验收结论，**不等于**本文 Verification AC-R1–AC-R9 已全部勾选；本文复选框**保持 `[ ]`**（`Accepted` = 决策生效）。（2026-12-28 同步注：本句为 2026-12-27 转正时点口径；现行 AC-R3 已 `[x]`，其余 8 项保持 `[ ]`，见 `.rddf/reviews/ADR-design-013-verification-sync.md`。）

| ADR-013 AC | 映射 / 支撑证据 | 未覆盖子句 / 缺口（登记，不勾选） |
|---|---|---|
| **AC-R1**（P-7a 判据） | `compiler/tests/test_kernel_probe.py::P7aProbeTest` **6 passed**（无工具授予 ⇒ pass；授予 read ⇒ fail 含 `read-file`；授予 bash/间接通道 ⇒ fail 含 `execute-command`；授予面不可观测 ⇒ `undecidable`；进 `fatal_failures`；检测器自检可判红） | 实施偏差 #1：判据由「仅看请求体/轨迹」扩为要求 `granted_tools()` **授予面正面证据**（`design-e2e-read-isolation/design.md` §4 偏差 1）；宿主 A（`host-session`）授予面不可观测 ⇒ P-7a 恒 `undecidable`（同 §4 偏差 2） |
| **AC-R2 / AC-R6 / AC-R8** | `ReadSideEffectTest` **5 passed**（效果枚举封闭 / 间接通道必含 `read-file` / write-only 不算读侧 / 未登记工具 fail-closed / allowlist 不是工具能力清单）；`ReadSideSurfaceTest` **4 passed**（CLI 选项 9 参数冻结 / 12 事件名冻结 / `isolation_canary` payload 字段冻结 `{role, canary_id, leaked}` / CLI 含残余风险且不含「已隔离」）；`P7bCanaryTest` 3 passed / 4 subtests | 按本批统一口径仍保持 `[ ]`（AC-R6 表述禁令与 AC-R8 零新增面有持久断言，但不改勾选口径） |
| **AC-R3**（P-7b 四观察面断言） | 内核层 L4 断言：`P7bCanaryTest` 的「正常隔离负例」+「检测器四注入判红自检」+ 空集合不落行；change verify 的 AC-R3 证据 = `test_kernel_runner.py::P7bCanaryTest`（直接传 tokens）+ 一次性 `/tmp/opencode/kernel_e2e_p7b_check.py`（**非持久载体**） | ① **现行 AC-R3 加严差**：`7f89f49`（2026-12-27）为 AC-R3 增补「夹具层植入哨兵**经派生** / `test_kernel_runner.py` 内核自检**不得单独充当**夹具层负例」⇒ 不在归档 change AC-R3（立项版）判据内，change 级 8/8 不能覆盖该现行子句；② **持久负例缺口**：全仓持久测试**没有**「临时夹具图植入 `CANARY_*` 哨兵 → `derive_canary_tokens` 派生 → 四处 `leaked=false`」用例（`design-e2e-p7b-canary-wiring` 的 AC-R9-5 只断言权威图**无**注入哨兵；正例用 `CASE_GRAPH` 自然派生 token，见 `test_prompt_retry_canary.py`）⇒ 保持 `[ ]`，如需勾选另立 test-only 小批次；⚠️ **2026-12-28 同步注**：上列 ②（持久夹具层派生负例）已闭合 —— `FixtureLayerCanaryNegativeTests`（test `4889cfb` / verify `c8f3820`，`.rddf/reviews/design-e2e-acr3-fixture-negative-verify.md`），叠加既有 L4 / 判红自检持久断言 ⇒ AC-R3 已勾选。上列 ① 的「现行判据严于归档 change 判据」映射差**仍存在**（归档文本冻结不改），但按本文勾选口径不再阻碍勾选。本行其余文字为 2026-12-27 转正时点记录，最新勾选状态见 `.rddf/reviews/ADR-design-013-verification-sync.md`。 |
| **AC-R4**（P-8 读侧负控） | `probe.py::_probe_p8` + `backends/isolation_probe.py` 读侧段已落地；`P8ProbeTest` **7 passed**（EACCES ⇒ pass；读成功 ⇒ fail；ENOENT ⇒ `undecidable`；EROFS 不接受；正控真读失败 ⇒ `undecidable`；读锚点物化并清理） | `P8ProbeTest` 全部经 `ReadSideBackend.spawn_isolation_probe` 替身**直接返回注入的 `read_errno`**，**未真实 spawn 隔离 uid 子进程执行 `os.open`**，更未做视图隔离（只读挂载 / bind mount / mount namespace）实测 ⇒ §已知限制「P-8 的载体形态与成本未实测」字面仍成立；保持 `[ ]` |
| **AC-R5**（准入真源一致） | `FATAL_PROBES = (P-1,P-2,P-5,P-7a)`、`NON_FATAL_PROBES = (P-3,P-4,P-6,P-8)`；`P7aAdmissionTest` 2 passed（默认 A + P-7a undecidable ⇒ `probe-fallback` / 显式 A ⇒ 启动失败不落 `run_started`）；`P8ProbeTest::test_p8_is_not_fatal_and_p2_pass_p8_fail_is_legal` | 「声称异构时 + P-3」在仓库内**无对应机制** ⇒ P-3 仍非致命（`design-e2e-read-isolation/design.md` §4 偏差 5；与「未声称异构 ⇒ 不入致命集合」一致）；保持 `[ ]` |
| **AC-R7**（同批同步） | 起草批（`88a1f27`）与增补批（`7f89f49`）文档同步均在盘（本批复读；见 §5 表后转正注）；`design-e2e-read-isolation-verify.md` 有 AC-R7 文档核对记录 | 登记 AC-R7 判据文本中「ADR-002 … §6 失败分流」的**落点笔误**（L1–L5 失败分流表真源在 `design-e2e-patch-protocol.md` §6，不在 ADR-002；判据原文不改）；按统一口径保持 `[ ]` |
| **AC-R9 ①–⑧** | ①–⑧ ↔ change **AC-R9-1…AC-R9-8** 有持久断言（`test_canary_tokens.py` 13 项 + `test_prompt_retry_canary.py` 15 项；verify `cf8c11b`） | — |
| **AC-R9 ⑨**（端到端证据） | 零误报正例 = 本地 stub HTTP（`llm-api`）返回 `S1_NEED` schema 合法非空 patch（`test_s1_patch_fixture_is_schema_valid_and_nonempty`；`test_positive_s1_response_has_zero_false_positive`）；泄漏 mutation（L4 / rc=1 / 不续轮）与去接线回假绿判别力测试均在库 | **真实模型 live 实测未执行** ⇒ 门槛 12 仍为**起步值**（实测误报 ⇒ 只许上调 `_CANARY_MIN_LEN`，不得放宽断言）；**检测力边界**：B 侧仅三处置、`tool_trace` 恒空、扫描不覆盖字典键名、只命中全串连续子串（摘录 / 截断 / 跨字段拆分 / 空白或大小写变形不保证命中） |
| **AC-R9-10**（哈希新鲜度） | change AC-R9-10 ↔ ADR §2「同批同步」条（`prompt_retry/evidence.json` 的 `source_sha256` 按既有生成器重算）；verify 复算 `evidence_state=fresh`、`retry_status=enabled`，`source_sha256` 26 项 | 属 §2 同批同步条，非 AC-R9 ①–⑨ 之一（不计入 9 子句映射） |

## 遗留（移交 planner / 后续，本批不改）

- **planner 同步（architect 写集外，按先例移交）**：
  - `.rddf/roadmap.md` 第 32、33 行仍写 `ADR-design-013（Proposed）` ⇒ 需改 `Accepted`；
  - `.rddf/roadmap.md` BL-20 行（`:152`）仍写 `Status=Proposed`、审稿「oracle×2 + critic×1，零 BLOCKER」（漏 2026-12-27 增补审稿：累计 oracle 3 轮记录 / critic 2 轮），且中段「⚠️ 剩余：实现未落地（`backlog: design-e2e-read-isolation`，未立项；`FATAL_PROBES` 仍 P-1/P-2/P-5）」与状态列「剩余 = 实现立项 + 取证」未划除（行尾已有后续闭合追加）⇒ 需同步划除/改口径；
  - `.rddf/improvements/design-e2e-flow.md` 仍写「`BL-20` 剩余（`ADR-design-013` 读侧隔离未立项）」⇒ 需同步。
- **ADR-002 Status**：仍 `Proposed`（其转正判定权归 ADR-002 自身；受 BL-19 硬前置约束）——本批不动。
- **ADR-013 Verification 未勾项**（若未来要勾选，另立 test-only 小批次）：AC-R3 夹具层派生负例缺失（2026-12-28 注：已闭合，test `4889cfb` / verify `c8f3820`，AC-R3 已 `[x]`）；AC-R4 真实隔离 spawn / 视图隔离未实测；AC-R9 ⑨ 真实模型 live 实测未执行（门槛 12 起步值）。
- **检测力边界残余风险不变**：「读到未复述 / 非逐字改写」不覆盖；P-8 非致命 ⇒ run 级残余风险仍在；「P-7a / P-7b / P-8 全 pass ≠ 读侧已隔离」表述禁令继续有效。

## 验证（本批）

| 项 | 结果 |
|---|---|
| 文档/元数据守卫 | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_adr_metadata.py compiler/tests/test_predicate_source.py compiler/tests/test_single_impl.py compiler/tests/test_data_ownership.py -q` → **75 passed** |
| 改动范围 | 仅 `docs/adr/ADR-design-013-read-isolation.md`（元数据行 + 带日期时点注）与本报告；决策正文 / 选项对比表 / 后果章原文 / Verification 判据文本与复选框**零改动**（AC-R1–AC-R9 仍为 `- [ ]`） |
| 提交形态 | ADR 改动与本报告**同一提交**；工作树其它文件未混入 |
| ADR-002 | 零改动（`Status` 仍 `Proposed`） |
| 关联证据真实性 | 归档包/提交 `222d64f`/`187315f`/`cd6a6ee`、`355febe`/`cf8c11b`/`26bc034`、`88a1f27`、`7f89f49`、`5fc511b`；verify 报告；`P7aProbeTest`/`ReadSideEffectTest`/`P8ProbeTest`/`ReadSideSurfaceTest`/`P7bCanaryTest` 计数均已复跑核对 |
