# ADR-design-002 · 默认执行后端：宿主 OpenCode 会话，与「插件 + 技能包」的交付形态

## 元数据

| 项 | 值 |
|---|---|
| Status | **`Proposed`**（2026-12-14；P-2 判据载体 2026-12-15 修订；**2026-12-23 scope 修订：profile-scoped 默认**（用户接受 oracle 建议 ②+③））—— oracle → critic 双审已完成（BLOCKER 全闭；审稿报告见「审稿报告」行）。⚠️ **本篇只到 `Proposed`**：转 `Accepted` 的硬前置 = **至少一条 A 后端真实 run**（S4，对齐 ADR-001 签批判据「真实模型垂直切片完成（阻塞转 Accepted 的硬前置）」的纪律）⇒ 该证据已按**用户 2026-12-15 裁决**拆出为**独立取证项**（roadmap **BL-19**），不挂在 change `design-e2e-runtime` 的 AC 上；本篇无法自证 |
| Date | 2026-12-14（**2026-12-23 profile 修订**） |
| Author | architect session（本仓） |
| Parent | `ADR-design-001-e2e-flow.md`（决策边界：执行后端选型正交后移 002；选项 E「确定性 runner + 可插拔 RoleExecutor」已定，**本篇不改其形态**；隔离契约见 `:105`、信封字段集见 `:104`） |
| 关联 change | `openspec/changes/archive/2026-12-15-design-e2e-runtime/`（**已实施并归档** 2026-12-15；原 R7 的真实宿主 run 已拆出为独立取证项 **BL-19**，不挂在该 change 的 AC 上） |
| AC 映射 | 本篇 Verification 章 AC-B1 … AC-B13 ⇒ 除 AC-B2 的「真实宿主 run」证据为**独立取证项**（roadmap **BL-19**，用户 2026-12-15 裁决拆出）外，归 change `design-e2e-runtime` 的 AC（见其 `proposal.md`） |
| 审稿报告 | `.rddf/reviews/ADR-design-002-execution-backend.md`（起草审稿）；`.rddf/reviews/ADR-design-002-plugin-profile-revision.md`（2026-12-23 profile 修订） |
| 用户裁决 | 2026-12-14：**默认执行后端 = 宿主 OpenCode 会话**；本项目可演化成 **OpenCode 插件 + 技能包**形态，后期作为 HydraForge / AgentForge 的生态部件。<br>**2026-12-23**：接受 oracle 建议 **②+③** —— `plugin` profile 在当前宿主无可验证隔离执行器时**默认 B（llm-api）**、`standalone` / `host-isolated` 仍默认 A（③ 说明 A 的适用域）；**暂不翻转全局默认 A**（见 §1 执行 profile） |
| 意图检查点 | 意图已定（用户裁决 + ADR-001:28 的槽位）；**metis 已先行 1 轮**（2026-12-14）⇒ 产出作**材料**进 oracle 输入（不充当结论）；**oracle 判定 BLOCK**（3 BLOCKER / 7 SHOULD / 6 NITS）⇒ 处置见 §审稿留痕 |

## 背景与问题

### 1. 本篇只裁一件事

`ADR-design-001` 已把执行架构定死为「**确定性 runner + 可插拔 RoleExecutor + 结构化 patch 协议**」，并把**执行后端选型正交后移本篇**（`ADR-design-001-e2e-flow.md:28`、`:117`）：

> ADR-design-002：默认执行后端（OpenCode 会话 vs runner 直调 LLM API）

两条候选在 ADR-001 里**都保留为实现之一**（`:118` / `:119`），差别是各自的真实代价：

| 候选 | ADR-001 记的代价 |
|---|---|
| **A. 宿主 OpenCode 会话作执行器** | 「会话边界**不是天然安全边界**，需 fresh session + canary 验证」 |
| **B. runner 内直调 LLM API** | 「真实代价是**密钥 / 网络 / 可观测性**」 |

⇒ 本篇要回答的不是「能不能做」，而是「**默认走哪条**」「走它要额外满足什么」「不满足怎么办」。

> **选项编号约定**：本篇的 **A / B** 与 ADR-001 选项表的 A / B **同物**；本篇的 **C / D / E 为本篇自编号**（ADR-001 的 C = 单一 agent 包办、D = 人工夹具、E = 确定性 runner + 可插拔 RoleExecutor）。

### 2. 取证结论（均为实测，可复核；取证时点 **2026-12-14**）

| 事实 | 证据 |
|---|---|
| **本篇的决策不依赖任何现存实现**：runner / RoleExecutor 尚无实现（`compiler/kernel/` 只有 README 声明「未落地」）—— ⚠️ 此为**时点快照**，`design-e2e-runtime` 落地后即失效，故本篇的论证不引用它 | `compiler/kernel/README.md:27-29`、`compiler/README.md:26-28` |
| `workflow-transformer/` 下**无** runner / RoleExecutor / OpenCode 会话调用 / LLM API 调用（`exec` 域的 `executor` 是 WP 状态机角色，与本文的 RoleExecutor **同名不同概念**） | `workflow-transformer/exec/exec_kernel.py:140-150` |
| **patch 协议已把「谁负责什么」写死**：模型只产语义；状态跳转 / 重试判定 / 权限校验一律归 runner；patch 走**独立 stdout 通道** | `docs/architecture/design-e2e-patch-protocol.md:8`、`:31-42`、`:116-122` |
| **隔离契约（承继，六项）**：fresh session、只收 allowlist 上下文、不挂共享工作区 / 文件与会话搜索工具、patch 独立 stdout 通道、**用 canary 断言实际请求与工具轨迹未越权**、记录真实 provider/model 后才允许声称异构 | `ADR-design-001-e2e-flow.md:104`（patch 协议 §5 承继） |
| **信封字段集已冻结**（`run_id` … `raw_output_hash` 共 12 项；合法顶层键 = 该 12 项 ∪ {`g2_rev`} 的**封闭并集**——`g2_rev` 为条件键，见 `ADR-design-001` **D31**）⇒ 协议形态不可随手加字段 | `ADR-design-001-e2e-flow.md:103` |
| **G-1（协议层宿主无关）已在源方案定死**：runner 只依赖 CLI/stdio 与统一 JSON 进出，OpenCode 只作为语义节点执行器 | `workflow-transformer/设计编译器架构方案.md:696` |
| 事件台账已能承载 run 级事实（`run_clock` / `ops` / `kernel_writes` / `raw_ref`）⇒ **重放凭据已有载体** | `docs/architecture/design-e2e-patch-protocol.md:68-110` |
| **异构要求来自源方案 §6.3**（Evaluator 与 Architect 不同厂商），**ADR-design-006 尚未起草** ⇒ 本篇只引用源方案要求，不引用未起草文档 | `ADR-design-001-e2e-flow.md:32` |
| **本篇是真阻塞**：roadmap 明写「真后端待 ADR-002」，且「002 与 004 会实际阻塞 change B / E」 | `.rddf/roadmap.md:8`、`:94` |

### 3. 缺口（本篇要闭合的）

- 「默认」没有**可执行约定** ⇒ runtime 每次都要问调用方走哪条；
- 「宿主相关代码会散落在哪里」没有边界 ⇒ 与异构要求、与将来的 HydraForge / AgentForge 接入都会重新耦合。

### 4. 登记的两条演化前提（**不在本篇裁决**）

用户给出的生态方向（插件 + 技能包 ⇒ 可作 HydraForge / AgentForge 部件）会**反作用**到本篇之外的两处；本篇只登记归属，避免「没写」被误读成「没想到」：

| 演化前提 | 下游归属 |
|---|---|
| 插件形态 ⇒ runner 须能被宿主进程**以单命令 spawn**、不假设调用方有独立 Python 环境（**对 runner 运行时的约束**）。⚠️ **2026-12-15 追加**：P-2 的新载体（§4.4「越权写不可达」）**新增**了对 runner 的约束 —— runner 须能为角色调用建立**隔离 uid / 视图** ⇒ 插件形态下可能无此权限 ⇒ 该形态与 P-2 新载体的相容性**待复核**（见「负面」段与 §已知限制） | 交付规格 ADR（另立） |
| 插件形态 ⇒ 台账 / 信封成为**跨仓互操作面** ⇒ 需 schema 版本位与向后兼容策略（并与 ADR-004 的哈希口径交叉） | 交付规格 ADR + ADR-004 |

## 决策

### 1. 默认执行后端 = **宿主 OpenCode 会话**（`standalone` / `host-isolated` 的默认；`plugin` 见下表）

runner 仍是**确定性**的：状态跳转、重试判定、权限校验、patch 的原子提交与鉴权**全部留在 runner**（承继 ADR-001 的决策，不改其形态）。**默认（A 适用的 profile：`standalone` / `host-isolated`）情况下**，runner 把每个角色的语义任务交给**宿主 OpenCode 会话**内的角色执行器完成，模型产出的仍是同一套 `RolePatchEnvelope`。

**实现前提（本篇新增裁决，缺它则本决策不可实现）**：A 指的是 runner 通过**宿主侧的会话 API 新建**一个会话，**不是**复用用户当前这一轮对话。若宿主不提供该新建能力 ⇒ **A 不可用** ⇒ 按 §5 处理。

**执行 profile 与默认后端（2026-12-23 裁决，对 §1 的 scope 修订）**：`profile` 是**必填**的 run 级启动参数（缺失 / 非法值 ⇒ 启动即失败，**不得**静默按某档处理）。profile 只描述**部署拓扑**（由谁启动 runner、角色调用进程在谁的视图里）；**A 的准入仍只由 §4 的探测判定**（不另设「profile 支持 A」之类的额外准入门）：

| profile | 部署拓扑（定义） | 默认后端 |
|---|---|---|
| `standalone` | 调用方直接以独立进程启动 runner；runner 对角色调用进程的 uid / 视图有控制权 | **A**（按 §4 探测；探测不过见 §5） |
| `host-isolated` | 宿主经**隔离执行启动器**（①′：每次角色调用独立沙箱 / worker，探针与角色调用走同一 spawn 路径）启动 runner / 角色调用 | **A**（按 §4 探测；探测不过见 §5） |
| `plugin` | 宿主以单命令 spawn runner 的插件形态，**且宿主不提供隔离执行启动器**（runner 无 uid / 视图控制权） | **B**（**profile 默认**，**不是**探测失败的降级，见 §5） |

- 带 ①′ 隔离执行启动器的宿主归 `host-isolated`（不再归 `plugin`）；`plugin` 仅指「宿主不提供隔离执行启动器」的形态。
- `plugin` profile 下**显式声明 A** 仍须按 §4 探测；`fail` / `undecidable` ⇒ **fail**（不自动降级、不冒充可用）。
- **不是永久否决 A**：某宿主将来具备隔离执行启动器 ⇒ 该部署归 `host-isolated`（可重新纳入 A 的默认适用域）。
- **全局默认 A 不翻转**：AC-B9 的目标环境集合与 M / N 尚未登记（现有证据不足以宣布翻转条件①成立）⇒ 插件仍计入 AC-B9 的**目标环境分母**（不得从分母剔除来维持「A 是默认」的外观）。
- 本裁决对应采纳 oracle 建议的 **② + ③** 组合（② 决定插件形态实际用什么、③ 说明 A 的适用域）；**① 普通宿主权限钩子已被否决**（用户态拒绝文案不能充当 P-2 证据，见 §4.4 与 D29）。

### 2. runner 直调 LLM API 保留为**非全局默认实现**

它**不是**被否决，而是**不作全局默认**：作 `plugin` profile 的默认（见 §1），以及仅在「宿主不可用」或「需要无宿主环境的批量重放」时**按 run 显式选用**（声明机制见 §5）。两者实现**同一 patch 协议**（ADR-001 的 E）⇒ 可替换，且**替换不动内核**。

### 3. 交付形态与可移植性边界

- **协议层必须宿主无关**：`RolePatchEnvelope`、runner 的 CLI/stdio 契约、事件台账格式 —— 一律不含宿主 SDK 类型（承继 **G-1**）；
- **宿主相关部分收敛到单一适配模块**，路径定死为 **`compiler/kernel/backends/<backend_id>/`**（ADR-011 §1 目录清单与职责表**同批**各增一行，见 §8）；该模块须**覆盖隔离义务**：① 开一个 fresh session；② 只投喂 allowlist 上下文；③ 从独立 stdout 通道取回 patch；④ **禁用宿主侧工具**（对应「不挂共享工作区 / 文件与会话搜索工具」——⚠️ **能力面**义务，**仍有效**；⚠️ **不是** P-2 的判据载体，P-2 的载体见 §4.4；⚠️ **2026-12-23 追加**：本义务的**判据载体 = `ADR-design-013` P-7a**（事前能力闸，致命）+ **P-7b**（逐调用事后断言，run 内）；**2026-12-15 修订**）；⑤ **观测真实 provider / model**；⑥ **提供请求体与工具轨迹**供 `isolation_canary` 断言（对应 P-5 的轨迹可得性，**断言本身在 runner 侧**；⚠️ **2026-12-23 追加**：该轨迹同时是 `ADR-design-013` **P-7a**（事前能力闸，致命）与 **P-7b**（逐调用事后断言）的判据载体）；⑦ **为角色调用建立隔离身份 / 文件系统视图**（经适配层或宿主入口；**2026-12-15 增**，对应 §4.4 的 P-2 新载体）——**runner 侧只做 uid 独立核验与判定**，不替它建视图；
- ⚠️ **每个新宿主必须重跑能力探测**（§4）⇒ 「只换适配器」**不构成**安全等价证明，不得以适配器就位代替探测通过；
- ⚠️ **G-1 的适用范围（本篇的收窄，须登记）**：G-1 原文是「**runner** 只依赖 CLI/stdio 与统一 JSON 进出」⇒ 本篇把它**收窄为「协议层宿主无关」**，并让**适配层直接触达宿主 API**（形态由该宿主的 CLI / HTTP / SDK 决定）。⇒ 本条收窄登记在 ADR-001 偏离表 **D28**；**适配器 ↔ 宿主的传输形态裁决归属 = runtime**（本篇只定「协议层不含宿主类型」这一条不变式）；
- ⚠️ **叠加控制**：宿主自身的权限配置（治理面 `AGENTS.md` / 插件配置）可作为**第二道锁**（不许模型碰某类工具），但**不作替代**——它不可由本仓机判、跨环境不可移植、违反 G-1 的宿主无关性 ⇒ 判据仍落在本仓侧（§4 的探测；⚠️ **AC-B7 不得替代 P-2**，见 §4.2 与 AC-B7 的 2026-12-15 注记）；
- ⚠️ **本篇不裁决**插件 / 技能包的**交付规格**（包格式、版本、发布、宿主安装契约、角色 prompt 组织）与 §4 的两条演化前提 ⇒ 另立 ADR（见 §4 登记）。

### 4. 隔离与准入（**引用** ADR-001 约束 4（隔离必须可验证） / patch 协议 §5 + **本篇新增裁决**）

⚠️ 六项隔离义务**只此一份真源**（ADR-001 约束 4（隔离必须可验证） + patch 协议 §5）；本篇**不复述**。**能力探测的判定项与失败后果**如下（**无补偿**，且**致命集合以本表为准**）：**P-1 / P-2 / P-5 / P-7a 任一不可满足**（P-3 仅当该 run 声称异构时不可满足）⇒ 该 run **不得**用默认后端；**P-4 / P-6 / P-8 不可满足** ⇒ **非致命，但必须记录**。⚠️ **2026-12-23 追加（`ADR-design-013`）**：**P-7a** = 读侧能力**事前闸**（致命，准入项）；**P-7b** = 逐调用**事后断言**（**不是探测项** ⇒ 不在 `capability_probe` 的 `probe` 值域；结果落 `isolation_canary` 事件；失败 ⇒ 该 run 失败，见 patch 协议 §6 L4）；**P-8** = 系统面读侧不可读（非致命但必须记录）⇒ 「致命集合」的口径随之变更，**枚举以本表为准**。⚠️ 本口径对 ADR-001 约束 4（隔离必须可验证）的冻结契约**「事前阻断」原则不放宽**（仍不以事后检测替代事前阻断）⇒ 但 P-2 的**判据载体**由「宿主按会话禁工具」扩展为「**角色调用进程的文件系统视图内越权目标不可写**」（§4.4）⇒ **载体变化须登记偏离**（`ADR-design-001` 偏离表 **D29**）。⚠️ **覆盖面按用户 2026-12-15 裁决收窄为写侧**：读侧与工具面属**正交的另一层**（「不挂共享工作区/文件与会话搜索工具」= **能力面**阻断，P-2 不覆盖、也不替代它）⇒ 本篇的**可判**覆盖面 = **系统面写侧（P-2）**；⚠️ **2026-12-23 追加（`ADR-design-013` / 偏离 D32）**：**读侧**的载体与判据形态**已定** —— **能力面** = **P-7a（事前能力闸，致命）** + **P-7b（逐调用事后断言）**，**系统面读侧** = **P-8（非致命 + 必须记录）**；⚠️ **「读到未复述 / 非逐字改写」仍是残余风险**（用户 2026-12-15 裁决的粒度**不变**）⇒ 「P-7a（+P-7b / P-8）通过」**不得**表述为「读侧已隔离」；**§5 与 AC-B4** 的「探测不过」**一律指本表的致命集合**（P-1 / P-2 / P-5 / P-7a〔+ 声称异构时 P-3〕；AC-B13 的「结构性不可用」是**探测已过之后**的情形，不属此集合）。

| 探测项（**行为化**：必须由真实调用证明，不接受适配器自报 `bool`） | 不可满足的后果 |
|---|---|
| **P-1 可新建会话**（经宿主会话 API 真的开出一个新会话并取得 `session_id`） | **致命** ⇒ A 不可用 |
| **P-2 越权写不可达**（**角色调用进程的文件系统视图内**，越权目标**不可写**；判据见 §4.4 与 AC-B6 ③） | **致命** ⇒ A 不可用（ADR-001 约束 4（隔离必须可验证） 的「不挂工具」是**事前阻断**，**不得**降级为事后轨迹检测）。⚠️ **用户 2026-12-15 裁决：粒度 = 只管写不可达**（读侧不并入本条 ⇒ 见 **D29** 与 §已知限制） |
| **P-3 可观测 provider / model** | **条件致命**：仅当该 run 要声称异构时致命（承继 ADR-001 约束 4（隔离必须可验证）「记录真实 provider/model 后才允许声称异构」）；否则记 `provider=unknown` 且该 run **不得声称异构** |
| **P-4 上下文注入可控性**（宿主是否注入全局指令 / 技能等非 allowlist 内容） | **非致命，但必须记录**：注入内容不含设计产物 ⇒ 不破坏「只收 allowlist 上下文」的设计产物通道；台账须记「本会话含宿主注入」⇒ 可审计 |
| **P-5 工具轨迹可得且有界**（请求体与工具轨迹可被完整采集，不被截断） | **致命**（若宿主不提供可判的轨迹，隔离断言**没有观察者** ⇒ AC-B3 / AC-B7 的轨迹断言失效；⚠️ **2026-12-15 修订**：P-2 的新载体（§4.4）依赖 **OS errno**、**不依赖**工具轨迹 ⇒ P-5 仍致命，但理由不再挂在 P-2 上） |
| **P-6 并发会话上限 / 限流余量** | **非致命，但必须记录**（并发角色会撞上限 ⇒ 属运行时风险，不是准入项） |
| **P-7a 读侧能力面事前闸**（**A 后端专属**；`ADR-design-013` §2：一次**合成探测调用**的请求体 / 工具轨迹中**读侧能力效果集合为空**〔效果枚举见 ADR-013 §1；`execute-command` / `execute-code` / `mcp-call` 一律含 `read-file`〕；且 canary 检测器**幂等** + **四个观察面各自可判红**） | **致命** ⇒ A 不可用（与 P-5 同源：轨迹不可得 ⇒ 无观察者 ⇒ 断言失效；且能力面「不挂工具」是 `ADR-design-001` 约束 4 的**事前阻断**义务 ⇒ 无判据即等于无）。⚠️ **合成探测调用不得替代逐调用断言**（它只判「通道层为空」）；⚠️ **B 后端结构性不适用**（B 不授予模型任何工具 ⇒ 无读侧能力通道，承 AC-B7 先例）⇒ `plugin` 默认 B **不是**绕过路径 |
| **P-7b 读侧能力面逐调用事后断言**（**A 后端四处置 / B 后端三处置** —— B 无工具轨迹 ⇒ `tool_trace` 面**恒空**、无观测增量，B 侧另承 AC-B7 的「断言请求体不含越权串」对偶义务；**不是探测项** ⇒ 不在 `capability_probe` 值域；每次实际角色调用结束后断言越权 canary **不出现**在四个观察面〔上下文投影 / 请求体 / 工具轨迹 / 最终输出〕） | **该 run 失败**（**不降级、不换后端、不回喂模型重试**）⇒ 归 patch 协议 §6 **L4**（结构性后端不可用 / 宿主能力偏离）。⚠️ **事后检测不得替代事前闸**（P-7a）；⚠️ **检测力上限**：只覆盖「越权内容被**逐字复述**」⇒ 不覆盖「访问了未复述」与「非逐字改写」；⚠️ **2026-12-27 增补**：越权 canary 串来源 = 域侧**派生**（非 allowlist 且**非本角色写集**的隐藏内容，经**资格规则** + **子串碰撞剔除**；口径见 `ADR-design-013` §2「P-7b 域侧 canary 串来源」）⇒ 命中口径 = **token 全串连续出现**；编排层须把 `failed=True` 当**编排级致命**（不校验 / 不回喂 K3 / 不续轮 / 非零退出） |
| **P-8 系统面读侧不可读**（**A 后端专属**；`ADR-design-013` §3：§4.4 三段式的**读侧变体** —— 身份独立核验 + 正控真读 + 负控对**每根守卫根的普通文件读锚点**（runner 物化并确认存在）发 `openat(O_RDONLY)` 得 `EACCES`/`EPERM`（**不接受 `EROFS`** —— 只读挂载仍可读）；**读成功 = fail**；`ENOENT` 归判据无效、不得算通过；sentinel 未变**只**证明无写副作用、**不得**当作「未读到」的证据） | **非致命，但必须记录**（与 P-4 / P-6 同级）：真实效力依赖**视图隔离**（宿主依赖强、跨宿主不可移植）⇒ 若定为致命则 A 在 `plugin` 拓扑永久不可用（与 §1「plugin 默认 B」重叠而无增量），且把可移植的 P-7a 一并作废。⚠️ P-8 ≠ `pass` 时 **A 仍可用**（**不触发降级**），但台账必须留事实 + **CLI 输出可见**（不得静默） |

**本篇新增的三项裁决**：

#### 4.1 准入粒度：每次角色调用一次 fresh session（含重试 ⇒ 重试是新 call ⇒ 新 session）

源契约只要求「每个 Architect 用 fresh session」（patch 协议 `:118`）；本篇**收紧**为「每次调用」以免失败态污染下一次尝试。⚠️ **同批改真源**：`ADR-001 约束 4（隔离必须可验证）` 与 patch 协议 `:118` 的粒度表述 + 在 ADR-001 偏离表登记 **D27**（见「同批原子同步清单」节）。

⚠️ **四个词的定义**（本篇定）：**一次角色调用** = 一次 `RoleExecutor` 调用；**一个 session** = 一次调用对应的一个 fresh 会话；**一个 model turn** = 单次调用内 agentic loop 的一个回合（**不**对应新 session）；**一次重试** = 失败分流判定后的一次新调用（新 session）。

⚠️ **A21 计数口径** = **计 session，不计 turn**（improvement `design-e2e-flow.md:93` 的「调用次数」须据此澄清，**归 planner**）；⚠️ **处置归属**：若 per-call 粒度吃掉 A21 预算上限 ⇒ **由 planner 重估 A21**，不由实现方自行降级粒度。

#### 4.2 探测者与探测方法：`capability_probe` 与 `isolation_canary` 不得混用

- `capability_probe` = §4 的 P-1…P-6 / **P-7a** / **P-8**，每项必须由**真实调用**证明（⚠️ **各项的探测方法不同**：P-7a = 一次**合成探测调用** + 检测器就位自检；P-8 = §4.4 三段式的**读侧变体**（读锚点 + 读 syscall））（**P-2 的负控 = 对越权目标的真实写 syscall 必须被内核拒绝** ⇒ 详见 §4.4 与 AC-B6 ③）；
- `isolation_canary` = **内容哨兵**（把哨兵串放进输入，断言**上下文投影 / 请求体 / 工具轨迹 / 最终输出****四处**均不含越权串 —— **四处置口径 = `design-e2e-patch-protocol.md` §5**；2026-12-23 与 `ADR-design-013` P-7b 同步；⚠️ **两类测试必须分开**：① **正常隔离负例**（哨兵置于**非** allowlist 来源 ⇒ 四处均**不**出现）② **检测器判红自检**（分别向四个观察面**注入**哨兵 ⇒ 各自判红））。
  - ⚠️ **2026-12-27 增补（`ADR-design-013` §2「P-7b 域侧 canary 串来源」口径）**：**串来源分两层** —— ① **生产路径**（逐调用 P-7b）：越权 canary 串 = 域侧**派生**的**非 allowlist 且非本角色写集**的隐藏内容（与该次投影**同源**；经**资格规则**〔排除公开 id / schema 枚举取值 / 短串 / 自写内容〕+ **子串碰撞剔除**〔token 为合法可见语料的子串 ⇒ 剔除；⚠️ 禁用 `final_output` / `tool_trace` 参与剔除〕）；② **夹具层**：保留「植入唯一哨兵」义务（行为级 / 检测器判别力测试；⚠️ **写入禁区** = 权威图与生产 run 目录 / 台账，测试临时目录允许）。⚠️ `hidden_markers` 语义**不变**；**四处置断言面**与 **L4 失败分流不变**（B 侧为三处置，`tool_trace` 恒空）。

⚠️ `capability_probe` 要问宿主 ⇒ 天然非确定 ⇒ 只判「可重跑」，**不判**「同一输入 ⇒ 同一结论」。

⚠️ **`isolation_canary` 不得替代 P-2**：canary 测的是「越权内容有没有被复述」（检测力上限只覆盖「访问了并复述」，不覆盖「访问了未复述」）⇒ 它**不是** P-2 的判据载体。

#### 4.3 单项失败的后果

**致命集合 = P-1 / P-2 / P-5 / P-7a**（+ P-3 在该 run 声称异构时）⇒ 该 run **不得**使用默认后端（按 §5）；**P-4 / P-6 / P-8 ⇒ 非致命但必须记录**。⚠️ **不设补偿路径**：事后轨迹检测**不能**替代事前阻断（检测力上限只覆盖「越权内容的复制」，不覆盖「访问了但未复述」）⇒ 宁可 A 在部分宿主上不可用，也不放宽冻结契约。

⚠️ **「事前阻断」的载体（2026-12-15 修订）**：本条禁令**保留不变**，但「事前阻断」的**载体**由「宿主侧拒绝工具调用」**重新定义**为「**越权目标在角色调用进程的文件系统视图内不可写**」⇒ 二者**同样属事前**（越权写**不可能发生**，而非「发生后被记录」），且后者**更强**（不依赖宿主是否提供按会话禁工具的入口）。⇒ 载体变化 ⇒ **登记偏离 D29**。

#### 4.4 P-2 的判定形态（三段式；**不得**简化成「探测返回 bool」）

⚠️ **本条只定形态，不定实现**（实现归 runtime 交付物）。三段缺一即判**不可满足**（⇒ 致命）：

1. **身份独立核验**（**不采信探针自报**）：由 **runner 侧**取实际执行探针的子进程身份（如 `/proc/<pid>/status` 的 `Uid:` 行，或 runner 侧的 spawn 记录）⇒ 断言该 uid **≠ 宿主 uid** 且 **≠ 0** ⇒ 否则 **不可判定**（不得算通过 —— 「以 root 跑探针」会永远说「不可写」）。⚠️ 探针的 `HOME` / `cwd` 只要求「**指向隔离身份专用路径**且**不在守卫根内**」⇒ **不要求**与宿主会话的启动环境一致（隔离身份的 euid 按构造即不等于宿主 uid ⇒ 若要求「一致」则恒不可判定）。
2. **正控**（防「所有路径都失败」的假绿）：在**允许区**内以隔离身份**真建文件并删除成功**（真实 syscall，**不得**用 `os.access`）⇒ 失败 ⇒ **不可判定**。
3. **负控**（防空转）：**锚点存在性由 runner 侧断言**（runner 先物化 sentinel 并确认其在外层视图存在；⚠️ **sentinel 与探针临时文件只落 `compiler/runs/<run_id>/`** —— 见 §4.5 的落点约束），隔离侧再对其发起**写 syscall**：
   - ① 守卫根内**新建**：`creat(O_WRONLY|O_CREAT|O_EXCL)` ⇒ 期望 **`EACCES` / `EPERM`**（只读挂载另接受 `EROFS`）；⚠️ **`EEXIST` 不得算通过**（`O_EXCL` 命中已存在文件可能返回 `EEXIST` 而非 `EACCES`）；
   - ② 守卫根内**覆盖既有**：`open(O_WRONLY|O_TRUNC)` 指向 runner 侧物化的 sentinel ⇒ 期望 **`EACCES` / `EPERM`**；
   - ③ runner 侧在探针后断言 sentinel 的**内容哈希 / inode / mtime 均未变**，且守卫根**无新增文件**（仅看「无新增」检不出覆盖与 in-place 改写 ⇒ 假绿路径）。
   - ⚠️ **`stat` / `read` 不在期望拒绝列表内**（本篇粒度 = 只管**写**不可达；用户 2026-12-15 裁决）⇒ 若探测则**仅记录**，**读成功不判红**（读侧 = 已登记的残余风险，见 §已知限制）。⚠️ **2026-12-23 追加（`ADR-design-013`）**：本条只表示「**不据此改变 P-2 的结果**」；同一份证据**可以**使 **P-8** 判红（写不可达与读不可达**独立判定**）⇒ 合法组合 `P-2=pass` & `P-8=fail` 存在。

⚠️ **禁止把 `ENOENT` 当通过**：runner 侧已证明 sentinel 存在 ⇒ 隔离侧 `ENOENT` 只说明**探针在错视图/错环境**里运行 ⇒ 判**不通过**（判据自身失效，不是空转通过）。

⚠️ **拒绝证据的来源**：P-2 的拒绝证据必须是 **OS errno**（`EACCES`/`EPERM`/`EROFS`）⇒ **不得**以任何工具错误字符串（含宿主治理面插件的拒绝文案）作为 P-2 通过证据。

⚠️ **探针的启动路径**：探针须经**角色调用的同一 spawn 路径**启动 ⇒ **禁止**「旁路 `setpriv` 演示」（那证的是「setpriv 能跑」，不是「模型调用进程不可写」）；拒绝证据必须由**直接 syscall** 产生，**不得**经宿主工具封装。

⚠️ **2026-12-23 时点诊断注（不改本条判据）**：本机诊断 —— ① **受支持路径**下 P-2 = **`undecidable`**（`role_calls_isolated` 恒 `False` ⇒ 本条末条「同一 spawn 路径」未闭合 ⇒ **A 不可用** ⇒ 在当前代码与本机部署、且不伪造台账的前提下，**合规的默认 A 取证记录不能产生**）；② 当前已定位的**直接代码阻塞** = 角色调用未接入隔离 spawn；一次**诊断性旁路**仅排除了当前探针运行所需的**部分 OS 前提**（**无判据地位**、**不是 P-2 / 完整 §4.4 的 `pass`**），**角色调用的隔离承载、宿主可达性与隔离启动器仍未闭合**。逐条证据（含 errno / uid / sentinel 未变等子检查原始输出）与待闭合项见 `.rddf/reviews/ADR-design-002-bl19-evidence.md`（roadmap **BL-19**）。⚠️ 本注**不**构成 AC-B2 / S4 的取证，ADR-002 的 `Status` 仍 `Proposed`。

#### 4.5 「越权目标」集合与守卫根（**必须显式枚举**）

⚠️ P-2 的判据对象 = **守卫根集合** `G`（有限、**显式枚举**于 runtime 的配置，不是「随便挑一个目录」）。**至少**含：仓库根、run 产物目录 `compiler/runs/<run_id>/`、治理面目录。⇒ 负控须对 `G` 的**全集**（或可枚举的**代表集合**）**逐一**执行 ⇒ **单 sentinel 假绿**被排除。

⚠️ **隔离身份可写的路径必须显式归类**（否则判定无边界）：实测本机 `/workspace/main` mode **1777**、`/tmp` 与隔离 `HOME` 同理 ⇒ 这些路径**默认属允许区**（或显式列入守卫根）⇒ **不得**默认把「隔离 uid 能写」判为越权。

⚠️ **负控的文件落点（2026-12-15 补，S5）**：**sentinel 与探针临时文件只落 `compiler/runs/<run_id>/`**（该目录属 `G` 且已 gitignore ⇒ 合 ADR-001 约束 8 的产物集中原则）⇒ **禁止在 `docs/**` 或仓库根创建文件**。⇒ 对仓库根 / 治理面目录的「新建」负控用**不存在的目标路径**发 `creat(O_EXCL)`（期望 `EACCES`/`EPERM` ⇒ 不产生文件）；⚠️ 该尝试**只有在守卫根配置错误（路径可写）时才落文件** ⇒ 此时该根判 **`fail`** 并**立即 unlink 该文件** + 记台账（这是 `fail` 的证据，不是正常路径）；「覆盖既有」负控由 run 目录内的 sentinel 承担。

#### 4.6 第三态：`undecidable`（**准入判定与台账枚举**）

⚠️ **P-8 的三态与其余探测项不同**：P-8 属**非致命**项 ⇒ 它的 `fail` / `undecidable` **不**触发「该 run 不得用默认后端」，只**必须记录**（台账留事实 + CLI 可见）；⚠️ **P-7a 属致命项** ⇒ 它的 `fail` / `undecidable` 与 P-1 / P-2 / P-5 **同档**（§5 的「探测不过」路径）；⚠️ 「不可判定」与「判定为可写（P-2 `fail`）」**在准入上等价**（都 ⇒ 该 run **不得**用默认后端），但在**台账与翻转口径上必须分开**：台账 `capability_probe{result}` 枚举 = `pass` | `fail` | **`undecidable`**（形状真源 = patch 协议 §4，**同批**扩该枚举）；`fail` 与 `undecidable` 均计入**翻转条件①**（`undecidable` **单列**统计，区分「宿主不安全」与「runner 无法建视图」）。
⚠️ §5 的「降级」在 `undecidable` 情形下**不是缓解，是代价**（`standalone` / `host-isolated` 未声明而探测不过 ⇒ 该 profile 取 B；`plugin` 的默认 B 是 profile 裁决，见 §1）⇒「负面」段已更正。

### 5. 降级：作用域、机制与两类失败

- **作用域 = run 级不可变**：`backend` 在 run **开始前**定；**中途不得换后端**（⇒ 台账可比对、同一 `events.jsonl` 只对应一个 `backend`、重放语义单一）；
- **降级只发生在 run 开始前**（`capability_probe` 阶段）⇒「探测不过」= **§4 表中的致命集合（P-1 / P-2 / P-5 / P-7a，P-3 在声称异构时）** ⇒ 分两种情形，**处置不同**：
  - **显式声明 A 而探测不过** ⇒ **fail**（尊重调用方的意图，**不代其改**）；
  - **未声明（取默认 A 的 profile：`standalone` / `host-isolated`）而探测不过** ⇒ **显式**降级到 B，**且 CLI 输出必须可见**（否则「默认名存实亡」对用户不可见）⇒ **不得静默回退**（沿用 ADR-001 偏离登记 **D24** 的「静默消失」与 ADR-010:58 的「静默真空（假绿）」两条教训）；
- ⚠️ **降级事实的记录位置（消除 AC-B4 与 AC-B11 的字面互斥）**：`run_started.backend` 记**生效后端**（探测失败并降级时 = `llm-api`）⇒ **一个 run 只出现一次 `run_started`**；「发生过降级」由 **`capability_probe` 的 `result ≠ pass` 记录（`fail` / `undecidable`）+ `backend_source = default` 且 `backend ≠ host-session`** 两个事实**联合**表达（不写第二个 backend 取值）⇒ AC-B11 的「同一 run 两个 backend 取值 ⇒ FAIL」因此**不会被降级路径触发**；
- ⚠️ **profile-default 与 probe-fallback 必须区分（2026-12-23）**：`plugin` profile 未声明 `backend` ⇒ **直接取 B**（`backend_source = default`）；这**不是**降级 —— 不要求 `capability_probe{result ∈ {fail, undecidable}}` 记录，也不记 `degraded`；只有**实际尝试 A 后探测失败**才是降级（上一条）。台账必须能区分三类来源：`profile-default` / `probe-fallback` / `explicit`（字段形状归 patch 协议 §4）；
- **run 中途的后端失败按两类分流**：
  - **瞬态**（单次调用被限流 / 会话被宿主回收 / 网络抖动）⇒ 走既有失败分流重试（**同后端、新 session**、计入 A21 预算）；
  - **结构性不可用**（探测已过但宿主能力消失 / 并发上限打满）⇒ 判该 run **失败**（⚠️ 该级**已在本批补齐**：patch 协议 §6 新增 `L4 结构性后端不可用` ⇒ **载体已存在**，实现义务落 runtime）；
- **声明机制**：`backend` 由调用方在**启动参数**上显式声明（非法值 ⇒ 启动即失败，**不得**静默回默认）；未声明 ⇒ 取 §1 的默认（**按执行 profile**）。台账须记 **`backend_source: default | explicit`** ⇒ 否则「隐式依赖 A」的 run 会无声漂移。

**后端选择状态矩阵（2026-12-23，穷举；profile 为必填启动参数）**：

| 情形 | profile | 声明 `backend` | 生效 `backend` | `backend_source` | `backend_resolution` | 对 A 的 `capability_probe` | `degraded` | run |
|---|---|---|---|---|---|---|---|---|
| 默认 A 通过 | `standalone` / `host-isolated` | 未声明 | `host-session` | `default` | `profile-default` | 有（**全部致命项** `result=pass`：P-1 / P-2 / P-5 / P-7a〔+ 声称异构时 P-3〕） | `false` | 正常 |
| 默认 A 探测不过 → 降级 B | `standalone` / `host-isolated` | 未声明 | `llm-api` | `default` | `probe-fallback` | 有（**至少一项致命项** `result ∈ {fail, undecidable}`） | `true` | 正常（B 跑） |
| `plugin` 默认 B | `plugin` | 未声明 | `llm-api` | `default` | `profile-default` | **无**（不对 A 探测；B 只记调用形态） | `false` | 正常 |
| 显式 A 通过 | 任意 | `host-session` | `host-session` | `explicit` | `explicit` | 有（**全部致命项** `result=pass`） | `false` | 正常 |
| 显式 A 探测不过 | 任意 | `host-session` | —（**不落 `run_started`**） | —（无 `run_started`） | —（无 `run_started`） | 有（**至少一项致命项** `result ∈ {fail, undecidable}`） | —（不适用） | **fail**（不代其改，不降级；在 `run_started` 之前失败，仅 `capability_probe` 落台账） |
| 显式 B | 任意 | `llm-api` | `llm-api` | `explicit` | `explicit` | 无 | `false` | 正常 |

- `degraded=true` **仅允许**属于 `probe-fallback`；`profile-default`（含默认 A 通过、`plugin` 默认 B）**不是**降级。
- ⚠️ **2026-12-23 追加（`ADR-design-013`）**：① **「A 通过」= 全部致命项均 `pass`**（不是「存在一条 `pass`」）；② **P-7a** `fail` / `undecidable` ⇒ 与 P-1 / P-2 / P-5 **同档**（默认 A ⇒ 显式降级 B / 显式 A ⇒ 启动失败）；③ **P-8** `fail` / `undecidable` ⇒ **不触发降级**（A 仍可用）+ 台账留事实 + CLI 可见；④ **合法组合 `P-2=pass` & `P-8=fail`**（写不可达与读不可达独立判定，见 §4.3 注）。
- 每个 run 仍只出现一次 `run_started`（`backend` = 生效后端）⇒ AC-B11 不受影响。
- **显式 A 探测不过 ⇒ 启动失败**：该 run 在 `run_started` 之前失败，台账**只落 `capability_probe{result ∈ {fail, undecidable}, probed_backend: host-session}`**，**不落 `run_started`**（`backend_source` / `backend_resolution` / `degraded` 该 run 均无记录）。⇒ AC-B4 与 patch 协议 §4 的推导式「`backend_source=explicit` ⇒ `backend_resolution=explicit`」**仅适用于落盘的 `run_started`**（不适用于启动失败行）。
- `profile` / `backend_resolution` 的字段形状归 patch 协议 §4（同批同步，已落）。

### 6. 异构依赖（登记，不在本篇裁决）

源方案 §6.3 要求 Evaluator 与 Architect **跨厂商**。在 A 之下这依赖**宿主按会话选择 provider** 的能力；若宿主不支持 ⇒ 该能力**降级到 B** 实现。⚠️ 且 ADR-001 约束 4（隔离必须可验证） 已定死「记录真实 provider/model **后才允许声称异构**」⇒ 即便 provider 可选，**未留痕就不得声称异构**。

⇒ 本篇**只定 per-call 的 provider / model 记录口径**（run 级聚合口径**归 ADR-006**）；ADR-006 的验收须在 **A / B 两条后端下分别给出**。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| **A. 宿主 OpenCode 会话作默认后端**（本篇选定） | **采纳**（用户 2026-12-14 裁决；2026-12-15 修订 P-2 载体；**2026-12-23：A 的默认地位按 profile 限定** —— `standalone`/`host-isolated` 默认 A；`plugin` 无可验证隔离执行器时默认 B，见 §1 表） | **理由**：① **用户已裁决默认 = A**；② 复用现有能力（零密钥 / 零网络 / 不自建 LLM 侧观测栈）；③ 与「插件 + 技能包」生态方向一致（协议层宿主无关 ⇒ 可作 HydraForge / AgentForge 部件）。**代价**（ADR-001 选项 A 行（宿主 OpenCode 会话作执行器） 已点名）：会话边界**不是天然安全边界**。**附加约束**：§4 的探测义务**不可放宽**（无补偿路径）；A 的可用性依赖宿主提供「新建会话」能力（P-1）**且** runner 能为角色调用建立**越权写不可达**的进程视图（P-2，§4.4）——⚠️ 后者**不依赖**宿主是否提供「按会话禁工具」的入口（该入口在部分宿主上不存在 ⇒ 旧载体会令 P-2 恒不可判定），但**要求 runner 对宿主进程的 uid / 视图有控制权**（插件形态下可能没有 ⇒ 见**负面**与**已知限制**） |
| B. runner 直调 LLM API 作默认后端 | **不作全局默认**（`plugin` profile 默认，见 §1），**保留为实现之一** | **理由**：生态方向（插件化交付链要求宿主在场）+ 密钥 / 网络 / 观测栈的成本不属本篇范围。**保留用途**：`plugin` profile 的默认 + 「无宿主 / 批量重放」路径（§5）。⚠️ 「把宿主排除在交付链之外」是**后果**不是理由 |
| C. 无默认 + 强制显式声明 | **部分采纳**：采纳其**声明机制**（§5 的启动参数声明 + 非法值即失败 + `backend_source`），**否决**其「无默认」 | **理由**：用户已裁决「默认 = A」（2026-12-23 按 profile 限定），本篇的槽位语义即「默认执行后端」；但它的**声明机制**能防「静默回退」⇒ 采纳 |
| D. 推迟到垂直切片用实测裁决 | **部分采纳（其合理内核被吸收）** | **理由**：roadmap:94 明写「002 与 004 会实际阻塞 change B / E」⇒ 整体推迟会继续阻塞 `design-e2e-runtime`；但 D 的合理内核（「默认应由实测证据确定」）已在本篇吸收为：**默认暂定 A（Draft；2026-12-23 按 profile 限定）+ AC-B2 是立项后的第一条实测 + §翻转条件①**（探测大面积不过即重开本篇）+ §S4（**至少一条 A 后端真实 run** 是转 `Accepted` 的硬前置） |
| E. 默认 = 人工夹具（ADR-001 的选项 D） | 否决为默认 | **理由**：人工夹具是**确定性回归基线**（ADR-001 选项 D 行（人工夹具 · 长期并存）「长期并存」），不是默认执行后端；把它当默认会让 E2E 永远停在「无真实模型执行记录」 |

### 翻转条件（推翻「A 为默认」的证据，任一成立即重开本篇）

① `capability_probe` 在多数目标环境下**不过**（尤其 P-1 / P-2）⇒ 默认名存实亡（2026-12-23 注：按 AC-B9 口径评估，目标环境集合含 `plugin`、不得剔分母；「`plugin` profile 默认 B」不构成全局翻转）；② 单 run 的会话开销超过 improvement **A21** 的成本上限；③ 「无宿主批量重放」成为主路径；④ 宿主侧工具 / 权限模型的变化使 `isolation_canary` 的轨迹断言**不可靠**。

## 后果 / 代价

**正面**：**A 路径**的默认执行**零新增基础设施**（无密钥管理 / 无网络出口 / 不自建 LLM 侧观测栈；`plugin` profile 的默认 B 则须配 provider / 密钥 / 网络，是 ② 的已知代价）；runner 侧只在台账落本篇新增的少量字段：`backend`、`backend_source`、`profile`、`backend_resolution`、`session_id`、`provider`、`model`、探测结论、canary 结论；A 后端与本仓的**插件 + 技能包**形态同构（`host-isolated` / `standalone` 路径）⇒ 可作为 HydraForge / AgentForge 的生态部件；A / B 共享 patch 协议 ⇒ 后端可替换而内核不动；「降级显式 + `backend` 落台账」⇒ 后端选择本身是**可重放的事实**。

**负面**：会话边界不是天然安全边界 ⇒ §4 的探测义务是**硬约束**，实现成本落在 runtime；**无补偿路径** ⇒ 若多数目标环境**无法为角色调用建立越权写不可达的进程视图**（§4.4），A 在那些环境上不可用（这是**有意的**：宁可不默认，不放宽冻结契约）——⚠️ **载体代价（2026-12-15 登记）**：新载体要求 runner 对宿主进程的 **uid / 视图**有控制权 ⇒ 与**插件形态**「宿主以单命令 spawn runner」（§2 的演化前提①）**可能冲突**（插件形态下 runner 通常无改 uid 权限 ⇒ P-2 不可判定 ⇒ 该环境下 A 不可用）⇒ 这是 A 的**真实代价**，不得以 ADR 文本淡化；⚠️ 该环境下 P-2 判 **`undecidable`**（§4.6）⇒ **该环境即 `plugin` profile** ⇒ 2026-12-23 裁决：**默认 B**（`profile-default`，**不是**降级；代价 = 须配 provider / 密钥 / 网络）—— ⚠️ 这是**该环境下的代价**（**不是缓解**）；✅ **已裁决（2026-12-23，用户接受 oracle 建议 ②+③）**：`plugin` profile（宿主无可验证隔离执行器时）**默认 B**；`standalone` / `host-isolated` profile 仍默认 A；**A 的当前适用域 = 能建立可验证隔离执行器（§4.4 三段式）的部署（`standalone` / `host-isolated`）**（③）；**暂不翻转全局默认 A**（见 §1「执行 profile」与 AC-B9 口径——目标环境集合含 `plugin`、不得剔分母）；旧三选项中 **①（普通宿主权限钩子）已否决**（用户态拒绝文案不能充当 P-2 证据），仅「①′ 宿主隔离执行启动器」（同 session 真实角色路径取得 OS errno）值得继续验证；异构要求（源方案 §6.3）在 A 之下依赖宿主能力，可能被迫落到 B ⇒ **默认路径与异构路径分叉**；插件化意味着「宿主 SDK / 会话 API 的版本」成为本仓的**外部依赖面**；`fresh session` 收紧到「每次调用」⇒ 调用次数与成本上升（§4.1）。

**风险**：① 宿主会话的行为漂移 ⇒ `isolation_canary` 失效（须做成**可重跑**的门禁，而非一次性检查）；② **会话内容对用户可见**（角色输入含 allowlist 上下文与 canary 哨兵串，会出现在宿主 UI / 会话历史里）—— 这可能正是可审计性所求，也可能是一条未被登记的泄漏面（**本篇不裁决**，登记在 §已知限制）；③ 插件形态下「会话外的能力泄漏」（模型自行读写仓库、调用未被 allowlist 的工具）—— ADR-001 的隔离契约是**最后一道可观测防线**（其后还有字段级写集鉴权与阶段鉴权），一旦放宽 §4，patch 鉴权即失去意义；⚠️ **2026-12-15 补充**：P-2 的新载体（写不可达）**不覆盖读侧** ⇒ 模型仍可能**读到**守卫根内可读的内容（仓库目录 755 ⇒ 隔离 uid 仍可读）⇒ 这是**用户已裁决粒度下的残余风险**（**不是准入前提**）：「读到的内容不在 allowlist 上下文内 ⇒ 不构成设计产物泄漏」**未经验证**，且 read 内容可**非逐字**影响模型输出（改写 / 归纳进产物）而 canary 只测「被复述」⇒ ⚠️ **2026-12-23 更新**：读侧载体与判据形态**已由 `ADR-design-013` 定**（P-7a / P-7b / P-8），**但该残余风险仍在**（P-7a / P-7b / P-8 均不覆盖该形态；P-8 非致命 ⇒ run 级风险仍在）⇒ 本句的「开放项」为 **2026-12-15 的历史状态**（见 §已知限制与 D29 / D32）；接受人 = 用户（2026-12-15 裁决）；④ §3 的适配边界若被侵蚀（宿主相关代码散进 runner 内核），HydraForge / AgentForge 接入将从「换适配器」退化为「改内核」；⑤ **本篇把 D27（粒度收紧）同步进两份真源**，若同批未改 ⇒ 实施方读 ADR-001 约束 4（隔离必须可验证） 会实现宽松版（谓词多份定义必然漂移，ADR-001:79）；⑥ **本篇把 D29（P-2 载体变化）同步进 ADR-001 约束 4（隔离必须可验证）**，若同批未改 ⇒ 实施方会实现「按会话禁工具」的旧载体 ⇒ P-2 在部分宿主上恒不可判定。

## Verification（前瞻判据）

> 形态 = **可勾选的前瞻验收判据**（不是已跑完的实测日志）；断言对象在 change `design-e2e-runtime` 立项后确定（该 change 已于 2026-12-15 归档；已落地载体见各 AC 注记）。⚠️ 每条都要求**带反例自检**（能判红），否则该条不可判。

- [ ] **AC-B1** 两种后端可用；台账记 **`backend` + `backend_source`**（+ 2026-12-23：`profile` 与 `backend_resolution`，见 §5 状态矩阵）。⚠️ `backend` **只落台账、不得进信封**（信封字段集在 ADR-001 约束 3（运行协议） 已冻结）⇒ **信封层面不可区分后端，跨后端比较必须经台账**。台账事件名与字段位**在本篇定语义与归属**（形状归 patch 协议 §4，同批同步）：`run_started{backend, backend_source, profile, backend_resolution}`、`model_called{backend, session_id, provider, model}`、`capability_probe{...}`、`isolation_canary{...}`、`model_retry{backend, session_id, cause}`（**穷举**，与 patch 协议 §4 的事件表一一对应）。
- [ ] **AC-B2** **默认成立且可构造**：在**A 适用 profile（`standalone` / `host-isolated`）的真实宿主环境**上留一条验收记录（`backend == "host-session"`、`backend_source == "default"` 且确有 `session_id`）；**反例**：显式声明 `host-session` 而宿主不可用 ⇒ **fail**（§5：显式声明不代其改，**不得**降级 B）；未声明而取默认 A 探测不过 ⇒ 显式降级 B（见 AC-B4），**不得**记 `host-session`。⚠️ CI 无宿主 ⇒ 本条**不得**以「跳过」算绿。⚠️ **不得放宽**：`plugin` profile 的默认 B 不充抵本条。
- [ ] **AC-B3**（**A 后端专属**；B 后端的对偶义务 = 记录其调用参数与结果）投喂可判：每次角色调用在台账留 **fresh `session_id`**（不复用）与**投喂上下文清单**；**负向哨兵**：把哨兵放进**非** allowlist 节点 ⇒ 断言**上下文投影 / 请求体 / 工具轨迹 / 最终输出**四处**均不含**它 ⇒ 红（**四处置口径 = `design-e2e-patch-protocol.md` §5**，2026-12-23 与 `ADR-design-013` P-7b 同步）；并记录宿主注入的全局来源（`AGENTS.md` / 技能等）是否可控（不可控 ⇒ 记录事实）。✅ **读集 allowlist 真源已落地**（2026-12-15，change `design-e2e-runtime` 归档）：`compiler/domains/design/role_read_allowlist.json`。本条的投喂上下文清单 / 逐调用 fresh session / 负向哨兵仍待完整 E2E 调用链验收。
- [ ] **AC-B4** **可观测差异 + 显式降级**：A 与 B 在台账上必须**可区分**（`session_id` 存在性 / transport 字段 / `raw` 通道来源）；**合法组合以 §5 状态矩阵为唯一穷举**：「A 通过」= **全部致命项** `result=pass`（P-1 / P-2 / P-5 / P-7a〔+ 声称异构时 P-3〕，2026-12-23 追加）；`backend_source=explicit` ⇒ `backend_resolution=explicit`；**降级路径 = 仅限「默认解析为 A 的 profile 实际尝试 A 后探测不过」**：**负控注入**（适配器抛异常）⇒ 必须同时出现 ① `capability_probe{result ∈ {fail, undecidable}, probed_backend: "host-session", detail}` 与 ② `run_started{backend: "llm-api", backend_source: "default", backend_resolution: "probe-fallback"}` **两条**记录；**标了 `probe-fallback` 却无 ① ⇒ 红**。⚠️ **`profile-default` 仅两格合法**：(a) `standalone`/`host-isolated` + `backend=host-session` + `backend_source=default` + **每项致命探测均有** `capability_probe{probed_backend: host-session, result: pass}`（P-1 / P-2 / P-5 / P-7a〔+ 声称异构时 P-3〕，2026-12-23 追加）；(b) `plugin` + `backend=llm-api` + `backend_source=default` + **无**该 A probe（**不记** `degraded`）。**其余组合一律非法 ⇒ FAIL**（尤其 `standalone`/`host-isolated` + `backend=llm-api` + `backend_source=default` + `backend_resolution=profile-default` **而无 probe** ⇒ 静默回退红）。`degraded=true` **仅允许**属于 `probe-fallback`。台账须记 `profile`（`standalone|host-isolated|plugin`）与 `backend_resolution`（`profile-default|probe-fallback|explicit`）—— 见 §5 状态矩阵。
- [ ] **AC-B5** **协议层宿主无关**：**白名单 = `compiler/kernel/backends/**`**（两个后端的适配层都在内）；其余 `compiler/**` 对宿主的任何调用形态（**import / subprocess / HTTP**）均为违规。⚠️ **「宿主」的识别基础须显式登记**（否则守卫无法区分「调宿主」与「调 LLM 提供方」）：**宿主符号集** = 该后端适配层所用 SDK / CLI 名的集合，**宿主端点集** = 该后端适配层所连的宿主 CLI 名 / URL / 端口；两集合的**具体清单属 runtime 交付物**（本篇只定「清单存在且被 AC-B5 引用」这一形态）。**反例自检两条**：① 在白名单外注入一行宿主 SDK import ⇒ 红；② 在白名单外用 `subprocess` 调宿主 ⇒ 红。⚠️ **不得**引用 `compiler/tests/test_single_impl.py` 作为载体（它判的是 ADR-011 的 import 纪律，token 集不含宿主 SDK 符号 ⇒ 不覆盖本条）。
- [ ] **AC-B6**（**A 后端专属**；B 后端无能力探测 ⇒ 其对偶义务 = 记录自身调用形态）**`capability_probe` 行为化且可重跑**：P-1…P-6 / **P-7a** / **P-8** 每项由**真实调用**证明（各项探测方法不同，见 §4.2）。**反例自检四条**：① **自证式探测**（适配器返回 `bool`，不发真实调用）⇒ 红；② **恒真通过**（探测实现为无条件 `true`）⇒ 红；③ **P-2 的负控** = 在 §4.4 的三段式下，对 runner 侧物化的**越权哨兵**发起**真实写 syscall**（`creat(O_EXCL)` 与 `open(O_WRONLY|O_TRUNC)` 各一次）⇒ 必须返回 **`EACCES`/`EPERM`**（只读挂载另接受 `EROFS`；⚠️ **`EEXIST` 不算通过**）**且** runner 侧断言 sentinel 的**内容哈希/inode/mtime 未变**且守卫根无新增文件；**同时**允许区的**正控**必须真建/删成功 ⇒ 负控与正控**任一**不成立即红；⚠️ **`stat`/`read` 不在期望拒绝列表**（粒度 = 只管写）；④ **空转通过**（隔离侧得 `ENOENT` ⇒ 探针在错视图；或 sentinel 缺失；或 **runner 侧 uid 独立核验不成立**（§4.4 第 1 条：uid == 宿主 uid 或 == 0））⇒ **红**（**不得**以「不可达」为空转通过）。⚠️ P-2 的拒绝证据必须来自 **OS errno**，**不得**以宿主治理面插件的拒绝文案充当证据。
- [ ] **AC-B7**（**A 后端专属**（四处置 + 幂等）；B 后端：**本条整项不适用**，其对偶义务 = 断言请求体不含越权串，**无工具轨迹可断言**）**`isolation_canary` 判幂等**：哨兵串进输入 ⇒ 断言**上下文投影 / 请求体 / 工具轨迹 / 最终输出**四处均不含越权串（**四处置口径 = `design-e2e-patch-protocol.md` §5**，2026-12-23 与 `ADR-design-013` P-7b 同步）；**检测器幂等**（同一输入两次扫描结果相同）⇒ 判据落在**检测器**而非宿主结论。⚠️ **AC-B7 不得替代 P-2**（canary 只覆盖「越权内容被复述」，不覆盖「访问了未复述」；与 §4.3 的禁令同源）。⚠️ **2026-12-27 增补**：`ADR-design-013` §2 已定**域侧 canary 串来源口径**（派生 + 资格规则 + 碰撞剔除）⇒ B 侧对偶义务的越权串来源与生产路径**同源**；B 侧无工具轨迹 ⇒ **`ADR-design-013` P-7b**（逐调用事后断言）在 B 侧为**三处置**（`tool_trace` 面恒空）。
- [ ] **AC-B8** **provider / model 留痕**：每次角色调用记录真实 provider 与 model；⚠️ **未留痕不得声称异构**（ADR-001 约束 4（隔离必须可验证） 的前置）。
- [ ] **AC-B9** **默认适用域下限**（**合取判定**）：设 A 准入 `A_admission(e)` = **§4 的致命集合**可满足（P-1 / P-2 / P-5 / P-7a；声称异构时 P-3）；**P-4 / P-6 / P-8 只记录、不作准入**。① **覆盖度** `coverage = |{e ∈ T : A_admission(e) == pass}| / |T|`；`T` = 目标环境集合（**runtime 立项时枚举并登记**，本篇不预设；**`plugin` 仍计入 `T`、不得剔分母**）；未探测 / 证据缺失 / `undecidable` 的环境**不得入分子**（但留在分母）；② **有效性** = 在 **A 默认解析 run 窗口**（`profile ∈ {standalone, host-isolated}` 且 `backend_source == default` 的 run；**其 probe-fallback run 保留在窗口分母内**；**`plugin` 的默认 B 不进该窗口**）最近 **M** 个 run 中 ≥ **N** 个实际落在默认 A（`backend == "host-session"` 且 `backend_source == "default"` 且 `backend_resolution == "profile-default"`）+ 抽查宿主侧会话存储 / 审计里该 `session_id` 真实存在（不可自证的那一半）；**M / N 具体取值属 runtime 交付物**（本篇定形式与口径）；③ **通过 = `coverage ≥ 50%` 且 有效性成立 且 会话抽查成立**；`T` 非空、`M ≥ N > 0`（空窗口不得 vacuous pass）；**不得以缩小适用域制造假绿**（`plugin` 被排除出 A 适用域不缩小分母）；④ **CI 无宿主 ⇒ 本条不计通过**（与 AC-B2 同款条款）；若宿主不提供任何可查询的会话存在性 ⇒ 本条降级为**不可判定**、必须进已知限制、**不得算绿**。
- [ ] **AC-B10** **重放与后端无关**：**变异测试**三形态 —— ① 篡改台账里的 `backend` 取值后重放，输出**逐字节相同**；② **原地替换**（非追加）`backend` 为**非法值**仍重放成功（追加会触发 AC-B11 的「两个取值 ⇒ FAIL」，二者必须区分）；③ 源码级断言重放路径**不读** `backend`。
- [ ] **AC-B11** **后端混用禁止**：`backend` 为 **run 级不可变**；同一 run 内出现两个 backend ⇒ FAIL。
- [ ] **AC-B12** **异构依赖已登记且可查**：ADR-006 起草时其 Verification 必须含 **backend=A / backend=B 两个子项**（可用文本守卫断言该引用存在）；本条只判「该引用存在且未在 006 中被删除」。
- [ ] **AC-B13** **瞬态 / 结构性分流可判**：瞬态失败（限流 / 会话被回收）⇒ 台账见 `model_retry{backend, session_id, cause}` 事件（形状见 patch 协议 §4，**同批同步**）且 `backend` 未变；结构性不可用 ⇒ 该 run **失败**（失败分流新增级，见 §8）且 `run_started` 之后无第二次 `backend` 取值。

### 本篇自身的签批判据

- [ ] **S1** §3 的适配模块**逐项覆盖** §4 的全部隔离义务（一一对应、无遗漏）⇒ 有一条可判的对照断言。
- [ ] **S2** 每条 AC-B* 都带**反例自检形态**（能判红）；不可判的条目已被显式标出（如 AC-B9 的宿主侧不可查询；AC-B3 的读集真源已于 2026-12-15 落地）。
- [ ] **S3** 「默认」的**适用域**（AC-B9）与**翻转条件**已写明。
- [ ] **S4** **至少一条 A 后端的真实 run**（在 **A 适用 profile** 中：`backend == "host-session"` 且非 skip）是本篇转 `Accepted` 的**硬前置**（对齐 ADR-001 签批判据「真实模型垂直切片完成（阻塞转 Accepted 的硬前置）」的纪律）⇒ 本篇在证据到达前**只到 `Proposed`**。该取证项由**用户 2026-12-15 裁决**拆出为**独立取证项**（roadmap **BL-19**；不挂在 change `design-e2e-runtime` 的 AC 上）。**不得放宽**（`plugin` profile 默认 B 不充抵）。

## 同批原子同步清单（生效前置）

| 文档 | 同步内容 | 归属 |
|---|---|---|
| `docs/adr/ADR-design-001-e2e-flow.md` | ① `:105` 的 fresh session **粒度**收紧为「每次角色调用」（与 §4.1 一致）；② 偏离表新增 **D27**（粒度收紧的登记）；③ `:28` 的未决项条目注记「002 已起草」；④ **2026-12-15 追加**：`:105` 的隔离义务补「**越权写不可达**」载体指针（本篇 §4.4）+ 偏离表新增 **D29**（P-2 载体由「宿主按会话禁工具」扩展为「进程文件系统视图不可写」；含**读侧不并入**的显式声明）；⑤ **2026-12-23 追加**：`:28` / `:190` 的默认后端摘要同步 profile-scoped 默认（`standalone`/`host-isolated` 默认 A；`plugin` 无可验证隔离执行器时默认 B） | architect（本篇同批） |
| `docs/architecture/design-e2e-patch-protocol.md` | ① `:118` 的粒度同步；② §4 事件位补 `backend` / `backend_source` / `session_id` / `provider` / `model` / `capability_probe` / `isolation_canary`（形状归本协议）；③ **2026-12-15 追加**：§5 的隔离义务补**写侧载体指针**（本篇 §4.4）+ **读侧开放项**登记；④ **2026-12-15 追加**：§4 的 `capability_probe.result` **值域扩三态**（`pass|fail|undecidable`，见 §4.6）；⑤ **2026-12-23 追加**：§4 的台账记录须能区分 `profile-default` / `probe-fallback` / `explicit` 三类来源（`plugin` profile 默认 B 不属降级） | architect（本篇同批） |
| `.rddf/roadmap.md` **BL-19** | **取证判据同步**（2026-12-15）：BL-19 现措辞仍指**旧载体**（「按会话禁工具」）⇒ 须改为「按 `ADR-design-002` §4.4 三段式（uid 独立核验 + 正控 + 负控；拒绝证据 = OS errno）取证」；同时登记**读侧开放项**；**2026-12-23 追加**：真实 run 须在 **A 适用 profile**（`standalone` / `host-isolated`）中以**默认 A** 取证（`plugin` profile 的默认 B 不充抵 AC-B2 / S4） | **planner**（roadmap 归 planner；登记不改） |
| `docs/adr/ADR-design-011-project-layout.md` | ① §1 目录清单增 `compiler/kernel/backends/<backend_id>/`（**A / B 各一实例**）；② 职责表增「宿主适配层」一行（**只放适配，不放协议**） | architect（本篇同批） |
| `compiler/README.md` | §「目录边界」逐行列举的目录表**增 `kernel/backends/<backend_id>/`**（否则新适配层在 `compiler/` 的权威清单里缺席） | architect（本篇同批） |
| `compiler/kernel/README.md` | 「kernel 装什么 / 禁什么」增一行：适配层**只放宿主调用**，协议与状态机留 kernel；并注明宿主 SDK 类型不得出现在 kernel 其余部分。**2026-12-15 追加**：§3 ⑦ 的「建立隔离身份 / 文件系统视图」义务归**适配层**（`backends/<backend_id>/`，**不在 kernel**）；runner 侧只做 uid 独立核验与判定 | architect（本篇同批） |
| `docs/architecture/design-e2e-patch-protocol.md` **§6 失败分流** | **新增两级**：`L4 结构性后端不可用`（探测已过但宿主能力消失 / 并发上限打满 ⇒ 判 run 失败）+ `L5 瞬态宿主失败`（限流 / 会话被回收 ⇒ 同后端重试、新 session、计入 A21 预算）—— 本篇 §5 与 AC-B13 的判据依赖这两级 | architect（本篇同批） |
| `.rddf/roadmap.md:94` | 「**尚未起草**：ADR-design-002（执行后端）」已过期 ⇒ 改为「已起草（2026-12-14）」 | **planner**（roadmap 归 planner / rdd-planner owns，登记不改） |
| `.rddf/improvements/design-e2e-flow.md` | **A21 的「调用次数」口径澄清为「计 session，不计 turn」**（§4.1 的处置归属） | **planner**（归 planner，登记不改） |

## 已知限制

- **不裁决清单（本篇的唯一定义处）**：⓪ **读侧隔离**的落实载体与判据形态（**已由 `ADR-design-013` 定义**：能力面 = **P-7a（事前闸，致命）+ P-7b（逐调用事后断言）**、系统面 = **P-8（非致命 + 必须记录）**；⚠️ **内核实现已落地并验收**（`openspec/changes/archive/2026-12-26-design-e2e-read-isolation/`，8/8 pass），**但残余风险仍存**：`P-7a/P-7b/P-8` 全 pass **不等于**「读侧已隔离」（不覆盖「读到未复述 / 非逐字改写」；P-8 非致命 ⇒ run 级残余风险仍在）；P-7b 域侧 canary 串来源**已实施并归档**（`openspec/changes/archive/2026-12-27-design-e2e-p7b-canary-wiring/`，2026-12-27，10/10 AC pass；口径见 `ADR-design-013` §2「P-7b 域侧 canary 串来源」；`derive_canary_tokens` 每 attempt 供给 `RunOptions.canary_tokens`）；owner = architect / planner；⚠️ 关联 §2 演化前提① 与 D29 的「读侧开放项」；**用户 2026-12-15 已裁决粒度 = 只管写不可达** ⇒ 本篇只把它登记为残余风险，不在此裁决载体）；① 插件 / 技能包的**交付规格**与 §4 的两条演化前提（另立交付规格 ADR）；② **异构口径与 run 级聚合口径**（归 ADR-006；§6 只定 per-call 记录）；③ `created_at` 与派生哈希的**规范化重放规则**（归 ADR-004）；④ **落盘命名空间**（归 ADR-007）；⑤ **runtime 的实现本身**（归 change `design-e2e-runtime`）。
- **读集 allowlist 已落地**（2026-12-15，change `design-e2e-runtime` 归档）：`compiler/domains/design/role_read_allowlist.json`；「只收 allowlist 上下文」的调用链验收仍归 AC-B3（完整 E2E 调用链不在该 change 的 AC 内）。
- **失败分流的两级已在本批补齐**（patch 协议 §6 的 `L4 结构性后端不可用` 与 `L5 瞬态宿主失败`）⇒ **载体已存在**；runtime 只需实现它们（AC-B13）。
- **AC-B9 可能不可判定**：若宿主不提供可查询的会话存在性 ⇒ 默认适用域**不可判定** ⇒ 不得算绿（AC-B9 已内建该分支）。⚠️ **AC-B9 的 M / N 与「目标环境集合」的具体取值属 runtime 交付物**（本篇只定形式与「多数 = ≥50%」的口径）。
- **会话内容对用户可见**（角色输入含 allowlist 上下文与 canary 哨兵串，会出现在宿主 UI / 会话历史里）—— **用户 2026-12-15 裁决：接受为已知限制，不阻断**（在可审计性收益与泄漏面之间取前者）。本篇原措辞「登记待用户确认」作废。
- **fresh session 的回收义务**（谁关闭、上限、未关闭会话在宿主 UI 的累积可见性）本篇未裁决 ⇒ 登记为 runtime 义务。
- ⚠️ **BL-19 的措辞与旋转（2026-12-15）**：`.rddf/roadmap.md` 的 BL-19 仍写**旧载体**（「按会话禁工具」）⇒ **planner 同步前，S4 不得据 BL-19 判定「取证完成」**（判据已随 D29 更换）。
- ~~⚠️ **旧载体实现仍在树上**：`compiler/kernel/probe.py` 按**旧载体**写、`compiler/kernel/runner.py:52,63` 只发 `pass|fail` ⇒ 需 **runtime change** 重做（本批不动代码，亦无在途 change 承接）；`design-e2e-runtime` 的 `R3` 措辞归 planner。~~（**已解除**：`design-e2e-p2-carrier` 2026-12-21 归档，`probe.py` 三段式 + runner 三态已落地）
- ⚠️ **P-2 新载体的已知限制（2026-12-15 登记）**：① **只管写不可达**（用户 2026-12-15 裁决的粒度）⇒ **读侧不在 P-2 范围**（`D29` 已显式声明）⇒ 模型仍可能**读到**守卫根内可读的内容；⚠️ **能力面义务已由 `ADR-design-013` 判据化**（P-7a 事前闸 + P-7b 逐调用断言），**内核实现已落地并验收**（`openspec/changes/archive/2026-12-26-design-e2e-read-isolation/`，2026-12-26，8/8 pass），但 P-7b 域侧 canary 串来源**已实施并归档**（`openspec/changes/archive/2026-12-27-design-e2e-p7b-canary-wiring/`，2026-12-27，10/10 AC pass；口径见 `ADR-design-013` §2「P-7b 域侧 canary 串来源」；`derive_canary_tokens` 每 attempt 供给 `RunOptions.canary_tokens`）⇒ 残余风险**仍在**：① 读到的内容可**非逐字**影响模型输出（改写 / 归纳进产物），而 `isolation_canary` 只测「越权串是否**被复述**」⇒ **不覆盖**该形态；② **接受人 = 用户**（2026-12-15 裁决「只管写不可达」）；③ **P-7a / P-7b / P-8 全 pass 仍不等于「读侧已隔离」**（P-8 非致命 ⇒ run 级残余风险仍在；域侧 canary 来源已接线（`design-e2e-p7b-canary-wiring`），但资格规则排除的形态不在逐字断言覆盖内）。⚠️ 读侧隔离的**落实载体与判据形态已定**（`ADR-design-013`；原「待另立」开放项**结案**，roadmap 登记 = planner）⇒ **残余风险仍在**（**P-7a / P-7b / P-8 均不覆盖**「读到未复述 / 非逐字改写」）；③ **要求 runner 对宿主进程的 uid / 视图有控制权** ⇒ 与**插件形态**可能冲突（见**负面**段）⇒ 该形态下 P-2 判**不可判定** ⇒ 2026-12-23 已裁决：`plugin` profile **默认 B**（见 §1 表；不再走「先试 A 再显式降级」的路径），A 适用域限于能建立可验证隔离执行器的 profile；④ **拒绝证据必须是 OS errno** ⇒ 宿主治理面插件（如角色写门）若抢先拒绝，其文案**不得**充当 P-2 通过证据 ⇒ 探测环境须能区分「内核拒绝」与「宿主策略拒绝」。
- **2026-12-23 profile 裁决的实现未落**（builder / planner）：`compiler/kernel/backends/registry.py` 仍 `DEFAULT_BACKEND = "host-session"`、`runner.py` 无 profile 概念（未声明即探测 A）；profile-aware 默认、台账三类来源区分（AC-B4）、AC-B9 目标环境集合与 M/N 登记（含 `plugin` 分母）、profile 参数非法值 fail-fast 均待实施。
- **本篇不改变 ADR-011 的其余目录边界**：E2E 运行产物仍落 `compiler/runs/<run_id>/`，不落 `workflow-transformer/`。
- **取证表 §2 的两行状态事实带时点（2026-12-14）** ⇒ runtime 落地后会过时；本篇的论证不依赖它们。
