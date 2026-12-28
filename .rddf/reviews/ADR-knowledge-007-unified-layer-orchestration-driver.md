# ADR-knowledge-007 · 审稿报告

## 审查信息

| 项 | 值 |
|---|---|
| 产物 | `docs/adr/ADR-knowledge-007-unified-layer-orchestration-driver.md`（Draft）+ `docs/architecture/knowledge-e2e-orchestration-driver-contract.md`（机制契约，唯一真源） |
| 审查者 | **oracle**（第 1 轮） |
| 审查域 | **其他审查**（调用方显式声明；产物在 `docs/adr/**` + `docs/architecture/**`，无 `~/.config/opencode/` 前缀路径） |
| 判定行原文 | **`判定: REJECT`**（B1–B12） |
| 轮次 | oracle 第 1 轮（BLOCKER 已修订；按 architect 预算允许 **1 次闭合复审**，只验闭合） |
| critic | 未开始（顺序：oracle 闭合后才走 critic） |

### 意图检查点处置记录

- 意图已定：要解决的问题（第二层前置缺件——仓内无「需求 → 模型 → 候选图 → 层残差 → assess → Gate → 原生发布」编排驱动）与范围边界均在 oracle 输入中显式给出。
- metis 已先行 1 轮（设计前 gap 分析，6 节；输出为材料非判据）；其待确认项 ① ③ ④ ⑤ 经用户问答裁定。
- 用户裁决（2026-12-28）：①–⑧（交付边界/零改四文件/patch 接纳/入口/渲染归属/schema 位置/--out/Route C 多 attempt）；**(a)–(d)**（native_chain 纯增可选参数窄扩展；live-contract 三处最小勘误；DRIVER 窄化取代登记；seed_graph R-α 读法）。
- ⇒ 意图闸门通过，本轮判定成立。

## 第 1 轮 oracle 结论（`判定: REJECT`）

### BLOCKER B1–B12 与处置

| # | 问题摘要 | 处置（修订落点） |
|---|---|---|
| B1 | 双真源漂移：「5 键」实为 6 键；失败映射/CLI/UL 口径两处不一致；ADR 转抄机制字段 | ADR-007 正文收敛为决策 + 指针（删除嵌套键数/字段表复述；见 ADR `:30-61`）；JSON 非对象统一归 `invalid_response_shape`（契约 §1.2/§4.4:29-40,256-264）；`--out` 缺省用默认值、删「缺 --out=2」（契约 §7:409；ADR AC-A9）；UL 口径统一为「不引入 UL1–UL6 之外」 |
| B2 | 判定输入与候选图解耦：静态 `subject`/静态 `argument_graph`/`compiled_target_ids` 恒全/快照无 `design_snapshot_hash`；证书策略三源漂移 | 契约 §2.6:119-140 候选派生 `subject` 投影表 + `sources` 只从 `bundle_view` 可见记录构造（不自抄 source_ref）；§2.7:142-164 `frozen_snapshot` 每 attempt 重算（含 `design_snapshot_hash`；`compiled_target_ids` 按能力位过滤；`scope` 键名映射；`claims_projection`/`world_registry_projection` 按 ID 建 dict）；`certificate_policy` 与 `required_propositions[]` 同源、`proposition_policy_ref="prop:"+id`（string） |
| B3 | `call_meta`/`protocol` 缺运行期上下文与身份字段（AuthorContext/L4 precheck/feedback/base_graph/requirement_snapshot；arm/meta_vars/mode/run_id/layer_gates/bundle/store_root/native_inject_failure） | 契约 §3.2:187-201 `call_meta` 扩为封闭 11 键（含 5 个运行期字段与 null 条件）；§2.2:77-95 `protocol` 扩为封闭 15 键（含 `id_slots`）（`arm`/`meta_vars`/`layer_gates`/`bundle`/`store_root`/`native_inject_failure` 等）；§2.5:112-117 确定性派生 `run_id`/`call_id`/`mode`/`attempt`（排除 bool 等校验）；`meta_vars` 禁词精确机判式 |
| B4 | 错误 taxonomy 缺口：校验异常裸逃逸；`assess`/`Materializer` 领域错误须转门禁阻断而非抛出；端口违约口径自相矛盾；`invalid_response_shape` 在 live 契约 §4.3 无 verdict | 契约 §1.3:42-61 四类错误表 + 5 code 映射 + 异常翻译；领域错误捕获转失败 DTO（不进 staging）；端口违约向上抛（internal error）；用户裁决 (b-2) ⇒ live 契约 §4.3 新增 `invalid_response_shape → verdict=unparseable` 行（`knowledge-e2e-live-contract.md:188`） |
| B5 | 接纳器越权洞：与裁决 ③/R-α 冲突的「新建 CHOICE」；`recommendation` 完整对象要求；REQ 无 `origin`；缺补值后原图 schema/结构校验；`strength` 可降权；边类型/角色无白名单；ownership 边归属；`rules.can_veto`/binding 来源；校验落点与签名 | 契约 §4.2:241-250 角色×字段白名单（R-α：CHOICE 仅由 seed_graph 提供；D-EVAL CHOICE 仅 `recommendation` 完整对象 `{option, reason, flip_condition}`；REQ add `strength` 仅 `"hard"`、update 禁改 `strength`；D-EVAL 允许 `OPTION`/`DRIVER`）；§4.3:252-254 禁写字段扩列；§4.4:256-264 七步（含补值后原图 schema + `referencing.Registry` 校验、隔离子进程 `validate_structure`、`reject_reason` 短码全集）；§4.5:266-272 driver 确定性补 `selected_as`/`rejected_in`/`specifies` 边；§2.4:103-110 seed_graph 最小拓扑（R-α）；§2.6:130-135 规则绑定来源 + `can_veto` + `reference_checker` |
| B6 | 发布/终态链复用 `execute_release_flow` 无法同时满足 `official/` pre-gate、quarantine、字段映射；`knowledge_blocked` 伪字段；无 post-materialization 失败进 quarantine；attempt 台账缺 `loop_stop_reason`；`RecompileLoop.run()` 是模拟骨架 | 契约 §5.4:330-351：**P2 纯增可选参数**（`official_graph`/`probe_graph`/`draft_stop_reason`/`draft_gate_report_hash`/`post_gate_failure`，默认输出逐字节不变）＋ `official/graph.json` 恒 pre-gate ＋ `report_hash` 用 post-materialization 重算 ＋ `native_chain_results={command,exit_code,report_sha256}` ＋ `release_result` 保持 8 键（`staging_failure_reason` 从 `QUARANTINE.json` 断言）；§5.5:353-360 `post_materialization_conditions_ok` 写死公式；§5.2:287-308 禁调 `RecompileLoop.run()`、attempt 元素 = `AttemptRecord.to_dict()` + `parent_attempt_chain_hash` + `loop_stop_reason`；§5.3:327 无候选特殊规则 |
| B7 | per-attempt 时序与 `LayerRunner` 残差 / `rules` 适配未定义；`attempt_chain`/`run_one_arm` 时序矛盾 | 契约 §5.2:287-308 唯一 per-attempt 状态机（基图来源/入口层/L1·L3·L5 角色序/L4 预检/L5 AuthorContext/L6 全量重评/停机/失败归一化）；`LayerRunner.run_layer` 显式传 `parent_residual_chain_hash` + `objects_added` 规则；`RuleResult` 转封闭 dict 含 `recomputed_result`/`target_path`；`reference_checker` 写死 |
| B8 | `build_report` 用 `bundle_view` 必失败；`UnifiedRunEnvelope` 需 prompt 哈希（归 change-B）；UL 调用无落点 | 契约 §2.2:90 `protocol.bundle`（完整冻结 Bundle，`validate_bundle` + 哈希核对）供 `build_report`；§6:397-404 明确 change-A 首版**不装配** envelope（`envelope_hash=None`）、不在 `run_one_arm` 内调 UL 判定（只返回 `ul2_evidence`；AC 与 change-B 调唯一 `evaluate_predicate`） |
| B9 | Store 路径与作用域冲突（`<work_dir>/work/store` vs `<live_run_dir>/work/store`）；`usage_records()` 混历史；`期望收据数` 悬空；复用表漏 `next_occurrence_slot`；T13 无条件非空 | 契约 §2.8:166-171 `protocol["store_root"]` + 解析越界校验（`work_dir` 内或 `<work_dir>.parent/store` 子树）；§5.6:362-369 occurrence（`next_occurrence_slot` 两 stage）+ 本次 run `(occurrence, world_ref)` 键集合实读；`期望收据数` 公式与 live 契约 §2.2:59 勘误同步（用户裁决 b-1）；T13 改断言 `len == 期望收据数`（>0 时非空） |
| B10 | `ul2_evidence` 悬空引用/空集假绿；跨调用并集掩盖错配；路径基准不一；`arm` 宽松 | 契约 §5.8:377-385 从每次端口返回台账字段组装（单次核对后聚合；块哈希按调用时序拼接；`referenced_context_ids` 来自权威 binding `source_ref`；`quote_verified` 规则 + 空集口径 + 反例）；§2.3/§2.8 `arm` enum + 路径基准 `work_dir`（live 契约 §3.1:89 例外注，用户裁决 b-3） |
| B11 | CLI 三角冲突（offline 端口来源/rc 映射/`--live` 先拦截/`--run-id` 未注册/产物句漏字/T14 二选一） | 契约 §7:406-417：`offline_scenarios.py` 新增 `OfflineReplayPort`（返回 patch 文本、写回执文件；driver 不自建默认端口）；`--run-id`/`--case`；`SCENARIO_REGISTRY` + 显式 `registry=` 注入优先；`offline-arms --live` ⇒ rc=2（旧 `--live` 分支前拦截）；rc 映射写死；**不生成** `live-e2e-report.json`；preflight 在任何模型调用/文件覆盖前做冲突检查；T14 统一为失败形态 DTO |
| B12 | 守卫漏列（`test_single_impl.check_semantic_judge`、`.get(...,0)`、`ul<数字>` 名、Gate-like `.exists()`）；AC 空集恒真/离线不可判（禁键文件为空、进程内改 env、`all([])`、work_dir 外零写与临时沙箱冲突、spy、T6 不可构造字段、T14 撞号、`scan_hash` 理由） | 契约 §8:419-428 守卫全列（语义判定 return 只 dict/None + 正面模式；`.get` 禁；命名正则锚点；Gate-like IO helper；白名单文件；`reports/guards.json` gitignored；`test_single_impl` 必跑）；§9:430-447 T1–T14 重写（双新 work_dir + 独立子进程 + 非空文件集、`len(native_chain_results)==7`、spy 断言、T6 端口层 failure_class、LC 口径写全）；AC-A1–A12 同步（ADR `:90-105`）；选项 B 否决理由删 `scan_hash`（ADR 选项表） |

### 用户跨边界裁决（2026-12-28，本轮修订前置）

- **(a)** 允许 `native_chain.py` 纯增可选参数、默认输出逐字节不变的窄扩展（P2 方案）。
- **(b-1)** 给 `knowledge-e2e-live-contract.md` 做 `期望收据数` 公式勘误（`live-contract:59`）。
- **(b-2)** `invalid_response_shape` 归 `verdict="unparseable"`（`live-contract:188`）。
- **(b-3)** `calls[]`/`release_result` 相对路径以 `run_one_arm` 的 `work_dir` 为基准（`live-contract:89` 例外注）。
- **(c)** `DRIVER` 冲突以 ADR-007 窄化取代登记（第二层驱动路径允许 `D-EVAL` 提交 `DRIVER` 候选；第一层不变；不改既有 ADR 正文）。
- **(d)** `seed_graph` 采用 R-α 读法（预声明 `CHOICE.options[]` 槽位与 `DESIGN`/`ELEM`/`MS` 骨架；`D-EVAL` 只为已声明 `option_id` 建 `OPTION` 并写 `recommendation`）。

### 复审请求

请求 **oracle 第 2 轮（闭合复审，1 次预算）**：只验证 **B1–B12 是否闭合**（对照本报告处置表与修订后的两份产物 + `knowledge-e2e-live-contract.md` 三处勘误），以及修订本身是否引入新 BLOCKER。不重审全文、不提出新一轮开放式 finding（除非修订引入新缺陷）。审查域维持 `其他审查`。

## 第 2 轮 oracle 闭合复审（只验 B1–B12）

- 判定行原文：**`判定: REJECT`**
- 闭合：B1、B3、B4、8、B11 已闭合；B2、B5、B6、B7、B9、B10、B12 **未闭合**（并指出本轮修订在 B5/B6/B7/B12 内新引入的硬矛盾）。
- 最小修项：M-B2、M-B5、M-B6、M-B7、M-B9、M-B10、M-B12。
- 预算：oracle 1 轮 + 1 次闭合复审，**已用尽**（第 3 轮须用户批准）。

### 第 2 轮最小修项 → 处置（修订后行号）

| 项 | 问题摘要 | 处置（修订落点） |
|---|---|---|
| M-B2 | `compiled_target_ids`「生成层」悬空；静态 `argument_graph` 与「证书随候选变化」宣称冲突 | 契约 `:149` 写死：`capability_bitmap["L3"]` 为 true ⇒ 全部必需命题，否则 `[]`；ADR `:44`/AC-A7⑥ 收窄为「**规则求值结果**随候选变化；证书档位/可锁性由冻结 `argument_graph` 决定，候选图经 `design_snapshot_hash` 绑定进 `assessment_input_hash`/`result_hash`」 |
| M-B5 | §4.5 `selected_as`/`rejected_in` 端点应为 `OPTION→ADR`；`seed_graph` 边示例自相矛盾；R-α 槽位/id 与原生拓扑未绑定 | 契约 §4.5 `:271-283`：端点改为目标 `ADR.id`、补 `realizes`/`verifies`/`drives`/`serves` 与 L5 后前置校验（`native_topology:<code>` 走 Route C，不进 quarantine）；§2.4 `:104-112`：删 `expresses`/`serves` 示例、写合法骨架边；§2.2 `:95` 新增封闭 `protocol.id_slots`（`need`/`req`/`adr`）并在 §4.2 `:251` 绑定各角色新建节点 id（违反 ⇒ `id_slot_mismatch`）；§4.5 补边幂等（`(from,to,type)` 已存在则跳过） |
| M-B6 | `knowledge_blocked=True`/`draft/diagnostics.json` 无触发点；`post_gate_failure` 下 `native_chain_results` 读取矛盾；公式残留 `report_pre?` 与 P2 哈希口径 | 契约 §5.2 第 8 步 `:319` 补「最终停机且**有合法候选但未发布** ⇒ 调一次 `execute_release_flow(knowledge_blocked=True, official_graph=…, probe_graph=…, draft_stop_reason=…, draft_gate_report_hash=…)`」；§5.3 `:342` 补有候选未发布分支；§5.4 `:361` 收窄 `draft_stop_reason` 合法非空集（`STOP_REASONS` 去掉 `publishable_candidate_found`）；`native_chain_results` 统一为「`evidence` 含非空 `native_chain.commands` 才映射，否则 `[]`」（`:335`、`:350` 附近）；`post_gate_failure` 分支写空 `native_chain` 结构（`:368`）；§5.5 `:372` 删 `report_pre?`，改为 `report_post` 自洽；`official_candidate_graph_hash` 传入 `official_graph` 时按其计算 |
| M-B7 | §5.2 入口互斥（L3 入口一处禁调 `D-SPEC` 一处调）；「第 9 步」错引；模型失败层映射致 L1 失败重入 L3 无 L3 快照；`evaluate_option` 参数名/入参形状错 | 契约 §5.2 `:302-308`：区分 `k==0`/从 `seed_graph` 重入（跑 L1+L3）、重入 L3（有快照只 `D-EVAL`）、重入 L5（只 `D-AUTH`）；`:310` 「第 9 步」→「**第 8 步**」且模型/内容失败记 `layer:"L6"`、`model_failure:<failure_class>`（不进入 L4/assess）；§5.7 `:387` 改 `evaluate_option(option=<CHOICE.recommendation.option>, …, assess_results=<{proposition_id: 原始 assess dict}>)`；§2.7 `:166` 区分 DTO list 与内部 dict |
| M-B9 | `put_if_absent(...)` 省略号 ⇒ 可能裸抛 `StoreError`（不在四类错误内） | 契约 §5.6 `:380` 写死参数公式：`uses=[{"purpose":"assess_world_citation","result":f"{stage}:{proposition_id}:{assess_raw['availability']}"}]`、`assessment_input_hash=assess_raw["trace"]["assessment_input_hash"]`、`result_hash=sha256_ref(canonical_json(assess_raw))` |
| M-B10 | `ul2_evidence` 缺逐次核对（跨调用并集可掩盖错配）；T13 留空集旁路 | 契约 §5.8 `:393` 加逐次核对四条（`set(actual)==set(rendered)`、`render_block_hashes==request_block_hashes`、`content_hash_mismatches==[]`、`rendered⊆expected`），违例按 §1.3 第 4 类端口违约向上抛（§1.3 `:49` 同步）；T13 `:462` 删「或显式断言空集口径」，固定断言 `referenced_context_ids` 非空 |
| M-B12 | live-contract 勘误撞 `boundary_diff_zero` 且与 AC-A5/§8 白名单互斥；`check_semantic_judge` 放行条件写错 | 契约 §8 `:436` + ADR `:15`/`:98` 写死「三处勘误 + ADR-007 + 驱动契约属 **change-A 立项 base SHA 之前**的前置文档基线提交」，AC-A5/§8 白名单仅约束 base 之后的实施改动；契约 `:440` 按 `_BOOLISH` 改精确表述（`return` 不得为 `Name`/`Attribute`/`Call`/`Compare`/`BoolOp`/`UnaryOp`/`Constant`，只允许 dict 字面量或 `None`） |

### 非阻断文字修订

- ADR `:13` 审稿报告「（待建）」已删；`:48`「盖误」改「勘误」；ADR `:101` AC-A8 已补 draft 分支与 `native_chain_results=[]` 断言。

### 状态

- **待用户裁决**：oracle 预算已用尽（1 轮 + 1 次闭合复审，第 2 轮仍 REJECT）。候选路径（见会话回复）。
- critic（arch 档）尚未发起（顺序：oracle 闭合 → critic）。

## 第 3 轮 oracle 闭合复审（用户特批，只验 M-B* 七项）

- 判定行原文：**`判定: REJECT`**
- 闭合：**M-B2、M-B6、M-B9、M-B10 已闭合（4/7）**；未闭合：**M-B5、M-B7、M-B12（3/7）**。
- 未闭合点均为单行级硬矛盾（非文字瑕疵），已按最小修项落盘：

| 修项 | 证据 | 处置（修订落点） |
|---|---|---|
| M-B5 | driver 补 `serves` 边缺 `graph.schema.json` 条件必填 `how`（`minLength: 4`），正例发布路径会过不了自身强制的 schema 门 | 契约 `:281`：补 `serves` 固定携带 `how="delegated_policy_serves_need"`（模型已有同边则幂等保留原 `how`） |
| M-B7 | 第 3 步「重入 L5 只 `D-AUTH`」与第 6 步 `D-AUTH` 重复执行，且第 3 步先于第 5 步 L4 precheck 重跑 | 契约 `:307`：重入 L5 在第 3 步不调模型，转第 5 步重跑 L4 precheck，由第 6 步冻结 `AuthorContext` 并**唯一调用一次** `D-AUTH`；`:302` 括注同步 |
| M-B12 | `:440` 允许 `return None`，但 `ret.value` 是 `ast.Constant(value=None)` 属 `_BOOLISH`，`test_single_impl.py:179` 必判红 | 契约 `:440`：删「或 `return None`」，改为「只允许 `return {…}` dict 字面量或**裸 `return`**；`return None` 同样判红」 |

- 文档守卫复跑：`compiler/tests/test_doc_terminology.py` + `test_adr_metadata.py` **17 passed**。
- 状态：**待用户裁决** —— oracle 预算（含特批第 3 轮）已用尽，本轮 REJECT；是否再批准一次仅核对上述 3 行 diff 的微复审，或直接进 critic（arch 档）。

## 第 4 轮 oracle 微复审（用户特批，仅核 3 处修补行）

- 判定行原文：**`判定: APPROVE`**
- 3 处修补全部闭合：M-B5（`:281` `serves` 固定 `how`，符合 `graph.schema.json:945-957` `minLength:4` 与 `ETYPE` OPTION→NEED）；M-B7（`:302`/`:307` 消除 `D-AUTH` 第 3 步重复执行，统一由第 6 步唯一调用，先经第 5 步 L4 precheck）；M-B12（`:440` 允许 dict 字面量或裸 `return`；`return None` 属 `ast.Constant` 判红）。
- 无新引入硬矛盾。
- **oracle 审查闭环**：第 1 轮 REJECT（B1–B12）→ 第 2 轮闭合复审 → 第 3 轮闭合复审（用户特批）→ 第 4 轮微复审 APPROVE（用户特批）。
- 下一步：发 **critic（arch 档）**（预算 1 轮 + 1 次闭合复审）；通过后请用户批准并收口（Status→Proposed、提交四文件、给 planner 切换命令）。

## critic（arch 档）第 1 轮

- 判定：**REJECT**（`mergeable: no`，`scope_exceeded: false`）；预算：1 轮 + 1 次闭合复审。
- **BLOCKER 1**：契约 §5.6（`:380-382`）+ ADR 决策二（`:48`）把 world 使用审计窄化为「仅最终 pre-gate attempt + post-materialization」，与 `ADR-knowledge-002:121`「每次独立评估/世界使用按 ADR-003 生成对应 occurrence 审计」、`ADR-knowledge-003` §五「不得漏记」冲突且未登记窄化取代；且该窄化已写进 `live-contract:59` 勘误（尚未提交）。二选一须回用户裁决：(i) 登记取代（用户裁决 (e)），或 (ii) 改公式为全 attempt 审计（同步改 `live-contract:59`）。
- **SHOULD_FIX**：
  1. 无合法候选全失败终态为 DTO-only（三落点枚举外）未登记；「停机原因写入 gate_decision.reason_codes」措辞与 §1.3/§5.7 分列口径偏离 —— 随裁决一并登记；
  2. §2.4 `expected_choice_ids` 允许超集 vs §5.7 取值路径未定义 ⇒ 钉死 `expected_choice_ids == [seed CHOICE id]`（违反 ⇒ `seed_input_invalid`）；
  3. ADR 后果章未显式登记新文件并入 ADR-002 §五.6 原子回滚单位。
- **NITS**：§1.1/§5.4 复述 DTO/`release_result` 键清单处注明「封闭校验用，漂移以 live-contract §2.2 为准」；审稿报告 `:29`「14 键」应为 15 键（含 `id_slots`，已随后修订）。
- 状态：**待用户裁决 BLOCKER 1 的 (i)/(ii)**。

### critic 第 1 轮 → 修订（用户裁决：选 A 全 attempt 审计）

| 项 | 处置（修订落点） |
|---|---|
| **BLOCKER 1**（world 使用审计窄化） | 用户选 **A**：契约 §5.6 改为**全 attempt 审计**（对每个已执行 `assess` 的 attempt 的 pre-gate 结果按 `attempt_index=k` 写 `put_if_absent`，物化后加 `post_materialization`）；`期望收据数` 等价式改为对全部 attempt 求和 + 可选 post 项；`knowledge-e2e-live-contract.md:59` 勘误同步改为「每个已执行 `assess` 的 attempt」；ADR 元数据追加裁决 + 决策二 `:48` + AC-A6 `:99` 同步。不登记窄化取代 |
| SHOULD_FIX 1（无候选终态 DTO-only / 停机码分列） | ADR 已知残留新增 ⑧（无合法候选全失败终态为三落点枚举外 DTO-only 形态）与 ⑨（`gate_reason_codes` 只放 Gate 原因码，停机码入 attempt 台账与 `release_result.loop_stop_reason`） |
| SHOULD_FIX 2（`expected_choice_ids` 超集二义） | 契约 §2.4 `:108`：钉死 `gate_policy.expected_choice_ids == [seed CHOICE.id]`（空集/超集 ⇒ `seed_input_invalid`） |
| SHOULD_FIX 3（回滚路径） | ADR 风险与缓解段补「回滚路径：新增文件并入 ADR-knowledge-002 §五.6 的原子回滚单位」 |
| NIT 1 | 契约 §1.1 `:24` 与 §5.4 键清单处注明「封闭校验用，漂移以 live-contract §2.2 为准（AC-A1/AC-A11 抓红）」 |
| NIT 2 | 本报告 `:29`「14 键」改「15 键（含 `id_slots`）」 |

- 文档守卫复跑：`test_doc_terminology.py` + `test_adr_metadata.py` **17 passed**。
- 下一步：请求 **critic 闭合复审**（预算内 1 次，只验 BLOCKER 1 闭合 + 新 diff 是否引入新 BLOCKER）。

## critic（arch 档）第 2 轮 · 闭合复审

- 判定行：**`判定: APPROVE`**（`mergeable: yes`、`scope_exceeded: false`）；`review_profile`：继承第 1 轮 arch。
- 闭合验证：第 1 轮 BLOCKER 1（world 使用审计窄化）已闭合——契约 §5.6 `:380` 全 attempt 写入公式、`:382` 等价式全 attempt 求和、`live-contract:59` 勘误、ADR `:15`/`:48`/`:99` 四处一致，与 ADR-002:121、ADR-003:137 方向一致，未登记窄化取代；3 条 SHOULD_FIX 与 2 条 NIT 均已闭合；新增 diff 未引入新 BLOCKER。
- critic 预算用尽（1 轮 + 1 次闭合复审）。
- **双审闭环**：oracle（4 轮，第 4 轮 APPROVE）+ critic（2 轮，第 2 轮 APPROVE）。
- 待办：用户批准 → Status Draft→Proposed → 前置文档基线提交（live-contract 勘误 + ADR-007 + 驱动契约 + 本报告）→ 切 planner 立项 change-A。

## 收口

- 2026-12-29 用户批准：ADR-knowledge-007 `Status: Draft → Proposed`；本报告 + ADR-007 + 驱动契约 + `knowledge-e2e-live-contract.md` 三处勘误作为 change-A 立项 base SHA 之前的前置文档基线提交。
