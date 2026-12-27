# ADR-compiler-002 · go-live 门禁的域登记改为按域参数化

## 元数据

| 项 | 值 |
|---|---|
| Status | **`Accepted`**（2026-12-28 转正批次；起草审稿闭合 —— oracle 1 轮（`REJECT` → 全部处置）+ critic 4 轮（第 1 轮 `REJECT`（4 BLOCKER）→ 第 2 轮 B1–B4 闭合 / 新 B5 `REJECT` → 第 3 轮 B5 闭合 / 新 B6 `REJECT`（第 3、4 轮经用户逐轮批准）→ 第 4 轮 B6 闭合、`APPROVE` / `mergeable: yes` / 零 BLOCKER）⇒ BLOCKER 全闭且经复审确认闭合；关联 change `compiler-gate-domain-param` 已实施并归档（2026-12-19），配套 `knowledge-qa-e2e` 亦已归档（顺序约束满足）。**Verification 复选框（AC1–AC7）均保持未勾选；change 级验收 ≠ 本文 Verification 全通过（Accepted = 决策生效）**；转正审稿见 `.rddf/reviews/ADR-compiler-002-knowledge-001-acceptance-review.md`） |
| Date | 2026-12-19；2026-12-28 转正批次 |
| Author | architect session（本仓库） |
| Parent | `ADR-compiler-001`（Prompt 制品层与其 go-live 前置）、`ADR-design-011` AC2(iv)（数据驱动逃逸口封堵） |
| 与既有决策的关系 | **不取代**既有决策；把 `ADR-compiler-001` §5 的「go-live 前置」判定从**单域硬编码**扩为**按域参数化**。与 `ADR-knowledge-001` 决策四配套 |
| 关联 change | `compiler-gate-domain-param`（**已实施并归档** 2026-12-19；归档目录 `openspec/changes/archive/2026-12-19-compiler-gate-domain-param/`；impl `572b97f` / `ed71b39` / `29a51a6` / merge `f3e3cfb` / archive `50a04f4`；verify `.rddf/reviews/compiler-gate-domain-param-verify.md`，commit `1a1a2ce`，`G1–G7` 全 pass）。⚠️ 配套 change `knowledge-qa-e2e`（`ADR-knowledge-001`）**须后于**本 change 落地 ⇒ 已满足（`knowledge-qa-e2e` 2026-12-19 已实施并归档；impl `a01f4af` / `ef071b7`（分支内 master 同步 merge `4f502c0`、分支 deferral 提交 `4959f37`）；主干验收任务勾选 `e0e64ae`；archive `6106521`；verify `.rddf/reviews/knowledge-qa-e2e-verify.md`（报告入库 commit `5f2aa31`，系事后补提交归档时遗漏的报告、非验收执行提交；第 2 轮离线复验 HEAD `4959f37` 通过）；先后顺序经 `BASE = 50a04f4`（本门禁 change archive 提交）印证） |
| AC 映射 | 本文 Verification 章 **AC1–AC7** ⇒ change `compiler-gate-domain-param` 的验收项：**AC1→G1**、**AC2→G2**、**AC4→G2**（逆序回退必被报出）、**AC5→G4**、**AC6→G3**、**AC7→G5**；**AC3**（knowledge 只登记 `manifest`）由配套 change `knowledge-qa-e2e` 的 **V7** 覆盖；**G6** 覆盖两处写死域集合测试改造与 lockfile 历史守卫（change 级：`compiler-gate-domain-param` G1–G7 全 pass、`knowledge-qa-e2e` V1–V15 通过；**change 级 ≠ 本文 Verification 全通过**；本文复选框保持 `[ ]`；逐项证据/边界见转正报告） |
| 审稿报告 | `.rddf/reviews/knowledge-domain-architecture.md`（本批 2 篇 ADR + 4 篇机制文档一并审，报告合一；原元数据路径 `.rddf/reviews/ADR-compiler-002-domain-parametrized-golive-gate.md` 为不存在的笔误，2026-12-28 转正批次修正）；转正（2026-12-28）：`.rddf/reviews/ADR-compiler-002-knowledge-001-acceptance-review.md` |
| 验收证据 | `compiler-gate-domain-param`：verify `.rddf/reviews/compiler-gate-domain-param-verify.md`（报告提交 `1a1a2ce`；**G1–G7 全 pass**，本地验收 1 轮）；`knowledge-qa-e2e`：verify `.rddf/reviews/knowledge-qa-e2e-verify.md`（报告入库 commit `5f2aa31`，系事后补提交归档时遗漏的报告、非验收执行提交；**V1–V15 通过（离线口径）**，第 2 轮离线复验 HEAD `4959f37`、已用轮次 2/3；§8 另记 `rdd-verifier` 20 AC pass，报告记 `codebase_commit=94f85ce`） |
| 审查域 | 其他审查（本文是**项目内**架构文档，不属 `~/.config/opencode/` 治理面） |

## 背景与问题

`ADR-compiler-001` §5 规定：一个域的 prompt 场景要标 `active`，该域必须满足 5 项 go-live 前置（`k2_projector` / `context_rendered_event` / `runner_prompt_hash` / `failure_item_interface` / `allowlist_alignment`）。该门禁的实现落在 `compiler/tests/prompt_golive_gate.py`。

问题在于：**该实现里的域相关常量全是 design 硬编码的**。

| 硬编码点 | 位置 | 内容 |
|---|---|---|
| 域 → 投影器 | `prompt_golive_gate.py:29` | `DOMAIN_MODULES = {"design": "workflow-transformer/design/prompt_projection.py"}` |
| 域 → 读集 allowlist | `:32` | `DOMAIN_ALLOWLISTS = {"design": "compiler/domains/design/role_read_allowlist.json"}` |
| 域 → prompt manifest | `:35-39` | `DOMAIN_MANIFESTS = {design, plan, exec}` |
| 域 → 已知节点类型 | `:42-45` | `KNOWN_NODE_TYPES = {SH, REQ, ASSUME, VOICE, NEED, DRIVER, TENSION, OPTION, FINDING, CHOICE, ADR, DESIGN, EXT, ELEM, SCENARIO, MS}` |
| allowlist 判据 | `:48-57` | `ALLOWLIST_REQUIRED_ROLES = ("driver",)`；`ALLOWLIST_REQUIRED_TYPES = {specifier: (VOICE,), author: (ADR, DESIGN, CHOICE)}`；`ALLOWLIST_FORBIDDEN_TYPES = {architect: (OPTION,)}` |
| 重试产物 | `:207-210` | `RETRY_PRODUCER = "workflow-transformer/design/failure_items.py"`；`RETRY_DRIVER = "workflow-transformer/design/prompt_retry.py"`；`RETRY_EVIDENCE = "compiler/tests/fixtures/prompt_retry/evidence.json"` |

同时，**两处测试把域集合写死**：

- `compiler/tests/test_prompt_rollout_gate.py:194-197`：`runtime_manifest_paths(ROOT)` 的目录名集合必须**等于** `{"design","plan","exec"}`；
- 同文件 `:234-239`：`compiler/domains/*/prompts/manifest.json` 的目录名集合必须**等于** `set(prompt_golive_gate.DOMAIN_MANIFESTS)`。

⇒ 新增 `compiler/domains/knowledge/prompts/manifest.json` 会让**两处测试同时红**，而当前**没有合法出路**：

| 走法 | 后果 |
|---|---|
| 登记 knowledge | `check_allowlist_alignment` 会拿 **design 的判据**（必须有 `driver` 角色、`specifier` 读集含 `VOICE`、`author` 含 `ADR`…）去判 knowledge 的 allowlist ⇒ **必红**；且 `KNOWN_NODE_TYPES` 里没有 knowledge 的节点类型 ⇒ 偏离登记被判「含未知类型」 |
| 不登记 knowledge | 两处硬编码集合测试**直接红** |

更根本的问题是**门禁有一个 fail-open 面**：`active_gate_violations`（`:349-360`）遍历的是 `DOMAIN_MANIFESTS`（**登记集合**）⇒ 一个**存在但未登记**的域会被**静默跳过**，靠测试断言兜底。测试是「发现」，不是「门禁」——两者的失效语义不同（测试失败 ⇒ CI 红；门禁漏判 ⇒ 场景被标 `active` 而无人拦）。

⇒ 这件事**横跨 `compiler/` 与所有域**（不止 knowledge），且必须**可独立回滚** ⇒ 另立 ADR，不并入 `ADR-knowledge-001`。

## 决策

**唯一决策**：把 go-live 门禁的域登记从**单域硬编码**改为**按域参数化**，并把「域是否被登记」的判定从**测试断言**提升为**门禁自身的 fail-closed 发现**。

以下是该决策的组成部分（决策二由决策一导出；决策三至决策五是决策一在具体域上的应用与边界，**不是可独立回滚的独立决策**）：

### 决策一 · 域登记表按域参数化

`prompt_golive_gate` 的域相关常量合并为**一张按域的登记表**，每域一行，每行含：

| 字段 | 含义 |
|---|---|
| `manifest` | 该域的 prompt manifest 路径 |
| `projector` | 该域的上下文投影器模块路径（未声明 go-live 时为空） |
| `allowlist` | 该域的读集 allowlist 路径（未声明 go-live 时为空） |
| `known_node_types` | 该域的节点类型集合（用于校验该域 allowlist 的偏离登记） |
| `allowlist_criteria` | 该域的 allowlist 对齐判据（补齐 / 收窄 / 偏离登记要求）。**允许各域自定义** |
| `retry_producer` / `retry_driver` / `retry_evidence` | 该域的失败项生产器 / 重试编排器 / 端到端证据路径 |

⚠️ **`retry_driver` 当前是「登记但不消费」的字段**：既有实现里 `RETRY_DRIVER`（`prompt_golive_gate.py:208`）**全仓零引用**——`failure_item_interface` 判定扫的是**全局任意**非 tests 调用点（`:226-250`），与域无关。⇒ 参数化时**不得**新增对 `retry_driver` 的强制校验，否则会改变 design 域的既有判定 ⇒ 破坏 AC1 的 design parity。⇒ 该字段本轮**登记但不参与判定**。

⚠️ **`allowlist_criteria` 必须可按域自定义**：design 的「补齐 / 收窄」判据来自 design 源方案 §6.3 的**角色 × 节点类型**读隔离矩阵；knowledge 的读集约束是**集合关系**（「投影内容 ⊆ 该题候选集」），**不是节点类型粗筛** ⇒ 用 design 的判据形态表达不了。⇒ 参数化表的该字段不是「一份 design 判据的副本」，而是**每域各自的口径**。

### 决策二 · 双向对账的 fail-closed（两侧缺一即违规）

判定对象从「登记集合」改为**双向对账**：

| 侧 | 集合 | 来源 |
|---|---|---|
| **磁盘发现集** | `compiler/domains/*/prompts/manifest.json` 的目录名集合 **∪** `compiler/domains/*/` 目录本身（不含 `prompts/` 的残缺域包） | glob 扫描 |
| **登记表集** | 门禁参数化表里的域名集合 | 参数化表 |

⇒ **三类失配一律报违规**（不再只拦「磁盘有、表无」）：

| 失配 | 判定 |
|---|---|
| 磁盘有 manifest，表里没有 | 违规（**未登记域**） |
| 表里有，磁盘上没有 manifest / 路径不可解析 / manifest 不存在 / `domain` 字段与目录名不符 / lockfile 不匹配 | 违规（**登记失效**） |
| `compiler/domains/<d>/` 目录存在但**没有** `prompts/manifest.json` | 违规（**域包残缺**）——⚠️ 这条**不在** manifest glob 的发现范围内 ⇒ 必须**另外扫目录**才能发现 |

⚠️ **manifest 的校验必须走内核的运行时入口**（`load_runtime_manifest`），不得裸 `json.loads`：该入口校验「路径在运行时 manifest 根内」「`domain` 字段 == 目录名」「lockfile 等式链」⇒ 绕过它等于放弃这三项检查。

⚠️ **「未登记域」是否一律违规（含全部场景为 `draft` 的域）**：本文采**一律违规**（不论 `status`）。理由：参数化表是「本仓承认的域清单」，磁盘上出现未登记的域包意味着**清单与磁盘已失配**，而失配本身就是需要拦的状态；`draft` 只影响该域**能否标 `active`**，不影响**它是否被登记**。

⇒ 由此**必须区分两类违规**（否则函数契约自相矛盾）：

| 违规类型 | 触发条件 | 是否依赖该域有 `active` 场景 |
|---|---|---|
| **未登记域 / 登记失效 / 域包残缺** | 双向对账失配 | **否**（独立违规项） |
| **`active` 场景前置不满足** | 既有语义 | 是 |

⇒ `active_gate_violations` 的函数契约随之扩展：**返回的违规集合 = 失配类违规 ∪ `active` 前置类违规**。当前实现（`:349-360`）只产出后者 ⇒ 本决策要求一并补上前者。⚠️ 该扩展**改变了函数契约**（返回值可能非空而与「该域没有 active 场景」无关）⇒ 调用方（既有测试）须同步，不得默认「返回空 ⇒ 无问题」。

⚠️ **这条关掉的是哪一层 fail-open（不得夸大）**：

| 层 | 状态 |
|---|---|
| ✅ `active_gate_violations` **函数内**的漏登面 | **关闭**（本决策） |
| ⚠️ **CI 门禁层** | 生效（该函数被 `compiler/tests/test_prompt_rollout_gate.py` 调用 ⇒ 是 CI 的一道断言） |
| ❌ **运行时层** | **未关闭**：`compiler/kernel/runner.py` 解析 `active` 场景时**从不调用** `active_gate_violations` ⇒ 运行时仍无此拦阻 |

⇒ 「场景被标 `active` 而运行时无人拦」在**运行时**依旧成立（见 §已知限制）。本决策**不**声称关闭运行时漏放；把门禁接进 runner 属内核改动，另案。

### 决策三 · 参数化数据的落点：`compiler/tests/` 侧，**不进** `compiler/domains/`

| 落点 | 结论 | 理由 |
|---|---|---|
| `compiler/tests/` 侧（与门禁实现同处） | **采纳** | 依据有**两层**：① **现行 AST 守卫不覆盖 tests 侧**——`compiler/tests/test_single_impl.py:306-307` 明确跳过 `compiler/tests/`，故把门禁判据放这里**不触发** AC2(i)(ii)(iv) 的扫描；② 若把门禁实现**迁入 `compiler/kernel/`**，则「读 `domains/**` 数据输出门禁判定」立刻落入 `ADR-design-011` AC2(iv) 的封堵范围（须改 ADR-011 白名单）⇒ 迁移成本高。⚠️ **依据是「tests 目录豁免 + 迁移成本」，不是「AC2(iv) 允许读 domains 数据做门禁判定」**——后者恰恰是被封堵的 |
| `compiler/domains/<domain>/*.json` | 否决 | 门禁判定**就是** AC2(iv) 禁止的「据 domains 数据返回门禁判定结果」⇒ 要么违反 AC2(iv)，要么**修改 `ADR-design-011` 的白名单**（新增白名单条目须改 ADR-011）。成本更高，且把「门禁判据」与「域声明数据」两类语义不同的数据混在一个目录 |

⇒ **参数化表落 `compiler/tests/` 侧**，`compiler/domains/**` 保持「只有域声明数据」的不变式。⚠️ 连带后果：域相关的门禁判据数据留在**门禁实现旁边**，**不**与域声明数据同处一地 ⇒ 跨域读者需读两处。

### 决策四 · knowledge 域的登记档位：**只登记 `manifest` 一项**（go-live 未声明）

| 项 | 取值 | 理由 |
|---|---|---|
| `manifest` | **登记** | 否则两处集合测试红（决策一的动机） |
| `projector` / `allowlist` | **不登记** | knowledge 域**尚不具备** go-live 前置：没有域投影器、没有读集 allowlist 对齐登记、没有结构化失败项接口、没有端到端证据 |
| `known_node_types` / `allowlist_criteria` | **不登记** | 判据形态未定（决策一的 `allowlist_criteria` 要求按域自定义），当前**不裁决** ⇒ 不填占位值（填了就会与「只登记 manifest 一项」自相矛盾，且占位值会被误读成已裁决） |
| `retry_producer` / `retry_driver` / `retry_evidence` | **不登记** | 同上；且当前实现里 `retry_status(root, domain)` **忽略 `domain` 参数**、只读全局 `RETRY_EVIDENCE`（`prompt_golive_gate.py:317-320`）⇒ 不先修按域取证据，登记了也只会串域误判 |
| 场景 `status` | **`draft`** | `active` 会触发 `active_gate_violations` 的 5 项前置检查 |

> ⚠️ 2026-12-28 时点注：本决策四原文为 2026-12-19 起草时点；`knowledge-qa-e2e`（2026-12-19 已归档）已交付 knowledge 域实现与示例（`workflow-transformer/knowledge/`、`compiler/domains/knowledge/`、`examples/knowledge-e2e/`），但门禁登记档位**不变** —— 仍只登记 `manifest` 一项（`compiler/tests/domain_gate_registry.py:51`），knowledge 场景保持 `draft`、go-live 未声明（`test_prompt_rollout_gate.py::test_knowledge_active_scenario_is_rejected`）。另：表内及表后「当前 retry_status / _evidence_state 忽略 domain、只读全局 RETRY_EVIDENCE」亦为起草时点前提，已由 compiler-gate-domain-param 改为按 domain 取证据（`prompt_golive_gate.py:305-314,364-366`，G3 pass）；`retry_driver` 仍「登记但不消费」。原文保留不改写。

⇒ 语义区分（必须写清，否则「登记」会被读成「已 go-live」）：**已登记** = 该域被门禁发现、被 manifest/lockfile 校验覆盖；**go-live 范围已声明** = 该域的场景可标 `active`。knowledge 当前是**前者，非后者** ⇒ 门禁矩阵记 `N/A`（附理由「未声明 go-live」）。

⚠️ **按域取证据是参数化的前置**：当前 `retry_status` 与 `_evidence_state` 都只读**全局** `RETRY_EVIDENCE`，`domain` 参数被忽略 ⇒ 若某域证据缺失却回退读别域的证据，会把「无证据」误判成 `enabled`。⇒ 参数化必须**同时**把证据解析改为**按域取路径、空证据不串域**（Verification AC6）。

### 决策五 · 门禁**不得**吸收域谓词

go-live 门禁判的是「这个域**具备**启用 prompt 重试与 go-live 的**基础设施**」，**不判**「这个域的**业务谓词**是否成立」。⇒ knowledge 域的 **KG0–KG5 不进门禁**；门禁里出现的只应是基础设施存在性（文件在不在、接口暴不暴露、证据新不新鲜）。

⚠️ 理由：把业务谓词塞进门禁，会让「门禁矩阵全绿」被读成「这个域的业务正确」——两者无关，且门禁是**跨域**设施，装域谓词会立刻破坏其维度无关性。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| 1. **按域参数化 + 双向对账的 fail-closed** | **采纳** | 与既有 `DOMAIN_MODULES` / `DOMAIN_ALLOWLISTS` / `DOMAIN_MANIFESTS` 风格一致；新增域只增一行；关掉**门禁函数内 + CI 层**的漏登面（⚠️ 运行时层未关，见决策二与已知限制）；不触碰 `compiler/kernel/**` 与 `ADR-design-011` 的 AC2(iv) |
| 2. 为 knowledge 建**独立门禁**（第二套 go-live 判定） | 否决 | 复制判定逻辑 ⇒ 两份 go-live 语义（同一场景在两个门禁下结论可能不同）；且**两处硬编码集合测试仍要改** ⇒ 没有省掉决策一的成本 |
| 3. **暂不登记** knowledge，靠改测试放行 | 否决 | 两处硬编码集合测试**直接红**；且把「域存在」与「域被门禁覆盖」继续分离，漏登面保留 |
| 4. 参数化表落 `compiler/domains/<domain>/*.json` | 否决 | 触 `ADR-design-011` AC2(iv)（数据驱动逃逸口）；要合法须改 ADR-011 白名单，成本更高且混淆两类数据（决策三） |
| 5. 把 **KG0–KG5 进门禁**作为「域是否可用」的判据 | 否决 | 门禁是跨域基础设施，装业务谓词即破坏维度无关性；且「门禁全绿」会被误读为「业务正确」（决策五） |
| 6. 只做单向发现（只拦「磁盘有、表无」），**不**参数化硬编码判据 | 否决 | 只能解决「漏登记」，解决不了「登记了但磁盘上没有 / 路径失效 / 判据不适用」（`ALLOWLIST_REQUIRED_ROLES` 等仍会用 design 口径判 knowledge）⇒ 仍必红 |
| 7. **本决策同时把门禁接进 `compiler/kernel/runner.py`**（运行时也拦） | 否决（本轮） | 属 `compiler/kernel/**` 改动，与 `ADR-knowledge-001` AC1「内核零改动」冲突；且会把 design 域尚未补齐的运行时缺口一并绑架进本切片 ⇒ 另案 |

## 后果 / 代价

**正面**

- 新增域的合法路径变成「**加一行登记**」，而不是「改 N 处硬编码 + 补 N 处测试」。
- 门禁**函数内 + CI 层**具备 fail-closed：未登记的域 / 登记失效 / 域包残缺都被拦，不再只靠测试断言兜底（⚠️ 运行时层未关，见决策二）。
- 每域的 allowlist 对齐判据可自定义 ⇒ 域的读集约束形态不必强行对齐 design 的角色 × 节点类型矩阵。
- 不触碰 `compiler/kernel/**`、不触碰 `ADR-design-011` 的铁律与白名单。

**负面**

- 门禁实现从「若干 design 常量」变成「一张配置表 + 一个按域分派器 + 一个双向对账器」⇒ 复杂度上升，且**配置表本身**成了新的失配面（表与磁盘不一致 ⇒ 误判）。
- 参数化表的**落点必须在 tests 侧**（决策三）⇒ 域相关的判据数据留在门禁实现旁边，**不**与域声明数据同处一地 ⇒ 跨域读者需读两处。
- 各域的 `allowlist_criteria` 形态不同 ⇒ 「门禁矩阵」的列含义随域变化 ⇒ 报告呈现需要按域渲染。
- **`active_gate_violations` 的函数契约被扩展**（返回值可能因「失配类违规」而非「该域有 active 场景」而非空）⇒ 既有调用方须同步，不得默认「返回空 ⇒ 无问题」。
- **证据解析必须改为按域取**（决策四末段）⇒ `retry_status` / `_evidence_state` 的签名与语义变化 ⇒ 既有 design 域路径须保持等价（AC1 parity 覆盖）。

**风险**

| 风险 | 缓解 |
|---|---|
| 参数化重构误改 design 行为 ⇒ design 域的 go-live 结论漂移 | **parity 判据**（Verification AC1）：重构前后 design 域的 `domain_matrix` 与 `active_gate_violations` 逐项相等 |
| 表与磁盘不一致 ⇒ 误判「已具备前置」 | 表项逐条可解析；**判据只读实际制品**（文件在不在、接口暴不暴露、证据新不新鲜），表只提供**路径**，不提供结论 |
| 「已登记」被读成「已 go-live」 | 决策四的语义区分写死；未声明 go-live 的域矩阵记 `N/A`（附理由） |
| 回滚顺序搞反 ⇒ 静默漏门禁 | 回滚顺序写死（Verification AC4）；**逆序执行会被发现式 fail-closed 暴露**，不静默 |
| **tests 目录豁免范围一旦收窄 ⇒ 门禁实现本身成为 AC2(iv) 违规** | 决策三的合法性**完全**挂在 `compiler/tests/test_single_impl.py:306-307` 对 `compiler/tests/` 的目录跳过上。若该跳过范围被收窄，或门禁实现迁出 tests 侧（如入 `compiler/kernel/`），则「读 `domains/**` 数据输出门禁判定」立刻落入 AC2(iv) 封堵范围 ⇒ **必须先改 `ADR-design-011` 白名单**，否则门禁实现本身变成违规模块。⇒ 留痕为**已知脆弱点**：触发条件（tests 豁免收窄 / 门禁迁出 tests 侧）出现时，本决策必须重审 |

## Verification（可勾选验收判据）

> 前瞻判据：每条都可在实施后**实测**，不是已跑完的日志。

> ⚠️ 2026-12-28 转正注：以下判据文本与复选框保持不变（AC1–AC7 均未勾）；`Accepted` = 决策生效，change 级验收（G1–G7 全 pass）≠ 本文 Verification 全通过；逐 AC 的支撑证据与未覆盖边界见 `.rddf/reviews/ADR-compiler-002-knowledge-001-acceptance-review.md`。

- [ ] **AC1（design 行为 parity）**：参数化重构**前后**，design 域的 `domain_matrix(ROOT, "design")` 的五项前置取值逐项相等，且 `active_gate_violations(ROOT)` 的违规集合逐项相等。⇒ 「重构不改变既有域结论」是回滚安全的前提。
- [ ] **AC2（双向对账的 fail-closed）**：三类失配**各自**有一条反例，且**都被报为违规**（不得静默跳过）：
  1. **未登记域**：构造 `compiler/domains/<x>/prompts/manifest.json`（不在登记表内）⇒ 报「域未登记」；
  2. **登记失效**：登记表里有一项，其 manifest 路径**不存在** / 指向的 manifest 的 `domain` 字段与目录名不符 / lockfile 不匹配 ⇒ 报「登记失效」；
  3. **域包残缺**：构造 `compiler/domains/<y>/` 目录但**没有** `prompts/manifest.json` ⇒ 报「域包残缺」（⚠️ 该情形**不在** manifest glob 内 ⇒ 断言必须覆盖「另外扫目录」这条路径）。
  ⇒ 另须断言：manifest 的校验**走 `load_runtime_manifest`**（路径在运行时根内 + `domain` == 目录名 + lockfile 匹配），**不是**裸 `json.loads`。
  - ⚠️ **本域的具体反例（可直接取用）**：① `compiler/domains/knowledge/` 只放 §4.3 的 JSON、**不建** `prompts/manifest.json` ⇒ 应报「**域包残缺**」；② 有 `prompts/manifest.json` 但参数化表**不登记** knowledge ⇒ 应报「**未登记域**」。⇒ 这两条同时验证「L1 登记校验与『是否声明 go-live』无关」（见 `knowledge-e2e-patch-protocol.md` §4.3 的两层口径）。
- [ ] **AC3（knowledge 只登记 manifest）**：`compiler/domains/knowledge/prompts/manifest.json` 存在 ⇒ 两处硬编码集合测试**绿**（集合已含 knowledge）；knowledge 的场景 `status == "draft"`；`domain_matrix(ROOT, "knowledge")` 的五项全为 `N/A` 且理由含「未声明 go-live」；强行把 knowledge 某场景置 `active` ⇒ `active_gate_violations` 报违规。⇒ 「已登记 ≠ 已 go-live」的可执行判据。
- [ ] **AC4（回滚可判）**：回滚顺序写死为「**先**停用/移除 knowledge 的 manifest（场景置 `retired` 或移走目录）**再**回退参数化表」；逆序执行（先回退表、knowledge manifest 仍在）⇒ **被 AC2 的 fail-closed 报出**（不静默）。⇒ 回滚路径可判，不是纸面步骤。
- [ ] **AC5（门禁不吸收域谓词）**：`compiler/tests/prompt_golive_gate.py` 与参数化表中**不出现** knowledge 域的**判定谓词**（KG 编号、`ingest_fidelity` / `answer_closure` / `citation_*` / `qa_bijection` 等判定口径）；门禁的每项前置只读**基础设施存在性**（文件在不在 / 接口暴不暴露 / 证据新不新鲜）。⇒ 「门禁全绿 ≠ 业务正确」这条边界有可执行判据。
  - ⚠️ **不禁止**参数化表出现 knowledge 的**节点类型名**（`known_node_types` 是登记表的基础设施字段）⇒ 本 AC 只禁**判定谓词**，不禁声明式标识符。
- [ ] **AC6（按域取证据，空证据不串域）**：`retry_status(root, domain)` 与 `_evidence_state` 必须**按 `domain` 参数**取证据路径；某域**无证据**时该域的挡 2 状态必须为 `N/A`，**不得**回退读别域的证据（反例：把 design 的 `RETRY_EVIDENCE` 指向 knowledge 域 ⇒ knowledge 的状态必须仍为 `N/A`）。⇒ 现状「`domain` 参数被忽略」的缺陷有可执行判据。
- [ ] **AC7（不夸大关闭范围）**：`active_gate_violations` 的**调用方清单**被登记（现状：仅 `compiler/tests/test_prompt_rollout_gate.py`）⇒ 且 `compiler/kernel/runner.py` **不调用**它这一事实被**显式登记为「运行时层未关闭」**；任何文档 / 报告 / 结论**不得**表述为「运行时已拦未登记的域」。

## 已知限制

- **运行时层未关闭**：`compiler/kernel/runner.py` 解析 `active` 场景时**从不调用** `active_gate_violations` ⇒ 本决策关掉的是「门禁函数内 + CI 层」的漏登面，**不是**运行时的漏放。把门禁接进 runner 属 `compiler/kernel/**` 改动，与 `ADR-knowledge-001` AC1 冲突 ⇒ 另案（选项 7 已列并否决于本轮）。
- **「未登记域一律违规」改变了函数契约**：`active_gate_violations` 的返回值可能因「失配类违规」而非「该域有 `active` 场景」而非空 ⇒ 既有调用方须同步，不得默认「返回空 ⇒ 无问题」。
- 本文不裁决各域 `allowlist_criteria` 的具体形态（knowledge 域将来进 go-live 时的对齐判据另行裁决）；当前 knowledge **只登记 manifest 一项**（决策四）。
- 本文不裁决参数化表的**具体文件形态**（独立 JSON / Python 字面量 / 二者）与**表项的校验强度**——属实现细节，落 `openspec/changes/` 的 `design.md` / `tasks.md`。
- 本文不裁决 `RETRY_EVIDENCE` 分域后的**路径规范**；但**「按域取、空证据不串域」是必须的**（AC6）——否则某域缺证据却回退读别域证据，会把「无证据」误判成 `enabled`。
- 本文**不**把任何域的场景改为 `active`；design 域的既有状态不变（`ADR-compiler-001` 的 go-live 结论不受本文影响）。
