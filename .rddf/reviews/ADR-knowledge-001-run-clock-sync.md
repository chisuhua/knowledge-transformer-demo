# ADR-knowledge-001 与 knowledge-e2e-projections §3.1 · `run_clock` 偏离消除同步 · 审稿报告

> **对象**：`docs/architecture/knowledge-e2e-projections.md`（§3 一行 + §3.1 偏离登记改写）与 `docs/adr/ADR-knowledge-001-deterministic-grounding.md`（§已知限制「偏离登记（内核接缝）」条追加时点注）。
> **性质**：同步类文档修订 —— **不改**决策正文、选项对比表、「后果 / 代价」章、Verification 判据文本与复选框、Status 行、元数据头部；无新决策。
> **触发**：change `knowledge-run-clock-wiring` 已实施并归档（impl `fc4220a`；verify `.rddf/reviews/knowledge-run-clock-wiring-verify.md` 8/8 AC pass；归档提交 `4d4dbbc`；归档包 `openspec/changes/archive/2026-12-28-knowledge-run-clock-wiring/`）；`proposal.md` AC-7 / `design.md` §7 把两处文档同步登记为 architect 交接项。
> **审稿链**：oracle 第 1 轮 `REJECT`（2 BLOCKER + 中等建议）→ 逐条修 → oracle 复审 `APPROVE`（无新 BLOCKER）。预算：同步主题文档 / 改措辞 ⇒ oracle 单轮(+1 复审)。
> **落盘状态**：与本报告同一提交。

## 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | 把实现事实同步到两处文档，消除 §3.1 偏离登记与 `ADR-knowledge-001` 已知限制中已过时的「剩余偏离仅是 knowledge 示例未接线」表述；范围边界 = 只改 2 个文件、不改决策 / 判据 / 复选框 / Status / 元数据 / 其他文件 |
| 是否问用户 | **否** —— 用户已按序推进授权；交接项已在 change 的 proposal AC-7 / design §7 / roadmap 登记 |
| metis 是否先行 | **否** —— 同步类文档、意图已定；交 oracle 对抗式核事实 |
| oracle 判定行原文 | 第 1 轮 `判定: REJECT`（2 BLOCKER：① 把「从台账恢复/校验」挂到 `run_case` 主语上；② 「须并读 `run.json` 的代价不再成立」未限定新 run）；复审 `判定: APPROVE`（两项 BLOCKER 闭合，新 diff 无新 BLOCKER） |

## oracle 第 1 轮（REJECT）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **BLOCKER-1** | 新时点注写「`run_case` 已写 `events.jsonl` 首行 `run_clock` … 并从台账恢复/校验」——主语错位：`run_case` 不读既有台账（`harness.py:395,405-409`），且 `resolve_clock(..., restored=...)` 只校验传入串不读文件 | **已修**：按 oracle 给定文本拆清主语（`run_case` 只写首行且仍从 `PROJECT_CLOCK` 解析不读既有台账；恢复入口 = `clock_from_events` / `resolve_clock(..., restored=...)`；`replay_recording` 对含 `run_clock` 台账调用 `clock_from_events(..., run_id=run_dir.name)` 并对存在的带 `clock` 的 `run_finished` 行对账、无 `run_clock` 旧 run 仅 legacy 放行图重放）；原文未改 | `ADR-knowledge-001:166` 追加时点注 |
| **BLOCKER-2** | 「仅凭 `events.jsonl` 重放恢复时钟须并读 `run.json` 的代价不再成立」未限定新 run；旧 run 无 `run_clock` 时 `clock_from_events` 仍报 `ConfigError`，legacy 放行只是跳过时钟块继续重建图 | **已修**：限定为「**对含 `run_clock` 的新 run**」，并写明「旧 run 无 `run_clock` 时 `clock_from_events` 仍报 `ConfigError`」 | `ADR-knowledge-001:166` 追加时点注 |
| 中等 1 | `knowledge-e2e-projections.md:42` 两处「旧 run 边界」标签混用（旧台账无 `run_clock` 的恢复边界 vs `ADR-design-004:54` 的历史产物边界） | **已修**：截图改为「无 `run_clock` 旧台账的恢复边界见 §3.1」，与句末「旧 run 边界同 `ADR-design-004`」区分 | `knowledge-e2e-projections.md` §3 行 |
| 中等 2 | §3.1「与 `run_finished.clock` 一致」实为条件校验（存在带 `clock` 的 `run_finished` 时） | **已修**：拆出「录像重放校验」行，写明「若存在带 `clock` 的 `run_finished` 则须一致」；`legacy` 注明「不恢复时钟」 | `knowledge-e2e-projections.md` §3.1 |
| 中等 3 | §3.1「三载体同值」需限定（显式 `environment` 不含 `clock` 时 `run.json.environment.clock` 不存在） | **已修**：加限定「（`environment` 为 `None` 或含 `clock` 时）三载体同值」 | `knowledge-e2e-projections.md` §3.1「兼容」行 |
| 低 / 可选 | 六类终止路径不是 `classification` 全集（另有 `internal_error` / `phase_contract_missing` 亦含首行）；行号偏移（本 hunk 净删 1 行使 §4 `artifact 投影重放` 从 `:63` 上移到 `:62`，而 `ADR-knowledge-001:165` 引用 `:42,63`） | **已修**：注明「AC-1 所列六类终止路径均含（其余 `_finalize` 分支亦含）」；拆「录像重放校验」行补回 1 行 ⇒ `:63` 复原（`ADR :165` 的 `:42,63` 引用保持有效） | `knowledge-e2e-projections.md` §3.1 |
| 范围外 | `ADR-knowledge-001:165` 行号引用偏移 / `.rddf/roadmap.md` 仍写「已立项，待实施」 | **不改**（超本次 2 文件写集）；行号已通过拆行复原；roadmap 更新交 planner | — |

## oracle 复审

`判定: APPROVE` —— 两个 BLOCKER 均已闭合；新 diff 未引入新 BLOCKER；`knowledge-e2e-projections.md` §3.1 陈述与实现一致（首行/恰一条、全终止分支携带 `events`、三载体同值前提、legacy 不恢复时钟），`:42` 指针与 `:63` 行号有效。

## 验证

- 守卫：`env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_doc_terminology.py -q -p no:cacheprovider` → **10 passed**；同批守卫（`test_adr_metadata` / `test_predicate_source` / `test_single_impl`）66 passed。
- 改动范围：`git diff --name-only` 仅 `docs/adr/ADR-knowledge-001-deterministic-grounding.md` + `docs/architecture/knowledge-e2e-projections.md`（+ 本报告）；决策 / 选项对比表 / 后果章 / Verification 判据文本与复选框 / Status / 元数据未改。

## 遗留（范围外）

- planner：`.rddf/roadmap.md` 的 `knowledge-run-clock-wiring` 行改为已归档（impl `fc4220a` / verify `a6bdf48` / archive `4d4dbbc` / 归档包路径）并记本次 architect 同步提交指针；`.rddf/roadmap/phases/phase-1.md` 状态同步。
- 后续按队列：① `ADR-knowledge-001` AC2 措辞修正 + verification-sync；③ `ADR-compiler-001` 转正；④ `ADR-design-012` 转正。
