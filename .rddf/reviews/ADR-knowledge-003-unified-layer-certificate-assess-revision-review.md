# 修订轮审稿报告 · ADR-knowledge-003-unified-layer-certificate-assess

## 1. 结论与版本指纹

- **受审对象**：`docs/adr/ADR-knowledge-003-unified-layer-certificate-assess.md`
- **审稿档位**：`arch`（修订单元，继承第 1 轮）
- **当前 Status**：`Draft`（按用户要求保留；转 `Proposed`/`Accepted` 需另获用户决定）
- **本轮性质**：**修订轮**——用户逐项拍板 4 项决策后，把第 1 轮 critic 留下的 SHOULD_FIX/NIT 在正文里闭合。
- **oracle 轮次**：第 1 轮 `判定: REJECT`（5 项 BLOCKER）→ 第 2 轮（闭合轮）`判定: REJECT`（**B1、B3 已闭合**；B2 的机制已闭合、剩 1 处 AC 写法；B5 属 ADR-004）→ 第 2 轮遗留项已按其给出的替换文字落盘；**第 3 轮（极窄闭合确认轮，用户批准的超额例外）`判定: APPROVE`——三项全部闭合**（留痕见 §8 与文末）。
- **critic 轮次**：修订单元第 1 轮 `# 审查结论：APPROVE` / `mergeable: yes` / `scope_exceeded: false` / 零 BLOCKER / 零新增 SHOULD_FIX（2 条 NITS）。
- **版本指纹与审稿后差异证明**：
  - critic（修订单元第 1 轮）所审字节 SHA-256：`791897bd7a2f0c2c6bc6c863ba2aaa701b1ae96d5bb78d20fdfb51d410707ef8`
  - 当前落盘 SHA-256：`0220f2b559aef250cb6378322fb82effe9124f14a3eb2a55e2420905fe647969`
  - **回代验证**：仅还原元数据 `审稿报告` 指针行后，SHA-256 = `791897bd…`，与 critic 所审字节**完全一致**（`True`）⇒ 审稿后**决策正文零改动**。
  - 修订前（第 1 轮 critic 所审）基线 SHA-256：`e43e92717c7f801fd088c8e6403d6110a22b68963cf318c1675c8e910d24a94f`。

## 2. 意图检查点与用户裁决记录

- **意图来源**：用户在 Unified PoC 总体问题中确认世界知识参与首期编译并进入分级门禁（因此 K68/K71 证书叶冲突必须本期解决），并选择未审核模型提议独立通道不进 `assess`；本轮就 `world_conflict` 的强度来源在两个可实现口径间拍板 ⇒ **选项 a**（首版入口显式拒绝 `world_conflict` 边、报 `unsupported_conflict_type`；冲突只在治理报告登记，不进证书计算）。
- **被否决的选项 b 及其完整代价（已写入正文 §二 K72 特化块）**：
  1. **两种攻击强度来源不可比**——把人工授权的裸档位塞进纯函数 `assess()` 的强度比较，会使「闭合派生的 pre-attack base（带 `external_premise_cap`/`evidence_asserted` 等 cap 语义）」与「边上授权的裸档位（无 cap 派生）」混入同一次 `max_attack` 比较，与本 ADR §二.7「禁止递归调用攻击源的最终 `assess()`」的同一条纪律冲突。
  2. **需 PoC 自建带授权语义的登记写路径**——谁可写 `attack_base`、如何审核、如何留痕来源与理由、四档枚举校验，以及存量边无该字段的迁移口径。
- **本篇涉及的 4 项用户裁决**：①`world_conflict` 选选项 a（本文 §二 K72 特化块、§一入口白名单、§四快照清单、AC-MAP-8 四处承载）；③ADR-011 留痕不改 011（本文不涉及）；④审查预算（修订轮 oracle ≤2 / critic ≤2）。
- **architect 的一处自主裁决（已被 oracle 第 2 轮确认为成立）**：B2 的「冲突登记持久化范围」按用户已批准范围的最窄实现取「**仅 run 内治理登记，不扩 Store 合同**」，「未消解冲突不跨 run 继承」写成已知残留。oracle 第 2 轮原文确认：「『仅 run 内、不跨 run 继承』的最窄处置成立，**无需再次用户裁决**」。

## 3. oracle 第 1 轮 BLOCKER → 本篇闭合情况

| BLOCKER | oracle 第 1 轮原判要点 | 本篇闭合动作 | oracle 第 2 轮复核结论 |
|---|---|---|---|
| **B1** 空攻击集被字面落入降级分支 | 「`conflicted` 当且仅当…**否则** `downgrade_one`」的 iff/否则结构让**空攻击集**也进降级分支，与 `ADR-003:147-148` 的无攻击纯 verified 路径 `closed` 正例冲突 | §二.7 步骤 7 改**四分支穷尽且互斥**伪代码：`base_support==open`→`open`；攻击集为空→`base_support`；存在强度 ≥ base_support 的攻击→`conflicted`；否则→`downgrade_one(base_support)`；AC-MAP-4 改**四分支各一断言** | **已闭合**（四分支按 `open`/空攻击集/强攻击/弱攻击顺序穷尽且互斥；`downgrade_one` 不会作用于 `open`；AC-MAP-4 四条断言与四分支一一对应、可机判） |
| **B2** 冲突正常治理路径无阻断机制；登记无事实源 | 冲突不进图 ⇒ 入口硬拒不触发 ⇒ 「产不出证书」无机制；且 `unresolved_world_conflict_count` 恒 0 ⇒ ADR-005:59 的计数检查不能阻断；登记无处可写 | 新增**未消解世界冲突索引** `unresolved_world_conflicts[]` 作 `frozen_snapshot` 的**独立门禁输入**（§四）：**不是论证边**，不进档位、不进第 7 步攻击聚合、不进两个计数；命中目标 ⇒ `assess` 返回结构化输入错误 `unsupported_conflict_type`（含 `conflict_id`）⇒ 该命题无证书 ⇒ 门禁不可锁（ADR-005 §二.2「没有 `r`」）⇒ 不进 staging、不出 `release/`。登记落 **run 内** `derived/governance/world_conflicts.json`（ADR-004 决策四），**不进 Store、不建 Store 目录**、`review_queue` 不兼收冲突 | **机制已闭合**；第 2 轮仅指出 AC-MAP-8 第二个反例写法不可实现（错误路径无 DTO 却断言计数字段）⇒ 已按其给出的文字落盘 |
| **B3** 策略已入输入哈希，但「策略不同 ⇒ `H(A_p)` 必然不同」无合同保证 | 纯文档图上切换 `allow_external` 时档位/证书/引用/trace 可全相同 ⇒ 结果哈希检不出漂移 | `trace` **必须固定包含 `assessment_input_hash` 与 `proposition_policy_ref`**（§三；`trace` 属 `AssessResult` ⇒ **不新增顶层键**）；§五把 `assessment_input_hash` 覆盖集重写为 `target_id` + 规范化 `frozen_snapshot` + 完整规范化 `context`（含 `certificate_policy` 与 `proposition_policy_ref`）+ 评估器版本，并要求回填进 `trace`；§五「同源绑定与漂移检出」改写为「策略不同 ⇒ 输入哈希不同 ⇒ `H(A_p)` 不同（即使业务输出完全相同）」；AC-MAP-8 增「策略不同但档位/证书/引用完全相同」反例 | **已闭合**（`trace` 固定携带策略指纹；输入覆盖集正好覆盖 `assess` 的 `target_id`/`frozen_snapshot`/`context` 及评估器版本，未见遗漏；AC-MAP-8 已含该反例） |
| **B4** `current_view` 投影依赖漏治理 | 属 ADR-004 | 无 | — |
| **B5** `required_support` 无求值语义 | 属 ADR-004 | 无 | — |

**oracle 第 2 轮对 B2 追加确认**：「无需新增 `UL` 编号或改写 `UL5.1`。冲突索引通过 `assess` 结构化错误传播，ADR-005 已将『没有 `r`』定为单命题谓词不满足；现有 UL4 的 pre/post Gate 合取即可使发布失败，UL5 仍只消费成功得到的 `A_p`。」

## 4. 本篇本轮修订清单（15 处）与第 1 轮 critic SHOULD_FIX 闭合对照

| # | 修订位置 | 内容 | 来源 |
|---|---|---|---|
| 1 | §一 入口白名单 | 新增 `world_conflict` 边显式拒绝，报 `unsupported_conflict_type`（与 `unsupported_attack_target` 同构） | 用户裁决 ① |
| 2 | §二.7 步骤 7 | 四分支穷尽互斥伪代码 + 三条说明（空攻击分支必要性、open-base 跳过比较但计数/证人/缺口照常产出、弱攻击合计只降一级） | oracle B1 |
| 3 | §二 K72 PoC 特化块（新增） | 显式收窄声明（K72）+ 失败语义两条路径 + 第 3 条结论 + 登记事实源与持久化范围 + 「恒空/未求值」字段 + 世界使用审计面 + 已知残留与未来落点 + 被否决选项 b 的完整代价 | 用户裁决 ① + oracle B2 |
| 4 | §三 DTO | `conflict_witnesses[]` 每项字段固定为 `{claim_or_world_ref, role, base, citation_refs, world_citation_refs}` | critic NIT |
| 5 | §三 | `unresolved_world_conflict_count` 标注「结构性恒 0 = **未求值**，非『已求值为 0』」 | oracle B2 |
| 6 | §三 | `grade="conflicted"` 的引用并入条款保留，并标注 `world_conflict` 分支在首版不可达 | oracle B2 |
| 7 | §三 | `trace` 固定含 `assessment_input_hash` + `proposition_policy_ref`；并明确「已解析但因过期/撤回/取代而失效的 `world_ref`」也进使用审计（用途标 `evaluated_invalid`） | oracle B3 + critic NIT |
| 8 | §四 | `context` 增 `certificate_policy`（逐命题冻结策略对象，逐字段同源于 ADR-005 §二.1 `required_propositions[]`，附 `proposition_policy_ref`）；声明**本文 §四是 `context` 字段集与快照内容清单的唯一真源** | critic SHOULD_FIX-1（消除与谓词真源 §2 的第二份封闭枚举） |
| 9 | §四 | `frozen_snapshot` 增**未消解世界冲突索引**（门禁输入，非论证边） | oracle B2 |
| 10 | §五 | `assessment_input_hash` 覆盖集重写 + 要求回填 `trace` | oracle B3 |
| 11 | §五 | 使用审计派生式 `conflict_witnesses.world_refs` → `flatten(conflict_witnesses[*].world_citation_refs)` | oracle 低成本修正 3 |
| 12 | §五 | 新增「`certificate_policy` 的同源绑定与漂移检出」条 | oracle B3 |
| 13 | AC-MAP-4 | 四分支各一断言；open-base 反例的计数写精确值 | oracle B1 + B2 |
| 14 | AC-MAP-8 | 两个 `world_conflict` 反例 + 策略通道断言 | oracle B2 + B3 |
| 15 | AC-MAP-8（末次落盘） | 错误路径**无 `AssessResult`**；「恒 0 / 未求值」只在**未命中索引的纯文档控制目标**的成功路径断言；无其它世界使用的夹具中断言仅登记冲突不产生 `world_usage_log` | oracle 第 2 轮遗留项 ① |

**第 1 轮 critic SHOULD_FIX 三项的闭合**：①`certificate_policy` 输入通道 ⇒ 修订 #8/#10/#12（载体定在 `context`、同源于 ADR-005 逐命题字段、纳入输入哈希）；②`base_support=="open"` 攻击分支二义 ⇒ 修订 #2（改为四分支显式跳过比较）；③`world_conflict` 攻击强度未定义 ⇒ 修订 #3（选项 a + K72 特化声明）。**critic NIT 两项**：①`conflict_witnesses[]` 字段构成 ⇒ 修订 #4；②`trace.world_refs` 失效引用审计范围 ⇒ 修订 #7。

## 5. critic 修订单元第 1 轮（第 1 轮 critic 所审字节 = `791897bd…`）

```
profile: arch
# 审查结论：APPROVE
mergeable: yes
scope_exceeded: false
```

**BLOCKERS：无。** 与本篇直接相关的逐项核对（critic 原文要点）：

- **`world_conflict` 入口拒绝 + 冲突索引门禁输入**：四处（`ADR-002:49` / 本篇 `:52,:83-93,:125` / `ADR-004:72,:113` / `ADR-005:56`）语义一致、无缝隙——登记→run 内索引→`frozen_snapshot` 门禁输入（非论证边、不进档位、不进两计数）→`assess` 结构化错误→无 `r`→不可锁→不进 staging→`release/` 不存在，链路闭合；对 K72 的收窄显式登记（「不是原合同字面未变」），`review_queue` 不兼收冲突、不跨 run 继承的代价与另立 ADR 触发条件均已诚实写出。冲突索引经 `assess` 错误传播即可 fail-closed，**UL4 pre/post 合取无需新增 `UL` 编号或改写判定式**（与 oracle 第 2 轮结论一致），**亦不需新增 GatePolicy 冻结输入**（索引随 `frozen_snapshot` 进入 `assessment_input_hash`，策略/快照漂移天然被重算检出）。
- **`RuleBinding` 12 键封闭**（`ADR-004`）：12 个顶层键逐一数齐；`required_support` 恒 `null` 的理由成立，且 research specs 中**不存在** `RuleBinding`/`required_support` 概念（grep 全 research 目录零命中）⇒ 不构成对冻结合同的未登记偏离。
- **谓词真源 §1/§3 未动的声明与文件内容一致**：§2 仅一行改为引用本篇 §四，且本篇 `:129` 与谓词真源 `:29` **互为唯一真源声明、无双重枚举**。
- **oracle 三处机械落盘均已到位**：本篇 AC-MAP-8 双反例 + 恒 0 仅成功路径断言（`:172`）、交叉引用改「决策四」（`:89`）。

**SHOULD_FIX：无新增**（上一轮全部 SHOULD_FIX 已在本轮闭合或按用户裁决落位，按「不重新扩大范围」纪律不再另立）。
**NITS（2 条，不阻断，均未修）**：本篇 `:125` `review_status` 取值域未写死（`assess` 仅按「目标命中索引」判定，不消费该值）；`ADR-002:49` 表格单元格信息密度偏高（纯可读性）。

## 6. SHOULD_FIX / NITS 处置与遗留

- **第 1 轮 critic 的 3 项 SHOULD_FIX 全部闭合**（见 §4 对照表）；2 项 NIT 中 1 项已修（`conflict_witnesses` 字段构成）、1 项已修（`trace.world_refs` 失效引用范围）。
- **遗留 NIT（critic 修订单元第 1 轮，不阻断，本轮不修）**：`:125` 的 `unresolved_world_conflicts[]` 索引项 `review_status` **取值域未写死**。建议补「`review_status` 沿用 K72 边 status 域（`world_knowledge_spec.md:215` 的 `pending_review`），首版恒为未消解」。**本轮不修的理由**：不阻断（`assess` 不消费该值，只按「目标命中索引」判定），且按 NIT 纪律记入 notes；修改会在审稿后再次改动字节，破坏本报告 §1 的回代验证。
- **遗留 NIT（critic 修订单元第 1 轮，落 ADR-002，不阻断）**：ADR-002 决策一 L5 单元格信息密度偏高。
- **第 1 轮 critic 报告 §4 提到的「程序间隙」**：上一轮 oracle 后本篇曾做 DTO 同步行而无独立 oracle 重审。本修订单元的 oracle 第 1/2 轮**已对该同步行与本轮全部增量一并审过**，该间隙已消除。

## 7. 已知残留登记（随本篇保留）

1. **未消解 world 冲突不跨 run 继承**（登记落 run 内 `derived/governance/world_conflicts.json`，不进 Store）——触发条件：未消解冲突必须跨 run 继承并可被人工处置 ⇒ 须另立 ADR 扩展 Store 合同与审核队列。
2. **`world_conflict` 冲突派生档位语义未实现**（首版只做入口拒绝 + 门禁输入）——未来正确落点是**在 Gate 层冻结未消解世界冲突集合**（进入 `GatePolicy` manifest）作为独立发布前置条件，须另立 ADR，不得原地改写本文判定式。
3. **`unresolved_world_conflict_count` / `conflict_witnesses[*].world_citation_refs` / `world_conflict_unresolved` 缺口类型首版恒空或未求值** —— 保留字段形状是为冻结契约与未来扩展；删除字段属破坏性 DTO 变更并会连带改写谓词真源判定式。
4. **AC 映射待 planner 立项后回填** change AC 编号。

## 8. 审查预算与待办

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

## 9. 机械证据（本轮补齐 oracle 与 critic 因 shell 权限受限未能自行取得的部分）

- **谓词真源 §1/§3 字节未变的可复算证明**：把 `docs/architecture/unified-layer-poc-predicates.md` §2 的 `快照上下文` 一行还原为上一会话基线原文后，整文件 SHA-256 = `a6deb1a8f6a23efbf8a2056ff03c9727cfb004f777add28d03b73fd45734878a`（上一会话记录的谓词真源基线，`revert==baseline=True`）；§1 编号总表段 SHA-256 = `387b8305eb9da10fb6593cb88f2f8a586a7610601eec5b4a7d0f1300aadfc4bd`、§3 判定式段 SHA-256 = `304c227ebdb9c0ba926437a858e8cac3388ed85462019ffa3ee6754b271e0646`，还原前后**完全相同**；改动行出现次数 = 1。⇒ **UL 编号纪律零违反**。
- **四篇 ADR 的审稿后回代验证**：仅还原元数据 `审稿报告` 指针行后，四篇的 SHA-256 分别为 `3ebff5ea…` / `791897bd…` / `38d49c30…` / `a9bc1c2e…`，与 critic（修订单元第 1 轮）所审字节**完全一致**（4/4 `True`）。
- **当前落盘指纹**：ADR-002 `af6dc56a…`、ADR-003 `0d457260…`、ADR-004 `b5d1b6e2…`、ADR-005 `0eeb5467…`、谓词真源 `499a9ae9…`（未变）。
- **`docs/adr/ADR-design-011-project-layout.md` 本轮字节未变**（用户裁决 ③）。
- **复现命令**：`sha256sum docs/adr/ADR-knowledge-00{2,3,4,5}-*.md docs/architecture/unified-layer-poc-predicates.md`。

## 10. 相关文件

- 第 1 轮审稿报告：`.rddf/reviews/ADR-knowledge-003-unified-layer-certificate-assess.md`（**字节未变，历史记录**）
- 本修订轮报告：`.rddf/reviews/ADR-knowledge-003-unified-layer-certificate-assess-revision-review.md`
- 同组：`.rddf/reviews/ADR-knowledge-00{2,4,5}-*-revision-review.md`


## 附：oracle 第 3 轮（极窄闭合确认轮）判定留痕

- **轮次性质**：修订轮 oracle 额度（1 + 1 闭合预留）用尽后，经**用户 2026-12-24 显式批准**的一次超额例外，范围**仅限**核对 oracle 第 2 轮遗留的 3 处机械改动；不重开任何已放行内容（B1、B3、B5、三处低成本修正及其余均维持放行）。
- **判定行原文**：`判定: APPROVE`
- **核对的三处**：
  1. `ADR-knowledge-003` AC-MAP-8 第二个 `world_conflict` 反例（错误路径无 `AssessResult`；「恒 0 / 未求值」只在未命中索引的纯文档控制目标成功路径断言；无其它世界使用的夹具中断言仅登记冲突不产生 `world_usage_log`）；
  2. `ADR-knowledge-004` AC-MAP-2 治理投影定向断言（两个独立夹具：`verified` 与 `withdrawn`/`superseded`；新 `view_version` 生效、旧 `view_version` 重放保持原有效状态与判定；治理事件不改变 `registry_version`）；
  3. `ADR-knowledge-003` 交叉引用「ADR-004 决策一」→「ADR-004 决策四」。
- **oracle 原文结论**：「调用方可将 oracle 侧修订轮三项遗留全部记为**复审确认闭合**，并按既定流程收尾。本判定仅确认上述三处 arch 档改动闭合，不构成实现验证结论。」
- **字节证据**：本轮审阅字节 = oracle 第 2 轮字节 + 上述 3 处机械改动 + 各篇元数据「审稿报告」指针行；**回代验证**（还原指针行与 3 处机械改动）4/4 精确回到 oracle 第 2 轮哈希（ADR-002 `3ebff5ea…`、ADR-003 `829d8a09…`、ADR-004 `5ea06d20…`、ADR-005 `a9bc1c2e…`）⇒ 决策正文自第 2 轮以来零改动。谓词真源本轮未改（`499a9ae9…`），§1/§3 字节未变的可复算证明见 `ADR-knowledge-003-*-revision-review.md` §9。
