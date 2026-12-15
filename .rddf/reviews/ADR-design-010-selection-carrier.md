# ADR-design-010 审稿报告

## 意图检查点

- 意图来源：用户在 ADR-011 收尾时选择「切 architect 启动」010；010 是 ADR-001/003/009/011 的共同硬前置，`roadmap.md` 的 change `design-adr010-carrier` 因其未落地而 blocked。
- 目标场景、范围边界均由既有 ADR 给定，无 ≥2 种合理解读，未单独调 metis。
- 审查域：其他审查（项目内架构文档）。

## 流程违规记录（不掩盖）

**顺序错误**：规则要求 architect 的新建 ADR 必须 **oracle 先行、critic 在后**（oracle 找「会怎么坏」，critic 判「是否越界/冲突」；反了会让 critic 在方案本身还不成立时先审一致性，白烧一轮预算）。我**第一次把送审请求发给了 critic**，发现后立即补发 oracle，两者当前并行运行：

- critic：`ses_d94736e63ffe76xnya9962PiqF`（先发起）
- oracle：`ses_d9472d6ddffedEbRDOUgUtYlrF`（补发）

**处置**：两边结论都会应用；若 critic 因顺序问题给出「方案本身站不住」级别的判断，则以 oracle 结论为准重新修订后再送 critic 复审（占 critic 第 2 轮）。本条违规计入 ADR-010 的 critic 预算消耗，不得当作免费轮次。

## 起草阶段的实测取证

| 结论 | 证据 |
|---|---|
| 根对象允许新增字段 | `graph.schema.json` 根 `additionalProperties=True`，properties 仅 8 键 |
| 节点/边均封闭，加字段或边类型必须改 schema | CHOICE/OPTION/ADR/MS 分支与各 `nodes.items.oneOf` 均 `additionalProperties=False`；`edges.items.additionalProperties=False`；type 为 27 值闭合枚举，无 `selects` |
| 未知根字段不会被发现 | `validate.py` 只做 schema + ETYPE 端点 + I0–I11，无根键白名单校验 |
| 两空间确实不相交 | `sample/graph.json`：CHOICE `options[].option_id` = `a`/`b`/`c`，OPTION `id` = `O-001..003` |

## oracle 第 1 轮

判定：`REJECT`。

### 我的方案里三个致命时序/语义缺陷

| # | finding | 评估 |
|---|---|---|
| O1 | **S4 无合法写入时点**：ADR-003 要求 `project_stage("S4")` 必须有同空间载体，但我规定 `selection` 只能由内核随 `gate_decision`（G2）写入 ⇒ S4 恒缺载体被 fail-closed 卡死，或被迫违规写半成品 | **成立**。我把「推荐」与「选择」压进了同一个根对象，二者写入时点不同 |
| O2 | **`chosen_via.choice` 在模型里不存在**：五份夹具的 CHOICE 全是需求/范围题，没有一道题的 options 对应 `O-001..003`；要满足它，要么让 Specifier 在 S1 预知 S3 候选（**正是我用来否决选项 B 的时序倒置**），要么让 G2 越权新建 CHOICE | **成立，且是自相矛盾**：我用「预知」否决 B，自己却要求同一预知 |
| O3 | 推荐与用户改选共用一个 `architecture.option_id` ⇒ 存推荐则 AC9 的「选择一致」仍不可判；存改选则 `top3_regrets` 与矩阵推荐取错候选 | 成立 |
| O4 | **I13 四类绕过**：`basis` 是自报字段（`silent_default` 与 `self_approved` 图内 status 同为 `defaulted`，填 `user_chosen` 即过）；只匹配 `{adr,req}` 丢掉 `choice/effect`；`event_seq` 不校验是否属当前 G2 rev（reopen 后作废确认仍可引用）；`ext_supported` 自报未按边重算 | 成立 |
| O5 | **「缺失即无载体」会误放新链路故障**：过 G2 后若内核漏写或根字段被删，I12/I13 直接不激活、`validate` 仍 0 FAIL | 成立 ⇒ 缺失语义必须阶段感知 |
| O6 | change 0 静态夹具**没有 `events.jsonl`**，`event_seq`/`g2_snapshot_hash` 无法真实补齐 ⇒ 要么阻塞常态化，要么伪造占位（正是我反对的做法） | 成立 |
| O7 | ADR-011 边界冲突：`validate.py` 在域实现目录、只接收单个 `path`，不能反向依赖 `compiler/runs/`；且 `SHA256SUMS` 不含新增的 `selection.schema.json` | 成立 |
| O8 | 文档一致性：AC1「五份夹具字节不变」与 change 0 授权改夹具直接冲突；`D19` 我在 ADR-001 里引用了但**尚未登记**；ADR-001 指派的范围④（条件 4/6 优先级图上表达）与 D11（数据归属载体）被静默漏掉 | 成立，其中引用不存在的 D19 是我的硬错误 |

### 我的论证错误（必须承认）

**选项 C 被我过度否定**，且理由含事实错误：

- 我说「无迁移器 ⇒ 旧图无处升级」不成立 —— 向边类型枚举**追加** `selects` 并在 `validate.py` 加 `ETYPE["selects"]={("CHOICE","OPTION")}` 是向后兼容的增量演进，不带该边的旧图依然 100% 合法；
- 我说「supersede 003/011 代价过高」被夸大 —— 003/011 **本身都是 Draft**，AC7 只约束 change A，`SHA256SUMS` 改一行即可；
- 选项 A 同样要在 change 0 改写五份夹具，夹具哈希本来就必然更新，所以「保住夹具哈希」也不是 A 的优势。

oracle 同时给出**选项 F**（确认记录不入图、校验器直读台账）：G2 确认本已存于 `gate_decision.confirmed_conflicts[]`，图内再抄一份 `relax_confirmations[]` 制造双源漂移与自报造假面。该建议成立。

**选项 E 的否决理由也需修正**：真正理由不是迁移成本（同样增量兼容），而是**语义污染**——门控/审计记录不是追溯图的领域实体，进 `nodes[]` 会污染节点 ID 空间、`build_index`、stale 传播与角色可见范围。

## critic 第 1 轮

判定：`REJECT`，`mergeable: no`，`scope_exceeded: false`。三个 BLOCKER 与 oracle 高度收敛，并补充了 oracle 未提到的落地性缺口。

| # | finding | 处置 |
|---|---|---|
| **CB1** | **I13 的写入时点（G2）与 `relaxes`/ADR 的存在时点（S5）互斥** ⇒ S5 侧闭环根本不可实现；且「反向亦成立」会把 S5 中间态、确认后候选未被采用、夹具补记录无 relaxes 边三种合法情形误判为违规 | 第 2 版：**确认记录不入图**（选项 F），I13 改为「校验器经 `--events` 直读台账」，并**只在 S7 终态激活**；键从 `{adr,req}` 扩为 `{choice, chosen_option_id, req, effect}` 完整冲突指纹 |
| **CB2** | **跨空间绑定只有内核断言，缺「`selected_as` 的 OPTION == 载体所指的 OPTION」这一合取项** ⇒ AC9 仍不可判；且示例中两个 `option_id` 分属两空间、I12 措辞无消歧（按字面会恒红） | 第 2 版废弃根结构，改为内核物化架构选型 CHOICE，`option_id` 直接取 OPTION id ⇒ 同空间；I12 显式列 ①②③④，**④ 就是缺失的那条合取**，并配 AC2 第 4 条反例 |
| **CB3** | **AC1「夹具字节不变」与 §5「change 0 必须补 selection」互斥**；「字节守卫原样成立」只对 schema 成立、对夹具不成立 | 第 2 版 AC1 拆成「采纳时 schema 不变」与「change 0 允许且仅允许新增该 CHOICE 节点，SHA256SUMS 在**独立迁移提交**中重算」 |
| CSF1 | AC2「未知根键报 FAIL」没有实现者（`validate.py` 无根键白名单，独立 schema 管不到根键） | 第 2 版不再有根结构，该判据整体作废；节点/边字段拼写由原生 `additionalProperties:false` 拦住 |
| CSF2 | `selection.schema.json` 路径未写全、且会撞 ADR-011 §1 唯一清单 | 不再需要该文件 |
| CSF3 | **patch ops 词表没有「写根字段」这一类操作** ⇒ 选项 A 无落地路径 | 决定性证据，直接导致第 2 版换路线（现方案只用 `add_node`/`set_field`） |
| CSF4 | 缺 §6 式原子同步清单；`D19` 在 ADR-001 中**并不存在**（悬空引用）；ADR-009 激活表未列 I12/I13；001 指派给本文的三项（条件 4/6 优先级图上表达、D11 数据归属载体、basis 图内表示）零对应 | 第 2 版补 §6 清单（8 行）；**D19/D20 已在 ADR-001 实际登记**（不再只是引用）；三项中「basis 图内表示」改为「不入图、由台账 + I12④ 覆盖」，「条件 4/6 优先级」与「D11 数据归属」在 §6 中列为仍需后续处理，未假装已解 |
| CSF5 | 记录缺 `effect`/`graph_hash`、缺 G2 代次绑定、`ext_supported` 自报 | 第 2 版：指纹含 `effect`；新增 `g2_rev` 并要求 I13 只接受当前代次；`ext_supported` 改为**按图边重算，禁止采信自报** |
| CSF6 | 改选场景与 I12 的相互作用未裁决 | 第 2 版 AC3 显式验收「推荐 O-001 / 用户选 O-002 / selected_as=O-002」通过，且 recommendation 不被重写 |

## 修订说明（第 2 版）

两份审查共同证明第 1 版不可落地（无写入 op、S4 无载体、与我否决选项 B 的理由自相矛盾），故**整体换路线**：

- 绑定：内核在 S3 之后物化「架构选型 CHOICE」，`options[].option_id` 直接取 `OPTION.id`（依据实测「该字段是无约束自由字符串」）
- 确认：不入图，`validate.py` 经 `--events` 直读台账，I13 仅 S7 激活
- 后果：`graph.schema.json` 与夹具之外的一切字节守卫**真正不变**，无需新增 schema 文件、根字段或 ops 类型

同时承认两处我此前写错的论断：选项 C 的「无迁移器」理由作废（实测枚举追加向后兼容）；选项 E 的真实否决理由是语义污染而非迁移成本。

## critic 第 2 轮

判定：`REJECT`，`mergeable: no`，`scope_exceeded: false`。

**CB1/CB2/CB3 均判「实质消失 / 消失」**（确认不入图、I12④ 补上缺失合取、AC1 已拆分），但发现 **1 个新 BLOCKER（CB4）**：架构选型 CHOICE 的 `options[]` 必填 `label/difference/consequence` 在 S4 **没有合法写入者**——`consequence` 归 Driver（S1.5）、`label/difference` 归 Specifier（S1），两者时序都早于 S4，且阶段鉴权会拒 S4 提交；而 v2 自己写着「由 Driver 在 S1.5 补齐」，与「S4 创建」直接矛盾。

### 我对 critic 引用事实的独立复测

| 断言 | 复测结果 |
|---|---|
| `options.items.required = [option_id, label, difference, consequence]`，`difference.minLength=2`，分支 `additionalProperties:false` | **确认** |
| `selected_as` 方向是 `OPTION → ADR`（我 v2 写成 `ADR --selected_as--> OPTION`） | **确认**（`validate.py:49-50`），是我的错误 |
| 需求题也可能带 `recommendation` 与 `deadline_stage=GATE2` | **确认**（`case2:284/372`、`case4:385`）⇒ 若按这两种特征识别架构选型题会误取需求题，导致 S4/S7 恒 fail-closed |
| `relaxes` 边只允许 `note`，无法承载事件序号 ⇒ v2 的「S5 早失败」缓解不可实施 | **确认** |

### 处置（v3）

| 项 | 处置 |
|---|---|
| **CB4** | 新增 §1「物化时机与字段派生」：四字段由内核从 OPTION 既有字段**确定性派生**（`label=instance+style`、`difference=` 相对推荐项的集合差、`consequence=costs` 拼接），`costs` 为空则不建该项并报 `MISSING_OPTION_COSTS`；`impact[]` 留空（削弱关系由 `assesses` 表达，避免双源）。该所有权例外**已实际登记为 ADR-001 D21**（不再悬空），并新增选项 G「由 Driver/Specifier 补写」记录否决理由 |
| SF-1 边方向 | I12④ 改为「被 `selected_as` 指向的那个 OPTION == 该题的 `chosen`」，AC2 同步 |
| SF-2 多 ADR 误判 | I12④ 限定「仅对承载架构决策的 ADR」，由 `selected_as` 的 `to` 端反查；新增 AC3 验收不误判 |
| SF-3 识别规则 | 新增 §2 定义 D（`len(options)≥2 且全部 option_id ∈ OPTION.id`），并**明令 I12①、投影器、鉴权三处共用同一函数**；写明两种被否决的误判识别法；新增 AC6 |
| SF-4 I13 匹配 | 改为**期望集先从图侧独立导出**（relaxes 的 REQ ← 某 CHOICE 已选选项的 `undermine`），再与台账逐字段比对；AC4 增加「台账正确但图侧无对应 impact ⇒ FAIL」的反例 |
| SF-5 CLI 缺 stage | §4 增 `--stage`，并规定「不由图内容猜测」；§4 末条要求不传新参数时行为逐字节不变（AC7） |
| SF-6 不可实施的缓解 | 删除「S5 `relaxes` 写入需引用事件序号，由 apply_patch 校验」；改为协议级信封规则并登记进 §7 |
| SF-7 skipped 无责任人 | §5 表格新增：S7 发布链上 `I13=skipped` ⇒ 判不可发布；仅夹具回归/离线校验允许 |
| SF-8 §6 缺三处指派 | §7 显式列出 ADR-009 需声明「条件 4/6 优先级由 **I12⑤** 承接」「`basis↔status` 不新增枚举值」；**D11 数据归属载体**明确声明为**本文不覆盖**（需 OPTION 增领域字段，属 schema 增量演进，由 ADR-design-012 承载），不再假装已解 |
| SF-9 措辞过宽 | 「S5 侧闭环已由 A′ 解」改为「闭环判据在 S7 执行」 |
| SF-10 无出口 | §2 声明支持范围为单架构选型图，>1 时 I12① FAIL → `BLOCKED` 人工裁决 |
| SF-11 内核建节点不可重放 | §6/§7 要求 `kernel_writes` 扩展 `add_node` 形态；新增 **AC9**（仅凭台账+raw 可重建该 CHOICE） |
| NIT | `SHA256SUMS` 重算归属改为「与夹具变更同提交」；示例中的省略号占位改由派生规则定义，不再出现占位字面量 |

## critic 第 3 轮（用户批准的预算例外，定向验 CB4）

判定：`REJECT`，`mergeable: no`，`scope_exceeded: false`。

- **CB4 判「实质闭合」**：写入者已合法化（内核 S4 派生），D21 措辞与 §1 一致，v2 的「Driver 在 S1.5 补齐」自相矛盾句已删除。
- 但新增 **CB5**：v3 的 I13 期望集加了 `strength=hard` 过滤 ⇒ 软 REQ 的合法放宽要么被判 FAIL（字面读），要么完全无人核验（宽读），**两种读法都与 ADR-009 白名单不一致**。critic 还指出该缺陷**夹具捕不到**（`case` 的 relaxes 指向 `R-002`，而 `case:147` 显示 `R-002.strength=hard`）⇒ 属潜伏缺陷。
- 另有 6 条 SHOULD_FIX，其中两条指向我自己的新引入矛盾。

### 第 3 轮处置（v4）

| 项 | 处置 |
|---|---|
| **CB5** | I13 期望集**去掉 `strength` 过滤**（硬/软都产出期望），强度差异只在 `basis` 准入这一步体现（hard 仅 `user_chosen`；soft 允许 `user_chosen|self_approved`；`silent_default` 一律拒绝）；软 REQ 缺确认使用独立错误码 `RELAX_CONFIRMATION_MISSING`；AC4 补「软 REQ + `self_approved` ⇒ PASS」正例做双向验证 |
| SF-派生不确定 | §2 把 `difference` 写到可重放：分段输出不合并、元素**字典序**、空段仍输出 `+[] -[]`、`costs` 保留原序；**推荐项自身**改输出 `"基准项(推荐)"`，弃用「结构等价」文案（后者会掩盖「两个候选真的等价」这一应当报错的状态）；`label` 加入 `OPTION.id` 保证同题唯一（critic 指出 instance+style 无唯一性保证） |
| SF-物化未过滤 | §1 明确「violated 候选在物化时即排除」，并要求被排除者仍进 ADR-009 条件 4 的不可选清单；实测 `case:966` 确有 violated 候选，若不补过滤则每个正常图在 S5 被 I12⑤ 判红；**§8 补入 ADR-008 一行**（此前不在同步清单内） |
| SF-`MISSING_OPTION_COSTS` 语义未定 | 定为 FAIL，回退 = 回 S3 由 Architect 补 `costs`（阶段内 ≤2 轮），不 reopen G2、不消耗用户额度；禁止降级为 WARN 静默少候选；并澄清 `costs` 是 schema 必填 ⇒ 真实缺陷形态是**空数组**，与 ADR-003 P5 的分工写明（物化期校验全部候选 / 投影期校验被推荐候选） |
| SF-I12④ 判据不可判定 | v3 用「该 ADR 的 `decision` 指向架构方案」限定范围，而 `decision` 是自由字符串 ⇒ 不可机判。v4 改为可从边反查的口径：`chosen --selected_as--> ADR_x` 且不存在另一 OPTION 也 `selected_as` 到 `ADR_x` |
| SF-D11 互相矛盾 | ADR-001:36/:54 原把 D11 载体指派给本文，而本文声明不覆盖 ⇒ 已把 ADR-001 的 D11 归属改为 **ADR-design-012**（`docs/adr/ADR-design-012-data-ownership.md`），并把「条件 4/6 优先级图上表达」标注为**已由 I12⑤ 承接** |
| SF-收窄未登记 | 「架构选型题不参与 REQ 削弱判定」登记为 **D22**（已实际写入 ADR-001:65，非仅引用） |
| NIT | 删除「S3 末登记候选集合」这一无载体步骤，并入 S4 单次内核动作；术语统一；§8 的 SHA256SUMS 归属改为与夹具提交同批 |

## 预算与状态

- 已用：oracle 1 轮；critic **3 轮**（第 3 轮经用户批准）。**四轮均 REJECT**，每轮各发现一个真实的落地级缺陷：v1 无写入 op、v2 无字段所有权、v3 的 I13 适用域不闭合 + I12④ 判据不可判定。
- **预算已尽，不再申请第 4 轮。** v4 修的是第 3 轮全部 finding，但**未经复审确认**。

> ⚠️ **本段的两条声明已被 2026-12-14 的第 5 版轮次取代**（原文照留，不改写历史）：① 「不再申请第 4 轮」——用户随后**显式批准**开定向轮（oracle 第 2 轮 + critic 第 4 轮 + 各 1 次复审额度）；② 「v4 未经复审确认」——v4 的物化期过滤不是「未确认」，而是**经实测证伪后被反转**（见下方 **BL-8 / D24**）。
- 已实际完成的同步：`ADR-design-001` 登记 **D19/D20/D21/D22**（已 grep 验证存在，无悬空引用）、修正 D10/D11 归属、更新 010 范围描述。
- 仍待办（§8 清单）：`ADR-design-003/009/011`、`docs/architecture/{patch-protocol,stage-validation}` 共 5 个文件的同步（architect）；**`ADR-design-008` 尚未起草且本文对它存在硬依赖**（不可选清单与冲突披露列表结构）；`roadmap.md` / `improvement` 的过期表述（planner）。
- ADR Status: `Draft`；change 0 与 change A 维持 `blocked`。
- **本轮暴露的模式**：四轮审查每轮都在我「自认为已定稿」的地方发现落地级缺陷，且都不是文字问题而是机制问题。建议下一步不要再靠加审轮次收敛，而是**用一次真实实现来判分**——即先落 change 0 的最小夹具与 `validate_stage` 骨架，让 AC2/AC4/AC5 变成可执行断言，红灯比审稿更能说明问题。

---

# 第 5 版轮次（2026-12-14）· 定向 BL-1 / BL-2 / BL-8

## 授权与额度

- 用户口令「开 ADR-010 审稿」= 批准开定向轮；随后在路径选项里选 **B（修判据、维持 `Draft`）**，并批准 **oracle + critic 各 1 次定向复审**。
- 已用：oracle **2 轮**（本轮 = 第 2 轮，定向 BL-1/BL-2，我在跑动中补发 BL-8 并入同轮）；critic **4 轮**（本轮）。两轮结论均 `REJECT`。复审额度已批**未消耗**。
- ⚠️ **本批以 `general` 门控执行，非 `architect` 名义**：本会话 sid 在 `role.json` 的 `sessions` 分区无登记、顶层 `current_role` 属另一 sid ⇒ `resolveRole` 落点 `default` ⇒ `general`。改写 `role.json` 须用户口令 ⇒ 未自行切换。ADR 决策内容变更按角色矩阵归 `architect`，此处**如实记明出处**，不冒充 architect 署名。

## 意图检查点

- 意图与范围边界由交接文档 + 用户路径选择给定；不存在 ≥2 种合理解读 ⇒ 未单独调 metis（分叉点由用户拍板，非可枚举的歧义）。
- 审查域：其他审查（项目内 ADR / 机制文档，非 `~/.config/opencode/**` 治理面）。

## 本轮新增实测取证（可复算）

| # | 事实 | 证据 |
|---|---|---|
| M0 | 五份夹具**当前没有**满足定义 D 的 CHOICE（逐图判 `options[].option_id ⊆ OPTION.id ∧ len≥2` 命中数 = 0）⇒ 投影 fail-closed 是期望态 | 本轮逐图扫描 | 
| M1 | 五份夹具里被硬驱动因子判 `violated` 的候选**全部**已是 `rejected_in` 主体；`selected_as` 主体均非 violated | `sample`/`case`：violated=`O-003`，`rejected_in` 主体=`O-002,O-003`，`selected_as`=`O-001`；`case2`/`case3`/`case4`：violated=`O-001,O-003`＝`rejected_in` 主体，`selected_as`=`O-002`。**方向**：`selected_as`/`rejected_in` 均为 `OPTION→ADR`（`validate.py:49-50`） |
| M2 | ⇒ `E_unselect` 在**当前图**上 = ∅；按 **S4 口径** = 违反集 ⇒ `case2/3/4` 只剩 1 个候选 | 同上，套 P2 |
| M3 | `status=pending` 的架构选型题 ⇒ `[FAIL] I5 归属性` | 沙箱注入 `validate.py` 实跑 |
| M4 | `decider ≠ beneficiary` 且 `proxy_note` 为空 ⇒ `[FAIL] I9 主体归属`；`$defs/id` 要求 `C-0NN` | 沙箱注入实跑；`common.schema.json` |
| M5 | 全候选入题 + `user_chosen` + `chosen` + 按 §2 派生 ⇒ 五图 `validate` FAIL=0 且 `project.py` 全 rc=0（AC7′ 可达） | 沙箱注入实验（`/tmp/opencode/kt9-*`，未入库） |
| M6 | `test_change0_path_set` 是**子集**语义，而同文件 012 用**相等**语义 ⇒ ADR 文本与自身可执行判据已分叉 | `test_landing_order.py:359-372` vs `:347-357` |
| M7 | 非 ASCII 路径在 `git diff-tree` 输出里被八进制转义 ⇒ 「路径集相等」判定会对中文文件名**恒判混入** | 改判据后首跑即红，红因是 `workflow-transformer/实施者架构方案.md` 一类文件名 |

## oracle 第 2 轮（定向）

判定 `REJECT`（= BLOCK）：BLOCKER = BL-8，BL-2 亦判 BLOCKER，BL-1 及若干 SHOULD_FIX。

- 采纳：让位对象是 **§1 的物化期过滤**（不是 P7 / schema / 夹具数据）；路径 **(g)**「全候选入题 + 选择期阻断 + 披露」（此路不在我给的 (a)–(e) 清单内，由它补出）；「V 与 P2 必须分列，不得共用定义」；先登记 **D24** 再改真源的顺序硬要求。
- 采纳：AC1(b) 落到**路径集相等**；`SHA256SUMS` 明文不作证据；`is_artifact_path` → `is_delivery_path`；AC1(c) 补「条目路径集不变」；「拆分提交更差」的决定性理由是 `identify_steps` 只认**首个**改夹具的提交（我原给的「重算两次」非决定性）。
- **我纠正它两处**：① 推导链把 `rejected_in` 取成 `e['to']`（那是 ADR id），方向错；按正确方向复算后 **π_o 的数值结论一致** ⇒ 采纳结论、替换证据。② 我把 BL-8 原定性为「三条判据互斥、无解」是**说重了**——真实缺陷是「010 从未声明夹具/载体代表哪个求值阶段」，按快照阶段读则自洽。

## critic 第 4 轮（arch 档，定向）

判定 `REJECT` / `mergeable: no` / `scope_exceeded: false`。5 个 BLOCKER：

| # | finding | 处置 |
|---|---|---|
| B1 | P2 缺「求值图」⇒ (g) 与 I14 / `expected_hash` 互斥；`V` 与 P2 会分裂成两份定义 | **采纳主体、降级其时序**：真源加 `E_unselect(G)` + 新增 **P2c**；三处引用方各写明求值图。⚠️ 它称「S5 `expected_hash` 漂移 ⇒ ADR-008 AC7 先红」**不成立**：AC7 前件是「仅新增 ADR/DESIGN **节点**」，`rejected_in` 是**边**，我当时另称「`ADR-008:112` §5 第三行已把『补 `rejected_in` ⇒ 收缩 ⇒ 重确认』写成设计内后果」——**该读法被 critic 第 5 轮判为过度解读并撤回**：那一行的前件是 **reopen** 走 010 §6 路径 (ii)，**不覆盖 S5 首次生成 `rejected_in`**；首次生成的收缩是**未被授权的副作用（假绿）**，不是设计 ⇒ 真实症状两条（条件 4 假绿 + I14 候选域二义），非三条 |
| B2 | 求值基准是新方向性选择 ⇒ 必须先登记 D24 | **采纳**，按 D24 → 真源 → 引用方 顺序落笔（D24 与真源同一提交原子） |
| B3 | 决策陈述未同步 ⇒ 文档内自相矛盾 | **采纳并扩面**：除它列 6 处，另扫出 §2「`costs` 为空 ⇒ 不建该候选项」为第 7 处过滤残留，一并改 |
| B4 | 转 `Accepted` 的两道门未闭合（010 §8 planner 行 / roadmap「不推进 Status」方针行） | **按用户选的路径 B**：本批不转 Status；roadmap 方针行改写为「003/008 维持原方针；010 已开轮但本批仍 Draft」；planner 行标「实质已完成、标记待更正」，其内容归 planner |
| B5 | `[未可判:008]` 归因错误 ⇒ 永久空洞 | **采纳**：签批小节改**三态** `[已可判]` / `[待实现:design-gate-machine]` / `[未可判:ADR-008]`，并明文「不可判定 ≠ 通过」沿用 §6 末行 |
| SF | plan 夹具无内容判据 | **采纳并修正口径**：新增 `plan_fixture_content_violations`。⚠️ 它建议的 `plan.design_hash == handoff.design_hash` 在 change 0 处**恒假**（`handoff.json` 仍是 BL-6 窗口内旧值）；我差点把它写进 AC1(b)⑤，自纠后改为「两键均已变 + `computed_from == design_hash` 字符串相等」，「等于活图 `h(g)`」委托 plan 层回归（不在 `compiler/` 写第二份 `h()`） |
| SF | 另两条采纳自 critic：AC1(a) 须覆盖 change 0 的**全部**提交（故有 `0_ALL` 窗口）；`test_changeA_path_set` / 级联 / 012 的产物检查三处 `is_artifact_path` → `is_delivery_path` | **采纳**（`:439`/`:526` 是我另扫出的同类，它只点了两处） | 
| NIT | 建议新增守卫 G-i（求值图指派只出现在真源） | **不采纳**：引用方被**允许**写「求值图 = 快照图，见 P2」的指派，与禁写对象重叠 ⇒ 必然误红。改由 G-b 的带参定义式承载 |

## 范围扩张的承认（不静默）

我原先声明「只动 AC1、不动 AC2–AC10」。**该边界守不住**：采纳 (g) 后 AC2 第 5 反例（「题内含 violated 候选 ⇒ FAIL」）与新口径直接对立、AC10（「该候选不在 `options[]`」）直接为假 ⇒ 不存在不动 AC2/AC10 的等价写法。本批因此触及 AC2/AC10/§1/I12⑤/§6/选项表/已知限制/§8，并连带 008、009、stage-validation、ADR-001、真源、两份 proposal、roadmap、两份守卫测试。

## 本批实际落点

完整序列用 `git log --oneline 788af17..HEAD` 取（本批评审额度已用完，不再手写哈希清单以免与实际不符）。按用途分四组：

1. **真源与偏离**：`686c95a` = D24 登记 + P2 求值图参数 + 新增 P2c + 三处引用方钉图 + 守卫 G-b/G-h；
2. **可执行判据**：`650e60e` = `test_change0_path_set` 改**路径集相等** + 两条解析级内容判据 + 9 条反例自检 + `is_delivery_path`；`f9720ea` = `0_ALL` 窗口右界（关闭提交反常早于 change 0 时不得静默 skip）；
3. **文档改写**：`d6eadde` = ADR-010 第 5 版 + ADR-012 §5 + 两份 proposal；`eb176d0` = roadmap（BL-1/BL-2 改判、BL-8/BL-9 登记）+ 本台账首版；`3397e88` = 交接文档取代横幅；`bf0a9b9` = 本台账去重（同一轮记录曾被我追加两遍，见下）；
4. **复审轮（B-1）**：`699f3c5` = `design/tests/test_cascade.py` + AC1(b)⑤/AC-C0-8 的具名断言与生成流程；其后是守卫 I12⑤ 半边、窗口加宽、`forbid_text` 摘除、§8 重行合并、D21 措辞、BL-10/BL-11 登记与本复审记录。

⚠️ **本台账自身返工一次**：`eb176d0` 与 `bf0a9b9` 各追加了一份「第 5 版」记录（同一轮写了两遍，且两份措辞略有差异）⇒ 本批把重复的那份删除、只留一份，并把被删段落里独有的两条事实（M0、critic 的两条 SHOULD_FIX 归属）补回。⇒ 记此条不是为了流程漂亮：**审稿台账自己出现两份同轮记录，正是本仓反复强调的「副本即漂移源」**，下一轮若两份不一致会被当作两个事实来源引用。

- `compiler/tests/test_landing_order.py`：新增 `FROZEN_0`、`0_ALL` 窗口（首个改夹具的提交 → 关闭提交之前）、`path_set_equal_violations`、`change0_content_violations`、`plan_fixture_content_violations`、`Change0ContentTest`（真夹具未落地即 skip）、`Change0CheckerSelfTest`（9 条）；三处 `is_artifact_path` → `is_delivery_path`；`git()` 加 `-c core.quotePath=false`（M7）。
- `compiler/tests/test_predicate_source.py`：G-b 扩到带参式与缺参旧式、新增 G-h；三条反例自检（带参副本能抓 / 裸调用不误报 / 谓词行锚点）。

## 守卫抓到我自己（记为机制有效性的现场证据）

写完 ADR-010 §8 后 `test_no_definition_copies_outside_truth_source` **报红**：我在描述守卫改动时把 `E_unselect(G) =` / `V_cur(G) =` 两个定义式写进了 ADR（引用方），正好命中 G-b/G-h。⇒ 改为不带 `=` 的指称写法。**连改文档的人都会顺手抄定义** ⇒ 单靠散文纪律不够，G-* 守卫是必要的。

## oracle 复审（第 3 轮，用户批准的闭合确认）

判定：`REJECT` —— **BL-8 闭合、BL-1 闭合、BL-2 未闭合**（新 BLOCKER **B-1** 与 BL-2 同源）。额度：oracle 已用 3 轮（本批不再申请第 4 轮）。

**B-1：AC1(b)⑤ 的「等于 `h(g)` 由 plan 层回归承载」是伪委托。** 我逐条复现，事实成立，且比 oracle 列的更硬：

| 复现 | 结果 |
|---|---|
| `plan.design_hash` vs `h(当前图)`（`project.h`） | **相等**（两例皆是）⇒ 66befd0 那次是按 `h(g)` 重算的，plan 侧本身没错 |
| `plan.design_hash` vs `handoff.design_hash` | **不等**（`handoff` 停在 `b274e5a`，即 BL-6 窗口） |
| `git archive HEAD` 纯净树跑 `plan/tests` | **FAILED (failures=4)**：`同步: 计划的 design_hash 与当前设计不一致，需重算` ⇒ 全系统回归之所以绿，是 `run_regression.sh:19` 先就地重写了 handoff（= ADR-011:202 点名的自证） |
| `gen_fixtures.py:8` 的哈希源 | 读**磁盘上的** `design/<case>/handoff.json` ⇒ 窗口内直接跑生成器会把**旧哈希**抄进 plan（实测 `sha256:a9ffd9b1…` / `sha256:70be2a53…` ≠ `h(g)`），**且 `validate_plan` 因此变绿** —— 也就是「窗口被假绿方式关掉」，这是 oracle 没提到的更坏分支 |

⇒ 真正缺的不是「plan↔handoff 的等式」，而是一条**不依赖 handoff** 的 `plan.design_hash == h(g)` 断言。

### 处置（B-1 三件式 + oracle 的 9 条 SHOULD_FIX）

| 项 | 处置 |
|---|---|
| ① 具名断言 | 新增 `workflow-transformer/design/tests/test_cascade.py`：`PlanBindingTest.test_plan_bound_to_current_graph` 用 `project.h` 的**唯一实现**、只读图与 plan 夹具、**不读 handoff**；配 5 条 `PlanBindingSelfTest` 反例自检（旧哈希 / 只改一半 / `computed_from` 写成列表 / 空串 / 阴性对照）。⇒ 落在 `h` 的所有者层，不在 `compiler/` 写第二份 `h()`（守 ADR-011 AC2/AC6） |
| ② 生成方式 | 已把**实测过的流程与陷阱**写进 AC1(b)⑤ 与 `AC-C0-8`：临时树内按固定注入串重算 handoff → 跑生成器 → 取回两份 plan；仓库内 `handoff.json` 不动；禁止手改哈希 |
| ③ 窗口态登记 | 已写进 AC1(b)⑤，并在 roadmap **BL-6** 记下「纯净树 plan 4 红」的证据与其被 `run_regression.sh` 掩盖的机制 |
| SF1 §4 激活列与 §6 不自洽 | **采纳**：激活列改「S4 激活 ①② 与 ⑤ 的 `recommendation` 合取项」；§6 把错误码的前件从「全集」改成「`recommendation ∈ V_cur`（全集是其退化情形）」，并新增「G2 `chosen ∈ V_cur`」一行 |
| SF2 change 0 无 `chosen` 守卫 | **采纳**：`change0_content_violations` 增加 `recommendation` / `chosen` 命中硬违反集即红（守卫侧独立导出期望集，符合真源 §9.7 的双判定原则），配 1 条反例自检 |
| SF3 `forbid_text` 会误红 | **采纳**：change 0 的断言去掉关键字网（整文件重格式化 ⇒ 全部行都是新增行 ⇒ 误红），只保留内容判据；change A 无内容判据 ⇒ 该网留着 |
| SF4 §8 重复行 | **采纳**：`ADR-001` 与 `ADR-009` 各合并为一行（S1 现在可唯一复核） |
| SF5 D21 是第八处过滤残留 | **采纳**：`ADR-001` D21 的「`costs` 为空 ⇒ 不建该候选」改为「整次物化 FAIL、不得跳过单个候选」 |
| SF6 AC1(b)1 文本与实现对齐 | **采纳**：文本改成实现的原话（每提交 ⊆ 冻结集 ∧ 并集 ==） |
| SF7 窗口漏非改图提交 | **采纳**（选了严格侧）：`0_ALL` = 窗口内**全部**提交，代价（窗口夹入别的 change 的提交会误红）已在 AC1(b)1 写明 |
| SF8 G-b 跳过代码围栏 | **不阻塞、已登记 BL-10**：覆盖围栏需先确认 `patch-protocol` 等示例围栏不误红 |
| SF9 提交工作树的 5 行 | **已完成**：`f9720ea`（oracle 看到的是我提交前的瞬时状态） |
| 008 AC7 第一半恒不适用 | **不阻塞、已登记 BL-11**（属 ADR-008 下次修订） |
| 撤销 G-i | oracle 本轮**确认撤销正确**，并给出残余缺口的弱判据方案（本轮不做） |

### 复审后的验证

- 守卫 `compiler/tests`：**77 项 / 7 skipped**（本批累计 +15）；`design/tests`：**88 项全绿**（新增 `test_cascade.py` 6 项）；`sha256sum -c`：**6/6**；沙箱全系统回归：**88 / 21 / 16 全绿**。
- 已知红（登记在案、非本批引入）：纯净树 `plan/tests` **4 红** = BL-6 窗口态。
- 状态未变：`ADR-design-010` 仍 `Draft`，change 0 / change A 仍 `blocked`，BL-9 仍是 change 0 的硬前置。critic 复审额度（1 次）仍未消耗，留作 B-1 修复后的独立复核。


## 验证与状态

- 守卫（本批首版整改后）：`compiler/tests` 75 项 / 6 skipped；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK（夹具与 schema 零改动）；design 82 全绿；沙箱全系统回归 82 / 21 / 16 全绿。**⇒ 复审判出 B-1 后已再修一轮，最终数字见下一节的「复审后的验证」（compiler 77 / 7 skip、design 88）。**
- `ADR-design-010`：**维持 `Draft`**（路径 B）。change 0 / change A：**维持 `blocked`**。BL-6 stale 窗口：**仍开启**（本批不动夹具 ⇒ 无关闭提交）。提交序列末位（本条台账之前）为 `3397e88`。

## 残留（本批不做）

| # | 内容 | owner |
|---|---|---|
| R1 | **BL-9**：CHOICE 节点自身 6 个字段的取值来源（是否需再登记一条 D）⇒ change 0 的硬前置 | architect |
| R2 | 复审额度：**已消耗完毕**（oracle 的闭合确认判出 B-1、已修；critic 的闭合确认判出 B6、已修并加了守卫）。**后续轮次一律以本文件末尾各轮的「判定」段为准** —— 此行不再维护计数，避免陈旧 | architect |
| R3 | improvement 的状态标记与 change 0 范围表述（现未含 D24 的全候选口径） | planner |
| R4 | 010 的 Status 转换（签批判据 S1–S4）与解除 change 0 blocked | architect |
| R5 | BL-7（ADR-012 三处文本与 ADR-011 AC8 第 6 条的漂移） | architect |

# critic 复审（第 5 轮，用户批准的闭合确认）· 2026-12-14

判定：`REJECT` / `mergeable: no` / `scope_exceeded: false`。**第 4 轮 B1–B5 全部判「实质闭合」**（闭合方式被特别记为「**造载体而非补散文**」），但**新引入 1 个 BLOCKER = B6**，SHOULD_FIX 只剩一行。critic 额度已用尽（5 轮），oracle 亦已用尽（3 轮）。

## B6（本批我新引入）｜只改了引用方的激活列，真源与 ADR-009 保持旧口径

| 位置 | 本批状态 | 判定 |
|---|---|---|
| `ADR-010:89`（§4 I12 激活列） | 已写「S4 激活 ①② 与 ⑤ 的 `recommendation` 合取项」 | 新口径 |
| `design-e2e-predicates.md:185`（**P5.2 = 激活表体真源**） | 仍是「S4 激活 ①②；G2 之后激活全部」 | **旧口径** |
| `ADR-009:29`（激活摘要，出处标「ADR-010 §4」） | 仍是「S4 激活 ①②、G2 之后激活全部」 | **旧口径** |

⇒ 后果：`ADR-010:113` 新增的「S4 `recommendation.option ∈ V_cur` ⇒ FAIL `ARCH_RECOMMENDATION_VIOLATED`」在真源口径下**永不触发** ⇒ 不可达的伪判据；我上一轮宣称闭合的「无合法推荐项 = 死锁」出口（010 `:77` 自设标准）**并未真正闭合**。且按真源实现与按 010 实现**都合规而验收不同** ⇒ 典型二义。
⇒ **归因（不遮掩）**：这正是 `design-e2e-predicates.md` §0 自诊断的失败模式——「改一处、另几处静默保持旧口径」——在我本批改动里**重演**，且是我这次直接造成的。

**已落的修法**：三处统一为同一串可逐字比对的口径；按 §12 第 2 条同步 §1 总表 P5 行的「决策出处 / 主要引用方」两列（补 `ARCH_RECOMMENDATION_VIOLATED` 的消费关系与 **D24**）；新增机械守卫 `test_predicate_source.py::test_i12_activation_wording_is_single_sourced` + 反例自检 `test_selfcheck_activation_drift_is_detected`（合成「真源未同步」与分号/顿号两种旧写法，断言都能被抓出）⇒ 从此这类漂移可红，不再靠人眼。

## critic 对我两处论证的裁定

- **「AC7 先红」的降级被接受，但我的理由 (b) 判为过度解读**：AC7 前件确为「仅新增 ADR/DESIGN **节点**」，而真实 S5 必同时新增 `selected_as`/`rejected_in`/`relaxes` **边**（`stage-validation:25`）⇒ 前件不可满足 ⇒ AC7 **恒不适用**（不是判红）。但我说「§5 第三行已把收缩写成设计内后果」不成立——该行前件是 **reopen**，不覆盖 S5 首次生成 ⇒ 首次生成的收缩是**未被授权的副作用（假绿）**。已在本文件 B1 行就地更正原话。
  ⇒ **结论不变且更强**：正因 AC7 恒不适用，**没有任何红灯能捕获这次漂移** ⇒ 只能靠快照锚定**预防** ⇒ **D24 的修法必要且正确**。BL-11 的建议措辞已补「只在求值图 = 本事件快照图的前提下才成立」。
- **B-1（plan 委托）的修法被评为本批「最扎实的一处」**：载体落在 `h` 的所有者层（`from project import h`，注释禁重写）、`plan_binding_violations` 同时判哈希相等/字符串形状/非空、5 条反例自检、并封堵我另发现的更坏分支（`gen_fixtures.py:8` 读磁盘 handoff ⇒ 窗口内直接跑生成器会把旧哈希抄进 plan **且让 `validate_plan` 变绿** = 窗口被假绿关掉）、BL-6 窗口态诚实登记。
- **NIT 三条**：① `ADR-010:14` 的「P1–P8」清单过期 ⇒ 已改 P1–P9（含 P2c）；② 选项表 A″ 行单元格内嵌套 `**` 破渲染 ⇒ 已去嵌套（另我发现自己刚把 line 14 也写成嵌套加粗，一并改）；③ **D24 与真源改动同提交** ⇒ §12 第 4 条「先登记 D、再写本文」在**提交粒度上不可观测**（内容齐备、不阻断；今后任何再动真源的批次先单独落一条 D 提交）。

## 复审后的最终状态

- 三处激活口径同形、新守卫绿：`compiler/tests` **79 项 / 7 skipped**（本批累计 +17）、`design/tests` **88 项**、`SHA256SUMS` **6/6**、沙箱全系统回归 **88 / 21 / 16 全绿**。
- **010 维持 `Draft`、change 0 与 change A 维持 `blocked`**（路径 B）。critic 明示：**B6 闭合后即可判 `APPROVE_WITH_CONDITIONS / mergeable: yes`，本批可视为收口**。
- 下一批的活（均已登记）：**BL-9**（change 0 硬前置）、R3 improvement 状态标记、R4 Status 转换、R5 BL-7、BL-10（守卫跳过代码围栏）、BL-11（AC7 恒不适用）。

## critic 第 6 轮（用户批准，B6 闭合确认）

判定：**`APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: false`** —— **B6 闭合**（三处逐字同形 + 守卫可红且非空判据），**无新 BLOCKER**。它特别记了闭合方式：「**不是补散文而是造载体**」，并把 B-1（plan 委托）的修法评为「本批**最扎实的一处**」。

它同时指出 **SHOULD_FIX 3 条 + NIT 3 条**，全部已在本批闭合：

| # | finding | 处置 |
|---|---|---|
| SF1 | **阶段矩阵 `design-e2e-stage-validation.md:23` 的 S4 格仍写 `I12①②`** —— 本批把真源移到新口径后，它成了**最后一处旧口径落点**（此前与真源一致，故未被 B6 覆盖）；而 010 §8 把该文件标成「本批已完成」⇒ **清单说已完成、文件里是旧口径** = 签批前提失真 | **采纳（取其方案 (a)）**：该格改为携带规范串（`I12 子集见 P5.2（S4 激活 ①② 与 ⑤ 的 recommendation 合取项）`），并**纳入守卫 site 列表**（第四个落点） |
| SF2 | 新守卫未登记进真源 §11「机械守卫」表 ⇒ 真源读者看不见这条机制 | **采纳**：§11 增 **G-i** 行（与 G-a…G-h **不同类**：G-* 判「定义式只写一遍」，G-i 判「同一口径的多处声明须同形」），写清「红的样子」 |
| SF3 | 010 §8 两行陈述与本批实际不符（stage-validation 行称「本批已完成」但文件里是旧口径；`test_predicate_source.py` 行未记第 4 条守卫与第 4 条自检）⇒ **§8 是签批判据 S1 的载体，清单失真 = 签批前提失真** | **采纳**：两行补齐（含「第 6 轮补」「第 4 条守卫/自检」与「已用『故意回落真实文件』验证过它会红」） |
| NIT1 | 真源 P5 行的「（偏离 **D24**）」标注不准：D24 不含激活阶段切分，切分是 010 §6 自己的分配 | **采纳**：改为「**见 D24 / ADR-010 §6**；激活阶段的切分是 010 自己的分配，**D24 不含**它」 |
| NIT2 | `ADR-001:77` 仍写「编号 **P1–P8**」（真源已是 P1–P9 + P2c） | **采纳**：改为 P1–P9（含 **P2c**） |
| NIT3 | 守卫按「整文件包含」判定、且只钉住前半句 ⇒ 规范串挪行仍绿；后半句三处措辞已略异 | **采纳**：守卫升级为**逐站要求表**（四处都要 HEAD；声明完整子句的三处另须 TAIL），并把三处后半句**统一为逐字相同**；自检新增「阶段矩阵回落旧口径」「后半句漂移」两条形态 |

**守卫能红的现场验证**：故意把阶段矩阵 S4 格回落成 `I12①②` ⇒ `test_i12_activation_wording_is_single_sourced` 报红（消息点名该文件缺规范串）⇒ 还原后绿。

## oracle 第 4 轮（D25 字段取值来源裁决，新决策）

判定：`REJECT`。**oracle 额度已用 4 轮**（第 2/3 轮为 ADR-010 判据轮，第 4 轮为 BL-9 的 D25 轮）。

它的根因比我的草案更深：**BL-9 的本质是「这 7 个字段既没有合法写入者、也没有任何判据消费它们」**，而我的草案把三类性质完全不同的「取值来源」（机械派生 / 事件写入 / 语义内容）压进同一张表 ⇒ 每个字段的坏法互不相同。关键取证（我已全部复核成立）：

| # | 事实 | 我的复核 |
|---|---|---|
| R1 | `role_write_allowlist.json` 是**字段级、无节点实例条件**的 ⇒ 内核在 S4 发 `add_node` 会被 AUTH 整包拒绝 | ✅ specifier 写 `question`/`deadline_stage`/`default_if_silent`、driver 写 `options[].consequence`、evaluator 写 `CHOICE.recommendation`、`kernel_only_fields` 仅 4 项 |
| R2 | 010 §7「`recommendation` 仅内核可写」与 allowlist「evaluator 写」**直接冲突**，且 §8 没同步字段级写集 | ✅ |
| R3 | 六字段**无任何判据消费**（I9 只判 `d≠b ∧ proxy_note` 空，不判 d/b 存在性） | ✅ `validate.py` 无 `info_snapshot`/`question` 命中 |
| R4 | 「绿 ≠ 对」：只要 `d==b` 或 `d≠b`+任意非空串，这六字段**怎么填都是绿的** | ✅ 与我自己的注入实验一致 |
| R5 | 我草案的「`chosen` = 具 `selected_as` 边的 OPTION」是**夹具终态约定**，不是运行时规则（`selected_as` S5 才生成、`chosen` G2 才写 ⇒ 运行时退化） | ✅ 成立 ⇒ 该条只能作**夹具策展口径**，不能作运行时规则 |
| R6 | `status=defaulted` 与 009 的 `silent_default` 档冲突（后者要求 `default_if_silent` 的快照哈希进台账，008 §1 无此字段） | ✅ |
| R7 | 「无既有题 ⇒ 永久死锁」（原子提交保证失败不留半成品） | ✅ patch-protocol 原子性 |
| R8 | `proxy_note` 模板引用 `chosen` 不可实现（S4 尚无 `chosen`） | ✅ |
| H3 证据 | 语料独立支持 `default_if_silent == recommendation.option` | ✅ **12/12** 成立（`case` 的 C-002 default 'a' / chosen 'b' 证明「默认 ≠ 选择」是既有语义） |
| H6 前提 | `compiler/domains/design/*.json` **无任何测试消费** ⇒ 「把模板放进声明式数据」= 把发明移到无人复核的文件 | ✅ 仅 `test_single_impl.py` 的**合成样例字符串**命中，不是消费者 |
| L2 | **真源 bug**：`design-e2e-predicates.md:47` 的 P1 写成 `o = c.options[c.chosen]` —— `chosen` 是 `'a'`/`'O-001'` 而非数组下标 | ✅ 成立 ⇒ 登记 **BL-12**（真源 bug，不属方向性选择 ⇒ 不占 D，本批不修） |

**我的重写稿**（已送 oracle 复审）：**两条 D**（**D25** 写权载体与主体口径 / **D26** 静默默认与 status，采纳 oracle 的拆条建议，理由是 D26 牵动 ADR-009、合在一条会被顺带放行）+ ADR-010 §2 的 **A/B/C 三类归属**小节；C 类（`question`/`recommendation.reason`/`flip_condition`/`decider`/`beneficiary`/`proxy_note`）**不模板化**、归 S4 作者写（采纳 oracle 的 (e)，代价由 AC9 重放承担）；新增 **I12⑥**（`default_if_silent` 也不得命中 V_cur —— oracle 指出的漏网：夹具写 `default_if_silent: "O-003"` 当前仍全绿）；`status` 取 (i)「架构选型题禁止 `defaulted`」；`id` 规则补「**从 `C-001` 起**」与「重评前先删旧节点」；`proxy_note` 只准引用受益人的 `V-*`/`N-*` id + 引用完整性；`question` 非空须显式 FAIL；非 pending 缺 `info_snapshot_hash` ⇒ FAIL。

## D25 / D26（BL-9 的裁决）：oracle 第 4 轮 `REJECT` → 用户定案 → oracle 第 5 轮 `REJECT` → 重写稿

**为什么需要两条 D**（不是一条）：D26（静默默认与 `status`）**牵动 ADR-009**（条件 5 与决策三的 delegated 档）⇒ 与 D25（写权与主体口径）合在一条里，D26 的同步义务会被「主体口径已定」的批准**顺带放行** ⇒ 拆开。

**用户定案（2026-12-14）**：
1. **N1（BLOCKER）**：架构选型题**允许代决** —— `status=defaulted` **仅当** G2 事件 `basis=self_approved`（图内 `defaulted` 与 `silent_default` 不可区分 ⇒ 校验器须带 `--events`；不带 ⇒ 记 `skipped` 而非通过）。`silent_default` 档**不适用**于架构题。
2. **落地范围**：**连机制同步一起落**（可开工）⇒ 本批落 allowlist 条件写集、patch-protocol §3、009 条件 5 / 决策三、010 §2.1 / §4 / §6 / §7 / AC5 / AC9 / **AC11**、proposal 的 `AC-C0-1`/`AC-C0-8`/**`AC-C0-9`**、夹具侧守卫 I12⑥⑦⑧⑨、roadmap。

**oracle 的两轮结论**：第 4 轮判我的草案 `REJECT`，根因 = 「这 7 个字段**既没有合法写入者、也没有任何判据消费它们**」，且我把三类性质不同的字段压进一张表；第 5 轮判重写稿仍 `REJECT`，但明写「**方向全部正确**（两条 D、三类拆分、取消启发式、C 类作者写）」，问题收敛为「把规则改成了**规则的名字**」+ 新 BLOCKER **N1**（我漏算了 `self_approved` 在图内必须写 `defaulted`，⇒ 禁 `defaulted` 会同时废掉两条代决通道）与 6 个 HIGH（判据类型错 / 写集漏字段 / 「删旧节点」无 op / 同步三处 / 新判据无编号与激活阶段 / 判据作用域会判红既有夹具）。

**我据此重写的要点**（全部落盘）：
- **写权**：allowlist 加 `conditional_grants`（`writer=kernel` ∧ 节点满足 **P7** ⇒ 内核可写 `id` / `options[]` 全子字段 / 六字段）；**值层题维持原写集**；`recommendation` 归 **S4 Evaluator**（010 §7 旧文「内核专属」与 allowlist 冲突，本版以 Evaluator 为准）。
- **主体**：不做派生（取消「沿用既有题口径」与「最小 id 题」两条启发式）⇒ 归 S4 作者写 + 三条图侧判据（主体 ∈ `SH.id`、`decider.can_express=true`、代决时 `proxy_note` 非空且只引用受益人的 `V-*`/`N-*` id）⇒ **作用域限 P7**（否则既有 4 条无 id 的 `proxy_note` 会被判红，而 `AC-C0-8` 禁止改既有节点 ⇒ 死锁）。
- **静默默认**：`default_if_silent` := `recommendation.option`（**等式**，不是「∉ V_cur」——后者是 I12⑤ 的推论，抓不到「两者都合法但不相等」）；新增 **I12⑥⑦⑧⑨** 并同步真源 P5.2 激活表（**激活阶段的改动连带三个引用方 + 守卫常量**，由 G-i 守卫兜住）。
- **C 类不模板化**：由 S4 Evaluator 写、进入同一 `kernel_writes` 载荷 ⇒ 零新造文案、单一真源；代价 = AC5 不再对它们断言「等于规则输出」，改由 **AC11**（形态 + 引用）与 **AC9**（重放）承担；其余内容标 `advisory`（沿用 ADR-008 先例）。
- **新错误码** `ARCH_SUBJECT_UNDERIVABLE`（**图级**触发：该图无 `can_express=true` 的 SH；回退 = 回 S1/G1 补 SH 或人工裁决；**不是** I12① 的 `BLOCKED`）。
- **`id`**：重开时按 P7 **复用**既有 id，否则从 `C-001` 起取最小未占用（**不得 `C-000`**）；覆写用 `set_field`（协议**无 `remove_node`**）⇒ `pending` 期间 **I12③ 不激活**。

**我实测补进 D25 的证据**（oracle 指出的「怎么填都绿」，我逐条复现）：把 `case2` 的题改成 `decider=beneficiary=SH-404`（不存在的主体）、`proxy_note='随便写点什么'`、`question=''` ⇒ **三种畸形状态 `validate.py` 全部判「通过」（FAIL=0）** ⇒ 这些字段确实无任何判据消费 ⇒ D25 必须补判据，而不是补散文。

**新登记的残留**：**BL-12**（真源 P1 的 `o = c.options[c.chosen]` 是 bug —— `chosen` 是字符串不是下标）、**BL-13**（值层题的 `info_snapshot_hash` 缺失仍静默 skipped ⇒ 属 ADR-008 I14 的实现缺口）。

## critic 第 7 轮（D25 / D26 落地审稿）

判定：`REJECT` / `mergeable: no` / `scope_exceeded: false`。**5 个 BLOCKER 全部是我本批自己引入的不一致**（不是既有缺陷），逐条已修：

| # | finding（critic 原话要点） | 处置 |
|---|---|---|
| B1 | `recommendation.option` 的**写入者三处不一致**（§1 说内核 / §2.1 与 §7 说 Evaluator / allowlist 的 `conditional_grants` 不含它），且 §2.1 的 A/B/C 表**根本没覆盖它** ⇒ 按 §1 实现内核写它会被鉴权整包拒绝 | **采纳**：`recommendation.option` 归 **C 类**（写入者 = S4 Evaluator）；§1 的 S4 行改写为**三步**（内核 `add_node` 建骨架 → Evaluator `set_field` 写 `recommendation` + C 类四字段 → 内核 `set_field` 写 `default_if_silent`）；§2.1 表**加一列「写入者」**并逐类写死 |
| B2 | C 类四字段（`question`/`decider`/`beneficiary`/`proxy_note`）**没有合法写入者**：allowlist 的 evaluator 写集只有 `CHOICE.recommendation`，条件写集又只授给 kernel ⇒ Evaluator 写必被拒；而内核写与「不模板化 / 零新造文案」互斥 | **采纳**：allowlist 加**第二条**条件化写集（`writer=evaluator` ∧ **P7** ⇒ C 类四字段），与 kernel 那条并列；§2.1 与 §7 同步（Evaluator 写 C 类、内核写 A 类） |
| B3 | §8 声称已在 patch-protocol 补「两个信封的顺序」与「重评时 `default` 同批重抄」，**实测全文没有** ⇒ **假完成** | **采纳**：patch-protocol §3 真落**两步序列**（三步 + 重评同批重抄 + 「同一提交只允许一个 `role`」⇒ 三个信封）；§8 该行改成与实际一致 |
| B4 | 激活阶段的**四处落点未真正同形、且守卫规格与实现脱钩**：stage-validation S4 行漏「⑥⑦⑧」；§11 **G-i 的规范串仍是旧口径**（无 ⑨、无「、⑥⑦⑧」）⇒ 按 §11 规格实现的守卫会立刻误红；且守卫**不钉**新增的激活位 | **采纳**：把规范串与实现**同时**扩到含「、⑥⑦⑧」/「③④⑨」，四处落点全部逐字同形（真源 P5.2 / 010 §4 / 009 摘要 / 阶段矩阵 S4 行）；守卫常量 `I12_HEAD`/`I12_TAIL` 同步 ⇒ 任一处不同步其余时守卫红 |
| B5 | 「`proxy_note` 只准引用受益人的 `V-*`/`N-*` id」**没有可判载体** ⇒ D25 用来证明「必须补判据」的三个原始反例之一（填与受益人无关的 `proxy_note`）在落盘后的判据下**仍判绿** ⇒ 「判据面已补齐」不成立 | **采纳**：升为 **I12⑦ 的子句**（每个被引 id 必须存在 + 主体字段 == `beneficiary` + **至少引用一个**），§2.1 / AC11 / proposal `AC-C0-9` / 夹具侧守卫同步；并补反例自检（与受益人无关的 `proxy_note`、引用不存在的 id） |

**SHOULD_FIX / NIT 逐条处置**：① §2.1 表头补「D25 与 D26 互为前置、须同批生效」（D25 给写权、D26 给值规则 ⇒ 缺任一条则载体不可实施）+ ADR-001 D25 归属格对称补句；② `advisory` 的用法措辞改为「**语义正确性**标 advisory」（并明写「不得读成 C 类不受任何判据约束」）⇒ 原措辞「无图侧判据」与 AC11/I12⑧ 自相矛盾；③ 「与既有 12 道值层题同等待遇」是替值层题裁决 ⇒ 改为**范围声明**「本文只裁决架构选型题的 C 类字段」，值层题同类字段无内容判据**单独登记 BL-14**；④ 条件写集去掉 `options[].impact[]`（**D22**：架构题 `impact[]` 固定为空 ⇒ 省略即可，授它等于掏空 D22 的唯一执行手段）并把 `impact[]` 在三类表里单独一行；⑤ 既有非空 `proxy_note` 是 **6 条**不是 4 条（`case3:300/346` 也有）⇒ 三处清单改齐（结论不变：作用域仍限 P7）；⑥ 「`skipped` 如何传到 S7 发布门、谁在哪一阶段判」补一句（与 **BL-13** 同族）；⑦ `proxy_note` 的主体字段映射**我原先写错**（`V` 用 `source`）—— 实测 VOICE 的主体字段是 **`attributed_to`**（`source` 是出处；语料里两者同值是巧合），已改并给出处（schema 的 VOICE / NEED 分支 `required`）；⑧ **我上一轮在 patch-protocol 的编辑把句子截断了**（`…见 D19）s_set`）。`）⇒ 已修。

**本轮教训（记下来）**：D25/D26 的落地 diff 大（约 12 个文件），而**三处"谁写这个字段"的表述**在 §1 / §2.1 / §7 / allowlist 四处各写一遍 ⇒ 我只统一了三处就提交 ⇒ critic 直接抓到第四处。⇒ **教训：凡"同一事实出现在 ≥3 处"的判据，落盘前必须先 `grep` 出全部落点再逐处改**（本仓已有同型教训：§8 清单、谓词真源、偏离表的引用点）。

## critic 第 8 轮（D25/D26 BLOCKER 闭合确认）

判定：`REJECT` / `mergeable: no`。**B1 / B3 / B4 / B5 判闭合**，**B2 判未闭合**（我上一轮的「重建 allowlist」脚本在 `git show HEAD:` 的基础上追加 ⇒ **同名 `conditional_grants` 键出现两次**，且内核那份**仍含 C 类四字段** ⇒ 同一字段两个合法写入者），并新增 **B6**（三步序列在 L1 / L2 两道门下**不可执行**）。

| # | 判定 | 处置 |
|---|---|---|
| B1 | ✅ 闭合 | — |
| B2 | ❌→**已闭** | 从**未被本批改过的基线**（`fe0f780^`）重建 allowlist：**单一** `conditional_grants`，kernel = A 类 + `default_if_silent`（**不含** `impact[]`、**不含** C 类四字段），evaluator = C 类四字段 ⇒ **每字段唯一写入者**；ADR-010 §2.1 的写权段与 §7 的清单同步收敛；**新增守卫**（JSON 无重复键 + 单写入者）⇒ 这类错误从此红在构建里 |
| B3 | ✅ 闭合 | —（顺带的 NIT「两步」措辞已改为「三步 / 三个信封」） |
| B4 | ✅ 闭合 | —（顺带恢复 §11 G-i 的规范串：改为「表格引用 + 代码块定义」，避免嵌套反引号破坏渲染） |
| B5 | ✅ 闭合 | —（proposal 的两处：字段映射改为 `V` → **`attributed_to`**、`4 条` → **`6 条**；§8 补本批落点行） |
| B6 | **新增** | patch-protocol §3 落**中间态规则**表（① 物化中：L1 只校验本信封已写字段的类型与授权、⑥⑦⑧ 记 `skipped`；② 同；③ 物化完成：判全集），并写明 **① 必须以空串占位满足 schema 的 CHOICE `required`**（`question`/`default_if_silent`/`decider`/`beneficiary`）⇒ L1 过；ADR-010 §1 加同表；真源 P5.2 加**两子态**脚注（不动 I12 行以免破坏四处同形串）；阶段矩阵 S4 行加两子态；引**同型先例**（S1 的 draft 校验） |

**我的一处编辑事故（不遮掩）**：重建 allowlist 时我用了 `git show HEAD:` 作底稿，而 HEAD 里已含我上一轮追加的块 ⇒ 变成**三份**同名键。⇒ 教训并入台账：**凡「在上一轮产物上追加」的脚本，底稿必须取「本批未改过的基线提交」，不能取 HEAD**（与「同一事实出现在 ≥3 处须先 grep 全落点」同族）。

**验证**：`compiler/tests` **87 项 / 7 skipped**（本轮 +3：无重复键 / 单写入者 / 反例自检）；`design/tests` 88 项；`SHA256SUMS` 6/6；沙箱全系统 88/21/16 全绿。
**额度**：oracle 5 轮 / critic 8 轮，**本批全部用尽**（后续轮次需用户另行批准）。

## critic 第 9 轮（B2/B6 闭合确认 → 转 `Accepted` 的判据前提）

判定：**`APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: false`，无 BLOCKER**。
- **B2 闭合**：allowlist **单一** `conditional_grants`、两条互斥（kernel 7 字段 / evaluator 4 字段）、**每字段唯一写入者**；`impact[]` 不授（D22）；新增两条守卫 + 反例自检。
- **B6 闭合**：三步序列的**中间态规则表** + ① 空串占位满足 schema `required` + 同型先例 + 「不可判定 ≠ 通过」。
- 它明确判定：**BL-12 / BL-13 / BL-14 与 allowlist 的域实现不构成转 Accepted 的前置**（分别是真源 bug、实现缺口、越权裁决、后续 change 的实施范围），但**要求转 Accepted 时把 BL-13/BL-14 显式写进已知限制并保持 owner** ⇒ 已照办。

**它给的三处「S1–S4 阻断项」已全部闭合**：
1. **S4**：proposal 的 `AC-C0-9` 仍是旧口径（无「必须存在 / 主体字段 == `beneficiary` / 至少引用一个」且映射写 `source`）＋ 三处「BL-9 未闭 ⇒ 不可实施/不可判/不实施」⇒ **改齐**（`AC-C0-9` 与 `AC-C0-1` 的 C 类条目同形；三处表述改为「BL-9 已闭 ⇒ 见 010 §2.1 的 A/B/C」；风险② 改写为「策展人书面判断 + 唯一抓不到的退化形态」）。
2. **S1 的可判性**：010 的 `:7` Status 行与 §8 末段**仍把已闭的 BL-9 列为剩余门** ⇒ 已改（Status 行现在就写 `Accepted` 与证据；§8 末段写「清单已完成」并取代旧表述）。
3. **S1 本体**：planner 行状态在 §8 合并时已改为「本批已完成（roadmap 侧）」，improvement 措辞同步显式登记为 **R3**（归 planner、不构成签批前置）。

**其余 SHOULD_FIX / NIT 已逐条闭合**：① 真源「S4 两子态」脚注**从 §3 移到 P5.2 之后**（它原先落错节，而 §8 行却声称已加）＋ §8 行措辞对齐；② patch-protocol `:50`（「不可写」）与 `:61`（「必须以空串占位写入」）的**字面互斥**改为「**不可写真值** ⇒ 按下一段以空串占位写入」；③ 删掉两处「与既有 12 道值层题同等待遇」的旧措辞，改引范围声明 + **BL-14**，并给「12 道」补**出处**（五份夹具中带 `recommendation` 的 CHOICE 数，实测 12）；④ §8 行「两步序列」→「三步序列（三个信封）」；⑤ NIT：`:51` 的「这一次内核写入」→「**两次**内核写入（`add_node` + 回填）」，§8 行的「第 7 轮」→「**第 8–9 轮**」。

## ADR-design-010 转 `Accepted`（2026-12-14）

**签批判据 S1–S4 全满足**（证据写进正文的勾选项）：
- **S1** §8 清单 15 行逐行完成（allowlist = 数据形状完成 / planner = roadmap 侧完成 + R3）；
- **S2** BL-1（AC1(a) 基线）/ BL-2（AC1(b) 提交边界）/ BL-8（§1 候选入题 + **D24**）已在正文写死；
- **S3** 本批 BLOCKER 经第 9 轮复审**闭合确认**；台账已追加第 7 / 8 / 9 轮；
- **S4** 关联 change `design-adr010-carrier` 已落库，其 AC（`AC-C0-1` 三类要求、`AC-C0-8` 断言、**`AC-C0-9`**）与本文改写后的口径一致。

**转 Accepted 的依据**（与 ADR-011 的先例同形）：按**自身前置**（§8 + 签批判据）判，**不套用** `ADR-design-001` 的「真实模型垂直切片」——那是 001 自身的自指判据，否则 `010 → change 0 → 切片 → Accepted → 010` 成环。

**同时解除** change 0 的 `blocked`（roadmap 已同步）。**仍未闭且不阻断**：**BL-12**（真源 P1 bug）、**BL-13**（值层题 snapshot 缺失）、**BL-14**（值层题 C 类无判据）、**R3**（improvement 措辞）、allowlist 域实现（`design-e2e-runtime`）、R5（BL-7）。

## 交接（2026-12-14）：change 0 的开工提示词

用户要求「交接给新一轮会话推进开工」。**交接文档未能落盘到 `.rddf/handoffs/`**：当前角色是 `architect`，其写集 = 架构文档（`docs/adr`、`docs/architecture`）+ 治理面 + **`.rddf/reviews/**`** ⇒ `role-gate` 拒绝写 `.rddf/handoffs/**`（**这是机制生效，不是故障**）。⇒ 交接内容以**会话输出**交付（与第 1/2 份交接的「═══ 提示词 ═══」用法一致）；若需落盘，需由 `builder` 或 `general` 角色写入。

交接内容要点（供后续核对是否与提示词一致）：现状（`HEAD 21da209` / 51 commits / 干净 / 无 remote / 010 `Accepted` / change 0 可开工）；基线（compiler 87·7skip、design 88、fixtures 6/6）；逐图期望值（id `C-003`/`C-004`、`chosen` 与 `recommendation` 均取非被违反候选、`default_if_silent` == `recommendation.option`、`case2`/`case3` 的 `proxy_note` 必须引用受益人持有的 `V-*`/`N-*`（`case2` 用 `N-001/2/3`、`case3` 用 `V-006`））；三个坑（`status=pending` 命中 I5、窗口内直接跑生成器会**假绿**、`SHA256SUMS` 是重算不是重新生成）；提交边界（`FROZEN_0` 路径集相等 + 解析级内容判据）；**AC5 在 change 0 处无实现 ⇒ 只能人工核对，脚本不得提交**；完成后只剩**关闭提交**（60 份、独立一次、由运行投影产生）。
