# 新会话交接：ADR-010 已 Accepted，开工 change 0（2026-12-14 · 第 3 份）

> 用法：把下方「═══ 提示词 ═══」整段复制给新会话即可，**不需要读任何前序对话**。
> 触发场景：`ADR-design-010` 已转 `Accepted`、change 0 已解除 `blocked`，链路只剩「change 0 → 关闭提交（重投影）」。
> 与第 1/2 份的关系：第 1 份（`2026-12-13-change0-next-session.md`）的「任务 2」**已被本份取代**（其写的「夹具侧留 `status: pending`」与「`options[]` 排除 violated」都是错的，见下「三个坑」）。

═══ 提示词 ═══

## 你的任务（一句话）
实施 change **`design-adr010-carrier`**：给五份主夹具各加**一道合规的架构选型题** + 补 `assesses.note` + 同批重算 2 份 plan 夹具与 `SHA256SUMS`。**不写任何产品代码**（`project.py` / `validate.py` 一行都不动）。

## 第一个动作：确认角色（须用户口令，不得自切）
change 0 是**实施**，归 `builder`。若当前不是 builder：
```
~/.config/opencode/scripts/role-switch.sh builder --by user --session "$OPENCODE_SESSION_ID"
```
（`architect` 角色**不得**做本任务；发现自己是 architect ⇒ 停下向用户要口令。）

然后跑基线，**应当全绿**：
```bash
python3 -m unittest discover -s compiler/tests                      # 期望 87 项 / 7 skipped
python3 -m unittest discover -s workflow-transformer/design/tests    # 期望 88 项
sha256sum -c compiler/fixtures/SHA256SUMS                            # 期望 6/6 OK
```

## 必须保持的现状（已实测，别凭怀疑推翻）
- `HEAD = 69eb345`（或其后），52 commits，工作树干净，**无 remote（不要 push）**。
- `ADR-design-010` = **`Accepted`**；change 0 = **可开工**（`roadmap.md` 已改）。
- 五份夹具当前**没有**满足定义 D 的 CHOICE（投影 fail-closed 是期望态）；`assesses` 边 **12/15/21/12/15 条、带 `note` 的 0 条**。
- 纯净树 `plan/tests` **4 项红** = **BL-6 窗口态**（不是故障）：`handoff.json` 停在 `b274e5a`，而 plan 夹具的 `design_hash` 已按当前 `h(g)` 重算。

## 先读这些（顺序即优先级，只读这 4 份就够）
1. `docs/adr/ADR-design-010-selection-carrier.md` — **§1（候选入题 + 三步序列 + 中间态规则）、§2 派生规则、§2.1 三类归属、§4 I12⑥⑦⑧⑨、AC1(b) / AC5 / AC9 / AC11**
2. `openspec/changes/design-adr010-carrier/proposal.md` — `AC-C0-1` … `AC-C0-9`（**你的验收标准**）
3. `compiler/tests/test_landing_order.py` — `change0_content_violations`（**逐图内容判据，会逐条验你**）+ `FROZEN_0`（提交路径集）
4. `.rddf/roadmap.md` 的 **BL-6 / BL-12 / BL-13 / BL-14** 四行（窗口态与已知残留）

## 逐图期望值（已实测给出，照填即可）
| 夹具 | 新题 `id` | `chosen`（= `selected_as` 主体） | `recommendation.option` | `default_if_silent` | `decider` / `beneficiary` | `proxy_note` |
|---|---|---|---|---|---|---|
| sample | **C-003** | `O-001` | `O-001` | `O-001` | `SH-001` / `SH-001` | `""` |
| case | **C-004** | `O-001` | `O-001` | `O-001` | `SH-001` / `SH-001` | `""` |
| case2 | **C-004** | `O-002` | `O-002` | `O-002` | `SH-002` / `SH-001` | **必填**，见下 |
| case3 | **C-003** | `O-002` | `O-002` | `O-002` | `SH-002` / `SH-001` | **必填**，见下 |
| case4 | **C-003** | `O-002` | `O-002` | `O-002` | `SH-001` / `SH-001` | `""` |

- `proxy_note`（仅 `decider ≠ beneficiary` 的两图）：**必须引用一个受益人持有的 `V-*` / `N-*` id**（`N` 看 `subject`、`V` 看 **`attributed_to`** —— `source` 是出处不是主体）：
  - `case2`：受益人 `SH-001` 无 VOICE ⇒ 用 `N-001` / `N-002` / `N-003`（`subject=SH-001`）
  - `case3`：受益人 `SH-001` ⇒ 用 `V-006`（`attributed_to=SH-001`）或 `N-001` / `N-003` / `N-004`
- 其余字段：`status` = **`user_chosen`**（**不得 `pending`**：命中 I5 ⇒ 五案例 `test_all_cases_validate_clean` 全红；也**不要**用 `defaulted` —— 那要求 G2 事件 `basis=self_approved`，夹具无台账 ⇒ 只能记 `skipped`）；`deadline_stage` = `GATE2`；`info_snapshot_hash` 非空（与既有题同形的占位值即可）；`question` / `recommendation.reason` / `flip_condition` 非空、**不含未解析占位符 `{…}`**、文中出现的 `O-###` / `SH-###` / `V-###` / `N-###` **必须真实存在**；`options[].impact[]` = `[]`（或省略）。
- `options[]` = 该图 **`OPTION` 全集**（`O-001`/`O-002`/`O-003`，**不过滤** —— 这是偏离 **D24**）；四个派生字段按 010 §2 **逐字节**：
  - `label` = `"{OPTION.id} · {instance} · {style}"`
  - `difference` = 对**非推荐项**：`Δdecomposition: +[…] -[…]; Δmechanisms: +[…] -[…]`（**分段输出**、集合元素**字典序**、空段仍输出 `+[] -[]`）；对**推荐项自身**：`"基准项(推荐)"`
  - `consequence` = `"代价: " + costs 按数组原序以 "; " 连接`
  - ⚠️ **`difference` 是唯一容易写错的一项**：照规则算，别凭感觉写。

## 三个踩过的坑（都已实测，别再踩）
1. **`status=pending` 一定红**：`validate.py` 的 I5 对 pending CHOICE 直接 FAIL（`[FAIL] I5 归属性`）。
2. **窗口内直接跑 `plan/gen_fixtures.py` 会假绿**：它读**磁盘上的** `design/<case>/handoff.json`（`gen_fixtures.py:8`）⇒ 把旧哈希抄进 plan，`validate_plan` 反而**变绿**而 plan↔图失配。**正确做法**：
   ```bash
   # 在临时副本里：先按固定注入串重算 handoff，再跑生成器，取回 2 份 plan.json
   PROJECT_CLOCK=1970-01-01T00:00:00Z python3 design/handoff.py design/case2/graph.json
   python3 plan/gen_fixtures.py          # 只在临时树里跑
   ```
   **仓库内的 `handoff.json` 一律不动**（`ADR-011` AC8 第 6 条：它属于**关闭提交**）。
3. **`SHA256SUMS` 是「重算」不是「重新生成」**：条目数与路径集不变，只更新确实变了的文件哈希（5 份 `graph.json`；schema 未动 ⇒ 它的哈希**不得**变）。

## 要做的事（五步，每步自验）
1. 五份 `workflow-transformer/design/{sample,case,case2,case3,case4}/graph.json`：各加**恰好一道**架构题（期望值见上表）。
2. 同一五份图：给**全部** `assesses` 边补非空 `note`（12/15/21/12/15 条；**条数不变 + 除 `note` 外无其他键差异**）。
3. 2 份 plan 夹具（`workflow-transformer/plan/{case2,case4}/plan.json`）：`design_hash` 与 `critical_path.computed_from` 按上面的**临时树流程**重算（二者**字符串相等**）。
4. `compiler/fixtures/SHA256SUMS`：**重算**。
5. 测试侧（**同批**，否则回归红）：
   - `design/tests/test_regression.py:71` `test_all_cases_pipeline`：断言体从「预期 fail-closed」翻成「投影成功」（产物 = 被推荐 OPTION 的 `costs` 前 3 项，无套话）；**方法名不得改**。
   - `design/tests/test_projection.py:204` `test_fixtures_have_no_carrier_and_abort_with_zero_artifacts` 与 `:218` `test_no_carrier_reason_is_reported`：这两条以「夹具无载体」为前提 ⇒ 改用**合成的无载体图**（把某图的架构题 `option_id` 换成自由串）以保留判据语义，**不要删**（它们**不在** 34 项基线名集合内，可改名）。

## 提交边界（`AC-C0-8`，有机器判据，逐提交验）
- 路径集**必须恰等于** `FROZEN_0` = 5 份 `graph.json` + 2 份 plan 夹具 + `SHA256SUMS`（**相等**语义，多一个路径就红）。
- **内容判据**（`change0_content_violations`，逐图）：`nodes` 增集恰为 1 个 `CHOICE` 且删集为空；`edges` 增删集为空且差异**只**落在 `assesses` 边的 `note`；**既有节点字段差异集为空**（⇒ 不能顺手改 `data_ownership`）；`options[] == OPTION` 全集；`default_if_silent == recommendation.option`；主体 ∈ `SH.id` 且 `decider.can_express == true`；三个文本非空且引用存在；`info_snapshot_hash` 非空。
- **不得**含 `graph.schema.json`、**不得**含 `artifacts/**` 或 `handoff.json`。
- 自验用 `git diff-tree --no-commit-id --name-status -r <sha>`（**不带 rev 的 `git diff` 是「工作树 vs 索引」⇒ 恒空 ⇒ 判据恒假**）。

## 命令速查
```bash
# 全系统回归 —— 必须在沙箱（参考树会就地写盘）
tmp=$(mktemp -d /tmp/opencode/kt-XXXX); tar --exclude='__pycache__' -cf - workflow-transformer | tar -xf - -C "$tmp"
(cd "$tmp/workflow-transformer" && PYTHONDONTWRITEBYTECODE=1 bash run_all_system.sh); chmod -R u+w "$tmp"; rm -rf "$tmp"

# 守卫 / 夹具字节守卫 / 落地顺序与内容判据
python3 -m unittest discover -s compiler/tests
sha256sum -c compiler/fixtures/SHA256SUMS
python3 -m unittest compiler.tests.test_landing_order -v
```

## 不要做的事
- 不要在工作树内跑 `run_all.sh` / `run_regression.sh`（会重写派生文件）—— 用上面的沙箱。
- 不要手改 `design_hash`；不要动 `handoff.json`；不要改 `graph.schema.json`。
- 不要为了让纯净树 `plan/tests` 变绿而刷 handoff（那是 **BL-6 窗口**，关闭提交落地后自动消失）。
- 不要 `git push`（无 remote）。
- 不要改 `project.py` / `validate.py` / 任何 `.py` 实现（本 change 是数据侧）。
- **AC5 在 change 0 处没有可执行载体**（派生规则没有实现）⇒ 只能人工 / 一次性脚本核对；**脚本不得提交**（路径集相等会红），并在验收报告里写明「AC5 为人工核对，非机器判据」，**不要**勾成已机器验证。

## 完成后只剩一件事：关闭提交（**独立一次提交**，别并进 change 0）
`ADR-011` **AC8**：change 0 落地后，**第一个触及交付包路径的提交**必须**恰好一个**独立提交，路径集 == `git ls-files 'workflow-transformer/design/*/artifacts/*.json' 'workflow-transformer/design/*/handoff.json'` 的**全集**（55 + 5 = **60**）、状态全 `M`、**不得**混夹具/代码、**不得**空提交；内容必须**由运行投影产生**（固定注入串 `PROJECT_CLOCK=1970-01-01T00:00:00Z` 跑 `project.py` + `handoff.py`）。判据 = `compiler/tests/test_landing_order.py::DeliveryFreshnessTest`（窗口关闭后自动从 `skip` 转硬绑定）。

## 未闭项（**不阻断** change 0，别顺手做）
~~**BL-12**（真源 P1 按 `chosen` 当下标取值，是 bug）~~ **✅ 已修（2026-12-15，architect 批次 `ebc6535`；真源改为按 `option_id == chosen` 匹配，留痕 `.rddf/reviews/bl16-bl12-truth-source.md`）**、**BL-13**（值层题缺 `info_snapshot_hash` 静默 skipped）、**BL-14**（值层题 C 类字段无内容判据）、**R3**（improvement 措辞同步，归 planner）、**R5**（ADR-012 三处文本）、**BL-10**（谓词守卫跳过代码围栏）、**allowlist 条件化写集的域实现**（属 `design-e2e-runtime`）。

## 判据速查（改完后哪些会变）
| 判据 | change 0 之前 | 之后 |
|---|---|---|
| `design/tests` 总数 | 88 | 88（两条改写，不增减） |
| `Positive.test_all_cases_pipeline` | 预期 fail-closed | **投影成功**（`costs` 前 3 项，无套话） |
| `Positive.test_all_cases_validate_clean` | 绿 | 仍绿（**别留 `pending`**） |
| `compiler/tests` | 87 | 87（`test_change0_path_set` 由 `skip` 转实判） |
| 纯净树 `plan/tests` | 4 红（窗口态） | 仍红，**直到关闭提交** |
