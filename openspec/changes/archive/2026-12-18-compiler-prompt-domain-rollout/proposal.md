# compiler-prompt-domain-rollout

**ac_sharing**: full
**source_improvement**: compiler-prompt-domain-rollout
**siblings**: []

## Why

`compiler-prompt-layer` 已归档（2026-12-17）：内核 prompt 机制、design 域 draft 包、runner/ledger 接线、守卫与夹具迁移已落地并通过 AC1–AC11 验收。但 `ADR-compiler-001` 仍有未闭环项被刻意留出：

- **AC2 后半**：尚无 plan/exec 场景包作为“新增域不改内核源码”的实测载体；
- **AC5 剩余**：K2 上下文投影器、K3 结构化失败项接口与可见性过滤的域侧对齐未落地；`compiler/domains/design/role_read_allowlist.json` 仍是首版（缺 `driver`、`specifier` 未含 `VOICE`、`architect` 仍含 `OPTION` 等过宽读集），与 ADR 要求的“补齐 + 收窄”不一致；
- **AC9**：go-live 前置依赖未闭环，design 场景只能维持 `draft`。

不做本 rollout，prompt 制品层会停在“内核可用、域不可上生产”：K2/K3 缺少域侧契约会让 allowlist 与可见性停留在文档承诺；没有 plan/exec 实测载体，AC2 后半无法被机判；design 也无法按 ADR 进入受控 active 生命周期。

- `ADR-compiler-001`（Prompt 统一制品层，Status=`Proposed`）：AC2 后半 / AC5（K2 权威 + K3 可见性）/ AC9（go-live 前置）为本 change 主锚点。
- 机制真源 `docs/architecture/prompt-artifact-layer.md`：§1（K2 由内核/runner 经域投影器产出）/ §3（K2/K3 规则）/ §5（go-live 前置 1–5）。
- `ADR-design-002`（执行后端，Proposed）AC-B3：allowlist 上下文约束（read allowlist 真源）。
- `ADR-design-003`（投影与上下文边界）+ `docs/architecture/design-e2e-projections.md`：投影实现单点在 `workflow-transformer/design/`；IntentBrief 等现有投影形态参考。
- `ADR-design-011`（Accepted）：`compiler/domains/<domain>/` 仅声明式数据、不留判定逻辑；`compiler/kernel/` 不得出现域语义词汇；kernel 负责可见范围裁剪与配置注入。
- 既有基线：`compiler/domains/design/role_read_allowlist.json`（首版：缺 `driver`，`specifier` 无 `VOICE`，`architect` 含 `OPTION/TENSION/SH` 且缺 `NEED/ASSUME`，`author` 缺 `ADR/DESIGN/CHOICE`）；`compiler/domains/design/prompts/` 仅 design draft 包；`compiler/kernel/prompt/*` 与 `compiler/kernel/runner.py` 已支持 manifest/渲染/`context_rendered`/`prompt_ref`。
- 结转证据：`.rddf/reviews/compiler-prompt-layer-arch-review.md`。

## What Changes

**In Scope**:

- design `role_read_allowlist.json` 对齐 ADR 真源（补齐 + 收窄）+ 逐角色双向机判测试 + 行为级 canary（不泄露隐藏标识符）。
- design 域 K2 上下文投影契约/实现（落点在 `workflow-transformer/design/` 实现侧；runner 侧仅装配/定界/哈希；接口形态按 D1 固定）；确定性、allowlist 受限、`context_hash` 覆盖完整投影。
- 结构化失败项接口 `{code,target,field,reason}` 与 K3 可见性过滤（含隐藏标识符不泄露反例）；明确“缺接口不得启用 prompt 重试”的机判（按 D3 挡 1）。
- `compiler/domains/plan/prompts/` 与 `compiler/domains/exec/prompts/` 各 1 个最小声明式 scenario 包（1 role × 1 stage × draft，manifest + `.md/.txt` + `versions.lock.json`），用于 AC2 后半实测载体。
- go-live 门禁机判（机制真源 §5 / AC9 五项，design/plan/exec × pass/fail/N/A 矩阵）+ 反例测试；门禁位置默认 tests/检查脚本（避免 kernel 域语义判定）。
- 实际触及的 README/架构文档/协议同步；critic 结转项逐条确定性处置。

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
