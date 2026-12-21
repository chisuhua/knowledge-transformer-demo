# ADR-design-011 · AC8 第 2 / 6 条修订 · 审稿报告

> **对象**：`docs/adr/ADR-design-011-project-layout.md`（AC8 第 2 / 5 / 6 条 + 新增一条「用户裁决」元数据行）与 `docs/adr/ADR-design-004-created-at-normalization.md`（三处批准状态表述）。
> **修订来源**：`ADR-design-004` 决策 7（**已获用户批准 2026-12-22**）。
> **审稿链**：oracle 第 1 轮（REJECT，1 BLOCKER + 3 SHOULD_FIX + 1 NITS）→ 逐条处置 → critic 第 1 轮（arch 档，APPROVE_WITH_CONDITIONS，BLOCKER 零）→ 2 条 SHOULD_FIX 落地。
> **落盘状态**：工作树未提交（待 commit）。

## 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | 把已获用户批准的 `ADR-design-004` 决策 7 正式落盘到 `ADR-design-011` AC8 第 2 / 6 条，并同步 ADR-004 中「批准前以原文为准」的悬置表述。范围边界 = 2 文件、仅上述条目；ADR-011 Status 保持 `Accepted`（只改 Verification 判据口径），ADR-004 Status 保持 `Proposed`（关联 change 仍 `backlog: design-e2e-flow`） |
| 是否问用户 | **否** —— 该修订的用户批准已在上一会话取得（2026-12-21/22），本会话用户口令「切换到 architect」即为落盘授权；意图由批准记录 + 会话授权共同确定，无二义性 |
| metis 是否先行 | **否** —— 意图已定；3 条可枚举歧义（空变化集是否仍需关闭提交 / 可执行断言同步归属 / AC8 第 6 条标题措辞）已在落盘稿中显式裁决，并作为 focus 交 oracle 对抗式判定（oracle 确认「零变化条款与『不得空提交』并非逻辑冲突」，裁决成立） |
| oracle 判定行原文 | `判定: REJECT` —— BLOCKER 1 + SHOULD_FIX 3 + NITS 1 |
| critic 判定行原文 | `mergeable: yes` · `scope_exceeded: false` · `APPROVE_WITH_CONDITIONS` · **BLOCKER 零** |

## oracle 第 1 轮（REJECT）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **BLOCKER** | 变化集 `E` 缺唯一机判定义 —— 若实施方用关闭提交自身的 `diff-tree` 反推「实际变化」，期望集与实际集恒等，**漏刷的文件在两侧都不可见** ⇒ 判据失去判别力 | **已修**：AC8 第 2 条新增子项「机判定义」，把 `E` 钉死为 `U`（`C^` 中已跟踪且匹配两 glob 的路径集）中「其 `C^` 版本字节 ≠ `fresh_C[p]`」者；`fresh_C[p]` 取自 AC8 第 1 条的**独立 oracle**（固定注入串重跑 `project.py` + `handoff.py`，两入口均须成功且覆盖 `U`，否则判红）；并明写「**不得以 `C` 自身的 diff 反推 `E`**」 | `ADR-design-011` AC8 第 2 条子项「机判定义」 |
| SHOULD_FIX | 零变化豁免须绑定 **HEAD 重投影**（反证），而非实施方声明 | **已修**：新增子项「零变化分支」—— `E = ∅` 时不产生关闭提交，但**仍须对 HEAD 执行第 1 条重投影**；只有 HEAD 中 `U` 内每份已提交文件均逐字节等于 `fresh_HEAD` 才允许判零变化；投影失败 / 输出缺失 / 任一字节不等**均判红** | 同上，子项「零变化分支」 |
| SHOULD_FIX | 测试同步范围不足（现有识别器只取仓库史上**首个**交付包修改提交） | **已修**：「落地断言同步」子项扩为四项（① 按 stale 窗口定位候选关闭提交 `C`，**不得**只检查历史首个；② `U`/`E` 机判；③ 无新关闭提交时的 HEAD 内容校验；④ 「真实零变化」/「谎称零变化」正反例），并加「**不得仅修改路径集比较函数**」 | 同上，子项「落地断言同步」 |
| SHOULD_FIX | 后续 BL-7 的口径不要写死 60 | **已登记**（roadmap 不在 architect 写集，只登记不改）：AC8 第 2 条子项末写明「候选全集 `U` 当前 60 份；关闭提交路径集为机判变化子集 `E`，**数量不写死**为 55 或 60（ADR-004 落地预期 `E` 为 55 份 artifacts，五份 handoff 字节不变、不进入提交）」 | 同上，子项「落地断言同步」末 |
| NITS | 第 6 条「可不入」在「路径集恰为 `E`」下实为「不得入」 | **已修**：补「在第 2 条『路径集恰为 `E`』的强约束下，『可不入』实为『不得入』」+「既不得以内容伪改、也不得以**仅改文件模式**制造 `M`」 | `ADR-design-011` AC8 第 6 条 |

## critic 第 1 轮（arch 档 · APPROVE_WITH_CONDITIONS · BLOCKER 零）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| SHOULD_FIX | `ADR-design-004:58` 决策 7 ② 的引述仍停在宽松措辞「（可不入该提交）」，单独读 ADR-004 的实施方会得到「可以不进但不禁止进」的口径 | **已修**：② 内补「⚠️ 按已落盘的 `ADR-design-011` AC8 第 6 条，**『可不入』实为『不得入』** —— 关闭提交路径集恰为机判变化集 `E`，不属于 `E` 的文件既不得内容伪改、也不得以仅改文件模式制造 `M`」 | `ADR-design-004` 决策 7 条目 ② |
| SHOULD_FIX | AC8 第 2 条**主句**「本次窗口内字节实际发生变化的交付包文件全集」未指明字节比较基准，存在第二种读法（相对窗口开启点）；在「窗口内曾变化、随后回退」场景与第 6 条「不得入」不能同时满足 | **已修**：主句改写为直接指涉机判定义所得的 `E`（「即 `U` 中『其 `C^` 版本字节 ≠ `fresh_C[p]`』者，见本条子项『机判定义』」），删去歧义性的「窗口内」表述 | `ADR-design-011` AC8 第 2 条主句 |
| NITS | 「落地断言同步」末的 BL-7 口径备忘属台账同步预备信息，BL-7 落地后即失效 | **保留**（critic 明示「现保留可接受，不阻断」） | — |
| L1 记录 | `ADR-design-004:58` 的行号引用 `ADR-design-011:153` 因本次元数据新增行而漂移 | **已修**（本次编辑引入 ⇒ 必修）：改为 `ADR-design-011:154`，并已核验 line 154 确为「✅ AC8 修订经用户批准」段 | `ADR-design-004` 决策 7 条目 |

⚠ 历史审稿报告（`.rddf/reviews/ADR-design-010-*.md`、`.rddf/reviews/ADR-design-011-project-layout.md`、`.rddf/improvements/design-s7-release-gate.md`）中指向 ADR-011 旧行号的引用**未改** —— 那些是当时快照的历史记录，改之即篡改历史；其一致性归 L1 脚本（既有分工）。

## critic 的 BLOCKER 闭合核验结论（原文要点）

> oracle 第 1 轮的 BLOCKER「`E` 缺唯一机判定义」**已闭合**。`ADR-design-011:208` 把 `E` 钉死为「`U` 中 `C^` 版本字节 ≠ `fresh_C[p]`」，其中 `U` 来自 git 可机判（`C^` 已跟踪路径 ∩ glob），`fresh_C` 来自第 1 条的独立 oracle（固定注入串重跑 `project.py`+`handoff.py`，两入口均须成功且覆盖 `U`，否则判红 —— fail-closed），并明写「不得以 `C` 自身的 diff 反推 `E`」堵死循环推导。…… **不是只写了文字**：判别力链条完整（`U` 可算 → `fresh_C` 可算 → `E` 可算 → diff-tree 路径集可比）。

## 验证

| 项 | 结果 |
|---|---|
| 守卫 `test_single_impl` / `test_predicate_source` / `test_landing_order` | **87 OK**（`docs/**/*.md` 受 G-d 扫描 ⇒ 本次 ADR 文本改动须过守卫，已过） |
| 文档行数 | `ADR-design-011` **222 行**（≤250 的正文上限内；本轮净增 4 行） |
| 行号引用 | `ADR-design-011:154` 已核验指向「✅ AC8 修订经用户批准」段 |
| 残留旧措辞 | 「本次窗口内字节实际发生变化的交付包文件全集」/「批准前以 ADR-011 原文为准」全仓 `docs/adr/` **0 命中** |
| Status | ADR-011 保持 `Accepted`（未转）；ADR-004 保持 `Proposed`（未转） |

## 关联 change / 后续项

- **ADR-design-004**：关联 change 仍为 `backlog: design-e2e-flow`（未立项）—— 满足「关联 change 已落库或已登记」，本次**不做** Status 转换。
- **ADR-design-007 / ADR-design-004 / ADR-design-005 的关联 change 回填 + Status 转 Accepted 的后续流程**：属 handoff 的第 2 条 governance task（标注为「可选」），**本轮未做**（改动最小化；且 Status 转换需另起一轮 oracle → critic 双审）⇒ 交用户决定是否单独立项。
- **builder 实施面后续 task**（已在 ADR 内登记）：`compiler/tests/test_landing_order.py::DeliveryFreshnessTest` 按 AC8 第 2 条「落地断言同步」四项同步；建议正反例至少含「真实零变化（含变化后回退）」「谎称零变化（HEAD 重投影字节不等须判红）」「关闭提交多刷未变文件 / 漏刷 `E` 内文件须判红」。
- **台账漂移（roadmap 不在 architect 写集 ⇒ 只登记）**：**BL-7** 的同步口径按 `U`/`E` 表述（不写死 55 / 60）；**BL-6** 的历史关闭判据属旧口径（历史事实不变，不适用未来窗口）。

## 遗留

- **ADR-012 三处文本漂移**（§5 第 5 步「55 份」/ §后果风险 / §已知限制的 `handoff.json` 无 owner）—— 仍挂 **BL-7**（owner=architect，触发时机=ADR-012 下次修订），本次按既定分工**不动**。
- **可执行断言未同步** —— `test_landing_order.py` 现仍断言旧口径（路径集 == `git ls-files` 60 份 glob 全集、全 `M`）⇒ 文档与实现存在**已知漂移**，已由 ADR 内「落地断言同步」子项登记为 builder 后续 task；在该 task 落地前，未来一次「`handoff.json` 字节不变」的窗口会：按新 ADR 判据合法（只刷 `E`），但按现有测试会红 ⇒ 实施方须先同步断言再判定。
- **历史审稿报告的行号引用漂移** —— 归 L1 一致性脚本既有分工，本次不改。
