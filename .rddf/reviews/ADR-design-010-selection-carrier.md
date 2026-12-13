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
| SF-8 §6 缺三处指派 | §7 显式列出 ADR-009 需声明「条件 4/6 优先级由 **I12⑤** 承接」「`basis↔status` 不新增枚举值」；**D11 数据归属载体**明确声明为**本文不覆盖**（需 OPTION 增领域字段，属 schema 增量演进，另立 ADR），不再假装已解 |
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
| SF-D11 互相矛盾 | ADR-001:36/:54 原把 D11 载体指派给本文，而本文声明不覆盖 ⇒ 已把 ADR-001 的 D11 归属改为**另立 ADR-design-012**，并把「条件 4/6 优先级图上表达」标注为**已由 I12⑤ 承接** |
| SF-收窄未登记 | 「架构选型题不参与 REQ 削弱判定」登记为 **D22**（已实际写入 ADR-001:65，非仅引用） |
| NIT | 删除「S3 末登记候选集合」这一无载体步骤，并入 S4 单次内核动作；术语统一；§8 的 SHA256SUMS 归属改为与夹具提交同批 |

## 预算与状态

- 已用：oracle 1 轮；critic **3 轮**（第 3 轮经用户批准）。**四轮均 REJECT**，每轮各发现一个真实的落地级缺陷：v1 无写入 op、v2 无字段所有权、v3 的 I13 适用域不闭合 + I12④ 判据不可判定。
- **预算已尽，不再申请第 4 轮。** v4 修的是第 3 轮全部 finding，但**未经复审确认**。
- 已实际完成的同步：`ADR-design-001` 登记 **D19/D20/D21/D22**（已 grep 验证存在，无悬空引用）、修正 D10/D11 归属、更新 010 范围描述。
- 仍待办（§8 清单）：`ADR-design-003/009/011`、`docs/architecture/{patch-protocol,stage-validation}` 共 5 个文件的同步（architect）；**`ADR-design-008` 尚未起草且本文对它存在硬依赖**（不可选清单与冲突披露列表结构）；`roadmap.md` / `improvement` 的过期表述（planner）。
- ADR Status: `Draft`；change 0 与 change A 维持 `blocked`。
- **本轮暴露的模式**：四轮审查每轮都在我「自认为已定稿」的地方发现落地级缺陷，且都不是文字问题而是机制问题。建议下一步不要再靠加审轮次收敛，而是**用一次真实实现来判分**——即先落 change 0 的最小夹具与 `validate_stage` 骨架，让 AC2/AC4/AC5 变成可执行断言，红灯比审稿更能说明问题。
