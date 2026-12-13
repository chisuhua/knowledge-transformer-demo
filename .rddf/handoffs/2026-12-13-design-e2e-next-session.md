# 新会话交接：design E2E 立项推进（2026-12-13）

> 用法：把下方「═══ 提示词 ═══」整段复制给新会话。它是自包含的，不需要读本轮对话历史。

═══ 提示词 ═══

## 你的任务

在仓库 `/workspace/main/knowledge-tranformer` 继续推进 **design 维度的端到端（E2E）智能体**建设：输入一句用户需求，输出架构设计 + ADR。当前处于**架构决策已基本审定、但全部仍为 Draft、代码零实现**的状态。你要做的是：提交落袋 → 抽共享谓词真源 → 完成同步清单 → 交 planner/builder 开工。

## 先读这些（顺序即优先级）

1. `docs/adr/ADR-design-001-e2e-flow.md` — 执行架构母决策 + **偏离登记表 D1–D22**（全仓口径总闸）
2. `docs/adr/ADR-design-011-project-layout.md` — 目录边界：E2E 运行时落 `compiler/`，域实现留 `workflow-transformer/`
3. `docs/adr/ADR-design-010-selection-carrier.md` — 选择与确认的机判载体（内核物化「架构选型 CHOICE」）
4. `docs/adr/ADR-design-008-gate-disclosure.md` — 闸门披露（台账 `gate_decision.disclosed[]`）
5. `docs/adr/ADR-design-009-g2-gate.md` / `ADR-design-003-projector.md` — G2 闸门强度、投影器处置
6. `docs/architecture/design-e2e-{stage-validation,patch-protocol,projections}.md` — 机制细节
7. `.rddf/reviews/ADR-design-*.md` — 每份 ADR 的逐轮 finding 与处置（**先读审稿报告再动文档，能避免重犯**）
8. `.rddf/improvements/design-e2e-flow.md` + `.rddf/roadmap.md` + `openspec/changes/design-projection-hardening/proposal.md`

## 必须保持的现状（我已实测确认，不要凭怀疑推翻）

- `cd workflow-transformer && bash run_all_system.sh` → **71 项全绿**（design 34 / plan 21 / exec 16）
- 参考树 `workflow-transformer/` 无代码/夹具改动；工作区仅剩 6 处 `__pycache__` 未跟踪（另有 `.rddf/state/`、`compiler-design-method-skill/`，均为有意排除）
- 已提交 7 个 commit，最新为 `docs(arch)/docs(plan)` 系列；`git push` **从未执行**
- 实测事实（可复核，别再当成开放问题）：
  - `graph.schema.json` 根 `additionalProperties:true`，节点/边分支 `additionalProperties:false`，边 type 为 27 值闭合枚举（**无 `selects`**）
  - `CHOICE.options[].option_id` 与 `recommendation.option` 是**无约束自由字符串**（这是 010/008 全部方案的支点）
  - `selected_as`/`rejected_in` 方向是 **`OPTION → ADR`**（写反过一次，别再犯）
  - 夹具中唯一的 `undermine` 是 `case` 的 C-002→R-002（hard）；`case3` R-004、`case4` R-005 是 EXT 支撑的 **hard** REQ，但无已选选项削弱它们
  - 全库**不存在任何 `events.jsonl` 夹具**

## 待办（按此顺序做）

1. **提交落袋**（需用户口令切 builder）：`docs/adr/ADR-design-008-gate-disclosure.md`、其审稿报告、修改后的 `ADR-design-010`
2. **抽共享谓词真源**（最高优先）：新建 `docs/architecture/design-e2e-predicates.md`，收录
   `E_disclose` / `E_unselect` / `verdict` / `basis 白名单` / 阶段激活表 / `stale` 谓词 / 定义 D，
   各 ADR 改为**只引用编号、禁止重述**。
   已知重复：`E_unselect` 现存 **3 份**定义（008 §6、009 条件 4、stage-validation §4）；`verdict` 与 `basis` 两轴正交但多处混写。
3. **执行同步清单**：ADR-008 §9 的 6 项 + ADR-010 §8 的剩余项（001/003/009/011 + 两份 mechanism 文档）
4. **补 ADR-design-012**（D11「数据归属」维度载体，需给 OPTION 增领域字段，属 schema 增量演进）
5. 交 planner：change 0 范围、roadmap 解除过期表述、proposal 的 blocked 说明
6. 交 builder：`.gitignore`（`__pycache__/`、`*.pyc`、`compiler/runs/`）+ `compiler/` 骨架 + change 0 最小实现，让 AC 变成可执行断言

## 尚未起草的 ADR

`002` 执行后端、`004` created_at 规范化、`005` handoff 是否 S7 必过、`007` 落盘命名空间、`012` 数据归属载体。
其中 **002 与 004 会实际阻塞** change B/E，008 与 010 阻塞 change 0/A。

## 铁律（这些是本轮踩坑换来的，不要重新发明）

- **角色门是硬的**：`architect` 不能 `git commit`、不能写代码；`planner` 不能 commit、不能写 `docs/adr`；`builder` 不能改已签批 ADR 的决策内容。切角色必须用户口令，走 `~/.config/opencode/scripts/role-switch.sh <role> --by user --session "$OPENCODE_SESSION_ID"`（落点随 cwd 决定）。
- **不得伪造 rdd-workflow 前置**（缺 `.rddf/state/.arch-handoff.json`，故 planner 走内置流程，不要手写 `.planner-handoff.json` 去凑）。
- **新 ADR 一律 oracle 先行、critic 在后**；顺序错了会白烧一轮（本轮 ADR-010 犯过）。
- **一文件一决策**；机制细节进 `docs/architecture/`，但其中**不得夹带方向性选择而不登记**——必须在 ADR-001 偏离表有对应 D 条目。
- **引用偏离编号前先确认它真的存在**（我犯过两次：引用未登记的 D19、以及文件名写错）。
- **不要加审第 N 轮来自愈**：本轮 ADR-010 走了 4 轮、ADR-008 走了 3 版，每轮都发现「上一轮的修法自身不可执行」。这类问题的共性是跨文档谓词重复，**靠读收敛不了，靠实现和红灯收敛**。

## 写判据时最容易犯的四种「假闭合」（本轮全部实际犯过）

1. **跨标识空间比较恒真**（`CHOICE.option_id` vs `OPTION.id`）
2. **空集判据恒真**（把基准设在永不命中的对象上；或 glob 匹配为空仍宣称已守卫）
3. **量词写成 `∀x∃y (P⇒Q)`**（恒真；应为 `∀x∀y`）
4. **过滤器把「应当披露」变成「禁止披露」**（双向相等叠加过滤 ⇒ 反方向 FAIL）

新增任何 AC 时，先自问：**什么反例能让它红？** 答不出来就是装饰。

## 你要输出什么

先给我一份「当前门禁 + 你打算改哪些文件 + 每项属于哪个角色」的短清单，等我确认后再动手。不要一口气改完所有同步项——本轮的教训是批量改会制造新矛盾。

═══ 提示词结束 ═══

## 本仓遗留（不属新会话任务，知道即可）

- `compiler-design-method-skill/` 仍未入库（方法论快照，MANIFEST 自述非安装介质）
- `workflow-transformer` 内文档计数漂移：`run_regression.sh:2` 写「26 项」、实际 34 个 `def test_`；README 部分章节仍写 9 schema / 26 测试
- `project.py:47` 的 `created_at` 非纯（归 ADR-004）；`ledger.py` 不展示 `falsifier`
- 本仓无 `.gitignore`
