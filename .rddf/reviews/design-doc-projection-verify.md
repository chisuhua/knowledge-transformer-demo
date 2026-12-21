# design-doc-projection · 验收报告

> **判据来源**：`openspec/changes/design-doc-projection/proposal.md` 的 `## Acceptance` 段（AC1–AC9，9 条）——本 change 自身声明的验收标准。
> **补充判据**：`openspec/changes/design-doc-projection/design.md` 的接口契约（D1–D7 落点）。
> **实现锚点**：`openspec/design-doc-projection` 分支 tip = `3b5a8cfb7654cf4d822ef094d8216c52181bce87`（commit `feat(design): add doc_projection generator with drift check`）。
> **verdict cache**：`.rddf/state/verifier/.ac-verdict-design-doc-projection.json`（`ac_fingerprint = 1f53b58c…`）
> **验证主体**：rdd-verifier v2.0 LLM Verification Protocol（agent 自身即 LLM；无外部 provider）
> **已用轮次**：1 / 3（`loop_count = 0`，`route = archive-ready`，无失败重试）

## 结论

**9 / 9 AC 全部 pass**（`verification_state = passed`，`failed_acs = []`）。无失败项，无路由建议（不需要 `implementation_gap` / `proposal_drift` 回环）。

| AC | 判定 | 置信度 | 核心证据 |
|---|---|---|---|
| AC1 正例投影与元数据头 | **pass** | 0.95 | 端到端实跑 exit=0 写出 2 份；frontmatter 键序 `source/project/category/graph_hash`（ADR 另含 `adr_id`）、`graph_hash = sha256:9612550e2a94fa95` == 源图 `h(g)`；无 `created_at` |
| AC2 落点/禁令 | **pass** | 0.95 | 禁写 6 场景（`docs/adr`/`docs/architecture`/`workflow-transformer`/子路径/`./docs/../docs/adr`/符号链接）⇒ `OUTPUT_PATH_FORBIDDEN`；默认根 `<repo>/docs/generated/`；治理目录前后快照逐字节一致 |
| AC3 编号/交付集/边界 | **pass** | 0.95 | `<nnn>` 逐字取 `ADR.id` 3 位；10 个错误码边界各有反例；中文 `project` 哈希段 == `sha256(utf8)[:8]` 且 NFC/NFD 不归一；`proposed` 不生成、`superseded` 生成、0/全 proposed ⇒ 仅 `architecture.md` |
| AC4 冲突与零部分写出 | **pass** | 0.90 | 无标记/身份不符 ⇒ `OUTPUT_CONFLICT` 且目标未改写；两个不同 `project` 映射同一 `project_key` ⇒ 冲突且 0 个 `.md` 落盘；第二 ADR id 非法 ⇒ 整批零写出；replace 失败 ⇒ 无半截文件 |
| AC5 漂移检测 | **pass** | 0.95 | 改/删/多/空 ⇒ `modified`/`missing`/`extra` + exit 1 且列路径；检查零写盘由 `bytes`+`mtime_ns`+`size` 三项断言证明；无标记 ⇒ exit 2；写后 exit 0 且幂等 |
| AC6 预测校验与内容保真 | **pass** | 0.95 | `ARTIFACTS_MISSING`/`ARTIFACTS_STALE`/`GRAPH_INVALID` 各有独立反例且写盘前触发；两独立进程（`PYTHONHASHSEED=0`/`12345`）产物逐字节一致；内容用结构断言（元素/接口 id 集合、ADR 字段值）核验 |
| AC7 错误契约/退出码 | **pass** | 0.95 | 10 个错误码 + usage 错误在**子进程**下验证真退出码与真 stderr（单行 JSON，键集恰为 `{code, affected}`）；退出码 0/1/2 三态一致；stderr 无 traceback |
| AC8 守卫与回归 | **pass** | 0.95 | 守卫 87 OK；回归 412/372/61/21/16 全绿；`SHA256SUMS` 7/7；受保护路径零 diff；仓库 `docs/generated/` 未被创建 |
| AC9 遗留清扫 | **pass** | 0.95 | 新增两文件内 TODO/FIXME/skip/调试断点 **0 命中**；mock 仅 `with` 作用域内注入 seam（自动还原）；范围外既存项只记录 |

## 验证实测数

```
守卫        compiler.tests.test_single_impl + test_predicate_source + test_landing_order
            → Ran 87 tests — OK
新增        workflow-transformer/design/tests/test_doc_projection.py
            → Ran 91 tests — OK（RenderTest+ForbiddenPathTest+PreflightValidationTest = 30；
                               ProjectKey/Category/AdrNumber/G2Scope/DeliverySet/Drift/WriteMode/Cli = 61）
回归        compiler/tests                      → Ran 412 tests — OK
            workflow-transformer/design/tests    → Ran 372 tests — OK（基线 281 + 新增 91）
            workflow-transformer/knowledge/tests → Ran 61 tests — OK
            workflow-transformer/plan/tests      → Ran 21 tests — OK
            workflow-transformer/exec/tests      → Ran 16 tests — OK
夹具        sha256sum -c compiler/fixtures/SHA256SUMS → 7/7 OK
零 diff     git diff --stat HEAD -- compiler/kernel compiler/domains compiler/fixtures
            workflow-transformer/design/schema workflow-transformer/knowledge/schema
            docs/adr docs/architecture                     → 0 行
端到端      doc_projection.py <sample graph> --output-root /tmp/opencode/dp-e2e --g2-passed ADR-001 --write
            → exit=0，写出 architecture.md + adr/ADR-design-001.md
```

## 失败项与路由建议

无。全部 AC pass ⇒ 无 `implementation_gap` / `proposal_drift` 分类，无回环，`route = archive-ready`。

## 遗留清扫结果

**本 change 范围内**（`workflow-transformer/design/doc_projection.py` + `workflow-transformer/design/tests/test_doc_projection.py`）：

| 检查项 | 结果 |
|---|---|
| TODO / FIXME / XXX / HACK | 0 命中 |
| 被 skip 的测试（`skipIf` / `skipUnless` / `@unittest.skip`） | 0 命中 |
| 临时日志 / `breakpoint()` / `pdb` | 0 命中 |
| 未替换的 mock | 0（2 处 `mock.patch.object` 均为 `with` 作用域内的注入 seam，退出即还原） |
| 未使用导入 | 0（AST 检查两个文件） |
| 注释掉的代码 / 临时代码 / fallback 分支 | 0（无 test-only 分支；`("none", None)` 等分支均为产品语义） |

**范围外既存登记项**（按「只记录不清理」处理，见 `design.md` §遗留）：

1. `check_artifacts.h` 与 `project.h` 是既有的重复哈希实现 —— 本 change 只使用 `project.h`，未新增第三份；重复项属范围外，**未清理**。
2. `docs/generated/` 是否入库未决（另立决定）—— 本 change 测试一律写临时根，仓库内不产生该目录。
3. 写模式无并发锁（两进程同时 `--write` 最后写者生效）—— improvement 已声明为已知限制。
4. `test_predicate_source` 的 G-k 是形态检测器、非完备重复检测器（既有登记 R8）—— 本 change 不依赖它断言「全仓唯一」。

## 观察项（不构成 AC 失败，交用户 / planner 裁决）

1. **生成文档的段间空行**：`## 元素` / `## 接口` / `## 场景` 之后存在连续两个空行（渲染时元素块前额外插入了一行空行）。属排版细节，不影响任何 AC 判据（最小段齐全、内容一致、逐字节确定性均成立）。verifier 角色不修改实现 ⇒ 记录在此，是否收敛由用户决定。
2. **`views` 的输出顺序**：`arch-doc` artifact 的 `views` 原文顺序为 `context, container, component, deployment`，生成文档按字典序输出（`component, container, context, deployment`）。`design.md` §5 的排序条款只列了 `elements`/`interfaces`/`scenarios`/`adrs` 按 id 排序，未含 `views`；当前实现按值排序以保确定性（AC6 的「逐字节一致」成立）。若需与 artifact 原序一致，需在 `design.md` §5 补一条排序口径。
3. **交付集与图内 ADR 集合的口径**：`design.md` §9 已记录 —— 编号取自 `adr` artifact 条目（其 `id` 逐字来自图内 `ADR.id`，真实路径下二者恒等）；D4 明列的一致性判据仅三项，不含「`adr.adrs[].id` 集合 == 图内 ADR id 集合」。已实测：给图追加 `ADR-002` 会触发 3 项 I2 失败（缺 DESIGN 展开 + `selected_as`/`rejected_in` 候选归属），故多 ADR 场景采用合成 artifacts 覆盖。

## 角色边界声明

本次验收由 **verifier** 角色执行：只运行测试与检查、只读实现代码，**未修改任何实现文件**。写入仅限两个落点：记账落点 `.rddf/state/verifier/**`（verdict cache / audit log / per-change loop state）与产品落点 `.rddf/reviews/design-doc-projection-verify.md`（本文件）。
