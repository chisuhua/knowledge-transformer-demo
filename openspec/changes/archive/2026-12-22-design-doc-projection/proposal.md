# design-doc-projection

**ac_sharing**: full
**source_improvement**: design-doc-projection
**siblings**: []

## Why

`ADR-design-001` 的交付物包含「架构文档 + ADR Markdown」，`design-e2e-flow` D 阶段（A9/A17）也要求生成文档与漂移检测 —— 但现状只有结构化 JSON 投影（`project.py` 的 11 份 artifacts）与 `handoff.py`，**没有任何 Markdown 文档投影器、没有漂移检测、没有编号/落点分配**。`ADR-design-007`（2026-12-21）已把落点/编号/漂移锚/安全禁令定死，`design-doc-projection` 的进入条件（`projection` 完成 + 正式落点）已满足。

后果：设计流程的最终交付物缺一半（无 `architecture.md` / 生成 ADR）；手改文档无漂移检测；`docs/adr` 治理序列存在被生成物污染的风险（ADR-007 要堵的）。

- **ADR-design-001**（约束 8 / 偏离 D4 / AC4）：S7 通过后的交付物 = 架构文档 + ADR Markdown + 双台账；`graph_hash` 与源图一致；手改文档一字符 ⇒ 漂移检查非 0。生成文档落点按 `ADR-design-007`。
- **ADR-design-007**（`Proposed`，2026-12-21）：生成文档落点 `<output_root>/<project_key>/<category>/{architecture.md, adr/ADR-<category>-<nnn>.md}`（默认 `output_root=docs/generated/`；`project_key=<slug>-<sha256(project)[:8]>`；写前**最终解析目标路径**预检；`OUTPUT_PATH_FORBIDDEN` / `OUTPUT_CONFLICT`；交付集 = `status != proposed` **且过 G2**；`graph_hash` 唯一漂移锚；治理目录 `docs/adr` / `docs/architecture` / `workflow-transformer` 禁写）。审稿报告 `.rddf/reviews/ADR-design-007-doc-output-namespace.md`。
- **ADR-design-011**（`Accepted`）：域侧实现留 `workflow-transformer/design/`；运行产物落 `compiler/runs/<run_id>/`（不改）；`workflow-transformer/` 禁止新增 E2E 产物；kernel 不得含 design 词汇。
- **design-e2e-flow D 阶段**：**A9 交付物**（架构文档 + ADR Markdown + 双台账；`Proposed` 不计入交付），**A17 输出根与编号**（按 `ADR-design-007`）。
- **共享真源**（只引用不复制）：`docs/architecture/design-e2e-projections.md` §1/§2/§5（事实源 → 产物、哈希链、投影器硬约束）。
- **ADR-007 的 `Proposed` 状态**：按本仓先例（`ADR-compiler-001` / `ADR-knowledge-001` 在 `Proposed` 时即立项/实施）可作为实施依据；A22 实施基线集合在它 `Accepted` 后才计入，本 change 的 `design.md` 记录其文件 hash 作基线自检。

## What Changes

**In Scope**:

- **文档投影器**（`workflow-transformer/design/doc_projection.py`，新建）：投影前校验（图 + artifacts）→ 交付集过滤（status + 过 G2）→ 架构文档 / ADR Markdown 生成（ADR-007 落点/编号/元数据头/确定性排序）。
- **漂移检测与写模式 CLI**：`--check-drift` 只读逐字节比对（退出 0/1/2）；`--write` staging + 原子替换；互斥与默认语义按 D1/D6。
- **安全/冲突预检**：最终解析路径预检（`..`/符号链接/禁写目录）、身份冲突、批内碰撞（库层多图入口）、整批零部分写出。
- **测试**：正例（五案例/合成多 ADR 图）、校验失败、落点逃逸、编号/category/project 边界、交付集（proposed/未过 G2/superseded）、冲突、漂移（手改/删/多/空目录/无标记）、确定性（跨进程/不同时钟）、守卫与回归。

**Out of Scope**:

- `design-e2e-flow` 其他阶段（A–E 已完成/归既有 change）；`ADR-design-004` 的落地 change（哈希域/时钟规范化，另立）；`ADR-design-005` 落地（已裁决不并入 S7，无实现）。
- **生成文档索引**（从 `docs/adr` / `docs/architecture` 检索生成 ADR 的额外索引）—— 另立决定（backlog），不在本 change。
- ADR Status 转换；`docs/adr/**` / `docs/architecture/**` 的同步/文档投影修订；`compiler/kernel/**`、`compiler/domains/**`、schema、五份主夹具、`compiler/runs/**` 落点改动。
- `check_e2e` / `S7` 发布门的改动（不含 J1–J7，不含文档漂移）；`docs/generated/` 是否入库决策（测试一律临时根）。
- 范围外既存 BL 项（BL-5 / BL-13 / BL-14 / BL-17 / BL-18 等）只记录。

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

