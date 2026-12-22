# ADR-design-008 · 转正批次（Status→Accepted + 关联 change 回填 + 跨文件同步）· 审稿报告

> **对象**：`docs/adr/ADR-design-008-gate-disclosure.md` 的**元数据表**（Status / Date / 关联 change / AC 映射 / 审稿报告 / 新增验收证据行）+ **时点注 / 已知限制补录**（§3、§6、已知限制）；并含**跨文件同步**（`ADR-design-010` 三态表与已知限制、`ADR-design-009:12,130`、`docs/architecture/design-e2e-stage-validation.md:81` 的 008 Draft / 降级口径陈述）。
> **批次性质**：独立的转正批次（不重审已闭合的第 4 版修订决策）。参照先例 `.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`、`ADR-design-003-acceptance-review.md`（commit `b19827a`）。
> **审稿链**：oracle 第 1 轮（`REJECT`，4 类）→ 逐条修 → oracle 复审（剩余 6/7 两项）→ 修 → oracle 补正复审（剩余 AC3 一句）→ 修 → critic 第 1 轮 `待填`。
> **落盘状态**：工作树（与 ADR 改动同一提交）。

## 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | ADR-design-008 第 4 版修订再审稿已闭合（2026-12-22 批次：oracle×2 + critic×2，末轮 `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: false` / 零 BLOCKER），决策被两个已归档 change 消费（`design-gate-machine`、`design-s7-release-gate`）；但 `Status` 仍 `Draft`，且跨文件多处写「008 未转 `Accepted` 前按降级口径」。本批执行转正 + 元数据回填 + 跨文件状态同步。范围 = 不改决策正文 / 判据文本 / 复选框；**不实现条件 6(b) 放宽**（属后续 builder 实现）。 |
| 是否问用户 | **是** —— 用户明确「批准开 ADR-008 转正批次」。 |
| metis 是否先行 | **否** —— 意图已定、沿用 003/004/005/007 转正先例，无隐藏意图/歧义。 |
| oracle 判定行原文 | 第 1 轮 `判定: REJECT（ADR-008 转正资格成立；当前拟稿须修正上述事实错误、补齐横切缺口，并处置 ADR-010 三态同步后再复审；无需重开决策正文）`；复审 `判定: REJECT（仅第 6、7 项尚未闭合；其余复审通过）`；补正复审 `判定: REJECT（仅 AC3 上述一句未闭合，其余第 6/7 项通过）` → AC3 该句已按原文修正（五份主夹具口径） |
| critic 判定行原文 | `APPROVE_WITH_CONDITIONS · mergeable: yes · scope_exceeded: false · 零 BLOCKER` —— 转正成立、跨文件同步未改变已签批决策、AC 证据矩阵与代码可核、oracle 三轮记录自洽；SHOULD_FIX 1（AC3 待夹具注的「全库」措辞）已修 |

## oracle 第 1 轮（REJECT）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **BLOCKER-1** | AC 陈述事实错误：AC3「全库无软 REQ 的 undermine」错（`case3` R-003 / `case4` R-004 被**未选**选项 undermine）；AC4 忽略已有合成证据（`test_a4_condition6_ext_supported` 断言 `G2_COND6_D`）；AC5 误判整体「未实现」（P10 文本比较 + 架构派生 45 黄金值已有证据） | **已修**：转正报告按「无**已选选项**削弱 soft REQ 的 `E_disclose` 正例」写 AC3；AC4 记合成反例 + 完整闭环仍缺；AC5 改「部分覆盖（价值层 I14 保真未接线）」 | 本报告 AC 矩阵 |
| **BLOCKER-2** | 横切缺口未进已知限制：`unselectable[]` 未在 I14/S7 路径核验；§1 B2-重指 / §5 `snapshot_reanchored` 未见生产接线（`invalidated_choices` 调用仅在测试）；`graph_for_snapshot` 的 `raw_dir` 未在 I14/G2 调用处接通 | **已修**：已知限制补录这三项；§6 转正注收窄为「快照重建模块及 inline-ops 主路径已落地（`raw_dir` 路径未接通）」 | ADR-008 已知限制 + §6 注 |
| **BLOCKER-3** | 转正史措辞过满：起草轮没有闭合复审（无可引用的末轮批准）；明确闭合的是 **2026-12-22 第 4 版修订批次** | **已修**：Status 改为「**现行第 4 版修订审稿已闭合（2026-12-22 批次：oracle×2 + critic×2，末轮 APPROVE_WITH_CONDITIONS / mergeable: yes / 零 BLOCKER）**」；起草沿革单列 | ADR-008 Status 行 |
| **BLOCKER-4** | 跨文件同步：`ADR-design-010:217` 的 `[未可判:ADR-008]` 与「不可判定 ⇒ 不可发布」共同造成永久阻断；`ADR-009:12,130`、`ADR-010:247,253`、`design-e2e-stage-validation.md:81` 的 008 Draft / 降级口径 | **已修（本批同提交）**：`ADR-010` 三态表该行重分类为「实现待办（条件已满足）」+ 表下 2026-12-23 同步注（该标签类作废、未满足仍不可发布）；ADR-010 已知限制两处 / ADR-009 两处 / stage-validation 一处均改 `Accepted`（2026-12-23）+ 实现仍按降级口径（放宽属后续 builder） | ADR-010 / ADR-009 / stage-validation |
| 建议（测试证据证明力） | AC2 只测「漏披露」（无多披露/未知 choice 直测）；AC6 无「C-002 由 G1 事件负责、另一 G2 事件不含它」专项台账夹具（S7 合成器全写 `gate="G2"`）；AC7/AC8 有未直测子句；AC11 无 `verdict()` 软∧EXT 直测 | **已修**：AC 矩阵逐条列明「部分覆盖」与未覆盖子句 | 本报告 AC 矩阵 |
| 建议（其它时点注） | §3「`--stage` 已进 §8」为陈旧实施期陈述（同步清单实为 §9）；已知限制 `validate.py:360-361` 已非 EXT 算法位置 | **已修**：§3 加 2026-12-23 注（G1/G2/S7 已接入；§8=现 §9 历史引用）；已知限制 EXT 行加代码指针时点注（现图侧重算在 `gate_predicates.py::ext_supported`，全量 I8 在 `validate.py`） | ADR-008 §3 / 已知限制 |
| 已排除的替代方案 | 因 Verification 未实现而拒绝转正；把 18/18 + 11/11 当 AC1–AC13 全通过；先补实现再 Accepted；把 ARCHIVE 中 008 Draft 陈述也改掉；本批顺手放宽条件 6(b) | **采纳其排除结论**（不采用） | 本报告 |

## oracle 复审（只验闭合）

- **复审 1**：`判定: REJECT（仅第 6、7 项尚未闭合；其余复审通过）`，无新 BLOCKER。
  - 第 6 项：ADR-010 的 BL-13 条仍写「实现待落地」，未区分 I14① 已实现与剩余矩阵/② 缺口 → **已补正**（`ADR-design-010:253`：`I14_NO_EVENT` 已落地；剩余缺口 = AC12 合成反例矩阵 + ② `chosen` 唯一命中）。
  - 第 7 项：转正报告尚未落盘 → **已落盘**本报告。
  - 其余 1–5 项已判闭合（Status 措辞 / §3 时点注 / §6 收窄 / 已知限制补录 / EXT 指针）。
- **补正复审**：`判定: REJECT（仅 AC3 上述一句未闭合，其余第 6/7 项通过）`，无新 BLOCKER。
  - 剩余项：报告 AC3 写「**全库**无已选选项削弱 soft REQ 的 `E_disclose` 正例」→ **已改**为「**五份主夹具无**该正例（`case3` R-003 / `case4` R-004 是被未选选项 undermine）；合成 `_i13_setup` 已有 `chosen=a` + soft R-001 + undermine + 披露行（`test_gate_predicates.py:216-231`）」。
- 至此 oracle 无剩余 BLOCKER，进入 critic。

## critic 第 1 轮（arch 档）

**判定：`APPROVE_WITH_CONDITIONS` · `mergeable: yes` · `scope_exceeded: false` · BLOCKER 零**。

- **转正成立性**：Status 行审稿史与 `.rddf/reviews/ADR-design-008-gate-disclosure.md` 尾段一致（2026-12-22 批次 oracle×2 + critic×2，末轮 `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / 零 BLOCKER）；先例引用属实；AC1–AC13 复选框实测全未勾；change 级证据（18/18、11/11、提交 `56f19ae` / `b1cf323`）均在。
- **跨文件同步**：ADR-010 三态表重分类**不改变已签批决策**（正是 ADR-010:219「三态不可合并」预言的处置），同步注保留「未满足即不可发布」的阻断语义、未放松闸门；ADR-009:12/:130、stage-validation:81 为纯状态同步，降级口径与代码一致。
- **AC 证据矩阵**：逐条与代码可核（`evaluate_i14` 无 chosen 唯一/无 unselectable/无文本保真；`verdict()` EXT 优先；`invalidated_choices` 生产调用仅测试；`graph_for_snapshot(raw_dir=None)` 未接通；`validate_stage` 支持 G1/G2/S7；`unselectable[]` 仅 G2 条件 4 核验）；遗留清单覆盖全部横切缺口；oracle 三轮记录自洽。
- **SHOULD_FIX（已修）**：`ADR-design-008:175` AC3 的待夹具注仍写「全库不存在对软 REQ 的 `undermine`」→ 已改为「五份主夹具不存在『已选选项削弱软 REQ』正例（case3 R-003 / case4 R-004 为未选选项 undermine；唯一已选 undermine 是 case C-002→hard R-002）；合成 `_i13_setup` 覆盖 soft REQ + chosen=a + undermine 的 I13 路径」。属判据注而非判据本体，结论不变。
- **NITS（不改）**：ADR-010:230 同步清单为已完成批次的历史记录（状态列「本批已完成」），按归档件口径不动。
- **条件**：本提交只纳入 4 个改动文件 + 本报告，同一 commit；其它未跟踪文件不得混入。

## ADR-008 Verification AC ↔ 落地证据边界（逐 AC）

> **结论边界**：`design-gate-machine-verify.md` 的 18/18 pass、`design-s7-release-gate-verify.md` 的 11/11 pass 都是 **change 级** AC 的验收结论，不等于本文 Verification AC1–AC13 全通过；本文复选框保持未勾。

| AC | 判定边界 | 支撑证据 | 未覆盖子句 / 缺口 |
|---|---|---|---|
| AC1 gate_decision 必含字段（`snapshot_hash`/`covers[]`/`disclosed[]`/`unselectable[]`/`expected_hash`/`rev`），`render_ref` 存在时 `render_hash` 必填 | **部分** | I14 会因 `covers` / `expected_hash` / `disclosed` 缺失/不一致判 FAIL（间接拦截）；G2 条件 4 校验 `unselectable[]` | 无字段完整性强校验；`rev`、`render_ref` / `render_hash` 未实现；`unselectable[]` 未在 I14/S7 路径核验 |
| AC2 I14 双向（去重集合）漏/多披露各 FAIL；`covers[]` 不一致 FAIL | **部分** | `evaluate_i14` 双向不等式（实现）；`I14Test` 的漏披露 / covers 不一致直测 | 无「多披露 / 未知 choice」直测（实现双向为结构证据） |
| AC3 软 REQ 冲突 ⇒ `soft_disclose` | **未验（待夹具）** | `verdict()` 已实现（first-match）；合成 `_i13_setup` 已有 `chosen="a"` + soft R-001 + `undermine` 及对应披露行（`test_gate_predicates.py:216-231`，覆盖 I13 路径） | **五份主夹具无**「已选选项削弱 soft REQ」的 `E_disclose` 正例（`case3` R-003 / `case4` R-004 是被**未选**选项 undermine，不算）；完整 AC3 / `verdict` 闭环仍待夹具；无 `verdict()` 直测 |
| AC4 EXT 支撑冲突 ⇒ `blocked_disclose`，确认引用时 I13 FAIL | **部分 / 待夹具** | `verdict()` / `basis_allowed` / I13 判定器已实现；合成证据：`test_a4_condition6_ext_supported` 构造已选选项削弱 EXT-REQ 并断言 `G2_COND6_D`（`test_gate_predicates.py:377-418`） | 五份主夹具无已选 EXT-REQ 削弱正例；完整披露/`verdict`/I13 组合闭环仍缺 |
| AC5 价值层题文本逐字等于 `option_id == chosen` 的同名字段 | **部分** | P10 比较披露文本（`gate_predicates.py:206-210`）+ 文本变更测试（`test_gate_predicates.py:433-450`）；架构派生半边 45 个黄金值（`test_derive.py:51-73`）与 `design-e2e-runtime` R1 证据 | 价值层 I14 逐字保真未接线（`evaluate_i14` 只比四元组） |
| AC6 `case` 的 C-002 由 G1 事件满足 I14；G2 事件不含它 ⇒ 不判漏披露 | **部分 / 待夹具** | G1 激活含 I14（`validate_stage` 接线）；按 CHOICE `info_snapshot_hash` 定位事件的结构 | 无「C-002 由 G1 事件负责、另一 G2 事件不含它」的专项台账夹具（S7 合成器全写 `gate="G2"`）；全库无 `events.jsonl` |
| AC7 失效锚可证伪两次求值 + 反例 | **部分** | `expected_hash` 实现 + I14 校验 + P10 `invalidated` + 相关测试（`test_p10_invalidated_conditions` / `test_a19_p10_text_and_ext_change` / `test_d24_snapshot_eval_unchanged_after_rejected_in` / `test_release_gate` 的 expected_hash mismatch） | 两次求值主等式未直测；「未选选项 / `support↔neutral` 不触发 rev」未直测；rev+重指集成未直测 |
| AC8 reopen `remove_edge + rejected_in` 路径下被取代候选退出 `E_unselect`；`superseded` 仅 advisory | **部分** | 快照图口径 `E_unselect` + D24 测试（`test_d24_snapshot_eval_unchanged_after_rejected_in`） | 只有分离的结构测试（`test_gate_snapshot.py:30-40,69-84`），非完整 reopen 轨迹；`superseded` 无图侧载体（advisory） |
| AC9 零新增面 | **部分（change 级）** | 两个 change 的零 schema / 主夹具改动证据 | 仅 change 级证据 |
| AC10 渲染器词汇中立；手改 Markdown 不影响判定 | **未实现** | — | ADR-008 §8 的 JSON→Markdown 披露渲染器未实现（文档投影渲染器是另一物） |
| AC11 `verdict` 三级 first-match 唯一确定；软∧EXT ⇒ `blocked_disclose` | **部分** | `verdict()` 有 EXT 优先实现（`gate_predicates.py:145-153`） | 无 `verdict()` 的「软 ∧ EXT ⇒ blocked_disclose」直测；I14 不消费 `disclosed[].verdict` |
| AC12 缺失语义（§3 ①② / skipped vs FAIL 优先级 / 合成反例矩阵） | **部分** | I14 `if not events: skipped`；`I14_NO_EVENT`（① 非 pending 缺/空/悬空 hash）；快照重建异常 per-event FAIL | ② `chosen` 唯一命中未实现（`_chosen_option` 悬空 ⇒ 期望空 ⇒ 静默假绿）；合成反例矩阵未建 |
| AC13 值层题 C 类字段判据（§4.1） | **未实现** | — | 值层题 C 类字段判据未实现（I12⑦⑧ 只在满足 P7 的架构题分支）；无持久断言载体（ADR-010 三态表 `[待实现:design-gate-machine]`） |

- 关联 change 已归档：`openspec/changes/archive/2026-12-21-design-gate-machine/`（实现 `56f19ae` / `831a673` / `85469ba`；`design-gate-machine-verify.md` 18/18 pass）、`openspec/changes/archive/2026-12-21-design-s7-release-gate/`（实现 `b1cf323` / `337294f`；`design-s7-release-gate-verify.md` 11/11 pass）。

## 跨文件同步（本批同提交）

| 文件 | 改动 |
|---|---|
| `docs/adr/ADR-design-010-selection-carrier.md` | 三态表 `[未可判:ADR-008]` 行 → 重分类「实现待办（条件已满足）」；表下加 2026-12-23 同步注（该标签类作废、未满足仍不可发布）；已知限制两处 `Draft` → `Accepted`（含实现缺口指针） |
| `docs/adr/ADR-design-009-g2-gate.md` | `:12` 硬前置行、`:130` 已知限制：008 `Accepted`（2026-12-23）+ 实现仍按降级口径（放宽属后续 builder） |
| `docs/architecture/design-e2e-stage-validation.md` | `:81` 008 `Accepted` + 当前实现仍按降级校验 |

## 遗留（移交项）

- **builder（未落实现 / 待夹具）**：条件 6(b) 正式口径放宽（当前 `gate_predicates.py:727-729` 只验 `info_snapshot_hash` 非空且等于 `snapshot_hash`）；I14② `chosen` 唯一命中；I14 价值层文本保真；`unselectable[]` 在 I14/S7 路径核验；`info_snapshot_hash` 重指 / `snapshot_reanchored` 生产接线；`raw_dir` 路径接通；值层题 I12⑦⑧ / AC13 判据 + 持久反例；披露渲染器（AC10）；`verdict` 直测与 I14 消费；AC12 合成反例矩阵；`gate_decision` 字段强校验（含 `render_hash` 必填）；AC3/AC4/AC6 夹具。
- **planner（roadmap 写集）**：`.rddf/roadmap.md:19,134,151,153` 的 008 Draft / 降级口径、`.rddf/roadmap/phases/phase-1.md:18`、`.rddf/improvements/design-e2e-flow.md:39,170` 及未归档 improvement 源文件中的 008 Draft 陈述；roadmap BL 行同步。
- **不动**：归档 proposal / tasks / 审稿报告中的历史陈述（归档件保留原貌）。
- **Verification 复选框仍全部未勾**：若未来要勾选，需另立 test-only 批次补上述缺口。

## 验证

| 项 | 结果 |
|---|---|
| 守卫 `test_single_impl` / `test_predicate_source` | **44 passed**（`python3 -m pytest compiler/tests/test_single_impl.py compiler/tests/test_predicate_source.py -q`） |
| 守卫 `test_landing_order` | **48 passed / 1 failed** —— 红项 = `DeliveryFreshnessTest::test_every_delivery_commit_has_exact_machine_change_set`（既有历史遗留：`f5ede24` 混入 `.rddf/improvement-suggestions.md`，已在 `ADR-design-008-gate-disclosure.md` 末备注登记），与本批无关、未动 |
| 改动范围 | `docs/adr/ADR-design-008-gate-disclosure.md` 元数据 + 时点注 + 已知限制；`ADR-design-010` / `ADR-design-009` / `stage-validation` 状态同步；本报告 |
| 提交形态 | ADR 与本报告同一提交（critic 条件） |
