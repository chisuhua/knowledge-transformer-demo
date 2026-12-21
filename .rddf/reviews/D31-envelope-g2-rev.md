# D31 审稿报告 · 信封 `g2_rev` 条件字段与信封字段集冻结冲突裁决

## 意图检查点

- 意图来源：用户 2026-12-21 口令「切 architect 角色对该冲突作裁决」—— 解决 `ADR-design-001` 约束 3 / `ADR-design-002` / `ADR-compiler-001` / `design-e2e-patch-protocol.md` §1 的「`RolePatchEnvelope` 字段集冻结（12 项，不增删）」与 `ADR-design-010` §6（Accepted）「提交批含 `relaxes` ⇒ 信封必须携带 `g2_rev` 引用」之间的冲突。
- 范围边界：只裁决信封键集/契约与文档同步（不改 ADR Status、不改 graph schema、不动 kernel、不改 I13 判定链）；目标是让 `design-s7-release-gate`（S7 接线 change）的 D2「信封 `g2_rev` 生产侧强制」可立项实施。
- 审查域：其他审查（项目内 `docs/adr` + `docs/architecture`）。

## oracle 第 1 轮（审查模式）

session `ses_d69419d06ffeF95RnoyDP8K20a` — 判定：`REJECT`（方向 A 成立，但 4 项 must-fix 缺口）：
1. 「冻结基础 12 项，条件字段不算增删」会打开加字段的口子 ⇒ 必须**封闭并集** 13 键封顶（无 `relaxes` 禁带 `g2_rev`；未知顶层键拒；保留 `backend` / `prompt_ref` 禁令）。
2. 未定写入者与代次来源 ⇒ `g2_rev` 只能 runner 从台账有效 `gate_decision(gate=G2)` 代次回填；无有效 G2 事件 fail-closed 拒批；模型自报不采信；缺代次/回填失败**不回喂 K3**。
3. 「较晚」论据失实 ⇒ D31 理由改以「ADR-010 已 Accepted + `relaxes` 边 schema 无引用字段 + I13 仅 S7 激活需 S5 提交期阻断」；`harness.py` 接线点钉在 `_run_phase`；`patch_applied` 不追加 `g2_rev` 并登记已知缺口；声称口径限定为「仓内唯一真实 LLM patch 提交通路」。
4. 同批同步面遗漏（含 `knowledge-e2e-patch-protocol.md` 与 ADR-010 指针）。

## oracle 复审（只验闭合）

session `ses_d69419d06ffeF95RnoyDP8K20a` — 判定：`APPROVE`。4 项 must-fix 全部闭合，无未闭合项。

## critic（arch 档，1 轮）

session `ses_d693a47faffeBUvW42HIdMakY5` — **APPROVE_WITH_CONDITIONS**（`mergeable: yes`，`scope_exceeded: true`，无 BLOCKER）。

SHOULD_FIX 处置（本轮已就地采纳，无 BLOCKER 故不触发复审）：
- **S1（代次取值字段）**：D31 ② / patch 协议 §1/§2/§4 写死「代次 = 有效 `gate_decision(gate=G2)` 事件的 `rev`」；删除 §4 `gate_decision` 示例残留的 `"g2_rev":2`。
- **S2（模型自报 vs 禁带两种读法）**：钉死为——模型原始 JSON 的自报值由 runner 在解析处**剥离**（不构成违反）；「禁止携带（带即拒）」只约束 **runner 组装的最终信封**。
- **S3（新增阻断点缺回退去向）**：D31 ③ / patch 协议 §4 补「回退去向 = 按 `ADR-design-009` 决策三 reopen 序列回 G2 取得有效 `gate_decision` 后再提交（不消耗 K3 额度）」。
- **S4（声称口径提前 + 真实通路恒拒）**：改为条件式「**当前不声称已强制**；待 `design-s7-release-gate` 实施完成后、且仅在存在有效 G2 事件的 run 上可声称已接线强制」；登记已知缺口「`examples/design-e2e` 现状无 G1/G2 阶段 ⇒ 接线后真实通路退化为恒拒，正例仅合成台账单测可达」。
- **S5（被校验对象与纯函数契约）**：写死「被校验对象 = runner 组装的最终信封；域侧纯函数入参 `(envelope, ops, current_g2_rev|None)`、输出 `{code, stage, role, offending_op, reason}`；`g2_rev` 须等于当前有效 G2 代次」。
- **S6（与 ADR-design-011 §1 的目录边界）**：D31 归属列补 `ADR-design-011` §1，并登记为**局部偏离**（信封类型/键集规则属通用协议；`relaxes` 触发与 `g2_rev` 取值含 design 域语义，kernel 无 design 词汇守卫禁止写 `relaxes`）。
- **S7（代价未进后果章 / 无回滚路径）**：`ADR-design-001` §后果/代价 的负面/风险各补一行（`g2_rev` 条件键 + 审计值缺口 / 回滚路径 = 撤回条件键回到 12 项封闭集，代价 = ADR-010 §6 失协议级载体）。
- NITS（`ADR-design-002` 行号偏 2 行；D31 补记被否决的「批级引用」选项）：已补 D31 否决理由；行号未动（与本次裁决无关）。

## 落盘（不改任何 ADR Status）

- `docs/adr/ADR-design-001-e2e-flow.md`：偏离表新增 **D31** 行 + 约束 3 补封闭并集指针 + §后果/代价补两行。
- `docs/adr/ADR-design-002-execution-backend.md:44`：信封冻结口径对齐封闭并集（保留 `backend` 禁令）。
- `docs/adr/ADR-compiler-001-prompt-artifact-layer.md:28,40,103`：冻结/AC6 补注「不增删 = 不超 §1 封闭并集、不含 `prompt_ref`；`g2_rev` 见 D31」。
- `docs/adr/ADR-design-010-selection-carrier.md:149`：修正 `§2` → `§1/§2` 指针 + 引 D31。
- `docs/architecture/design-e2e-patch-protocol.md`：§1（封闭并集 / `g2_rev` 条件键 / `rev` 取值 / 模型剥离 / 纯函数契约）、§2（规则行）、§4（示例去 `g2_rev` / 术语对齐 / 回退去向 / 已知缺口 / 条件式声称口径）。
- `docs/architecture/knowledge-e2e-patch-protocol.md:13,27`：指针对齐 + 注 knowledge 无 `relaxes` ⇒ 恒基础 12 项。

## 验证

- `cd compiler && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_predicate_source tests.test_single_impl tests.test_prompt_guards` → 46 tests OK。

## 遗留（backlog，scope_exceeded，本轮未改）

- `docs/adr/ADR-design-008-gate-disclosure.md` §1/AC1 事件字段清单：核对 `rev` 与 `g2_rev` 口径一致（现为 `rev`）。
- `docs/adr/ADR-design-010-selection-carrier.md:227`、`docs/adr/ADR-design-011-project-layout.md:136`：仍写「`gate_decision` 增 `g2_rev`」——与当前事件形状（只写 `rev`、无 `g2_rev` 事件字段）不一致，待同步澄清（本轮超范围）。
- `docs/architecture/design-e2e-stage-validation.md:25`（S5 行）：补录 D31 新增的提交前拒批阻断点与回退去向。
- `docs/adr/ADR-design-011-project-layout.md` §1 目录边界：本轮只以 D31 登记局部偏离，未改 ADR-011 正文。

## 后续（交 planner）

`design-s7-release-gate` improvement 的 D2/D5/AC5/AC7 需按 D31 更新（`docs/adr/**` 零 diff 限定为 builder 实施窗口内；AC5 按「域侧纯函数 + runner 回填 + harness 接线 + 条件式声称口径」成文）。
