# design E2E · Patch 协议与运行日志

> 配套决策：`docs/adr/ADR-design-001-e2e-flow.md`
> 用途：定义模型输出的结构化信封、原子提交规则、幂等/隔离/基线校验，以及可重放的事件台账。

## 1. 角色输出 = 结构化 patch，不是自由文本

模型只产语义；状态跳转、重试判定、权限校验**一律归 runner**。每个角色每次调用返回一个 `RolePatchEnvelope`：

```json
{
  "run_id": "run-<uuid>",
  "stage": "S1_SPEC_DRAFT",
  "role": "specifier",
  "instance": "specifier-1",
  "base_graph_hash": "sha256:…",
  "context_hash": "sha256:…",
  "provider": "opencode-go",
  "model": "<providerID/modelID>",
  "prompt_hash": "sha256:…",
  "ops": [
    {"op": "add_node", "node": {"id": "N-001", "type": "NEED", "...": "..."}},
    {"op": "add_edge", "edge": {"from": "V-001", "to": "N-001", "type": "expresses"}},
    {"op": "set_field", "node": "C-001", "field": "status", "value": "pending"}
  ],
  "finish_reason": "stop",
  "raw_output_hash": "sha256:…"
}
```

**模型语义输出与 runner 回填的分工**（`ADR-compiler-001` 同步）：

- `ops` 是**模型语义输出**（协议级 op 动词仅 `add_node` / `add_edge` / `set_field`，见 `ADR-compiler-001` 的 K1 协议块）；模型不计算哈希。
- 其余信封字段（`run_id` / `stage` / `role` / `instance` / `base_graph_hash` / `context_hash` / `provider` / `model` / `prompt_hash` / `finish_reason` / `raw_output_hash`）由 runner 回填或按协议校验（`provider` / `model` / `finish_reason` 来自后端观测）。**条件键 `g2_rev`**（仅含 `relaxes` 边的提交批）同样由 runner 从台账有效 `gate_decision(gate=G2)` 事件的 **`rev`**（G2 闸门代次计数）回填，且须等于当前有效 G2 代次；模型自报不采信（解析处剥离后按台账重填）。
- 信封键集 = **封闭并集**：基础 **12 项**（旧称「11 项」为计数笔误；以本节示例为唯一基础口径，不增删基础字段）∪ {`g2_rev`}，**13 键封顶**。`g2_rev` 为**条件键**：仅当提交批 `ops` 含 `add_edge` 且 `edge.type == "relaxes"` 时必填（`type(v) is int` 正整数；`bool` / `0` / 负数 / 字符串 / 浮点 / `None` 拒；值须等于当前有效 G2 代次 = `gate_decision(gate=G2).rev`），**最终信封**无 `relaxes` 时禁止携带（带即拒；**模型原始 JSON 的自报值由 runner 在解析处剥离，不构成违反**）；其余未知顶层键一律拒绝；`backend` / `prompt_ref` 不得进信封；未来新增任何字段仍须 ADR + D 条目 + 升 `protocol_version`。**被校验对象 = runner 组装的最终信封**；域侧纯函数入参 `(envelope, ops, current_g2_rev|None)`、输出结构化错误 `{code, stage, role, offending_op, reason}`。口径见 `ADR-design-001` **D31**。

## 2. 提交规则（原子、幂等、防越界）

| 规则 | 说明 | 拒绝示例 |
|---|---|---|
| **原子提交** | 流式 token 只作传输；完整解析后在**临时图**上一次性应用并校验，成功才替换主图 | 解析失败 / 半截 JSON → 整包丢弃 |
| **基线校验** | `base_graph_hash` 必须等于当前图哈希 | 过期基线（并行角色已改图）→ 拒绝，要求重取上下文 |
| **幂等** | 同 `(run_id, ops)` 重复提交不产生新节点 | 重试导致 ID 重复 |
| **ID 命名空间** | 每个角色/实例分配独立 ID 前缀区间，禁止跨实例复用 | 两个 Architect 都写 `O-003` |
| **禁止根替换** | 不允许删除/替换 `raw_requirement`、`VOICE`、`SH`、已冻结快照 | 模型"重写"用户原话 |
| **写前鉴权** | 按 `role × stage × 字段` 校验（见 §3） | Specifier 写 DRIVER；Author 写 NEED |
| **`relaxes` 批的 G2 代次引用** | 提交批 `ops` 含 `add_edge` 且 `edge.type == "relaxes"` ⇒ 信封必填 `g2_rev`（正整数，由 runner 取自台账有效 `gate_decision(gate=G2)` 事件的 `rev`，且须等于当前有效 G2 代次；无有效 G2 事件 ⇒ 拒批、**禁填默认值**）；**最终信封**无 `relaxes` 时**禁止携带** `g2_rev`（模型原始 JSON 自报值由 runner 解析处剥离）；违反 ⇒ 域侧校验拒收（结构化错误） | 缺 `g2_rev` / `g2_rev=true` / `g2_rev` 非当前代次 / 无 `relaxes` 夹带 `g2_rev` / 无 G2 事件 |
| **阶段子集校验** | 提交后立即跑 `validate_stage(stage)`，不是全量 | 中间态跑 I2 必红 |

## 3. 鉴权矩阵的落点

字段级权限直接取自 `设计编译器架构方案.md` §6.1 / §6.2，落到 `apply_patch` 的判定顺序：

1. `stage` 是否允许该 `role` 执行（如 S3 只收 Architect）
2. `ops` 触及的节点类型 / 边类型是否在该角色写集内（**含条件化写集**：`role_write_allowlist.json` 的 `conditional_grants` —— `writer=kernel` ∧ 节点满足 **P7** ⇒ 内核可写该架构选型题的载体字段；同一字段在**值层题**上仍归原写集，偏离 **D25**）（Specifier：NEED/REQ/ASSUME/`CHOICE.question|options[].label|options[].difference|options[].impact[]|deadline_stage|default_if_silent`；Driver：DRIVER/TENSION/`CHOICE.options[].consequence`；Evaluator：assesses/recommendation）。**`options[].impact[]` 必须归 Specifier**：I7 只读该字段，无归属则 I7 恒不触发，或被迫由 Author 越权代写（违反源方案 §6.4）。
3. **架构选型题的三步序列（偏离 D25 / D26；顺序不可颠倒；三个信封）**：该题由**内核**建骨架、再由 **Evaluator** 写语义内容、最后内核回填派生字段 ——
   ① **内核 `add_node`**：`id` / `options[]`（= 该图 `OPTION` 全集；其中 `option_id`/`label`/`consequence` **① 即可派生**，而 **`difference` ① 不可派生**——它的基准是 `recommendation.option`，此刻**尚不存在** ⇒ ① 只能写**占位串 `"待派生"`**（⚠️ 哨兵值：出现即表示该题尚未派生完成））/ `deadline_stage` / `status=pending`，`default_if_silent` 此刻**不可写真值**（它等于 `recommendation.option`，而 `recommendation` 还不存在）⇒ 以**空串占位**写入（**① 的占位清单只此一项**——内核写集只覆盖它）；`question`/`decider`/`beneficiary` 属 C 类四字段 ⇒ **归 ② Evaluator 写**（内核无权写它们；**BL-18 闭合，2026-12-22**）；⚠️ **`difference` 不适用空串占位**（schema 对它要求 `minLength ≥ 2` ⇒ 空串非法）；
   ② **Evaluator `set_field`**：`recommendation`（含 `option`/`reason`/`flip_condition`）+ C 类四字段（`question`/`decider`/`beneficiary`/`proxy_note`）；
   ③ **内核 `set_field`**：`default_if_silent` := `recommendation.option`（**定义式**）**与全部 `options[].difference`**（按 ADR-010 §2 规则派生；基准 = `recommendation.option` ⇒ **只能在 ③ 派生**）。
      ⇒ **op 寻址约定**（本批写死，否则数组元素无法寻址）：③ 的 `options[].difference` 写入用 `field: "options[<option_id>].difference"`（`option_id` = 目标 `OPTION.id`），**一个信封内 N 个 op**（N = 该题候选数）；**鉴权按去下标的路径模板匹配** —— `options[<option_id>].difference` 的模板 `options[].difference` 命中 `role_write_allowlist.json` 的 `CHOICE.options[].difference`；⚠️ **不得**用「整数组替换」形态（那会触及未授权的 `options` 路径 ⇒ 整包拒绝）。
   ⇒ **重评时 ③ 必须与 ② 同批重抄**（**重评的可判触发点** = ADR-010 §6 的 `ARCH_RECOMMENDATION_VIOLATED` / `ARCH_SUBJECT_UNDERIVABLE` ⇒ 回 **S4 EVALUATE**）（`recommendation` 一变，`default` 若不同步即违反 **I12⑥**）⇒ ③ 重抄的范围 = `default_if_silent` **与全部 `options[].difference`**（推荐项一变，全部候选的 `difference` 基准都变 ⇒ 全部过期）；
   ⇒ **中间态规则**（与 ADR-010 §1 同表）：① 之后 `options[].difference` 仍是**占位串** ⇒ **AC5 的 difference 半边记 `skipped`**（与 ⑥⑦⑧ 同级）；③ 之后才是终值；
   ⇒ **同一提交的信封只允许一个 `role`**（本协议 §2）⇒ ①②③ 必须是**三个信封**，顺序即上表。
   ⇒ **派生细则与空 `costs`**（偏离 D21）：`label` 含 `OPTION.id`（保证同题内唯一）、`difference` 分段输出并按 **Unicode 码位序**规范化、`consequence` 按 `costs` 原序拼接（细则见 `ADR-design-010` §2，不另造副本）；**`costs` 为空数组** ⇒ **整次物化 FAIL** 并报 `MISSING_OPTION_COSTS`，**回 S3 补 `costs`**（不 reopen G2、不消耗用户额度），**不得**占位、也**不得**「跳过该候选、其余照常入题」（那是被 D24 废掉的过滤形态）。
   - **每步提交后跑什么（中间态规则，偏离 D25 / D26）**：
     | 步 | 该信封后图的状态 | 该步提交后应跑的校验 |
     |---|---|---|
     | ① | **物化中**（`default_if_silent` 为空 ⇒ 载体未完整） | L1 只校验**本信封已写字段的类型与授权**；**S4 的 I12⑥⑦⑧ 记 `skipped`（不判）** |
     | ② | **物化中** | 同上；**I12⑤ 的 `recommendation` 合取项此刻开始判** |
     | ③ | **物化完成**（`default_if_silent` 非空） | L1 + `validate_stage("S4")` **全集**（含 ⑥⑦⑧） |
     ⇒ ① 的 L1 **只校验本信封已写字段**（**不要求 schema `required` 全齐**）：`default_if_silent` 以**空串占位**写入（内核写集只覆盖它；`question`/`decider`/`beneficiary` 归 ② Evaluator 写，**BL-18 闭合**）；占位期 ⑥⑦⑧ 不判（**不可判定 ≠ 通过**：③ 之后必须判）。
     ⇒ **同型先例**：S1 的「`consequence` 未填 ⇒ 不满足最终 schema」由 `validate_stage("SPEC_DRAFT")` 的 draft 校验兜住（`design-e2e-stage-validation.md` §3.2）⇒ S4 的同型规则即本条。
   - **写权分类与条件化写集（偏离 D25）**：内核（`writer=kernel` ∧ 节点满足 P7）写 `id` / `options[]` 的 `option_id`/`label`/`difference`/`consequence` / `deadline_stage` / `default_if_silent`（**不授** `options[].impact[]`，D22）；S4 Evaluator（`writer=evaluator` ∧ P7）写 C 类四字段 `question`/`decider`/`beneficiary`/`proxy_note`（`recommendation` 已在 evaluator 写集内）；`chosen`/`status`/`info_snapshot_hash` 仍内核专属。这是对 allowlist 现状的**显式覆写**（`question`/`deadline_stage`/`default_if_silent` 原判给 S1 specifier ⇒ 对架构题时序倒置）；**值层题同名字段维持 specifier / driver 不变**；每个字段只有一个合法写入者（完整分类见 `ADR-design-010` §2.1，不另造副本）。
   - **主体准入（偏离 D25③）**：`decider`/`beneficiary` ∈ `SH.id`、`decider` 的 SH `can_express=true`、`proxy_note` 非空且只准引用受益人的 `V-*`/`N-*` id —— 图侧判据真源见 `ADR-design-010` §4 **I12⑦**（本文不展开定义副本）；该图不存在 `can_express=true` 的 SH ⇒ 图级报 `ARCH_SUBJECT_UNDERIVABLE`。
   - **`status` 与 `id` 口径（偏离 D26）**：架构题 `status=defaulted` **仅当**其 G2 事件 `basis=self_approved`（图内 `defaulted` 与 `silent_default` 不可区分 ⇒ 校验器须带 `--events`；不带 ⇒ 该题记 `skipped`、**不可判定 ≠ 通过**）；`silent_default` 档**不适用**于架构题。重开时按 **P7** 复用既有架构题 `id`，否则从 `C-001` 起取该图未占用最小号（**不得 `C-000`**）；覆写用 `set_field`（协议**无 `remove_node`**）⇒ `pending` 期间 **I12③ 不激活**（`chosen` 无法清空，G2 必然覆写）。
4. `chosen`/`status` 是否只有内核算写
5. 是否触碰冻结快照或根字段

任一不满足 → 整包拒绝，返回结构化错误（`{code, stage, role, offending_op, reason}`），供 runner 决定重试或升级。

**校验函数落点（偏离 D31④）**：域侧纯校验函数落 `workflow-transformer/design/`（kernel 零 diff；同 `patch_auth` 条件化写集走域数据的先例）——**登记为对 `ADR-design-011` §1「patch 鉴权归 kernel」的局部偏离**（信封类型/键集规则仍属通用协议，但 `relaxes` 触发与 `g2_rev` 取值含 design 域语义，`kernel/**` 无 design 词汇守卫禁止写 `relaxes`）；接线点 = `examples/design-e2e/harness.py` 的 `_run_phase`（`parse_ops` 之后、`apply_ops` 之前）；已知缺口与声称口径见 §4（当前不声称已强制）。

## 4. 事件台账（重放与审计的唯一凭据）

每次调用追加一行 JSONL 到 `compiler/runs/<run_id>/events.jsonl`。**每一条改变图的记录都必须带完整 `ops`（或不可变内容引用）与变更前后图哈希**，否则日志无法重放：

```json
{"ts":"…","event":"run_clock","run_id":"…","clock":"1970-01-01T00:00:00Z","source":"injected|restored"}
{"ts":"…","event":"run_started","run_id":"…","backend":"host-session|llm-api","backend_source":"default|explicit","profile":"standalone|host-isolated|plugin","backend_resolution":"profile-default|probe-fallback|explicit"}
{"ts":"…","event":"capability_probe","run_id":"…","probed_backend":"host-session|llm-api","probe":"P-1|P-2|P-3|P-4|P-5|P-6|P-7a|P-8","result":"pass|fail|undecidable","detail":"…"}
⚠️ **2026-12-23 追加（`ADR-design-013`）**：`probe` 值域扩出 **P-7a**（读侧能力**事前闸**，**致命**）与 **P-8**（系统面读侧不可读，**非致命但必须记录**）⇒ 判据形态与后果见 `ADR-design-002` §4 表与 `ADR-design-013` §2 / §3；⚠️ **不新增事件名**（仍由 `capability_probe` 承载）；⚠️ **P-7b**（逐调用事后断言）**不是探测项** ⇒ 其结果落 **`isolation_canary` 事件**（本节事件表已有），**不**进 `capability_probe` 的 `probe` 值域。
{"ts":"…","event":"model_retry","backend":"host-session|llm-api","session_id":"…","cause":"rate_limited|session_reclaimed|transient"}
{"ts":"…","event":"isolation_canary","run_id":"…","role":"…","canary_id":"…","leaked":false}
⚠️ **2026-12-23 追加（`ADR-design-013` P-7b）**：`canary_id` 的**取值约定**须能编码**观察面**（`上下文投影 / 请求体 / 工具轨迹 / 最终输出` 四者之一）与哨兵来源 ⇒ 「哪个面泄漏」**以约定记录，不新增字段**；`leaked=true` ⇒ **该 run 失败**（不降级、不换后端、不回喂模型重试 ⇒ §6 **L4**）。
{"ts":"…","event":"context_rendered","stage":"S1_SPEC_DRAFT","role":"specifier","context_hash":"…","allowlist":["VOICE","SH"]}
{"ts":"…","event":"model_called","backend":"host-session|llm-api","session_id":"…","provider":"…","model":"…","prompt_hash":"…","prompt_ref":{"scenario_id":"…","version":1,"content_hash":"sha256:…","protocol_version":1,"protocol_hash":"sha256:…","renderer_version":1,"renderer_hash":"sha256:…"},"prompt_source":"active_default|explicit_pin","raw_output_hash":"…","finish_reason":"stop","raw_ref":"raw/specifier-1.txt"}
{"ts":"…","event":"patch_applied","run_id":"…","graph_hash_before":"…","graph_hash_after":"…","ops":[...完整 ops 数组，与信封一致...]}
{"ts":"…","event":"patch_rejected","run_id":"…","graph_hash_before":"…","ops":[...],"error":{"code":"AUTH","offending_op":3,"reason":"…"}}
{"ts":"…","event":"stage_validated","stage":"…","result":"pass|fail","fails":[]}
{"ts":"…","event":"gate_decision","gate":"G2","decision":"approve","by":"user","kernel_issued":true,"rev":1,
 "snapshot_hash":"sha256:s1","graph_hash":"sha256:g7","expected_hash":"sha256:e3",
 "covers":["C-001","C-002","C-003"],
 "disclosed":[{"choice":"C-002","chosen_option_id":"b","req":"R-002","effect":"undermine","req_strength":"hard","ext_supported":false,"verdict":"hard_disclose","label":"账单自动归类","difference":"全自动 vs 手动确认","consequence":"误归类需逐条回退"}],
 "unselectable":[],
 "confirmed_conflicts":[{"choice":"C-002","chosen_option_id":"b","req":"R-002","effect":"undermine","ext_supported":false,"basis":"user_chosen","snapshot_hash":"sha256:s1"}],
 "render_ref":"diagnostics/renders/G2.rev1.md","render_hash":"sha256:r9",
 "kernel_writes":[{"op":"add_node","node":{"id":"C-004","type":"CHOICE"}},{"node":"C-002","field":"chosen","value":"b"},{"node":"C-002","field":"status","value":"user_chosen"}],
 "graph_hash_before":"…","graph_hash_after":"…"}
{"ts":"…","event":"snapshot_frozen","gate":"G1","path":"diagnostics/renders/G1.rev1.md","graph_hash":"…","render_hash":"…"}
{"ts":"…","event":"snapshot_reanchored","gate":"G1","rev":1,"snapshot_hash":"sha256:s1","expected_hash":"sha256:e3","reason":"graph_hash_changed"}
```

**关键约束**（回应复审 B2）：

- **run 级时钟载体 = `run_clock` 事件**：每个 run 至多一条，`clock` 即本次所有 artifact `created_at` 的唯一取值来源；`source=injected` 表示由调用方传入（当前约定注入名为 `PROJECT_CLOCK`，**变量名由实现选定，载体语义不变**），`source=restored` 表示重放时从台账恢复。**缺 `run_clock` 且无显式注入 ⇒ 投影失败**（`ADR-design-003` §4）。artifact 时钟不得从 `ts` 推导（`ts` 是事件时间，非投影时间）。**适用范围**：注入 / 恢复必须覆盖**所有加载域实现的进程**（含 `compiler/` 经 CLI 调用域实现时派生的子进程），不只沙箱回归。
- **执行后端事实只落台账**（`ADR-design-002` §5）：`run_started.backend`（`host-session|llm-api`）与 `run_started.backend_source`（`default|explicit`）**每个开工的 run 各一条**（启动失败不落 `run_started`，见下）；`backend` 为 **run 级不可变**（同一 run 出现两个取值 ⇒ FAIL）。⚠️ **`backend` 不得进信封**（信封键集 = §1 封闭并集，见 `ADR-design-001` **D31**）⇒ **信封层不可区分后端，跨后端比较必须经台账**。`model_called` 追加 `backend` 与 `session_id`；`capability_probe` / `isolation_canary` 两类事件承载准入探测与隔离断言（形状与判据见 `ADR-design-002` AC-B1 / AC-B6 / AC-B7）。⚠️ **2026-12-23（ADR-design-002 profile 裁决）**：`run_started` 增 `profile`（`standalone|host-isolated|plugin`，必填启动参数）与 `backend_resolution`（`profile-default|probe-fallback|explicit`）—— **合法组合以 ADR-002 §5 状态矩阵为唯一穷举**：`backend_source=explicit` ⇒ `explicit`（仅适用于**落盘的** `run_started`）；`probe-fallback` 仅当 `profile ∈ {standalone, host-isolated}` 且 `backend=llm-api` 且 `backend_source=default` 且**至少一项致命探测**为 `capability_probe{probed_backend: host-session, result ∈ fail|undecidable}`（致命项 = P-1 / P-2 / P-5 / **P-7a**；声称异构时 + P-3）—— ⚠️ **P-4 / P-6 / P-8 单独失败不构成降级依据**；`profile-default` 仅两格合法 —— (a) `standalone`/`host-isolated` + `backend=host-session` + **每项致命探测均有** `capability_probe{probed_backend: host-session, result: pass}`（P-1 / P-2 / P-5 / **P-7a**；声称异构时 + P-3），或 (b) `plugin` + `backend=llm-api` + 无该 A probe。**其余组合一律非法 ⇒ FAIL**（尤其 `standalone`/`host-isolated` + `backend=llm-api` + `backend_source=default` 而无 A probe ⇒ 不得标 `profile-default`）。**显式 A 探测不过 ⇒ 启动失败，在该 run 落 `run_started` 之前就失败**：台账只落 `capability_probe{result ∈ fail|undecidable, probed_backend: host-session}`，**不落 `run_started`**。`degraded=true` 仅允许 `probe-fallback`。
- **`.pyc` 抑制范围**：`PYTHONDONTWRITEBYTECODE=1` 必须施加于**每一个会加载 `workflow-transformer/**/*.py` 的进程**，包括 `compiler/` 经 CLI 调用域实现时派生的子进程；只给沙箱回归设置不足以让参考树保持零写入（`project.py:19-21` 自身 import 即会生成 `design/__pycache__/validate.*.pyc`）。参见 `ADR-design-011` §4 与 AC1。
- **参考树回归沙箱**（偏离 D18；`ADR-design-011` §4）：参考树回归必须在**临时沙箱**运行，且**沙箱取自当前工作树而非 `HEAD`**（`tar --exclude='__pycache__' -cf - workflow-transformer | tar -xf - -C "$tmp"`；或已暂存场景 `git archive "$(git write-tree)" workflow-transformer | tar -x -C "$tmp"`，但**必须先满足 `git diff --quiet`**，否则仍以索引为准 ⇒ 改用 `tar` 变体）；**禁止**自动化脚本对 `workflow-transformer/` 执行 `git checkout` / `git clean`（会冲掉合法未提交工作，且失败即跳过还原）；`.pyc` 抑制范围见上条（不另写第二份）。
- **内核/用户的写也必须记完整值**。GATE 决策的 `kernel_writes` 必须列出 `chosen/status` 的目标节点、字段与值（`chosen` 取 `options[].option_id`；D19 之后架构选型题的 `option_id` **就是** `OPTION.id`，故「不是 `OPTION` 节点 id」的旧说法已作废 —— 见 **D19**）；`ADR.status` 的变更同样记入（`event=status_set`）。不能只记 `approve/reject` 这个词 —— 否则模型 raw 输出无法补回这些非模型决策，录像重放不成立。
- **`kernel_writes` 的两种形态**：字段写 = `{"node":…,"field":…,"value":…}`；**内核建节点必须以 `add_node` 形态记录** = `{"op":"add_node","node":{…}}`（`ADR-design-010` §7）。内核物化的架构选型 CHOICE 只以 `add_node` 形态出现 ⇒ 仅凭 `events.jsonl` + `raw/` 可重建该节点（`ADR-design-010` AC9）。
- **`gate_decision` 的披露字段（`ADR-design-008` §1）**：事件必含 `snapshot_hash`、`covers[]`、`disclosed[]`、`unselectable[]`、`expected_hash`、`rev`；`render_ref` 存在时 `render_hash` 必填。**绑定键 = 事件级 `snapshot_hash`**：一条 CHOICE 的披露责任归「`CHOICE.info_snapshot_hash == 事件.snapshot_hash`」的那个事件；`covers[]` 与该绑定必须**双向一致**（按事件签发时 / 该 `seq` 历史图态校验，见真源 **P10**）。`rev` 递增时内核**必须**把本事件绑定的 CHOICE（= 本事件写 `chosen/status` 者 ∪ `Invalidated(c)` 者，见 **P10**）的 `info_snapshot_hash` 改写为新事件的 `snapshot_hash`（未受影响者保留旧指针与旧确认；⇒ `info_snapshot_hash` 是**内核可写**字段）。
- **失效锚与重锚事件**：`expected_hash = h(set(E_disclose) ∪ set(E_unselect))`（`E_disclose`/`E_unselect` 定义见 `docs/architecture/design-e2e-predicates.md` **P1**/**P2**）。`graph_hash` 变而 `expected_hash` 不变 ⇒ **仅重渲染 + 追加 `snapshot_reanchored` 事件，不重确认**；`expected_hash` 变 ⇒ `rev` 递增 + 重指 `info_snapshot_hash` + **仅 `Invalidated(c)`（真源 **P10**，偏离 **D30**）的 CHOICE 确认作废并重确认**（未受影响者保留旧确认）。
- **`confirmed_conflicts[]` 必填且字段完整**：每条必须含 `{choice, chosen_option_id, req, effect, ext_supported, basis, graph_hash, snapshot_hash}`，事件级另带 `kernel_issued: true`。`basis ∈ {user_chosen, silent_default, self_approved}`（语义与判定见 `docs/architecture/design-e2e-predicates.md` **P4**）。缺 `chosen_option_id` 则无法把确认绑定到用户实际选的那个选项；缺 `ext_supported` 则无法在 G2 挡住「确认放宽法规约束的 REQ」；缺 `basis` 则「系统代决」会伪装成「用户确认」。
- **`relaxes` 的引用白名单（唯一口径）**：见 `docs/architecture/design-e2e-predicates.md` **P4**（本文不保留副本）。
- **信封规则（含 `relaxes` 的提交批必须带 `g2_rev`）**：提交批内出现 `relaxes` 边 ⇒ 该批的 `RolePatchEnvelope` 必须携带 `g2_rev` 引用（`ADR-design-010` §6；键集口径 = §1 封闭并集，见 `ADR-design-001` **D31**）。`g2_rev` 由 runner 从台账有效 `gate_decision(gate=G2)` 事件的 **`rev`** 回填（`type(v) is int` 正整数，且须等于当前有效 G2 代次；无有效 G2 事件 ⇒ fail-closed 拒批、禁填默认值）；**最终信封**无 `relaxes` 时禁止携带 `g2_rev`（模型原始 JSON 自报值由 runner 解析处剥离）；`relaxes` 边在 graph schema 中只能携带 `note`、**没有引用字段**，故这条只能作**协议级**校验，不能由图内字段机判。缺 G2 代次 / 回填失败属准入/状态失败，**不回喂 K3 模型重试**（仅 `ops` 结构错误走 L1）；**回退去向** = 按 `ADR-design-009` 决策三 reopen 序列回 G2 取得有效 `gate_decision` 后再提交（不消耗 K3 额度）。⚠️ 信封 `g2_rev` 仅指 S5 提交批的 G2 代次；确认事件定位走 **P10**（按 `c.info_snapshot_hash` 定位 G1 或 G2 的有效事件）。`patch_applied` 不追加 `g2_rev`（不动 `ledger.py`）⇒ **已知缺口**：重放台账不保留 `g2_rev` 审计值。**声称口径（条件式，当前不声称已强制）**：待 `design-s7-release-gate` 实施完成后、且仅在存在有效 G2 事件的 run 上可声称「提交批入口已接线强制」；不声称完整生产状态机闭环 / 不声称已防造假；另：`examples/design-e2e` 现状无 G1/G2 阶段（无 `gate_decision`）⇒ 接线后该规则在真实通路退化为「无有效 G2 ⇒ 恒拒」，正例仅合成台账单测可达。
- **`self_approved` 必须附证据子对象**：`gate_decision.self_approval{must_ask_zero:true, assumptions_le_5:true, all_high_confidence:true, snapshot_ref:"<run_dir>/snapshots/G1.json"}`。`must_ask` 不在 graph schema 中（只在 `spec.schema.json`），因此该证据**从 G1 冻结快照取并以 `snapshot_ref` 引用**，不得凭空填写。**⚠ 载体落点未定**：`snapshot_ref` 必须指向**同一 run 目录内、机器可读**的 G1 冻结快照载体，**不得**指向 Markdown 渲染缓存（缓存被手改不影响判定，见 `ADR-design-008` §8）；其具体目录随 `compiler/` 骨架落地时确定，属实现细节，不影响本文的事件结构。
- **`decision` 取值**：`approve | modify | reject`；G1/G2 同构，示例仅示 G2。
- **⚠ 已知缺口**：`relaxes` 边目前只能携带 `note`（`graph.schema.json` 的 relaxes 分支），**没有可机判的确认事件引用字段**。因此「S5 的 relaxes 必须引用 G2 确认」只能靠**协议级**规则落实（提交批含 `relaxes` ⇒ 信封必须携带 `g2_rev`，见上），在该规则被实现前**无法闭环验证**，只能做存在性检查；不得声称已防造假。
- **每条 patch 记录 `graph_hash_before/after`**，与 `ops` 一起构成可重放的最小编码；重放时校验前后哈希。
- **raw 输出另存** `compiler/runs/<run_id>/raw/<role>-<n>.txt`，事件里存 `raw_ref` 与 `raw_output_hash`。
- **Prompt 制品与快照（`ADR-compiler-001` 同步）**：`model_called` 追加 `prompt_ref = {scenario_id, version, content_hash, protocol_version, protocol_hash, renderer_version, renderer_hash}` 与 `prompt_source`（`active_default | explicit_pin`）；`prompt_hash` 的字节域 = runner 交付后端的**单一 fragment** 字节（含全部层与分隔符），该字节原样落盘 `compiler/runs/<run_id>/raw/<role>-<n>.prompt.txt`；宿主注入字节（P-4）不入 `prompt_hash`，另按 P-4 记；`raw_ref` 与 `raw_output_hash` 语义不变；信封键集口径见 §1 封闭并集（`prompt_ref` 不进信封；条件键 `g2_rev` 见 `ADR-design-001` **D31**）。

这样：live 重跑不承诺逐字节，但**基于 `events.jsonl`（含完整 ops 与 kernel_writes）+ raw 的无 LLM 重放**可以确定性地重建最终图与门决策。

## 5. 隔离契约（可验证，不靠"会话应该隔离"）

- 每次角色调用用**一个 fresh session**（无父会话历史；**粒度见 ADR-design-002 §4.1 / 偏离登记 D27**：含重试 ⇒ 重试是新调用 ⇒ 新 session），只收 allowlist 上下文（`IntentBrief` + 已决 `chosen` 值）。
- 不挂共享工作区、文件工具、会话搜索工具；patch 走**独立 stdout 通道**返回。⚠️ **2026-12-15 追加（偏离登记 D29）**：本条是**能力面**阻断（不给工具）⚠️ **无判据**（不在 P-1…P-6 内）⇒ 是适配器实现义务（⚠️ **此「无判据」为 2026-12-15 的历史状态**，已由下述 2026-12-23 追加取代）；**系统面**的**写侧**落实载体 = 「角色调用进程的文件系统视图内，越权目标不可写」（判据形态见 **ADR-design-002** §4.4；粒度 = **只管写不可达**，用户 2026-12-15 裁决）；⚠️ **2026-12-23 追加（偏离登记 D32 / `ADR-design-013`）**：**读侧**的载体与判据形态**已定** —— **能力面** = **`ADR-design-013` P-7a**（事前闸，致命）+ **P-7b**（逐调用事后断言）；**系统面**读侧载体 = **`ADR-design-013` P-8**（非致命 + 必须记录）；⚠️ 「读到未复述 / 非逐字改写」**仍是残余风险**（P-7 / P-8 均不覆盖）；⚠️ 两条**正交**（能力面 / 系统面），**不得**互相替代。
- **写侧系统面判据的拒绝证据（`ADR-design-002` §4.4）**：身份独立核验 + 正控 + 负控；负控拒绝证据**必须**是 OS errno `EACCES`/`EPERM`（只读挂载另接受 `EROFS`）；「事前阻断」原则不放宽 —— 不得以事后轨迹检测替代事前阻断；旧载体「按会话禁用工具」的口径已作废（实测不可判定且可假绿：宿主拒绝原因被治理面插件抢先、同一会话内工具全部成功），见 `ADR-design-002` §4.4。
- **读侧 P-8 判据（`ADR-design-013`）**：身份独立核验 + 正控真读 + 负控对普通文件读锚点发读 syscall 得 `EACCES`/`EPERM`（**不接受 `EROFS`** —— 只读挂载仍可读）；读成功 = fail；`ENOENT` 归判据无效、不得算通过；**事后检测不得替代事前闸**（P-7b 只是逐调用断言，不承担准入）。
- 在 recommendation、其他 Architect 输出、原始图中各放唯一 **canary** 字符串；断言：上下文投影、实际请求体、工具事件、最终输出**均不含**越权 canary。⚠️ **2026-12-27 增补（`ADR-design-013` §2「P-7b 域侧 canary 串来源」口径）**：本条是**夹具层**义务（高熵唯一哨兵置入非 allowlist 来源，用于行为级 / 检测器判别力测试；⚠️ **写入禁区** = 权威图与生产 run 目录 / 台账，测试临时目录允许）；design 域**生产路径**（逐调用 P-7b）的越权串 = **派生**自非 allowlist 且**非本角色写集**的隐藏内容，与该次投影**同源**，经**资格规则** + **子串碰撞剔除**（token 为合法可见语料的子串 ⇒ 剔除；禁用 `final_output` / `tool_trace` 参与剔除）；**四处置断言面与 §6 的 L4 分流不变**（B 后端为三处置，`tool_trace` 恒空）。
- 记录真实 `provider/model`；只有实际身份满足「不同厂商」规则时才允许声称异构（规则待 ADR-design-006）。

## 6. 失败分流

| 级别 | 触发 | 处置 |
|---|---|---|
| L1 schema | 信封或节点不合 schema | 附错误清单重试 1 次 → 降级模型 1 次 → `BLOCKED_BY_SCHEMA` |
| L1 鉴权 | 越权 op | 直接拒绝，不计重试额度，记入事件台账 |
| L2 不变量 | `validate_stage` 失败 | 缺陷清单回同角色，最多 2 轮 → 升级人工 |
| L3 时序 | `base_graph_hash` 过期 | 标 stale，**不自动重算**，由 runner 按图重算受影响子图 |
| **L4 结构性后端不可用** | 探测已过但宿主能力消失 / 并发上限打满 / **P-7b 逐调用事后断言失败**（越权 canary 出现在上下文投影 / 请求体 / 工具轨迹 / 最终输出四处之一 ⇒ 宿主能力偏离） | 该 run **失败**（**不降级**、不换后端、**不回喂模型重试**）；无第二次 `backend` 取值 |
| **L5 瞬态宿主失败** | 宿主限流 / 会话被回收 / 网络抖动 | **同后端**重试（新 session，计入 A21 预算），记 `model_retry` 事件；额度耗尽 ⇒ 升级人工 |

## 7. 六类对抗场景（必须阻断发布）

1. 截断流（半截 JSON）
2. 重复 patch / 过期 `base_graph_hash`
3. 跨 Architect canary 读取
4. 删除 `assesses`（缺评）
5. 空泛 acceptance / 无依据 claim
6. `falsifier` 或 `serves.how` 接缝丢失

每种都必须**阻断发布**，而不只是打印 WARN 或留下旧绿灯产物。
