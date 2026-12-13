# ADR-design-008 审稿报告

## 意图检查点

- 意图来源：ADR-009 条件 6 的 (b) 半边与 ADR-010 §1 的过滤义务都缺落点；用户指定「切 architect 先写 008」。
- 范围边界继承既有 ADR：只裁决披露载体与一致性判据；闸门条件在 009、物化在 010、目录在 011。
- 审查域：其他审查。
- **顺序**：本轮**oracle 先行**（修正 ADR-010 首发包给 critic 的顺序错误）。

## 起草阶段的实测取证

| 结论 | 证据 |
|---|---|
| `CHOICE.info_snapshot_hash` 是自由字符串 ⇒ 「看到什么」不可校验 | `graph.schema.json` CHOICE 分支 |
| `snapshot_frozen` 事件已有路径与 hash 字段但无结构 | `design-e2e-patch-protocol.md:66` |
| 源方案快照布局 `snapshots/G1.json` | `设计编译器架构方案.md:354` |

## oracle 第 1 轮

判定：`REJECT`。方向（双路径 + 双向判谎）被肯定，但 v1 有五条硬缺陷：

| # | finding | 处置（v2） |
|---|---|---|
| **F1** | `E_conflicts` 带 `strength=hard` 与「非 EXT」两个过滤器，叠加双向相等 ⇒ 把「应当披露」写成「**禁止披露**」：软 REQ 冲突一出现就 FAIL；EXT 支撑项被剔除 ⇒ ADR-009 条件 6(d)（最高严重度阻断）永远不可达。**且这与 ADR-010 v4 刚修好的 CB5 方向相反**——我在两个文档里对同一谓词取了反 | 改为**全量披露 + `verdict` 分级**（`blocked_ext / soft_only / hard_confirm`）：`verdict` 决定能否确认，`confirmed_conflicts[]` 决定有没有确认；与 I13 **期望集同源**，不可能再互相矛盾。AC3/AC4 分别验软、硬、EXT 三支 |
| **F2** | 披露绑到 per-gate，而 009 条件 6 与 `info_snapshot_hash` 是 per-CHOICE；`case:283-292` 的 C-002 是 GATE1 已决且削弱 hard REQ 的唯一真实正例 ⇒ 要么重复问用户要么判漏披露；且 I14 若不激活于 G1，最该验的样本落在激活域外 | 事件增 `covers[]`，I14 按 CHOICE 的 `info_snapshot_hash` 定位责任事件；**I14 激活于 G1/G2/S7**；AC6 用 C-002 做正例 |
| **F3** | 只判四元组存在性，不判披露文本 ⇒ 冲突列全但 `consequence` 被软化，一路绿灯 | 新增 §4：`disclosed[]` 的 `label/difference/consequence` 必须逐字等于 ADR-010 §2 派生结果（零成本判据）；`goal`/`top3` 显式标 `advisory` 且声明 I14 不覆盖，**撤回「一切可校验」的超额宣称** |
| **F4** | 独立快照文件是第四类落点 + 新 schema + 新 CLI 参数，撞 011 边界与 010「零新增」承诺；且 `validate.py:25-36` 会**无条件装载** `schema/` 下所有 schema，破坏「不传新参数行为逐字节不变」；**更根本：它与我自己的 010 选项 F（确认不入图、直读台账）构成双源矛盾** | 整体换路线 **F′**：披露进台账 `gate_decision.disclosed[]`，快照文件降为渲染缓存；零新增 schema/落点/参数（AC9 显式验收）；选项表补 F′ 并保留 A 作为被废弃的 v1 |
| **F5** | 以 `graph_hash` 作失效锚 ⇒ S5 任何写图都让 G2 快照永久作废，用户被反复要求确认，或实现方被迫违反 AC6 | 改 `expected_hash = h(E_disclose ∪ E_unselect)`：语义未变只重渲染、不重确认；变了才 rev+1 并作废旧确认（AC7 双向验证） |
| 其余 | `E_unselect` 会因被取代的历史候选单调增长；三份并行的条件 4 定义无权威；`issued_by != kernel` 是自报自证；AC7「五份夹具字节不变」与 010 change 0 直接冲突；**选项 E 的否决理由与 010 立场不一致**（010 不以「改 schema」为否决理由），真正理由是自报字段 + 同树同源导致 I14 自证 | 分别处置：`superseded` 谓词（AC8）；§6 声明 `E_unselect` 唯一权威、009 条件 4 委托引用；AC1 拒绝条件改为「被 kernel 签发的事件引用」；AC9 改为「除 010 change 0 外不改夹具」；E 的理由改写（结论不变） |
| 诚实性 | 全库**不存在「EXT 支撑的 REQ」**（`case2` 的 EXT-001 只 obligates 到 D-007，无 REQ derives 自 D-007）⇒ AC4 当前无夹具 | AC4 标为「**待夹具**」，不计入已通过，并写进已知限制——此前我把 AC1–AC7 一律写成可验，属超额宣称 |

## critic 第 1 轮

判定：`REJECT`，`mergeable: no`，`scope_exceeded: false`。

**F4 判「闭合」、F5「基本闭合」、F1「方向闭合」、F2「部分闭合」、F3「未真正闭合」**，并新增 5 个 BLOCKER。

| # | finding | 处置（v3） |
|---|---|---|
| **B1** | `verdict` 三级用 `∪` 书写，未定义互斥优先级 ⇒ 「软 ∧ EXT 支撑」组合下 AC3 与 AC4 **同时不可满足**；且 008 的 `verdict` 轴（EXT × 强度）与 009 的 `basis` 白名单轴（强度 × basis）**正交**，v2 那句「`verdict` 决定能不能确认」等于用披露轴裁决确认轴 | 改为 **first-match 优先级** `blocked > soft > hard`；AC3 限定「软**且非** EXT 支撑」；新增 AC11 专验该组合；§2 明确「`verdict` 必要不充分，能否确认仍由 009 白名单裁决」 |
| **B2** | I14 说「出现在**其 `info_snapshot_hash` 指向的那次事件**」，但 v2 的事件形状里**根本没有事件级 hash** ⇒ 目标事件不可解析，I14 只能被跳过（恒真）；`covers[]` 不被任何判据消费（是摆设）；「字段同构」与自身示例矛盾；`expected_hash` 作失效锚却无重指规则 ⇒ 旧事件作废后 CHOICE 仍指向它 | 引入**事件级 `snapshot_hash` 作为绑定键**并写成规范句；新增 `covers[]` 双向一致性判据；澄清两表**共享四元组键但非同构**；补 rev 递增时的 `info_snapshot_hash` 重指规则（并把该字段登记为内核可写，进 §9）；AC2 明确去重集合口径 |
| **B3** | AC5 的保真基准是「等于 010 §2 派生值」，而 010 的派生只作用于**架构选型题**、其 `impact[]` 恒空 ⇒ **永不进入 `E_disclose`** ⇒ AC5 在真实披露集合上是**空集判据（恒真）**；v2 的示例行恰好举了一个永不出现的架构形态 | 拆两条基准：**价值层题**比图内 `options[chosen]` 原文（这才是 `E_disclose` 的真实来源），**架构选型题**归 010 AC5、不由 I14 判；示例改用价值层形态；撤回「零成本即闭合」的超额表述 |
| **B4** | 009 条件 6(b) 说「**本次** gate snapshot」且条件 6 覆盖全部非 pending CHOICE，而 008 §3 说 C-002 由 G1 负责、G2 不必重列 ⇒ 对同一场景两条相反；v2 的同步指令未指明目标事件 ⇒ 照字面执行要么重复披露、要么闸门恒红 | §9 把 009 的 (b) 写成**可直接替换的完整句**（含 per-CHOICE 绑定与目标事件定位） |
| **B5** | §8 打算宣称「D1 已由本文解」，但 v2 全文没有「推荐」二字、从未裁决 D1 ⇒ 执行后 ADR-001 留下**假闭合**；且 D9 在 ADR-001 里归 009，改挂 008 与登记表冲突 | 新增 §7 **正面裁决 D1**（G1 不展示推荐，理由与台账字段即展示契约）；§9 明确 D9 仍归 009 |
| **S1（事实错误）** | 我写的「全库不存在 EXT 支撑的 REQ」是错的 | **已自验并更正**：`case3` R-004、`case4` R-005 确为 EXT 支撑的 hard REQ；正确表述是「不存在『已选选项削弱 EXT-REQ』的组合」。并额外查出：全库唯一 `undermine` 只有 `case` C-002→hard R-002 ⇒ **AC3 同样无夹具**（此点 oracle 与 critic 均未提，是我自己补的） |
| 其余 S2–S8 | AC1 缺绑定键与 `render_hash`；reopen 路径对锚的影响未写；`superseded` 无图侧载体；`--stage` 枚举无 G1/G2 ⇒ I14 在 G1 无处执行；`renders/` 会新增目录类别；全库无任何 `events.jsonl` ⇒ 多条 AC 依赖台账 | v3 逐一处置：AC1 补字段；§5 补 reopen 行；`superseded` 标 `advisory`；§9 要求 010 扩展 stage 取值；渲染缓存改落**已登记的** `diagnostics/renders/`；**AC3/AC4/AC6 显式标注「待夹具」且不得计入已通过** |

## 预算与状态

- 已用：oracle 1 轮（REJECT ⇒ v2）；critic 1 轮（REJECT，5 BLOCKER ⇒ v3）。
- critic 预算剩余 1 轮；oracle 复审额度未动（若继续，应先走 oracle 复审而非再加 critic）。
- §9 同步清单 6 项均未执行。
- **本文暴露的模式**：v1→v2→v3 每轮都发现「上一轮的修法自身不可执行」（过滤器方向、空集判据、缺失的绑定键），且三个文档对同一谓词各写一遍。已建议在 critic 结论后**把共享谓词抽为单一真源文档**，否则第 9 份 ADR 仍会重犯。
- ADR Status: `Draft`；change 0 与 change A 维持 `blocked`。
