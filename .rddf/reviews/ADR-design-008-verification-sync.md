# ADR-design-008 · Verification 同步批次（复选框勾选 + 已知限制措辞）· 审稿报告

> **对象**：`docs/adr/ADR-design-008-gate-disclosure.md` 的 **Verification 章（AC1–AC13 勾选状态与逐条证据注）**、**§6 转正注**（`raw_dir` 已接通）、**已知限制**（转正清单实现状态 + 残留 + AC12 文件入口差异）、**元数据表**（Status / Date / 关联 change / AC 映射 / 审稿报告 / 验收证据）、**§9 表下同步注**；并含**跨文件同步**（`ADR-design-009` 硬前置行 + 已知限制、`ADR-design-010` 三态表 + 已知限制两处、`design-e2e-stage-validation.md` **§3.6 + §4** 的「实现仍按降级口径」陈述）。
> **批次性质**：独立的 **Verification 同步批次**（**不重审** 2026-12-22 第 4 版修订决策、**不重开** 2026-12-23 转正批次的决策方向）。参照先例 `.rddf/reviews/ADR-design-008-acceptance-review.md`。
> **执行人**：architect session（主会话，接手自 builder 交接的 governance 项）。

## 一、范围与意图

### 范围（做什么 / 不做什么）

| 做 | 不做 |
|---|---|
| 按**当前实现 + 持久断言载体**逐条同步 AC1–AC13 复选框，并在每条内注明「✓ 落地」或「⚠ 部分 + 缺哪一句」 | 不改任何 AC 的**判据本体**（唯一例外见 §二 的 AC12 括注收窄，属**内部矛盾修正**） |
| 改写「已知限制 / 待夹具」措辞：区分「合成覆盖」与「真实台账取证」，写明 B2 / `snapshot_reanchored` 只到「契约面 + 内核签发面」、**缺生产编排接线**，并记录 AC12 文件入口的**判据 / 实现差异** | 不改决策方向（Status 仍 `Accepted`）、不新增 / 删除 AC、不改 §1–§8 的决策条款 |
| 同步**因实现落地而失效**的跨文件陈述（4 个文件、6 处） | 不动 ADR-010 的 **AC2 六条 / AC4 / AC8 / AC10 (i)(iii)** 的载体状态（无对应取证，保留原状）；ADR-010 的 **AC11 值层题扩域半边**因载体闭合**上移 `[已可判]`**（只改三态表事实状态，不勾 ADR-010 自身 AC、不改判据） |

### 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | 把 ADR-008 的 Verification 章从「**全部未勾**」同步为「**按当前实现逐条勾选**」，并把残留缺口逐条写明；**判定线的口径** = 「实现满足**且**有持久断言载体才算勾选」，并把「合成覆盖 ≠ 真实台账取证」写成文内显式口径，避免把合成夹具读成真实台账证据。范围边界 = **只同步状态与措辞，不改判据本体**（AC12 的括注收窄是唯一例外，且是修正内部矛盾）。 |
| 是否问用户 | **否** —— 交接的 governance 项已给定明确措辞要求（勾选口径、须注明的两点残留），无 ≥2 种合理解读。 |
| metis 是否先行 | **否** —— 意图已定，且歧义面（勾选口径）由本批次显式写成文内口径 + 本报告留证。 |
| oracle 判定行原文 | 第 1 轮：`判定: REJECT（AC6、AC12 存在超额勾选，且落地范围、提交溯源及跨文件同步尚未闭合；修正后再进入 critic）` —— 逐条处置见 §八。 |
| critic 判定行原文 | 见 §七。 |

## 二、本批唯一的判据文本改动（AC12 括注收窄）

**问题**：AC12 原句「全局输入不可用（无台账 / 无法重建事件快照图）⇒ I14 记 `skipped`」与**同一条后半句**（「快照图不可重建按事件粒度 ⇒ 不退化整体 skipped」）及 **§3 注**（「全局输入不可用 = 台账文件不存在 / 不可读」；事件粒度重建失败 = 无条件 FAIL）**自相矛盾**。

**处置**：按 **§3 注（BL-13/BL-17 已闭合口径）** 收窄括注为「台账文件不存在 / 不可读；「事件快照图不可重建」按**事件粒度** ⇒ FAIL，见本条后半句与 §3 注」；并给「重建义务生效前按 §6 整体 skipped」加注**历史口径**标记（该义务已随 `design-gate-machine` 于 2026-12-21 生效）。**不改**判据的行为要求，只消除自相矛盾。

⚠️ **收窄不掩盖未闭合子句**：文件入口子句（「台账文件不存在 / 不可读 ⇒ I14 记 `skipped`」）的**实现与断言仍未闭合**（见 §三 AC12 行 + §六），故 **AC12 不勾选**。

## 三、逐 AC 判定与证据（**勾选 8 / 13**）

> 判据来源 = `docs/adr/ADR-design-008-gate-disclosure.md` Verification 章 AC1–AC13（本文档即该 ADR 的判据真源）。
> 实现证据 = builder 提交的 6 份实现级验收报告（见下「证据来源」）；回归数 = 本批实测。

| AC | 勾选 | 实现落点 | 持久断言载体（测试名） | 提交 / 报告 |
|---|---|---|---|---|
| **AC1** | ✅ | `gate_predicates.py::_gate_decision_field_violations`（六字段 + `render_ref` ⇒ `render_hash`） | `test_i14_gate_decision_missing_required_field_fails`、`test_i14_render_ref_requires_render_hash` | `5f9be37` / `adr-008-ac13-fieldcheck-verify.md` |
| **AC2** | ❌ | `evaluate_i14` 集合双向相等（`I14_DISCLOSURE_MISMATCH`）+ `covers[]` 比对（`I14_COVERS_MISMATCH`） | 有：漏披露、`covers[]` 不一致；**缺**：「多披露 / 未知 choice」直测 | 实现早于本批（change 级）；缺直测项见转正报告「建议（测试证据证明力）」 |
| **AC3** | ✅（合成覆盖） | `verdict()` first-match（`soft_disclose`） | `AC3AC4FixturesTest::test_ac3_soft_disclose_verdict_and_i13_pass` | `1e51faa` / `adr-008-ac12-fixtures-verify.md` |
| **AC4** | ✅（合成覆盖） | `verdict()` EXT 优先 + I13 `basis` 准入 | `AC3AC4FixturesTest::test_ac4_ext_supported_blocked_disclose_and_i13_fails` | `1e51faa` / 同上 |
| **AC5** | ✅ | `evaluate_i14` 价值层题文本逐字比对 ⇒ `I14_TEXT_MISMATCH` | `test_i14_text_mismatch_fails` | `f30ef4f` / `adr-008-i14-gaps-verify.md` |
| **AC6** | ❌ | I14 按 `info_snapshot_hash` 定位事件 + 跨闸归属（机制层） | 有（**合成**）：`AC6CrossGateBindingTest::test_c002_satisfied_by_g1_event_g2_event_does_not_own_it`（含反例）；**缺**：判据指定的 `case` C-002／`GATE1` 专项断言（合成夹具未装载 `case/graph.json`，其合成 C-002 不带 `deadline_stage=\"GATE1\"`） | `1e51faa` / `adr-008-ac12-fixtures-verify.md` |
| **AC7** | ❌ | `snapshot_change_plan` / `record_snapshot_change`（reanchor / rev+1 + P10 重指）、`GateMachine.record_snapshot_reanchored` | 有：`SnapshotReanchorWiringTest`（7 条）；**缺**：「两次求值主等式」、「改未选选项 / `support ↔ neutral` 不触发 rev」 | `fee894c` / `adr-008-b2-repoint-reanchor-verify.md` |
| **AC8** | ❌ | `E_unselect` 快照图口径（D24） | 有：`test_d24_snapshot_eval_unchanged_after_rejected_in`；**缺**：reopen 完整轨迹直测 | 既有（`test_gate_snapshot.py`） |
| **AC9** | ✅ | 零新增面 | `sha256sum -c compiler/fixtures/SHA256SUMS` → **7/7 OK**；`git diff --name-only f30ef4f~1 fee894c` 无 schema 文件；`render_layout.json` = §8 声明式布局数据（非 schema）；渲染缓存落已登记 `diagnostics/renders/` 子路径 | 本批复核 |
| **AC10** | ✅ | `compiler/kernel/render.py`（词汇中立）+ `compiler/domains/design/render_layout.json` + `diagnostics/renders/` 缓存 | `compiler/tests/test_render.py`（AST 扫描守卫 + 反例自检、缓存手改/缺失/hash 不符只令缓存作废）、`design/tests/test_disclosure_render.py` | `fb66a2d` / `adr-008-ac10-ac11-verify.md` |
| **AC11** | ✅ | `evaluate_i14` 按 P3 重算比对 `disclosed[].verdict` ⇒ `I14_VERDICT_MISMATCH` | `AC11VerdictConsumptionTest`（6 条）、`test_p3_verdict_first_match` | `fb66a2d` / 同上 |
| **AC12** | ❌ | 缺失语义优先级（`skipped` vs FAIL）+ 事件粒度重建失败 FAIL | 有（**合成矩阵**）：`AC12MissingSemanticsMatrixTest`（值层题 / 架构题各 `subTest` 双跑；缺字段 / 空串 / 悬空 hash / 事件存在但快照图不可重建 / `chosen` 零命中 / 双命中 / `pending` 对照 / `events=None`·`[]` ⇒ `skipped`）；② `chosen` 唯一命中（`I14_CHOSEN_NOT_UNIQUE`）；**缺**：**文件入口子句**（「台账文件不存在 / 不可读 ⇒ I14 记 `skipped`」）—— **实测**（§五）：文件**缺失** ⇒ G1 / G2 抛 `FileNotFoundError`、S7 结构化 FAIL `EVENTS_FILE_MISSING`；文件**为空 / 截断** ⇒ I14 记 `skipped`（与判据一致）⇒ **仅「文件缺失」分支未对齐** | `1e51faa` / `adr-008-ac12-fixtures-verify.md`；② `f30ef4f` |
| **AC13** | ✅ | `evaluate_i12` 遍历**全部 CHOICE**（不以架构题 `hits` 作总开关）；`proxy_note` id 引用子句仍限 P7 | `AC13ValueLevelShapeTest`（7 条） | `5f9be37` / `adr-008-ac13-fieldcheck-verify.md` |

**未勾选的 5 条（AC2 / AC6 / AC7 / AC8 / AC12）**：缺口性质分两类 —— ① **缺持久断言载体**（AC2 / AC6 / AC7 / AC8）；② **判据子句与实现未对齐**（AC12 文件入口）。两类都在 ADR 各条内写明缺哪一句。

**后续补测要求（留给补测批次）**：AC6 的专项断言（绑定 `case` C-002／`GATE1`）反例应**明确断言 `I14_DISCLOSURE_MISMATCH`**，不得接受 `I14_COVERS_MISMATCH` 作为替代红因 —— 当前 `test_gate_predicates.py:1044-1049` 的二选一断言可能因错误原因变绿。

## 四、跨文件同步（因实现落地而失效的陈述）

| 文件 | 位置 | 原陈述 | 改后 |
|---|---|---|---|
| `ADR-design-009-g2-gate.md` | 元数据「硬前置」行 | 「当前实现仍按降级口径只验 `info_snapshot_hash` 非空且等于 `snapshot_hash` —— 放宽属后续 builder 实现」 | 已按正式口径落地（`disclosed[]` 四元组与**事件快照图**上的 `E_disclose` 期望集相等 ⇒ `G2_COND6_B`），降级形态已被替换（`1a00271`） |
| `ADR-design-009-g2-gate.md` | 已知限制 | 同上降级口径陈述 | 同上 |
| `ADR-design-010-selection-carrier.md` | 三态表 `[已可判]` / `[待实现:design-gate-machine]` | 「AC11 的值层题扩域半边 … 现无持久载体 … 运行时只在 `len(hits)==1` 的架构题分支执行⑦⑧ ⇒ 无架构题即 skipped」；ADR-008 AC13「持久断言载体」列为无 | **上移 `[已可判]`**：载体 = `AC13ValueLevelShapeTest`（值层题正例 + 定向反例，红因 `I12_SHAPE` / `I12_SUBJECT`），运行时 `evaluate_i12` 遍历全部 CHOICE（仅 P7 追加 `proxy_note` id 引用子句）；ADR-010 **自身** AC（AC2 六条 / AC4 / AC8 / AC10 (i)(iii)）**不动**（无对应取证） |
| `ADR-design-010-selection-carrier.md` | 已知限制（实现缺口条） | 「实现仍有缺口（字段强校验 / I14 `unselectable[]` / 文本保真 / 值层题判据等）」 | 已补齐；剩余缺口 = 真实台账轨迹 + B2 / `snapshot_reanchored` 缺生产编排接线 |
| `ADR-design-010-selection-carrier.md` | 已知限制（BL-13 条） | 「剩余缺口 = AC12 的合成反例矩阵与 ② `chosen` 唯一命中未落」 | 二者已落地；剩余缺口 = AC12 的**文件入口子句** + 台账侧无真实 `events.jsonl` 轨迹 |
| `design-e2e-stage-validation.md` | **§3.6**「知情」的机判落点、**§4** 条件 6 行 | 「当前实现仍按上述等式做降级校验（放宽属后续 builder 实现）」；「008 未转 `Accepted` 前按降级口径验 …」 | §3.6 改为「已按正式口径判 (b)（`G2_COND6_B`）」；§4 删除历史括注（状态描述由 §3.6 单点承担） |

## 五、验证（本批实测）

| 项 | 结果 |
|---|---|
| `workflow-transformer/design/tests` | **436 passed / 46 subtests passed**（`python3 -m pytest workflow-transformer/design/tests -q`） |
| `compiler/tests` | **447 passed / 2 subtests passed / 2 failed** —— 两项失败均为**已知非本批**：① `live_e2e_test::test_real_llm_run_end_to_end`（缺 `E2E_LLM_*` 环境变量 ⇒ fail 不 skip；带真实 provider 运行则通过，见 `de49a13`）；② `test_landing_order::test_every_delivery_commit_has_exact_machine_change_set`（历史提交 `f5ede24` 混入 `.rddf/improvement-suggestions.md`，属治理项，另案处理） |
| `sha256sum -c compiler/fixtures/SHA256SUMS` | **7/7 OK**（五份 `graph.json` + 两份 `graph.schema.json` 字节未变 ⇒ AC9） |
| 守卫 `test_predicate_source` / `test_single_impl` / `test_data_ownership` | **63 passed**（文档改动后复跑） |
| **AC12 文件入口实测**（critic 建议的验收场景；脚本见下） | `validate_stage` × 台账文件 **缺失 / 为空 / 截断** × **G1 / G2 / S7**：<br>· **缺失** ⇒ G1 / G2 抛 `FileNotFoundError`（不落 I14 `skipped`）；S7 ⇒ 结构化 FAIL `EVENTS_FILE_MISSING`、`releasable=false`<br>· **为空 / 截断** ⇒ 解析为「无事件」（截断只产 warning）⇒ I14 记 `skipped`（`no_events_ledger`）⇒ **与判据一致**<br>⇒ 差异**仅在「文件缺失」分支**（实现更严），已按实测写入 ADR「已知限制」 |
| 文档改动范围 | `docs/adr/ADR-design-008-gate-disclosure.md`、`docs/adr/ADR-design-009-g2-gate.md`、`docs/adr/ADR-design-010-selection-carrier.md`、`docs/architecture/design-e2e-stage-validation.md` + 本报告 |

## 六、遗留（本批未做）

- **真实台账轨迹（`events.jsonl`）仍缺** ⇒ AC3 / AC4 的**真实台账取证**未完成（合成覆盖已记入 ADR）。
- **§1 B2-重指 / §5 `snapshot_reanchored` 的生产编排接线**：本仓无生产 `gate_decision` 签发 / 编排入口 ⇒ 已交付签发方契约面 + 内核签发面，**调用方接入仍缺**（⇒ builder 任务的触发条件未成立）。
- **5 条未勾判据的缺口**（见 §三）：AC2 多披露直测、AC6 `case` C-002／GATE1 专项断言、AC7 两次求值主等式与未选选项不触发 rev、AC8 reopen 完整轨迹、AC12 文件入口子句。
- **AC12 判据 / 实现差异**（文件级不可用的处理口径）：S7 返回结构化 FAIL、G1 / G2 抛异常，判据写的是「I14 整体记 `skipped`」⇒ **口径统一另立批次**（本批只记录，不裁决）。
- **治理面（非本角色写集）**：`.rddf/roadmap.md` 等 planner 写集内的 008 状态陈述、BL-19 / BL-20 推进、`test_landing_order` 历史脏提交（`f5ede24`）处置策略 —— 属 planner / owner，未在本批处理。

## 七、审稿链

| 轮次 | 审查者 | 判定 | 处置 |
|---|---|---|---|
| 第 1 轮 | oracle（其他审查域 / arch 档对象） | `REJECT`（AC6 / AC12 超额勾选 + 落地范围 / 提交溯源 / 跨文件同步未闭合） | 逐条闭合见 §八（5 项全部已改） |
| 第 1 轮 | critic（arch 档） | **`APPROVE`** · `mergeable: yes` · `scope_exceeded: false` · **零 BLOCKER**（2 SHOULD_FIX + 2 NITS 已全部闭合，见 §八） | 逐条处置见 §八 |

## 八、审稿逐条处置

### oracle 第 1 轮（`REJECT`）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **BLOCKER（勾选超额）** | **AC6 不应勾选**：判据特指 `case` 的 C-002（`deadline_stage=\"GATE1\"`），合成夹具未装载 `case/graph.json`、合成 C-002 不带该字段 ⇒ `[x]` 与同条「五份主夹具侧未取证」自相矛盾 | **已改**：AC6 → `[ ]`，写明「跨闸绑定机制已由合成夹具覆盖；判据指定的 `case` C-002／`GATE1` 结构未取证 + 真实台账轨迹缺」 | ADR-008 Verification AC6；本报告 §三 |
| **BLOCKER（勾选超额）** | **AC12 不应勾选**：文件入口子句（台账文件不存在 / 不可读 ⇒ I14 `skipped`）无对应直测（现有只传 `None` / `[]`），且文件缺失时实际返回 `EVENTS_*` 结构化 FAIL | **已改**：AC12 → `[ ]`，写明「谓词级直测已覆盖；文件入口子句未闭合」；并在「已知限制」新增一条记录该差异（判据写 `skipped`；实现：**文件缺失** ⇒ G1 / G2 抛 `FileNotFoundError`、S7 结构化 FAIL `EVENTS_FILE_MISSING`；**文件为空 / 截断** ⇒ I14 `skipped`，与判据一致 —— 后半句经 critic 建议的实测场景补证，见 §五） | ADR-008 Verification AC12 + 已知限制新增条；本报告 §三 / §五 / §六 |
| **建议（口径表述）** | 勾选口径里 `[ ]` 的定义仍断言「实现已满足」，与 AC12 情形不符 | **已改**：`[ ]` = 「**尚未同时证明「全部子句的实现满足」与「持久断言载体」**」 | ADR-008 Verification 勾选口径块 |
| **建议（计数联动）** | Status 行的勾选计数与未勾清单需随之更新 | **已改**：Status 行改「勾选 **8/13**（AC2 / AC6 / AC7 / AC8 / AC12 仍未勾）」；「已知限制」的未勾清单由 3 条改 5 条并逐条写缺口 | ADR-008 元数据 Status 行 + 已知限制 |
| **BLOCKER（宣称过满）** | 「转正清单已全部落地」与同条承认的「生产编排接线仍缺」矛盾 | **已改**：改为「**除 §1 B2-重指 / §5 `snapshot_reanchored` 的生产编排接线外，本仓可落地实现与合成夹具已补齐**」+「判据覆盖状态以 Verification 章为准（本批勾选 8/13）」 | ADR-008 Status 行 + 已知限制 |
| **BLOCKER（溯源缺失）** | 漏列实现提交 `f30ef4f`（I14② / AC5 / `unselectable[]` 缺口实现） | **已改**：元数据「关联 change」行改为 **6 个提交**（`f30ef4f` / `5f9be37` / `1a00271` / `fb66a2d` / `1e51faa` / `fee894c`）；本报告 AC5 行补 `f30ef4f`、AC9 的 diff 起点改 `f30ef4f~1` | ADR-008 元数据；本报告 §三 |
| **BLOCKER（跨文件同步不全）** | `design-e2e-stage-validation.md:118` 仍留「008 未转 Accepted 前按降级口径」括注 | **已改**：该括注删除（状态描述由 §3.6 单点承担）；§9 表下同步注与本报告的同步范围补记为「**§3.6 + §4**」 | stage-validation §4；ADR-008 §9 表下注；本报告 §四 |
| **建议（保留项）** | AC3 / AC4 保持勾选、AC12 括注收窄不越权、ADR-010 三态上移可保留、ADR-009 两处与 stage-validation §3.6 同步成立 | **采纳并保留**：AC3 / AC4 维持 `[x]`；括注收窄保留（§二）；ADR-010 `[已可判]` 上移保留；ADR-009 两处保留 | 本报告 §一 / §二 / §三 / §四 |
| **低影响（留给补测批次）** | AC6 专项测试的反例须断言 `I14_DISCLOSURE_MISMATCH`，不得接受 `I14_COVERS_MISMATCH` 作替代红因 | **已记录**（本批只写文档，不改测试）：列入 §六遗留 | 本报告 §三 尾注 / §六 |

### critic 第 1 轮（`APPROVE` · 零 BLOCKER）· 逐条处置

> 复审范围限定：**① oracle 第 1 轮 BLOCKER 是否闭合；② 本 diff 是否引入新 BLOCKER**（critic 明示未重审 oracle 未提的部分）。critic 实核结论：8 项 BLOCKER 级 finding 全部闭合；本 diff 未引入新 BLOCKER（AC12 收窄与 §3 自洽、「已按正式口径」与 `gate_predicates.py:874-892` 一致、ADR-010 上移与 `evaluate_i12`（:526-553）+ `AC13ValueLevelShapeTest`（:599-637）一致、AC12 差异描述与 `validate.py:632-641/643` 一致、`raw_dir` 接通陈述与 `validate.py:627-628/656/667/694/702` 一致、AC9 引用 §8 有效）。

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **SHOULD_FIX-1** | `ADR-design-010` `[待实现:design-gate-machine]` 行尾注「本文 AC 的载体核验不在 ADR-008 同步批次范围内」与同表「AC11 值层题半边上移」在字面上冲突（读者无法判断「本文 AC」是否含 AC11） | **已改**：尾注改为**显式枚举式**「AC2 六条 / AC4 / AC8 / AC10 (i)(iii) 保留原状；AC11 的值层题扩域半边已上移 `[已可判]`（见上行）」；本报告 §一「不做」列同步改为同款措辞 | ADR-010 三态表；本报告 §一 |
| **SHOULD_FIX-2** | 本报告 §七 审稿链表 critic 行写「见 §八」⇒ 指针成环（critic 轮无独立 finding 表） | **已改**：§七 填入 critic 判定行原文（`APPROVE` / `mergeable: yes` / `scope_exceeded: false` / 零 BLOCKER），§八 补 critic 轮独立条目表（本表） | 本报告 §七 / §八 |
| **NITS-1** | 已知限制首条的禁令由旧文「不得计入已通过」收窄为「不得把『真实台账轨迹已验证』计入任何结论」，可能被读成口径放宽 | **已改**：该句内补半句「『已通过』的现行口径见 Verification 章勾选口径」，并保留 v1/v2 超额宣称的历史注 | ADR-008 已知限制首条 |
| **NITS-2** | AC3 的 ✓ 注写「覆盖完整闭环」，易被读成「闭环 = 全判据已验」 | **已改**：限定为「覆盖 **verdict 判定路径的完整闭环**」，与同句 ⚠ 残留半句措辞对齐 | ADR-008 Verification AC3 |
| **验证建议（已执行）** | critic 建议为 AC12 差异条补场景验证：构造缺失 / 损坏 `events.jsonl` 分别调 `validate_stage('G1'/'G2'/'S7')`，确认与「已知限制」描述一致 | **已执行**（§五）：实测显示差异**仅在「文件缺失」分支**（G1/G2 抛 `FileNotFoundError`、S7 `EVENTS_FILE_MISSING` + `releasable=false`）；**文件为空 / 截断** ⇒ 解析为「无事件」⇒ I14 `skipped` ⇒ **与判据一致**（oracle 描述中「S7 遇损坏亦返回结构化 FAIL」经实测**不成立**）⇒ ADR 与本报告的差异描述已按实测校正 | ADR-008 Verification AC12 + 已知限制差异条；本报告 §三 / §五 |
