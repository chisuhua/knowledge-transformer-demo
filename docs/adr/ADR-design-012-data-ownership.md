# ADR-design-012 · 「数据归属」维度的载体：在 `OPTION` 层新增 `data_ownership`

## 元数据

| 项 | 值 |
|---|---|
| Status | **`Accepted`**（2026-12-28 转正批次；起草审稿闭合 —— 第 3 版：v1 的「归属层 = `DESIGN` 层」经 oracle 第 1 轮 `REJECT` 推翻重写；v2 经 critic 第 1 轮 `REJECT`（3 BLOCKER）修正；critic 复审 `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / 零 BLOCKER（B1–B3 全闭合）；oracle 未给最终 `APPROVE`（不虚标）；复审后自查 X1–X9 已落盘 / 登记 backlog。原「未转 `Accepted`：`ADR-001` 规定真实模型垂直切片是转 `Accepted` 的硬前置」为口径误记 —— 该条是 `ADR-design-001` 自身签批判据、非全局门槛，且该切片已由 change `design-e2e-vertical-slice` 完成并归档（2026-12-20），见 Verification 转正注。**Accepted = 决策生效，不等于 Verification AC1–AC7 已勾选**（复选框保持 `[ ]`）；转正审稿见 `.rddf/reviews/ADR-design-012-acceptance-review.md`） |
| Date | 2026-12-13（**2026-12-22 BL-7 文本同步**：§5 第 5 步 / §后果风险 / §已知限制 与 `ADR-design-011` AC8 第 2 / 6 条对齐）；2026-12-28 转正批次 |
| Author | architect session（本仓库） |
| Parent | `ADR-design-001`（**D11** 的归属对象；本文新增登记 **D23**）、`ADR-design-009`（决策二条件 1）、`ADR-design-010`（`difference` 派生规则、定义 D） |
| 关联 change | `design-adr012-data-ownership`（`openspec/changes/archive/2026-12-15-design-adr012-data-ownership/proposal.md`；**已实施并归档** 2026-12-15；实现 `66befd0` / 归档 `8f3ff10`；change 级 D1–D10 中 **D7 判红**（三份反例图自始 schema 拦截的既存缺陷）→ 由 `design-e2e-counterexample-graphs` 闭合）；`design-e2e-counterexample-graphs`（BL-5：三份反例图重建 + 指定缺陷码断言；**已实施并归档** 2026-12-26；实现 `4c75b80` / 归档 `84f8bf0`；verify `.rddf/reviews/design-e2e-counterexample-graphs-verify.md` 6/6 AC pass）；`design-gate-machine`（AC5/AC7 的 G2 条件 1 三维机判实现；**已实施并归档** 2026-12-21；verify `.rddf/reviews/design-gate-machine-verify.md` 18/18 AC pass） |
| AC 映射 | 本文 Verification 章 **AC1–AC7**（前瞻判据形态）⇒ 逐 AC 映射（**change 级验收 ≠ 本文 Verification 全通过**；复选框保持 `[ ]`）：**AC1 → `design-adr012-data-ownership` D5/D9 + `compiler/tests/test_landing_order.py`**（提交序 + 冻结路径集 + 级联断言）；**AC2 → 同 change D1–D4 + `compiler/tests/test_data_ownership.py`**；**AC3 → 同 change + `compiler/tests/test_predicate_source.py` G-g 守卫**（P9 只留指针）；**AC4 → 同 change + `ADR-design-001` D23 / D11 行**；**AC5 → `design-gate-machine` AC-1（部分：二维全同第三维不同正例无直接持久测试，见报告）**；**AC6 → 同 change**（I0–I14 集合不变；schema 子集校验同 AC2）；**AC7 → `design-gate-machine` AC-1（部分：写死常量对未落测试，见报告）**；逐项证据 / 边界见 `.rddf/reviews/ADR-design-012-acceptance-review.md` |
| 审稿报告 | 起草：`.rddf/reviews/ADR-design-012-data-ownership.md`（oracle 第 1 轮 `REJECT` + critic 第 1 轮 `REJECT` + critic **复审** `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / 零 BLOCKER）；转正（2026-12-28）：`.rddf/reviews/ADR-design-012-acceptance-review.md` |
| 验收证据 | `design-adr012-data-ownership`（`openspec/changes/archive/2026-12-15-design-adr012-data-ownership/proposal.md` D1–D10；实现 `66befd0`；D7 判红 → `design-e2e-counterexample-graphs` 闭合：verify `.rddf/reviews/design-e2e-counterexample-graphs-verify.md` 6/6 AC pass）；`design-gate-machine`（verify `.rddf/reviews/design-gate-machine-verify.md` 18/18 AC pass；AC-1）；**change 级 ≠ 本文 Verification 全通过（AC1–AC7 保持 `[ ]`）** |
| 谓词真源 | `docs/architecture/design-e2e-predicates.md` — 条件 1 的判据形状提升为 **P9** `structural_difference`；本文与 009 / stage-validation 只引用编号，不重述定义式 |

## 背景与问题

`ADR-design-001` 偏离 **D11** 登记：源方案 §7.3 条件 1 要求「组件划分 / 通信机制 / **数据归属** 任一维度不同」，而本仓 `ADR-design-009` 决策二条件 1 只判前两维，理由写的是「数据归属维度无图内载体」。

**要解决的问题**：这个收窄是「做不了」还是「做错了地方」？若是前者，正确修法是在**候选层**补一个载体；若是后者，收窄应当被**正式化**而不是靠一句「无载体」带过。

### 取证结论（均为实测，可复核）

| # | 事实 | 证据 |
|---|---|---|
| F1 | `OPTION` 分支**无**任何数据归属字段，且 `additionalProperties: false` ⇒ 候选层要承载该维度**必须**改 schema | `graph.schema.json` OPTION 分支：`required = [id,type,instance,style,decomposition,mechanisms,costs]`、`additionalProperties: false`（`:393-436`） |
| F2 | 源方案把该维度写成 **OPTION 层**判据，但**两处节点定义里都没有它的载体**：OPTION 行只有「风格/划分/机制/代价」，DESIGN 行无任何数据归属字段 ⇒ **源方案在该维度上无载体定义（内部不一致，性质同 D3）** | `设计编译器架构方案.md:516`（条件 1 原文）、`:297`（OPTION 行）、`:299`（DESIGN 行） |
| F3 | `DESIGN` 层有**两个相关但可选**的载体：`decomposition[].kind == "data"`（数据类组件）与 `data_flow[]`（`{from,to,payload,mode}` 数据流向）。**填充率不同**：`data_flow` **5/5** 夹具全填；`kind:"data"` **4/5**——`case4` 的 DESIGN 无 data 类元素（其数据归属只写在 `responsibility` 自由文本里，如 `case4/graph.json:492`）。二者**均为可选字段**（DESIGN 分支 `required` 不含 `interfaces`/`data_flow`） | `graph.schema.json` DESIGN 分支（`:677-685` 的 `required`）；逐夹具 `grep -o '"kind": *"data"'`：`sample`2/`case`4/`case2`2/`case3`2/**`case4`0** |
| F4 | **`DESIGN` 层在结构上无法表达「候选之间的差异」**：`DESIGN` 在 **S5** 按**已选定的 ADR** 创建（`adr_ref` 指向单个 ADR），S5 时只有一个方案被选中 ⇒ 「候选 A 与候选 B 的数据归属不同」在 `DESIGN` 层**没有表达位置** | `stage-validation.md` §2 阶段表（S5 行：`ADR, DESIGN`）；DESIGN 分支 `required` 含 `adr_ref`（单数） |
| F5 | 源方案把「组件划分 / 职责 / 接口草案」放在 **DESIGN 细化层（S5.5，Author 写）** ⇒ **职责**在 DESIGN 层，而条件 1 要的**候选间维度**在 OPTION 层 ⇒ 源方案把两个不同层的概念并置 | `设计编译器架构方案.md:84` |
| F6 | `data_flow` **已被投影消费**（`project.py:236` 把 `n.get("data_flow", [])` 写进产物）⇒ 用户在架构文档里**已能看到**最终方案的数据流 | `project.py:236` |
| F7 | 实践中数据归属分歧**常伴随组件命名差异**：`case4/O-001` 的 `decomposition = [pos, central-db]` vs `O-002` 的 `[pos, local-store, quota, reconcile]` ⇒ 两维判据**已经**能识别该分歧 | 五份夹具的 `OPTION.decomposition` 实际取值（逐份读出） |

### v1 被否的原因（oracle 第 1 轮）

| # | finding | 处置 |
|---|---|---|
| R1 | v1 写「五份夹具**全部**已填这两个载体」⇒ 不成立：`kind:"data"` 只有 4/5（`case4` 为 0） | §取证 F3 拆成两个载体分别计数，并注明二者均为可选 |
| R2 | v1 把源方案定性为「**时序错配**」⇒ 未证实：条件 1 确实把该维度写成 OPTION 层判据，源方案是**该维度无载体定义**（内部不一致，性质同 D3），不是「放错时点」 | 全文框定改写（§决策 / D23 / ADR-001 的 D23 行） |
| R3 | v1 的「补偿要求」同时写成「必须」「advisory」「与已登记风险同形」⇒ 三重身份互相拆台，实施方无法判定自己是否合规 | **删除该义务**（§决策第 3 条） |
| R4 | v1 的补偿要求**在结构上只能以伪差异满足**：两个候选若两维完全相同、仅数据归属不同，`OPTION` 分支 `additionalProperties:false` + 两维均为 `string[]` ⇒ 除「改名」外无第三条路 ⇒ 二难 | 既然二难 ⇒ 不设该义务（并记录二难本身，作为否决 B 的理由） |
| R5 | v1 的 AC1/AC2「五份夹具字节不变」与 change 0 的夹具改造**直接冲突** ⇒ 「本决策不改夹具」漂移成「禁止别人改夹具」 | AC1 改为**只约束本决策的落地 change**，并显式声明**不禁止后续 change**；落地顺序约束单列（§5） |
| R6 | v1 的 AC5 无判别力：前提里的 `data_flow` 子句是**惰性**的（`difference` 的派生输入只有两维），删掉它断言仍成立 ⇒ 在「数据归属被完全忽略」的世界里也会通过 | AC5 改为**正反成对**的机判断言（§Verification） |
| R7 | v1 漏改三处交叉引用：`stage-validation.md:111` 仍写「无图内载体」；`design-e2e-predicates.md:3` 仍写「D1–D22」；条件 1 的判据形状在两处各写一份（ADR-009 决策二 + stage-validation §4）⇒ 下一轮注定漂移 | 三处全部同步；条件 1 的判据形状提升为真源编号 **P9** |
| R8 | v1 对选项 A 的否决理由含**事实夸大**：「改 schema ⇒ 五份夹具必改」不成立（新增属性不使旧夹具失效）；「撞 ADR-003 §2 红线」不成立（该红线只覆盖夹具，且 `graph.schema.json` 的不变性是 ADR-003 **自身**的 AC） | 选项表按事实重写（§选项对比表），并写明 A″ 的真实成本与真实否决理由 |

## 决策

**在 `OPTION` 节点新增 `data_ownership` 字段（必填，字符串数组，`minItems: 1`）；G2 条件 1 的判据形状升为三维析取：`decomposition` ∨ `mechanisms` ∨ `data_ownership`，三个维度各按「集合不等」判定。**

### 1. 为什么载体必须在 `OPTION`（候选）层

| 判据 | 依据 |
|---|---|
| **条件 1 问的是「候选之间」的差异** | 条件 1 原文：「`OPTION` ≥ 2 且至少一对存在 `structural_difference`」 |
| **`DESIGN` 层结构上无法表达候选间差异** | `DESIGN` 在 S5 按**已选定的单个** ADR 创建（`adr_ref` 单值）⇒ G2 时刻尚无任何 DESIGN 节点，更无「候选 A 的 DESIGN」与「候选 B 的 DESIGN」可比较（F4） |
| **源方案自己也没给载体** | F2：条件 1 把它写成 OPTION 层判据，但 OPTION/DESIGN 两处定义都没有它的字段 ⇒ **源方案该维度无载体定义**（内部不一致，性质同 D3）⇒ 本仓必须**选一个载体**，而不是继承一个不存在的时序安排 |
| **F5 的解释力** | 源方案把「职责」放在 DESIGN 细化层，却要求在 OPTION 层判「数据归属」⇒ 两个层级的概念被并置 ⇒ 收窄是源方案内部不一致的下游后果，**责任在本仓的 D23 登记**，不在「图里没有所以没法做」 |

**结论**：载体选 **`OPTION` 层**（候选层），与源方案条件 1 的判据层一致；`DESIGN` 层的 `data_flow` / `kind:"data"` 是**最终方案的数据流**（F6，用户在架构文档可见），**不承担候选间比较**。

### 2. 新字段规格

| 项 | 值 | 理由 |
|---|---|---|
| 字段名 | `data_ownership` | 与源方案用词一致，便于对照 |
| 类型 | `{"type": "array", "items": {"type": "string", "minLength": 1}, "minItems": 1}` | **判定口径**与 `decomposition` / `mechanisms` 同构（三者都是集合相等比较）；**字段规格**刻意**不同构**（既有两维 schema 无 `minItems`、允许空数组；第三维强制非空且元素非空串） |
| 必填 | 是（进 OPTION 分支 `required`） | 可选字段会被**静默省略** ⇒ 维度整体失效且无人察觉（这是可选路径被否的核心理由） |
| `minItems: 1` | 是 | 空数组等于「没声明归属」，与省略同形 ⇒ 不允许空 |
| `minLength: 1`（元素层） | 是 | 挡空字符串元素（`[""]`）。⚠️ **挡不住纯空白**（`["   "]`）与**语义占位**（`["无"]`）——schema 层做不到 `strip` 与黑名单 ⇒ 这两条由**夹具 lint**（builder 侧测试）承担，登记为 §已知限制 |
| 值格式 | **规范**（不是示例）：`<数据或组件> : <归属声明>`，一项一条归属声明 | 但**判据不解析它**（只做集合相等比较，**口径见 P9**）⇒ 格式漂移**不可机判**，由夹具 lint 兜 |
| 值的质量 | 非空白、非占位（占位黑名单：`无` / `N/A` / `-` / `TBD` / `待定`） | 「确实无数据归属」的方案**也要写一句指名持有者的话**（例：「无独立数据存储：状态仅存在于 X 组件内存」）⇒ 两个都无 ⇒ 集合相等 ⇒ 仍可比较，且不与「省略」同形 |
| 写入者 | **Architect**（S3 写 OPTION 时） | OPTION 字段本就是 Architect 的写集（`stage-validation.md` §2：S3 只收 Architect）⇒ **不新增权限条目、不新增 D**。⚠️ **但**：`apply_patch` 的**字段级 allowlist** 须在 change `design-e2e-runtime` 把 `data_ownership` 列入 Architect 可写字段，否则 Architect 写它会被鉴权拒 ⇒ **下游义务**，登记在 §已知限制 |
| 取值词表 | **非决策（显式不裁决）** | 收紧词表属另一决策；本文只声明「本决策的效力不依赖它被收紧」（见 §已知限制） |

### 3. G2 条件 1 的判据形状（真源 = **P9**）

判据形状提升为共享谓词 **P9 `structural_difference`**，落 `docs/architecture/design-e2e-predicates.md`（**定义体只在真源**，本文不保留副本）；`ADR-design-009` 决策二与 `design-e2e-stage-validation.md` §4 **只引用编号、不保留表达式副本**（v1 遗留的「两处各写一份」问题，R7）。

P9 的三维度与口径（同一口径、集合相等比较、禁止语义分类比较、析取形状、`data_ownership` 必填非空）以真源为准；本决策只负责**第三维的载体规格**（见 §2）与**登记 D23**（见 §6）。

### 4. 补偿要求：**不设**

v1 曾要求「Architect 必须让两维体现数据归属差异」⇒ oracle R4 证明这在结构上**只能以伪差异满足**（改名 / 加描述性字符串），且「必须 + 不可机判 + 与已登记风险同形」三者互斥（R3）。

**本文不设任何补偿义务。** 理由：新增第三维后，数据归属差异**有专属通道**，不再需要挤占另两个维度。

### 5. 落地顺序（**硬约束**）

| 序 | 动作 | 为什么必须这个序 |
|---|---|---|
| 1 | `ADR-design-010` 走完 §8 同步清单（**其 Status 仍不变更**，但依据已换：010 第 5 版已修完判据、只剩 BL-9 与 planner 状态标记两道门 ⇒ 不再是「额度已尽、靠落地红灯判分」） | 010 的 AC1 已在第 5 版把基准与提交边界**写死**（见下三段）⇒ 本文**不再自采读法**，也不再替 010 解释 AC1 |
| 2 | 新 change `design-adr012-data-ownership`：改 schema（`OPTION` 增 `data_ownership`）+ **全部 8 份图**（5 份主夹具 + 3 份反例图）的 **24 个 OPTION 节点**补该字段 + **首次建立** `compiler/fixtures/SHA256SUMS` + **下游级联同批刷新**（见下方「⚠️ 下游级联」） | ① schema 与夹具**必须同批**，否则中间态 schema 与夹具不一致 ⇒ 34 项回归红；② **反例图也必须补**（`graph-broken.json` / `graph-pregate.json` / `graph-nodegate.json`）——否则它们会**先在 schema 层被拦**，旧的门禁演示断言**假绿**；③ `compiler/` 此前不存在 ⇒ 清单是**首次建立**而非「重算」（无基线可比），建立后即为后续 change 的字节守卫基线 |
| 3 | change `design-projection-hardening`（投影器 fail-closed + 时钟 + `validate` 拆分） | **ADR-003 AC7** 要求该 change 验收时 `Positive.test_all_cases_pipeline` 的 DecisionMatrix 步骤**唯一失败原因是 `MISSING_ARCH_RECOMMENDATION`** ⇒ **它执行时夹具里必须还没有载体** ⇒ **必须早于 change 0** |
| 4 | change `design-adr010-carrier`：五份主夹具新增**恰好一道**架构选型 CHOICE（`options[]` = `OPTION` 全集，**不过滤**，见 010 偏离 **D24**）+ 给既有 `assesses` 边补 `note` + **同批重算下游 plan 夹具的 `design_hash`** | 010 **AC1(b)**（第 5 版已改写）要求 change 0 的提交路径集**恰等于** {五份 `graph.json`、2 份 plan 夹具、`compiler/fixtures/SHA256SUMS`}，且**既有节点字段差异集为空** ⇒ 第 2 步的 `data_ownership` 补齐若排在后面，就会落进本条的差异集 ⇒ **必须排在第 2 步之后** |
| 5 | **交付包重投影迁移提交**（候选全集 `U` = `workflow-transformer/design/*/artifacts/*.json` ∪ `workflow-transformer/design/*/handoff.json` 的已跟踪路径集，当前 **60 份** = 55 artifacts + 5 handoff；关闭提交的路径集 = **机判变化子集 `E`**（`E = U` 中 `C^` 字节 ≠ `fresh_C[p]` 者），**不写死 55 / 60**；**独立一次提交**，与逻辑改动分提交） | ⚠️ **只能在 change 0 之后**：`ADR-003` **AC3** 规定「推荐源缺失 ⇒ 整次中止、**零 artifact 写出**」，而 change A 执行时夹具里**还没有载体**（AC7 的前提）⇒ **change A 处不存在可重投影的产物**（重投影写出 0 份 ⇒ 提交是空的）⇒ 重投影必须等载体落地（change 0）后执行。⇒ 载体落地后投影恢复成功 ⇒ 此处才可重投影。⚠️ **口径以 `ADR-design-011` AC8 第 2 / 6 条为准**（2026-12-22 修订；**BL-7 闭合**）：`handoff.json` 归该独立关闭提交、按**字节实际变化**判定（变化时并入，不变时不得为凑 `M` 伪改、可不入提交）；例：ADR-004 落地预期 `E` = 55 份 artifacts、5 份 handoff 字节不变不进入提交 |

⚠️ **下游级联分两类（2026-12-13 builder 实施期事实更正，X5 → X6 两版；待 architect 确认）**：

| 类别 | 触发源 | 失效表现 | 处置 |
|---|---|---|---|
| **输入侧级联**（plan 夹具的 `design_hash` / `critical_path.computed_from`） | 改 design 图 ⇒ `h(g)` 变 | plan 层回归报「计划的 design_hash 与当前设计不一致，需重算」 | **同批重算**（第 2 步已做；第 4 步**必须**做 —— 其 AC-C0-8 的冻结路径集须补这 2 份 plan 夹具） |
| **输出侧级联**（`artifacts/**` 的 `graph_hash` / `design_hash`） | 改 design 图 ⇒ `h(g)` 变 | 已提交的产物与源图脱节 | **只能在载体落地后**执行一次 ⇒ 归第 5 步（change 0 之后）。⚠️ change A 处**不可执行**（ADR-003 AC3 零写出）——**该冲突已由 BL-4 裁决消解**：`ADR-011` AC8 已重写为「**独立关闭提交**」（内容判据 + `E`/`U` 机判；2026-12-22 修订），不再挂在 change A 名下；**BL-3 的旧表述「与时钟注入同批」同随该重写作废**（「同批」现只对输入侧成立） |

⇒ ⇒ 因此顺序是 **012 → change A → change 0 → 重投影**；第 5 步**保留**（X5 曾删除它，X6 已证伪该删除）。
⇒ ⇒ **BL-3 的解法（修订）**：「同批」的锚点 = **该 change 自己造成的失效**，但**只对输入侧级联成立**；输出侧级联的锚点是「**载体已落地**」⇒ **不得并入「同批」**。
⇒ ⇒ **哪一段顺序是硬的**：「change A 早于 change 0」（ADR-003 AC7/AC7′）与「012 早于 change 0」（ADR-010 AC1(b)）是硬的；**012 与 change A 之间的相对次序未被任何 AC 约束** ⇒ 不得当作硬约束（见下方「顺序被打破时哪一条先红」末行）。

✅ **关于 ADR-010 的 AC1(a)（BL-1，已由 010 第 5 版裁决闭合）**：本文此前自采的读法已被 010 自己的 **AC1(a)** 取代——**基线 = 010 落地 change 首个提交的父提交**，且 AC1(a) 定性为**落地期判据**、不是签批判据。本文不再代其解释。⚠️ 另一侧事实同时写死：读法「相对 010 起草时不变」自 `66befd0` 起**恒假且不可恢复**（历史不可改写）⇒ 它不是候选读法，roadmap BL-1 的「回滚路径：改选读法 (a) 则本文 §5 顺序须重新裁决」**同时作废**。

✅ **关于 ADR-010 的 AC1(b)（BL-2，已由 010 第 5 版裁决闭合）**：原「change 0 时五份 `graph.json` **仅**新增该 CHOICE」的字面读法与 change 0 的既有范围（补 `assesses.note`，实测五份夹具 12/15/21/12/15 条 `assesses` 边**当前均无** `note`）互斥 ⇒ 010 已把它改写为**路径集相等 + 解析级内容判据**，并绑定到 `compiler/tests/test_landing_order.py` 的具体断言。**本文 §5 的排序结论不变**：承载从「仅」字面迁到「既有节点字段差异集为空」+ `CONSTRAINTS` 的顺序断言。

⚠️ **BL-8（第 5 版新增，反转 010 v4 的物化期过滤）**：010 §1 原要求「被硬驱动因子判 violated 的候选在物化时即被过滤」，但按 S4 口径求值时 `case2`/`case3`/`case4` 各只剩 **1 个**候选，与 `graph.schema.json` 的 `options.minItems = 2` 和 **P7** 定义 D 的 `len ≥ 2` 互斥；且被过滤的候选永远拿不到 `rejected_in` 边 ⇒ 与 **P2b** 互灭。⇒ 010 第 5 版改为「全候选入题 + 选择期阻断」，并给 **P2** 加求值图参数、新增 **P2c**（真源均在 `docs/architecture/design-e2e-predicates.md`）。**对本文的影响：无**——`data_ownership` 的载体与 P9 三维判据不受该反转影响；第 2 步已落地的 24 处补齐仍按原冻结路径集判定。

**顺序被打破时哪一条先红**：

| 破坏方式 | 先红的判据 |
|---|---|
| change 0 排在 change A **之前** | 投影器已 fail-closed 而夹具已有载体 ⇒ `Positive` 的 DecisionMatrix **成功** ⇒ **ADR-003 AC7 先红**（且 32 项非 Positive 仍绿 ⇒ 红得「不显眼」） |
| 012 的 change 排在 change 0 **之后** | change 0 的提交 diff 会**同时**含「CHOICE 节点」与「24 处第三维补齐」⇒ 命中 **ADR-010 AC1(b)** 的「既有节点字段差异集为空」+ **本文 AC1 的提交序断言先红**，两个 change 的归因不可分离 |
| 012 的 change 与 change 0 **同批** | 两个 change 的 diff 混在一起 ⇒ 两个 ADR 的 AC **归因不可分离** |
| 重投影排在任何夹具改动**之前** | artifact 基线与夹具不一致 ⇒ **回归红**（ADR-011 AC8） |
| 重投影排在 change 0 **之前** | 载体未落地 ⇒ 投影按 ADR-003 AC3 **整次中止、零 artifact 写出** ⇒ 重投影写出 0 份 ⇒ **提交为空**，ADR-011 AC8 的「旧 artifact 已刷新」**不成立**（无判据先红 ⇒ 只能靠人工读提交发现 ⇒ 属「静默失效」） |
| 012 的 change 排在 change A **之后** | **无判据先红**（输入侧级联同批重算即可；输出侧级联由第 5 步兜底）⇒ 该相对次序**不是**硬约束，只是惯例 |
| 012 的 change 与 change A **互换** | **无判据先红**（硬约束只有「两者都早于 change 0」）⇒ **不得把惯例当硬约束** |

### 6. 偏离登记（新增 D23）

| # | 源方案条目 | 本文取舍 | 理由 | 归属 |
|---|---|---|---|---|
| **D23** | §7.3 条件 1「组件划分 / 通信机制 / **数据归属** 任一维度不同」 | **登记条目（取舍与理由）见 `ADR-design-001` 偏离表的 D23 行**；本文**不复制**该行的取舍/理由（副本即漂移源）。本文自身的裁决要点 = ① **载体规格**（§2）② **判据形状指针**（**P9**，§3）③ **落地顺序**（§5） | 见 `ADR-design-001` D23 行 | **ADR-design-012**（本文） |

**D11 的处置**：D11 **不再作为收窄依据**——它记录的事实（「`OPTION` 无数据归属字段」）在本决策生效后**不再成立**（字段已新增）⇒ D11 由本文**闭合**（不是撤销，是「该缺口已按 D23 补齐」）。

### 7. 范围边界

- 本文**只**裁决「数据归属维度的载体与条件 1 的判据形状」；**不**改 `ADR-design-009` 条件 1 的**措辞以外**任何内容、**不**改 `ADR-design-010` 的派生规则与定义 D、**不新增 I 编号**（I0–I14 集合不变；⚠️ **但**新增一条 **schema 结构约束**——第三维必填非空，它是可机判的，只是不占 I 编号）。
- 本文**不**收紧 `data_ownership` / `DESIGN.data_flow` 的取值词表（属另一决策）。
- plan / exec 两维不在本文范围（结论**不得**外推）。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| **A″. `OPTION` 新增 `data_ownership`（必填），条件 1 升三维（选定）** | 采纳 | ① 与源方案条件 1 的**判据层一致**（候选层）；② 载体层与条件 1 的问题形态匹配（F4：DESIGN 无法表达候选间差异）；③ **可机判**（集合相等，同口径）；④ **判定面可区分第三维差异**（G2 条件 1 能把「仅归属不同」与「完全同构」分开；**用户侧是否显示第三段见 §已知限制（未决）**；展示面文案归 ADR-010 的 `difference` 派生规则，本文不覆盖）；⑤ **必填** ⇒ 不会静默失效。**真实成本**（按事实写）：一次 schema 增量 + **8 份图的 24 个 OPTION** 各补一字段 + **首次建立** `compiler/fixtures/SHA256SUMS`（`compiler/` 此前不存在 ⇒ 无基线可比）+ 一个新 change + planner 修订 improvement 的五处约束；**新 optional 属性不会使旧图失效**，但**必填**字段要求本 change 内同步补齐（含三份反例图，否则它们会先在 schema 层被拦 ⇒ 旧的门禁演示断言假绿）。**不需要**修订 ADR-010 的判据（顺序约束见 §5） |
| B. 归属层 = `DESIGN` 层 + 在两维上补偿性表达 | 否决 | 补偿要求**结构上只能以伪差异满足**（R4：`OPTION` 两维是 `string[]`、无结构位）；且「必须 / 不可机判 / 与已登记风险同形」三重身份互斥（R3）；且 `DESIGN` 结构上无法表达候选间差异（F4）⇒ 它的补偿要么为空、要么在制度化伪差异 |
| C. 判定下移到 S5/S6 并机判 | 否决 | 时序上无效：G2 早已冻结选择，S5/S6 只能**事后审计**，对「用户知情选择」无贡献 |
| D. 维持现状、只把代价写实 | 否决 | 等于把 D11 永久化；但 D11 的事实（`OPTION` 无该字段）在 A″ 下**已不成立** ⇒ 留着即失真。且「用户看不到数据归属分歧」是 F7 之外的**真实功能缺口**（纯归属分歧会被条件 1 误杀） |
| E. 在既有 `OPTION.decomposition` 上加 `data:` 前缀约定（零 schema） | 否决 | ① 约定是**软承诺** ⇒ 若 Architect 不遵守，维度**整体失效且无人察觉**（可选字段被省略的同一类缺陷）；② 把「组件划分」与「数据归属」两种语义塞进同一数组；③ 判定须从数组里**按前缀筛子集**，比「同一口径的三个集合」更易实现漂移。**它确实零 schema**，但用「维度可能整体不存在」换「一处 schema 增量」不划算 |
| F. 借 DRIVER 通道间接推断（不设专属维度） | 记为**支持性论据**，不单独成案 | 条件 2 已强制每个 `(OPTION, DRIVER)` 恰好一条 `assesses` ⇒ 真正重要的归属分歧通常会表现为评估差异，因而在评估矩阵中可见。但**不保证**：两个候选可对全部 DRIVER 评估相同而仅归属不同 ⇒ 仍会漏判 ⇒ 不能替代专属维度 |

### A″ 的取舍诚实记录（oracle 建议 9）

A″ 在「用户知情」目标上**优于** B/E/F：差异以**带标签**的形式进入**判定**（第三维有专属通道），而 B 下判定只能看到组件改名、无法判断那是不是归属分歧。**展示面**是否显示第三段（`Δdata_ownership`）**尚未有决策承载**——ADR-010 §2 的 `difference` 派生规则现只产出两段，本文明令不改该规则 ⇒ 该可见性登记为**未决**（见 §已知限制）。代价是**一次 schema 增量 + 一个新 change + 五处 planner 侧约束修订**——即**用确定的机械成本，买掉「维度可能整体失效」的不确定性**。

## 后果 / 代价

**正面**：
- 源方案条件 1 的三维语义**首次被完整实现**，且判据与既有两维**同口径**（集合相等），不引入第二种判定语义；
- 「纯数据归属分歧」（如本地存储 vs 中央存储而组件名相同）**不再被条件 1 误杀**（第三维差异进入判定）；**展示面可见性见 §已知限制（未决）**，本文的正向后果不依赖它；
- `DESIGN` 层与 `OPTION` 层的职责**不再混置**：候选间比较在候选层，最终方案的数据流在 DESIGN 层（F6）。

**负面**：
- **一次 schema 增量**（`graph.schema.json` 的 OPTION 分支）+ **8 份图的 24 个 OPTION** 各补一字段（5 份主夹具 15 个 + 3 份反例图 9 个）+ **首次建立** `compiler/fixtures/SHA256SUMS`；
- **一个新 change**（`design-adr012-data-ownership`）+ planner 须修订 improvement 的**五处**约束（**红线**「不改 schema / 不改夹具」、**A16 字节守卫**「`graph.schema.json` 与五份 `graph.json` 字节不变」、**Impact 夹具条**、**change 拆分表**、roadmap「开工门禁」段）——只改红线会留下 improvement 内部自相矛盾；
- **落地顺序成为硬约束**（§5）：`012 的 change` → `design-projection-hardening` → `design-adr010-carrier` → 11 份 artifact 重投影。顺序错 ⇒ ADR-003 AC7 先红（且红得「不显眼」：32 项非 Positive 仍绿）、或 ADR-010 AC1(b) 失真、或 artifact 基线不一致。

**风险**：
- **Architect 填写的真实性不可机判**：`data_ownership` 是自由文本数组，判据只做集合相等 ⇒ 「把归属写错」不可检出。这与 `decomposition` / `mechanisms` 的既有性质**完全相同**，**不新增**该类风险。
- **占位值**：`minItems` + `minLength` 挡不住 `["无"]` / `["   "]`（schema 做不到 `strip` 与黑名单）⇒ 维度可能「形式上活着、内容上是占位」⇒ 由**夹具 lint**（builder 侧）承担，登记为 §已知限制。
- **伪差异**（同既有风险，非本文引入）：两个候选只在 `data_ownership` 上措辞不同 ⇒ 集合不等 ⇒ 条件 1 被**放松**。与两维的既有措辞差异同质。
- **派生文件失配**：`data_ownership` 改变 `h(g)`（`project.py:66`）⇒ 已提交的 `artifacts/**` 与 `handoff.json` 的 `graph_hash` / `design_hash` 失配。**`handoff.json` 的重导出归 `ADR-design-011` AC8 第 2 条的独立关闭提交**（2026-12-22 修订 + 第 6 条优先级声明；按**字节实际变化**判定：变化时并入同一次关闭提交，字节不变时不得为凑 `M` 伪改、可不入提交；**不得**并入 change 0 / change A）—— 不是「无 owner」。
- **反例图被 schema 抢先拦（**本 change 已发生，且原因是既存缺陷**）**：三份反例图补齐 `data_ownership` **并未**恢复其判别力 —— 它们**自创建起**（`b274e5a`）就缺 `attributed_to` 等当前 schema 必需字段 ⇒ `validate.py:142` 在 schema 失败时**提前返回、不变量根本不执行** ⇒ `run_regression.sh` 第三节只看退出码 ⇒ **门禁演示断言自始假绿**（**X7**）。⇒ 本 change 的 **D7 判红**（红因是既存缺陷，非本 change 引入）；修复须由**独立 change** 承担（三份反例图基于当前主夹具**重建**并各自注入**指定单点缺陷**，断言**具体缺陷码**而非退出码）⇒ 登记为 **backlog BL-5**（owner = planner / architect：先确定三份反例图各自的指定缺陷码——该清单**从未被写下**，正是假绿的根因；**指定缺陷码清单已由 2026-12-22 本批写下，见上节「指定缺陷码清单（BL-5 闭合）」**；实施仍待独立 change）。
- **`minItems: 1` 的刚性**：确实无数据归属的方案也必须写一条声明 ⇒ 可能催生占位式声明 ⇒ 缓解：规范要求写「指名持有者的话」而非裸「无」（§2 值质量行）。
- **排序脆弱**：§5 的顺序一旦被打乱 ⇒ 上面三类红各不相同 ⇒ 必须由 roadmap 的「开工门禁」段**显式登记**，并在 builder 批次以**可执行断言**（提交序列检查）兜底。

## Verification（前瞻判据）

> ⚠️ 2026-12-28 转正注：以下判据文本与复选框保持不变（AC1–AC7 仍全部 `[ ]`）；`Accepted` = 决策生效，change 级验收（`design-adr012-data-ownership` D1–D10〔D7 由 `design-e2e-counterexample-graphs` 闭合〕与 `design-gate-machine` AC-1）≠ 本文 Verification 全通过；逐 AC 的支撑证据与未覆盖边界见 `.rddf/reviews/ADR-design-012-acceptance-review.md`。
> ⚠️ 口径修正（同一转正批次）：原 `Status` 行的「`ADR-001` 规定真实模型垂直切片是转 `Accepted` 的硬前置」为口径误记 —— 该条是 `ADR-design-001` 自身签批判据（自指判据），不是全局转正门槛（先例 `.rddf/reviews/ADR-design-004-005-007-acceptance-review.md` / `ADR-design-013-acceptance-review.md`）；且真实模型垂直切片已由 change `design-e2e-vertical-slice` 完成并归档（2026-12-20）。本文无独立「签批判据」小节或硬前置行；判据内嵌的「被 change `design-gate-machine` 阻塞」为起草时点表述，该 change 已归档。

- [ ] **AC1** **落地顺序 + 级联可判定**：本 ADR 的落地 change 的提交**早于** change `design-adr010-carrier` 的提交、**早于** change `design-projection-hardening` 的提交；且该提交**同批**含：schema 增量 + 全部 8 份图的 24 处补齐 + `compiler/fixtures/SHA256SUMS` 首次建立 + **下游 plan 夹具的 `design_hash` / `critical_path.computed_from` 重算**（实测：不带则 plan 层回归报「计划的 design_hash 与当前设计不一致，需重算」）。**且**：§5 第 5 步的 **artifact 重投影迁移提交**的提交**晚于** change `design-adr010-carrier` 的提交 —— 载体落地前投影按 ADR-003 AC3 **整次中止、零 artifact 写出** ⇒ 重投影写不出产物（提交会是空的 ⇒ AC8 的「旧 artifact 已刷新」静默不成立）。断言对象 = **提交序列与提交 diff**（`git log` / `git diff --name-status`），**不是 ADR 文本**。
- [ ] **AC2** **schema 形状 + 取值覆盖**：
  - **形状**：解析 `graph.schema.json` 的 OPTION 分支 ⇒ `required` 恰为原 7 键 + `data_ownership`；`properties` 键集合恰为原 7 键 + `data_ownership`；`data_ownership` 子 schema **深等于** `{"type":"array","items":{"type":"string","minLength":1},"minItems":1}`；`additionalProperties` 仍为 `false`。
  - **取值覆盖**：**8 份图**（5 份主夹具 + `sample/graph-broken.json` / `sample/graph-pregate.json` / `case/graph-nodegate.json`）的**全部 24 个 OPTION 节点**都有 `data_ownership`，且每个元素为非空串、`strip()` 后非空、不在占位黑名单（`无` / `N/A` / `-` / `TBD` / `待定`）。
  - **负向反例（必须能红）**：删键 ⇒ 子 schema 报 `required`；值为 `[]` ⇒ 报 `minItems`；值为 `[""]` ⇒ 报 `minLength`；值为 `["无"]` ⇒ 夹具 lint 红。
  - 断言对象 = **schema 解析结果 + 子 schema 直接校验 + 夹具内容**；**不得**只断言顶层 `oneOf` 的泛化报错文本（任何无关 schema 错误都会命中它）。
- [ ] **AC3** `ADR-design-009` 决策二条件 1 与 `design-e2e-stage-validation.md` §4 条件 1 **均只含 P9 指针**（无三维析取形状副本、无「集合相等比较 / 禁止语义分类」口径副本）；P9 的定义式与口径只出现在 `design-e2e-predicates.md`。断言对象 = **三份文件的结构**，可机判。
- [ ] **AC4** `ADR-design-001` 偏离表存在 **D23** 行，且其**取舍列**同时含「载体 = `OPTION.data_ownership`（必填）」与「源方案无载体定义」两项；**D11** 的归属列指向本文（已闭合）。断言对象 = **偏离表的表格单元格**（**必须解析行/列**，**不得** grep 全文关键词——grep 一个词就能绿）。
- [ ] **AC5**（**被 change `design-gate-machine` 阻塞**：G2 条件 1 的机判实现尚不存在，`validate.py` 现无该判定、现只有 WARN「候选方案只有 N 个」）**正反成对**：在**临时构造图**上，构造两个候选，既有二维**完全相同**、第三维**不同** ⇒ G2 条件 1 **通过**（差异成立）；三个维度**全同** ⇒ 条件 1 **不通过**（差异不成立）。**反例即红**：若实现只判两维，前者会红；若实现把「全同」也判为通过，后者会红。断言对象 = **校验器输出**。
- [ ] **AC6** **不新增 I 编号**：`I0–I14` 集合不变（新增的只是**条件 1 的一个析取项**）；⚠️ **但**本决策**新增一条 schema 结构约束**（第三维必填非空）——它**是**可机判的（子 schema 直接校验），只是**不占 I 编号**。断言对象 = **激活子集清单**（I 编号集合）**与** schema 子集校验。
- [ ] **AC7**（**被 change `design-gate-machine` 阻塞**）**判定只做集合相等比较**：在临时构造图上，用**写死的常量对** `["账务数据归账务服务"]` 与 `["账务服务持有账务数据"]` 作为两个候选的第三维取值 ⇒ 判据**必须**判为「有差异」（不做语义归并）⇒ 断言的是「判据不做语义归并」这一**行为**，而非「语义相同」。该字符串对**必须写死为常量**（不得由测试临时生成），否则判据不可复现。断言对象 = **校验器输出**。

## 指定缺陷码清单（BL-5 闭合，2026-12-22）

三份反例图各自的**指定缺陷码**清单（此前从未写下，正是「假绿」的根因）。实施由**独立 change** 完成：基于**当前**主夹具**重建**三图（不是给 `b274e5a` 的化石打补丁）+ 在 `run_regression.sh` 第三节断言**下列 FAIL 段**（不得只看退出码、不得只比 FAIL 条数）。

| 反例图 | 基线（当前主夹具） | 注入的**单点缺陷** | **指定缺陷码**（必须出现的 FAIL 段 + 点名） | 断言口径 |
|---|---|---|---|---|
| `sample/graph-pregate.json` | `sample/graph.json` | 一道 GATE2 值层 CHOICE 置 `status=pending` 并去掉 `chosen`（例：`C-002`） | **`I5 归属性`** — `CHOICE C-002 仍为 pending，关键选择未归属` | `validate.py` 退出 1；FAIL 段**恰为** `I5 归属性`；**无** `Schema` FAIL（不得被 schema 抢先拦） |
| `case/graph-nodegate.json` | `case/graph.json` | 删除 `ADR-001 --relaxes--> R-002` 边（已选选项削弱 hard REQ 却无 relaxes 记录） | **`I7 约束一致性`** — `CHOICE C-002 选定 b 会削弱硬需求 R-002（…），但没有任何 ADR 记录放宽它` | 退出 1；`I7 约束一致性` 命中；无 `Schema` FAIL；其余 FAIL 段为空 |
| `sample/graph-broken.json` | `sample/graph.json` | 一个 DRIVER 的 `measurement` 置为 `verifiable=false` 且 `proxy=""`（例：`D-001`） | **`I10 可测性`** — `DRIVER D-001 不可客观验证，必须给出代理指标（proxy）` | 退出 1；`I10 可测性` 命中；无 `Schema` FAIL；其余 FAIL 段为空 |

- **实测**（2026-12-22，基于当前 `validate.py` + 当前主夹具）：三条单点变异**各恰产生 1 条指定 FAIL**（无 `Schema` 提前返回、无附带 FAIL）⇒ 判据有判别力。见 `.rddf/reviews/ADR-design-012-data-ownership.md` 本批记录。
- 约束：该 change **不改** 5 份主夹具与 `compiler/fixtures/SHA256SUMS`（反例图不在 `ADR-011` §5 的清单内）⇒ 不与 `ADR-010` AC1(b) 冲突。
- 若将来要恢复「`graph-broken` 注入 8 处缺陷」的多缺陷形态，须另行指定逐条缺陷码；本清单按 BL-5 解法只要求**各自单点缺陷**。

## 已知限制

- 「展示面是否显示第三维差异」（`CHOICE.options[].difference` 是否增第三段 `Δdata_ownership`）**不在本文裁决**：该派生规则归 ADR-010（现只产出两段），本文 §7 不改它 ⇒ 登记为**未决**（需 ADR-010 修订或另立 ADR）。
- **本文不评价** `data_ownership` / `DESIGN.data_flow` 的取值词表是否足够（是否收紧属另一决策）；本决策的效力**不依赖**它们被收紧。
- **值质量的三条约束（空白 / 占位 / 格式）不可在 schema 层完全表达** ⇒ 由**夹具 lint**（builder 侧测试）承担；本文只规定该 lint 的**判据方向**（§2 值质量行），不规定其实现位置。
- **`apply_patch` 的字段级 allowlist** 须在 change `design-e2e-runtime` 把 `data_ownership` 列入 Architect 可写字段，否则 Architect 写它会被鉴权拒 ⇒ **下游义务**，本文只登记不实现。
- ~~**`handoff.json` 的重导出当前无 owner**（ADR-011 AC8 的「11 份 artifact」不含它；`handoff.json` 内的 `graph_hash`/`design_hash` 会因 `h(g)` 变化而失配）⇒ 登记为 backlog（`.rddf/roadmap.md`），owner = change `design-adr010-carrier` 或 `design-projection-hardening`~~ **✅ BL-7 闭合（2026-12-22）**：`ADR-design-011` AC8 第 2 / 6 条已裁决 —— `handoff.json` 归**独立关闭提交**、按**字节实际变化**判定并入（变化时并入，不变时不得伪改、可不入提交）；**不得**并入 change 0 / change A。
- `data_ownership` 的**真实性**不可机判（与既有两维同质，非本文新增）。
- 「纯数据归属分歧」在**存量五份主夹具**上不存在（其数据归属分歧均伴随组件命名差异，F7）⇒ AC5 需在**临时构造的图**上验证，**不**要求改夹具（改夹具是 §5 第 2 步的职责，且那里改的是**字段存在性**，不是差异场景）。⚠️ **例外**：本 change 的夹具 lint 必须要求**每份主夹具的三个 OPTION 中至少两个 `data_ownership` 集合不同**（否则 15 处全写同一数组也能全绿 ⇒ 维度「形式上活着、实际上是死的」）。
- **本文不处理**「G2 条件 1 因第三维而通过、但两维实际同构」的补救路径（那属 ADR-009 决策三「决策冲突」的状态机问题）。
- plan / exec 两维的数据归属载体不在本文范围（结论**不得**外推）。
- §5 的顺序约束**未被任何工具强制**（它是流程约定）⇒ 须由 roadmap 的「开工门禁」段落显式登记，并在 builder 批次以**可执行断言**（提交序列检查）兜底。
