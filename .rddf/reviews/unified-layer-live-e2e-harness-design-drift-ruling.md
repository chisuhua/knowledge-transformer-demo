# unified-layer-live-e2e-harness · design_drift 裁决（work_dir / store_root 布局）

- **裁决者**：architect（source: user，2026-12-29 用户口令「选 a：切 architect 进行裁决」）
- **Change**：`openspec/changes/unified-layer-live-e2e-harness/`（change-B，worktree `.rddf/wt/unified-layer-live-e2e-harness`）
- **依据**：`feedback-20261229-001`（`.rddf/improvements/unified-layer-live-e2e-harness.md` `## Feedback`，主仓 `08a0465`）
- **落点**：`.rddf/reviews/`（architect 写集）；**本记录不含实现代码**，D3⑤ 回填由 planner、worktree plan/代码由 builder 执行（见 §回填责任矩阵）
- **状态**：已裁决（方案 a）；oracle 第 1、2 轮 finding（B1/B2/S1–S5、B3 回填通道）已逐条修订、第 3 轮终审 **APPROVE**（见审稿记录末条）⇒ **次序门已解除**。剩余次序：planner 主仓回填并提交 → 将主仓回填提交同步进 worktree 分支（merge/rebase 或等价的分支内提交同步 `.rddf/improvements/unified-layer-live-e2e-harness.md`，使 worktree 内 D2/D3⑤ 与主仓一致、工作树无未提交残留、后续 merge-back 不冲突）→ builder 恢复 Task 7

## 背景与问题

三方契约在「`sample_key` 含斜杠」时互不相容（实测见 feedback-20261229-001）：

- `docs/architecture/knowledge-e2e-orchestration-driver-contract.md:172`（§2.8）：`store_root.resolve()` 须满足 `is_relative_to(work_dir.resolve())` **或** `is_relative_to(work_dir.resolve().parent / "store")`；实现 `poc/unified-layer-stack/unified_layer_poc/driver.py:565-573`（先 `mkdir` 后 `resolve()`，不符抛 `work_dir_escape`）。
- `docs/architecture/knowledge-e2e-live-contract.md:307-308`（§7.1）：所有 `Store` 实例 `root` 须解析在 `<live_run_dir>/work/store` 之内。
- `.rddf/improvements/unified-layer-live-e2e-harness.md:51`（D3⑤，已冻结实施合同）：`work_dir = <live_run_dir>/work/<sample_key>`、`store_root = <live_run_dir>/work/store/<sample_key>`，`sample_key = <case_id>/<arm>/r<repeat_idx>`。

根因：`pathlib.Path.parent` 只去一层。`sample_key` 含 `/` 时 `work_dir.parent` = `<live_run_dir>/work/<case_id>/<arm>`，故 `work_dir.parent/"store"` ≠ `<live_run_dir>/work/store` ⇒ D3⑤ 原样被 driver §2.8 判 `work_dir_escape`。三布局实测：A（D3⑤ 原样）driver✗/live✓；B（store 落 `work_dir` 下）driver✓/live✗；C（work_dir 单层）driver✓/live✓。注：feedback 所列 C 的单层式（`<live>/work/<case>-<arm>-r<k>`）与本裁决 `work_dir` 公式相同；feedback `:283`「C 使所有样本共享同一 `work_dir`」为笔误（去掉 `-r<k>` 才会共享）——本裁决相对它补的是**字符集/单射论证与调用前断言**，不是换一个 `work_dir` 式子。change-A 不受 live §7.1 约束，故冲突在 change-B 首次显现。

## 决策（方案 a）

**只修订 D3⑤ 的 `work_dir` 布局；`store_root` 与 `sample_key` 保持不变；不改 driver 契约 §2.8、不改 live 契约 §7、不改 change-A 代码、不改 `docs/**`。**

### D3⑤ 修订后的布局规格（唯一）

| 项 | 规格 |
|---|---|
| `sample_key` | `<case_id>/<arm>/r<repeat_idx>`（**不变**，含 `/`，仅 `store_root` 路径用） |
| 单层样本目录名 | `<case_id>-<arm>-r<repeat_idx>`（**单层，不含 `/`**；`work_dir` 路径用） |
| `work_dir` | `<live_run_dir>/work/<case_id>-<arm>-r<repeat_idx>` |
| `store_root` | `<live_run_dir>/work/store/<case_id>/<arm>/r<repeat_idx>` |

**值域**：`case_id` 为非空字符串、不是 `.`/`..`、`".." not in case_id`、不含 `/`、`\`、`\x00`（`-` 允许：闭集 `arm` 与十进制 `repeat_idx` 均不含 `-`，连续两次 `rsplit("-", 1)` 可唯一反解）；`arm ∈ {baseline, kb_constrained, world_assisted, hypothesis_draft}`；`repeat_idx` 为 `int` 且非 `bool`、`>= 0`。⇒ 单层名在该值域上**单射**（两两不重复断言），且恒 ≠ 保留名 `store`（带 `-r<repeat_idx>` 后缀）。

### 样本枚举口径（正式臂）

- 正式臂每个样本由**不同 `case_id`** 区分（枚举 `cases.available_cases()`）；`repeat_idx` 在正式编排调用点**恒传 `0`**。`work_dir_for(live_run_dir, case_id, arm, repeat_idx=0)` / `store_root_for(...)` 保留 `repeat_idx` 形参，但实际编排只以 `0` 调用。
- **不在本裁决保证范围**：同一 `case_id` 的 `repeat_idx > 0` 重复。change-A `derive_run_id`（`driver.py:518-525`）与 `call_id`（`driver.py:1474`）公式不含 `repeat_idx`/`work_dir`，且 `calls[]` 封闭键无 `work_dir`/`repeat_idx`（live-contract `:166`）⇒ 同 case 多 repeat 会撞 `call_id` 唯一性与 D10⑧ 相对路径反解。若确需支持，**另报 design_drift**，不得在本 change 内偷跑。
- **保证范围限定**：「D10⑧ 路径基准不变（相对 `work_dir`，D10⑧ / AC-B6）」「report schema 零改动」仅对「每样本 = 不同 `case_id` 一次（`repeat_idx=0`）、`work_dir` 由 `(case_id, arm)` 唯一确定」的样本模型成立。
- **Planner 对齐项（不属本裁决擅改）**：`planned_samples`（`config/protocol.json:14` 现值 2）须等于每臂实际调度的不同 `case_id` 数（`len(available_cases())`，当前仅 `pairing-001` 一个 fixture）；AC-R2 的硬编码期望常量同源对齐。数值由 planner 定案（补第 2 个不同 `case_id` fixture 或把预注册值对齐为 1）。

### 断言式（调用 `run_one_arm` 之前，e2e 侧唯一失败码）

0. **入口归一**：`live_run_dir = pathlib.Path(live_run_dir).resolve()`。
1. **值域校验**（先于任何 `mkdir`/路径断言）：按 §值域 校验 `case_id` / `arm` / `repeat_idx`；违规 ⇒ `raise StructuredInputError("seed_input_invalid", ...)`（`from unified_layer_poc.assess import StructuredInputError`，`assess.py:115-121`；与 driver `_input_error` 同族 `driver.py:344-345`）。
2. **布局断言**（不预建目录；`resolve()` 默认 `strict=False`，由 driver 在 `run_one_arm` 内 `mkdir` 并复核；若 builder 仍需 `mkdir`，必须在值域校验之后，其 `OSError`/非目录抛 `StructuredInputError("work_dir_invalid", ...)`）：
   - A. `work_dir.resolve().parent == (live_run_dir / "work").resolve()`（单层）；
   - B. `work_dir.resolve().is_relative_to((live_run_dir / "work").resolve())` 且 `not work_dir.resolve().is_relative_to((live_run_dir / "work" / "store").resolve())` 且 `work_dir.resolve() != (live_run_dir / "work" / "store").resolve()`（不在 `store` 下/不重合）；
   - C. `store_root.resolve().is_relative_to((live_run_dir / "work" / "store").resolve())`（live §7.1）；
   - D. `store_root.resolve()` 满足 driver §2.8 析取谓词（`is_relative_to(work_dir.resolve())` 或 `is_relative_to(work_dir.resolve().parent / "store")`）；
   - E. 无 symlink 重定向：`work_dir.resolve() == pathlib.Path(os.path.abspath(work_dir))` 且 `store_root.resolve() == pathlib.Path(os.path.abspath(store_root))`。
   - **A–E 任一不满足 ⇒ `raise StructuredInputError("work_dir_escape", ...)`（同一码）**；**禁用裸 `assert`**（`-O` 下会被剥掉）。
   - D 分支的准确表述：`<live_run_dir>/work/store` 末级非 symlink 时 D 恒由第二分支 `work_dir.resolve().parent / "store"` 命中；若末级本身是 symlink 指向别处，driver 第二分支（未再 `.resolve()`，`driver.py:568-569`）为假、由 D/E fail-closed 抛 `work_dir_escape`（安全不漏）。
3. **入参同源**：`seed_input` 须经 `case.seed_input(arm=arm, store_root=store_root)` 构造，并断言 `pathlib.Path(seed_input["protocol"]["store_root"]) == store_root`（driver 只认 `protocol["store_root"]`，`driver.py:565,1327`）；同一个 `work_dir` 变量同时传入 `run_one_arm(work_dir=work_dir)` 与 `LLMClient(work_dir=work_dir)`。

### `hypothesis_draft` 分支（无条件钉死）

- driver `_validate_protocol`（`driver.py:425`）`protocol.arm` 仅允许三正式臂 ⇒ 该分支**不走 `run_one_arm`**；但 `LLMClient.__init__` 的 `work_dir` 是必填参数（`provider.py:225-229`）且无条件向 `self.work_dir/"raw"` 写存证（`provider.py:336-337,238-245`）。
- **其 `work_dir` 无条件复用同一构造式**：`case_id = case.case_id`（当前处理对象真实 fixture）、`arm="hypothesis_draft"`、`repeat_idx=0`，每个 case 跑一次；**先过同一套值域校验 + A–E 断言**，再把**同一个** `work_dir` 对象传入 `LLMClient(work_dir=work_dir)`。若实例化 `Store`，其 root 取同一 `store_root_for(...)` 且须 resolve 在 `<live_run_dir>/work/store` 内（live §7.1）。
- **`call_meta["call_id"]`** 必须显式传入**非空且互不相同**的值（含 `hypothesis_draft` 标识与可区分序号/case_id），不得触发 `provider.py:317` 的 `"call-unknown"` 回退（同 `work_dir` 下重复会互相覆盖 `raw/call-unknown.request.json`）；若写入报告 `calls[]` 须与全部正式臂 `call_id` 不撞。其产物不得出现 `release/`（对齐 T16）。

### 不改面（显式结论）

- `docs/architecture/knowledge-e2e-orchestration-driver-contract.md` §2.8（`:172` 括注在新布局下仍准确）⇒ **不勘误**；
- `docs/architecture/knowledge-e2e-live-contract.md` §7.1（`:307-308` 只约束 Store root）与 `:39` 的 `work_dir=...# <live_run_dir>/work/...`（省略形态仍成立）⇒ **不勘误**；
- `D1` 文档零 diff 基线（`docs/adr` + `docs/architecture` 相对 `b50e22e`）**不受影响**；`D11②`、`AC-B12` 的表达式**不变**（新 `work_dir` 仍在 `<live_run_dir>/work/` 内）；change-A 代码零改动。

### 选项对比

| 方案 | 结论 | 理由 |
|---|---|---|
| **(a) 改 D3⑤ `work_dir` 为单层、`store_root` 保持** | **采纳** | 唯一同时满足 driver §2.8 与 live §7.1 且保留「每样本独立 `work_dir`」；改动面 = D3⑤ + 其耦合点；不碰契约与 change-A，D1 零 diff 基线不变 |
| (b) 改 driver §2.8 显式允许 `work/store/**` | 否决 | ①突破已归档 AC-A6 的 Store 根边界子句（`docs/adr/ADR-knowledge-007-unified-layer-orchestration-driver.md:99`）；②改 `driver.py:568-569` 撞 D2/AC-B1 对 change-A 代码零 diff；③改 driver 契约 §2.8 撞 D1 `docs/architecture` 零 diff（Task 18 `test_docs_are_zero_diff`）；④`run_one_arm` 签名无 `live_run_dir`（`driver.py:1316-1317`）⇒ 只能硬编码深度或放宽任意祖先，侵蚀 driver §2.8 对全部调用方的保护 |
| (c) 放宽 live §7.1 探针到 `<live_run_dir>/work/**` | 否决 | 撞 D11 Store 子句、AC-B12、已批准 ADR-006 AC-L12（`docs/adr/ADR-knowledge-006-unified-layer-live-e2e-harness.md:103,161`）与 D1 `docs/architecture` 零 diff；且 `Store` 落进 `work/**` 深处会靠近 `official/`/`staging/`/`release/`/`quarantine/` 发布链目录树，削弱「收窄到独立 `work/store`」的隔离意图（live-contract `:304-308`） |
| 保留嵌套 `work_dir`、`store_root` 放 `work_dir` 下（feedback 的 B） | 否决 | 不在 `<live_run_dir>/work/store` 内 ⇒ 违反 live §7.1 与 D11/AC-B12 |

## 后果 / 代价

- **正面**：不动契约、不动 change-A、不破 D1 文档零 diff；每样本独立 `work_dir` 不串台；Store 隔离探针口径不变。
- **负面 / 代价**：`<live_run_dir>/work/` 下不再按 case 分层（可读性略降）；D3⑤ 回填 + worktree plan Task 7 的断言/骨架字符串须同步更新（planner 改 D3⑤、builder 改 worktree plan 与代码）；`planned_samples`↔fixture 基数须 planner 对齐。
- **风险**：
  - 两处路径模板若各写一份会失去单点性 ⇒ **构造式落在 `arms.py` 单点**，测试 import 引用，裁决记录只写规格；
  - `hypothesis_draft` 不走 `run_one_arm` ⇒ 其布局无 driver 校验，全靠 e2e 侧 A–E 断言；
  - `_validate_inputs` **不覆盖** `_preflight_conflict`（`driver.py:1324`）⇒ 同 `(case_id, arm)` 重复投递会静默返回 `calls=[]` 失败 DTO ⇒ 须以「不重复投递」断言堵盲区；
  - 旧布局不再被任何代码采用，须以**负例**断言锁死（防回退）。

## Verification（前瞻可勾选判据）

- [ ] **V1 D3⑤ 文本（双根、无行号依赖）**：在**主仓**与**已同步的 worktree** 两份 `.rddf/improvements/unified-layer-live-e2e-harness.md` 中，`| **D3** |` 所在行均含单层式 `<live_run_dir>/work/<case_id>-<arm>-r<repeat_idx>`、不含 `work_dir = <live_run_dir>/work/<sample_key>`，`store_root = <live_run_dir>/work/store/<sample_key>` 与 `sample_key = <case_id>/<arm>/r<repeat_idx>` 保留，且写明正式 `repeat_idx` 恒 `0` 口径与 `hypothesis_draft` 口径；两份文件内容一致（分支同步完成）。
- [ ] **V2 构造式与值域**：`(case_id, arm, repeat_idx)` ⇒ `work_dir == <live>/work/<case_id>-<arm>-r<repeat_idx>`、`store_root == <live>/work/store/<case_id>/<arm>/r<repeat_idx>`；同一 `live_run_dir` 内**全部计划正式样本**的 `work_dir` 两两不等、`store_root` 两两不等；`work_dir.name != "store"`。负例（均 `StructuredInputError.code == "seed_input_invalid"`）：空 `case_id`、`.`、`..`、含 `..`、含 `/`、含 `\`、含 `\x00`、`arm` 非闭集、`repeat_idx` 为负/`bool`/`str`。
- [ ] **V3 谓词正例**：对任意样本 A–E 全真；**symlink 负例**（`work_dir` symlink 指向同级另一 `work_dir`；`store_root` symlink 指向他样本 Store 目录）均抛 `work_dir_escape`。
- [ ] **V4 端到端正反例 + preflight 盲区**：`driver._validate_inputs` 接受新布局（`seed_input.protocol["store_root"]` 就是被测 `store_root_for(...)` 的结果，不得用 `/tmp/live/...` 占位）；旧嵌套布局（`work_dir=<live>/work/<case>/<arm>/r<k>` + 同 `store_root`）**必抛** `work_dir_escape`；**另**断言同一 `(case_id, arm)` 不重复投递（或端到端样本计数与 `calls` 非空对账）——`_validate_inputs` 不覆盖 `_preflight_conflict`。两者成对落 `tests/test_e2e_arms.py`。
- [ ] **V5 调用前断言**：A–E 每条各造一个反例 ⇒ `assertRaises(StructuredInputError)` 且 `.code == "work_dir_escape"`，且 fake/spy driver 调用次数为 0（断言在 `run_one_arm` 之前执行）。
- [ ] **V6 worktree plan 同步**（基准 = **worktree 根**）：内容锚点 `test_work_dir_and_store_root_layout` / `work_dir_for` / `store_root_for` / `run_arm` 全更新（当前 worktree plan `:695-699,727-747,742`）；`work_dir_for` 源码不含 `sample_key(`；grep 字面 `work/<sample_key>` 为 0（`store_root` 保留 `sample_key`）；`run_arm` 签名/外层样本循环按 §样本枚举口径。
- [ ] **V7 边界不变 + AC-B12 探针口径**：`docs/adr/**`、`docs/architecture/**` 相对 D1 基准零 diff；`official/`/`staging/`/`release/`/`quarantine/` 仅出现在 `<live_run_dir>/work/` 内；所有 `Store` root 探针统一为 `Path(root).resolve().is_relative_to((live_run_dir / "work" / "store").resolve())`（**替换 worktree plan Task 16 `:1419` 的 `str(root).startswith(...)` 骨架**）；AC-B12 目录集合核对保持 AC-B12 原文表达式（不扩列）。
- [ ] **V8 `hypothesis_draft`（无条件）**：不经 `run_one_arm`；其 `work_dir` == 构造式（`case_id=case.case_id`、`arm="hypothesis_draft"`、`repeat_idx=0`）、与全部正式 `work_dir` 不同、过 A–E 断言、传入 `LLMClient` 的是同一对象；其 `raw/` 存证落在该 `work_dir` 下；该 `work_dir` 内无 `release/`；`call_id` 非空且全轮互不相同（无 `call-unknown` 回退）；`Store` root 若存在则 resolve 在 `<live_run_dir>/work/store` 内。

## 回填责任矩阵

| 项 | 写者 | 内容 |
|---|---|---|
| D3⑤ 回填 + 定案 | **planner（仅主仓）** | 在主仓 `.rddf/improvements/unified-layer-live-e2e-harness.md` 的 `\| **D3** \|` 行按 §决策 规格改写 ⑤ 句（`store_root` 行与 `sample_key` 定义保留；写入正式 `repeat_idx` 恒 `0` 口径与 `hypothesis_draft` 口径）；经 planner 通道更新 `feedback-20261229-001` 的 `resolution` 与 frontmatter `feedback_status`（当前 `needs-revision`/`open`），`Feedback` 历史正文不改；把 D2 新增测试文件白名单在主仓 D2 文本列全；**定案** §样本枚举口径 的 `planned_samples` 数值与所需 fixture 基数（补第 2 个不同 `case_id` fixture 或对齐为 1）并在 D3⑤/记录中写明目标值。**planner 不改** worktree 的 `config/protocol.json`、fixture、测试文件与 worktree plan |
| 主仓回填 → worktree 同步 | **planner（提交）+ 分支同步** | planner 在主仓提交回填后、builder 恢复 Task 7 前，把该主仓提交 merge/rebase 同步进 worktree 分支（或等价的分支内提交同步 `.rddf/improvements/unified-layer-live-e2e-harness.md`）⇒ worktree 内 D2/D3⑤ 与主仓一致、工作树无未提交残留、后续 merge-back 不冲突；同步前 builder 不恢复 Task 7（worktree 的 improvement 副本停在 `08a0465` 之前：旧 D3⑤ 且无 feedback，未同步即实施会读到过期封闭合同） |
| worktree plan Task 7 + `e2e/arms.py` + 测试 + config/数值 | **builder（仅 worktree，同步完成后）** | 以内容锚点更新 worktree `.rddf/plans/unified-layer-live-e2e-harness.md` Task 7（`test_work_dir_and_store_root_layout` / `work_dir_for` / `store_root_for` / `run_arm`）；`e2e/arms.py` 单点实现构造式 + 值域校验 + A–E 断言（`StructuredInputError`，无裸 `assert`）；布局双契约断言**统一放 `tests/test_e2e_arms.py`，不改 `tests/test_e2e_cases.py`**（仅可更新其 `:173-176` 过期注释并纳入暂存）；按 planner 定案对齐 worktree `config/protocol.json` 的 `planned_samples`、测试中 AC-R2 硬编码常量与 `len(available_cases())`（及定案要求的 fixture 新增）；按 planner 在主仓 D2 列明的白名单更新 worktree plan Task 18 `ALLOWED_ADDITIONS`、去掉自填注记（`wt plan:1599-1602`）；提交 `git add` 含 worktree plan（若改）+ `arms.py` + `test_e2e_arms.py` + config/fixture（若改）+ `test_e2e_cases.py`（若改）；**禁止**改主仓 `.rddf/plans/...` |
| 主仓 plan 的去向 | **携带（merge-back）** | 主仓 `.rddf/plans/unified-layer-live-e2e-harness.md` 仍带旧布局（Task 7 `:675-676,706-718` 的 `work/<sample_key>`、Task 16 `:1385` 的 `startswith` 探针）；其更新由 worktree plan 的分支提交在 P3 merge-back 时**携带闭合**，**禁止主仓单独改**（`git add` 不入主仓 plan） |
| 契约文档 / change-A | **不动** | 无写者（见 §不改面） |

## 审稿记录

- **metis（1 轮，材料）**：P0 6 条 / P1 3 条 / P2 2 条 → 已折入 §决策、§断言式、§hypothesis_draft、§Verification（单点构造式、值域断言、单射与 ≠`store`、断言时序、正反成对断言、plan 同步点、元数据/Verification）；第 7 条（AC-B12 `startswith`）折为 V7 判据口径。
- **oracle 第 1 轮 `REJECT`**（BLOCKER B1/B2；SHOULD_FIX S1–S5）→ 本稿逐条处置：

| finding | 处置 |
|---|---|
| **B1** 样本枚举与 `repeat_idx` 来源未钉；对 `repeat_idx>0` 声称路径基准不变/零改动不成立；V4 抓不到 `_preflight_conflict` 静默失败 | **已修**：新增 §样本枚举口径（每样本不同 `case_id`、正式 `repeat_idx` 恒 `0`；`repeat_idx>0` 明确排除出保证范围、需另报 design_drift）；保证范围限定到已钉样本模型；`planned_samples`↔`available_cases()` 基数列为 planner 对齐项；V4 补 preflight/重复投递盲区断言 |
| **B2** `hypothesis_draft`「若分配」前提不成立（`LLMClient.work_dir` 必填 + 无条件写 `raw/`）；漏钉 `case_id`/`call_id` | **已修**：§hypothesis_draft 改为**无条件**复用构造式（`case.case_id` / `hypothesis_draft` / `repeat_idx=0`）+ 同套断言 + 同一个 `work_dir` 对象传 `LLMClient`；钉 `call_id` 显式非空互异、禁 `call-unknown` 回退；`Store` 实例化保持条件（live §7.1）；V8 去条件化 |
| **S1** 异常类型/错误码归属/`mkdir` 时序未闭合 | **已修**：全断言 `StructuredInputError`（`assess.py:115-121`），A–E 统一 `work_dir_escape`，禁用裸 `assert`；值域违规 `seed_input_invalid`、`mkdir` 失败 `work_dir_invalid`（且值域校验先于 `mkdir`）；e2e 默认不预建目录 |
| **S2** 断言变量未与入参同源、`live_run_dir` 未绝对化 | **已修**：入口 `Path(live_run_dir).resolve()`；`seed_input` 经 `case.seed_input(arm, store_root)` 构造并断言 `Path(protocol["store_root"]) == store_root`；同一 `work_dir` 传 `run_one_arm` 与 `LLMClient`；V4 写明不得用 `/tmp` 占位 |
| **S3** resolve 后 symlink 可穿 A–D；「恒由第二分支命中」有反例 | **已修**：新增 E（无 symlink 重定向）并入 A–E；V2/V3 加两类 symlink 负例；D 分支措辞改为「`work/store` 末级非 symlink 时第二分支命中；否则 D/E fail-closed」 |
| **S4** 值域负例缺项、V6 模式不精确、AC-B12 `startswith` 探针假绿 | **已修**：§值域 统一写死 `case_id` 口径（含 `\`、`\x00`、`..` 子串）与 `repeat_idx` 非 `bool`；V2 补全负例；V7 明确探针替换为 `resolve().is_relative_to(...)`；V6 以 worktree 根为准、`inspect.getsource` 断 `work_dir_for` 无 `sample_key(` |
| **S5** plan 行号指向主仓、`git add` 清单缺项、双契约断言落点 | **已修**：责任矩阵改为 worktree 根 + 内容锚点（`:695-699,727-747,742`），禁改主仓 plan；二选一写死：双契约断言统一放 `tests/test_e2e_arms.py`、不改 `tests/test_e2e_cases.py`（仅可更新 `:173-176` 注释并暂存）；`git add` 清单补齐 |
| 低：C 叙述失实 / (b) 措辞过重 / (c) 否决证据不足 | **已修**：背景段改述 C（公式相同，feedback `:283` 为笔误）；(b)/(c) 行补强证据（AC-A6 子句 `ADR-007:99`、D1 零 diff、`run_one_arm` 无 `live_run_dir`、AC-L12 `ADR-006:103,161`） |

- **oracle 第 2 轮 `REJECT`（仅新增回填通道 BLOCKER B3）**：B1/B2/S1–S5 闭合；B3 = 主仓与 worktree 的 improvement 文件不同步（worktree 副本停在 `08a0465` 之前，D2 在 `:45`/D3 在 `:46`/无 feedback）+ 责任矩阵误派 planner 改 worktree `config/`/plan + V1 行号硬编码。**已修**：①状态段次序门插入「主仓回填提交同步进 worktree 分支」步骤；②V1 去行号、钉双根与一致性；③planner 行收窄为仅主仓（+ 定案 `planned_samples` 目标值/fixture 要求）；新增「主仓回填 → worktree 同步」行；④builder 行补 config/AC-R2 常量/fixture/Task 18 `ALLOWED_ADDITIONS` 的 worktree 侧落盘 |
- **oracle 第 3 轮（终审）`APPROVE`**：只核 B3 四处通道文本（`:7,88,101-103,122`）→ B3 闭合、无未闭合或新引入 BLOCKER ⇒ **解除次序门**：planner 主仓回填并提交 → 同步进 worktree 分支且确认 V1 双根一致、工作树干净 → builder 恢复 Task 7。
- **critic（第 1 轮，`review_profile: arch, plan`）`APPROVE_WITH_CONDITIONS`**（`mergeable: yes`，`scope_exceeded: false`；**无 BLOCKER**；2 SHOULD_FIX + 1 NIT）→ 处置：①状态行 `:7` 与审稿记录末条不同步（仍写「待终审」）→ **已修**（状态行改为「终审 APPROVE、门已解除、剩余次序」）；②责任矩阵漏「主仓 plan」去向 → **已修**（新增「主仓 plan 的去向 = merge-back 携带、禁止主仓单独改」行）；③NIT 引用 `:35` 行号指向可疑 → **已修**（改为 D10⑧ / AC-B6 名称锚点）
