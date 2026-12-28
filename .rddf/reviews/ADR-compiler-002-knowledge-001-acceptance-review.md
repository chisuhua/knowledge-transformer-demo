# ADR-compiler-002 + ADR-knowledge-001 · 转正批次（Status `Proposed` → `Accepted`）· 审稿报告

> **对象**：`docs/adr/ADR-compiler-002-domain-parametrized-golive-gate.md`（go-live 门禁按域参数化）+ `docs/adr/ADR-knowledge-001-deterministic-grounding.md`（knowledge 域形态与接地判定边界）的**元数据行**（Status / Date / 关联 change / AC 映射 / 审稿报告 / 新增验收证据）+ **带日期时点注**（compiler-002 决策四表后、knowledge-001 已知限制 3 处）+ Verification 转正注；并含 `docs/architecture/prompt-artifact-layer.md` §5 末尾的 1 段带日期同步注（履行归档 change 指定给 architect 的转正交接，既有行零改）。
> **批次性质**：**转正批次（不重审已闭合的起草决策）**。两篇 ADR 共享审稿档案 `.rddf/reviews/knowledge-domain-architecture.md`（2 篇 ADR + 4 篇机制文档一并审），关联 change 成对且顺序约束已满足。对照先例：`.rddf/reviews/ADR-design-003-acceptance-review.md` / `ADR-design-004-005-007-acceptance-review.md` / `ADR-design-013-acceptance-review.md`。
> **审稿链**：oracle 第 1 轮（`REJECT`，5 BLOCKER + 3 SHOULD_FIX + 3 NITS）→ 逐条修 → critic 第 1 轮（`arch` + `archive` 双档：**`APPROVE` / `mergeable: yes` / `scope_exceeded: false` / BLOCKER 零 / SHOULD_FIX 零**）。
> **落盘状态**：工作树（待与 ADR 改动**同一提交**落盘）。

## 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | 用户指令「推送，切 builder 做 test-only 加固，然后切 architect 做下一批 ADR 转正」。上一轮候选 = 仍 `Proposed` 的 `ADR-design-012` / `ADR-compiler-001` / `ADR-compiler-002` / `ADR-knowledge-001`。本批选 **`ADR-compiler-002` + `ADR-knowledge-001` 成对转正**：二者共享审稿档案 `knowledge-domain-architecture.md`（同批 2 篇 ADR + 4 篇机制文档一并审），关联 change（`compiler-gate-domain-param`、`knowledge-qa-e2e`）成对且硬顺序约束已满足（2026-12-19 均已归档）。本批执行 `Status: Proposed → Accepted` + 元数据/证据回填 + 陈旧时点表述的带日期时点注。 |
| 是否问用户 | **否** —— 用户已给「下一批 ADR 转正」指令；本批选取同批审稿、成对归档的两篇 ADR，无 ≥2 种合理解读的歧义。 |
| metis 是否先行 | **否** —— 意图已定；可枚举边界（转正资格 / 时点注落点 / 元数据准确性）交 oracle 对抗式裁定。 |
| oracle 判定行原文 | 第 1 轮：`判定: REJECT`（「审查方词表为 `APPROVE \| REJECT`；当前工作树文本有 5 项提交前必改 BLOCKER，故对**当前稿**判 `REJECT`。两篇 ADR 的**转正资格本身 APPROVE 级成立**，全部修正均为元数据/追加注/报告文字，不改任何冻结判据，修后即可推进 critic。」）—— 逐条处置见「oracle 第 1 轮 · 逐条处置」段 |
| critic 判定行原文 | 第 1 轮（`arch` + `archive` 双档）：`# 审查结论：APPROVE`，`mergeable: yes`，`scope_exceeded: false`；**arch 档 `APPROVE`**（四类 arch BLOCKER 逐类核过：冲突已签批 ADR 无 / 决策缺备选回滚无 / 自相矛盾无 / 伪决策无）；**archive 档 `APPROVE`**（oracle 第 1 轮 5 BLOCKER + 3 SHOULD_FIX 全部闭合经实证；转正资格与 `:131` 签批提醒对账相符）；**BLOCKERS：无**；**SHOULD_FIX：无**；**NITS（登记不阻断）**：① 两篇 ADR 超长单行与边界重复出现 ≥3 处，后续批次可收敛为指针；② 验证段 75/74 passed 为 build 自报、critic 不实跑测试（建议提交前复跑）。 |
| 范围边界（硬） | **不改**两篇 ADR 的决策正文 / 选项对比表 / 后果章原文 / Verification 判据文本与复选框（全部保持 `[ ]`；`Accepted` = 决策生效，change 级验收 ≠ 本文 Verification 全通过）；**不改** `ADR-design-002`（仍 `Proposed`，BL-19）/ `ADR-design-012` / `ADR-compiler-001`；不新建 openspec change；不重开已归档 change 的 AC 判据；不重写共享审稿档案 / 归档 change 文本；不碰 README / roadmap（属 builder / planner 写集，列移交）。**`docs/architecture/prompt-artifact-layer.md` §5 末尾 1 段带日期同步注属 `arch_paths` 内、履行归档 change 指定的 architect 交接（既有行零改）。** |

## 转正资格核对

| ADR | 起草双审闭合（引用审稿档案原文） | 关联 change 归档 + 验收 | 转正前置 | 判定 |
|---|---|---|---|---|
| `ADR-compiler-002` | `.rddf/reviews/knowledge-domain-architecture.md`：oracle 1 轮 `REJECT`（`REJECT` → 全部处置，5 行处置记录；预算 1 轮用尽未复审，闭合由 critic 独立复核确认，未虚标 oracle `APPROVE`）；critic 4 轮（第 1 轮 `REJECT`（4 BLOCKER）→ 第 2 轮 B1–B4 闭合 / 新 B5 `REJECT` → 第 3 轮 B5 闭合 / 新 B6 `REJECT`（第 3、4 轮**逐轮经用户明确批准**，预算表已留痕）→ 第 4 轮 B6 闭合、**`APPROVE` / `mergeable: yes` / `scope_exceeded: false` / 零 BLOCKER**） | `compiler-gate-domain-param` 已实施并归档（2026-12-19，archive `50a04f4`；impl `572b97f`/`ed71b39`/`29a51a6`/merge `f3e3cfb`）；verify `.rddf/reviews/compiler-gate-domain-param-verify.md`（报告提交 `1a1a2ce`）**G1–G7 全 pass**；配套 `knowledge-qa-e2e` 亦已归档（顺序满足） | ADR 正文无独立签批判据小节或硬前置行；proposal / improvement 明写「转 `Accepted` 属 architect 动作，不在本 change 的 AC 内」（归档 proposal）。已核审稿档案 `knowledge-domain-architecture.md:131`「其签批判据（真实模型跑通一次完整 E2E）本轮尚未取得 ⇒ 不得因已立项自动转签批」：①「真实模型垂直切片阻塞 Accepted」按 `ADR-design-011:7`、`ADR-design-010:202`、`ADR-design-013-acceptance-review.md:27` 先例属 ADR-001 自指判据而非全局门槛，且 ADR-001 该前置已于 2026-12-20 `design-e2e-vertical-slice` 完成、ADR-001 于 2026-12-25 `Accepted`；② 即便把 `:131` 视为对本批的补充期望，**真实模型完整 E2E 亦已后续取得** —— 后续已归档 change `live-e2e-evidence-hardening`（`openspec/changes/archive/2026-12-20-live-e2e-evidence-hardening/`）以真实模型（`commandcode` / `deepseek/deepseek-v4.1-flash`）跑通 3 个 knowledge case 全 `classification=ok`（`.rddf/reviews/live-e2e-evidence-hardening-live-run.md` 结果摘要 3 行 ok，该记录 tracked），`rdd-verifier` 第 1 轮 AC-6 pass（`.rddf/reviews/live-e2e-evidence-hardening-verify.md`；证据副本在盘但 gitignored）⇒ 无未满足硬前置 | **成立** |
| `ADR-knowledge-001` | 同上共享审稿档案：oracle 1 轮 `REJECT` → 全部处置；critic 4 轮，第 4 轮 **`APPROVE` / `mergeable: yes` / `scope_exceeded: false` / 零 BLOCKER**（第 3、4 轮经用户明确批准——已在审稿档案「预算依据」列明） | `knowledge-qa-e2e` 已实施并归档（2026-12-19，archive `6106521`；impl `a01f4af`/`ef071b7`（分支内 master 同步 merge `4f502c0`、分支 deferral 提交 `4959f37`）；主干验收任务勾选 `e0e64ae`）；verify `.rddf/reviews/knowledge-qa-e2e-verify.md`（报告入库 commit `5f2aa31`，系事后补提交归档时遗漏的报告、非验收执行提交；第 2 轮离线复验 HEAD `4959f37` 通过，**V1–V15 全通过**，已用轮次 2/3；§8 另记 `rdd-verifier` 20 AC pass，报告记 `codebase_commit=94f85ce`）；门禁侧 `compiler-gate-domain-param` 已先落地（2026-12-19） | 同 `:131` 对账：两篇 ADR 同批审稿、同一档案同一提醒，已在上行给出后续真实模型 E2E 证据（`live-e2e-evidence-hardening` 3 个 knowledge case 全 ok，AC-6 pass）⇒ 无未满足硬前置；顺序约束硬锚点 = verify 报告记 `BASE = 50a04f4`（`compiler-gate-domain-param` archive 提交） | **成立** |

**本批附带的元数据事实修正**：
- `ADR-compiler-002` 的「审稿报告」行原写 `.rddf/reviews/ADR-compiler-002-domain-parametrized-golive-gate.md`（**该文件不存在**）；真实审稿档案为 `.rddf/reviews/knowledge-domain-architecture.md`（首页标题「ADR-knowledge-001 + ADR-compiler-002 + 4 篇机制文档」，收口段写明「两篇 ADR 的『审稿报告』元数据行已指向本文件」，但 compiler-002 元数据残留旧笔误）⇒ 修正为真实路径并注明原笔误（纯事实性指针修正，属档案 `:130`「事实性同步不开新审稿轮」先例）。
- 提交角色标签纠正：`4f502c0` = 分支内 `Merge branch 'master' into openspec/knowledge-qa-e2e`（非落地主干 merge），`4959f37` = 文档提交（deferral 收口，非 merge 非 impl），`e0e64ae` = 主干验收任务勾选（此后 `6106521` archive）；`5f2aa31` = 归档后补提交遗漏 verify 报告（非验收执行提交）；`1a1a2ce` = 门禁 change verify 报告最后修改提交。顺序满足另以 `knowledge-qa-e2e` 的 `BASE = 50a04f4`（门禁 change archive 提交）为硬锚点证实。

## oracle 第 1 轮 · 逐条处置

| 级别 | finding（摘要） | 处置 | 落点 |
|---|---|---|---|
| **BLOCKER-1** | `knowledge-001:165` 新时点注事实错误（「是否据此调整时钟口径属另一批次」——实际 design-created-at-normalization 已落地并含 knowledge AC7）+ 紧邻 `:166` 已失效前提（`EVENT_NAMES` 已含 `run_clock`）漏注 | **已按 oracle 给定文本替换 `:165` 注并补 `:166` 注**：写明 `design-created-at-normalization` 已归档、AC7 knowledge pass、knowledge 已纳入同一时钟规范化与 `created_at` 哈希域规则（project.py / harness.py / projections:42），重放承诺以 `knowledge-e2e-projections.md:42,63` 为准；`:166` 写明 `EVENT_NAMES` 已含 `run_clock`、剩余偏离仅 harness 未接线、读 `run.json` 代价仍成立；同步更新本报告时点注表（含新增 `:166` 行） | ADR `:165`/`:166` + 本报告「带日期时点注」 |
| **BLOCKER-2** | 漏裁审稿档案 `:131` 签批提醒 + 漏引后续 knowledge 真实模型 live 证据 + 离线口径未标 | **已在「转正资格核对」表两行显式对账 `:131`**（两条理由：ADR-001 先例 / ADR-001 已于 2026-12-25 Accepted；`live-e2e-evidence-hardening` 真实模型 3 个 knowledge case 全 ok、AC-6 pass），并**替换「转正前置」列**（不再写「无额外未闭合硬前置」）；在「证据边界」新增「离线桩 vs 真实模型 live 分界」条（verify `:56` 无 `E2E_LLM_*` 凭据、真实模型路径未执行；proposal `:79` V4/V5 有 live 半；§8 记 rdd-verifier 20 AC pass / `codebase_commit=94f85ce`）；两篇 ADR `验收证据` 行标「**V1–V15 通过（离线口径）**」 | 本报告「转正资格核对」+「证据边界」；两篇 ADR 验收证据行 |
| **BLOCKER-3** | AC 矩阵未兑现「逐 AC 未覆盖边界」承诺，掩盖已裁决的 AC2 KG4/KG3 归因错位 | **已给矩阵加「未覆盖子句 / 边界」列并逐行改写**（见下节）：纠正 AC1/AC2/AC3/AC4/AC5/AC6/AC7 与 knowledge AC1–AC6 的写法；AC2 显式登记「旧措辞归因错位，oracle+critic APPROVE 裁定；真源 §12 已修（`545e943`），ADR 旧措辞登记为范围外另行裁决未改（`knowledge-e2e-predicates-s12-kg4-counterexample.md`）」；遗留新增该待裁决项 | 本报告 AC 矩阵 + 遗留 |
| **BLOCKER-4** | 提交角色标签与 verify 入库提交标注失实（`4f502c0`/`4959f37` 误写 merge；`5f2aa31` 裸写易被当成验收提交） | **已改**两篇 ADR 的 `关联 change` / `验收证据` 行及本报告：写清 `4f502c0` 分支内同步 merge、`4959f37` 分支 deferral 提交、`e0e64ae` 主干任务勾选、`5f2aa31` 事后补提交遗漏报告、`1a1a2ce` 报告提交、`BASE = 50a04f4` 硬锚点；「引用事实核对」写明核对方式为 `git log --oneline` 主题/路径历史 + verify BASE/HEAD 交叉核对 | 两篇 ADR `:12`/`:15`；本报告转正资格表与「验证」 |
| **BLOCKER-5** | `ADR-compiler-002` G5 有「转 Accepted 时由 architect 一并处理」的机制文档交接**静默漏掉**（`prompt-artifact-layer.md` §5 无 `active_gate_violations` / 双向对账 / 运行时未关闭登记） | **采方案 A（oracle 推荐，本批落盘）**：在 `docs/architecture/prompt-artifact-layer.md` §5 末尾追加 1 段带日期 blockquote（按归档 `compiler-gate-domain-param/design.md` §4 / verify G5 交接：门禁已参数化为 `compiler/tests/domain_gate_registry.py::DOMAIN_TABLE` + `prompt_golive_gate.py`，改为双向对账 fail-closed；调用/引用点全在 `compiler/tests/` 侧（`test_prompt_rollout_gate.py`、`test_domain_gate_registry.py`、`gate_parity_snapshot.py`，ClosureScopeRegistrationTests 机判）；`compiler/kernel/runner.py` 不调用 ⇒ 运行时层未关闭仍成立；未声明 go-live 的域 L1 登记校验仍评、L2 记 N/A）；本报告对象/范围/改动范围/AC7 边界同步更新；既有行零改 | `docs/architecture/prompt-artifact-layer.md` §5 末尾；本报告 `对象`/`范围边界`/`AC7 边界` |
| **SHOULD_FIX-1** | `knowledge-001:169` 补 KG* 守卫落地时点注 | **已追加**：`test_predicate_source.py` 仍只守 design；KG* 守卫已由 `knowledge-qa-e2e` V13 以 `compiler/tests/test_knowledge_predicate_source.py` 交付并通过（定义标题副本扫描 + 编号集合对账 + 反向自检），不判公式内容等价；报告时点注表已补该行 | ADR `:169`；本报告时点注表 |
| **SHOULD_FIX-2** | compiler-002 `:135` `retry_status` 现在时 stale 陈述需被注覆盖；knowledge-001 Verification 转正注补 AC1/AC2 历史前提说明 | **已改**：compiler-002 决策四时点注追加「`retry_status`/`_evidence_state` 忽略 domain 是起草时点前提，已按 domain 取证据（`prompt_golive_gate.py:305-314,364-366`，G3 pass），`retry_driver` 仍登记不消费」；knowledge-001 Verification 转正注末补「AC1 括号内 `EVENT_NAMES 无此名` 为历史前提；AC2 的 KG4/KG3 旧归因差已在真源裁定并见转正报告矩阵；不改判据原文与勾选状态」；时点注表同步 | compiler-002 `:131` 注；knowledge-001 Verification 注；本报告时点注表 |
| **SHOULD_FIX-3** | 移交精确化（README 行号、roadmap/phase-1 落点）；验证段写明 75 passed 来源与复跑 | **已改**：遗留段写 `README.md:136-137`（§4 决策记录表）、`.rddf/roadmap.md:24-25,114`、`.rddf/roadmap/phases/phase-1.md:17`；注明归档包/历史审稿报告/旧 improvement 快照不改；验证段写明 75 passed 为本次实跑并已追加复跑相关契约测试 74 passed | 本报告「遗留」「验证」 |
| **NIT-1** | 「按 ADR-013 先例」写全并说明非自动勾选 | **已采纳**（见 AC 矩阵结论边界句） | 本报告 AC 矩阵 |
| **NIT-2** | 两篇 ADR Status 审稿史可更精确 | **已采纳**：改为「第 1 轮 `REJECT`（4 BLOCKER）→ 第 2 轮 B1–B4 闭合 / 新 B5 `REJECT` → 第 3 轮 B5 闭合 / 新 B6 `REJECT`（第 3、4 轮经用户逐轮批准）→ 第 4 轮 B6 闭合、`APPROVE` / `mergeable: yes` / 零 BLOCKER」 | 两篇 ADR Status 行 |
| **NIT-3** | 报告 G7 注明「change 验收时点计数」 | **已采纳**（AC 矩阵辅助审计面句加「change 验收时点计数」） | 本报告 AC 矩阵 |

## critic 第 1 轮（`arch` + `archive` 双档）

**结论**：`APPROVE` · `mergeable: yes` · `scope_exceeded: false` · **BLOCKER 零** · **SHOULD_FIX 无**。

**arch 档**：四类 BLOCKER 逐类核过 —— ① 冲突已签批 ADR：无（`prompt-artifact-layer.md` §5 追加段与 `ADR-compiler-002` 决策二/四的 L1/L2 分层口径一致；`.rddf/config/arch-docs.json` 的 `arch_paths` 含 `docs/architecture` ⇒ §5 追加属 arch 层内履行归档 change 指定交接，非越权）；② 决策缺备选/回滚：无（无新决策，正文零改）；③ 自相矛盾：无（转正注与原文明示「原文保留不改写」，时点注事实经实测一致：`ledger.py:28,43` 已含 `run_clock`、`domain_gate_registry.py:51` knowledge 仅 `manifest`、`prompt_golive_gate.py:305-314` 已按域取证据、`harness.py:528,533,536` 未接线、`project.py:38-41,85-86` 已纳入 design-004 口径、`knowledge-e2e-projections.md:42,44-57,63`）；④ 伪决策：无（`Accepted` 与「Verification 复选框（7+6）均保持 `[ ]`、change 级验收 ≠ 本文 Verification 全通过」边界在 Status / AC 映射 / Verification 转正注三处口径一致，无超额宣称）。

**archive 档**：① 上一轮 oracle 5 BLOCKER + 3 SHOULD_FIX 全部闭合，逐个对 `git log` 实证（`572b97f`/`ed71b39`/`29a51a6`/`f3e3cfb`/`50a04f4`、`a01f4af`/`ef071b7`/`4f502c0` 分支内同步 merge、`4959f37` deferral 文档提交、`e0e64ae`、`6106521`、`5f2aa31` 事后补报告、`1a1a2ce`；顺序锚点 `50a04f4` 在 log 中位于全部 knowledge-qa-e2e 提交之前）；BLOCKER-5 §5 交接补注事实实证（全仓 `active_gate_violations` 调用/引用点全在 `compiler/tests/`，`test_domain_gate_registry.py:564` 断言 runner 不调用）。② 本批无 openspec delta；唯一产品侧文档改动（§5 追加）与实现相符；审稿报告笔误修正成立（原路径不存在，修正指向真实档案属 `:130` 事实性同步先例）。③ 转正资格：共享档案 4 轮 critic 史（R1 REJECT/4B → R2 新 B5 → R3 新 B6 → R4 APPROVE / mergeable yes / 零 BLOCKER，第 3/4 轮用户逐轮批准在 `:113-116` 留痕）与两篇 ADR Status 表述逐字相符；`:131` 签批提醒已显式对账，不构成未满足硬前置。

**NITS（登记不阻断）**：
- 两篇 ADR Status / 关联 change / 验收证据行均为超长单行，「change 级 ≠ Verification 全通过」边界在每篇 ADR 内重复出现 ≥3 处 —— 本批为防超额宣称有意为之、与既有 ADR 体例一致；后续批次可考虑把逐提交角色证据只留报告、ADR 侧收敛为指针。
- 报告验证段 75/74 passed 为 build 自报，critic 不实跑测试 —— 提交前已复跑核对（见「验证」段）。

**验证建议（已照办）**：提交前复跑两条测试命令（75 passed / 74 passed）；`git diff --stat` 确认仅 3 M + 1 ??，无 README/roadmap/归档包混入；`grep -n "\[ \]"` 确认两篇 ADR 复选框 7+6 全 `[ ]`。

**预算**：本批 oracle 1 轮（REJECT → 修订；oracle 明示修后即可推进 critic）+ critic 1 轮（`arch` + `archive` 双档，零 BLOCKER）⇒ 收口。

## Verification AC ↔ change AC 实质映射与证据边界

> **结论边界**：两篇 ADR 的 Verification 复选框**均保持 `[ ]`**（`ADR-compiler-002` AC1–AC7 0/7 勾；`ADR-knowledge-001` AC1–AC6 0/6 勾）。`Accepted` = 决策生效，change 级验收（G1–G7 全 pass / V1–V15 通过）**不等于**本文 Verification 已逐条勾选；如未来要勾选，按先例 `ADR-design-013`（`.rddf/reviews/ADR-design-013-verification-sync.md`）另立 verification-sync 批次（先补 test-only 缺口/对账判据差，仅勾满足项，非到期自动勾）。（⚠️ 2026-12-28 AC2 同步注：`ADR-knowledge-001` AC2 判据措辞已按真源 §12 修正归因并勾选 `[x]`（1/6，AC1 / AC3–AC6 保持 `[ ]`），见 `.rddf/reviews/ADR-knowledge-001-ac2-verification-sync.md`；本段为 2026-12-28 转正时点口径。）

| ADR | AC | change 验收项 | change 级证据（verify 报告） | 未覆盖子句 / 边界（复选框保持 `[ ]`） |
|---|---|---|---|---|
| compiler-002 | AC1 design parity | G1 | `compiler-gate-domain-param-verify.md` §6：BASE/HEAD 两侧 `domain_matrix(ROOT,"design")` 五项前置与 `active_gate_violations` 快照逐字节相等（含 reasons，严于 AC1） | G1 为历史 change 窗口（BASE `021ce06` ↔ HEAD `29a51a6`）逐字节快照结论；当前 HEAD 已叠加后续变更，本批未重跑跨提交 parity |
| compiler-002 | AC2 双向对账 fail-closed | G2 | §4/§6：三类失配各一支反例（未登记域 / 登记失效 **5 支**（verify §4 实列 5 行；§6 汇总误写 4 支）/ 域包残缺）+ 走运行时入口（`load_runtime_manifest`） | AC2 末条「knowledge 只放 JSON / knowledge 未登记」两支字面夹具标注「可直接取用」，G2 用通用同构反例覆盖（knowledge 现已在 `DOMAIN_TABLE`，未登记例须临时构造），未单列 knowledge 字面夹具测试名 |
| compiler-002 | AC3 knowledge 只登记 manifest | V7（主）+ V12 / G6（补位） | V7：`DOMAIN_TABLE["knowledge"]` 仅 `manifest` 一项（`test_domain_gate_registry.py::test_knowledge_registers_manifest_only`）；`status=="draft"` 由 V12（`domain=knowledge/draft`）与 `manifest.json:10` 证；两处集合测试绿由 `test_prompt_rollout_gate.py:218-229`（独立来源集合相等）、`:278` 与 G6 证；门禁矩阵五项全 N/A + 理由「未声明 go-live」 | N/A 只表示 L2 不评，L1 登记校验仍评（`knowledge-e2e-patch-protocol.md:137-138`） |
| compiler-002 | AC4 回滚可判 | G2 | §4/§6：逆序回退必被报为「未登记域」 | proposal G2 与 G2 测试只直接断言「逆序回退必被报出」；正序执行成功路径与 `retired` 分支未在 G2 证据中单列（「顺序写死」由判据文本自身承载） |
| compiler-002 | AC5 门禁不吸收域谓词 | G4 | §4/§6：词表扫描 + 阳性/阴性对照 + 抽取完整性（`test_domain_gate_registry.py` 词表抽自真源表） | G4 直接覆盖「门禁实现与参数表不出现谓词编号/判定式标识符」；AC5 后半「每项前置只读基础设施存在性」无 G4 独立断言（由实现与 G1 parity 间接支撑）；`ADR-knowledge-001` AC 映射原文「V7 覆盖 AC5」仅指登记行无 KG 谓词维度，主证据为 G4 |
| compiler-002 | AC6 按域取证据不串域 | G3 | §4/§6：`retry_status(root, domain)` / `_evidence_state` 按 `domain` 取证据；反例为「已登记但无证据域（plan/exec）在 design 证据新鲜时仍 N/A」与按域路径测试 | proposal G3 写的「指向某未登记域」及 AC6 字面的「design `RETRY_EVIDENCE` 指向 knowledge」未以该字面构造单列测试名（knowledge 未登记 `retry_evidence` 时走 `prompt_golive_gate.py:313-314` `missing` 分支） |
| compiler-002 | AC7 不夸大关闭范围 | G5（+ `prompt-artifact-layer.md` §5 补注） | §4/§6：调用方清单登记 / runner 不调用 / 文档负向断言；机制文档 §5 登记已由本转正批次随批补上（见 `对象`） | ① AC7 括号内「现状：仅 `test_prompt_rollout_gate.py`」字面已过时——现调用/引用方还有 `test_domain_gate_registry.py`、`gate_parity_snapshot.py`（均在 `compiler/tests/` 侧，`ClosureScopeRegistrationTests` 断言「全在 tests 侧」而非冻结单文件清单）；② G5 的 change 级 pass 落点为契约测试 + `design.md`，机制文档 §5 登记原交接已由本批补注满足 |
| knowledge-001 | AC1 内核零改动 + design 零改动 | V1 | `knowledge-qa-e2e-verify.md` §4：三路径（kernel / design / design domains）tracked+untracked diff 为空；实际变更集 = 3 个新目录 **+** `compiler/tests/**`、`compiler/fixtures/{README.md,SHA256SUMS}`、`README.md`、openspec/plans 文件及真源文档 | V1 允许路径集宽于 ADR AC1 字面「knowledge 侧只新增目录与文档」且无 `<BASE>...HEAD` 限定（proposal V1 写「除 `compiler/tests/**` 外只新增目录」，verify 另含 fixtures/README 等伴随文件）；且为 `50a04f4...HEAD` 历史窗口结论；子条括号内 `EVENT_NAMES` 前提已过时（见已知限制时点注），不影响 kernel 零 diff 子句 |
| knowledge-001 | AC2 每条谓词正例与定向反例 | V2a/V2b/V2c | V2a：KG0–KG5 正/反例 + 反向自检；V2b：含 **KG4 专属越界反例** `test_kg4_out_of_scope_but_exists_and_verbatim`（`passage_id` 指向存在但不在 `C_q` 的片段、quote 取自该片段 ⇒ 仅 `OUT_OF_SCOPE` 红）与 **KG3 文本包含对抗** `test_kg3_text_containment_adversarial`（quote 取 `p2`、`passage_id=p1` ⇒ 仅 `NOT_VERBATIM` 红）；V2c：KG5 反例 + 空候选误拒全绿对照 | **AC2 字面归因差**：AC2 把「quote 取自另一片段、`passage_id` 指另一片段」归为 KG4 反例并称「证 KG4 非文本包含」，经 oracle+critic `APPROVE` 裁定**归因错位**（该样本红在 KG3），真源 §12 已修（`545e943`）、ADR 旧措辞被登记为「另行裁决（未改）」（`knowledge-e2e-predicates-s12-kg4-counterexample.md`）；本批不改 AC2 文本、保持 `[ ]`，不得按字面当作 KG4 已证；⚠️ **2026-12-28 AC2 同步注（后续）**：上列「AC2 字面归因差」已处理 —— AC2 判据措辞按真源 §12 改为「① KG3 文本包含对抗 + ② KG4 专属越界反例」两分，并依 V2a/V2b/V2c 持久载体勾选 `[x]`（见 `.rddf/reviews/ADR-knowledge-001-ac2-verification-sync.md`）；本行其余文字为转正时点记录。 |
| knowledge-001 | AC3 模型不能引入外部文档 | V3 | §4：域包契约测试（写集 allowlist / 受保护字段 / 读集收窄）+ 示例层 canary 断言 | 限定为 AC3 自注的「域内自证 + 契约测试 + 示例 canary」，不走内核 `patch_auth.py`（仍 design 硬编码、`arch_choice` 必传、只消费 `fields`） |
| knowledge-001 | AC4 回喂闭环与失败分类 | V4a/V4b | §4：V4a 第 1 轮 `KG_CITATION_NOT_VERBATIM` → K3 反馈块字节/四键/`attempt` 断言（不含候选集外 id）→ 修正后终态 KG0–KG5 全 pass；V4b 持续错误摘录 `validation_failure`（sessions=3，环内不可修分类非空）+ `config_error`/`internal_error`（0 session） | V4b 后两例为环外前置分类；live 路径在该 verify 仅静态核对（真实 live 见后续 `live-e2e-evidence-hardening`） |
| knowledge-001 | AC5 对抗路径 | V5 | §4：形态判据（引 V2c/V2b）+ 真源 §10 盲区 + 越界码真图构造；端到端 `doc-unanswerable` 收敛见 verify §3（`ok`）与 V9 `test_all_example_cases_converge`；分码由 V2a 精确码/非目标码与 `test_failure_codes.py` 支撑 | V5 verify 行以「同 V2c/V2b」概括引用，未单列 `KG_CITATION_UNRESOLVED` 非目标码断言与 `refusal_reason` 非空的逐条测试名；不证明「拒答恰当」（盲区）；本 change V5 为离线口径（live 半未凭据执行） |
| knowledge-001 | AC6 不可机判项的诚实登记 | V6 | §4：`test_knowledge_no_proxy_metrics.py` 词表 + AST 守卫 + 红/绿自检 + 反向自检 | 见下方「AC6 缺口明细」（逐条写实，支撑保持 `[ ]`） |

**AC6 缺口明细（逐条写实，支撑保持 `[ ]`）**：① V6 词表仅为 `test_knowledge_no_proxy_metrics.py` 的 8 个英文正则，未含 AC6 举例的「长度比/同义词表」对应模式或中文词项；② 扫描面为 `workflow-transformer/knowledge/**/*.py` 与 `harness.py`，**未扫 4 篇机制文档正文**的代理指标词；③ 文档断言只核真源 §10 的 4 个关键词，不核「三条盲区」计数 —— 现行 §10 经 B3 已增为 **4 条**（与 AC6「三条」字面有计数差）；④ AC6「域契约 §6 失败码表与真源编号一一对应且冻结」**未由 V6 覆盖，也无解析 §6 markdown 的持久测试**：`test_failure_codes.py` 只对硬编码 Python 字典断言 `SECTION_CODES`（未在 V6 行引用），本批人工静态比对 §6 表 9 码（`knowledge-e2e-patch-protocol.md:188-196`）与 `failure_codes.py` 一致，但无机判文档对账 ⇒ 保持 `[ ]`。

**证据边界（如实登记，不勾选）**：
- 两篇 ADR 的 Verification 复选框均未勾选（转正批次口径；⚠️ 2026-12-28 注：`ADR-knowledge-001` AC2 已勾选 1/6，其余保持 `[ ]`，见 `.rddf/reviews/ADR-knowledge-001-ac2-verification-sync.md`）；上表是「ADR Verification ↔ change 级验收项」的映射与 change 级 verify 证据引用，**不是**本文 Verification 的逐子句勾选结论；
- change 级验收报告为当时产物（`compiler-gate-domain-param` 本地验收 1 轮；`knowledge-qa-e2e` 第 2 轮复验，已用轮次 2/3）；本批未重跑 change 级全量验收，只复核报告在盘与结论行；
- **离线桩 vs 真实模型 live 分界**：`knowledge-qa-e2e` 的 V1–V15 通过属**离线验收口径** —— verify 报告明记验收环境无 `E2E_LLM_*` 凭据、真实模型调用路径未执行（仅核 `--list` / 缺凭据 exit 2 与静态接线；proposal 原注明 V4/V5 有需凭据的 live 半）。knowledge 真实模型 E2E 证据来自**后续已归档 change** `live-e2e-evidence-hardening`（见转正资格表），本批引它只用于说明后续 live 事实与审稿档案 `:131` 提醒的后续取得，**不**计入 `knowledge-qa-e2e` 的 V1–V15 结论，也**不**据此勾选任何 Verification 复选框。另 `knowledge-qa-e2e-verify.md` §8 补记归档门经 `rdd-verifier` 复核 20 AC pass（报告记 `codebase_commit=94f85ce`、`route=archive-ready`；主干侧任务勾选提交为 `e0e64ae`）；
- `ADR-knowledge-001` 已知限制中的既有残余（误拒不可见、内核接缝偏离、写集由域内自证承担等）仍成立，转正不改变这些限制。

**辅助审计面（非直接 AC 映射）**：`knowledge-qa-e2e` V8–V15（投影/哈希链/stale/fail-closed、图外对账与重放、坐标口径守卫、S2 契约、域包契约、KG* 定义式唯一守卫、schema 字节守卫、命令与基线）；`compiler-gate-domain-param` G6（两处写死集合 + lockfile 守卫）、G7（**change 验收时点计数**：309 OK / skip=0 / SHA256SUMS 6/6 —— 现 SHA 已为 7/7）。

## 带日期时点注（原文不改写，仅追加）

| 落点 | 原文时点陈述 | 2026-12-28 时点注 |
|---|---|---|
| `ADR-compiler-002` 决策四表后 | 「knowledge 域**尚不具备** go-live 前置：没有域投影器、没有读集 allowlist 对齐登记、没有结构化失败项接口、没有端到端证据」等（2026-12-19 起草口径） | `knowledge-qa-e2e`（2026-12-19 已归档）已交付 knowledge 域实现与示例；但门禁登记档位**不变** —— 仍只登记 `manifest` 一项（`compiler/tests/domain_gate_registry.py:51`），场景保持 `draft`、go-live 未声明（`test_prompt_rollout_gate.py::test_knowledge_active_scenario_is_rejected`）。另：表内及表后「当前 `retry_status` / `_evidence_state` 忽略 `domain`、只读全局 `RETRY_EVIDENCE`」亦为起草时点前提，已按 `domain` 取证据（`prompt_golive_gate.py:305-314,364-366`，G3 pass）；`retry_driver` 仍「登记但不消费」 |
| `ADR-knowledge-001` 已知限制 · `ADR-design-004` 条 | 「⚠️ `ADR-design-004` **尚未落盘**，`docs/adr/` 下无该文件 ⇒ 按「未裁决」处理」 | `ADR-design-004` 已落盘并于 2026-12-22 `Accepted`（`cbf72d4`；`docs/adr/ADR-design-004-created-at-normalization.md`），落地 change `design-created-at-normalization` 亦已实施并归档（AC1–AC9 pass，含 AC7 knowledge 项，见 `.rddf/reviews/design-created-at-normalization-verify.md`）：knowledge 的 `project.py` / `harness.py` **已纳入**同一时钟规范化与 `created_at` 哈希域规则（`workflow-transformer/knowledge/project.py:38-41,85-86`、`examples/knowledge-e2e/harness.py:186-188`；`docs/architecture/knowledge-e2e-projections.md:42`）；现行重放承诺口径以 `knowledge-e2e-projections.md:42,63` 为准（同图 + 同一规范时钟串 ⇒ 逐字节一致，含旧 run 边界，不扩及语义支持或误拒盲区）；原文保留 |
| `ADR-knowledge-001` 已知限制 · `EVENT_NAMES` 偏离条 | 「`ledger.py` 的 `EVENT_NAMES` 无此名 ⇒ 写不进既有内核；代价是仅凭 `events.jsonl` 重放不足以恢复时钟」 | 上句为切片前历史前提；内核 `EVENT_NAMES` 自 `design-created-at-normalization`（2026-12-22）起**已含** `run_clock`（`compiler/kernel/ledger.py:28,43`）；**剩余偏离仅是 knowledge 示例未接线**（`examples/knowledge-e2e/harness.py:528,536` 仍写 `run.json` 与 `run_finished.clock`，不写 `run_clock` 台账事件），「仅凭 `events.jsonl` 重放恢复时钟须并读 `run.json`」的代价仍成立（`knowledge-e2e-projections.md:44-57` 已登记该偏离及「本 ADR 文本同步为范围外后续项」，本注即履行该文本同步）；原文保留 |
| `ADR-knowledge-001` 已知限制 · 守卫覆盖面缺口条 | 「`test_predicate_source.py` 只守 design `P*`/D 编号…把 `KG*` 纳入定义式唯一守卫登记为后续改进项」 | `test_predicate_source.py` 本身仍只守 design `P*`/D 编号（字面仍成立），但「KG* 定义式唯一机械守卫」后续项①**已落地** —— 由 `knowledge-qa-e2e` V13 以独立文件 `compiler/tests/test_knowledge_predicate_source.py` 交付并通过（定义标题副本扫描 + 实现侧 KG 编号集合 == 真源 + 反向自检）；该守卫管「定义式不复制/编号对齐」，不判公式内容等价（如蕴含方向）；原文保留 |
| `ADR-knowledge-001` 已知限制 · go-live 条 | 「在 knowledge 域具备域artifact 投影器、读集 allowlist、结构化失败项接口与端到端证据之前，其场景保持 `draft`、门禁矩阵记 `N/A`」 | `knowledge-qa-e2e` 已交付域实现 / 投影 / allowlist / 失败项与端到端示例并通过验收（V1–V15），但 **go-live 仍未声明** —— 门禁登记仍只含 `manifest` 一项、场景保持 `draft`（`test_prompt_rollout_gate.py::test_knowledge_active_scenario_is_rejected`）；原文保留 |

## 验证（本批）

| 项 | 结果 |
|---|---|
| 文档/元数据守卫 | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_adr_metadata.py compiler/tests/test_predicate_source.py compiler/tests/test_single_impl.py compiler/tests/test_data_ownership.py -q` → **75 passed**（本批实跑） |
| 契约/守卫复跑 | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_prompt_rollout_gate.py compiler/tests/test_domain_gate_registry.py compiler/tests/test_knowledge_predicate_source.py compiler/tests/test_knowledge_no_proxy_metrics.py -q` → **74 passed**（本批实跑，坐实时点注与矩阵引用的测试） |
| 改动范围 | 两篇 ADR（元数据行 + 带日期时点注 + Verification 转正注）+ `docs/architecture/prompt-artifact-layer.md` §5 末尾 1 段带日期同步注 + 本报告；决策正文 / 选项表 / 后果章 / Verification 判据文本与复选框**零改动**（AC 复选框保持 `[ ]`） |
| 提交形态 | 两篇 ADR + `prompt-artifact-layer.md` + 本报告**同一提交**；不混入 README / roadmap / 其它文件 |
| 未改动 ADR | `ADR-design-002`（仍 `Proposed`）/ `ADR-design-012` / `ADR-compiler-001` 零改动 |
| 引用事实核对 | 归档 change / impl / merge / archive 提交角色、verify 报告结论行（G1–G7 全 pass；V1–V15 离线通过）、审稿档案路径与 `:131` 提醒、`design-created-at-normalization` AC7、`live-e2e-evidence-hardening` live 记录已逐项抽核（`git log --oneline` 主题/路径历史 + verify BASE/HEAD 交叉核对） |

## 遗留（移交 / 本批不改）

- **builder（README 状态表）**：`README.md:136-137`（§4「决策记录」表）把 `ADR-compiler-002` / `ADR-knowledge-001` 标为 `Proposed` ⇒ 转正后需同步为 `Accepted`（README 不在 architect 写集；按前例 `ccadd29` 由 builder 处理）。
- **planner（roadmap）**：`.rddf/roadmap.md:24-25`（Change 表进入条件列写 `ADR-compiler-002`（`Proposed`）/`ADR-knowledge-001`（`Proposed`））、`.rddf/roadmap.md:114`（「均 `Proposed`」）、`.rddf/roadmap/phases/phase-1.md:17`（「外部待决（ADR 未 Accepted）」行）⇒ 需同步 `Accepted` 与转正报告指针。⚠️ 归档包、历史审稿报告与旧 improvement 快照中的 `Proposed` **不改**。
- **architect 待裁决队列**：
  1. `ADR-knowledge-001` AC2 的 KG4/KG3 归因旧措辞修订裁决（依据 `knowledge-e2e-predicates-s12-kg4-counterexample.md`：oracle+critic APPROVE 裁定归因错位；真源 §12 已是正确口径，ADR 文本因本批冻结未改）—— 未来若走 verification-sync 勾选 AC2，须先经该文本裁决/演进口径审稿，不得直接勾 `[x]`；**（2026-12-28 已处理：`.rddf/reviews/ADR-knowledge-001-ac2-verification-sync.md`，AC2 措辞已修正并勾选）**；
  2. knowledge harness `run_clock` 台账事件接线（内核 `EVENT_NAMES` 已就绪，只需 change 级接 `examples/knowledge-e2e/harness.py`，不再动 `ledger.py`）；**（2026-12-28 已处理：change `knowledge-run-clock-wiring` 已实施并归档，impl `fc4220a` / verify `a6bdf48` / archive `4d4dbbc`；architect 文档同步 `70c7e8c`）**；
  3. `ADR-compiler-001` 独立转正批（2026-12-16，`Proposed`；关联 change `compiler-prompt-layer` + `compiler-prompt-domain-rollout` 已归档；审稿档案 `.rddf/reviews/ADR-compiler-001-prompt-artifact-layer.md` 在盘）；
  4. `ADR-design-012` 在 ADR-001 已 `Accepted` 后的「真实模型垂直切片硬前置」口径裁定（其 Status 自书该前置）；
  5. `ADR-knowledge-002`–`005`（`Draft`，PoC 相关）；`ADR-design-002` 仍 `Proposed`（BL-19 硬前置）。
- **Verification 复选框未勾**：两篇 ADR 均保持 `[ ]`；如需勾选另立 verification-sync 批次（逐 AC 取证；AC2 归因裁决为前置）。（⚠️ 2026-12-28 注：`ADR-knowledge-001` AC2 已勾选（1/6），其余保持 `[ ]`；`ADR-compiler-002` 仍 0/7。）
