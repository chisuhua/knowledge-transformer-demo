# ADR-knowledge-004 · Unified Layer PoC 最小 Store、跨域桥接与工件生命周期

## 元数据

| 项 | 值 |
|---|---|
| Status | **Draft** |
| Date | 2026-12-24 |
| Author | architect session |
| Parent | `ADR-knowledge-002-unified-layer-poc-architecture`（Draft）、`ADR-knowledge-003-unified-layer-certificate-assess`（Draft） |
| 关联 change | `unified-layer-stack-poc`（**已实施并归档** 2026-12-24；归档目录 `openspec/changes/archive/2026-12-24-unified-layer-stack-poc/`；**单 change 不拆分**，见 improvement `.rddf/improvements/unified-layer-stack-poc.md` D7） |
| AC 映射 | 待 planner 立项后回填 change AC 编号 |
| 审稿报告 | 第 1 轮：`.rddf/reviews/ADR-knowledge-004-unified-layer-store-lifecycle.md`；**修订轮：`.rddf/reviews/ADR-knowledge-004-unified-layer-store-lifecycle-revision-review.md`**（oracle 3 轮，含 1 轮极窄闭合确认 + critic 1 轮；修订轮 BLOCKER 已逐条闭合并经 oracle 复审确认闭合；当前保持 Draft 待用户决定转 Proposed） |

## 背景与问题

用户要在多个 design 编译运行之间复用领域知识库与世界知识，因此仅有单次 run 内的内存图不足；但若按完整 research `Knowledge Store` 一次实现，又会把多租户、全量治理队列、派生图缓存和 L5/L6 审核平台一并拉入 PoC。另一个直接代码约束是：原 `project.py` 终态artifact 投影会在 `artifacts/` 中写出 `validation.passed=true`，`handoff.py` 也会直接在图目录写 `handoff.json`。仅在 run 外层标 `publishable=false` 不能阻止下游绕过外层读取这些正式外观文件。

经代码核实，在 design 图中注入 `EXT/DRIVER` 也不能替代跨域约束机制：原生 I8/P4 只覆盖特定引用与 `relaxes` 关系，不能通用否决候选 OPTION；多数角色 `read_scopes` 不含 EXT，example Prompt-K2 也不传 EXT，且注入会改变图哈希链并引入 Bundle 与 EXT 双源。

意图与范围边界（含用户最新确认）：

- 扩展**最小持久权威 Knowledge Store**；编译论证图作为 run 内可重建快照，不进权威 `arguments/`。
- sidecar `KnowledgeConstraintBundle` 与 `DesignGroundingReport` 是 PoC 唯一跨域主载体，**不写 `EXT/DRIVER`**。
- 门禁失败时允许在隔离临时沙箱跑完整草稿投影，但 run 目录只保留单个显式诊断包装，不保留裸正式产物或 `handoff.json`。
- 正式发布对齐现有 example 同级终态链，明确记录 `s7_release=not_evaluated`；通过 staging 全绿后原子提升。

## 决策

**唯一决策**：在 PoC 内实现一个外部注入 `store_root` 的最小持久权威 Store（持久 sources/claims/turns/governance/world/proposals/world_usage_log），配合 run 内可重建派生图快照与 sidecar Bundle/Report 单源桥接，并以 `official → staging → release` 原子状态机和单文件 `diagnostics.json` 隔离非发布结果。

### 一、最小持久 Knowledge Store（是，显式扩展）

`store_root` 由调用方注入；代码包内只放只读 seed fixtures，运行时不把可变 Store 写在代码目录中。目录与合同：

| 子目录 | 持久内容与边界 |
|---|---|
| `sources/` | 原始源字节或文本及完整 SHA-256，不可变；任何源字节变化形成新源哈希 |
| `claims/` | 不可变 L1 锚定 claim（含 content_type、provenance、模态/hedge/条件、初始状态）；与 knowledge QA 的四节点 JSON 图分开存储 |
| `turns/` | 最小编译批次元数据：`turn_id`、提交后的 `view_version`、父 `view_version`、`claimset_hash`、固定时钟写入时间、源快照哈希；`view_version` 仅在原子提交后单调递增 |
| `governance/` | 仅为本 ADR 显式声明实现的迁移类型记录 append-only 事件（首版支持 `verified`、`withdrawn` 与 `superseded`；operator 只能是 `human` 或非模型白名单 `rule:*`，`review_record` 与 `scope/grounds` 必填）。每条事件**显式绑定 `base_view_version` 与 `turn_id`**（与 `turns/` 外键一致），按 `view_version` 投影 `effective_status`，不宣称覆盖 K42 全表 |
| `world/` | W1–W3 条目内容版本及 append-only 修订/撤回/取代记录，含 `world_ref`、`version`、`registry_version`、`status`、`world_tier`、`source_domain`、`source_ref`、`as_of`、`valid_until`、`scope`、`review_record`；内容与生命周期事件使 `registry_version` 单调递增且与 `view_version` 正交 |
| `proposals/` | **唯一一份** append-only 世界提议日志：`proposal_id`、模型来源与调用哈希、提议内容、状态（`proposed/accepted/rejected`）、审核记录。`review_queue` 只是 `status=proposed` 的查询投影，不建第二数据目录 |
| `world_usage_log/` | 只由外层编排器根据 ADR-003 使用意图通过 `put_if_absent` 写入的 append-only 记录，返回持久化 receipt；`assess()` 不读不写 |

**写入与晋升规则**：

- LLM 直接写入 `sources/claims/world/governance` 均被 Store API 拒绝；模型只能经 ADR-002 决策四的**层外 hypothesis side channel**向 `proposals/` 提交提议（Store 记录写入来源通道与调用哈希，且每次写入事件自动进入该 run 的提议污染事件集）。提议进入 `world/` 必须经人工或已登记规则审核，追加新 `world` 内容版本与审核记录并递增 `registry_version`，不修改提议历史。
- 已撤回、取代或未审核的 world 条目不能被选为当前 active 外部前提；历史固定 `registry_version` 重放读取该时点快照，不混读未来事件。
- 每个 run 在自身目录保存当次实际使用的授权 KB/world 视图快照（或完整内嵌、内容寻址且受哈希保护的全部记录），保证只读该 run 目录即可重放 `assess` 与 Gate，不依赖日后已变化的可变 `store_root` 路径。

### 二、派生论证图、检索对象与跨 run 复用

- 编译论证图快照放在 run 目录 `derived/arguments/<artifact_hash>.json`，含 `derived_only=true`、完整依赖元组（源/Store 快照哈希、`view_version`、`registry_version`、`evaluation_time`、规则与工具版本、权限指纹）与完整 SHA-256。它**不写入 Store `arguments/`**，是 research 按 Turn 持久 `arguments/` 合同的显式 PoC 裁剪。
- **与 research `knowledge_store_spec.md` §3.1 存储合同的完整差异集**（PoC Store 只是最小实验合同，**不是** research 合同的子集实现；不得被读成「除 `arguments/` 外与 research 一致」）：

  | research 目录 | PoC 对应 | 差异性质 |
  |---|---|---|
  | `claims/` | `claims/` | 同名同职责（L1 锚定 claim） |
  | `edges/` | 无独立顶层权威目录 | **缺席**：关系/冲突/supersession 边为 run 派生对象 |
  | `concepts/` | 无独立顶层权威目录 | **缺席**：概念对齐中间产物为 run 派生对象；概念的权威表述落在 `claims` 的引用属性上 |
  | `norms/` | 无独立顶层权威目录 | **缺席**：规范/规则中间产物为 run 派生对象；预注册绑定的权威登记落 `governance/` 与 RuleBinding 登记表 |
  | `inferred/` | 无独立顶层权威目录 | **缺席**：推断产物为 run 派生对象，可重算 |
  | `arguments/` | `derived/arguments/<artifact_hash>.json`（run 内） | **裁剪**：不进持久 Store（见上一条） |
  | `documents/` | `sources/` | **改名**：原始源字节 + 完整 SHA-256；`documents` 元数据并入 `turns/` 与源清单 |
  | `turns/` | `turns/` | 同名同职责，PoC 取最小字段集（视图时点锚点） |
  | `governance/` | `governance/` | 同名同职责，PoC **只实现本 ADR 显式声明的最小迁移类型集**，不宣称覆盖 K42 全表 |
  | `world/` | `world/` | 同名同职责（W1–W3 条目与 append-only 修订/撤回/取代） |
  | `world_usage_log/` | `world_usage_log/` | 同名同职责（外层 `put_if_absent` 写入） |
  | `current_view/` | 无独立目录 | **缺席**：当前有效视图是派生投影，按 `view_version` 从 `claims/` + `turns/` + `governance/` 重算（`effective_status` 的投影依赖治理记录，故 `governance/` 不可漏），不建事实源目录 |
  | （research 无） | `proposals/` | **新增**：假设提议的单源 append-only 日志（`review_queue` 仅为查询KT 视图投影） |
  | （research 无） | 无 Store 目录 | **PoC 新增的 world 冲突登记是 run 内对象**（`derived/governance/world_conflicts.json`，见决策四），**不建 Store 目录**；代价是未消解冲突**不跨 run 继承**（该残留已在 ADR-003 的 KT-K72 PoC 特化中登记） |

- 跨 run 派生图缓存默认关闭。跨 run 源知识复用通过第二进程/第二 run 重新读取持久 `claims/world` 并重新编译验证；派生缓存只在后续 P1 单独开启并验证依赖元组与审计不漏记。
- 检索候选包、`KnowledgeConstraintBundle` 的运行实例、角色 `BundleView`、检索/评估临时子图与缓存均为运行瞬态对象，存于 run 目录，不进入 `claims/` 或 `world/`。

### 三、跨域桥接：`RuleBinding` 与单向 sidecar 哈希链

1. **唯一主载体与单向链**：

   ```text
   冻结 Store 视图 → KnowledgeConstraintBundle
     → 角色/阶段可见的 BundleView → prompt K2 块（含块哈希）
     → 模型输出候选 design 图 → 确定性求值 → DesignGroundingReport → Gate
   ```

   - `KnowledgeConstraintBundle` 是冻结输入；`DesignGroundingReport` 只能由确定性求值器生成，模型禁写，且不是第二事实源。
   - 发布前在锁定后的 staging 图上重新求值并核对 Report 的输入图哈希。Bundle/Report/envelope 使用完整 SHA-256；design 原生 `h()` 的 16 位截断哈希另存为 `native_design_hash`，两种字段与口径不得混用。
   - PoC **不生成也不修改 design `EXT/DRIVER` 节点**；原 design 图 schema 不变。是否在未来引入 EXT 投影须另立 ADR，一次性处理原生 REQ/DRIVER/assesses 投影、角色可见性、哈希链和 Bundle 单源再生。

2. **`RuleBinding` 封闭 schema**：**顶层键集合精确固定为 12 个**（JSON Schema `additionalProperties: false`）：

   ```text
   rule_id, rule_version,
   binding_status(registered | human_approved | candidate),
   source_ref { claim_id 或 world_ref（二者互斥）, source_hash, anchor, quote },
   target_path（白名单字段路径）, operator（白名单算子）,
   selector(scalar | list_all | list_none),
   expected（与算子签名匹配的类型化值）, scope（条件与适用范围）,
   mandatory(bool), required_support（首版恒为 null）, on_unknown="block"
   ```

   - `source_ref` 子结构同样封闭：`claim_id` 与 `world_ref` 为互斥二选一（`oneOf`），`source_hash` / `anchor` / `quote` 必填。
   - 原「selector/quantifier」统一为**一个**顶层键 `selector`，取值枚举固定为 `{scalar, list_all, list_none}`（即原 quantifier 语义）；原「scope/condition」统一为**一个**顶层键 `scope`（承载条件与适用范围）。二者不再拆成两个顶层键。
   - **`required_support` 首版恒为 `null`（保留字段形状、不参与求值）**：非 `null` 取值按结构化「不支持」错误在 schema 阶段拒绝。理由：支持强度的判定已由 ADR-005 的命题级 `allowed_grades` 与叶级 `require_all_document_leaves_verified` 承担；再引入一个规则级支持强度维度会造成**第二个支持强度真源**。若将来确需该维度，须先定清它是「最低要求」还是「精确匹配」、以及与 `allowed_grades` 的优先级，并另立决策。
   - **未知顶层键在 schema 阶段硬拒**（结构输入错误，不进入求值）。这与「业务目标字段缺失 ⇒ 求值结果 `unknown`」是**两件事**：前者是绑定自身结构非法，后者是绑定合法但被求值对象的状态未达。实现不得用 `unknown` 吞掉未知键，也不得用硬拒替代 `unknown`。
   - 首版只实现精确算子：`exact_string_equals`、`string_in_set`、`exact_set_equals`（仅对显式受控字符串编码，不做空白/同义/大小写隐式放宽）、严格数值同单位的 `number_compare`，以及调用原域锚点检查的引用有效算子。档位约束直接用 ADR-005 的显式 `allowed_grades` 集合，不做字符串大小比较。
   - 只有 `registered` 或 `human_approved` 绑定可进入硬门禁；`candidate`（含 LLM 提议）只进提示/诊断通道，既不能 veto 也不能放行。伪造已审核 `rule_id` 但参数/哈希不符按硬输入错误处理。
   - 目标路径不存在、目标类型不符、来源哈希/锚点失效、算子未登记、作用域不可判定或必需评估未编译时，结果为 `unknown`（工具执行异常为 `error`）；`mandatory=true` 时 `fail/unknown/error` 全部阻断锁定。非 mandatory 规则只产生 warning/gap，不 veto。禁止以“未命中任何规则”空集放行预注册义务。

### 四、工件状态机与物理隔离

Run 根固定为 `compiler/runs/unified-layer-poc/<run_id>/`，结构包含 `input_manifest.json` 与输入视图快照、`official/`、`derived/`、`events.jsonl`；仅按需出现 `draft/`、`staging/`、`quarantine/`、`release/`。`derived/` 下另含 **run 内治理登记 `derived/governance/world_conflicts.json`**（未消解 world 冲突登记；ADR-003 的门禁输入来源，**不进 Store**、不建 Store 目录，代价与残留见 ADR-003 的 K72 PoC 特化）。

1. **未通过预发布 Gate：只产单文件诊断草稿**
   - `official/` 候选 design 图保持 ADR-002 §6.1 的候选期状态：已生成 CHOICE 为 `status="pending"` 且 `chosen` 缺省，已生成 ADR 为 `status="proposed"`、`approved_by="self"`（这些必填初始值由候选接纳器在落图时写入，而非缺字段）。主图不得写 `chosen` 或 `defaulted/accepted` 等发布状态，始终通过原 JSON schema。
   - 在 run 目录之外的系统临时沙箱中复制该图，按冻结诊断策略填入临时选择（只写 schema 合法状态 `defaulted` 与候选值，ADR 若需进入全量草稿链则在沙箱内写 `status="accepted", approved_by="self"`；**不伪造** `user_chosen`、人类批准或 self-approval 台账事件），调用未修改的原 `project.py` 完成全套草稿投影（若候选图在结构上不足以完成投影，记录真实非零状态与已生成对象快照，不强求投影假成功）。
   - 仅将投影结果快照内嵌进唯一的 `draft/diagnostics.json`，字段固定为：`diagnostic=true`、`publishable=false`、`synthetic_selection=true`、`selection_policy_hash`、`candidate_graph_hash`、`candidate_attempt_chain_hash`（对应 ADR-002 §6.2 的候选 attempt 哈希链汇总哈希）、`projection_graph_hash`、`gate_report_hash`、`native_project_status`、`loop_stop_reason`、`projection_snapshot`。临时沙箱随退出销毁，run 内不留裸 `draft/graph.json`、裸 `draft/artifacts/` 或任何草稿 `handoff.json`。

2. **预发布 Gate 通过：staging 完整链与原子提升**
   - 发布单元为**整份 handoff（全有或全无）**；逐 CHOICE/逐 OPTION 结果只作诊断报告。进入 staging 的授权条件见 ADR-005；进入 staging 后先完成状态物化并按新图重算 `assess`/Report/`GatePolicy`（见 ADR-005 §三），通过后才启动原生命令链。
   - 在 `staging/` 对按诚实委派策略锁定后的图依次运行 example 同级完整链：`design.validate`（I0–I11 全量）→ `project.py` → `check_artifacts.py` → `ledger.py` → `check_ledgers.py` → `handoff.py` → `check_handoff.py` 与 example 同级产物断言。
   - **post-materialization 重算的 Gate 未通过**、任一原生命令非零退出、报告不一致或提交时图哈希变化：`staging/` 整体移入带 `QUARANTINE.json` 的 `quarantine/failed-staging-*` 保留失败证据（不删证据掩盖失败），`release/` 绝不创建，其中即使已有脚本写出的 `staging/handoff.json` 也不得被标记或复制为发布产物。`QUARANTINE.json` 固定记录：`candidate_attempt_chain_hash`、`loop_stop_reason`（**恒为 `"publishable_candidate_found"`**：进入 staging 的前提即预门禁已找到获准候选，故 quarantine 中不存在其它取值；非该值进入 staging 属非法输入）、独立的 `staging_failure_reason`（区分 post-Gate 哈希不一致与具体失败原生命令）、失败命令或 Gate 报告哈希、`official/` 候选图哈希与 `handoff_publishable=false`。因此 `loop_stop_reason` 只表达修复环是否找到候选，与最终发布结果 `handoff_publishable` 正交。
   - 全部通过后，从源义务与原生检查结果重新确认 `handoff_publishable=true`，在 staging 内最后原子写入 `release-manifest.json`（联结 native `handoff.json` 完整 SHA-256、`native_design_hash`、Bundle/Report/Envelope 哈希、`candidate_attempt_chain_hash`、`loop_stop_reason`、`publication_scope="example_equivalent_handoff"`、`s7_release={"status":"not_evaluated","reason":"poc_scope"}`），然后在同一文件系统上将 staging 目录单次原子 rename 为尚不存在的 `release/`。
   - `handoff_publishable` 由源义务与原生检查计算得出；文件存在性仅用于发布后的双向对账断言，绝不反过来用于计算 Gate。

### 五、模式可见性与执行隔离

- 模式授权：`baseline` 不加载受治理 KB 与 world 前提（知识门禁记 `not_applicable`）；`kb_constrained` 只读指定 KB 视图，默认不读 `world/`；`world_assisted` 干净分支只读 world registry，不读领域 KB；`hypothesis_draft` 分支额外只读 `proposals/` 投影，并受 ADR-002 的分支污染约束。
- 可见性过滤在 Store 读取和候选生成**之前**由访问适配器完成，不允许先全量取出闭包再过滤。权限过滤不能被表述为宿主模型能力面隔离：首轮模型使用无文件/工具后端，只接收渲染后的授权 `BundleView`；若改用带工具宿主，必须另过读隔离能力闸。
- 跨模式结果缓存禁止共享；缓存键覆盖模式、权限/命名空间指纹、Store/源快照哈希、`view_version`、`registry_version`、`evaluation_time`、规则/工具/评估器/prompt 版本及模型 provider/model/请求参数。缓存命中不免除本次消费所需的 `world_usage_log` 审计。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| A. 最小权威 Store + run 内派生图 + sidecar 唯一桥接 + 诊断包装/staging 原子发布 | **采纳** | 支持跨 run 源知识复用与可重放审计，避免把派生缓存当事实源或遗留伪正式草稿文件 |
| B. 不建持久 Store，每次 run 只读内嵌 fixture | 否决 | 无法验证跨 run 知识库复用、world registry 版本演进和提议审核晋升闭环 |
| C. 将派生论证图直接持久进 Store `arguments/` 并默认跨 run 复用缓存 | 否决（PoC 首版） | 与 research 按 Turn 合同生命周期耦合更重，撤回/时点/权限失效面大；P1 可再评估 |
| D. Bundle/Report 与 design `EXT/DRIVER` 同时写入 | 否决 | EXT 不能通用阻断 OPTION，且模型多数不可见、改变 graph hash，并与 Report 形成双源 |

## 后果 / 代价

- **正面**：持久层只保存权威输入与治理事实，派生图可丢弃重建；sidecar 单向哈希链使篡改可检；草稿和 staging 失败现场与正式 `release/` 物理隔离；适配器不污染原域代码。
- **负面**：每个 run 需复制/内嵌授权视图快照，存储量随源和条目规模增长；一域一子进程带来进程启动开销和额外 JSON 包装工作；诊断草稿不是原 schema 可直接消费的独立 artifact 文件，阅读需打开诊断包。
- **风险与缓解**：
  - 快照膨胀与重放自包含冲突 → 首版控制 fixture 规模并记录快照字节数；正式快照内容完整保留，不以性能为由退回只存可变路径。
  - Store API 被绕过直接改文件 → Store 提交写临时目录 + 原子发布文件 + 追加日志哈希，启动与读取时校验清单；测试直接篡改源/世界文件后的拒载。
  - 下游误读 quarantine 中脚本产生的文件 → quarantine 固定独立根、强制 `QUARANTINE.json` 与文档契约，消费者白名单只指向 `release/`。
  - 本篇的组级回滚路径不自足 → 本篇的 PoC Store、sidecar 桥接与工件状态机，与 ADR-002～005、`unified-layer-poc-predicates.md`、`poc/unified-layer-stack/` 及其专属守卫构成**一个原子回滚单位**（见 ADR-002 §五.6）：不允许只撤本篇留下悬空子合同；回滚**不得删除或重写已提交的 append-only Store 历史记录**。

## Verification（可勾选验收判据）

> 立项后回填 change AC 编号；测试使用临时 `store_root` 与临时 run 根，检查文件系统真实状态与字节哈希。

- [ ] AC-MAP-1（最小 Store 与跨 run 源复用）：Store 目录与单源职责符合决策一（含本 ADR 声明的**完整 research 目录差异集**：`edges/concepts/norms/inferred/current_view` 无独立顶层权威目录、`documents→sources` 改名、`arguments` 裁剪至 run 内），`review_queue` 仅为查询KT 视图投影；关闭派生缓存后，第二进程/第二 run 读取同一持久 Store 得到相同 Bundle 与判定。**时间轴限定**：此处「修改任一源字节或 world 条目后旧快照哈希/绑定检查立即失败」指**后续新 run / 新读取消费事件**基于可变 Store 新构造 Bundle 时的行为，与 AC-MAP-7 的**已完成 run** 离线重放不冲突；跨 run 直接写 claims/world 的非授权请求被拒。
- [ ] AC-MAP-2（视图与治理投影）：`view_version` 与 `turns/` 元数据一致且与 `registry_version` 独立推进；未实现状态迁移与无 `review_record/scope/grounds` 的 verified 事件被拒；历史 `registry_version` 重放不读取未来撤回或修订。**治理投影定向断言（两个独立夹具）**：分别追加一条合法 `verified` 事件与一条合法 `withdrawn`（或 `superseded`）事件并各自生成新的 `view_version` ⇒ 新视图的 `effective_status` / active 集合按规则变化，而**旧 `view_version` 重放仍保持原有效状态与判定**（固定视图不得读取未来治理事件）；且这两类治理事件**不改变** `registry_version`（版本轴正交）。
- [ ] AC-MAP-3（RuleBinding 算子与 unknown）：错 quote/源哈希、未知算子、白名单外 `target_path`、类型不符、未绑定目标、`candidate` 绑定伪造 veto/pass、mandatory 字段缺失导致 `unknown` 均按规则阻断或不生效（按属性区分），非 mandatory fail 不 veto；测试无关键词/相似度判定路径。**封闭性定向断言**：注入未知顶层键 ⇒ schema 阶段硬拒（结构错误，**不是** `unknown`）；`required_support` 非 `null` ⇒ 按结构化「不支持」错误拒绝；`required_support=null` 不参与任何支持强度求值（支持强度只由 ADR-005 的 `allowed_grades` 与 `require_all_document_leaves_verified` 决定）。
- [ ] AC-MAP-4（sidecar 唯一与哈希链）：静态守卫确认 PoC 未向 design 图写入 `EXT` 或 `obligates`；篡改 Bundle、BundleView、prompt 块、模型图或 Report 任一字节后重求值或哈希链对账失败；`native_design_hash` 与完整 SHA-256 字段类型格式各自正确且不混用。
- [ ] AC-MAP-5（失败草稿单包装）：Gate 失败时 `official/` 图哈希保持不变且其中 CHOICE/ADR 保持 schema 合法的 `pending`/`proposed`（`approved_by="self"`）；run 内不存在任何裸草稿 `graph.json`、`artifacts/*.json` 或 `handoff.json`；`draft/diagnostics.json` 顶层强制字段（含 `candidate_attempt_chain_hash`、`loop_stop_reason`）齐全且 `diagnostic=true/publishable=false/synthetic_selection=true`，嵌套投影结果可复核，临时目录已清理。
- [ ] AC-MAP-6（staging 原子与隔离）：post-materialization Gate 失败或原生链任一步（含 `handoff.py` 已生成文件后 `check_handoff.py` 失败）失败时 `release/` 不存在，失败目录位于 quarantine 且 `QUARANTINE.json` 含正确 `candidate_attempt_chain_hash`、链末节点对账 `official/`、`loop_stop_reason` 与实际修复环停环结果一致、`staging_failure_reason` 指向本次 post-Gate 或失败命令且 `handoff_publishable=false`；全绿时原子出现的 `release/` 同时含完整 artifacts、`handoff.json` 与 `release-manifest.json`，manifest 中 native 文件哈希、Bundle/Report 哈希、`candidate_attempt_chain_hash`/`loop_stop_reason`（成功闭环为 `publishable_candidate_found`）、`publication_scope` 与 `s7_release` 均一致。
- [ ] AC-MAP-7（自包含重放与模式隔离）：**已完成 run** 仅凭 run 目录内嵌的冻结输入快照离线重放，得到相同评估和 Gate 结果（外部可变 `store_root` 已被删除或修改均不影响该重放；此与 AC-MAP-1 的「后续新 run / 新读取消费事件」时间轴互补且不冲突）；`baseline/kb_constrained/world_assisted` 三臂无法读取非授权命名空间，且互不命中结果缓存。
- [ ] AC-MAP-8（子进程与使用审计）：design 与 knowledge 适配器并发/交替调用无模块污染、无域内新增 `.pyc`、stdout 纯 JSON；超时/非零退出/坏 JSON 分类正确；world 臂的每次规定使用均产生 usage receipt 且同槽位重放幂等，日志写失败阻断发布。
