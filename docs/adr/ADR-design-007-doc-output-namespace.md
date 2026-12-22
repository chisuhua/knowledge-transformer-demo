# ADR-design-007 · 生成文档的落盘命名空间、编号与漂移锚

## 元数据

| 项 | 值 |
|---|---|
| Status | **`Accepted`**（2026-12-22 转 Accepted：关联 change `design-doc-projection` 已归档且 verifier 9/9 AC pass；转正批次 oracle → critic 双审见 `.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`。原起草审稿：2026-12-21 起草；oracle 首轮 REJECT → 复审 REJECT（3 项，预算用尽）→ critic 第 1 轮 REJECT（2 BLOCKER）→ 第 2 轮 APPROVE，无 BLOCKER；审稿报告 `.rddf/reviews/ADR-design-007-doc-output-namespace.md`） |
| Date | 2026-12-21 |
| Author | architect session（本仓库） |
| Parent | `ADR-design-001`（约束 8 / 偏离登记 **D4** / AC4）、`ADR-design-011`（目录与落点边界） |
| 关联 change | `openspec/changes/archive/2026-12-22-design-doc-projection/`（**已立项、已归档**；实现提交 `9310093`，归档提交 `3763cc3`） |
| AC 映射 | 本文 Verification AC1–AC8 ↔ change Acceptance AC1–AC9（**非一一对应**，实质核对：AC1→AC1+AC2+AC7；AC2→AC1+AC3+AC4；AC3→AC3（错误码/退出码断言另见 change AC7）；AC4→AC2+AC8；AC5→AC5+AC3；AC6→AC1+AC4+AC5；AC7→AC1+AC3；AC8→AC4+AC2+AC6；change AC6/AC7/AC8 **仅部分子句**参与上述映射，其余子句与 AC9 属实现级契约，不映射本文 Verification） |
| 审稿报告 | 起草：`.rddf/reviews/ADR-design-007-doc-output-namespace.md`；转正：`.rddf/reviews/ADR-design-004-005-007-acceptance-review.md` |
| 验收证据 | `.rddf/reviews/design-doc-projection-verify.md`（**change 级** AC1–AC9 = **9/9 pass**，非本文 Verification AC1–AC8 已全勾选）；归档包 `openspec/changes/archive/2026-12-22-design-doc-projection/` |
| 机制真源 | `docs/architecture/design-e2e-projections.md` §1/§2 |

## 背景与问题

`ADR-design-001` 约束 8 的**临时**落点（架构文档 → `docs/architecture/<slug>.md`；决策文档 → `docs/adr/ADR-<category>-<nnn>-<slug>.md`）与本仓的**治理命名空间**（`docs/adr/ADR-design-*` / `ADR-compiler-*` 等手写 ADR 序列、`docs/architecture/*.md` 主题文档）**物理重叠**；多项目生成物只靠 `<slug>` 无法区分。偏离 **D4** 把落盘命名空间上提为独立裁决（约束 8 明写「最终命名空间以 ADR-design-007 为准」）。

### 实测前提

| 事实 | 证据 |
|---|---|
| `docs/adr/` 是手写治理 ADR 命名空间（`ADR-design-001…012`、`ADR-compiler-001/002`、`ADR-knowledge-001`） | `ls docs/adr/` |
| `docs/architecture/` 是架构主题文档命名空间（6 份主题文档） | `ls docs/architecture/` |
| 图根有 `project`（字符串，五夹具为中文）与 `version`；**无** `project_id` | `workflow-transformer/design/*/graph.json` |
| 运行产物（artifact / handoff / 台账 / 阶段视图 / 诊断）落 `compiler/runs/<run_id>/`；`workflow-transformer/` **禁止**新增 E2E 产物 | `docs/architecture/design-e2e-projections.md` §1、ADR-011 D17 |
| 图内 `ADR.id` 形如 `ADR-001`（schema 约束 `ADR-[0-9]{3}`） | 五份夹具；`workflow-transformer/design/schema/common.schema.json` |
| A9 交付集排除 `Proposed`：只有 `status != Proposed` 且过 G2 的 ADR 计入交付 | `.rddf/improvements/design-e2e-flow.md` A9 |

## 决策

**生成文档的落点 = 调用方给出的 `output_root` 下的项目/域隔离命名空间，与治理命名空间物理分离；生成 ADR 以图内 ADR 节点 id 编号（不重新分配）；漂移以图哈希为锚（重投影逐字节比对）；安全禁令按「最终解析后的目标路径」校验。**

1. **逻辑输出根 `output_root`**：默认 **`docs/generated/`**（相对仓库根）；其**配置入口形态**（参数 / 环境变量 / 配置）归 `design-doc-projection` 的 design.md 定稿（本 ADR 只定语义默认值）。
2. **写前路径预检（对最终解析路径）**：写入前对 `output_root`、每个路径分量与既有符号链接做规范化解析（去 `..`、`realpath`）；**每个最终目标路径**必须①位于解析后的输出根之内；②不得等于/位于 `docs/adr/`、`docs/architecture/`、`workflow-transformer/` 之下，也不得是旧布局 `design/<req-id>/doc|adr`；违反 ⇒ fail-closed（`OUTPUT_PATH_FORBIDDEN`，**零写出**）。
   - **禁止只检查 `output_root` 的字符串形式**：`output_root=./docs/../docs/adr`（未规范化前看似不在禁列）或 `output_root` 下某级目录是指向 `docs/adr` 的符号链接 —— 只有解析后的**最终目标路径**才能拦截 ⇒ 以最终目标路径为准（`AC1` 反例）。
   - 所有目录 -> 路径 -> 身份预检**全部通过后才开始写盘**（避免多 ADR 部分写出）；任何冲突 ⇒ 零写出。
3. **路径段安全**：`project_key` / `category` / `adr_id` 均为**单一路径段**（禁 `/`、`..`、控制字符；`category` 为域 id `[a-z][a-z0-9_-]*`，非法 ⇒ `INVALID_CATEGORY`；`category` 不得取保留名 `architecture` / `adr`）；符号链接逃逸视为 `OUTPUT_PATH_FORBIDDEN`。
4. **项目隔离（slug + 原始 project 的稳定哈希）**：
   - `<project_key> = <slug>-<sha256(project)[:8]>`；`<slug>` = `project` 字符串中 ASCII 字母数字小写段以 `-` 连接（无则取 `project`）。不同原始 `project` 字符串（含归一后 slug 相同者）通常得到不同 `project_key`；**若发生哈希前缀碰撞（不同原始 `project` 映射到同一 `project_key`）** ⇒ 写入前按**冲突身份 `(project, …)`** 判 `OUTPUT_CONFLICT` fail-closed（**绝不互相覆盖**）；空/非法 `project` ⇒ `MISSING_PROJECT`。
   - `<project_key>` 不得取保留名 `architecture` / `adr`（防与固定段混淆）；**批内碰撞预检**：写前构建「最终目标路径 → 冲突身份」映射 —— 同批内两个不同原始 `project` 映射到同一 `project_key`（哈希前缀碰撞）⇒ `OUTPUT_CONFLICT` 整批零写出（不靠落盘先后判定）。
5. **子布局（含 `category`）**：
   - 架构文档 → `<output_root>/<project_key>/<category>/architecture.md`
   - 决策文档 → `<output_root>/<project_key>/<category>/adr/ADR-<category>-<nnn>.md`
   - `<category>` = 域 id（design 域 `design`）；`<nnn>` = 图内 `ADR.id` 的数字后缀（**schema 约束 `ADR-[0-9]{3}` ⇒ 逐字取 3 位**，不重编号）；`ADR.id` 不匹配 ⇒ `INVALID_ADR_ID`。
   - 生成 ADR **不带 `<slug>` 段**（`ADR-<category>-<nnn>-<slug>.md` 模板只用于治理 ADR）。
6. **交付集口径（对齐 A9）**：只投影 **`status != proposed` 且过 G2** 的 ADR（A9 口径：`Proposed` 不计入交付，且须过 G2 才算交付）；`proposed` 或未过 G2 的 ADR 不生成、不进漂移期望集（「过 G2」由输入侧的 G2 判定结果/调用方显式标记提供）；若要生成 Proposed 预览须另立决定。
7. **身份元数据（所有文档）**：顶部机器可读头（frontmatter 或首行注释，形态由 `design-doc-projection` design.md 定稿）必含：`source: design-doc-projection`、**原始 `project`、`category`**、`graph_hash`；ADR 额外含 `adr_id`。**覆盖/冲突身份 = `(project, category)`（ADR 再加 `adr_id`）**——不以 `project_key` 代替原始 `project`。
8. **编号与覆盖冲突**：目标文件已存在时：头部身份（`project`/`category`/`adr_id`）与本次不符，或文件无 `source: design-doc-projection` 标记 ⇒ `OUTPUT_CONFLICT` fail-closed（不覆盖）；身份一致 ⇒ 仅按显式重投影原子替换（tmp→rename）。
9. **漂移检测**：把当前图重投影到临时目录，与磁盘生成物**逐字节**比对（期望文件集 = 上述交付集）：缺文件 / 多文件 / 字节不等 ⇒ 漂移（退出非 0、列出路径）；显式重投影（写模式）后归零（写模式的 CLI 形态归 `design-doc-projection` design.md）。**`graph_hash` 是唯一漂移锚**；重投影只覆盖带 `source: design-doc-projection` 标记的文件。
10. **旧落点禁令**：生成物不得写 `docs/adr/`、`docs/architecture/`（治理命名空间）、`design/<req-id>/doc|adr`、`workflow-transformer/`；运行产物落点仍按 ADR-011 / ADR-001（`compiler/runs/<run_id>/`），不受本 ADR 改变。
11. **不裁决**：正文模板、漂移 CLI 形态、`output_root` 配置入口形态 —— 归 change `design-doc-projection` 的 design.md。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| **A. `docs/generated/<project_key>/<category>/{architecture.md, adr/ADR-<category>-<nnn>.md}`，默认根 + 最终目标路径预检 + project_key 含原始 project 哈希** | **采纳** | 与治理命名空间物理分离；跨项目/跨域不可撞；根检查 + 最终目标检查双保险；漂移锚 = `graph_hash` |
| B. 沿用 `docs/architecture/` / `docs/adr/`（前缀 `project_key` 区分） | 否决 | 仍进治理目录 ⇒ 治理编号序列/扫描器会把生成物当手写 ADR；多项目冲突只是被前缀掩盖 |
| C. 落 `compiler/runs/<run_id>/docs/…`（运行目录内，gitignore） | 否决 | 交付物不可传阅/不可入库；run 目录是重放输入源，不是文档交付落点 |
| D. 落顶层 `design-out/<project_key>/…` | 否决 | 新顶层目录须按 ADR-011 D17 登记；无现成扫描/忽略配置 |
| E. 只检查 `output_root` 字符串 + 保留名（无最终目标路径检查） | 否决 | `output_root=./docs/../docs/adr` 或输出根下的符号链接可绕过字符串检查、最终落进治理目录 ⇒ 必须以解析后的最终目标路径为准 |
| F. 可碰撞 slug 作 `project_key`（不同项目可同 key，靠 `OUTPUT_CONFLICT` 挡） | 否决 | 同 key 且都含 `ADR-001` 时无法区分原始项目 ⇒ 可能互相覆盖；用 `slug-<hash8>` 直接消除碰撞 |
| G. 生成 ADR 保留 `<slug>`（`ADR-<category>-<nnn>-<slug>.md`） | 否决 | slug 派生不确定/中文难 slug；图内 `ADR.id` 已唯一 ⇒ `<nnn>` 足够 |

## 后果 / 代价

**正面**：治理 ADR/主题文档命名空间不被污染；生成文档按项目/域隔离、可入库、可漂移检测；编号确定（图内 ADR id）；安全禁令按最终路径校验，根检查绕过被堵住。
**负面**：生成文档不在 `docs/adr` / `docs/architecture` 下，从这些目录检索全部 ADR 的消费方需要额外的生成文档索引（归 `design-doc-projection`）；`docs/generated/` 是新增目录；`project_key` 带 8 位哈希（中文项目 slug 段退化为 `project`）不算可读但稳定唯一。
**风险**：
- 归一化/符号链接解析依赖 `realpath`；若同一路径在不同主机解析不同（挂载）⇒ 由 `OUTPUT_PATH_FORBIDDEN` fail-closed，不写。
- 漂移检测依赖确定性投影；`ADR-design-004` 落地前重投影对 `created_at` 时间敏感（按其裁决口径）。未落地前测试用临时 `output_root`，不写仓库默认根。
- 生成 ADR 的编号依赖图内 `ADR.id`（schema 已约束 `ADR-[0-9]{3}`）；非匹配 ⇒ `INVALID_ADR_ID`，不猜编号。
- `Proposed` ADR 不生成（A9 口径）；若消费方期待其存在，须另立决定。
- **回滚路径**：本决策未落地、纯新增目录、无数据迁移 ⇒ 回滚 = 删除 `docs/generated/` 并回退同步的文档编辑（回到 ADR-001 临时落点），代价为零；不需要迁移/兼容层。

## Verification（前瞻判据）

- [ ] **AC1 输出根与最终路径预检**：未传 ⇒ `<repo>/docs/generated/<project_key>/<category>/…`；传临时根 ⇒ 落该根；`output_root` 为 `docs/adr` / `docs/architecture` / `workflow-transformer` 或其子路径 ⇒ `OUTPUT_PATH_FORBIDDEN` 且零写出；**反例**（须触发最终路径校验的场景）：`output_root` 为指向 `docs/adr` 的符号链接，或 `output_root=./docs/../docs/adr` ⇒ `OUTPUT_PATH_FORBIDDEN` 且零写出；正常临时 `output_root` 必须成功（预检不误伤）。
- [ ] **AC2 项目/域隔离**：两个不同 `project` ⇒ 不同 `project_key` 子目录**或**（哈希前缀碰撞时）`OUTPUT_CONFLICT` fail-closed——**绝不互相覆盖**（含「归一后 slug 相同但原始字符串不同」两个项目）；同 `project` 不同 `category` ⇒ 不撞架构文档；同 `project_key` 写入已存在文件的身份不同 ⇒ `OUTPUT_CONFLICT` 且**零部分写入**（第二个文件冲突时第一个也不写）。
- [ ] **AC3 编号**：`ADR-design-001.md` 的 `<nnn>` 逐字等于图内 `ADR.id` 的 3 位数字；`ADR.id` 非 `ADR-[0-9]{3}` ⇒ `INVALID_ADR_ID`；`category` 非 `[a-z][a-z0-9_-]*` ⇒ `INVALID_CATEGORY`；`project_key`/`category`/`adr_id` 含 `..` 或 `/` ⇒ 拒绝。
- [ ] **AC4 治理目录零写入**：生成后 `git diff -- docs/adr docs/architecture` 为空（生成物不落在治理目录；符号链接指向治理目录同样被 `OUTPUT_PATH_FORBIDDEN` 拒绝）。
- [ ] **AC5 漂移检测**：手改生成文档一字符 / 删一份 / 多放一份 ⇒ 漂移检查退出非 0 并列出路径；显式重投影后退出 0；期望文件集不含 `Proposed` 或未过 G2 的 ADR。
- [ ] **AC6 生成物标记与冲突身份**：生成文档带 `source: design-doc-projection` + 原始 `project` + `category` + `graph_hash`（ADR 另带 `adr_id`）；重投影只覆盖带该标记且身份一致的文件（无标记/身份不符 ⇒ `OUTPUT_CONFLICT`）。
- [ ] **AC7 交付集（A9）**：图中 `status=proposed` 或未过 G2 的 ADR 不生成文件、不进漂移期望集；`status != proposed` 且过 G2 的 ADR 各生成一份。
- [ ] **AC8 写入原子性**：一批生成中任一目标冲突/非法 ⇒ 整批零写出（临时目录校验全部通过后才写）。

## 已知限制 / 同步项

- 本 ADR 不裁决正文模板、CLI 形态与 `output_root` 配置入口（归 change `design-doc-projection`）。
- 覆盖 `ADR-design-001` 约束 8 的**生成物落点**部分；治理 ADR 模板不变。
- 同批同步（architect）：`docs/architecture/design-e2e-projections.md` §1 两行；`docs/adr/ADR-design-001-e2e-flow.md` 约束 8 / D4 / **AC4（`:150`）** / 流水线旧路径 (`:89`、`:99`、`:170` 的落点/依赖表述)；`docs/adr/ADR-design-011-project-layout.md:79`（`落点命名空间待 ADR-007`）。
- 同批同步（**planner**，architect 写集之外）：`.rddf/roadmap.md:21`（`design-doc-projection` 进入条件「正式落点待 ADR-007」→ 已定）、`.rddf/improvements/design-e2e-flow.md` 的 007 依赖行 / D 进入条件 / A17（`:38`、`:55`、`:92`）。
