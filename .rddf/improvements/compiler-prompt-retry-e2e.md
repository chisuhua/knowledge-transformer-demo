---
name: compiler-prompt-retry-e2e
状态: "✅ **已完成并归档**（2026-12-18 归档） · 原记录：定稿待 P0"
---

# compiler-prompt-retry-e2e

> **状态：已归档**（2026-12-18，原「定稿待 P0」）—— metis 独立复审已完成（`ses_d78dd3850ffeVlqe8xVvIXv92x`，4 个 P0 裁决项 / 6 条判据硬伤 / 9 条边界，已逐条回填）；D1–D7 与「挡 2 状态载体」已由用户裁决。
> **代写说明**：本稿在 builder 角色下代写（用户已选择走 planner 路径，角色切换待执行）⇒ 内容属 planner 路径产物，待 planner 角色确认后进入 P0。
> 前序：`compiler-prompt-layer`（已归档 2026-12-17）→ `compiler-prompt-domain-rollout`（已归档 2026-12-18）。

## Why

`compiler-prompt-domain-rollout` 交付了 D3 **挡 1**（结构化失败项接口 + 可见性过滤 + 反例/canary + 门禁机判），并把 design prompt 重试显式标为 **N/A（未启用）**：域校验器 → 内核结构化失败项的**生产者接线**不存在，「K3 可见性过滤」因此只有契约与单测，没有真实链路上的使用者。

逐条可查的缺口（均已核实）：

- **域校验器不产结构化失败项**：`workflow-transformer/design/validate.py` 的 `Report.fail(section, msg)` 只有三元组（无 `target` / `field`），不是机制真源 §3 要求的 `{code, target, field, reason}` 四键。
- **runner 无重试环**：`compiler/kernel/runner.py` 的 `_prepare_prompt` 只做装配（`k2`/`k3` 入参 → 五层组装 → raw 快照 → 台账 `model_called`），`attempt` 由调用方给定；本仓**也没有重试环的宿主**（`project.py` 只调 `validate_structure`；`live_e2e_test.py` 的 attempt 循环是 tests 私有）。
- **门禁只判「接口存在」**：`compiler/tests/prompt_golive_gate.py` 的 `failure_item_interface` 前置只检查模块是否暴露 `normalize_failure_items` + `filter_visible_failures`，**不检查生产者接线与端到端证据** ⇒ 「接口齐了但没人用」在门禁视角下仍 pass。
- **AC9 最后一档未闭环**：`ADR-compiler-001` AC9（go-live 前置）与 AC5（K3 可见性）在挡 1 之后仍缺「真实启用」这一档；机制真源 §3「结构化失败项接口缺失 ⇒ 该域不得启用 prompt 重试」这条禁令仍然生效。

不做这个 change，prompt 制品层会停在「K3 能算但没人喂、门禁判得过但重试没开」：K3 可见性过滤缺少真实链路上的对手方（模型到底看到了什么），go-live 门禁的 `failure_item_interface` 前置永远是弱判据，design 场景也只能永远停在 `draft`。

## What Changes

**In Scope**:

- **结构化失败项生产契约（域侧，D1=A）**：在 `workflow-transformer/design/` 落地生产器，把校验失败映射为 `{code, target, field, reason}`（四键恰齐、值均非空字符串、不合格即报错 fail-closed）。来源**只限 `validate.py`**（`check_artifacts.py` / `check_ledgers.py` / `check_handoff.py` 排除 ⇒ 机判登记）；给 `Report` 增加**选填**结构化元数据（`target` / `field` / `code`），**不破坏**现有三元组与 `render()` 输出（`design/tests` 断言不回归）。
- **靶向与分级规则（D6=A）**：`section` → 稳定 ASCII 机码 `code`（不取中文原串，避免文案变更击穿 K3 排序/断言）；`msg` → `reason`；`target` = 节点 id；`field` = 关系名 / 字段名（**禁空串**）。**L1（Schema）与 L2（不变量）分流**（协议 §6 对两级处置不同，统一映射会丢分流语义）；**无靶向失败**（Schema 根错 / 依赖成环 / 缺边 / target 指向不存在节点）⇒ **不产条目**（显式规则）。E2E 用哪张图 / 哪组谓词写死（`validate_stage` 目前只支持 G2；S1 场景无谓词表）。
- **可见性过滤真接线（R2）**：每轮从**当前图**重算 `project_role_scope` ⇒ `visible_targets` + `hidden_markers` 同轮产出（不得复用上一轮）；`written_targets` = 本轮写入节点 id 集合（由写入侧给出）。失败项必经层 1（`filter_visible_failures`）+ 层 2（`filter_failure_items`）才作为 `PromptCall.k3` 入参；过滤后为空 ⇒ 不追加 K3（沿用 renderer 现状）。
- **重试编排（域侧，D2=A + D5=A′）**：attempt 递增（连续、不跳号、int 非 bool）；上一轮失败项经 R2 两层过滤后作为本轮 `k3`；**3 attempt = 2 次重试**（协议 §6 L2「最多 2 轮」，与 `live_e2e_test.py` 的 `MAX_ATTEMPTS=3` 对齐）⇒ 达上限即停止重试并按既有 patch 协议 L1/L2 升级（不静默吞）；无失败项 ⇒ 不重试。**每次尝试用新 `run_id`**（避免同一 run 出现两条 `run_started`，违反协议 §4「每个 run 各一条」）。
- **端到端证据（R4）**：`llm-api` 后端指向**本地 stub HTTP server**（D3=A1）；证据 = attempt=2 的 raw prompt 内 `<<<RETRY_FEEDBACK>>>…<<<END_RETRY_FEEDBACK>>>` 块的**条目集合 == 期望值** + attempt 序列 + 确定性子集可复跑。明确**不解析模型输出语义、不声称模型效果**（与 `design-e2e-vertical-slice` 的界线）。
- **门禁与挡 2 状态（R5）**：`failure_item_interface` 前置升级为三项 —— ① 接口暴露 ② **真实调用点存在**（生产器被产品入口调用，不是只被测试调用）③ 证据产物存在且**新鲜**（源文件内容哈希校验）；挡 2 状态由门禁**从证据产物派生** `retry_status`（`enabled` / `N/A`），不写字面量、不改归档 design.md、不写 `.rddf/state`；`design-specifier-draft` **保持 draft**（启用 ≠ 场景 active）。
- **协议偏离登记（R6）**：D5 的偏离（域侧编排 vs 协议「重试判定一律归 runner」）按 D4 同款格式登记（批准人 + 落点 + 机判 + 范围 + 理由），范围限 **L2 缺陷反馈**，不碰 L1 降级/路由；机判为**行为断言**（编排器只覆盖 L2、attempt 上限 = 2 次重试、每轮重算 scope），不靠文档存在性。
- **启用前安全面评估（R7）**：上一轮 verifier 登记的前置 ——「启用前需重跑层 2 隐藏标记误伤面评估」：设计域夹具 + canary 图逐角色跑 `project_role_scope → 生产器 → filter_failure_items`，统计「本应可见却被 hidden marker 吞掉的失败项」= **0**；特别覆盖 I7 `im.get('why')` 类样本（reason 源自被剥离的 OPTION 载荷 ⇒ 显式记录「应过滤 / 误伤」结论）与短 id（<4）/短载荷（<6）不进 marker 的边界。**该项未跑不得宣告 enabled**。
- **回归与同步（R8）**：四套测试全绿且用例数不低于基线；不新增 skip、既有测试名不减；`live_e2e_test.py::_structure_failures`（现产 `field=""` + `target="graph"`）与新契约冲突 ⇒ 处置（改为调用新生产器并断言后果，或显式登记为遗留 test-only）；实际触及的机制真源表述按「已启用」同步（是否改 ADR 决策内容 = 否，ADR 状态推进属 architect）。

**Out of Scope**:

- 修改 `RolePatchEnvelope` 字段集、patch 协议 §1 信封语义、协议级 op 动词集。
- **不复用 / 不修改 `model_retry` 事件**（D7=A）：它是 `ADR-design-002` AC-B1 的**穷举**事件且属 **L5 瞬态宿主失败**，本 change 不写它 ⇒ kernel `EVENT_NAMES` 零改动。
- **不新增 kernel 测试后端**（D3 禁用 A2）：`compiler/kernel/backends/registry.py` 是生产注册表，测试后端进生产 = 机制污染 + 破「kernel 零 diff」。
- **不引入 kernel 侧 `RoleExecutor` / 重试状态机**（D5-B）：无 ADR 依据、动机制面、与 D1 冲突 ⇒ 本 change 不做。
- 真实模型效果验收（`design-e2e-vertical-slice`）与任何模型行为指标。
- `compiler/kernel/prompt/**` 的 K3 构造/排序/上限（`K3_LIMIT=8` 随 `renderer_version` 冻结）。
- `compiler/fixtures/SHA256SUMS`、`artifacts/**` 既有基线语义。
- `docs/adr/**` 决策内容与 ADR Status（architect 负责）。
- architect 的 IntentBrief 化 / auditor 快照·`graph_hash` 投影 / author 冻结产物全集（已按 2026-12-18 用户裁决登记为偏离，属另一 change）。
- `context_rendered.allowlist` 协议差异、`canonical_source_sha256` 文案漏提（既有结转项）。

## 固定输入（D 决策，2026-12-18 用户裁决）

> 上一 change 的 D1–D4 **继续生效**（域侧产 K2/K3、kernel 只装配/定界/哈希/台账；allowlist 粗筛真源 + 字段级投影器过滤 + canary；偏离登记批准人/落点/机判）。下表为本 change 新增/修订项。

| # | 决策 | 裁决 | 依据 / 影响面 |
|---|---|---|---|
| **D1** | 失败项**生产器**落点 | **A 域侧**（`workflow-transformer/design/`） | 延续 D1「域侧产 K2/K3、kernel 只装配」⇒ kernel 零 diff；B（内核映射器）属机制面 ⇒ 需 architect 决策 |
| **D2** | **attempt 重试驱动**落点 | **A 域侧** | 与 D5-A′ 绑定（登记偏离） |
| **D3** | **E2E 证据形态** | **A1 `llm-api` + 本地 stub HTTP server** | 已核实后端无注入缝（`RunOptions.backend` 是字符串 id，由 `kernel/backends/registry.py::resolve_backend` 解析；已知后端仅 `host-session`（真宿主会话、CI 不可复现）与 `llm-api`）；A1 = 唯一不碰 kernel 的确定性路径；A2 禁用；B 越界到 vertical slice；C（非端到端）降级口径 |
| **D4** | **失败项映射与终止口径** | `section`→`code`（稳定 ASCII 机码）、`msg`→`reason`、`target`=节点 id、`field`=关系名/字段名（非空）；多节点失败拆多条；attempt 上限 **3 = 2 次重试**；达上限 ⇒ 停止并按既有 L1/L2 升级；无失败项 ⇒ 不重试 | 协议 §6 L2「最多 2 轮」与 `live_e2e_test.py` 的 `MAX_ATTEMPTS=3` 同口径（定义写死，消除歧义） |
| **D5** | **重试编排归属 + run 边界** | **A′ 域侧编排 + 登记为偏离** | 抵触 `design-e2e-patch-protocol.md:8`「状态跳转、**重试判定**、权限校验一律归 runner」⇒ 按 D4 同款格式登记（批准人 + 落点 + 机判 + 范围）；范围限 L2 缺陷反馈，不碰 L1 降级/路由；每次尝试新 `run_id`（协议 §4「每个 run 各一条 `run_started`」）⇒ raw 分散，证据只取目标 attempt 文件；**须有产品入口调用方**（否则 = 只被测试调用的假接线 ⇒ R5 ② fail） |
| **D6** | **失败项来源与靶向规则** | **A 给 `Report` 加选填元数据** | 来源只限 `validate.py`（其余三个 CLI 排除并机判登记）；`Report` 增**选填** `target`/`field`/`code`，不破坏三元组与 `render()` 输出；L1/L2 分流；无靶向失败 ⇒ 不产条目；`field` 禁空串；E2E 用哪张图/哪组谓词写死 |
| **D7** | **重试可观测性** | **A 不写 `model_retry`** | `model_retry{backend,session_id,cause}` 已由 `design-e2e-patch-protocol.md:84` 定义 + `ADR-design-002` AC-B1 列为**穷举**事件，属 **L5 瞬态宿主失败** ⇒ 复用会混淆 L2/L5；改用 attempt 递增的 `model_called` / `context_rendered` 序列 + K3 块内容作证据 ⇒ kernel `EVENT_NAMES` 零改动 |
| **D8** | **挡 2 状态载体** | **门禁从证据产物派生 `retry_status`** | 不写字面量、不改归档 design.md、不写 `.rddf/state`；证据产物含相关源文件内容哈希 + 断言摘要（新鲜度校验）；本 change design.md 声明语义；`design-specifier-draft` 保持 draft（启用 ≠ 场景 active） |
| **F1** | **kernel 零 diff** | **固定输入**（非「尽量保持」） | 上一 change 的 R4 验收判据就是 `git diff --name-only <base>...HEAD -- compiler/kernel` 为空 ⇒ 本 change 同口径硬约束 |

## Acceptance

> 判据锚点 = `ADR-compiler-001` AC5（K3 可见性）/ AC9（go-live 前置）+ 机制真源 §3（K3 来源与可见性）/ §5 #3（结构化失败项接口）+ `design-e2e-patch-protocol.md` §4（run 边界）/ §6（重试分级）+ 源方案 §6.4（重试反馈的隔离理由）。

- [ ] **R1（失败项生产契约 + 靶向规则）** 域侧生产器落地：来源只限 `validate.py`（其余三个 CLI 排除，机判登记）；`Report` 增**选填** `target`/`field`/`code` 且现有三元组与 `render()` 输出不变（`design/tests` 断言不回归）；映射口径写死（`section`→ASCII 机码 `code`、`msg`→`reason`、`target`=节点 id、`field`=关系名/字段名非空）；L1 / L2 分流可辨；无靶向失败 ⇒ 产 0 条；生产器**零依赖可被 `importlib` 直接加载**（不得 import `validate` / `kernel.ledger`）。反例用例：四键缺一 / 空串 / 非串 / 多键 ⇒ 抛错；`field=""` ⇒ 抛错；无靶向失败 ⇒ 0 条；同一 (section,msg) ⇒ 同一 `code`；`check_artifacts` 等三 CLI 被 import ⇒ 违规。
- [ ] **R2（可见性过滤真接线 + 范围口径）** 每轮从当前图重算 `project_role_scope`（`visible_targets` + `hidden_markers` 同轮产出）；`written_targets` 由写入侧给出；真实链路必经层 1 + 层 2；隐藏标识符不出现在 K3 字节 / 最终 prompt 字节 / 错误消息；过滤后为空 ⇒ 不追加 K3；K3 字节入 `prompt_hash`、不入 `context_hash`（既有口径不回归）。**负向接线反例**：mutation（去掉层 1 或层 2 调用）⇒ K3 / prompt / raw 字节出现 canary ⇒ 红（证明不是只测过滤函数本身）。
- [ ] **R3（重试编排 + 终止 + 可观测）** attempt 连续递增（int、非 bool、不跳号）；上一轮失败项经 R2 后作本轮 `k3`；上限 3 attempt = 2 次重试 ⇒ 达上限停止并按既有 patch 协议 L1/L2 升级（**返回/事件可机判**，如返回含 `retry_exhausted` 或台账有升级记录）；无失败项 ⇒ 只有 1 次 `model_called` 且不重试；每次尝试新 `run_id`（同一 run 不出现两条 `run_started`）；**不写 `model_retry`**；证据 = attempt 序列（`model_called` / `context_rendered` 的 attempt 递增）+ K3 块内容。
- [ ] **R4（端到端证据形态与判别力）** 形态 = `llm-api` + 本地 stub HTTP server（**不得**往 kernel registry 加测试后端）；判据 = 解析 attempt=2 的 raw prompt 内 K3 块并断言**条目集合 == 期望值**（逐项 code/target/field/reason）；「两轮 `prompt_hash` 不同」仅作辅助（模板 `s1_spec_draft.task.md` 含 `尝试：{{attempt}}` ⇒ 空 K3 时哈希也会变）；反例 = 失败项为空时 attempt=2 的 prompt **不含** K3 块，且与 attempt=1 的差异**仅为 attempt 数字**；复跑一致性只比对确定性子集（raw prompt 字节 / `prompt_hash` / K3 块 / attempt 序列；**不**比较 `session_id`（依对象地址）与 stub 端口）；明确不解析模型输出语义。
- [ ] **R5（门禁与挡 2 状态：不可伪造）** `failure_item_interface` 前置升级为三项：① 接口暴露 ② 生产器被**产品入口**调用（真实调用点，不是只被测试调用）③ 证据产物存在且**新鲜**（相关源文件内容哈希校验）；反例：①只有接口无调用点 ⇒ fail；②有调用点无证据 ⇒ fail；③证据陈旧 ⇒ fail；④三项齐备 ⇒ pass 且 `active` 不被误拒；`retry_status` 由证据**派生**（`enabled` / `N/A`），不写字面量、不改归档 design.md、不写 `.rddf/state`。
- [ ] **R6（协议偏离登记）** D5 偏离按 D4 同款格式登记（批准人 + 落点 + 机判 + 范围 + 理由，范围限 L2 缺陷反馈、不碰 L1 降级/路由）；机判为**行为断言**（编排器只覆盖 L2、attempt 上限 = 2 次重试、每轮重算 scope），不靠文档存在性。
- [ ] **R7（启用前层 2 误伤面评估）** 设计域夹具 + canary 图逐角色跑 `project_role_scope → 生产器 → filter_failure_items`：「本应可见却被 hidden marker 吞掉」的失败项数 = **0**；I7 `im.get('why')` 类样本（reason 源自被剥离的 OPTION 载荷）单列结论（应过滤 / 误伤）；短 id（<4）/ 短载荷（<6）不进 marker 的边界结论登记。**未完成不得宣告 enabled**（上一轮 verifier 登记的前置）。
- [ ] **R8（回归、同步与边界）** compiler/design/plan/exec 四套测试全绿且用例数不低于基线（**258 / 126 / 21 / 16**）；既有测试名不减、不新增 skip；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK；`live_e2e_test.py::_structure_failures`（`field=""` + `target="graph"`）与新契约冲突已处置（改为调用新生产器并断言后果，或显式登记为遗留 test-only）；**kernel 零 diff**（`git diff --name-only <base>...HEAD -- compiler/kernel` 空 + 未跟踪空）；不修改 `docs/adr/**` 决策内容（ADR Status 推进属 architect）；实际触及的机制真源表述同步有证据。

## Capabilities

- **C1 失败项生产可机判**：域校验器 → 结构化失败项有契约、选填元数据、靶向规则、L1/L2 分流、fail-closed 与反例（不再只是「接口存在」）。
- **C2 K3 可见性真接线**：每轮重算 scope、两层过滤必经、负向接线反例证明真实链路过了滤。
- **C3 重试环可观测且不越协议**：attempt 序列 + K3 块作证据；终止口径机判；协议偏离显式登记且范围受限。
- **C4 挡 2 状态不可伪造**：证据产物 + 新鲜度 + 三条反例 + 派生状态（enabled 有据，N/A 诚实）。
- **C5 启用前安全面已评估**：层 2 隐藏标记误伤面 = 0（含 I7 类样本与短 id 边界结论）。

## Impact

- **可能触及**：`workflow-transformer/design/`（`validate.py` 的 `Report` 选填元数据 + 生产器 + 重试编排 + 单测）、`compiler/tests/`（E2E 证据测试 + 门禁前置升级）、`docs/architecture/prompt-artifact-layer.md`（若「已启用」表述需同步）、`openspec/changes/compiler-prompt-retry-e2e/design.md`（D5 偏离登记）、`.rddf/reviews/`（审稿与验收报告）。
- **不改**：`RolePatchEnvelope` 字段集 / patch 协议语义 / 协议级 op 动词；`compiler/kernel/**`（含 `EVENT_NAMES` 与后端注册表 —— **kernel 零 diff**）；`compiler/fixtures/**` 基线语义；`artifacts/**`；`docs/adr/**` 决策内容与 Status。
- **依赖**：`compiler-prompt-layer`（内核基线，已归档）、`compiler-prompt-domain-rollout`（K2/K3 契约与门禁，已归档）、`ADR-compiler-001`（AC5 / AC9）、`ADR-design-002` AC-B1（`model_retry` 穷举契约）、`design-e2e-patch-protocol.md` §4 / §6（run 边界 / 重试分级）、机制真源 §3 / §5 #3、源方案 §6.3 / §6.4。
- **风险与边界**：
  - 证据形态 = 受控后端 ⇒ 只证明「失败项真的被喂进 K3」，**不证明模型效果**。
  - `validate.py` 的失败语义与 K3 四键**不是 1:1**（一个 fail 可能跨多节点、无靶向失败占多数）⇒ D6 的「不产条目」会让部分反馈**永远不进 K3**（模型收不到「依赖成环」这类整体性缺陷）—— 这是**显式取舍**，须在 design.md 写明，并评估是否需要「整体性缺陷 ⇒ 升级到人工」而非重试。
  - **假接线风险**（metis 指出）：域侧编排若无产品入口调用方 ⇒ 等于新增只被测试调用的模块 ⇒ R5 ② 判 fail（门禁能拦住），但实现阶段必须先找到/新建产品入口（`project.py` 的 stage/diagnose 链？），否则本 change 只能落在 D5-C（不宣告 enabled）。
  - 协议抵触已登记（D5-A′）⇒ 范围越界风险（若实现顺手做了 L1 降级/路由 ⇒ 超出登记范围 ⇒ R6 行为断言红）。
  - 短 id / 短载荷不进 hidden_markers ⇒ 层 2 对短 id 的隐藏内容**拦不住**（挡 1 遗留边界，R7 需给结论）。
  - 过滤后条目 > `K3_LIMIT=8` ⇒ renderer 静默排序截断（既有行为，生产端拆多条易超 8，断言需 aware）。
  - `target` 指向不存在节点 ⇒ 恒被层 1 过滤 ⇒ 「重试了但 K3 恒空」的困惑需在 design.md 显式写死（与 D6「不产条目」同向）。
- **基线**（`compiler-prompt-domain-rollout` 归档后）：compiler/tests 258、design/tests 126、plan 21、exec 16；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK。

## 7. 边界口径（机判写死，实现期不得当 bug 临时加行为）

| 场景 | 口径 |
|---|---|
| 过滤后为空 | 不追加 K3、不报错（fail-closed 的预期） |
| `target` 指向不存在节点 | 不产条目（D6）；若外部构造 ⇒ 恒被层 1 过滤 |
| 过滤后 > 8 条 | renderer 静默截断（既有行为，断言 aware） |
| 短 id（<4）/ 短载荷（<6） | 不成为 hidden marker ⇒ 层 2 拦不住（R7 给结论） |
| 图在轮间被改写 | 每轮从当前图重算 scope（`visible_targets` + `hidden_markers` 同轮） |
| `raw/<role>-<attempt>.prompt.txt` | 不含 `instance` / `scenario_id` ⇒ 同 role 多 instance 需注意覆盖（本 change 不改命名） |
| 同 `run_id` 两次 `run()` | 禁止 ⇒ 每次尝试新 `run_id`（raw 分散，证据只取目标 attempt 文件） |
| `llm-api` 的 `session_id` / stub 端口 | 非确定 ⇒ 复跑一致性只比对确定性子集 |
| `field=""` | 违反契约 ⇒ 生产端不得产出（`live_e2e_test.py` 现状须处置） |
| `model_retry` | 本 change 不写（L5 穷举事件） |

## 8. 立项后的执行路径（rdd-workflow）

1. planner：本稿定稿 → 用户已裁决的 D1–D8 + F1 回写 → `.rddf/state/.planner-handoff.json` 同步（`awaiting_builder=["compiler-prompt-retry-e2e"]`）。
2. rdd-builder P0：生成 `openspec/changes/compiler-prompt-retry-e2e/proposal.md`（AC R1–R8 细化为可勾选项，每条附反例用例名）；P1 TDD plan；P1.5 依赖/执行模式；P2 实施（worktree）；P2.5 critic（每 change ≤2 轮，HARD pause 交用户 merge/revise）；P3 归档 + verifier 验收（verdict cache 锚定实现分支 tip）。
3. 归档门：`failure_item_interface` 前置三项 + `retry_status` 派生写入门禁与 verdict；R7 未完成 ⇒ 不得宣告 enabled。
