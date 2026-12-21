# ADR-design-007 审稿报告 · 生成文档落盘命名空间、编号与漂移锚

## 意图检查点

- 意图来源：用户 2026-12-21「切 architect」确认 recommendation（① 起草 `ADR-design-007` 并解除 `design-doc-projection` 的进入条件；② 收 D31 文档同步 backlog）。
- 范围边界：只裁决**生成文档**（架构文档 + ADR Markdown）的落盘根、项目/域隔离、编号、漂移锚/检测与安全禁令；不裁决正文模板、CLI/配置入口形态；不改运行产物落点（`compiler/runs/<run_id>/`）、schema/夹具。
- 审查域：其他审查（项目内 `docs/adr` + `docs/architecture`）。

## oracle

- **第 1 轮**（`ses_d679ae432ffejGHBJkg270H097`）：**REJECT** —— 5 项 must-fix：① 最终目标路径预检（堵 `output_root=.`+`project=docs` 绕过、`..`、符号链接、`category` 安全段、整批预检后写）；② 身份元数据与冲突身份 `(project, category[, adr_id])` + project_key 唯一性/AC2 一致；③ A9 交付集（排除 `Proposed`）；④ 去掉具体 CLI/库参数名、扩同步清单（architect + planner）；⑤ `ADR-[0-9]{3}` 编号口径统一。
- **第 2 轮（复审）**：**REJECT** —— 3 项剩余：哈希前缀碰撞不能声称「不可碰撞」；A9 漏「且过 G2」；`--write` 与「不裁决 CLI 形态」冲突 + 同步清单漏 ADR-001 AC4。oracle 预算用尽（1 轮 + 1 复审）⇒ 剩余闭合项交 critic 复核。
- 3 项修订：碰撞时按冲突身份判 `OUTPUT_CONFLICT` fail-closed（AC2 改「不同 key 或冲突，绝不覆盖」）；交付集 = `status != proposed` **且过 G2**；去掉 `--write` 具体形态 + 同步项补 `ADR-001` AC4。

## critic（arch 档）

- **第 1 轮**（`ses_d677ee6b5ffedFXpp6ECA049xr`）：**REJECT**，2 BLOCKER —— ① `ADR-design-001:99` 流水线图旧路径未同步（与约束 8/AC4/D4 矛盾 + 同步声明失实）；② ADR-007 AC1 反例（`output_root=.`+`project=docs`）与决策 2/4 矛盾（hash 后缀已消解该例）。SHOULD_FIX：批内碰撞预检、`category` 保留名、回滚路径。
- **第 2 轮（复审）**：**APPROVE**，`mergeable: yes`，`scope_exceeded: false`，无新增 BLOCKER（2 BLOCKER 闭合 + 3 SHOULD_FIX 已修）。

## 处置摘要

- 决策：`output_root` 默认 `docs/generated/`（配置入口形态归 design.md）；写前对**最终解析目标路径**预检（`OUTPUT_PATH_FORBIDDEN`，禁 `docs/adr`、`docs/architecture`、`workflow-transformer/`、旧布局）；`<output_root>/<project_key>/<category>/{architecture.md, adr/ADR-<category>-<nnn>.md}`；`<project_key> = <slug>-<sha256(project)[:8]>`（批内碰撞预检 → `OUTPUT_CONFLICT` 整批零写出）；身份 = `(project, category[, adr_id])`；`<category>` 禁保留名 `adr`/`architecture`；`<nnn>` 取 `ADR-[0-9]{3}` 三位逐字；交付集 = `status != proposed` 且过 G2（A9）；`graph_hash` 唯一漂移锚；无标记/身份不符不覆盖；回滚 = 删 `docs/generated/` + 回退同步（零迁移）。

## 同步落点（architect 已改）

- `docs/adr/ADR-design-007-doc-output-namespace.md`（新，Status=`Proposed`）
- `docs/architecture/design-e2e-projections.md`（§1 生成架构文档/决策文档两行）
- `docs/adr/ADR-design-001-e2e-flow.md`（D4、约束 8、`:99` 流水线图、前置依赖 item3、AC4、AC4 状态行、未决项段）
- `docs/adr/ADR-design-011-project-layout.md:79`（生成文档落 `docs/generated/`）

## 遗留（交 planner / 用户）

- **planner 同批**（architect 写集之外）：`.rddf/roadmap.md:21`（`design-doc-projection` 进入条件「正式落点待 ADR-007」→ 已定）；`.rddf/improvements/design-e2e-flow.md` 007 依赖行 / D 进入条件 / A17（`:38`、`:55`、`:92`）。
- **转正 / 立项回填**：`design-doc-projection` 立项后回填「关联 change」与「AC 映射」；ADR Status 转 `Accepted` 待后续（当前 `Proposed`）。
