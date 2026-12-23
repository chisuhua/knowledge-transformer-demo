# ADR-design-008 条件 6(b) 正式口径 + raw_dir 接线 · 实现验收报告（builder）

> 关联决策：`docs/adr/ADR-design-008-gate-disclosure.md`（Accepted 2026-12-23）；`docs/adr/ADR-design-009-g2-gate.md` 条件 6(b)
> 范围：`evaluate_g2` 条件 6(b) 由 ADR-008 Draft 降级口径（只验 `info_snapshot_hash == snapshot_hash`）放宽为**正式口径**；`graph_for_snapshot` 的 `raw_dir` 由 I14 / G2 / `validate_stage` 传入。
> 执行人：builder（主会话）

## 一、判据来源

- ADR-009 条件 6(b)（经 ADR-008 §1/§3 定义）：冲突项出现在 `CHOICE.info_snapshot_hash` 指向的 `gate_decision` 的 `disclosed[]` 中，且该四元组与图侧 `E_disclose`（快照图口径）的期望集相等。
- ADR-008 转正报告遗留清单：「条件 6(b) 正式口径放宽；`raw_dir` 路径接通」。

## 二、实现改动

| 文件 | 改动 |
|---|---|
| `workflow-transformer/design/gate_predicates.py` | **条件 6(b) 正式口径**：`evaluate_g2` 在 `info_snapshot_hash == ev.snapshot_hash` 之后，重建该事件快照图（`graph_for_snapshot(..., raw_dir=raw_dir)`）并比较 `disclosed[]` 的四元组集合 == `E_disclose(g_snap)`（按该 CHOICE）；不等/重建失败 ⇒ `G2_COND6_B` |
| 同上 | `raw_dir` 透传：`evaluate_i14(g, events, raw_dir=None)`、`evaluate_g2(g, events, raw_dir=None)`、`activation_subset(..., raw_dir=None)` 的 `graph_for_snapshot` 调用均传 `raw_dir` |
| `workflow-transformer/design/release_gate.py` | `release_gate(..., raw_dir=None)` 透传给 `activation_subset` |
| `workflow-transformer/design/validate.py` | `validate_stage(..., raw_dir=None)`：`events` 为路径时自动推导 `raw_dir = dirname(abspath(events))`；向 I14/G2/`activation_subset`/`release_gate` 透传 |
| `workflow-transformer/design/tests/test_gate_predicates.py` | 新增 `Condition6BFormalTest`（2：快照匹配通过 / disclosed 缺失与多余行 ⇒ `G2_COND6_B`）；`RawDirWiringTest`（2：`evaluate_i14` 带/不带 `raw_dir` 的 raw_ref 复现、`validate_stage` 从 events 路径推导 raw_dir 无 `SNAPSHOT_RAW_MISSING`） |
| `compiler/tests/fixtures/prompt_retry/evidence.json` | 因 `validate.py` 在 `EVIDENCE_SOURCES` 内，按机制重生成（`RDDF_WRITE_EVIDENCE=1`） |

## 三、逐条判定 + 证据

| 判据 | 判定 | 证据 |
|---|---|---|
| 条件 6(b) 正式口径：`disclosed[]` == 快照图 `E_disclose` | pass | `test_condition6_b_formal_matches_snapshot`（无 `G2_COND6_B`）；`test_condition6_b_formal_disclosed_mismatch_fails`（缺行 / 多行均 `G2_COND6_B`） |
| 条件 6(b) 不再只靠 hash 等式（旧降级口径） | pass | 上述反例（hash 相同但 disclosed 不等 ⇒ 红） |
| `raw_dir` 传入 I14（raw_ref 可达） | pass | `RawDirWiringTest.test_i14_reads_raw_ref_when_raw_dir_given`（带 raw_dir 无 fail；不带则有 fail） |
| `raw_dir` 传入 G2 / `validate_stage`（events 路径自动推导） | pass | `test_validate_stage_derives_raw_dir_from_events_path`（无 `SNAPSHOT_RAW_MISSING`） |
| 既有行为不回归 | pass | design tests 407 passed；compiler 受影响子集（domain_gate_registry / prompt_retry_e2e / prompt_retry_gate / prompt_rollout_gate）74 passed |

## 四、回归实测

- `workflow-transformer/design/tests`：**407 passed, 30 subtests passed**（改前 403）
- `compiler/tests` 受影响子集（evidence 相关 + 域门禁）：**74 passed**；早前全量曾因 evidence 陈旧出现 9 个失败，已按 `RDDF_WRITE_EVIDENCE=1` 重生成后恢复
- 两处已知非本批红不变：`live_e2e_test` 缺 `E2E_LLM_*` 环境变量；`test_landing_order` 历史提交 `f5ede24`

## 五、遗留（ADR-008 转正清单仍项）

- AC10 JSON→Markdown 披露渲染器（未实现）
- AC11 `verdict` 在 I14 内的消费（目前仅间接；`verdict()` 已直测）
- AC12 合成反例矩阵
- AC3/AC4/AC6 夹具（五份主夹具无已选软 / EXT-REQ 削弱正例）
- §1 B2-重指 / `snapshot_reanchored` 生产接线

## 六、遗留清扫（本次范围）

- 无 TODO / 临时日志 / 被 skip 的测试 / 未替换 mock / 注释掉的代码。
- 未改 schema / 五份主夹具 / `compiler/kernel/**`。
