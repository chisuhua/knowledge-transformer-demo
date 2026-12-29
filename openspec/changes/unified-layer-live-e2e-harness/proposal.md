# unified-layer-live-e2e-harness

**ac_sharing**: full
**source_improvement**: unified-layer-live-e2e-harness
**siblings**: []

## Why

- **第二层至今是显式登记的空壳**：`run_poc.py:57-60` 的 `--live` 分支写一份报告即返回 `PUBLISHED`（**不进入编排器**）；`unified_layer_poc/live_report.py:64-66` 无论 `RDDF_LIVE=1` 与否都固定 `skipped`、`live_backend_wired: false`；验收报告 `.rddf/reviews/unified-layer-stack-poc-verify.md:83` 已把「AC-15 live 后端未接线」列为已知残留。
- **仓内没有「模型 → 候选图 → 层残差 → `assess` → `GatePolicy` → 原生发布」的驱动**：change-A 正在补这一段；本 change（change-B）负责第二层实验根与其判定口径，**两者互不越权**。
- **第一层名义上的「固定响应注入」实为注入预构造候选图**（`matrices.py` 的 `_load()` 只加载 `kb_view.json` 与 `candidate_graph.json`；`fixed_responses.json` 与 `requirement_snapshot.json` grep 零代码引用）⇒ 第一层证明的是「给定候选图，知识门禁会不会拦」，不是「模型生成的候选，知识门禁会不会拦」。⇒ 第二层的输入差分契约（路线 A）必须**显式**存在，否则对照无意义。
- **「正确」无判定者**：`examples/` 全域不存在任何 gold/rubric/ground-truth 定义；`live_report.py:41` 只有「0 正确 ⇒ undefined、否则写死 `0.0`」的占位。ADR-005:115 要求报的「任务 gold 正确率」与「CPC」是两个**不同**指标 ⇒ 本 change 必须落**确定性**比较器与两套分列指标。
…

> 完整 Why 见 `.rddf/improvements/unified-layer-live-e2e-harness.md`

## What Changes

**In Scope**:

- **第二层实验根** `poc/unified-layer-stack/e2e/`：`__init__.py`（§8.2.1 唯一 `compiler/` 导入引导行）、`provider.py`（单协议最小 LLM 客户端 **+ D5 prompt 渲染链**：唯一网络 import 点、单点写 `request_path`/`raw/`、预算事前硬闸、脱敏、失败分类 9 类）、`arms.py`（三臂 + `hypothesis_draft` 演示分支编排、调 change-A `run_one_arm`）、`cases.py`（case 与 fixture 装载 + **三臂 `seed_input`/`bundle_view`/`protocol` 构造**）、`classify.py`（**确定性** gold 比较器 `compare_to_gold` + 失败分类映射）、`report.py`（报告 schema 构造器，**唯一一份** + `evaluate_live_acceptance` 实跑判定函数）、`protocol.md`（实验协议**指针与说明**，数值真源在 `config/`）、`README.md`。
- **prompt 制品包** `poc/unified-layer-stack/prompts/`：`manifest.json`（覆盖三角色正式场景 + hypothesis 场景，**集合精确相等**）+ `versions.lock.json`（过 `validate_lockfile`）+ 模板块；走 D5 钉版本链。
- **实验协议** `poc/unified-layer-stack/config/`：币种与单价表、预算上限、重复次数、模型参数、rubric 量表 schema、hypothesis `scenario_id@version`、重试策略（D15）、`planned_samples` 预注册值。
- **配对 fixture** `poc/unified-layer-stack/fixtures/live/<case_id>/`：`schema/`（配对知识 fixture + 世界记录，过 D4 校验）+ `gold.json`（按 `(case_id, arm)` 索引 + **唯一哨兵串**）。
- **退出码窄扩展** `unified_layer_poc/exit_codes.py`：新增 `LIVE_COMPLETED`/`LIVE_SKIPPED`/`LIVE_PARTIAL`/`LIVE_FAILED`（0/4/5/6）；**第一层既有映射不变**。
- **CLI 接线** `run_poc.py`：`--live` 分支改为委派 `e2e/`（**仅该分支**允许常量 `importlib.import_module("e2e....")`）、`--scenario` 新增 `live-arms`、`--out` 父目录语义 + `--run-id`；`:18` PoC 根自举**保留**；**不再**借 `PUBLISHED` 表达 skip/fail；`RDDF_LIVE` **不再被读取**。
- **报告退役** `unified_layer_poc/live_report.py`：**删除该文件**（D2）；报告构造器只留 `e2e/report.py` 一份；`matrices.py:61-66` 的 `SEMANTIC_BLIND_SPOTS` **保留**为唯一常量来源。
- **守卫** `tests/test_e2e_guards.py`：EG1–EG10 + 10 组 mutant；`compiler/tests/test_single_impl.py` 纯增量扩展；`tests/test_live_report.py` 改写；`tests/test_cli_contract.py` 随 `--out`/rc 扩展同步（**不改既有断言语义**）。
- **离线 stub 纪律**：本地 `127.0.0.1` HTTP stub server + **不 mock** 的真实 `provider.py` + 真实三臂编排入口**完整跑一轮**（正常可判 / 非 JSON 文本→`unparseable` / 超时无响应字节 / 401 / 429 / 含 `tool_calls` 的响应 / hypothesis 提议响应）；所有用例**强制**把 `ULS_E2E_LLM_ENDPOINT` 覆写为 loopback 并清空其余 `ULS_E2E_LLM_*`（**覆盖所有离线入口**，含 `--live` 用例 ⇒ 已 export 真凭据的机器上仍零外连）；stub 端**捕获的各臂实际请求体**中 K2 条目集合必须**严格等于**该臂授权集合（`baseline` 0 KB/world、`kb_constrained` 仅授权 KB 且无 world、`world_assisted` 仅授权 world 且无 KB）；跨臂读取尝试 / 缓存命中由**网关台账实算**（不采信自报字段）。
- **文档栏**：本 change 实施窗口不改 `docs/adr/**` 与 `docs/architecture/**`（已在 base 提交）；ADR-006/007 的「关联 change」+「AC 映射」回填 = architect 交接项（D14③）。

### 关键场景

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

**Out of Scope**:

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

- 新增 `poc/unified-layer-stack/{e2e,prompts,config,fixtures/live}/` 四个目录 + `tests/test_e2e_*.py`（12 个新测试文件 + `_e2e_fixtures.py`，见 D2）；**删除** `unified_layer_poc/live_report.py`；**不新开顶层目录**（仓库顶层目录集合无新增）。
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

