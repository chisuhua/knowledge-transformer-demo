# roadmap

| change | 范围 | 状态 | 进入条件 |
|---|---|---|---|
| `design-adr012-data-ownership` | ADR-design-012 落地：`OPTION` 增必填 `data_ownership`（schema 增量）+ **8 份图 / 24 个 OPTION** 补齐 + **首次建立** `compiler/fixtures/SHA256SUMS` + 同批重算 2 份 plan 夹具的 `design_hash` | **已实施**（commit `66befd0`；守卫 39 项绿、`sha256sum -c` 6/6、D5 语义差分 8/8、沙箱回归 71/71 绿）。⚠️ **D7 判红**：红因 = 三份反例图**自始** schema 拦截（既存缺陷 ⇒ 判别力为零）⇒ **载体本身已落地**，**门禁演示断言的修复**待 **BL-5** |
| `design-adr010-carrier` | ADR-design-010 落地：内核物化架构选型 CHOICE + 五案例夹具补该 CHOICE 与 `assesses.note` + 同批重算 2 份 plan 夹具的 `design_hash` | **blocked** | architect 裁决 010（**已起草**，Status `Draft`）；**必须在 `design-projection-hardening` 之后**（否则投影器已 fail-closed 而夹具尚无载体 ⇒ `Positive` 真红）；**且重投影迁移提交必须晚于它**（载体落地后投影才恢复成功） |
| `design-projection-hardening` | 投影 fail-closed、`validate` 拆分、强制时钟、阶段视图与诊断通道、`check_artifacts` 双判定 | **可开工**（门禁已解） | `ADR-design-011` **已 `Accepted`**（2026-12-13：§6 十项全部完成 + 审稿闭合，oracle 第 3 轮 / critic 第 4 轮 / 复审 `mergeable: yes`）。**必须早于 `design-adr010-carrier`**（AC7 / AC7′）；实施计划见 `.rddf/plans/design-projection-hardening.md` |
| `design-e2e-runtime` | runner、`RoleExecutor`、patch 鉴权、事件台账与重放 | backlog | `design-projection-hardening`；真后端待 ADR-002 |
| `design-gate-machine` | G1/G2 状态机、逐子句激活、七条件、有界回退、stale 生命周期 | backlog | runtime 完成；**G2 条件 1 的第三维反例依赖 `design-adr012-data-ownership`** |
| `design-doc-projection` | 架构文档与 ADR Markdown 投影、漂移检测、输出根与编号 | backlog | projection 完成；正式落点待 ADR-007 |
| `design-e2e-vertical-slice` | 真实模型切片、`check_e2e`、六类对抗、Accepted 申请包 | backlog | 上述全部 + ADR-008（或降级口径） |

## 落地顺序（**硬约束**，来源 `ADR-012` §5 + `ADR-003` AC7 / AC7′）

```
design-adr012-data-ownership  →  design-projection-hardening  →  design-adr010-carrier  →  artifact 重投影迁移提交
   （schema + 24 处 data_ownership      （投影器 fail-closed + 时钟）        （架构选型 CHOICE + assesses.note）   （五案例 × 11 份 = 55 份 artifacts）
     + 首次建立 SHA256SUMS
     + 同批重算 2 份 plan 夹具 design_hash）                              ↑ 载体落地后投影才恢复成功 ⇒ 重投影只能在这里
```

⚠️ **下游级联分两类（2026-12-13 builder 实施期实测，X5 → X6 两版）**：

| 类别 | 触发源 | 失效表现 | 处置 |
|---|---|---|---|
| **输入侧**（plan 夹具的 `design_hash` / `critical_path.computed_from`） | 改 design 图 ⇒ `h(g)` 变 | plan 层回归报「计划的 design_hash 与当前设计不一致，需重算」 | **同批重算**（012 的 change 已做；change 0 的 change **必须**做 ⇒ 其 AC-C0-8 的冻结路径集须补这 2 份） |
| **输出侧**（`artifacts/**`） | 改 design 图 ⇒ `h(g)` 变 | 已提交的产物与源图脱节 | **只能在载体落地后**执行一次 ⇒ 归**最后一步**。⚠️ **change A 处不可执行**（`ADR-003` AC3：推荐源缺失 ⇒ 整次中止、**零 artifact 写出**）⇒ 「产物刷新并入每个改夹具的 change」（X5 的解法）**被证伪** |

⇒ ⇒ **BL-3 的解法（修订）**：「同批」的锚点 = **该 change 自己造成的失效**，但**只对输入侧级联成立**；输出侧级联的锚点是「**载体已落地**」⇒ **不得并入「同批」**。
⇒ ⇒ **哪一段顺序是硬的**：「change A 早于 change 0」（`ADR-003` AC7 / AC7′）与「012 早于 change 0」（`ADR-010` AC1(b)）是硬的；**012 与 change A 之间的相对次序未被任何 AC 约束** ⇒ 不得当作硬约束。「change 0 早于关闭提交」由 `ADR-003` AC3 + `ADR-011` **AC8** 第 2 条共同约束。

⚠️ **stale 窗口（BL-6）当前开启**：起点 = `66befd0`（源图被改），终点 = 关闭提交。窗口期间 60 份交付包与源图失配，**这不是故障、是登记在案的窗口态**；关闭提交的判据见 `ADR-011` AC8 与 `compiler/tests/test_landing_order.py::DeliveryFreshnessTest`。

**为什么是这个顺序**（两条硬判据交叉得出）：

| 判据 | 结论 |
|---|---|
| `ADR-003` **AC7**（change A 的验收）：`Positive.test_all_cases_pipeline` 的 DecisionMatrix 步骤的**唯一**失败原因必须是 `MISSING_ARCH_RECOMMENDATION` ⇒ **change A 执行时夹具里必须还没有载体** | ⇒ **change A 必须早于 change 0** |
| `ADR-003` **AC7′**（载体落地后）：五案例 DecisionMatrix 投影**成功**且 34 项全绿 ⇒ 载体落地时投影器必须**已经**按 P3 读同空间载体 | ⇒ **change A 必须早于 change 0** |
| `ADR-010` AC1(b)：「change 0 时五份 `graph.json` **仅**新增该 CHOICE」 ⇒ change 0 的 diff 不得含第三维补齐 | ⇒ **012 的 change 必须早于 change 0** |
| `ADR-003` **AC3**（推荐源缺失 ⇒ **整次中止、零 artifact 写出**）+ `ADR-011` **AC8**（已提交的旧 artifact 必须被刷新一次） | ⇒ **重投影只能在载体落地后** ⇒ ⇒ **重投影晚于 change 0** |

| 破坏方式 | 先红的判据 |
|---|---|
| change 0 排在 change A **之前** | 投影器已 fail-closed 而夹具已有载体 ⇒ `Positive` 的 DecisionMatrix **成功** ⇒ **ADR-003 AC7 先红**（且 32 项非 Positive 仍绿，红得「不显眼」） |
| 012 的 change 排在 change 0 **之后** | change 0 的提交 diff 会**同时**含「CHOICE 节点」与「24 处第三维补齐」⇒ **ADR-010 AC1(b) 字面读法失真** + **ADR-012 AC1 的提交序断言先红**，两个 change 的归因不可分离 |
| 012 的 change 与 change 0 **同批** | 两个 change 的 diff 混在一起 ⇒ 两个 ADR 的 AC **归因不可分离** |
| 重投影排在任何夹具改动**之前** | artifact 基线与夹具不一致 ⇒ **回归红**（**ADR-011 AC8**） |
| 重投影排在 change 0 **之前** | 载体未落地 ⇒ 投影整次中止 ⇒ 重投影写出 **0 份** ⇒ **提交为空** ⇒ 「旧 artifact 已刷新」**静默不成立**（无判据先红 ⇒ 只能靠人读提交发现） |
| 012 的 change 排在 change A **之后** / 两者互换 | **无判据先红**（该相对次序不是硬约束）⇒ **不得把惯例当硬约束** |

**该顺序已在 builder 批次落成可执行断言**（`compiler/tests/test_landing_order.py`）—— 不再只靠流程约定。断言对象 = **提交序列与提交 diff**（`git log` / `git diff-tree`），**不是** ADR 文本：
- **硬约束三条**：012 早于 change 0（AC1(b)）、change A 早于 change 0（AC7 / AC7′）、change 0 早于重投影（AC3 + ADR-011 AC8）；
- **前缀性质**（防「空集判据恒真」）：后一组落地 ⇒ 前一组必须全部落地 ⇒ 守卫从第一天起就不是空转；
- **路径签名识别步骤**（不靠提交信息文本）：012 = 首次新增 `SHA256SUMS`、change A = 首次修改 `project/validate/check_artifacts.py`、change 0 = 首次修改五份主夹具、重投影 = 首次修改 `artifacts/*.json`；
- **diff 路径集断言**：012 的提交路径集**恰为** D5 / D9 的冻结集（14 个文件）；change 0 的 diff 不含 `graph.schema.json` 与 `data_ownership`；change A 的 diff 不含任何夹具；
- **级联纪律**：改主夹具的提交**必须同批**重算 2 份 plan 夹具，且**不得**同时改 `artifacts/**`（输出侧独立成提交）；
- ⚠️ **012 与 change A 的相对次序不断言**（无 AC 约束它 ⇒ 把惯例当硬约束会让守卫误红）。

## 开工门禁（ADR-design-011 §6 / AC7）

**已解除（2026-12-13）**。历史：`design-projection-hardening` 曾为 **blocked**，原因不是技术不确定，而是**同一决策存在两份互斥的落点口径**：旧 proposal 写「就地改参考树、可立即开工」，新 ADR-011 写「域实现留原处但 E2E 运行时落 `compiler/`」。两条路线同时合法会导致第一个 commit 就写错目录。

**完成度**：§6 的 **10 项全部完成** —— architect 侧 **6 项**（ADR-001 / ADR-003 / projections.md / stage-validation.md / patch-protocol.md / 共享谓词真源）、planner 侧 **3 项**（本文件、`improvement`、`design-projection-hardening/proposal.md`）、builder 侧 **1 项**（根目录 `.gitignore`，commit `5fd5b3a`）✅。
⇒ ⇒ **`ADR-design-011` 已转 `Accepted`**（2026-12-13）⇒ 门禁**已解除**，`design-projection-hardening` **可开工**（实施计划：`.rddf/plans/design-projection-hardening.md`）。⚠️ ADR-011 §6 的 `.gitignore` 行原写「（仓库根，**当前不存在**）」，已按事实改为「**已存在**」（该行是**完成度标记**，非决策内容）。

## backlog（登记项，来源 `ADR-design-012` §5 / critic 复审 SF5）

| # | 登记内容 | owner | 触发条件 | 回滚 / 回退路径 |
|---|---|---|---|---|
| **BL-1** | `ADR-design-010` AC1(a)「采纳时 `graph.schema.json` 字节不变」的**基准未定义**（相对「010 起草时」还是相对「010 自己的落地 change」？）。`ADR-design-012` §5 自采读法：AC1(a) 约束的是 **010 自身的落地 change 不改 schema**，D23 授权的增量不计入 ⇒ **该读法不放宽 AC1(a) 的意图**，但措辞歧义必须写死 | ADR-010 的下一轮审稿 | 010 获批开新一轮审稿额度时 | 若下一轮选定读法 (a)（相对 010 起草时），则 **§5 的落地顺序与 change 0 的先后须重新裁决**（012 的 change 可能需要推迟到 010 采纳之后） |
| **BL-2** | `ADR-design-010` AC1(b)「change 0 时五份 `graph.json` **仅**新增该 CHOICE」与 change 0 的既有范围（补 `assesses.note`）**字面互斥**（实测五份夹具 `assesses` 边 12/15/21/12/15，**当前均无** `note`）⇒ 该 AC 的字面读法**本来就不可能全绿** | ADR-010 的下一轮审稿 | 同上 | 若须走字面读法，则 change 0 的范围须拆成两个提交（CHOICE 节点 / `assesses.note`），并同步改 AC1(b) 措辞 |
| **BL-3** | `ADR-design-011` **AC8** 要求 11 份 artifact 的重投影「**与时钟注入同批**」，但重投影还会被**夹具改动**触发 ⇒ 「同批」的锚点必须覆盖两种来源 | ADR-011 的下一轮审稿 | 011 获批开新一轮审稿额度时 | **解法（2026-12-13 builder 实施期实测，X6 修订）**：把级联**拆成两类** —— **输入侧**（plan 夹具的 `design_hash`）锚点 = 「该 change 自己造成的失效」⇒ **同批重算**；**输出侧**（`artifacts/**`）锚点 = 「**载体已落地**」⇒ **只能在 change 0 之后**执行一次（**不得**并入「同批」：change A 处投影整次中止、零写出 ⇒ 重投影提交会是空的） |
| **BL-4** | ~~`ADR-design-011` AC8 的「重投影提交」归属与 `ADR-design-003` AC3 / AC7 冲突~~ | architect | — | **✅ 已裁决（2026-12-13，用户批准 oracle 第 3 轮 + critic 第 4 轮 + 复审）**：AC8 重写为「**交付包新鲜度**」的**内容判据**（固定注入串 `PROJECT_CLOCK=1970-01-01T00:00:00Z` 下重跑 `project.py` + `handoff.py` ⇒ 已提交内容必须**逐字节相等**），归属 = **载体落地后的独立关闭提交**（不得并入 change 0 / change A）；`handoff.json` **并入**该提交（60 份 = 55 artifacts + 5 handoff）；ADR-012 的三处文本差异挂 **BL-7** |
| **BL-6** | **stale 窗口当前处于开启态**：产物最后一次改动停在 `b274e5a`，源图在 `66befd0`（新增 `data_ownership`）被改 ⇒ **HEAD 的 60 份交付包已与源图失配**（五案例实测：artifact 信封 `graph_hash` 与 `handoff.json` 的 `design_hash` 全部与当前 `h(g)` 不等）；既有判据（`check_artifacts` 的 `graph_hash` 断言只在就地投影之后跑、回归只判 returncode）**自证** ⇒ 从未先红 | builder（窗口登记）+ planner（台账） | 载体落地（change 0）之后 | 窗口**起点** = `66befd0`，**终点** = **关闭提交**（`ADR-011` AC8 第 2 条）。**已落成机器判据**（`compiler/tests/test_landing_order.py::DeliveryFreshnessTest`）：① 存在性（change 0 落地 ⇒ 关闭提交必须存在）；② 路径集（`diff-tree` 路径集 == `git ls-files` 的 60 份 glob 全集、状态全 `M`、不混夹具/代码）；③ 内容（固定注入串重跑 ⇒ 逐字节相等，检查**关闭提交与 HEAD 两个**引用）。窗口开启期间判据显式 `skip`（**不可判定 ≠ 通过**），并有 5 条反例自检证明「一旦可判定就能红」 |
| **BL-7** | **`ADR-design-012` 有三处文本与本仓已 `Accepted` 的 `ADR-design-011` AC8 第 6 条不一致**：§5 第 5 步仍写「五案例 × 11 份 = **55 份**」；§后果风险与 §已知限制仍写「`handoff.json` 的重导出**当前无 owner**」并把 owner 指为 change 0 / change A（恰是 AC8 禁止的两个候选） | architect（改 ADR-012 的文本） | ADR-012 下次修订时 | **当前以 AC8 第 6 条的优先级声明为准**（可执行：60 份 / 独立关闭提交 / 不得并入 change 0 或 A）⇒ 不阻断；本行只为**消掉仓内的已知文本漂移**，**不得静默** |
| **BL-5** | **三份反例图自始 schema 拦截 ⇒ 门禁演示断言自始假绿**：`sample/graph-pregate.json` / `sample/graph-broken.json` / `case/graph-nodegate.json` 自创建起（`b274e5a`）就缺 `attributed_to` 等当前 schema 必需字段 ⇒ `validate.py:142` 提前返回、**不变量根本不执行** ⇒ 三份图的 FAIL **全是** schema 错误（18 / 17 / 22 条），**没有一条**是它们各自的指定缺陷 ⇒ `run_regression.sh` 第三节只判退出码 ⇒ **判别力为零**（`ADR-012` 的 **D7 因此判红**） | **planner / architect**（先定「指定缺陷码清单」，再交 builder 实施） | `design-adr012-data-ownership` 的 D7 闭合前 | **解法**：① **先写下**三份反例图各自应触发的**具体缺陷码**（该清单从未存在 ⇒ 正是假绿的根因）；② 由**独立 change** 基于**当前**主夹具**重建**三图并各自注入**单点缺陷**（不是给旧副本打补丁——旧副本是 schema 演进前的化石）；③ 断言**具体缺陷码**而非退出码；④ 该 change **不改** 5 份主夹具与 `SHA256SUMS`（反例图不在 ADR-011 §5 的清单内）⇒ 不与 ADR-010 AC1(b) 冲突 |

## 外部待决（architect）

- **尚未起草**：ADR-design-002（执行后端）、ADR-design-004（`created_at` 规范化）、ADR-design-005（handoff 是否 S7 必过）、ADR-design-007（落盘命名空间）。其中 **002 与 004 会实际阻塞 change B / E**。
- **已起草、Status 仍 `Draft`**：ADR-design-003 / 008 / 010。（**011** 已 `Accepted`；**012** 为 `Proposed` 且其 change **已实施**。）
  - **008**（闸门披露）决定条件 6 的 (b) 半边；**010**（选择载体）是 change 0 的内容；**012**（数据归属载体）是 change `design-adr012-data-ownership` 的内容（**已实施**）；**011**（目录边界）的 §6 清单是 change A 的开工门禁（**10 项已全部完成 ⇒ 只差 Status 转换**）。
- ⚠️ **本轮不推进 003 / 008 / 010 的 Status 变更**：按「不用加审轮次收敛、用落地红灯判分」的方针，二者的审稿额度均已耗尽（010：oracle 1 + critic 3；011：oracle 2 + critic 3，第 3 轮经用户批准；003：oracle 2 + critic 3），**BLOCKER 的闭合未经复审确认** ⇒ 维持 `Draft`，靠实现判分。其条款在各自 `Accepted` 前只按 improvement 的降级口径引用，且**不计入** A22 的实施基线集合。
  - ✅ **011 已转 `Accepted`（2026-12-13）**：其 §6 清单**10 项全部完成**，且 **BL-4 的 AC8 归属冲突**已按用户批准开轮裁决（oracle 第 3 轮 `APPROVE` → critic 第 4 轮 `REJECT`（1 BLOCKER）→ 复审 `APPROVE_WITH_CONDITIONS` / `mergeable: yes`，零 BLOCKER）。**转 Accepted 的依据** = 其 §6 与 AC7 的十项完成 + 审稿闭合，**不适用**「真实模型垂直切片」（该条是 `ADR-001` 自身的自指签批判据，且 oracle 的裁定范围为 ADR-001/003/009；否则 change A → 垂直切片 → Accepted → change A 成环）。
