# ADR-knowledge-001 · AC2 措辞修正 + Verification 同步批次 · 审稿报告

> **对象**：`docs/adr/ADR-knowledge-001-deterministic-grounding.md`（元数据 4 行 + Verification 独立同步注 + **AC2 判据措辞改写与 `[ ]`→`[x]`** + 阴性对照行尾证据注）；`.rddf/reviews/ADR-compiler-002-knowledge-001-acceptance-review.md`（带日期续注）。
> **批次性质**：**Verification 状态同步 + AC2 判据归因修正批次**（不改决策正文 / 选项对比表 / 「后果 / 代价」章 / AC1、AC3–AC6 判据文本与复选框 / 已知限制 / Status 语义）。参照先例：`.rddf/reviews/ADR-design-013-verification-sync.md`（`474d410`）。
> **审稿链**：oracle 第 1 轮 `判定: APPROVE`（无 BLOCKER；中等/低建议逐条处置，见下）→ critic 第 1 轮（`arch` 档：`APPROVE` / `mergeable: yes` / `scope_exceeded: false` / 零 BLOCKER / 零 SHOULD_FIX / 2 NITS 登记不阻断）。
> **落盘状态**：与 ADR / 转正报告改动同一提交落盘。

## 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | 旧 AC2 判据把「外部/另一片段的逐字原文塞进 `quote`、`passage_id` 指向候选集内另一片段」误归为 **KG4** 反例（该样本实际红在 **KG3**、不红 KG4）。真源 `docs/architecture/knowledge-e2e-predicates.md:238-239` 已于 `545e943` 拆为两行（KG3 文本包含对抗 + KG4 专属越界反例；裁定档案 `.rddf/reviews/knowledge-e2e-predicates-s12-kg4-counterexample.md`，oracle+critic `APPROVE`）；转正批次 `16f7a52` 冻结未改并登记为队列 ①（`.rddf/reviews/ADR-compiler-002-knowledge-001-acceptance-review.md:76,118`）。本批按真源改写 AC2 判据为两条独立反例，并依勾选口径（`[x]` = 有持久断言载体且当前实现满足）勾选 AC2（1/6）。 |
| 是否问用户 | **否** —— 用户已按顺序推进授权；队列 ① 即上一轮收口产出的待办。 |
| metis 是否先行 | **否** —— 意图已定（真源裁定在先）；可枚举边界交 oracle 对抗式裁定。 |
| oracle 判定行原文 | 第 1 轮：`判定: APPROVE`（无架构或判据级 BLOCKER；AC2 全部子句有持久载体且当前实现满足；范围边界零越界；中等建议 4 条已分项处置） |
| 范围边界（硬） | 只改 2 个已跟踪文件（ADR + 转正报告）+ 本报告；**不改**决策正文、选项对比表、后果章、AC1 / AC3–AC6 判据与复选框（保持 `[ ]`）、已知限制、Status 语义（保持 `Accepted`）、README / roadmap / `openspec/` / 测试代码 / 归档 change 文本。 |

## 一、AC2 归因错位与改写

**旧措辞**：`其中 KG4 必须有一条「外部文档的逐字原文被塞进 quote、但 passage_id 指向输入集内另一片段」的反例且必红。⇒ 若该反例通过，说明 KG4 实现成了文本包含判定。`

**错位**：该样本 `passage_id` 落在候选集内，KG4（候选集闭包）为真；`quote` 不是被引片段原文 ⇒ 红在 **KG3**（`KG_CITATION_NOT_VERBATIM`）。真源 §12 现为两行：

- `:238` **文本包含判定守卫（KG3 逐字口径）**：该反例必红，证明 KG3 不能用文本包含判定（**不是** KG4 判别力）；
- `:239` **KG4 专属反例（候选集闭包判别力）**：同图含 `p1∈C_q` 与 `p2∉C_q`（存在），引用指向 `p2` 且 `quote` 逐字取自 `p2.text` ⇒ **只有 KG4 红**，KG2 / KG3 须绿。

**新措辞**（ADR `:154`）：保留首句「KG0–KG5 各有 ≥1 条正例与 ≥1 条定向反例」，将其后归因句按真源改写为两条**独立**反例 ① / ②（②明确「不可由①替代」），阴性对照行原文保留、仅行尾追加证据注。

## 二、AC2 勾选资格：子句 ↔ 持久断言映射

| AC2 子句 | 持久断言载体（`workflow-transformer/knowledge/tests/test_validate.py`） | 结论 |
|---|---|---|
| KG0–KG5 各有 ≥1 条正例（基线图上谓词为真） | KG0–KG5 基线全绿：`CoordinateTests::test_quote_equals_whole_passage_green`（`:258-261`，`validate_graph(base_graph())` = `S3_GROUND` 全谓词）；KG0 正例 `ValidateV2Tests::test_kg0_pass`（`:64-67`） | 满足 |
| KG0–KG5 各有 ≥1 条定向反例（一处变异使其为假） | `ValidateV2Tests::test_kg0_offset_mismatch` / `test_kg0_ambiguous_contains` / `test_kg1_answered_empty_citations` / `test_kg2_unresolved_passage` / `test_kg3_not_verbatim` / `test_kg5_two_answers_same_question` / `test_kg5_answer_without_in_edge` / `test_kg5_whole_scope_catches_unanswered_question`（均走 `validate_stage` / `validate_graph` 公开入口，断言期望码） | 满足 |
| ① KG3 文本包含对抗：外部/另一片段逐字原文进 `quote`、`passage_id` 指候选集内另一片段 ⇒ 必红（红在 KG3、不红 KG4） | `ValidateV2Tests::test_kg3_text_containment_adversarial`（`:122-132`）：`KG_CITATION_NOT_VERBATIM in c` 且 `KG_CITATION_OUT_OF_SCOPE not in c`；反向自检 `ReverseSelfCheckTests::test_kg3_reverse_text_containment`（`:421-442`，错实现 = 文本包含判定被该样本抓出） | 满足 |
| ② KG4 专属越界反例：`p1∈C_q` + `p2∉C_q`（存在），引用指 `p2` 且 quote 逐字取自 `p2.text` ⇒ 只有 KG4 红、KG2/KG3 绿；②不可由①替代 | `ValidateV2Tests::test_kg4_out_of_scope_but_exists_and_verbatim`（`:108-120`）：`KG_CITATION_OUT_OF_SCOPE in c`，`KG_CITATION_UNRESOLVED` / `KG_CITATION_NOT_VERBATIM` not in c；反向自检 `ReverseSelfCheckTests::test_kg4_reverse`（`:444-467`，错实现 = 漏候选集闭包被该样本抓出） | 满足 |
| 阴性对照：候选集为空 + `unanswerable` ⇒ 全部 `KG*` 全绿 | `ValidateV2Tests::test_v2c_unanswerable_empty_candidates_all_green`（`:165-172`，`validate_graph` 断言 `rep.passed`）+ 成对反证 `test_v2c_same_graph_answered_is_kg1_red`（`:174-181`，守卫非恒绿） | 满足 |

**反向自检（`ReverseSelfCheckTests` 7 项）**：`test_kg0_ingest_reverse` / `test_kg0_ambiguous_reverse` / `test_kg1_reverse` / `test_kg2_reverse` / `test_kg3_reverse_text_containment` / `test_kg4_reverse` / `test_kg5_reverse`（归档 V2a⑥ 载体）。

**证据边界（如实登记，不削弱 `[x]`）**：

1. 测试断言粒度：① 断言 `NOT_VERBATIM` 红 + `OUT_OF_SCOPE` 不红（KG2 绿由 `p1` 可达的当前实现保证，`validate.py:293-298`）；② 直接断言期望码（`OUT_OF_SCOPE` 红）与 KG2 / KG3 绿（`UNRESOLVED` / `NOT_VERBATIM` 不红）；未另将测试写成「FAIL 码集合相等」断言，但当前夹具下 KG1 / KG5 / Schema / REF 均绿。
2. ① 的「外部文档原文」在夹具中落为**同一 `DOC` 内、候选集外片段 `p2` 的原文**（`test_validate.py:124-128`），与归档 V2b「摘录取自**候选集之外**的原文」（`knowledge-qa-e2e` `proposal.md:85`）及 verify V2b（`knowledge-qa-e2e-verify.md:64`）口径一致；不需要另建第二份 `DOC` 节点。
3. 反例表实际位置 = `openspec/changes/archive/2026-12-19-knowledge-qa-e2e/tasks.md.archived-snapshot:6-23`（同目录 `tasks.md` 现为 3 行归档存根）。

## 三、oracle 第 1 轮（`APPROVE`）· 处置

| 级别 | 建议 | 处置 | 落点 |
|---|---|---|---|
| 高（提交前必须） | 新建本报告并与 2 个修改文件同一提交落盘；审稿链/验证数字填真实原文，勿照抄 design-013 模板 | **已照办**（本报告；oracle 首轮真实结论 = `APPROVE`；critic 审查在文末） | 本报告 |
| 高 | 验证记录写真实保真口径（AC2 为授权替换旧归因句，不是「判据逐字节保留」） | **已照办**：AC2 首句与阴性对照判据原文逐字保留；旧归因句按授权替换为 ①+② 并仅追加行尾 `✓` 注；AC1 / AC3–AC6 判据与复选框逐字节不变（见 §五） | 本报告 §五 |
| 高 | 不写虚假移交锚点（README / roadmap 非 design-013 情形） | **已照办**：README / roadmap / phase-1 的 `Accepted` 状态已同步且无 ADR-knowledge-001「未勾选」残留陈述 ⇒ 本批无强制 planner/builder 移交（§七） | 本报告 §七 |
| 中（采纳） | 补全 AC2 行尾正例载体指针（`CoordinateTests::test_quote_equals_whole_passage_green`）与 `ValidateV2Tests::` 前缀 | **已改**（ADR `:154` / `:155` 行尾证据注） | ADR AC2 + 阴性对照行 |
| 中（采纳） | 报告「证据边界」写清 4 点（断言粒度 / 夹具外部原文口径 / 反例表真实路径） | **已写入 §二** | 本报告 §二 |
| 中（采纳） | 逐 AC 未勾原因区分「硬范围冻结」与「实质缺口」 | **已照办**（§四） | 本报告 §四 |
| 中（采纳） | 「5 处续注」口径写显式 | **已照办**：转正报告共追加 5 组、落盘 6 行带日期续注（结论边界 1 / 矩阵 AC2 行 1 / 证据边界 1 / 遗留队列 ①② 各 1 / 末条 1），原文均保留 | 本报告 §五 |
| 低（采纳） | 复跑守卫包含 `test_knowledge_predicate_source.py` | **已照办**（§五实测 107 passed） | 本报告 §五 |
| 低（不采纳） | Status 行减负 | 不采纳（既有体例、design-013 NIT-2 已登记不重开） | — |

## 四、Verification 同步后逐 AC 状态

| AC | 复选框 | 状态 / 原因摘要 |
|---|---|---|
| **AC2** | `[x]` | 2026-12-28 同步批次：判据按真源 §12 改为两条独立反例（① KG3 文本包含对抗 / ② KG4 专属越界反例），持久载体见 §二（`ValidateV2Tests` / `CoordinateTests::test_quote_equals_whole_passage_green` / `ReverseSelfCheckTests` / `test_v2c_*`） |
| AC1 | `[ ]` | 本批未在本批做逐子句复核；既有边界见转正报告 AC1 行（判据/窗口边界） |
| AC3 / AC4 / AC5 | `[ ]` | 本批硬范围仅授权 AC2，未做逐子句复核（既有边界见转正报告 `:77-79`；保持 `[ ]`） |
| AC6 | `[ ]` | 实质缺口（转正报告 `:82` 已登记 4 项：代理指标词表覆盖、机制文档扫描面、§10 盲区计数、§6 码表无文档对账测试） |

**合计：勾选 1/6（AC2），未勾 5/6。**

## 五、验证记录（architect 本批实测，`PYTHONDONTWRITEBYTECODE=1`）

| 项 | 命令 | 结果 |
|---|---|---|
| 测试 + 守卫（含文档术语 / ADR 元数据 / KG* 定义式守卫） | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest workflow-transformer/knowledge/tests/test_validate.py compiler/tests/test_doc_terminology.py compiler/tests/test_adr_metadata.py compiler/tests/test_predicate_source.py compiler/tests/test_knowledge_predicate_source.py compiler/tests/test_single_impl.py -q -p no:cacheprovider` | **107 passed** |
| knowledge tests 全量 | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest workflow-transformer/knowledge/tests -q -p no:cacheprovider` | **64 passed** |
| 勾选计数 | `grep -c '^- \[x\] \*\*AC' docs/adr/ADR-knowledge-001-deterministic-grounding.md` / `grep -c '^- \[ \] \*\*AC' …` | **1 / 5** |
| 改动范围 | `git status --porcelain` | 仅 ADR-knowledge-001（M）+ 转正报告（M）+ 本报告（新建） |
| 判据保真 | 程序化比对：AC2 首句与阴性对照判据原文逐字节保留（仅改归因句 + 追加 `✓` 注）；AC1 / AC3–AC6 行与 HEAD 逐字节相同 | 通过 |
| 归因裁决依据 | `.rddf/reviews/knowledge-e2e-predicates-s12-kg4-counterexample.md`（oracle+critic `APPROVE`）；真源 `docs/architecture/knowledge-e2e-predicates.md:238-239` | 在盘 |

## 六、critic 第 1 轮（`arch` 档）

**结论原文**：`# 审查结论：APPROVE`，`mergeable: yes`，`scope_exceeded: false`。

- **BLOCKERS**：无。逐 focus 实核：① 改写后的 AC2（`:154`）与真源 §12 两行逐点实质一致，未复制 KG 判定式、未新增/升版谓词编号（不触发 §13 升版纪律；`test_knowledge_predicate_source.py` 定义式唯一守卫实测通过）；①② 独立性有持久证据（`test_kg4_reverse` 错实现对①必红/对②放行 ⇒ ②不可由①替代；`test_kg3_reverse_text_containment` 被①抓出 ⇒ ①判别力成立）。② 勾选资格：AC2 全子句映射表（本报告 §二）逐条实核通过；证据边界三点如实登记，未把「仅红」夸大为全码断言。③ 范围与保真：diff 实读仅 2 M + 1 新报告（ADR 元数据 4 行 + 同步注 blockquote + AC2 两行；AC1 / AC3–AC6 判据与复选框、决策正文、选项表、后果章、已知限制零 diff；转正报告 5 组续注均为原文保留 + 带日期追加）；1/6 自洽；README / roadmap / phase-1 无 `ADR-knowledge-001`「未勾 / Proposed」残留，报告 §七「无强制移交」成立。
- **SHOULD_FIX**：无。
- **NITS（登记不阻断）**：① AC2 ① 判据字面「外部文档的逐字原文」而夹具用同一 DOC 内候选集外片段 `p2` 的原文 —— 该张力为真源 §12 `:238` 自身措辞与 s12 裁定已接受、本报告 §二第 2 点已显式登记，本批如实转写真源，不重开 s12 裁定；② 转正报告遗留队列第 2 条续注登记 `knowledge-run-clock-wiring` 完成事实，超出 AC2 主题但在本批声明范围（「遗留队列 ①② 各 1」）内且与 ADR 已知限制时点注一致，仅记录。
- **验证建议（critic 未复跑）**：交 verifier 复跑 §五 命令（预期 107 passed）并复核 `[x]`=1 / `[ ]`=5；可选 test-only 加固（①② 断言收紧为 FAIL 码集合相等）列为 builder 后续、非阻挡。

## 七、遗留（移交 / 本批不改）

- **无强制 planner / builder 移交**：README / roadmap / phase-1 中 `ADR-knowledge-001` 状态已是 `Accepted`，全仓无「AC1–AC6 均未勾选」残留陈述（oracle 实查确认）；planner 若自愿在 roadmap 补登「AC2 已勾（1/6）」指针属可选，不在本批写集。
- **ADR 其余 Verification 未勾项**（AC1 / AC3–AC6，5 项）：原因见 §四；AC6 为实质缺口（转正报告 `:82`）。
- **归档 change 判据冻结不改**：`openspec/changes/archive/2026-12-19-knowledge-qa-e2e/` 文本保持原样；V2b 的口径（「摘录取自候选集之外」）与本批新 AC2 口径一致。
- **可选 test-only 加固**（builder 后续，非阻挡）：把 ①② 断言收紧为 FAIL 码集合相等（同时断 KG1 / KG5 / Schema / REF 绿）；本批不改测试代码。
- **后续队列**：③ `ADR-compiler-001` 转正批次；④ `ADR-design-012` 转正批次（`ADR-design-002` 仍受 BL-19 阻塞）。
