# design E2E · 投影、哈希链与重放

> 配套决策：`docs/adr/ADR-design-001-e2e-flow.md`；相关决策：ADR-design-003（投影器可否修正）、ADR-design-004（重放规范化）
> 用途：把「文档是事实源的投影」落成可操作契约，并明确可复现性边界。

## 1. 事实源与产物

唯一事实源：`graph.json`。一切产物都是它的投影，**永不回写图**。

| 产物 | 去向 | 说明 |
|---|---|---|
| 架构文档（生成） | `<output_root>/<project_key>/<category>/architecture.md` | 默认 `output_root=docs/generated/`；视图化投影，带 `graph_hash`；**不落治理目录**（`docs/adr` / `docs/architecture`）；见 `ADR-design-007` |
| 决策文档（生成） | `<output_root>/<project_key>/<category>/adr/ADR-<category>-<nnn>.md` | 图内每条 ADR 一文件；编号 = 图内 `ADR.id` 三位数字；交付集 = `status != proposed` 且过 G2（A9）；见 `ADR-design-007` |
| 需求台账 | `compiler/runs/<run_id>/台账-需求.md` | `ledger.py` 投影（支持 `dest` 参数）；**E2E 产物不得写入 `workflow-transformer/`**（ADR-011 D17） |
| 决策台账 | `compiler/runs/<run_id>/台账-决策.md` | 同上 |
| artifact 信封 | `compiler/runs/<run_id>/artifacts/*.json` | `project.py` 投影（输出目录由输入图路径推导，故把图放进 run 目录即可隔离）；终态产物**不得**带 `stage_view` |
| 阶段视图 | `compiler/runs/<run_id>/artifacts/`（带 `stage_view`） | `project_stage()` 中间态投影，**永不进入发布链**；发布检查判据是「检出 `stage_view` 即拒绝」 |
| 诊断输出 | `compiler/runs/<run_id>/diagnostics/<stage>/` | `project_diagnose()` 只读诊断，**不是 artifact**：不被 `check_artifacts.py` 枚举、必须通不过 artifact schema、不参与任何 AC 验收 |
| 运行台账 | `compiler/runs/<run_id>/{events.jsonl,raw/,input_snapshot.json}` | 重放唯一输入源；目录整体 gitignore（ADR-011 §3） |
| handoff | `compiler/runs/<run_id>/handoff.json` | **非 S7 必过**（`ADR-design-005`）；由 handoff 消费方独立校验（`check_handoff.py`） |
| 只读输入图 | `compiler/fixtures/<case>/graph.json` | 入 git，受完整 SHA-256 字节守卫（ADR-011 §5） |
| **权威 schema 原件** | `workflow-transformer/design/schema/graph.schema.json` | 入 git，受**同一份** SHA-256 字节守卫覆盖（ADR-011 §5 三类来源之二）。**不得复制副本进 `compiler/fixtures/`**——副本会让守卫只覆盖副本、权威文件改了不红 |

**禁止**落回旧布局 `design/<req-id>/doc|adr`（方案 §5.5 的历史写法）。

## 2. 哈希链

```
graph_hash → artifact.inputs[].hash → …
```

规则：
1. 每份产物头部写 `graph_hash`，投影器复算，不一致即报「手改漂移」。
2. artifact 信封的 `inputs[].hash` 指向上游 artifact 的内容哈希，形成内容寻址链。
3. 上游任何变化，下游整条标 `stale`；**只重算受影响子图**，不全量重算（全量重算会悄悄改掉已确认结论）。

现有校验落点：`check_artifacts.py`（往返一致 + 哈希链）、`check_ledgers.py`（台账 hash）、`check_handoff.py` J4（design_hash）。

## 3. `created_at` 与纯函数的冲突（必须裁决）

现状缺陷：`project.py:47` 用 `datetime.now(timezone.utc)` 写每份 artifact 的 `created_at`，且该字段参与 `h(obj)` 内容哈希 → 同一张图重投影会得到**不同文本与不同下游哈希**，「排除时间戳」并不足以保证逐字节重放。

**已裁决部分**（`ADR-design-003` §4）：采用**固定时钟 + 强制注入**——投影入口只消费一次解析好的标量时钟（注入名 `PROJECT_CLOCK`，run 级载体为 `events.jsonl` 的 `run_clock` 事件）；代码路径**不得回退** `datetime.now()`；既无注入又无 `run_clock` 记录 ⇒ 直接失败。

**已裁决**（`ADR-design-004`，2026-12-21）：规范形式 = `YYYY-MM-DDTHH:MM:SSZ`（RFC 3339 UTC 秒精度、大写 Z）；`resolve_clock()` 是注入值唯一归一化入口（受限 RFC 3339 子集 → UTC 秒精度；非法/缺时区 ⇒ `INVALID_CLOCK`），`is_canonical_clock()` 为共享严格校验器（`run_clock` 写入/恢复/产物检查使用，恢复路径不归一）；**`created_at` 移出内容哈希域**（`h(obj)` 非变异剔除顶层 `created_at`；字段仍在 artifact，不改 schema）。三案对比保留为历史记录：

| 方案 | 状态 |
|---|---|
| A. 固定时钟（强制注入，不回退挂钟） | **已采纳**（ADR-003 §4） |
| B. 信封规范化白名单（留在哈希域） | 否决（ADR-004：不同时钟仍污染全链哈希） |
| C. 时间戳移出哈希域（`.meta.json`） | 部分采纳：**移出哈希域**（`h` 剔除字段）；**不搬家**（不改 schema、不新增落点） |

**裁决后的口径**：同图 + **同一规范时钟串** ⇒ artifact 逐字节一致（录像重放从 `run_clock` 恢复同串）；不同规范时钟串 ⇒ 仅 `created_at` 字段字节不同、其余字节与全部哈希一致。`inputs[].hash` 不再证明 `created_at` 未被篡改（完整性由 `check_artifacts` 的规范串/同值/对 `run_clock`/全量 `inputs[]` 校验承担）。旧 run 重放边界见 `ADR-design-004`。

## 4. 三种重放，分别验收

| 重放类型 | 依赖 | 可承诺 |
|---|---|---|
| 投影重放 | 同一 `graph.json` | 按 `ADR-design-004`：同图 + 同一规范时钟串 ⇒ 逐字节一致（不同规范时钟仅 `created_at` 字段差异；`inputs[].hash` 不随 `created_at` 变） |
| 录像重放 | `compiler/runs/<run_id>/raw/*` + `events.jsonl`（含完整 ops 与 `kernel_writes`） | 无 LLM，确定性重放 patch 与门决策；结果逐字节一致（不含 `created_at` 派生字段） |
| live 重跑 | 重新调用模型 | **不承诺**逐字节；仅比对不变量与结构 |

把三者混为一谈是最常见的验收造假。

## 5. 文档投影器的硬约束

- 投影前必须先过校验，否则是 fail-open。
- 文档是投影，**永不回写事实源**。
- 下游程序不读 Markdown，读结构化投影（`artifacts/*.json`、`handoff.json`）。
- 中间态**不能**复用要求最终图合法的 `project()`；需 `project_stage()`（见 `design-e2e-stage-validation.md` §3.11）。

## 6. 接缝消费者矩阵（字段级传输契约）

回应复审：「上游最有用字段是否下发」不能只靠 AC 提及，必须有确定的数据流。

| 上游字段 | 必须到达 | 投影载体 | 断言方式 |
|---|---|---|---|
| `NEED.falsifier` | 用户（G1 展示面）、Architect 上下文（IntentBrief） | 台账「需求台账」列 + `intent-brief.json` entries[].needs[].falsifier | 唯一哨兵逐跳断言；台账缺该列即失败 |
| `OPTION.claims[].note`（依据） | Evaluator、ADR 的 Alternatives 理由 | `option-<instance>.json` | 非空且含依据；空泛即失败 |
| `serves.how` | ADR 的「意图承接」段、IntentBrief 对照 | `option-<instance>.json` serves[].how（**不得读成 note**） | 哨兵断言原值透传 |
| `assesses.note` | DecisionMatrix 的死因说明 | `decision-matrix.json` | 非空 |
| `CHOICE.recommendation` | 决策台账「我推荐」、G2 展示面 | `decision-matrix.json` recommendation | 必须来自 Evaluator，不得由投影回退为「首个存活候选」 |
| `DRIVER.measurement` | handoff（**必须到达**，供 plan 消费；与是否进入 S7 无关 —— `ADR-design-005`） | `handoff.json` measurements | 逐字段透传 |

**硬规则**：投影器**不得**用默认值替代缺失字段（如 `neutral`、`首个存活候选`、`note` 兜底 `how`）；缺失即投影失败，交回角色补齐。这是 fail-closed 在投影侧的落点。

## 7. 已知缺口（投影侧，须先修或显式接受）

| 缺口 | 位置 | 影响 |
|---|---|---|
| 缺评补 `neutral` | `project.py:170` | 「Evaluator 漏评」仍显示矩阵无空格 |
| 推荐取首个存活候选 | `project.py:187-188` | 不读 `CHOICE.recommendation`，矩阵/选择/ADR 可能矛盾 |
| `serves.how` 读成 `note` | `project.py:153-157` | 承接理由被套话替换，检查仍通过 |
| falsifier 不进台账/ handoff | `ledger.py`、`handoff.py` | 证伪条件到不了用户与下游 |
| 中间态 DecisionMatrix | `project.py:183-203` | S4 无 ADR 可读，无法直接投影 |

处置**已裁决**（`ADR-design-003` 选定选项 A）：对现有投影器做最小修正 + 新增 `project_stage()`，并规定投影器**不得用默认值兜底**（缺 `assesses`、缺 `how`、无同空间推荐载体 ⇒ 整次投影中止并返回结构化错误码）。其中「架构推荐的同空间载体」的**表示形式**另由 `ADR-design-010` 裁决；`ADR-design-010` 落地前，五案例的 DecisionMatrix 投影是**预期阻塞**，不是可绕过的问题。
