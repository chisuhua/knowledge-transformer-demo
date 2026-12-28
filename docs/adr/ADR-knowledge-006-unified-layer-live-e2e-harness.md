# ADR-knowledge-006 · Unified Layer PoC 第二层真实模型对照的实验根与验收口径

## 元数据

| 项 | 值 |
|---|---|
| Status | **Proposed**（oracle 4 轮 + critic 2 轮闭合；用户 2026-12-28 批准） |
| Date | 2026-12-28 |
| Author | architect session（本仓库） |
| Parent | `ADR-knowledge-002-unified-layer-poc-architecture`（Draft，§五第 2 条目录清单由本文 **Extends**，不改其正文）、`ADR-knowledge-005-unified-layer-gate-verification`（Draft，§五第二层由本文具体化）、`ADR-design-011-project-layout`（Accepted，**不修改**） |
| 关联 change | **change-B**「真实 LLM 第二层对照」：**待 planner 立项**（立项后回填 change 目录与 AC 映射；当前无对应 change 目录与 improve 草稿，不预占名字）；**前置依赖 change-A**「可运行编排驱动」（未立项，架构决策另立 ADR；本文只固定其**产物契约**） |
| AC 映射 | 待 planner 立项后回填 change AC 编号 |
| 审稿报告 | `.rddf/reviews/ADR-knowledge-006-unified-layer-live-e2e-harness.md`（oracle 4 轮闭合 + critic 1 轮；逐轮裁决与闭合状态见该报告） |
| 机制契约真源 | `docs/architecture/knowledge-e2e-live-contract.md`（第二层接口/字段/枚举/映射表/CLI/守卫/自测样例的**唯一真源**） |
| 用户裁决 | 2026-12-28：①第二层**拆两个 change**（change-A 编排驱动 / change-B 本决策）；②产物**零偏离**落 `compiler/runs/unified-layer-poc/<run_id>/`；③raw 正文不入库，但**最小哈希回执写入治理留痕**；④新增目录为 `poc/unified-layer-stack/e2e/`（不新开顶层目录）；⑤**自带**最小 LLM 客户端，不 import `examples/live_common.py`；⑥凭据用独立前缀 `ULS_E2E_LLM_*`；⑦夹具**只读引用**、不复制字节；⑧**批准**自建 `e2e/provider.py` 作为 ADR-005:113「等价无工具通道」（§三5）；⑨**批准本决策定案**：目录形态（`e2e/` + `prompts/` + `config/` + `fixtures/live/`）、case 源只读引用 `matrices` 配对 fixture 新增落 `fixtures/live/`、运行目录 `compiler/runs/unified-layer-poc/<run_id>/`、验收项 `AC-L1–AC-L13` 与 `AC-R1–AC-R6` |

## 背景与问题

PoC 采用双层验证：第一层是固定响应注入的确定性门禁矩阵（`M0–M12`，证明门禁机制因果），第二层是真实 LLM 编译 E2E 与表现对照（ADR-005 §五第二段）。第二层至今是**显式登记的空壳**：`run_poc.py:57-60` 的 `--live` 分支写一份报告即返回 `PUBLISHED`（**不进入编排器**），`unified_layer_poc/live_report.py:64-66` 无论 `RDDF_LIVE=1` 与否都固定 `skipped`、`live_backend_wired: false`。验收报告 `.rddf/reviews/unified-layer-stack-poc-verify.md:83` 已把「AC-15 live 后端未接线」列为已知残留。

两轮 oracle 审查与 architect 独立核实发现**四项范围级事实**，共同决定了本决策的形态：

1. **仓内没有「模型 → 候选图 → 层残差 → `assess` → `GatePolicy` → 原生发布」的驱动**。`orchestrator.py` 的公开符号全是零件（`next_occurrence_slot`/`build_run_envelope`/`pollution_verdict`/`ConflictRegistry`），无编排循环、无 run 入口；`layers.py:193-221` 的 `LayerRunner.run_layer` 消费**预给 delta**，不调模型。
2. **第一层名义上的「固定响应注入」实为注入预构造候选图**：`matrices.py` 的 `_load()` 只加载 `kb_view.json` 与 `candidate_graph.json`；`fixed_responses.json` 与 `requirement_snapshot.json` **grep 零代码引用**。⇒ 第一层证明的是「**给定候选图**，知识门禁会不会拦」，不是「**模型生成的候选**，知识门禁会不会拦」。
3. **「正确」无判定者**：`examples/` 全域**不存在**任何 gold/rubric/ground-truth 定义；`live_report.py:41` 只有「0 正确 ⇒ undefined、否则写死 `0.0`」的占位。ADR-005:115 要求报的「任务 gold 正确率」与「CPC」是两个**不同**指标。
4. **无 prompt 输入来源**：ADR-002 §五第 4 条要求 PoC prompt 包走 `load_manifest` → `validate_lockfile` → `resolve_scenario_for_call` → `render_prompt` 钉版本链（`compiler/kernel/prompt/manifest.py:162/186/230`、`renderer.py:103`），而 §五第 2 条列出的 `prompts/`/`config/`/`fixtures/` **三个目录实际均未落地**。

另有**两处已存在的实施偏离**必须显式处置：产物落点偏离 ADR-002 §五5（要求只落 `compiler/runs/unified-layer-poc/`，实际落 `poc/.../reports/`）；夹具位置偏离 §五2（要求 `fixtures/`，实际落 `tests/fixtures/matrices/`，且知识侧为极简占位：`kb_view.json` 仅 1 条 claim、quote「离线可用」，**不满足** ADR-005:113 的「同一业务语境配对 fixture」）。

风险：若无契约即实施，接线会被写成「支持真实 LLM」，且「缺凭据 ⇒ rc=0 ⇒ 看似通过」会把从未运行的能力包装成已验证的能力——这正是第 1 轮 oracle 的根因（12 条 AC 在 `skipped`/0 次真实调用下可全部平凡通过）。

## 决策

**唯一决策**：Unified Layer Stack PoC 的第二层「真实模型端到端表现对照」**拆为两个 change**——change-A 提供「模型 → 候选图 → 层残差 → `assess` → `GatePolicy` → 原生发布」的**可运行编排驱动**（前置依赖，其架构决策另立 ADR）；change-B（即本决策）在既有 PoC 根内建立**自包含的专用实验根** `poc/unified-layer-stack/e2e/`，冻结输入差分契约、prompt 制品钉版本链、正确性判定口径、失败语义与两层隔离判据，并对该层**补齐** ADR-002 §五第 2 条已声明但未落地的 `prompts/`/`config/`/`fixtures/` 三目录。第二层对门禁**零效力**，与第一层互不冒充。

### 一、change-A / change-B 的边界

| | change-A（前置） | change-B（本决策） |
|---|---|---|
| 交付 | 编排驱动：需求 → 模型 → 候选图 → 层残差 → `assess` → `GatePolicy` → 原生发布；含模型 patch 接纳器与候选期物化 | 第二层实验根 `e2e/`：三臂编排、prompt 制品消费、provider、报告 schema、失败分类、实跑验收 |
| 架构决策 | **另立 ADR**（编号待定）；本文只固定其**产物契约**（机制契约 §2.2：调用形式 + 返回 DTO 字段表） | 本文 |
| 代码落点 | `poc/unified-layer-stack/` 内（具体子目录由 change-A 的 ADR 定，本文不越权决定） | `poc/unified-layer-stack/e2e/`（+ PoC 级 `prompts/`、`config/`、`fixtures/live/`） |

**模型调用关系（写死，防责任重叠）**：change-B 注入 `model_port`（由 `e2e/provider.py` 实现）给 change-A；change-A **只调端口、不自己调模型、不自己落 raw**；`request_path` 与 `raw/` 由 `provider.py` **单点写入**，change-A 只返回引用。

change-B **不得**在 change-A 未交付前宣称第二层可运行；其验收分两层（机制契约 §1），实跑层在 change-A 未就绪时结论只能是 `not_verified`。L-离线组中消费 change-A 产物的条目（AC-L3 的真实三臂编排入口完整跑一轮、AC-L7 的 DTO 字段消费）同样以 change-A 已交付为验收前提，未交付时不得记为 PASS。

### 二、目录形态与边界

```
poc/unified-layer-stack/
  run_poc.py                # 既有唯一入口；--live 分支改为委派 e2e/
  unified_layer_poc/        # 既有实现：保持零网络 import（第一层守卫扫描面内）
  schema/                   # 既有
  tests/                    # 既有离线确定性测试（提交门禁唯一收集面）
  prompts/                  # 补齐 §五2/§五4：PoC prompt 制品包（manifest + versions.lock.json + 模板）
  config/                   # 补齐 §五2：实验协议（币种与单价表、预算、重复次数、模型参数、rubric 量表、hypothesis scenario_id@version）
  fixtures/live/            # 补齐 §五2：第二层配对知识 fixture + 按 (case_id, arm) 索引的 gold（含金丝雀哨兵）
  e2e/                      # 新增：第二层专用实验根
    __init__.py             # 唯一 compiler/ 导入引导行（机制契约 §8.2.1）
    README.md  protocol.md  provider.py  arms.py  cases.py  classify.py  report.py
  reports/                  # 既有（第一层矩阵产物）
```

约束：① 网络 import **只允许** `e2e/provider.py`；② `run_poc.py` 与 `unified_layer_poc/**` 不 import `e2e`（**仅** `--live` 分支允许常量 `importlib.import_module("e2e....")`）；③ `e2e/` 内**无**既有夹具的同名/同字节副本；④ 第一层 9 条 `GUARD_IDS` **不动**；⑤ **不新开顶层目录**。

### 三、输入差分、prompt 制品与调用通道

1. **路线 A（用户裁决）**：三臂共享**处理前种子输入**与**需求哈希**（逐字节相同），各臂**各自产出候选图**（输出图**不**要求相等）。配对关系由 fixture **显式字段**声明（`rule_id` ↔ `kb_claim_id` ↔ `world_ref`），**禁止**文本相似/词面匹配；共享规则对 / KB 独有 / world 独有或冲突**各至少 1 条**；`fixed_responses.json` **不得**进入第二层任何臂。**gold 金丝雀**：每个 `gold.json` 含唯一哨兵串，须断言其不出现在 K2 快照、任何请求体、`rendered_context_refs` 与报告正文（机制契约 §2.3）。
2. **prompt 制品**：走 ADR-002 §五第 4 条四步链（**不使用** `load_runtime_manifest`——其 runtime 根白名单只认 `compiler/domains/*/prompts/`，见 `manifest.py:200-215`）；调用顺序为 `load_kernel_manifest()`/`kernel_block_text()` → `load_manifest` → `validate_lockfile` → `resolve_scenario_for_call` → `load_template_blocks(prompts_root, entry)` → `render_prompt`（`load_template_blocks` 须在拿到 `entry` 之后）。
3. **模型角色白名单**：`D-SPEC`/`D-EVAL`/`D-AUTH` 封闭枚举；`D-WORLD-PROPOSE` 仅出现在层外 side channel。K2 块**含** `rule_bindings`（写死，与 `BundleView` 一致）。
4. **单协议最小客户端**：只实现一种 JSON 协议，请求体**无 `tools`**；响应出现工具调用 ⇒ `unexpected_tool_call` 失败样本（不执行、不判对）。协议字段路径（鉴权头 / `choices[0].message.content` / `tool_calls` / 响应模型 / `usage.*`）写死于机制契约 §6.4。
5. **等价通道报批**：自建 `e2e/provider.py` 作为 ADR-005:113 的「等价无工具通道」**已获用户批准**（2026-12-28；原 `LlmApiBackend` 无 `stream=false`、不查 `tool_calls`、丢 raw、`observe_provider_model()` 返回配置自报值而非响应模型，见 `compiler/kernel/backends/llm_api/adapter.py:39-46,52-66,75-79`；`examples/live_common.call_llm_api` 走 `kernel.runner.run`，违 ADR-002:97）。
6. **凭据与脱敏**：只读 `ULS_E2E_LLM_*`；AST 检查 env 键字面量**以 `E2E_LLM_` 开头即拒**（子串匹配会误判 `ULS_E2E_LLM_*`）；脱敏 **先脱敏 → 后落盘 → 再算 sha256**。

### 四、正确性判定与指标（详见机制契约 §5）

- **判定者**：模型生成候选（change-A 产出），「正确」由**确定性比较器**比 `gold.json` 判定（option **与**期望引用集合**全部**匹配才算 `correct`）；**不用 LLM-as-judge**。
- **两个指标分列**：`gold_accuracy = correct_gold / judged_samples`；`cpc = 同币种总成本 / correct_published`。**`undefined` 仅当分母为 0**；分子为 0 且分母 > 0 ⇒ `0.0`。
- **`correct_gold` / `published` / `correct_published` 三个独立事件**：`published` 的谓词对齐 UL4 重算（含 post-materialization 一致、`usage_log_receipts_complete` 实算、原生链 rc 全 0、`post_release_check_handoff_ok`、`handoff_schema_check_ok`）；`correct_published := published ∧ verdict=="correct"`。
- **成本来源**：`config/` 预注册币种与单价表 + 端点 `usage` 字段，**整数最小货币单位**记账；**臂级 `cpc` 分子只含本臂调用成本**（不含他臂、不含演示分支）；usage 缺失 ⇒ 该臂 `cost.complete=false` ⇒ 该臂 `cpc == "undefined"`。
- **ADR-005:115 全部 9 项指标**逐项落 `arms.<arm>.metrics`（发布率、硬规则违规率〔分母=适用义务数〕、引用闭包率〔按样本级 UL2 布尔汇总，判定由唯一 `evaluate_predicate("UL2", …)` 依 change-A 交接的 `ul2_evidence` 得出〕、档位分布、阻断原因分布〔Gate 与传输失败**分栏**〕、gold 正确率、人工 rubric、CPC、延迟/token/调用次数）。
- **`semantic_rubric`**：**人工**评分文件 + 量表 schema + 盲评；未提供 ⇒ `"not_evaluated"`（**不得**填 0）；**禁止**模型自评填充。

### 五、失败语义与状态枚举（详见机制契约 §4.2–§4.4、§6；两处不一致时以契约为准）

- 顶层 `status ∈ {completed, skipped, partial, failed}`；**优先级**：未尝试 ⇒ `skipped`；**系统性/整轮**失败 ⇒ `failed`（**单样本**偶发 401/不可达**不**升级整轮）；部分未跑 ⇒ `partial`；模型漂移（已观测且不等）⇒ `partial`；全部跑完（**无论对错**）⇒ `completed`。
- **计数全整数**且恒等式写死：`attempted_samples + not_run_samples == planned_samples`；`llm_calls_made >= attempted_samples`（**重试与多角色调用**只增后者）；`judged_samples == correct_gold + incorrect_count`；`arms.<arm>.llm_calls_made == len([c for c in calls if c.arm == 本臂])`。
- **失败分类封闭 11 项**；**存证分离**：请求存证**必有**（`request_path`/`request_sha256`），响应存证**可空**（未收到 ⇒ `null` + 必须有 `error_record_path`，其内容为**脱敏后**错误信息）。
- **预算事前硬闸**：`provider.py` 发请求前扣减，超限**不发起**。
- **上下文超长不截断重试**（截断会破坏三臂输入差分）。

### 六、CLI 与退出码（详见机制契约 §3；两处不一致时以契约为准）

- 唯一形态：`run --scenario live-arms --live --out compiler/runs/unified-layer-poc [--run-id <id>]`；**`--out` 解析后必须等于 `compiler/runs/unified-layer-poc`**（零偏离，ADR-002 §五5）；父目录不存在则创建、已存在不报错；**仅当** `<out>/<run_id>` 已存在时拒绝（rc=2）；`--run-id` 可选以供测试确定性构造碰撞；报告原子写。
- **`RDDF_LIVE` 废弃**（不再被读取），`--live` 是唯一开关；`--scenario` 新增 `live-arms`。
- **status → rc 唯一映射**（第二层四态内互不相同）：`completed`=0 / `skipped`=**4** / `partial`=**5** / `failed`=**6** ⇒ `Outcome` 新增四个 `LIVE_*`；**禁止**借 `PUBLISHED` 表达 skip/fail（rc=0 与「发布成功」不可区分是第 1 轮 BLOCKER 的直接来源）。这是对归档 change **D5 退出码契约的窄扩展**，登记于 §九.1 取代差异表，**不改**归档文件。

### 七、两层隔离与零门禁效力（三组断言，详见机制契约 §7）

① live 前后在**独立沙箱**重算第一层，比对 `gate_decision_hash` 与**明确排除 `{telemetry, envelope_hash}`** 的 envelope 哈希（证明非干扰）；② `gate.py`/`assess.py`/`rules.py`/`ul.py` 相对**立项 base SHA** 零 diff 且 `GatePolicy` 签名不变（证明 Gate 未被开后门）；③ 向 Gate/矩阵 handler **注入** live 报告路径/字段被拒或零影响（反例）。**禁止**用「live 输入喂 Gate 后 `GateDecision` 字节相等」作判据。

**持久 Store 边界（收窄）**：禁止实例化指向**持久/外部权威 Store 根**的 `Store`；**允许且仅允许**在 `<live_run_dir>/work/store` 内实例化隔离 `Store` 用于 `world_usage_log`/提议审计，UL4 的 `usage_log_receipts_complete` 由该 run 内台账**实算**（禁止自报 `true`）。

### 八、产物落点与证据留存（用户裁决：零偏离）

1. **零偏离**：落 `compiler/runs/unified-layer-poc/<run_id>/`（合 ADR-002 §五5 字面；`.gitignore:7` 已覆盖，是 gitignored **数据**目录，不与代码架构混淆）。⇒ **不**收窄 ADR-002 §五5，ADR-002 元数据只需追加**一行**「Extends §五第 2 条：增列 `e2e/`（并落已声明未落地的 `prompts/`/`config/`/`fixtures/`）」。
2. **写入隔离工作区**：允许在 `<live_run_dir>/work/...`（gitignored）内由既有 `execute_release_flow` 写其内部状态目录（`official/`/`staging/`/`draft/`/`release/`/`quarantine/`）——否则「发布率」与「正确发布数」无合法来源；**禁止**写仓库正式目录与外部持久 Store。
3. **最小哈希回执（两步，不得由运行代码写 `.rddf/`）**：①**运行**只生成规范 JSON 回执 `<live_run_dir>/receipt.json`（每次调用的 `request_sha256`/`response_raw_sha256`/`prompt_hash`/`context_hash` + 指标摘要，**不含任何 prompt/response 正文**）；②**验收步骤**把该回执内容写入 change-B 的 `.rddf/reviews/<change>.md` 标记附录块。断言：附录块解析后**等于** `receipt.json` 且不含正文字段；`git ls-files` 不含 raw 路径。

### 九、治理落点与取代关系

1. 归档 `openspec/changes/archive/2026-12-24-unified-layer-stack-poc/proposal.md:104` 的 AC-15 **保持原样**；由 change-B 的 proposal 声明**逐项取代差异表**（机制契约 §3.3）。
2. **不修改** ADR-002/003/004/005 的决策正文；ADR-002 元数据**追加一行** Extends 指针（随本文送审与批准）。
3. **不触碰** `ADR-design-011` §1（Accepted；其未登记 `poc/unified-layer-stack/` 的已知残留触发条件不变）。
4. **不新增 `UL` 编号**、不改谓词真源（`UL6` §3.4 已明确真实模型新鲜采样不适用逐字节重放）——`docs/architecture/unified-layer-poc-predicates.md` 须相对 base SHA **零 diff**（AC-L1 断言）。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| A. 第二层**拆两个 change**（change-A 编排驱动 / change-B 对照），change-B 建于 `poc/unified-layer-stack/e2e/` + 自带单协议客户端 + 独立凭据前缀 + 补齐 `prompts/`/`config/`/`fixtures/` | **采纳**（用户裁决） | 唯一能让「驱动」「网络能力」「凭据」「pytest 收集」「守卫扫描面」五者同时隔离的形态；`prompts/`/`config/`/`fixtures/` 是 ADR-002 §五2 已声明、只是未落地的目录，补齐不构成新开治理面 |
| B'. **复用** `examples/` 的 live harness / 夹具 / `E2E_LLM_*` 凭据 | 否决 | `examples/` 是 PoC 的边界零 diff 目录（`test_guards.py:43-45`）；其 harness 驱动的是老编排器；共用凭据前缀会让两套流程看起来可互换；`examples/` 内无 gold 判定可复用 |
| B''. **复用内核 `LlmApiBackend` 或 `examples/live_common.call_llm_api`** | 否决（原样复用） | 前者无 `stream=false`、不查 `tool_calls`、丢 raw、model 取配置自报值；后者走 `kernel.runner.run`，违 ADR-002:97。⇒ 自建窄客户端成立，按 §三5 作**等价无工具通道**报批（用户 2026-12-28 已批准） |
| C. 在既有 `run_poc.py --live` 分支内就地接线，不新增目录 | 否决 | 会继承空壳语义；真实客户端进入守卫扫描面与网络黑名单的冲突区；skip/fail 无法与 rc=0 分离 |
| D. 新建顶层 `poc/live-e2e/` | 否决 | 新开顶层目录会再开一个「目录清单未登记」的口子（ADR-design-011 §1 未登记 `poc/unified-layer-stack/` 已是已知残留） |
| E. 用 LLM-as-judge 判定「正确」 | 否决 | 引入第三个不确定性源，`gold_accuracy`/`cpc` 不可复算，与「诚实委派」「不夸大语义证明」纪律冲突 |
| F. 扩第一层 `GUARD_IDS` 到 10 条并扩 `_runtime_files` 扫描面 | 否决 | 改动归档 AC-1 的「9 条必备」基线；且 `provider.py` 进扫描面会被第 9 条守卫判红并改变 `scan_hash` 口径 |
| G. 产物落 `poc/.../reports/live/`（窄偏离） | 否决（用户裁决） | 与 ADR-002 §五5 字面偏离；`compiler/runs/` 本就是 gitignored **数据**目录，落该处不与代码架构混淆，且**零偏离**免去例外登记 |
| H. 真实轨迹全不入库（不留任何仓内证据） | 否决（用户裁决） | `examples/knowledge-e2e` 的既有设计是 `--promote-evidence`（raw 留 `runs/`、精选文件 + `raw_manifest` promote 入 evidence），非「一律不入库」；无回执则实跑永不构成仓内能力证据 |
| I. 用「live 输入喂 Gate 后 `GateDecision` 字节相等」证明隔离 | 否决 | 输入不同则判定本应不同；该断言要么恒假、要么逼实现忽略模型输入 |
| J. 本轮实现 ADR-005:116 的可选 P1 placebo 臂 | 否决（本轮不做） | 归因加强留后续独立 change；本轮只做「表现对照」，明确不宣称严格因果提升 |

## 后果 / 代价

**正面**：第二层从「显式空壳」变为有输入契约、判定口径、失败语义、隔离判据的可运行通道；「跑通」与「没跑」在产物层可机判分离；验收分「离线契约 AC」与「实跑能力验收 AC」两层，**杜绝 skipped 全绿**；目录形态一次定死并补齐 ADR-002 §五2 三个已声明目录，PoC 自包含性成立且不触碰 ADR-design-011；真实轨迹的最小回执入治理留痕，证据可复核而不把模型输出带进 git。

**负面**：需两个 change 才闭环（change-A 未就绪时 change-B 只能出 `not_verified`）；需新造 prompt 制品包、实验协议、配对 fixture 与确定性比较器，工作量远大于「把 `--live` 接上」；真实模型天然产生失败样本与不可复算差异，维护「失败分类 + 计数恒等式 + 脱敏」三套约束有持续成本；第一层与第二层夹具短期内分居两处（靠输入哈希断言兜漂移）；`cpc` 口径是「成本/正确数」与直觉相反，易被误读。

**风险与缓解**：把空壳包装成能力 ⇒ `status`/`protocol_completed`/`live_backend_wired`/`known_residuals` 强制字段 + 实跑层缺凭据只能记 `not_verified`；两层互相冒充 ⇒ `fixed_responses.json` 禁入第二层 + 三组隔离断言 + 第一层产物禁含 live 专有键；**误伤第一层** ⇒ `replay_mode` **不**列为禁键（第一层 `REPLAY` 产物既有该键，改为**取值**断言）；三臂差分被破坏 ⇒ 种子输入哈希相等 + stub 捕获请求体的 K2 集合逐臂核对 + 禁止截断重试；凭据泄漏 ⇒ 先脱敏后落盘再哈希 + 哨兵 key 断言；预算失控 ⇒ 发请求前扣减 + stub 端点收到请求数 ≤ 上限；性能被伪装成验收门槛 ⇒ 明确不设性能/成本硬阈值；change-A 与 change-B 边界漂移 ⇒ 本文只固定 change-A 的**产物契约**（含调用形式、返回 DTO 字段表、`model_port` 注入与 raw 单点写入），其架构决策另立 ADR。

**已知残留（不修，只登记）**：① `ADR-design-011` §1 未登记 `poc/unified-layer-stack/`（ADR-002 后果章已登记，触发条件不变）；② 第一层知识夹具仍是极简占位且与第二层配对 fixture 分居两处（不迁第一层夹具，避免改动归档 change 的证据链）；③ 第一层「固定响应注入」实为注入预构造候选图（本文 §背景第 2 条），这是**第一层**的语义边界，不在本决策范围，需在 change-A 落地后重新评估第一层命名与 AC 表述；④ `ADR-005` 仍为 Draft。

## Verification（可勾选验收判据）

> 分两层（机制契约 §1）：**L-离线契约 AC**（进提交门禁，测契约）与 **L-实跑能力验收 AC**（opt-in，测能力；缺凭据时结论**只能** `not_verified`，**禁止** PASS）。数值（重复次数、预算、超时、单价表、rubric 量表）落 `e2e/protocol.md` 与 `config/`，**不在本 ADR 虚构**。

### L-离线契约 AC（提交门禁自动收集）

- [ ] **AC-L1（目录与边界）**：`e2e/`（含 `__init__.py`）、`prompts/`、`config/`、`fixtures/live/` 存在且含决策二列明的文件；仓库顶层目录集合无新增；对**立项 base SHA** 做 diff + 未跟踪非忽略文件枚举，按**显式白名单/纯增行**语义判；`examples/`/`workflow-transformer/`/`compiler/`（除白名单增量）零 diff；**`docs/architecture/unified-layer-poc-predicates.md` 相对 base SHA 零 diff**。
- [ ] **AC-L2（守卫）**：既有 9 条 `GUARD_IDS` 仍恰 9 条且 `tests/test_guards.py` 全绿；`tests/test_e2e_guards.py` 覆盖机制契约 §8.2 的 EG1–EG10 与 §8.5 的 **10 组** mutant 逐个报指定错误码（全部在 tempfile 合成目录运行，不污染工作树）；`test_single_impl.py` 的**纯增量**扩展已覆盖 `e2e/**` 与 `run_poc.py` 且其既有断言行未动。
- [ ] **AC-L3（默认路径不触网 + 离线 stub 真跑）**：无凭据且未设 `--live` 时 `pytest poc/unified-layer-stack/tests -q` rc=0；运行时探针断言 `e2e` 不进 `sys.modules`、socket 连接数=0；**另**以本地 `127.0.0.1` stub + **不 mock** 的真实 `provider.py` + 真实三臂编排入口**完整跑一轮**（正常可判 / `unparseable` / 超时无响应字节 / 401 / 429 / `tool_calls` / hypothesis 提议响应），强制覆写 `ULS_E2E_LLM_ENDPOINT` 为 loopback 并清空其余 `ULS_E2E_LLM_*`；**stub 捕获的各臂请求体 K2 集合严格等于该臂授权集合**（`baseline` 0 KB/world、`kb_constrained` 仅 KB、`world_assisted` 仅 world），跨臂读取尝试=0、缓存命中=0 由**网关台账**实算。
- [ ] **AC-L4（prompt 钉版本链）**：`prompts/manifest.json` + `prompts/versions.lock.json` 齐备且 `validate_lockfile` 通过；调用顺序为 `load_kernel_manifest()`/`kernel_block_text()` → `load_manifest` → `validate_lockfile` → `resolve_scenario_for_call` → `load_template_blocks(prompts_root, entry)` → `render_prompt`；钉 `retired` 版本必拒载；manifest **覆盖三角色正式场景 + hypothesis 场景**；报告 `prompt_ref` 哈希与实际制品字节复算一致；导入阶段无 `ModuleNotFoundError`（`compiler/` 引导按 §8.2.1 唯一允许式）。
- [ ] **AC-L5（输入差分、配对 fixture 与 gold 防泄漏）**：三臂种子输入与需求快照哈希**逐字节相等**；各臂候选图**允许不同**；配对关系由 fixture 显式字段声明且共享规则对/KB 独有/world 独有或冲突**各 ≥1 条**；`RuleBinding` 过 `validate_rule_binding`、世界记录过 schema；**`input_hashes` 各条目的 `path` 解析后均不等于 `tests/fixtures/matrices/fixed_responses.json`**；**gold 金丝雀哨兵串不出现在** K2 快照 / 任何请求体 / `rendered_context_refs` / 报告正文。
- [ ] **AC-L6（报告 schema 与计数恒等式）**：`live-e2e-report.json` 通过**封闭** schema 校验（未声明键被拒）；必含机制契约 §4.1 全部键与类型（含 `live_call_attempted`、`skip_reason` 条件必填、`incorrect_count`、`attempt_status`、`calls[]` 元素封闭键、`hypothesis_draft` 臂专属条件键 `proposal_events`/`proposal_verdict`/`handoff_publishable`，其余三臂出现即拒）；§4.2 全部恒等式成立（`attempted+not_run==planned`、`llm_calls_made >= attempted`、`judged==correct_gold+incorrect_count`、`correct_published<=correct_gold`…）；计数**全整数**；`status=="skipped"` ⇒ 各臂 `attempted_samples` 与**其余结果计数**全 0、`not_run_samples == planned_samples`（`planned_samples` **保留协议预注册值**）且 `attempt_status=="not_attempted"`。
- [ ] **AC-L7（指标代数与 9 项指标）**：指标全落 `arms.<arm>.metrics` 且各带分子/分母；数值型比值与分子分母之差 < 1e-12；**分母为 0 ⇒ `"undefined"`**，**分子为 0 且分母 > 0 ⇒ `0.0`**；臂级 `cpc` 分子**只含本臂** `calls[]` 成本（不含他臂、不含演示）；`cost.complete==false` ⇒ 该臂 `cpc=="undefined"`；ADR-005:115 全部 9 项指标齐备，且其「分子/分母/聚合方式」三列引用的**原始输入字段均能在机制契约 §2.2 DTO 或 §4 schema 找到已声明**（允许按 §5.2/§5.4 明示公式由已声明原始字段派生的布尔/汇总值，如 `usage_log_receipts_complete`、UL2 的 `passed`；**无悬空引用**）；`semantic_rubric` 未提供时为 `"not_evaluated"` 且不进入前两者；`semantic_blind_spots` 与唯一常量表**精确相等**。
- [ ] **AC-L8（失败语义与存证）**：失败分类恰为 11 项且未知值使 schema 失败；缺凭据 ⇒ `status="skipped"`（rc=4）+ `skip_reason` 精确列出缺失变量 + `live_call_attempted=false`；**系统性/整轮**失败（认证失败、endpoint 不可达、整轮不可用）⇒ `status="failed"`（rc=6）；**单样本**偶发 401/不可达**不**升级整轮（记该样本 `error`）；预算/限流致部分未跑 ⇒ `status="partial"`（rc=5）+ `not_run_samples` 显式；已观测模型漂移 ⇒ `status="partial"` + `model_drift_detected=true`；上下文超长 ⇒ `context_length_exceeded` 且**不**截断重试；每个失败样本 `request_path` 存在且 `response_raw_path` 可 `null`（**不需伪造**）+ `error_record_path` 存在且内容**脱敏**；篡改已落盘字节 ⇒ sha256 复算抓红。
- [ ] **AC-L9（CLI 与退出码）**：`--scenario live-arms --live --out compiler/runs/unified-layer-poc` 走通；**`--out` 解析后不等于该目录 ⇒ 拒绝**（rc=2）；父目录不存在则创建、已存在不报错；**仅当** `<out>/<run_id>` 已存在时拒绝（rc=2，且可用 `--run-id` 确定性构造碰撞）；四态 rc 互不相同（0/4/5/6）；`RDDF_LIVE` **不被读取**；报告路径固定 `<out>/<run_id>/live-e2e-report.json`；`Outcome` 含四个 `LIVE_*`；**任何代码路径不得**借 `PUBLISHED` 表达 skip/fail。
- [ ] **AC-L10（两层隔离三组断言）**：①live 前后独立沙箱重算第一层，`gate_decision_hash` 与排除 `{telemetry, envelope_hash}` 的 envelope 哈希**一致**；②`gate.py`/`assess.py`/`rules.py`/`ul.py` 相对 base SHA **零 diff** 且 `GatePolicy` 签名不变；③向 Gate/矩阵 handler 注入 live 报告路径/字段 ⇒ 被拒或零影响。
- [ ] **AC-L11（凭据前缀与脱敏）**：`e2e/` 内无以 `E2E_LLM_` 开头的 env 键字面量（AST 判定）；同时设置 `E2E_LLM_*` 与 `ULS_E2E_LLM_*` 时只后者生效；哨兵 API key 与 endpoint query token 跑完后不出现在任何产物及 stdout/stderr；sha256 计算的是**脱敏后**字节。
- [ ] **AC-L12（预算、产物边界与回执来源）**：stub 端点收到请求数 ≤ `limits.max_calls`（超限请求**未抵达**）；产物全落 `compiler/runs/unified-layer-poc/<run_id>/` 且 `git check-ignore` 命中、`git ls-files` 不含；**所有 `Store` 实例的 root 均解析在 `<live_run_dir>/work/store` 之内**且**外部持久 Store 根**字节哈希在 live 前后不变；`examples/`/`compiler/`（除白名单）/`workflow-transformer/` 零写入；`official/`/`staging/`/`release/`/`quarantine/` 仅出现在 `<live_run_dir>/work/` 内；**运行代码不写 `.rddf/`**（只生成 `<live_run_dir>/receipt.json`）。
- [ ] **AC-L13（判据自测样例）**：机制契约 §9 的 **T1–T16** 全部按期望结论通过。⚠️ **T1 只调用消费报告的纯校验函数**（对应 AC-L6/L7/L8 的校验逻辑）并断言**实跑判定函数**输出 `not_verified`；**T1 不引用本 AC 自身**（避免循环自证），AC-L1/L2/L3 不消费报告故不在 T1 范围。

### L-实跑能力验收 AC（opt-in，需凭据；**不入**提交门禁）

- [ ] **AC-R1（真有一次完整运行且有可判候选）**：`status == "completed"`、`protocol_completed == true`、`live_call_attempted == true`、`attempted_samples == planned_samples > 0`、`llm_calls_made > 0`，**且三个正式干净臂（`baseline`/`kb_constrained`/`world_assisted`，**不含** `hypothesis_draft`）各臂 `judged_samples > 0`**（至少解析判定出候选；`judged_samples == 0` ⇒ **判不通过**）；缺凭据时本组结论**只能** `not_verified`。
- [ ] **AC-R2（预注册值只对 `planned_samples` 核对）**：三臂的 `planned_samples` 与协议预注册值**逐项相等**；其余计数（`attempted_samples`/`judged_samples`/…）**只做加和对账**（§4.2 恒等式），**不做**预注册等值断言。
- [ ] **AC-R3（演示分支断言）**：hypothesis 分支由真实提议响应算出 `arms.hypothesis_draft.proposal_events` 并调 `pollution_verdict`/UL1，结果落 `arms.hypothesis_draft.proposal_verdict`（字段声明见机制契约 §4.1）⇒ 断言 `proposal_verdict.T ≠ ∅`、`proposal_verdict.branch_kind == "hypothesis_draft"`、`handoff_publishable == false`、**无** `release/`；其成本与三臂**分栏另计**。
- [ ] **AC-R4（指标可复算）**：三臂全部比值指标可由报告内分子/分母复算（< 1e-12）；**分母为 0 时 `"undefined"` 合法**，非 0 时分母指标须为数值；`published` 判定谓词逐条可核（`handoff_publishable` ∧ post-materialization 一致 ∧ usage receipts 实算 ∧ 原生链 rc 全 0 ∧ `release/handoff.json` 存在 ∧ `loop_stop_reason` 正确 ∧ 两个 post-release 检查为 true）。
- [ ] **AC-R5（成本完整）**：`cost.complete == true` 且 `currency` 为 `config/` 预注册币种；金额为整数最小货币单位；臂级 `cost.total_minor` == 该臂 `calls[]` 之和；顶层 `cost.total_minor` == 全部 `calls[]` 之和且 `includes_demo` 标明口径；失败调用成本已计入分子。
- [ ] **AC-R6（回执入治理留痕·两步）**：①运行**只**在 `<live_run_dir>/receipt.json` 生成规范 JSON 回执（含每次调用的 `request_sha256`/`response_raw_sha256`/`prompt_hash`/`context_hash` + 指标摘要，**不含任何 prompt/response 正文**）；②**验收步骤**把该回执内容写入 change-B 的 `.rddf/reviews/<change>.md` 标记附录块；断言附录块解析后**等于** `receipt.json` 且不含正文字段；`git ls-files` 不含 raw 路径。

> **AC 映射**：立项后由 planner 将括号内占位映射到 change-B 的 AC 编号；L-实跑组**不得**映射进提交门禁的 `verify_commands`。
