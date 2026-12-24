# 修订轮审稿报告 · ADR-knowledge-002-unified-layer-poc-architecture

## 1. 结论与版本指纹

- **受审对象**：`docs/adr/ADR-knowledge-002-unified-layer-poc-architecture.md`
- **审稿档位**：`arch`（修订单元，继承第 1 轮）
- **当前 Status**：`Draft`（按用户要求保留；转 `Proposed`/`Accepted` 需另获用户决定）
- **本轮性质**：**修订轮**——用户逐项拍板 4 项决策后，把第 1 轮 critic 留下的 SHOULD_FIX/NIT 在正文里闭合。**不是**新立 ADR。
- **oracle 轮次**：第 1 轮 `判定: REJECT`（5 项 BLOCKER）→ 第 2 轮（闭合轮）`判定: REJECT`（B1/B3/B5 与 3 处低成本修正**已闭合**；B2/B4 各剩 1 处机械项）→ 遗留 3 项已按 oracle 第 2 轮给出的替换文字落盘；**第 3 轮（极窄闭合确认轮，用户批准的超额例外）`判定: APPROVE`——三项全部闭合**（留痕见 §7 与文末）。
- **critic 轮次**：修订单元第 1 轮 `# 审查结论：APPROVE` / `mergeable: yes` / `scope_exceeded: false` / 零 BLOCKER / 零新增 SHOULD_FIX（2 条 NITS，见 §6）。
- **版本指纹与审稿后差异证明**：
  - critic（修订单元第 1 轮）所审字节 SHA-256：`3ebff5ea5992360d929535d2e15cbe2229de68a38bea9ee9bad89a2879322d69`
  - 当前落盘 SHA-256：`51f32b74e341ca65c8858137beb703e1f631c0162c0bdc4985fec0cac3b8a76c`
  - **回代验证**：仅还原元数据 `审稿报告` 指针行后，SHA-256 = `3ebff5ea…`，与 critic 所审字节**完全一致**（`True`）⇒ 审稿后**决策正文零改动**。
  - 修订前（第 1 轮 critic 所审）基线 SHA-256：`b55bbab4e7658f235aa3dd5222c7b5d77487d8d015157027bd5fc39996ec442f`。

## 2. 意图检查点与用户裁决记录

- **意图来源**：用户在 Unified PoC 总体问题中确认世界知识参与首期编译并进入分级门禁；`world_conflict` 的强度来源在两个可实现口径间由用户拍板（选项 a：首版入口显式拒绝；选项 b：经审核的显式 `attack_base`）→ **选项 a**。
- **本轮 4 项用户裁决（2026-12-24）**：
  1. `world_conflict` ⇒ **选项 a**（首版评估图入口显式不支持 `world_conflict` 边，报 `unsupported_conflict_type`；冲突只在治理报告登记，不进证书计算）。否决选项 b 的两条代价已写入 ADR-003 K72 特化块（强度来源不可比 / 需自建带授权语义的登记写路径）。
  2. 非架构 CHOICE ⇒ 首版发布目标图**只允许唯一 P7 架构选型 CHOICE**。
  3. `ADR-design-011` 窄扩展留痕 ⇒ **不改 011**（Accepted 且审稿预算已尽），决策落本文元数据「用户裁决」行 + 决策五第 2 条 + 后果章「已知残留」。
  4. 审查预算 ⇒ 修订轮重新授予一轮正常额度（oracle ≤2、critic ≤2，各含 1 轮 BLOCKER 闭合预留）。
- **本轮 architect 的一处自主裁决（已被 oracle 第 2 轮确认为成立）**：B2 的「冲突登记持久化范围」按**用户已批准范围的最窄实现**取「**仅 run 内治理登记，不扩 Store 合同**」，并把「未消解冲突不跨 run 继承」写成已知残留（触发条件已写明）。依据：用户拍板的选项 a 原文是「world 冲突**只在治理报告登记**」，「治理报告」按字面即 run 内报告；「跨 run 权威 Store 登记」是用户未批准的新决定（要扩 Store 合同与审核队列）。oracle 第 2 轮原文确认：「『仅 run 内、不跨 run 继承』的最窄处置成立，**无需再次用户裁决**」。

## 3. oracle 第 1 轮 BLOCKER 与本篇的闭合情况

oracle 第 1 轮对**四篇 ADR + 谓词真源**合并给出 `判定: REJECT`，5 项 BLOCKER。本篇相关项：

| BLOCKER | 与本篇的关系 | 本篇闭合动作 |
|---|---|---|
| **B2** `world_conflict` 正常治理路径无阻断机制、登记无事实源 | 本篇决策一 L5 行（「跨源冲突、world 冲突、过期/撤回/取代投影」）与 ADR-003 的 K72 特化块必须一致 | 决策一 L5 行收窄为「**world 冲突首版只产出治理登记事件，不写入评估图**」，并写明登记落 **run 内** `derived/governance/world_conflicts.json`（不进 Store、不新建 Store 目录）且作为 ADR-003 的**门禁输入**；决策四补「`D-WORLD-PROPOSE` 的 L5 gap/conflict 触发与 K72 特化**不冲突**」的澄清 |
| **B3** 策略指纹未绑定 `H(A_p)` | 本篇 §6.1.2 的 `preselection_policy` 是 ADR-003 `context.certificate_policy` 的**上游取值** | §6.1.2 改写：`preselection_policy` **合法取值空间首版退化为单一绑定**（只能绑 `recommendation.option`，字段保留是为将来扩展，首版不接受任何自由取值、不存在策略偏离分支）；**非法判定写死**为「`recommendation.option` 缺失或不属该 CHOICE 的 `options[].option_id` 集合 ⇒ `no_preselected_option`」；并写明偏离候选必然死在 ADR-005 §二.3 的 staging 四元组 |
| **B4** `current_view` 投影依赖漏治理 | 属 ADR-004 | 无（本篇不含 Store 目录） |
| **B1** / **B5** | 属 ADR-003 / ADR-004 | 无 |

## 4. 本篇本轮修订清单（10 处）与 critic 第 1 轮 SHOULD_FIX 闭合对照

| # | 修订位置 | 内容 | 来源 |
|---|---|---|---|
| 1 | 元数据 | 新增「用户裁决」行（2026-12-24：`poc/unified-layer-stack/` 作为有界实验根；**`ADR-design-011` §1 本轮不修改**、不放宽其任何禁令） | 用户裁决 ③ + ADR-002 SHOULD_FIX-1 |
| 2 | 决策一 L5 行 | world 冲突职责收窄 + run 内登记落点 + 门禁输入角色 | oracle B2 |
| 3 | 决策五 L1 层位 | 「该层任一所需目标范围未满足（锚定输出不齐、LayerNorm 不过，或新模型抽取未达 0.5 未运行）即该层位 bit=false」 | critic NIT |
| 4 | 决策三知识平面 | `C*` 改**封闭枚举以运行 manifest 为唯一真源**（去掉「等」） | critic NIT |
| 5 | 决策四 | 干净分支必要条件**统一写为 `T = ∅`**（含 `injected_proposal_hashes = ∅`），并显式指出原枚举漏 `injected` 维度 | critic SHOULD_FIX-3 |
| 6 | 决策四 | `D-WORLD-PROPOSE` 触发与 K72 特化不冲突的澄清句 | oracle B2 |
| 7 | 决策六.1.2 | `preselection_policy` 单一绑定 + 非法判定写死 | critic SHOULD_FIX-2 + oracle B3 |
| 8 | §6.1.5 | staging 前物化顺序补「**先通过 ADR-005 §三 的唯一 P7 CHOICE 前置检查**（不满足报 `unsupported_choice_set`，不进物化、不进 staging）」 | oracle 低成本修正 2 |
| 9 | AC-MAP-8 | `no_preselected_option` 口径同步 | 随 #7 |
| 10 | 后果章 | 新增「**已知残留（本轮不修，只登记）**」：`ADR-design-011` §1 未登记 `poc/`；写明触发条件（`poc/` 转为常驻布局 ⇒ 必须回头修订 011 并另获用户批准开新一轮审稿） | 用户裁决 ③ |

## 5. critic 修订单元第 1 轮（第 1 轮 critic 所审字节 = `3ebff5ea…`）

```
profile: arch
# 审查结论：APPROVE
mergeable: yes
scope_exceeded: false
```

**BLOCKERS：无。** 判据摘要（critic 原文要点）：四处新决策均有备选方案与取舍理由（选项 F / 选项 b / `required_support` 未来路径 / `preselection` 偏离分支均显式否决并记录代价）；回滚路径由 §五.6 原子回滚单位覆盖；未发现与 `ADR-design-010/011/003/008/012/013` 或 `ADR-knowledge-001` 的未走取代流程的冲突（011 边界经用户裁决 + 已知残留触发条件登记，属已走留痕路径）；未发现文档内对同一决策的自相矛盾；未发现把未决问题写成已决。

**与本篇直接相关的逐项核对**（critic 原文）：
- 唯一 P7 收窄与 `ADR-design-010` **相容**——010 §3 本身写死「支持范围：单架构选型图，多于一个满足 D ⇒ I12① FAIL→BLOCKED」，`resolve_arch_selection`（`project.py:188-192`）对多 P7 题同样硬拒；选项 F 的否决理由与代码事实一致（`validate.py:272-287` 的 I2 归属义务只落在 ADR 与 OPTION 节点、CHOICE 不在其列；`find_arch_choice` 按「`options[].option_id` 全部命中 `OPTION.id`」识别 P7）。
- `preselection_policy` 单一绑定：非法判定与 `project.py:195-198` 的拒绝情形在载体合同（`options[]` = OPTION 全集）下等价；「偏离候选必然在四元组失败」的论证成立；「绝不回退 `O-001`/`options[0]`」写死；AC-MAP-8 同步。
- 上一轮 SHOULD_FIX 全部处置到位：011 留痕（按用户裁决落元数据 + 后果章残留，**符合上轮报告给出的备选路径**）、`T=∅`、`C*` 封闭、L1 位粒度。

**SHOULD_FIX：无新增。** 上一轮全部 SHOULD_FIX 已在本轮闭合或按用户裁决落位，按「不重新扩大范围」纪律不再另立。

**NITS（2 条，均不阻断，均未修，见 §6）**：`ADR-003:125` 的 `review_status` 取值域未写死；本篇决策一 L5 表格单元格信息密度偏高（纯可读性）。

## 6. SHOULD_FIX / NITS 处置与遗留

- **本篇上一轮 SHOULD_FIX-1（011 修订留痕）**：按用户裁决 ③ **不修改 011**，改走上轮报告给出的备选路径 —— 在本篇元数据登记用户裁决 + 决策五第 2 条写明有界实验根 + 后果章登记「已知残留」与触发条件。critic 已确认该路径符合上轮报告口径。
- **本篇上一轮 SHOULD_FIX-2（`preselection_policy` 偏离四元组）**：已闭合（修订 #7、#9）。
- **本篇上一轮 SHOULD_FIX-3（干净分支漏 `injected`）**：已闭合（修订 #5、#9）。
- **本篇上一轮 NITS（C* 「等」字、L1 层位粒度）**：已闭合（修订 #3、#4）。
- **遗留 NIT（critic 修订单元第 1 轮，纯可读性，不阻断）**：决策一 L5 单元格内嵌整段 K72 登记合同，信息完整但属本组最密的决策密度点；后续若再做授权修订，可考虑收缩为短句并把细节唯一留在 ADR-003。**本轮不修**（避免在审稿后再次改动字节，破坏回代验证）。
- **遗留 NIT（critic 修订单元第 1 轮，落 ADR-003，不阻断）**：`ADR-003` 的 `unresolved_world_conflicts[]` 索引项 `review_status` 取值域未写死。**本轮不修**：不阻断（`assess` 仅按「目标命中索引」判定，不消费该值），且按 NIT 纪律记入 notes。

## 7. 审查预算与待办

| 轮次 | 额度 | 已用 | 备注 |
|---|---|---|---|
| oracle | 修订轮 1 + 1 闭合预留 **+ 用户批准的一次极窄例外** | **3** | 第 1 轮 REJECT → 第 2 轮（闭合轮）REJECT → **第 3 轮（极窄闭合确认轮，用户批准的超额例外）APPROVE**：三项遗留全部复审确认闭合 |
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

1. **`ADR-design-011` §1 目录唯一清单未登记 `poc/unified-layer-stack/`** —— 触发条件：`poc/` 脱离 PoC 定位成为常驻仓库布局 ⇒ 必须回头修订 011 并按其 Status 行另获用户批准开新一轮审稿。
2. **未消解 world 冲突不跨 run 继承**（登记落 run 内 `derived/governance/world_conflicts.json`）—— 触发条件：未消解冲突必须跨 run 继承并可被人工处置 ⇒ 须另立 ADR 扩展 Store 合同与审核队列。
3. **`ADR-design-011` 的单实现纪律扩展到 `poc/`** —— 由本篇决策五第 2 条 + 独立 AST/导入守卫承接，不放宽 011 的任何原禁令。
4. **本篇 AC 映射待 planner 立项后回填** change AC 编号；`AC 映射` 仍为待回填状态。

## 9. 相关文件

- 第 1 轮审稿报告：`.rddf/reviews/ADR-knowledge-002-unified-layer-poc-architecture.md`（**字节未变，历史记录**）
- 本修订轮报告：`.rddf/reviews/ADR-knowledge-002-unified-layer-poc-architecture-revision-review.md`
- 同组：`.rddf/reviews/ADR-knowledge-00{3,4,5}-*-revision-review.md`
- 谓词真源：`docs/architecture/unified-layer-poc-predicates.md`（SHA-256 `499a9ae9…`；§1 编号表与 §3 判定式**字节未变**，机械证明见 §10）


## 附：oracle 第 3 轮（极窄闭合确认轮）判定留痕

- **轮次性质**：修订轮 oracle 额度（1 + 1 闭合预留）用尽后，经**用户 2026-12-24 显式批准**的一次超额例外，范围**仅限**核对 oracle 第 2 轮遗留的 3 处机械改动；不重开任何已放行内容（B1、B3、B5、三处低成本修正及其余均维持放行）。
- **判定行原文**：`判定: APPROVE`
- **核对的三处**：
  1. `ADR-knowledge-003` AC-MAP-8 第二个 `world_conflict` 反例（错误路径无 `AssessResult`；「恒 0 / 未求值」只在未命中索引的纯文档控制目标成功路径断言；无其它世界使用的夹具中断言仅登记冲突不产生 `world_usage_log`）；
  2. `ADR-knowledge-004` AC-MAP-2 治理投影定向断言（两个独立夹具：`verified` 与 `withdrawn`/`superseded`；新 `view_version` 生效、旧 `view_version` 重放保持原有效状态与判定；治理事件不改变 `registry_version`）；
  3. `ADR-knowledge-003` 交叉引用「ADR-004 决策一」→「ADR-004 决策四」。
- **oracle 原文结论**：「调用方可将 oracle 侧修订轮三项遗留全部记为**复审确认闭合**，并按既定流程收尾。本判定仅确认上述三处 arch 档改动闭合，不构成实现验证结论。」
- **字节证据**：本轮审阅字节 = oracle 第 2 轮字节 + 上述 3 处机械改动 + 各篇元数据「审稿报告」指针行；**回代验证**（还原指针行与 3 处机械改动）4/4 精确回到 oracle 第 2 轮哈希（ADR-002 `3ebff5ea…`、ADR-003 `829d8a09…`、ADR-004 `5ea06d20…`、ADR-005 `a9bc1c2e…`）⇒ 决策正文自第 2 轮以来零改动。谓词真源本轮未改（`499a9ae9…`），§1/§3 字节未变的可复算证明见 `ADR-knowledge-003-*-revision-review.md` §9。
