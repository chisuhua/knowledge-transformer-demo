# ADR-design-003 · 投影器处置：最小修正 + 显式阶段能力矩阵

## 元数据

| 项 | 值 |
|---|---|
| Status | **`Accepted`**（2026-12-22 转正批次：起草审稿已闭合 —— oracle 第 2 轮 `REJECT` 的唯一 BLOCKER 经处置闭合、未开第 3 轮；critic 2 轮，末轮 `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / 零 BLOCKER；落地 change `design-projection-hardening` 与 `design-adr010-carrier` 均已于 2026-12-15 归档。**Verification 复选框（含 AC7′）均未逐条勾选；change 级验收不等于本文 Verification 全通过（Accepted = 决策生效）**；转正审稿见 `.rddf/reviews/ADR-design-003-acceptance-review.md`） |
| Date | 2026-12-12 |
| Author | architect session（本仓库） |
| Parent | `ADR-design-001`（本文实现其已登记偏离 **D5**、**D12**、**D16**） |
| 关联 change | `openspec/changes/archive/2026-12-15-design-projection-hardening/`（实现 `bdc5ccf`…`b33d653`）+ `openspec/changes/archive/2026-12-15-design-adr010-carrier/`（AC7′ 载体翻转：载体 `c4fe6d2`、测试侧翻转 `3354e9d`、交付包刷新 `09f3f40`） |
| 硬前置 | `ADR-design-010`（**已 `Accepted`** 2026-12-14，载体已落地）——本文**只**规定「缺载体即失败」，不规定载体长什么样 |
| AC 映射 | 本文 Verification 章 AC1–AC9 ↔ 落地 change 的 AC（**非一一对应**，实质核对：AC1→AC-A4；AC2→AC-A4；AC3→AC-A2+AC-A3；AC4→AC-A5；AC5→AC-A2+AC-A4；AC6→AC-A6；AC7→AC-A1+AC-A2+AC-A3+AC-A8；AC7′→AC-C0-7；AC8→AC-A6；AC9→AC-A7；**AC-A9 / AC-A10 属实现级能力或落点守卫，不强行映射**；逐 AC 的支撑证据与未覆盖子句见转正报告） |
| 审稿报告 | 起草：`.rddf/reviews/ADR-design-003-projector.md`；转正：`.rddf/reviews/ADR-design-003-acceptance-review.md` |
| 验收证据 | `openspec/changes/archive/2026-12-15-design-projection-hardening/proposal.md`（change 级 AC-A1…A10 已逐条给出状态或证据注记；**AC-A4 为 `[~]`，AC-A10 虽标 `[x]` 但其 E2E 运行前后差分半句明确未执行**，二者均不得视为完整通过）+ `.rddf/reviews/design-adr010-carrier-verify.md`（AC-C0-7 ⇒ AC7′ 翻转） |

## 背景与问题

`design/project.py` 有 5 处默认值兜底或隐式推导，使「结构绿灯」不代表决策正确：

| # | 位置 | 行为 |
|---|---|---|
| P1 | `:155-157` | `serves[].how` 读边字段 `note`，缺省填「由方案机制直接支撑」 |
| P2 | `:168-170` | 缺失 `assesses` 时填 `neutral`；多条冲突边时 `hit[0]` 隐式选定 |
| P3 | `:183-188` | 推荐 = 首个未违反硬约束的候选，**凭空发明**而非取自事实源 |
| P4 | `:47` | `created_at = datetime.now()` 且参与内容哈希 |
| P5 | `:189,201` | `top3_regrets` 读首个 ADR 的负面后果；不足三条时补通用套话 |

## 决策

**实施落点（依 `ADR-design-011`）**：本文的全部修改发生在 **`workflow-transformer/design/`** 内——投影与不变量的实现**全局只有一份，仍在原处**；`compiler/` 只承载 E2E 运行时（runner、台账、GATE 状态机、编排测试），**不得**另写投影或不变量实现，也**不得**以「外部 gate 后置修正产物」的方式替代本文的修正义务。

允许对 `project.py` 做**最小修正**，并新增 `project_stage(stage, graph)`；两者共用**纯 artifact builder**，但**不共用**阶段校验规则、占位策略与发布资格。

### 1. P1 / P2：缺失即失败，且检查独立于投影

- `serves[].how` 读 `how` 字段，不读 `note`、不填套话。（注：`how` 的存在性已由 graph schema 强制，投影器层的真正修法是**字段名纠正 + 去掉 note 兜底**。）
- 每个 `(DRIVER, OPTION)` **恰好一条** `assesses`：0 条 ⇒ 失败（不再填 `neutral`）；≥2 条且 impact 冲突 ⇒ 失败（不再 `hit[0]` 隐式选定）。
- `check_artifacts.py` 的两类判定必须分开、各自从源图独立计算：
  - **矩阵覆盖**：空格判定以源图 `assesses` 边集合为准，不得以「投影器刚写出的矩阵」自证；
  - **候选归属**：以源图 `selected_as` / `rejected_in` 边集合为准，**不得用 `dm.recommendation.option` 代替「被选中」**（现 `check_artifacts.py:100-102` 正是如此，会在「推荐 A、用户选 B」时误报 FAIL）。

### 2. P3：只修「不得凭空发明」，载体表示归 ADR-010

P3 有两个正交问题：

- **(a) 投影器不得自己选推荐**（删除 `alive[0]` 兜底）——本文裁决，立即可做。
- **(b) 图内没有「架构推荐」的同空间载体**：`CHOICE.recommendation.option` 取 `options[].option_id`（`a`/`b`），而 DecisionMatrix 推荐需要 `OPTION.id`（`O-001`），两者无绑定边。**载体的表示形式（加边 / 加字段 / 根字段）由 `ADR-design-010` 裁决**（选定：**内核在 S4 物化「架构选型 CHOICE」**，其 `options[].option_id` 直接取 `OPTION.id`），**架构选型题的识别式见 `docs/architecture/design-e2e-predicates.md` P7**；本文不规定载体长什么样，只规定「缺载体即失败」。

因此本文只规定行为：无同空间推荐载体时投影**必须失败**，**整次投影中止、不写出任何 artifact**（与现状 `project.py:62-65` 的 fail-closed 粒度一致），并返回结构化错误 `{code:"MISSING_ARCH_RECOMMENDATION", affected:[...]}`（不是 `SystemExit` 文本，不得部分写出 artifact 后再失败）。**不得**回退到首个存活候选，**也不得**把 `a`/`b` 改写成看起来像 `O-001` 的值——后者同样是代行 ADR-010 的决策。

> **实施红线**：本 ADR **不授权修改五份 `graph.json` 夹具**，也不授权自行设计载体。夹具改造属于 ADR-010 落地后的独立 change。

### 3. P5：改数据来源，取消 ADR 依赖与套话

- `recommendation.top3_regrets` 改为取**被推荐 OPTION 的 `costs` 前 3 项**。
- `costs` 缺失 ⇒ 失败；**不足 3 条时取全部，不补位**（删除 `project.py:201` 的通用套话）。因此 G2 展示面标题由「Top-3 最可能后悔」改为「最可能后悔（≤3 项）」——该展示面收窄已在 ADR-001 偏离 **D12** 内登记。
- 不再使用 `top3_regrets.provisional`（该字段是数组，schema 不允许挂属性）。
- **与 ADR-design-010 的分工（两个错误码不得混用）**：

  | 阶段 | 校验对象 | 错误码 | 失败去向 |
  |---|---|---|---|
  | **物化期**（S4，内核物化架构选型 CHOICE） | **全部**候选的 `costs` 非空 | `MISSING_OPTION_COSTS` | 回 **S3** 由 Architect 补 `costs`；不 reopen G2、不消耗用户额度，不得降级为 WARN |
  | **投影期**（终态 `project()`） | **被推荐**候选的 `costs` 非空 | `MISSING_ARCH_RECOMMENDATION`（见 §2） | 整次投影中止、零 artifact 写出 |

  两者**同因但不同时触发**（物化先于投影）：物化期拦下 ⇒ 该候选根本不会进入 `options[]` ⇒ 投影期无该候选可检查。

### 4. P4：时钟是强制契约

- 投影入口只消费**一次解析好的标量时钟**，同次投影所有 artifact 共用该值。
- **代码路径不得回退 `datetime.now()`**：既无显式注入、又无 run 级时钟记录时 ⇒ 直接失败（「标注为不可复现」不等于消除不确定性）。
- 重放模式必须从 run 的**时钟记录**恢复同一值（载体见 `design-e2e-patch-protocol.md` §4 的 `run_clock` 事件）。
- 格式 / 时区 / 精度规范化由 `ADR-design-004` 裁决：规范形式 `YYYY-MM-DDTHH:MM:SSZ`；`resolve_clock()` 归一、`is_canonical_clock()` 严格校验；`created_at` 移出内容哈希域（见 ADR-design-004）。

### 5. 阶段能力矩阵（防「中间态偷偷放宽」）

共用纯 builder 不是后门；**共用「缺数据就放宽」的策略才是后门**。每个执行通道必须显式声明五项能力：

| 通道 | 阶段校验规则 | 允许缺失的节点 | 仍强制要求的字段 | 是否可发布 | `stage_view` 标记 |
|---|---|---|---|---|---|
| `project_stage("S1".."S2")` | 按 ADR-009 激活表对应阶段 | ADR/DESIGN/ELEM/MS/OPTION | CHOICE 的 `question/options`（S1 允许缺 `consequence`） | **否** | 必带，含阶段号 |
| `project_stage("S3")` | 同上 | ADR/DESIGN/ELEM、`assesses` | OPTION 全字段、`claims`、`serves.how` | **否** | 必带 |
| `project_stage("S4")` | 同上 | ADR/DESIGN/ELEM | 完整 `assesses`、`serves.how`、**同空间推荐载体** | **否** | 必带 |
| `project()`（终态） | I0–I11 全量 | 无 | 全部 | 是 | **禁止出现**；出现即发布检查失败 |
| `project_diagnose(stage)` | **不跑阶段闸门**（永不发布），但**字段要求同对应阶段** | 同对应阶段 | 同对应阶段，**唯一放宽项**：`recommendation` 允许为 `null` + `blocked_reason` | **永不** | 必带 `diagnostic:true` |

**`stage_view` 是强制字段**：所有 `project_stage` 与 `project_diagnose` 产物必须携带（位置固定、含阶段号与不可发布标志）；发布检查的判据是「**检出该标记即拒绝**」，而不是「检查是否缺 ADR」——否则对 S5/S6 这类已有 ADR 的阶段视图失去判别力。

**`project_diagnose` 的三条硬约束**：
1. 放宽集**只有** `{recommendation → null + blocked_reason}`，其余与对应阶段完全一致；
2. 必须复用同一纯 builder，**不得另写投影逻辑**；
3. 落点 `compiler/runs/<run_id>/diagnostics/<stage>/` 是第三类落点，已登记进 ADR-001 约束 8 与 `design-e2e-projections.md` 产物表；**不得被任何消费者搜索路径命中**（`check_artifacts.py` 只枚举 `artifacts/*.json`），且其 DecisionMatrix 必须**通不过** `decision-matrix.schema.json`（`recommendation: null` 违反 required）——这是「它不是 artifact」的正向证明。

S5 之后**从更新后的图重新投影**，不得手工覆盖 S4 的 JSON。

> 未定项（交主题文档 `design-e2e-projections.md` 收口，非本 ADR 决策）：阶段视图与终态 artifact 同处 `artifacts/` 时的**文件名规则**（如带 `-S4` 后缀），以避免同名互相覆盖导致发布检查误拒或 `check_artifacts` 误判。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| **A. 最小修正 + 共用纯 builder + 阶段能力矩阵**（选定） | 有条件采纳 | 符合父 ADR 对内核修改的授权；一处修五类兜底。条件：P3(b) 的载体表示由 ADR-010 裁决，本文不越权 |
| B. 另建独立 E2E 投影链 | 否决 | 双实现 + 等价测试 + 权限绕过风险；且同样解决不了载体缺口，成本更高不消除阻塞 |
| C. 保持现状，全靠 `check_e2e` | 否决 | 错误的 `how`、虚构推荐、套话 regret 会继续作为下游事实产物存在；若外部检查完整重建语义，实际又写了一套投影器 |
| D. 重写整个投影层 | 否决（修正理由） | 不必替换全部 artifact 逻辑；但须承认：推荐来源、阶段发布边界、重放时钟**本身就是架构契约**，不是「局部默认值问题」 |

## 五案例与回归的迁移影响

| 项 | 影响 |
|---|---|
| P1 图夹具 | **不需改**：五份图的 `serves` 均已有 `how`，无 `note` 依赖 |
| P2 图夹具 | **不需改**：五份图每个 `(OPTION, DRIVER)` 恰有一条 `assesses`（实测 12/15/21/12/15 条边 = DRIVER×OPTION） |
| **P3 图夹具** | **本 ADR 不改夹具**。ADR-010 未落地前，五案例的 DecisionMatrix 投影**预期失败**（`MISSING_ARCH_RECOMMENDATION`）；这是已声明的阻塞状态，不是回归失败，也不是可绕过的问题。⚠️ 2026-12-14 载体已由 change `design-adr010-carrier` 落地 ⇒ 五案例 DecisionMatrix 投影已恢复成功（AC7′） |
| P5 图夹具 | **不需改**：实测 15 个 OPTION 的 `costs` 均 ≥1 项（1–2 条），`decision-matrix.schema.json` 的 `top3_regrets` 只要求 `minItems:1`，1–2 条合法 |
| P4 调用点 | `run_all.sh:7`、`run_regression.sh`、`tests/test_regression.py:73-74`（subprocess 直调 `project.py`）三处必须注入 `PROJECT_CLOCK=1970-01-01T00:00:00Z`。**影响面精确化**：只有 `Positive.test_all_cases_pipeline` 这一个测试方法（5 case × 4 脚本）会调用投影器；其余 32 项不碰投影器，不会因时钟而红 |
| 影响面 | 不止「五案例回归」：还包括 S4–S7 的 artifact 产出链，以及 ADR-001 的 AC8/AC9 可验收性（P3 的 fail-closed 是无条件规则，不是夹具问题） |

### 34 项回归的期望状态（交 verifier 判定）

| 用例 | 期望 | 判定 |
|---|---|---|
| `Negative`(22) / `Contract`(8) / `LedgerGuards`(2) —— 合计 **32 项** | 绿 | 不绿即回归失败（门槛不可写成「29 项」，那会让坏 3 项也算通过） |
| `Positive.test_all_cases_pipeline` 中 DecisionMatrix 投影步骤 | **红（预期阻塞）** | 必须是 `MISSING_ARCH_RECOMMENDATION`；出现其它错误码 = 回归失败 |

**「预期的阻塞红」≠ 回归失败**，但只有在错误码匹配时才成立。

> ⚠️ 2026-12-22 转正注：上表为起草时点期望（change A 实施期成立）；载体落地（2026-12-14）后 `Positive.test_all_cases_pipeline` 已翻转为成功 —— 见 AC7′ 与 change `design-adr010-carrier` 的 AC-C0-7。

## 后果 / 代价

**正面**

- 五处兜底（P1 读 `note`、P2 缺 `assesses` 填 `neutral` / 冲突取 `hit[0]`、P3 `alive[0]` 推荐、P4 `datetime.now()`、P5 读首个 ADR 负面后果 + 套话）一次性收敛为 fail-closed 判据：结构绿灯不再被误读为决策正确。
- 阶段能力矩阵把「共用纯 builder」与「缺数据就放宽」分开：五通道各自声明阶段校验 / 允许缺失节点 / 强制字段 / 可发布性；`stage_view` 必填且发布检查按「检出该标记即拒」判。
- `check_artifacts.py` 的矩阵覆盖与候选归属从源图独立计算，不再用投影产物自证（AC9 的「推荐 A、用户选 B」反例）。

**负面（代价）**

- 时钟强制 ⇒ 所有投影调用点必须注入时间（`run_all.sh` 以 `PROJECT_CLOCK` 默认注入、`tests/test_regression.py` 显式注入）；未注入即 `MISSING_CLOCK` 失败 —— fail-closed 换可复现，属有意代价。
- ADR-010 载体未落地期间，五案例 `DecisionMatrix` 投影是**预期阻塞红**（`MISSING_ARCH_RECOMMENDATION`、整次中止、零 artifact 写出）⇒ 须分 `design-projection-hardening` 与 `design-adr010-carrier` 两个 change（均 2026-12-15 归档）才翻转（AC7′）。
- 新增 `project_stage` / `project_diagnose` 两条通道、`stage_view` 必填字段与 `diagnostics/<stage>/` 第三类落点；两条通道须复用同一纯 builder（不得另写投影逻辑）。
- 本文的落地依赖下游决策：载体表示归 `ADR-design-010`，时钟规范化与 `created_at` 哈希域归 `ADR-design-004`，G2 闸门强度归 `ADR-design-009` ⇒ AC4 在 ADR-004 落地前只能部分验证。

**风险与缓解**

- 共用 builder 被做成「缺数据就放宽」后门 ⇒ 能力矩阵 + `stage_view` 必填 + 发布检查（AC6）；诊断通道的放宽集只限 `recommendation`（AC8）。
- 失败前已写出的 artifact 留在 `artifacts/` ⇒ 判据要求整次投影中止、零 artifact 写出（AC3 / AC7）。
- 阶段视图与终态 artifact 同处 `artifacts/` 时的文件名冲突（互相覆盖导致发布检查误拒或 `check_artifacts` 误判）⇒ **未定项**，交主题文档 `design-e2e-projections.md` 收口（§5 注）。
- 「把 `a`/`b` 改写成看起来像 `O-001`」等绕法代行 ADR-010 的决策 ⇒ §2 红线：不授权改五份 `graph.json` 夹具，也不授权自行设计载体。

## Verification（前瞻判据）

> ⚠️ 2026-12-22 转正注：`AC7（当前可验收）` 的「当前」指 change A 实施期；`AC7′（被 ADR-010 阻塞）` 的「被 ADR-010 阻塞」为起草时点标记，该阻塞已于 2026-12-14 解除并翻转。以下判据文本与复选框保持不变。

- [ ] **AC1** 删任一 `assesses` 边 ⇒ 投影失败并指名 `(DRIVER, OPTION)`；同一对出现两条冲突 `assesses` ⇒ 失败。
- [ ] **AC2** `serves` 投影结果与图字段 `how` 逐字相同；改动前若把 `how` 改成 `note` 会静默变成套话——AC2 断言的是「读 `how`、无 note 兜底」。
- [ ] **AC3** 推荐源缺失 ⇒ `MISSING_ARCH_RECOMMENDATION`（整次中止、无 artifact 写出）；多个候选源 / 推荐值不属于 `OPTION.id` 集合 ⇒ 失败。**本 AC 只判投影侧行为**；失败后的回退路由一律以 `ADR-design-009` 决策三 + 阶段矩阵 G2/S4 行为准（本文不设第二套额度与出口）。
- [ ] **AC4** 时钟：**注入值经 `resolve_clock` 归一为规范串（`YYYY-MM-DDTHH:MM:SSZ`）后写入**；规范化后同串 ⇒ 同字节；未注入且无 `run_clock` 记录 ⇒ 失败；重放从 `run_clock` 恢复（`is_canonical_clock` 严格校验，非规范 ⇒ `INVALID_CLOCK`）；同次进程内不同 artifact 不得出现两个时间值。逐字节重放与 `created_at` 哈希域口径见 `ADR-design-004`。
- [ ] **AC5** `top3_regrets` 逐字等于被推荐 OPTION 的 `costs` 前 3 项（不足 3 条取全部）；`costs` 为空 ⇒ 失败；产物中不存在「长期规模增长后需要重新评估」类套话。
- [ ] **AC6** 阶段能力矩阵生效：S4 无 ADR 可成功，但缺 `serves.how` / 缺 `assesses` / 无推荐载体仍失败；任何带 `stage_view` 的产物进入发布检查 ⇒ 拒绝。
- [ ] **AC7（当前可验收）** `graph.schema.json` 不变；I0–I11 语义不变；**32 项非 `Positive` 用例全绿**；`Positive.test_all_cases_pipeline` 的**唯一**失败原因是 DecisionMatrix 投影返回 `MISSING_ARCH_RECOMMENDATION`（须断言结构化错误码，不能只看 returncode），且失败时 `artifacts/` 目录无任何新增/改写；**本文未修改任何 `graph.json` 夹具**。
- [ ] **AC7′（被 ADR-010 阻塞）** 载体落地后，五案例 DecisionMatrix 投影成功且 34 项全绿。
- [ ] **AC8** `project_diagnose` 输出不出现在 `artifacts/`、**通不过** `decision-matrix.schema.json`、不被发布链或 `check_artifacts.py` 命中，且其放宽仅限 `recommendation`。
- [ ] **AC9** `check_artifacts` 的候选归属判定不引用 `dm.recommendation.option`：构造「推荐 A、用户选 B、ADR 只 `rejected_in` C」的图，断言不误报 FAIL。

## 已知限制

- ~~**被 ADR-010 阻塞**~~（已解除：ADR-010 已 `Accepted`（2026-12-14）且载体已落地；AC7′ 已翻转）：AC7′ 与「合法推荐值能否产出」。本文不提供任何绕过路径（诊断通道不在此列，它不产出 artifact、不参与任何 AC）。
- 时钟格式与派生哈希的规范化由 `ADR-design-004` 裁决。
- 本文不裁决 G2 闸门强度（ADR-design-009）。

## 各 AC 的前置依赖与当前可验收性

> 2026-12-25 对账：下表按已落地实现重写（起草时点的三态评估已被取代）。落地 change：`design-projection-hardening`（2026-12-15 归档）、`design-adr010-carrier`（2026-12-15 归档）、`design-created-at-normalization`（ADR-004，2026-12-22 归档）。本表只判「可验收性」；Verification 复选框的勾选状态以该章为准（现均未勾选）。

| AC | 前置依赖 | 当前可否验收 |
|---|---|---|
| AC1 / AC2 / AC5 / AC6 / AC8 / AC9 | 无 | **已落地，可验**（断言见 `workflow-transformer/design/tests/test_projection.py`） |
| AC3 | ~~载体表示（ADR-design-010）~~ 已解除（ADR-010 `Accepted` 2026-12-14；载体随 `design-adr010-carrier` 落地） | **已落地，可验**（「推荐源缺失」与「合法推荐值」两分支均可验） |
| AC4 | ~~`run_clock` 事件载体；ADR-design-004~~ 已解除（ADR-004 `Accepted`，`design-created-at-normalization` 2026-12-22 归档） | **已落地，可验**（`resolve_clock` / `is_canonical_clock`、`run_clock` 校验与 `created_at` 移出哈希域；逐字节重放口径见 ADR-004） |
| AC7 | 无 | **已落地，可验**（`design-projection-hardening`；`Positive.test_all_cases_pipeline` 已随 AC7′ 翻转） |
| AC7′ | ~~ADR-design-010~~ 已解除（2026-12-14） | **已落地，可验**（已翻转；见 AC7′ 与 `design-adr010-carrier` 的 AC-C0-7） |
