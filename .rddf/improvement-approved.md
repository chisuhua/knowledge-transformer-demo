# 已批准的改进提案

> 批准记录：`## 已批准提案` 段 = 已批准、**尚未实施**；`## 已实施` 段 = 已批准且已实施。

## 已批准提案

| 提案 | 优先级 | 来源 | 日期 |
|---|---|---|---|
| [unified-layer-orchestration-driver](improvements/unified-layer-orchestration-driver.md) | P1 | ADR-knowledge-007（`Proposed`，`b50e22e`）+ 用户 2026-12-28 范围裁决 ①–⑧ + 跨边界裁决 (a)–(d) + critic 第 1 轮后全 attempt 审计裁决；metis 1 轮 gap 分析已折入 | 2026-12-29 |
| [unified-layer-live-e2e-harness](improvements/unified-layer-live-e2e-harness.md) | P1 | ADR-knowledge-006（`Proposed`，`72faba7`；用户 2026-12-28 批准 9 条裁决 ①–⑨）+ 机制契约 `knowledge-e2e-live-contract.md`；metis 1 轮 gap 分析已折入 | 2026-12-29 |

> 2026-12-29 批准：`unified-layer-live-e2e-harness` —— 依据用户 2026-12-29 planner Gate G1 明示「继续」推进 change-B 立项。设计草稿（5 段 + 固定输入 D1–D17 + Acceptance AC-B1–AC-B15 + AC-R1–AC-R6）过 `pre_create_brainstorm_check.sh` HARD-GATE（实测 exit 0）+ 生成器输入契约（`generator_input_problems` 为空）；metis 1 轮 gap 分析已折进草稿「metis 结论」「复审处置」段（P0 11 条 + P1 9 条 + P2 5 条 + slop 6 条逐条处置）。**change 粒度 = 单 change（change-B）**；`ADR-knowledge-006`（`Proposed`，`72faba7`）为唯一决策，机制契约真源 = `docs/architecture/knowledge-e2e-live-contract.md`（T1–T16）+ `knowledge-e2e-orchestration-driver-contract.md`（`model_port` 协议 §3 / 失败分类归属 §5.1）。**前置依赖 change-A**（`unified-layer-orchestration-driver`，`ADR-knowledge-007`）：change-A 未交付并归档前 change-B **不开工**，消费 change-A 产物的 AC 结论只能 `not_verified`（不得记 PASS）。⚠️ **architect 交接项**：ADR-006 / ADR-007 的「关联 change」与「AC 映射」回填属 architect 写集（`docs/adr/**`），不在本 change 写集内。

> 2026-12-29 批准：`unified-layer-orchestration-driver` —— 依据用户 2026-12-29 planner Gate G1 明示「批准」。设计草稿（5 段 + 固定输入 D1–D12 + Acceptance AC-A1–AC-A12）过 `pre_create_brainstorm_check.sh` HARD-GATE（brainstorm 设计已获用户批准）；metis 1 轮 gap 分析（7 节的 P0 7 条 / P1 8 条 / P2 4 条）已折进草稿「metis 结论」「复审处置」段（P0 7 条 → D9–D12 + AC 补强；P1 8 条 → D11/AC 补强；P2 4 条 → D9/D11 + 注记）。**change 粒度 = 单 change（change-A）**；`ADR-knowledge-007`（`Proposed`，`b50e22e`）为唯一编排驱动决策，机制契约真源 = `docs/architecture/knowledge-e2e-orchestration-driver-contract.md`（T1–T14）+ `knowledge-e2e-live-contract.md` §2.2（DTO 14 键）。依赖 `ADR-knowledge-006`（`Proposed`，change-B 真实 LLM 对照，**后续另案立项**）、`ADR-knowledge-002`–`005`（均 `Draft`，沿用第一层先例不阻塞开工）、`ADR-design-011`（`Accepted`，**不修改**）。⚠️ **治理面待决**：驱动契约 §2.6（7 键）与 `knowledge-e2e-live-contract.md` §2.2（5 键）的字面冲突按 D9「DTO 以 live-contract §2.2 为准」处理（**不改文档**）；若需改契约文字属 architect 勘误（另案）。

> 2026-12-25 批准：`adr-governance-debt`（P1）+ `doc-layer-semantics`（P2）—— 依据 `objective-doc-governance-path` Gate G1（planner 批准 + brainstorm HARD-GATE + metis 独立复审）。两份草稿均过 `pre_create_brainstorm_check.sh` HARD-GATE（实测 exit 0）；metis 1 轮独立复审（session `ses_d52bf6779ffehIpZTSYka9WcIc`，**逐份**结论已折进各自「metis 结论」「复审处置」段：P0 5 项 + P1/P2 已处置）。前置裁决已出：Gate G2（architect 裁决 `ADR-design-001` / `ADR-design-009` 均转 `Accepted`，`02714a0`）；Gate G3/G4（词表边界 + 限定前缀不改决策语义 + ADR 正文改动**拆两批**，`67585f8`）。实施顺序：`doc-layer-semantics` #4/#5/#9/#10 与 `adr-governance-debt` #8/#9/#10 已完成 → 批次按 `adr-governance-debt` #7（G4 批 1，需 architect 先钉死机制文档落点）→ `doc-layer-semantics` #7（G4 批 2 纯前缀）→ 其余守卫项（#11/#12 与 #6–#8）；每批过 G5 回归（含新守卫反例自检）。
> 2026-12-24 批准：`unified-layer-stack-poc` —— 依据用户 2026-12-24 指令「切planner继续推进」。设计草稿（7 段 + 固定输入 D1–D8 + Acceptance AC-1～AC-15 + 35 条 ADR AC-MAP 映射表）经用户逐项确认（change 粒度选**方案 A：单 change**；整体设计批准）并过 `pre_create_brainstorm_check.sh` HARD-GATE；metis 1 轮 gap 分析的 6 节结论已折进草稿「metis 结论」「复审处置」段（P0 6 项 + P1 5 项 + P2 1 项；其中 metis 的「不新建 feature fragment」建议**推翻了 planner 初判**，改挂既有 `design-e2e/phase-1`，见草稿 D6）。依赖 `ADR-knowledge-002`～`005`（均 `Draft`，修订轮 oracle 3 轮 + critic 1 轮闭合）、`ADR-design-011`（`Accepted`，**不修改**，窄扩展留痕落 `ADR-knowledge-002` 元数据 + 后果章已知残留）、`ADR-knowledge-001`（`Proposed`，legacy 边界保留、不得作废）。
> 2026-12-22 批准：`design-created-at-normalization` —— 依据用户 2026-12-22 指令「切 planner 为 ADR-004 落地 change 立项」并「批准，按草稿落盘」。设计草稿（7 段 + 固定输入 D1–D9）经用户确认并过 `pre_create_brainstorm_check.sh` HARD-GATE；metis 1 轮复审（`.rddf/improvements/design-created-at-normalization.md`「metis 结论」「复审处置」段：P0 5 项 + P1 3 项 + P2 2 项已折进草稿；预期 `E` 修正为约 50 份 artifacts）。依赖 `ADR-design-004`（`Accepted` 2026-12-22）与 `ADR-design-003`/`ADR-design-011`/`ADR-design-001`。
> 2026-12-21 批准：`design-doc-projection` —— 依据用户 2026-12-21 指令「切 planner」并「批准」设计确认与立项。设计草稿（7 段 + 固定输入 D1–D7）经用户确认并过 `pre_create_brainstorm_check.sh` HARD-GATE；metis 1 轮复审（`.rddf/improvements/design-doc-projection.md`「metis 结论」「复审处置」段：P0 7 项 + P1/P2 已折进草稿）。依赖 `ADR-design-007`（2026-12-21 裁决，`Proposed`）与 `ADR-design-001`/`011`。
> 2026-12-21 批准：`design-s7-release-gate` —— 依据用户 2026-12-21 指令「启动实施 backlog design-s7-release-gate」「确认」「切 architect 角色对该冲突作裁决」「切回 planner」「确认」。设计草稿（7 段 + 固定输入 D1–D5）经用户确认并过 `pre_create_brainstorm_check.sh` HARD-GATE；metis 1 轮复审（`.rddf/improvements/design-s7-release-gate.md`「metis 结论」「复审处置」段）；D2（信封 `g2_rev`）由 architect 裁决 D31 闭合（`5d064c9`，oracle 首轮 REJECT → 复审 APPROVE；critic arch 档 APPROVE_WITH_CONDITIONS、无 BLOCKER；审稿报告 `.rddf/reviews/D31-envelope-g2-rev.md`），D1/D3/D4/D5 定案；`docs/adr/**` 与 `docs/architecture/*.md` 零 diff 限定为 builder 实施窗口内。
> 2026-12-19 批准：`compiler-gate-domain-param` + `knowledge-qa-e2e` —— 用户在 architect 批次收口后明示「拆两个 change（metis 建议，推荐）」，并授权按 metis 的 4 组 P0 精化验收项；两份草稿均过 `pre_create_brainstorm_check.sh` HARD-GATE 校验，metis 独立复审结论已落盘在各自 improvement 的「metis 结论」段。
> 2026-12-19 批准：`live-e2e-evidence-hardening` + `live-e2e-runtime-guards` —— 依据用户 2026-12-19 指令「切planner继续推进改进提案立项和推进」；两份草稿均过 `pre_create_brainstorm_check.sh` HARD-GATE 校验，经 metis 1 轮批量复审并把 P0/P1 结论折进各自「metis 结论」段（拆分边界与共享文件交叠顺序明确）；已 attach 到 `design-e2e/phase-1`；建议实施顺序 runtime-guards → evidence-hardening。
> 批准依据：用户 2026-12-15 在 planner 阶段逐段审阅 5 段草稿后**明示批准**（「批准，按此写入」），并授权 rdd-planner → rdd-builder → rdd-verifier 的阶段链。
> 2026-12-17：用户对 `compiler-prompt-layer` 选择**方案 A**（拆两个 change：`compiler-prompt-layer` 内核机制 + `compiler-prompt-domain-rollout` 域落地 backlog），批准立项。
> 2026-12-21 批准：`design-gate-machine` —— 依据用户 2026-12-20 裁决（D1 交 architect 先裁决；D2 由 oracle+metis 推荐、critic 定夺；D3/D4 按建议定死；批准条件 = 先定 P0）。P0 已按序闭合：D1 = architect 裁决偏离 D30 / 谓词 P10（commit `f101709`，oracle 两轮 + critic APPROVE_WITH_CONDITIONS）；D2 = critic 第三方案「判定面归本 change、S7 接线面归 `design-s7-release-gate`」（`.rddf/reviews/design-gate-machine-d2-critic.md`）；D3/D4/D5 写入草稿「固定输入（D 决策）」表；metis 1 轮复审结论已落盘。
> 2026-12-20 批准：`design-e2e-vertical-slice` —— 依据用户 2026-12-20 指令「按你建议的顺序走」；planner 复审（metis 1 轮）按用户裁决 D1/D3/D6=A 重写范围（撤回 `compiler/live/`，落点 `examples/design-e2e/`；证据沿用 `.gitignore` 口径 + 验收记录一次性 `git add -f`；阶段间校验沿用现状），范围收窄为「live 验收入库 + `_structure_failures` 遗留闭合 + BL-19/roadmap/README 文档同步」。

## 已实施

| 提案 | 优先级 | 完成时间 |
|---|---|---|
| [knowledge-run-clock-wiring](improvements/knowledge-run-clock-wiring.md) | P1 | 2026-12-28 | 已实施 |
| [design-e2e-flow](improvements/design-e2e-flow.md) | P1 | 2026-12-26（umbrella 收口：7 个 change 全归档，见 `.rddf/roadmap.md` Change 表） |
| [adr-governance-debt](improvements/adr-governance-debt.md) | P1 | 2026-12-26 |
| [doc-layer-semantics](improvements/doc-layer-semantics.md) | P2 | 2026-12-26 |
| [landing-order-f5ede24-exemption](improvements/landing-order-f5ede24-exemption.md) | P1 | 2026-12-23（实现提交 `14ed1c8`；2026-12-24 记录收敛） |
| [unified-layer-stack-poc](improvements/unified-layer-stack-poc.md) | P1 | 2026-12-24（归档后审计修复，第 3 轮重验通过） |
| [design-created-at-normalization](improvements/design-created-at-normalization.md) | P1 | 2026-12-22 |
| [design-doc-projection](improvements/design-doc-projection.md) | P1 | 2026-12-22 |
| [design-s7-release-gate](improvements/design-s7-release-gate.md) | P1 | 2026-12-21 |
| [design-gate-machine](improvements/design-gate-machine.md) | P1 | 2026-12-21 |
| [compiler-prompt-retry-e2e](improvements/compiler-prompt-retry-e2e.md) | P1 | 2026-12-18 | 已实施 |
| [compiler-prompt-domain-rollout](improvements/compiler-prompt-domain-rollout.md) | P1 | 2026-12-18 |
| [compiler-prompt-layer](improvements/compiler-prompt-layer.md) | P1 | 2026-12-17 |
| [compiler-gate-domain-param](improvements/compiler-gate-domain-param.md) | P1 | 2026-12-19 |
| [knowledge-qa-e2e](improvements/knowledge-qa-e2e.md) | P1 | 2026-12-19 |
| [live-e2e-runtime-guards](improvements/live-e2e-runtime-guards.md) | P1 | 2026-12-20 |
| [live-e2e-evidence-hardening](improvements/live-e2e-evidence-hardening.md) | P1 | 2026-12-20 |
| [design-e2e-runtime](improvements/design-e2e-runtime.md) | P1 | 2026-12-15 |
| [design-e2e-vertical-slice](improvements/design-e2e-vertical-slice.md) | P1 | 2026-12-20 |

> 2026-12-26 planner 收口：`design-e2e-flow`（umbrella 提案，2026-12-12 创建）—— 其 What Changes 表的 7 个 change（0-前置 / 0 / A / B / C / D / E）全部归档，移入「已实施」。⚠ 该提案**无单列批准记录**（早于本台账的批准流程）；子提案各自有批准记录。残留（BL-5 / BL-19 / BL-20）登记在 `.rddf/roadmap.md` §backlog，不在本提案内。
