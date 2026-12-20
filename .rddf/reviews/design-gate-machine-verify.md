# design-gate-machine · 验收报告

> 执行者：verifier 角色（`rdd-verifier` skill · LLM Verification Protocol v2.0）
> 判据来源：`openspec/changes/design-gate-machine/proposal.md` 的 `## Acceptance` 段（AC-1 … AC-18，共 18 条）
> 实现分支：`openspec/design-gate-machine`，tip `85469bac03214ba3235b0eb295b0499fb3a0ab26`
> Verdict cache：`.rddf/state/verifier/.ac-verdict-design-gate-machine.json`（`verification_state: passed`）
> 已用轮次：1 / 3

## 结论

| 判定 | 条数 | AC |
|---|---|---|
| **pass** | **18** | AC-1 … AC-18 |
| fail | 0 | — |
| partial | 0 | — |

**整体：通过**（18/18 pass；`--validate-cache-for-archive` ⇒ `{"complete": true, "schema_version": 2}`）。

## 逐条结论（对应 verdict cache）

| AC | 主题 | 判定 | 关键证据 |
|---|---|---|---|
| AC-1 | A3 G2 正例与反例（P9 边界） | pass | `test_gate_predicates.py`（64 tests OK） |
| AC-2 | A4 条件 6 四联反例 | pass | `AcceptanceCoverageTest` condition6 组 |
| AC-3 | A11 G1 八条逐条反例 | pass | `G1Test` + `AcceptanceCoverageTest` |
| AC-4 | A12 空真守卫 | pass | `G1Test.test_g1_empty_truth_blocks` 等 |
| AC-5 | A14 终态 BLOCKED | pass | `compiler/tests/test_gate_machine.py`（9 tests OK） |
| AC-6 | A19 P10 `Invalidated(c)` | pass | `PredicatePrimitivesTest.test_p10_*` + `test_gate_e2e` |
| AC-7 | A20 stale 生命周期 | pass | `test_stale.py` + `test_gate_e2e` |
| AC-8 | AC6 激活子集字段 | pass | `activation_subset`（I12/I14 真实结果 + S7 `not_wired`） |
| AC-9 | AC7 `relaxes` 白名单 | pass | `test_ac7_basis_table` |
| AC-10 | AC8 条件 4/6 优先级 | pass | `test_g2_condition4_priority_even_with_confirmation` |
| AC-11 | AC9 历史快照重建 | pass | `test_gate_snapshot.py`（7 tests OK） |
| AC-12 | AC10 I13 判定器 + ADR-010 AC4 | pass | `I13Test`（六反例 + 软 REQ 正例） |
| AC-13 | AC11 `skipped` 三态与发布就绪纯函数 | pass | `SkippedAndReadinessTest` |
| AC-14 | AC12 守卫兼容 | pass | `test_single_impl` / `test_landing_order` / `test_predicate_source`（409 tests OK） |
| AC-15 | AC13 接口契约 | pass | `test_gate_validate_stage.py`；`validate_stage(stage, path, events=None, g2_rev=None)`（AC 文本写 `graph`，位置参数等价） |
| AC-16 | AC14 计数器 / 幂等 | pass | `test_gate_machine.py`（cycle_reset 台账重放 / 同 rev 拒绝 / BLOCKED 幂等） |
| AC-17 | A22 基线可追溯 | pass | `design.md` 表与三份 ADR `sha256sum` 逐字一致 |
| AC-18 | 回归 | pass | compiler 409 / design 234 / knowledge 61 / plan 21 / exec 16 OK；`sha256sum -c` 7/7；夹具与 schema 零 diff；`compiler/domains/**` 无 `.py` |

## 回归实测（worktree `.rddf/wt/design-gate-machine`）

```
compiler/tests            409 OK
workflow-transformer/design/tests   234 OK
workflow-transformer/knowledge/tests 61 OK
workflow-transformer/plan/tests      21 OK
workflow-transformer/exec/tests      16 OK
sha256sum -c compiler/fixtures/SHA256SUMS  7/7 OK
```

## 备注

- 实现与 proposal 无 drift/gap，无 fail 项，无需回 builder。
- 产物落点：报告 = 本文件；记账 = `.rddf/state/verifier/`（verdict cache + `.ac-verification.jsonl`）。
