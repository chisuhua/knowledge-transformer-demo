---
name: compiler-prompt-domain-rollout
priority: P1
phase: phase-1
category: core-impl
type: feature
状态: "✅ **已完成并归档**（2026-12-18 归档） · 原记录：draft"
主题: compiler-prompt-domain-rollout
依赖: compiler-prompt-layer, ADR-compiler-001, ADR-design-001, ADR-design-002, ADR-design-003, ADR-design-011
来源: ADR-compiler-001（AC2 后半 / AC5 剩余 / AC9）+ compiler-prompt-layer 归档结转
生成时间: 2026-12-17
---

# compiler-prompt-domain-rollout

**主题**: compiler-prompt-domain-rollout

## metis 结论

（`planner` metis 式 gap 清单，2026-12-17 初稿；同日已并入 `metis` subagent 独立复审（session `ses_d7cc3f7dbffezLzGU5Wd5qXkJ9`）的 P0/P1 采纳项；2026-12-17 用户确认 D1-D3 推荐，architect 已收敛一致性；本 improvement 仅做草稿，不创建 openspec change、不改代码。）

### 1. 隐藏意图
- **表面**：把 plan/exec prompt 包补上、把 allowlist 对齐。
- **实际**：兑现 `ADR-compiler-001` 的 go-live 前置（机制真源 §5 / AC9），让 design 场景从 `draft` 走到可审计可回滚的 `active` 路径，并用 plan/exec 各一个场景包实测 AC2 后半“新增域不改内核源码”。核心不是“多几个模板文件”，而是把 K2/K3 的域侧契约闭环成可机判。
- **读集隔离是语义约束**：architect 不得看到 `OPTION` / `recommendation` 不只是“JSON 删键”，必须有行为级证据（K2/渲染/prompt 快照/错误消息不泄露）。

### 2. 歧义
- **K2 投影器落点（已收敛）**：`ADR-design-003` 决策首段 + `ADR-design-011` §1 已给边界——投影/不变量实现仍在 `workflow-transformer/design/`（域实现单点），`compiler/domains/` 只放声明式数据，`compiler/kernel/` 负责可见范围裁剪与配置注入但不得出现域语义词汇。**真正待裁决的是接口形态**（已由 D1 裁决，见 §7）。
- **allowlist 词汇表粒度不足**：`role_read_allowlist.json` 值是节点类型集合，但源方案/ADR 要求含字段级语义（如 architect 仅见 `IntentBrief` + 已决 `CHOICE.chosen`，不得见 recommendation）。仅加 `CHOICE` 会泄露全字段，不加又拿不到 `chosen`。**已由 D2 裁决**（见 §7）。
- **R4 与 Impact 的基线冲突（已识别）**：本 change 可能需要触碰 `compiler/kernel/**`（R5 运行时门禁 / context_rendered 字段 / 接口接线）。若触碰，则“整个 change 的 `compiler/kernel/**` diff 为空”不可成立。**裁决写入 R4**：AC2 后半判据以“新增 plan/exec 场景包的提交/变更集”对 `compiler/kernel/**` 无 diff 为证；若本 change 含核内改动，必须拆分提交并记录 base SHA（核内前置改动 commit 之后的提交范围作为 AC2 后半证据），不得用模糊口径。
- **R5 门禁实现位置二义**：可选 (a) kernel manifest 校验拒 active (b) runner 解析拒 (c) tests/检查脚本守卫。三者改动面与 AC2/AC6 冲突程度不同。默认优先 (c) 测试/检查脚本守卫（不把域语义判定塞进 kernel），但须在 design.md 定死单一机判口径；若选 (a)/(b) 需说明与 AC2/AC6 的一致性。
- **“是否启用 prompt 重试”未声明**：AC9 第 4 项仅在“启用 prompt 重试时”适用；design 是否启用重试决定 R3 证据深度（接口单测 vs 端到端）。**已由 D3 裁决**（见 §7）。
- **context_rendered allowlist 结转项**：协议 §4 示例有 `allowlist` 字段，当前实现 payload 无该字段；其语义/值域也未定。默认**不纳入本 change**（避免核内改动与协议歧义扩散），登记为后续协议对齐项；若纳入则必须同批定值域、改实现/协议/测试并受 R4 基线约束。

### 3. AI slop 风险
- **把 allowlist 改成“看起来更全”而非“与矩阵对齐”**：补齐缺失键容易过度放权（顺手把 architect 放宽）——必须双向断言（必须包含 + 必须不包含）。
- **用字符串拼接伪造 K2 投影器**：把整图 JSON 直接塞进 K2 会形式上满足“有投影器”，但违反 allowlist/可见性与 K2 权威语义。
- **把 K3 做成 stdout 透传**：机制真源禁止原始 stdout / 自由文本；只能走结构化 `{code,target,field,reason}`。
- **为过守卫把域语义词汇塞进 kernel**：plan/exec 投影或失败项映射若写进 `compiler/kernel/**`，会触碰 AC6/AC1 边界并破坏 AC2 后半。
- **顺手把 design 场景标 active 但未闭环前置**：AC9 是硬门。
- **过度设计**：kernel 侧通用投影器注册表/插件机制、通用 validator 框架、plan/exec 多角色多 stage 套餐——均不在本 change。

### 4. 缺失的验收标准（已纳入 R1-R7）
- allowlist 逐角色 must-include/must-not-include 表（含 `driver`、`specifier` 含 `VOICE`、`author` 含 `ADR`/`DESIGN`/`CHOICE`、`architect` 不含 `OPTION`/`recommendation` 且不得泄露已决 CHOICE 的 recommendation 字段、`auditor` 空读集与源方案冲突若保留须有批准记录）；偏离须有批准人+落点+机判形式，不得一句“已登记”带过。
- 行为级 canary：图中放唯一 canary `OPTION`/`recommendation` ⇒ architect 的 K2/渲染 prompt/`raw/<role>-<attempt>.prompt.txt`/错误消息均不含该 canary。
- K2 投影器契约：落点（`workflow-transformer/design/` 实现侧）、输入/输出 schema、确定性（含键序/顺序边界）、`context_hash` 公式在 design.md 钉死并测试。
- R4 可执行判据：记录 base SHA；`git diff --name-only <base>...HEAD -- compiler/kernel` 为空 + `git ls-files --others --exclude-standard -- compiler/kernel` 为空；新增两域后 `runtime_manifest_paths()` 可发现 3 域、无 version 解析 draft 被拒、显式 pin 可解析。
- R5 判定矩阵：design/plan/exec × 5 项前置（pass/fail/N/A，N/A 须理由）；反例测试；门禁位置写死。
- K3：过滤后为空不追加 K3（回归）；reason 不回显隐藏标识符；接口 schema 断例。
- R6：用例数不低于基线且既有测试名集合不减/不 skip；命令+cwd。
- R7：每条结转项绑定确定结果（纳入 / 不纳入+后续归属），无未决状态。

### 5. 边界情况
- **空上下文 / 空 allowlist 角色**：`auditor` 当前 allowlist 为空；K2 应产出稳定空投影（不是省略 K2 块）。
- **K3 过滤后为空**：不追加 K3；不得回归。
- **隐藏信息泄露路径不止 K2**：K3 reason 文本、错误消息、context_rendered payload、prompt_ref 均不得回显隐藏标识符。
- **多域 manifest 并存**：`runtime_manifest_paths()` glob 多域；跨域 scenario_id 重名/目录名与 entry.domain 不一致/任一 manifest 损坏导致全局失败——需测试覆盖。
- **新建 lockfile 历史基线**：plan/exec 新 lockfile 在提交前是 untracked，正踩“未跟踪/浅克隆历史基线退化为空判定”结转项；本 change 应顺手修复并加反例（建议纳入 R7）。
- **allowlist 值域漂移**：未知节点类型/大小写/重复项/缺失角色键须可判；空数组合法。
- **K2 数据内定界符碰撞**：用户输入文本出现 `<<<CONTEXT_DATA>>>` / `<<<END_CONTEXT_DATA>>>` 的确定性处理需覆盖（D1/D2 已覆盖，K2 数据路径需确认）。
- **plan/exec 域无 runner 调用链路**：验收区分“包可解析/可渲染/不改内核”与“已被 runner 使用”。

### 6. 建议修改（已吸收）
- P0：落点边界按 ADR-003/011 收敛；R4 基线写可执行；R1 双向断言；R7 去掉二选一。
- P1：R4/R5/R3/R2/R6 补可机判细节。
- P2：不做注册表/插件机制/通用框架；plan/exec 仅最小 1 scenario × 1 role × draft。

### 7. 已确认决策（用户 2026-12-17 确认，architect 一致性收敛）

> **P0/P1 固定输入（builder 必带）**：进入 rdd-workflow 立项/执行时，D1-D3 必须作为 P0 proposal/design.md 的固定输入与约束，不得由 builder 自行改选。

- **D1（R2/R3 接口形态）= A**：维持“调用方产出 K2/K3，kernel 只装配/锚定”。`workflow-transformer/design/`（后续 plan/exec 对应各自域实现单点）负责产出 K2 投影与 K3 结构化失败项（含可见性过滤）；调用方通过 `PromptCall.k2/k3` 传入；`compiler/kernel/prompt+runner` 只做渲染、定界、`context_hash/prompt_hash`、落盘、台账。**禁止** kernel 侧注册表/插件回调加载域投影器；**禁止** `compiler/domains/` 下放可执行投影逻辑。与 ADR-design-003/011/机制真源一致，无需改 ADR。
- **D2（allowlist 字段级表达策略）= C（B 落地）**：`role_read_allowlist.json` 保持节点类型粗筛真源（补齐/收窄类型层）；字段级隔离由投影器负责（如 architect 只得到已决 `CHOICE.chosen` 必要投影，不暴露 recommendation/options 全量）；行为级 canary 测试锁“不可见字段不泄露”（K2、渲染后 prompt、`raw/*.prompt.txt`、错误消息均不含 canary）。不扩 allowlist schema/不引入解释器。
- **D3（design prompt 重试）= A（分两挡）**：挡 1（本 change 必做）= K3 结构化失败项接口 `{code,target,field,reason}` + 可见性过滤 + 反例/canary + 门禁机判，并明确“缺接口不得启用 prompt 重试”；挡 2（仅当同批接入生产者才宣告启用）= design 端到端 prompt 重试启用，前提是域校验器→结构化失败项生产者接线与端到端证据；否则 design.md 声明为 **N/A（未启用）**，不伪造 E2E。符合 ADR-compiler-001 AC9 第 4 项。

## 架构依据

- `ADR-compiler-001`（Prompt 统一制品层，Status=`Proposed`）：AC2 后半 / AC5（K2 权威 + K3 可见性）/ AC9（go-live 前置）为本 change 主锚点。
- 机制真源 `docs/architecture/prompt-artifact-layer.md`：§1（K2 由内核/runner 经域投影器产出）/ §3（K2/K3 规则）/ §5（go-live 前置 1–5）。
- `ADR-design-002`（执行后端，Proposed）AC-B3：allowlist 上下文约束（read allowlist 真源）。
- `ADR-design-003`（投影与上下文边界）+ `docs/architecture/design-e2e-projections.md`：投影实现单点在 `workflow-transformer/design/`；IntentBrief 等现有投影形态参考。
- `ADR-design-011`（Accepted）：`compiler/domains/<domain>/` 仅声明式数据、不留判定逻辑；`compiler/kernel/` 不得出现域语义词汇；kernel 负责可见范围裁剪与配置注入。
- 既有基线：`compiler/domains/design/role_read_allowlist.json`（首版：缺 `driver`，`specifier` 无 `VOICE`，`architect` 含 `OPTION/TENSION/SH` 且缺 `NEED/ASSUME`，`author` 缺 `ADR/DESIGN/CHOICE`）；`compiler/domains/design/prompts/` 仅 design draft 包；`compiler/kernel/prompt/*` 与 `compiler/kernel/runner.py` 已支持 manifest/渲染/`context_rendered`/`prompt_ref`。
- 结转证据：`.rddf/reviews/compiler-prompt-layer-arch-review.md`。

## 范围

**In Scope**:

1. design `role_read_allowlist.json` 对齐 ADR 真源（补齐 + 收窄）+ 逐角色双向机判测试 + 行为级 canary（不泄露隐藏标识符）。
2. design 域 K2 上下文投影契约/实现（落点在 `workflow-transformer/design/` 实现侧；runner 侧仅装配/定界/哈希；接口形态按 D1 固定）；确定性、allowlist 受限、`context_hash` 覆盖完整投影。
3. 结构化失败项接口 `{code,target,field,reason}` 与 K3 可见性过滤（含隐藏标识符不泄露反例）；明确“缺接口不得启用 prompt 重试”的机判（按 D3 挡 1）。
4. `compiler/domains/plan/prompts/` 与 `compiler/domains/exec/prompts/` 各 1 个最小声明式 scenario 包（1 role × 1 stage × draft，manifest + `.md/.txt` + `versions.lock.json`），用于 AC2 后半实测载体。
5. go-live 门禁机判（机制真源 §5 / AC9 五项，design/plan/exec × pass/fail/N/A 矩阵）+ 反例测试；门禁位置默认 tests/检查脚本（避免 kernel 域语义判定）。
6. 实际触及的 README/架构文档/协议同步；critic 结转项逐条确定性处置。

**Out of Scope**:

- 修改 `docs/adr/**` 决策内容与 ADR Status（architect 负责；若设计裁决要求 ADR 修订则另行走 architect）。
- 修改 `RolePatchEnvelope` 字段集或 patch 协议 §1 信封字段语义；新增协议级 op 动词。
- kernel 侧投影器注册表/插件机制/回调加载；通用 validator 框架。
- 真实模型效果验收 / `design-e2e-vertical-slice`。
- `gate_machine.py` / P7 状态机 / 选择期阻断运行时。
- `compiler/fixtures/SHA256SUMS`、`artifacts/**`、既有 schema 语义变更（除非立项另立裁决）。
- 把原始校验 stdout / 自由文本拼入 K3。
- plan/exec 运行时全链路接线（若当前无调用入口）；本 change 只保证包/契约/守卫可机判。
- design 端到端 prompt 重试启用（D3 挡 2）——除非同批补齐结构化失败项生产者接线与端到端证据并在 proposal 显式放大范围。

## Why

`compiler-prompt-layer` 已归档（2026-12-17）：内核 prompt 机制、design 域 draft 包、runner/ledger 接线、守卫与夹具迁移已落地并通过 AC1–AC11 验收。但 `ADR-compiler-001` 仍有未闭环项被刻意留出：

- **AC2 后半**：尚无 plan/exec 场景包作为“新增域不改内核源码”的实测载体；
- **AC5 剩余**：K2 上下文投影器、K3 结构化失败项接口与可见性过滤的域侧对齐未落地；`compiler/domains/design/role_read_allowlist.json` 仍是首版（缺 `driver`、`specifier` 未含 `VOICE`、`architect` 仍含 `OPTION` 等过宽读集），与 ADR 要求的“补齐 + 收窄”不一致；
- **AC9**：go-live 前置依赖未闭环，design 场景只能维持 `draft`。

不做本 rollout，prompt 制品层会停在“内核可用、域不可上生产”：K2/K3 缺少域侧契约会让 allowlist 与可见性停留在文档承诺；没有 plan/exec 实测载体，AC2 后半无法被机判；design 也无法按 ADR 进入受控 active 生命周期。

## What Changes

1. **design 域读集对齐（AC5/AC9，D2）**：按 ADR 真源对齐 `compiler/domains/design/role_read_allowlist.json`（补齐缺失键、收窄过宽读集）；逐角色双向断言 + 行为级 canary。
2. **K2 上下文投影契约落地（AC5/AC9，D1/D2）**：在 `workflow-transformer/design/` 侧提供 design 域 K2 投影实现/契约（受 allowlist 约束、确定性、无截断、`context_hash` 覆盖完整投影）；调用方传入 `PromptCall.k2`；runner/kernel 仅负责装配/定界/哈希。
3. **K3 结构化失败项接口与可见性过滤（AC5/AC9，D1/D3 挡 1）**：定义域校验器→内核的结构化失败项接口 `{code,target,field,reason}`；K3 只纳入本角色 K2 可见范围或本轮写入范围内条目；补隐藏标识符不泄露反例；缺接口不得启用 prompt 重试。
4. **plan/exec 最小场景包（AC2 后半）**：新增 `compiler/domains/plan/prompts/`、`compiler/domains/exec/prompts/` 各 1 个最小声明式 scenario 包（manifest + `.md/.txt` + `versions.lock.json`，draft），作为“新增域不改内核源码”实测载体。
5. **go-live 门禁与守卫（AC9，D3）**：新增 tests/检查脚本，对照机制真源 §5/AC9 逐项机判（含反例）；缺项阻止 active（机判口径在 design.md 固定）；design 重试启用状态按 D3 显式声明。
6. **结转项确定性处置（R7）**：`context_rendered.allowlist` 默认不纳入本 change（登记后续协议对齐归属）；历史基线守卫空判定退化纳入本 change 修复+反例（因新建 lockfile 会踩中）；`canonical_source_sha256` 文案漏提 / `.rddf/plans/compiler-prompt-layer.md` 主仓漂移给出明确归属。

## Capabilities

- **C1 读集可机判**：design（及后续 plan/exec）角色读集由 allowlist 真源声明并被测试锁定，补齐与收窄均可回归；隐藏字段不泄露有行为级证据。
- **C2 K2 权威可验证**：K2 只承载 allowlist 投影结果，确定性可复算；不截断、`context_hash` 覆盖完整投影的既有契约不回退。
- **C3 K3 不泄露**：结构化失败项经可见性过滤后进入 K3；隐藏信息不出现在 K3/最终 prompt/错误消息中。
- **C4 新域零内核改动可证**：plan/exec 场景包落地后，AC2 后半 diff 判据可执行（按 R4 记录的 base/范围）。
- **C5 go-live 可门禁**：场景从 draft 升 active 前，AC9 前置缺口可被机判阻断。

## Impact

- **可能触及**：`compiler/domains/design/role_read_allowlist.json`、`compiler/domains/design/prompts/**`（仅当版本/状态调整）、`compiler/domains/plan/prompts/**`、`compiler/domains/exec/prompts/**`、`workflow-transformer/design/`（K2 投影实现/测试）、`compiler/kernel/prompt/**` 或 `compiler/kernel/runner.py`（仅当 R5/R7 选择的机判口径必须且与 AC2/AC6 一致；需在 design.md 证明不引入域语义）、`compiler/tests/**`、必要的 `docs/architecture/**` / `compiler/README.md` 同步。
- **不改**：`RolePatchEnvelope` 字段集与 patch 协议 §1 信封字段语义；协议级 op 动词集；`compiler/fixtures/**` 既有基线语义；`artifacts/**`；gate_machine / P7 状态机。
- **依赖**：`compiler-prompt-layer`（已归档，内核基线固定）；`ADR-compiler-001`（Proposed，AC2 后半 / AC5 / AC9）；`ADR-design-002`（AC-B3）；`ADR-design-003`（投影单点）；`ADR-design-011`（目录边界）。
- **风险与边界**：D1/D2 已收敛（无需改 ADR）；plan/exec 场景包在无真实调用链时只证明“包可解析/可渲染/不改内核”，不证明模型效果；design prompt 重试挡 2 未默认启用（无生产者接线则 N/A）；宿主注入、A 后端 K1 软约束、模板措辞语义漂移仍属 ADR-compiler-001 残余风险。
- **基线**（compiler-prompt-layer 归档后）：compiler/tests 234、design 111、plan 21、exec 16；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK。

## Acceptance

> 立项后由 `rdd-builder` P0 生成 `proposal.md` 时细化为可勾选 AC；本草稿的判据锚点 = ADR-compiler-001 AC2 后半 / AC5 / AC9 + 机制真源 §1/§3/§5。

- [ ] **R1（design allowlist 对齐，D2）** `compiler/domains/design/role_read_allowlist.json` 与 ADR 真源对齐：逐角色 must-include/must-not-include 断言覆盖至少 `driver`（存在且含所需上游类型）、`specifier` 含 `VOICE`、`author` 含 `ADR`/`DESIGN`/`CHOICE`、`architect` 不含 `OPTION`/`recommendation` 且不得泄露推荐/未决选项字段（字段级约束按 D2 由投影器+canary 机判）、`auditor` 空读集与源方案冲突若保留须有批准人+落点+机判登记。行为级 canary：含唯一 canary OPTION/recommendation 的图经 architect 投影/渲染后，K2、prompt 字节、`raw/<role>-<attempt>.prompt.txt`、错误消息均不含 canary。
- [ ] **R2（K2 投影契约，D1/D2）** design 域 K2 投影有明确落点（`workflow-transformer/design/` 侧实现，kernel 仅装配/定界/哈希；调用方传入 `PromptCall.k2`）与输入/输出契约；同输入字节级确定（含键序/顺序边界在测试中固定）；只包含 allowlist 允许内容；`context_hash` 覆盖完整 K2 投影；K2 不截断；K2 数据含定界符碰撞有确定性处理或显式测试。接口形态与 ADR-003/011 一致性在 design.md 记录。
- [ ] **R3（K3 结构化失败项与可见性，D1/D3 挡 1）** 启用 prompt 重试的路径使用结构化失败项 `{code,target,field,reason}`；K3 仅包含本角色 K2 可见范围或本轮写入范围内条目；隐藏 `OPTION`/`recommendation` canary 不出现在 K3、最终 prompt 字节与错误消息中；过滤后为空则不追加 K3；K3 字节计入 `prompt_hash`、不计入 `context_hash`；缺接口不得启用 prompt 重试（机判）。design 是否启用重试在 design.md 显式声明（D3：未接入生产者则 N/A，不伪造 E2E）。
- [ ] **R4（AC2 后半实测载体，可执行）** 新增 `compiler/domains/plan/prompts/` 与 `compiler/domains/exec/prompts/` 各 1 个最小合法 scenario 包（draft，manifest + `.md/.txt` + `versions.lock.json`），可被现有机制校验/解析。证据：记录 base SHA；`git diff --name-only <base>...HEAD -- compiler/kernel` 为空 + `git ls-files --others --exclude-standard -- compiler/kernel` 为空（若本 change 含核内前置改动，base 取该前置改动后的提交并在 design.md 说明拆分）；`runtime_manifest_paths()` 发现 3 域；无 version 解析 draft 被拒、显式 pin 可解析；既有 prompt 测试不因新增域包改 kernel 源码。
- [ ] **R5（go-live 门禁，单一机判口径，D3）** 对照机制真源 §5 / ADR-compiler-001 AC9 五项给出 design/plan/exec 判定矩阵（pass/fail/N/A，N/A 附理由）；门禁位置写死（默认 tests/检查脚本）；至少 1 条反例测试证明缺项会红/被拒；缺项场景不得标记或解析为 active（口径与实现位置一致）；design 第 4 项（prompt 重试接口）按 D3 挡 1/挡 2 如实判定。
- [ ] **R6（回归与同步）** compiler/design/plan/exec 四套测试全绿且用例数不低于基线（234/111/21/16）；既有测试名集合不减、不新增 skip；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK；涉及协议/README/架构文档的同步项按实际范围完成并有证据；不修改 `docs/adr/**` 决策内容（除非单独 architect 裁决）。
- [ ] **R7（结转项确定性处置）** 每条结转项绑定确定结果：`context_rendered.allowlist` 差异 = **不纳入本 change**，登记后续协议对齐归属（若后续纳入须同批定值域/改协议/实现/测试）；历史基线守卫“未跟踪/浅克隆退化为空判定”= **纳入本 change**（新建 lockfile 会踩中）并补反例；`canonical_source_sha256` 文案漏提 / `.rddf/plans/compiler-prompt-layer.md` 主仓漂移 = 明确归属（纳入本 change 的文档/清理范围或登记不纳入理由）。无“或”式未决。
