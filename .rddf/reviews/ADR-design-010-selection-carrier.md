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

> ⚠️ **本段的两条声明已被 2026-12-14 的第 5 版轮次取代**（原文照留，不改写历史）：① 「不再申请第 4 轮」——用户随后**显式批准**开定向轮（oracle 第 2 轮 + critic 第 4 轮 + 各 1 次复审额度）；② 「v4 未经复审确认」——v4 的物化期过滤不是「未确认」，而是**经实测证伪后被反转**（见下方 **BL-8 / D24**）。
- 已实际完成的同步：`ADR-design-001` 登记 **D19/D20/D21/D22**（已 grep 验证存在，无悬空引用）、修正 D10/D11 归属、更新 010 范围描述。
- 仍待办（§8 清单）：`ADR-design-003/009/011`、`docs/architecture/{patch-protocol,stage-validation}` 共 5 个文件的同步（architect）；**`ADR-design-008` 尚未起草且本文对它存在硬依赖**（不可选清单与冲突披露列表结构）；`roadmap.md` / `improvement` 的过期表述（planner）。
- ADR Status: `Draft`；change 0 与 change A 维持 `blocked`。
- **本轮暴露的模式**：四轮审查每轮都在我「自认为已定稿」的地方发现落地级缺陷，且都不是文字问题而是机制问题。建议下一步不要再靠加审轮次收敛，而是**用一次真实实现来判分**——即先落 change 0 的最小夹具与 `validate_stage` 骨架，让 AC2/AC4/AC5 变成可执行断言，红灯比审稿更能说明问题。

---

# 第 5 版（2026-12-14）：定向 BL-1 / BL-2 / BL-8 的裁决轮

## 本轮性质与额度

- 上一节「预算与状态」写的「**预算已尽，不再申请第 4 轮**」**由用户口令替换**：用户批准开定向审稿轮（原话「开 ADR-010 审稿」，并在路径选项里选了 **B：修判据、维持 `Draft`** + 「批准 oracle + critic 各 1 次定向复审」）。**本条是对额度状态的追加，不改写上面任何历史行。**
- 已用额度（本文累计）：**oracle 2 轮**（第 2 轮 = 本轮）、**critic 4 轮**（第 4 轮 = 本轮）。第 5 轮（闭合确认复审）**待用户批准**，本批未消耗。
- ⚠️ **本批以 `general` 门控执行，不是 `architect` 名义**：本会话 sid 在 `role.json` 的 `sessions` 分区未登记、顶层 `current_role` 属另一 sid ⇒ `resolveRole` 落点 `default` ⇒ `general`（写集不受限）。角色矩阵把「ADR 决策内容变更」归 `architect`，且**改写 `role.json` 须用户口令** ⇒ 未自行切换。**审计留痕**：本批 ADR 改动的 `updated_by` 出处为 `general`，非 `architect`；若要正式的 architect 署名，需用户口令切换后重开该批。

## 意图检查点（本轮）

- 意图由交接文档 + 用户选定路径给定：修 `ADR-010` AC1 的判据缺陷使其**可执行且可满足**，范围边界 = 不动 AC2–AC10 的松紧（**此边界后被证明守不住，见下**）、不改 schema、不改夹具、不改 `.py` 实现。
- 未单独调 metis：本轮要解决的问题是**已定判据的内部矛盾**，不存在 ≥2 种合理解读的方向性分叉（分叉点由用户拍板 = 路径 A/B/C）。

## 起草阶段的实测取证（本轮新增，可复算）

| 结论 | 证据 |
|---|---|
| 五份夹具**没有**满足定义 D 的 CHOICE（⇒ 投影 fail-closed 是期望态） | 逐图扫描 `options[].option_id ⊆ OPTION.id ∧ len ≥ 2` 命中数 = 0 |
| 被硬驱动因子判 `violated` 的候选**全部已是 `rejected_in` 主体**；`selected_as` 主体均非 violated | `sample`/`case`：violated = `O-003`，`rejected_in` 主体 = `O-002,O-003`；`case2`/`case3`/`case4`：violated = `O-001,O-003`，`rejected_in` 主体同，`selected_as` = `O-002`。**边方向**：`selected_as`/`rejected_in` 均为 `OPTION → ADR`（`validate.py:49-50`） |
| ⇒ `E_unselect` 在**当前图**上 = ∅，在 **S4 口径**上 = 违反集 | 同上；`case2/3/4` 按 S4 口径过滤后仅剩 1 个候选 |
| `status=pending` 的架构选型题会让 `test_all_cases_validate_clean` 恒红 | 沙箱注入后 `validate.py` 报 `[FAIL] I5 归属性: CHOICE C-009 仍为 pending` |
| 全候选入题 + `user_chosen` + `chosen` ⇒ 五图 `validate` FAIL=0 且 `project.py` 全 rc=0（AC7′ 可达） | 沙箱注入实验（`/tmp/opencode/kt9-*`，未入库） |
| CHOICE 节点自身必填字段受 schema 与 I9 双重约束，且 `$defs/id` 限定 `C-0NN` | `graph.schema.json` CHOICE 分支 `required` + `additionalProperties:false`；`common.schema.json` `$defs/id`；实测 `decider ≠ beneficiary` 且 `proxy_note` 空 ⇒ `[FAIL] I9 主体归属` |
| 既有可执行判据是**子集**语义（与 AC1(b) 的「仅」已分叉） | `test_landing_order.py:359-372` 用 `must_contain` + `must_not_contain`，而同文件 `:347-357`（012）用 `assertEqual(sorted(paths), FROZEN_012)` |

## oracle 第 2 轮（定向）

判定：`REJECT`（= BLOCK）。**BLOCKER：BL-8**（BL-2 亦判 BLOCKER，BL-1 与其余 SHOULD_FIX）。

- 核心结论：让位对象是 **§1 的物化期过滤**，不是 P7 / schema / 夹具数据。推荐路径 **(g)**「全候选入题 + 选择期阻断 + 披露」（它补的这条不在我给的 (a)–(e) 清单内）。
- 它对 BL-2 的改法比我原草案更硬：AC1(b) 必须落到**路径集相等**（照 012 的 `assertEqual` 形态），并把 `SHA256SUMS` 明文排除出证据位。
- 它给出「拆分提交更差」的**决定性**理由（我原给的是「重算两次」，非决定性）：`identify_steps` 只把**首个**改主夹具的提交认作 change 0 ⇒ 拆分后第二提交**无路径集判据** ⇒ 拆分削弱守卫。
- **我的纠正**：oracle 推导链里 `rejected_in` 取了 `e['to']`（得到的是 ADR id），方向错（正确方向 = `OPTION→ADR`，见 `validate.py:49-50`）。我按正确方向复算后 **π_o 的数值结论与它一致**（当前图上确为 ∅），故采纳其结论、替换其证据。
- 另纠正我自己交给它的材料：我原把 BL-8 定性为「三条判据互斥、无解」，**说重了** —— 真实缺陷是「010 从未声明夹具/载体代表哪个求值阶段」，按终态（快照）阶段读则自洽。

## critic 第 4 轮（定向 arch 档）

判定：`REJECT`，`mergeable: no`，`scope_exceeded: false`。5 个 BLOCKER：

| # | finding | 我的处置 |
|---|---|---|
| **B1** | `P2` 缺「求值图」定义 ⇒ (g) 与 I14 / `expected_hash` 互斥；且 `V` 与 P2 会分裂成两份定义 | **采纳主体，纠正时序**：真源 P2 已加求值图参数 `G` + 新增 **P2c**（当前图口径，不含 `¬rejected_in`），三处引用方各写明求值图。⚠️ 它称「S5 时 `expected_hash` 漂移 ⇒ **ADR-008 AC7 先红**」**是误判**：AC7 的前件是「仅新增 ADR/DESIGN **节点**」，而 `rejected_in` 是**边**，且 `ADR-008:112` §5 第三行本就把「补 `rejected_in` ⇒ 期望集收缩 ⇒ 重确认」写成**设计内后果**。⇒ 真实症状是两条而非三条：① 条件 4 在 S5+ 恒真空（假绿）、② I14 的「候选域」二义。它列的「必须实跑复算」我做了（沙箱注入实验） |
| **B2** | 「求值基准」是新方向性选择 ⇒ **必须先登记 D24**，顺序不可颠倒 | **采纳**：已按 D24 → 真源 → 引用方 的顺序落笔（`ADR-001` 偏离表 D24 行先行，含取舍/理由/归属） |
| **B3** | 决策陈述未同步 ⇒ 文档内自相矛盾 | **采纳并扩面**：除它列的 6 处（010 `:39/:83/:121/:175` + proposal `:12/:21`）外，我另扫出 §2 的「`costs` 为空 ⇒ 不建该候选项」也是过滤残留（第 7 处），一并改 |
| **B4** | 转 `Accepted` 的两道门未闭合（010 §8 planner 行 + roadmap「不推进 Status」方针行） | **按用户选定的路径 B 处置**：本批**不转 Status**，`Draft` 维持；roadmap 方针行改写为「003/008 维持原方针；010 已开定向轮但本批仍维持 Draft」；planner 行标为「实质已完成、标记待更正」，其内容不在本批动（归 planner） |
| **B5** | `[未可判:008]` 归因错误，会把「已签未可判」与「未做」混为一谈并留下永久空洞 | **采纳**：新增「本文自身的签批判据」小节，AC 状态改**三态**：`[已可判]` / `[待实现:design-gate-machine]` / `[未可判:ADR-008]`，并明文「不可判定 ≠ 通过」沿用 §6 末行纪律 |
| SHOULD_FIX | `test_changeA_path_set` 用 `is_artifact_path` ⇒ 只碰 `handoff.json` 的提交绕过识别 | **采纳**：`:389`/`:439`/`:526` 三处改 `is_delivery_path`（`:439`/`:526` 同类，它只点了两处） |
| SHOULD_FIX | AC1(a) 须覆盖 change 0 的**全部**提交，不只首个 | **采纳**：新增 `0_ALL` 窗口（首个改夹具的提交 → 关闭提交之前），路径集相等判定作用于窗口内每个提交 |
| SHOULD_FIX | plan 夹具无内容判据（归因不隔离） | **采纳并修正口径**：新增 `plan_fixture_content_violations`。⚠️ critic 建议的 `plan.design_hash == handoff.design_hash` **不可用**——关闭提交前 `handoff.json` 是 BL-6 窗口内的旧值，按它判在 change 0 处**恒假**（我差点把它写进 AC1(b)⑤ 时自纠）。改为：两键均已变 + `computed_from == design_hash` 字符串相等；「等于活图 `h(g)`」委托 plan 层回归，**不在 `compiler/` 重写第二份 `h()`** |
| NIT | 真源新增谓词后 §1 总表三列、§11 守卫须同步 | **采纳**：§1 加 P2c 行、P2 行引用方改写；§11 G-b 扩到缺参旧式、新增 G-h；守卫测试同步（见下） |

## 本批实际落点（与计划的差异）

计划是「只动 AC1 + 新增签批小节」。critic 证明**范围必须外扩**：采纳 (g) 后 AC2 的第 5 反例（「题内含 violated 候选 ⇒ FAIL」）与新口径直接对立、AC10（「该候选不在 `options[]`」）直接为假 ⇒ **不存在不动 AC2/AC10 的等价写法**（`options[]` 要同时满足 `minItems=2` 与定义 D，就必须把被违反候选留在题内）。

- `docs/adr/ADR-design-001-e2e-flow.md`：偏离表新增 **D24**；010 裁决摘要改「第 5 版」并补 I12⑤ 的口径说明。
- `docs/architecture/design-e2e-predicates.md`：P2 加求值图参数与指派表行、新增 **P2c** 小节、§1 总表两行改写 + 一行新增、§11 G-b 扩写 + 新增 G-h。
- `docs/adr/ADR-design-008-gate-disclosure.md`：I14 求值图 = 本事件快照图、「候选域」二义写死（不新增事件字段，保住 AC9 零新增面）、§5 失效锚与 reopen 行的机制改写、§6 补「快照图须可由 `events.jsonl` + `raw/` 重建」的新增义务及其 `skipped` 后果。
- `docs/adr/ADR-design-009-g2-gate.md`：条件 4 期望集的求值图 = 快照图（附「按当前图即真空 = 假绿」的理由）。
- `docs/architecture/design-e2e-stage-validation.md`：§3.5 G2 侧求值图指派 + 判定方改用 **P2c**（消除同文档内「P2」与「`violated ∧ constraint`」并存的两种口径）+ §4 条件 4 同步。
- `docs/adr/ADR-design-010-selection-carrier.md`：§1（含三条互斥依据）、§2 costs、I12⑤、§6 新增两行（`ARCH_RECOMMENDATION_VIOLATED` 与「OPTION < 2」）、AC1(a)(b)(c)、AC2 六条、AC10、选项表（A″ 选定 + A′ 反转行）、已知限制三条、§8 清单、签批判据小节、元数据。
- `docs/adr/ADR-design-012-data-ownership.md`：§5 第 1/4 步、三段 AC1 说明（BL-1/BL-2 改为「已裁决」并作废其回滚路径）、新增 BL-8 说明、破坏表首行。
- `openspec/changes/design-adr010-carrier/proposal.md`：门禁重写（剩两道门 = 010 Status + BL-9）、Why、What Changes、AC-C0-1…C0-8、Impact。
- `openspec/changes/design-adr012-data-ownership/proposal.md`：仅同步其对 AC1(b) 的引用口径（**不动**已实施 change 的其余结论）。
- `.rddf/roadmap.md`：BL-1/BL-2 改判、新增 BL-8/BL-9、Status 方针行、change 0 行、顺序依据行与破坏表。
- `compiler/tests/test_landing_order.py`：`0_ALL` 窗口、路径集**相等**判定、`change0_content_violations` / `plan_fixture_content_violations` 两条解析级判据、`is_delivery_path` 三处、新增 `Change0ContentTest`（真夹具，未落地即 skip）与 `Change0CheckerSelfTest`（**9 条反例自检**）。
- `compiler/tests/test_predicate_source.py`：G-b 扩到带参式、新增 G-h、三条新反例自检。

## 守卫自己抓到的一处自我违规（记录，不掩盖）

改完 ADR-010 §8 后 `test_no_definition_copies_outside_truth_source` **报红**：我在 §8 描述守卫改动时把 `E_unselect(G) =` / `V_cur(G) =` 两个定义式写进了 ADR（引用方），正好命中 G-b/G-h。⇒ 已改成不带 `=` 的指称写法。⇒ 这条**同时是 G-a…G-h 机制有效性的现场证据**：连改文档的人（我）都会顺手抄定义。

## 验证与状态

- 守卫：`python3 -m unittest discover -s compiler/tests` ⇒ **75 项，6 skipped**（本批 +13 项、+2 skip）；`sha256sum -c compiler/fixtures/SHA256SUMS` ⇒ **6/6 OK**（夹具与 schema 本批零改动）；design 测试 **82 项全绿**。
- 全系统沙箱回归：**待跑**（收尾必做，见下方残留）。
- ADR Status：**维持 `Draft`**（用户选定路径 B）。change 0 与 change A：**维持 `blocked`**。
- BL-6 stale 窗口：**仍开启**（路径 B 不动夹具 ⇒ 关闭提交未产生）。

## 残留（本批不做，交下一批）

| # | 内容 | owner |
|---|---|---|
| R1 | **BL-9**：CHOICE 节点自身 6 个字段的取值来源（是否需再登记一条 D） | architect |
| R2 | critic 第 5 轮 + oracle 复审（只验本批 BLOCKER 是否闭合）——**额度已获用户批准，本批未消耗** | architect |
| R3 | `.rddf/improvements/design-e2e-flow.md` 的状态标记更正 + change 0 范围表述（现写「补该 CHOICE 与 `assesses.note`」，未含 D24 的全候选口径） | planner |
| R4 | 010 的 Status 转换（签批判据 S1–S4）与 change 0 解除 blocked | architect |
| R5 | BL-7（ADR-012 三处文本与 ADR-011 AC8 第 6 条的漂移） | architect |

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
| B1 | P2 缺「求值图」⇒ (g) 与 I14 / `expected_hash` 互斥；`V` 与 P2 会分裂成两份定义 | **采纳主体、降级其时序**：真源加 `E_unselect(G)` + 新增 **P2c**；三处引用方各写明求值图。⚠️ 它称「S5 `expected_hash` 漂移 ⇒ ADR-008 AC7 先红」**不成立**：AC7 前件是「仅新增 ADR/DESIGN **节点**」，`rejected_in` 是**边**，且 `ADR-008:112` §5 第三行本就把「补 `rejected_in` ⇒ 收缩 ⇒ 重确认」写成**设计内后果** ⇒ 真实症状两条（条件 4 假绿 + I14 候选域二义），非三条 |
| B2 | 求值基准是新方向性选择 ⇒ 必须先登记 D24 | **采纳**，按 D24 → 真源 → 引用方 顺序落笔（D24 与真源同一提交原子） |
| B3 | 决策陈述未同步 ⇒ 文档内自相矛盾 | **采纳并扩面**：除它列 6 处，另扫出 §2「`costs` 为空 ⇒ 不建该候选项」为第 7 处过滤残留，一并改 |
| B4 | 转 `Accepted` 的两道门未闭合（010 §8 planner 行 / roadmap「不推进 Status」方针行） | **按用户选的路径 B**：本批不转 Status；roadmap 方针行改写为「003/008 维持原方针；010 已开轮但本批仍 Draft」；planner 行标「实质已完成、标记待更正」，其内容归 planner |
| B5 | `[未可判:008]` 归因错误 ⇒ 永久空洞 | **采纳**：签批小节改**三态** `[已可判]` / `[待实现:design-gate-machine]` / `[未可判:ADR-008]`，并明文「不可判定 ≠ 通过」沿用 §6 末行 |
| SF | plan 夹具无内容判据 | **采纳并修正口径**：新增 `plan_fixture_content_violations`。⚠️ 它建议的 `plan.design_hash == handoff.design_hash` 在 change 0 处**恒假**（`handoff.json` 仍是 BL-6 窗口内旧值）；我差点把它写进 AC1(b)⑤，自纠后改为「两键均已变 + `computed_from == design_hash` 字符串相等」，「等于活图 `h(g)`」委托 plan 层回归（不在 `compiler/` 写第二份 `h()`） |
| NIT | 建议新增守卫 G-i（求值图指派只出现在真源） | **不采纳**：引用方被**允许**写「求值图 = 快照图，见 P2」的指派，与禁写对象重叠 ⇒ 必然误红。改由 G-b 的带参定义式承载 |

## 范围扩张的承认（不静默）

我原先声明「只动 AC1、不动 AC2–AC10」。**该边界守不住**：采纳 (g) 后 AC2 第 5 反例（「题内含 violated 候选 ⇒ FAIL」）与新口径直接对立、AC10（「该候选不在 `options[]`」）直接为假 ⇒ 不存在不动 AC2/AC10 的等价写法。本批因此触及 AC2/AC10/§1/I12⑤/§6/选项表/已知限制/§8，并连带 008、009、stage-validation、ADR-001、真源、两份 proposal、roadmap、两份守卫测试。

## 本批实际落点（6 个提交，含本台账自身）

`686c95a` 真源 + D24 + 三处引用方 + G-b/G-h 守卫 ｜ `650e60e` `test_change0_path_set` 改相等 + 两条解析级判据 + 9 条反例自检 + `is_delivery_path` ｜ `f9720ea` 修 `0_ALL` 窗口右界（关闭提交早于 change 0 时不得静默 skip）｜ `d6eadde` ADR-010 第 5 版 + ADR-012 §5 + 两份 proposal ｜ `eb176d0` roadmap + 本台账 ｜ `3397e88` 交接横幅。

- `compiler/tests/test_landing_order.py`：新增 `FROZEN_0`、`0_ALL` 窗口（首个改夹具的提交 → 关闭提交之前）、`path_set_equal_violations`、`change0_content_violations`、`plan_fixture_content_violations`、`Change0ContentTest`（真夹具未落地即 skip）、`Change0CheckerSelfTest`（9 条）；三处 `is_artifact_path` → `is_delivery_path`；`git()` 加 `-c core.quotePath=false`（M7）。
- `compiler/tests/test_predicate_source.py`：G-b 扩到带参式与缺参旧式、新增 G-h；三条反例自检（带参副本能抓 / 裸调用不误报 / 谓词行锚点）。

## 守卫抓到我自己（记为机制有效性的现场证据）

写完 ADR-010 §8 后 `test_no_definition_copies_outside_truth_source` **报红**：我在描述守卫改动时把 `E_unselect(G) =` / `V_cur(G) =` 两个定义式写进了 ADR（引用方），正好命中 G-b/G-h。⇒ 改为不带 `=` 的指称写法。**连改文档的人都会顺手抄定义** ⇒ 单靠散文纪律不够，G-* 守卫是必要的。

## 验证与状态

- 守卫 `python3 -m unittest discover -s compiler/tests`：**75 项 / 6 skipped**（本批 +13 项、+2 skip）；`sha256sum -c compiler/fixtures/SHA256SUMS`：**6/6 OK**（夹具与 schema 本批零改动）；design 测试 **82 项全绿**；沙箱全系统回归 **82 / 21 / 16 全绿**。
- `ADR-design-010`：**维持 `Draft`**（路径 B）。change 0 / change A：**维持 `blocked`**。BL-6 stale 窗口：**仍开启**（本批不动夹具 ⇒ 无关闭提交）。提交序列末位（本条台账之前）为 `3397e88`。

## 残留（本批不做）

| # | 内容 | owner |
|---|---|---|
| R1 | **BL-9**：CHOICE 节点自身 6 个字段的取值来源（是否需再登记一条 D）⇒ change 0 的硬前置 | architect |
| R2 | oracle + critic 各 1 次**闭合确认**（只验本批 BLOCKER）——额度已批、**未消耗** | architect |
| R3 | improvement 的状态标记与 change 0 范围表述（现未含 D24 的全候选口径） | planner |
| R4 | 010 的 Status 转换（签批判据 S1–S4）与解除 change 0 blocked | architect |
| R5 | BL-7（ADR-012 三处文本与 ADR-011 AC8 第 6 条的漂移） | architect |
