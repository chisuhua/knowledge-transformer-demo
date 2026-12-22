# design-created-at-normalization · 验收报告

> **判据来源**：`openspec/changes/design-created-at-normalization/proposal.md` 的 `## Acceptance` 段（AC1–AC9，9 条）；补充判据 = `ADR-design-004`（`Accepted`）决策 1–8 / Verification AC1–AC7 与 `ADR-design-011` AC8（2026-12-22 修订）。
> **实现锚点**：分支 `openspec/design-created-at-normalization` tip = `5dd20a00ff3984fc75487d414d3641370ac7e8f3`（`fa3df6d` kernel / `fec76b1` design / `5dd20a0` 交付包刷新）。
> **verdict cache**：`.rddf/state/verifier/.ac-verdict-design-created-at-normalization.json`（`ac_fingerprint = 72d09eaf…`）。
> **验证主体**：rdd-verifier v2.0 LLM Verification Protocol（agent 自身即 LLM）。
> **已用轮次**：1 / 3（`loop_count = 0`，`route = archive-ready`，无失败重试）。

## 结论

**9 / 9 AC 全部 pass**（`verification_state = passed`，`failed_acs = []`）。无失败项，无路由建议。

| AC | 判定 | 置信度 | 核心证据 |
|---|---|---|---|
| AC1 规范形式与归一 | **pass** | 0.95 | `project.py` `_normalize_clock`/`is_canonical_clock`；ad-hoc 向量（含 pre-1970/7–9 位小数/溢出/闰年/时区边界/bool/int）OK；test_projection 64 OK |
| AC2 非法/缺失/无回退 | **pass** | 0.95 | env unset/empty + 显式非法 vs env 合法 + 显式合法 vs env 非法 组合断言 OK；`ProjectionError` code `MISSING_CLOCK`/`INVALID_CLOCK` |
| AC3 哈希域与阴性对照 | **pass** | 0.95 | 两不同规范时钟 ⇒ `h`/`inputs[].hash` 全等、`created_at` 不同；同规范时钟两次投影逐字节一致；黄金向量 `sha256:d3b0af9fbb6653b8`、嵌套仍参与、输入不变异 |
| AC4 `inputs[].hash` 不随 created_at 变 | **pass** | 0.95 | CheckArtifactsFreshnessTest（非规范串 / 跨 artifact 不同 / ledger run_clock 不符 / 重复 / inputs 清空 / 空目录）；ad-hoc 单条 hash 篡改 ⇒ `inputs hash 不一致`、不存在 artifact_id ⇒ `inputs 边集合不一致` |
| AC5 重放与冲突 | **pass** | 0.95 | test_kernel_runner 17 OK；ClockRestoreTest 5 OK；ad-hoc restored=restored / 不同 run_id 不误判 / 同 run_id 重复 `INVALID_CLOCK` / 重放 `PROJECT_CLOCK=""` `INVALID_CLOCK` |
| AC6 落地迁移与检查 | **pass** | 0.95 | `h` 两副本黄金向量一致；3 commits 分离（`5dd20a0` = 50 files 全 artifacts，0 `spec.json`，无 handoff/graph/schema）；`docs/adr`/`docs/architecture`/schema/五图/五 handoff 零 diff；test_landing_order 49 OK（E 机判 + HEAD 重投影）；`SHA256SUMS` 7/7 |
| AC7 knowledge 与历史边界 | **pass** | 0.88 | `knowledge/project.py` 同规则（防御性 no-op）；`harness.resolve_clock` 委托单一实现、无 `DEFAULT_CLOCK`；HarnessTestBase setUp 注入 `PROJECT_CLOCK`（覆盖约 20 处 `run_case`）；无 env fail-closed 单测；knowledge 64 / harness 36 OK；README 旧口径行已改；`run_clock` 载体偏离保持另案 |
| AC8 守卫与回归 | **pass** | 0.95 | `test_single_impl` 16 / `test_predicate_source` 28 / `test_landing_order` 49 OK；全量 compiler 422 / design 388 / knowledge 64 / plan 21 / exec 16 OK；kernel 白名单仅 `ledger.py`+`runner.py`；两守卫测试已按 D9 改造 |
| AC9 遗留清扫 | **pass** | 0.90 | 新增行无 TODO/FIXME/调试断点/新增 skipTest；`check_artifacts` 两处 `print` 为失败路径既有风格输出 |

## 观察（不阻断）

- `docs/architecture/knowledge-e2e-projections.md` §3.1 仍记「`EVENT_NAMES` 不含 `run_clock`」——本轮内核已把 `run_clock` 加入 `EVENT_NAMES`（ADR-004 要求），该文档属 architect 同步面（change Out of Scope），其「knowledge 不写 `run_clock` / 读 `run.json`」的**载体偏离本身**仍成立并保持另案。
- `examples/knowledge-e2e/run_live.py` 未加独立 `--clock` 参数；它经 `harness.resolve_clock()` 读取 `PROJECT_CLOCK` 且无 env 时 fail-closed（符合「无静默回退」），测试显式注入 env。

## 遗留清扫复核

- 本次改动范围（`compiler/kernel/{ledger,runner}.py`、`workflow-transformer/design/{project,check_artifacts,prompt_retry}.py`、`workflow-transformer/knowledge/project.py`、`examples/knowledge-e2e/{harness.py,README.md}`、`examples/live_common.py`、相关测试、50 份 artifacts 刷新）：无 TODO / 半截实现 / 注释掉的代码 / 临时日志 / 被 skip 测试 / 未替换 mock。
- 范围外既存项只记录不清理（如上述 §3.1 文档 stale premise、既有 6 个未跟踪遗留）。
