# compiler-prompt-retry-e2e

> **状态：草稿**（builder 代起草 · 2026-12-18）—— 走 planner 路径时需补：① metis gap 分析回填（本稿已含自查版）② 用户 D 决策回填（§7 的 D1–D4）③ planner handoff 同步。
> 前序：`compiler-prompt-layer`（已归档 2026-12-17）→ `compiler-prompt-domain-rollout`（已归档 2026-12-18）。

## Why

`compiler-prompt-domain-rollout` 交付了 D3 **挡 1**（结构化失败项接口 + 可见性过滤 + 反例/canary + 门禁机判），并把 design prompt 重试显式标为 **N/A（未启用）**：域校验器 → 内核结构化失败项的**生产者接线**不存在，因此「K3 可见性过滤」目前只有契约与单测，没有真实链路上的使用者。

具体缺口（逐条可查）：

- **域校验器不产结构化失败项**：`workflow-transformer/design/validate.py` 产出的是 `fail(section, msg)` / `warn` / `ok` 报告（reporter 形态），不是机制真源 §3 要求的 `{code, target, field, reason}` 四键；两者之间没有映射契约。
- **runner 无重试环**：`compiler/kernel/runner.py` 的 `_prepare_prompt` 只做装配（`k2`/`k3` 入参 → 五层组装 → raw 快照 → 台账 `model_called`），`attempt` 由调用方给定；`compiler/kernel/ledger.py` 的 `EVENT_MODEL_RETRY`（`"model_retry"`）已在 `EVENT_NAMES` 里，却**没有任何生产者**。
- **门禁只判「接口存在」**：`compiler/tests/prompt_golive_gate.py` 的 `failure_item_interface` 前置只检查模块是否暴露 `normalize_failure_items` + `filter_visible_failures`，**不检查是否有生产者接线与端到端证据** ⇒ 「接口齐了但没人用」在门禁视角下仍是 pass。
- **AC9 最后一档未闭环**：`ADR-compiler-001` 的 AC9（go-live 前置）与 AC5（K3 可见性）在挡 1 之后仍缺「真实启用」这一档；`docs/architecture/prompt-artifact-layer.md` §3「结构化失败项接口缺失 ⇒ 该域不得启用 prompt 重试」这条禁令因此**仍然生效**。

不做这个 change，prompt 制品层会停在「K3 能算但没人喂、门禁判得过但重试没开」：K3 的可见性过滤缺少真实链路上的对手方（模型看到什么），go-live 门禁的 `failure_item_interface` 前置永远是弱判据，design 场景也只能永远停在 `draft`。

## What Changes

**In Scope**:

- **结构化失败项生产契约（域侧）**：把 `workflow-transformer/design/validate.py` 的失败项映射为 `{code, target, field, reason}`（四键恰齐、值均非空字符串、不合格即报错 fail-closed，不静默丢弃）。落点在 `workflow-transformer/design/`（D1 延续：域侧产 K2/K3，kernel 只装配/定界/哈希/台账）。映射口径（`section` → `code`/`field`、`msg` → `reason`、`target` 的节点定位规则、多节点失败如何拆分）写进 change 的 design.md。
- **可见性过滤接线**：生产出的失败项先经 `filter_visible_failures`（层 1：`target ∈ visible_targets ∪ written_targets`，target 级，范围为空即不放行）**再**经 `filter_failure_items`（层 2：隐藏内容守卫，标记机器派生）才作为 `PromptCall.k3` 入参；过滤后为空 ⇒ 不追加 K3（沿用 renderer 现状，K3 字节入 `prompt_hash`、不入 `context_hash`）。
- **重试驱动（attempt 编排）**：上一轮的结构化失败项作为下一轮 `k3` 输入、`attempt` 递增；重试次数上限与终止条件（达上限 ⇒ 停止重试并按既有 patch 协议 L1/L2 升级，不静默吞失败）；台账写 `model_retry` 事件（事件名已存在）。
- **端到端证据**：用**受控后端**跑两轮真实 runner：attempt=1 产出非空失败项 ⇒ attempt=2 的 `raw/<role>-<attempt>.prompt.txt` 字节含 K3 块；两轮 `prompt_hash` 不同；台账含 `model_retry`。证据落盘可复跑（tests 侧）。
- **门禁与挡 2 状态**：`failure_item_interface` 前置从「接口存在」升级为「接口存在 **且** 生产者接线 **且** 端到端证据存在」；design 挡 2 状态从 **N/A（未启用）** 改为 **enabled** —— **仅当**上述三项证据全绿；否则保持 N/A（不伪造启用）。
- **回归与同步**：四套测试全绿且用例数不低于基线；实际触及的机制真源表述按「已启用」同步（是否需要改 ADR 决策内容 = 否，ADR 状态推进属 architect）。

**Out of Scope**:

- 修改 `RolePatchEnvelope` 字段集、patch 协议 §1 信封语义、协议级 op 动词集。
- 真实模型效果验收（`design-e2e-vertical-slice`）与任何模型行为指标。
- `compiler/kernel/prompt/**` 的 K3 构造/排序/上限（`K3_LIMIT=8` 随 `renderer_version` 冻结，不动）。
- `compiler/fixtures/SHA256SUMS`、`artifacts/**` 既有基线语义。
- `docs/adr/**` 决策内容与 ADR Status（architect 负责）。
- architect 的 IntentBrief 化 / auditor 快照·`graph_hash` 投影 / author 冻结产物全集（已按 2026-12-18 用户裁决登记为偏离，属另一 change）。
- `context_rendered.allowlist` 协议差异、`canonical_source_sha256` 文案漏提（既有结转项）。

## Acceptance

> 判据锚点 = `ADR-compiler-001` AC5（K3 可见性）/ AC9（go-live 前置）+ 机制真源 `docs/architecture/prompt-artifact-layer.md` §3（K3 来源与可见性）/ §5 #3（结构化失败项接口）+ 源方案 `workflow-transformer/设计编译器架构方案.md` §6.4（重试反馈的隔离理由）。以下为草案 AC，立项时由 P0 细化为可勾选项。

- [ ] **R1（失败项生产契约）** `validate.py` 的失败项可映射为 `{code,target,field,reason}`：四键恰齐、值均非空字符串；映射不合格即报错（fail-closed，不静默丢）；`section`→`code`/`field` 与 `target` 定位口径在 design.md 写死并有单测；生产器落 `workflow-transformer/design/`。
- [ ] **R2（可见性过滤真接线）** 生产出的失败项在进入 K3 前必过 `filter_visible_failures`（层 1）+ `filter_failure_items`（层 2）；隐藏标识符（`OPTION`/`recommendation` 等 canary）不出现在 K3 字节、最终 prompt 字节与错误消息中；过滤后为空 ⇒ 不追加 K3；K3 字节计入 `prompt_hash`、不计入 `context_hash`（既有 renderer 口径不回归）。
- [ ] **R3（重试环 + 终止条件）** attempt 递增、上一轮失败项作为本轮 `k3`；重试次数上限与终止条件机判（达上限 ⇒ 停止并按既有 L1/L2 路径升级，不静默吞）；台账写 `model_retry` 事件（`EVENT_NAMES` 已含 `model_retry`）；无失败项 ⇒ 不重试。
- [ ] **R4（端到端证据）** 受控后端跑两轮真实 runner：attempt=1 失败项非空 ⇒ attempt=2 的 raw prompt 字节含 K3 块；两轮 `prompt_hash` 不同；台账含 `model_retry`；证据可复跑（同一命令两次结果一致）；**明确不证明模型效果**。
- [ ] **R5（门禁与挡 2 状态诚实）** `failure_item_interface` 前置升级为「接口 + 生产者接线 + 证据」三项齐备才 pass（缺任一 ⇒ fail，且 active 门禁据此拒绝标 active）；design 挡 2 状态仅在 R1–R4 全绿时由 N/A 改为 enabled，否则保持 N/A（不伪造）。
- [ ] **R6（回归与同步）** compiler/design/plan/exec 四套测试全绿且用例数不低于基线（**258 / 126 / 21 / 16**）；既有测试名集合不减、不新增 skip；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK；实际触及的架构/机制文档同步有证据；不修改 `docs/adr/**` 决策内容（ADR Status 推进属 architect）。

## Capabilities

- **C1 失败项生产可机判**：域校验器 → 结构化失败项的映射有契约、有 fail-closed、有单测与口径文档（不再只有「接口存在」）。
- **C2 K3 可见性真接线**：层 1 + 层 2 过滤在真实链路上生效，隐藏内容不泄露有行为级证据（K3 / prompt 字节 / 错误消息三处）。
- **C3 重试环可观测**：attempt 递增 + `model_retry` 台账 + 上限终止条件，三者都有机判断言。
- **C4 挡 2 状态诚实**：`enabled` 有据可查，否则保持 `N/A`（禁止先宣告后补证据）。

## Impact

- **可能触及**：`workflow-transformer/design/`（失败项生产器 + 重试驱动 + 单测）、`compiler/tests/`（E2E 证据测试 + 门禁前置升级）、`docs/architecture/prompt-artifact-layer.md`（若「已启用」表述需同步）、`.rddf/reviews/`（审稿与验收报告）。
- **不改**：`RolePatchEnvelope` 字段集 / patch 协议语义 / 协议级 op 动词；`compiler/fixtures/**` 基线语义；`artifacts/**`；`docs/adr/**` 决策内容与 Status。
- **依赖**：`compiler-prompt-layer`（内核基线，已归档）、`compiler-prompt-domain-rollout`（K2/K3 契约与门禁，已归档）、`ADR-compiler-001`（AC5 / AC9）、机制真源 §3 / §5 #3、源方案 §6.3 / §6.4。
- **风险与边界**：
  - 证据形态 = 受控后端 ⇒ 只证明「重试链路真的把失败项喂进了 K3」，**不证明模型效果**（模型侧指标属 `design-e2e-vertical-slice`）。
  - `validate.py` 的失败语义与 K3 四键**不是 1:1**（一个 `fail(section,msg)` 可能对应多节点）⇒ 拆分口径是 D4 的核心，映射过粗会让 K3 携带无关上下文。
  - 重试驱动若落域侧 ⇒ kernel 保持无状态装配（D1 不变，R4 类「新增域零内核改动」虽不适用于本 change，但**kernel 零 diff 仍是应尽量保持的边界**）；若落内核 ⇒ 属机制面改动，**须先 architect 决策**（不可由 builder 自选）。
  - **证据形态可能反过来逼出 kernel 改动**：若 D3 选不到「llm-api + 本地 stub」这条不碰 kernel 的路径，就要在 kernel 后端注册表里加测试后端（机制面）⇒ 与「kernel 零 diff」期望冲突，须 architect 裁决，不能由 builder 自选。
  - 重试次数上限与「失败即升级」的衔接要与既有 patch 协议 L1/L2 一致，避免出现第二套失败处置语义。
- **基线**（`compiler-prompt-domain-rollout` 归档后）：compiler/tests 258、design/tests 126、plan 21、exec 16；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK。

## 7. 待定 D 决策（用户确认后回填；未确认前不得开工）

| # | 决策 | 候选项 | 推荐 | 影响面 |
|---|---|---|---|---|
| **D1** | 结构化失败项**生产器**落点 | A 域侧（`workflow-transformer/design/` 内新增生产器/适配器）· B 内核（kernel 侧通用映射器） | **A**（延续 D1：域侧产 K2/K3，kernel 只装配；B 属机制面 ⇒ 需 architect 决策） | 决定 R1 落点、是否触碰 kernel |
| **D2** | **重试驱动（attempt 编排）**落点 | A 域侧（design 运行时递增 attempt 并带上轮失败项）· B 内核（RoleExecutor 承担重试环） | **A**（kernel 保持无状态装配；B 属机制面 ⇒ 需 architect 决策） | 决定 R3 落点、是否触碰 kernel、是否需要新 ADR |
| **D3** | **E2E 证据形态** | A1 受控后端 = **llm-api + 本地 stub HTTP server**（测试侧，kernel 零 diff）· A2 受控后端 = **kernel registry 新增测试后端**（机制面 ⇒ 需 architect 决策）· B 真实模型跑（依赖 `design-e2e-vertical-slice`）· C 受控装配级证据（走 `_prepare_prompt` 不经 backend，非端到端） | **A1**（已核实：runner 只有 `backend` 字符串 id，经 `kernel.backends.registry.resolve_backend` 解析，**无后端注入缝**；已知后端仅 `host-session`（默认，真宿主会话，不可复现）与 `llm-api`（可指向本地 stub ⇒ 唯一不碰 kernel 的确定性路径）） | 决定 R4 可行性；若被迫选 A2 ⇒ 与 D1/D2 的「kernel 零 diff」期望冲突，须 architect 裁决 |
| **D4** | **失败项映射与终止口径** | ① `section`→`code`/`field`、`msg`→`reason`、`target`=节点 id（多节点失败拆多条）· ② attempt 上限与「失败即升级」的衔接（L1/L2） | ①② 需一并定：拆得太粗 ⇒ K3 带无关上下文；拆得太细 ⇒ target 命中率下降 | 决定 R1/R3 的具体口径与机判断言 |

## 8. metis 式缺口自查（builder 自查版，待 planner metis 复审确认）

| # | 歧义 / 缺口 | 需要谁定 |
|---|---|---|
| 1 | 「域校验器」是否只指 `validate.py`？`check_artifacts.py` / `check_ledgers.py` / `check_handoff.py` 产出的失败是否也属「结构化失败项」来源？ | planner metis + 用户（决定来源范围，否则生产契约边界含糊） |
| 2 | `validate.py` 的 `fail(section,msg)` 里 `section` 是什么粒度（阶段？闸门？域？），能否稳定映射到 `field` | 用户/architect（映射口径） |
| 3 | 「受控后端」怎么造？已核实：`RunOptions.backend` 只是字符串 id，由 `compiler/kernel/backends/registry.py::resolve_backend` 解析（**无注入缝**），已知后端仅 `host-session`（默认，真宿主会话 ⇒ CI 不可复现）与 `llm-api`（可指向本地 stub ⇒ 不碰 kernel 的确定性路径）。⇒ D3 需在 A1/A2/C 之间定；A2 属机制面 | 用户 + architect（D3 的可选项与代价） |
| 4 | 台账 `model_retry` 事件的 payload 形状（真源未定义）——本 change 自定义还是需要架构层定？ | architect（若属契约面） |
| 5 | 重试次数上限的默认值（2 / 3）与「达上限后」的对外语义（升级 / 标记失败） | 用户 |
| 6 | 挡 2 启用后，design scenario 是否同时从 `draft` 转 `active`？还是「启用重试」与「场景 active」保持解耦 | 用户 + architect（go-live 门禁语义） |

## 9. 立项后的执行路径（rdd-workflow）

1. planner：metis 复审本稿 → 回填缺口 → 用户 D1–D4 决策 → 5 段定稿 + `.rddf/state/.planner-handoff.json` 同步。
2. rdd-builder P0：生成 `openspec/changes/compiler-prompt-retry-e2e/{proposal.md}`（AC 细化为 R1–R6 可勾选项）；P1 plan；P1.5 依赖/执行模式；P2 实施（worktree）；P2.5 critic（每 change ≤2 轮）；P3 归档 + verifier 验收。
3. 归档门：`failure_item_interface` 前置与挡 2 状态写入 `.rddf/state/builder/` 与 verdict cache（`codebase_commit` 锚定实现分支 tip）。
