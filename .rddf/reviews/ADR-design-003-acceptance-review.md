# ADR-design-003 · 转正批次（Status→Accepted + 关联 change 回填 + 陈旧状态同步）· 审稿报告

> **对象**：`docs/adr/ADR-design-003-projector.md` 的**元数据表**（Status / 关联 change / 硬前置 / AC 映射 / 审稿报告 / 新增验收证据行）+ 起草时点陈旧状态的**时点注**（P3 行、34 项期望表、已知限制、可验收性表、Verification 时点注）。
> **批次性质**：独立的转正批次（不重审已闭合的起草决策）。参照先例 `.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`（commit `cbf72d4`）。
> **审稿链**：oracle 第 1 轮（`REJECT`，3 BLOCKER）→ 逐条修 → oracle 复审 `APPROVE`（3 项闭合、无新 BLOCKER）→ critic 第 1 轮（arch 档，`APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: false` / BLOCKER 零）。
> **落盘状态**：工作树（待与 ADR 改动同一提交）。

## 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | ADR-design-003 起草审稿已闭合（oracle 2 轮 + critic 2 轮，末轮 `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / 零 BLOCKER）；两个落地 change（`design-projection-hardening`、`design-adr010-carrier`）均已归档；但 `Status` 仍 `Draft`、元数据与多处实施期陈述已过时。本批执行「转正 + 元数据回填 + 陈旧状态同步」。范围 = 不改决策正文 / 选项对比表 / Verification 判据文本 / 复选框。 |
| 是否问用户 | **是** —— `.rddf/roadmap.md:153` 的旧方针写「003 / 008 维持不推进 Status；额度已尽」⇒ 本批由用户显式选择「ADR-003 转正批次（推荐先）」批准开批次。 |
| metis 是否先行 | **否** —— 意图已定且只有一种合理解读（沿用 004/005/007 转正先例）；未发现需枚举的隐藏意图/歧义。 |
| oracle 判定行原文 | 第 1 轮 `判定: REJECT（转正资格成立；修正上述 3 项元数据/状态同步 BLOCKER 后，无需重开决策正文）`；复审 `判定: APPROVE`（3 项 BLOCKER 全 yes、无新 BLOCKER） |
| critic 判定行原文 | `critic 第 1 轮（arch 档）判定：APPROVE，mergeable: yes，scope_exceeded: false，BLOCKER 零 —— 转正成立：起草审稿已闭合（起草报告末轮 APPROVE_WITH_CONDITIONS / mergeable yes 已核）、关联 change 已归档、提交与 AC-A4/AC-A10 证据逐项核实无虚构；Accepted=决策生效声明无超额宣称；时点注未越界改动决策文本。` |

## oracle 第 1 轮（REJECT）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **BLOCKER-1** | AC 映射存在确定漏项和自相矛盾：ADR AC7 要求「失败零 artifact 改写 + schema 与五份图不变」⇒ 分别对应 change **AC-A3** 与 **AC-A8**；拟稿只映射 `AC7→AC-A1+AC-A2` 同时又写「AC-A8 不映射本文 Verification」 | **已修**：`AC7→AC-A1+AC-A2+AC-A3+AC-A8`；尾注改为「AC-A9 / AC-A10 属实现级能力或落点守卫，不强行映射」 | `ADR-design-003` 元数据 AC 映射行 |
| **BLOCKER-2** | 验收证据行误述 AC-A10（标的是 `[x]` 而非 `[~]`，只是末尾注明 E2E 差分半句未执行）；AC7′ 的提交证据漏了测试侧翻转 `3354e9d`（`c4fe6d2` 是夹具载体、`09f3f40` 是交付包刷新） | **已修**：证据行改为「AC-A4 为 `[~]`，AC-A10 虽标 `[x]` 但其 E2E 运行前后差分半句明确未执行，二者均不得视为完整通过」；关联 change 行补齐 `c4fe6d2` / `3354e9d` / `09f3f40` | `ADR-design-003` 元数据 验收证据行 / 关联 change 行 |
| **BLOCKER-3** | 陈旧状态同步漏了 Verification 章两个现在时标签（`AC7（当前可验收）`、`AC7′（被 ADR-010 阻塞）`） | **已修**：Verification 标题下加 2026-12-22 转正注（AC7 的「当前」指 change A 实施期；AC7′ 的「被 ADR-010 阻塞」为起草时点标记，2026-12-14 解除并翻转；判据文本与复选框不变） | `ADR-design-003` Verification 章 |
| 建议（Status 行收紧） | 改为「**Verification 复选框（含 AC7′）均未逐条勾选；change 级验收不等于本文 Verification 全通过（Accepted = 决策生效）**」；oracle 历史写「第 2 轮 `REJECT` 的唯一 BLOCKER 经处置闭合、未开第 3 轮」 | **已采纳** | `ADR-design-003` Status 行 |
| 建议（新报告登记历史口径漂移） | 起草审稿报告预算段写 critic 1 轮 / 剩 1 轮 / 29 项 / 未执行回归，与正文第 2 轮及 32 项口径不一致；roadmap `:153` 写 critic 3 轮与可见的 2 轮不一致 | **已落**：本报告「历史口径漂移登记」段（不改历史报告；roadmap 交 planner） | 本报告 |
| 已排除的替代方案 | 以「缺独立后果章」拦转正；先补全 Verification 再 Accepted；改写判据或勾选复选框；本批改历史报告 / roadmap | **采纳其排除结论**：后果已由「迁移影响」「已知限制」承载（存量文档不追溯）；Accepted = 决策生效；不改判据 / 复选框 / 历史报告 | 本报告 |

## oracle 复审（只验闭合）

`判定: APPROVE` —— 3 项 BLOCKER 逐项 yes（AC7 已补 AC-A3/AC-A8 且删除错误尾注；AC-A4/AC-A10 描述与原文一致 + AC7′ 补齐三个提交；Verification 时点注已落且判据/复选框未改）；**是否引入新 BLOCKER：否**。

## critic 第 1 轮（arch 档）

**判定：`APPROVE` · `mergeable: yes` · `scope_exceeded: false` · BLOCKER 零 · SHOULD_FIX 零**。

逐类核查（arch 四类判据均不命中）：
- 冲突已签批 ADR：硬前置行称 ADR-010 已 Accepted、载体已落地 —— 已核 `ADR-design-010` 元数据 `Accepted`（2026-12-14）；两个落地 change 归档存在；`bdc5ccf` / `b33d653` / `c4fe6d2` / `3354e9d` / `09f3f40` 均真实存在；转正声明与 ADR-004/005/007 先例（`cbf72d4`）口径一致。
- 决策缺备选/取舍/回滚：本批零改决策正文（决策段、选项对比表、Verification 判据文本与复选框均未动）。
- 文档内自相矛盾：Status 行明写「Accepted = 决策生效；change 级验收 ≠ 本文 Verification 全通过（复选框均未勾）」，与 change 事实一致（AC-A4 `[~]`、AC-A10 `[x]` 带 E2E 差分未执行半句，与原文逐字对得上，无超额宣称）；起草期时态表述已用带日期时点注解除。
- 伪决策：未勾选框、未宣称 Verification 全通过、roadmap/improvement 漂移显式移交 planner。
- AC 映射抽查：`AC7→AC-A1+AC-A2+AC-A3+AC-A8` 与 proposal 实质对应；AC-A9/A10「不强行映射」与报告证据边界矩阵一致。

**NITS（记录，不改）**：
- Status 单行承载审稿轮数史 + 归档日期 + 双指针（元数据头膨胀模式，与本库 ADR-010 元数据先例一致；后续转正可收敛为一句话 + 指针）。
- 报告「验证」段已按 NIT 回填（见下）。
- 提交形态：本批提交只含 `docs/adr/ADR-design-003-projector.md` + `.rddf/reviews/ADR-design-003-acceptance-review.md`（工作树另有 4 个无关 untracked 历史报告 + 1 个计数器 json，勿混入）。
- 载体落地日期核对：已核 `git log --date=short` 确认 `c4fe6d2` / `3354e9d` / `09f3f40` 提交日为 **2026-12-14**，与 P3 行注所写一致（`bdc5ccf` / `b33d653` 为 2026-12-13，与「2026-12-15 归档」不矛盾）。

## ADR-003 Verification AC ↔ change AC 实质映射与证据边界

> **结论边界**：`.rddf/reviews/design-adr010-carrier-verify.md` 的 **AC-C0-7 pass 是 change 级 AC** 的验收结论，不等于本文 Verification AC1–AC9 已全部勾选；本文复选框保持未勾。

| ADR-003 AC | 映射 change AC | 支撑证据 | 未覆盖子句 / 边界 |
|---|---|---|---|
| AC1 缺/冲突 `assesses` ⇒ 失败并指名 `(DRIVER, OPTION)` | AC-A4 | `MISSING_ASSESSES` / `CONFLICTING_ASSESSES` 断言（`test_projection.py`） | AC-A4 整体为 `[~]`（因 `serves` 缺 `how` 由 schema 拦截、不是投影错误码 —— 那一条属 AC2 相关） |
| AC2 `serves` 读 `how`、无 note 兜底 | AC-A4 | `test_how_comes_from_the_how_field_not_note` 哨兵 | 「缺 `how`」在投影器不可达（graph schema 拦截，见 `test_missing_how_is_stopped_by_the_schema`） |
| AC3 推荐源缺失 ⇒ `MISSING_ARCH_RECOMMENDATION`（整次中止、零写出）；多候选源 / 推荐值非 `OPTION.id` ⇒ 失败 | AC-A2 + AC-A3 | AC-A2（唯一失败原因断言）+ AC-A3（零写出）；补充测试证据：`test_projection.py:255-277`（`test_multiple_carriers_abort` / `test_recommendation_outside_option_ids_aborts` / `test_missing_recommendation_key_aborts`，AC-A* 文字未单列） | 「多个候选源 / 非法推荐值」未在 change AC-A* 文字单列（属补充测试测试证据）；投影侧之外的 I12 判定器归 `design-gate-machine`（ADR-010） |
| AC4 时钟 | AC-A5 | `ClockContractTest` 5 项 + `test_no_wall_clock_fallback` | **部分覆盖**：AC-A5 只覆盖 change A 时点子句；规范化（`resolve_clock` / `is_canonical_clock`）与 `created_at` 移出内容哈希域由后续 `design-created-at-normalization`（ADR-004 落地 change，2026-12-22 归档）承担；本文不声称「同图重放逐字节一致」 |
| AC5 `top3_regrets` = 被推荐 OPTION 的 `costs` 前 3 项（无套话）；空 `costs` ⇒ 失败 | AC-A2 + AC-A4 | AC-A2（`top3_regrets == costs[:3]` 断言）+ AC-A4（`recommended_option_has_no_costs`） | — |
| AC6 阶段能力矩阵生效；`stage_view` 检出即拒 | AC-A6 | `StageViewTest` 7 项 + `is_publishable()` | **实质对应 / 部分覆盖**（非全子句一一等价） |
| AC7（当时态）32 项非 `Positive` 全绿；Positive 唯一失败原因；失败零写出；未改夹具 | AC-A1 + AC-A2 + AC-A3 + AC-A8 | 34 个名称集合断言；`MISSING_ARCH_RECOMMENDATION` 断言；零写出；`test_landing_order.py::test_changeA_path_set`（7 个提交夹具/schema 改动数 0） | 起草时点判据（change A 实施期）；载体落地后按 AC7′ 翻转（AC-C0-7） |
| AC7′（载体落地后）五案例投影成功且 34 项全绿 | AC-C0-7（第 2 项） | `Positive.test_all_cases_pipeline` 翻为成功 + `top3_regrets == costs[:3]`；`.rddf/reviews/design-adr010-carrier-verify.md`；提交 `c4fe6d2` / `3354e9d` / `09f3f40` | — |
| AC8 `project_diagnose` 输出不入 `artifacts/`、通不过 schema、不被发布链命中；放宽仅 `recommendation` | AC-A6 | `StageViewTest` / `is_publishable` / diagnose 通不过 `decision-matrix.schema.json` | **实质对应 / 部分覆盖** |
| AC9 `check_artifacts` 候选归属不引用 `dm.recommendation.option` | AC-A7 | `test_candidate_attribution_uses_edges_not_the_recommendation`（旧实现下实测红） | — |
| （不映射） | AC-A9（`validate_stage` 拆分可用性）、AC-A10（落点边界守卫） | — | 属实现级能力 / 落点守卫，不强行映射本文 Verification；AC-A10 含明确未执行半句 |

- 关联 change 已归档：`openspec/changes/archive/2026-12-15-design-projection-hardening/`（实现 `bdc5ccf`…`b33d653`）、`openspec/changes/archive/2026-12-15-design-adr010-carrier/`（`c4fe6d2` / `3354e9d` / `09f3f40`）。

## 历史口径漂移登记（本轮不改，交 planner）

| 文件 | 漂移 | 处置 |
|---|---|---|
| `.rddf/reviews/ADR-design-003-projector.md:95-101` | 预算段写「critic 1 轮 / 复审额度剩余 1 轮」「29 项」「未执行回归」，与同文件第 2 轮 critic 段落及 32 项口径不一致 | **保留历史报告原貌，不改**；本报告登记 |
| `.rddf/roadmap.md:153` | 写「003：oracle 2 + critic 3，额度已尽」——与现有审稿报告可见的 2 轮 critic 不一致；`:151,153` 仍写 003 `Draft` / 不推进 Status | **移交 planner**（roadmap 不在本批写集） |
| `.rddf/improvements/design-e2e-flow.md:16` | 003 状态仍写 Draft | **移交 planner** |

## 遗留（移交项）

- **planner 同步**：`.rddf/roadmap.md:151,153` 与 `.rddf/improvements/design-e2e-flow.md:16` 的 003 状态（Draft → Accepted）、critic 轮数口径（2 轮）。
- **Verification 复选框仍全部未勾**：若未来要勾选，需另立 test-only 小批次补上述缺口（AC4 规范化、AC6/AC8 全子句、AC-A4 `[~]`、AC-A10 未执行半句）。
- **AC-A4 / AC-A10 的未验子句**：属 `design-projection-hardening` change 级；本批不重开（change 已归档）。
- **起草报告预算段笔误**：保留原貌（见上表）。

## 验证

| 项 | 结果 |
|---|---|
| 守卫 `test_single_impl` / `test_predicate_source` | **44 passed**（`python3 -m pytest compiler/tests/test_single_impl.py compiler/tests/test_predicate_source.py -q`） |
| 守卫 `test_landing_order` | **48 passed / 1 failed** —— 红项 = `DeliveryFreshnessTest::test_every_delivery_commit_has_exact_machine_change_set`，**既有历史遗留**（历史提交 `f5ede24` 混入 `.rddf/improvement-suggestions.md`；已在 `.rddf/reviews/ADR-design-008-gate-disclosure.md` 尾末备注登记），与本批无关、未动 |
| 改动范围 | 仅 `docs/adr/ADR-design-003-projector.md` 元数据表 + 时点注 + 本报告；决策正文 / 选项对比表 / Verification 判据文本零改动 |
| 关联证据真实性 | 归档包、`bdc5ccf`…`b33d653` / `c4fe6d2` / `3354e9d` / `09f3f40`、`design.adr010-carrier-verify.md` 的 AC-C0-7、`design-projection-hardening/proposal.md` 的 AC-A1…A10（含 AC-A4 `[~]` 与 AC-A10 未验半句）均已核 |
| 提交形态 | ADR 与本报告同一提交（critic 条件） |
