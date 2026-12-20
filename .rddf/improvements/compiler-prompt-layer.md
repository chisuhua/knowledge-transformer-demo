---
name: compiler-prompt-layer
priority: P1
phase: phase-1
category: core-impl
type: feature
状态: "✅ **已完成并归档**（2026-12-17 归档） · 原记录：pending"
主题: compiler-prompt-layer
依赖: ADR-compiler-001, ADR-design-001, ADR-design-002, ADR-design-011
来源: ADR-compiler-001（Prompt 统一制品层，Status=Proposed）
生成时间: 2026-12-17
---

# compiler-prompt-layer

**主题**: compiler-prompt-layer

## metis 结论

（`planner → metis` 1 轮 gap 分析，2026-12-17；处置见下）

- **已采纳的 scope 裁决**：拆两个 change（用户 2026-12-17 选方案 A）—— 本 change = 内核 prompt 机制 + 守卫 + 夹具迁移 + 同步清单；域落地（K2 投影器、K3 失败项接口、read allowlist 对齐、plan/exec 场景包、go-live 门禁）→ 后续 `compiler-prompt-domain-rollout`（roadmap backlog，依赖本 change）。
- **已并入的必须裁决**：AC2 `<base>` 按拆分后的内核基线重写；ADR §6 的 architect 同步行（两份 README、patch 协议 §1/§4）与未入库架构文档提交作为**开工门禁**（见 Impact）；runner legacy 兼容；manifest / versions.lock / 哈希字节级形状 + golden 样例；`renderer_hash` 覆盖渲染规则字节；模板花括号与 K2 定界符碰撞、K3 空集与上限语义；每条新守卫带反例自检；既有测试基线计数（174/111/21/16）。
- **未采纳（写明）**：metis 建议把 `role_read_allowlist.json` 对齐矩阵在本 change 内落成 golden 期望 —— 该矩阵需逐角色改域数据并依赖 K2 投影契约，属 `compiler-prompt-domain-rollout`（AC5 / AC9）；本 change 只要求 `test_single_impl.py` 同步与 design 声明式 prompt 包。

## 架构依据

- `ADR-compiler-001`（Prompt 统一制品层，Status=`Proposed`）：唯一决策、选项、后果/代价、同批原子同步清单、Verification AC1–AC9（本提案 Acceptance 逐条映射）。
- 机制真源 `docs/architecture/prompt-artifact-layer.md`：§1 五层固定顺序（K1→D1→D2→K2→K3）、§2 domain manifest 与发现规则、§3 模板/变量闭集/K2/K3、§4 哈希/版本锁/生命周期/字节域、§5 守卫矩阵与 go-live 前置依赖。**定义只此一处**，本提案不复制定义。
- `ADR-design-001`（E2E 主线）：状态跳转 / 重试 / 权限校验归 runner；模型只产语义 patch；`RolePatchEnvelope` 字段集冻结（约束 3 / patch 协议 §1）。
- `ADR-design-002`（默认执行后端，Status=`Proposed`）：fresh session + allowlist 上下文；`model_called` 台账；P-4 宿主注入另记。
- `ADR-design-011`（项目布局，Status=`Accepted`，含 2026-12-16 用户批准窄修订）：`compiler/kernel/prompt/` 与 `compiler/domains/<domain>/prompts/` 目录边界；AC2(iii) 允许 `.md`/`.txt`；AC2(iv) 装载期配置校验窄例外；AC6 词表口径。
- 既有代码：`compiler/kernel/runner.py`（当前只投 fragments）、`compiler/kernel/ledger.py`（`EVENT_NAMES` 无 `context_rendered`）、`compiler/tests/live_e2e_test.py:185-244`（内联三段 f-string prompt）、`compiler/tests/test_single_impl.py`（`DESIGN_TOKENS` / `DATA_DRIVEN_WHITELIST` / `test_iii_no_py_under_domains`）。
- 本提案**不代判**任何 ADR 转 `Accepted`（`ADR-compiler-001` 保持 `Proposed`，判定权在 architect）。

## 范围

**In Scope**:

1. **内核 prompt 模块**（`compiler/kernel/prompt/`）：manifest 装载与 schema 校验（必填字段、扩展名 `.md`/`.txt`、路径守卫禁绝对路径 / `..` / 逃根符号链接、每绑定键 active 至多一个）；生命周期解析（`draft|active|deprecated|retired`）与只读 `resolve(scenario_id, version)`；确定性渲染器（K1 固定协议块 + D1 + D2 + K2 定界块 + K3 重试块；`{{name}}` 闭集 `{stage, role, instance, variant, run_id, attempt}` 单层替换，未知 / 缺失变量或越界语法 fail-closed）；内核块资产 `manifest.json` + `versions.lock.json`（`protocol_version`/`protocol_hash`、`renderer_version`/`renderer_hash`）；K3 构造（结构化输入按 `(code,target,field,reason)` 字典序、默认上限 8、只取前 8、可见性过滤）；运行时解析根只认 `compiler/domains/*/prompts/manifest.json`。
2. **design 域声明式 prompt 包**（`compiler/domains/design/prompts/`：`manifest.json` + `.md`/`.txt` 模板 + `versions.lock.json`）。scenario 在 `compiler-prompt-domain-rollout` 完成 go-live 前置前只可为 `draft`（可显式钉选，不可默认解析）。包内只允许声明式数据（无 `.py`）。
3. **runner / 台账接线**：`model_called` payload 追加 `prompt_ref`（`scenario_id, version, content_hash, protocol_version, protocol_hash, renderer_version, renderer_hash`）与 `prompt_source`（`active_default|explicit_pin`）；`runner.py` 写 `prompt_hash`（= 交付后端的单一 fragment 字节哈希，含全部层与分隔符）并原样落盘 `raw/<role>-<attempt>.prompt.txt`；`context_rendered` 加入 `ledger.EVENT_NAMES`（只加此一项）；**legacy 兼容**：不传 prompt 配置时既有 `fragments` 路径行为不变、既有 `test_kernel_runner` 全绿；启用时渲染失败在 `start_session()` 前 fail-closed（不建会话、不写 `model_called`、不落 prompt 文件）；启用时 `fragments` 恰为单一字符串；信封字段集不变。
4. **模板语法 / 定界 / 重试边界**（写入 change 的 `design.md` 并落测试）：JSON 示例单花括号为字面；字面 `{{` 写法、未闭合 `{{name`、未知/缺失变量、include / 循环 / 表达式 ⇒ fail-closed；变量替换只作用于 D1/D2、不触碰 K2/K3；K2 定界符（`<<<CONTEXT_DATA>>>` / `<<<END_CONTEXT_DATA>>>`）在文本中碰撞的确定性处理（或显式登记已知限制）；K3 仅在过滤后仍有非空结构化条目时出现于尾部（过滤后为空 ⇒ 无 K3）。
5. **守卫与测试**：`compiler/tests/test_single_impl.py` 同步（`DATA_DRIVEN_WHITELIST` 窄例外口径含 `kernel/prompt`；`test_iii_no_py_under_domains` 改为扩展白名单检查：`domains/**` 仅 `.json`/`.yaml`，仅 `prompts/` 下额外允许 `.md`/`.txt`，其余扩展名违规；新增语义词表守卫只扫 `compiler/kernel/prompt/**`，词表载体放 tests 侧，阳性/阴性对照；既有 `DESIGN_TOKENS` 口径不变 —— 注意既有字符串常量是**子串**匹配，新增 kernel `prompt` 源码/资产须避开 `REQ`/`OPTION` 等子串，如 `REQUIRED`/`OPTIONAL`）；新增测试覆盖机制真源 §5 守卫矩阵中本 change 适用项（manifest 校验、lockfile 等式链与提交历史基线、内核块资产、生命周期/钉选、渲染确定性、层序与内核块不可覆盖、字节域/台账锚定、夹具分离）。
6. **夹具迁移**：`compiler/tests/live_e2e_test.py` 的内联三段 f-string prompt 迁入 `compiler/tests/fixtures/prompts/`（fixture manifest + 模板）；夹具复用同一 renderer 的低层入口；迁移后图内容/需求文本走 K2、失败反馈走结构化 K3（不得把插值文本塞进 D2）；运行时入口拒绝 fixture manifest；运行时解析根集合断言不含 fixture 路径。
7. **同步清单（builder 侧，ADR §6）**：`compiler/tests/test_single_impl.py`（同第 5 项）。

**Out of Scope**:

- **域落地**（归后续 `compiler-prompt-domain-rollout`）：K2 上下文投影器、K3 结构化失败项接口（域校验器→内核）与可见性过滤的域侧对齐、`compiler/domains/design/role_read_allowlist.json` 对齐（补齐 + 收窄）、plan/exec 场景包与 AC2 后半「新增域不改内核源码」实测载体、go-live 门禁（ADR AC5 剩余 / AC9 / AC2 后半）。
- **architect 侧同步项**（ADR §6 剩余两行，**开工门禁**，不归 builder 代改）：`compiler/README.md` + `compiler/kernel/README.md`；`docs/architecture/design-e2e-patch-protocol.md`（§1 模型语义输出/runner 回填分工、§4 `prompt_ref`/`prompt_source`、prompt 快照路径、既有「11 项」与 §1 示例计数差事实性对齐）。
- 修改 `docs/adr/**` 与 `docs/architecture/**`（含 ADR `关联 change` 回填，属 architect）。
- `gate_machine.py`（G1/G2 状态机）—— 归 `design-gate-machine`。
- 新增协议级 op 动词（须升 `protocol_version`，属内核改动）。
- 清理既有 `compiler/kernel/**/*.py` 内的域角色名（如 `writer=evaluator`；ADR 已登记残余风险，另案）。
- 修改 `RolePatchEnvelope` 字段集或 patch 协议 §1 信封字段语义（冻结）。
- 域 prompt 措辞的语义正确性 / 模板文字与 schema 一致性（ADR 残余风险，非机判）、真实模型效果验收（`design-e2e-vertical-slice`）。
- 其他域实现改动、schema、夹具图、`artifacts/**`、`compiler/fixtures/SHA256SUMS`。

## Why

现状没有 prompt 制品体系：`compiler/tests/live_e2e_test.py:185-244` 的内联三段 f-string（specifier / architect / author）混写角色与内核字段、逐字钉死夹具 id，不是运行时角色 prompt；`runner.py` 只把 `fragments` 投给 session，没有角色 prompt 的组装、版本与登记面（`ADR-design-002` 把「角色 prompt 组织」留待另立 ADR）。

三个域的模型角色各自无共享 prompt 合同 ⇒ 跨域复用、版本审计、漂移检测都无载体。`ADR-compiler-001` 已裁决建立 Prompt 制品层（域声明式分层模板 + 内核确定性渲染 + 版本/台账锚定）；本 change 落内核机制、design 域声明式包、守卫与夹具迁移。域落地与 go-live 前置另立 `compiler-prompt-domain-rollout`（依赖本 change 固定内核基线后，AC2 后半「新增域不改内核源码」判据才有合法基线）。

## What Changes

1. `compiler/kernel/prompt/`：新增内核 prompt 模块（manifest 装载 / schema / 路径守卫 / active 唯一、生命周期 `resolve`、确定性渲染器、K3 构造、内核块资产 `manifest.json` + `versions.lock.json`）。
2. `compiler/domains/design/prompts/`：新增 design 域声明式 prompt 包（`manifest.json` + `.md`/`.txt` 模板 + `versions.lock.json`；场景先标 `draft`）。
3. `compiler/kernel/runner.py` + `ledger.py`：`model_called` 增 `prompt_ref`/`prompt_source`；写 `prompt_hash` 并落盘 `raw/<role>-<attempt>.prompt.txt`；`context_rendered` 入 `EVENT_NAMES`（仅此一项）；legacy 无 prompt 配置路径不变。
4. 模板 / 定界 / 重试边界落实（见 In Scope 第 4 项）并在 `design.md` 钉死字节口径（manifest / versions.lock 精确形状、`layers` 形式、canonical JSON 参数、`renderer_hash` 覆盖渲染规则字节）。
5. `compiler/tests/live_e2e_test.py` → `compiler/tests/fixtures/prompts/` 夹具迁移（图内容走 K2、失败反馈走 K3）。
6. `compiler/tests/test_single_impl.py` 同步 + 新增 `kernel/prompt/**` 语义词表守卫 + §5 守卫矩阵测试 + 每条新守卫反例自检；既有回归全绿。

## Capabilities

- **C1 确定性可审计**：同输入逐字节确定；内容哈希 + 提交历史基线锁 + 台账 `prompt_ref` 可按精确版本复算历史。
- **C2 分层所有权可测**：五层固定顺序 K1→D1→D2→K2→K3；域只拥有 D1/D2；内核块不可覆盖 / 省略。
- **C3 可维护**：生命周期 `draft|active|deprecated|retired` + 显式钉选 + 回滚路径；旧版本字节不删、可精确只读查询。
- **C4 夹具与运行时分离**：测试夹具模板走同一 renderer 但不在运行时 manifest 根。
- **C5 兼容不回退**：信封字段集不变；legacy `fragments` 路径与既有测试不变；`prompt_hash` 字节域口径可复算。

## Impact

- **新增目录**：`compiler/kernel/prompt/`、`compiler/domains/design/prompts/`、`compiler/tests/fixtures/prompts/`（与 `ADR-design-011` 已批准窄修订一致）。
- **触及文件**：`compiler/kernel/runner.py`、`compiler/kernel/ledger.py`、`compiler/tests/test_single_impl.py`、`compiler/tests/live_e2e_test.py`、`compiler/tests/fixtures/**`。
- **开工门禁（architect 侧，builder 启动前须完成）**：① `compiler/README.md` + `compiler/kernel/README.md`（登记 `kernel/prompt` 与 `domains/<domain>/prompts/` 边界）；② `docs/architecture/design-e2e-patch-protocol.md` §1/§4 同步；③ 提交未入库架构文档基线（`ADR-compiler-001`、`docs/architecture/prompt-artifact-layer.md`、`ADR-design-011` 窄修订、审稿报告）；④ 立项后回填 ADR `关联 change` 行。
- **不改**：信封字段集、`compiler/fixtures/**`、`artifacts/**`、schema、`compiler/fixtures/SHA256SUMS`。
- **依赖**：`ADR-compiler-001`（Proposed）；`ADR-design-011` 窄修订（已落地）；`design-e2e-runtime` / `design-p7-single-impl` / `design-e2e-runtime-p2`（已归档）。
- **风险与边界**：§5 go-live 前置未闭环 ⇒ 场景保持 `draft`（由 `compiler-prompt-domain-rollout` 收口）；既有 kernel `.py` 域角色名不在收窄后的 `DESIGN_TOKENS` 机判内（ADR 残余风险，另案）；宿主注入 / A 后端 K1 user 级软约束 / 模板措辞与 schema 的语义漂移不因本层消除（ADR 负面/风险章）。
- **测试基线（改动前，已实测）**：`compiler/tests` 174、`design/tests` 111、`plan/tests` 21、`exec/tests` 16；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK。

## Acceptance

> 逐条映射 `ADR-compiler-001` Verification；判据定义以 `docs/architecture/prompt-artifact-layer.md` 为准。本 change 覆盖 AC1 / AC3 / AC4 / AC6 / AC7 / AC8 + AC2 前半 + AC5 的变量边界与 K3 字节归属 + builder 侧同步项 + 回归；AC2 后半（新增域不改内核源码实测载体）、AC5 的 K2 权威 / K3 可见性域侧过滤、AC9 → `compiler-prompt-domain-rollout`。

- [ ] **AC1（语义词表守卫口径可达 + 域为声明数据）** ① 既有 `test_single_impl.py::DESIGN_TOKENS` 对既有 `compiler/kernel/**/*.py` 口径不变且现状全绿（`patch_auth.py` 的 `writer=evaluator` 文档串与 `/proc/<pid>/status` 路径不误报），新增 `kernel/prompt/**` 源码/资产不含 `DESIGN_TOKENS` 子串（如 `REQUIRED`/`OPTIONAL` 里的 `REQ`/`OPTION`）；② 新增词表守卫只扫 `compiler/kernel/prompt/**`（模块 + 内核固定块资产），词表载体在 tests 侧；注入 `CHOICE` 或 `architect` 到该范围样本 ⇒ 红；含 `/proc/<pid>/status` 与 `compiler/domains/<domain>/prompts/manifest.json` 路径字面量的样本 ⇒ 绿；③ `compiler/domains/<domain>/` 的 prompt 包只有声明式数据（`.json` + `.md`/`.txt`，无 `.py` 或可执行逻辑）。
- [ ] **AC2（manifest 校验、active 唯一 + 精确字节形状）** 非法 manifest（缺字段 / 未知 `layers` 键 / 未知状态 / 路径含 `..` 或逃出根 / 重复 active 绑定 / 非允许扩展名）被拒；合法 manifest 解析出唯一 active scenario；`manifest.json` / `versions.lock.json` 的精确形状（含 `layers` 形式、哈希前缀）与 canonical JSON 编码在 change 的 `design.md` 钉死并落 golden 样例 + 独立进程重算一致；`test_single_impl.py` 的 AC2(iii)/AC2(iv) 口径同步后仍绿（含反例自检：`domains/design/` 非 `prompts/` 下放 `.txt` ⇒ 红；非 prompt 模块读 `domains/**` 并 raise ⇒ 仍红）。
- [ ] **AC3（确定性 + fail-closed 渲染）** 对固定输入元组 `(manifest_entry, protocol 版本/哈希, renderer 版本/哈希, call_meta, K2 投影, K3 结构化条目)`，两个独立进程渲染输出与固定黄金哈希逐字节相等；未知变量、缺失变量、引用图投影值、模板中出现 include / 循环 / 表达式语法均渲染失败，不产出空串 prompt；模板语法边界（JSON 示例单花括号字面、字面 `{{` 写法、未闭合 `{{name`）落黄金用例；变量替换只作用于 D1/D2、不触碰 K2/K3。
- [ ] **AC4（固定组装顺序与内核块不可覆盖）** 渲染结果按 K1 → D1 → D2 → K2 的固定分隔符与顺序出现，K3 只在过滤后仍有非空结构化条目时于尾部存在（过滤后为空 ⇒ 无 K3；排序键 `(code,target,field,reason)` 字典序、上限 8 取前 8 稳定截断）；manifest 无法配置或替换任一内核块（越界键被拒），模板无法关闭协议块 / 重试块；K1 的 op 动词恰为协议级三动词且不含域语义词汇；K2 无截断且 `context_hash` 覆盖完整投影；K2 定界符碰撞有确定性处理或显式登记已知限制。
- [ ] **AC5a（变量边界 + K3 字节归属）** 模板引用未在 `meta_vars` 或不在闭集 `{stage, role, instance, variant, run_id, attempt}` 的变量 ⇒ 渲染失败；K3 字节计入 `prompt_hash`、不计入 `context_hash`（后者只覆盖 K2 投影）。
- [ ] **AC6（台账锚定、信封真源一致、字节域明确 + legacy 兼容）** 启用 prompt 的新 run 的 `model_called` payload 含 `prompt_ref` 与 `prompt_source` 且与渲染所用版本一致；`prompt_hash` 等于 runner 交付后端的单一 fragment 字节哈希、等于 `raw/<role>-<attempt>.prompt.txt` 字节哈希、等于 `session.request_body()` 中该单一 fragment 的字节哈希；宿主注入字节不入 `prompt_hash` 且按 P-4 另记；`RolePatchEnvelope` 字段集与 `design-e2e-patch-protocol.md` §1 完全一致（不增删字段、不含 `prompt_ref`）；不传 prompt 配置时 legacy `fragments` 路径行为不变、既有 `test_kernel_runner` 全绿；启用时渲染失败在 `start_session()` 前 fail-closed（不建会话、不写 `model_called`、不落半截 prompt 文件）；启用时 `fragments` 多元素 ⇒ 拒绝；`raw/<role>-<attempt>.prompt.txt` 的 `role`/`attempt` 受校验（禁路径分隔符 / `..`）。
- [ ] **AC7（域/内核基线守卫与生命周期）** 模板改一字节而未升 `version`（即使同批改 manifest 与 lockfile 的 hash）⇒ 等式链 / lockfile 提交历史基线 guard 红；共享 D1 模板被改动牵动未升版引用方 ⇒ 红；内核块同 `protocol_version`/`renderer_version` 改字节 ⇒ 红；`renderer_hash` 覆盖渲染规则字节（渲染器源码/固定规则 + 内核块资产规范材料），只改渲染逻辑/分隔符/K3 上限而不升 `renderer_version` ⇒ 红；`draft → active → deprecated → retired` 迁移后该 `(scenario_id, version)` 的 `content_hash` 与历史 `prompt_ref` 保持一致；默认解析拒绝 `draft`/`deprecated`/`retired`，显式钉选仅解析非 `retired` 且台账记 `prompt_source=explicit_pin`；`retired` 版本仍可 `resolve(scenario_id, version)` 只读查询且模板字节未删；`context_rendered` 以 `payload` 内嵌形状写入且只新增该事件（不顺手补齐协议 §4 其他事件），既有 `test_kernel_ledger` 仍绿。
- [ ] **AC8（夹具分离非平凡）** `compiler/tests/live_e2e_test.py` 中不再有内联运行时 prompt f-string；夹具模板在 `compiler/tests/fixtures/prompts/`；运行时解析入口显式接收 fixture manifest 路径/目录时必须报「不在运行时 manifest 根」；夹具复用同一 renderer 处理自身 fixture manifest；运行时解析根集合的断言证明 fixture 路径不在其中；迁移后图内容 / 需求文本走 K2、失败反馈走结构化 K3（不得只把插值文本搬进 D2 模板即算完成）。
- [ ] **AC9（builder 侧同步项）** `compiler/tests/test_single_impl.py` 同步完成（`DATA_DRIVEN_WHITELIST` 窄例外口径、`test_iii_no_py_under_domains` 扩展白名单、新增 `kernel/prompt/**` 语义词表守卫 + 阳性/阴性对照；既有 `DESIGN_TOKENS` 口径不变）；对 ADR §6 的 architect 侧同步项（README × 2、patch 协议）只做只读一致性断言，不修改那些文件。
- [ ] **AC10（新守卫反例自检）** 新增每条守卫（扩展名校验、语义词表、lockfile 历史基线等）各带「注入违规样本 ⇒ 红」常驻自检；阴性对照不止于空集。
- [ ] **AC11（既有回归不倒退）** 改动前基线：`compiler/tests` 174、`design/tests` 111、`plan/tests` 21、`exec/tests` 16；改后各套用例数不减少、无新增 skip，新增用例全绿；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK；`compiler/tests/test_landing_order.py::DeliveryFreshnessTest` 不 skip 且绿。
