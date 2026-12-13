# roadmap

| change | 范围 | 状态 | 进入条件 |
|---|---|---|---|
| `design-adr012-data-ownership` | ADR-design-012 落地：`OPTION` 增必填 `data_ownership`（schema 增量）+ **8 份图 / 24 个 OPTION** 补齐 + **首次建立** `compiler/fixtures/SHA256SUMS` | **可开工**（`ADR-design-012` 已转 `Proposed`；critic 复审 `APPROVE_WITH_CONDITIONS` / 零 BLOCKER）。**必须排在 `design-projection-hardening` 与 `design-adr010-carrier` 之前**（见「落地顺序」） |
| `design-adr010-carrier` | ADR-design-010 落地：内核物化架构选型 CHOICE + 五案例夹具补该 CHOICE 与 `assesses.note` | **blocked** | architect 裁决 010（**已起草**，Status `Draft`）；**必须在 `design-projection-hardening` 之后**（否则投影器已 fail-closed 而夹具尚无载体 ⇒ `Positive` 真红） |
| `design-projection-hardening` | 投影 fail-closed、`validate` 拆分、强制时钟、阶段视图与诊断通道、`check_artifacts` 双判定 | **blocked** | ~~无外部前置~~ → **待 `ADR-design-011` 转 Accepted**（其 §6 同步清单 **10 项**完成，含本行、`improvement`、`proposal`、根目录 `.gitignore` 与共享谓词真源）；**必须排在 `design-adr012-data-ownership` 之后**（schema 增量先落，夹具基线才稳定） |
| `design-e2e-runtime` | runner、`RoleExecutor`、patch 鉴权、事件台账与重放 | backlog | `design-projection-hardening`；真后端待 ADR-002 |
| `design-gate-machine` | G1/G2 状态机、逐子句激活、七条件、有界回退、stale 生命周期 | backlog | runtime 完成；**G2 条件 1 的第三维反例依赖 `design-adr012-data-ownership`** |
| `design-doc-projection` | 架构文档与 ADR Markdown 投影、漂移检测、输出根与编号 | backlog | projection 完成；正式落点待 ADR-007 |
| `design-e2e-vertical-slice` | 真实模型切片、`check_e2e`、六类对抗、Accepted 申请包 | backlog | 上述全部 + ADR-008（或降级口径） |

## 落地顺序（**硬约束**，来源 `ADR-012` §5 + `ADR-003` AC7 / AC7′）

```
design-adr012-data-ownership  →  design-projection-hardening  →  design-adr010-carrier
   （schema + 24 处 data_ownership      （投影器 fail-closed + 时钟）        （架构选型 CHOICE + assesses.note）
     + 首次建立 SHA256SUMS
     + 下游 plan 夹具 design_hash 重算）
```

⚠️ **每个改动夹具的 change 必须同批携带自己的级联刷新**（2026-12-13 builder 实施期证实）：改 design 图 ⇒ `h(g)` 变 ⇒ **plan 层夹具内嵌的 `design_hash` / `critical_path.computed_from` 失效**（实测：plan 层回归报「计划的 design_hash 与当前设计不一致，需重算」）⇒ 该重算必须与夹具改动**同批**，否则仓库处于「回归红」状态。**BL-3 由此解法**：「同批」的锚点从「**时钟注入**」改为「**该 change 自己造成的失效**」（夹具改动 or 时钟注入）——两个锚点可能落在不同 change，不能绑死在时钟注入上。

**为什么是这个顺序**（两条硬判据交叉得出）：

| 判据 | 结论 |
|---|---|
| `ADR-003` **AC7**（change A 的验收）：`Positive.test_all_cases_pipeline` 的 DecisionMatrix 步骤的**唯一**失败原因必须是 `MISSING_ARCH_RECOMMENDATION` ⇒ **change A 执行时夹具里必须还没有载体** | ⇒ **change A 必须早于 change 0** |
| `ADR-003` **AC7′**（载体落地后）：五案例 DecisionMatrix 投影**成功**且 34 项全绿 ⇒ 载体落地时投影器必须**已经**按 P3 读同空间载体 | ⇒ **change A 必须早于 change 0** |
| `ADR-010` AC1(b)：「change 0 时五份 `graph.json` **仅**新增该 CHOICE」 ⇒ change 0 的 diff 不得含第三维补齐 | ⇒ **012 的 change 必须早于 change 0** |
| `ADR-011` §5 / ADR-003 AC8：11 份 artifact 必须在**最后一次夹具改动之后**重投影 | ⇒ **重投影提交最后** |

| 破坏方式 | 先红的判据 |
|---|---|
| change 0 排在 change A **之前** | 投影器已 fail-closed 而夹具已有载体 ⇒ `Positive` 的 DecisionMatrix **成功** ⇒ **ADR-003 AC7 先红**（且 32 项非 Positive 仍绿，红得「不显眼」） |
| 012 的 change 排在 change 0 **之后** | change 0 的提交 diff 同时含「CHOICE 节点」与「15 处第三维补齐」⇒ **ADR-010 AC1(b) 字面读法失真**，两个 change 的归因不可分离 |
| 012 的 change 与 change 0 **同批** | 两个 change 的 diff 混在一起 ⇒ 两个 ADR 的 AC **归因不可分离** |
| 重投影排在任何夹具改动**之前** | artifact 基线与夹具不一致 ⇒ **回归红** |
| 012 的 change 排在 change A **之后** | 夹具已变而 artifact 已按旧夹具重投影 ⇒ 基线不一致 ⇒ 回归红 |

**该顺序须在 builder 批次落成可执行断言**（提交序检查 + `git diff --name-status` 检查：change 0 的 diff **不含** `data_ownership`、change A 的 diff **不含** `graph.json`），不得只靠流程约定。

## 开工门禁（ADR-design-011 §6 / AC7）

`design-projection-hardening` 现为 **blocked**，原因不是技术不确定，而是**同一决策存在两份互斥的落点口径**：旧 proposal 写「就地改参考树、可立即开工」，新 ADR-011 写「域实现留原处但 E2E 运行时落 `compiler/`」。两条路线同时合法会导致第一个 commit 就写错目录。解锁条件 = ADR-011 的 **10 项**同步清单全部完成并转 `Accepted`。

**当前完成度（2026-12-13）**：architect 侧 **6 项已完成**（ADR-001 / ADR-003 / projections.md / stage-validation.md / patch-protocol.md / 共享谓词真源）；**planner 侧 3 项**（本文件、`improvement`、`design-projection-hardening/proposal.md`）**在本批完成**；**builder 侧 1 项**（根目录 `.gitignore`）**待 builder 批次**。

## backlog（登记项，来源 `ADR-design-012` §5 / critic 复审 SF5）

| # | 登记内容 | owner | 触发条件 | 回滚 / 回退路径 |
|---|---|---|---|---|
| **BL-1** | `ADR-design-010` AC1(a)「采纳时 `graph.schema.json` 字节不变」的**基准未定义**（相对「010 起草时」还是相对「010 自己的落地 change」？）。`ADR-design-012` §5 自采读法：AC1(a) 约束的是 **010 自身的落地 change 不改 schema**，D23 授权的增量不计入 ⇒ **该读法不放宽 AC1(a) 的意图**，但措辞歧义必须写死 | ADR-010 的下一轮审稿 | 010 获批开新一轮审稿额度时 | 若下一轮选定读法 (a)（相对 010 起草时），则 **§5 的落地顺序与 change 0 的先后须重新裁决**（012 的 change 可能需要推迟到 010 采纳之后） |
| **BL-2** | `ADR-design-010` AC1(b)「change 0 时五份 `graph.json` **仅**新增该 CHOICE」与 change 0 的既有范围（补 `assesses.note`）**字面互斥**（实测五份夹具 `assesses` 边 12/15/21/12/15，**当前均无** `note`）⇒ 该 AC 的字面读法**本来就不可能全绿** | ADR-010 的下一轮审稿 | 同上 | 若须走字面读法，则 change 0 的范围须拆成两个提交（CHOICE 节点 / `assesses.note`），并同步改 AC1(b) 措辞 |
| **BL-3** | `ADR-design-003` AC8 要求 11 份 artifact 的重投影「**与时钟注入同批**」，但重投影还会被**夹具改动**触发 ⇒ 「同批」的锚点必须覆盖两种来源 | ADR-003 的下一轮审稿 | 003 获批开新一轮审稿额度时 | **解法（2026-12-13 builder 实施期证实）**：锚点改为「**该 change 自己造成的失效**」——夹具改动 ⇒ 同批重算下游 plan 夹具的 `design_hash` 并刷新产物；时钟注入 ⇒ 同批刷新产物。**不**再要求「重投影排在最后一次夹具改动之后」（那会让每个改夹具的 change 之间留一段红） |

## 外部待决（architect）

- **尚未起草**：ADR-design-002（执行后端）、ADR-design-004（`created_at` 规范化）、ADR-design-005（handoff 是否 S7 必过）、ADR-design-007（落盘命名空间）。其中 **002 与 004 会实际阻塞 change B / E**。
- **已起草、Status 仍 `Draft`**：ADR-design-003 / 008 / 010 / 011 / 012。
  - **008**（闸门披露）决定条件 6 的 (b) 半边；**010**（选择载体）是 change 0 的内容；**012**（数据归属载体）是 change `design-adr012-data-ownership` 的内容；**011**（目录边界）的 §6 清单是 change A 的开工门禁。
- ⚠️ **本轮不推进 008 / 010 的 Status 变更**：按「不用加审轮次收敛、用落地红灯判分」的方针，二者的审稿额度均已耗尽（010：oracle 1 + critic 3；011：oracle 2 + critic 3，第 3 轮经用户批准），**BLOCKER 的闭合未经复审确认** ⇒ 维持 `Draft`，靠实现判分。其条款在各自 `Accepted` 前只按 improvement 的降级口径引用，且**不计入** A22 的实施基线集合。
