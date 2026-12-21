---
name: design-doc-projection
priority: P1
phase: phase-1
category: core-impl
type: feature
状态: "✅ **已完成并归档**（2026-12-22 归档） · 原记录：pending"
优先级: P1
主题: design-e2e
依赖: ADR-design-001, ADR-design-007, ADR-design-011
来源: roadmap（`design-doc-projection` 行）+ ADR-design-007（落盘命名空间/编号/漂移锚）+ design-e2e-flow D 阶段（A9/A17）
生成时间: 2026-12-21
---

# design-doc-projection

**主题**: design-e2e

## 架构依据

- **ADR-design-001**（约束 8 / 偏离 D4 / AC4）：S7 通过后的交付物 = 架构文档 + ADR Markdown + 双台账；`graph_hash` 与源图一致；手改文档一字符 ⇒ 漂移检查非 0。生成文档落点按 `ADR-design-007`。
- **ADR-design-007**（`Proposed`，2026-12-21）：生成文档落点 `<output_root>/<project_key>/<category>/{architecture.md, adr/ADR-<category>-<nnn>.md}`（默认 `output_root=docs/generated/`；`project_key=<slug>-<sha256(project)[:8]>`；写前**最终解析目标路径**预检；`OUTPUT_PATH_FORBIDDEN` / `OUTPUT_CONFLICT`；交付集 = `status != proposed` **且过 G2**；`graph_hash` 唯一漂移锚；治理目录 `docs/adr` / `docs/architecture` / `workflow-transformer` 禁写）。审稿报告 `.rddf/reviews/ADR-design-007-doc-output-namespace.md`。
- **ADR-design-011**（`Accepted`）：域侧实现留 `workflow-transformer/design/`；运行产物落 `compiler/runs/<run_id>/`（不改）；`workflow-transformer/` 禁止新增 E2E 产物；kernel 不得含 design 词汇。
- **design-e2e-flow D 阶段**：**A9 交付物**（架构文档 + ADR Markdown + 双台账；`Proposed` 不计入交付），**A17 输出根与编号**（按 `ADR-design-007`）。
- **共享真源**（只引用不复制）：`docs/architecture/design-e2e-projections.md` §1/§2/§5（事实源 → 产物、哈希链、投影器硬约束）。
- **ADR-007 的 `Proposed` 状态**：按本仓先例（`ADR-compiler-001` / `ADR-knowledge-001` 在 `Proposed` 时即立项/实施）可作为实施依据；A22 实施基线集合在它 `Accepted` 后才计入，本 change 的 `design.md` 记录其文件 hash 作基线自检。

## 固定输入（D 决策）

> 2026-12-21 planner 起草，经用户确认设计；metis 1 轮复审后按处置收紧。实施方按此表执行，不再另议。

| # | 决策 | 定案 |
|---|---|---|
| **D1** | 投影器形态与入口 | 新增 `workflow-transformer/design/doc_projection.py`（库 + `__main__` CLI：`python3 doc_projection.py <graph.json> [--output-root DIR] [--category design] [--events PATH \| --g2-passed IDS] [--write \| --check-drift]`）；**默认 = `--check-drift`（只读）**；`--write` 与 `--check-drift` 互斥（同给 ⇒ usage error）；`--write` 写前预检全过 → staging（临时目录写全）→ `os.replace` 原子移入；**不改** `check_e2e`。库 API 接受**多图入口**（供批量/碰撞测试，CLI 以单图调用）：`plan_documents(graphs: list, ...)` 构建「最终目标路径 → 身份」映射并在批内/盘上预检 |
| **D2** | 落点 / 编号 / 禁令 | 按 `ADR-design-007`：默认 `output_root=docs/generated/`（相对**仓库根** = `git rev-parse --show-toplevel`，失败则 cwd；`--output-root` 为相对路径时相对仓库根）；`<project_key>=<slug>-<sha256(utf8(project)[:8])>`（`slug`= `project` 中 ASCII 字母数字小写段以 `-` 连接，无则 `project`；哈希输入 = `project` 原始 UTF-8 字节、**不做 Unicode 规范化**）；`<category>` 由 `--category` / 库参数给出（默认 `design`；`[a-z][a-z0-9_-]*` 且不得为保留名 `adr`/`architecture` ⇒ `INVALID_CATEGORY`）；`<nnn>` 取图内 `ADR.id` 三位（不匹配 `ADR-[0-9]{3}` ⇒ `INVALID_ADR_ID`）；`project` 为空/仅空白 ⇒ `MISSING_PROJECT`，含换行/控制字符 ⇒ `INVALID_PROJECT`；写前对**最终解析目标路径**预检（`..`、符号链接、禁写目录 ⇒ `OUTPUT_PATH_FORBIDDEN`）；身份不符/无标记/批内碰撞（同 key 不同原始 `project`，或同图多 ADR 目标相撞）⇒ `OUTPUT_CONFLICT`，**整批零写出** |
| **D3** | 交付集（A9 + 过 G2） | `status != "proposed"` **且过 G2**。**过 G2 由调用方显式给出**：`--events <path>`（存在 `gate_decision(gate=G2, decision=approve)` 即过 G2）或 `--g2-passed <IDS>`（显式 ADR id 集合）；**两者都未给 ⇒ `MISSING_G2_EVIDENCE` fail-closed**（不猜、不默认通过）；交付集 = `status != proposed` ∩ 过 G2 集合；`proposed` / 未过 G2 的 ADR 不生成、不进漂移期望集 |
| **D4** | 输入、预测校验与内容 | 读 `<graph_dir>/artifacts/`（或库参数 `artifacts_dir`）；**投影前必须先校验**：① `validate.validate(graph)` 全绿（失败 `GRAPH_INVALID`）；② artifacts 一致：至少 `arch-doc.validation.graph_hash == h(g)` 且 `adr`/`arch-doc` 的 `inputs[]` 链一致（缺目录 `ARTIFACTS_MISSING` / 陈旧或不一致 `ARTIFACTS_STALE`）；任一失败 **fail-closed 零写出**。内容只投影不新判定：架构文档取 `arch-doc` artifact（views/elements/interfaces/scenarios/`graph_hash`）；ADR 文档取 `adr` artifact 的 `adrs[]` + 引用 `decision-matrix` 同空间载体。文档**不含 `created_at` / 时钟字段**（只含 `graph_hash` + 内容），排序确定（按 id 排序；`PYTHONHASHSEED` 无关）。**不复制** P1–P10 判定式；缺必需字段 fail-closed（不兜底） |
| **D5** | 文档头与正文模板 | 文档头 = 受限 YAML frontmatter（固定键顺序 `source` / `project` / `category` / `graph_hash` / [`adr_id`]；UTF-8 + LF；`project` 单行原文）。正文最小内容契约（由 design.md 细化，但不得删以下段）：`architecture.md` 至少含 `## 视图` / `## 元素` / `## 接口` / `## 场景`（对应 `arch-doc` 各段；空集保留段标题并标明空）；`ADR-<category>-<nnn>.md` 至少含 `## 背景` / `## 决策` / `## 后果` / `## 替代方案`（来源 `adr` artifact 对应字段） |
| **D6** | 漂移检测与写模式 | 期望文件集 = 交付集；扫描范围仅 `<output_root>/<project_key>/<category>/**`（其他目录/其他 project_key 忽略）。`--check-drift` 只读：重投影到临时目录逐字节比对；缺文件/多文件/字节不等 ⇒ 退出 **1** 并列路径；期望路径上的既有文件无 `source: design-doc-projection` 标记或身份不符 ⇒ `OUTPUT_CONFLICT`（退出 2，属错误非漂移）；空目录首次检查 ⇒ 漂移（缺文件，退出 1）；**不写盘**。`--write`：先跑全部预检（身份一致才可覆盖手改内容；无标记/身份不符 ⇒ `OUTPUT_CONFLICT` 不写）→ staging → 原子移入；成功退出 0；再 `--check-drift` 为 0（幂等） |
| **D7** | 错误/退出码/守卫 | 退出码：0 成功（写成功或零漂移）/ 1 漂移（仅 `--check-drift`）/ 2 输入/校验/冲突/禁用路径错误；stderr 结构化 `{"code": ..., "affected": [...]}`（沿用 `ProjectionError` 风格）。错误码：`OUTPUT_PATH_FORBIDDEN` / `OUTPUT_CONFLICT` / `INVALID_ADR_ID` / `INVALID_CATEGORY` / `MISSING_PROJECT` / `INVALID_PROJECT` / `MISSING_G2_EVIDENCE` / `GRAPH_INVALID` / `ARTIFACTS_MISSING` / `ARTIFACTS_STALE`。不改 `docs/adr/**`、`docs/architecture/**`、`compiler/kernel/**`、`compiler/domains/**`、`graph.schema.json`、五份主夹具、`compiler/runs/**` 落点；`test_single_impl` / `test_predicate_source` / `test_landing_order` 保持绿；新模块落域侧、不复制校验/哈希实现（复用 `validate`/`check_artifacts`/`project.h`）；测试一律写临时根、不写仓库 `docs/generated/` |

## 范围

**In Scope**：

1. **文档投影器**（`workflow-transformer/design/doc_projection.py`，新建）：投影前校验（图 + artifacts）→ 交付集过滤（status + 过 G2）→ 架构文档 / ADR Markdown 生成（ADR-007 落点/编号/元数据头/确定性排序）。
2. **漂移检测与写模式 CLI**：`--check-drift` 只读逐字节比对（退出 0/1/2）；`--write` staging + 原子替换；互斥与默认语义按 D1/D6。
3. **安全/冲突预检**：最终解析路径预检（`..`/符号链接/禁写目录）、身份冲突、批内碰撞（库层多图入口）、整批零部分写出。
4. **测试**：正例（五案例/合成多 ADR 图）、校验失败、落点逃逸、编号/category/project 边界、交付集（proposed/未过 G2/superseded）、冲突、漂移（手改/删/多/空目录/无标记）、确定性（跨进程/不同时钟）、守卫与回归。

**Out of Scope**：

- `design-e2e-flow` 其他阶段（A–E 已完成/归既有 change）；`ADR-design-004` 的落地 change（哈希域/时钟规范化，另立）；`ADR-design-005` 落地（已裁决不并入 S7，无实现）。
- **生成文档索引**（从 `docs/adr` / `docs/architecture` 检索生成 ADR 的额外索引）—— 另立决定（backlog），不在本 change。
- ADR Status 转换；`docs/adr/**` / `docs/architecture/**` 的同步/文档投影修订；`compiler/kernel/**`、`compiler/domains/**`、schema、五份主夹具、`compiler/runs/**` 落点改动。
- `check_e2e` / `S7` 发布门的改动（不含 J1–J7，不含文档漂移）；`docs/generated/` 是否入库决策（测试一律临时根）。
- 范围外既存 BL 项（BL-5 / BL-13 / BL-14 / BL-17 / BL-18 等）只记录。

## Why

`ADR-design-001` 的交付物包含「架构文档 + ADR Markdown」，`design-e2e-flow` D 阶段（A9/A17）也要求生成文档与漂移检测 —— 但现状只有结构化 JSON 投影（`project.py` 的 11 份 artifacts）与 `handoff.py`，**没有任何 Markdown 文档投影器、没有漂移检测、没有编号/落点分配**。`ADR-design-007`（2026-12-21）已把落点/编号/漂移锚/安全禁令定死，`design-doc-projection` 的进入条件（`projection` 完成 + 正式落点）已满足。

后果：设计流程的最终交付物缺一半（无 `architecture.md` / 生成 ADR）；手改文档无漂移检测；`docs/adr` 治理序列存在被生成物污染的风险（ADR-007 要堵的）。

## What Changes

1. 新增 `workflow-transformer/design/doc_projection.py`：投影前校验（复用 `validate` / `check_artifacts` 判定）、交付集过滤、文档投影（`architecture.md` + `ADR-<category>-<nnn>.md`）、frontmatter 头、落点/编号按 ADR-007、最终路径预检、冲突预检与整批零写出、确定性排序。
2. 漂移检测与写模式：`--check-drift`（默认，只读，退出 0/1/2）；`--write`（staging + 原子替换）；`--events` / `--g2-passed` 过 G2 证据输入。
3. 测试：新增 `workflow-transformer/design/tests/test_doc_projection.py`（正例 + 反例 + 漂移 + 冲突 + 交付集 + 安全预检 + 确定性 + 守卫），遵守既有守卫。
4. 不改 `check_e2e` / S7 发布门；不改 `docs/adr`、`docs/architecture`、`compiler/kernel/**`、`compiler/domains/**`、schema、夹具。

## Capabilities

- **C1** 生成文档可**投影**：从终态图 + artifacts 生成 `architecture.md` 与每个（`status != proposed` 且过 G2）ADR 的 `adr/ADR-design-<nnn>.md`，带 `graph_hash` 与身份元数据，内容确定性可复现。
- **C2** 漂移**可检测**：手改/缺/多 ⇒ 退出 1 并列路径；`--write` 后归零（幂等）；检查只读。
- **C3** 治理命名空间**不被污染**：落点在 `<output_root>/<project_key>/<category>/…`，禁写路径（`..`/符号链接/治理目录）fail-closed 零写出。
- **C4** 冲突**可阻断**：身份不符/无标记/批内碰撞 ⇒ `OUTPUT_CONFLICT`，整批零部分写出；投影前校验失败（图/artifacts）fail-closed。

## Impact

- **代码**：新增 `workflow-transformer/design/doc_projection.py` + 测试；不改既有 runtime 模块。
- **不改**：`graph.schema.json`、五份主夹具、`compiler/fixtures/SHA256SUMS`、`compiler/kernel/**`、`compiler/domains/**`、`docs/adr/**`、`docs/architecture/**`、`compiler/runs/**` 落点。
- **风险**：① 文档内容为「投影」——若 `arch-doc`/`adr` artifacts 缺字段或陈旧则 fail-closed（不兜底）；② 交付集「过 G2」需调用方给证据（`--events`/`--g2-passed`），未给则拒（不默认通过）；③ 图内 ADR id 非 `ADR-[0-9]{3}` ⇒ `INVALID_ADR_ID`；④ 生成物若未来入库，需确认 `test_predicate_source` 的 `docs/**/*.md` 守卫不误报（本 change 文档不复制谓词定义式，测试用临时根）；⑤ 写模式无并发锁（两进程同时 `--write` 最后写者生效，声明为已知限制）。
- **基线**：实施基线 = 当前 HEAD（含 ADR-004/005/007 裁决 `bae0771` + 台账同步 `ecb5a95`）；实施影响评估记录在 change 的 `design.md`。

## Acceptance

> **总则**：① 反例必须断言具体 `code`/退出码/字段；② 每项新判据须有「正例 + 反例 + 自检能红」，空输入不得平凡全绿；③ 断言对象 = doc_projection 输出/CLI 退出码/stderr JSON/磁盘生成物，不对 ADR 文本做朴素 grep。

- [ ] **AC1 正例投影与元数据头**：终态图 + 一致 artifacts + 过 G2 证据（`--g2-passed` 或 `--events`）⇒ 默认根落 `docs/generated/<project_key>/design/architecture.md` 与 `adr/ADR-design-<nnn>.md`（每个交付 ADR 一份）；frontmatter 含 `source: design-doc-projection`、原文 `project`、`category: design`、`graph_hash`（= 源图 `h(g)`；ADR 另含 `adr_id`）；正文最小段（D5）齐全、与 artifacts 一致；不含 `created_at`。
- [ ] **AC2 落点/禁令**：默认 `output_root=docs/generated/`（相对仓库根）；传临时根 ⇒ 落该根；`output_root` 为 `docs/adr` / `docs/architecture` / `workflow-transformer` / 其子路径 / `./docs/../docs/adr` / 指向治理目录的符号链接 ⇒ `OUTPUT_PATH_FORBIDDEN` 且**零写出**；默认路径计算函数可单测（不写仓库）；治理目录前后快照一致（不触碰 `docs/adr`、`docs/architecture`）。
- [ ] **AC3 编号/交付集/边界**：`<nnn>` 逐字等于图内 `ADR.id` 3 位；非 `ADR-[0-9]{3}` ⇒ `INVALID_ADR_ID`；`--category` 非法/保留名 `adr`/`architecture` ⇒ `INVALID_CATEGORY`；`project` 空/仅空白 ⇒ `MISSING_PROJECT`、含换行/控制字符 ⇒ `INVALID_PROJECT`；中文 `project` 的 `project_key` 哈希段逐字等于 `sha256(utf8(project))[:8]`；`status=proposed` 或**未过 G2** 的 ADR 不生成、不进漂移期望集；`superseded`（`status != proposed`）按口径生成；0 ADR ⇒ 仅 `architecture.md`；全 proposed ⇒ 仅 `architecture.md`；未提供过 G2 证据 ⇒ `MISSING_G2_EVIDENCE` 零写出。
- [ ] **AC4 冲突与零部分写出**：目标已存在且身份不符/无 `source: design-doc-projection` 标记 ⇒ `OUTPUT_CONFLICT`；**库层多图入口**注入两个不同原始 `project` 映射同一 `project_key` ⇒ `OUTPUT_CONFLICT`；**同图 ≥2 个 ADR** 的第二个目标冲突/非法 ⇒ 第一个也不落盘（整批零写出）；staging 写全前失败 ⇒ 无半截文件。
- [ ] **AC5 漂移检测**：手改生成文档一字符 / 删一份 / 多放一份 / 空目录首次检查 ⇒ `--check-drift` 退出 1 并列出路径；`--check-drift` 不写盘（快照/mtime 不变）；期望路径上无标记/身份不符文件 ⇒ `OUTPUT_CONFLICT`（退出 2）；无关目录/其他 `project_key` 文件被忽略；`--write` 后退出 0 且重跑幂等（逐字节一致）；`--write` 覆盖身份一致的手改文档并归零；`--write --check-drift` 同给 ⇒ usage error（exit 2）。
- [ ] **AC6 预测校验与内容保真**：缺 artifacts 目录 / `arch-doc.json`/`adr.json` 缺必需字段 / 图校验不过 / artifacts 的 `graph_hash` 或 `inputs[]` 与当前图不一致 ⇒ 对应错误码（`ARTIFACTS_MISSING`/`ARTIFACTS_STALE`/`GRAPH_INVALID`）、fail-closed **零写出**；文档 `graph_hash` == 源图；ADR 正文取自 `adr` artifact（不出现谓词定义式行块 —— 哨兵/结构断言）；架构文档元素/接口集合 == `arch-doc` artifact；缺字段不写半截；同图 + 同 artifacts、不同 `PROJECT_CLOCK` / 两次独立进程（不同 `PYTHONHASHSEED`）⇒ 文档逐字节一致。
- [ ] **AC7 错误契约/退出码**：`OUTPUT_PATH_FORBIDDEN` / `OUTPUT_CONFLICT` / `INVALID_ADR_ID` / `INVALID_CATEGORY` / `MISSING_PROJECT` / `INVALID_PROJECT` / `MISSING_G2_EVIDENCE` / `GRAPH_INVALID` / `ARTIFACTS_MISSING` / `ARTIFACTS_STALE` 各有反例断言（stderr JSON `{code, affected}` + 退出码 2）；漂移为退出 1；成功 0。
- [ ] **AC8 守卫与回归**：`test_single_impl` / `test_predicate_source` / `test_landing_order` 全绿；`compiler/kernel/**`、`compiler/domains/**`、schema、五份主夹具、`docs/adr/**`、`docs/architecture/**` 零 diff；`compiler/tests` / design / knowledge / plan / exec 回归全绿（写实测数）；`sha256sum -c compiler/fixtures/SHA256SUMS` 7/7；测试不写仓库 `docs/generated/`。
- [ ] **AC9 遗留清扫**：本 change 范围内无 TODO / 临时日志 / 被 skip 的测试 / 未替换的 mock；范围外既存登记项只记录不清理。

## metis 结论

> metis 独立复审（2026-12-21，1 轮，session `ses_d66dec408ffe074zYSPMJhX77Q`）。逐条处置见「复审处置」段。

- **隐藏意图**：要的是「受控交付闭环」（手改 ⇒ 检查非 0；`--write` ⇒ 归零）；默认/测试不得写仓库 `docs/generated/`；ADR-007 后果里提到的「生成文档索引」归属未在草稿出现。
- **歧义**：「批」边界（单图 CLI 与跨 project 碰撞不可构造）；`category` 入参通道缺失；默认 `output_root` 相对谁解析；artifacts 来源与投影前校验（§5 硬约束）；过 G2 口径与 ADR-007 冲突（图/artifacts 无 G2 事实）；元数据头格式与 `project` 含中文/特殊字符；slug/哈希编码细节；多文件漂移扫描范围；`--write`/`--check-drift` 组合语义；错误码/退出码清单；正文模板最小契约；`docs/generated/**` 与 `test_predicate_source` 扫描交互；ADR-007 仍 `Proposed` 是否可作依据。
- **AI slop 风险**：重造校验/哈希实现（撞单实现红线）；通用模板引擎/Markdown AST；自研 YAML 解析器泛化；漂移缓存/索引/配置文件；把 G2/ledger/handoff 检查塞进 doc_projection；测试写仓库默认根；宽泛 grep 断言「不复制 P1–P10」。
- **缺失的验收标准**：投影前校验（缺 artifacts / 字段缺失 / `graph_hash`/`inputs` 不一致 ⇒ code + 零写出）；确定性与时钟（不含 `created_at`、不同时钟逐字节一致、`PYTHONHASHSEED` 稳定）；默认根解析可单测且不写仓库；`project`/slug 边界（空/换行/中文/超长/保留名）；多 ADR 整批原子性；漂移边界（无标记文件、无关目录、空目录）；`--write` 覆盖语义；错误信封与退出码全表；0 ADR/全 proposed/superseded；守卫交互（`docs/**/*.md` 扫描）；AC2 的 `git diff` 断言可执行性。
- **边界情况**：`output_root` 空串/`~`/相对/绝对/末尾斜杠/文件而非目录；符号链接链/TOCTOU；目标为目录/只读/磁盘满；`project` 中文/仅空格/大小写/NFC-NFD；哈希前缀碰撞（需注入 seam）；`ADR-000`/`ADR-1000`/`adr-001`/`ADR-1`；多 ADR、重复 id（schema 拦）、proposed/superseded 混排；五案例仅 1 accepted ADR、无 proposed/superseded 样本需合成图；artifacts 缺/陈旧/与图不符；漂移情形（空目录/非 md/权限 mtime/头身份行/其他 project_key）；并发写；空图/0 ELEM/0 SCENARIO/0 ADR。
- **建议修改**：**P0** ① 定死「批」载体（库层多图入口供碰撞测试；AC4 不再要求单图 CLI 跨 project 碰撞）；② 过 G2 落为可执行前提（显式 `--events`/`--g2-passed`，缺 ⇒ `MISSING_G2_EVIDENCE`）；③ 投影前校验（`<graph_dir>/artifacts/` + `validate` + artifacts `graph_hash`/`inputs` 链，缺/陈旧 code + 零写出）；④ 元数据头定稿（受限 frontmatter 固定键序/编码/`project` 单行规则/`sha256(utf8)` 不归一）；⑤ `--category` 入参通道；⑥ 默认根解析与测试不写仓库；⑦ 不含 `created_at` + 确定性/跨进程排序。**P1** ⑧ 漂移扫描范围与优先级（无标记⇒冲突；无关目录忽略；空目录⇒漂移）；⑨ 错误码/退出码/stderr JSON 全表；⑩ 最小内容契约（D5 段集合）；⑪ `--write` 覆盖语义 + 互斥 + staging；⑫ 生成文档索引归 Out of Scope（另立）；⑬ 守卫交互（测试不写 `docs/generated/`、`docs/**/*.md` 扫描）；⑭ ADR-007 `Proposed` 与实施依据说明。**P2** ⑮ 边界测试清单；⑯ 统一大小写/去重复定义；⑰ frontmatter 字段约定；⑱ 谓词断言改哨兵/结构断言。

## 复审处置（metis → 草稿）

- **P0-1 已定**：D1 增库层多图入口（`plan_documents(graphs)` 建「目标路径→身份」映射并预检）；CLI 保持单图；AC4 改为「盘上身份冲突 + 同图多 ADR 整批原子 + 库层注入碰撞」。
- **P0-2 已定**：D3 写明过 G2 由调用方显式给证据（`--events` 或 `--g2-passed`），未给 ⇒ `MISSING_G2_EVIDENCE`（不猜不默认）；交付集 = `status != proposed` ∩ 过 G2。
- **P0-3 已定**：D4 写死 `<graph_dir>/artifacts/` + 投影前校验（`validate` 全绿 + artifacts `graph_hash`/`inputs[]` 一致），失败码 `GRAPH_INVALID`/`ARTIFACTS_MISSING`/`ARTIFACTS_STALE` + 零写出；复用既有判定不复制。
- **P0-4 已定**：D2/D5 定稿受限 frontmatter 固定键序/UTF-8+LF/`project` 单行非空（空⇒`MISSING_PROJECT`，换行/控制字符⇒`INVALID_PROJECT`）/哈希输入 `utf8(project)` 不归一/`slug` 规则与保留名。
- **P0-5 已定**：D2 增 `--category`（默认 `design`）与 `INVALID_CATEGORY`/保留名。
- **P0-6 已定**：D2 默认 `output_root=docs/generated/` 相对仓库根（`git rev-parse --show-toplevel`，失败 cwd）；AC2 改为默认路径计算可单测（不写仓库）+ 治理目录快照一致。
- **P0-7 已定**：D4 文档不含 `created_at`/时钟字段；AC6 增不同 `PROJECT_CLOCK`/`PYTHONHASHSEED` 跨进程逐字节一致 + 排序按 id。
- **P1-8 ~ P1-14**：D2/D6/AC5 写漂移范围/无标记⇒冲突/无关目录忽略/空目录⇒漂移；D7 错误码/退出码/stderr JSON 全表 + AC7；D5 最小内容契约；D1/D6 `--write` 覆盖语义 + 互斥 + staging；Out of Scope 明写「生成文档索引另立」；D7/AC8 守卫交互；架构依据写明 ADR-007 `Proposed` 可作依据（按先例）与 A22 基线口径。
- **P2-15 ~ P2-18**：边界测试并入 AC3/AC4/AC6；D1/D2/D7 单一权威定义；frontmatter 字段沿用既有约定；AC6 谓词断言用哨兵/结构断言（不宽泛 grep）。
