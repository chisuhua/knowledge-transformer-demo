# ADR-design-008 · 闸门披露：载体在台账，绑定按 CHOICE

## 元数据

| 项 | 值 |
|---|---|
| Status | **`Accepted`**（2026-12-23 转正批次：**现行第 4 版修订审稿已闭合（2026-12-22 批次：oracle×2 + critic×2，末轮 `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / 零 BLOCKER）**；**Verification 复选框按 2026-12-23 同步批次勾选 8/13（AC2 / AC6 / AC7 / AC8 / AC12 仍未勾，见 Verification 章）；Accepted = 决策生效，不等于本文 Verification 全通过**；转正清单的实现**除 §1 B2-重指 / §5 `snapshot_reanchored` 的生产编排接线外已补齐**（逐条证据见 `.rddf/reviews/ADR-design-008-verification-sync.md`；转正报告 `.rddf/reviews/ADR-design-008-acceptance-review.md` 保留原貌）。起草沿革：v1 独立快照文件、v2 的绑定键与保真基准均经复审否决；2026-12-15 记法澄清：§4 表与 AC5 的「取被选选项」改为按 `option_id == chosen`（非数组下标，取法见真源 P1）；2026-12-22 第 4 版：AC7 前件放宽（BL-11）、I14 缺失语义（BL-13/BL-17）、值层题字段判据扩至全部 CHOICE（BL-14）） |
| Date | 2026-12-13（**2026-12-15 记法澄清**；**2026-12-22 修订 BL-11/13/14/17**；**2026-12-23 转正**；**2026-12-23 Verification 同步批次**） |
| Author | architect session（本仓库） |
| Parent | `ADR-design-001`（D1 本文裁决、D9 归 009）、`ADR-design-009`（条件 4/6）、`ADR-design-010`（I13 同源） |
| 关联 change | **无独立 change**；被已归档 change `design-gate-machine`（2026-12-21，`56f19ae` / `831a673` / `85469ba`）与 `design-s7-release-gate`（2026-12-21，`b1cf323` / `337294f`）消费；**2026-12-23 同步批次所对应的实现由 6 个 builder 提交落地**（`f30ef4f` / `5f9be37` / `1a00271` / `fb66a2d` / `1e51faa` / `fee894c`，无独立 openspec change）⇒ 剩余缺口见「已知限制」 |
| AC 映射 | 本文 Verification 章 AC1–AC13 ↔ 落地 change 的 AC（**非一一对应、部分覆盖**；逐 AC 支撑证据见转正报告，勾选状态与逐条证据见同步报告）；change 级验收：`design-gate-machine` 18/18 pass、`design-s7-release-gate` 11/11 pass（**change 级 ≠ 本文 Verification 全通过**） |
| 审稿报告 | 起草 + 修订：`.rddf/reviews/ADR-design-008-gate-disclosure.md`；转正：`.rddf/reviews/ADR-design-008-acceptance-review.md`；Verification 同步：`.rddf/reviews/ADR-design-008-verification-sync.md` |
| 验收证据 | `.rddf/reviews/design-gate-machine-verify.md`（18/18 pass）、`.rddf/reviews/design-s7-release-gate-verify.md`（11/11 pass）—— 均为 change 级；**2026-12-23 同步批次的实现级验收**：`.rddf/reviews/adr-008-i14-gaps-verify.md`、`adr-008-ac13-fieldcheck-verify.md`、`adr-008-cond6b-rawdir-verify.md`、`adr-008-ac10-ac11-verify.md`、`adr-008-ac12-fixtures-verify.md`、`adr-008-b2-repoint-reanchor-verify.md` |
| 谓词真源 | `docs/architecture/design-e2e-predicates.md` — 本文涉及的判定式（`E_disclose` / `E_unselect` / `verdict`）**一律只引用编号 P1–P10，不重述定义式** |

## 背景与问题

`CHOICE.info_snapshot_hash` 是自由字符串 ⇒「用户看到了什么」不可校验。ADR-009 条件 6 的 (b) 半边与 ADR-010 §1「被过滤候选不得静默消失」都缺落点。

### 前两版废弃原因

- **v1（独立快照文件）**：`strength`/EXT 过滤器把「应当披露」变成「禁止披露」（与 010 v4 的 CB5 修法方向相反）；per-gate 与 per-CHOICE 绑定冲突；不判披露文本；新增第四类落点 + 新 schema + 新 CLI 参数，且与 010 选项 F「不入图」构成双源；`graph_hash` 作失效锚令闸门在 S5 写图后永久作废。
- **v2（台账承载）**：载体方向被接受（F4 闭合），但 `verdict` 未定义互斥优先级、I14 的**责任事件无法定位**（缺绑定键）、文本保真基准落在**永不进入期望集**的对象上（恒真）、与 009 条件 6(b) 的目标事件冲突、且 §8 打算宣称 D1 已解而正文从未裁决 D1。

### 本文实测更正（前一轮的错误前提）

| 断言 | 复测结果 |
|---|---|
| 「全库不存在 EXT 支撑的 REQ」 | **错**。`case3` R-004、`case4` R-005 按 `validate.py:360-361` 即 EXT 支撑，且均为 `hard` |
| 正确的缺口表述 | 全库**不存在「已选选项削弱 EXT 支撑 REQ」**的组合 ⇒ AC4 待夹具，但原因不是「没有 EXT 支撑 REQ」 |
| 额外发现 | 全库**唯一的 `undermine`** 是 `case` 的 C-002→R-002（hard）；不存在对软 REQ 或对 EXT-REQ 的削弱 ⇒ **AC3 与 AC4 同样待夹具** |

## 决策

披露记录进台账 `gate_decision.disclosed[]`；**绑定以 `snapshot_hash` 为键、按 CHOICE 定位责任事件**；披露集合**全量导出 + `verdict` 分级（first-match 优先级）**；文本保真按 CHOICE 类型分两条基准；失效锚用 `expected_hash`。

### 1. 事件结构（绑定键 = `snapshot_hash`）

```json
{"event":"gate_decision","gate":"G1","rev":1,
 "snapshot_hash":"sha256:s1","graph_hash":"sha256:g7","expected_hash":"sha256:e3",
 "covers":["C-001","C-002","C-003"],
 "disclosed":[
   {"choice":"C-002","chosen_option_id":"b","req":"R-002","effect":"undermine",
    "req_strength":"hard","ext_supported":false,"verdict":"hard_disclose",
    "label":"账单自动归类","difference":"全自动 vs 手动确认","consequence":"误归类需逐条回退"}],
 "unselectable":[],
 "confirmed_conflicts":[
   {"choice":"C-002","chosen_option_id":"b","req":"R-002","effect":"undermine",
    "ext_supported":false,"basis":"user_chosen","snapshot_hash":"sha256:s1"}],
 "render_ref":"diagnostics/renders/G1.rev1.md","render_hash":"sha256:r9"}
```

**绑定规则（规范句）**：

> `CHOICE.info_snapshot_hash == 某 gate_decision 的 snapshot_hash` ⇔ **该 CHOICE 的披露责任归该事件**。

三条配套判据：

- **B2-一致性**：`covers[] == { c | c.info_snapshot_hash == 本事件 snapshot_hash 且 c.status ≠ pending }`，双向相等 ⇒ 事件宣称覆盖了没覆盖的 CHOICE、或 CHOICE 指向了不覆盖它的事件，都能被发现（v2 的 `covers[]` 不被任何判据消费，是摆设）；**求值时点 = 事件签发时 / 该 `seq` 历史图态**（台账 append-only，不用终态图反查旧事件 `covers`；`covers` 的绑定集构成见真源 **P10**，偏离 **D30**）；
- **B2-同构澄清**：`disclosed[]` 与 `confirmed_conflicts[]** **共享键 `{choice, chosen_option_id, req, effect}`**，但**不是同构**——`basis`/`ext_supported(用于准入)` 只属于确认记录，`verdict`/披露文本只属于披露记录。v2 写「字段同构」是错的；
- **B2-重指**：`rev` 递增（`expected_hash` 变化）时，内核**必须**把本事件绑定的 CHOICE（= 本事件 `kernel_writes` 写 `chosen/status` 者 ∪ `Invalidated(c)` 者，见真源 **P10**）的 `info_snapshot_hash` 改写为新事件的 `snapshot_hash`（未受影响者保留旧指针与旧确认）；因此 `info_snapshot_hash` 需登记为**内核可写**字段（进 §8 同步 ADR-001 约束 3 与 patch-protocol §3）。
- **集合口径**：I14 两侧均按四元组**去重后取集合**比较（非多重集），重复行不产生额外义务。

### 2. 披露集合与 `verdict`（first-match，互斥）

**决策**：披露**全量导出 + `verdict` 分级**。期望集**不按 `strength`、不按 EXT 支撑过滤**——过滤会把「应当披露」变成「禁止披露」（v1 的 F1 即此缺陷）；分级必须 **first-match 互斥**（用 `∪` 并列会让「软 ∧ EXT 支撑」同时命中两级）。

**判定式真源**：`docs/architecture/design-e2e-predicates.md` **P1**（`E_disclose`）与 **P3**（`verdict`）—— 本文不保留副本。

- 与 ADR-010 I13 **期望集同源**（同一 `E_disclose`），仅判据不同：I13 判「有没有确认」，I14 判「有没有披露」；
- **`verdict` 是必要不充分条件**：`verdict` 只决定该条**必须被披露**，能否被确认仍由 **P4**（`basis` 白名单）裁决。两轴正交，v2 那句「`verdict` 决定能不能确认」是错的；
- `blocked_disclose` 项**必须出现**且**不得被任何确认引用** ⇒ 闸门必红、用户必须改选（兑现 ADR-009 条件 6(d) 的可达性；v2 把它剔出期望集，等于让这条阻断永久不可达）。

### 3. I14

```
I14 通过 ⇔ 对每个 status ≠ pending 的 CHOICE c：
   ① c.info_snapshot_hash 存在且指向一条 gate_decision 事件   # 缺失 / 空 / 悬空 ⇒ FAIL（不得静默 skipped）
   ② c.chosen 在 c.options[].option_id 中恰好命中一个 option   # 悬空 / 多义 ⇒ FAIL（不得静默跳过）
   设 ev = c.info_snapshot_hash 指向的 gate_decision 事件
   设 G = ev.snapshot_hash 绑定的快照图（求值图锚点见真源 P2）
   则 set(ev.disclosed 的 {choice, option_id, req, effect})
     == E_disclose(c)                        # 双向：漏则隐瞒，多则虚构
∧ set(ev.unselectable 投影) == π_o(E_unselect(G)) # 候选域 = G 内的 OPTION 节点集合
∧ ev.covers 满足 §1 的一致性判据   # 按事件签发时 / 该 seq 历史图态校验（P10）
```

（`E_disclose` = **P1**；`E_unselect` = **P2**。两者定义与**求值图 `G` 的指派**均见 `docs/architecture/design-e2e-predicates.md`，本文不保留副本。）

> ⚠️ **缺失语义统一口径（2026-12-22，BL-13 / BL-17 闭合）**：**优先级** —— 全局输入不可用（**台账文件不存在 / 不可读**）⇒ I14 整体记 `skipped`（发布链按 blocker 处理，**不可判定 ≠ 通过**）；**一旦进入逐题求值**，①② 与「事件快照图不可重建」是**无条件 FAIL**——既不是 `skipped`，也不是「期望集为空 ⇒ 双向相等恒真」。
> - **① 覆盖全部非 pending CHOICE（不因「值层题」豁免）**：`I12⑨` 只管架构题侧的同名前置，不做值层题的豁免。
> - **② 是真源 P1「`chosen` 命中唯一性（悬空）」行的消费点**：`chosen` 悬空时 `E_disclose(c)` 会**静默为空**，若不设本条，双向比较会把它判成「期望空 == 实际空 = 通过」（静默假绿）。
> - **快照图不可重建（事件粒度）**：`info_snapshot_hash` 指向**存在**的 `gate_decision` 事件、但该事件快照图无法由 `events.jsonl` + `raw/` 重建 ⇒ **按事件粒度**归到绑定该事件的 CHOICE ⇒ **FAIL**（与 ① 同语义）；**不**因单个事件重建失败而令 I14 整体退化 `skipped`（整体 `skipped` 只适用于台账文件不存在 / 不可读）。**时序限定**：本条适用于**重建义务生效后**；生效前按 §6 整体 `skipped`。

> ⚠️ **「候选域」不再有独立含义**：v2 写的「`ev 声明的候选域`」二义（是 `options[]`？还是事件字段？），而 `options[]` 在偏离 **D24** 之后**恒等于** `OPTION` 全集 ⇒ 该措辞会把披露期望集裁成与题内候选绑定、从而与被阻断候选必须进清单的义务互斥。现统一取「**快照图 `G` 内的 `OPTION` 节点集合**」，不新增事件字段（保住 AC9 的零新增面）。
> ⚠️ **求值图必须是 `ev` 自己的快照图**，不得用当前图：`rejected_in` 在 S5 生成后，当前图上的 `E_unselect` 即为空 ⇒ I14 会把已披露的不可选项判成「多则虚构」（不可发布的假红），或反向把义务判成真空（假绿）。指派见真源 P2（偏离 **D24**）。

激活：**G1、G2、S7 复跑**。`--stage` 取值集合需扩展出 `G1/G2`（v2 沿用 010 的 `S0..S7`，使 G1 无处执行），已进 §8（= 现 §9 同步清单的历史引用）。⚠️ 2026-12-23 转正注：G1/G2/S7 现已接入（`validate_stage` 支持 G1/G2/S7）。

### 4. 文本保真：两条基准（v2 只有一条且恒真）

| CHOICE 类型 | 判据 |
|---|---|
| **价值层题**（`option_id ∉ OPTION.id`，即 `E_disclose` 的真实来源） | `disclosed[]` 的 `label/difference/consequence` 必须**逐字等于图内** **`option_id == chosen` 的那个 option** 的同名字段（取法见真源 `docs/architecture/design-e2e-predicates.md` **P1**「取选项的方式」行；⚠️ **不是**数组下标） |
| **架构选型题**（满足 **P7** 定义 D，`impact[]` 恒空 ⇒ 不产生 `E_disclose` 行） | 其候选文本按 **010 §2 派生规则**校验，归 010 的 AC5，**不由 I14 判** |

v2 把保真基准写成「等于 010 §2 派生值」，而 010 的派生只作用于架构选型题、其 `impact[]` 恒空 ⇒ 该基准在 `E_disclose` 上**是空集判据、恒真**，且示例行恰好举了一个永不出现的架构形态。v3 拆成两条，示例改用价值层形态。

`goal`、`top3_guess_risks` 显式标 **`advisory`**：无图侧来源，I14 不覆盖。本文只主张「冲突条目与其文本保真可判」，不主张「用户看到的一切可判」。

### 4.1 值层题题面字段的判据（BL-14 闭合）

架构选型题 C 类字段（`question` / `recommendation.reason` / `recommendation.flip_condition` / `decider` / `beneficiary` / `proxy_note`）的形态与准入判据由 `ADR-design-010` §2.1（I12⑦⑧ / AC11）规定，原先**作用域限满足 P7 的 CHOICE**。值层题（五份夹具实测 **12 道**）的同名字段无内容判据。本文裁决：**把该组判据的「形态 + 主体准入」部分扩到全部 CHOICE（值层题与架构选型题同口径）**：

- `question` / `recommendation.reason` / `recommendation.flip_condition`：`strip() != ""`；不含未解析占位符（`\{[^}]*\}` 无残留）；文中出现的 `O-\d{3}` / `SH-\d{3}` / `V-\d{3}` / `N-\d{3}` 字面量必须存在；
- `decider` / `beneficiary` ∈ `SH.id`；`decider` 的 SH `can_express == true`；
- `decider != beneficiary` ⇒ `proxy_note.strip() != ""`（已由 I9 对全部 CHOICE 判定，保持）；
- **不推广** `proxy_note` 的 **id 引用子句**（必须引用受益人的 `V-*`/`N-*` id）：既有 6 条非空值层题 `proxy_note`（`case2:292/338/384`、`case3:300/346`、`case4:396`）不含任何 id ⇒ 全局化会判红既有节点 ⇒ 该子句**维持 P7 作用域**（既有节点迁移归另一 change；`AC-C0-8` 的禁令只约束 `design-adr010-carrier` 那个已归档 change 的提交窗口，不是永久禁止）；
- **语义正确性**仍标 `advisory`（沿用 `ADR-design-010` §2.1 对 C 类的口径 —— 判据只到形态 + 引用 + 准入，不保语义正确；不得读成「不受任何判据约束」）；
- **实测**：既有 12 道值层题的上述形态 + 准入判据 **12/12 通过**（非空/无占位符/引用存在；`decider`/`beneficiary` ∈ `SH.id` 且 `can_express == true`；`decider != beneficiary` 的 6 道均有非空 `proxy_note`）⇒ 不破坏夹具；
- **同步**：`ADR-design-010` §2.1 / I12⑦⑧ / AC11 的「作用域限满足 P7」措辞已按本裁决同步（2026-12-22）。

### 5. 失效锚

```
expected_hash = h( set(E_disclose) ∪ set(E_unselect(G = 本事件的快照图)) )
```

（`E_disclose` = **P1**；`E_unselect` = **P2**；定义与**求值图 `G` 的指派**见 `docs/architecture/design-e2e-predicates.md`。⚠️ 求值图**固定为本事件自己的快照图**，不是当前图（偏离 **D24**）：`rejected_in` 在 S5 生成后按当前图求值即为空，会使本锚点在正常推进时静默归零。）

| 变化 | 后果 |
|---|---|
| `graph_hash` 变、`expected_hash` 不变 | 仅重渲染 + 台账追加 `snapshot_reanchored`；**不重确认** |
| `expected_hash` 变 | `rev` 递增 + 按 §1 重指 `info_snapshot_hash` + **仅 `Invalidated(c)`（真源 **P10**，偏离 **D30**）的 CHOICE 确认作废并重确认**（未受影响者保留旧确认） |
| reopen 走真源 P6 路径 (ii)（移除 `assesses` 边 + 补 `rejected_in`） | **新快照**里被取代候选已有 `rejected_in` ⇒ `E_unselect(新快照)` 相对**旧事件**的取值收缩 ⇒ `expected_hash` 变 ⇒ **只重确认受影响的 CHOICE**（按 `Invalidated(c)`，见 **P10**），G1 已决且语义未变者不重问。⚠️ 收缩来自「新旧快照不同」，**不是**「同一事件在两个时点求值得到两个答案」——后者会让 `expected_hash` 随时间漂移、AC7 无法成立 |

### 6. `E_unselect` 的时效与权威

**唯一权威定义见 `docs/architecture/design-e2e-predicates.md` P2**（含阶段相对性说明：`rejected_in` 边在 **S5** 才生成 ⇒ G2 阶段「o 未被 `rejected_in`」子句恒真）。

**权威归属**：P2 是 `E_unselect` 的**唯一**权威处；ADR-009 条件 4 与 `design-e2e-stage-validation.md` 对应条目**均为委托引用**（此前并存三份并行定义，本批已收敛为一处）。

**求值图与重建义务（偏离 D24 的配套）**：本文所有 `E_unselect` 的求值对象**一律是该事件自己的快照图**，取值口径由真源 P2 的「求值图 `G`」行给出，本文不复述。由此产生一条**新增的可执行义务**：S7 复跑 I14 与重算 `expected_hash` 时，校验器必须能仅凭 `events.jsonl` + `raw/` **重建出该历史快照图**（ADR-011 §3 只承诺「一个 run 目录自包含」，未承诺可重建任意中间态）。该义务的执行属 change `design-gate-machine`；在其落地前，本文 I14 与 AC7 **不可判**，只能记 `skipped`（不得按「已生效」计入发布判据）。⚠️ 2026-12-23 转正注：`design-gate-machine` 已于 2026-12-21 归档，快照重建模块及 inline-ops 主路径已落地（`workflow-transformer/design/snapshot.py`）；**2026-12-23 同步批次补记**：`raw_dir` 路径已在 I14 / G2 / 激活子集 / 发布门调用处接通（`evaluate_i14` / `evaluate_g2` / `activation_subset` / `release_gate` 接受 `raw_dir`，`validate_stage` 由 events 路径推导）。

`superseded` 标志**无图侧载体**（`supersedes` 边是 ADR→ADR）⇒ 显式标为 **`advisory`**：I14 不核验其真值，「仅出现一次」按事件行数判定。v2 把它当可校验字段，属超额宣称。

### 7. D1 裁决（本文正文裁决，不再口头转交）

**G1 展示面不含推荐**：`gate_decision(gate=G1).disclosed[*]` 无 `recommendation` 字段；G2 事件才允许携带。理由：推荐由 S4 Evaluator 生成，G1 在其之前；且台账事件字段集本身即为展示契约，无需另立文件。
D9（条件 6 是新增要求）归属仍为 **ADR-009**，本文不接管。

### 8. 渲染与校验分离

- 渲染器为**词汇中立**的 JSON→Markdown 通用渲染（只读键序，不识别域语义），落 `compiler/kernel/`；域相关部分以 `.json` 布局数据置于 `compiler/domains/design/`（满足 011 AC2(iii)/AC6）；
- 渲染缓存落 **`compiler/runs/<run_id>/diagnostics/renders/`**——复用已登记的第三类落点，**不新增顶层类别**；
- 校验器读台账 + 图，从不读 Markdown；缓存被手改不影响判定，`render_hash` 不符仅令缓存作废。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| **F′. 台账即披露载体（选定）** | 采纳 | 零新增 schema 文件/落点类别/CLI 参数；append-only 免费给不可变性；与 010 选项 F 同构 |
| A. 独立 JSON 快照文件 | 废弃 | 与台账双源（010 已否决过同类）；新增第四类落点、新 schema 文件；且 `validate.py:25-36` 会无条件装载 `schema/` 下所有文件，破坏 010「不传新参数行为逐字节不变」的承诺 |
| B. Markdown 文本匹配 | 否决 | 违反 009 的双路径原则 |
| C. 复用 `arch-doc.json` | 否决 | 终态投影，且污染 `stage_view` 边界；但它提醒了正确纪律：新落点必须像 D16 那样登记（v3 已按此处理） |
| D. 维持现状（自由 hash） | 否决 | 不可校验 |
| E. 披露写进 CHOICE 节点 | 否决（**理由修正**） | 真实理由不是「要改 schema」（010 对 schema 增量持开放态度），而是：①「用户看到过什么」进事实源即自报字段；② 期望集与披露同树同源 ⇒ **I14 自证**，双路径原则当场失效 |

## 后果 / 代价

**正面**

- 「用户看到过什么」从自由字符串 `info_snapshot_hash` 变为可校验的台账披露记录：绑定（`snapshot_hash`）、`covers[]` 一致性、期望集双向相等（I14）与文本逐字保真各有判据；append-only 台账免费提供不可变性。
- 披露全量导出 + `verdict` first-match 分级 ⇒ 不再因按 `strength` / EXT 支撑过滤而把「应当披露」变成「禁止披露」；`blocked_disclose` 必现且不得被确认引用，阻断路径可达。
- 谓词真源单点引用（`docs/architecture/design-e2e-predicates.md` 的 P1 / P2 / P3 / P10，本文不保留副本）。

**负面（代价）**

- `gate_decision` 事件增六个必填字段（`snapshot_hash` / `covers[]` / `disclosed[]` / `unselectable[]` / `expected_hash` / `rev`；存在 `render_ref` 时另加 `render_hash` 必填）；`CHOICE.info_snapshot_hash` 须登记为内核可写字段（同步 ADR-001 约束 3 与 patch-protocol §3）。
- **快照重建义务**：S7 复跑 I14 与重算 `expected_hash` 须仅凭 `events.jsonl` + `raw/` 重建任意历史快照图（`workflow-transformer/design/snapshot.py` 落地）；重建义务生效前 I14 只能记 `skipped`。
- 判据面扩大：I14 逐题求值六条子句、`--stage` 取值扩到 `G1/G2/S7`、渲染缓存落 `compiler/runs/<run_id>/diagnostics/renders/`（`render_hash` 不符只令缓存作废）；值层题题面字段判据扩到全部 CHOICE，而 `proxy_note` 的 id 引用子句不推广（既有 6 条值层题 `proxy_note` 不含 id）⇒ 作用域**不对称**。
- 6 处同批原子同步（`ADR-design-001` / `009` / `010` / `011`、`design-e2e-patch-protocol`、`design-e2e-stage-validation`，见 §9）；漏一处即出现两套口径。
- 产物双轨：判定只读台账 + 图（从不读 Markdown），但展示面另需词汇中立渲染器 + 声明式布局（`compiler/kernel/render.py` / `domains/design/render_layout.json`）⇒ 两份产物的同步维护成本。

**风险与缓解**

- 把「全 `pass`」读成「用户看到的一切可判」⇒ 明确不覆盖面：`goal` / `top3_guess_risks` / `superseded` 为 `advisory`，值层题题面字段的语义正确性亦不判（§4.1 / §已知限制）。
- 快照重建失败被静默 `skipped` 吞掉 ⇒ 逐题求值阶段 ① ② 与事件级重建失败一律 FAIL（不得降级）；只有「台账文件不存在 / 不可读」整体 `skipped`（不可判定 ≠ 通过）。
- 真实台账缺失使 AC3/AC4/AC6 仅由合成夹具覆盖 ⇒ 不得把「真实台账轨迹已验证」计入任何结论（见「已知限制」）。
- 实现落后于判据（AC12 文件缺失分支实现更严；§1 B2-重指 / §5 `snapshot_reanchored` 缺生产编排入口）⇒ 以 Verification 章勾选口径与「已知限制」为准，不因合成覆盖而勾选。
- 披露写进 CHOICE 节点会造成同树同源的 I14 自证 ⇒ 选项对比表 E 行已否决该形态，载体固定为 append-only 台账。

## Verification（可勾选验收判据）

> **勾选口径（2026-12-23 同步批次）**：`[x]` = 该判据的**当前实现满足**且**有持久断言载体**（合成夹具的正例 / 反例矩阵亦计入）；`[ ]` = **尚未同时证明「全部子句的实现满足」与「持久断言载体」**（逐条注明缺哪一句）。**真实台账轨迹（`events.jsonl`）缺失是跨 AC 的共同残留**，在各条内单列 ⇒ **合成覆盖 ≠ 真实台账取证**。逐条证据（提交 / 测试名 / 回归数）见 `.rddf/reviews/ADR-design-008-verification-sync.md`。

- [x] **AC1** 每条 `gate_decision` 必含 `snapshot_hash`、`covers[]`、`disclosed[]`、`unselectable[]`、`expected_hash`、`rev`，且 `render_hash` 在存在 `render_ref` 时必填；缺任一 ⇒ 闸门不得判通过。✓ 2026-12-23 落地：`_gate_decision_field_violations` 六字段强校验 + `render_ref` ⇒ `render_hash` 必填 ⇒ `I14_EVENT_FIELDS`（反例 2 条：缺 `rev` / 缺 `render_hash`）。
- [ ] **AC2** I14 双向（**去重集合**口径）：漏披露、多披露各 FAIL；`covers[]` 与 `info_snapshot_hash` 指向不一致 ⇒ FAIL（v2 无此判据，绑定形同虚设）。⚠ **部分**：I14 集合双向相等已实现（`I14_DISCLOSURE_MISMATCH`），**漏披露**与 **`covers[]` 不一致**已直测；**「多披露 / 未知 choice」仍无直测**（实现为集合相等、结构上可判，缺持久断言载体）⇒ 不勾。
- [x] **AC3** 软 REQ 冲突必须披露且 `verdict=soft_disclose`。✓ 2026-12-23 合成夹具覆盖 **verdict 判定路径的完整闭环**（软 REQ + **已选**选项 undermine ⇒ `soft_disclose` + I14 / I13 通过）。⚠ **残留**：五份主夹具仍无「已选选项削弱软 REQ」正例；**台账侧仍无含 `gate_decision` 事件的真实 `events.jsonl` 轨迹**（合成覆盖 ≠ 真实台账取证）。
- [x] **AC4** EXT 支撑冲突必须披露、`verdict=blocked_disclose`、且被确认引用时 I13 FAIL。✓ 2026-12-23 合成夹具覆盖（EXT 支撑 ⇒ `blocked_disclose` + I14 通过 + I13 `I13_BASIS_REJECTED`）。⚠ **残留**：五份主夹具仍无该正例；**台账侧仍无含 `gate_decision` 事件的真实 `events.jsonl` 轨迹**。
- [x] **AC5** 价值层题：`disclosed[]` 文本逐字等于图内 **`option_id == chosen` 的那个 option** 的同名字段（取法见真源 **P1**「取选项的方式」行；⚠️ **不是**数组下标 —— `chosen` 是选项 id 字符串；改一个字 ⇒ FAIL）；架构选型题的派生校验归 010 AC5，不由 I14 判。✓ 2026-12-23 落地：I14 内对**价值层题**逐字比对 `label` / `difference` / `consequence` ⇒ `I14_TEXT_MISMATCH`（含反例）。
- [ ] **AC6** `case` 的 C-002（GATE1 已决、削弱 hard R-002）由 G1 事件满足 I14；G2 事件不含它 ⇒ 不判漏披露。**图侧已可验**；⚠ **部分**：跨闸绑定机制（CHOICE 的 `info_snapshot_hash` 指向 G1 事件 ⇒ G2 事件不含它不判漏披露）已由**合成台账夹具**覆盖（G1 事件承担 C-002；反例把 C-002 指到 G2 事件 ⇒ 判漏披露）；但**判据指定的 `case` C-002／`GATE1` 结构未取证**（合成夹具未装载 `case/graph.json`，其合成 C-002 不带 `deadline_stage="GATE1"`），**真实 `events.jsonl` 轨迹亦缺** ⇒ 不勾。
- [ ] **AC7** 失效锚（**可证伪的两次求值**）：设 `G0` / `G1` 为纯 S5 的前后图、`Gs` 为原 G2 事件快照图 ⇒ 断言 `h(E_disclose 在 G0 时点图上的取值 ∪ E_unselect(Gs)) == h(E_disclose 在 G1 时点图上的取值 ∪ E_unselect(Gs))`（`E_disclose` 的求值时点见真源 **P1「求值时点」行**——按该时点当前图；P10 的求值图行只覆盖 reopen 签发新事件时；`E_unselect` 恒按事件快照图 `Gs`）。**反例**：把 `E_unselect` 误用 `G1`（当前图）必须红 ⇒ 证明快照锚定生效；改一条 `impact.effect`（被选选项的 `undermine` 集合、或 P10 所管字段发生变化）⇒ `rev` 递增且**仅 `Invalidated(c)`（P10）**需重确认；改**未选选项**或 `support ↔ neutral` 不得触发 `rev`。⚠️ 「只是新增节点」的旧前件在真实 S5 恒不适用（S5 必同时新增边）⇒ 空判据（BL-11）。⚠ **部分**：§5 的两条路径已接线并直测（仅 `graph_hash` 变 ⇒ 只重锚、不重确认；`expected_hash` 变 ⇒ `rev` 递增且**只重指 `Invalidated(c)`**，重指后 I14 端到端通过）；**「两次求值主等式」与「改未选选项 / `support ↔ neutral` 不得触发 `rev`」仍无直测** ⇒ 不勾。
- [ ] **AC8** reopen 走 `remove_edge + rejected_in` 路径时，被取代候选退出 `E_unselect`，不因历史累积 FAIL；`superseded` 仅作 advisory。⚠ **部分**：`rejected_in` 后**当前图** `E_unselect` 清空、**快照口径**不变已有 D24 测试；**reopen 完整轨迹**（被取代候选退出不可选清单、不因历史累积 FAIL）**无直测**；`superseded` 无图侧载体（advisory，I14 明确不核验其真值）⇒ 不勾。
- [x] **AC9** 零新增面：不新增 schema 文件、顶层落点类别或 CLI 参数（`--stage` 取值扩展不算新增参数）；`graph.schema.json` 与五份 `graph.json` 除 010 change 0 外字节不变。✓ 2026-12-23 复核：`compiler/fixtures/SHA256SUMS` **7/7 OK**（五份 `graph.json` + 两份 `graph.schema.json` 字节未变）；未新增 schema 文件 / 顶层落点类别 / CLI 参数（`render_layout.json` = §8 规定的**声明式布局数据**、非 schema；渲染缓存落**已登记**的 `diagnostics/renders/` 子路径）。
- [x] **AC10** 渲染器词汇中立（源码无 `CHOICE`/`REQ`/`OPTION` 字面量）；手改 Markdown 不影响判定。✓ 2026-12-23 落地：`compiler/kernel/render.py`（词汇中立渲染器，AST 扫描守卫 + 反例自检）+ `compiler/domains/design/render_layout.json`（声明式布局）+ `diagnostics/renders/` 缓存（手改 / 缺失 / `render_hash` 不符**只令缓存作废**，判定不变）。
- [x] **AC11** `verdict` 三级 first-match 唯一确定：构造「软 ∧ EXT 支撑」的组合 ⇒ 必须得 `blocked_disclose`，且 AC3 的断言不适用于该行（v2 在此组合下 AC3/AC4 互斥）。✓ 2026-12-23 落地：`verdict()` 三级 first-match 直测（软∧EXT ⇒ `blocked_disclose` 正例 + 写成 `soft` 的反例）+ I14 按 P3 重算比对 `disclosed[].verdict` ⇒ `I14_VERDICT_MISMATCH`。
- [ ] **AC12** 缺失语义（§3 ①②，BL-13/BL-17）：**优先级** = 全局输入不可用（**台账文件不存在 / 不可读**；「事件快照图不可重建」按**事件粒度** ⇒ FAIL，见本条后半句与 §3 注）⇒ I14 记 `skipped`（发布链按 blocker 处理）；**一旦进入逐题求值**，①② 失败 ⇒ **FAIL**（禁止降级为 skipped）。非 pending CHOICE 缺 `info_snapshot_hash`（缺失 / 空串 / 悬空指向不存在事件）、指向**存在**的事件但**快照图不可重建**、或 `chosen` 在 `options[].option_id` 中**零命中 / 双命中** ⇒ **I14 FAIL**（快照图不可重建按事件粒度 ⇒ 不退化整体 skipped；**重建义务生效前**按 §6 整体 skipped —— ⚠ 该义务已随 `design-gate-machine` 于 2026-12-21 生效，本半句为历史口径）；值层题与架构选型题**同口径**。**合成反例矩阵**（值层题与架构题各覆盖）：缺字段 / 空串 / 悬空 hash / 事件存在但快照图不可重建 / `chosen` 零命中 / `chosen` 双命中 / `pending` 对照例（`pending` 不判）⇒ 各行必须红/绿对应（不得只靠五份夹具全绿自证）。⚠ **部分**：合成反例矩阵逐行红绿对应（含「`events=None` / `[]` ⇒ `skipped`」行）；但**「台账文件不存在 / 不可读 ⇒ I14 记 `skipped`」这一文件入口子句未闭合** —— 实测（2026-12-23）：**文件缺失** ⇒ G1 / G2 直接抛 `FileNotFoundError`（不落 I14 `skipped`）、S7 返回结构化 FAIL `EVENTS_FILE_MISSING`（`releasable=false`）；**文件存在但为空 / 截断** ⇒ 解析为「无事件」⇒ I14 记 `skipped`（`no_events_ledger`，与判据一致）⇒ **仅「文件缺失」分支未对齐**（实现更严，见「已知限制」）⇒ 不勾。
- [x] **AC13** 值层题题面字段判据（§4.1，BL-14 闭合）：**值层题**（非满足 P7 的 CHOICE）同样判——`question` / `recommendation.reason` / `recommendation.flip_condition` 非空、无未解析占位符（`\{[^}]*\}`）、文中出现的 `O-\d{3}`/`SH-\d{3}`/`V-\d{3}`/`N-\d{3}` 字面量必须存在；`decider` / `beneficiary` ∈ `SH.id` 且 `decider` 的 SH `can_express == true`。**例外**：`proxy_note` 的 **id 引用子句**维持 P7 作用域（既有 6 条非空值层题 `proxy_note` 不含 id）。**反例自检**：值层题 `question` 空串 / 未解析占位符 / 引用不存在 id / `decider` 不在 `SH.id` / `can_express=false` 的 decider ⇒ 各必须红。语义正确性标 `advisory`（同 `ADR-design-010` §2.1 对架构题 C 类的先例）。✓ 2026-12-23 落地：`evaluate_i12` 遍历**全部 CHOICE**（不以架构题 `hits` 作总开关）+ 定向反例（红因必须是 `I12_SHAPE` / `I12_SUBJECT`）。

## 9. 同批原子同步清单

| 文件 | 改动（可直接替换的完整句） | 角色 | 状态 |
|---|---|---|---|
| `ADR-design-001` | D1 归属改为「已由 ADR-008 §7 裁决」；D9 保持归 009；约束 3 增「`CHOICE.info_snapshot_hash` 为内核可写（重指时）」；未决项行去掉「008 未起草」；约束 8 注明渲染缓存复用 `diagnostics/` 子路径、无新类别 | architect | **本批已完成** |
| `ADR-design-009` | 条件 6 的 (b) 整句替换为：**「该冲突项出现在 `CHOICE.info_snapshot_hash` 所指向的 `gate_decision` 事件的 `disclosed[]` 中，且该四元组与图侧 `E_disclose` 去重集合相等（定义见 `docs/architecture/design-e2e-predicates.md` P1，判定与绑定见 ADR-008 §1/§3）」**；条件 4 的期望集改为**委托引用** `E_unselect`（唯一权威见 **P2**）；决策一激活表增 I12/I13/I14 行（表体见 **P5.2**）；AC6 的激活子集字段须含 I12/I13/I14 | architect | **本批已完成** |
| `ADR-design-010` | §5 的 `--stage` 取值集合扩展出 `G1/G2`；§4 注明「I13 与 I14 期望集同源（`E_disclose`），分别判确认与披露」；已知限制的 `verdict`/`basis` 分工引用本文 §2 | architect | **本批已完成** |
| `ADR-design-011` | §1 的 run 目录清单补 `diagnostics/renders/` 子路径说明（不新增顶层类别）；§5 的 `SHA256SUMS` 不增来源；§6/AC7 计数随 §6 表行数更新（9→10，并登记「共享谓词真源」行） | architect | **本批已完成** |
| `design-e2e-patch-protocol` | §4 `gate_decision` 事件结构按本文 §1 更新（新增 `snapshot_hash`/`covers[]`/`disclosed[]`/`unselectable[]`/`expected_hash`/`rev`）；`snapshot_frozen` 改为可选的渲染缓存登记；事件名用 `snapshot_reanchored` | architect | **本批已完成** |
| `design-e2e-stage-validation` | §3.6 与 §4 条件 6 的 (b) 升级为 I14（删除「hash 等式降级」口径）；GATE 行增「签发披露事件并回填 `info_snapshot_hash`」；`E_unselect` 改委托 | architect | **本批已完成**（§3.5/§3.6/§4 的判定式一并改为引用 **P1–P6**） |

⚠️ **2026-12-23 Verification 同步批次的跨文件同步**（本表登记的是**转正批次**的同步项；下述属**另一批次**，不改上表行）：`ADR-design-009` 硬前置行 + 已知限制、`ADR-design-010` 三态表 + 已知限制两处、`design-e2e-stage-validation.md` **§3.6 与 §4（条件 6 行）** —— 原「实现仍按降级口径」的陈述因条件 6(b) 正式口径落地（`1a00271`）而失效，均已改写为「已按正式口径 + 实现指针」。

## 已知限制

- **AC3/AC4/AC6 的台账侧仍无真实轨迹**（2026-12-23 同步批次口径；2026-12-25 措辞精确化）：全库**不存在含 `gate_decision` 事件的真实 `events.jsonl` 台账** —— `git ls-files` 中的 `events.jsonl` 仅 3 份，均在 `examples/design-e2e/evidence/vertical-slice-20261220/` 下（该目录共 54 个已入库文件），且每份的 `gate_decision` 事件数为 0 ⇒ 这三条**只由合成夹具覆盖**（合成覆盖 ≠ 真实台账取证；**AC6 的判据指定对象 `case` C-002／`GATE1` 本身亦未取证**，故 AC6 未勾选）；五份主夹具亦仍无「已选选项削弱软 REQ / EXT 支撑 REQ」的正例。**真实台账夹具补齐前，不得把「真实台账轨迹已验证」计入任何结论**（「已通过」的现行口径见 Verification 章勾选口径；v1/v2 都曾把它们当可验项列出，属超额宣称）。
- **转正清单的实现状态（2026-12-23 同步批次）**：转正报告所列未落实现**除 §1 B2-重指 / §5 `snapshot_reanchored` 的生产编排接线外，本仓可落地实现与合成夹具已补齐** —— I14② `chosen` 唯一命中、AC5 价值层题披露文本逐字保真、§4.1 / AC13 值层题 C 类字段判据、AC10 披露渲染器、AC11 `verdict` 消费、`gate_decision` 字段完整性强校验（含 `render_hash` 必填）、`unselectable[]` 在 I14 路径核验、AC12 合成反例矩阵、AC3/AC4/AC6 合成夹具（逐条证据见 `.rddf/reviews/ADR-design-008-verification-sync.md`）⇒ **判据覆盖状态以 Verification 章为准**（本批勾选 8/13）。⚠️ **B2 / `snapshot_reanchored` 只到「签发方契约面 + 内核签发面」**：本仓**无生产 `gate_decision` 签发 / 编排入口**（`GateMachine.decide(payload=…)` 是内核签发面），已交付 `snapshot_change_plan` / `record_snapshot_change`（给 rev / covers / repoint_writes）与 `GateMachine.record_snapshot_reanchored`；**调用方接入（runner / 签发编排）仍缺** ⇒ 该路径**无端到端生产取证**。
- **仍未闭合的五条判据**（Verification 章不勾选者）：**AC2** 的「多披露 / 未知 choice」；**AC6** 的「`case` C-002／`GATE1` 专项断言」（跨闸绑定机制已由合成夹具测，判据指定对象未取证）；**AC7** 的「两次求值主等式」与「改未选选项 / `support ↔ neutral` 不得触发 `rev`」；**AC8** 的「reopen 完整轨迹（被取代候选退出不可选清单、不因历史累积 FAIL）」；**AC12** 的「台账文件不存在 / 不可读 ⇒ I14 记 `skipped`」文件入口子句 —— 实现侧除该文件入口外已满足，缺持久断言载体（AC12 另见下一条的判据 / 实现差异）。
- **AC12 文件入口子句与当前实现存在差异**（2026-12-23 同步批次**实测**）：判据写「台账文件不存在 / 不可读 ⇒ I14 整体记 `skipped`（发布链按 blocker 处理）」；实测（`validate_stage`，台账文件 **缺失 / 为空 / 截断** 三态 × **G1 / G2 / S7**）—— **文件缺失**：G1 / G2 抛 `FileNotFoundError`（**不落** I14 `skipped`）、S7 返回结构化 FAIL `EVENTS_FILE_MISSING`（`releasable=false`，**符合「不可判定 ≠ 通过」**）；**文件存在但为空 / 截断**：解析为「无事件」（截断行只产 warning）⇒ I14 记 `skipped`（`no_events_ledger`，**与判据一致**）；谓词级「`events=None` / `[]` ⇒ `skipped`」已直测。⇒ **仅「文件缺失」分支未对齐（实现更严）**，口径统一另立批次处理，本批只记录不裁决。
- `advisory` 字段（`goal`、`top3_guess_risks`、`superseded`）无图侧载体、不可校验，I14 明确不覆盖；§4.1 值层题题面字段的**语义正确性**同样未机判（其形态 + 引用 + 准入判据见 §4.1 / AC13，**不得**读成不受任何判据约束）。
- 本文只裁决披露载体、绑定、`verdict` 与 G1 是否展示推荐；G2 展示面的其余视觉形态、Markdown 模板样式不在范围。
- EXT 支撑链的权威算法沿用 `validate.py:360-361`（`obligates` → `derives` 反查），本文不重定义。⚠️ 2026-12-23 转正注：该行号为起草时点引用；现图侧重算在 `workflow-transformer/design/gate_predicates.py` 的 `ext_supported`，全量 I8 检查在 `validate.py`。
