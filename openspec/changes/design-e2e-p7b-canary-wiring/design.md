# design-e2e-p7b-canary-wiring · design

> 配套提案：`proposal.md`（AC-R9-1 … AC-R9-10）。真源：`docs/adr/ADR-design-013-read-isolation.md` §2「P-7b 域侧 canary 串来源」+ `## Verification` 的 AC-R9；`docs/architecture/design-e2e-patch-protocol.md` §5。
> **状态：已实施（2026-12-27）—— 载体见 §3；实施偏差与后果见 §4。**

## 1. 实施前现状缺口（2026-12-27）

| 缺口 | 位置 | 实施前现状 |
|---|---|---|
| P-7b 域侧 canary 串来源 | `workflow-transformer/design/prompt_projection.py` | 只有 `project_role_scope(...)[\"hidden_markers\"]`（162 个含 2 个碰撞串），无资格规则 / 无碰撞剔除 |
| 接线点未传 tokens | `workflow-transformer/design/prompt_retry.py::main.run_one` | 构造 `RunOptions` 未传 `canary_tokens` ⇒ `canary_tokens` 恒空 ⇒ 不落 `isolation_canary` 行 |
| `failed=True` 未消费 | `prompt_retry.py::build_domain_attempt_fn` / `main` | 丢弃 `run()` 返回值、继续校验 / 回喂 K3 / 续轮；`main()` 恒 `return 0` |
| 碰撞语料不可得 | `prompt_retry.py` | 无渲染后的 K1/D1/D2/K2/K3 与配置值语料 |
| 空集合静默空转 | `prompt_retry.py` | 无显式记录 |
| 同 `run_dir` 重跑 | `prompt_retry.py` | 固定 `run_id=design-<attempt>` ⇒ 共享 `events.jsonl` 出现同名 `run_started` |

已具备的复用件：`compiler/kernel/runner.py::RunOptions.canary_tokens` + `_assert_canary_faces` + `canary.py::scan_faces` / `encode_canary_id`；`kernel/prompt/renderer.py::render_prompt`；`compiler/domains/design/role_{read,write}_allowlist.json`。

## 2. 实施形态（**已落地**；与实现的差异见 §4）

### 2.1 域侧派生纯函数（`prompt_projection.py::derive_canary_tokens`）

- **签名**：`derive_canary_tokens(role, graph, read_allowlist, write_allowlist, *, schema_enums, corpus, min_len=_CANARY_MIN_LEN) -> tuple[str, ...]`（排序元组；纯函数：无 IO / 时钟 / 随机）。
- **同源**：新增内部 helper `_project_scope_with_entries(role, graph, allowlist, *, selected_choices=None)` 返回 `(scope, entries)`；`project_role_scope` 只返回 `scope`（**形状不变**）。`entries` = 与 `hidden_markers` 同一遍历产出的候选来源 `(node_type, path, value)`（范围外节点 `id` + 载荷叶子；被剥离字段 `recommendation` / `options` 的叶子）。派生结果与 `scope["hidden_markers"]` **取交集**（⇒ 恒为子集）。
- **写集排除（按节点 / 字段来源，不按值全局排除）**：
  - `write_allowlist["roles"][role].node_types` 覆盖的节点类型 ⇒ 该节点全部隐藏候选（含 id）排除；
  - `write_allowlist["roles"][role].fields` 覆盖的字段来源 ⇒ 该字段及其后代叶子值排除（路径前缀匹配：字段规格 `Type.seg[].seg` 解析为 `(type, (seg, ANY_INDEX, seg))`，`[]` 匹配任一 `int` 列表下标）；
  - `conditional_grants`：**`writer == role` 的条目并入该角色写集**（按其 `fields` 规格）；`writer == "kernel"` 不计入任何角色写集；
  - `kernel_only_fields`：**不排除**（内核可写 ≠ 角色可写；角色复述内核专有字段内容仍属越权）。
  - 同一文本值若同时来自「可写来源」与「不可写隐藏来源」⇒ 仍入选（不按值全局排除）。
- **资格规则（五条全满足才入选）**：
  1. 排除公开 id 模式：`_CANARY_ID_PATTERN = ^(ADR|DSN|EXT|SH|V|N|R|A|C|D|T|O|E|S|M|F)-[0-9]{3}$`（**与 `schema/common.schema.json#/$defs/id.pattern` 同值**，测试锁定一致；`N-1000` / `OPTION-9` 不匹配该正则 ⇒ 由长度等其余规则排除，不由 id 规则）；
  2. 排除 `schema_enums`（接线层从 `workflow-transformer/design/schema/*.schema.json` 递归收集 `enum` 字符串，作为入参传入 ⇒ 投影模块不做 IO）；
  3. 内容长度 `>= min_len`；模块常量 `_CANARY_MIN_LEN = 12`（**起步值、只许上调、不得下调**：`min_len < _CANARY_MIN_LEN` ⇒ `ValueError`；锁定测试断言其 `>= 12`）；
  4. 与 `corpus` 无子串碰撞：`value in corpus` ⇒ 剔除（**判定方向固定**、大小写敏感，与 `detect_forbidden` 一致）；
  5. corpus 参数由接线层用**同一 kernel 渲染函数**取得（见 §2.2）。
- **不改 `hidden_markers` 语义**：`project_role_scope` 返回形状与值、`filter_failure_items` 行为不变。

### 2.2 接线层（`prompt_retry.py`）

- **渲染同源**：`compiler/kernel/runner.py` 新增 `render_call(options) -> (RenderResult, prompt_source)`（纯渲染、不落盘）；`_prepare_prompt` 改为复用它 + 写 raw 快照。接线层用 `render_call` 得到与 `_prepare_prompt` 逐字节相同的 prompt（不另写渲染、不碰 `renderer.py` / renderer_hash）。
- **碰撞语料（`_canary_corpus`）** = 渲染后的 prompt（含 K1 + 替换 `call_meta` 后的 D1/D2 + K2 块 + 实际 K3 块〔含键名与定界符〕）+ 合法配置值（顺序固定：`endpoint` / `provider` / `model` / `scenario_id` / `stage` / `role` / `instance` / `variant` / `clock` / `run_id`）。**禁用** `final_output` / `tool_trace`（调用后观测面）。
- **每 attempt 重算**：`run_one(attempt, k3, scope, graph)` 内调用 `derive_canary_tokens(...)` 并写入 `RunOptions.canary_tokens`（K3 逐轮变化 ⇒ 不缓存首轮）。`graph` 由 `build_domain_attempt_fn` 本轮读入并传入（**不在编排层重读 `graph_path`**，与 `scope` 同一次读入）。
- **`failed=True` 编排级致命**：`build_domain_attempt_fn` 在 `run_one` 返回后先检查 `outcome.get("failed")` ⇒ `raise PromptRunFatal(reason)`；**不**调用 `validate_graph` / `produce_failure_items`、**不**回喂 K3、**不**续轮（异常直接穿透 `run_prompt_attempts`）；`main()` 捕获 ⇒ 写 `reason` 到 stderr ⇒ **固定 `return 1`**。判定只看 `failed` 键（**不**按 `reason` 文案、**不**扫台账 `leaked` 行 ⇒ `problems` 型 L4 四行 `leaked=false` 仍致命）。
- **`run_dir` 隔离（D6 钉死）**：不新增 CLI 参数；`--run-dir` 仍是 ledger 与 `raw/` 的根。隔离粒度 = **run 级 `run_id` 命名空间**：每次 CLI 调用扫描该 `events.jsonl` 中既有 `design-<N>[-<attempt>]` 型 `run_id`，取 `max(N)+1` 为本次调用序号，本轮 `run_id = design-<N>-<attempt>` ⇒ 同一 `run_dir` 重跑不产生同名 `run_started`。（`raw/<role>-<attempt>.prompt.txt` 沿用既有同名快照落点。）
- **空集合**：`derive_canary_tokens` 返回空元组 ⇒ 不落 `isolation_canary` 行（kernel 既有行为，不伪造 `leaked=false`），并写固定 stderr 标记 `CANARY_EMPTY_NOTICE`（`"canary-empty: derived canary token set is empty; isolation_canary not asserted"`）；run 非致命继续；不新增台账字段。
- **模块级零 kernel import**：`render_call` / `RunOptions` / `run` / `derive_canary_tokens` 均在函数内 inline import（`prompt_retry.py` 仍可 importlib 加载）。
- **docstring**：修正 `run_one(attempt, k3)` → `run_one(attempt, k3, scope, graph)`。

### 2.3 夹具层义务（保留）与写入禁区

- 保留 patch 协议 §5 字面的「植入唯一哨兵」义务（高熵 `CANARY_*` 哨兵置非 allowlist 来源，用于行为级 / 检测器判别力测试）。
- **写入禁区** = 权威 / 受控图文件（`workflow-transformer/design/sample/graph.json`、`case/graph.json` 等）与**生产** run 目录 / 台账；**允许**测试隔离的临时目录内写一次性夹具图与临时 `run_dir`。

### 2.4 证据新鲜度（`evidence.json` 与 `EVIDENCE_SOURCES`）

- `EVIDENCE_SOURCES` **并入**新增真源：`compiler/domains/design/role_write_allowlist.json` 与 `workflow-transformer/design/schema/*.schema.json`（12 个文件显式列出）—— 二者决定派生 canary 串集合（P-7b 行为面）。
- `source_sha256` 按既有生成器重算：
  `RDDF_WRITE_EVIDENCE=1 python3 -m unittest compiler.tests.test_prompt_retry_e2e -v`
  （**仅**哈希新鲜度，不构成行为证据）。

### 2.5 不改

- 不改 ADR 文本；不改 `hidden_markers` / `filter_failure_items`；不改 P-7a / P-8 / 四观察面断言逻辑与 L4 分流；不改 `RunOptions.canary_tokens` 载体；不新增 CLI 参数 / schema 字段 / 事件名；不做 A 后端接线。

## 3. AC → 载体（**已实现**，2026-12-27）

| AC | 载体（实际） |
|---|---|
| AC-R9-1 | `prompt_projection.py::derive_canary_tokens` + `_project_scope_with_entries` / `_write_specs_for_role` / `_source_writable`；测试 `workflow-transformer/design/tests/test_canary_tokens.py`（六角色 × 样本图 `derived ⊆ hidden_markers`、确定性、写集按来源排除、同名文本对） |
| AC-R9-2 | `prompt_projection.py::_CANARY_ID_PATTERN` / `_CANARY_MIN_LEN` / `derive_canary_tokens` 过滤；测试 `test_canary_tokens.py`（id 正则与 schema `$defs.id.pattern` 一致、枚举排除、11/12 边界、`N-1000`/`OPTION-9`、门槛锁定 `>=12` 且下调抛 `ValueError`） |
| AC-R9-3 | `prompt_retry.py::_canary_corpus` + `render_call` 同源渲染 + inline import 零模块级 kernel 依赖；测试 `compiler/tests/test_prompt_retry_canary.py`（语料构成、`final_output` / `tool_trace` 不得入选语料的反例、K3 块入语料、`render_call` 同函数 AST 断言） |
| AC-R9-4 | 未改 `project_role_scope` 返回值形状 / `filter_failure_items`；既有 `test_prompt_projection.py` / `test_failure_marker_safety.py` 全绿（验收报告取证） |
| AC-R9-5 | 夹具义务保留 + 写入禁区（§2.3）；测试用 `tempfile.TemporaryDirectory` 一次性夹具图 / 临时 `run_dir`（`test_prompt_retry_canary.py`）；权威图零变更（验收报告取证） |
| AC-R9-6 | `prompt_retry.py::PromptRunFatal` + `build_domain_attempt_fn` 的 `failed` 消费 + `main()` 非零退出 + `_next_invocation_index`（`run_id` 命名空间）；测试 `test_prompt_retry_canary.py`（`validate_graph` / `produce_failure_items` 0 次、`attempts==1`、stderr 含原因、同 `run_dir` 不重复 `run_started`、非 canary reason 且无 leaked 行仍致命） |
| AC-R9-7 | `prompt_retry.py::CANARY_EMPTY_NOTICE`（stderr 固定标记）；kernel `_assert_canary_faces` 既有「空集合不落行」；测试 `test_prompt_retry_canary.py`（空集合：无 `isolation_canary` 行 + stderr 含标记 + rc=0） |
| AC-R9-8 | 零新增面：`test_prompt_retry_canary.py`（`prompt_retry.py --help` 选项集冻结、`isolation_canary` payload 字段集不变、schema 文件零 diff〔验收报告〕） |
| AC-R9-9 | `compiler/tests/test_prompt_retry_canary.py`（真实 S1 非空合法 patch 正例零误报 + 四行 `leaked=false` + 派生集合非空；泄漏 mutation 负例 `leaked=true` / L4 / CLI rc=1）；判别力：`canary_tokens` 置空 ⇒ 泄漏用例回到假绿 |
| AC-R9-10 | `compiler/tests/test_prompt_retry_e2e.py::EVIDENCE_SOURCES` + `compiler/tests/fixtures/prompt_retry/evidence.json`（重算 `source_sha256`） |

## 4. 实施偏差与后果（**必须随实施一并留痕**）

| # | 偏差 / 后果 | 事实 | 出处 |
|---|---|---|---|
| 1 | `run_one` 注入契约扩为 4 参 | 接线层需与本轮 `scope` 同一次读入的 `graph`（ADR-013 §2 禁「编排层重读 `graph_path`」）⇒ `run_one(attempt, k3, scope, graph)`；既有测试替身同步补参 | `prompt_retry.py::build_domain_attempt_fn`；`workflow-transformer/design/tests/test_prompt_retry.py` |
| 2 | `render_call` 落在 kernel `runner.py` | 复用同一渲染函数须落在 kernel 侧（`renderer.py` 改则 `renderer_hash` 失配）；`runner.py` 不在 evidence 哈希集，不改 kernel/prompt | `compiler/kernel/runner.py::render_call` |
| 3 | 写集 field 规格解析修正 `[]` 下标匹配 | architect 探针（`/tmp/opencode/canary_qualification_probe.py`）对 `options[]` 未生效 ⇒ `driver` 多计 8 串；本实现按列表下标通配解析（按来源排除后才符合 AC-R9-1） | `prompt_projection.py::_parse_field_spec` / `_path_matches` |
| 4 | 门槛 12 的实测零误报证据口径 | 资格规则 + 碰撞剔除后，样本图六角色派生集合均非空；正例端到端（真实 S1 合法 patch）零误报由 `test_prompt_retry_canary.py` 取证；若后续真实产出实测误报 ⇒ **只许上调** `_CANARY_MIN_LEN` | `test_canary_tokens.py` / `test_prompt_retry_canary.py` |
| 5 | ADR 回填属 architect | `ADR-design-013` 的「关联 change / AC 映射」与 `ADR-design-002` 的「接线待后续 change」指向本 change，由 architect 收口 | `proposal.md` §Out of Scope |
