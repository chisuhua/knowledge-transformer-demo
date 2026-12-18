# compiler-prompt-retry-e2e · design

## 0. 固定输入（D 决策，2026-12-18 用户裁决）

- **D1（失败项生产器落点）= A 域侧**：`workflow-transformer/design/failure_items.py`（纯函数、零 kernel 依赖）。
- **D2（attempt 重试驱动落点）= A 域侧**：`workflow-transformer/design/prompt_retry.py`（内核 runner 以 `run_one` 注入）。
- **D3（E2E 证据形态）= A1**：`llm-api` 后端 + 本地 stub HTTP server；**不新增 kernel 测试后端**（A2 禁用：生产注册表不容测试后端，且破 kernel 零 diff）。
- **D4（映射与终止口径）**：`section`→ASCII 机码 `code`（显式 code 优先）、`msg`→`reason`、`target`=节点 id、`field`=关系名/字段名（非空）；多节点失败拆多条；attempt 上限 **3 = 2 次重试**（协议 §6 L2「最多 2 轮」，与 `live_e2e_test.py` 的 `MAX_ATTEMPTS=3` 同口径）；达上限 ⇒ 停止并按既有 patch 协议 L1/L2 升级；无失败项 ⇒ 不重试。
- **D5（重试编排归属 + run 边界）= A′ 域侧编排 + 登记偏离**（见 §2）。
- **D6（失败项来源与靶向）= A**：`Report` 增**选填** `target`/`field`/`code`/`level_class`；来源只限 `validate.py`；L1/L2 分流；无靶向失败 ⇒ 不产条目；`field` 禁空串。
- **D7（重试可观测性）= A 不写 `model_retry`**：它是 `ADR-design-002` AC-B1 的穷举事件且属 L5 瞬态宿主失败 ⇒ 改用 attempt 递增的 `model_called`/`context_rendered` 序列 + K3 块内容作证据；kernel `EVENT_NAMES` 零改动。
- **D8（挡 2 状态载体）= 门禁从证据产物派生 `retry_status`**（`enabled`/`N/A`）；不写字面量、不改归档 design.md、不写 `.rddf/state`。
- **F1（kernel 零 diff）= 固定输入**：本 change 不改 `compiler/kernel/**`（含 `EVENT_NAMES`、后端注册表）。
- 上一 change 的 D1–D4（域侧产 K2/K3、allowlist 粗筛真源 + 字段级投影器过滤、挡 1/挡 2 分档、偏离登记批准人/落点/机判）**继续生效**。

## 1. 落点与边界

| 能力 | 落点 | 说明 |
|---|---|---|
| 校验报告选填元数据 | `workflow-transformer/design/validate.py`（`Report`） | `items` **三元组形状不变**（`render()`/`count()`/既有断言不回归）；元数据存 `details`（索引键） |
| section→机码冻结表 | `workflow-transformer/design/failure_codes.py` | `SECTION_CODES` 冻结 + `code_for_section`（未登记 ⇒ `ValueError`） |
| 失败项生产器 | `workflow-transformer/design/failure_items.py` | 纯函数：`(items, details)` → 四键元组；无靶向不产条目；不合格即抛错 |
| attempt 重试编排 | `workflow-transformer/design/prompt_retry.py` | `run_prompt_attempts`（注入 `attempt_fn`）+ `build_domain_attempt_fn`（域侧装配：校验 → 生产 → 过滤）+ `main()` CLI 产品入口 |
| 可见性过滤 | `workflow-transformer/design/prompt_projection.py`（既有） | 层 1 `filter_visible_failures` + 层 2 `filter_failure_items`（未改动语义） |
| go-live 门禁 | `compiler/tests/prompt_golive_gate.py`（改） | `failure_item_interface` 三项判定 + `retry_status` 派生 + 证据新鲜度 |
| 端到端证据产物 | `compiler/tests/fixtures/prompt_retry/evidence.json` | 记录 attempt 序列、K3 条目集合、掩码后 prompt 哈希、相关源文件 sha256 |
| 协议偏离登记 | 本文件 §2 | 批准人 + 落点 + 机判 + 范围 + 理由 |

## 2. D5 协议偏离登记

| 字段 | 值 |
|---|---|
| 偏离 | 重试编排（attempt 递增 + 终止判定 + 失败项回灌）落**域侧** `workflow-transformer/design/prompt_retry.py` |
| 抵触条款 | `docs/architecture/design-e2e-patch-protocol.md` **§1 首段**「状态跳转、**重试判定**、权限校验一律归 runner」 |
| 批准人 | user@2026-12-18 |
| 落点 | `workflow-transformer/design/prompt_retry.py`（编排）+ `workflow-transformer/design/prompt_retry.py::main`（CLI 产品入口） |
| 机判 | ① `compiler/tests/prompt_golive_gate.py::_non_test_call_sites` —— **AST 级真实调用**（`ast.Call` 节点；注释/字符串不算） ② `workflow-transformer/design/tests/test_prompt_retry.py`（上限 = 3 attempt；`test_scope_is_recomputed_each_round` 断言每轮按当轮图重算 scope） ③ `compiler/tests/test_prompt_retry_cli.py`（**CLI 直接可执行**：不设 `PYTHONPATH` 跑一轮；K2 非硬编码；读集取自 allowlist 真源） ④ `compiler/tests/test_prompt_retry_gate.py`（缺调用点 / 缺证据 / 证据陈旧 ⇒ 前置 fail ⇒ active 被拒） ⑤ `compiler/tests/test_prompt_retry_e2e.py`（证据记录的源文件集合**自锁**：与 `EVIDENCE_SOURCES` 精确相等，不许静默缩小） |
| 范围 | **仅 L2（不变量级）缺陷反馈**；不实现 L1（Schema 级）降级/路由；不改协议文本（改协议属 architect） |
| 理由 | 内核无 ADR 依据的通用重试状态机；域侧编排可保持 kernel 零 diff，且让「重试判定」随域语义演进 |
| 残留 | 若后续内核引入重试状态机，本偏离应被取代；协议文本未同步（登记项，非本 change 范围） |

## 3. 边界口径（机判写死，实现期不得当 bug 临时加行为）

| 场景 | 口径 |
|---|---|
| 无靶向失败（Schema 根错 / 依赖成环 / 缺边 / target 不存在） | 生产器**不产条目** ⇒ 不进 K3（D6） |
| `field` 为空 | 生产器**抛错**（fail-closed） |
| 范围外 target | 被层 1 过滤（结构性不可见，非「误伤」） |
| 过滤后为空 | 不追加 K3、不报错 |
| 过滤后 > 8 条 | renderer 静默截断（`K3_LIMIT=8`，既有行为） |
| 短 id（< 4）/ 短载荷（< 6） | 不成为 hidden marker ⇒ 层 2 拦不住（R7 已登记边界） |
| 图在轮间被改写 | 每轮从当前图重算 scope（`visible_targets` + `hidden_markers` 同轮产出） |
| `written_targets` | 本 change **无写入侧**（不做 patch 应用）⇒ 恒为空 ⇒ 只有可见范围参与过滤 |
| attempt 上限 | 3 attempt = 2 次重试；达上限 ⇒ `retry_exhausted=True`（由调用方按 L1/L2 升级） |
| 每次尝试 | 新 `run_id`（协议 §4「每个 run 各一条 `run_started`」）⇒ raw 分散，证据只取目标 attempt 文件 |
| 读集来源 | CLI / 域侧编排**只从 allowlist 真源** `compiler/domains/design/role_read_allowlist.json#read_scopes[role]` 取读集（不硬编码、不扩大）；未知角色 ⇒ 抛错（fail-closed） |
| K2 产出方 | K2 字节由 `prompt_projection.py::project_role_scope` 产出，**与 K3 过滤同源**（同一次 scope 调用）；禁止 `k2="[]"` 之类占位 |
| `model_retry` | 本 change **不写**（L5 穷举事件） |
| prompt 字节的可复跑性 | 模板含 `{{run_id}}`/`{{attempt}}` ⇒ 跨运行可比的是**掩码后**字节 + K3 内容；不比较 `session_id`（依对象地址）与 stub 端口 |
| `live_e2e_test.py::_structure_failures` | legacy test-only（kernel 级形状：`field` 可空、`target="graph"`）⇒ 不满足域侧契约，已显式登记 |

## 4. 挡 2 状态与门禁

- `retry_status` **由证据产物派生**（`compiler/tests/prompt_golive_gate.py::retry_status`）：证据存在且源文件 sha256 仍匹配 ⇒ `enabled`，否则 `N/A`。不写字面量、不改归档 design.md、不写 `.rddf/state`。
- `failure_item_interface` 前置三项：① 接口暴露 ② 生产者有**非 tests 真实调用点**（AST `ast.Call` 节点；注释 / 字符串不算）③ 证据存在且**全部 13 个源文件**新鲜（域侧生产/过滤/编排 + 读集真源 + design prompt 包 + kernel prompt 装配；`manifest.json` 的 `status` 不参与哈希 ⇒ 场景 draft↔active 不令证据陈旧）。三项齐备才 `pass`；缺任一 ⇒ `fail` ⇒ 标 `active` 的场景被 `active_gate_violations` 拒绝。
- `design-specifier-draft` **保持 `draft`**（启用 ≠ 场景 active；场景转 active 需另行走 go-live 流程）。

## 5. R4 证据（执行时回填）

- base SHA：`b1148af4e1077daa6da8262f520d2fc5c03d1fac`（worktree 创建时 HEAD；P0 proposal + P1 plan 提交）
- `git diff --name-only <base>...HEAD -- compiler/kernel`：空（0 行）
- `git ls-files --others --exclude-standard -- compiler/kernel`：空（0 行）
- 回归（worktree 内）：`compiler/tests` 272 OK（基线 258，新增 14：E2E 5 / CLI 2 / 门禁反例 7）、`workflow-transformer/design/tests` 160 OK（基线 126）、`plan/tests` 21 OK、`exec/tests` 16 OK；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK；无 skipped。
- 端到端证据产物：`compiler/tests/fixtures/prompt_retry/evidence.json`（attempt 序列 [1,2]、K3 条目集合、**被断言消费的**掩码后 prompt 哈希、13 个源文件 sha256 + 覆盖自锁）。
