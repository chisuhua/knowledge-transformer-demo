# ADR-design-013 · Verification 同步批次（AC-R3 勾选 + 元数据回填）· 审稿报告

> **对象**：`docs/adr/ADR-design-013-read-isolation.md` 的 **Verification 章 AC-R3 复选框（`[ ]` → `[x]`）** + AC-R3 行尾证据注 + Verification 标题下的 2026-12-28 同步注 + 元数据（Status / Date / AC 映射 / 验收证据 / 审稿报告）；并同步 `.rddf/reviews/ADR-design-013-acceptance-review.md` 的 AC-R3 矩阵行与 2 处带日期续注。
> **批次性质**：**Verification 状态同步批次**（不重审 2026-12-27 转正批次的决策方向，不改判据文本，不改其余 8 条 AC 的复选框）。参照先例：`.rddf/reviews/ADR-design-008-verification-sync.md`（`83ce1dc`）。
> **审稿链**：oracle 第 1 轮（`REJECT` —— 仅落点/锚点缺陷，不否定 AC-R3 勾选资格）→ 按给定锚点逐字修订 → critic 第 1 轮（`arch` 档：`APPROVE` / `mergeable: yes` / `scope_exceeded: false` / BLOCKER 零）。
> **落盘状态**：工作树（待与 ADR / 转正报告改动同一提交落盘）。

## 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | AC-R3 的「夹具层（非 allowlist 来源植入哨兵 ⇒ 经派生 ⇒ 四处不出现）」持久负例缺口已由 builder `4889cfb`（`compiler/tests/test_prompt_retry_canary.py::FixtureLayerCanaryNegativeTests`，2 个测试方法）补齐，verifier 验收 PASS（提交 `c8f3820`，报告 `.rddf/reviews/design-e2e-acr3-fixture-negative-verify.md`）。按本仓勾选口径（`[x]` = 有**持久断言载体**且当前实现满足）执行 Verification 状态同步：AC-R3 `[ ]` → `[x]` + 元数据/证据指针回填 + 转正报告矩阵带日期续注。 |
| 是否问用户 | **否** —— 用户选定建议第 1 项并要求切 builder/verifier/architect 顺序推进；本批动作是该建议的收口步，意图唯一。 |
| metis 是否先行 | **否** —— 意图已定；可枚举的边界（AC-R3 全子句是否满足 / 落点锚点 / 哪些不改）交 oracle 对抗式裁定。 |
| oracle 判定行原文 | 第 1 轮：`判定: REJECT`（「本次 `REJECT` 仅针对下述 BLOCKER-1 的落点/锚点缺陷（不否定 AC-R3 勾选、不改判据方向的结论）。按给定锚点与替换文本逐字修订后，可直接进入 critic（arch 档）审工作树实际 diff，无需为纯落点替换再消耗一轮 oracle 复审。」） |
| critic 判定行原文 | 第 1 轮（`arch` 档）：`# 审查结论：APPROVE`，`mergeable: yes`，`scope_exceeded: false`；**BLOCKERS：无**（逐条核对 3 个 focus，未发现架构级 BLOCKER）；**SHOULD_FIX：无新增**（oracle NIT-2 Status 行膨胀已登记不重开）；**NITS（登记不阻断）**：① `.rddf/roadmap.md:161`「均未勾选」矛盾为 planner 移交项、本批不改，planner 落盘后 `grep -n '均未勾选' .rddf/roadmap.md` 应为 0 命中；② `compiler/tests/test_prompt_retry_canary.py:542` docstring「且不碰撞语料」强于实参（未传 `corpus`）已在同步报告登记为可选 test-only 加固。 |
| 范围边界（硬） | **不改** AC-R1 / AC-R2 / AC-R4–AC-R9 的判据文本与复选框（保持 `[ ]`）；**不改** AC-R3 原判据文本（仅原行尾追加证据注）；不改决策正文 / 选项对比表 / 后果章原文；不改 ADR-002（仍 `Proposed`）；不新建 openspec change；不重开已归档 change 的 AC（`openspec/changes/archive/2026-12-26-design-e2e-read-isolation/proposal.md` 冻结不改）。 |

## 一、AC-R3 勾选资格裁定（oracle 裁定要点）

**结论：AC-R3 各子句在当前实现下均满足，勾选方向成立；不需要再退回 builder 补 L4 测试。**

| AC-R3 子句 | 持久断言载体 | 结论 |
|---|---|---|
| 四观察面判红自检（分别注入四处 ⇒ 各自判红）+ 该 run 失败 L4 | `compiler/tests/test_kernel_runner.py::P7bCanaryTest::test_detector_red_self_check_per_observation_face`（逐面 `failed=True`、`"L4" in reason`、对应面 `leaked=True`） | 满足 |
| 不降级、不换后端 | 代码路径结构性保证（`compiler/kernel/runner.py` 降级/切换只在 run 前探测致命分支；canary 失败分支早退原 backend）+ `test_kernel_runner.py` 失败返回断言 + `test_prompt_retry_canary.py`（`test_leak_mutation_*`：仅 1 条 `run_started` / 1 次 HTTP 请求） | 满足 |
| 不回喂模型重试、CLI 非零 | `test_prompt_retry_canary.py::WiringE2ETests::test_leak_mutation_in_final_output_fails_l4_and_cli_nonzero`（`max_attempts=3` 下 `rc==1`、stderr 含 L4、无第 2 轮 prompt / 无 K3 回喂）；`FatalConsumptionTests`（任意 `failed=True` 与 `problems` 型 L4 均 `calls==[1]`、不校验、不产失败项、`main()` 返回 1） | 满足 |
| 夹具层植入哨兵经派生 ⇒ 四处不出现；两类测试分别存在；内核自检不单独冒充 | `compiler/tests/test_prompt_retry_canary.py::FixtureLayerCanaryNegativeTests`（2 个方法；`DRIVER` 不在 `specifier` 读集/写集；未引用 `P7bCanaryTest`） | 满足 |

**证据拼接边界（如实记入本报告，不阻断勾选）**：
- `test_fixture_sentinel_is_derived_into_canary_tokens` 调 `_derived_with_corpus("specifier", fixture)` 未传 `corpus`（默认 `""`），其 docstring「且不碰撞语料」强于实际入参；
- `test_fixture_layer_negative_case_has_four_faces_not_leaked` 跑真实 CLI 但只断言 4 行 `leaked=false`，未断言 `SENTINEL in CLI tokens`（若未来语料误把隐藏串并入碰撞集导致哨兵被剔除，仅靠这两个方法仍可能变绿）；
- **当前实现真实满足**：verifier 独立按真实 CLI 语料复算确认 `sentinel in tokens == True`、`sentinel in corpus == False`（56 tokens；`.rddf/reviews/design-e2e-acr3-fixture-negative-verify.md` §2 C2）。
- 因此 `[x]` 成立，但 ADR AC-R3 注 / Verification 同步注如实注明「真实 CLI 语料下哨兵留存由 verify `c8f3820` 独立复算确认」；持久化联动断言列为后续可选 test-only 加固（见 §五 遗留）。

## 二、oracle 第 1 轮（`REJECT` · 仅锚点缺陷）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **BLOCKER-1** | 落点/锚点歧义：① Status 指针加在行尾 `|` 之外；② 审稿报告行同；③ AC-R3 追加点可能落到行中第一个句号；④ Verification 同步注缺独立空行会被 CommonMark 合并；⑤ 转正报告矩阵行追加点、结论边界无日期「保持 `[ ]`」注、遗留条追加点 | **已按 oracle 给定锚点逐字修订**：① Status 指针改在 `） |` 之前；② 审稿报告指针改在 ` |` 之前；③ AC-R3 仅在**行末最后一个句号**之后追加（原判据文本逐字节保留，已程序化核对 `nl.startswith(ol.replace('- [ ] ','- [x] '))`）；④ Verification 同步注前后各留空行，独立 blockquote；⑤ 矩阵 AC-R3 注在行末 ` |` 之前；结论边界句后追加带日期转正时点注；遗留条用精确子串替换 | ADR `:7,:8,:12,:13,:14,:165-170,:171`；转正报告 `:82,:88,:103` |
| **SHOULD_FIX-1** | Verification 同步注把 `test_leak_mutation_*` 与「检测器判红自检」并列，口径不精确 | **已分开**：检测器四观察面判红自检 = `test_kernel_runner.py::P7bCanaryTest::test_detector_red_self_check_per_observation_face`；`test_leak_mutation_*` 与 `FatalConsumptionTests` 归「L4 失败 / CLI 非零 / 不续轮断言」 | ADR Verification 同步注 + AC-R3 行尾注 |
| **SHOULD_FIX-2** | 新建同步报告须补全：8 项未勾清单；区分「范围保留」与「实质缺口」；4 个遗留条目；验证记录区分引用 verifier 结果 vs 本批实测 | **已按 oracle 要求写入本报告**（见 §三 / §四 / §五）；oracle/critic 判定行在本报告回填真实原文 | 本报告 |
| **SHOULD_FIX-3** | 需 critic `arch` 档（非 `archive` 档），审实际 git diff | **已照办**：本批硬边界清单 + 工作树实际 diff 送 critic（`arch` 档）；零 BLOCKER 后回填判定行原文并同一提交落盘 | 审稿链 + critic 第 1 轮段 |
| **NIT-1** | AC 映射行裸类名补全路径 | **已改**：`compiler/tests/test_prompt_retry_canary.py::FixtureLayerCanaryNegativeTests` | ADR `AC 映射` 行 |
| **NIT-2** | Status 行进一步膨胀 | **采纳但本批不删减历史审稿史**（避免越界，按先例登记） | 登记 |

## critic 第 1 轮（`arch` 档 · 轮 1）

**结论**：`APPROVE` · `mergeable: yes` · `scope_exceeded: false` · **BLOCKER 零** · **SHOULD_FIX 无新增**。

**逐 focus 实读确认（摘要）**：
1. **AC-R3 勾选资格**：勾选口径下全子句载体落实（夹具层派生负例 `FixtureLayerCanaryNegativeTests` 2 方法 / `4889cfb`；判红自检独立在 `test_kernel_runner.py::P7bCanaryTest`；新类未引用 `P7bCanaryTest` ⇒ 两类分别存在、内核自检不单独冒充）；超额宣称检查通过——CLI 路径测试未断言 `SENTINEL in tokens`，但 ADR AC-R3 行尾注与同步报告 §一「证据拼接边界」均如实注明该点由 verify `c8f3820` 独立复算确认（`sentinel in tokens == True` / `sentinel in corpus == False` / 56 tokens）。
2. **元数据一致性**：实测 1 `[x]` / 8 `[ ]` 与 Status「1/9（AC-R3 已勾；AC-R1 / AC-R2 / AC-R4–AC-R9 仍未勾）」、AC 映射、验收证据（带时点口径）、Verification 同步注（独立 blockquote）、同步报告 §三、转正报告 3 处带日期续注全部一致；引用提交 `4889cfb`（测试）/ `c8f3820`（verify）与计数吻合；2026-12-27 转正注「均未勾」原文保留且被 2026-12-28 同步注显式标注为转正时点陈述。
3. **范围与历史保真**：diff 实读仅 ADR-013 元数据 5 行 + Verification 同步注 + AC-R3 行（原判据两侧逐字节相同）、转正报告 3 行带日期续注、新报告 1 个；决策正文 / 选项表 / 后果章 / ADR-002 / `openspec/changes/` 零改动。

**NITS（登记不阻断）**：
- `.rddf/roadmap.md:161`「Verification 复选框（AC-R1–AC-R9）均未勾选」是本批同步后仓内唯一残留口径矛盾点；planner 落地后 `grep -n '均未勾选' .rddf/roadmap.md` 应为 0 命中（见 §五 移交）。
- `compiler/tests/test_prompt_retry_canary.py:542` docstring 与实参不符（可选 test-only 加固，见 §五）。

**预算**：本批 oracle 1 轮（REJECT → 纯锚点修订，oracle 明示免复审）+ critic 1 轮（`arch` 档，零 BLOCKER）⇒ 收口，不占用转正批次已登记的轮次。

## 三、Verification 同步后逐 AC 状态

| AC | 复选框 | 状态 / 原因摘要 |
|---|---|---|
| **AC-R3** | `[x]` | 2026-12-28 同步批次勾选：夹具层派生负例 `FixtureLayerCanaryNegativeTests`（`4889cfb`，verify `c8f3820`）+ 检测器四观察面判红自检 + L4 失败 / CLI 非零 / 不续轮断言（见 §一） |
| AC-R1 | `[ ]` | 实质缺口：实施偏差 #1（判据扩为要求 `granted_tools()` 授予面正面证据）；宿主 A（`host-session`）授予面不可观测 ⇒ P-7a 恒 `undecidable`（转正报告 AC-R1 行） |
| AC-R2 / AC-R6 / AC-R8 | `[ ]` | **本批硬范围冻结保持 `[ ]`**（既有持久载体见转正报告 AC-R2/R6/R8 行：`ReadSideEffectTest` 5 / `ReadSideSurfaceTest` 4 / `P7bCanaryTest`；是否后续按勾选口径勾选属另一批次） |
| AC-R4 | `[ ]` | 实质缺口：`P8ProbeTest` 全经 `spawn_isolation_probe` 替身直接返回注入 `read_errno`，未真实 spawn 隔离 uid 子进程执行 `os.open`，更未做视图隔离实测（转正报告 AC-R4 行） |
| AC-R5 | `[ ]` | 实质缺口：「声称异构时 + P-3」在仓库内无对应机制 ⇒ P-3 仍非致命（转正报告 AC-R5 行） |
| AC-R7 | `[ ]` | **本批硬范围冻结保持 `[ ]`**（文档同步已落盘；登记判据文本「ADR-002 … §6 失败分流」落点笔误，真源在 patch 协议 §6；转正报告 AC-R7 行） |
| AC-R9 | `[ ]` | 实质缺口：①–⑧ 及 stub e2e 有载体，但 ⑨「真实 S1 正常产出」取证口径为 schema 合法非空 S1 patch 夹具经本地 stub HTTP（非真实模型 live）；**门槛 12 仍为起步值**（实测误报 ⇒ 只许上调）；检测力边界（B 侧三处置、`tool_trace` 恒空、不扫字典键名、仅全串连续命中） |

**合计：勾选 1/9（AC-R3），未勾 8/9。**

## 四、验证记录

**本批文档改后实测（architect 本会话执行，`PYTHONDONTWRITEBYTECODE=1`）**：

| 项 | 命令 | 结果 |
|---|---|---|
| 文档/元数据守卫 | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_adr_metadata.py compiler/tests/test_predicate_source.py compiler/tests/test_single_impl.py compiler/tests/test_data_ownership.py -q` | **75 passed** |
| 相关测试复跑 | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_prompt_retry_canary.py compiler/tests/test_kernel_runner.py::P7bCanaryTest -q` | **20 passed, 4 subtests passed** |
| 夹具完整性 | `sha256sum -c compiler/fixtures/SHA256SUMS` | **7/7 OK**（非 OK 行 0） |
| 勾选计数 | `grep -c '^- \[x\] \*\*AC-R' docs/adr/ADR-design-013-read-isolation.md` / `grep -c '^- \[ \] \*\*AC-R' …` | **1 / 8** |
| 行数上限 | `wc -l docs/adr/ADR-design-013-read-isolation.md` | **196**（≤ 250） |
| 改动范围 | `git diff --stat`；`git diff -- docs/adr/ADR-design-002-execution-backend.md openspec/changes/` | 仅 ADR-013（M）+ 转正报告（M）+ 本报告（新建）；ADR-002 / openspec 零 diff |
| AC-R3 判据文本保真 | 程序化核对新行 `startswith(旧行.replace('- [ ] ','- [x] '))` | 通过（原判据逐字节保留，仅行尾追加 `✓ …` 注） |
| 其余 8 条 AC 行 | 程序化逐行比较 HEAD 与工作树 | 逐字节相同（零改动） |

**引用的 verifier 结果（提交 `c8f3820`，非本批新增实测）**：`compiler/tests/test_prompt_retry_canary.py` 17 passed（新增类 2 passed）；`compiler/tests` 533 passed / 6 subtests（命令含 `--ignore=compiler/tests/live_e2e_test.py`）；`workflow-transformer/design/tests` 449 passed / 52 subtests；真实 CLI 语料下 `sentinel in tokens == True`、`sentinel in corpus == False`（56 tokens）。

## 五、遗留（移交 / 本批不改）

- **planner（本批写集外）**：`.rddf/roadmap.md:161` 仍写「Verification 复选框（AC-R1–AC-R9）**均未勾选**」⇒ 需改为「Verification 复选框：AC-R3 已勾选（1/9），其余 8 项保持 `[ ]`」并加本同步报告指针（先例：`ADR-design-013-acceptance-review.md` 移交段 / `ADR-design-008-verification-sync.md:88`）。
- **`ADR-design-002`**：仍 `Proposed`（零改动；其转正判定权归 ADR-002 自身，受 BL-19 前置约束）。
- **归档 change AC-R3 判据文本冻结不改**：`openspec/changes/archive/2026-12-26-design-e2e-read-isolation/proposal.md:35` 的 AC-R3 文本与 `- [ ]` 保持原样；其「现行 AC-R3 严于归档 change AC-R3」的映射差**仍存在**（已在 AC 映射行与转正报告矩阵行注明）。
- **可选 test-only 加固**（builder 后续，非阻挡）：① 在 CLI 路径用 spy 断言 `SENTINEL in tokens`（实际派生 tokens）；② `test_fixture_sentinel_is_derived_into_canary_tokens` 传 `_corpus_for_cli` 真实语料；③ 修正该测试 docstring「且不碰撞语料」与实参不符的表述（`test_prompt_retry_canary.py:542`）。
- **其余未勾 AC**（AC-R1 / AC-R2 / AC-R4–AC-R9，共 8 项）：逐项原因见 §三；AC-R4（真实隔离 spawn / 视图隔离）与 AC-R9 ⑨（真实模型 live 实测 + 门槛 12 锁定）为关键残余，另立批次。
