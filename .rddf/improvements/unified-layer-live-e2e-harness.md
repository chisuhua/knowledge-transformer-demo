---
name: unified-layer-live-e2e-harness
priority: P1
phase: phase-1
category: core-impl
type: feature
状态: 已立项，待实施（2026-12-29，planner）
主题: design-e2e
依赖: ADR-knowledge-006, ADR-knowledge-005, ADR-knowledge-002, ADR-design-011, ADR-knowledge-007
来源: ADR-knowledge-006（`Proposed`，用户 2026-12-28 批准，9 条裁决 ①–⑨）+ `docs/architecture/knowledge-e2e-live-contract.md`（机制契约唯一真源）+
  metis 1 轮 gap 分析（2026-12-29）
生成时间: 2026-12-29
roadmap_ref:
  project_id: design-e2e
  phase: phase-1
revision_count: 1
last_feedback_id: feedback-20261229-001
last_feedback_at: '2026-12-29T10:02:52+00:00'
feedback_status: resolved
---

# unified-layer-live-e2e-harness

**主题**: design-e2e

> **状态**：已立项（2026-12-29，planner Gate G1 批准）—— 改进提案 + `openspec/changes/unified-layer-live-e2e-harness/proposal.md`（metis 1 轮 gap 分析已折入，见「metis 结论」「复审处置」段）；`design.md` / `tasks.md` 由 builder / P0 生成。
> **性质**：change-B（ADR-knowledge-006 唯一实施落地）。第二层「真实 LLM 表现对照」——**对门禁零效力**，与第一层互不冒充。
> ⚠️ **实施顺序硬约束**：本 change 的**实施**以 change-A（`unified-layer-orchestration-driver`，`ADR-knowledge-007`）**已交付并归档**为前提（ADR-006 §一）；change-A 未交付前，消费 change-A 产物的 AC 结论只能是 `not_verified`，**不得**记 PASS。

## 架构依据

| 依据 | 取什么 |
|---|---|
| `ADR-knowledge-006`（`Proposed`，`72faba7`；用户 2026-12-28 批准 9 条裁决 ①–⑨） | change-B 唯一决策：第二层拆两个 change（change-A 编排驱动 / change-B 本决策）；`e2e/` 专用实验根；输入差分契约；prompt 制品钉版本链；正确性判定口径；失败语义；两层隔离判据；补齐 ADR-002 §五第 2 条已声明未落地的 `prompts/`/`config/`/`fixtures/` 三目录；AC-L1–AC-L13 + AC-R1–AC-R6 |
| `docs/architecture/knowledge-e2e-live-contract.md` | change-B 的接口 / 字段 / 枚举 / 映射表 / CLI / 守卫 / 自测样例**唯一真源**（§1 验收分层、§2 输入契约、§3 CLI、§4 报告 schema、§5 指标代数、§6 失败分类、§7 两层隔离、§8 守卫契约、§9 T1–T16、§10 迁移清单）；**两处不一致时以契约为准**（ADR-006 §五/§六 明文授权） |
| `docs/architecture/knowledge-e2e-orchestration-driver-contract.md` | change-A 侧契约：change-B 消费的 `run_one_arm` 调用形式（§2）、`work_dir`/`store_root` 越界规则（§2.8）、`model_port` 协议（§3.1 调用签名 / §3.2 `call_meta` 11 键 / §3.3 返回 20 键 / 渲染归属）、失败分类归属（§5.1：provider 9 类 vs change-A 2 类） |
| `ADR-knowledge-005`（`Draft`） | 第二层具体化的母决策：§五第二段（真实 LLM E2E 与表现对照）；`:113`「等价无工具通道」；`:115` 全部 **9 项指标**；`:116` 可选 P1 placebo 臂（本轮不做）；`:125` 禁模型自评代理语义质量 |
| `ADR-knowledge-002`（`Draft`） | §五第 2 条目录清单（`prompts/`/`config/`/`fixtures/` 已声明未落地 ⇒ 本 change 补齐，**不构成新开治理面**）；§五第 4 条 prompt 钉版本链；§五第 5 条产物落 `compiler/runs/unified-layer-poc/<run_id>/`；**Extends 指针已在 `72faba7` 落地**（§元数据「关联 ADR（Extends）」行） |
| `ADR-knowledge-007`（`Proposed`，`b50e22e`） | change-A 侧契约与决策：change-B 消费的 `run_one_arm` 调用形式与返回 DTO 字段表；`model_port` 注入关系 |
| `ADR-design-011`（`Accepted`） | 目录边界与单实现纪律；`poc/unified-layer-stack/` 是 §1 未登记的已知残留（触发条件不变，**本 change 不触碰** §1） |

## 固定输入（D 决策）

> 封闭表，实施方不得自行另选；需改 ADR-006 判定式者属 `design_drift`，按 `rddf feedback add --kind ac-fail` 停手上报。
> D15–D17 是 metis 1 轮 gap 分析新增的定案项（metis 是**材料**非判据；定案权在本表）。

| # | 决策 | 定案 |
|---|---|---|
| **D1** | base SHA | **文档零 diff 基准 = `b50e22e`**（ADR-006 在 `72faba7`；其配套 `knowledge-e2e-live-contract.md` 的 3 处勘误在 `b50e22e` ⇒ **当前真源 = `b50e22e`**）。**实施窗口 base = change-A 归档提交**（change-B 消费 change-A 产物 ⇒ 代码零 diff 断言须以含 change-A 实现的提交为基准；change-A 未归档前 change-B **不开工**）。因 change-A 不改 `docs/**`（其 AC-A5 已冻结），文档零 diff 基准 `b50e22e` ≡ change-A 归档提交上的 `docs/**` 状态 ⇒ **两个基准不产生分歧**。base 之后 `docs/adr` 与 `docs/architecture` 零 diff；`docs/architecture/unified-layer-poc-predicates.md` 零 diff（AC-B1 断言） |
| **D2** | 改动白名单（契约 §10 迁移清单） | **新增** `poc/unified-layer-stack/e2e/`（`__init__.py`/`README.md`/`protocol.md`/`provider.py`/`arms.py`/`cases.py`/`classify.py`/`report.py`）、`poc/unified-layer-stack/prompts/`（`manifest.json` + `versions.lock.json` + 模板）、`poc/unified-layer-stack/config/`（实验协议）、`poc/unified-layer-stack/fixtures/live/<case_id>/{schema/,gold.json}`、`poc/unified-layer-stack/tests/test_e2e_{protocol_config,prompts,provider,cases,classify,arms,report,cli,stub_run,isolation,receipt,guards,acceptance_samples,boundary}.py`（14 个新测试文件）与测试 helper `poc/unified-layer-stack/tests/_e2e_fixtures.py`；**删除** `poc/unified-layer-stack/unified_layer_poc/live_report.py`（**退役 = 删除文件**，其 `known_residuals`/`0.0` 占位/`live_backend_wired` 全作废；报告 schema 构造器**只留一份**，落 `e2e/report.py`；⇒ `test_guards.py::_runtime_files()` 扫描集少该文件 ⇒ `scan_hash` 复算值变化，但 `scan_hash` **非** golden 常量（守卫自检按「现场复算 == 落盘值」判定，见 `test_guards.py:441`）⇒ 不破归档 AC-1 的「9 条守卫必备」）；**改写** `poc/unified-layer-stack/tests/test_live_report.py`（旧断言作废、改为断言新 schema、清空 `ULS_E2E_LLM_*`）、`poc/unified-layer-stack/tests/test_cli_contract.py`（随 `--out`/rc 扩展同步，**不得改既有断言语义**）；**纯增** `poc/unified-layer-stack/unified_layer_poc/exit_codes.py`（`LIVE_*` 四值）；**保留** `poc/unified-layer-stack/unified_layer_poc/matrices.py:61-66` 的 `SEMANTIC_BLIND_SPOTS`（**唯一常量来源**，只引用不改）；**纯增量** `compiler/tests/test_single_impl.py`（新增独立测试方法，既有 `:245,263` 断言行**不动**）、`poc/unified-layer-stack/run_poc.py`（`--live` 分支委派 `e2e/`、新增 `--run-id`、`:18` PoC 根自举**保留**）。**不新开顶层目录** |
| **D3** | 与 change-A 的交接契约（调用形式 + 端口职责 + 目录布局） | ①change-B 以**函数调用**方式调 change-A 的唯一入口 `run_one_arm(*, seed_input, bundle_view, model_port, work_dir)`（**不做子进程、不做端口服务**）。②`model_port` 由 **change-B 的 `e2e/provider.py` 实现并注入**；change-A **只调端口、不自己调模型、不自己落 raw**；`request_path` 与 `raw/` 由 `provider.py` **单点写入**，change-A 只**返回引用**。③**端口签名与返回**（driver 契约 §3.1/§3.2/§3.3）：`model_port.call(*, role, layer, bundle_view, call_meta)`，`call_meta` 封闭 **11 键**、返回封闭 **20 键**（`content`/`http_status`/`observed_model`/`usage`/`failure_class`/`request_path`/`request_sha256`/`response_raw_path`/`response_raw_sha256`/`error_record_path`/`prompt_hash`/`context_hash`/`rendered_context_refs`/`actual_view_refs`/`render_block_hashes`/`request_block_hashes`/`content_hash_mismatches`/`latency_ms`/`cost_minor`/`cost_complete`）；**键集不符 ⇒ 端口违约 ⇒ 向上抛（rc=1）**，不得吞成模型失败样本。④**渲染归属**：D5 的 prompt 渲染链与 `prompt_hash`/`context_hash`/`rendered_context_refs`/块哈希**全部由 provider 产出**（渲染器**落在 `e2e/provider.py` 内**，不另开文件）；driver 只传 `role`/`layer`/`bundle_view`/`call_meta`。⑤**目录布局（钉死；2026-12-29 architect 裁决方案 a，见 `.rddf/reviews/unified-layer-live-e2e-harness-design-drift-ruling.md`）**：`work_dir = <live_run_dir>/work/<case_id>-<arm>-r<repeat_idx>`（**单层目录名，不含 `/`**）、`store_root = <live_run_dir>/work/store/<sample_key>`（`sample_key = <case_id>/<arm>/r<repeat_idx>`，含 `/`，仅 `store_root` 路径用）—— 二者满足 driver 契约 §2.8 的越界规则（单层下由第二分支 `work_dir.resolve().parent/"store"` 命中）与 live-contract §7.1（Store root 解析在 `<live_run_dir>/work/store` 内）；值域：`case_id` 非空、非 `.`/`..`、不含 `..` 子串及 `/`、`\`、`\x00`；`arm ∈ {baseline, kb_constrained, world_assisted, hypothesis_draft}`；`repeat_idx` 为非负 `int`（非 `bool`）⇒ 单层名单射且恒 ≠ `store`；**每次 `run_one_arm` 调用前须断言该布局成立**（A–E 断言式见裁决记录 §断言式：单层父目录、不在 `store` 下、`store_root` 在 `work/store` 内、driver §2.8 析取谓词、无 symlink 重定向；任一不满足一律 `raise StructuredInputError("work_dir_escape", ...)`，禁用裸 `assert`；值域违规 `seed_input_invalid`；`live_run_dir` 先 `.resolve()`；`seed_input["protocol"]["store_root"]` 与同一 `store_root` 对象同源；同一 `work_dir` 同时传给 `run_one_arm` 与 `LLMClient`）。⑧**正式样本枚举与 `planned_samples`（定案）**：正式臂每样本以**不同 `case_id`** 区分（枚举 `cases.available_cases()`），`repeat_idx` 在正式编排调用点**恒传 `0`**；同一 `case_id` 的 `repeat_idx > 0` **不在本决策保证范围**（change-A `run_id`/`call_id` 公式不含 repeat，`calls[]` 封闭键亦无 `work_dir`/`repeat_idx`；确需支持须另报 design_drift）⇒「D10⑧ 路径基准不变（相对 `work_dir`）/ report schema 零改动」仅对该样本模型成立；**`planned_samples = 1`**（= `len(available_cases())`，当前唯一 case `pairing-001`；三臂逐项相等；AC-R2 硬编码期望常量 = `1`）。⑨**`hypothesis_draft` 分支（布局无条件）**：不走 `run_one_arm`（driver `_validate_protocol` 的 `protocol.arm` 仅允许三正式臂）；其 `work_dir` **无条件**复用同一构造式（`case_id = case.case_id`、`arm="hypothesis_draft"`、`repeat_idx=0`，每 case 一次）并过同一套值域 + A–E 断言后再传入 `LLMClient(work_dir=同一对象)`；若实例化 `Store`，root 取同一 `store_root` 且须在 `<live_run_dir>/work/store` 内；`call_meta["call_id"]` 须显式传入非空互不相同的值（禁 `provider` 的 `call-unknown` 回退），若写入 `calls[]` 不得与正式臂 `call_id` 相撞；其产物不得出现 `release/`。⑥`bundle_view` 由 change-B 按臂预过滤后传入（driver **不再过滤、不改写**）。⑦`seed_input`/`bundle_view`/`protocol`（含 `arm`/`store_root`/`meta_vars`/`id_slots`/冻结 `evaluation_time`）由 `e2e/cases.py` 构造（三臂逐臂一份） |
| **D4** | 输入差分与配对 fixture（路线 A，用户裁决） | ①三臂共享**处理前种子输入**与**需求哈希**（**逐字节相同**）；各臂**各自产出候选图**（输出图**不**要求相等）。②配对关系由 fixture **显式字段**声明，键名固定为 **`rule_id` ↔ `kb_claim_id` ↔ `world_ref`**（三键）；**禁止**文本相似/词面匹配。③每 case 须含**共享规则对 ≥1 条**、**KB 独有规则 ≥1 条**、**world 独有或冲突规则 ≥1 条**（防空集平凡通过）；`fixtures/live/` **至少 1 个 `case_id`**（空目录 ⇒ 该 AC 判不通过）。④`RuleBinding` 须过 `rules.py::validate_rule_binding`、世界记录须过生命周期字段 schema（`world_ref`/`world_tier`/`status`/`review_record`/`valid_until`/`as_of`/`source_ref`）。⑤`fixed_responses.json` **不得**进入第二层任何臂（`input_hashes` 各条目 `path` 解析后均不得等于 `tests/fixtures/matrices/fixed_responses.json`）。⑥gold 落 `fixtures/live/<case_id>/gold.json`（按 `(case_id, arm)` 索引）、schema 落 `fixtures/live/<case_id>/schema/`，**不得复制既有夹具字节**。⑦**匿名性（臂名不得泄进 prompt）**：三臂 `meta_vars` **逐键相等**（只允许非臂标识字段）；`run_id`/`instance` 使用**不含 `baseline`/`kb`/`world` 字样**的匿名配对标识，且**同轮三臂用同一标识**；`meta_vars` 的值**不得含臂名字样** |
| **D5** | prompt 制品钉版本链（顺序不可调换；渲染落 provider） | `load_kernel_manifest()` / `kernel_block_text()` → `load_manifest` → `validate_lockfile` → `resolve_scenario_for_call` → `load_template_blocks(prompts_root, entry)` → `render_prompt`；`load_template_blocks` **必须**在拿到 `entry` **之后**调用；**禁用** `load_runtime_manifest`（其 runtime 根白名单只认 `compiler/domains/*/prompts/`）；manifest **场景 id 集合 = 三角色正式场景 + hypothesis 场景，精确相等**（不多不少）；显式钉到 `retired` 版本必拒载；报告 `prompt_ref` 哈希与实际制品字节复算一致；**渲染器实现落在 `e2e/provider.py` 内**（见 D3④） |
| **D6** | 凭据与脱敏 | 只读 `ULS_E2E_LLM_*`；AST 检查 env 键字面量**以 `E2E_LLM_` 开头即拒**（**前缀**匹配；子串匹配会误判 `ULS_E2E_LLM_*`）；同时设置 `E2E_LLM_*` 与 `ULS_E2E_LLM_*` 时**只后者生效**；脱敏顺序**先脱敏 → 后落盘 → 再算 sha256**（sha256 计算的是**脱敏后**字节）；脱敏对象 = headers / URL query（`token`/`key`/`api_key`/`api-key`/`access_token`/`sig`）/ 异常消息 / HTTP 错误体 |
| **D7** | 判定者与指标口径（含报告子对象形状） | ①「正确」由**确定性比较器**比 `gold.json` 判定（被选 option **与**期望引用集合**全部**匹配才算 `correct`），**不用 LLM-as-judge**；比较器**用不同命名**（`compare_to_gold`），**禁定义**与 `unified_layer_poc/{rules,assess,gate}.py` 同名的函数/符号（EG3）。②**UL2 判定由唯一 `evaluate_predicate("UL2", …)` 得出**（依 change-A 交接的 `ul2_evidence`）——`e2e/` **不得**重写 UL2 或以新名字实现等价逻辑；**须有 spy 断言**证明判定来自该唯一函数。③两个指标**分列**：`gold_accuracy = correct_gold / judged_samples`、`cpc = 同币种总成本 / correct_published`；`undefined` **仅当分母为 0**，分子 0 且分母 > 0 ⇒ `0.0`；数值型比值 `abs(value - numerator/denominator) < 1e-12`。④`correct_gold` / `published` / `correct_published` **三个独立事件**（`published` 谓词对齐 UL4 重算；`correct_published := published ∧ verdict=="correct"`）。⑤ADR-005:115 全部 **9 项**指标逐项落 `arms.<arm>.metrics`，**每个指标的形状固定为 `{numerator, denominator, value}`**（`value` 为数值或字符串 `"undefined"`）；`value` 与分子/分母之差 < 1e-12。⑥**分布类指标**（`grade_distribution`/`block_reason_distribution`）形状 = `{键: 整数计数}`，键集 = **实际出现的集合**（不预置 0 值键），键**升序**序列化（保证报告字节可复算）；`block_reason_distribution` **两组分开**：`gate`（Gate `reason_codes`）与 `transport`（11 类传输失败，按实际出现的类计数）。⑦`semantic_rubric` 为**人工**评分文件 + 量表 schema + 盲评，未提供 ⇒ `"not_evaluated"`（**不得**填 0、**不得**由模型填充），且**不进入** `gold_accuracy`/`cpc`。⑧**成本**：臂级 `cost.total_minor` = 该臂 `calls[]` 之和（**不含** `hypothesis_draft`）；顶层 `cost.total_minor` = 全部 `calls[]` 之和；`cost.complete` = 该臂全部 `calls[].cost_complete` 的合取；`cost.complete==false` ⇒ 该臂 `cpc=="undefined"` |
| **D8** | 状态枚举、退出码与 CLI 组合矩阵 | ①顶层 `status ∈ {completed, skipped, partial, failed}`，**优先级**（契约 §4.4 自上而下首次命中即定）：**缺凭据 / 未启用** ⇒ `skipped`（rc=**4**，各臂 `attempted_samples` 与**其余结果计数**全 0、`not_run_samples == planned_samples`、`attempt_status=="not_attempted"`）；**系统性/整轮**失败 ⇒ `failed`（rc=**6**）；**预算/限流致预注册样本未跑完**（**含实验已启动但预检预算即为 0 ⇒ 0 次尝试**）⇒ `partial`（rc=**5**）；已观测模型漂移 ⇒ `partial` + `model_drift_detected=true`；全部跑完（**无论对错**）⇒ `completed`（rc=**0**）。②四态 rc **互不相同** ⇒ `Outcome` 新增 `LIVE_COMPLETED`/`LIVE_SKIPPED`/`LIVE_PARTIAL`/`LIVE_FAILED`；**禁止**借 `PUBLISHED`（rc=0）表达 skip/fail；第一层既有映射**不变**。③`RDDF_LIVE` **废弃**（不再被读取，置位零作用），`--live` 是唯一开关。④**组合矩阵（钉死）**：`--scenario live-arms` **不带** `--live` ⇒ 产出 `skipped` 报告（`skip_reason="live_not_requested"`）+ rc=4，**报告照常落盘**（契约 §4.1 已列该 `skip_reason` 值）；`--scenario live-arms --live` ⇒ 正常跑；`--live` 搭配**非** `live-arms` 场景 ⇒ rc=2（`BAD_INPUT`，在既有 `--live` 分支**前**拦截，同 change-A D5 口径）；**rc 优先级**：`--out` 非法 / `--run-id` 非法 / `<out>/<run_id>` 已存在 ⇒ **rc=2 先判**（此时不产出报告）；否则再判 skip（rc=4）⇒ 跑（0/5/6）。⑤**缺凭据时的 `skip_reason`** = `missing_credentials:<VAR1>,<VAR2>,…`（**列出全部**缺失变量，顺序确定） |
| **D9** | 失败分类归属、阈值与存证 | ①**11 类封闭枚举**（未知值使 schema 失败），**归属切分钉死**（driver 契约 §5.1）：**provider（`model_port` 返回）只产 9 类** —— `timeout`/`rate_limited`/`auth_failed`/`endpoint_unreachable`/`http_5xx`/`empty_response`/`context_length_exceeded`/`content_refused`/`unexpected_tool_call`；**`unparseable_response`/`invalid_response_shape` 由 change-A 接纳器产出**（provider **不得**返回后两类 ⇒ 返回即端口违约 rc=1）。②**`unparseable` 场景的触发方式**：stub 返回 `content` = **非 JSON 文本**（HTTP 200）⇒ 由 change-A 接纳器判 `unparseable_response` ⇒ `verdict="unparseable"`（**不**计入 `judged_samples`，计入 `failed`）；**不得**由 provider 直接返回该失败类。③**「系统性/整轮失败」与「单样本偶发」的可机判阈值（钉死）**：**认证失败（401/`auth_failed`）或 endpoint 不可达发生在该臂的**首个样本**上 ⇒ 该臂 `failed`（rc=6）；**已成功判定过至少一个样本之后**再发生的 401/不可达 ⇒ 记该样本 `error`（**不**升级整轮）；重试上限与「首样本」判定的**重试次数**落 `config/`（协议预注册）。④**429 双态**：**已收到 429** ⇒ 该样本 `attempted_samples` + 1、`failure_class="rate_limited"`；**因预算/限流熔断而未发起** ⇒ 计入 `not_run_samples`（**无** `verdict`、**不**进 `failed_samples`）。⑤**存证分离**：**请求存证必有**（`request_path`/`request_sha256`）；**响应存证可空**（未收到 ⇒ `null` + 必须有 `error_record_path`，其内容为**脱敏后**错误信息与分类）；每次尝试均记 `prompt_hash`/`context_hash` 并核哈希。⑥**预算事前硬闸**：`provider.py` 发请求**前**扣减，超限**不发起**（记 `not_run_samples`）。⑦**上下文超长不截断重试**（截断会破坏三臂输入差分）。⑧**响应含 `tool_calls` ⇒ `unexpected_tool_call`**（**不执行**任何工具），且该判定**优先于** `content` 空判（同时含 `content` 与非空 `tool_calls` ⇒ `unexpected_tool_call`）；`choices` 为空或 `content` 为空/仅空白 ⇒ `empty_response`（**二者互斥**，顺序固定为 tool_calls 先判） |
| **D10** | 报告 schema（封闭键集合 + 子形状） | ①`live-e2e-report.json` 过**封闭** schema 校验（未声明键被拒）：**复用仓内既有 `jsonschema` `Draft202012Validator` + `additionalProperties: false` 模式**（与 `poc/unified-layer-stack/schema/*.schema.json` 同路径），**不得**自造第二套校验框架。②必含契约 §4.1 全部键与类型。③**常量/条件字段逐项断言**：`schema_version=="live-e2e-report/1"`、`layer=="live_llm"`、`replay_mode=="non_deterministic_model"`、`s7_release=="not_evaluated"`（**字符串**，非对象）、`not_claiming_semantic_superiority is True`、`live_backend_wired is True`（**含 skipped 报告**；表示「代码已接线」，与「本次是否真的调用」无关）、`protocol_completed == (status=="completed")`、非 skipped 时 `skip_reason is null`、`known_residuals` **不含**未接线字样、`semantic_blind_spots` 与 `matrices.py:61-66` 四项**列表精确相等**。④**条件键** `proposal_events`/`proposal_verdict`/`handoff_publishable` **只允许**出现在 `arms.hypothesis_draft`，其余三臂出现即「未声明键」⇒ schema 失败。⑤**子对象形状钉死**：`arms.<arm>.metrics.<指标>` = `{numerator, denominator, value}`（D7⑤）；`arms.<arm>.cost` = `{total_minor, complete}`；`failed_samples[]` 元素 = `{call_id, failure_class, reason}`（**引用 `calls[]` 的 `call_id`**，**不重复存哈希**）；`input_hashes` = **角色 → `{path, sha256}`** 的白名单映射（键集 = 本协议用到的角色集合）；`limits` = `{max_calls, max_wall_s, per_call_timeout_s, max_cost_minor}`；`latency_ms`/`tokens`/`calls` 三个统计对象 = `{p50, max, total}`，其中 `tokens` = `prompt+completion` 合计（**按调用**求和后再取分位），`calls` = 调用次数（`p50` 与 `max` 对计数无意义 ⇒ 该对象**只出 `total`**）。⑥**§4.2 恒等式逐条（全整数）**：`attempted+not_run==planned`；`llm_calls_made >= attempted`；`judged==correct_gold+incorrect_count`；`judged <= attempted`；`correct_gold <= judged`；`correct_published <= correct_gold`；`published <= attempted`；`failed <= attempted`；`len(failed_samples) <= attempted`；`arms.<arm>.llm_calls_made == len([c for c in calls if c.arm==本臂])`；skipped ⇒ 各臂 `attempted` 与其余结果计数全 0、`not_run==planned`、`attempt_status=="not_attempted"`。⑦**`observed_model=="unverified"` 分支**：**不**触发 `model_drift_detected=true`、`status` **不**因此降级，且必须记原因。⑧**路径基准例外**：顶层相对路径基准为 `<out>/<run_id>/`；**例外** —— `calls[]` 内 `request_path`/`response_raw_path`/`error_record_path` 与 `release_result` 的 `handoff_path`/`release_manifest_path` 以其 **`work_dir`** 为基准（live-contract §3.1 例外注 + driver 契约 §2.8） |
| **D11** | 两层隔离与 Store 边界 | ①三组断言：live 前后在**独立沙箱**（**子进程** + 临时 out + **指定的第一层重算命令**）重算第一层，比对 `gate_decision_hash` 与**明确排除 `{telemetry, envelope_hash}`** 的 envelope 哈希；②`gate.py`/`assess.py`/`rules.py`/`ul.py` 相对 **D1 基准** **零 diff** 且 `GatePolicy` 签名不变；③向 Gate/矩阵 handler **注入** live 报告路径/字段 ⇒ 被拒或零影响（反例）。**禁止**用「live 输入喂 Gate 后 `GateDecision` 字节相等」作判据。②**持久 Store 边界（收窄）**：**禁止**实例化指向**持久/外部权威 Store 根**的 `Store`；**允许且仅允许**在 `<live_run_dir>/work/store` 内实例化隔离 `Store`（D3⑤ 布局）；**外部持久 Store 根**的具体探针 = 仓内**不存在的**权威 Store 根路径（本次实现下无外部持久 Store ⇒ 断言「所有 `Store` 实例的 root 均 resolve 在 `<live_run_dir>/work/store` 之内」+「`<live_run_dir>` 之外的任何目录在 live 前后字节哈希不变」）；`usage_log_receipts_complete` 由该 run 内台账**实算**（**禁止**自报 `true`） |
| **D12** | 守卫契约 | ①既有 **9 条 `GUARD_IDS` 不动**（**不**扩 `_runtime_files()`——`provider.py` 进扫描面会被第 9 条网络 import 扫描判红并改 `scan_hash` 口径；**不**扩到 10 条——会改归档 AC-1 的「9 条守卫必备」基线）。②**新增**独立守卫文件 `tests/test_e2e_guards.py` 覆盖 **EG1–EG10** + **10 组 mutant**（M1–M10）逐个报**指定错误码**（**全部在 `tempfile` 合成目录运行**，**不污染工作树**）。③**EG5 的文件级例外（钉死）**：网络模块闭集（`socket`/`urllib`/`http`/`requests`/`httpx`/`aiohttp`/`ftplib`/`smtplib`/`telnetlib`/`xmlrpc`，**且**覆盖 `__import__`/`importlib.import_module` 动态导入）在 `e2e/**` 内**仅 `e2e/provider.py` 豁免**；`e2e/**` 其余文件、`unified_layer_poc/**`、`run_poc.py` 一律禁止（正例 = `provider.py` 不误报；反例 = `e2e/arms.py` 报红）。④**扫描覆盖断言**：EG 检查器**必须断言实际扫到的文件集合**覆盖 `unified_layer_poc/**` + `run_poc.py` + `e2e/**`（防「传单文件路径 ⇒ `rglob` 真空绿」陷阱，见 `test_single_impl.py:121-124` 的 `iter_py` 目录语义）。⑤**复用既有检查器**：EG1/EG2 复用 `compiler/tests/test_single_impl.py` 的 `check_domain_imports`（带 §8.2.1 精确白名单）与 `test_guards.py:56-57,119-136` 的正则；**不得**为 EG1–EG10 各写一份 AST walker（新增仅 3–4 个检查器 + mutant 参数表）。⑥**EG2 不套用 `check_semantic_judge`**（会误报合法 gold 比较器）。⑦`test_single_impl.py` **纯增量**扩展（自建文件列表逐个喂检查器，检查器须支持**单文件路径**输入）；既有 `:245,263` 断言行**不动**。⑧**EG8 同名/同字节检查扩展到 `fixtures/live/**`**（不只 `e2e/`）。⑨测试源码**不得出现字面 `"UL7"`**（`test_guards.py:448-452` 对全部 `tests/test_*.py` 正则匹配 `UL\d+` 并断言恰等于 `UL1–UL6`）⇒ 须用拼接或从文档集合推导；**检查器自身也须用拼接构造目标串** |
| **D13** | 产物落点与回执（零偏离） | ①产物**零偏离**落 `compiler/runs/unified-layer-poc/<run_id>/`（合 ADR-002 §五5 字面；`.gitignore` 已覆盖）；`--out` **解析基准 = 仓库根**（同 change-A D11 口径），解析后**必须等于** `compiler/runs/unified-layer-poc`（否则 rc=2）——**相对路径、symlink 变体、从子目录 cwd 调用**三种情形都必须解析到同一绝对路径（否则 rc=2）。②**仅当** `<out>/<run_id>` 已存在时拒绝（rc=2）；`--run-id` 可选（缺省自动生成）供测试**确定性构造**碰撞；**`--run-id` 含路径穿越字符（`/`、`..` 等）⇒ rc=2**（不得越出 `<out>`）。③父目录不存在则创建、已存在不报错。④报告**原子写**、**不静默覆盖**（已存在 ⇒ rc=2 且**旧字节不变**）。⑤**写入隔离工作区** `<live_run_dir>/work/...`（`official/`/`staging/`/`draft/`/`release/`/`quarantine/` **仅**出现在其中）；**禁止**写仓库正式目录与外部持久 Store。⑥**最小哈希回执两步**：①**运行**只生成 `<live_run_dir>/receipt.json`（**键封闭**：`{schema_version, calls[], metrics_summary}`；`calls[]` 元素 = `{call_id, request_sha256, response_raw_sha256, prompt_hash, context_hash}`；**不含任何 prompt/response 正文**；与报告 `calls[]` **逐条一一对账**）；②**验收步骤**把该回执内容写入本 change 的 `.rddf/reviews/<change>.md` 标记附录块；**运行代码不得写 `.rddf/`**。⑦**离线测试的产物落点**：**库入口**（供测试直接调用）传 `tmp_path` 临时目录；**CLI 正例**用 canonical `--out` + **唯一 `--run-id`** + 用例结束**清理该 run 目录**（不得污染 canonical 目录） |
| **D14** | 取代关系与治理落点 | ①归档 `openspec/changes/archive/2026-12-24-unified-layer-stack-poc/proposal.md:104` 的 **AC-15 保持原样**；由本 change 的 proposal 声明**逐项取代差异表**（契约 §3.3）。②**不修改** ADR-002/003/004/005 决策正文；**ADR-002 的 Extends 指针已在 `72faba7` 落地**（§元数据「关联 ADR（Extends）」行）⇒ 本 change **不制造该文档的任何新 diff**（否则撞 D1 文档零 diff）。③**ADR-006/ADR-007 的「关联 change」与「AC 映射」回填属 architect 动作**（`docs/adr/**` 在 architect 写集内）⇒ 登记为 architect 交接项，**不在本 change 的写集内**。④**不触碰** `ADR-design-011` §1；⑤**不新增 `UL` 编号**、不改谓词真源；⑥**不新开顶层目录**；⑦本轮**不做** ADR-005:116 的可选 P1 placebo 臂 |
| **D15** | 重试策略（协议预注册，不得隐式） | 可重试的 `failure_class` 集合、最大重试次数、**是否计入 `limits.max_calls`** 三项**全部**落 `config/`（协议预注册），**不得**成为 provider 的隐式行为；`calls[]` **每次实际 HTTP 请求各记一条**（重试 ⇒ `llm_calls_made` 增，`attempted_samples` **不**增）；失败调用的成本**计入分子**（已发起即可能计费）；**重试不得**改变三臂的输入差分（不得截断、不得换协议、不得换模型） |
| **D16** | 实现纪律（反 slop） | ①**不造第二套 schema 校验框架**（用仓内既有 `jsonschema` + `additionalProperties: false`）；②**不重写 UL2/规则聚合**：`e2e/` 直接消费 DTO 并调**唯一** `evaluate_predicate("UL2", …)`（须有 spy 断言）；③**不造通用实验框架**（场景 DSL / 插件注册 / 臂配置驱动一律不做）—— 固定 **3 个正式臂 + 1 个 `hypothesis_draft` 演示分支 + 固定 stub 场景列表**；④**provider 保持最小**（单协议、单 JSON 请求体、无连接池/无异步/无通用请求层/无重试器内置 ⇒ 重试按 D15 走协议配置）；⑤**不写 10 份 AST walker**（复用 + 参数化，D12⑤）；⑥**`config/` 是协议数值的机读唯一真源**，`e2e/protocol.md` **只做指针与说明**，**不得**复述数值 ⇒ 消除第二真源 |
| **D17** | 契约留白的定案与勘误登记 | 本表 D7/D8/D9/D10 对「契约未逐字定义处」（报告子对象内层形状、分布对象键集、系统性失败阈值、429 双态、`live-arms`×`--live` 矩阵、`observed_model=="unverified"` 分支等）给出**定案**，使「封闭 schema 校验」与 AC 断言**唯一可判定**；这些定案**不与契约冲突**（契约未覆盖该粒度），但**若实施方需要改契约文字本身**，属 architect 勘误（另案：`另案（backlog：live-contract 报告子形状与阈值勘误）`），**不在本 change 写集内** |

## 范围

**In Scope**

1. **第二层实验根** `poc/unified-layer-stack/e2e/`：`__init__.py`（§8.2.1 唯一 `compiler/` 导入引导行）、`provider.py`（单协议最小 LLM 客户端 **+ D5 prompt 渲染链**：唯一网络 import 点、单点写 `request_path`/`raw/`、预算事前硬闸、脱敏、失败分类 9 类）、`arms.py`（三臂 + `hypothesis_draft` 演示分支编排、调 change-A `run_one_arm`）、`cases.py`（case 与 fixture 装载 + **三臂 `seed_input`/`bundle_view`/`protocol` 构造**）、`classify.py`（**确定性** gold 比较器 `compare_to_gold` + 失败分类映射）、`report.py`（报告 schema 构造器，**唯一一份** + `evaluate_live_acceptance` 实跑判定函数）、`protocol.md`（实验协议**指针与说明**，数值真源在 `config/`）、`README.md`。
2. **prompt 制品包** `poc/unified-layer-stack/prompts/`：`manifest.json`（覆盖三角色正式场景 + hypothesis 场景，**集合精确相等**）+ `versions.lock.json`（过 `validate_lockfile`）+ 模板块；走 D5 钉版本链。
3. **实验协议** `poc/unified-layer-stack/config/`：币种与单价表、预算上限、重复次数、模型参数、rubric 量表 schema、hypothesis `scenario_id@version`、重试策略（D15）、`planned_samples` 预注册值。
4. **配对 fixture** `poc/unified-layer-stack/fixtures/live/<case_id>/`：`schema/`（配对知识 fixture + 世界记录，过 D4 校验）+ `gold.json`（按 `(case_id, arm)` 索引 + **唯一哨兵串**）。
5. **退出码窄扩展** `unified_layer_poc/exit_codes.py`：新增 `LIVE_COMPLETED`/`LIVE_SKIPPED`/`LIVE_PARTIAL`/`LIVE_FAILED`（0/4/5/6）；**第一层既有映射不变**。
6. **CLI 接线** `run_poc.py`：`--live` 分支改为委派 `e2e/`（**仅该分支**允许常量 `importlib.import_module("e2e....")`）、`--scenario` 新增 `live-arms`、`--out` 父目录语义 + `--run-id`；`:18` PoC 根自举**保留**；**不再**借 `PUBLISHED` 表达 skip/fail；`RDDF_LIVE` **不再被读取**。
7. **报告退役** `unified_layer_poc/live_report.py`：**删除该文件**（D2）；报告构造器只留 `e2e/report.py` 一份；`matrices.py:61-66` 的 `SEMANTIC_BLIND_SPOTS` **保留**为唯一常量来源。
8. **守卫** `tests/test_e2e_guards.py`：EG1–EG10 + 10 组 mutant；`compiler/tests/test_single_impl.py` 纯增量扩展；`tests/test_live_report.py` 改写；`tests/test_cli_contract.py` 随 `--out`/rc 扩展同步（**不改既有断言语义**）。
9. **离线 stub 纪律**：本地 `127.0.0.1` HTTP stub server + **不 mock** 的真实 `provider.py` + 真实三臂编排入口**完整跑一轮**（正常可判 / 非 JSON 文本→`unparseable` / 超时无响应字节 / 401 / 429 / 含 `tool_calls` 的响应 / hypothesis 提议响应）；所有用例**强制**把 `ULS_E2E_LLM_ENDPOINT` 覆写为 loopback 并清空其余 `ULS_E2E_LLM_*`（**覆盖所有离线入口**，含 `--live` 用例 ⇒ 已 export 真凭据的机器上仍零外连）；stub 端**捕获的各臂实际请求体**中 K2 条目集合必须**严格等于**该臂授权集合（`baseline` 0 KB/world、`kb_constrained` 仅授权 KB 且无 world、`world_assisted` 仅授权 world 且无 KB）；跨臂读取尝试 / 缓存命中由**网关台账实算**（不采信自报字段）。
10. **文档栏**：本 change 实施窗口不改 `docs/adr/**` 与 `docs/architecture/**`（已在 base 提交）；ADR-006/007 的「关联 change」+「AC 映射」回填 = architect 交接项（D14③）。

**Out of Scope**

- **change-A 的编排驱动实现**（`driver.py` / `offline_scenarios.py` / `native_chain.py` 窄扩展 / `candidate_patch.schema.json`）——归 change-A（`unified-layer-orchestration-driver`，`ADR-knowledge-007`）
- 真实凭据的获取与保管（`ULS_E2E_LLM_*` 由环境提供）；**实跑** AC 的执行（opt-in，缺凭据结论 `not_verified`）
- 修改 `gate.py` / `assess.py` / `rules.py` / `ul.py`（单实现纪律；相对 base 零 diff）
- 修改 `docs/adr/ADR-knowledge-002/003/004/005/006/007` 正文、`docs/architecture/unified-layer-poc-predicates.md`、ADR-006/007 元数据回填（architect 写集）
- 扩既有 9 条 `GUARD_IDS` 到 10 条；扩 `_runtime_files()` 扫描面
- 修改归档提案 `openspec/changes/archive/2026-12-24-unified-layer-stack-poc/proposal.md`（AC-15 保持原样；由本 change 的差异表取代）
- ADR-005:116 的可选 **P1 placebo 臂**（本轮只做「表现对照」，明确不宣称严格因果提升）
- 第一层「固定响应注入」实为注入预构造候选图的语义边界（ADR-006 已知残留 ③；需在 change-A 落地后**重新评估**第一层命名与 AC 表述）
- 第一层知识夹具仍是极简占位（已知残留 ②；**不**迁第一层夹具，避免改动归档 change 的证据链）
- `ADR-design-011` §1 的 `poc/unified-layer-stack/` 未登记残留（已知残留 ①；触发条件不变）
- 联网 import `examples/live_common.py` / 内核 `LlmApiBackend`；复用 `examples/` 的 live harness / 夹具 / `E2E_LLM_*` 凭据
- LLM-as-judge 判定「正确」；模型自评填充 `semantic_rubric`
- 通用实验框架（场景 DSL / 插件注册 / 臂配置驱动）；自造 schema 校验框架；provider 内置连接池/异步/重试器
- 性能 / 成本硬阈值（成本仅用于 `cpc`）

## 关键场景

- GIVEN 三臂共享**逐字节相同**的处理前种子输入与需求哈希，WHEN 各臂独立调用 change-A `run_one_arm` 注入 `e2e/provider.py` 的 `model_port`，THEN 各臂**各自产出候选图**（不要求相等）；stub 捕获的各臂请求体 K2 集合**严格等于**该臂授权集合；跨臂读取尝试 = 0、缓存命中 = 0（网关台账实算）；三臂 `meta_vars` 逐键相等且**不含臂名**。
- GIVEN 合法 `skipped` 报告（缺凭据），WHEN 喂**纯校验函数**，THEN 离线校验通过、**实跑判定函数**输出 `not_verified`（**不得** PASS）；各臂 `attempted_samples` 与其余结果计数全 0、`not_run_samples == planned_samples`、`attempt_status=="not_attempted"`。
- GIVEN `--scenario live-arms` **不带** `--live`，WHEN 运行，THEN 产出 `skipped` 报告（`skip_reason="live_not_requested"`）+ rc=4，报告**照常落盘**。
- GIVEN `correct_gold=0, judged_samples=10`，WHEN 算指标，THEN `gold_accuracy == 0.0`（分母 > 0），**不是** `"undefined"`；分母为 0 ⇒ `"undefined"`。
- GIVEN `published=true` 但期望引用集合不匹配，WHEN 判定，THEN `verdict=incorrect`、`correct_gold=0`、`correct_published=0`，**不**违反 `correct_published ≤ correct_gold`。
- GIVEN stub 端点**不返回任何响应字节**（纯 timeout），WHEN 落盘存证，THEN `response_raw_path==null` + `error_record_path` 存在即可过证据链（**不需伪造**）；篡改任一已落盘请求/响应字节 ⇒ sha256 复算抓红。
- GIVEN stub 端点计数，WHEN 触发预算上限，THEN 超预算请求**未抵达** stub（连接前被拦），收到请求数 ≤ `limits.max_calls`。
- GIVEN stub 返回 HTTP 200 且 `content` = 非 JSON 文本，WHEN change-A 接纳器处理，THEN `failure_class="unparseable_response"`（**由 change-A 产出，非 provider**）、`verdict="unparseable"`、计入 `failed` 而**不**计入 `judged_samples`。
- GIVEN 该臂**首个样本**收到 401，WHEN 判定，THEN 该臂 `failed`（rc=6）；GIVEN 已判定成功过至少一个样本后再收 401，THEN 记该样本 `error`，**不**升级整轮。
- GIVEN stub 返回 429，WHEN 计数，THEN 该样本 `attempted_samples` + 1 且 `failure_class="rate_limited"`；熔断后**未发起**的样本计入 `not_run_samples`。
- GIVEN 单样本 1 次重试（2 次 HTTP）或 `D-EVAL`+`D-AUTH` 两角色调用，WHEN 统计，THEN `attempted_samples=1`、`llm_calls_made=2`，§4.2 全部恒等式成立。
- GIVEN hypothesis 提议响应，WHEN 走演示分支，THEN `arms.hypothesis_draft.proposal_events` → UL1 映射可算 ⇒ `proposal_verdict.T ≠ ∅`、`proposal_verdict.branch_kind == "hypothesis_draft"`、`handoff_publishable == false`、**无** `release/`；其成本与三臂**分栏另计**。
- GIVEN live 前后，WHEN 在独立沙箱重算第一层，THEN `gate_decision_hash` 与排除 `{telemetry, envelope_hash}` 的 envelope 哈希**一致**；`gate.py`/`assess.py`/`rules.py`/`ul.py` 相对 base **零 diff**。
- GIVEN 向 Gate/矩阵 handler **注入** live 报告路径/字段，WHEN 判定，THEN 被拒或零影响（反例成立）。
- GIVEN 响应同时含 `content` 与非空 `tool_calls`，WHEN 判定，THEN `unexpected_tool_call`（优先于空 content 判据），**不执行**任何工具。

## Why

- **第二层至今是显式登记的空壳**：`run_poc.py:57-60` 的 `--live` 分支写一份报告即返回 `PUBLISHED`（**不进入编排器**）；`unified_layer_poc/live_report.py:64-66` 无论 `RDDF_LIVE=1` 与否都固定 `skipped`、`live_backend_wired: false`；验收报告 `.rddf/reviews/unified-layer-stack-poc-verify.md:83` 已把「AC-15 live 后端未接线」列为已知残留。
- **仓内没有「模型 → 候选图 → 层残差 → `assess` → `GatePolicy` → 原生发布」的驱动**：change-A 正在补这一段；本 change（change-B）负责第二层实验根与其判定口径，**两者互不越权**。
- **第一层名义上的「固定响应注入」实为注入预构造候选图**（`matrices.py` 的 `_load()` 只加载 `kb_view.json` 与 `candidate_graph.json`；`fixed_responses.json` 与 `requirement_snapshot.json` grep 零代码引用）⇒ 第一层证明的是「给定候选图，知识门禁会不会拦」，不是「模型生成的候选，知识门禁会不会拦」。⇒ 第二层的输入差分契约（路线 A）必须**显式**存在，否则对照无意义。
- **「正确」无判定者**：`examples/` 全域不存在任何 gold/rubric/ground-truth 定义；`live_report.py:41` 只有「0 正确 ⇒ undefined、否则写死 `0.0`」的占位。ADR-005:115 要求报的「任务 gold 正确率」与「CPC」是两个**不同**指标 ⇒ 本 change 必须落**确定性**比较器与两套分列指标。
- **无 prompt 输入来源**：ADR-002 §五第 4 条要求 PoC prompt 包走钉版本链，而 §五第 2 条列出的 `prompts/`/`config/`/`fixtures/` **三个目录实际均未落地** ⇒ 本 change 补齐（已声明未落地 ⇒ **不构成新开治理面**）。
- **完成标志不是覆盖率而是诚实性**：change-B 交付后，**不必阅读 driver 源码、只依据契约**就能实现 `e2e/provider.py` 并直接消费 DTO；「跑通」与「没跑」在产物层**可机判分离**（四态 rc + 封闭 schema + 实算收据），任何 rc=0 或「文件存在」都不算通过（契约 §1 硬约束）。
- 风险：若无契约即实施，接线会被写成「支持真实 LLM」，且「缺凭据 ⇒ rc=0 ⇒ 看似通过」会把从未运行的能力包装成已验证的能力——这正是 oracle 第 1 轮 BLOCKER 的根因（12 条 AC 在 `skipped`/0 次真实调用下可全部平凡通过）。

## What Changes

- **新增** `poc/unified-layer-stack/e2e/`：第二层专用实验根（`provider.py` = 唯一网络 import 点 **+ prompt 渲染链**；`arms.py` 调 change-A `run_one_arm`；`cases.py` 构造三臂输入；`classify.py` 确定性 gold 比较器 `compare_to_gold`；`report.py` 报告 schema 构造器**唯一一份** + `evaluate_live_acceptance`；`protocol.md` 实验协议指针；`__init__.py` 唯一 `compiler/` 导入引导行）。
- **新增** `poc/unified-layer-stack/prompts/`（`manifest.json` + `versions.lock.json` + 模板）、`poc/unified-layer-stack/config/`（实验协议数据，**数值唯一真源**）、`poc/unified-layer-stack/fixtures/live/<case_id>/`（配对 fixture + gold + 哨兵串）。
- **纯增** `unified_layer_poc/exit_codes.py`：`LIVE_COMPLETED`/`LIVE_SKIPPED`/`LIVE_PARTIAL`/`LIVE_FAILED`（0/4/5/6）。
- **删除** `unified_layer_poc/live_report.py`（退役；报告构造器移入 `e2e/report.py`；`matrices.py` 的 `SEMANTIC_BLIND_SPOTS` 保留为唯一常量来源）。
- **改** `run_poc.py`：`--live` 分支委派 `e2e/`（**仅**该分支允许常量 `importlib.import_module("e2e....")`）、`--scenario` 增 `live-arms`、`--out` 父目录语义 + `--run-id`、`:18` 自举保留；**不再**借 `PUBLISHED` 表达 skip/fail；`RDDF_LIVE` 不再被读取。
- **改写** `tests/test_live_report.py`（旧断言作废、断言新 schema、清空 env）、**同步** `tests/test_cli_contract.py`（随 `--out`/rc 扩展，**不改既有断言语义**）。
- **新增** `tests/test_e2e_guards.py`（EG1–EG10 + M1–M10 mutant）；**纯增量** `compiler/tests/test_single_impl.py`。
- 报告 `live-e2e-report.json` 落 `compiler/runs/unified-layer-poc/<run_id>/`（零偏离）；回执 `receipt.json` 落同目录；**运行代码不写 `.rddf/`**。

## Capabilities

- **第二层专用实验根** `e2e/`：三臂 + `hypothesis_draft` 演示分支编排，一次 CLI 调用内部按固定顺序跑完；与第一层**零交互**、对门禁**零效力**。
- **单协议最小 LLM 客户端 + prompt 渲染** `provider.py`：唯一网络 import 点；请求体 `{"model", "messages", "stream": false}` 且**无 `tools` 键**；`choices[0].message.content` 取内容、`choices[0].message.tool_calls` 非空 ⇒ `unexpected_tool_call`（优先判）；`data.model` 取响应模型（缺失 ⇒ `observed_model="unverified"` + 原因）；`usage.*` 取用量（缺失 ⇒ `cost_complete=false`）；承担 D5 渲染链与全部哈希/台账字段。
- **输入差分契约**：三臂逐字节相同的种子输入与需求哈希 + 显式配对字段（`rule_id`↔`kb_claim_id`↔`world_ref`）+ gold 哨兵防泄漏 + 臂名匿名性；跨臂读取尝试 / 缓存命中由网关台账实算。
- **prompt 制品钉版本链**：六步固定顺序、禁 `load_runtime_manifest`、`retired` 版本必拒载、manifest 场景集合精确相等、报告 `prompt_ref` 哈希与实际制品字节复算一致。
- **确定性正确性判定**：`compare_to_gold` + 两个分列指标（`gold_accuracy` / `cpc`）+ ADR-005:115 全部 9 项指标落 `arms.<arm>.metrics`（`{numerator, denominator, value}`，分子/分母齐备、无悬空引用）+ UL2 判定由唯一 `evaluate_predicate` 得出（spy 断言）。
- **失败语义可机判**：11 类封闭失败分类（provider 9 / change-A 2 归属切分）+ 系统性 vs 单样本阈值 + 429 双态 + 请求/响应存证分离 + 脱敏顺序 + 预算事前硬闸 + 四态 status 与 rc 唯一映射。
- **两层隔离**：三组断言（独立沙箱重算 / Gate 零 diff / 注入反例）+ 持久 Store 边界收窄 + 隔离 `Store` 实算 usage 收据。
- **独立守卫面**：既有 9 条 `GUARD_IDS` 不动 + 新 `test_e2e_guards.py` 的 EG1–EG10 与 10 组 mutant（tempfile 合成目录运行），EG5 仅 `e2e/provider.py` 豁免。
- **治理留痕最小**：运行只产 `receipt.json`（哈希级，无正文），正文永不入 git 与 `.rddf/`。

## Impact

- 新增 `poc/unified-layer-stack/{e2e,prompts,config,fixtures/live}/` 四个目录 + `tests/test_e2e_guards.py`；**删除** `unified_layer_poc/live_report.py`；**不新开顶层目录**（仓库顶层目录集合无新增）。
- **第一层零破坏**：`gate.py`/`assess.py`/`rules.py`/`ul.py` 相对 base 零 diff、`GatePolicy` 签名不变；既有 9 条 `GUARD_IDS` 不变且全绿；`_runtime_files()` 扫描面**不扩**；`matrices.py` 只作**引用**不改（`scan_hash` 复算值随 `live_report.py` 删除而变，但**非** golden 常量）。
- `unified_layer_poc/exit_codes.py` 新增 4 个 `Outcome` 成员（既有 6 个映射**不变**）；`tests/test_live_report.py` 改写。
- `run_poc.py` 的 `--live` 分支语义**变**（从「写报告即 PUBLISHED」改为委派 `e2e/`）⇒ 第一层 `run --scenario <非 live-arms>` 路径**不变**。
- `compiler/tests/test_single_impl.py` 为**纯增量**（既有断言行不动）；但检查器须支持**单文件路径**输入（`_scan`/`iter_py` 现按目录 `rglob`，传文件会**真空绿**）。
- 风险缓解：两层冒充 ⇒ 三组隔离断言 + 第一层产物禁含 live 专有键（`replay_mode` **不**列为禁键，改为**取值**断言）+ `fixed_responses.json` 禁入第二层；假绿 ⇒ 缺凭据只能 `not_verified`（rc=4）+ 四态 rc 互不相同 + 空 `failed_samples` **不等于**全对；凭据泄漏 ⇒ 前缀匹配 + 先脱敏后落盘再哈希 + 哨兵 key 断言；预算失控 ⇒ 发请求前扣减 + stub 端点实收数 ≤ 上限；第一层被误伤 ⇒ 独立守卫文件 + 扫描面不扩 + EG5 仅 `provider.py` 豁免。

## Acceptance

> 逐条对应 `ADR-knowledge-006`「Verification（可勾选验收判据）」的 **AC-L1–AC-L13**（离线契约层，进提交门禁）与 **AC-R1–AC-R6**（实跑能力层，opt-in，**不入**提交门禁）；细节以 ADR 与 `docs/architecture/knowledge-e2e-live-contract.md` 为准。**AC 映射**：`AC-L* → AC-B*`（本 change 的离线组编号）；`AC-R*` 保持原编号（实跑组独立编号）。**AC-B14/AC-B15** 是本 change **自有**判据（不映射 ADR 的 `AC-L*`；对应 metis「隐藏意图」的诚实性与反 slop 两条）。

### L-离线契约 AC（进提交门禁）

- [ ] **AC-B1（目录与边界，映射 AC-L1）**：`e2e/`（含 `__init__.py`）、`prompts/`、`config/`、`fixtures/live/` 存在且含 D2 列明的文件；仓库顶层目录集合**无新增**；对 **D1 基准**做 diff + 未跟踪非忽略文件枚举，按**显式白名单/纯增行/删除行**三集合并列判（新增 = D2 白名单内的**纯增**；修改 = D2 白名单内的**纯增**；**删除** = 仅 `unified_layer_poc/live_report.py`）；`examples/`/`workflow-transformer/`/`compiler/`（除白名单增量）**零 diff**；**`docs/architecture/unified-layer-poc-predicates.md` 相对 D1 基准零 diff**；`docs/adr/**` 与 `docs/architecture/**` 相对 D1 基准**零 diff**。
- [ ] **AC-B2（守卫，映射 AC-L2）**：既有 9 条 `GUARD_IDS` 仍**恰 9 条**且 `tests/test_guards.py` 全绿；`tests/test_e2e_guards.py` 覆盖 EG1–EG10 与 §8.5 的 **10 组** mutant 逐个报**指定错误码**（全部在 `tempfile` 合成目录运行，**不污染工作树**）；**EG5 例外钉死**：仅 `e2e/provider.py` 允许网络模块 import（正例不误报），`e2e/arms.py` 等其余 `e2e/**` 文件 + `unified_layer_poc/**` + `run_poc.py` 一律禁止（反例报红）；**扫描覆盖断言**：检查器实际扫到的文件集合**覆盖** `unified_layer_poc/**` + `run_poc.py` + `e2e/**`（防单文件路径 / `rglob` 真空绿）；`test_single_impl.py` 的**纯增量**扩展已覆盖 `e2e/**` 与 `run_poc.py` 且其既有断言行**未动**；测试源码**不含字面 `"UL7"`**；EG1–EG10 **未各写一份 AST walker**（复用既有检查器 + mutant 参数表）。
- [ ] **AC-B3（默认路径不触网 + 离线 stub 真跑，映射 AC-L3）**：无凭据且未设 `--live` 时 `pytest poc/unified-layer-stack/tests -q` rc=0；运行时探针断言 `e2e` **不进** `sys.modules`、socket 连接数 = 0；**另**以本地 `127.0.0.1` stub + **不 mock** 的真实 `provider.py` + 真实三臂编排入口**完整跑一轮**（正常可判 / 非 JSON 文本 / 超时无响应字节 / 401 / 429 / `tool_calls` / hypothesis 提议响应），**强制**覆写 `ULS_E2E_LLM_ENDPOINT` 为 loopback 并清空其余 `ULS_E2E_LLM_*`（**覆盖所有离线入口**，含 `--live` 用例）；stub 捕获的各臂请求体 K2 集合**严格等于**该臂授权集合（`baseline` 0 KB/world、`kb_constrained` 仅 KB、`world_assisted` 仅 world），跨臂读取尝试 = 0、缓存命中 = 0 由**网关台账**实算；**429 双态断言**：收到 429 的样本 `attempted_samples` + 1 且 `failure_class="rate_limited"`，熔断后未发起的样本计入 `not_run_samples`；**非 JSON 文本场景**由 change-A 接纳器判 `unparseable_response`（**provider 不得返回该类**）。⚠️ **前置**：以 change-A 已交付为前提；未交付时本条结论 `not_verified`。
- [ ] **AC-B4（prompt 钉版本链，映射 AC-L4）**：`prompts/manifest.json` + `prompts/versions.lock.json` 齐备且 `validate_lockfile` 通过；调用顺序为 `load_kernel_manifest()`/`kernel_block_text()` → `load_manifest` → `validate_lockfile` → `resolve_scenario_for_call` → `load_template_blocks(prompts_root, entry)` → `render_prompt`；钉 `retired` 版本**必拒载**；manifest **场景 id 集合精确等于**「三角色正式场景 + hypothesis 场景」（**断言集合相等，不多不少**）；报告 `prompt_ref` 哈希与实际制品字节复算一致；导入阶段无 `ModuleNotFoundError`（`compiler/` 引导按 §8.2.1 唯一允许式）；**渲染器落在 `e2e/provider.py` 内**（不另开文件）。
- [ ] **AC-B5（输入差分、配对 fixture 与 gold 防泄漏，映射 AC-L5）**：三臂种子输入与需求快照哈希**逐字节相等**；各臂候选图**允许不同**；配对关系由 fixture **显式字段**声明（键名固定 `rule_id` ↔ `kb_claim_id` ↔ `world_ref`）且共享规则对 / KB 独有 / world 独有或冲突**各 ≥1 条**；`fixtures/live/` **至少 1 个 `case_id`**（空目录 ⇒ 判不通过）；`RuleBinding` 过 `validate_rule_binding`、世界记录过 schema；**`input_hashes` 各条目的 `path` 解析后均不等于 `tests/fixtures/matrices/fixed_responses.json`**；**gold 金丝雀哨兵串不出现在** K2 快照 / 任何请求体 / `rendered_context_refs` / 报告正文；**臂名匿名性**：三臂 `meta_vars` **逐键相等**且**值不含** `baseline`/`kb_constrained`/`world_assisted` 字样，`run_id`/`instance` 不含独立 `kb`/`world` 词且**同轮三臂同一标识**；**EG8 同名/同字节检查覆盖 `fixtures/live/**`**。
- [ ] **AC-B6（报告 schema 与计数恒等式，映射 AC-L6）**：`live-e2e-report.json` 通过**封闭** schema 校验（未声明键被拒；**用仓内既有 `jsonschema` `Draft202012Validator` + `additionalProperties: false`**，不新造框架）；必含契约 §4.1 全部键与类型（含 `live_call_attempted`、`skip_reason` 条件必填、`incorrect_count`、`attempt_status`、`calls[]` 元素封闭键、`hypothesis_draft` 臂专属条件键 `proposal_events`/`proposal_verdict`/`handoff_publishable`，**其余三臂出现即拒**）；**常量/条件字段逐项断言**：`schema_version=="live-e2e-report/1"`、`layer=="live_llm"`、`replay_mode=="non_deterministic_model"`、`s7_release=="not_evaluated"`（字符串）、`not_claiming_semantic_superiority is True`、`live_backend_wired is True`（**含 skipped 报告**）、`protocol_completed == (status=="completed")`、非 skipped 时 `skip_reason is null`、`known_residuals` **不含**未接线字样、`semantic_blind_spots` 与 `matrices.py:61-66` 四项**列表精确相等**；**`observed_model=="unverified"` 分支**：**不**触发 `model_drift_detected=true`、`status` **不**因此降级、必须记原因；**子对象形状**：每个指标 = `{numerator, denominator, value}`；分布对象 = 实际出现键的升序整数计数映射；`failed_samples[]` 元素 = `{call_id, failure_class, reason}`（不重复存哈希）；`input_hashes` = 角色 → `{path, sha256}`；`limits` = `{max_calls, max_wall_s, per_call_timeout_s, max_cost_minor}`；**§4.2 恒等式逐条成立**（`attempted+not_run==planned`、`llm_calls_made>=attempted`、`judged==correct_gold+incorrect_count`、`judged<=attempted`、`correct_gold<=judged`、`correct_published<=correct_gold`、`published<=attempted`、`failed<=attempted`、`len(failed_samples)<=attempted`、`arms.<arm>.llm_calls_made==len(过滤本臂 calls)`）；计数**全整数**；`status=="skipped"` ⇒ 各臂 `attempted_samples` 与**其余结果计数**全 0、`not_run_samples == planned_samples`（`planned_samples` **保留协议预注册值**）且 `attempt_status=="not_attempted"`；**路径基准例外**：`calls[]` 与 `release_result` 的路径以 `work_dir` 为基准。
- [ ] **AC-B7（指标代数与 9 项指标，映射 AC-L7）**：指标全落 `arms.<arm>.metrics` 且各带 `{numerator, denominator, value}`；数值型比值与分子分母之差 < 1e-12；**分母为 0 ⇒ `"undefined"`**，**分子为 0 且分母 > 0 ⇒ `0.0`**；臂级 `cpc` 分子**只含本臂** `calls[]` 成本（不含他臂、不含演示）；`cost.complete==false` ⇒ 该臂 `cpc=="undefined"`；ADR-005:115 全部 **9 项**指标齐备，且其「分子/分母/聚合方式」三列引用的**原始输入字段均能在契约 §2.2 DTO 或 §4 schema 找到已声明**（允许按 §5.2/§5.4 明示公式由已声明原始字段派生的布尔/汇总值，如 `usage_log_receipts_complete`、UL2 的 `passed`；**无悬空引用**）；**UL2 判定由唯一 `evaluate_predicate("UL2", …)` 得出**（**spy 断言**证明，未在 `e2e/` 重写 UL2 或以新名字实现等价逻辑）；`semantic_rubric` 未提供时为 `"not_evaluated"` 且**不进入**前两者；`semantic_blind_spots` 与**唯一常量表精确相等**。
- [ ] **AC-B8（失败语义与存证，映射 AC-L8）**：失败分类**恰为 11 项**且未知值使 schema 失败；**归属切分**：provider 只产 9 类（传输/协议），`unparseable_response`/`invalid_response_shape` 由 change-A 接纳器产出（provider 返回后两类 ⇒ 端口违约 rc=1）；缺凭据 ⇒ `status="skipped"`（rc=4）+ `skip_reason` **列出全部**缺失变量 + `live_call_attempted=false`；**系统性/整轮**失败（首个样本的认证失败 / endpoint 不可达 / 整轮不可用）⇒ `status="failed"`（rc=6）；**已判定成功过至少一个样本后**的单样本 401/不可达 ⇒ 记该样本 `error`（**不**升级整轮）；预算/限流致部分未跑（含预检预算为 0 ⇒ 0 次尝试）⇒ `status="partial"`（rc=5）+ `not_run_samples` 显式；已观测模型漂移 ⇒ `status="partial"` + `model_drift_detected=true`；上下文超长 ⇒ `context_length_exceeded` 且**不**截断重试；**429 双态**：收到 429 ⇒ 该样本 `attempted` + `rate_limited`；熔断未发起 ⇒ `not_run`；每个失败样本 `request_path` 存在且 `response_raw_path` 可 `null`（**不需伪造**）+ `error_record_path` 存在且内容**脱敏**；篡改已落盘字节 ⇒ sha256 复算抓红。
- [ ] **AC-B9（CLI 与退出码，映射 AC-L9）**：`--scenario live-arms --live --out compiler/runs/unified-layer-poc` 走通；**`--out` 解析后不等于该目录 ⇒ 拒绝**（rc=2），**解析基准 = 仓库根**，**相对路径 / symlink 变体 / 从子目录 cwd 调用**三者解析到同一绝对路径；父目录不存在则创建、已存在不报错；**仅当** `<out>/<run_id>` 已存在时拒绝（rc=2，且可用 `--run-id` 确定性构造碰撞），**旧字节不变**；**`--run-id` 含路径穿越字符 ⇒ rc=2**（不得越出 `<out>`）；**组合矩阵**：`live-arms` 不带 `--live` ⇒ `skipped` 报告（`skip_reason="live_not_requested"`）+ rc=4 且**报告落盘**；`--live` 搭配非 `live-arms` 场景 ⇒ rc=2；**rc 优先级** = rc=2 先判、否则 skip（4）、否则跑（0/5/6）；四态 rc **互不相同**（0/4/5/6）；`RDDF_LIVE` **不被读取**；报告路径固定 `<out>/<run_id>/live-e2e-report.json`；`Outcome` 含四个 `LIVE_*`；**任何代码路径不得**借 `PUBLISHED` 表达 skip/fail。
- [ ] **AC-B10（两层隔离三组断言，映射 AC-L10）**：①live 前后**独立沙箱**（**子进程** + 临时 out + 指定的第一层重算命令）重算第一层，`gate_decision_hash` 与排除 `{telemetry, envelope_hash}` 的 envelope 哈希**一致**；②`gate.py`/`assess.py`/`rules.py`/`ul.py` 相对 **D1 基准** **零 diff** 且 `GatePolicy` 签名不变；③向 Gate/矩阵 handler 注入 live 报告路径/字段 ⇒ 被拒或零影响。
- [ ] **AC-B11（凭据前缀与脱敏，映射 AC-L11）**：`e2e/` 内无以 `E2E_LLM_` **开头**的 env 键字面量（AST 判定）；同时设置 `E2E_LLM_*` 与 `ULS_E2E_LLM_*` 时**只后者生效**；哨兵 API key 与 endpoint query token 跑完后不出现在任何产物及 stdout/stderr；sha256 计算的是**脱敏后**字节。
- [ ] **AC-B12（预算、产物边界与回执来源，映射 AC-L12）**：stub 端点收到请求数 ≤ `limits.max_calls`（超限请求**未抵达**）；**`limits` 报告值 == `config/` 预注册值**（逐项相等）；产物全落 `compiler/runs/unified-layer-poc/<run_id>/` 且 `git check-ignore` 命中、`git ls-files` 不含；**所有 `Store` 实例的 root 均解析在 `<live_run_dir>/work/store` 之内**且 `<live_run_dir>` 之外的目录字节哈希在 live 前后不变；`examples/`/`compiler/`（除白名单）/`workflow-transformer/` 零写入；`official/`/`staging/`/`release/`/`quarantine/` **仅**出现在 `<live_run_dir>/work/` 内；**运行代码不写 `.rddf/`**（只生成 `<live_run_dir>/receipt.json`）；**回执结构**：`receipt.json` 键封闭（`{schema_version, calls[], metrics_summary}`）、`calls[]` 元素 = `{call_id, request_sha256, response_raw_sha256, prompt_hash, context_hash}`、与报告 `calls[]` **逐条一一对账**、**不含任何 prompt/response 正文**。
- [ ] **AC-B13（判据自测样例，映射 AC-L13）**：契约 §9 的 **T1–T16** 全部按期望结论通过，且**逐项挂到对应 AC**：T1 → AC-B6/B7/B8（**只调用消费报告的纯校验函数**并断言**实跑判定函数** `e2e/report.py::evaluate_live_acceptance` 输出 `not_verified`；**T1 不引用本 AC 自身**，避免循环自证）；T2/T3 → AC-B7（`0.0` 而非 `undefined`）；T4 → AC-B6（`correct_published ≤ correct_gold`）；T5 → AC-B8（`response_raw_path==null` + `error_record_path` 必填；篡改抓红）；T6 → AC-B12（超预算请求未抵达）；T7 → AC-B2（10 组 mutant 逐个报码 + 既有 9 条仍全绿）；T8 → AC-B3（已 export 真凭据的 shell 下全离线通过、只连 loopback、源码不含字面 `"UL7"`）；T9 → AC-B6（`attempted=1`/`llm_calls_made=2`）；T10 → AC-B7（臂级 `cpc` 分子只含本臂）；T11 → AC-B7（`judged=0` ⇒ `gold_accuracy=="undefined"` 而 `publish_rate==0.0`）+ AC-B14（实跑 AC-R1 判不通过）；T12 → AC-B15（§8.6 第一层产物隔离）；T13 → AC-B2（§8.2.1 白名单不误伤 + 白名单外 `sys.path` 写入判红）；T14 → AC-B7（9 项指标原始输入字段**无悬空引用**）；T15 → AC-B3（各臂 K2 集合严格相等 + 跨臂读取/缓存 = 0）；T16 → AC-B3（hypothesis 提议 ⇒ UL1 可算 + 无 `release/`）。
- [ ] **AC-B14（第一层产物隔离 · §8.6，本 change 自有）**：扫各 `*-results.json`（`poc/unified-layer-stack/reports/**`）的**顶层键**与正文中的**路径子串**：**禁键** 17 项（`protocol_completed`/`live_call_attempted`/`model_drift_detected`/`not_claiming_semantic_superiority`/`correct_gold`/`correct_published`/`failed_samples`/`gold_accuracy`/`cpc`/`publish_rate`/`hard_rule_violation_rate`/`citation_closure_rate`/`grade_distribution`/`block_reason_distribution`/`semantic_rubric`/`cost`/`limits`）**交集为空**；**`replay_mode` 不是禁键**——若第一层产物含该键，其值 **≠ `"non_deterministic_model"`**（第一层应为 `"fixed_response"`）；**路径子串**引用 `reports/live`、`compiler/runs/unified-layer-poc`、`e2e/`、`live-e2e-report.json` 的命中数为 0；**不得**为过此断言去改 `matrices.py`。
- [ ] **AC-B15（反 slop 与诚实性 · 本 change 自有）**：①**不造第二套 schema 校验框架**——用仓内既有 `jsonschema` + `additionalProperties: false`（断言 `e2e/` 内**不出现**自写的 schema 校验实现，EG3 符号级 + mutant 覆盖）；②**不重写 UL2/规则聚合**——`e2e/` 直接消费 DTO 并调**唯一** `evaluate_predicate("UL2", …)`（**spy 断言**）；③**不造通用实验框架**——`e2e/` 内**不出现**场景 DSL / 插件注册 / 臂配置驱动（断言臂集合恰为 `baseline`/`kb_constrained`/`world_assisted`/`hypothesis_draft` 四项且场景集合固定）；④**provider 保持最小**——单协议、单 JSON 请求体、无 `tools` 键、无连接池/无异步/无通用请求层/无内置重试器（重试按 D15 走 `config/` 协议配置）；⑤**`config/` 是协议数值唯一真源**——`e2e/protocol.md` **不出现**数值（重复次数/预算/单价/超时等），只做指针（断言 `protocol.md` 与 `config/` 数值**不重复**：任一数值在两处同时出现即判不通过）；⑥**「没跑」≠「跑通」可机判**——`status`/`protocol_completed`/`live_call_attempted`/`known_residuals` 强制字段齐备，缺凭据时结论**只能** `not_verified`（AC-B6 已覆盖）。

### L-实跑能力验收 AC（opt-in，需凭据；**不入**提交门禁）

- [ ] **AC-R1（真有一次完整运行且有可判候选）**：`status == "completed"`、`protocol_completed == true`、`live_call_attempted == true`、`attempted_samples == planned_samples > 0`、`llm_calls_made > 0`，且**三个正式干净臂**（`baseline`/`kb_constrained`/`world_assisted`，**不含** `hypothesis_draft`）各臂 `judged_samples > 0`（`judged_samples == 0` ⇒ **判不通过**）；缺凭据时本组结论**只能** `not_verified`。
- [ ] **AC-R2（预注册值只对 `planned_samples` 核对；断言不取自被测实现）**：`config/` 预注册 `planned_samples`（本 change 定案 = `1`，= `len(available_cases())`，见 D3⑧）；测试**以硬编码期望常量**（`1`）核对报告值（**不得**从实现自己的 `config/` 读出 expected 再与报告比较 ⇒ 消除自指恒真）；三臂的 `planned_samples` 与该常量**逐项相等**；其余计数（`attempted_samples`/`judged_samples`/…）**只做加和对账**（§4.2 恒等式），**不做**预注册等值断言；`limits` 报告值与 `config/` 预注册值逐项相等。
- [ ] **AC-R3（演示分支断言）**：hypothesis 分支由真实提议响应算出 `arms.hypothesis_draft.proposal_events` 并调 `pollution_verdict`/UL1，结果落 `arms.hypothesis_draft.proposal_verdict` ⇒ 断言 `proposal_verdict.T ≠ ∅`、`proposal_verdict.branch_kind == "hypothesis_draft"`、`handoff_publishable == false`、**无** `release/`；其成本与三臂**分栏另计**。
- [ ] **AC-R4（指标可复算）**：三臂全部比值指标可由报告内分子/分母复算（< 1e-12）；**分母为 0 时 `"undefined"` 合法**，非 0 时分母指标须为数值；`published` 判定谓词**逐条可核**（`handoff_publishable` ∧ post-materialization 一致 ∧ usage receipts 实算 ∧ 原生链 rc 全 0 ∧ `release/handoff.json` 存在 ∧ `loop_stop_reason` 正确 ∧ 两个 post-release 检查为 true）。
- [ ] **AC-R5（成本完整）**：`cost.complete == true` 且 `currency` 为 `config/` 预注册币种；金额为整数最小货币单位；臂级 `cost.total_minor` == 该臂 `calls[]` 之和；顶层 `cost.total_minor` == 全部 `calls[]` 之和且 `includes_demo` 标明口径；失败调用成本已计入分子。
- [ ] **AC-R6（回执入治理留痕·两步）**：①运行**只**在 `<live_run_dir>/receipt.json` 生成规范 JSON 回执（含每次调用的 `request_sha256`/`response_raw_sha256`/`prompt_hash`/`context_hash` + 指标摘要，**不含任何 prompt/response 正文**）；②**验收步骤**把该回执内容写入本 change 的 `.rddf/reviews/<change>.md` 标记附录块；断言附录块解析后**等于** `receipt.json` 且不含正文字段；`git ls-files` 不含 raw 路径。

## metis 结论（1 轮，2026-12-29）

> metis 输出为**材料**非判据；以下为已折进本稿的要点（P0 11 条 → D3/D8/D9/D10/D12/D13/D14 + AC 补强；P1 9 条 → D4/D7/D12/D13 + AC 补强；P2 5 条 → D10/D13 + AC 补强；AI slop 6 条 → D16 + AC-B15）。
> **批准状态**：planner Gate G1 已于 **2026-12-29** 批准本稿（用户明示「继续」推进 change-B 立项）⇒ 本稿 + D1–D17 固定输入 + AC-B1–AC-B15 / AC-R1–AC-R6 为本 change 的**封闭实施合同**；实施方不得自行另选（需改 ADR-006 判定式者属 `design_drift`，按 `rddf feedback add --kind ac-fail` 停手上报）。

- **隐藏意图**：①**完成标志 = change-A 交付后，change-B 不必阅读 driver 源码、只依据契约就能实现 `e2e/provider.py` 并直接消费 DTO** ⇒ 补 AC-B14/AC-B15 与「契约自足」AC；②**诚实性优先于覆盖率** —— 「跑通」与「未运行」必须可程序判断分开，任何 rc=0 或「文件存在」都不算通过（契约 §1 硬约束）⇒ AC-B6 逐条列出 §4.2 恒等式与常量字段断言（不写「全部恒等式」）；③**第一层证据链字节零扰动优先于补齐第二层** ⇒ 补 AC-B14（§8.6 禁键 + `replay_mode` 取值 + 路径子串）；④**真实凭据与网络绝不进提交门禁**，且「已 export 真凭据的 shell 下仍零外连」是隐性硬需求 ⇒ AC-B3 覆写手段扩展到**所有离线入口**；⑤**治理留痕最小**（只留 receipt 哈希）⇒ AC-B12 补回执结构断言。
- **歧义（已钉）**：D8「未尝试 ⇒ skipped」与契约 §4.4 第 3 条冲突 ⇒ 改「缺凭据/未启用 ⇒ skipped」+ 补「预检预算为 0 ⇒ `partial`(rc=5)、0 次尝试」；EG5 与「`e2e/provider.py` 唯一网络点」互斥 ⇒ 钉「仅 `provider.py` 豁免」（D12③）；`work_dir`/`store_root` 布局不定 ⇒ 钉精确布局（D3⑤）；`model_port` 侧职责缺失 ⇒ 钉签名/11 键 `call_meta`/20 键返回 + 渲染归属 provider（D3③④）；9 类 vs 11 类归属切分未钉 ⇒ 钉 provider 只产 9 类（D9①）；`live-arms`×`--live` 四组合未定 ⇒ 钉组合矩阵 + rc 优先级（D8④）；`--out` 解析基准未钉 ⇒ 钉「基准 = 仓库根」（D13①）；报告子对象形状未定义 ⇒ 钉 `metrics`/`failed_samples`/`input_hashes`/`limits`/统计对象形状（D7⑤、D10⑤）；「退役 `live_report.py`」动作未定义 ⇒ 钉「**删除文件**」+ `scan_hash` 非 golden 的说明（D2）；AC-R2 自指假绿 ⇒ 钉「以硬编码期望常量核对」（AC-R2）。
- **AI slop 风险（已折进 D16/AC-B15）**：自造 schema 校验框架 → 复用仓内 `jsonschema` + `additionalProperties: false`；provider 越做越重 → 钉「单协议最小」+ 重试走 `config/` 协议；为 EG1–EG10 各写一份 AST walker → 钉「复用 + 参数化，新增仅 3–4 检查器 + mutant 参数表」；`protocol.md`/`config/` 双真源 → 钉「`config/` 唯一真源，`protocol.md` 只做指针」；`e2e/` 内重造 UL2/规则聚合 → 钉「调唯一 `evaluate_predicate` + spy 断言」；造通用实验框架（DSL/插件注册/臂配置） → 钉「固定 3 臂 + 1 演示分支 + 固定场景列表」。
- **P0 缺失 AC（已补）**：端口契约面（D3③ + AC-B3）；`live-arms` 不带 `--live` ⇒ skipped 报告落盘（AC-B9）；系统性 vs 单样本阈值（AC-B8）；429 双态（AC-B3/AC-B8）；报告常量字段与子形状（AC-B6）；§8.6 第一层产物隔离（AC-B14）；臂名匿名性（AC-B5）；`fixtures/live` 非空与配对键名（AC-B5）；回执结构（AC-B12）；独立沙箱重算口径与 Store 根探针（AC-B10/AC-B12）；`--run-id` 穿越 ⇒ rc=2、原子写不覆写（AC-B9）；`limits` == `config/`（AC-B12）；`manifest` 场景集合精确相等（AC-B4）；EG 扫描覆盖断言（AC-B2）；T1 判定函数落点（AC-B13）。
- **P1 缺失 AC（已补）**：`meta_vars` 匿名性（AC-B5）；§4.2 恒等式逐条 + 常量字段（AC-B6）；`observed_model=="unverified"` 分支（AC-B6）；重试策略（D15）；报告原子写/不覆写（AC-B9）；`receipt.json` 离线结构（AC-B12）；`fixtures/live` 配对字段键名（AC-B5/D4②）。
- **P2（已折进 D10/D13 + AC）**：`calls[]`/`release_result` 路径基准 = `work_dir`（D10⑧）；`--out` 相对路径/symlink/子目录 cwd（AC-B9）；`content` 与 `tool_calls` 并存优先级 + `empty_response` 判据（D9⑧）；分布对象键序/是否含 0 值（D7⑥）；`protocol.md` 与 `config/` 关系（D16⑥）。

## 复审处置（metis → 草稿）

| metis 条目 | 处置 | 落点 |
|---|---|---|
| P0-1 D8「未尝试 ⇒ skipped」与 §4.4 第 3 条冲突 | **采纳**（改写） | D8①；AC-B6/AC-B8 |
| P0-2 EG5 与 `provider.py` 唯一网络点互斥 | **采纳**（钉文件级例外） | D12③；AC-B2 |
| P0-3 `work_dir`/`store_root` 布局不一致 | **采纳**（钉精确布局 + 每次调用前断言） | D3⑤；AC-B12 |
| P0-4 `model_port` 侧职责缺失（签名/返回键/渲染归属） | **采纳**（订正：返回为 **20** 键、`call_meta` **11** 键） | D3②③④；AC-B3 |
| P0-5 9 类 / 11 类失败分类切分未钉 | **采纳** | D9①②；AC-B3/AC-B8 |
| P0-6 `live-arms` × `--live` 四组合未定 + rc 优先级 | **采纳** | D8④⑤；AC-B9 |
| P0-7 `--out` 解析基准未钉 | **采纳**（基准 = 仓库根 + 三变体） | D13①；AC-B9 |
| P0-8 报告子对象形状未定义 | **采纳** | D7⑤⑥、D10⑤；AC-B6/AC-B7 |
| P0-9 系统性/整轮失败 vs 单样本偶发阈值 | **采纳**（钉「首样本 vs 已判定成功后」判据 + 重试次数落协议） | D9③；AC-B8 |
| P0-10 429 双态边界 | **采纳** | D9④；AC-B3/AC-B8 |
| P0-11 「退役 `live_report.py`」动作未定义 | **采纳**（钉「**删除文件**」+ `scan_hash` 非 golden 的影响说明 + `run_poc.py:58` import 去向） | D2；AC-B1 |
| P1-12 `meta_vars` 匿名性与三臂一致性 | **采纳** | D4⑦；AC-B5 |
| P1-13 **事实校正**：契约真源已是 `b50e22e` 勘误版；`ADR-002` 的 Extends 行已在 `72faba7` 落地 | **采纳**（两处事实校正） | D1、D2（不再要求 architect 追加 Extends）、D14②③（改登记为 architect 交接项） |
| P1-14 §8.6 第一层隔离 AC 缺失；EG8 同字节检查未覆盖 `fixtures/live/**` | **采纳** | D12⑧；AC-B14、AC-B5 |
| P1-15 §4.2 恒等式未逐条列举；常量字段断言缺失；`observed_model=="unverified"` 分支缺失 | **采纳** | D10③⑤⑥⑦；AC-B6 |
| P1-16 `receipt.json` 离线结构 AC 缺失 | **采纳** | D13⑥；AC-B12 |
| P1-17 T1 判定函数落点未钉；`manifest` 场景集合只写「覆盖」；AC-B13 未逐项挂 | **采纳** | D5③；AC-B4、AC-B13 |
| P1-18 `fixtures/live` 非空与配对字段键名缺失 | **采纳** | D4②③；AC-B5 |
| P1-19 独立沙箱重算口径与外部持久 Store 根探针缺失 | **采纳** | D11①②；AC-B10/AC-B12 |
| P1-20 重试策略缺失；报告原子写/不覆写断言缺失 | **采纳** | D15、D13④；AC-B9 |
| P2-21 `calls[]`/`release_result` 路径基准例外 | **采纳** | D10⑧；AC-B6 |
| P2-22 `--out` 相对路径/symlink 变体与子目录 cwd 用例 | **采纳** | D13①；AC-B9 |
| P2-23 `content` 与 `tool_calls` 并存优先级；`empty_response` 判据 | **采纳** | D9⑧；关键场景 |
| P2-24 分布对象键序/是否含 0 值 | **采纳** | D7⑥；AC-B6 |
| P2-25 `protocol.md` 与 `config/` 双真源 | **采纳** | D16⑥；AC-B15⑤ |
| slop-1 自造 schema 校验框架 | **采纳** | D10①、D16①；AC-B15① |
| slop-2 provider 越做越重 | **采纳** | D15、D16④；AC-B15④ |
| slop-3 为 EG1–EG10 各写 AST walker | **采纳** | D12⑤；AC-B2 |
| slop-4 `protocol.md`/`config()` 三处重复记录协议数值 | **采纳** | D16⑥；AC-B15⑤ |
| slop-5 `e2e/` 内重造 UL2/规则聚合 | **采纳** | D7②；AC-B7、AC-B15② |
| slop-6 造通用实验框架（DSL/插件注册/臂配置） | **采纳** | D16③；AC-B15③ |
| 隐藏意图 ① 契约自足（不读 driver 源码即可实现） | **采纳** | AC-B14/AC-B15；Why 段 |
| 隐藏意图 ② 诚实性优先（不可判 AC 改可判） | **采纳** | AC-B6/AC-B7/AC-B13 逐条化 |
| 隐藏意图 ③ 第一层证据链字节零扰动 | **采纳** | AC-B14 |
| 隐藏意图 ④ 真凭据环境零外连 | **采纳** | AC-B3（覆盖所有离线入口） |
| 隐藏意图 ⑤ 治理留痕最小 + 回执可校验 | **采纳** | D13⑥；AC-B12 |
| **Gate G1 批准（2026-12-29，planner）** | **批准**（用户明示「继续」推进 change-B 立项） | 本稿 + D1–D17 + AC-B1–AC-B15 / AC-R1–AC-R6 冻结为实施合同；`openspec/changes/unified-layer-live-e2e-harness/proposal.md` 由本稿逐节抽取生成；`.rddf/improvement-approved.md`「已批准提案」段追加记录；roadmap Change 表 + phase-1 状态同步 |

## Feedback

### feedback-20261229-001

- **source**: rdd-builder
- **kind**: ac-fail
- **created_at**: 2026-12-29T10:02:52+00:00
- **ref_change**: unified-layer-live-e2e-harness
- **resolution**: resolved

#### Body

① kind：ac-fail（design_drift —— 需改已签批的 D3⑤ 固定输入或 driver 契约 §2.8 越界口径，实施方不得自行另选）

② 阻塞点（契约三方不相容，附判定实现与实测）：
- `docs/architecture/knowledge-e2e-orchestration-driver-contract.md:172` —— driver 契约 §2.8：
  `store_root.resolve()` 必须满足 `is_relative_to(work_dir.resolve())` **或**
  `is_relative_to(work_dir.resolve().parent / "store")`（括号注明「后者承载 change-B 的
  `<live_run_dir>/work/store/<sample_key>`」）。
- `docs/architecture/knowledge-e2e-live-contract.md:307-308` —— live-contract §7：
  「**允许且仅允许**在 `<live_run_dir>/work/store` 实例化隔离 `Store`」，探针判据
  「所有 `Store` 实例的 `root` 均**解析在 `<live_run_dir>/work/store` 之内**」。
- `.rddf/improvements/unified-layer-live-e2e-harness.md` §固定输入 **D3⑤**：
  `work_dir = <live_run_dir>/work/<sample_key>`、`store_root = <live_run_dir>/work/store/<sample_key>`，
  且 `sample_key` 形如 `<case_id>/<arm>/r<repeat_idx>`（**含斜杠**）。
- `poc/unified-layer-stack/unified_layer_poc/driver.py:565-573` —— 判定实现。
- 本 change **Task 7**（`e2e/arms.py` 必须定 `work_dir`/`store_root` 布局并调 change-A `run_one_arm`）。

根因：`pathlib.Path.parent` **只去一层**。当 `sample_key` 含斜杠时
`work_dir.parent` = `<live_run_dir>/work/<case_id>/<arm>`，故
`work_dir.parent/"store"` ≠ `<live_run_dir>/work/store` ⇒ D3⑤ 布局被 driver §2.8 判为
`work_dir_escape` 拒绝。实测三布局（逐字复刻 driver 判定）：

  A. D3⑤ 原样（work_dir=<live>/work/<sample_key>，store=<live>/work/store/<sample_key>）
     driver §2.8 允许 = **False**   live §7 = True
  B. store 落在 work_dir 之下（change-A 实际做法：work_dir/"store"）
     driver §2.8 允许 = True   live §7 = **False**
  C. work_dir 单层（<live>/work/<case>-<arm>-r<k>），store=<live>/work/store/<sample_key>
     driver §2.8 允许 = True   live §7 = True
     ⚠️ 但 C 使所有样本共享同一 `work_dir`，而 driver 产物只落在 `work_dir` 下 ⇒ 混样本，不可行。

⇒ 三者无自洽解。change-A 未受 live §7 约束（它不是第二层）⇒ 该冲突在 change-B 首次显现。

③ 需要什么决策（architect/plan 裁决，三选一）：
(a) **改 D3⑤**：`work_dir` 改为 `<live_run_dir>/work/<单层 sample 目录名>`（如
    `<case_id>-<arm>-r<repeat_idx>`），`store_root` 保持 `<live_run_dir>/work/store/<sample_key>`。
    ⇒ 同时满足 driver §2.8（后者）与 live §7；每样本仍独立 `work_dir`；改动面最小（仅 D3⑤ 一行）。
(b) **改 driver 契约 §2.8**：越界规则显式允许 `store_root` 落在 `<live_run_dir>/work/store/**`。
    ⇒ 但判定实现落在 change-A 的 `driver.py`（**不在**本 change 的 D2 白名单内）⇒ 需另案改 change-A。
(c) **改 live-contract §7**：探针口径放宽为 `Store` 实例 root 解析在 `<live_run_dir>/work/**` 之内。
    ⇒ 需 architect 勘误另案；且会放宽「隔离 Store 只能在 `work/store` 内实例化」的收紧意图。
**推荐 (a)**：唯一同时满足两个契约、且不牺牲「每样本独立 work_dir」的改法。

④ 已完成 / 未完成：
- **已完成并提交**：P0 approve / P1 plan（18 Task，TDD 5 步，`.rddf/plans/unified-layer-live-e2e-harness.md`）/ P1.5（mode=worktree, 0 blockers）/ P2 建树（worktree `.rddf/wt/unified-layer-live-e2e-harness`，分支 `openspec/unified-layer-live-e2e-harness`）/ Task 1–5（commit `281559e` 计划订正、`1c88fe8`、`dbe8c31`、`37db135`）。Task 1–5 覆盖：`e2e/` 包骨架（§8.2.1 唯一引导行）、`config/protocol.json`（协议数值唯一真源）、`prompts/` 制品包（场景集合精确相等 + lockfile + 按实际字节复算哈希）、`provider.py`（D5 渲染链 + 9 类失败分类 + 20 键端口 + 脱敏先于落盘 + 预算事前硬闸 + 存证单点写入）、`cases.py`（配对 fixture + 三臂共享种子 + 授权面严格不同 + 臂名匿名 + gold 哨兵不泄漏）。
- **未完成**：Task 6–18（`classify.py` / `arms.py` / `report.py` / `exit_codes.py` / `run_poc.py` 接线 / `live_report.py` 退役 / `test_e2e_guards.py` EG1–EG10 + M1–M10 / `test_single_impl.py` 纯增量 / loopback stub 真跑 / 两层隔离 / `receipt.json` / T1–T16 / AC-B1 边界断言）。**Task 7 因本冲突停住**，Task 8+ 的调用面依赖 `arms.py`。
- 已按「未决状态不留红测试」处理：依赖 `work_dir`/`store_root` 布局的端到端断言（change-A `_validate_inputs` 接受性）**暂时移除**，其余断言保留且全绿；裁决后补回。

⑤ 建议的下一步指令草案：
请 architect（或由 planner 代 D 表修订）裁决 ③ 的 (a)/(b)/(c)，并在裁决落地后回填：
- 若选 (a)：`.rddf/improvements/unified-layer-live-e2e-harness.md` §固定输入 **D3⑤** 的 `work_dir` 一行；
- 若选 (b)：`docs/architecture/knowledge-e2e-orchestration-driver-contract.md` §2.8；
- 若选 (c)：`docs/architecture/knowledge-e2e-live-contract.md` §7。
裁决后 builder 侧只需：按修订口径实现 `e2e/arms.py` 的 `work_dir`/`store_root` 布局，并补回
「change-A 输入校验接受」端到端断言（`driver._validate_inputs`），随后继续 Task 7–18 与 P2.5/P3。

- **resolved_at**: 2026-12-29T12:57:46+00:00
- **resolved_by**: human