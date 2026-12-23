# ADR-design-008 AC10 披露渲染器 + AC11 verdict 消费 · 实现验收报告（builder）

> 关联决策：`docs/adr/ADR-design-008-gate-disclosure.md`（Accepted 2026-12-23；§8 渲染与校验分离、AC10、AC11）
> 范围：① AC10 JSON→Markdown 词汇中立渲染器 + `diagnostics/renders/` 渲染缓存；② AC11 I14 消费 `disclosed[].verdict`。
> 执行人：builder（主会话）

## 一、判据来源

- ADR-008 §8：渲染器为**词汇中立**的 JSON→Markdown 通用渲染（只读键序，不识别域语义），落 `compiler/kernel/`；域相关布局以 `.json` 置于 `compiler/domains/design/`；渲染缓存落 `compiler/runs/<run_id>/diagnostics/renders/`；校验器读台账 + 图，**从不读 Markdown**；缓存被手改不影响判定，`render_hash` 不符仅令缓存作废。
- ADR-008 AC10：渲染器词汇中立（源码无 `CHOICE`/`REQ`/`OPTION` 字面量）；手改 Markdown 不影响判定。
- ADR-008 AC11：`verdict` 三级 first-match 唯一确定；「软 ∧ EXT 支撑」⇒ `blocked_disclose`，且 AC3 的断言不适用于该行。
- 转正报告遗留清单：AC10 渲染器未实现；AC11 `verdict` 在 I14 内未消费。

## 二、实现改动

| 文件 | 改动 |
|---|---|
| `compiler/kernel/render.py`（新建） | 词汇中立渲染器：`render_markdown(data, layout)`（只读键序 + layout 的 order/labels/table_fields/skip_fields）、`render_event(event, layout, gate, rev)` → `(markdown, render_ref, render_hash)`、`content_hash(text)`（`sha256:` + 16 hex，同仓 canonical hash 口径）、`write_cache(run_dir, rel_ref, markdown)`（路径越界拒写）、`cache_valid(run_dir, event)`（缺文件 / 手改 / hash 不符 ⇒ False，只作废缓存）。无任何域词汇字面量 |
| `compiler/domains/design/render_layout.json`（新建） | 域相关**声明式**布局数据：标题、字段序、中文字段标签、`disclosed` / `confirmed_conflicts` 表列（`skip_fields` 排除 `kernel_writes` 等） |
| `workflow-transformer/design/gate_predicates.py` | `evaluate_i14`：对每条 `disclosed[]` 行，按 `verdict(g_snap, cid, chosen_option_id, req)` 重算并比对 `row.verdict`，不符 / 缺失 ⇒ `I14_VERDICT_MISMATCH`（AC11） |
| `workflow-transformer/design/tests/test_gate_predicates.py` | 夹具 disclosed 行补 `verdict` / `req_strength` / `ext_supported`；新增 `AC11VerdictConsumptionTest`（6：soft / hard / soft∧EXT=blocked_disclose / soft∧EXT 写成 soft 失败 / 缺 verdict 失败 / verdict 值错失败） |
| `workflow-transformer/design/tests/_s7_fixtures.py` | `full_s7_ledger` 的 disclosed 行由图重算 `req_strength` / `ext_supported` / `verdict`（与 AC11 新判据一致） |
| `workflow-transformer/design/tests/test_disclosure_render.py`（新建） | AC10 设计侧：带 `render_ref`/`render_hash` 的 I14 通过；手改缓存 Markdown 后 I14 判定不变（缓存仅作废）；缓存文件缺失判定不变；`render_hash` 不符只作废缓存、I14 仍通过（校验器不读 Markdown） |
| `compiler/tests/test_render.py`（新建） | AC10 内核侧：渲染器源码无 `CHOICE`/`REQ`/`OPTION` 字面量（带反例自检）；layout 数据存在且目录无 `.py`；表格渲染含披露文本 / verdict / labels；渲染确定性；`render_event` 的 ref/hash；缓存写入 / 有效 / 手改作废 / 缺失 / 路径越界拒写 |

## 三、逐条判定 + 证据

| 判据 | 判定 | 证据 |
|---|---|---|
| AC10 渲染器词汇中立（源码无 `CHOICE`/`REQ`/`OPTION`） | pass | `RendererNeutralityTest.test_renderer_source_has_no_domain_vocabulary`（AST 扫描 `compiler/kernel/render.py`）+ `test_vocabulary_checker_selfcheck`（反例自检）；`test_single_impl::test_vi_kernel_has_no_design_vocabulary` 仍绿 |
| AC10 域相关部分为 `.json` 布局数据（011 AC2(iii)） | pass | `compiler/domains/design/render_layout.json`；`test_layout_data_exists_and_is_declarative`；`test_single_impl::test_iii_no_py_under_domains` 仍绿 |
| AC10 渲染缓存落 `diagnostics/renders/` | pass | `render.render_ref_for("G2", 1) == "diagnostics/renders/G2.rev1.md"`；`test_write_cache_and_validity` |
| AC10 手改 Markdown 不影响判定 | pass | `test_hand_edited_markdown_does_not_change_verdict`（篡改后 `cache_valid=False`，`evaluate_i14` 仍 ok）；`test_missing_cache_file_does_not_change_verdict` |
| AC10 `render_hash` 不符仅令缓存作废 | pass | `test_render_hash_mismatch_only_invalidates_cache`（缓存 False、I14 ok）；`test_hand_edited_cache_only_invalidates_cache` |
| AC11 I14 消费 `disclosed[].verdict` | pass | `evaluate_i14` 的 `I14_VERDICT_MISMATCH`；`AC11VerdictConsumptionTest` 6 条（正例 soft/hard、软∧EXT=blocked_disclose 正例 + 写错为 soft 的反例、缺失、值错） |
| 既有行为不回归 | pass | design tests 417 passed / 30 subtests（改前 407）；compiler 全量见下 |

## 四、回归实测

- `workflow-transformer/design/tests`：**417 passed, 30 subtests passed**（改前 407）
- `compiler/tests`：**446 passed, 2 subtests passed, 2 failed**（改前 435 passed；2 项均为已知非本批：`live_e2e_test` 缺 `E2E_LLM_*` 环境变量；`test_landing_order` 历史提交 `f5ede24`）
- 证据新鲜度：本批未改 `EVIDENCE_SOURCES` 内文件（无需重生成 `prompt_retry/evidence.json`）

## 五、遗留（ADR-008 转正清单仍项）

- AC12 合成反例矩阵（值层题 / 架构题各覆盖缺失语义矩阵）
- AC3/AC4/AC6 夹具（五份主夹具缺已选软 / EXT-REQ 削弱正例）
- §1 B2-重指 / `snapshot_reanchored` 生产接线

## 六、遗留清扫（本次范围）

- 无 TODO / 临时日志 / 被 skip 的测试 / 未替换 mock / 注释掉的代码。
- 未改 schema / 五份主夹具 / 既有 kernel 文件（新增 `render.py` 为独立模块）。
