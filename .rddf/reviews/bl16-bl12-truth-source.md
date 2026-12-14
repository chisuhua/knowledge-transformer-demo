# BL-16 + BL-12 · 共享真源澄清批次 · 审稿报告

> 产出者：architect session（审查者 oracle / critic **一律只读**，本文件由 architect 誊写）
> 日期：2026-12-15
> 审查对象：五份文档的一批**澄清性修订**（`ADR-design-010` 第 6 版、`design-e2e-predicates.md`、`ADR-design-008`、`ADR-design-001` D21、`design-e2e-patch-protocol` §3）
> 审稿档位：**arch**

## 一、意图检查点

| 项 | 处置 |
|---|---|
| 意图陈述（可判定） | 把**两个已登记的缺口**补成**可执行规格**，且**不改任何决策方向**：① **BL-16** = `ADR-010` §2 的 `difference` 派生规则有**两处未写死**（集合元素的**连接符**；**`+` / `-` 各装哪一侧**——「相对推荐项的集合差」只写了基准）⇒ 写死两点 + 登记**黄金样例**；② **BL-12** = 真源 **P1** 的定义式写 `o = c.options[c.chosen]`，而 `c.chosen` 是**选项 id 字符串** ⇒ 改为按 **`option_id` 匹配** |
| 范围边界 | 不裁决 P2/P2c/P7/P9；不动 ADR-008/009/012 的内容；不实现 `design-e2e-runtime`；不裁决插件交付规格 ADR；不碰 BL-13/BL-14 |
| 意图是否只有用户知道 | **否**（两处缺口都是 roadmap 已登记的 BL 行，且用户 2026-12-15 明确指示「BL-16 + BL-12（architect 同批）」） |
| 歧义 / slop / 边界情况是否已枚举 | 初稿有 ⇒ **oracle 先审 1 轮**（判定 BLOCK），其产出作材料进 critic 输入 |
| 审查域 | `其他审查`（本仓文档，不涉 `~/.config/opencode/**` 治理面） |

## 二、实测证据（可复核）

| 判据 | 结果 |
|---|---|
| **BL-12 的 bug 影响面** | 旧式（把 `chosen` 当数组下标）在五份夹具的 **17 道带 `recommendation` 的 CHOICE（值层 12 + 架构 5）上全部落空** ⇒ `E_disclose` 恒空 ⇒ I14 / I13 的期望集恒空（**静默真空**）；改按 `option_id` 匹配后 **17/17 命中** |
| **行为增量** | `case` 的 `C-002`（`chosen='b'`）的被选选项带 **1 条 `undermine`（`R-002`）** ⇒ 修正后期望集**不再恒空** ⇒ 该增量已在真源登记为**黄金样例行**（可证伪） |
| **BL-16 的黄金样例** | 五份夹具的 **45 个派生值**（15 × `label` / `difference` / `consequence`）按写死后的规则重算 ⇒ **45/45 逐字节相等** |
| **守卫** | `compiler/tests` **87 全绿**（含真源守卫 G-a/G-b/G-h/G-i、「禁写集必须真的存在于真源」反向自检、文档表格列数守卫）；`design/tests` 88、`plan/tests` 21、`exec/tests` 16 全绿；`sha256sum -c` 6/6 |
| **真源唯一性** | 派生规则只出现在夹具与测试替身里；P1 定义式只出现在真源（G-a 守着）⇒ 本批**未制造第二份真源** |

## 三、oracle 判定与处置（判定行原文）

**判定行（原文）**：`判定: REJECT（调用方口径：BLOCK）——BLOCKER-1：BL-16 写死后 `options[].difference` 在 §1 ① 无合法值可写（基准属 ②、schema `minLength:2` 禁空串占位、③ 不回填）⇒ 45 个黄金样例不可复现；最小闭合 = 把该派生移到 ③ 与 `default_if_silent` 同批由内核回填并写明占位期 `skipped`。`

oracle 的核心发现：**BL-16 把基准钉死后，§1 的三步序列自相矛盾** —— ① 内核写派生 `options[]` 时 `recommendation` 还不存在（属 ②）⇒ `difference` ① 不可派生；而 `difference` 在 schema 里 `minLength ≥ 2` ⇒ **空串占位非法**（`question`/`default_if_silent`/`decider`/`beneficiary` 无 minLength，故那四个可空串占位）；③ 只回填 `default_if_silent` ⇒ **重评换推荐时全部 `options[].difference` 过期**，而 AC5 要求夹具逐字节等于规则输出 ⇒ ⇒ **45 个黄金样例在任何合规实现下不可复现**。oracle 并指出：这一矛盾**在 v6 之前就存在**（基准=推荐项早已隐含在规则里），v6 只是把「含混」变成「可证伪」。

| # | oracle 的发现 | 处置 | 闭合位置 |
|---|---|---|---|
| **BLOCKER-1**（可执行性） | `difference` 在 ① 无合法值可写 | ✅ 闭合：把**依赖 `recommendation.option` 的派生从 ① 移到 ③** —— ① 只写 `option_id`/`label`/`consequence` + `difference` 的**占位串 `"待派生"`**（须过 `minLength ≥ 2`，**不适用空串占位**），占位期 **AC5 的 difference 半边记 `skipped`**（与 ⑥⑦⑧ 同级），③ 由内核 `set_field` 与 `default_if_silent` **同批**回填**全部** `options[].difference`，并把「重评时 ③ 必须与 ② 同批重抄」扩为「③ 回填 `default_if_silent` **与全部 `options[].difference`**」。**不改决策方向**（写者仍是内核、仍属 D21/D25 的 A 类），只把派生**时点**写进已存在的三步序列 ⇒ 同批同步 ADR-010 §1 / patch 协议 §3 / ADR-001 D21 | ADR-010 §1（①/③/中间态规则）、patch 协议 §3（①/③/重评/中间态）、ADR-001 D21 |
| SHOULD-1 | 排序口径仍二义：「字典序」在 45 个值里至少 4 个只在 **Unicode 码位序**下成立 | ✅ 闭合：§2 ② 改为「**Unicode 码位升序**（等价 Python 默认 `sorted()` / UTF-8 字节序；**不做** locale / 拼音 / 大小写 / 空白归一）」；ADR-001 D21 的摘要层口径一并对齐 | ADR-010 §2；ADR-001 D21 |
| SHOULD-2 | **可照抄的下标副本仍在引用方**（ADR-008 §4 表与 AC5 的 `options[chosen]`，且 AC5 不引 P1 ⇒ 照抄者看不到真源） | ✅ 闭合：ADR-008 §4 表与 AC5 的记法改为「图内 **`option_id == chosen` 的那个 option**（取法见真源 **P1**『取选项的方式』行；⚠️ 不是数组下标）」；真源 §1 总表的「主要引用方」列补 `008 §4/AC5`；真源新增「取选项的方式」理由行 | ADR-008 §4 / AC5；真源 §1 总表 / §2 |
| SHOULD-3 | 台账未闭合（roadmap 的 BL-12 / BL-16 行、change-0 `tasks.md`、handoff 文档仍把 BL-12 列为待修） | ⚠️ **登记并移交**（architect **不可写** roadmap（归 planner / rdd-planner owns），`openspec/changes/*/tasks.md` 归 rdd-builder）⇒ 清单见 §五 | §五 移交清单 |
| SHOULD-4 | AC 三态自洽：AC5 整条标 `[已可判]`，与「实现落地前不得声称已机器验证」矛盾；Date 行停在 v5 | ✅ 闭合：三态表新增 `[待实现:design-e2e-runtime]` 行（**AC5 的 `difference` 半边**），`[已可判]` 行改为含 AC5 的 `label`/`consequence` 半边；Date 行补「v6 澄清 2026-12-15」 | ADR-010 三态表 / Date |
| SHOULD-5 | P1 修正暴露的**相邻真空**未登记：`chosen ∉ options[].option_id` ⇒ P1 恒空且无判据拦（证据 `validate.py:360-362`、I12③ 限 P7） | ⚠️ **登记为 BL-17，不在本批裁决**（按 BL-13/BL-14 先例；裁决越界到 ADR-008/实现侧）⇒ 见 §五 | §五 移交清单 |
| NITS | ① 头部「D1–D28」去掉数字或加守卫 ② §1 总表 P1 行补 008 §4/AC5 ③ 「下标语义 ⇒ 恒空」措辞 ④ 元素**原样输出** ⑤ ⑤ 的输出是**整值** ⑥ 作用域：只呈现两维，第三维 `data_ownership` 归 P9 ⑦ 更正「带 `recommendation` 的 CHOICE 数，实测 12」 | ✅ 全闭合：① 头部改为「偏离登记表」（去数字，避开下一次过期）② 已补 ③ 改为「⇒ 报错（类型错误）或恒空，视实现」（与 roadmap 原话一致）④⑤⑥ 已写入 §2 的 ⑧⑤⑨ ⑦ 改为「值层 12（另有 5 道架构题同样带 `recommendation`，合计 17）」 | ADR-010 §2 / Date / §2.1；真源头部 / §1 总表 / §2 |
| 答复① | P1 修正**不需**登记 D 条目（`ADR-001:42` 的偏离表登记的是「对源方案的偏离」，而 P1 的 id/下标是**本仓机制文档自己的记法 bug**；既有实现 `validate.py:361` **已按 id 匹配**；D9 的方向是「必须披露」而非「恒空」）⇒ 属 §12.4 的「恢复既有定义」 | ✅ 采纳；但 oracle 同时要求「**行为增量必须可证伪地登记**」⇒ 已在真源 P1 增**黄金样例行**（`case` `C-002` / `b` / `R-002` / `undermine` + 修正前 17/17 落空、修正后 17/17 命中），并列入 §五 台账句 | 真源 §2 黄金样例行；§五 |
| 答复④ | ADR-010 第 6 版澄清**合规**（与 ADR-011 转 Accepted 后仍被跨 ADR 同步改写的先例一致）；v6 两处均不重开 S1–S4 | ✅ 采纳（Status 单元格已注 v6；Date 行已补；S1–S4 未动） | ADR-010 元数据 |
| 答复⑤ | 顺手修正头部指针**可接受**（一行事实修正、无判据影响） | ✅ 采纳（但按 NIT① 改为**去数字**，以免 D29 落地即第三次过期） | 真源头部 |

## 四、critic 判定与处置

**判定行（原文）**：`profile: arch` / `# 审查结论：APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: true`

critic 的关键复核（**未采信本批结论、独立重算**）：① oracle BLOCKER-1 **已闭合** —— 三处真源同形自洽（ADR-010 §1 / 协议 §3 / D21），占位串 `"待派生"` 合法（schema `minLength:2`、无 pattern）；② **45 个派生值逐条重算逐字节相符**（`sample:558` 的 `+[SQLite FTS, 事务写入]` 与 `sample:565` 的 `+[增量导出, 本地静态服务]` 是**判别性样例**：码位序与拼音序给出相反结果 ⇒ ② 的「码位序」不是事后拟合）；③ 无 BLOCKER。

### 4.1 逐条处置

| # | critic 的发现 | 处置 |
|---|---|---|
| **S1** 占位哨兵无「发布门」与「哨兵声明」 | ✅ 修：§1 ① 与 §2 ⑤ 加**哨兵声明**（`"待派生"` 出现即 = 占位期）；§6 缺失语义表**增一行**「S5/S7 存在 `options[].difference == "待派生"` ⇒ FAIL（物化未完成）⇒ 回 S4 物化，**不 reopen G2**」；占位期 AC5 的 difference 半边记 `skipped`（与 ⑥⑦⑧ 同级） |
| **S2** §2 ①「两段」二义 + 「某维度完全相同」形态未写死 | ✅ 修：§2 ① 补「**两个维度段恒定输出**；某维度与推荐项完全相同时仍输出 `Δ<dim>: +[] -[]`」 |
| **S3** ③ 的 op 形状未定义（数组元素寻址无约定 ⇒ 整数组替换会被鉴权拒） | ✅ 修：协议 §3 写死 `field: "options[<option_id>].difference"`、**一个信封内 N 个 op**、**鉴权按去下标的路径模板匹配**、**不得用整数组替换** |
| **S4** ADR-010 `:51` 残留「① 派生四字段 / ③ 只回填 `default_if_silent`」 | ✅ 修：改为「③ 回填 `default_if_silent` **与全部 `options[].difference`**」 |
| **S5** D21 与 §1 不完全同形（没说 ① 时 `difference` 是什么值） | ✅ 修：D21 括注补「① 只写**占位串 `"待派生"`**（schema `minLength ≥ 2` ⇒ 不可空串）」 |
| **S6** Status 对 v6 的描述与实际改动面不符 | ✅ 修：Status 的 v6 子句**枚举实际改动面**（§1 三步序列 / §2 ⑥–⑩ + 码位序 / AC5 + 三态表 / §6 发布门 / 黄金样例 / 跨文档同步 008·001·真源）⇒ **未新增 §8 表行**（S1 签批判据写死「上表 15 行」，增行会连带改动计数与 ADR-011 AC7） |
| **S7** ADR-008 的版本/日期留痕未同步 | ✅ 修：Status 补「2026-12-15 记法澄清」、Date 补日期 |
| **S8** 三态表漏 **AC11**（且「每条必须落在其中一格」自述被破） | ✅ 修：AC11 进 `[已可判]` 行；AC 映射行改「AC2–AC11」 |
| **S9** 真源自身仍用 `options[chosen]` 旧记法（⇒ G-j 守卫会先在真源自身红） | ✅ 修：真源 `:64` 改为「按 `option_id = chosen` 取到的那个 option」；§11 **新增 G-j 规格行**（禁 `options[c.chosen]` + 禁引用方 `options[chosen]`；并注明**实现前须先清掉旧记法**（本批已清）+ **真源内的三处说明性提及须列入守卫白名单**）⇒ **规格归 architect（已写）、实现归 builder（§11 归属规则）** |
| **S10** 登记项账面未闭合 | ✅ 闭合（architect-owned 行由 architect 闭合）：roadmap **BL-12**、**BL-16** 已标 ✅ + 行为增量句；**新增 BL-17**（值层题 `chosen ∉ options[].option_id` ⇒ P1 恒空且无判据拦）与 **BL-18**（① 的空串占位清单含内核无权写的三字段 ⇒ ① 信封会被鉴权拒，v5 既有）。其余（`tasks.md:68`、handoff `:107`、测试替身的两条 `difference` 串）**移交 builder**（见 §五） |
| **S11** ① 的空串占位清单含内核**无权写**的三字段（v5 既有） | ⚠️ **登记为 BL-18**（critic 判为 v5 既有、不阻断本批两个目标 ⇒ 不在本批返工） |
| **NIT** 协议 ① 多一个反引号 | ✅ 修（并顺带补哨兵标注） |
| **NIT** 「三态」标题而表已 4 行 | ✅ 修：加「『三态』= 三类标签；行数可多于三类（`[待实现:*]` 按 owner 拆行）——本表 4 行 = 3 类」 |
| **判据缺口 1** 黄金样例 45/45 是人工核对 ⇒ 自证形态 | ✅ 已诚实标注（AC5 的 difference 半边归 `[待实现:design-e2e-runtime]`）⇒ 无需再改 |
| **判据缺口 2** 「17/17 命中」的口径歧义（易被读成 `E_disclose` 有 17 行） | ✅ 修：真源黄金样例行补「『命中』= **选项取回命中** ⇒ **`E_disclose` 的行数仍 = 1**」 |
| **判据缺口 3** 「重评」没有可判触发点 | ✅ 修：ADR-010 §1 ③ 与协议 §3 写实触发点（§6 的 `ARCH_RECOMMENDATION_VIOLATED` / `ARCH_SUBJECT_UNDERIVABLE` ⇒ 回 **S4 EVALUATE**） |
| **判据缺口 4** 「恢复既有定义」的举证偏弱（只有事后行为证据） | ✅ 修：真源补**先行文本证据**（ADR-008 §1 事件样例 + 其 AC6 + 既有实现 `validate.py:361`） |

### 4.2 残留扫描（critic 的验证建议，已实跑）

- `grep -rn "options\[chosen\]\|options\[c\.chosen\]" docs/` ⇒ 仅命中真源的**说明性提及**（§1 总表 P1 行、§2「取选项的方式」行、§11 的 G-j 行）⇒ `:64` 已 0 命中 ✓
- `grep -rn "派生四字段" docs/` ⇒ **0 命中** ✓
- `python3 -m unittest discover -s compiler/tests` ⇒ **87 全绿** ✓

### 4.3 关于 `scope_exceeded: true` 的处置

critic 判 scope 超出的四项（S10 的登记项 / S11 / S8）中：**architect-owned 的 roadmap 行**（BL-12 / BL-16）**本批一并写掉**（其 owner 列即 architect ⇒ 属本 architect 批次的写集）；**新增 BL-17 / BL-18** 按 BL-13/BL-14 先例登记（owner = architect）；**planner-owned 的行（BL-3 / BL-5 / BL-7 / BL-10 / BL-11）与 builder-owned 的三处**（`tasks.md:68`、handoff `:107`、测试替身）**移交**，见 §五。⇒ 未改 roadmap 的结构与 planner 的任何行。

## 五、移交清单（本 architect 批次**不可写**的部分）

| 项 | 归属 | 内容 |
|---|---|---|
| roadmap **BL-12** 行闭合 | **✅ 本 architect 批次已闭**（该行 owner = architect） | 已标 ✅ + 行为增量句（修正前 17/17 落空 ⇒ 期望集恒空；修正后取回命中 17/17 而 `E_disclose` 行数仍 = 1）+ 「不占 D 条目」的文本证据 |
| roadmap **BL-16** 行闭合 | **✅ 本 architect 批次已闭**（该行 owner = architect） | 已标 ✅（§2 补 ⑥–⑩ + 码位序 + §1 派生移到 ③ + §6 哨兵发布门 + 黄金样例 45/45；**机器载体仍属 `design-e2e-runtime`**） |
| roadmap **新增 BL-17** | **✅ 本 architect 批次已登记**（owner = architect，按 BL-13/BL-14 先例） | 值层题 `chosen ∉ options[].option_id` ⇒ P1 恒空且无判据拦（证据 `validate.py:360-362`；I12③ 限 P7）⇒ 登记不裁决 |
| 真源机械守卫 **G-j** 的**实现** | **builder**（`compiler/tests/test_predicate_source.py` 属 builder 写集，architect 不可写） | **规格已写**（真源 §11 的 G-j 行）；实现须含反例自检（照 `test_predicate_source.py:217-222` 的「禁写集必须真的存在于真源」反向自检形态）⇒ ⚠️ **须把真源内的三处说明性提及（§1 总表 P1 行 / §2「取选项的方式」行 / §11 的 G-j 行）列入白名单**，否则守卫先在真源自身红 |
| `openspec/changes/design-adr010-carrier/tasks.md:68` 与 `.rddf/handoffs/2026-12-14-change0-implementation.md:107` 仍列 BL-12 待修 | **builder / rdd-builder**（`openspec/changes/*/tasks.md` 归 rdd-builder owns） | 划掉「BL-12 待修」行并指向本文件 |
| `design/tests/test_projection.py` 的测试替身 `carrier_graph()` 里两条**不遵守新规则**的 `difference` 串（`Δmechanisms: +[嵌入式库] -[]` / `Δdecomposition: +[服务进程] -[]`） | **builder / `design-e2e-runtime`** | 测试文件属 builder 写集；该替身的派生形字符串现为**误导性样例** ⇒ 建议在 runtime 批次对齐（或改为引用真实派生） |
| `ADR-010` 的 **AC5 机器载体**（内核按 §2 派生并对 45 个黄金样例逐字节断言） | **`design-e2e-runtime`** | 三态表已标 `[待实现:design-e2e-runtime]`；本批只交**规则 + 黄金样例** |
| roadmap **新增 BL-18**（① 的空串占位清单含内核无权写的三字段 ⇒ ① 信封会被鉴权拒；v5 既有） | **✅ 本 architect 批次已登记**（owner = architect） | 登记不裁决（critic 判为 v5 既有、不阻断本批目标） |
| §12.2 的 §1 总表三列同步 | **已完成**（真源小节列 + 主要引用方列；「决策出处」列未变） | — |

## 六、已用轮次

- oracle：**1 轮**（判定 **BLOCK** ⇒ 1 BLOCKER 已闭）
- critic：**1 轮**（`APPROVE_WITH_CONDITIONS` / `mergeable: yes` / **无 BLOCKER** ⇒ 未触发复审轮）
- architect 预算：oracle 1 / critic 1 / BLOCKER 后 1 次复审 ⇒ 本批未触发复审轮（BLOCKER 已闭且 critic 首轮通过即可）
