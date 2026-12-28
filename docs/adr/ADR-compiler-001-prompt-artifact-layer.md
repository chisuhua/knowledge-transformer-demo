# ADR-compiler-001 · Prompt 统一制品层：域声明式分层模板 + 内核确定性渲染 + 版本锚定

## 元数据

| 项 | 值 |
|---|---|
| Status | **`Accepted`**（2026-12-28 转正批次；起草审稿闭合 —— oracle 2 轮（第 1 轮 `REJECT`（4 BLOCKER）→ 修订；第 2 次限闭合复审 `REJECT` 仅 BLOCKER 4 残留 1 处直接矛盾，另 3 项确认闭合）⇒ B4 按 oracle 给定最小文本修法完成（未开新审稿轮，未虚标 oracle `APPROVE`）+ critic 3 轮（第 1 轮 `REJECT`（3 BLOCKER）→ 第 2 轮 `REJECT`（B1 残留）→ 第 3 轮 `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: false` / 零 BLOCKER（用户 2026-12-16 批准））⇒ BLOCKER 全闭；关联 change `compiler-prompt-layer`（2026-12-17）与 `compiler-prompt-domain-rollout`（2026-12-18）均已实施并归档。**Verification 复选框（AC1–AC9）均保持未勾选；change 级验收 ≠ 本文 Verification 全通过（Accepted = 决策生效）**；转正审稿见 `.rddf/reviews/ADR-compiler-001-acceptance-review.md`） |
| Date | 2026-12-16；2026-12-28 转正批次 |
| Author | architect session（本仓库） |
| Parent | `ADR-design-001`（确定性 runner / 模型只产语义）、`ADR-design-002`（默认后端；**角色 prompt 组织**留待另立 ADR）、`ADR-design-011`（内核 ↔ 域声明式数据边界） |
| 关联 change | `compiler-prompt-layer`（**已实施并归档** 2026-12-17；归档目录 `openspec/changes/archive/2026-12-17-compiler-prompt-layer/`；实现合入 `5678fc0` / 归档提交 `66693d0`；verifier 验收 AC1–AC11 全 pass `.rddf/reviews/compiler-prompt-layer-verify.md`；critic 第 2 轮 `mergeable: yes` `.rddf/reviews/compiler-prompt-layer-arch-review.md`）+ `compiler-prompt-domain-rollout`（**已实施并归档** 2026-12-18；归档目录 `openspec/changes/archive/2026-12-18-compiler-prompt-domain-rollout/`；实现合入 `93fb124` / 归档提交 `2fa1392`；verifier 验收 R1–R7（AC1–AC7）全 pass `.rddf/reviews/compiler-prompt-domain-rollout-verify.md`；critic 第 2 轮 `mergeable: yes` `.rddf/reviews/compiler-prompt-domain-rollout-p2.5-critic.md`）；后续接续 change（已归档、供 AC5/AC9 补证）：`compiler-prompt-retry-e2e`（2026-12-18；R1–R8 第二轮全 pass，`.rddf/reviews/compiler-prompt-retry-e2e-verify.md`）、`compiler-gate-domain-param`（2026-12-19；G1–G7 全 pass，`.rddf/reviews/compiler-gate-domain-param-verify.md`） |
| AC 映射 | 本文 Verification 章 AC1–AC9 ⇒ change `compiler-prompt-layer`（AC1–AC11）与 `compiler-prompt-domain-rollout`（R1–R7）：**AC1→layer AC1**；**AC2→layer AC2 前半（manifest 校验/active 唯一）+ rollout R4（后半：新增域不改内核源码）**；**AC3→layer AC3**；**AC4→layer AC4**；**AC5→layer AC5（变量边界/K3 字节归属）+ rollout R1/R2/R3（K2 权威/K3 可见性/读集对齐）**；**AC6→layer AC6**；**AC7→layer AC7 + rollout R7（lockfile 历史基线守卫口径修复）**；**AC8→layer AC8**；**AC9→rollout R5（go-live 门禁）+ R6（真源 §5 #2 登记制同步）+ R1/R2/R3（allowlist/K2/K3 支撑）**；后续 `compiler-prompt-retry-e2e`（R1–R8 第二轮全 pass）承接 AC5/AC9 的 prompt 重试生产接线档、`compiler-gate-domain-param`（`ADR-compiler-002`）承接 AC9 门禁按域参数化；**change 级验收（layer AC1–AC11 / rollout R1–R7 / retry-e2e R1–R8 / gate G1–G7 均通过）≠ 本文 Verification 全通过**；本文复选框保持 `[ ]`；逐项证据/边界见 `.rddf/reviews/ADR-compiler-001-acceptance-review.md`） |
| 审稿报告 | `.rddf/reviews/ADR-compiler-001-prompt-artifact-layer.md`；转正（2026-12-28）：`.rddf/reviews/ADR-compiler-001-acceptance-review.md` |
| 验收证据 | `compiler-prompt-layer`：verify `.rddf/reviews/compiler-prompt-layer-verify.md`（**AC1–AC11 全 pass**，1 轮）；`compiler-prompt-domain-rollout`：verify `.rddf/reviews/compiler-prompt-domain-rollout-verify.md`（**R1–R7 全 pass**，1 轮）；后续补证：`compiler-prompt-retry-e2e`（`.rddf/reviews/compiler-prompt-retry-e2e-verify.md`，R1–R8 第二轮全 pass）、`compiler-gate-domain-param`（`.rddf/reviews/compiler-gate-domain-param-verify.md`，G1–G7 全 pass） |
| 机制真源 | `docs/architecture/prompt-artifact-layer.md`（分层、manifest、渲染、哈希/基线、生命周期、守卫与前置依赖的唯一定义处；本文只作决策与引用，不复制定义） |
| 用户裁决 | 2026-12-16：批准对 `ADR-design-011` 的窄修订（AC2(iii)/(iv)/AC6、§1 目录清单与职责表）与 critic 第 3 轮定向闭合复审 |

## 背景与问题

当前仓库里没有 prompt 制品体系：

- 唯一成形的 prompt 是 `compiler/tests/live_e2e_test.py:185-244` 的三个 f-string（specifier / architect / author），由测试内联拼接动态插值与失败反馈段（`:267-275`）；它是**夹具级垂直切片 prompt**（逐字指定 `N-001` / `O-001` 等 ID，且把多角色混在一条消息里），不是运行时角色 prompt。
- 运行时侧 `compiler/kernel/runner.py` 只把 `fragments` 投给 session，没有角色 prompt 的组装、版本或登记面；`ADR-design-002` 已明确把「角色 prompt 组织」留待另立 ADR。
- 三个域各自有模型角色却无共享 prompt 合同：design 的 Specifier / Driver / Architect / Evaluator / Author / Auditor；plan 的 Decomposer / Estimator / Reporter（其余为内核算法角色）；exec 的实施者 / 验证者。

要解决的问题：**在不破坏既有约束的前提下，把 prompt 做成跨 design / plan / exec 三域可复用、可扩展新场景、可长期维护的制品**。既有约束必须原样保留：

- 状态跳转、重试判定、权限校验归 runner；模型只产出结构化语义 patch（`ADR-design-001`）。
- 每次角色调用 fresh session、只收 allowlist 上下文；台账 `model_called` 记 `prompt_hash` / `raw_output_hash`；信封字段集已冻结（`ADR-design-001` 约束 3、patch 协议 §1；口径 = `ADR-design-001` **D31** 的**封闭并集**：基础 12 项 + 条件键 `g2_rev`，本层不新增字段、不含 `prompt_ref`）。
- `compiler/kernel/` 不得出现域**语义词汇**；`compiler/domains/<domain>/` 只放声明式数据、不留判定逻辑（`ADR-design-011`；模板形态、白名单与词表口径的窄修订见 §6/§7）。

## 决策

**唯一决策**：建立 **Prompt 制品层（Prompt Artifact Layer）** —— prompt 是**域拥有**的声明式分层制品，由**内核的确定性渲染器**按固定组装顺序渲染；制品身份、版本与内容哈希随事件台账锚定，信封字段集不变；新增场景 / 新域只增加声明式包（内核零源码改动）；内核 prompt 模块首次落地时一次性同步 §6 的窄修订清单。编排仍完全归现有确定性 runner，不引入外部多智能体框架。

**机制细节**（K1–K3 固定块与 D1–D2 分层、manifest 字段、模板语法与变量闭集、K2/K3 可见性与重试规则、哈希/版本锁/等式链、生命周期、字节域、守卫矩阵、前置依赖）一律以 `docs/architecture/prompt-artifact-layer.md` 为唯一真源，本文不复制定义。

关键决策边界（摘要，完整定义见机制真源）：

- 五层固定顺序 K1 → D1 → D2 → K2 → K3；域只拥有 D1（角色契约）与 D2（场景任务）；K1 协议块、K2 上下文块、K3 重试反馈块由内核固定/生成，模板不可改写或省略。
- 模型语义输出与 runner 回填的分工按既有 patch 协议 §1 执行，信封字段不增删（不超 §1 封闭并集，不含 `prompt_ref`；条件键 `g2_rev` 见 `ADR-design-001` **D31**）；三域共用协议级 op 动词集，新 op ⇒ 升 `protocol_version` 属内核改动，不计入「新增域零改动」。
- 图/上下文内容只经 K2 进入（不截断，`context_hash` 覆盖完整投影）；D1/D2 只允许内核标量元数据闭集；K3 只接受内核规范化的结构化失败项并按与 K2 同一可见范围过滤（被隔离结构不得经失败反馈泄露）。
- 版本不可变：域模板与内核固定块分别由 `content_hash` / `protocol_hash` / `renderer_hash` 与提交历史基线锁列出守卫；生命周期 `draft | active | deprecated | retired` 保留精确版本只读查询与回滚路径；台账 `prompt_ref` 锚定版本与内核块哈希。
- prompt 不是安全边界：权限、状态跳转、重试次数、工具阻断、信封规则仍归 runner / kernel。

**不裁决边界**：本 ADR 不裁决 RoleExecutor / runner 完整实现与调用时序；模型路由与异构（`ADR-design-006`）；插件 / 技能包交付规格（`ADR-design-002` 留待另立）；patch 协议字段语义 / 域 schema 与校验语义；各域 prompt 具体措辞与角色任务内容（另由各域 change 填写）；P-2 / P-4 隔离载体。语义层面的「模板文字与 schema/allowlist 一致性」不构成机判项，作为残余风险登记。

### 同批原子同步清单（内核 prompt 模块首次落地时一次性完成）

| 文件 | 需要同步的内容 | 角色 |
|---|---|---|
| `docs/adr/ADR-design-011-project-layout.md` | 已获用户 2026-12-16 批准的窄修订（**已完成 · 2026-12-16**）：① §1 目录清单与职责表增补 `compiler/kernel/prompt/` 与 `compiler/domains/<domain>/prompts/`；② AC2(iii) 允许 `prompts/` 下 `.md`/`.txt` 纯文本模板（仍禁 `.py`/逻辑）；③ AC2(iv) 增补 prompt 模块装载期配置 schema/完整性校验窄例外（不产出域不变量/门禁判定）；④ AC6 词表口径明确既有 `DESIGN_TOKENS` 口径不变、新增词表仅扫 `kernel/prompt/**` 并排除通用词与路径字面量（见 §7 与机制真源 §5） | architect |
| `compiler/tests/test_single_impl.py` | `DATA_DRIVEN_WHITELIST`/口径同步 `kernel/prompt`；`test_iii_no_py_under_domains` 同步允许 `.md`/`.txt`（仍禁 `.py` 及其他扩展）；新增语义词表守卫仅扫 `kernel/prompt/**`，词表载体在 tests 侧，带阳性与阴性对照；既有 `DESIGN_TOKENS` 扫描口径不变 | builder |
| `compiler/README.md`、`compiler/kernel/README.md` | 登记 `kernel/prompt` 模块与 `domains/<domain>/prompts/` 边界（⚠ 2026-12-17 实测：architect 机器写集不含 `compiler/**`，`role-gate` 拒 ⇒ 由 builder 在 P0 前同批落盘） | builder |
| `docs/architecture/design-e2e-patch-protocol.md` | §4 `model_called` 增 `prompt_ref` / `prompt_source`、prompt 快照路径 `raw/<role>-<n>.prompt.txt`；§1 明确模型语义输出与 runner 回填信封字段的分工；同批对齐既有「11 项」旧称与 §1 示例计数差（仅事实性对齐，不改字段）（**已完成 · 2026-12-17**） | architect |

### 与既有 ADR 的边界 / 偏离登记

| 既有条款 | 本 ADR 的处置（禁止静默漂移） |
|---|---|
| `ADR-design-011` AC2(iii)「`domains/**` 只有 `.json`/`.yaml`」 | 窄修订（用户 2026-12-16 批准）：`prompts/` 下允许纯文本 `.md`/`.txt` 模板（声明式、无逻辑）；仍禁 `.py` 与其他扩展名 |
| `ADR-design-011` AC2(iv) 读取判定白名单 | 窄例外：prompt 模块的 manifest schema/哈希/路径完整性校验归装载期配置校验，不产出域不变量或门禁判定；白名单口径同步 |
| `ADR-design-011` AC6 域词汇守卫 | 既有 `DESIGN_TOKENS` 对既有 kernel `.py` 的口径不变（不含角色名 / 通用词）；新增守卫仅扫 `compiler/kernel/prompt/**`（模块 + 内核固定块资产），词表为域专属语义标识符 + 域角色名，按标识符/整词匹配，排除 `status` 等通用词、裸目录名与 `domains/...` 路径字面量；附阳性 + 阴性对照。详见机制真源 §5 |
| `ADR-design-011` §1 目录清单 / 职责表（自称唯一清单） | 同批增补 `compiler/kernel/prompt/`、`compiler/domains/<domain>/prompts/`（用户 2026-12-16 批准） |
| patch 协议 §1 / §4 | 增补模型语义输出 vs runner 回填分工、`prompt_ref`/`prompt_source`、prompt 快照路径；不改信封字段集 |

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| A. 维持现状：prompt 内联在测试 / 调用代码的 f-string 中 | 否决 | 仅覆盖单个夹具垂直切片；跨域复用、版本审计、漂移检测均无载体；夹具把多角色与内核字段混写，违反既有权限边界 |
| B. 接入 LangGraph / OpenCode / Pi 等平台的多智能体 prompt 配置作编排与 prompt 真源 | 否决 | 与本仓确定性 runner（状态跳转 / 重试 / 鉴权归 kernel，`ADR-design-001`）的编排职责重叠；prompt 真源移出仓库、版本与台账脱节；宿主注入与隔离约束不可控。平台最多是未来的后端适配器或传输通道，不是 prompt 真源 |
| C. 各域各自实现一套 prompt loader / 目录约定 | 否决 | 协议块、重试反馈、hash 与台账口径会在域间分叉；新增场景要按域学不同规则，长期维护成本最高 |
| D. **统一 Prompt 制品层**（域声明式 Prompt 包 + 内核确定性分层渲染 + 台账版本锚定） | **采纳** | 单一合同覆盖 design / plan / exec；内核保持域无关、域只声明数据；新增场景/域不改内核（仅首次落地同步白名单口径）；版本与哈希可机判、可审计；不改动既定 runner / patch / 信封 / 隔离约束 |
| E. 引入通用模板 DSL / 全功能模板引擎（条件、循环、继承、运行时函数）或集中规则引擎 | 否决 | 表达力会诱发把权限与判定写进 prompt，形成第二套规则源；确定性与审计面扩大；配合「图内容只走 K2」，静态层只需标量元数据替换 |

## 后果 / 代价

**正面**

- 三域共用一个可机判的 prompt 合同；design / plan / exec 的模型角色按同一 manifest 与渲染顺序接入，新增场景只需声明式包 + guard，内核零源码改动。
- 协议与重试反馈由内核固定，K3 受与 K2 同一可见性基准过滤，不越读集；层所有权可测（越界配置被拒）。
- 域模板与内核块版本、内容哈希、提交历史基线锁与台账 `prompt_ref` 绑定，历史可按精确版本复算；同版本篡改与共享模板漂移由守卫拦截。
- `draft` / 显式钉选保留试跑与灰度通道，避免维护摩擦倒逼回内联 prompt；`retired` 给出明确回滚路径且不删除历史。
- 不引入新运行时框架依赖，不改变 `ADR-design-001` / `002` / `011` 已定的执行架构与隔离边界。

**负面 / 风险**

- 多一层「manifest + 模板 + renderer + guard + versions.lock」的维护成本；模板作者需遵守版本升版与变量声明纪律（由守卫而非自觉承担）。
- 上下文投影器、结构化失败项接口与读集对齐是上游依赖：缺任一则该域 scenario 不得 go-live（机制真源 §5、AC9）。
- 宿主注入内容、A 后端单条 user 消息下 K1 仅为 user 级软约束、以及模板文字与 schema/allowlist 的语义性漂移不因此层消除；本层只保证身份、分层、确定性、版本与渲染边界。
- 现有 `live_e2e_test.py` 的迁移会增加一次测试改动成本；不迁移则夹具 prompt 继续游离在合同外。
- 残余风险（已登记）：既有 `compiler/kernel/**/*.py` 内的域角色名（如文档串 `writer=evaluator` / `owner = architect`）按收窄后的 `DESIGN_TOKENS` 口径不在机判覆盖范围内；后续若需全量覆盖角色名，须另立清理/守卫变更。

## Verification（可勾选验收判据）

定义均以 `docs/architecture/prompt-artifact-layer.md` 为准；以下只列可判定结果。

> ⚠️ 2026-12-28 转正注：以下判据文本与复选框保持不变（AC1–AC9 均未勾）；`Accepted` = 决策生效，change 级验收（`compiler-prompt-layer` AC1–AC11 / `compiler-prompt-domain-rollout` R1–R7 / `compiler-prompt-retry-e2e` R1–R8 / `compiler-gate-domain-param` G1–G7 均通过）≠ 本文 Verification 全通过；逐 AC 的支撑证据与未覆盖边界见 `.rddf/reviews/ADR-compiler-001-acceptance-review.md`。

- [ ] **AC1（语义词表守卫口径可达 + 域为声明数据）** ①既有 `test_single_impl.py::DESIGN_TOKENS` 对既有 `compiler/kernel/**/*.py` 口径不变且现状全绿（`patch_auth.py` 的 `writer=evaluator` 文档串与 `/proc/<pid>/status` 路径不误报）；②新增词表守卫仅扫 `compiler/kernel/prompt/**`（模块 + 内核固定块资产），词表载体在 tests 侧；注入 `CHOICE` 或 `architect` 到该范围样本 ⇒ 红；含 `/proc/<pid>/status` 与 `domains/design/...` 路径字面量的样本 ⇒ 绿；③`compiler/domains/<domain>/` 的 prompt 包只有声明式数据（`.json` + `.md`/`.txt`，无 `.py` 或可执行逻辑）。
- [ ] **AC2（manifest 校验、active 唯一与新增域不改内核）** 非法 manifest（缺字段 / 未知 `layers` 键 / 未知状态 / 路径含 `..` 或逃出根 / 重复 active 绑定 / 非允许扩展名）被拒；合法 manifest 解析出唯一 active scenario；`test_single_impl.py` 的 AC2(iii)/AC2(iv) 口径同步后仍绿（含反例自检）；以 plan / exec 各一个场景包作为「新增域不改内核源码」实测载体（`git diff --name-only <base>...HEAD -- compiler/kernel/**` 为空；若需新 op 动词则按决策摘要属内核改动，不在此断言内）。
- [ ] **AC3（确定性 + fail-closed 渲染）** 对固定输入元组 `(manifest_entry, protocol 版本/哈希, renderer 版本/哈希, call_meta, K2 投影, K3 结构化条目)`，两个独立进程渲染输出与固定黄金哈希逐字节相等；未知变量、缺失变量、引用图投影值、模板中出现 include / 循环 / 表达式语法均渲染失败，不产出空串 prompt。
- [ ] **AC4（固定组装顺序与内核块不可覆盖）** 渲染结果按 K1 → D1 → D2 → K2 的固定分隔符与顺序出现，K3 只在重试输入下于尾部存在；manifest 无法配置或替换任一内核块（越界键被拒），模板无法关闭协议块 / 重试块；K1 的 op 动词恰为协议级三动词且不含域语义词汇；K2 无截断且 `context_hash` 覆盖完整投影。
- [ ] **AC5（变量边界、K2 权威与 K3 可见性）** 模板引用未在 `meta_vars` 或不在闭集内的变量 ⇒ 渲染失败；成功渲染的 K2 只含该域上下文投影器按 allowlist 读集投影出的内容，读集声明无旁路；K3 只含本角色 K2 可见范围/本轮写入范围内的结构化条目——构造隐藏 `OPTION`/`recommendation` 的失败项后，最终 prompt 字节与 K3 均不出现该被隐藏标识符（该失败不进入 K3）；K3 字节计入 `prompt_hash`、不计入 `context_hash`。
- [ ] **AC6（台账锚定、信封真源一致、字节域明确）** 新 run 的 `model_called` payload 含 `prompt_ref`（场景版本/哈希 + 内核块版本/哈希）与 `prompt_source` 且与渲染所用版本一致；`prompt_hash` 等于 runner 交付后端的单一 fragment 字节哈希、等于 `raw/<role>-<n>.prompt.txt` 字节哈希、等于 `session.request_body()` 中该单一 fragment 的字节哈希；宿主注入字节不入 `prompt_hash` 且按 P-4 另记；`RolePatchEnvelope` 字段集与 `design-e2e-patch-protocol.md` §1 完全一致（不增删字段、不含 `prompt_ref`；「不增删」= 不超 §1 封闭并集，条件键 `g2_rev` 见 `ADR-design-001` **D31**），现有信封测试不改判据即可通过。
- [ ] **AC7（域/内核基线守卫与生命周期）** 模板改一字节而未升 `version`（即使同批改 manifest 与 lockfile 的 hash）⇒ 等式链 / lockfile 历史基线 guard 红；共享 D1 模板被改动牵动未升版引用方 ⇒ 红；内核块同 `protocol_version`/`renderer_version` 改字节 ⇒ 红；`draft → active → deprecated → retired` 迁移后该 `(scenario_id, version)` 的 `content_hash` 与历史 `prompt_ref` 保持一致；默认解析拒绝 `draft`/`deprecated`/`retired`，显式钉选仅解析非 `retired` 且台账记 `prompt_source=explicit_pin`；`retired` 版本仍可 `resolve(scenario_id, version)` 只读查询且模板字节未删。
- [ ] **AC8（夹具分离非平凡）** `compiler/tests/live_e2e_test.py` 中不再有内联运行时 prompt f-string；夹具模板在 `compiler/tests/fixtures/prompts/`；**运行时解析入口显式接收 fixture manifest 路径/目录时必须报「不在运行时 manifest 根」**；夹具复用同一 renderer 处理自身 fixture manifest；运行时解析根集合的断言证明 fixture 路径不在其中。
- [ ] **AC9（前置依赖闭环）** 任一域（含首个新 scenario）go-live 检查包含机制真源 §5：K2 上下文投影器产出、`context_rendered` 可写台账、`runner.py` 写 `prompt_hash`、结构化失败项接口（启用 prompt 重试时）、该域 read allowlist 与源方案读隔离矩阵**对齐（含补齐与收窄，特别是 design `architect` 的读集收窄）**；缺任一项该 scenario 不得标记 `active`。
