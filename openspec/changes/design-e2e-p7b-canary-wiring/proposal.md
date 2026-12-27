# design-e2e-p7b-canary-wiring

> **状态：已立项，待实施**（2026-12-27，planner）。
> 触发：roadmap **BL-20 剩余** —— `ADR-design-013` §2「P-7b 域侧 canary 串来源」口径已定（2026-12-27 增补，提交 `7f89f49`）；接线与端到端证据尚未立项。
> 上游依据：`docs/adr/ADR-design-013-read-isolation.md` §2「P-7b 域侧 canary 串来源」+ `## Verification` 的 **AC-R9**；`docs/adr/ADR-design-002-execution-backend.md` §4 表 P-7b 行 / §4.2 / AC-B7；`docs/architecture/design-e2e-patch-protocol.md` §5。

## Why

`design-e2e-read-isolation` 已交付内核载体（`compiler/kernel/runner.py::RunOptions.canary_tokens` + `_assert_canary_faces` 四观察面断言），但**域侧未接线**：

- `workflow-transformer/design/prompt_retry.py::run_one` 构造 `RunOptions` 时未传 `canary_tokens` ⇒ `canary_tokens` 恒空 ⇒ `_assert_canary_faces` 返回 `asserted=False`、**不落** `isolation_canary` 行 ⇒ P-7b 在生产路径**从未生效**（空集合 ⇒ 断言静默空转）。
- `project_role_scope` 的 `hidden_markers` 不能直接当 canary 串：实测（2026-12-26，role=specifier × `design/sample/graph.json`，162 个 hidden_markers）有 2 个（`D-004` / `E-003`）与可见 K2 存在子串碰撞 ⇒ 直接当 forbidden token 会把正常 run 判成 L4 失败（必然假阳性）。
- 2026-12-27 `ADR-design-013` §2 增补已定口径（方案 C 双轨：生产路径派生 + 夹具层植入唯一哨兵；资格规则五条；碰撞剔除；`failed=True` 编排级致命；空集合显式记录）⇒ 缺的是**域侧接线与端到端证据**（AC-R9）。

## What Changes

1. **域侧派生纯函数**（`workflow-transformer/design/prompt_projection.py`）：新增 `derive_canary_tokens(role, graph, read_allowlist, write_allowlist, *, schema_enums, corpus, min_len=12)`（签名以 `design.md` 定稿为准），**纯函数**（无 IO / 时钟 / 随机），与 `project_role_scope` 同一次投影同源：
   - **候选** = 非 allowlist 且非本角色写集的隐藏内容（范围外节点载荷值 + 被剥离字段的值；测试断言派生集合 ⊆ `hidden_markers`）；
   - **写集排除** = `compiler/domains/design/role_write_allowlist.json` 的 `roles[role].node_types` + `roles[role].fields`，按**节点 / 字段来源**排除（不按值全局排除）；`conditional_grants` / `kernel_only_fields` 的处置在 `design.md` 钉死；
   - **资格规则五条**（全满足才入选）：① 排除公开 id 模式 `^(ADR|DSN|EXT|SH|V|N|R|A|C|D|T|O|E|S|M|F)-[0-9]{3}$`；② 排除图 schema 枚举取值；③ 内容长度 ≥ 12（**起步值、只许上调**）；④ 与合法可见语料无**子串**碰撞；⑤ 判定方向固定 `token in corpus`、大小写敏感；
   - schema 枚举与 id 正则来源 = `workflow-transformer/design/schema/*.schema.json` 递归收集，由接线层读入后作为纯函数入参（投影模块不做 IO）；
   - **不改 `hidden_markers` 语义**（不改 `project_role_scope` 返回值形状；不把碰撞剔除并入 `hidden_markers` ⇒ 会削弱 K3 层-2 过滤）。
2. **接线层**（`workflow-transformer/design/prompt_retry.py::run_one`）：
   - **碰撞语料** = 渲染后 **K1** + 替换 `call_meta` 后的 **D1 / D2** + **K2** + 实际 **K3** 块（含键名与定界符）+ **合法配置值**（`endpoint` / `provider` / `model` / `scenario_id` / `stage` / `role` / `instance` / `variant` / `clock` / `run_id`）；**禁用** `final_output` / `tool_trace`；
   - 语料渲染复用**同一 kernel 渲染函数**（不另写渲染，防与 `runner._prepare_prompt` 字节漂移）；`prompt_retry.py` 仍**无模块级 kernel import**（`build_domain_attempt_fn` 的 stub 注入路径保留）；
   - 每轮（attempt）**重算**（K3 逐轮变化，不得缓存首轮）；
   - 派生结果传 `RunOptions.canary_tokens`；
   - **`failed=True` 编排级致命**：不执行本轮校验 / 失败项生产（`validate_graph` / `produce_failure_items` 均不调用）、**不回喂 K3**、**不续轮**；`main()` 以非零退出码结束（固定 `1`）并写 stderr；**不**按 `reason` 文案匹配、**不**扫台账 `leaked` 行；每次 run 的 `run_dir` **隔离**（避免同名 `run_started` 在共享 `events.jsonl` 上追加）；
   - **空集合**：不落 `isolation_canary` 行（不得伪造 `leaked=false`），但须**显式记录**（stderr 固定可断言标记；不新增台账字段）⇒ 不得静默通过；
   - **夹具层**：植入唯一哨兵义务**保留**（高熵唯一哨兵置非 allowlist 来源）；写入禁区 = 权威 / 受控图文件与**生产** run 目录 / 台账；允许测试隔离的临时目录内写一次性夹具图与临时 `run_dir`。
3. **证据与杂项**：
   - `compiler/tests/fixtures/prompt_retry/evidence.json` 的 `source_sha256` 按既有生成器重算（**仅**哈希新鲜度，不构成行为证据）；新增真源（`role_write_allowlist.json` / schema 枚举来源）是否并入 `EVIDENCE_SOURCES` 在 `design.md` 钉死；
   - `prompt_retry.py:45` docstring `run_one(attempt, k3)` → 实际 3 参，顺手修正；
   - **测试**：AC-R9-1 … AC-R9-10 的机器载体；端到端证据（真实 S1 正常产出零误报 + 注入泄漏 mutation 必红）。

## Out of Scope

- **不改** ADR 文本（`ADR-design-013` §2 增补 / `ADR-design-002` §4 表 / patch 协议 §5 已由 architect 同批同步，`7f89f49`）；ADR 的「关联 change」回填属 architect。
- **不改** `hidden_markers` 语义 / `filter_failure_items`（K3 层-2 过滤）。
- **不覆盖**「读到未复述 / 非逐字改写」（用户 2026-12-15 裁决粒度不变）。
- **不改** P-7a / P-8 / 四观察面断言逻辑与 L4 分流；不改 `RunOptions.canary_tokens` 载体。
- **不新增** CLI 参数 / schema 字段 / 事件名（AC-R8 保持）；`canary_id` 沿用 `<source>:<face>`（不区分夹具轨 / 生产轨、不标识命中的 token）。
- **不做** A 后端接线（当前接线点只跑 B：`prompt_retry.main` 固定 `backend="llm-api"`；B 侧三处置，`tool_trace` 恒空）。

## 固定输入（D 决策；metis 1 轮折入）

| # | 决策 |
|---|---|
| D1 | 派生函数=纯函数，与 `project_role_scope` 共用同一遍历 helper，返回 ⊆ `hidden_markers`；**不**给 `project_role_scope` 返回值加来源字段（会破坏既有形状） |
| D2 | 语料由接线层用**同一 kernel 渲染函数**预渲染取得，作为 `corpus` 纯函数入参；语料构造与渲染的字节漂移由「同一函数」消除 |
| D3 | 每 attempt 重算派生集合（K3 逐轮变化，不缓存首轮） |
| D4 | `failed=True`（任何原因）⇒ 编排级致命：不校验、不回喂 K3、不续轮、`main()` 固定返回 `1`、stderr 写 reason；不按 reason 文案、不扫台账 |
| D5 | 空集合：不落 `isolation_canary` 行；stderr 固定标记显式记录；run 非致命继续（不得被读成已断言） |
| D6 | `run_dir` 隔离粒度在 `design.md` 钉死（不得新增 CLI 参数）；测「同 `run_dir` 连续两次运行不产生重复同名 `run_started`」 |
| D7 | 所有节点 id 的处置按 schema id 正则（AC-R9-2）；超 3 位 / 非标准 id 用例必须覆盖 |
| D8 | 门槛 12 = 模块常量 + 「只许上调、不得下调」锁定测试 |

## metis 结论（1 轮，2026-12-27）

> metis 输出为**材料**非判据；已折进本稿的要点（P0 8 条 → What Changes / 固定输入 / AC；P1 7 条 → AC-R9-2/3/4/5/8 与 design.md 待钉项）。

- **P0 已折**：派生契约与写集按来源排除（D1）；语料来源与同函数渲染（D2）；合法配置值枚举（What Changes 2）；编排终止契约与 `run_dir` 隔离（D4/D6/AC-R9-6）；空集合显式记录形态（D5/AC-R9-7）；e2e 非空 S1 夹具（AC-R9-9）；AC 拆条带载体（AC-R9-1…10）；`evidence.json` 重算与 `EVIDENCE_SOURCES`（What Changes 3 / AC-R9-10）。
- **P1 已折**：id 处置（D7）；schema 枚举/正则来源（What Changes 1）；门槛锁定（D8/AC-R9-2）；夹具写入禁区（AC-R9-5）；`hidden_markers` 不变回归锁（AC-R9-4）；「去掉接线必红」判别力入库（AC-R9-9 反例语义）。

## 验收标准

- [ ] **AC-R9-1** 派生集合 = `hidden_markers` 的**子集**（同一次投影同源；排除本角色**写集**覆盖的节点类型与可写字段内容 ⇒ 自写内容不算越权）：纯函数确定性（同输入两次相等、无 IO / 时钟 / 随机）、六角色 × 样本图断言 `derived ⊆ hidden_markers`；写集排除按节点 / 字段来源（不按值全局排除，同名文本对用例）。
- [ ] **AC-R9-2** 资格规则**机判**：排除公开 id 模式（`^(ADR|DSN|EXT|SH|V|N|R|A|C|D|T|O|E|S|M|F)-[0-9]{3}$`）、排除图 schema 枚举取值、内容长度 ≥ 12（门槛为 §2 的**起步值**，**只许上调**，上调不破坏本条）；含 11 / 12 边界与超 3 位 id（`N-1000` / `OPTION-9`）用例；门槛为模块常量且「只许上调、不得下调」有锁定测试。
- [ ] **AC-R9-3** 碰撞剔除语料 = 渲染后 K1 + 替换 `call_meta` 后的 D1/D2 + K2 + 实际 K3 块（含键名与定界符）+ 合法配置值（`endpoint` / `provider` / `model` / `scenario_id` / `stage` / `role` / `instance` / `variant` / `clock` / `run_id`），**禁用** `final_output` / `tool_trace`；反例：把禁用的两面并入语料 ⇒ 泄漏 mutation 被吞（须红）；语料渲染与 `runner._prepare_prompt` 同函数（不另写渲染）；`prompt_retry.py` 无模块级 kernel import。
- [ ] **AC-R9-4** `hidden_markers` 语义**不变**（`project_role_scope` 返回值形状与 `filter_failure_items` 层-2 行为不变；既有 `test_prompt_projection.py` / `test_failure_marker_safety.py` 全绿）。
- [ ] **AC-R9-5** 夹具层植入唯一哨兵义务保留，写入禁区仅限权威图与生产 run 目录 / 台账（测试隔离临时目录内的一次性夹具图与临时 `run_dir` 允许）。
- [ ] **AC-R9-6** 编排层传 tokens 并**消费 `failed=True`**（编排级致命：不校验、不回喂 K3、不续轮；`main()` 非零退出；`run_dir` 隔离）—— 逐条可断言之：`validate_graph` / `produce_failure_items` 调用 0 次、`attempts == 1`、stderr 含原因、同 `run_dir` 重跑不产生同名 `run_started`；**反例**：`failed=True` 且 reason 不含「canary」/ 台账 `leaked` 全 false 时仍必须致命。
- [ ] **AC-R9-7** **空集合 ⇒ 不落** `isolation_canary` 行，且**派生集合为空须显式记录**（固定 stderr 标记；不新增台账字段；不得静默空转）。
- [ ] **AC-R9-8** 不新增 CLI 参数 / schema 字段 / 事件名（AC-R8 保持）—— `--help` 选项集冻结、`isolation_canary` payload 仍 `{role, canary_id, leaked}`、schema 文件零 diff。
- [ ] **AC-R9-9** 端到端证据：**真实 S1 正常产出**（schema 合法、**非空** patch，含新增 NEED 与必填 `origin`、正常新 id）⇒ **零误报**；注入泄漏的 mutation（后端回含**派生后未剔除 token** 的 `final_output`）⇒ `leaked=true` ⇒ 该 run 失败（L4）且 CLI 非零退出；⚠️ **不得**用 `{"ops": []}` 空 patch 充当无误报正例；正例须断言派生集合**非空**且 `isolation_canary` 四行 `leaked=false`；负例 token 从派生集合动态取并断言不在 corpus；「去掉接线必红」判别力测试（`canary_tokens` 置空 ⇒ 泄漏用例回到假绿）。
- [ ] **AC-R9-10** 证据新鲜度：`compiler/tests/fixtures/prompt_retry/evidence.json` 的 `source_sha256` 按既有生成器重算（**仅**哈希新鲜度，不构成行为证据）。
