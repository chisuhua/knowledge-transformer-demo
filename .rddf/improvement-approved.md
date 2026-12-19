# 已批准的改进提案

> 批准记录：`## 已批准提案` 段 = 已批准、**尚未实施**；`## 已实施` 段 = 已批准且已实施。

## 已批准提案

| 提案 | 优先级 | 来源 | 日期 |
|---|---|---|---|
| [compiler-gate-domain-param](improvements/compiler-gate-domain-param.md) | P1 | ADR-compiler-002（go-live 门禁按域参数化） | 2026-12-19 |
| [knowledge-qa-e2e](improvements/knowledge-qa-e2e.md) | P1 | ADR-knowledge-001（knowledge 域形态与接地判定边界） | 2026-12-19 |
| [live-e2e-evidence-hardening](improvements/live-e2e-evidence-hardening.md) | P1 | 2026-12-19 live E2E 运行记录复盘（证据留存与可审计） | 2026-12-19 |
| [live-e2e-runtime-guards](improvements/live-e2e-runtime-guards.md) | P1 | 2026-12-19 live E2E 运行记录复盘（运行时守卫） | 2026-12-19 |
| [compiler-prompt-layer](improvements/compiler-prompt-layer.md) | P1 | ADR-compiler-001（Prompt 统一制品层） | 2026-12-17 |

> 2026-12-19 批准：`compiler-gate-domain-param` + `knowledge-qa-e2e` —— 用户在 architect 批次收口后明示「拆两个 change（metis 建议，推荐）」，并授权按 metis 的 4 组 P0 精化验收项；两份草稿均过 `pre_create_brainstorm_check.sh` HARD-GATE 校验，metis 独立复审结论已落盘在各自 improvement 的「metis 结论」段。
> 2026-12-19 批准：`live-e2e-evidence-hardening` + `live-e2e-runtime-guards` —— 依据用户 2026-12-19 指令「切planner继续推进改进提案立项和推进」；两份草稿均过 `pre_create_brainstorm_check.sh` HARD-GATE 校验，经 metis 1 轮批量复审并把 P0/P1 结论折进各自「metis 结论」段（拆分边界与共享文件交叠顺序明确）；已 attach 到 `design-e2e/phase-1`；建议实施顺序 runtime-guards → evidence-hardening。
> 批准依据：用户 2026-12-15 在 planner 阶段逐段审阅 5 段草稿后**明示批准**（「批准，按此写入」），并授权 rdd-planner → rdd-builder → rdd-verifier 的阶段链。
> 2026-12-17：用户对 `compiler-prompt-layer` 选择**方案 A**（拆两个 change：`compiler-prompt-layer` 内核机制 + `compiler-prompt-domain-rollout` 域落地 backlog），批准立项。

## 已实施

| 提案 | 优先级 | 完成时间 |
|---|---|---|
| [design-e2e-runtime](improvements/design-e2e-runtime.md) | P1 | 2026-12-15 |
