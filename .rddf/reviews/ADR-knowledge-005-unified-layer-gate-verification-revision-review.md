# 修订轮审稿报告 · ADR-knowledge-005-unified-layer-gate-verification

## 1. 结论与版本指纹

- **受审对象**：`docs/adr/ADR-knowledge-005-unified-layer-gate-verification.md`
- **审稿档位**：`arch`（修订单元，继承第 1 轮）
- **当前 Status**：`Draft`（按用户要求保留；转 `Proposed`/`Accepted` 需另获用户决定）
- **本轮性质**：**修订轮**——用户逐项拍板 4 项决策后，把第 1 轮 critic 留下的 SHOULD_FIX/NIT 在正文里闭合。
- **oracle 轮次**：第 1 轮 `判定: REJECT`（5 项 BLOCKER）→ 第 2 轮（闭合轮）`判定: REJECT`（与本篇相关的「非架构 CHOICE 决议状态」SHOULD_FIX 已闭合；第 2 轮并确认**无需新增 `UL` 编号**）。本篇当前字节**与 oracle 第 2 轮所审字节完全一致**（`a9bc1c2e…`）；**第 3 轮（极窄闭合确认轮，用户批准的超额例外）`判定: APPROVE`——三项全部闭合**（留痕见 §7 与文末）。
- **critic 轮次**：修订单元第 1 轮 `# 审查结论：APPROVE` / `mergeable: yes` / `scope_exceeded: false` / 零 BLOCKER / 零新增 SHOULD_FIX（2 条 NITS）。
- **版本指纹与审稿后差异证明**：
  - critic（修订单元第 1 轮）所审字节 SHA-256：`a9bc1c2e45187931167d86917e5898db1ed0bcef41afe7b8c522d4d760008ffa`
  - 当前落盘 SHA-256：`58d0e88da923c72a216f0fd000ea0ab32ffec69569f8b4eb60a1dcc3c7bf4089`
  - **回代验证**：仅还原元数据 `审稿报告` 指针行后，SHA-256 = `a9bc1c2e…`，与 critic 所审字节**完全一致**（`True`）⇒ 审稿后**决策正文零改动**。
  - 修订前（第 1 轮 critic 所审）基线 SHA-256：`3ccf83ce17648e7e96f758c571b3fc15c9765e50abff7385460d1e5f9eea9574`。

## 2. 意图检查点与用户裁决记录

- **意图来源**：用户已明确选择「发布对齐 **example 同级终态链**、明确标 `s7_release=not_evaluated`；自动运行采用**诚实委派策略状态**（不伪造 `user_chosen` 或 `human`）；以**预注册跨模式差异矩阵**证明约束有效；验收保留语义盲区，不用词面代理伪机判」。本篇是这组约束的门禁侧承载。
- **本篇涉及的 4 项用户裁决**：②**非架构 CHOICE 收窄为首版只允许唯一 P7 架构选型 CHOICE**（本篇 §二.3 + §三 + 选项 F + AC-MAP-7 四处承载，是本篇本轮的主改动）；①`world_conflict` 选选项 a ⇒ 影响本篇 §二.2 的「`assess` 结构化错误 ⇒ 该命题没有 `r` ⇒ 不可锁」规则；③ADR-011 留痕不改 011；④审查预算。
- **本篇无 architect 自主裁决**：唯一 P7 的收窄口径由用户拍板直接给定；「保留 UL5.3 的『非架构 CHOICE（若存在）』条款而不改写判定式」是遵守 `unified-layer-poc-predicates.md:21` 的「UL 编号只增不改」纪律，被 oracle 第 2 轮与 critic 第 1 轮**双方独立确认无需新增 `UL` 编号**。

## 3. oracle 第 1/2 轮与 critic 第 1 轮 ⇒ 本篇闭合情况

### 3.1 第 1 轮 critic SHOULD_FIX-1（非架构 CHOICE 的决议状态由谁物化未闭合）

**critic 第 1 轮原判**：「§二.3 允许发布图另含非架构 CHOICE 并『只要求它按原域规则决议』，而 §三 的物化器只写『每个获准 CHOICE』……原域 I5 要求所有 CHOICE 非 `pending` 且有 `chosen` ⇒ 若实施方把『获准 CHOICE』读成仅指 P7 架构选型，含非架构 CHOICE 的图在 staging 全量 `validate` 必失败且无补救路径；若读成『任何进入 `expected_choice_ids`/gate_decision 授权的 CHOICE』则可行。两种读法都自洽，文档未裁决 —— 实施方无法唯一判断。」

**本篇闭合动作**：
1. §二.3 四元组条款：删除「若图中另含非架构 CHOICE，只要求它按原域规则决议……」半句，改为**「首版发布目标图只允许 `project.resolve_arch_selection` 可处理的唯一 P7 架构选型 CHOICE：发布目标图中 `type=="CHOICE"` 的节点集合必须恰等于 `expected_choice_ids`（基数为 1，且该节点是 P7 架构选型）；图中携带任何额外的非架构 CHOICE 都不进入 staging」**，并标注这是**对原域能力的显式 PoC 收窄**（原域允许多 CHOICE 流程，见选项 F）。
2. §三 新增 **staging 前置检查（唯一 P7 CHOICE 约束）**：物化器在写入任何状态**之前**先断言该集合约束，不满足即返回结构化错误 `unsupported_choice_set`，**不进入物化、不进入 staging**（避免退到「多余 CHOICE 保持 `pending` ⇒ 原域 I5 失败 ⇒ 迟到的 staging 失败隔离」路径）。
3. §四 增说明：**UL5.3 的「非架构 CHOICE（若存在）」条款在真源中保持原样不变**（首版恒不触发，保留为将来支持多 CHOICE 时的扩展钩子），本轮**不新增 `UL` 编号、不改写 `UL1–UL6` 的任何判定式**；UL4 的 `native_chain_all_exit_codes_zero_and_reports_consistent` 同时保留为该约束的**原域兜底**（多余 CHOICE 保持 `pending` 会使原域 I5 失败 ⇒ 原生链非零 ⇒ `handoff_publishable=false`）。
4. 选项对比表新增**选项 F**（首版允许发布目标图携带非架构 CHOICE）⇒ **否决（首版）**，理由按原域代码事实改写。
5. AC-MAP-7 增「唯一 P7 反例」断言（报 `unsupported_choice_set`、不进入物化与 staging、`release/` 不存在）。

### 3.2 oracle 第 1 轮 BLOCKER（B2 冲突链路）在本篇的落点

§二.2 新增：**若 `assess` 返回结构化输入错误（如 ADR-003 的 `unsupported_conflict_type`、`unsupported_attack_target` 或快照哈希不符），则该命题没有 `r` ⇒ 本谓词不满足 ⇒ 该选项不获授权 ⇒ `handoff_publishable=false` 且不进入 release staging；门禁不得读取或构造一个伪造的 `AssessResult`。**

### 3.3 oracle 第 2 轮与 critic 第 1 轮对本篇的复核结论

- **oracle 第 2 轮**：「唯一 P7 在 `ADR-knowledge-005:65,76,157` 已一致闭合。保留 UL5.3 的『非架构 CHOICE（若存在）』不违反 `:21`：它是原判定式的未来分支，首版收窄由 Gate/物化前置条件实现，没有原地改变 UL5.3；UL4 的 `pre_gate_all_policy_conditions_true` 与原生链也足以兜底，**不需要新增 UL 编号**。」
- **oracle 第 2 轮（选项 F 理由订正）**：原否决理由中的「必须为非 OPTION 选项发明 `selected_as` 语义」**与原域事实不符**，应改为「需另定非 P7 的授权与物化映射」。已按此改写（§4 修订 #4）。
- **critic 修订单元第 1 轮**：「唯一 P7 收窄与 `ADR-design-010` **相容**——010 §3 本身写死『支持范围：单架构选型图，多于一个满足 D ⇒ I12① FAIL→BLOCKED』，`resolve_arch_selection`（`project.py:188-192`）对多 P7 题同样硬拒；选项 F 的否决理由与代码事实一致（`validate.py:272-287` 的 I2 归属义务只落在 ADR 与 OPTION 节点、CHOICE 不在其列；`find_arch_choice` 按『`options[].option_id` 全部命中 `OPTION.id`』识别 P7）；staging 前置检查与 §四『UL5.3 保留为扩展钩子 + UL4 原生链兜底』的分工自洽，**不构成对判定式的改写**。」

## 4. 本篇本轮修订清单（6 处）

| # | 修订位置 | 内容 | 来源 |
|---|---|---|---|
| 1 | §二.2 | 新增「`assess` 返回结构化输入错误 ⇒ 该命题没有 `r` ⇒ 本谓词不满足 ⇒ 不可锁 ⇒ 不进 staging，门禁不得构造伪造 `AssessResult`」 | oracle B2 |
| 2 | §二.3 | 四元组条款改写为**唯一 P7 约束**（`type=="CHOICE"` 节点集合恰等于 `expected_choice_ids`，基数 1）并标注对原域的显式 PoC 收窄 | critic SHOULD_FIX-1 + 用户裁决 ② |
| 3 | §三 | 新增 **staging 前置检查**（`unsupported_choice_set`，不进物化、不进 staging） | critic SHOULD_FIX-1 + oracle B2 |
| 4 | 选项对比表 | 新增**选项 F**（首版允许多 CHOICE）→ 否决；否决理由按原域代码事实改写（删除虚构的「非 OPTION 须发明 `selected_as`」，改为「原域 I2 只要求 ADR 与 OPTION 节点有 `selected_as`/`rejected_in` 归属、`find_arch_choice` 以 OPTION 命中识别 P7 ⇒ 需**另定非 P7 的授权与物化映射**」） | oracle 第 2 轮订正 + 保留「获准 CHOICE 歧义」「无合法物化路径」两条 |
| 5 | §四 | 新增说明：UL5.3 条款保持原样作扩展钩子；**不新增 `UL` 编号、不改写任何判定式**；UL4 原生链保留为兜底 | critic SHOULD_FIX-1 + UL 编号纪律 |
| 6 | AC-MAP-7 | 增「唯一 P7 反例」断言（报 `unsupported_choice_set`、不进入物化与 staging、`release/` 不存在） | critic SHOULD_FIX-1 |

**第 1 轮 critic SHOULD_FIX-2（AC 缺命令/退出码/哈希）**：属 planner 立项回填的硬检查项，本篇 §五 Verification 的引言已声明「立项后回填 change AC 编号；所有 AC 给出命令、退出码与文件哈希证据」；本轮**不改**（改它等于在审稿后改动字节，且属 planner 职责范围）。

## 5. critic 修订单元第 1 轮（第 1 轮 critic 所审字节 = `a9bc1c2e…`）

```
profile: arch
# 审查结论：APPROVE
mergeable: yes
scope_exceeded: false
```

**BLOCKERS：无。** 与本篇直接相关的核对（critic 原文要点）：唯一 P7 收窄与 ADR-design-010 相容、选项 F 否决理由与代码事实一致、staging 前置检查与 §四分工自洽且不构成对判定式的改写；`world_conflict` 链路在 `ADR-005:56` 处语义一致、无缝隙；**不需新增 GatePolicy 冻结输入**（索引随 `frozen_snapshot` 进入 `assessment_input_hash`）；本篇当前字节与 oracle 第 2 轮所审字节完全一致（`a9bc1c2e…`），其 3 处机械落盘均已到位。

**SHOULD_FIX：无新增。** **NITS（2 条，不阻断，均未修）**：`ADR-003:125` 的 `review_status` 取值域未写死；`ADR-002:49` 表格单元格信息密度偏高。

## 6. SHOULD_FIX / NITS 处置与遗留

- **第 1 轮 critic SHOULDFIX-1 已闭合**（§3.1 的 5 项动作）；SHOULD_FIX-2 属 planner 立项回填项，不在本轮改动范围（已在 §4 说明）。
- **遗留 NIT（critic 修订单元第 1 轮，落在 ADR-003 / ADR-002，不在本篇）**：见 `ADR-knowledge-003-*-revision-review.md` §6；按 NIT 纪律记入 notes，本轮不修。
- **本篇无新增未决点**；`AC 映射` 仍待 planner 立项后回填。

## 7. 审查预算与待办

| 轮次 | 额度 | 已用 | 备注 |
|---|---|---|---|
| oracle | 修订轮 1 + 1 闭合预留 **+ 用户批准的一次极窄例外** | **3** | 第 1 轮 REJECT → 第 2 轮（闭合轮）REJECT → **第 3 轮（极窄闭合确认轮，用户批准的超额例外）APPROVE**：三项遗留全部复审确认闭合；本篇字节与 oracle 第 2 轮所审一致 |
| critic | 修订轮 1 + 1 闭合预留 | **1**（APPROVE、零 BLOCKER） | 尚余 1 轮闭合预留 |

**闭合确认（已完成，无待批项）**：用户 2026-12-24 批准了一次**极窄 oracle 第 3 轮**（修订轮额度 2 轮之外的超额例外，范围仅限核对 oracle 第 2 轮遗留的 3 处机械改动；字节与 critic 所审字节一致）。该轮判定行原文：**`判定: APPROVE`**。

oracle 第 3 轮逐条闭合结论（原文要点）：

| 项 | 闭合状态 | oracle 原文依据 |
|---|---|---|
| ① ADR-003 AC-MAP-8 第二个 `world_conflict` 反例 | **已闭合** | 命中索引时返回含 `conflict_id` 的 `unsupported_conflict_type`，**无 `AssessResult`**、无证书、不可锁、不进 staging 且 `release/` 不存在，门禁不得构造计数字段；另设未命中索引的纯文档控制目标，仅在成功路径断言 `unresolved_world_conflict_count == 0` 并标「未求值」；同时断言仅登记冲突不产生 `world_usage_log`。与原改法一致 |
| ② ADR-004 AC-MAP-2 治理投影定向断言 | **已闭合** | 要求两个独立夹具分别追加合法 `verified` 与合法 `withdrawn`（或 `superseded`）事件并生成新 `view_version`；覆盖新视图状态/active 集合变化、旧 `view_version` 重放保持原状态与判定，以及治理事件不改变 `registry_version`。与原改法一致 |
| ③ ADR-003 交叉引用订正 | **已闭合** | 已将 run 内冲突登记的落点引用改为**「ADR-004 决策四」**，并明确其为 run 内派生对象 |

oracle 原文结论：「调用方可将 oracle 侧修订轮三项遗留全部记为**复审确认闭合**，并按既定流程收尾。本判定仅确认上述三处 arch 档改动闭合，不构成实现验证结论。」

⇒ **修订轮的 oracle 侧「BLOCKER 闭合并经复审确认」已无缺口**；本组 ADR 的双审（oracle 3 轮 + critic 1 轮）闭合。四篇 ADR 的 `Status` 仍保持 `Draft`——转 `Proposed`/`Accepted` 需另获用户决定（ADR 完成标志其余各项均已满足：四要素齐备、双审闭合、关联 change 已以 `backlog: unified-layer-stack-poc` 占位登记、审稿报告指针已写入）。

## 8. 已知残留登记（随本篇保留）

1. **首版不支持多 CHOICE 流程**——未来扩展时须把所有 `expected_choice_ids` 纳入**同一个**确定性物化器（按各题获授权的选项写 `chosen`/`defaulted`），并另配测试；该扩展须另立决策，不得原地改写本篇判定式。
2. **UL5.3 的「非架构 CHOICE（若存在）」条款**在真源中保留但首版恒不触发——它是多 CHOICE 扩展的**扩展钩子**，不是当前约束的表述。
3. **AC 的「命令 + 退出码 + 哈希」回填**属 planner 立项硬检查项（见 §4 说明）。
4. **AC 映射待 planner 立项后回填** change AC 编号。

## 9. 机械证据

- **本篇审稿后回代验证**：仅还原元数据 `审稿报告` 指针行后 SHA-256 = `a9bc1c2e…`，与 critic 所审字节完全一致（`True`）。
- 当前落盘指纹：ADR-002 `af6dc56a…`、ADR-003 `0d457260…`、ADR-004 `b5d1b6e2…`、ADR-005 `0eeb5467…`、谓词真源 `499a9ae9…`（未变）。
- 谓词真源 §1/§3 字节未变的可复算证明见 `ADR-knowledge-003-*-revision-review.md` §9。
- 复现命令：`sha256sum docs/adr/ADR-knowledge-00{2,3,4,5}-*.md docs/architecture/unified-layer-poc-predicates.md`。

## 10. 相关文件

- 第 1 轮审稿报告：`.rddf/reviews/ADR-knowledge-005-unified-layer-gate-verification.md`（**字节未变，历史记录**）
- 本修订轮报告：`.rddf/reviews/ADR-knowledge-005-unified-layer-gate-verification-revision-review.md`
- 同组：`.rddf/reviews/ADR-knowledge-00{2,3,4}-*-revision-review.md`


## 附：oracle 第 3 轮（极窄闭合确认轮）判定留痕

- **轮次性质**：修订轮 oracle 额度（1 + 1 闭合预留）用尽后，经**用户 2026-12-24 显式批准**的一次超额例外，范围**仅限**核对 oracle 第 2 轮遗留的 3 处机械改动；不重开任何已放行内容（B1、B3、B5、三处低成本修正及其余均维持放行）。
- **判定行原文**：`判定: APPROVE`
- **核对的三处**：
  1. `ADR-knowledge-003` AC-MAP-8 第二个 `world_conflict` 反例（错误路径无 `AssessResult`；「恒 0 / 未求值」只在未命中索引的纯文档控制目标成功路径断言；无其它世界使用的夹具中断言仅登记冲突不产生 `world_usage_log`）；
  2. `ADR-knowledge-004` AC-MAP-2 治理投影定向断言（两个独立夹具：`verified` 与 `withdrawn`/`superseded`；新 `view_version` 生效、旧 `view_version` 重放保持原有效状态与判定；治理事件不改变 `registry_version`）；
  3. `ADR-knowledge-003` 交叉引用「ADR-004 决策一」→「ADR-004 决策四」。
- **oracle 原文结论**：「调用方可将 oracle 侧修订轮三项遗留全部记为**复审确认闭合**，并按既定流程收尾。本判定仅确认上述三处 arch 档改动闭合，不构成实现验证结论。」
- **字节证据**：本轮审阅字节 = oracle 第 2 轮字节 + 上述 3 处机械改动 + 各篇元数据「审稿报告」指针行；**回代验证**（还原指针行与 3 处机械改动）4/4 精确回到 oracle 第 2 轮哈希（ADR-002 `3ebff5ea…`、ADR-003 `829d8a09…`、ADR-004 `5ea06d20…`、ADR-005 `a9bc1c2e…`）⇒ 决策正文自第 2 轮以来零改动。谓词真源本轮未改（`499a9ae9…`），§1/§3 字节未变的可复算证明见 `ADR-knowledge-003-*-revision-review.md` §9。
