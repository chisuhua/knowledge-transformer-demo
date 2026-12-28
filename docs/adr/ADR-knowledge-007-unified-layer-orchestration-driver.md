# ADR-knowledge-007 · Unified Layer Stack PoC 可运行编排驱动（change-A）的架构决策

## 元数据

| 项 | 值 |
|---|---|
| Status | **Proposed** |
| Date | 2026-12-28 |
| Author | architect session（本仓库） |
| Parent | `ADR-knowledge-002-unified-layer-poc-architecture`（Draft，§一/§五/§六.1/§六.2 由本文落地，不改其正文）、`ADR-knowledge-006-unified-layer-live-e2e-harness`（Proposed，§一 固定 change-A 产物契约）、`ADR-knowledge-003/004/005`（Draft，复用其 `assess`/Store/Gate，不改） |
| 关联 change | **change-A**「可运行编排驱动」：**待 planner 立项**（立项后回填 change 目录与 AC 映射；当前无对应 change 目录与 improve 草稿，不预占名字）；**后继依赖**：change-B（ADR-knowledge-006） |
| AC 映射 | 待 planner 立项后回填 change AC 编号 |
| 审稿报告 | `.rddf/reviews/ADR-knowledge-007-unified-layer-orchestration-driver.md` |
| 机制契约真源 | `docs/architecture/knowledge-e2e-orchestration-driver-contract.md`（change-A 的接口/字段/协议/接纳器/失败映射/CLI/自测样例唯一真源）；返回 DTO 字段仍以 `docs/architecture/knowledge-e2e-live-contract.md` §2.2 为准 |
| 用户裁决 | 2026-12-28：①change-A 只做「确定性编排驱动 + 可注入 `model_port`」（离线验收；真实通道/凭据/报告 schema/`e2e/` 归 change-B）；②`gate.py`/`assess.py`/`rules.py`/`ul.py` 零 diff，新模块落 `unified_layer_poc/` 内、不开新顶层目录；③模型输出 = 结构化 JSON patch，唯一接纳器只写候选图角色允许字段；④入口 `run_one_arm` + 离线 CLI 场景 `offline-arms`；⑤prompt 渲染与 prompt/context 哈希、台账归 change-B provider；⑥候选 patch schema 新增 PoC 侧 `schema/candidate_patch.schema.json`；⑦`offline-arms` 的 `--out` 默认 `compiler/runs/unified-layer-poc`，测试可传临时目录；⑧Route C 多 attempt 真跑（离线至少 2-attempt）。**跨边界裁决**：(a) 允许 `native_chain.py` 纯增可选参数、默认输出逐字节不变的窄扩展；(b) `knowledge-e2e-live-contract.md` 做三处最小勘误（`期望收据数` 公式、`invalid_response_shape` 归 `verdict="unparseable"`、`calls[]`/`release_result` 相对路径以 `work_dir` 为基准）；三处勘误与本 ADR/驱动契约文档属 **change-A 立项 base SHA 之前的前置文档基线提交**（契约 §8），须先 commit 再立项/实施；(c) `DRIVER` 冲突以 ADR-007 声明窄化取代（第二层驱动路径允许 `D-EVAL` 提交 `DRIVER` 候选；第一层不变），不改既有 ADR 正文；(d) `seed_graph` 采用 R-α 读法：预声明 `CHOICE.options[]` 槽位与 `DESIGN`/`ELEM`/`MS` 骨架，`D-EVAL` 只为已声明 `option_id` 建 `OPTION` 并写 `recommendation`（不改裁决 ③）。**critic 第 1 轮后追加裁决**：world 使用审计按 `ADR-knowledge-002:121` / `ADR-knowledge-003` §五做**全 attempt 审计**（每个已执行 `assess` 的 attempt 的 pre-gate 结果 + 物化后 post-materialization 重算均写 `world_usage_log`，`期望收据数` 对全部 attempt 求和；不登记窄化取代） |

## 背景与问题

ADR-knowledge-006 §背景与 §一 已把第二层「真实 LLM 对照」拆为 change-A（前置）/ change-B 并固定 change-A 的**产物契约**（机制契约 §2.2 DTO + `model_port` 由 change-B 的 `e2e/provider.py` 单点写入 raw）。若不交付 change-A，change-B 的实跑验收项只能记 `not_verified`。

仓内**不存在**「需求 → 模型 → 候选图 → 层残差 → `assess` → `GatePolicy` → 原生发布」的驱动（取证见 ADR-knowledge-006 审稿报告）：

1. `orchestrator.py` 全是零件（`next_occurrence_slot` / `build_run_envelope` / `pollution_verdict` / `ConflictRegistry`），无 run 入口；
2. `layers.py:193-221` 的 `LayerRunner.run_layer` 消费**预给 delta**，不调模型；
3. `matrices.py` 的 `_load()` 只加载 `kb_view.json` 与预构造 `candidate_graph.json`（`fixed_responses.json` / `requirement_snapshot.json` 零代码引用）；
4. `recompile.py` 的 `RecompileLoop` 是**模拟骨架**（预吃 `failure_sequence`、伪造 `design_candidate_hash`、`feedback_packet` 传空视图），不能原地充当真实重编译主环；`gate.Materializer`、`native_chain.execute_release_flow`、`store.Store` 均已有零件但无人装配。

风险：不冻结「唯一装配 + 唯一接纳器 + 端口协议」就会写出第二套规则/Gate/assess 副本（撞单实现纪律），或让驱动自己联网/读凭据/写 raw（撞守卫），或 stub 直接返回预构造候选图（重演第一层的语义空洞）。

## 决策

**唯一决策**：在既有 PoC 包内新增**唯一编排驱动** `unified_layer_poc/driver.py`（唯一入口 `run_one_arm`、唯一接纳器 `apply_candidate_patch`）与 PoC 侧 `schema/candidate_patch.schema.json`，把「种子输入 → 模型 → 候选图 → 层残差 → `assess` → `GatePolicy` → 原生发布」装配成**可离线验收的确定性流程**；模型调用只经注入的 `model_port`；既有 `gate.py` / `assess.py` / `rules.py` / `ul.py` **零改**；新增离线 CLI 场景 `offline-arms`。字段级定义全部以机制契约（`knowledge-e2e-orchestration-driver-contract.md`）为唯一真源，本文不转抄。

### 一、边界与唯一装配

- **change-A / change-B 分工**（用户裁决 ①⑤）：change-A 交付驱动、接纳器、patch schema、离线场景与测试；prompt 渲染、prompt/context 哈希、台账、`e2e/`、报告 schema、真实通道与凭据归 change-B。
- **唯一装配**：driver 只调用既有公开函数（清单见机制契约 §6），不得复制 `matrices._knowledge_gate` 等私有装配，不得重写规则/证书/门禁判定。
- **路线 A 输入差分**：三臂共享处理前 `seed_input`（种子图 + 需求快照哈希），各臂候选图由模型 patch 生成。
- **R-α 种子拓扑**：`seed_graph` 由 L0 确定性提供 `CHOICE`（`status="pending"`、`chosen` 缺省）与其 `options[]` 槽位、`DESIGN`/`ELEM`/`MS` 骨架；`NEED`/`REQ` 由 `D-SPEC`、`OPTION`/`DRIVER` 由 `D-EVAL`、`ADR` 由 `D-AUTH` 产；`selected_as`/`rejected_in`/`specifies` 边由 driver 在 L5 后按冻结规则确定性补。⇒ 对 ADR-knowledge-002 §6.1 第 1 步的「新建 CHOICE 补值」在 change-A 路径**窄化**为「CHOICE 由 seed_graph 提供」（不改 ADR-002 正文）。

### 二、入口、状态机与判定耦合

- 唯一入口 `run_one_arm(*, seed_input, bundle_view, model_port, work_dir)`；返回 DTO 字段以 ADR-knowledge-006 机制契约 §2.2 为准。错误分四类（输入非法抛 `StructuredInputError`／候选·命题门禁不通过转失败 DTO／模型·内容失败记 11 类 `failure_class`／端口违约向上抛），映射见机制契约 §1.3。
- **每 attempt 重算候选派生输入**：`subject` 的 `opt`/`req`/`ref` 从当前候选图确定性投影（`sources` 仅从 `bundle_view` 可见记录构造，不自抄 `binding.source_ref`）；`frozen_snapshot` 含 `design_snapshot_hash = sha256_ref(canonical_json(current_graph))`，`certificate_policy` 由该命题的 `required_propositions[]` 策略项同源提取；`compiled_target_ids` 取 `capability_bitmap["L3"]` 位（true ⇒ 全部必需命题，否则 `[]`）⇒ **规则求值结果**随候选变化；证书档位/可锁性由冻结 `argument_graph` + `BundleView` 投影决定（不随候选变化），候选图通过 `design_snapshot_hash` 绑定进 `frozen_snapshot_hash`/`assessment_input_hash`/`result_hash`（哈希绑定随候选变化）。
- **Route C 真实时序循环**（禁止调用 `RecompileLoop.run()`）：driver 只复用 `recompile` 纯函数（`next_reentry_layer` / `failure_fingerprint` / `feedback_packet` / `attempt_chain` / `STOP_REASONS`）；L4 失败重入 L3、仅 L5 失败重入 L5 且重跑 L4 precheck、逐 attempt 追加 `derived/candidates/attempt-<k>/graph.json`、停机原因只取 `STOP_REASONS`。每 attempt 时序见机制契约 §5.2。
- **发布链的窄扩展**（用户裁决 (a)）：`native_chain.execute_release_flow` 纯增可选参数（`official_graph` / `probe_graph` / `draft_stop_reason` / `draft_gate_report_hash` / `post_gate_failure`），默认参数下既有行为与第一层输出逐字节不变；`official/graph.json` 恒存 pre-gate 图，staging 用物化图；post-materialization Gate/哈希不一致 ⇒ 既有 quarantine 路径。`native_chain_results` 映射为 `{command, exit_code, report_sha256}`；`release_result` 保持 8 键（`staging_failure_reason` 从 `QUARANTINE.json` 断言）。细节见机制契约 §5.4–§5.5。
- **不装配 `UnifiedRunEnvelope`、不在 `run_one_arm` 内调 UL 判定**：DTO 与 `published` 均不消费 envelope，其 `input_manifest` 所需 prompt 制品哈希归 change-B，不得编造；driver 只组装并返回 `ul2_evidence`，UL 谓词由 AC 测试与 change-B 调唯一 `ul.evaluate_predicate` 验证。
- **Store 与收据**：Store 根 = `protocol["store_root"]`（解析须在 `work_dir` 内或其 `store/` 同父子树；change-B 传 `<live_run_dir>/work/store/<sample_key>`）；`usage_log_receipts` 由本次 run 的 `(occurrence, world_ref)` 键集合从 Store 实读，**覆盖全部已执行 `assess` 的 attempt（`attempt_index` 落 occurrence 键）与物化后重算**（全 attempt 审计，遵循 ADR-knowledge-002:121 / ADR-knowledge-003 §五）；`期望收据数` 按 `knowledge-e2e-live-contract.md` §2.2 勘误公式可复算。

### 三、`model_port` 协议与唯一接纳器

- `model_port.call` 的 `call_meta`（含 `requirement_snapshot` / `base_graph` / `author_context` / `l4_precheck` / `feedback_packet`）与返回键表见机制契约 §3；传输/协议失败由 provider 以 9 类 `failure_class` 返回，内容解析/形状 2 类由 change-A 接纳器判定，合流为 11 类封闭枚举。
- 唯一接纳器 `apply_candidate_patch`：封闭 `candidate_patch.schema.json`；R-α 角色允许集（`D-SPEC` ∈ {NEED, REQ}；`D-EVAL` ∈ {OPTION, DRIVER} + CHOICE 仅 `recommendation`；`D-AUTH` ∈ {ADR}）；禁写字段整批拒收（不静默剥离）；补值（新 ADR ⇒ `status="proposed"`/`approved_by="self"`）；补值后过原图 schema（jsonschema + `referencing.Registry`，不 import 域模块）与隔离子进程结构检查；失败映射 `unparseable_response` / `invalid_response_shape`，不 fail-open。细节见机制契约 §4。
- **`DRIVER` 冲突登记**（用户裁决 (c)）：第二层驱动路径允许 `D-EVAL` 提交 `DRIVER` 候选，**窄化取代** ADR-knowledge-002:93 / ADR-knowledge-004:89 的「PoC 不生成/修改 design DRIVER」在本路径的适用；第一层不变；不改既有 ADR 正文。
- **gate_decision / UL2**：`gate_decision` 聚合与 `gate_reason_codes`（只放 Gate 原因码）见机制契约 §5.7；`ul2_evidence` 自每次端口返回的台账字段组装（先单次核对再聚合，块哈希按调用时序拼接，不从 `calls[]` 回取），`quote_verified` 只核到冻结 `Bundle` 锚点一致性（见已知残留）。

### 四、CLI 与验收分层

- 新增 `run --scenario offline-arms`（独立 `SCENARIO_REGISTRY`，不改 `MATRIX_REGISTRY`）；`--out` 默认 `compiler/runs/unified-layer-poc`；`--run-id`、`--case` 可选；`--live` 与 `offline-arms` 同用 ⇒ rc=2；`offline-arms` 退出码：published=0 / 未发布=3 / 输入非法=2 / 内部异常=1；**不生成** `live-e2e-report.json`。
- 离线端口 `OfflineReplayPort` 落 `unified_layer_poc/offline_scenarios.py`（返回 patch **文本**，强制过接纳器；端口写回执文件，driver 不写 raw、不自建默认端口）。
- 全部验收为**离线确定性**；真实 LLM 属 change-B。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| A. 新增 `unified_layer_poc/driver.py`（唯一入口 + 唯一接纳器）+ PoC 侧 patch schema + `offline-arms` 场景 + `native_chain.py` 纯增可选参数 | **采纳** | 唯一同时满足：不改既有四文件、模型只经端口、离线可机判、发布流单一实现不被复制 |
| B. 扩展 `matrices.py` 复用 `_knowledge_gate` 装配 | 否决 | 耦合私有 `_knowledge_gate` 与预构造 fixture，改动第一层证据语义（`scan_hash` 变化对 A/B 两者都会发生，不构成区分理由） |
| C. 将编排逻辑内联进 `run_poc.py` | 否决 | 入口与编排耦合、不可单测；`run_poc.py` 是守卫扫描面且已有 `--live` 委派职责 |
| D. 新开子包/顶层目录 | 否决 | ADR-design-011 §1 目录清单未登记、用户裁决不新开顶层目录 |
| E. change-A 自己联网 / 复用 `LlmApiBackend` 或 `examples/live_common.py` | 否决 | 违 ADR-knowledge-002:97 与 change-B 职责边界；撞守卫网络黑名单；`LlmApiBackend` 丢 raw / 不查 `tool_calls` / model 取配置自报值 |
| F. 模型输出自由文本、由驱动解析成候选图 | 否决 | 不可判定、不可复算；无法机判 `invalid_response_shape` |
| G. 只做单 attempt，不接 Route C | 否决 | ADR-knowledge-002 §6.2 已定有界重编译主环；用户裁决多 attempt 真跑（离线 ≥2-attempt） |
| H. 在 ADR 正文转抄 DTO / 字段表 | 否决 | 第二真源必漂；DTO 以 `knowledge-e2e-live-contract.md` §2.2 为准，本文只给指针 |
| I. 直接调 `RecompileLoop.run()` 充当真实 Route C 主环 | 否决 | 它是模拟骨架（合成 `design_candidate_hash`、空视图滤反馈、预吃 `failure_sequence`）；会让「多 attempt 真跑」假成立 |
| J. 保留静态 `subject` / 静态 `argument_graph` | 否决 | 规则/证书不读候选变化 ⇒ 每 attempt 失败指纹相同，Route C 数学上退化；须每 attempt 重算候选派生输入 |
| K. 让 `driver.py` 自带默认离线端口或 `offline-arms` 直接返回预构造候选图 | 否决 | 前者违反端口注入职责，后者重演第一层「注入预构造候选图」的语义空洞；应返回 patch 文本并经唯一接纳器 |
| L. 先把 pre-gate 图直传现有 `execute_release_flow` 或事后改写 `official/graph.json` | 否决 | 前者 staging 的 `pending` CHOICE 必被原生命令拒绝，后者篡改 pre-gate 证据（违 ADR-knowledge-002 §6.1 第 4 步）；改走纯增可选参数的窄扩展 |

## 后果 / 代价

**正面**：补齐 change-B 的前置缺件——「模型 → 候选 → 层残差 → assess → Gate → 发布」首次有可运行、可离线复算的装配路径；端口协议与唯一接纳器冻结后 change-B 的 `provider.py` 有确定对接面；既有四文件零改 ⇒ 不产生第二套判定；离线场景提供确定性回归面（多 attempt、`attempt_chain`、`usage_log_receipts` 实算、发布/阻断/quarantine 多态）。

**负面**：新增 driver / offline_scenarios / adapters 纯增 / `native_chain.py` 可选参数进入守卫扫描面（`scan_hash` 变化）；`seed_input.protocol` 与 `assess_inputs` 显式化大量冻结输入，离线夹具需新造；每 attempt 重算 subject/快照与 Route C 时序使离线测试复杂度上升。

**风险与缓解**：复制判定/第二装配 ⇒ 机制契约 §6 唯一复用表 + 守卫；驱动联网/写 raw ⇒ 新模块无网络 import + 端口单点写入 + 违约向上抛；stub 返回预构造候选图 ⇒ 强制经 `apply_candidate_patch` 走 patch 文本；吞失败假绿 ⇒ 11 类失败映射 + 失败形态 DTO + 不得 fail-open；候选修改不影响规则/证书 ⇒ 候选派生 subject 与 `design_snapshot_hash` 绑定；参数/输出不确定 ⇒ 冻结 `evaluation_time`/时钟/派生 `run_id`/`call_id` + 不同 `PYTHONHASHSEED`/TZ/LANG 子进程确定性探针；`native_chain.py` 扩展破坏既有输出 ⇒ 默认参数下逐字节不变列入 AC。**回滚路径**：本次新增文件（`driver.py`、`offline_scenarios.py`、`adapters/design.py` 纯增、`native_chain.py` 纯增可选参数、`run_poc.py`、`schema/candidate_patch.schema.json`、测试）并入 ADR-knowledge-002 §五.6 的原子回滚单位（change 整体回滚，不半途保留部分文件）。

**已知残留（不修，只登记）**：① 第一层矩阵仍注入预构造候选图（ADR-knowledge-006 已登记，本文不改第一层）；② `ADR-knowledge-002/003/004/005` 仍为 Draft；③ 真实 LLM 通道与报告 schema 不在本文范围（待 change-B 交付）；④ 诊断 author 旁路（`provisional_draft=true`）首版不实现（ADR-002 §6.1 为可选增强；`call_meta.phase` 首版恒 `"candidate"`）；⑤ `quote_verified` 只核到冻结 `Bundle`/`BundleView` 锚点一致性，KG2 原源切片核验留待后续/原域适配；⑥ `DRIVER` 与既有 ADR 正文的冲突以本文窄化取代登记（不改既有正文）；⑦ `poc/unified-layer-stack/reports/guards.json` 为 gitignored 文件，测试自动重写，不入提交；⑧ 无合法候选的全失败终态（全 attempt 模型失败 / `evaluation_input_error` 无候选）为 DTO-only 形态，不在 `ADR-knowledge-002:122` 三落点枚举内（不写 `official/`、`draft/diagnostics.json`、`release/`、`quarantine/`），只留 DTO 与 attempt 台账；⑨ 停机原因码与 Gate 原因码分列：`gate_reason_codes` 只放 Gate 原因码，停机码入 attempt 台账与 `release_result.loop_stop_reason`。

## Verification（可勾选验收判据）

> 全部为离线确定性 AC（stub 或 `OfflineReplayPort`；不需凭据、不触网）；「不得仅凭 rc=0」——每条须断言具体字段/恒等式/反例。机制契约 §9 的 T1–T14 为本章 AC 的判据自测样例。

- [ ] **AC-A1（入口、DTO 与错误分类）**：`run_one_arm(*, seed_input, bundle_view, model_port, work_dir)` 签名冻结；返回键集恰等于 `knowledge-e2e-live-contract.md` §2.2 的 DTO 键集合且可 JSON 序列化；5 个 `StructuredInputError.code` 各配至少 1 个具体反例（含嵌套 `gate_policy` 错型、`view_version` 不符、`store_root` symlink 逃逸）；端口违约（抛异常/键集错/路径越界）向上抛而不伪装模型失败。
- [ ] **AC-A2（model_port 协议与数据流恒等式）**：`model_port.call` 签名与 `call_meta`（含 `requirement_snapshot`/`base_graph`/`author_context`/`l4_precheck`/`feedback_packet` 及 null 条件）/ 返回封闭键表一致；driver 调用前后端口返回文件字节不变（driver 不写 raw）；`meta_vars` 白名单键且值不含臂名；`DTO.rendered_context_refs == sorted(set(各次端口返回 rendered_context_refs 的并集))` 且不从 `content` 文本正则提取；AST/运行时探针证明新模块无网络 import、不读凭据 env。
- [ ] **AC-A3（唯一接纳器正反例矩阵）**：正例（`D-SPEC` add NEED/REQ 且 REQ `strength="hard"`、`D-EVAL` add OPTION（id ∈ CHOICE.options）+ update CHOICE `recommendation` 完整对象、`D-AUTH` add ADR）过接纳器且补值正确（ADR `proposed`/`self`；CHOICE 保持 `pending`/`chosen` 缺省）；负例矩阵（非 JSON / JSON 非 object / 多键缺键 / `role` 不符 / `base_graph_hash` 不符 / 重复 add ID / update 目标缺失或重复 / 改 `id`·`type` / `REQ.strength="soft"` / update REQ `strength` / 禁写字段 / 违禁边类型 / 边缺条件必填 / 悬空引用 / 空 patch / 补值后违原图 schema 或结构检查）全部 `ok=False`、`graph is None`、入参图深比较不变、`failure_class` 对应 `unparseable_response` / `invalid_response_shape`。
- [ ] **AC-A4（offline-arms 确定性与正反态）**：两个独立子进程（不同 `PYTHONHASHSEED`/TZ/LANG）+ 两个全新 `work_dir` 跑同一输入 ⇒ `{相对路径: 文件 sha256}` 字典完全相等且非空；至少覆盖 published（rc=0）与 gate-blocked（rc=3）两态；产物 `*.json` 文件列表非空且顶层键与 `knowledge-e2e-live-contract.md` §8.6 禁键交集为空（若含 `replay_mode` 值 ≠ `non_deterministic_model`）。
- [ ] **AC-A5（零改造边界与 `native_chain` 窄扩展）**：`gate.py`/`assess.py`/`rules.py`/`ul.py` 相对立项 base SHA **零 diff**、`GatePolicy` 签名不变；**change-A 立项 base SHA 之前**已提交 `knowledge-e2e-live-contract.md` 三处勘误与本 ADR/驱动契约文档（前置文档基线提交，契约 §8；base 之后 `git diff -- docs/architecture docs/adr` 不含这些文档）；**base 之后**的实施改动/新增文件不越出机制契约 §8 白名单（`driver.py`、`offline_scenarios.py`、`adapters/design.py` 纯增、`native_chain.py` 纯增可选参数、`run_poc.py`、`schema/candidate_patch.schema.json`、测试）；不新开顶层目录；`native_chain.py` **默认参数**下既有测试与第一层矩阵输出逐字节不变；`EXPECTED_MATRICES` 与既有测试全绿；9 条 `GUARD_IDS` 不变且全绿；不改归档提案、不改 ADR-knowledge-002/003/004/005 正文、不改 `docs/architecture/unified-layer-poc-predicates.md`。
- [ ] **AC-A6（Store 隔离与 usage 实算）**：所有 `Store` 实例 root 解析在 `work_dir` 内或其 `store/` 同父子树；`usage_log_receipts` 由本次 `(occurrence, world_ref)` 键集合从 Store 实读（不混入前次/他样本），覆盖全部已执行 `assess` 的 attempt 与物化后重算（键含 `attempt_index`），重复 `put_if_absent` 幂等；`len(usage_log_receipts) == 期望收据数`（公式按 `knowledge-e2e-live-contract.md` §2.2 勘误）；`work_dir` 与声明 `store_root` 之外的持久仓库目录/外部持久 Store 字节哈希不变（系统临时沙箱退出即销毁）。
- [ ] **AC-A7（Route C 有界环与真实重评）**：固定响应队列下：① Turn 0 规则失败 → Turn 1 修复后发布（`release_present=true`）；② Turn 1 修好 A 但破坏原本通过的 B ⇒ 仍被拦；③ 仅 L5 失败 ⇒ 重入 L5 且重跑 L4 precheck；④ 连续相同指纹 ⇒ `repeated_failure_fingerprint`（`len(records)==2`）；⑤ 逐 attempt 不同失败 ⇒ `max_attempts_exhausted`（`len(records)==max_candidate_attempts`）；⑥ 候选图变化确实改变**规则求值结果**且 `design_snapshot_hash` 进入 `assessment_input_hash`/`result_hash`（非静态重放；证书档位按冻结 `argument_graph` 不随候选变化）；旧 attempt 快照不被覆盖，`attempt_chain` 与 `recompile.attempt_chain` 同口径。
- [ ] **AC-A8（失败语义与发布链边界）**：port 失败 / 空响应 / 非法 patch ⇒ 结构化失败 DTO（无候选不继续 assess：spy 断言 `assess.assess` 与 `rules.evaluate` 调用次数 0）；`assess` 领域错误（world 冲突/中间节点攻击）捕获 ⇒ Gate 阻断不抛；`unsupported_choice_set` / `no_preselected_option` 不进 staging；有合法候选但未发布 ⇒ `draft/diagnostics.json` 且 `release_result.loop_stop_reason ∈ STOP_REASONS` 去掉 `publishable_candidate_found`；`post_gate_failure` 与 `knowledge_blocked` 下 `native_chain_results=[]`；`native_inject_failure="check_handoff"` 与 post-materialization 不一致均进 quarantine（`release/` 不存在、`release_result.release_present=false`、`loop_stop_reason="publishable_candidate_found"`、`QUARANTINE.json` 含 `staging_failure_reason`）；无候选失败不写 `official/graph.json` 与 `draft/diagnostics.json`。
- [ ] **AC-A9（CLI 契约）**：`run --scenario offline-arms --out <dir>`：缺 `--out` 解析为默认 `compiler/runs/unified-layer-poc`（默认值测试只断言解析结果，真跑传临时目录）；未知 scenario=2、目录已存在=2、`offline-arms --live`=2、published=0、未发布=3；`SCENARIO_REGISTRY` 不破坏 `MATRIX_REGISTRY` 断言与显式 `registry=` 注入语义；`RDDF_LIVE` 不被读取；不生成 `live-e2e-report.json`。
- [ ] **AC-A10（守卫兼容）**：新模块在 `_runtime_files()` 内且不新增/不改 9 条守卫；Gate-like 函数名不调 `.exists()`/`.is_file()`/`.is_dir()`；无 `.get(..., 默认值)` 的未求值字段写法；新测试不引入 `UL1–UL6` 之外的 `UL[0-9]+` 字面量；无域模块同进程 import；`pytest compiler/tests/test_single_impl.py` 与 `poc/unified-layer-stack/tests/test_guards.py` 全绿（`reports/guards.json` 由测试自动重写、不入提交）。
- [ ] **AC-A11（change-B 消费冒烟）**：按 `knowledge-e2e-live-contract.md` §2.2 字段级对账（无悬空引用，同该契约 §9 T14 口径）；`ul2_evidence` 含 `ul.py:70-88` 所需全部字段；`gate_decision` 的 `per_choice` 非空且 `handoff_publishable` 与 `reason_codes` 按机制契约 §5.7 聚合；`release_result` 恰 8 键；`native_chain_results` 元素为 `{command, exit_code, report_sha256}`；发布正例断言 `len(native_chain_results)==7` 且全 `exit_code==0`、`evaluate_predicate("UL2", ul2_evidence)["passed"] is True`。
- [ ] **AC-A12（判据自测样例与 preflight）**：机制契约 §9 的 **T1–T14** 全部按期望结论通过；同 `work_dir` 二次运行由 preflight 在任何模型调用/文件覆盖前拒绝（二次运行 `calls` 为空、`release/` 旧字节不变）；所有 AC 均以字段/恒等式/反例断言，不单凭 `rc=0` 或文件存在。
