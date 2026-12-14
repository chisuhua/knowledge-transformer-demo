# design-adr010-carrier · 验收报告（builder 角色内建验收）

> 落点：`prompts/build.md`「审查配对」——`builder` 的固定审查者是**角色内建的 verifier**
> （非 subagent），报告落 `.rddf/reviews/<change>-verify.md`。
> 执行人：builder（主会话，非被派发后端 ⇒ 不写 `HANDOFF:` 首行）
> 日期：2026-12-14
> 关联：`.rddf/reviews/design-adr010-carrier-discovery.md`（实施期发现，已闭合）

## 一、判据来源（按优先级）

1. **用户本次明确给出的验收条件**（本会话任务文本：五份夹具各加一道合规架构选型题 +
   补 `assesses.note` + 同批重算 2 份 plan 夹具与 `SHA256SUMS` + 测试侧同批翻转 +
   关闭提交独立一次）
2. **`openspec/changes/design-adr010-carrier/proposal.md` 的 `## 验收标准` 段**
   （`AC-C0-1` … `AC-C0-9`）

⇒ 逐条判定如下。**证据要求**：每条至少 1 条工具证据；无工具证据者一律记
「**人工核对，非机器判据**」，不得记作已机器验证。

## 二、逐条判定

| AC | 判定 | 证据（命令 → 结果） |
|---|---|---|
| **AC-C0-1** 五份夹具各恰好一道满足定义 D 的 CHOICE；`options[]` == `OPTION` 全集（不过滤，D24）；`recommendation.option` ∈ `OPTION.id` 且 ∉ 硬违反集；`label`/`difference`/`consequence` **逐字节** == 派生输出；`impact[]` == `[]`；A 类（`id` 取该图最小未占用 `C-0NN`、`deadline_stage=GATE2`、`default_if_silent == recommendation.option`）；B 类（`status=user_chosen`、`chosen` ∈ `options[].option_id`、`info_snapshot_hash` 非空）；C 类（三个文本非空 / 无占位符 / 引用存在；`decider`/`beneficiary` ∈ `SH.id` 且 `decider.can_express == true`；`decider ≠ beneficiary` ⇒ `proxy_note` 非空且引用主体 == `beneficiary`） | ✅ **通过**（机器部分 + 人工部分，见下） | 机器：`compiler/tests/test_landing_order.py::Change0ContentTest::test_fixture_diff_is_only_the_carrier_and_notes` → ok（覆盖「恰好 1 个 CHOICE / `options[]` == 全集 / 既有节点零差异 / `default_if_silent == rec` / 主体准入 / 三文本形态与引用 / `info_snapshot_hash` 非空 / 硬违反集」）。人工：一次性核对脚本逐图 38–40 项（`label`/`difference`/`consequence` 按 ADR-010 §2 规则重算后**逐字节相等**）——**脚本未提交**（路径集相等会红），见 §四 |
| **AC-C0-2** 派生确定性：颠倒 `decomposition`/`mechanisms` 声明顺序 ⇒ 输出逐字节相同；推荐项自身输出 `"基准项(推荐)"`；空段仍输出 `+[] -[]` | ⚠️ **人工核对，非机器判据** | 无实现 ⇒ 无可执行载体（派生规则未实现，属 `design-e2e-runtime`）。人工：按 §2 规则用**集合语义 + 字典序升序**重算后逐字节相等（`sample`/`case`/`case2`/`case3`/`case4` 各 3 个候选全过）；推荐项自身 = `"基准项(推荐)"`（五图一致）；**空段已被夹具实际触发**：`case4` 的 `O-003` → `Δdecomposition: +[] -[quota]`（空 `+[]` 仍输出） |
| **AC-C0-3** `assesses` 边（12/15/21/12/15 条）全带非空 `note`；**条数不变**且**除 `note` 外无其他键差异** | ✅ **通过**（机器） | `Change0ContentTest::test_fixture_diff_is_only_the_carrier_and_notes` → ok（边差分只允许 `note` 键、其余键差异即红、空 `note` 即红）；另：逐图计数 12/15/21/12/15 与基线一致 |
| **AC-C0-4** `SHA256SUMS` 是**重算**而非重新生成：条目数与路径集不变，只更新确实变更的条目 | ✅ **通过**（机器） | 清单 diff 只动 5 行（五份 `graph.json`），`graph.schema.json` 的行**未变**；`sha256sum -c compiler/fixtures/SHA256SUMS` → 6/6 OK |
| **AC-C0-5** I12 反例六条 | ⛔ **被阻塞**（非本 change 可判） | 校验器尚未实现 I12（`validate.py` 未动）⇒ 属 change `design-gate-machine`。**显式标注为阻塞，不勾作已验证** |
| **AC-C0-6** 候选入题 + 选择期阻断 | ⛔ **部分阻塞** | (i) 半边**已满足**（人工核对：被违反候选仍在 `options[]` 内，且未落在 `recommendation.option`/`chosen` 上）；(ii) 不可选清单结构属 ADR-008 未生效；(iii) 需 P2c 求值 ⇒ 属 `design-gate-machine`。**未机器验证** |
| **AC-C0-7** 回归与状态翻转面 | ✅ **通过**（机器） | ① 34 项基线名称集合不变：`compiler/tests/test_data_ownership.py::DataOwnershipRegressionBaselineTest` → OK；② `Positive.test_all_cases_pipeline` 已翻为「投影成功」且断言 `top3_regrets == 被推荐 OPTION 的 costs[:3]`（**方法名未改**）⇒ `design/tests` 88 全绿；③ 两条「无载体前提」测试改用**合成无载体图**（候选标识换自由串）保留判据语义，**未删**（改名 `test_synthetic_graph_without_carrier_aborts_with_zero_artifacts`，并在 change A 提案 AC-A2/AC-A3 注记）；④ 沙箱 `run_all_system.sh` 五案例各输出 `OK=13/16` 的 artifact 校验段 ⇒ 投影成功后**确实**跑满四级、`check_artifacts.py` **被调用** |
| **AC-C0-8** 提交边界：路径集**相等** + 解析级内容判据 + plan 级联 + 新增 CHOICE 的 I12⑥⑦⑧⑨ | ✅ **通过**（机器） | `ChangePathSetTest::test_change0_path_set` → ok（窗口路径集**恰等于** `FROZEN_0`；逐提交自检：`git diff-tree --no-commit-id --name-status -r c4fe6d2` = 8 个路径，与 `FROZEN_0` 完全相同、状态全 `M`、不含 `graph.schema.json` / `artifacts/**` / `handoff.json`）；`Change0ContentTest` 两条 → ok（逐图内容判据 + plan 夹具只差 `design_hash` 与 `critical_path` 且二者字符串相等） |
| **AC-C0-9** C 类形态与引用完整性（作用域限架构选型题） | ✅ **通过**（机器 + 人工） | 机器：`Change0ContentTest`（三文本非空 / 无占位符 / 引用存在 / `decider`∈SH 且 `can_express` / `decider≠beneficiary` ⇒ `proxy_note` 引用主体 == `beneficiary`）；人工：既有 6 条非空 `proxy_note`（值层题）**未被波及**（内容判据作用域限 P7，五图 validate FAIL=0） |
| **ADR-010 AC5** 派生确定性 | ⚠️ **人工核对，非机器判据** | 同 AC-C0-2（派生规则未实现 ⇒ change 0 处无机器载体） |
| **ADR-010 AC1(b)** 提交边界 + 解析级内容判据 | ✅ **通过**（机器） | 同 AC-C0-8 |
| **ADR-011 AC8** 关闭提交：路径集 == 60 份交付包全集、状态全 `M`、不混夹具/代码、内容由投影产生 | ✅ **通过**（机器） | `DeliveryFreshnessTest` 三条全 ok：存在性（change 0 已落地 ⇒ 关闭提交存在）、路径集（`git ls-files` glob 全集 60 = 提交路径集，状态全 `M`）、内容（固定注入串重跑 ⇒ 逐字节相等，**连跑 6 次全绿**） |

## 三、失败项与路由

| 项 | 状态 | 路由 |
|---|---|---|
| `AC-C0-5` / `AC-C0-6` | **被 `design-gate-machine` 阻塞**（校验器未实现 I12/P2c；ADR-008 未生效） | 非本 change 的实施缺口；本报告**显式标注**，未勾作已验证 |
| `AC-C0-2` / `ADR-010 AC5` | 无机器载体 | 人工核对；派生规则的可执行载体属 `design-e2e-runtime` |
| 实施期发现的投影器非确定性 | **已闭合**（用户 2026-12-14 裁决「就地修复」） | 见 `.rddf/reviews/design-adr010-carrier-discovery.md`；修复提交 `abadd36`（`project.py` 一行：`for d in hard` → `for d in sorted(hard)`），位于 change 0 窗口**之前** |

**本 change 无「实现缺失」类失败项** ⇒ 不需回 builder 重做；**无「proposal 与实现不符」** ⇒ 不需回 planner。

## 四、遗留清扫（本次范围内）

| 清扫项 | 结果 |
|---|---|
| TODO / FIXME / XXX | 无 |
| 临时调试输出（`print` / `breakpoint` / `pdb`） | 无（`git diff` 全量扫描：0 处新增） |
| 注释掉的代码 | 无 |
| 被 skip 的测试 | **0 个新增 skip**（`compiler/tests` 87 项中 7 项 skip 全部为**既有**的「步骤尚未落地」类；change 0 落地后 `test_change0_path_set` 由 skip 转实判） |
| 未替换的 mock / 测试替身 | `test_projection.py::carrier_graph()` 已由「加一道载体」改为「**换掉**夹具自带的那道载体」（否则一道图两道载体 ⇒ P7 阻断）；语义保留、docstring 已同步 |
| 一次性脚本 | 夹具生成脚本与派生核对脚本**只存在于 `/tmp/opencode/`**，**未提交**（提交路径集必须恰等于 `FROZEN_0`） |
| 半截实现 / 临时 fallback 分支 | 无 |
| 范围外的历史遗留 | **未处理**（BL-12 / BL-13 / BL-14 / R3 / R5 / BL-10 / allowlist 域实现 —— 按任务要求不顺手做） |

## 五、验证记录（工具证据汇总）

```
python3 -m unittest discover -s compiler/tests                 → Ran 87, OK        （连跑 6 次全绿）
python3 -m unittest discover -s workflow-transformer/design/tests → Ran 88, OK
python3 -m unittest discover -s workflow-transformer/plan/tests   → Ran 21, OK
python3 -m unittest discover -s workflow-transformer/exec/tests   → Ran 16, OK
sha256sum -c compiler/fixtures/SHA256SUMS                      → 6/6 OK
沙箱 bash run_all_system.sh                                     → 全系统通过（design 五案例四级 + 契约 + 88 + plan 21 + exec 16）
git diff-tree --no-commit-id --name-status -r c4fe6d2          → 8 个路径 == FROZEN_0，状态全 M
git diff-tree --no-commit-id --name-status -r 09f3f40          → 60 个交付包路径，状态全 M
python3 design/validate.py design/<case>/graph.json × 5        → FAIL=0（五案例全绿）
```

## 六、已用轮次

**1 轮**（builder 自查 → 发现投影器非确定性 → 用户裁决 → 返工 1 次 → 复验全绿）。
verifier 上限 3 轮，未超。
