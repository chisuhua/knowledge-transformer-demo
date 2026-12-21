# design-s7-release-gate · 验收报告

> 执行者：verifier 角色（`rdd-verifier` skill · LLM Verification Protocol v2.0）
> 判据来源：`openspec/changes/design-s7-release-gate/proposal.md` 的 `## Acceptance` 段（AC-1 … AC-11，共 11 条）
> 实现分支：`openspec/design-s7-release-gate`，tip `337294fe04dadeb1786e3ded887b34c370df8075`
> Verdict cache：`.rddf/state/verifier/.ac-verdict-design-s7-release-gate.json`（`verification_state: passed`）
> 已用轮次：1 / 3

## 结论

| 判定 | 条数 | AC |
|---|---|---|
| **pass** | **11** | AC-1 … AC-11 |
| fail | 0 | — |
| partial | 0 | — |

**整体：通过**（11/11 pass）。

## 逐条结论（对应 verdict cache）

| AC | 主题 | 判定 | 关键证据 |
|---|---|---|---|
| AC-1 | S7 激活子集与真实结果打通 | pass | `test_s7_activation.py` 8 OK（S7 必传 report、report FAIL→激活 fail、无 not_wired、G1/G2 S7 行真评估）；`test_release_gate.py::test_s7_positive_full_graph_and_ledger_is_releasable`（releasable=true）；`test_gate_validate_stage.py` I2 段入报告、`--stage S7` 无 events rc=1；grep 无 S7 `not_wired` 输出 |
| AC-2 | S7 反例判别力 + I12 归属 | pass | `test_release_gate.py` 15 OK：i2 缺 selected_as/rejected_in/未归属 OPTION、i7 缺 relaxes、i8 relaxes 指向 EXT 支撑 REQ、i13 缺确认/basis 拒绝/EXT 不符、i14 披露/covers/expected_hash 不符逐条 fail ⇒ releasable=false；I12 `NO_ARCH_CHOICE` ⇒ skipped；无 skipped 白名单 |
| AC-3 | 空/缺台账不判绿 | pass | `test_missing_events_skips_and_blocks`（I13/I14 skipped(no_events_ledger)、releasable=false）；`test_s7_cli_without_events_exits_nonzero`（rc=1，skipped→FAIL=2） |
| AC-4 | 发布门端到端 + 唯一消费方 | pass | `test_release_readiness_single_consumer`（AST：仅 `release_gate.py` 调 `release_readiness`）；grep 确认唯一调用点 `release_gate.py:15`；`consumer="design-s7-release-gate"` 断言保留 |
| AC-5 | 信封 `g2_rev` 生产侧强制（D31） | pass | `test_envelope_guard.py` 12 OK（封闭并集 13 键、未知键、缺基础字段、relaxes 必填正整数=当前 G2 rev、bool/0/负/str/float 拒、无 G2 事件拒、无 relaxes 禁带）；`test_design_example_harness.py` 13 OK（parse_ops 剥离模型自报、`_enforce_envelope` 拒批 `EnvelopeAdmissionError` 不回喂 K3、有 G2 事件通过）；`harness._run_phase` 在 parse_ops 后 / apply_ops 前调用 |
| AC-6 | `check_e2e` 发布链接线 | pass | `test_check_e2e.py` 7 OK：缺 graph 2、缺 events 2、无 events 阻断 1 + BLOCK、正例全量台账 0 可发布、坏 events 2 无 traceback、SNAPSHOT_AMBIGUOUS 2、坏 graph JSON 2；`check_e2e.py` 调 `validate_stage("S7")`（含 I0–I11 全量） |
| AC-7 | 守卫兼容 + 既有测试变更清单 + section 稳定 | pass | `git diff --name-only 203b75b..337294f -- docs/ compiler/kernel compiler/domains schema fixtures` 为空；`validate.py` 新增行 `data_ownership` 计数 0；`test_single_impl`/`test_landing_order`/`test_predicate_source` 87 OK；`SECTION_CODES` 增 `S7→S7_RELEASE_GATE`；`design.md` 列出既有测试变更清单（`test_activation_subset_s7_rows_real` / consumer 断言保留 / `live_e2e_test` legacy） |
| AC-8 | 回归 | pass | design 281 / knowledge 61 / plan 21 / exec 16 / compiler 412 OK（无 skip）；`sha256sum -c compiler/fixtures/SHA256SUMS` 7/7 |
| AC-9 | 空真守卫与自检能红 | pass | 空图 ⇒ I12 skipped，非 all-pass，releasable=false；I7 失败图 releasable=false，且把 I7 行强制改 pass 的差分列表 releasable=true（变异自检证明闸门非空转）；无 gate_decision 事件 ⇒ I14 fail |
| AC-10 | 台账错误路径与 A15 告警 | pass | `EVENTS_CORRUPT`/events 文件不存在 ⇒ 结构化 Report（FAIL 段 `S7`，code 同）+ releasable=false；`check_e2e` 对 `EVENTS_FILE_MISSING`/`EVENTS_CORRUPT`/`SNAPSHOT_*`/`GRAPH_HASH_MISMATCH` 返回 2；`SNAPSHOT_AMBIGUOUS` 用例 2；A15 半截行告警 `WARN S7`（`test_s7_truncation_warning_surfaces_in_report`）。注：`SNAPSHOT_NOT_FOUND` 与 `SNAPSHOT_AMBIGUOUS` 共用同一 SnapshotError→fail/exit 2 路径；S7 链路的 `_resolve_valid_event` 与 `graph_for_snapshot` 用同一 `snapshot_hash` 谓词，故 `SNAPSHOT_NOT_FOUND` 在正常 S7 流程不可独立触发（其结构化失败路径已由 `SNAPSHOT_AMBIGUOUS` 与代码路径证明） |
| AC-11 | 遗留清扫 | pass | 改动 impl/test 文件 `TODO`/`FIXME`/`@unittest.skip`/`skipTest` grep 无命中；`git diff --name-only` 仅本 change 实施/测试/工件路径；legacy `live_e2e_test.py::parse_ops` 未改且已登记 |

## 回归实测（worktree `.rddf/wt/design-s7-release-gate`）

```
workflow-transformer/design/tests      281 OK
workflow-transformer/knowledge/tests    61 OK
workflow-transformer/plan/tests         21 OK
workflow-transformer/exec/tests         16 OK
compiler/tests                         412 OK
sha256sum -c compiler/fixtures/SHA256SUMS  7/7 OK
guard (single_impl/landing_order/predicate_source)  87 OK
```

## 备注（已知缺口，按改善提案/D31 登记，非本 change 缺陷）

- `patch_applied` 不追加 `g2_rev`（重放台账不保留该审计值）。
- `examples/design-e2e` 现状无 G1/G2 阶段 ⇒ D31 规则在真实通路退化为「无有效 G2 ⇒ 恒拒」，正例仅合成台账单测可达。
- `SNAPSHOT_NOT_FOUND` 在 S7 链路不可独立触发（见 AC-10 注）。

## 备注（实施期发现）

- 修复既有缺陷：`gate_predicates.evaluate_i12` 的 `skipped(NO_ARCH_CHOICE)` 原被结尾 pass 覆盖 ⇒ 已加早退；`compiler/tests/fixtures/prompt_retry/evidence.json` 因 `validate.py`/`failure_codes.py` 源哈希变化确定性重算。

## 产物落点

- 报告 = 本文件；记账 = `.rddf/state/verifier/`（verdict cache + `.ac-verification.jsonl`）。
