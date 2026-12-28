# Unified Layer Stack PoC · 第二层真实模型对照 · 机制契约

> 配套决策：`docs/adr/ADR-knowledge-006-unified-layer-live-e2e-harness.md`（Draft，第 2 轮修订）。
> 性质：**机制文档**（不是决策文档）。决策项只在 ADR 正文；本文只承载**接口、字段、枚举、映射表与判据自测样例**，是第二层这些内容的**唯一真源**。ADR 与代码只引用本文。
> 适用范围：change-B「真实 LLM 第二层对照」。change-A「可运行编排驱动」是**前置依赖**，其架构决策另立 ADR；本文只固定 change-B **消费** change-A 的产物契约（§2.2）。

## 1. 验收分层与离线 stub 纪律

| 层 | 内容 | 触发 | 缺凭据时的结论 |
|---|---|---|---|
| **L-离线契约 AC** | 目录/边界、守卫、schema 形状、计数恒等式、脱敏、AST 规则、CLI 契约 | 提交门禁（`.rddf/commit-gate.json:5` 的 `pytest poc/unified-layer-stack/tests -q`）自动收集 | 仍 **PASS**（测的是契约，不是能力） |
| **L-实跑能力验收 AC** | 真有一次完整运行、三臂分母齐、指标可复算、发布数与成本可核 | **opt-in**，需 `ULS_E2E_LLM_*` 凭据；**不**入提交门禁 | **必须记 `not_verified`**（禁止写成 PASS） |

**离线 stub 纪律（强制）**：离线 AC 必须用本地 `127.0.0.1` HTTP stub server + **不 mock** 的真实 `e2e/provider.py` + 真实三臂编排入口**完整跑一轮**，覆盖：正常可判响应 / `unparseable` / 超时无响应字节 / 401 / 429 / 含 `tool_calls` 的响应 / hypothesis 提议响应（→ `proposal_events` → UL1 映射）。所有用例**强制**把 `ULS_E2E_LLM_ENDPOINT` 覆写为该 loopback 地址，并覆写/清空其余 `ULS_E2E_LLM_*`（保证在已 export 真实凭据的机器上仍零外连）。stub 端**捕获的各臂实际请求体**中 K2 条目集合必须**严格等于**该臂授权集合（`baseline` 0 KB/world；`kb_constrained` 仅授权 KB 且无 world；`world_assisted` 仅授权 world 且无 KB）；「非授权读取尝试次数 / 跨臂缓存命中」由该**网关台账**实算，不采信自报字段。

> 硬约束：任何验收结论**不得仅凭进程 rc=0** 判定通过；实跑层结论取自报告的 `status` 与 `protocol_completed`。
>
> **前置依赖的验收前提**：L-离线组中消费 change-A 产物的条目（AC-L3 的「真实三臂编排入口完整跑一轮」、AC-L7 的 DTO 字段消费，以及 T14/T15/T16 等依赖其产物的自测）**以 change-A 已交付为前提**；change-A 未交付时这些条目不执行，也**不得记为 PASS**（结论 `not_verified`）。

## 2. 执行拓扑与输入契约

### 2.1 路线与配对 fixture（用户 2026-12-28 裁决）

**路线 A**：三臂共享**处理前种子输入**与**需求哈希**（逐字节相同）；各臂**各自产出候选图**（输出图**不**要求相等——模型生成必然不同）。⇒ 原稿「三臂候选图字节相等」作废。

**配对 fixture 最小基数（防空集平凡通过）**：每个 case 须含**共享规则对 ≥1 条**、**KB 独有规则 ≥1 条**、**world 独有或冲突规则 ≥1 条**。`RuleBinding` 须过 `unified_layer_poc/rules.py` 的 `validate_rule_binding`；世界记录须过生命周期字段 schema（`world_ref`/`world_tier`/`status`/`review_record`/`valid_until`/`as_of`/`source_ref`）。

**落点**：配对 fixture 的 schema 落 `fixtures/live/<case_id>/schema/`；`gold` 落 `fixtures/live/<case_id>/gold.json`，按 `(case_id, arm)` 索引；两者**不得**复制既有夹具字节。

### 2.2 change-A → change-B 交接契约（调用接口与返回 DTO）

**调用形式（唯一）**：change-B 以**函数调用**方式调 change-A 的单一入口（不做子进程、不做端口服务）：

```python
run_result = change_a.run_one_arm(
    seed_input=...,          # 处理前种子输入 + 需求快照（路径 + 字节）
    bundle_view=...,         # 该臂预过滤的 BundleView（K2 序列化源）
    model_port=...,          # 由 change-B 注入的「模型调用端口」对象（见下）
    work_dir=...,            # <live_run_dir>/work/...（隔离工作区，gitignored）
)
```

**模型调用端口的唯一关系（写死）**：`model_port` 由 **change-B 的 `e2e/provider.py` 实现并注入**；change-A **只调端口、不自己调模型、不自己落 raw**。⇒ `request_path` 与 `raw/` 下的请求/响应**由 `provider.py` 单点写入**；change-A 只**返回引用**（`request_path`/`request_sha256`/`response_raw_path`/`response_raw_sha256`），**不重复写盘**。

**返回 DTO（完整字段清单）**：

| 字段 | 内容 | 消费方 |
|---|---|---|
| `candidate_graph` | 该臂模型产出的候选图（过原 schema） | gold 比较、native_chain 输入 |
| `attempt_chain` | Route C 候选 attempt 链（各候选哈希 + 父链） | 单样本 `verdict` 取最后一次 attempt；attempt 计数 |
| `layer_runs` | L0–L6 每层 `effective_gate`/`status`/`objects_added`/`residual_chain_hash`/`layer_norm_report_hash`/`failure_code` | 报告摘要 |
| `constraint_results` | 每条绑定 `{binding_id, rule_version, params_hash, result∈{pass,fail,unknown,error}, source_anchor_hash}` | `hard_rule_violation_rate` 分子 |
| `applicability_results` | 每条 `{binding_id, applicability, scope_hash, reason_code}` | `hard_rule_violation_rate` **分母**（适用义务数） |
| `assess_results` | 每条 `{proposition_id, target_id, availability, grade, gaps, selected_base_certificate, result_hash}` | `grade_distribution` |
| `gate_decision` | `{handoff_publishable, reason_codes[], per_choice[]}` | `published` 谓词、`block_reason_distribution`（Gate 组） |
| `gate_reason_codes` | Gate 阻断原因码**分列**（与传输失败分开） | `block_reason_distribution` |
| `native_chain_results` | 每条原生命令 `{command, exit_code, report_sha256}` | `published` 谓词、原生链 rc 全 0 |
| `release_result` | `{release_present, handoff_path, handoff_sha256, release_manifest_path, loop_stop_reason, post_release_check_handoff_ok, handoff_schema_check_ok, post_materialization_conditions_ok}` | `published` 谓词 |
| `usage_log_receipts` | run 内 usage 审计收据列表（**实算**，非自报） | `published` 谓词；`usage_log_receipts_complete` 是**由本列表派生的布尔值**，**非独立字段**：`len(receipts) == 期望收据数`，其中 `期望收据数` = 去重的 `(occurrence, world_ref)` 键对数——对**每个已执行 `assess` 的 attempt** 的每个必需命题（`pre_gate` 结果）以及若有物化则 post-materialization 重算结果的 `world_citations` 中每个 `world_ref` 各计一条（`occurrence` = `orchestrator.next_occurrence_slot(run_id, attempt_index, stage, target_id, proposition_id, bundle_hash, certificate_policy_hash)`，`attempt_index` 为该候选 attempt 序号，`stage ∈ {pre_gate, post_materialization}`；全 attempt 审计，同 `(occurrence, world_ref)` 去重） |
| `ul2_evidence` | UL2 重算证据包：`{expected_view_refs, rendered_context_refs, actual_view_refs, render_block_hashes, request_block_hashes, referenced_context_ids, content_hash_mismatches, quote_verified}`（字段名逐一对应 `unified_layer_poc/ul.py:70-88` 所需输入；由 change-A 组装原始证据） | `citation_closure_rate`；change-B 只调唯一 `evaluate_predicate("UL2", …)` 得判定，**不在 `e2e` 重写 UL2** |
| `rendered_context_refs` | 该臂各轮 K2 输入快照的条目索引集合（**非模型自报**，来自渲染器输入快照） | UL2 台账；`rendered_context_refs ⊆ expected_view_refs` 核对 |
| `calls` | 逐次模型调用记录（见 §4.1 `calls[]` 元素结构） | 成本、调用哈希、失败分类 |

### 2.3 角色、上下文台账与 gold 防泄漏

- 正式候选模型角色**封闭枚举**：`D-SPEC`（L1 specifier）、`D-EVAL`（L3 evaluator）、`D-AUTH`（L5 author）。`D-WORLD-PROPOSE` **只**出现在层外 hypothesis side channel（演示分支，其 `scenario_id@version` 须在 `config/`/协议中显式列出）。
- **prompt 制品链（顺序不可调换）**：`load_kernel_manifest()` / `kernel_block_text()` → `load_manifest` → `validate_lockfile` → `resolve_scenario_for_call` → `load_template_blocks(prompts_root, entry)` → `render_prompt`。`load_template_blocks` **必须**在拿到 `resolve_scenario_for_call` 返回的 `entry` **之后**调用（`manifest.py:331`）；**禁用** `load_runtime_manifest`（其 runtime 根白名单只认 `compiler/domains/*/prompts/`，`manifest.py:200-215`）。
- **K2 序列化写死**：K2 块**含** `rule_bindings`（与 `BundleView` 一致，`unified_layer_poc/bridge.py:174-176`）。⇒ UL2 的 `RenderedPromptContextRefs` 台账**必须**从渲染器输入快照取条目索引，**禁止**文本正则猜语义。
- **基线臂不得引用知识**：`baseline` 的 K2 只含候选图侧条目，KB/world 命名空间引用数必须为 0（`unified_layer_poc/ul.py:82-83`）。
- **跨臂隔离口径**：**非授权命名空间 / 他臂私有上下文的读取尝试次数 = 0** 且 **跨臂缓存命中 = 0**，由 §1 的**stub 网关台账**实算。
- **臂名不得泄进 prompt**：`meta_vars` 只允许非臂标识字段；`run_id`/`instance` 必须使用**不含 `baseline`/`kb`/`world` 字样**的匿名配对标识，且**同轮三臂使用同一标识**（否则 `compiler/kernel/prompt/renderer.py:47-69` 的模板替换会把臂名写进 D1/D2，破坏「只差知识输入」的对照）。
- **gold 防泄漏（金丝雀）**：每个 `gold.json` 含一个**唯一哨兵串**（如 `gold-canary-<uuid>`），它**只**存在于 gold 元数据。断言：该哨兵串**不出现在**①任一 K2 输入快照 ②stub 捕获的任何请求体 ③`rendered_context_refs` ④报告正文。

## 3. 命令行与退出码契约

### 3.1 唯一命令形态

```bash
ULS_E2E_LLM_ENDPOINT=... ULS_E2E_LLM_API_KEY=... \
ULS_E2E_LLM_PROVIDER=... ULS_E2E_LLM_MODEL=... \
python3 poc/unified-layer-stack/run_poc.py run --scenario live-arms --live \
  --out compiler/runs/unified-layer-poc [--run-id <id>]
```

- `--scenario` 合法取值新增 **`live-arms`**（三臂 + `hypothesis_draft` 演示分支，一次调用内部按固定顺序跑完）。
- `--live` 是**唯一**开关；**`RDDF_LIVE` 废弃**（不再被读取，置位无作用）。
- **`--out` 解析后必须等于 `compiler/runs/unified-layer-poc`**（零偏离，ADR-002 §五5）：父目录不存在则创建；已存在**不**报错（可复用）。
- **拒绝条件**：仅当目标 `<out>/<run_id>` **已存在**时拒绝（rc=2，`BAD_INPUT`）；`--run-id` 可选（缺省自动生成），供测试**确定性构造**碰撞。
- 产物落 `<out>/<run_id>/`；报告固定 `<out>/<run_id>/live-e2e-report.json`；**所有**相对路径基准为 `<out>/<run_id>/`（**例外**：`run_one_arm` 返回 DTO 内 `calls[]` 的路径与 `release_result` 路径以其 `work_dir` 参数为基准——见 `docs/architecture/knowledge-e2e-orchestration-driver-contract.md` §2.8 / §5.4）。
- 报告**原子写**；**不静默覆盖**。

### 3.2 status → rc 唯一映射（第二层四态内互不相同）

| 第二层 status | rc | 语义 |
|---|---|---|
| `completed` | **0** | 协议规定的全部样本跑完（**不等于**质量合格） |
| `skipped` | **4** | **未尝试**（缺凭据 / 未启用） |
| `partial` | **5** | 已尝试但受预算/限流影响部分未跑完 |
| `failed` | **6** | 尝试后**系统性/整轮**失败（认证失败、endpoint 不可达、整轮不可用） |

- **禁止**借 `Outcome.PUBLISHED`（rc=0）表达 skip/fail ⇒ `unified_layer_poc/exit_codes.py` 的 `Outcome` 新增 `LIVE_COMPLETED`/`LIVE_SKIPPED`/`LIVE_PARTIAL`/`LIVE_FAILED`（0/4/5/6）。这是对归档 change **D5 退出码契约的窄扩展**，登记于 ADR-006 §九.1 取代差异表；**不改**归档文件。
- 第一层既有映射（`MATCHED`=0 / `MISMATCHED`=1 / `PUBLISHED`=0 / `BAD_INPUT`=2 / `INTERNAL_ERROR`=1 / `GATE_BLOCKED`=3）**不变**。

### 3.3 取代归档 AC-15 的逐项差异表

| 归档 AC-15 条款 | 新契约 | 差异 |
|---|---|---|
| `RDDF_LIVE=1 ... run --scenario live-world-assisted --live --out poc/unified-layer-stack/reports/live` | `--scenario live-arms --live --out compiler/runs/unified-layer-poc` | 场景名、产物根、`RDDF_LIVE` 三处变更 |
| 缺凭据/预算不足 ⇒ 标 `skipped` 并记录原因，**不得**使其它 AC 失败 | 缺凭据 ⇒ `skipped`（rc=4）；**预算不足** ⇒ `partial`（rc=5，实验已启动但预算前置耗尽，**可为 0 次尝试**） | 预算不足的归类**反转**（原 AC-15 未区分「未尝试」与「尝试中断」） |
| 产物 `.../live/live-e2e-report.json` | `<out>/<run_id>/live-e2e-report.json` | 层级变更 |
| 必填 `replay_mode` / 各臂分母 / 失败样本路径 / `cpc` / `semantic_blind_spots` | 保留并**扩充**（§4） | 扩充 |
| 「不宣称知识对语义质量的严格因果提升」 | 保留；并新增 `not_claiming_semantic_superiority=true` | 强化为可机判字段 |
| 「性能与成本不写成硬阈值」 | 保留；成本仅用于 `cpc`，**不设阈值** | 不变 |

## 4. 报告 schema（封闭键集合）

### 4.1 字段总表（连续一张表；每项含类型与必填条件）

| 键 | 类型 | 必填条件 | 约束 |
|---|---|---|---|
| `schema_version` | string | 恒 | 固定 `"live-e2e-report/1"` |
| `status` | enum | 恒 | `completed`/`skipped`/`partial`/`failed` |
| `protocol_completed` | bool | 恒 | **仅** `status=="completed"` 时为 true；**不是质量标志** |
| `live_backend_wired` | bool | 恒 | **恒 true**（表示「代码已接线」，与「本次是否真的调用」无关） |
| `live_call_attempted` | bool | 恒 | 是否发起过真实模型调用 |
| `skip_reason` | string \| null | `status=="skipped"` 时**必填非 null**；否则为 null | 精确枚举缺失变量名（如 `missing_credentials:ULS_E2E_LLM_ENDPOINT,...`）或 `live_not_requested` |
| `replay_mode` | string | 恒 | `"non_deterministic_model"` |
| `layer` | string | 恒 | `"live_llm"` |
| `case_id` | string | 恒 | 本次协议标识 |
| `arms` | object | 恒 | 键：`baseline`/`kb_constrained`/`world_assisted`/`hypothesis_draft` |
| `calls` | array | 恒 | 逐次模型调用台账；元素结构见 §4.2 |
| `failed_samples` | array | 恒 | 失败样本摘要（**每项引用 `calls[]` 的 `call_id`**；不重复存哈希） |
| `limits` | object | 恒 | `{max_calls, max_wall_s, per_call_timeout_s, max_cost_minor}` |
| `input_hashes` | object | 恒 | 角色 → `{path, sha256}` 白名单映射 |
| `requested_model` / `observed_model` | string | 恒 | `observed_model` 不可得时 `"unverified"` + 原因 |
| `model_drift_detected` | bool | 恒 | 见 §4.4 的状态分支 |
| `cost` | object | 恒 | `{currency, unit_minor, complete, total_minor, includes_demo}`；`total_minor` 为**总账**（口径见 §5.3） |
| `semantic_blind_spots` | array | 恒 | **精确等于**唯一常量表（§5.5） |
| `not_claiming_semantic_superiority` | bool | 恒 | 恒 true |
| `s7_release` | string | 恒 | 恒 `"not_evaluated"`（**字符串**，非对象） |
| `known_residuals` | array | 恒 | 接线后不得残留未接线字样 |

**分臂对象 `arms.<arm>` 的字段**：

| 键 | 类型 | 必填条件 | 约束 |
|---|---|---|---|
| `planned_samples` | int | 恒 | 协议预注册值 |
| `attempted_samples` | int | 恒 | 已发起尝试的样本数 |
| `not_run_samples` | int | 恒 | 未跑（预算前置耗尽/限流） |
| `judged_samples` | int | 恒 | 可判定的样本数 |
| `correct_gold` | int | 恒 | 与 gold 全匹配 |
| `incorrect_count` | int | 恒 | 可判定但不匹配 |
| `correct_published` | int | 恒 | 见 §5.2 定义 |
| `published` | int | 恒 | 见 §5.2 谓词 |
| `failed` | int | 恒 | 失败样本数 |
| `llm_calls_made` | int | 恒 | 本臂发起的模型调用数 |
| `attempt_status` | enum | 恒 | `completed`/`partial`/`not_run`/`failed`/`not_attempted` |
| `cost` | object | 恒 | `{total_minor, complete}`；**本臂**成本（分子来源，见 §5.3） |
| `metrics` | object | 恒 | 本臂各指标（含分子/分母，见 §5.4） |
| `proposal_events` | array | **仅** `hypothesis_draft` 臂必填；其余三臂**不得出现**该键 | 由真实提议响应（`D-WORLD-PROPOSE`）解析出的提议事件列表（供 UL1 映射） |
| `proposal_verdict` | object | **仅** `hypothesis_draft` 臂必填；其余三臂**不得出现**该键 | `orchestrator.pollution_verdict(...)` 返回值原样：`{T, T_sets, branch_kind, contains_unreviewed_proposal}`（`T` 非空数组 ⇔ `T≠∅`；`branch_kind == "hypothesis_draft"`） |
| `handoff_publishable` | bool | **仅** `hypothesis_draft` 臂必填；其余三臂**不得出现**该键 | 演示分支的 Gate 判定值（恒 `false`） |

> **条件键（封闭 schema 口径）**：`proposal_events` / `proposal_verdict` / `handoff_publishable` 三键**只允许**出现在 `arms.hypothesis_draft`；其余三臂或其它对象出现即「未声明键」⇒ schema 校验失败（与 AC-L6 一致）。

**`calls[]` 元素（封闭键）**：`call_id`（string，唯一）、`arm`（enum）、`case_id`（string）、`attempt`（int）、`role`（enum `D-SPEC`/`D-EVAL`/`D-AUTH`/`D-WORLD-PROPOSE`）、`prompt_hash`、`context_hash`、`request_path`、`request_sha256`、`response_raw_path`（string\|null）、`response_raw_sha256`（string\|null）、`error_record_path`（string\|null）、`http_status`（int\|null）、`observed_model`（string\|null）、`usage`（object\|null）、`cost_minor`（int）、`cost_complete`（bool）、`latency_ms`（int）、`failure_class`（enum\|null，11 类之一）。

> `cost.per_call` **不另造第二份**：由 `calls[]` 派生（`cost_minor` 之和）。

### 4.2 计数恒等式（**全整数**）

- `attempted_samples + not_run_samples == planned_samples`
- `llm_calls_made >= attempted_samples`（**重试**与**多角色调用**只增 `llm_calls_made`，**不**增 `attempted_samples`；协议固定调用数时可另写精确公式）
- `judged_samples == correct_gold + incorrect_count`
- `judged_samples <= attempted_samples`
- `correct_gold <= judged_samples`；`correct_published <= correct_gold`；`published <= attempted_samples`
- `failed <= attempted_samples`；`len(failed_samples) <= attempted_samples`
- `arms.<arm>.llm_calls_made == len([c for c in calls if c.arm == 本臂])`（`calls` 为顶层数组）
- `status=="skipped"` ⇒ `attempted_samples=0`、**`not_run_samples == planned_samples`**（未尝试的预注册样本全部计入 `not_run_samples`），**其余结果计数**（`judged_samples`/`correct_gold`/`incorrect_count`/`correct_published`/`published`/`failed`/`llm_calls_made`）全为 0 且 `attempt_status=="not_attempted"`；`planned_samples` **保留协议预注册值**（不置 0）

### 4.3 `verdict` × 失败类 → `judged`/`failed` 映射（互斥穷尽）

| 样本结果 | `verdict` | 计入 `judged` | 计入 `failed` | 进 `failed_samples` |
|---|---|---|---|---|
| 与 gold 全匹配（option + 期望引用集合） | `correct` | 是 | 否 | 否 |
| 可判定但不匹配 | `incorrect` | 是 | 否 | 否 |
| 响应非空但不可解析 | `unparseable` | **否** | 是 | 是 |
| 响应可解析但形状非法（`invalid_response_shape`：patch/图 schema 违规、越权字段等） | `unparseable` | **否** | 是 | 是 |
| 传输/协议层失败（timeout / 429 / 5xx / auth / endpoint / 空响应 / 超长 / 拒绝 / 工具调用） | `error` | **否** | 是 | 是 |
| 预算前置耗尽或限流致未发起 | （无 verdict） | 否 | 否 | 否（计入 `not_run_samples`） |

⇒ 空 `failed_samples` **不等于**全对；正确性由 `correct_gold` 表达。**`judged_samples == 0`** 是合法状态（全部 `unparseable`）：此时 `gold_accuracy` 因分母为 0 为 `"undefined"`，**其余指标各自按其分母是否为 0 依 §5.1 计算**（如 `publish_rate` 的分母是 `attempted_samples`，分子 0 时为 `0.0`）；且**实跑能力验收 AC 不通过**（见 ADR AC-R1）。

### 4.4 状态优先级决策表（自上而下首次命中即定）

1. 缺凭据 / 未启用 ⇒ `skipped`（**未尝试**；各臂 `attempted_samples` 与**其余结果计数**全 0、`not_run_samples == planned_samples`（`planned_samples` 保留预注册值）、`attempt_status="not_attempted"`）
2. **系统性/整轮**失败（认证失败、endpoint 不可达、整轮不可用）⇒ `failed`
   （**单样本**偶发 401/不可达**不**升级整轮状态，按 §4.3 记为该样本的 `error`）
3. 预算/限流致预注册样本未跑完 ⇒ `partial`（**含**实验已启动但预检预算即为 0、导致 0 次尝试而未跑任何样本的情形）
4. 已观测到 `observed_model` 且与 `requested_model` **不一致** ⇒ `model_drift_detected=true`，且 `status` **不得**为 `completed` ⇒ 判 `partial`
5. 全部预注册样本跑完（**无论对错**）⇒ `completed`

（`observed_model=="unverified"` **不**触发第 4 条；此时 `model_drift_detected=false` 且 `observed_model` 记 `"unverified"` + 原因。）

## 5. 指标代数

### 5.1 `undefined` 规则

- **仅分母为 0** ⇒ 该比值指标为字符串 `"undefined"`。
- 分子为 0 且分母 > 0 ⇒ 数值 **`0.0`**（不是 `undefined`）。
- 数值型比值满足 `abs(value - numerator/denominator) < 1e-12`（**只对比值指标**；整数计数**不适用**）。

### 5.2 `correct_gold` / `published` / `correct_published`

- `correct_gold(run)`：该 run 的候选图**同时**满足①被选 option == `gold.expected_option_id` ②期望引用集合（claim/world_ref）**全部**命中 ⇒ `verdict=="correct"`。
- `published(run)`（对齐 UL4 重算，写死）：
  `gate_decision.handoff_publishable == true`
  `∧ post_materialization_conditions_ok == true`
  `∧ usage_log_receipts_complete == true`（由 run 内 `usage_log_receipts` **实算**）
  `∧ 原生链全部 exit_code == 0`
  `∧ release/handoff.json 存在`
  `∧ release_manifest.loop_stop_reason == "publishable_candidate_found"`
  `∧ post_release_check_handoff_ok == true`
  `∧ handoff_schema_check_ok == true`
- `correct_published(run) := published(run) ∧ (verdict(run) == "correct")`
  ⇒ 由定义**恒**满足 `correct_published <= correct_gold`（反例：`published=true` 但引用集合不匹配 ⇒ `verdict=incorrect` ⇒ `correct_gold=0`、`correct_published=0`）。

### 5.3 `cpc`（cost per correct）

- 定义：**同币种总成本 / `correct_published`**（ADR-005:115 的「正确发布运行数」）。
- **成本来源**：`config/` 预注册币种与单价表（**整数最小货币单位**）；用量取端点响应的 `usage` 字段（见 §6.4 路径表），单价按 token 计。
- **臂级分子**：`arms.<arm>.cost.total_minor` = 该臂 `calls[]` 中 `arm == 本臂` 的 `cost_minor` 之和（**不含** `hypothesis_draft` 的演示成本）。
- **顶层总账**：`cost.total_minor` = 全部 `calls[]` 之和；`cost.includes_demo` 标明是否含演示分支成本（**默认含**，消费方按 `arms` 分项读取）。
- **失败调用的成本计入分子**（已发起即可能计费）。
- **每次调用的成本完整位**（`calls[].cost_complete`，bool）：端点返回完整计费所需 `usage`（且可按 `config/` 单价表算价）时 `cost_complete=true` 并填算出的整数 `cost_minor`；未返回 `usage` 等导致该次实际成本**不可核实**时 `cost_complete=false`，此时 `cost_minor` 记**已确认计费额**（无任何计费凭据则为 `0`）。
- **usage 缺失** ⇒ 该调用 `cost_complete=false` ⇒ 所属臂 `cost.complete=false`（= 本臂全部 `calls` 的 `cost_complete` 合取）⇒ 该臂 `cpc == "undefined"`（**不得**按 0 成本混入分子制造乐观值）。
- `cost.currency` 必须是 `config/` 预注册币种；跨币种**不换算**。

### 5.4 ADR-005:115 指标逐项（全部落 `arms.<arm>.metrics`；分子/分母均为**臂内整数汇总**）

| 指标 | 分子 | 分母 | 聚合方式（含所引用的**原始输入字段**） |
|---|---|---|---|
| `gold_accuracy` | `correct_gold` | `judged_samples` | 臂内求和 |
| `cpc` | `arms.<arm>.cost.total_minor` | `correct_published` | 臂内求和；分母 0 ⇒ `"undefined"` |
| `publish_rate` | `published` | `attempted_samples` | 臂内求和；分母 0 ⇒ `"undefined"` |
| `hard_rule_violation_rate` | `constraint_results` 中 `result ∈ {fail,unknown,error}` 的条数 | `applicability_results` 中 `applicability=="applicable"` 的条数 | **跨该臂全部样本求和后相除**（不是逐样本比率的平均） |
| `citation_closure_rate` | UL2 闭包**通过**的样本数（判定由唯一 `evaluate_predicate("UL2", …)` 依 `ul2_evidence` 得出） | `attempted_samples` | 逐样本布尔 `passed` 求和后相除（`ul.py:70-88` 只输出样本级布尔与汇总 `reason_codes`，**不**输出「成立的引用数」）；分母 0 ⇒ `"undefined"` |
| `grade_distribution` | 各 `grade` 的计数 | — | 对象：`{grade: count}`（键集为 `assess_results[].grade` 的出现集合） |
| `block_reason_distribution` | 各原因计数 | — | 对象，**两组分开**：`gate`（Gate `reason_codes`）与 `transport`（11 类传输失败） |
| `semantic_rubric` | 人工 rubric 得分 | 量表满分 | 量表 schema 见 §5.5；未提供 ⇒ `"not_evaluated"`（**不得** `0`） |
| `latency_ms` / `tokens` / `calls` | — | — | 对象：`{p50, max, total}`（`tokens` 为 `prompt+completion` 合计）；**不设阈值** |

### 5.5 `semantic_rubric` 与 `semantic_blind_spots`

- **人工**评分文件（协议声明路径与量表 schema），量表维度与聚合方式在协议中固定；**盲评**（同批不暴露臂名）。
- **禁止**由模型输出填充；**禁止**关键词/embedding/模型自评代理语义质量（ADR-005:125；谓词真源 §1 纪律第 4 条）。
- **`semantic_blind_spots` 唯一常量表**：`unified_layer_poc/matrices.py:61-66` 的四项（`natural_language_semantics_not_grounding_proven` / `model_parametric_memory_not_excluded` / `unretrieved_knowledge_not_proven_irrelevant` / `rejected_option_not_proven_inferior`）；`live_report.py:13-18` 的自然语言版清单**退役**；断言为**列表精确相等**。

## 6. 失败分类、存证、脱敏与协议字段路径

### 6.1 封闭枚举（11 类，未知值使 schema 校验失败）

`timeout` / `rate_limited` / `auth_failed` / `endpoint_unreachable` / `http_5xx` / `empty_response` / `unparseable_response` / `invalid_response_shape` / `context_length_exceeded` / `content_refused` / `unexpected_tool_call`

### 6.2 存证分离

- **请求存证必有**：每次尝试先落 `request_path`（请求体 + prompt + context），记 `request_sha256`。
- **响应存证可空**：收到响应才落 `response_raw_path`，记 `response_raw_sha256`；未收到 ⇒ `null` + 必须存在 `error_record_path`（**脱敏后的**错误信息与分类，**不含**原始错误明文）。
- 所有尝试调用均记 `prompt_hash` / `context_hash`（来自 `render_prompt`）并核哈希。
- 先例：`examples/live_common.py:153-175` 的后端失败即 `raw_path=None` 仅留 prompt。
- **最小哈希回执（两步，运行代码不得写 `.rddf/`）**：①**运行**只生成规范 JSON 回执 `<live_run_dir>/receipt.json`（每次调用的 `request_sha256`/`response_raw_sha256`/`prompt_hash`/`context_hash` + 指标摘要，**不含任何 prompt/response 正文**）；②**验收步骤**把该回执写入 change-B 的 `.rddf/reviews/<change>.md` 标记附录块，断言附录块解析后**等于** `receipt.json` 且不含正文字段。

### 6.3 脱敏顺序（先脱敏 → 后落盘 → 再算 sha256）

脱敏对象：headers、URL query（`token`/`key`/`api_key`/`api-key`/`access_token`/`sig`）、异常消息、HTTP 错误体。**sha256 计算的是脱敏后字节**。

### 6.4 协议字段路径（单协议，写死）

| 项 | 路径/取值 |
|---|---|
| 方法与 URL | `POST {ULS_E2E_LLM_ENDPOINT}`（端点为完整 chat-completions URL） |
| 鉴权头 | `Authorization: Bearer {ULS_E2E_LLM_API_KEY}`（**不得**落盘；落盘时按 §6.3 脱敏） |
| 请求体 | `{"model": <requested_model>, "messages": [...], "stream": false}`；**无 `tools` 键** |
| 响应内容 | `choices[0].message.content`（字符串） |
| 工具调用探测 | `choices[0].message.tool_calls` 非空 ⇒ `failure_class="unexpected_tool_call"`（**不执行**任何工具） |
| 响应模型 | `data.model`（缺失 ⇒ `observed_model="unverified"` + 原因） |
| 用量 | `usage.prompt_tokens` / `usage.completion_tokens` / `usage.total_tokens`（缺失 ⇒ `usage=null` ⇒ 该调用 `cost_complete=false`） |
| 终态判据 | `choices` 为空或 `content` 为空/仅空白 ⇒ `empty_response` |

### 6.5 预算硬闸（事前）

`provider.py` **发请求前**扣减预算；超限即**不发起**请求（记 `not_run_samples`）。离线断言用 stub 端点**收到请求数 ≤ `limits.max_calls`**。

## 7. 两层隔离与零门禁效力（三组断言）

| 组 | 断言 | 证明什么 |
|---|---|---|
| ① | live 前后在**独立沙箱**用指定第一层命令重算，比对 `gate_decision_hash` 与**明确排除 `{telemetry, envelope_hash}`** 的 envelope 哈希 | live 产物对第一层**非干扰**（`strip_telemetry` 只删 telemetry，见 `unified_layer_poc/orchestrator.py:51-62`） |
| ② | `gate.py`/`assess.py`/`rules.py`/`ul.py` 相对**立项 base SHA** 零 diff，且 `GatePolicy` 签名不变 | Gate 代码**未被开后门** |
| ③ | 向 Gate/矩阵 handler **注入** live 报告路径/字段 ⇒ 被拒或零影响（反例） | live 报告**不被门禁消费** |

> 禁止的判据：把 live 的真实模型输出喂给第一层 Gate 后要求 `GateDecision` 与固定响应矩阵**字节相等**（输入不同，本就应不同）。

### 7.1 持久 Store 边界（收窄后）

- **禁止**实例化指向**持久/外部权威 Store 根**的 `Store`（`unified_layer_poc/store.py:36-45` 的 root 由参数注入）。
- **允许且仅允许**在 `<live_run_dir>/work/store`（run 内隔离沙箱，gitignored）实例化隔离 `Store`，用于 `world_usage_log` / 提议审计——UL4 的 `usage_log_receipts_complete` 由该 run 内台账**实算**（`store.py:156` 的 `put_if_absent` 唯一实现），**禁止**自报 `true`。
- 探针判据：所有 `Store` 实例的 `root` 均**解析在 `<live_run_dir>/work/store` 之内**（与「允许且仅允许」等强），且**外部持久 Store 根**的字节哈希在 live 前后**不变**。

## 8. 守卫契约

### 8.1 既有 9 条 `GUARD_IDS` 不动

不扩 `test_guards.py` 的 `_runtime_files()`（把 `provider.py` 塞进去会被第 9 条 `live_not_in_default_verify` 的全文件网络 import 扫描直接判红，见 `test_guards.py:383-389`，并改变 `scan_hash` 扫描集口径 `:77-81`）；不扩到 10 条（会改动归档 AC-1 的「9 条守卫必备」基线）。

### 8.2 新增独立守卫文件 `tests/test_e2e_guards.py`（被提交门禁自动收集）

覆盖**全部非测试运行时代码**：`unified_layer_poc/**` + `run_poc.py` + `e2e/**`。

| # | 检查 | 复用/新增 | mutant |
|---|---|---|---|
| EG1 | 域模块 import / `sys.path` 注入 | 复用 `compiler/tests/test_single_impl.py` 的域 import/`sys.path` 检查，**但带精确白名单例外**（见 §8.2.1） | M1 |
| EG2 | 原生/UL 判定式**命名**复制（`kg*`/`i*`/`g1`/`g2`/`ul*`） | **来源修正**：`test_guards.py:56-57,119-136` 的正则（`test_single_impl` 无此规则）；`ul*` 命名豁免**仅**属第一层 `unified_layer_poc/ul.py`，`e2e/` 内一律禁定义 | M2 |
| EG3 | 重写规则/证书/Gate 判定 | 新增：**禁定义**与 `unified_layer_poc/{rules,assess,gate}.py` 同名的函数/符号（如 `evaluate`/`assess`/`compute_gate_decision`）；`e2e/` 内的 gold 比较器**用不同命名**（如 `compare_to_gold`） | M3 |
| EG4 | 运行时 import `tests` 包 | 新增 | M4 |
| EG5 | **网络模块闭集**：`socket`/`urllib`/`http`/`requests`/`httpx`/`aiohttp`/`ftplib`/`smtplib`/`telnetlib`/`xmlrpc`，**且**覆盖 `__import__`/`importlib.import_module` 动态导入 | 新增（补齐 `test_guards.py:46-48` 漏项与 `Import/ImportFrom` 盲区） | M5 |
| EG6 | `e2e` 内 import/调用 `subprocess`、`os.system` | 新增 | M6 |
| EG7 | **唯一 AST 规则**：仅 `run_poc.py` 的 `args.live` 分支允许常量 `importlib.import_module("e2e....")`，其余位置全禁 | 新增 | M7 |
| EG8 | `e2e/` 内无既有夹具的同名/同字节副本 | 新增 | M8 |
| EG9 | `e2e/` **不被** pytest 默认收集 | 新增：**静态**断言 `e2e/` 树内不存在 `test_*.py` / `*_test.py` / `conftest.py`；**运行时**探针验证默认 `pytest poc/unified-layer-stack/tests` 的收集 nodeid 无 `e2e/` 前缀 | M9（**在 `tempfile` 合成目录上**运行，不碰真实 `e2e/`） |
| EG10 | `prompts/` 走钉版本链且不读 `load_runtime_manifest` | 新增 | M10 |

#### 8.2.1 EG1 的精确白名单例外（两条，均**逐行**匹配）

1. `run_poc.py` 现有的一行 PoC 根自举：`sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))`（现存 `run_poc.py:18`）——**必须保留**（否则直跑 CLI 失去路径自举）；改动为「仍只允许这一行、且目标表达式必须等于该自举式」。
2. `e2e/__init__.py` 中**唯一**一行引导：把解析后的 `<repo>/compiler` 绝对路径加入 `sys.path`（`kernel.prompt` 内部用 `from kernel.prompt...`，见 `manifest.py:10`、`renderer.py:10`；默认 `sys.path` 只有 PoC 根）。AST 须**精确匹配**该目标表达式；除此之外**禁止**任何 `sys.path` 写入。⇒ `e2e/__init__.py` **落盘**并列入目录清单与 AC-L1 文件清单。

> **EG2 不套用 `check_semantic_judge`**：`compiler/tests/test_single_impl.py:170-182` 的 `check_semantic_judge` 以 `CHOICE`/`OPTION` 字面量 + 返回 bool 命中，会把合法的 **gold 比较器**误报为原域谓词复制 ⇒ `e2e/` 只跑 `check_domain_imports`（含上述白名单）与 EG2/EG3 的**命名/符号**规则。

### 8.3 `test_single_impl.py` 的纯增量扩展

`compiler/tests/test_single_impl.py:20` 的 `POC_IMPL` 是**目录** Path，其 `_scan`/`iter_py`（`:121-124,235-237`）用 `root.rglob("*.py")` ⇒ 传**文件路径**会返回空迭代（真空绿）。修法：**保留既有 `:245,263` 断言行不变**，**纯增量**新增独立测试方法：自建文件列表（`e2e/**/*.py` + `run_poc.py`）逐个喂检查器（检查器须支持**单文件路径**输入），并按 §8.2.1 处理 `sys.path` 白名单。

### 8.4 运行时探针（补静态 AST 的盲区）

无凭据环境下跑默认 `verify`：断言 `e2e` **不进** `sys.modules`、socket 连接数为 0、默认 `verify` 与提交门禁 rc=0。

### 8.5 mutant 自检表（**10 组**，与 AC-L2 数量必须一致）

| mutant | 期望错误码 | 运行位置 |
|---|---|---|
| M1 `e2e/arms.py` 注入 `sys.path` 后 `import validate` | `native_domain_import` | tempfile 合成目录 |
| M2 `e2e/arms.py` 定义 `def check_i2(...) -> bool` | `native_predicate_copy` | tempfile |
| M3 `e2e/arms.py` 定义 `def evaluate(...)`（与 `rules.py` 同名） | `native_symbol_copy` | tempfile |
| M4 `e2e/arms.py` `import tests.test_guards` | `runtime_import_tests` | tempfile |
| M5 `e2e/arms.py` `import httpx` / `__import__("socket")` | `live_network_import` | tempfile |
| M6 `e2e/arms.py` `import subprocess` / `os.system` | `e2e_subprocess_network` | tempfile |
| M7 `e2e/arms.py` 在非 `--live` 分支 `importlib.import_module("e2e.provider")` | `e2e_import_outside_live` | tempfile |
| M8 `e2e/` 内复制 `candidate_graph.json` | `fixture_copy_in_e2e` | tempfile |
| M9 在合成 `e2e/` 树内放 `test_m.py`（**静态**命中 G9 的文件名禁用规则） | `e2e_collected_by_pytest` | tempfile |
| M10 `prompts/` 链改走 `load_runtime_manifest` | `prompt_runtime_manifest_used` | tempfile |

> ⚠️ 测试源码**不得出现字面 `"UL7"`**（`test_guards.py:448-452` 对全部 `tests/test_*.py` 正则匹配 `UL\d+` 并断言恰等于 `UL1–UL6`）⇒ 需表达「未新增 UL 编号」时用拼接（`"U" + "L7"`）或从文档集合推导。**检查器自身也须用拼接构造目标串**，避免自命中。

### 8.6 第一层产物不得含 live 专有内容（修正 S10）

- **禁键名单**（只含第一层**从未有过**的 live 专有键）：`protocol_completed`、`live_call_attempted`、`model_drift_detected`、`not_claiming_semantic_superiority`、`correct_gold`、`correct_published`、`failed_samples`、`gold_accuracy`、`cpc`、`publish_rate`、`hard_rule_violation_rate`、`citation_closure_rate`、`grade_distribution`、`block_reason_distribution`、`semantic_rubric`、`cost`、`limits`。
- **例外**：`replay_mode` **不是**禁键——第一层 `matrices.py:1052` 的 `matrix_replay()` 既有地返回 `"replay_mode": "fixed_response"` 并落 `replay-results.json`。改断言为：**若第一层产物含 `replay_mode`，其值不得为 `"non_deterministic_model"`**（第一层应为 `"fixed_response"`）；**不得**为过此断言去改 `matrices.py`（会改变 `scan_hash` 与归档证据链）。
- **检查范围**：只查各 `*-results.json` 的**顶层键**与正文中的**路径子串**引用（`reports/live`、`compiler/runs/unified-layer-poc`、`e2e/`、`live-e2e-report.json`）。

## 9. 判据反向攻击自测样例（复审前必做）

| # | 构造 | 期望结论 |
|---|---|---|
| T1 | 合法 `skipped` 报告喂**纯校验函数**（schema/计数/指标/失败映射，对应 AC-L6/L7/L8 的校验逻辑） | 离线**校验函数**通过；**实跑判定函数**输出 `not_verified`（**不得** PASS）。⚠️ **T1 不引用 AC-L13 自身**（避免循环自证）；AC-L1/L2/L3 不消费报告，不在 T1 范围 |
| T2 | `correct_gold=0, judged_samples=10` | `gold_accuracy == 0.0`（分母>0），**不是** `undefined` |
| T3 | 硬规则违规率 `0/10` | `hard_rule_violation_rate == 0.0` |
| T4 | `published=true`、授权 option 命中 gold、**引用集合不匹配** | `verdict=incorrect`、`correct_gold=0`、`correct_published=0`；**不**违反 `correct_published ≤ correct_gold` |
| T5 | 纯 `timeout`（stub 不返回任何响应字节） | `response_raw_path==null` + `error_record_path` 存在即可过证据链 AC；**不需伪造**；篡改任一已落盘请求/响应字节 ⇒ sha256 复算抓红 |
| T6 | stub 端点计数 | 超预算的请求**未抵达** stub（连接前被拦），收到请求数 ≤ `limits.max_calls` |
| T7 | 10 组 mutant（§8.5） | 逐个报指定错误码；**既有 9 条守卫仍全绿**（`e2e/` 不在 `_runtime_files`）；全部在 tempfile 合成目录运行，**不污染工作树** |
| T8 | 已 `export ULS_E2E_LLM_*` 的 shell 下跑 `pytest poc/unified-layer-stack/tests -q` | 全离线通过、只连 loopback（endpoint 被强制覆写）、测试源码**不含字面 `"UL7"`** |
| T9 | 单样本 1 次重试（2 次 HTTP）或 `D-EVAL`+`D-AUTH` 两角色调用 | `attempted_samples=1`、`llm_calls_made=2`，且 §4.2 全部恒等式成立 |
| T10 | 三臂各 2 次调用 + demo 1 次 | 每臂 `cpc` 分子**只含本臂 2 次**调用的 `cost_minor`，不含他臂、不含 demo |
| T11 | 全部响应为带合法 `usage` 的非 JSON 文本 | `status="completed"`、各臂 `judged_samples=0` ⇒ **实跑 AC-R1 判不通过**（非 PASS）；`gold_accuracy=="undefined"`（分母 0），而 `publish_rate==0.0`（分母 `attempted_samples>0`、分子 0）—— 同时验证「拒绝假绿」与「分子 0 得 `0.0`」两条规则 |
| T12 | 对**未修改**的 `matrix_replay()` 输出跑 §8.6 断言 | PASS（含 `replay_mode=="fixed_response"`） |
| T13 | 按 §8.2.1 白名单写法的 `run_poc.py` 自举行跑 EG1 | PASS（不误伤）；而白名单外的 `sys.path` 写入 ⇒ 判红 |
| T14 | 按 §4.1/§2.2 字段表逐项核对 §5.2 `published` 与 §5.4 全部 9 项指标在「分子/分母/聚合方式」三列中引用的字段 | 每一项的**原始输入字段**都在 §2.2 DTO 或 §4 schema 中**已声明**；允许由已声明原始字段按 §5.2/§5.4 明示公式**派生**的布尔/汇总值（如 `usage_log_receipts_complete`、UL2 的 `passed`），前提是该公式引用的输入字段全部已声明；**无悬空引用** |
| T15 | 三臂各 2 次调用的 stub 捕获请求体 | K2 条目集合**严格等于**该臂授权集合；跨臂读取尝试=0、缓存命中=0（网关台账实算） |
| T16 | hypothesis 提议响应 | `arms.hypothesis_draft.proposal_events` → UL1 映射可算 ⇒ `proposal_verdict.T ≠ ∅`、`proposal_verdict.branch_kind == "hypothesis_draft"`、`handoff_publishable == false`、无 `release/` |

## 10. 迁移清单（实施期必做，防提交门禁冲突）

| 对象 | 处置 |
|---|---|
| `unified_layer_poc/live_report.py` | **退役**：其 `known_residuals`（`:22-25`）、`0.0` 占位（`:41`）、`live_backend_wired`（`:51`）全部作废；报告 schema 构造器**只留一份**，落 `e2e/report.py` |
| `unified_layer_poc/matrices.py:61-66` | 保留为 `semantic_blind_spots` 唯一常量来源 |
| `tests/test_live_report.py` | **改写**：去掉 `live_backend_wired is False`、旧 `0.0` 占位、非空 `known_residuals` 等旧断言；**清空** `ULS_E2E_LLM_*`；改为断言新 schema |
| `unified_layer_poc/exit_codes.py` | 新增 `LIVE_COMPLETED`/`LIVE_SKIPPED`/`LIVE_PARTIAL`/`LIVE_FAILED`（0/4/5/6） |
| `run_poc.py` | `--live` 分支改为委派 `e2e/`；**不再**借 `PUBLISHED` 表达 skip/fail；`--out` 父目录语义 + `--run-id`；**保留** `:18` 的 PoC 根自举（写入 §8.2.1 白名单） |
| `compiler/tests/test_single_impl.py` | **纯增量**新增独立测试方法（扫 `e2e/**` + `run_poc.py`）；既有 `:245,263` 断言行**不动** |
| `tests/test_cli_contract.py` 等既有 CLI 契约测试 | 随 `--out`/rc 扩展同步更新（不得改既有断言的**语义**） |
| 新增 `e2e/__init__.py` | 含 §8.2.1 的**唯一** `compiler/` 导入引导行 |
| 新增 `tests/test_e2e_guards.py` | §8.2 的 EG1–EG10 + §8.5 的 10 组 mutant |
