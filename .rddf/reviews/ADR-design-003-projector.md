# ADR-design-003 审稿报告

## 意图检查点

- 意图来源：用户要求先梳理 design E2E 并闭合关键决策；003 承接 ADR-design-001 约束 5 的归属项。
- 范围边界由 ADR-001 给定（只裁决投影器怎么改；不动 schema、不改 I0–I11 语义）。
- 审查域：其他审查（项目内架构文档）。

## 第 1 轮 oracle

判定：`REJECT`。核心：P3 被误当成「投影读错字段」，实为**图内没有架构推荐的同空间载体**；P4/P5 的判据仍允许不可重放或占位产物表现为绿灯。

### finding 与处置

| # | finding | 处置 |
|---|---|---|
| a | 修改 `project.py` 与父 ADR 相容，但 **AC6 越界**：要求 `validate.py` 零 diff，与 ADR-001 已授权的「按不变量拆分」冲突 | AC7 改为只约束 `graph.schema.json` 不变、I0–I11 语义不变、34 项不减且全绿；显式声明不约束 `validate.py` 文件级 diff |
| b | P4 允许「默认 SOURCE_DATE_EPOCH 或调用方传入」+「未注入仅标注不可复现」⇒ 默认路径仍可读挂钟；标注 ≠ 消除 | 改为强制契约：入口只消费一次解析好的标量时钟；**无注入且无事件记录 ⇒ 直接失败**；重放必须从 `events.jsonl` 恢复；AC4 增「未注入」反例与「重放用记录时钟」用例 |
| c | P3 现文案会让五案例全部投影失败（`CHOICE.recommendation.option` 是 `a/b/c`，DecisionMatrix 推荐是 `O-001`），影响 `Positive.test_all_cases_pipeline` 的 5 个 subtest | **把 P3 拆成 (a) 不得凭空发明推荐（本文修）与 (b) 图内缺同空间载体（归 ADR-design-010）**；新增「五案例迁移影响表」逐行写明图夹具/CLI/受影响测试；修正「34 项保持绿」的定义 |
| d | `project_stage` 与 `project` 共用「缺数据就放宽」的策略才是后门；P5 留下该风险 | 增「阶段能力矩阵」：阶段校验规则 / 允许缺失节点 / **仍强制字段** / 允许产出 artifact / 是否可发布；S5 后从图重投影，禁止手工覆盖 S4 JSON |
| e | `top3_regrets.provisional` 不合 schema（该字段是数组）；`project.py:201` 还有通用套话补位，sample 已出现该占位值 | 删除 provisional 方案；`top3_regrets` 改取**被推荐 OPTION 的 `costs` 前三项**，缺失即失败；删除套话补位；AC5 断言逐字相等且套话不存在 |
| f | 推荐与选择不一致时会拼错后果（甲的推荐 + 乙的后果） | 同上：来源改为被推荐 OPTION 的 costs，从根上不依赖 ADR |
| g | P2 还应检查「恰好一条」与重复冲突边不被 `hit[0]` 选定；独立检查须拦截「源图缺边但旧 artifact 完整」 | 已写入决策 §1 |
| h | 选项表理由修正：B 的「必然漂移」过强、D 的「都不是架构问题」不准确 | 选项表已按复核结论改写 |
| 下一步 | 先裁决 P3 上游契约再谈实施 | 新增硬前置 ADR-design-010，并在本文标注「010 未落地前 P3 只修一半」+ 过渡路径 `--allow-missing-arch-recommendation`（产物禁入发布链、必须留痕） |

## 第 2 轮 oracle（定向复审）

判定：`REJECT`，但 **a–h 全部闭合**，只剩 1 个**本轮新引入**的 BLOCKER：

- 我写的过渡降级 `--allow-missing-arch-recommendation` 产出 `stage_view` 产物，与「缺载体必须失败」（决策 §2、AC3、AC6）冲突——同一反例既要求失败又允许产出并通过过渡验收；且未说明 DecisionMatrix 必填的 `recommendation` 在该路径下如何合法填充。

### 处置（统一口径为「阻塞，不绕过」）

| 位置 | 改法 |
|---|---|
| 风险章 | 删除降级产出路径，改为**只读诊断通道 `project_diagnose(stage, graph)`**：输出到 `diagnostics/<stage>/`，不是 artifact、不做 schema 校验、不进发布链、**不参与任何 AC 验收** |
| `recommendation` 填充 | 明确诊断输出中保持 `null` + `blocked_reason: "MISSING_ARCH_RECOMMENDATION"`，不伪造值 |
| 已知限制 | 改为「010 未落地前 AC3 与五案例全绿**不可同时成立**；可验的是失败与错误码，不可验的是成功产出合法推荐」 |
| 迁移影响表 | 补明「五案例 DecisionMatrix 投影全部失败是预期阻塞，用诊断观察，不得绕过」 |
| AC | 新增 **AC8** 约束诊断输出不得被当作 artifact 使用 |

- oracle 明示：统一口径后文档层面即可送 critic，无需扩大审查范围，故**不申请第 3 轮 oracle**。

## critic 第 1 轮（arch 档）

判定：`REJECT`，`mergeable: no`，`scope_exceeded: true`。

### BLOCKER

| 项 | finding | 处置 |
|---|---|---|
| **B1** | AC7 要求「34 项不减且全绿」并授权改夹具，而载体**表示形式**归未决的 ADR-010；两种读法（实施方自行定载体 = 越权代行 D10 禁止的决策／不改夹具 = AC7 永不成立）不可同真 | AC7 拆为 **AC7（当前可验收）** 与 **AC7′（被 010 阻塞）**；新增「各 AC 前置依赖与当前可验收性」表；迁移表 P3 行改为「**本 ADR 不改夹具**，五案例 DecisionMatrix 为预期阻塞红」；新增「34 项回归的期望状态」表（29 项须绿；`Positive` 的 DecisionMatrix 步骤必须是 `MISSING_ARCH_RECOMMENDATION`，否则才算回归失败）；影响面从「五案例回归」扩到「S4–S7 产出链 + ADR-001 AC8/AC9」 |

### SHOULD_FIX（已处置）

| # | 项 | 处置 |
|---|---|---|
| 1 | 诊断通道放宽集未声明、未入矩阵、第三落点未登记 | 能力矩阵新增 `project_diagnose` 行（唯一放宽项 `recommendation→null+blocked_reason`、必须复用同一 builder、落点不入消费者路径）；新增偏离 **D16** 并写入 ADR-001 约束 8 与产物表 |
| 2 | AC3 与 S4 回退口径不一致（单点 violated 被一律路由到回 G1） | AC3 拆两条：单点 violated ⇒ 回 S4 重评（≤2 轮后人工）；全部候选 violated ⇒ 才进需求级 / 回 G1 |
| 3 | `stage_view` 未被要求必须存在，对 S5/S6 视图失去判别力 | 改为「所有 `project_stage`/`project_diagnose` 产物**必带** `stage_view`；发布检查判据 = 检出即拒绝」 |
| 4 | `check_artifacts:100-102` 用 `recommendation` 代替「被选中」，在「推荐 A、用户选 B」时误报 | §1 拆成矩阵覆盖与候选归属两条独立判定，后者以 `selected_as/rejected_in` 为准；新增 **AC9** 反例 |
| 5 | P4 调用点漏 `tests/test_regression.py:73-74`、`run_all.sh:7` | 迁移表补齐三处，并规定测试统一注入 `PROJECT_CLOCK` |
| 6 | 重放无 `run_clock` 载体 | patch-protocol §4 新增 `run_clock` 事件（`source: injected|restored`），并声明 artifact 时钟不得从 `ts` 推导 |
| 7 | 后果章「必须等 010 或采用过渡路径」是删降级后的悬空引用 | 改为「本文不提供任何绕过路径（诊断通道不产出 artifact、不参与 AC）」 |
| 8 | ADR-001 未回填 003 结果，且 AC9 依赖表仍写「投影器读 CHOICE.recommendation」 | ADR-001 前置依赖 §2 与后果章已回填为「003 选定 A」；AC9 依赖改为 ADR-010 的载体与绑定，并注明 003 禁止该读法 |
| 9 | D12 未登记展示面收窄 | D12 补「不足三条取全部、标题改为『最可能后悔（≤3 项）』」 |

### NITS（已处置）

选项表 A 的条件项更新（只剩 P3(b)）；AC2 改为断言「读 `how`、无 note 兜底」而非 schema 已强制的存在性；能力矩阵补 S1–S2/S3/S4 各行；Parent 反向引用 D5/D12；P5 行按实测 15 个 OPTION 的 `costs` 均 ≥1 结案（不再「需核对」）。

### 记入 backlog（`scope_exceeded: true`）

- `run_regression.sh:2` 注释「26 项测试」与实际 34 个 `def test_` 的计数漂移 —— 属工程包内既有文档一致性问题，非本 change 范围。

## 第 2 轮 critic（定向复审，预算末轮）

判定：`APPROVE_WITH_CONDITIONS`，`mergeable: yes`，`scope_exceeded: true`。**无 BLOCKER**；B1 与 SF1–SF9 全部判为已闭合。

| 残留 | 处置 |
|---|---|
| SF#1 失败粒度未定义、AC7 口径与期望状态表不一致 | §2 明确「整次投影中止、不写任何 artifact、返回结构化错误码」；AC7 改为「`Positive.test_all_cases_pipeline` 的**唯一**失败原因是 `MISSING_ARCH_RECOMMENDATION`」，并断言 `artifacts/` 无新增 |
| SF#2 门槛计数错误（我写 29，实际 32） | 实跑 `awk` 核对：`Negative 22 / Contract 8 / LedgerGuards 2 = 32`，`Positive 2`；期望状态表与 AC7 均改为 32，并注明「门槛写成 29 会让坏 3 项也算通过」 |
| SF#3 AC3 与 ADR-009/阶段表两套额度 | AC3 只保留投影侧判据，回退路由统一写「以 ADR-009 决策三 + 阶段矩阵为准」 |
| SF#4 AC4 与 ADR-001 AC6 冲突、依赖表漏 004 | AC4 限定为「注入值原样写入时同注入串⇒同字节」，明确**不得**据此推导重放逐字节；依赖表 AC4 行补 ADR-004 |
| SF#5 `projections.md` 未同步已决方向 | §3 改为「A 已采纳 / B、C 待 004」，注入名统一 `PROJECT_CLOCK`（原 `SOURCE_DATE_EPOCH` 已清除）；§7 处置行改为「已裁决（选项 A）」 |
| SF#6 ADR-001 无限定表述与「预期阻塞红」并列 | ADR-001 该行补「唯一例外：DecisionMatrix 预期阻塞红，不计为回归失败」 |
| NIT | Parent 反向引用补 D16；`project_diagnose` 行措辞改为「不跑阶段闸门，但字段要求同对应阶段」；`PROJECT_CLOCK` 写入 patch-protocol 并注明变量名由实现选定；阶段视图文件名规则列为交主题文档的未定项 |

- 影响面精确化：实测只有 `Positive.test_all_cases_pipeline` 一个方法调用 `project.py`（`test_regression.py:73`），其余 32 项不碰投影器，不会因时钟而红。
- backlog（`scope_exceeded`，本轮不返工）：`project.py:9` docstring、`design/README.md:38,124`、`workflow-transformer/README.md:23` 对「纯函数 / fail-closed」的描述需随实现同步；`run_regression.sh:2` 的「26 项」注释漂移。
- critic 明确「均为措辞/指针级，不改决策形状，**无需再次送 critic**」。

## 预算与状态

- 已用：oracle 2 轮（末轮仅剩过渡路径矛盾，已消除）；critic **1 轮**（REJECT，1 BLOCKER + 9 SHOULD_FIX + NITS，均已处置）。
- critic 复审额度剩余 1 轮（本 change 上限 2 轮）。
- 状态保持 `Draft`；关联 change `backlog: design-e2e-flow`。
- **本 ADR 不修改任何 `graph.json` 夹具**；载体表示与 AC7′ 由 ADR-design-010 解锁。
- 未执行回归；「29 项绿 / Positive 预期阻塞红」为静态推断，须 verifier 实跑确认。
