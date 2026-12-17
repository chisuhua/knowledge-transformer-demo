# compiler-prompt-domain-rollout · design

## 0. 固定输入（来自 improvement §7，P0/P1 必带）

- **D1（接口形态）= A**：调用方产出 `K2/K3`，投影/过滤落 `workflow-transformer/design/`（plan/exec 各自域实现单点）；`compiler/kernel/prompt+runner` 仅装配/定界/hash/台账。禁止 kernel 侧注册表/插件回调加载域投影器；禁止 `compiler/domains/` 放可执行投影逻辑。
- **D2（allowlist 字段级）= C（B 落地）**：`role_read_allowlist.json` 保持节点类型粗筛真源；字段级隔离由投影器负责；行为级 canary 测试锁不可见字段不泄露（K2/prompt/raw/错误消息）。
- **D3（design prompt 重试）= A（分两挡）**：挡 1 必做（结构化失败项接口+可见性过滤+反例/canary+门禁机判，缺接口不得启用重试）；挡 2 仅同批接入生产者+端到端证据才宣告启用，否则 **N/A（未启用）**。
- **D4（allowlist 偏离登记批准人）= 用户裁决 2026-12-18**：与源方案 §6.3 的偏离**逐角色登记**（批准人 + 落点 + 机判），批准人 = 用户本次裁决；保留收窄、不扩大读范围；architect 的 IntentBrief 化与 auditor 的快照/graph_hash 投影超出本 change 范围，留后续。

## 1. 落点与边界

| 能力 | 落点 | 说明 |
|---|---|---|
| allowlist 粗筛真源 + 偏离登记 | `compiler/domains/design/role_read_allowlist.json` | 声明式数据（D2/D4；`_meta.read_isolation.roles`） |
| K2 投影（design） | `workflow-transformer/design/prompt_projection.py` | 纯函数；不读 kernel 域语义；字段级过滤 |
| K3 过滤/规范化（design） | `workflow-transformer/design/prompt_projection.py`（同模块） | 结构化 `{code,target,field,reason}`；可见性过滤（层 1 + 层 2） |
| plan/exec 最小 prompt 包 | `compiler/domains/{plan,exec}/prompts/` | 声明式（manifest+md/txt+versions.lock） |
| go-live 门禁实现 | `compiler/tests/prompt_golive_gate.py` | 前置判定逻辑（tests 侧，不把域语义判定塞进 kernel） |
| go-live 门禁用例 | `compiler/tests/test_prompt_rollout_gate.py` | 矩阵断言 + 反例（缺项 ⇒ active 被拒） |

## 2. R1 allowlist（粗筛，D2）+ 偏离登记（D4）

目标（节点类型层，字段级由投影器+canary 约束）：
- `specifier`: `["SH","REQ","ASSUME","VOICE"]`（补 `VOICE`）
- `driver`: `["SH","REQ","ASSUME","NEED","DRIVER"]`（补齐缺失键）
- `architect`: `["SH","REQ","DRIVER","NEED","ASSUME","CHOICE"]`（去掉 `OPTION/TENSION`；CHOICE 仅允许投影器暴露已决 chosen 必要字段，recommendation/options 禁止）
- `evaluator`: `["SH","REQ","DRIVER","TENSION","OPTION","FINDING","CHOICE"]`（补 CHOICE 以支持评估上下文；字段级策略按角色，见 §3）
- `author`: `["SH","REQ","DRIVER","TENSION","OPTION","FINDING","CHOICE","ADR","DESIGN"]`（补 ADR/DESIGN/CHOICE）
- `auditor`: `[]`（保持空读集）

**与源方案 §6.3 的偏离登记（D4）**：allowlist 与源方案读隔离矩阵**不逐字相等**（架构上不可能逐字相等：architect 需 IntentBrief 化、auditor 需快照/graph_hash 投影，均超本 change 范围）。逐角色登记在 `role_read_allowlist.json` 的 `_meta.read_isolation.roles`，每条含：
- `expected_types`：源方案 §6.3 该角色的可见节点类型（声明式登记，作为差异判定基准）
- `status`：`deviation`（与期望不一致）/ `aligned`（一致）
- `deviation`：差异说明
- `approver` / `landing` / `machine_check`：批准人（用户裁决 2026-12-18）+ 落点 + 机判位置

机判（`compiler/tests/prompt_golive_gate.py::check_allowlist_alignment`）：① 机制真源 §5 #2 的补齐（`driver` 存在、`specifier⊇VOICE`、`author⊇{ADR,DESIGN,CHOICE}`）与收窄（`architect∌OPTION`）判据；② 每个角色都要有登记条目；③ 差异 ⇒ 必须 `status=deviation` 且批准人/落点/机判三项非空；④ 一致 ⇒ 不得留 `deviation` 条目（防陈旧）；⑤ 登记类型必须在已知节点类型集合内。

> 残余边界（已登记，不在本 change 关闭）：architect 仍是节点类型粗筛而非源方案的 IntentBrief 内核投影；auditor 无快照/graph_hash 投影；author 少读 ELEM/SCENARIO/MS 等冻结产物。放宽需 architect 裁决。

## 3. R2 K2 投影契约（D1/D2）

模块：`workflow-transformer/design/prompt_projection.py`。函数：

- `project_role_scope(role, graph, allowlist, *, selected_choices=None) -> dict`
  返回 `{"k2": str, "visible_targets": tuple[str,...], "hidden_markers": tuple[str,...]}`（一次投影同时产出 K2 字节与 K3 同范围 ⇒ K2/K3 范围同源）。
- `project_prompt_context(role, graph, allowlist, *, selected_choices=None) -> str`：等价于 `project_role_scope(...)["k2"]`（调用方只要 K2 字节时用）。

契约：
- 输入：`role` 字符串（决定字段级策略）；`graph` dict（或快照）；`allowlist` 节点类型列表（粗筛真源）；`selected_choices` 可选 `{choice_id: chosen}`。
- 输出：canonical JSON 字符串（UTF-8，键序稳定），仅含 allowlist 允许的节点类型。
- 字段级策略（按角色，源方案 §6.3）：
  - 保守角色（architect 等）：CHOICE 仅保留 `id/type/chosen/status`；任意深度的 `recommendation` / `options` 键被剥离（含嵌套载荷）。
  - `evaluator`：CHOICE 保留**全字段**（源方案 §6.3：Evaluator = 全部 OPTION + claims + CHOICE 全字段）；`recommendation`/`options` 不剥离。
  - 其余角色的非 CHOICE 节点：剥离 `recommendation` / `options`（任意深度）。
- `selected_choices`：提供时**只投影映射内的 CHOICE**（已决口径），映射外的 CHOICE 连同其载荷都视为隐藏；未提供时不做已决收窄（未决 CHOICE 的 id/status 仍进 K2，但不含 recommendation/options）——残余边界，已登记。
- 可见范围产物：`visible_targets` = 投影后节点 id（与 K2 同序）；`hidden_markers` = 机器派生的不可见内容（范围外节点的 id 与载荷字符串 + 被剥离字段的值；已可见的值不算隐藏；长度 < 4 的标记丢弃以免误伤）。
- 确定性：同输入字节级一致；不读时钟/环境/随机。
- 空 allowlist => `"[]"`（稳定空投影，K2 块仍由 renderer 包裹）。
- K2 定界符碰撞：投影输出若含 `<<<CONTEXT_DATA>>>`/`<<<END_CONTEXT_DATA>>>` => 抛 `ValueError`（fail-closed；renderer 也有防线）。
- 不截断；`context_hash` 由 runner 对 K2 字符串计算（现有行为）。

## 4. R3 K3 结构化失败项（D1/D3 挡 1）

数据形状：`{"code": str, "target": str, "field": str, "reason": str}`（均非空字符串）。

函数（签名与语义逐字如下）：
- `normalize_failure_items(items) -> tuple[dict,...]`：校验形状/类型（键集恰为四键、值均非空字符串），不符即抛错（fail-closed）。
- `filter_visible_failures(items, *, visible_targets=(), written_targets=()) -> tuple[dict,...]`：**层 1，可见性过滤**。仅保留 `target ∈ visible_targets ∪ written_targets` 的条目；两者皆空 ⇒ **不放行任何条目**（fail-closed）；判定在 **target 级**（不猜节点类型、不做前缀匹配）。
- `filter_failure_items(items, *, visible_targets=(), written_targets=(), hidden_markers=()) -> tuple[dict,...]`：**层 1 + 层 2（隐藏内容守卫）**。层 2 在层 1 之上再丢弃「载荷含该角色不可见内容」的条目；`hidden_markers` 由 `project_role_scope` 从图内**机器派生**（非调用方手填）。

**与内核已签批契约的关系（无偏离）**：归档 `openspec/changes/archive/2026-12-17-compiler-prompt-layer/design.md` §3.5 与机制真源 `docs/architecture/prompt-artifact-layer.md` §3 规定过滤为「保留 `target ∈ visible_targets ∪ written_targets`」（`visible_targets` 由 K2 同一可见范围导出，域侧对齐归本 change）。本模块的层 1 即该不变量的域侧实现，内核同名实现 `kernel.prompt.filter_structured_failures` 是参考实现；二者语义由 parity 测试锁定（`workflow-transformer/design/tests/test_prompt_projection.py::K3VisibilityTests::test_filter_parity_with_kernel_reference` 与 `compiler/tests/test_prompt_rollout_gate.py::CanaryWiringTests::test_k3_filter_parity_with_kernel_reference`）。层 2 是**更严**的域侧追加约束（机制真源 §3 的「可进入」是必要条件），不改变已签批不变量。

- 排序/上限由 renderer 负责（现状）；本模块输出规范化后的可见子集。
- D3 状态：design prompt 重试 = **N/A（未启用）**（无域校验器→结构化失败项生产者接线）。挡 1 交付接口+过滤+测试+门禁。

## 5. R4 plan/exec 最小包

- `compiler/domains/plan/prompts/`：scenario `plan-decomposer-draft`（domain=plan, stage=S1, role=decomposer, variant=default, status=draft, version=1）。
- `compiler/domains/exec/prompts/`：scenario `exec-implementer-draft`（domain=exec, stage=S1, role=implementer, variant=default, status=draft, version=1）。
- 模板仅通用指令，无域语义词汇；lockfile 由 `compute_content_hash` 计算。

## 6. R5 go-live 门禁（tests 侧，单一机判口径）

实现：`compiler/tests/prompt_golive_gate.py`（判定逻辑）+ `compiler/tests/test_prompt_rollout_gate.py`（断言与反例）。

**前置判定全部来自实际制品/源码状态**（不写死结论字面量）：

| 前置 | 判据 |
|---|---|
| `k2_projector` | 域投影器模块存在且暴露 `project_prompt_context` |
| `context_rendered_event` | 内核台账 `EVENT_NAMES` 含 `context_rendered` |
| `runner_prompt_hash` | 内核 runner 源码存在 `prompt_hash` 写入语句 |
| `failure_item_interface` | 域侧结构化失败项接口存在（`normalize_failure_items` + `filter_visible_failures`） |
| `allowlist_alignment` | allowlist 满足 §5 #2 补齐/收窄判据 + 偏离登记完整（§2 机判） |

**矩阵（pass/fail/N/A + 理由）**：`domain_matrix(root, domain)` 返回逐前置状态；未声明 go-live 的域（plan/exec）记 `N/A`（理由：未声明 go-live），design 逐项给出 `pass`/`fail` + 判据详情。矩阵值是**读制品算出来的**，改实现/改 allowlist 会让用例变红（用例断言的是算出来的值，不是字面量）。

**active 门禁语义**：`active_gate_violations(root)` —— 任何被标 `active` 的场景，其域的全部适用前置必须为 `pass`，否则报违规（`域/scenario: 标 active 但前置未满足 -> [...]`）。plan/exec 未接入投影器 ⇒ 其场景标 active 即违规。

**反例（缺项会红/被拒，用例可证）**：
1. `test_missing_projector_makes_matrix_fail`：缺域投影器 ⇒ 矩阵 `k2_projector=fail`。
2. `test_active_without_prerequisites_is_rejected`：场景标 `active` + 缺投影器 ⇒ 门禁报违规。
3. `test_active_with_unregistered_deviation_is_rejected`：场景标 `active` + 偏离登记缺批准人 ⇒ `allowlist_alignment=fail` ⇒ 门禁报违规。
4. `test_active_with_all_prerequisites_passes`（反向对照）：前置齐备时 `active` 不被误拒（门禁不空转）。
5. `test_no_active_scenario_violates_gate`：当前仓库无 `active` 场景 ⇒ 无违规。

## 7. R7 结转项处置

- `context_rendered.allowlist` 差异：**不纳入本 change**（后续协议对齐；需同批定值域/改协议/实现/测试）。
- 历史基线守卫「未提交/浅克隆退化为空判定」：**纳入本 change**（新建 lockfile 会踩中）+ 反例。口径改为：lockfile 不在 `HEAD` 中 ⇒ `<uncommitted>` 违规（fail-closed）；在 `HEAD` 中但 `git log` 取不到历史（浅克隆边界）⇒ 以 `HEAD` 版本为基线继续校验（不误报、不空过）。plan/exec 新建 lockfile 同样纳入守卫覆盖。
- `canonical_source_sha256` 文案漏提 / `.rddf/plans/compiler-prompt-layer.md` 主仓漂移：**不纳入本 change 代码/文档修复**（归属 compiler-prompt-layer 结转清理/后续 docs 小修），在本 design 记录归属。

## 8. R4 证据（执行时回填）

- base SHA：`66693d0d11158818ff1d056f6c0732a806b0ef61`（worktree 创建时 HEAD；本 change 未改 `compiler/kernel/**`）
- `git diff --name-only <base>...HEAD -- compiler/kernel`：空（执行时核对 0 行）
- `git ls-files --others --exclude-standard -- compiler/kernel`：空（0 行）

## 9. P2.5 critic 第 1 轮处置（2026-12-18）

critic 结论：`REJECT`（`mergeable: no`，`scope_exceeded: false`），2 个 BLOCKER：

| # | BLOCKER | 处置 |
|---|---|---|
| 1 | K3 契约分叉 / 默认 fail-open（域侧 `filter_visible_failures` 与已签批 `filter_structured_failures` 语义不一致：缺 written-set、猜节点类型、空范围全量放行；且 design.md §4 签名与实现不符） | 层 1 改为与内核**同一不变量**（`visible_targets ∪ written_targets`、target 级、空范围 fail-closed），并加 parity 测试锁定；design.md §4 逐字重写（签名 + 语义 + 与归档 §3.5 的关系：实现该不变量，无偏离）。隐藏内容保护移至层 2（隐藏标记机器派生），不再依赖调用方手填 `forbidden_markers` |
| 2 | R5 门禁是字面量自断言（矩阵硬编码后自断言，缺项不会红；auditor 偏离无批准人登记） | 门禁改为**读制品/源码**判定（`compiler/tests/prompt_golive_gate.py`）；矩阵值由计算得出；补 4 条反例（缺前置 / 标 active 被拒 / 偏离未登记被拒 / 前置齐备不误拒）；偏离逐角色登记（批准人 = 用户裁决 2026-12-18，见 §2 与 allowlist `_meta.read_isolation`） |

SHOULD_FIX 处置（逐条）：
- `selected_choices` 契约空转 → 已生效（只投影映射内 CHOICE）+ 残余边界登记（§3）。
- 字段级隔离只到顶层 → 改为**任意深度**剥离 `recommendation`/`options`（§3）。
- evaluator 补 CHOICE 被统一剥离架空 → 字段级策略**按角色**（evaluator = CHOICE 全字段，源方案 §6.3）（§3）。
- 逐角色偏离未登记 → 已逐角色登记（§2）。
- K2 未定义「调用方须传已收窄图」→ §3 记残余边界（architect 的 IntentBrief 化留后续）。
- 真源文案漂移（`docs/architecture/prompt-artifact-layer.md` §5 #2 仍写 architect 含 OPTION）→ 已同步（该文件属 `docs/architecture`，事实句同步，非决策变更）。
- R7 守卫未覆盖 plan/exec lockfile → 已覆盖 + 反例（§7）。
- `<no-history>` 口径可能误伤浅克隆 → 改为 `<uncommitted>` + `HEAD` 基线（§7）。
- `forbidden_markers` 依赖调用方 → 已改为机器派生的层 2（§4）。

NITS 处置：`assertNotIn("recommendation", scopes["architect"])` 恒真断言已删（真正生效的证据是 canary 用例）；`role` 参数现参与判定（字段级策略按角色）；exec 模板正文场景标识保留（`exec-implementer-draft`，与 manifest 绑定，不改）。
