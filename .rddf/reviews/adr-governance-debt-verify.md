# adr-governance-debt · AC 验收报告（verifier）

- **Change**：`adr-governance-debt`（`openspec/changes/adr-governance-debt/`）
- **实现分支 / commit**：`openspec/adr-governance-debt` @ **`5fdd905`**（含 `2a2da40` #11/#12、`0fb1d40` merge master、`5fdd905` #7 迁移）
- **判据来源**：`openspec/changes/adr-governance-debt/proposal.md` `## Acceptance`（AC-1…AC-11；ac_fingerprint `0a38e302511455f85f38cbdde1f58db02a4e77ebc9d95cd3ee6d00af0505c699`）；补充依据 architect 落点裁决 `.rddf/reviews/ADR-design-001-d-table-split-ruling.md`。
- **日期**：2026-12-26
- **已用轮次**：1（本轮为首次验收）

## 1. 逐条判定 + 证据

| AC | 描述（摘要） | 判定 | 证据（工具调用） |
|---|---|---|---|
| AC-1 | ADR-001/009 的 `Status` 对账并留审稿痕迹 | pass | `grep -n "^| Status"` → 两篇均 `Accepted`（`ADR-design-001:7` / `ADR-design-009:7`）；`.rddf/reviews/ADR-design-001-acceptance-review.md`、`ADR-design-009-acceptance-review.md` 存在；`git log --oneline -1 02714a0` → `docs(adr): accept ADR-design-001 and ADR-design-009 (Gate G2)` |
| AC-2 | stage-validation 对 ADR-009 的「权威定义」引用与 Status 不再矛盾 | pass | `grep -n "权威定义\|ADR-design-009"` → `design-e2e-stage-validation.md:71/109` 仍以 ADR-009 决策二为权威定义；ADR-009 `Status=Accepted`（上条） |
| AC-3 | ADR-001 独立决策迁机制文档；剩余行只记偏离；单行 ≤500 守卫；D 编号不重排；不用谓词定义式；D 锚点同批且全绿 | pass | 见下 §2 专项：D 行 32 条、编号连续 1–32；10 行受管已缩为指针行（max len 491、均含细节指针、剥离代码后 6 个 `|`）；`>500` 行 0；`docs/adr` 仅 ADR-001 改动（19 篇无新增 ADR）；`pytest compiler/tests/test_predicate_source.py` 32 passed（含 `test_d_table_rows_within_width_limit`、`test_d_row_width_guard_has_teeth`、G-a…G-l 全绿） |
| AC-4 | ADR-003 / ADR-008 各有独立「后果 / 代价」章 | pass | `grep -n "^## 后果 / 代价"` → `ADR-design-003-projector.md:129`、`ADR-design-008-gate-disclosure.md:171` |
| AC-5 | ADR-003 AC 前置依赖表对账当前实现（至少 AC1/AC2 不再写未实现） | pass | `grep -n "未实现" ADR-design-003` → 0 命中；`:178` 表行 `AC1 / AC2 / AC5 / AC6 / AC8 / AC9 → 已落地，可验`；`:173` 对账说明 |
| AC-6 | ADR-008 §已知限制真实台账陈述已修正 | pass | `grep -n "events.jsonl" ADR-design-008` → `:228`「全库**不存在含 `gate_decision` 事件的真实 `events.jsonl` 台账**……三份已入库 `events.jsonl` 的 `gate_decision` 事件数为 0」 |
| AC-7 | predicates §11 已登记 G-k 且 §11 集合 == 代码实现集合（守卫断言） | pass | `grep -n "G-k" docs/architecture/design-e2e-predicates.md` → `:359` 表行含「机器实现见 `compiler/tests/test_predicate_source.py` 的 `P7_SET_CALLS` / `P7_SINGLE_IMPL` …」；`pytest ... -k "section_11 or ..."` → 6 passed（含 `test_section_11_guard_ids_equal_implemented_ids`、`test_selfcheck_guard_id_diff_is_detected`） |
| AC-8 | `test_adr_metadata.py` 新增 `Status` ↔ 下游权威引用一致性判据 + 反例自检 + 扫描集非空 | pass | `grep` → `test_draft_status_not_cited_as_authority`（`:238`，含 `assertGreater(len(cited), 0)`）、`test_status_authority_guard_has_teeth`（`:257`，Draft 正例 + Accepted/无短语/超窗 3 负例）；`pytest ... -k "draft_status or status_authority"` → 5 passed（含 `test_adr_metadata` 其余） |
| AC-9 | `test_adr_metadata.py` 必备章断言扩至 `## 后果 / 代价` + 反例自检 | pass | `_missing_required_sections` `:61`（`:76` 追加 `后果 / 代价`）；`test_required_sections_present` `:218`；`test_required_sections_guard_has_teeth` `:228`；`pytest ... -k "required_sections"` → 5 passed |
| AC-10 | 既有守卫与回归全绿（compiler / design-knowledge-plan-exec / poc / 两处 checksum） | pass | 见下 §3 实测（注：唯一失败为既有环境依赖 `live_e2e_test` 缺 `E2E_LLM_*`，非本批引入；其余全绿，详见 §3 注记） |
| AC-11 | 每条 AC 在 `.rddf/reviews/` 有工具证据 + 报告内绑定 AC ↔ 报告 ↔ commit 三元组 | pass | 本报告（`.rddf/reviews/adr-governance-debt-verify.md`）§1 + §4 三元组表；`ls .rddf/reviews` 命中本报告与 `.rddf/reviews/adr-governance-debt-d-table-migration.md`；实现文件 `git diff --name-only d19313c..HEAD` 仅期望路径（见 §2） |

## 2. AC-3 专项核验

- `git diff --name-only d19313c..HEAD -- docs/adr` → 仅 `docs/adr/ADR-design-001-e2e-flow.md`；`ls docs/adr/*.md | wc -l` → **19**（无新建 ADR）。
- D 表解析（`^\\|\\s*(?:\\*\\*)?D(\\d+)(?:\\*\\*)?\\s*\\|`）：32 行，编号连续 `1..32`；受管 10 行（D18/21/23/24/25/26/29/30/31/32）均为指针行且含「细节见」；最大指针行 491 字符；无 >500 行；剥离行内代码后每行恰 6 个 `|`。
- `pytest compiler/tests/test_predicate_source.py -q` → **32 passed**（含 G-a…G-l 禁写集、`test_d_table_non_empty`、`test_referenced_d_numbers_are_registered`、`test_doc_tables_column_consistent`、`test_section_11_guard_ids_equal_implemented_ids`、新增 `test_d_table_rows_within_width_limit` / `test_d_row_width_guard_has_teeth`）。
- 迁移形态：`git diff` 确认 `design-e2e-patch-protocol.md` 无 `##` 节增删（`## 1.`–`## 7.` 原样）；`D_TABLE` 仍指 `ADR-design-001-e2e-flow.md`；迁移明细见 `.rddf/reviews/adr-governance-debt-d-table-migration.md`（逐 D 条款对照表）。
- 遗留清扫（本 change 范围）：`grep -nE "TODO|FIXME|@unittest.skip|skipTest|print\("` 对 `test_predicate_source.py` 0 命中；三份机制/ADR 文档 `TODO|FIXME` 0 命中；`git diff --name-only d19313c..HEAD` 仅 10 个预期路径（source docs 3 + tests 2 + change docs 3 + plan 1 + review 1）。

## 3. 回归实测（verifier 独立重跑）

- `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests -q` → **471 passed, 2 subtests passed, 1 failed**
  - 唯一失败 = `live_e2e_test.py::LiveLlmApiE2ETest::test_real_llm_run_end_to_end`：`AssertionError: 真 E2E 需要真实 provider 配置（缺失环境变量：E2E_LLM_ENDPOINT, E2E_LLM_API_KEY, E2E_LLM_PROVIDER, E2E_LLM_MODEL）；provider 不可用 ⇒ fail，不得 skip` —— 已知环境依赖、设计为 fail-not-skip，非本批改动引入（builder 同口径记录）。
- `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest workflow-transformer/design/tests workflow-transformer/knowledge/tests workflow-transformer/plan/tests workflow-transformer/exec/tests -q` → **537 passed, 50 subtests passed**
- `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest poc/unified-layer-stack/tests -q` → **119 passed, 61 subtests passed**
- `sha256sum -c compiler/fixtures/SHA256SUMS` → **7/7 OK**
- `cd docs/research && sha256sum -c specs/SHA256SUMS.txt` → **12/12 OK**
- 定向：`pytest compiler/tests/test_predicate_source.py compiler/tests/test_adr_metadata.py compiler/tests/test_research_snapshot_integrity.py -q` → **44 passed**

## 4. AC ↔ 报告 ↔ commit 三元组

| AC | 报告 | commit |
|---|---|---|
| AC-1 | `.rddf/reviews/ADR-design-001-acceptance-review.md`、`ADR-design-009-acceptance-review.md` + 本报告 | `02714a0` |
| AC-2 | `.rddf/reviews/ADR-design-009-acceptance-review.md` + 本报告 | `02714a0` |
| AC-3 | 本报告 + `.rddf/reviews/adr-governance-debt-d-table-migration.md` + `.rddf/reviews/ADR-design-001-d-table-split-ruling.md` | `5fdd905`（含 `d2d83ef` 裁决） |
| AC-4 | 本报告 | `e287eba` |
| AC-5 | 本报告 | `e287eba` |
| AC-6 | 本报告 | `e287eba` |
| AC-7 | 本报告 | `e287eba` / `c39d206` |
| AC-8 | 本报告 | `2a2da40`（分支合并入 `5fdd905` 历史） |
| AC-9 | 本报告 | `2a2da40` |
| AC-10 | 本报告 + `.rddf/reviews/adr-governance-debt-d-table-migration.md` | `5fdd905` |
| AC-11 | 本报告 | `5fdd905` |

## 5. 失败项 / 路由建议

- **无 AC 失败**（0 fail / 0 partial）。AC-10 注记的 `live_e2e_test` 为既有环境依赖红（无 `E2E_LLM_*` 凭据），不计为本 change 回归。
- **遗留清扫**：无新增 TODO / 半截实现 / 临时调试日志 / 注释代码 / 被 skip 测试 / 未替换 mock；改动范围严格限于本 change。
- **建议**：verdict = passed，可进入归档（archive）流程；`doc-layer-semantics` 仍待独立验收（当前未在本次判定内）。
