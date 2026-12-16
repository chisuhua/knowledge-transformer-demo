# 已批准的改进提案

> 批准记录：`## 已批准提案` 段 = 已批准、**尚未实施**；`## 已实施` 段 = 已批准且已实施。

## 已批准提案

| 提案 | 优先级 | 来源 | 日期 |
|---|---|---|---|
| [compiler-prompt-layer](improvements/compiler-prompt-layer.md) | P1 | ADR-compiler-001（Prompt 统一制品层） | 2026-12-17 |

> 批准依据：用户 2026-12-15 在 planner 阶段逐段审阅 5 段草稿后**明示批准**（「批准，按此写入」），并授权 rdd-planner → rdd-builder → rdd-verifier 的阶段链。
> 2026-12-17：用户对 `compiler-prompt-layer` 选择**方案 A**（拆两个 change：`compiler-prompt-layer` 内核机制 + `compiler-prompt-domain-rollout` 域落地 backlog），批准立项。

## 已实施

| 提案 | 优先级 | 完成时间 |
|---|---|---|
| [design-e2e-runtime](improvements/design-e2e-runtime.md) | P1 | 2026-12-15 |
