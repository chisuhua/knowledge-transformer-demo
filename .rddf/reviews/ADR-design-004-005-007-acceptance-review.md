# ADR-design-004 / 005 / 007 · 转正批次（关联 change 回填 + Status→Accepted）· 审稿报告

> **对象**：`docs/adr/ADR-design-004-created-at-normalization.md`、`ADR-design-005-handoff-s7-gate.md`、`ADR-design-007-doc-output-namespace.md` 的**元数据表**（Status / 关联 change / AC 映射 / 审稿报告 / 验收证据）。决策正文、选项对比表、后果章、Verification 判据文本均未动。
> **批次性质**：独立的转正批次（不重审已闭合的起草决策）。
> **审稿链**：oracle 第 1 轮（`REJECT`，ADR-007 1 BLOCKER + 004/005 SHOULD_FIX）→ 逐条修 → oracle 复审 `APPROVE`（BLOCKER-1 闭合，无新 BLOCKER）→ critic 第 1 轮（arch 档，`APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: false` / BLOCKER 零）→ SHOULD_FIX 落地。
> **落盘状态**：工作树未提交（待 commit；与三份 ADR 改动同一提交）。

## 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | 三份 ADR 于 2026-12-21 起草并完成起草审稿（均已零 BLOCKER 闭合），但元数据仍停在 `Status=Proposed` 与 `backlog` 占位。本批执行「关联 change 回填 + Status→Accepted」：007 指向已归档 change `design-doc-projection` 并做 AC 实质映射；004 保持已登记 `backlog: design-e2e-flow`（未立项）；005 厘清为「无独立实施 change」；三份走 oracle→critic 双审。范围 = 仅元数据表行。 |
| 是否问用户 | **否** —— 意图来源 = 旧会话 handoff 的 `governance_tasks[0]`，其中明确记录用户已选「**启动 task 2（ADR 级双审）**」；本会话按交接继续执行，无二义性。 |
| metis 是否先行 | **否** —— 意图已定；可枚举的边界项（映射是否 1:1 / 005 登记形态 / 004 未立项是否可转正 / 垂直切片判据是否全局）作为 focus 交 oracle 对抗式判定，oracle 已逐条给出裁定。 |
| oracle 判定行原文 | 第 1 轮 `判定: REJECT`（逐份：ADR-004 = APPROVE；ADR-005 = APPROVE；ADR-007 = REJECT）；复审 `判定: APPROVE（BLOCKER-1 闭合，复审通过）` |
| critic 判定行原文 | `APPROVE_WITH_CONDITIONS` · `mergeable: yes` · `scope_exceeded: false` · **BLOCKER 零** |

## oracle 第 1 轮（REJECT）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **BLOCKER-1**（ADR-007） | AC 映射行自相矛盾（把 change AC6/7/8 列入映射却又称「change 额外 AC6/AC7/AC8/AC9 不映射」）+ 漏项（本文 AC2 需 change AC1，本文 AC7 需 change AC1） | **已修**：映射改为 `AC1→AC1+AC2+AC7；AC2→AC1+AC3+AC4；AC3→AC3（错误码/退出码断言另见 change AC7）；AC4→AC2+AC8；AC5→AC5+AC3；AC6→AC1+AC4+AC5；AC7→AC1+AC3；AC8→AC4+AC2+AC6`；尾注改「change AC6/AC7/AC8 **仅部分子句**参与上述映射，其余子句与 AC9 属实现级契约，不映射本文 Verification」；验收证据行标明「**change 级** AC1–AC9 = 9/9 pass，非本文 Verification AC1–AC8 已全勾选」 | `ADR-design-007` 元数据 |
| SHOULD_FIX（ADR-005） | 不可把 `test_regression.py::Contract` 描述成 J1–J7 全子句齐全；AC1–AC5 证据覆盖与缺口须逐条写入转正报告 | **已修**：关联 change 行收紧为 `test_regression.py::Contract`（J1–J7 部分子句）；下方「ADR-005 验证证据矩阵」逐条登记缺口 | 本报告 + `ADR-design-005` 元数据 |
| SHOULD_FIX（ADR-004） | 报告须显式写明 AC1–AC7 未实施/未勾选；引用 AC8 修订审稿报告作为原 critic BLOCKER 后续闭合证据 | **已修**：ADR-004 Status 行加「Verification AC1–AC7 尚未实施/未勾选（Accepted = 决策生效）」；审稿报告行加「后续闭合：`.rddf/reviews/ADR-design-011-ac8-revision-review.md`」 | `ADR-design-004` 元数据 + 本报告 |
| NITS | change verify 报告「治理目录前后快照逐字节一致」的措辞大于底层断言（`mtime_ns+size`）；roadmap/improvement 仍写 Proposed | **已采纳**：本报告写「快照一致」不放大原文；planner 同步列为遗留移交项 | 本报告「遗留」 |

## oracle 复审（只验闭合）

`判定: APPROVE（BLOCKER-1 闭合，复审通过）` —— 自相矛盾消除、AC2/AC7 漏项补齐、验收证据标明 change 级；未引入新 BLOCKER。

## critic 第 1 轮（arch 档 · APPROVE_WITH_CONDITIONS · BLOCKER 零）· 逐条处置

**逐份判定**：ADR-004 转正成立；ADR-005 转正成立；ADR-007 转正成立。三份均不与 ADR-001 自指的「真实模型垂直切片」签批判据冲突（ADR-011:7 / ADR-010:202 / roadmap:153 先例：该条为 ADR-001 自身判据、非全局规则）。

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| SHOULD_FIX | 三份 Status/审稿报告行引用了尚不存在的本报告，并断言双审成立；必须与本批 ADR 改动**同一提交**落盘（含 critic 结论与逐份判定） | **已闭环**：本报告随本批提交落盘；critic 结论为 APPROVE_WITH_CONDITIONS（非 REJECT），无需回退 Status | 本报告 + 提交 |
| SHOULD_FIX | ADR-005 缺与 ADR-004 同形的「尚未实施/未勾选（Accepted = 决策生效）」声明，易被读成 AC1–AC5 已被既有产物满足 | **已修**：ADR-005 Status 行补「**Verification AC1–AC5 尚未实施/未勾选（Accepted = 决策生效）**」；AC 映射行补「AC1–AC5 未全验/未勾选，证据覆盖与缺口逐条见转正报告」 | `ADR-design-005` 元数据 |
| SHOULD_FIX | planner 入口文件状态 token 残留（`.rddf/roadmap.md:149` / `.rddf/improvements/design-e2e-flow.md:36-38,55` 仍写 Proposed / 007 未立项）；非本批写集 ⇒ 记 backlog 并于报告遗留段移交 | **已登记**（见下方「遗留」；本轮不改，architect 写集外） | 本报告「遗留」 |
| NITS | Status 单行承载整条起草审稿史（全仓既有惯例，继承非引入） | 保留 | — |
| NITS | `ADR-design-004:80` 风险条「（004 未决口径不变）」在 Accepted 后措辞略旧 | **记录**，实质不变（未落地 ⇒ 仍不可声称逐字节），落地 change 时顺手改 | 遗留 |
| NITS | `ADR-design-007:12` AC3 可加注「错误码/退出码断言另见 change AC7」 | **已采纳** | `ADR-design-007` 元数据 |

## ADR-007 AC 实质映射（AC1–AC8 ↔ change Acceptance AC1–AC9，非 1:1）

| ADR-007 AC | 映射 change AC | 核对依据 |
|---|---|---|
| AC1 输出根与最终路径预检 | AC1 + AC2 + AC7 | change AC1 默认根正例；AC2 禁写 6 场景（含符号链接 / `./docs/../docs/adr`）零写出；AC7 错误码断言 |
| AC2 项目/域隔离 | AC1 + AC3 + AC4 | AC1 路径布局；AC3 `project_key` 哈希段与边界；AC4 身份冲突 / 批内碰撞 / 零部分写出 |
| AC3 编号 | AC3（错误码断言另见 change AC7） | change AC3 行内列明 `<nnn>` / `INVALID_ADR_ID` / `INVALID_CATEGORY` / 路径段 |
| AC4 治理目录零写入 | AC2 + AC8 | AC2 治理目录前后快照一致；AC8 `docs/adr` `docs/architecture` 零 diff |
| AC5 漂移检测 | AC5 + AC3 | AC5 漂移四类 + 退出码 + 写后归零；AC3 期望集排除 proposed/未过 G2 |
| AC6 生成物标记与冲突身份 | AC1 + AC4 + AC5 | AC1 frontmatter 键；AC4 身份不符/无标记 ⇒ `OUTPUT_CONFLICT`；AC5 无标记冲突退出 2 |
| AC7 交付集（A9） | AC1 + AC3 | AC1 每个交付 ADR 一份；AC3 proposed/未过 G2 过滤、superseded、0/全 proposed、`MISSING_G2_EVIDENCE` |
| AC8 写入原子性 | AC4 + AC2 + AC6 | AC4 同批第二个冲突 ⇒ 第一个不写、staging 无半截；AC2/AC6 预检失败零写出 |

- **change 额外 AC**：AC6/AC7/AC8 仅部分子句参与上述映射（AC6 的预测校验/内容保真主体、AC7 的错误契约当事、AC8 的守卫回归主体），其余子句与 AC9（遗留清扫）属实现级契约，不映射本文 Verification。
- **结论边界**：`.rddf/reviews/design-doc-projection-verify.md` 的 **9/9 pass 是 change 级 AC** 的验收结论，不等于本文 Verification AC1–AC8 已全部勾选；本文复选框保持未勾。
- 关联 change 已归档：`openspec/changes/archive/2026-12-22-design-doc-projection/`（实现提交 `9310093`，归档提交 `3763cc3`）。

## ADR-005 验证证据矩阵（AC1–AC5；均为结构证据/部分子句，未全验）

| AC | 实际支撑 | 缺口（登记，本轮不补） |
|---|---|---|
| AC1（无 handoff 隔离目录正例） | `validate_stage("S7")` 无 handoff 入参、S7 路径不读 `handoff.json`（结构证据） | **无**「复制到无 `handoff.json` 隔离目录 ⇒ `releasable=true`」专项正例（现测试用含 handoff 的 `sample/`） |
| AC2（S7 报告/`release_gate.blockers` 无 J1–J7 code） | `check_e2e.py` 无 handoff 调用；`release_gate.py` 无 J code | 无逐 code 断言专项测试（结构证据） |
| AC3（`check_handoff.py` J1–J7 逐项反例） | `test_regression.py::Contract` 覆盖 J1/J3/J5/J6 等及 J2/J4/J7 部分 | 缺 J2 第二子句、J4 无 accepted ADR / 里程碑不一致、J7 经完整 `check()` 路径的反例 |
| AC4（文档同步） | `design-e2e-stage-validation.md:27,29`、`design-e2e-projections.md:20,83`、ADR-001 已同步（本批前落盘） | 无 |
| AC5（`check_e2e` 不调 `check_handoff`；harness 保留独立校验） | `check_e2e.py` 无 handoff 调用；`examples/design-e2e/harness.py:869-876` 保留 `check_handoff.py` 独立调用 | 缺无 handoff 隔离目录下 `check_e2e` exit 0 的专项正例 |

- 台账同步（决策 5 的 planner 同批项）已由 `ecb5a95` 落盘（`.rddf/improvements/design-e2e-flow.md:37`、`.rddf/roadmap.md:149`）。
- ADR-005 的 Verification 复选框保持未勾；若未来要勾选，需另立 test-only 小批次补上述缺口（不属本批）。

## ADR-004 转正边界

- 四要素齐；起草审稿闭合（oracle 复审 APPROVE；critic 第 2 轮 APPROVE，无 BLOCKER）；原 critic BLOCKER（与 ADR-011 AC8 互斥）后续闭合见 `.rddf/reviews/ADR-design-011-ac8-revision-review.md`（用户批准 + 落盘 `3d91d15`）。
- 关联 change `backlog: design-e2e-flow` **已登记**（`.rddf/improvements/design-e2e-flow.md` 存在）但**未立项** ⇒ AC 映射当前无 change AC 可映射，立项后回填。
- **Accepted = 决策生效**：Verification AC1–AC7 尚未实施、未勾选（复选框保持未勾）。

## 验证

| 项 | 结果 |
|---|---|
| 守卫 `test_single_impl` / `test_predicate_source` / `test_landing_order` | **87 OK**（`docs/**/*.md` 受守卫扫描；改动后已跑） |
| 改动范围 | 仅三份 ADR 元数据表行 + 本报告；决策正文/选项表/后果章/Verification 判据文本零改动 |
| 关联证据真实性 | 归档包、`9310093` / `3763cc3` / `bae0771` / `ecb5a95`、verify 报告、`check_e2e.py` 无 handoff 调用、`harness.py:869-876`、`test_regression.py::Contract` 均已核 |
| 提交形态 | 三份 ADR 与本报告同一提交（critic 条件 1） |

## 遗留（移交项，本轮不做）

- **planner 同步（architect 写集外）**：`.rddf/roadmap.md:149` 与 `.rddf/improvements/design-e2e-flow.md:36-38,55` 仍写 `Proposed` / 007 未立项 ⇒ 本批提交后形成「ADR=Accepted vs 入口文件=Proposed」跨文件矛盾，须 planner 尽快同步（按 ADR-011 SF1 先例：只在 ADR 内写不算生效）。
- **ADR-004 落地**：`backlog: design-e2e-flow` 的落地 change 尚未立项（重投影交付包等，见 decision 7）；立项后回填 AC 映射。
- **ADR-005 验证缺口**：AC1/AC5 隔离正例、AC3 四个缺失反例子句 —— 如需勾选 Verification，另立 test-only 小批次。
- **ADR-004 风险条措辞**：`:80`「（004 未决口径不变）」在 Accepted 后略旧，落地 change 时顺手改。
- **ADR-012 三处文本漂移**（`§5 第 5 步「55 份」` / 后果风险 / handoff 无 owner）—— 仍挂 BL-7（owner=architect，ADR-012 下次修订时改），本轮不动。
- **handoff 的 `tasks[]`（6 个历史未跟踪遗留）** —— 属既有未跟踪文件，需用户单独裁决是否收敛，本轮未动。
