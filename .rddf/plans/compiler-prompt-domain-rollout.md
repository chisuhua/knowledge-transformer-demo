# compiler-prompt-domain-rollout — TDD 实施计划

> 来源：`.rddf/improvements/compiler-prompt-domain-rollout.md`（D1-D3 已确认）+ `ADR-compiler-001` AC2 后半 / AC5 / AC9 + 机制真源 §1/§3/§5。
> 固定约束（不可改选）：D1=A（调用方产出 K2/K3；kernel 仅装配/锚定；投影落 `workflow-transformer/design/`）、D2=C(B 落地)（allowlist 节点类型粗筛 + 投影器字段级过滤 + canary 行为测试）、D3=A 分两挡（挡 1 必做：接口+过滤+门禁+反例；挡 2 仅同批接入生产者才宣告启用，否则 N/A 不伪造 E2E）。

## 基线与证据口径

- 回归基线：compiler/tests 234、design 111、plan 21、exec 16；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK。
- R4 base SHA（AC2 后半证据起点）：`git rev-parse HEAD` 在本 change 首个实现提交前记录到 design.md；若发生核内前置改动，按 D1/D2 尽量避免；若不可避免则拆提交并把 base 设为核内前置改动后的提交（design.md 记录）。
- R4 双证据：`git diff --name-only <base>...HEAD -- compiler/kernel` 为空 + `git ls-files --others --exclude-standard -- compiler/kernel` 为空。

### Task 1: 设计冻结（design.md）+ 红测骨架

**Files:**
- Create: `openspec/changes/compiler-prompt-domain-rollout/design.md`
- Test: `compiler/tests/test_prompt_rollout_gate.py`（先写失败骨架）

**Step 1: Write the failing test**

新增 `test_prompt_rollout_gate.py`，先写会失败的断言骨架：
- `test_design_allowlist_has_driver_and_voice()`（读取 allowlist，断言 driver 键存在、specifier 含 VOICE）。
- `test_architect_allowlist_excludes_option_recommendation()`。
- `test_runtime_manifest_paths_discovers_three_domains()`（在 fixture 合成三域后断言发现 3；先红/或标 TODO 转具体实现时变红）。
- `test_go_live_matrix_shape()`（缺项即红的 gate 入口占位）。

**Step 2: Run test to verify it fails**

Run: `cd compiler && python3 -m unittest tests.test_prompt_rollout_gate -v`
Expected: FAIL（allowlist 未对齐 / gate 未实现）。

**Step 3: Write minimal implementation**

创建 `design.md`，写死：D1-D3、allowlist 字段级策略（D2）、K2/K3 函数契约与落点、design 重试启用状态（默认 N/A，挡 1）、R4 base 记录位、R5 门禁位置=tests/检查脚本、R7 处置。

**Step 4: Run test to verify it passes**

Run: `cd compiler && python3 -m unittest tests.test_prompt_rollout_gate -v`
Expected: 仍 FAIL（实现未做）——本任务完成标准是 design.md 落盘 + 红测存在。

**Step 5: Commit**

`git add openspec/changes/compiler-prompt-domain-rollout/design.md compiler/tests/test_prompt_rollout_gate.py && git commit -m "test(prompt): rollout red tests + design freeze (D1-D3)"`

### Task 2: design allowlist 对齐（R1，D2）

**Files:**
- Modify: `compiler/domains/design/role_read_allowlist.json`
- Test: `compiler/tests/test_prompt_rollout_gate.py`

**Step 1: Write the failing test**

补充逐角色 must-include/must-not-include 断言（按 ADR 真源/机制真源 §5 #2）：
- `driver` 键存在（含 `NEED`/`REQ`/`ASSUME` 至少按源方案意图；具体集合在 design.md 固定）。
- `specifier` 含 `VOICE`。
- `author` 含 `ADR`/`DESIGN`/`CHOICE`（与真源一致）。
- `architect` 不含 `OPTION`/`recommendation`（节点类型层）且不含过宽泄露项；保留 `IntentBrief` 所需上游类型（`SH/REQ/DRIVER/NEED/ASSUME` 按裁决）——以 design.md 固定的集合为准。
- `auditor` 若保持空读集，测试要求存在显式批准/登记记录（本 change 内文档记录）；默认按现状空集但加“不得投影任何节点内容”的行为约束。
- 负例：未知角色键/未知节点类型/重复项的守卫测试（若实现校验则断言拒绝；否则至少文档化并在 gate 中覆盖）。

**Step 2: Run test to verify it fails**

Run: `cd compiler && python3 -m unittest tests.test_prompt_rollout_gate -v`
Expected: FAIL（当前 allowlist 缺 driver/VOICE/author ADR 等，architect 过宽）。

**Step 3: Write minimal implementation**

更新 `role_read_allowlist.json` 到 D2 粗筛真源；仅改数据。同步 `_meta.note` 说明 D2（粗筛 + 字段级由投影器负责）。

**Step 4: Run test to verify it passes**

Run: `cd compiler && python3 -m unittest tests.test_prompt_rollout_gate -v`
Expected: PASS。

**Step 5: Commit**

`git add compiler/domains/design/role_read_allowlist.json compiler/tests/test_prompt_rollout_gate.py && git commit -m "feat(prompt): align design read allowlist (R1)"`

### Task 3: K2 投影契约与实现（R2，D1/D2）

**Files:**
- Create: `workflow-transformer/design/prompt_projection.py`（或等价命名，design 实现单点）
- Modify/Test: `workflow-transformer/design/tests/test_prompt_projection.py`（新建）
- Test: `compiler/tests/test_prompt_rollout_gate.py`（canary 端到端）

**Step 1: Write the failing test**

在 `workflow-transformer/design/tests/test_prompt_projection.py` 写：
- `test_project_k2_deterministic_bytes()`：同输入两次输出逐字节相同（含键序固定）。
- `test_architect_projection_excludes_option_recommendation_canary()`：构造含唯一 canary `OPTION` id/`recommendation` 文本的图快照 → architect K2 不含 canary。
- `test_auditor_projection_empty()`：空 allowlist → 稳定空投影（非省略块语义由调用方保证；函数返回空字符串/空对象按契约）。
- `test_k2_collision_rejected_or_escaped()`：K2 数据含定界符时按契约确定性失败/转义（与 renderer 现有碰撞策略一致）。

**Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -v`
Expected: FAIL（模块不存在）。

**Step 3: Write minimal implementation**

实现纯函数（无时钟/环境/随机）：输入 `(role, allowlist, graph_or_brief_snapshot, context_meta)`，输出 K2 字符串（canonical JSON 或固定格式，design.md 钉死）。字段级过滤：architect 仅投影允许的 brief/已决 choice chosen 必要字段，不输出 recommendation/options。保持不读 kernel 域语义。

**Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -v`
Expected: PASS。

**Step 5: Commit**

`git add workflow-transformer/design/prompt_projection.py workflow-transformer/design/tests/test_prompt_projection.py && git commit -m "feat(design): add K2 prompt projection (R2,D1-D2)"`

### Task 4: K3 结构化失败项接口与可见性过滤（R3，D1/D3 挡 1）

**Files:**
- Modify/Create: `workflow-transformer/design/prompt_projection.py`（或 `prompt_failures.py`）
- Test: `workflow-transformer/design/tests/test_prompt_projection.py`

**Step 1: Write the failing test**

- `test_filter_k3_hides_canary()`：构造失败项 target 指向隐藏 OPTION/recommendation，断言过滤后不含该项，且序列化后不含 canary。
- `test_filter_k3_empty_after_filter()`：过滤后空 → 返回空元组（renderer 不追加 K3，回归）。
- `test_k3_schema_validation()`：缺 code/target/field/reason 或类型错 → fail-closed。
- `test_reason_must_not_echo_hidden_identifier()`：reason 含 canary 时拒绝/脱敏（按契约二选一，design.md 固定）。

**Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -v`
Expected: FAIL。

**Step 3: Write minimal implementation**

实现 `normalize_failure_items()` / `filter_visible_failures()`：输入结构化 items + role 可见范围/写入范围；按 `(code,target,field,reason)` 规范化、过滤、排序；缺接口时调用方不得启用重试（在 gate/文档中机判）。

**Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -v`
Expected: PASS。

**Step 5: Commit**

`git add workflow-transformer/design/prompt_projection.py workflow-transformer/design/tests/test_prompt_projection.py && git commit -m "feat(design): add K3 failure visibility filter (R3,D3-tier1)"`

### Task 5: plan/exec 最小 prompt 场景包（R4）

**Files:**
- Create: `compiler/domains/plan/prompts/manifest.json`
- Create: `compiler/domains/plan/prompts/templates/role.md`
- Create: `compiler/domains/plan/prompts/templates/task.md`
- Create: `compiler/domains/plan/prompts/versions.lock.json`
- Create: `compiler/domains/exec/prompts/manifest.json`
- Create: `compiler/domains/exec/prompts/templates/role.md`
- Create: `compiler/domains/exec/prompts/templates/task.md`
- Create: `compiler/domains/exec/prompts/versions.lock.json`
- Test: `compiler/tests/test_prompt_rollout_gate.py`

**Step 1: Write the failing test**

- `test_plan_exec_manifests_load_and_lock_match()`：对 plan/exec manifest 运行 `load_manifest` + `validate_lockfile` 通过。
- `test_runtime_manifest_paths_include_plan_exec()`：`runtime_manifest_paths(repo_root)` 返回包含 design/plan/exec 三域。
- `test_draft_not_resolved_without_version()`：无 version 解析 plan/exec draft ⇒ `PromptError/PROMPT_RESOLVE`；显式 version 可解析。

**Step 2: Run test to verify it fails**

Run: `cd compiler && python3 -m unittest tests.test_prompt_rollout_gate -v`
Expected: FAIL（目录不存在）。

**Step 3: Write minimal implementation**

创建最小声明式包（1 scenario × 1 role × draft，`variant=default`，meta_vars 最小闭集，模板无域语义词汇）。用现有 `compute_content_hash` 规则生成 lockfile（脚本化一次性计算，结果落文件）。

**Step 4: Run test to verify it passes**

Run: `cd compiler && python3 -m unittest tests.test_prompt_rollout_gate -v`
Expected: PASS。

**Step 5: Commit**

`git add compiler/domains/plan/prompts compiler/domains/exec/prompts compiler/tests/test_prompt_rollout_gate.py && git commit -m "feat(prompt): add minimal plan/exec prompt packages (R4)"`

### Task 6: go-live 门禁 + R7 结转项（R5/R7）

**Files:**
- Modify: `compiler/tests/test_prompt_rollout_gate.py`
- Modify: `compiler/tests/test_prompt_manifest.py`（如需补历史基线空判定反例）
- Modify: `docs/architecture/prompt-artifact-layer.md`（仅当 R7 决定纳入文案修正；否则不动）
- Modify: `.rddf/plans/compiler-prompt-layer.md`（仅当决定纳入清理；否则在 review 记录归属）

**Step 1: Write the failing test**

- `test_golive_matrix_design_plan_exec()`：按 D3 输出矩阵断言；design 第 4 项（prompt 重试）= N/A（未启用/无生产者）且有理由；缺项不得 active。
- `test_untracked_lockfile_history_guard()`（R7 纳入项）：新建未跟踪 lockfile 场景下历史基线守卫不得空通过（按实现选择红/明确错误）。
- `test_no_kernel_diff_for_r4()`：测试中执行双证据命令（允许以 env 提供 base SHA；默认跳过并提示）——或作为 gate 脚本断言。

**Step 2: Run test to verify it fails**

Run: `cd compiler && python3 -m unittest tests.test_prompt_rollout_gate tests.test_prompt_manifest -v`
Expected: FAIL（gate/反例未落）。

**Step 3: Write minimal implementation**

落 gate 测试/检查脚本（优先 tests）。修复 lockfile 历史基线“未跟踪退化空判定”问题（若改动 `compiler/kernel/prompt/manifest.py`，需证明不引入域语义并记录 R4 base 拆分）；否则把该项改为显式失败并记录。R7：`context_rendered.allowlist` 明确不纳入本 change（文档/计划记录归属）；`canonical_source_sha256` 文案与主仓 plan 漂移按决定处理。

**Step 4: Run test to verify it passes**

Run: `cd compiler && python3 -m unittest discover -s tests -v`
Expected: PASS。

**Step 5: Commit**

`git add compiler/tests/test_prompt_rollout_gate.py compiler/tests/test_prompt_manifest.py compiler/kernel/prompt/manifest.py && git commit -m "test(prompt): add go-live gate and lockfile-history guard (R5,R7)"`（仅包含实际变更文件）

### Task 7: 文档同步 + 全量回归 + R4 证据

**Files:**
- Modify: `compiler/README.md`（如需）
- Modify: `compiler/kernel/README.md`（仅当核内实际变动；否则不动）
- Modify: `docs/architecture/prompt-artifact-layer.md`（仅当 R7 纳入文案修正）
- Modify: `openspec/changes/compiler-prompt-domain-rollout/design.md`（补 R4 base/证据/重试启用状态）

**Step 1: Write the failing test**

无新红测；用回归命令作为门。

**Step 2: Run test to verify it fails**

Run: N/A（回归门）。

**Step 3: Write minimal implementation**

补文档同步；在 design.md 记录：R4 base SHA、双证据输出、D3 design 重试=N/A（无生产者接线）或挡 2 证据。

**Step 4: Run test to verify it passes**

Run:
- `cd compiler && python3 -m unittest discover -s tests`（>=234）
- `python3 -m unittest discover -s workflow-transformer/design/tests`（>=111）
- `python3 -m unittest discover -s workflow-transformer/plan/tests`（21）
- `python3 -m unittest discover -s workflow-transformer/exec/tests`（16）
- `sha256sum -c compiler/fixtures/SHA256SUMS`（6/6）
- R4 双证据命令（记录输出）

Expected: 全绿，计数不低于基线。

**Step 5: Commit**

`git add <实际文档文件> && git commit -m "docs(prompt): sync rollout docs and record R4/R5 evidence"`
