# ADR-design-005 · `handoff` 与 J1–J7 是否并入 S7

## 元数据

| 项 | 值 |
|---|---|
| Status | **`Accepted`**（2026-12-22 转 Accepted：本 ADR 为「不并入 S7」的否定性决定、**无独立实施 change**（登记形态见「关联 change」）；起草审稿已闭合；**Verification AC1–AC5 尚未实施/未勾选（Accepted = 决策生效）**；转正批次 oracle → critic 双审见 `.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`。原起草审稿：2026-12-21 起草；oracle 首轮 REJECT → 复审 APPROVE；critic 第 1 轮 APPROVE，无 BLOCKER；审稿报告 `.rddf/reviews/ADR-design-005-handoff-s7-gate.md`） |
| Date | 2026-12-21 |
| Author | architect session（本仓库） |
| Parent | `ADR-design-001`（S7 终态审计 / `[check_e2e] → 发布`）、`ADR-design-011`（`handoff.json` 落 `compiler/runs/<run_id>/`） |
| 关联 change | **无独立实施 change**（决定 = 不并入 S7、维持现状）；文档/台账同步已随本 ADR 完成（`bae0771` / `ecb5a95`）；验证落点 = 归档 change `design-s7-release-gate`（S7 发布门 / `check_e2e`）、`design-e2e-vertical-slice`（`harness` 独立 `check_handoff`）与既有回归 `test_regression.py::Contract`（J1–J7 部分子句） |
| AC 映射 | 本文 Verification AC1–AC5 无独立 change AC 映射（无实施 change）；验证落点见「关联 change」与转正审稿报告（**AC1–AC5 未全验/未勾选**，证据覆盖与缺口逐条见转正报告） |
| 审稿报告 | 起草：`.rddf/reviews/ADR-design-005-handoff-s7-gate.md`；转正：`.rddf/reviews/ADR-design-004-005-007-acceptance-review.md` |
| 机制真源 | `docs/architecture/design-e2e-stage-validation.md` §2；`docs/architecture/design-e2e-projections.md` §1/§6 |

## 背景与问题

`docs/architecture/design-e2e-stage-validation.md` §2 的 S7 行把 S7 定为「只读图，I0–I11 全量」，并在脚注留了一个未决开关：**S7 是否强制跑 `check_handoff` 的 J1–J7，以 ADR-design-005 的裁决为准**。

现状事实：

- `handoff.json` 是**投影产物**（`handoff.py` 从图导出，落 `compiler/runs/<run_id>/handoff.json`，gitignore），不是图内事实；
- `check_handoff.py` 的 J1–J7 校验该产物：J1 元素集合、J2 需求可验收覆盖、J3 接口闭合、J4 `design_hash` / **至少一条 ADR `accepted`** / 里程碑一致、J5 负向声明、J6 反馈字段、J7 无排期泄漏；
- `validate_stage("S7")` 的输入是 graph（+ `events`），**没有** handoff 参数；`design-s7-release-gate` 已落地的 S7 发布门也不读 `handoff.json`；
- 示例链路在收敛后才跑 `handoff.py → check_handoff.py`（`examples/design-e2e/README.md`「链路」），即 handoff 并不是 S7 之前就存在的对象。

## 决策

**S7 不并入 J1–J7**：S7 只跑不变量子集（I0–I11 全量 + P5.2 激活的 I12/I13/I14）；**J1–J7 保持 `check_handoff.py` 的独立检查**，属于下游 handoff 契约（plan 域消费），不进入 S7 报告、不进入 `release_gate` 的 `blockers`。

1. `validate_stage("S7")` / `release_gate` **不读** `handoff.json`：缺 `handoff.json` 不得使 S7 失败或阻断发布（即使同目录存在 `handoff.json` 也不读）。
2. `check_handoff.py <graph.json> [handoff.json]` 独立运行，J1–J7 语义不变；调用方需要验 handoff 契约时显式调用（凡生成或消费 handoff，仍须显式执行 `check_handoff.py`）。
3. 「不纳入 J1–J7」**仅指 `workflow-transformer/design/check_e2e.py`**（它保持 graph + events → S7 发布门，不调 `check_handoff`）；**不得**据此删除 `examples/design-e2e/harness.py` 已有的独立 `handoff.py → check_handoff.py` 校验 —— 其失败可阻止该示例交付成功，但不转写为 S7 `release_gate.blockers`。若未来要把 J1–J7 纳入 `check_e2e` 或 S7，须另立决定。
4. 文档同步（architect 执行）：`docs/architecture/design-e2e-stage-validation.md` 的 **S7 行与脚注**（写「I0–I11 全量 + P5.2 激活的 I12/I13/I14；不并入 J1–J7」）；`docs/architecture/design-e2e-projections.md` §1 handoff 行（非 S7 必过、由消费方独立校验）与 §6 `DRIVER.measurement` 行（必须到达 handoff 供 plan 消费，与是否进入 S7 无关）；`ADR-design-001` 的「005 未决前条件验收」表述改为已决。
5. 依赖台账同步（**planner 同批**，architect 写集之外）：`.rddf/improvements/design-e2e-flow.md` 的 005 行（已裁决、不并入 S7、handoff 消费时独立必验）与 `.rddf/roadmap.md:149`（005 已起草/已决）—— 由 planner 执行并回填。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| **A. 不并入 S7；J1–J7 为独立 `check_handoff.py` 检查（下游 handoff 契约）** | **采纳** | S7「只读图」；handoff 是投影产物/下游契约，非事实源；不给 S7 增加对投影输出的耦合；与 design-e2e-flow improvement 的降级口径一致；不改已落地的 S7 接口 |
| B. 并入 S7 必过（S7 调 `check_handoff`） | 否决 | 职责边界错位：S7 是图与台账的终态审计，J1–J7 是下游 handoff 投影契约；J4 的「至少一条 ADR `accepted`」把设计域 ADR 状态与 plan 准入口径耦合；且会扩大 S7 语义/回归面（即便 `handoff.export()` 可在内存生成对象、不必新增文件参数，也仍是把投影层职责混入 S7） |
| C. 条件式（有 handoff 才判，缺则 `skipped`） | 否决 | S7 发布门把 `skipped` 当阻断（D3 无白名单）⇒ 等价强制；或需新增 skipped 白名单（违背上游决定） |
| D. 不进 S7 但进 `check_e2e` 必过 | 否决 | `check_e2e` 是 S7 门的封装；把下游契约塞入混淆归属，且 `check_e2e` 目前无 handoff 入参 |

## 后果 / 代价

**正面**：S7 保持「只读图」；S7 接口不变（`design-s7-release-gate` 已归档的 `validate_stage("S7")` / `release_gate` 不被推翻）；J1–J7 仍可独立执行。
**负面**：S7 发布链默认**不校验** handoff 契约——若调用方未显式跑 `check_handoff.py`，handoff 的缺陷可能流到下游（plan 域）。
**风险**：下游若假设「S7 已验 handoff」会漏检 ⇒ 须由 plan 域/消费方显式调用 `check_handoff.py`；本 ADR 只明确「S7 不负责」。
**回滚/变更**：若未来要并入 S7，须另立决定（届时按新增 handoff 输入/回退去向与本矩阵同步）。

## Verification（前瞻判据）

- [ ] **AC1** 把已知全绿的 graph（+ 完整台账）**复制到无 `handoff.json` 的隔离目录**后，`validate_stage("S7", ...)` 仍 `releasable=true`（S7 不读 handoff；不能只靠同目录已有 `handoff.json` 的 `sample/` 做正例）。
- [ ] **AC2** `validate_stage("S7")` 报告与 `release_gate["blockers"]` 中不出现任何 J1–J7 相关 code。
- [ ] **AC3** `check_handoff.py` 独立语义不变：**逐项**反例均 FAIL —— J1 元素集合不一致；J2 两个子句（元素来源需求无 acceptance / 需求既无元素承载也无里程碑验收）；J3 接口端点悬空；J4 `design_hash` 不符 / **无 `accepted` ADR** / 里程碑集合不一致；J5 负向声明缺失；J6 反馈必填字段缺失；J7 经完整 `check()` 路径检出排期/工时泄漏（不只单元测 `leaks()`）。
- [ ] **AC4** 文档同步（architect）：`design-e2e-stage-validation.md` 的 **S7 行与脚注**（I0–I11 全量 + P5.2 激活的 I12/I13/I14；不并入 J1–J7）；`design-e2e-projections.md` §1 handoff 行 + §6 `DRIVER.measurement` 行；`ADR-design-001` 的 005 条件验收表述改已决。依赖台账同步（planner 同批）：`.rddf/improvements/design-e2e-flow.md` 005 行、`.rddf/roadmap.md:149`。
- [ ] **AC5** `workflow-transformer/design/check_e2e.py` 不调 `check_handoff`：无 `handoff.json` 的正例样本（隔离目录）仍 exit 0；`examples/design-e2e/harness.py` 的既有独立 `check_handoff.py` 调用保持存在（不被删除/绕过）。

## 已知限制 / 同步项

- 本 ADR 不裁决 `handoff` 的字段集与 `check_handoff.py` 判据本身（归既有实现 / `design-e2e-flow` 的 handoff 契约）。
- 收口时同批同步：`docs/architecture/design-e2e-stage-validation.md` §2 脚注、`docs/architecture/design-e2e-projections.md` handoff 行。
