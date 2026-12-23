# ADR-design-008 I14 / AC5 缺口补落 · 实现验收报告（builder）

> 关联决策：`docs/adr/ADR-design-008-gate-disclosure.md`（2026-12-23 已 `Accepted`；转正报告 `.rddf/reviews/ADR-design-008-acceptance-review.md` 的未落实现清单）
> 范围：§3 I14② 「`chosen` 唯一命中」、§3 I14 的 `unselectable[]` 投影核验、§4/AC5 价值层题披露文本逐字保真；另补 `verdict()` 三级 first-match 直测（AC11）。
> 执行人：builder（主会话）

## 一、判据来源

`docs/adr/ADR-design-008-gate-disclosure.md` §3 I14、§4 / AC5、§4.1 / AC13（仍未落）、AC11、AC12（BL-13/BL-17 已闭合的决定级条款）。

## 二、实现改动

| 文件 | 改动 |
|---|---|
| `workflow-transformer/design/gate_predicates.py` `evaluate_i14` | ① 每个非 pending CHOICE：`chosen` 必须在 `c.options[].option_id` 中**恰好命中一次** ⇒ 否则 FAIL `I14_CHOSEN_NOT_UNIQUE`（BL-17 / AC12 ②；悬空 / 多义）；② `unselectable[]` 与 `π_o(E_unselect(快照图))` 双向相等 ⇒ 否则 FAIL `I14_UNSELECTABLE_MISMATCH`；③ **价值层题**（非 `project.find_arch_choice` 命中）披露文本逐字 == 快照图 `option_id == chosen` 的 option 的同名 `label` / `difference` / `consequence` ⇒ 否则 FAIL `I14_TEXT_MISMATCH`（AC5；架构题仍归 ADR-010 §2 派生校验，不归 I14） |
| `workflow-transformer/design/tests/test_gate_predicates.py` | `_snapshot_fixture` 的 `disclosed` 行补 `label/difference/consequence`；I14Test 增 5 条反例（悬空 chosen / 双命中 chosen / 缺 `info_snapshot_hash` ⇒ `I14_NO_EVENT` / `unselectable` 不等 / 文本不等）；PredicatePrimitivesTest 增 `test_p3_verdict_first_match`（soft / hard / soft∧EXT ⇒ blocked_disclose） |
| `workflow-transformer/design/tests/_s7_fixtures.py` | `full_s7_ledger` 的 disclosed 行从 `g_snap` chosen option 补齐 `label/difference/consequence`（与 AC5 新判据一致） |

## 三、逐条判定 + 证据

| 判据 | 判定 | 证据 |
|---|---|---|
| I14② `chosen` 零命中 ⇒ FAIL | pass | `test_i14_chosen_dangling_fails`（`I14_CHOSEN_NOT_UNIQUE`） |
| I14② `chosen` 双命中 ⇒ FAIL | pass | `test_i14_chosen_duplicate_fails` |
| I14① 缺 `info_snapshot_hash` ⇒ FAIL（非 skipped） | pass | `test_i14_missing_info_snapshot_hash_fails`（`I14_NO_EVENT`） |
| `unselectable[]` 投影核验 | pass | `test_i14_unselectable_mismatch_fails`（`I14_UNSELECTABLE_MISMATCH`） |
| AC5 价值层题文本逐字保真 | pass | `test_i14_text_mismatch_fails`（`I14_TEXT_MISMATCH`）；既有 `test_i14_pass` 仍绿（fixture 文本对齐） |
| AC11 `verdict` 三级 first-match（软∧EXT ⇒ `blocked_disclose`） | pass | `test_p3_verdict_first_match`（EXT 优先） |
| 既有 I14 行为不回归 | pass | design tests 394 passed（含 `test_release_gate` / `test_s7_activation` / `test_gate_e2e`） |

## 四、回归实测

- `workflow-transformer/design/tests`：**394 passed, 30 subtests passed**（改前 388）
- `compiler/tests`：**435 passed, 2 subtests passed, 2 failed**（均为已知非本批：`live_e2e_test` 缺 `E2E_LLM_*` 环境变量；`test_landing_order` 历史提交 `f5ede24` 混入 `.rddf/improvement-suggestions.md`）
- 证据新鲜度无需重生成（本批未改 `EVIDENCE_SOURCES` 内文件）。

## 五、遗留（ADR-008 转正报告清单中仍项）

仍**未落**：`gate_decision` 字段完整性强校验（含 `render_hash` 必填）；AC10 的 JSON→Markdown 披露渲染器；AC11 `verdict` 在 I14 内的消费（仅字段核对，若需）；AC12 合成反例矩阵（本批只补了 4 条定向反例）；AC13 值层题 C 类字段判据（I12⑦⑧ 扩至全部 CHOICE）与持久断言；AC3/AC4/AC6 夹具；§1 B2-重指 / `snapshot_reanchored` 生产接线；`raw_dir` 路径接通；条件 6(b) 正式口径放宽。

## 六、遗留清扫（本次范围）

- 无 TODO / 临时日志 / 被 skip 的测试 / 未替换 mock / 注释掉的代码。
- 改动只在设计域判定器 + 测试夹具；未触碰 schema / 主夹具 / `compiler/kernel/**`。
