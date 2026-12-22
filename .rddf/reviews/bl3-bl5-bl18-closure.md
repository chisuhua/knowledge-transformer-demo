# backlog 批次 2 · BL-3 / BL-5 / BL-18 闭合记录（2026-12-22，architect）

**触发**：用户口令「继续处理剩余backlog」（前一批已闭合 BL-11/13/14/17 并提交 `36506ea`；BL-7 已提交 `2d44424`）。
**范围**：`docs/adr/ADR-design-010-selection-carrier.md`（§1 BL-18 占位清单）、`docs/architecture/design-e2e-patch-protocol.md`（§3 同）、`docs/adr/ADR-design-012-data-ownership.md`（BL-5 指定缺陷码清单 + BL-3/BL-4 过期表述同步）。
**审查**：均为**事实性 / 协议文本同步**（不改判据松紧、不反转决策）⇒ 按既有先例（ADR-011 §6 事实性更正不另开审稿轮）未开新审稿轮。ADR-010 审稿预算已尽，本次亦未触碰其判据面。
**未在 architect 写集**：`.rddf/roadmap.md` 的 BL 行 ✅ 仍须 planner 落（BL-3 / BL-5 / BL-18，以及上一批遗留的 BL-7）。

## BL-18（架构选型题 ① 占位清单含内核无权写的字段 → ① 信封会被鉴权拒）

- 事实核对：`compiler/domains/design/role_write_allowlist.json` 的 `conditional_grants` —— kernel 条含 `CHOICE.default_if_silent` / `deadline_stage` / options 字段；**不含** `question`/`decider`/`beneficiary`（那些在 evaluator 条）⇒ 旧文本「① 以空串占位写 `question`/`default_if_silent`/`decider`/`beneficiary` 满足 schema required」确实与写集冲突。
- 修法（依 backlog 修法）：**① 的占位清单只留 `default_if_silent`**；`question`/`decider`/`beneficiary` 归 **② Evaluator** 写；注明 **① 的 L1 只校验本信封已写字段**（不要求 schema `required` 全齐）。
- 落点：ADR-010 §1（① 段 + 中间态注）、patch-protocol §3（① 段 + 「每步提交后跑什么」注）。

## BL-5（三份反例图自始 schema 拦截 ⇒ 门禁演示断言假绿）

- 任务 = 「**先写下**三份反例图各自的指定缺陷码」（该清单从未存在）。
- 落点：`ADR-design-012` 新增「**指定缺陷码清单（BL-5 闭合，2026-12-22）**」节：

| 反例图 | 基线 | 注入的单点缺陷 | 指定缺陷码 |
|---|---|---|---|
| `sample/graph-pregate.json` | `sample/graph.json` | 一道 GATE2 值层 CHOICE 置 `status=pending` 并去掉 `chosen`（例 `C-002`） | `I5 归属性` — `CHOICE C-002 仍为 pending，关键选择未归属` |
| `case/graph-nodegate.json` | `case/graph.json` | 删除 `ADR-001 --relaxes--> R-002` 边 | `I7 约束一致性` — `CHOICE C-002 选定 b 会削弱硬需求 R-002（…），但没有任何 ADR 记录放宽它` |
| `sample/graph-broken.json` | `sample/graph.json` | 一个 DRIVER 的 `measurement` 置 `verifiable=false` 且 `proxy=""`（例 `D-001`） | `I10 可测性` — `DRIVER D-001 不可客观验证，必须给出代理指标（proxy）` |

- **实测**（对当前主夹具做上述单点变异后跑当前 `validate.py`，临时文件、不落盘）：
  - `sample` C-002 → pending：rc=1，唯一 FAIL = `I5 归属性: CHOICE C-002 仍为 pending，关键选择未归属`；
  - `case` 删 `relaxes(R-002)`：rc=1，唯一 FAIL = `I7 约束一致性: CHOICE C-002 选定 b 会削弱硬需求 R-002（…）`；
  - `sample` D-001 `verifiable=false` + `proxy=""`：rc=1，唯一 FAIL = `I10 可测性: DRIVER D-001 不可客观验证，必须给出代理指标（proxy）`。
  - ⇒ 三条单点缺陷**各恰产生 1 条指定 FAIL**（无 `Schema` 提前返回、无附带 FAIL）⇒ 判据有判别力。
- 实施仍归**独立 change**（重建三图 + `run_regression.sh` 第三节断言具体 FAIL 段，不得只看退出码/FAIL 条数）；该 change 不改 5 主夹具与 `SHA256SUMS`。
- 旧「graph-broken 注入 8 处缺陷」多缺陷形态：若将来要恢复，须另行逐条指定缺陷码；本清单按 BL-5 解法只要求各自单点缺陷。

## BL-3（AC8「与时钟注入同批」锚点覆盖两种失效来源）

- 核实：`grep "与时钟注入同批" docs/` 仅剩审稿记录（`.rddf/reviews/`）；`ADR-011` AC8 现文本已无该锚点（BL-4 改写 → 独立关闭提交 + 内容判据；2026-12-22 再修订为 `U`/`E`）。
- 两种级联的拆分已落 `ADR-012` §5（输入侧同批重算 / 输出侧载体落地后独立关闭提交）。
- ⇒ **BL-3 的旧前题已被 BL-4 的 AC8 重写消解**；本次把 `ADR-012` §5 行中「登记为 backlog BL-4，待 architect 裁决」的过期表述改为「已由 BL-4 裁决消解；BL-3 旧表述同随该重写作废」。

## 验证

- `python3 -m pytest compiler/tests/test_predicate_source.py -q` → **28 passed**。
- 其余改动为文档/协议文本，无断言对象受影响（`validate.py` 未改）。

## 仍未闭合 / 未动

- `BL-10`：`find_copies` 跳过代码围栏 —— owner **builder**（下次改守卫时），本轮不动。
- `BL-19`：ADR-002 转 `Accepted` 的 `host-session` 真实取证 —— 需**真实宿主环境 + 凭据**，本机无「按会话禁工具」入口 ⇒ 交用户裁决/外部条件。
- `.rddf/roadmap.md` BL 行 ✅ 更新 → **planner**（BL-3 / BL-5 / BL-18 + 上一批遗留 BL-7）。
