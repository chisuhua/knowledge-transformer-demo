# 新会话交接：change A 已完成，进入 change 0（2026-12-13 · 第 2 份）

> 用法：把下方「═══ 提示词 ═══」整段复制给新会话。它是自包含的，不需要读本轮对话历史。
> 触发场景：上一会话把 `design-projection-hardening`（change A）实施完毕，链路只剩「change 0 → 重投影」。

═══ 提示词 ═══

> ⚠️ **本交接已被 2026-12-14 的审稿轮部分取代**（原文照留、不改写）。差异三处，以 `.rddf/roadmap.md` 的 BL 表 + `.rddf/reviews/ADR-design-010-selection-carrier.md` 的「第 5 版」段为准：
> ① **任务 1 已做**（用户批准开轮：oracle 第 2 轮 + critic 第 4 轮，均 `REJECT`；整改按**路径 B** ⇒ `ADR-010` 仍 `Draft`、change 0 仍 `blocked`）。
> ② **BL-1 / BL-2 已裁决**；新发现 **BL-8**（已由偏离 **D24** 闭合）与 **BL-9**（**未闭**）。
> ③ 下文「任务 2」写的**夹具侧留 `status: pending`** 是错的 —— 实测命中 **I5** ⇒ `test_all_cases_validate_clean` 五案例全红；且 `options[]` 不再是「排除 violated」，而是 **`OPTION` 全集**（D24）。
> ⇒ 动手前先读 **BL-9**：010 §2 未规定 CHOICE 节点自身六个必填字段的取值来源，闭合前 change 0 不得实施。

> ④ **本交接的「任务 2」已由第 3 份交接取代** ⇒ `.rddf/handoffs/2026-12-14-change0-implementation.md`（`ADR-010` 已 `Accepted`、change 0 已解除 `blocked`；那份含逐图期望值与三个已实测的坑）。
## 你的任务

在仓库 `/workspace/main/knowledge-tranformer` 继续推进 **design 维度的端到端（E2E）智能体**：输入一句用户需求 → 输出架构设计 + ADR。

当前状态：**三个 change 已落地两个**（`design-adr012-data-ownership` ✅、`design-projection-hardening` ✅），下一步是 **change 0（`design-adr010-carrier`）**，它落地后紧接着一次**重投影提交**——那一步会关掉一个**此刻处于开启态**的陈旧窗口（见 BL-6）。

## 必须保持的现状（我已实测确认，不要凭怀疑推翻）

```
HEAD = 34c91e7  共 28 个 commit  工作树干净  从未 push（仓库无 remote）
```

| 验证 | 命令 | 期望 |
|---|---|---|
| 全系统回归（**必须在沙箱**） | 见下方「命令速查」 | design **82** / plan **21** / exec **16** 全绿 |
| 守卫测试 | `python3 -m unittest discover -s compiler/tests` | **62 项**（4 skipped） |
| 夹具字节守卫 | `sha256sum -c compiler/fixtures/SHA256SUMS` | **6/6 OK** |
| 交付包份数 | `git ls-files 'workflow-transformer/design/*/artifacts/*.json' \| wc -l` | **55**（+ handoff **5** = 60） |

其它已实测事实（别当开放问题）：

- `ADR-design-011` = **`Accepted`**；`ADR-design-012` = **`Proposed`**；001 / 003 / 008 / 009 / 010 仍 **`Draft`**
- change `design-projection-hardening` 的提交是 **C1–C7 七个**（`bdc5ccf` `cab36b0` `bf85396` `8b4f28a` `b227156` `1582c83` `b33d653`）
- `project()` 现在**必然 fail-closed**：五份夹具里没有架构选型载体 ⇒ 退出码 2 + `MISSING_ARCH_RECOMMENDATION` + **零 artifact 写出**。这是 `ADR-003` **AC7** 要求的**期望状态**，不是故障
- `validate_stage` 目前**只实现 `G2`**；其它阶段显式 `ValueError`（不静默退化成全量）
- `mk.py` 的 `OPT()` **尚未**产出 `data_ownership` ⇒ 它能造出**过不了 schema** 的图（change 012 的遗留，见任务 5）

## 先读这些（顺序即优先级）

1. `.rddf/roadmap.md` — change 状态、落地顺序、**BL-1…BL-7** 全部 backlog（**先读这个**）
2. `openspec/changes/design-adr010-carrier/proposal.md` — 下一个 change 的 AC（`AC-C0-1…8`）
3. `docs/adr/ADR-design-010-selection-carrier.md` — 载体规格（§2 派生规则 / §3 定义 D 的指针 / AC1）
4. `docs/architecture/design-e2e-predicates.md` — **P1–P9 唯一真源**（尤其 **P7** 定义 D、**P9** 条件 1 三维）
5. `docs/adr/ADR-design-011-project-layout.md` — **AC8**（交付包新鲜度；已 Accepted，是本轮重投影的判据来源）
6. `docs/adr/ADR-design-012-data-ownership.md` — §5 落地顺序（含第 5 步「重投影」）
7. `.rddf/reviews/ADR-design-00{3,8,9,10,11,12}-*.md` — 逐轮 finding 与处置（**先读审稿报告再动文档**）
8. `compiler/tests/test_landing_order.py` — 落地顺序与交付包新鲜度的**可执行判据**（含三态与反例自检）

## 三个必须遵守的既有结论（都是踩过的坑）

**① 投影器不得自己发明任何东西。** 推荐 / 理由 / 后悔清单 / `serves.how` / 矩阵空格，全部来自图或载体；缺失即**结构化失败**（`ProjectionError`），不回退、不填套话。改动前先问：这个值来自哪个字段？

**② 顺序是硬约束，且有机器判据。** 硬约束只有三条：`012 早于 change 0`、`change A 早于 change 0`、`change 0 早于重投影`。`012 与 change A` 的相对次序**没有**约束（别把它当约束，否则守卫会误红）。判定靠 `compiler/tests/test_landing_order.py`，不靠人眼。

**③ 「判据要能红」不是口号。** 写任何断言前先构造一条能让它变红的输入；计数型判据必须配内容型判据（BL-5 就是「条数不变 ≠ 判别力不变」的实例）。已有 5 条反例自检在 `DeliveryCheckerSelfTest`，照那个体例加。

## 待办（按此顺序，每步单独回报）

### 任务 1：ADR-010 审稿裁决 BL-1 / BL-2 → 转 `Accepted`【architect，需用户批准】

**为什么必须先做**：change 0 的两个 AC 目前**字面不可满足**，直接实施必然判红。

- **BL-1**：`ADR-010` AC1(a)「采纳时 `graph.schema.json` 字节不变」——**基准未定义**（相对「010 起草时」还是相对「010 自己的落地 change」？）。`ADR-012` §5 自采读法：约束 010 **自身**的落地 change，D23 授权的增量不计入。该读法需在 010 里**写死**。
- **BL-2**：AC1(b)「change 0 时五份 `graph.json` **仅**新增该 CHOICE」与 change 0 的**既有范围**（补 `assesses.note`，实测五份夹具 `assesses` 边 12/15/21/12/15，**当前均无** `note`）**字面互斥** ⇒ 该 AC 本来就不可能全绿。

两条都是**改既有 ADR 的判据**⇒ 属决策面，须走 oracle → critic。010 的审稿额度已尽（oracle 1 + critic 3）⇒ **须用户显式批准**才开轮。

⚠️ 若用户选择「不审、按落地红灯判分」：则 change 0 的 `AC-C0-8`（提交边界）按 `data_ownership` 以外的口径执行，并在报告里**写明哪条 AC 未被字面满足**——不得静默勾选。

### 任务 2：实施 change 0（`design-adr010-carrier`）【builder】

范围（严格）：

1. 五份主夹具**各新增恰好一道**满足 **P7** 的架构选型 CHOICE：`options[].option_id` **直接取 `OPTION.id`**（`O-001`…），`recommendation.option ∈ OPTION.id`，`status`/`chosen` 与用户选择一致。派生字段（`label` / `difference` / `consequence` / `impact`）按 `ADR-010` §2 逐字生成。
2. 五份夹具的 `assesses` 边（12/15/21/12/15 条）**全部**补非空 `note`。
3. **同批**重算 `workflow-transformer/plan/{case2,case4}/plan.json` 的 `design_hash` 与 `critical_path.computed_from`（改图 ⇒ `h(g)` 变 ⇒ 不改则 plan 层回归红）。
4. **同批**重算 `compiler/fixtures/SHA256SUMS`——是**重算**不是重新生成（未变更条目的哈希不得被无理由改写）。

**提交边界**（`AC-C0-8`，有机器判据）：`git diff-tree` 路径集**只含**五份 `graph.json` + 2 份 plan 夹具 + `SHA256SUMS`；**不含** `graph.schema.json`、**不含** `data_ownership`、**不含** `artifacts/**`。

**做完 change 0 之后，投影恢复成功** ⇒ `Positive.test_all_cases_pipeline` 必须从「预期 fail-closed」翻成「成功」（`ADR-003` **AC7′**）：改 `test_all_cases_pipeline` 的断言体 + `run_all.sh` 的三态判定（它会自动走「投影成功 ⇒ 跑满四级」分支，但要复核）。**方法名不得改**。

### 任务 3：重投影提交（关闭 BL-6）【builder】

change 0 落地后，**第一个触及交付包路径的提交**必须是**恰好一个独立提交**，且：

- 路径集 == `git ls-files 'workflow-transformer/design/*/artifacts/*.json' 'workflow-transformer/design/*/handoff.json'` 的**全集**（当前 55 + 5 = 60），状态全为 `M`
- **不得**只刷子集、不得混入夹具/代码改动、不得产生空提交
- 内容必须**由运行投影产生**（手写 `graph_hash` 会跳过 7 级 `inputs[].hash` 派生链）
- 判据已可执行：`compiler/tests/test_landing_order.py::DeliveryFreshnessTest`（窗口关闭后自动从 `skip` 转硬绑定）

⚠️ `handoff.json` 的归属已由 `ADR-011` **AC8 第 6 条**裁定：**并入**本次提交（**不得**并入 change 0 / change A）。

### 任务 4：BL-5 —— 三份反例图重建【planner 先定清单，builder 实施】

**已知事实**：`sample/graph-pregate.json` / `sample/graph-broken.json` / `case/graph-nodegate.json` 自 `b274e5a` 创建起就缺 `attributed_to` 等当前 schema 必需字段 ⇒ `validate.py` 在 schema 失败时**提前返回、不变量根本不执行** ⇒ 三份图的 FAIL **全是** schema 错误（18/17/22 条），**没有一条**是各自的设计缺陷 ⇒ `run_regression.sh` 第三节只看退出码 ⇒ **判别力为零**。

**做法**：先由 planner/architect **写下三份图各自的「指定缺陷码」**（该清单从未存在，正是假绿的根因）⇒ 再由**独立 change** 基于**当前主夹具重建**三图（不是给旧化石打补丁），断言**具体缺陷码**而非退出码。该 change **不改**五份主夹具、**不改** `SHA256SUMS`（反例图不在 `ADR-011` §5 的清单内）。

### 任务 5：`mk.py` 的 `OPT()` 补齐【builder，一次小提交】

`workflow-transformer/design/mk.py:51` 的 `OPT(i, inst, style, dec, mech, costs)` **不产出 `data_ownership`**，而 change 012 已把它设为**必填** ⇒ 这个「案例构造助手」现在只能造出**过不了 schema** 的图。补一个参数（或从 `costs` 邻位加 `ownership`），并在 README 的两处说明里同步。

**不要**把它塞进 change 0 的提交（会破 `AC-C0-8` 的路径集）；单独一个 `fix(design): ...` 即可。

### 任务 6：后续 change（backlog，按 roadmap 顺序）

| change | 依赖 | 备注 |
|---|---|---|
| `design-e2e-runtime` | change 0 | runner、`RoleExecutor`、patch 鉴权、事件台账；**真后端待 ADR-002**（未起草） |
| `design-gate-machine` | runtime | G1/G2 状态机、逐子句激活、七条件；G2 条件 1 的**第三维**反例依赖 change 012（已落地） |
| `design-doc-projection` | projection | 架构文档/ADR 投影；**正式落点待 ADR-007**（未起草） |
| `design-e2e-vertical-slice` | 全部 | 真实模型切片 ⇒ 这是 `ADR-001/003/009` 转 `Accepted` 的**硬前置** |

**未起草的 ADR**：**002**（执行后端）、**004**（`created_at` 规范化）、**005**（handoff 是否 S7 必过）、**007**（落盘命名空间）。其中 **002 与 004 会实际阻塞 runtime / vertical-slice**。

⚠️ **`ADR-design-001` 的「真实模型垂直切片阻塞转 Accepted」是自指判据**（其 §「本文档自身的签批判据」），oracle 的裁定范围是 **ADR-001/003/009**。**不要**把它读成全局规则 —— 那会让「切片等 Accepted、Accepted 等切片」成环。`ADR-011` 就是按自身前置转的 `Accepted`，理由已写在它的元数据里。

## 命令速查

```bash
# ① 守卫（可在工作树内跑，无副作用）
python3 -m unittest discover -s compiler/tests

# ② design 测试（可在工作树内跑；测试已自沙箱，不再写脏工作树）
python3 -m unittest discover -s workflow-transformer/design/tests

# ③ 全系统回归 —— 必须在沙箱（参考树会就地写盘）
tmp=$(mktemp -d /tmp/opencode/kt-XXXX)
tar --exclude='__pycache__' -cf - workflow-transformer | tar -xf - -C "$tmp"
(cd "$tmp/workflow-transformer" && PYTHONDONTWRITEBYTECODE=1 bash run_all_system.sh)
chmod -R u+w "$tmp"; rm -rf "$tmp"

# ④ 夹具字节守卫
sha256sum -c compiler/fixtures/SHA256SUMS

# ⑤ 落地顺序 / 交付包新鲜度（含三步状态与反例自检）
python3 -m unittest compiler.tests.test_landing_order -v
```

**还原误改文件**（ADR-011 §4 禁止 `git checkout` / `git clean`）：

```bash
git show HEAD:<path> > <path>
```

## 不要做的事

- **不要**在工作树内跑 `run_all.sh` / `run_regression.sh`（会重写 58 个派生文件）——用上面的沙箱命令。
- **不要**为凑绿改夹具或删测试；34 个既有方法名一个都不能少（`test_data_ownership` 的基线断言会查）。
- **不要**让 `render()` / 任何报告把「未跑的不变量」写成「通过」（`validate_stage` 已用「完全不出现」实现，照此办理）。
- **不要**把「提交为空」当成通过：重投影提交若没刷满 60 份，`DeliveryFreshnessTest` 会红，**别绕过它**。
- **不要**在 `compiler/` 里写投影或 I0–I11 判定（`ADR-011` AC2 / AC6，有 AST 守卫）。
- **不要**自己改角色：切角色只用 `~/.config/opencode/scripts/role-switch.sh <role> --by user --session "$OPENCODE_SESSION_ID"`，且**须用户口令**。
- **不要** `git push`（仓库无 remote；有 remote 时也须用户确认）。

## 判据写作纪律（本仓反复踩过的五类）

1. **引用编号 ≠ 删掉副本**：判据的真源只有一份（`design-e2e-predicates.md` 的 P1–P9），别处只写「见 Px」。
2. **改了结论 ≠ 清理所有引用点**：改一条 AC 后 `grep` 全仓把它当依据的地方（上一轮遗留 12 处）。
3. **计数型判据必须配内容型判据**：条数不变不代表判别力不变（BL-5）。
4. **`git diff X` 不带 rev 是「工作树 vs 索引」⇒ 恒空 ⇒ 判据恒假**：要判提交就用 `git diff-tree --no-commit-id --name-status -r <sha>`。
5. **不可判定 ≠ 通过**：三态（红 / 绿 / 显式 skip 并说明原因）比二态诚实；skip 的判据必须配反例自检，证明它一旦可判定就能红。

## 第一个动作建议

先跑一遍上面 ①③④ 确认基线（应当全绿），再读 `.rddf/roadmap.md` 与 `ADR-010` 的 AC1，然后向用户确认：**开 ADR-010 审稿（任务 1），还是直接按落地红灯判分做 change 0（任务 2）**。
