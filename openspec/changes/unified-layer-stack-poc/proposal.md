# unified-layer-stack-poc

**ac_sharing**: full
**source_improvement**: unified-layer-stack-poc
**siblings**: []

## Why

**要证明的是「知识确实约束了编译」，不是「流程跑通了」。**

如果每条臂各自造候选，即使所有结果都正确，也**没有因果证明力**——无法排除「结果差异来自候选不同」。因此本 PoC 的主证据必须是：**同一候选、同一 fixture、同一固定模型响应下，只改变受治理知识输入，就产生可机判的结果翻转**（M0 可发布 / M2 同一候选被拦），且每次判定可追溯到具体的 `binding_id`、`rule_version`、`source_anchor_hash` 与 `assessment_input_hash`。

「可证伪」在这里指**反例判别力**，不是「有测试」：每个守卫必须能证明「去掉守卫会变红」，每个反例必须断言**具体机码**而非「非零退出」，且必须排除**空集合平凡通过**（`all([])` 为真、没检索到冲突即视为无冲突）。

同时，发布语义必须是**真实原生命令链的产物**——`release/handoff.json` 由未修改的 `validate / project / check_artifacts / ledger / check_ledgers / handoff / check_handoff` 链产生并能被 `check_handoff.py` 接受；PoC 的委派与范围元数据只进 manifest/envelope，**不得污染原生 `handoff.json` schema**。失败必须 fail-closed：不留任何公开可见的正式产物，诊断包可读、可核对、带真实失败原因。

- **`ADR-knowledge-002`**（`Draft`，修订轮 oracle 3 轮 + critic 1 轮闭合）：Unified Layer Stack PoC 的融合拓扑与边界——L0 为 research L0 结构解析/冻结网关 + L1–L6 六个处理层、七维 Gate；控制骨架统一 + 双类型对象流（`knowledge_objects` / `design_objects`）；层职责子集 + 共享 Block 骨架；有界重编译主环 + 知识定向变异保护环（路线 C）；未审核模型世界提议走**层外 hypothesis side channel**，不进 `assess`、不可发布；发布对齐现有 `examples/design-e2e` 同级终态链并标 `s7_release=not_evaluated`；诚实委派策略状态（CHOICE `defaulted`、ADR `accepted`/`approved_by=self`）；最小权威 Store + run 内派生论证图；sidecar `Bundle`/`Report` 唯一桥接、不写 `EXT`/`DRIVER`。审稿留痕：`.rddf/reviews/ADR-knowledge-002-unified-layer-poc-architecture-revision-review.md`。
- **`ADR-knowledge-003`**（`Draft`，同上闭合）：支持证书与确定性 `assess()` 合同——双叶 sum type（`DocumentObservedLeaf` / `ReviewedExternalPremiseLeaf`）+ K68 的 PoC 特化声明；唯一聚合顺序（四分支攻击聚合）；`AssessResult` 封闭 DTO；纯函数接口与自包含快照（`target_id` + `frozen_snapshot` + `context`）；与 Gate、提交和 world 使用审计的边界。审稿留痕：`.rddf/reviews/ADR-knowledge-003-unified-layer-certificate-assess-revision-review.md`。
- **`ADR-knowledge-004`**（`Draft`，同上闭合）：最小持久 Store（`sources/claims/turns/governance/world/proposals/world_usage_log`）+ 与 research `knowledge_store_spec.md` §3.1 的**完整目录差异集**；`RuleBinding` 封闭 12 键 schema；跨域桥接（`KnowledgeConstraintBundle` → `BundleView` → prompt K2 → 模型输出 → `DesignGroundingReport` → Gate）；`official → staging → release` 原子状态机与单文件 `draft/diagnostics.json` 隔离。审稿留痕：`.rddf/reviews/ADR-knowledge-004-unified-layer-store-lifecycle-revision-review.md`。
- **`ADR-knowledge-005`**（`Draft`，同上闭合）：`UnifiedRunEnvelope` 包络；纯函数 `GatePolicy` 与预注册义务全集（`FrozenMandatoryPool` + 逐命题策略 + `expected_choice_ids`）；单命题可锁谓词；诚实委派策略状态与提交权限；`UL1–UL6` 谓词与原域检查分工；双层验证矩阵（第一层固定响应注入的确定性门禁矩阵 `M0–M12`、第二层真实 LLM E2E 表现对照）与显式语义盲区。审稿留痕：`.rddf/reviews/ADR-knowledge-005-unified-layer-gate-verification-revision-review.md`。
- **谓词真源**：`docs/architecture/unified-layer-poc-predicates.md`——`UL1–UL6` 的**唯一判定式真源**（`UL1` 命名空间与分支污染隔离、`UL2` 角色轮次上下文闭包、`UL3` 规则绑定权威与义务全集闭合、`UL4` Gate 重算与发布产物一致性、`UL5` 命题—证书—目标绑定、`UL6` 确定性重放）。**§1 编号表与 §3 判定式字节未变**（机械证明见 ADR-003 修订审稿报告 §9）。
- **`ADR-design-011`**（`Accepted`）：目录边界与单实现纪律。`poc/unified-layer-stack/` 是其目录清单的**有界实验根补充**——不放宽 `compiler/` 与 `workflow-transformer/` 的任何禁令、不修改二者现有代码职责、不允许生产消费者直接依赖 PoC 内部模块；单实现纪律同样适用于 `poc/`。**本 change 不修改 ADR-011 正文**（见 D3）。
- **`ADR-knowledge-001`**（`Proposed`）：legacy knowledge QA 接地边界**继续有效**，本 change 不得作废它；PoC 不得降低其既有回归门禁。

## What Changes

**In Scope**:

- 新建 `poc/unified-layer-stack/`：`unified_layer_poc/`（编排、层、Store、`assess`、bridge、gate、适配器、UL 谓词实现）、`schema/`、`prompts/`、`config/`、`fixtures/`、`tests/`、`run_poc.py`（唯一入口）、`reports/`（验收产物）。
- L0–L6 七层骨架与七维 Gate / 七位 `capability_bitmap`；双类型对象流；层职责子集 + 共享 Block 骨架。
- 最小持久 Store（PoC 合同，与 research 的完整差异集见 `ADR-004` §二）+ run 内派生论证图快照 + sidecar `Bundle`/`Report` 单向桥接 + 子进程适配器（design/knowledge 两域各一，JSON stdin/stdout、`PYTHONDONTWRITEBYTECODE=1`、隔离 cwd/`sys.path`）。
- 纯函数 `assess()`（四分支攻击聚合、双叶证书、逐命题策略证人选择、`AssessResult` 封闭 DTO、`trace` 策略指纹）；`GatePolicy`（预注册义务全集 + 适用性前置 + 单命题可锁谓词 + 四元组一致 + 唯一 P7 收窄）；`RuleBinding` 封闭 12 键求值器；`UL1–UL6` 唯一实现。
- 诚实委派发布状态物化（CHOICE `defaulted`、ADR `accepted`/`approved_by=self`）、`official → staging → release` 原子链、`draft/diagnostics.json` 单文件隔离、`quarantine/failed-staging-*/QUARANTINE.json`。
- 路线 C 有界跨层重编译主环 + 知识定向变异保护环；第一层固定响应注入的确定性矩阵（G1–G8、M0–M12）；第二层真实无工具 LLM 对照（**非阻塞**）。
- 专属守卫：`poc/unified-layer-stack/tests/test_guards*.py`（9 条结构守卫 + 「关掉它测试必须红」自检）+ 扩展既有 `compiler/tests/test_single_impl.py` 的扫描面到 `poc/**/*.py`。

### 关键场景

> **边界与失败总则**（详细夹具留给 change `design.md`，此处只定行为口径）。下列 12 组是本 change 必须处理正确的关键场景；每组给出「预期行为 + fail-closed 产物形态」。

- **空图/空运行**：空 `input_manifest`、空 `sources/claims/world`、空 `official/`、`compiled_target_ids=[]`、没有任何 `CHOICE`/`ADR`/命题 —— 须区分「合法空知识 baseline」与「配置缺失」并写死对应 rc/错误码；`assess` 在空 `compiled_target_ids` 返回 `not_compiled, grade=None`，快照缺字段则结构化输入错误。
- **空集不得真空真**：空 `expected_choice_ids`、空 `ExpectedB`、空 `required_propositions`、空 AND 前提、空攻击集、空 `top_base_paths` —— 必须区分「合法空知识 baseline」与「配置缺失」，后者**硬拒**（不得 `all([])` 判真、不得「没找到冲突」判无冲突）。
- **子进程与宿主边界**：超时被杀、非零退出、崩溃、stdout 混入日志、坏 JSON、输出超大小上限、cwd/`PYTHONPATH` 污染、域目录出现 `.pyc` —— 一律分类为**结构化错误**，不与「门禁合法阻断」混用（`run` rc=1 vs rc=3）。
- **模型输出边界**：非 JSON、截断 JSON、合法 JSON 但 schema 错或含未知顶层键、patch 试图写 `CHOICE.status/chosen`、`ADR.status/approved_by`、`world_tier`、空 ops —— 整批拒绝，**不得部分落图后继续**。
- **Store 边界**：并发 `put_if_absent` 竞态、写一半崩溃、原子 rename 失败、预存在 `release/`/`staging/`、`run_id` 重用、只读 `store_root`、写失败 —— 阻断发布且不留半正式产物。
- **world 生命周期边界**：评估期间撤回/取代/过期、`valid_until` 恰等于 `evaluation_time`、时区/DST、`as_of` 晚于评估时点、`review_record` 为空 —— 已冻结快照的旧 run 重放**结果不变**，新 run 按新 `registry_version` 阻断。
- **多对象关系边界**：多个命题共享同一目标、同一命题被多个选项/策略引用、同一 claim 出现在多个图/多个 run、同一 `world_ref` 在单次评估多条路径重复出现、ID 归一与去重顺序 —— 键口径见 D8。
- **大图与资源边界**：节点/路径爆炸、超深循环、超过预算 —— 返回结构化资源错误，**绝不**静默截断子图后返回与完整图等价的结果。
- **CHOICE/ADR 结构边界**：0 个或多个 P7 CHOICE、额外非架构 CHOICE、`recommendation.option` 缺失或不属 `options`、多个 `selected_as`、悬空 `chosen`、0 个或多个 ADR、首 ADR 为 `proposed`/`human`、重复 `selected_as`/`rejected_in` 归属 —— 一律按 D2 与 ADR-005 §二.3 的四元组规则判失败并给具体机码。
- **失败现场边界**：原生脚本失败但已生成 `handoff.json`、报告文件缺失或坏 JSON、quarantine 缺 `QUARANTINE.json`、手工创建空 `release/`、`draft/` 出现裸 artifacts 或裸 `handoff.json` —— 一律判失败并给具体机码。
- **重放边界**：`telemetry`（墙钟/耗时/token/金额）**在哈希域外**；set/dict 迭代顺序、locale、路径绝对化、临时目录名**不得**进入产物；`evaluation_time` 固定但 `timezone` 缺失/非法 → 结构化输入错误。
- **真实模型边界**：HTTP 超时、空文本、限流、凭据缺失 —— 默认门禁不得 skip 当绿，也不得因缺凭据使第一层确定性验收失败（第二层为非阻塞对照，见 AC-15）。

**Out of Scope**:

- 不改 `docs/research/`（冻结导入快照，U3=A）；不改 `ADR-knowledge-00{1,2,3,4,5}-*.md` 与谓词真源的**正文**（D4：任何需要改判定的需求走 `design_drift` 上报）；不改 `ADR-design-011`（D3）。
- 不改 `compiler/` / `workflow-transformer/` / `examples/` 的**生产代码与 schema**；不引入 `EXT`/`DRIVER` 投影；不实现原生 S7/G1/G2/I12–I14（`s7_release=not_evaluated`）；不实现完整 research Store（六视图、全量治理队列、派生图缓存、L5/L6 审核平台）。
- 不做多架构 CHOICE、不做 `preselection_policy` 偏离分支、不做 `world_conflict` 冲突派生档位（D1/D2）；不引入第三方依赖；不把 `run_poc.py` 做成产品 CLI。
- 不改 `ADR-knowledge-001` 及其 legacy `workflow-transformer/knowledge` 实现。

## Capabilities

- **跨域知识约束编译**：`kb_constrained`（受治理领域知识库）与 `world_assisted`（本地受治理世界知识注册表）两条路径共用同一 L0–L6 骨架，双类型对象流分离、跨流只经显式 ID/哈希引用。
- **七维 Gate 与七位 `capability_bitmap`**：`capability_bitmap[layer]` 只表示该层编译产物已编译且过 `LayerNorm`，**不**表示业务放行；业务放行由 L6 `GatePolicy` 表达。
- **确定性证书与可追溯策略通道**：纯函数 `assess()` 给出六档档位、封闭 DTO、完整 trace；策略是**评估输入**（`context.certificate_policy`）而非全局配置，策略变更即形成新的评估输入与新的使用审计键。
- **世界使用审计**：每次在回答或论证图 trace 中使用世界条目都追加 `world_usage_log`，按 `(assessment_occurrence_id, world_ref)` 聚合、幂等可重放。
- **诚实委派发布状态**：自动运行写 `defaulted` / `accepted` / `approved_by=self`，并以 `decision_authority="delegated_poc_policy"` + `s7_release=not_evaluated` 明示**不是**真实人工批准。
- **example 同级终态**：通过后产出与 `examples/design-e2e` 同级的终态链产物（`release/` + `handoff.json` + `release-manifest.json`），原子提升、可反向对账。
- **可重放与可证伪**：同输入独立进程重放字节一致；固定响应注入矩阵给出可机判的结果翻转与阴性对照。

## Impact

- **回滚清单（原子单位，撤销后仓库应恢复干净，除 gitignored 的 run 目录外）**：`docs/adr/ADR-knowledge-00{2,3,4,5}-*.md`、`docs/architecture/unified-layer-poc-predicates.md`、`.rddf/reviews/ADR-knowledge-00*-revision-review.md`、`.rddf/improvements/unified-layer-stack-poc.md`、`.rddf/improvement-suggestions.md`、`poc/unified-layer-stack/`（含 `tests/test_guards*.py` 与对 `compiler/tests/test_single_impl.py` 的扫描面扩展）。
- **零改动面（由 AC-14 的 `git diff --exit-code` 断言）**：`compiler/`、`workflow-transformer/`、`examples/`、`docs/adr/`（除本组 4 篇）、`docs/architecture/`（除谓词真源）、`docs/research/` —— 均**不得**在本 change 中被修改。唯一允许的既有文件改动是**扩展** `compiler/tests/test_single_impl.py` 的扫描面（新增 `poc/`），且必须是**纯增量**、不改动既有断言。
- **回滚不得删除或重写已提交的 append-only Store 历史记录**（`ADR-002` §五.6、`ADR-004` 后果章）。
- **对既有域的影响：无运行时影响**（PoC 通过子进程调用既有 CLI，不改其代码与 schema）；对 legacy `knowledge-qa-e2e` 与 `design-e2e` 的回归门禁**只增不减**。
- **风险与缓解**：
  - 守卫可能被绕过（实现方用默认值填「未求值」字段、Gate 信任 envelope 自报）⇒ 结构守卫 + 变异反例 + 「关掉它测试必须红」自检（AC-1）。
  - 「空集真空真」让矩阵全绿 ⇒ 每个空集场景必须有成对的正/反例（AC-1、AC-11）。
  - 范围蔓延（把 PoC 做成产品目录 / 引入新依赖 / 复制原域谓词）⇒ 零改动面 AC + 无新依赖 + AST/导入守卫（AC-1、AC-14）。
  - 第二层真实 LLM 波动污染确定性验收 ⇒ 第二层**非阻塞**、默认 `verify` 不依赖网络（AC-15）。
  - 未消解冲突不跨 run 继承 ⇒ 已知残留（D1），触发条件已写明。

## Acceptance

> **执行约定**：所有命令在仓库根执行；`verify` 子命令的期望退出码见 D5（0 = 全部期望匹配）；每条 AC 的产物路径中的 `<dir>` 为该 AC 指定的临时输出目录（`poc/unified-layer-stack/reports/` 下的固定子目录，**不得**写入仓库其它位置）。**前瞻哈希规则**：*输入*夹具哈希可在提案中预登记；*输出*哈希**不得**在本提案中凭空写死（否则成为占位符或造假入口）—— 必须以实现时**冻结在仓库内的黄金清单**为准，并在验收时由运行结果**字节复算**一致。

- [ ] **AC-1 结构守卫集与单实现纪律**：命令 `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p 'test_guards*.py'` ⇒ rc=0；产物 `poc/unified-layer-stack/reports/guards.json`；必填字段与复算关系：`scan_hash` = 扫描集文件字节的 SHA-256（复算一致）、每项含 `guard_id` / `positive_rc=0` / `mutant_rc!=0` / `mutant_error_code` / `mutant_hash`；**9 条守卫必备**：`gate_no_envelope_input`（Gate 函数签名不得接收 `UnifiedRunEnvelope`）、`assess_pure_io_time`（AST 禁 `time`/网络/Store/`os.environ` + 运行时探针）、`poc_no_native_predicate_copy`（禁 `workflow-transformer/` 裸 import、禁定义与 I/KG/UL 同名判定函数）、`native_adapter_really_called`（用临时替换脚本返回非零证明 PoC 真消费子进程退出码）、`uncomputed_not_default_zero`（授权消费字段禁 `.get(k, 0/false/[])`）、`no_gate_from_file_existence`（不得以文件存在性决定授权）、`boundary_diff_zero`（`compiler/`、`workflow-transformer/`、`examples/`、`docs/adr/`、`docs/architecture/`、`docs/research/` 零 diff）、`deterministic_replay_hashseed`（不同 `PYTHONHASHSEED`/`TZ`/`LANG`/cwd 下字节一致）、`live_not_in_default_verify`（默认 `verify` 不依赖网络）。每条守卫必须带**「关掉它测试必须红」**的自检用例。
- [ ] **AC-2 层契约、七维 Gate 与能力位图**（覆盖 `ADR-002` AC-MAP-2/3/5/6）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix LAYER --out poc/unified-layer-stack/reports/layer` ⇒ rc=0；产物 `.../layer/layer-results.json`；必填字段：`case_id` / `effective_gate` / `layer_norm_report_hash` / `capability_bitmap`（**七位**，逐位断言）／`knowledge_objects_refs` / `design_objects_refs` / `residual_append_hash_chain`；断言 L3 Gate=0.3/0.49 ⇒ `bit=false` 且 `assess` 返回 `not_compiled, grade=None`；L1 在 Gate=0.3 只轻量回放、Gate<0.5 调 `D-SPEC` 被拒；`C*` 枚举恰为 manifest 声明集合。
- [ ] **AC-3 候选状态链与 pre-gate schema**（覆盖 `ADR-002` AC-MAP-8）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix CAND --out poc/unified-layer-stack/reports/cand` ⇒ rc=0；产物 `.../cand/cand-results.json`；必填字段：`candidate_graph_hash` / `choice_status`（pre-gate 必为 `pending` 且 `chosen` 缺省）/ `adr_status`（`proposed`）/ `adr_approved_by`（`self`）/ `schema_check_report_hash`；断言 `recommendation.option` 缺失或不属该 CHOICE 的 `options[].option_id` 集合 ⇒ `no_preselected_option` 且**不进入正式 L5**，且请求上下文不含 `O-001`/`options[0]` 回退。
- [ ] **AC-4 提议污染隔离 `T = ∅`**（覆盖 `ADR-002` AC-MAP-9、`ADR-005` AC-MAP-5）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix POLLUTION --out poc/unified-layer-stack/reports/pollution` ⇒ rc=0；产物 `.../pollution/pollution-results.json`；必填字段：`case_id` / `T_sets`（生成/写入/读取/注入四集合各自的哈希集合）/ `branch_kind` / `contains_unreviewed_proposal` / `handoff_publishable` / `release_present`；**必须含三条反例**：①模型调 `D-WORLD-PROPOSE` 并写入 proposal 但后续零读取零注入 ⇒ 仍判 `T≠∅`、强制 `hypothesis_draft`、禁止锁定与 release；②**零生成/零写/零读但 prompt 注入了提议内容** ⇒ 同样判污染；③干净分支 ⇒ `T = ∅`（含 `injected_proposal_hashes = ∅`）、`D-WORLD-PROPOSE` 调用与 proposal 写/读事件全为 0。
- [ ] **AC-5 路线 C 有界重编译闭环**（覆盖 `ADR-002` AC-MAP-10）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix ROUTEC --out poc/unified-layer-stack/reports/routec` ⇒ rc=0；产物 `.../routec/routec-results.json`；必填字段：`candidate_attempt_chain_hash` / `parent_candidate_hash` / `unresolved_failure_fingerprints` / `stop_reason`（枚举）/ `terminal_evidence_path` / `terminal_evidence_hash`；断言 attempt 链哈希与**三类互斥终态证据**（`draft/diagnostics.json` / `release/release-manifest.json` / `quarantine/failed-staging-*/QUARANTINE.json`）对账一致、旧 attempt 未被覆盖、`max_candidate_attempts` 达上限以 `max_attempts_exhausted`/`no_actionable_feedback` 停机、`release/` 在失败分支**从不出现**。
- [ ] **AC-6 证书双叶、OR/AND 隔离与确定性**（覆盖 `ADR-003` AC-MAP-1/2/3/6）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix CERT --out poc/unified-layer-stack/reports/cert` ⇒ rc=0；产物 `.../cert/cert-results.json`；必填字段：`case_id` / `availability` / `grade` / `selected_base_certificate_hash` / `citations` / `world_citations` / `gaps` / `trace_hash`；断言纯 verified 文档路径 `closed`、W1/W2 `supported`、W3 `assumed` 且 W3 **不污染**纯文档路径；过期 W1 只使所属 AND 整路失效且 `required_premises` 未被删改；L3 未编译 ⇒ `not_compiled, grade=None`；环 ⇒ `open + circular_support`；同一图随机打乱节点/边声明顺序 ⇒ grade/证书/gaps/trace **字节一致**。
- [ ] **AC-7 攻击聚合四分支与 `world_conflict` 双反例**（覆盖 `ADR-003` AC-MAP-4/8、`ADR-005` AC-MAP-7）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix ATTACK --out poc/unified-layer-stack/reports/attack` **且** `... verify --matrix WCONFLICT --out poc/unified-layer-stack/reports/wconflict` ⇒ 两者 rc=0；产物 `.../attack/attack-results.json` 与 `.../wconflict/wconflict-results.json`；必填字段：`case_id` / `grade` / `unresolved_rebuttal_count` / `unresolved_world_conflict_count` / `conflict_witnesses`（每项含 `claim_or_world_ref`/`role`/`base`/`citation_refs`/`world_citation_refs`）/ `error_code` / `conflict_id`；**四条分支各一断言**：①无攻击且纯 verified 路径 ⇒ `closed`（**不被空攻击集误降级**）；②两条弱反驳合计只降一级；③强度 ≥ `base_support` 的反驳 ⇒ `conflicted`、双方证人引用齐、不被 L5 cap 改写；④`base_support="open"` + 攻击源同样无路径 ⇒ `grade="open"`（**非** `conflicted`）、`unresolved_rebuttal_count == 1`、`unresolved_world_conflict_count == 0`（**未求值**，须带 `trace` 中的「未求值」标记）。**冲突双反例**：①图中混入 `world_conflict` 边 ⇒ 入口返回 `unsupported_conflict_type`、**无 `AssessResult`**；②图内**完全无边**但 run 内治理登记命中该目标 ⇒ 同样无 `AssessResult`、该命题无证书、门禁不可锁、不进 staging、`release/` 不存在；**另设未命中索引的纯文档控制目标** ⇒ 其成功 DTO 的 `unresolved_world_conflict_count == 0` 且带「未求值」标记；**无其它世界使用的夹具**中断言仅登记冲突**不产生** `world_usage_log` 记录。
- [ ] **AC-8 策略感知选证人、纯函数性与 DTO/审计通道**（覆盖 `ADR-003` AC-MAP-5/7/8）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix POLICY --out poc/unified-layer-stack/reports/policy` ⇒ rc=0；产物 `.../policy/policy-results.json`；必填字段：`case_id` / `assessment_input_hash` / `result_hash` / `H(A_p)` / `proposition_policy_ref` / `usage_id` / `trace_keys`（须含 `assessment_input_hash` 与 `proposition_policy_ref`）；断言：①同快照在 `allow_external` 开/关两种策略下选不同证人且各自可重放；②**策略不同但档位/证书/引用完全相同**的纯文档图 ⇒ `assessment_input_hash` 与 `H(A_p)` **均不同**、门禁拒绝由另一策略产生的 envelope 结果；③同 `(occurrence, world_ref)` 在**同一策略**下重放 ⇒ `usage_id` 不变且记录不增；**不同策略**下 ⇒ `usage_id` 不同；④`trace` 固定含策略指纹；⑤`AssessResult` 顶层键集合封闭（同时出现 `grade` 与 `final_grade`、缺 `grade`、缺两个计数/引用字段一律被 schema 拒绝）；⑥静态扫描/运行探针确认 `assess` 不访问墙钟、Store、日志或 LLM；⑦已解析但因过期/撤回/取代而失效的 `world_ref` **进**使用审计（用途标 `evaluated_invalid`），完全未进入 trace/证书的检索未命中项**不写**使用记录。
- [ ] **AC-9 最小 Store 合同、视图治理投影与 `RuleBinding` 封闭性**（覆盖 `ADR-004` AC-MAP-1/2/3）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix STORE --out poc/unified-layer-stack/reports/store` ⇒ rc=0；产物 `.../store/store-results.json`；必填字段：`store_dirs`（**精确集合**）/ `view_version` / `registry_version` / `effective_status` / `binding_params_hash` / `binding_schema_error_code`；断言：①Store 顶层目录恰为 `sources/claims/turns/governance/world/proposals/world_usage_log`（**无** `edges/concepts/norms/inferred/current_view`/`documents`/`arguments`）；②`view_version` 与 `turns/` 元数据一致且与 `registry_version` 独立推进；③**两个独立夹具**（合法 `verified`、合法 `withdrawn`/`superseded`）各生成新 `view_version` ⇒ 新视图 `effective_status`/active 集合按规则变化、**旧 `view_version` 重放保持原有效状态与判定**、治理事件**不改变** `registry_version`；④无 `review_record/scope/grounds` 的 `verified` 事件被拒；⑤`RuleBinding` 顶层键集合**恰为 12 个**、注入未知顶层键 ⇒ schema 阶段硬拒（**不是** `unknown`）、`required_support` 非 `null` ⇒ 结构化「不支持」错误、`required_support=null` 不参与任何支持强度求值。
- [ ] **AC-10 失败草稿单包装、staging 隔离、自包含重放与模式隔离**（覆盖 `ADR-004` AC-MAP-5/6/7/8）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix FAILURE --out poc/unified-layer-stack/reports/failure` **且** `... verify --matrix REPLAY --out poc/unified-layer-stack/reports/replay` ⇒ 两者 rc=0；产物 `.../failure/{diagnostics.json,QUARANTINE.json}` 与 `.../replay/replay-results.json`；必填字段：`diagnostic` / `publishable` / `synthetic_selection` / `candidate_graph_hash` / `candidate_attempt_chain_hash` / `loop_stop_reason` / `staging_failure_reason` / `release_present` / `envelope_without_telemetry_hash` / `gate_decision_hash` / `assess_results_hash` / `usage_id_set_hash`；断言：①run 内**不存在**任何裸 `draft/graph.json`、裸 `draft/artifacts/`、裸 `handoff.json`（含 staging 已生成后失败的情形）；②`release/` 在全部失败分支**从不出现**，手工创建空 `release/` 目录必判失败；③quarantine 的 `loop_stop_reason` **恒为** `publishable_candidate_found` 且与 `staging_failure_reason` 正交；④**已完成 run** 仅凭 run 内冻结快照离线重放 ⇒ 评估与 Gate 结果不变（删除或修改外部 `store_root` 不影响）；⑤三臂 `baseline/kb_constrained/world_assisted` 互不读取非授权命名空间、互不命中结果缓存；⑥`telemetry` 篡改后确定性主体哈希不变；⑦独立进程 + 不同 `PYTHONHASHSEED`/`TZ`/`LANG`/cwd 重放 ⇒ `envelope_without_telemetry_hash`/`gate_decision_hash`/`assess_results_hash`/`usage_id` 集合**字节一致**。
- [ ] **AC-11 UL 真源单一性、预注册义务全集与 Gate 策略消费**（覆盖 `ADR-005` AC-MAP-1/2/3）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix UL --out poc/unified-layer-stack/reports/ul` ⇒ rc=0；产物 `.../ul/ul-results.json`；必填字段：`predicate_id` / `local_impl_hash` / `doc_ref_hash` / `positive_pass` / `mutant_failed_code`；断言：①`UL1–UL6` 在**真源文档、实现、测试**三方的编号集合**完全相等**（且不新增编号）；②每条谓词有正例 + 定向变异反例（反例只改该谓词针对的条件并被该编号具体捕获）；③向实现注入 KG 逐字或 I0–I14 副本 ⇒ 守卫判红；④对适用 mandatory 义务与必需命题分别做缺失/重复/`unknown`/`error` 变异 ⇒ 不得 `allowed`；合法 `not_applicable` 可被排除并在报告列出理由，而把 scope 实际适用或判别字段缺失的 mandatory 绑定伪标 `not_applicable` **必判失败**；⑤弱反驳降级后 `grade="supported"` 但 `unresolved_rebuttal_count>0` ⇒ **不可锁**；纯外部证书 `allow_world_only=false` ⇒ 不可锁；W3 在默认 `allowed_grades={closed,supported}` 下只出草稿；L5 未编译按策略显式判定。
- [ ] **AC-12 因果可证伪差分与原域链失败下的原子发布**（覆盖 `ADR-005` AC-MAP-4/6）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix CAUSAL --out poc/unified-layer-stack/reports/causal` ⇒ rc=0；产物 `.../causal/causal-results.json`；必填字段：`case_id` / `candidate_graph_hash` / `gate_decision_hash` / `assess_results_hash` / `release_present` / `handoff_publishable` / `release_manifest_sha256` / `native_handoff_sha256` / `mutant_kind`；断言：①**M0 与 M2 的 `candidate_graph_hash` 完全相同**（同一候选），仅受治理知识输入不同 ⇒ `handoff_publishable` 与 `release_present` **翻转**、`assess_results_hash` 变化；②**阴性对照**：注入与该命题无关的知识变异 ⇒ 判定不变；③M2 的候选在原 design 全套校验与投影检查**均绿**（草稿临时沙箱内），仅因知识规则被拦；④原域链单点失败注入（`validate`/`check_artifacts`/`check_ledgers`/`check_handoff` 各一次，含 staging 已生成 handoff 后检查失败）⇒ `release/` 不存在、失败现场在 quarantine、`QUARANTINE.json` 链哈希与实际链一致、链末对账 `official/`、`handoff_publishable=false`；⑤**发布终态对齐 example**：对 `release/` 运行**未修改**的 `check_handoff.py` rc=0、`handoff.schema.json` 校验通过、产物文件名集合与 `examples/design-e2e` 同级终态集合一致，且 `s7_release=not_evaluated` **只**出现在 `release-manifest.json`/envelope、**不污染**原生 `handoff.json`。
- [ ] **AC-13 唯一 P7 收窄、知识定向变异保护环与报告语义边界**（覆盖 `ADR-005` AC-MAP-8/9、`ADR-002` AC-MAP-4/7）：命令 `python3 poc/unified-layer-stack/run_poc.py verify --matrix P7 --out poc/unified-layer-stack/reports/p7` **且** `... verify --matrix MUTATE --out poc/unified-layer-stack/reports/mutate` ⇒ 两者 rc=0；产物 `.../p7/p7-results.json` 与 `.../mutate/mutate-results.json`；必填字段：`case_id` / `error_code` / `staging_entered` / `release_present` / `decision_hash`（mutate）；断言：①候选图携带**额外非架构 CHOICE** ⇒ 物化器前置检查报 `unsupported_choice_set`、**不进入物化与 staging**、`release/` 不存在、无 staging 目录残留；②近阈值跨点变异 ⇒ 规则判定按预期翻转；远阈值变异 ⇒ 判定不变；③撤回无关规则 ⇒ 不变；撤回唯一 AND 支撑规则 ⇒ 依赖路径失效（有独立完整 OR 支撑时不受影响）；④新增 scope 不适用的同名规则 ⇒ 判定不变且 N/A 回执独立记录；⑤把实际适用规则的 `world_tier` 由 W1 改为 W3 ⇒ 外部路径由 `supported` 变 `assumed` 且默认门禁转草稿；⑥检索池词面干扰文档**不改动**已冻结规则对固定候选的求值结果（检索排序变化另作检索指标报告，不混入门禁因果断言）；⑦报告强制含 `s7_release=not_evaluated`、固定 `semantic_blind_spots`、各指标明确分母与 CPC（含 0 正确 → `undefined` 分支），且**不把** UL 全绿表述为自由文本语义已被完全证明。
- [ ] **AC-14 非 live 回归总门禁与零改动面**：命令（依次执行；①–④ 全部 rc=0，⑤ 按例外语义判定）：①`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s workflow-transformer/design/tests`（**不设** `PROJECT_CLOCK` 环境变量：既有 `ClockRestoreTest` 的 `restored` 与 env 冲突时按设计抛 `INVALID_CLOCK`）；②`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s workflow-transformer/knowledge/tests`；③`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s compiler/tests -t compiler/tests`（`compiler/tests` 无 `__init__.py`，`-t .` 会报不可导入）；④`sha256sum -c compiler/fixtures/SHA256SUMS`；⑤`git diff --exit-code -- compiler workflow-transformer examples docs/adr docs/architecture docs/research`（**允许的唯一例外**：`compiler/tests/test_single_impl.py` 的**纯增量**扫描面扩展，且不得改动既有断言行；因该例外该命令可返回非零，此时差异必须且只允许该路径的新增行、不得有删除行或其它路径 diff）。产物 `poc/unified-layer-stack/reports/legacy-regression.log`（含各命令的 rc 与摘要行）；必填字段与复算关系：日志文件的 SHA-256（复算一致）+ `sha256sum -c` 的 `OK` 行数 + 三域用例计数。**本 AC 必须可被单命令触发**（禁止「只在 PoC 目录里自测」的盲区）。

> AC-14 修订（planner，2026-12-24，处置 feedback-20261224-001）：①去掉 `PROJECT_CLOCK` 前缀；③`-t .` 改 `-t compiler/tests`；⑤明确纯增量例外按差异语义判定（该命令可返回非零）。其余 AC 不变。
- [ ] **AC-15（**非阻塞**）第二层真实无工具 LLM 表现对照**：命令 `RDDF_LIVE=1 python3 poc/unified-layer-stack/run_poc.py run --scenario live-world-assisted --live --out poc/unified-layer-stack/reports/live` ⇒ rc=0（**缺凭据/预算不足时本 AC 标 `skipped` 并记录原因，不得因此使其它 AC 失败**）；产物 `.../live/live-e2e-report.json`；必填字段：`replay_mode="non_deterministic_model"` / 各臂的分母 / 失败样本路径 / `cpc`（0 正确时为 `undefined`）/ `semantic_blind_spots`；**明确排除**：本 AC **不**宣称知识对语义质量的严格因果提升，性能与成本**不**写成硬阈值（只要求字段齐全与 `undefined` 分支存在）；默认 `verify` 矩阵**不依赖网络**。

### ADR AC-MAP → 本提案 AC 的映射（须无孤儿、无多余）

| 来源 | ADR AC 编号 | → 提案 AC |
|---|---|---|
| `ADR-knowledge-002` | AC-MAP-1 / 4 | AC-1 / AC-14 |
| `ADR-knowledge-002` | AC-MAP-2 / 3 / 5 / 6 | AC-2 |
| `ADR-knowledge-002` | AC-MAP-7 | AC-14 |
| `ADR-knowledge-002` | AC-MAP-8 | AC-3 |
| `ADR-knowledge-002` | AC-MAP-9 | AC-4 |
| `ADR-knowledge-002` | AC-MAP-10 | AC-5 |
| `ADR-knowledge-003` | AC-MAP-1 / 2 / 3 / 6 | AC-6 |
| `ADR-knowledge-003` | AC-MAP-4 | AC-7 |
| `ADR-knowledge-003` | AC-MAP-5 / 7 / 8 | AC-8（AC-MAP-8 的 `world_conflict` 部分 → AC-7） |
| `ADR-knowledge-004` | AC-MAP-1 / 2 / 3 | AC-9 |
| `ADR-knowledge-004` | AC-MAP-4 | AC-1 |
| `ADR-knowledge-004` | AC-MAP-5 / 6 / 7 / 8 | AC-10 |
| `ADR-knowledge-005` | AC-MAP-1 / 2 / 3 | AC-11 |
| `ADR-knowledge-005` | AC-MAP-4 / 6 | AC-12 |
| `ADR-knowledge-005` | AC-MAP-5 | AC-4 |
| `ADR-knowledge-005` | AC-MAP-7 | AC-7 |
| `ADR-knowledge-005` | AC-MAP-8 / 9 | AC-13（`UL6` 确定性重放部分 → AC-10） |

⇒ 共映射 **35 条 ADR AC-MAP**（10 + 8 + 8 + 9），无孤儿（每条 ADR AC-MAP 至少被一个提案 AC 覆盖）、无多余（提案 AC 不声称覆盖任何未列出的 ADR AC）。**映射完备性本身由 AC-1 的守卫 `mapping_coverage_no_orphan` 断言**：以脚本比对「ADR 全文中的 `AC-MAP-n` 集合」与「本表声明的映射集合」，两者必须相等，且提案 AC 集合与本表右列集合必须相等。

