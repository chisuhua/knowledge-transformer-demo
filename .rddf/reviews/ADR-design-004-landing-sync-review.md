# ADR-design-004 落地回填 + knowledge `run_clock` 偏离同步 · 审稿报告

> **对象**：`docs/adr/ADR-design-004-created-at-normalization.md`（元数据回填：Status / 关联 change / AC 映射 / 提纲标注）与 `docs/architecture/knowledge-e2e-projections.md` §3.1（偏离登记同步）。
> **性质**：同步类文档修订（**不改**决策正文、选项对比表、后果章、Verification 判据文本；Status 保持 `Accepted`）。
> **审稿链**：oracle 第 1 轮 `REJECT`（2 BLOCKER + 1 SHOULD_FIX + NITS）→ 逐条修 → oracle 复审 `APPROVE`（无新 BLOCKER）。
> **落盘状态**：与文档改动同一提交（`5bfd40a`）。

## 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | 落地 change `design-created-at-normalization` 已实施并归档（`fa3df6d` / `fec76b1` / `5dd20a0`、归档 `222348a`、记录同步 `39b0f62`；verifier AC 9/9 pass）；回填 ADR-004 关联 change / AC 映射 / 验收指针，并同步 knowledge §3.1 过期前提 |
| 是否问用户 | **否** —— 用户 2026-12-22 明示「请切 architect 继续遗留任务」；遗留项即上一轮收口报告列出的两条 |
| metis 是否先行 | **否** —— 同步类文档，意图已定；交 oracle 对抗式核事实 |
| oracle 判定行原文 | 第 1 轮 `判定: REJECT`（BLOCKER 1 关闭提交锚点混淆；BLOCKER 2 AC 映射「一一对应」过度精确；SHOULD_FIX ADR-knowledge-001 历史口径）；复审 `判定: APPROVE`（两项 BLOCKER 闭合，无新 BLOCKER） |

## oracle 第 1 轮（REJECT）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **BLOCKER 1** | 「关闭提交 `f5ede24`」混淆 verifier 锚点（分支 tip `5dd20a0`）与 master 对应提交（`f5ede24`，51 文件含 suggestions 清理） | **已修**：改为「关闭提交 `5dd20a0`（master 对应提交 `f5ede24`），归档提交 `222348a`，记录同步 `39b0f62`」 | ADR-004 关联 change 行 |
| **BLOCKER 2** | 「AC1–AC7 一一对应」不成立：本文 AC2 的边界向量被移至 change AC1（change AC2 只覆盖缺失/空串/优先级/零写出）；且 Status 把 change 级 9/9 写成 ADR 级「已通过」 | **已修**：AC 映射改为 `AC1→AC1；AC2→AC1+AC2；AC3–AC7→同号`（主映射 + AC2 交叉覆盖）；Status 改为「change Acceptance AC1–AC9 = 9/9 pass；依 AC 映射覆盖本文 Verification AC1–AC7（本文复选框未勾）」 | ADR-004 AC 映射 / Status 行 |
| SHOULD_FIX | `ADR-knowledge-001` 中 `EVENT_NAMES` 无 `run_clock` 的现今时表述与更新后的 §3.1 字面相反 | **已修**：§3.1 尾注补「`ADR-knowledge-001` 相关描述为其切片落地前的历史前提；其 ADR 文本同步登记为范围外后续项」（不扩范围改第三份文件） | `knowledge-e2e-projections.md` §3.1 |
| NITS | ADR-004 背景/实测前提现为落地前快照，宜标注 | **已修**：小标题改「### 实测前提（落地前）」 | ADR-004 |

## oracle 复审

`判定: APPROVE` —— 两项 BLOCKER 均闭合、未引入新 BLOCKER；SHOULD_FIX 已通过历史前提说明闭合。

## 验证

- 守卫：`test_predicate_source` **28 OK**、`test_single_impl` **16 OK**。
- 改动范围：仅 2 文件（`docs/adr/ADR-design-004-created-at-normalization.md` + `docs/architecture/knowledge-e2e-projections.md`）+ 本报告；决策/Verification 判据文本未改；Status 保持 `Accepted`。

## 遗留（范围外）

- `ADR-knowledge-001` 的 `EVENT_NAMES`/`run_clock` 历史口径文本同步（另案）。
- `knowledge-e2e-projections.md` §3.1 的剩余修法 = knowledge 域接线写/恢复 `run_clock`（另立 change）。
- `ADR-design-012` 三处文本漂移仍挂 BL-7（ADR-012 下次修订时机）。
