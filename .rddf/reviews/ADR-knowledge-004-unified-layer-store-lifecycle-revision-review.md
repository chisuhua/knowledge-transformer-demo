# 修订轮审稿报告 · ADR-knowledge-004-unified-layer-store-lifecycle

## 1. 结论与版本指纹

- **受审对象**：`docs/adr/ADR-knowledge-004-unified-layer-store-lifecycle.md`
- **审稿档位**：`arch`（修订单元，继承第 1 轮）
- **当前 Status**：`Draft`（按用户要求保留；转 `Proposed`/`Accepted` 需另获用户决定）
- **本轮性质**：**修订轮**——用户逐项拍板 4 项决策后，把第 1 轮 critic 留下的 SHOULD_FIX/NIT 在正文里闭合。
- **oracle 轮次**：第 1 轮 `判定: REJECT`（5 项 BLOCKER）→ 第 2 轮（闭合轮）`判定: REJECT`（**B5 已闭合**；B4 正文已闭合、缺 1 条定向 AC）→ 第 2 轮遗留项已按其给出的替换文字落盘；**第 3 轮（极窄闭合确认轮，用户批准的超额例外）`判定: APPROVE`——三项全部闭合**（留痕见 §7 与文末）。
- **critic 轮次**：修订单元第 1 轮 `# 审查结论：APPROVE` / `mergeable: yes` / `scope_exceeded: false` / 零 BLOCKER / 零新增 SHOULD_FIX（2 条 NITS）。
- **版本指纹与审稿后差异证明**：
  - critic（修订单元第 1 轮）所审字节 SHA-256：`38d49c3036dc0fe30314f1935574b2cb884954b790ad25427f582c92d9715009`
  - 当前落盘 SHA-256：`5bd646c33cbb551b6dd3ab3a68594dcdc83e188cb3a7b18c488ad5814af3562a`
  - **回代验证**：仅还原元数据 `审稿报告` 指针行后，SHA-256 = `38d49c30…`，与 critic 所审字节**完全一致**（`True`）⇒ 审稿后**决策正文零改动**。
  - 修订前（第 1 轮 critic 所审）基线 SHA-256：`18e91c4f987477fe6c2a6f6da252c078a6df63608a434e045329995923c65562`。

## 2. 意图检查点与用户裁决记录

- **意图来源**：用户要求在多个 design 编译运行之间复用领域知识库与世界知识，并明确「PoC 的存储、生命周期与证书模型由本组 ADR-002～005 规定」；因此本篇是**最小实验合同**，不是 research 合同的子集实现——本轮把「与 research 存储合同的完整差异集」写全，是这一意图的直接落实。
- **本篇涉及的 4 项用户裁决**：①`world_conflict` 选选项 a ⇒ 影响本篇「冲突登记是 run 内对象、**不建 Store 目录**」的落点与 Store 差异集；③ADR-011 留痕不改 011（对 `poc/` 目录由 ADR-002 承接）；④审查预算（修订轮 oracle ≤2 / critic ≤2）。
- **architect 的一处自主裁决（已被 oracle 第 2 轮确认为成立）**：B2 的「冲突登记持久化范围」按用户已批准范围的最窄实现取「**仅 run 内治理登记，不扩 Store 合同**」。oracle 第 2 轮原文确认：「『仅 run 内、不跨 run 继承』的最窄处置成立，**无需再次用户裁决**」「Store 差异表仍逐项覆盖 research §3.1 的 **12 个目录**」。

## 3. oracle 第 1 轮 BLOCKER → 本篇闭合情况

| BLOCKER | oracle 第 1 轮原判要点 | 本篇闭合动作 | oracle 第 2 轮复核结论 |
|---|---|---|---|
| **B4** `current_view` 投影依赖漏治理记录 | 目录名称已列全，但「当前有效视图只从 `claims/` 与 `turns/` 重算」**遗漏 `governance/`**（本篇 `:41` 用它计算 `effective_status`）⇒ 完整差异集在**目录名称**上完整、在**投影依赖**上不完整 | 差异表 `current_view/` 行改为「按 `view_version` 从 `claims/` + `turns/` + `governance/` 重算（`effective_status` 的投影依赖治理记录，故 `governance/` 不可漏）」 | **正文已闭合**；第 2 轮要求补一条定向 AC（`withdrawn/superseded` 的新视图/旧视图重放）⇒ 已按其给出的文字落盘（见下） |
| **B5** `required_support` 无可执行语义 | 12 键封闭只完成**语法**封闭，未完成**求值**封闭：`required_support` 取值含不参与数值序的 `conflicted/retracted`，且与 ADR-005 `allowed_grades` 的关系未定义 ⇒ 不同实现会产生不同硬门禁结果 | §三.2 改为**顶层键精确 12 个**（JSON Schema `additionalProperties:false`）+ `source_ref` 子结构封闭（`claim_id`/`world_ref` 互斥 `oneOf`）+ 原「selector/quantifier」「scope/condition」各自合并为**单一键** + **未知顶层键在 schema 阶段硬拒**（与「业务目标字段缺失 ⇒ `unknown`」显式二分）+ **`required_support` 首版恒为 `null`（保留字段形状、不参与求值）**，非 `null` 按结构化「不支持」错误在 schema 阶段拒绝；AC-MAP-3 补三条定向断言 | **已闭合**（首版恒 `null`、非 null 结构化不支持错误、明确不参与求值；支持强度仍唯一由 ADR-005 策略承担，不形成第二真源；未知键结构错误与业务 `unknown` 已区分，AC-MAP-3 三条断言均可机判） |
| **B2** 冲突登记无事实源 | 登记无处可写 | 决策四 run 目录结构补 **`derived/governance/world_conflicts.json`**（run 内治理登记，**不进 Store**、不建 Store 目录）；决策二差异表新增一行「PoC 新增的 world 冲突登记是 run 内对象」 | 机制与落点已闭合（与 ADR-003 联动） |
| **B1** / **B3** | 属 ADR-003 | 无 | — |

**oracle 第 2 轮对 B4 追加确认**：「`world/` 不应并入该行：`registry_version` 与 `view_version` 正交（`knowledge_store_spec.md:59-64`）；`sources/` 是源字节与锚点材料，不参与 `effective_status` 投影，也无需加入。」——本篇已按此保持 `current_view/` 行只含 `claims/` + `turns/` + `governance/`。

## 4. 本篇本轮修订清单（8 处）与第 1 轮 critic SHOULD_FIX 闭合对照

| # | 修订位置 | 内容 | 来源 |
|---|---|---|---|
| 1 | 决策二 | 新增**与 research `knowledge_store_spec.md` §3.1 存储合同的完整差异集**表（12 个 research 目录逐项：`claims` 同名；`edges`/`concepts`/`norms`/`inferred`/`current_view` **缺席**；`arguments` 裁剪至 run 内；`documents→sources` **改名**；`turns`/`governance`/`world`/`world_usage_log` 同名；PoC 另增 `proposals/`）＋一行「world 冲突登记是 run 内对象、不建 Store 目录、不跨 run 继承」 | critic SHOULD_FIX-1（含审稿报告未点出的 `current_view/`） |
| 2 | 决策二 | `current_view/` 行投影依赖补 `governance/` | oracle B4 |
| 3 | 决策三.2 | `RuleBinding` 改**顶层键精确 12 个**封闭 schema + `source_ref` 子结构封闭 + `selector`/`scope` 合并 + 未知顶层键 schema 阶段硬拒 vs 业务 `unknown` 二分 + `required_support` 首版恒 `null` | critic SHOULD_FIX-3 + oracle B5 |
| 4 | 决策一 | `governance/` 每条事件**显式绑定 `base_view_version` 与 `turn_id`**（与 `turns/` 外键一致） | critic NIT |
| 5 | 决策四 | run 目录结构补 `derived/governance/world_conflicts.json` | oracle B2 |
| 6 | 决策四.2 | quarantine 的 `loop_stop_reason` **写死恒为 `publishable_candidate_found`**（非该值进入 staging 属非法输入） | critic NIT |
| 7 | AC-MAP-1 / AC-MAP-7 | **时间轴消歧**：AC-MAP-1 限定「后续**新 run / 新读取消费事件**」，AC-MAP-7 限定「**已完成 run** 仅凭 run 内冻结快照离线重放」；AC-MAP-1 另加完整差异集断言 | critic SHOULD_FIX-2 |
| 8 | AC-MAP-2（末次落盘） | 补**治理投影定向断言（两个独立夹具）**：合法 `verified` 与合法 `withdrawn`/`superseded` 事件各自生成新 `view_version` ⇒ 新视图 `effective_status`/active 集合按规则变化、**旧 `view_version` 重放仍保持原有效状态与判定**，且治理事件**不改变** `registry_version` | oracle 第 2 轮遗留项 ② |

**第 1 轮 critic SHOULD_FIX 三项的闭合**：①Store 目录全量裁剪声明不完整 ⇒ 修订 #1（且比审稿报告更全：补上了审稿报告漏列的 `current_view/`）；②AC-MAP-1 vs AC-MAP-7 消歧 ⇒ 修订 #7；③`RuleBinding` 封闭键集 ⇒ 修订 #3。**critic NIT 三项**：治理记录绑 `base_view_version`/`turn_id` ⇒ 修订 #4；后果段补 ADR-002 §五.6 回滚单位引用 ⇒ 修订（见 §4 表外，本篇后果章「风险与缓解」新增一条）；quarantine `loop_stop_reason` 收紧 ⇒ 修订 #6。

## 5. critic 修订单元第 1 轮（第 1 轮 critic 所审字节 = `38d49c30…`）

```
profile: arch
# 审查结论：APPROVE
mergeable: yes
scope_exceeded: false
```

**BLOCKERS：无。** 与本篇直接相关的逐项核对（critic 原文要点）：

- **`RuleBinding` 12 键封闭**：12 个顶层键逐一数齐（`004:93-101`）；`required_support` 恒 `null` 的理由（避免与 ADR-005 `allowed_grades`/`require_all_document_leaves_verified` 形成第二支持强度真源）成立，且 **research specs 中不存在 `RuleBinding`/`required_support` 概念**（grep 全 research 目录零命中）⇒ 不构成对冻结合同的未登记偏离；「未知顶层键 schema 硬拒 vs 业务 `unknown`」的二分在 AC-MAP-3 有定向断言，无第二真源。
- **research Store §3.1 差异集**：research 恰 12 目录（`knowledge_store_spec.md:32-43`），本篇差异表 12 行逐项对应 + `proposals/` 与 run 内冲突登记两项新增，**无默默缩减**；`current_view/` 行补 `governance/` 投影依赖已闭合 oracle B4。
- **`world_conflict` 链路**：本篇 `:72,:113` 与 ADR-002/003/005 语义一致、无缝隙；不需新增 GatePolicy 冻结输入（索引随 `frozen_snapshot` 进入 `assessment_input_hash`）。
- **oracle 三处机械落盘均已到位**：本篇 AC-MAP-2 治理投影定向断言（`:157`）。
- **上一轮 SHOULD_FIX 全部处置到位**：目录全量差异、AC-MAP-1/7 时间轴消歧、RuleBinding 封闭键集、governance 外键、回滚引用、quarantine 常量写死。

**SHOULD_FIX：无新增。** **NITS（2 条，不阻断，均未修）**：`ADR-003:125` 的 `review_status` 取值域未写死；`ADR-002:49` 表格单元格信息密度偏高。

## 6. SHOULD_FIX / NITS 处置与遗留

- **第 1 轮 critic 的 3 项 SHOULD_FIX + 3 项 NIT 全部处置**（见 §4 对照表）。其中 NIT-1（`current_view/` 缺 `governance/`）在 oracle 第 2 轮被单独指出并已闭合。
- **遗留 NIT（critic 修订单元第 1 轮，落在 ADR-003 / ADR-002，不在本篇）**：见 `ADR-knowledge-003-*-revision-review.md` §6；按 NIT 纪律记入 notes，本轮不修。
- **本篇无新增未决点**；`AC 映射` 仍待 planner 立项后回填。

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

1. **未消解 world 冲突不跨 run 继承**（登记落 run 内 `derived/governance/world_conflicts.json`，不进 Store、不建 Store 目录）——触发条件：未消解冲突必须跨 run 继承并可被人工处置 ⇒ 须另立 ADR 扩展 Store 合同与审核队列。
2. **PoC Store 只是最小实验合同，不是 research 合同的子集实现**——`edges`/`concepts`/`norms`/`inferred`/`current_view` 均无独立顶层权威目录，相关产物为 run 派生对象。
3. **`required_support` 首版恒 `null`** —— 若将来确需该维度，须先定清它是「最低要求」还是「精确匹配」、以及与 ADR-005 `allowed_grades` 的优先级，并另立决策。
4. **AC 映射待 planner 立项后回填** change AC 编号。

## 9. 机械证据

- **本篇审稿后回代验证**：仅还原元数据 `审稿报告` 指针行后 SHA-256 = `38d49c30…`，与 critic 所审字节完全一致（`True`）。
- 当前落盘指纹：ADR-002 `af6dc56a…`、ADR-003 `0d457260…`、ADR-004 `b5d1b6e2…`、ADR-005 `0eeb5467…`、谓词真源 `499a9ae9…`（未变）。
- 谓词真源 §1/§3 字节未变的可复算证明见 `ADR-knowledge-003-*-revision-review.md` §9。
- 复现命令：`sha256sum docs/adr/ADR-knowledge-00{2,3,4,5}-*.md docs/architecture/unified-layer-poc-predicates.md`。

## 10. 相关文件

- 第 1 轮审稿报告：`.rddf/reviews/ADR-knowledge-004-unified-layer-store-lifecycle.md`（**字节未变，历史记录**）
- 本修订轮报告：`.rddf/reviews/ADR-knowledge-004-unified-layer-store-lifecycle-revision-review.md`
- 同组：`.rddf/reviews/ADR-knowledge-00{2,3,5}-*-revision-review.md`


## 附：oracle 第 3 轮（极窄闭合确认轮）判定留痕

- **轮次性质**：修订轮 oracle 额度（1 + 1 闭合预留）用尽后，经**用户 2026-12-24 显式批准**的一次超额例外，范围**仅限**核对 oracle 第 2 轮遗留的 3 处机械改动；不重开任何已放行内容（B1、B3、B5、三处低成本修正及其余均维持放行）。
- **判定行原文**：`判定: APPROVE`
- **核对的三处**：
  1. `ADR-knowledge-003` AC-MAP-8 第二个 `world_conflict` 反例（错误路径无 `AssessResult`；「恒 0 / 未求值」只在未命中索引的纯文档控制目标成功路径断言；无其它世界使用的夹具中断言仅登记冲突不产生 `world_usage_log`）；
  2. `ADR-knowledge-004` AC-MAP-2 治理投影定向断言（两个独立夹具：`verified` 与 `withdrawn`/`superseded`；新 `view_version` 生效、旧 `view_version` 重放保持原有效状态与判定；治理事件不改变 `registry_version`）；
  3. `ADR-knowledge-003` 交叉引用「ADR-004 决策一」→「ADR-004 决策四」。
- **oracle 原文结论**：「调用方可将 oracle 侧修订轮三项遗留全部记为**复审确认闭合**，并按既定流程收尾。本判定仅确认上述三处 arch 档改动闭合，不构成实现验证结论。」
- **字节证据**：本轮审阅字节 = oracle 第 2 轮字节 + 上述 3 处机械改动 + 各篇元数据「审稿报告」指针行；**回代验证**（还原指针行与 3 处机械改动）4/4 精确回到 oracle 第 2 轮哈希（ADR-002 `3ebff5ea…`、ADR-003 `829d8a09…`、ADR-004 `5ea06d20…`、ADR-005 `a9bc1c2e…`）⇒ 决策正文自第 2 轮以来零改动。谓词真源本轮未改（`499a9ae9…`），§1/§3 字节未变的可复算证明见 `ADR-knowledge-003-*-revision-review.md` §9。
