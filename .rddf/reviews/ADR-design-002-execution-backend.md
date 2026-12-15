# ADR-design-002 · 审稿报告（architect 誊写）

> 产出者：architect session（审查者 oracle / critic / metis **一律只读**，本文件由 architect 誊写）
> 日期：2026-12-14
> 审查对象：`docs/adr/ADR-design-002-execution-backend.md`（ADR 编号槽位 002，由 ADR-001:28 预留）
> 审稿档位：**arch**

## 一、意图检查点（`prompts/build.md`「oracle 调用前的意图检查点」）

| 项 | 处置 |
|---|---|
| 意图陈述（可判定） | 为 change `design-e2e-runtime` 选定**默认执行后端 = 宿主 OpenCode 会话**（用户 2026-12-14 裁决），使 runner 的 RoleExecutor 有确定实现路径；并写死「**协议层宿主无关 + 宿主相关代码单一适配**」的可移植性边界（用户给出的演化方向：OpenCode 插件 + 技能包，后期作为 HydraForge / AgentForge 生态部件） |
| 范围边界（明确不裁决） | ① patch 协议与鉴权语义（ADR-001 已定）② 插件/技能包交付规格与两条演化前提（另案（backlog：交付规格 ADR））③ 异构口径与 run 级聚合（ADR-006，未起草）④ `created_at` 规范化重放（ADR-004）⑤ 落盘命名空间（ADR-007）⑥ runtime 实现本身 |
| 意图是否只有用户知道 | **是**（默认后端与生态方向）⇒ 已用 `question` 工具问定（用户答：A 宿主会话 + 插件/技能包 + HydraForge/AgentForge 生态方向） |
| 歧义 / slop / 边界情况是否已枚举 | **初稿未枚举** ⇒ **metis 先行 1 轮**（不与 oracle 同轮并行），其六节产出作**材料**进 oracle 输入（不作结论） |
| 审查域声明 | `其他审查`（本篇是本仓 ADR，不涉 `~/.config/opencode/**` 治理面） |

## 二、metis 的产出与逐条处置（材料，非判据）

metis 先行扫出歧义 / AI slop / 缺失判据 / 边界情况四类问题。**逐条处置**如下（未采纳项写明理由）：

| 类别 | 发现 | 处置 |
|---|---|---|
| 歧义 | 「fresh session」粒度未定（源契约只说「每个 Architect」） | ✅ 修：§4.1 定为「每次角色调用一个（含重试）」+ 定义 4 个词（调用 / session / turn / 重试）+ 同批改真源 + 登记 **D27** |
| 歧义 | 「canary」一词两义（内容哨兵 vs 准入探测） | ✅ 修：拆 `capability_probe`（准入，判可重跑、**不判**同一结论）与 `isolation_canary`（哨兵，判检测器幂等） |
| 歧义 | 降级作用域（run 级 / call 级 / 终止） | ✅ 修：**run 级不可变**；降级只发生在 run 开始前；中途失效按瞬态 / 结构性分流 |
| 歧义 | 「按 run 显式选用」的声明机制未定 | ✅ 修：启动参数声明 + 非法值即失败 + `backend_source: default\|explicit` |
| 歧义 | 「协议层宿主无关」的边界（适配器是否写台账） | ✅ 修：适配器只做宿主调用，**台账与状态机留 kernel**；边界写成白名单目录 |
| 歧义 | 「记录真实 provider/model」的「真实」在 A 下只是宿主自报 | ✅ 修：§4 P-3「可观测 provider/model」为探测项；不可观测时记 `provider=unknown` 且**不得声称异构** |
| 歧义 | 「ADR-006 要求」引用了**未起草**的文档 | ✅ 修：改为「源方案 §6.3 要求（待 ADR-006 裁决）」 |
| 歧义 | 「沿用 ADR-010 的 D24」出处不准 | ✅ 修：改为「ADR-001 偏离登记 D24（正文见 ADR-010）」 |
| 歧义 | 「默认」的定义域未定义（何时不可用） | ✅ 修：AC-B9「默认适用域下限」三段式 |
| slop | §4 是同契约的**第三份副本**（六项隔离义务三处各写一遍） | ✅ 修：§4 改为**引用** ADR-001:103 / patch 协议 §5，只留本篇新增裁决 |
| slop | AC5 引用 `test_single_impl.py` 当载体（其 token 集不含宿主 SDK 符号） | ✅ 修：AC-B5 只写判据**形态**（白名单 + 两条反例自检），载体留给 change |
| slop | 选项表 C 行「否决」与 §2「按 run 显式选用」读起来自相矛盾 | ✅ 修：C 行改「**部分采纳**：采纳声明机制、否决无默认」 |
| slop | A 行把结论/理由/代价/约束塞一格 | ✅ 修：拆成「理由 / 代价 / 附加约束」三段 |
| slop | 「零自建可观测性」与 AC6/AC7 自相矛盾 | ✅ 修：改为「不自建 LLM 侧观测栈」+ 逐条列出台账侧新增字段 |
| slop | 「隔离契约是唯一防线」是修辞 | ✅ 修：改「**最后一道可观测防线**」（其后还有写集鉴权与阶段鉴权） |
| slop | 取证表的「零实现」状态事实会随实施变假陈述 | ✅ 修：改为**依赖表述** + 时点标注（2026-12-14） |
| slop | 「不裁决」清单三处重复 | ✅ 修：单点化到「已知限制」，其余改指针 |
| 缺失判据 | AC2 可构造性绿（CI 无宿主 ⇒ 全降级 ⇒ 从未真实执行） | ✅ 修：AC-B2 拆正向（真实宿主留记录）+ 反例（声明 A 但无宿主 ⇒ 必须降级或 fail）+ CI skip 不算绿 |
| 缺失判据 | AC4「静默回退判红」**没有观察者** | ✅ 修：先写 A/B 的**可观测差异**（session_id 存在性 / transport / raw 通道来源）+ 负控注入 |
| 缺失判据 | AC3 的 allowlist **读集真源未落地**（仓里只有写集） | ✅ 修：指认真源 + 登记为已知限制 + 负向哨兵反例 |
| 缺失判据 | AC1 的 `backend` 字段**无处安放**（信封字段集已冻结） | ✅ 修：`backend` **只落台账、不得进信封** + 指定台账事件位 |
| 缺失判据 | AC5 自认不可判 | ✅ 修：补「必须带反例自检」+ 白名单形态 |
| 缺失判据 | AC6 对探测型 canary 不适用「同一输入 ⇒ 同一判定」 | ✅ 修：拆名后，探测判「可重跑」、哨兵判「检测器幂等」 |
| 缺失判据 | 缺「默认适用域下限」判据 | ✅ 修：AC-B9 |
| 缺失判据 | 缺「降级后的重放等价」判据 | ✅ 修：AC-B10（后改为**变异测试**三形态） |
| 缺失判据 | 缺「后端混用」的表达与禁止 | ✅ 修：AC-B11（run 级不可变） |
| 缺失判据 | 缺「本篇自身的签批判据」 | ✅ 修：S1–S4（S4 = **至少一条 A 后端真实 run** 是转 Accepted 的硬前置） |
| 缺失判据 | AC8「依赖已登记」无载体 | ✅ 修：AC-B12 载体化为「ADR-006 的 Verification 含 backend=A / B 两个子项」的文本守卫 |
| 缺失判据 | AC 编号与 ADR-001 的 AC1–AC10 撞号 | ✅ 修：本篇改用 `AC-B*` |
| 边界情况 | 宿主「半可用」（可开会话但关不掉工具） | ✅ 修：拆成 P-1…P-6 探测项与失败后果（**无补偿**） |
| 边界情况 | 长任务中 provider/model 漂移 | ✅ 修：P-3 + 条件致命；provider 不可观测 ⇒ 不得声称异构 |
| 边界情况 | 并行角色撞并发上限 | ✅ 修：P-6（非致命但必须记录）+ 已知限制 |
| 边界情况 | run 中途降级导致 raw 序号与重放口径不定 | ✅ 修：run 级不可变 ⇒ 中途不降级；瞬态走同后端重试 |
| 边界情况 | 重试额度是否因换后端重置 | ✅ 修：瞬态重试 = **同后端**、新 session、计入 A21 预算 |
| 边界情况 | 宿主完全不可用时的 run 状态（失败分流无 L0 级） | ✅ 修：结构性不可用 ⇒ 判 run 失败 + 登记「失败分流缺级」为 runtime 义务 |
| 边界情况 | canary 与宿主可见性耦合 | ✅ 修：登记为已知限制（会话内容对用户可见，待用户确认） |
| 边界情况 | 异构判定在混用下无定义 | ✅ 修：§6 只定 per-call 记录，聚合口径归 ADR-006 |
| 边界情况 | 零角色 run 无 `model_called` | ✅ 修：AC-B1 的台账事实按 run 记（`run_started`），不依赖 `model_called` |
| 建议修改 | P2-19 两条「隐藏意图」登记（交付形态对 runner 运行时的约束、台账作跨仓互操作面） | ✅ **采纳为登记**（§4 的两条演化前提 + 已知限制），**不在本篇裁决**（裁决会 scope creep）—— oracle 已复核此处置，认可 |

## 三、oracle 判定与处置（判定行原文）

**判定行（原文）**：`判定: BLOCK（三条 BLOCKER：§4.3 自相矛盾且放宽冻结契约未登记；AC-B9 空判据使「默认名存实亡」不可见；适配器无落点使可移植性边界不可执法）`

| # | oracle 的发现 | 处置 | 闭合位置 |
|---|---|---|---|
| **BLOCKER-1** | §4.2/§4.3 同格既判死又判活（同一前提两个互斥后果）；且「事前阻断 → 事后检测」是对 ADR-001:104 冻结契约的**实质放宽**且未登记偏离 | ✅ 闭合（**采纳 H 路线：无补偿**）：探测表 P-1…P-6 逐项定死后果，**P-1 / P-2 / P-5 任一不可满足（P-3 仅在声称异构时）⇒ 不得用默认后端；P-4 / P-6 ⇒ 非致命但必须记录**；**不以事后轨迹检测替代事前阻断**（检测力上限只覆盖「越权内容的复制」，不覆盖「访问了但未复述」）⇒ 因不放宽冻结契约，**不需 D27 偏离**（D27 只登记「粒度收紧」）。另补 P-4 / P-5 / P-6 | ADR-002 §4（**critic 指出 §4 引言仍用宽读法「任一项」⇒ 已按致命集合改写，见 §四**）；oracle 对本路线复核后认可 |
| **BLOCKER-2** | AC-B9 是空判据（N 未定、观察者未定、无防 skip）⇒「默认名存实亡而全部 AC 绿」可构造 | ✅ 闭合：三段可判形态 ① 观察法 = 台账聚合 **+ 宿主侧会话存在性抽查**（不可自证的那一半）② N 与 M 与翻转条件① 挂钩 ③ CI 无宿主 ⇒ **不计通过**；宿主不可查询 ⇒ 降级为**不可判定**、不得算绿 | ADR-002 AC-B9 |
| **BLOCKER-3** | 适配器无执法位点 ⇒ 可移植性边界不可执法；import 判据可被 `subprocess` 绕过 | ✅ 闭合：路径定死 `compiler/kernel/backends/<backend_id>/`；AC-B5 改为**白名单 + 一切调用形态**（import / subprocess / HTTP）违规 + **两条**反例自检；ADR-011 §1 目录清单与职责表**同批**各增一行 | ADR-002 §3 / AC-B5；ADR-011（同批 `066aa04`） |
| SHOULD-1 | per-call 粒度须同批改真源 + 定义 turn + A21 口径 + 处置归属 | ✅ 闭合：ADR-001:103 与 patch 协议 `:113` 同批改写 + **D27** 登记；四个词已定义；A21 口径 = **计 session 不计 turn**，**处置归属 = planner 重估** | ADR-002 §4.1；ADR-001 D27；patch 协议 §5；improvement（归 planner） |
| SHOULD-2 | 瞬态 vs 结构性混为一谈；显式声明 vs 默认未二分 | ✅ 闭合：§5 分三类处置（显式 A 而探测不过 ⇒ **fail**，不改用户意图；未声明而探测不过 ⇒ 显式降级 + 台账 + **CLI 可见**；中途瞬态 ⇒ 同后端重试；中途结构性 ⇒ 判 run 失败）+ `backend_source` | ADR-002 §5 |
| SHOULD-3 | 探测项缺三项且探测可自证 | ✅ 闭合：P-4 / P-5 / P-6 已补；AC-B6 补**两条**反例（自证式探测 / 恒真通过）+ 负控（调用本应被禁的工具必须失败） | ADR-002 §4 / AC-B6 |
| SHOULD-4 | AC-B10 是不可证的负命题 | ✅ 闭合：改为**变异测试三形态**（篡改 `backend` 后重放逐字节相同 / 注入非法值仍重放成功 / 源码级断言重放路径不读 `backend`） | ADR-002 AC-B10 |
| SHOULD-5 | AC-B1 的事件位被推给 runtime ⇒ AC-B11 无观察载体；缺同步清单 | ✅ 闭合：事件位与归属在**本篇**定语义（`run_started{backend,backend_source}`、`model_called{backend,session_id}`、`capability_probe{}`、`isolation_canary{}`），形状归 patch 协议 §4；§8 同步清单已立（4 行） | ADR-002 AC-B1 / §8；patch 协议 §4 |
| SHOULD-6 | AC3 只证投影器、不证宿主实收 | ✅ 闭合：AC-B3 加**负向哨兵**（非 allowlist 节点）+ 记录宿主注入的全局来源 | ADR-002 AC-B3 |
| SHOULD-7 | 缺「Accepted 的硬前置」 | ✅ 闭合：S4（**至少一条 A 后端真实 run** 是转 Accepted 的硬前置）⇒ 证据到达前本篇**只到 `Proposed`** | ADR-002 §S4 |
| N1–N6 | 「不裁决」清单重复 / D24 引用精度 / 选项字母混用 / session 回收义务 / per-call vs 聚合边界 / 引用自查 | ✅ 全闭合：单点化；D24 + ADR-010:58「静默真空」双引；选项字母加约定说明；回收义务登记；§6 只定 per-call 记录（聚合归 006）。⚠️ **引用自查的诚实更正**：初次自查发生在「插入 D27 / 插入 patch 协议事件行」**之前** ⇒ 我引用的行号随后**整体漂移**（critic 的 NIT 指出），**已在本轮逐条重解析并修正**（ADR-001:103/104/116/117/118/120/28/32、patch 协议:8/68/118/116-122、方案:696、kernel/README:21、compiler/README:26-28、exec_kernel:140、roadmap:8/94 全部复核指向正确内容） | ADR-002 全文 |
| oracle 新排除 | H（全六项硬门槛、不设降级）/ I（宿主权限配置）/ J（按角色分流）/ K（backend 进信封） | **H 被采纳**为 §4 的无补偿路线；I 排除为替代品、保留为**叠加控制**；J 排除；K 排除并补「信封层不可区分后端，跨后端比较必须经台账」 | ADR-002 §3 / §4 / AC-B1 |

## 四、critic 判定与处置

**判定行（原文）**：`profile: arch (docs/adr/ADR-design-002-execution-backend.md, docs/adr/ADR-design-001-e2e-flow.md, docs/architecture/design-e2e-patch-protocol.md, docs/adr/ADR-design-011-project-layout.md)` / `# 审查结论：REJECT` / `mergeable: no` / `scope_exceeded: false`

critic 明确：**不重开「默认 = A」**（用户已裁决），两条 BLOCKER 均属**本篇内部及其同批同步文档的自洽缺陷**，改法为局部文本修订 ⇒ 本轮**不构成新决策**，按 architect 预算走**复审轮**（只验闭合）。

| # | critic 的发现 | 处置 | 闭合位置 |
|---|---|---|---|
| **BLOCKER-1** | §4 引言（「**任一项**不可满足」）／探测表（P-3 条件致命、P-4/P-6 非致命）／§4.3（「P-1 / P-2 / P-5」）三处互斥 ⇒ 宽读法下真实宿主**必然**注入全局指令 ⇒ P-4 不过 ⇒ **A 在任何宿主上都不可用** ⇒ §1 / AC-B2 / S4 同时失效（本篇自我拆台） | ✅ 闭合：致命集合**唯一定义在探测表** = **P-1 / P-2 / P-5**（P-3 仅在该 run 声称异构时致命）；P-4 / P-6 ⇒ 非致命但必须记录。§4 引言、§4.3、§5 的「探测不过」三处**改为指向同一集合**；台账留痕的宽读法表述一并改正 | ADR-002 §4 引言 / §4.3 / §5 |
| **BLOCKER-2** | 适配器路径四处出现、**两处互斥**：ADR-011 §1 目录树里 `backends/<backend_id>/` 与 `kernel/` **同缩进** ⇒ 读作 `compiler/backends/`；而 ADR-002 §3「路径**定死** `compiler/kernel/backends/host_opencode/`」、AC-B5 白名单、ADR-011 职责表都写 `compiler/kernel/backends/…` ⇒ 若实施方按 ADR-011 §1 建成 `compiler/backends/`，**适配层自身的宿主调用落在白名单外** ⇒ AC-B5 两条反例对着真实实现判红 ⇒ oracle BLOCKER-③ 未真闭合 | ✅ 闭合：① ADR-011 §1 树行**缩进到 `kernel/` 之下**（路径 = `compiler/kernel/backends/<backend_id>/`）；② ADR-002 §3 的路径改为 **`<backend_id>`**（与 ADR-011 一致，且覆盖 A / B 两个后端）；③ AC-B5 白名单改为 **`compiler/kernel/backends/**`**；④ §8 同步清单补 ADR-011 行 | ADR-011 §1 树 + 职责表；ADR-002 §3 / AC-B5 / §8 |
| SHOULD-1 | §3 适配义务只列 5 项，**缺 canary 断言** ⇒ S1 的「逐项覆盖」按 5 vs 6 **必然判红** | ✅ 闭合：适配义务增第 ⑥ 项「提供请求体与工具轨迹供 `isolation_canary` 断言（断言本身在 runner 侧）」 | ADR-002 §3；ADR-011 树行；compiler/kernel/README.md |
| SHOULD-2 | AC-B5 的「宿主」**识别基础在仓内不存在**（`test_single_impl.py` 的 token 集无宿主符号）；适配层↔宿主传输形态未裁决；白名单只列 `host_opencode/` 而 B 后端共存 ⇒ B 的适配目录不在白名单 | ✅ 闭合：白名单 = `compiler/kernel/backends/**`；**宿主符号集 / 宿主端点集**的定义与归属显式登记（具体清单属 runtime 交付物，本篇只定「清单存在且被 AC-B5 引用」的形态）；传输形态裁决归属 = runtime | ADR-002 §3 / AC-B5 |
| SHOULD-3 | §8 同步清单**漏**五项：`compiler/README.md`、`compiler/kernel/README.md`、patch 协议 **§6 失败分流**、`roadmap.md:94`、`ADR-001:184`（未决项区间与本批改过的 `:28` 互斥） | ✅ 闭合：§8 增四行（前两项**同批已改**，patch §6 增两级见 SHOULD-4，roadmap 归 planner 登记不改）；ADR-001:184 的未决项区间**同批**改为「003 ～ 007（002 已起草）」 | ADR-002 §8；ADR-001:184；compiler/README.md；compiler/kernel/README.md；patch 协议 §6 |
| SHOULD-4 | 「走**既有**失败分流重试」**无载体**（L1 schema / L2 不变量 / L3 时序无对应限流或会话回收）；AC-B13 的「台账见**重试**记录」在事件表里**没有 retry 事件** | ✅ 闭合：patch 协议 §6 **同批增两级**（`L5 瞬态宿主失败` = 同后端重试 + 新 session + 计入 A21；`L4 结构性后端不可用` = 该 run 失败、不降级）；§4 **同批增 `model_retry{backend, session_id, cause}` 事件**；AC-B13 指向该事件形状 | ADR-002 §8 / AC-B13；patch 协议 §4 / §6 |
| SHOULD-5 | AC-B4（「降级须有变更 + 原因两条记录」）与 AC-B11（「同一 run 两个 backend ⇒ FAIL」）**字面互斥** | ✅ 闭合：`run_started.backend` 记**生效后端**（降级时 = `llm-api`），**一个 run 只出现一次 `run_started`**；「发生过降级」由 `capability_probe{result:fail}` + `backend_source=default` 且 `backend≠host-session` **联合**表达 ⇒ AC-B11 不会被降级路径触发；AC-B4 的「两条记录」改成**具体事件名 + 字段** | ADR-002 §5 / AC-B4 |
| SHOULD-6 | AC-B3 / B6 / B7 是 **A 后端专属**却字面适用于所有 run ⇒ 与 AC-B1「两种后端可用」相撞 | ✅ 闭合：三条各标注**后端适用性**与 B 侧对偶义务（AC-B7 另注「B 侧无工具轨迹可断言 ⇒ 不适用」） | ADR-002 AC-B3 / B6 / B7 |
| SHOULD-7 | **D27 的「源方案条目」列写错**：ADR-001 偏离表的语义是「与**源方案**的偏离」，而源方案 §5 是追溯图、**不含** fresh session（「每个 Architect 用 fresh session」出自**本仓** patch 协议 §5）⇒ 实施方按 D27 去源方案找一条不存在的条款 | ✅ 闭合：D27 的「源方案条目」列改为「**本仓机制文档** `design-e2e-patch-protocol.md` §5 + 本文 `:104`；⚠️ 源方案未定粒度（§6.3 只要求 Architect 互不可见）」 | ADR-001 D27 |
| NITS | 行号引用按**改动前**编号写（我插入 D27 + patch 协议事件行 ⇒ 全部漂移）；`model_called` 示例未补 `backend`/`session_id`；ADR-011 职责表「数据来自」列措辞沿用上一行；`exec_kernel.py:140-150` 未复核 | ✅ 全闭合：引用**逐条重解析并修正**（见 §二 N1–N6 行的诚实更正）；patch 协议 `model_called` 示例已补两字段；ADR-011 职责表已改「读 allowlist 属**配置注入**（AC2(iv) 允许的读侧），输出判定仍全在 kernel/ 与域实现」；`exec_kernel.py:140` **已复核**（exec 域 `executor` 角色行，概念与 RoleExecutor 不同） | ADR-002 全文 / ADR-001 / ADR-011 / patch 协议 |
| 判据缺口 | AC-B9 ② 的 N / M 未量化、「多数目标环境」未定义 ⇒ 不可机判；AC-B13 第一半无观察载体；AC-B10 ② 的「注入」未定义；AC-B3 的哨兵断言需区分宿主注入与越权泄漏 | ✅ 闭合：AC-B9 ② 给出**目标环境集合**的定义（runtime 立项时枚举登记）+ **「多数」= 该集合的 ≥ 50%**（可判）+ M / N 形式与归属；AC-B13 指向新增的 `model_retry` 事件与失败分流级别；AC-B10 ② 明确「注入 = **原地替换**（非追加）」；AC-B3 的两类来源区分由 §4 的 P-4 承担 | ADR-002 AC-B9 / AC-B10 / AC-B13 |

### 4.2 复审轮（APPROVE_WITH_CONDITIONS）——判定行原文

`profile: arch (…)` / `# 审查结论：APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: false`

复审逐条确认：**BLOCKER-1 已真闭合**（致命集合唯一定义点 = §4 探测表；§4 引言 / §4.3 / §5 / AC-B4 / AC-B13 一致指向它；宽读法「任一项不可满足 ⇒ A 不可用」**全仓已无残留**；AC-B4 的负控与 §5「一个 run 只出现一次 `run_started`」一致 ⇒ AC-B4 / AC-B11 的字面互斥已消除）；**BLOCKER-2 已真闭合**（适配器路径**六处同形**：ADR-002 §3 / AC-B5 / ADR-011 §1 树（缩进已落到 `kernel/` 之下）/ ADR-011 职责表 / `compiler/README.md` / `compiler/kernel/README.md`；白名单 `compiler/kernel/backends/**` 覆盖 A、B 两个后端）。

复审仍留 3 条 SHOULD_FIX + 5 条 NITS（**引用精度与状态口径，不阻断合并**），已同批修完：

| # | 复审的发现 | 处置 |
|---|---|---|
| SHOULD-1 | **行号引用漂移未闭合**：上一轮只按 +1 修，但同批又插入 D28（正文实为 +2）⇒ ADR-001 的隔离契约 / 信封 / A / B / 人工夹具 / 选型正交 / S4 等引用全部偏 1–2；台账「逐条重解析、全部复核指向正确内容」的声明**不成立** | ✅ 修：以 HEAD 重新解析**每一处** `ADR-001:<行号>`（→ `:104` 信封 / `:105` 隔离 / `:117` E 行 / `:118` A 行 / `:119` B 行 / `:121` 人工夹具 / `:179` + `:183` 切片硬前置）与 `compiler/kernel/README.md:27-29`；并把 §4.1 里**内容已过期**的引文（patch `:118` 现文已是收紧版 ⇒ 原措辞只存于 ADR-001 的 **D27 行**）改指 D27 行；台账的声明改为**实测清单**而非结论 |
| SHOULD-2 | 上一轮 SHOULD-4 **部分闭合**：载体已补（patch §6 L4/L5 + §4 `model_retry`），但 ADR-002 §5 与「已知限制」仍断言该级**不存在** ⇒ **同篇对同一事实两种断言** | ✅ 修：两处改为「**已在本批补齐**（patch §6 L4 / L5）⇒ **载体已存在**，实现义务落 runtime」；台账「失败分流缺级」行同步改为已闭合并注明载体 |
| SHOULD-3 | 上一轮 SHOULD-2 残留：§8 的 ADR-011 行仍写 `compiler/kernel/backends/`（含 `host_opencode/`）⇒ 照字面实施只建 A 的实例 ⇒ **B 的适配层落在白名单外 ⇒ BLOCKER-2 的失败模式复发** | ✅ 修：§8 改为 `compiler/kernel/backends/<backend_id>/`（**A / B 各一实例**）；全仓 `host_opencode` 已**无残留**（`git grep` 无命中） |
| NITS | ①「致命集合**唯一定义在本表**」与 §4.3 / §5 又各写一遍 ⇒ 字面不成立 ② §4 引言把「探测不过」绑到 AC-B13（AC-B13 无此概念，其「结构性不可用」是**探测已过之后**）⇒ 空指 ③ 「## 8.」跳号（本篇无 §7）④ patch §6 新增级别按 L5→L4 排列与编号相反 ⑤ AC-B1 的事件清单非穷举（缺 `model_retry`） | ✅ 全修：① 措辞降为「致命集合**以本表为准**」；② 只留「§5 与 AC-B4」，并注明 AC-B13 属「探测已过之后」；③ 去掉「8.」并把引用改为「『同批原子同步清单』节」；④ 调为 L4 → L5；⑤ AC-B1 清单补 `model_retry` 并标「**穷举**，与 patch §4 事件表一一对应」 |

### 4.3 收口结论

- **Status**：`Draft` → **`Proposed`**（⚠️ **不是 `Accepted`**：S4 要求「至少一条 A 后端真实 run」作硬前置，该证据属 change `design-e2e-runtime` ⇒ 本篇不自证）。
- **审稿报告**：本文件（`.rddf/reviews/ADR-design-002-execution-backend.md`）。
- **关联 change**：`backlog: design-e2e-runtime`（**尚未立项** ⇒ 按 ADR-001 的未决项槽位占位；AC-B1…AC-B13 在其立项后由该 change 的 AC 编号承接）。
- **arch-done**：已写 `.rddf/state/.arch-handoff.json`（`adr_count=8`，门控「ADR ≥ 1」通过）⇒ **rdd-planner 的 canonical 前置已满足**。
  ⚠️ **一处更正（我先前说「handoff 记录 roadmap 路径 ⇒ guide 扫描器的假阴性自愈」——不成立）**：**v3 写入器不输出 `roadmap_path`**（该字段是 v1 契约、schema 仍列为可选，而消费方 `guide/scripts/scan-state.sh` 仍读它）⇒ 光靠 `SPEC_WORKFLOW_ROADMAP_PATH` **不够**。实测处置 = **在 handoff 上补写 `roadmap_path: ".rddf/roadmap.md"`**（schema 允许：非必填 + `additionalProperties: true` + 相对路径 pattern）⇒ 实测 `guide` 的推荐由假信号 **`rdd-builder`** 翻为 **`rdd-planner`**（reason =「arch-done 已完成 → 进入 planner 阶段」，confidence **high**）⇒ **增强层入口链正确**。（该字段写在 **state 文件**里、**不入 git**；`.rddf/state/` 已被 gitignore ⇒ 每次重建 handoff 都要补一次 ⇒ 已登记为 rdd-workflow 侧的兼容缺口。）
- **已用轮次**：metis 1 + oracle 1 + critic 1 + **复审 1**（architect 预算：oracle 1 / critic 1 / BLOCKER 后 1 次复审 ⇒ **未超**）。

## 五、已用轮次

- metis：**1 轮**（意图检查点先行，产出作材料）
- oracle：**1 轮**（判定 BLOCK ⇒ 3 BLOCKER 已闭，未触发复审轮）
- critic：**1 轮**（REJECT / `mergeable: no`）+ **1 次复审**（只验 BLOCKER 与 SHOULD 的闭合，**不重开设计**）

## 六、遗留与归属

| 项 | 归属 | 状态 |
|---|---|---|
| oracle 3 BLOCKER / 7 SHOULD / 6 NITS | architect（本篇） | ✅ 已闭（提交 `28d07ff` + `066aa04`） |
| **critic 2 BLOCKER / 7 SHOULD / NITS / 判据缺口** | architect（本篇） | ✅ 已闭（本轮提交）；**复审轮**只验闭合 |
| metis 的「两条演化前提」 | 另案（backlog：交付规格 ADR） | 登记 |
| A21 调用次数口径（计 session 不计 turn） | **planner** | 登记（`.rddf/improvements/design-e2e-flow.md`） |
| 读集 allowlist 真源 | runtime（change `design-e2e-runtime`） | 登记（AC-B3） |
| 失败分流缺「结构性后端不可用」级 | runtime | **已闭**：载体已在本批补齐（patch §6 L4/L5 + §4 `model_retry`）⇒ runtime 只需实现 |
| 会话内容对用户可见（泄漏面） | **用户确认** | 登记（待确认） |
| 插件/技能包交付规格 + schema 版本位 | 交付规格 ADR + ADR-004 | 登记（§4 演化前提） |
| ADR-004 / ADR-006 / ADR-007 | 各自另决 | 登记（§6、已知限制） |

## 七、2026-12-15 修订轮 —— P-2 判据载体改写（收口时誊写；本会话此时以 **builder** 角色执行用户 2026-12-15 口令「切 builder 继续，S4/S5 修」）

> 触发：实测宿主 opencode v2.4.1 ⇒ 旧载体（「宿主按会话禁工具」）的 P-2 判定**不可归因**（拒绝文案被治理面插件抢先）且同会话 `shell` 全部成功 ⇒ **可在越权仍可达时判绿**。用户 2026-12-15 裁决：**P-2 粒度 = 只管写不可达**（读侧不并入），**判据载体**改为「角色调用进程的文件系统视图内，越权目标不可写」。
> 审稿档位：`arch`（改动 = `docs/adr/**` ∪ `docs/architecture/**`）
> 审查对象：`docs/adr/ADR-design-002-execution-backend.md`（245 行）、`docs/adr/ADR-design-001-e2e-flow.md`、`docs/architecture/design-e2e-patch-protocol.md`

### 7.1 oracle 第 1 轮（REJECT）

判定行原文：`审查域=其他审查` / `判定: REJECT` / `mergeable: no`（4 BLOCKER B1–B4 + 6 HIGH H1–H6 + 1 低 L1）

| # | 发现 | 处置 |
|---|---|---|
| B1 | §4.4 负控把 `stat`/`read` 并入期望拒绝 ⇒ 与「粒度 = 只管写不可达」自相矛盾（仓库根 755 ⇒ 读成功 ⇒ 恒红） | ✅ 负控只留写 syscall：`creat(O_EXCL)`（`EEXIST` 不算通过）+ `open(O_WRONLY\|O_TRUNC)`；runner 侧断言 sentinel 内容哈希 / inode / mtime 未变 + 守卫根无新增；`stat`/`read` 移出期望拒绝列表（读了没拒**不判红**） |
| B2 | 「探针自报 euid 且须与宿主启动环境一致」+「euid == 宿主 uid ⇒ 不可判定」⇒ 字面自相矛盾且仍是自证式探测 | ✅ 改为 **runner 侧独立核验**（`/proc/<pid>/status` 或 spawn 记录，不采信 stdout）；`HOME`/`cwd` 只要求「隔离专用 + 不在守卫根内」；**探针须经角色调用的同一 spawn 路径**（禁旁路 `setpriv` 演示） |
| B3 | `patch-protocol.md:121` 未同批改 ⇒ 留下第二份口径；§8 清单漏行 | ✅ `:121` 补写侧载体指针 + 读侧开放项 + 「能力面 / 系统面正交」；§8 清单补行 |
| B4 | ADR-001 约束 4 的义务句悬空；「目标不放宽」与读侧无载体冲突；开放项无 owner | ✅ 约束 4 划「临时收窄声明」；「目标不放宽」→「**原则**不放宽 + 覆盖面按用户裁决收窄」；读侧开放项进「不裁决清单」⓪ + owner |
| H1–H6 | 守卫根未枚举 / 行号漂移（D29 插入 ⇒ `ADR-001:105` 漂 9 处）/ 三处残余旧口径 / 缺第三态 / 偏离表表头作用域 / 「前提」未标明未验证 | ✅ **§4.5 守卫根集合**；行号引用 → **稳定锚**（`ADR-001 约束 4（隔离必须可验证）` 等）；三处旧口径改注；**§4.6 第三态 `undecidable`**；表头改作用域；「前提」→「**残余风险**」（接受人 = 用户） |
| L1 | §4.4 与 AC-B6 ③ 措辞已现差（低 / 可选） | **未做**，登记下一批 |

### 7.2 oracle 复审（只验 BLOCKER 闭合）

判定行原文：`审查域=其他审查` / `判定: REJECT`（= 模板的 BLOCK）/ `mergeable: no`

逐条：**B1 闭合 / B3 闭合 / B4 闭合 / B2 未闭合**（`AC-B6 ④` 与 `ADR-001:74` D29 ① 仍留旧术语「环境自证…不一致」，与 §4.4 第 1 条矛盾；D29 ① 漏 `EROFS`）。
⇒ 已修：AC-B6 ④ 去掉该子句，改为引用「runner 侧 uid 独立核验不成立 ⇒ 不可判定 ⇒ 红」；D29 ① 改「身份独立核验 + 正控 + 负控；errno = `EACCES`/`EPERM`（只读挂载另接受 `EROFS`）」。残余「环境自证」计数 = **0**。
oracle 原话：「改完即可按『BLOCKER 已闭合』放行（无需再开一轮全面审查）」⇒ **oracle 阶段闭合**（预算：1 轮 + 1 复审，**已用尽**）。

### 7.3 critic 第 1 轮（REJECT）

`profile: arch` / `# 审查结论：REJECT` / `mergeable: no` / `scope_exceeded: false`（3 BLOCKER + 8 SHOULD_FIX + 4 NITS）

| # | 发现 | 处置 |
|---|---|---|
| critic-B1 | 台账第三态 `undecidable` 未贯穿（同一字段两份枚举 + 降级证据口径互斥） | ✅ patch 协议 `:77` `result` → `pass\|fail\|undecidable`；§4.6 枚举对齐；§5「`capability_probe` 的 fail 记录」→「`result ≠ pass` 记录（`fail` / `undecidable`）」；AC-B4 ① → `result ∈ {fail, undecidable}`；§8 清单 patch 协议行补 ④；已知限制补「`runner.py:52,63` 仍只发 `pass\|fail` ⇒ 需 runtime change」 |
| critic-B2 | roadmap **BL-19**（S4 门禁）仍指旧载体且 §8 未登记同步 | ✅ §8 新增 BL-19 行（owner = planner）；已知限制补「planner 同步前，S4 不得据 BL-19 判定『取证完成』」 |
| critic-B3 | 能力面义务（不挂工具）失去唯一判据却仍写成「准入覆盖面」；D29 未登记可验证性损失 | ✅ §4 引言 →「**可判**覆盖面 = 系统面写侧（P-2）；**能力面** = 适配器实现义务（§3 ④）**无判据** ⇒ 不构成准入项」；ADR-001 约束 4 / D29 ② 补「能力面是读侧唯一载体但**无判据**」+ owner 拆分；patch 协议 `:121` 同步；已知限制 ① 补「能力面有效性 = 实现义务，未经验证」 |
| SHOULD_FIX **S4**（用户 2026-12-15 点名修） | §3 适配义务表缺「建立隔离身份 / 视图」第⑦项 ⇒ 归属未定 | ✅ §3 增 **⑦**「为角色调用建立隔离身份 / 文件系统视图（经适配层或宿主入口）；runner 侧只做 uid 独立核验与判定」；§8 `compiler/kernel/README.md` 行同步 |
| SHOULD_FIX **S5**（用户 2026-12-15 点名修） | sentinel / 探针临时文件落点未定 ⇒ 与 ADR-001 约束 8（产物只落 `compiler/runs/<run_id>/`）冲突 | ✅ §4.4 注明 sentinel 与探针临时文件**只落 `compiler/runs/<run_id>/`**；§4.5 新增落点段：**禁止在 `docs/**` 或仓库根创建文件**；对仓库根 / 治理面新建负控用不存在目标路径的 `creat(O_EXCL)`；意外成功 ⇒ 该根判 `fail` + 立即 unlink + 记台账 |
| SHOULD_FIX **S1/S2/S3/S6/S7/S8** + NITS×4 | 措辞精度 / roadmap 无读侧条目 / 守卫根枚举留口 / 旧实现登记 / 「事前阻断」出处 | **未修**，登记下一批（见 §7.5） |

### 7.4 critic 复审（只验 BLOCKER 闭合 + 本轮新增 diff）

`profile: arch` / `# 审查结论：APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: false`

复审确认：**B1 闭合**（5 个落点：`:77` / `:149-152` / `:160` / `:201` / `:224`；实读 `runner.py:52,63` 确认旧实现登记属实）、**B2 闭合**（§8 BL-19 行 + 已知限制警告；`.rddf/roadmap.md:101` 仍写旧载体属实且 ADR 未越权改 roadmap）、**B3 闭合**（四个承载面：`:87` / `:79` ④ / ADR-001:74 D29 ② / ADR-001:106 + patch 协议 `:121`）；**本轮新增 diff（S4 / S5）不引入新 BLOCKER**。

非阻断建议（记入 §7.5）：① `:228`「不在 kernel」→「不在 `kernel/` 其余部分」；② `:87`「本篇的可判覆盖面」→「隔离契约的可判覆盖面」；③ `:243` 已知限制编号笔误（收口时已修）。
承接项：`.rddf/improvements/design-e2e-runtime.md:87,89` 的 R3 / R5 旧口径 → planner。

### 7.5 遗留（本批未修，登记交下一批）

| 项 | 归属 | 说明 |
|---|---|---|
| critic 第 1 轮 SHOULD_FIX **S1/S2/S3/S6/S7/S8** + NITS×4 + oracle **L1** | architect（下一批） | 措辞精度 / roadmap 无读侧条目（双 owner）/ 守卫根枚举「代表集合」出口 / `probe.py` 旧实现登记 / 「事前阻断」出处措辞 |
| critic 复审建议 ① `:228`「不在 kernel」；② `:87`「本篇的可判覆盖面」 | architect（下一批） | 非阻断措辞精度（本轮**未修**） |
| `.rddf/roadmap.md:101` BL-19 措辞同步 + 读侧开放项登记；`.rddf/improvements/design-e2e-runtime.md` R3 / R5 旧口径 | **planner** | 已登记 §8 清单；**同步前 S4 不得据 BL-19 判定取证完成** |
| `compiler/kernel/probe.py`（旧载体）+ `compiler/kernel/runner.py:52,63`（只发 `pass\|fail`）需 runtime change 重做；§8 其余同批同步（ADR-011 目录 / 职责表、`compiler/README.md`、`compiler/kernel/README.md`、patch 协议 §6 两级） | builder / architect（下一批） | ADR 已登记 |
| 本轮已修：`:243` 编号笔误（①②②③ → ①②③④）+ 两处 `ADR-001:179 / :183` 漂移引用 → 稳定锚 | 本轮收口 | ✅ |

### 7.6 收口

- `Status` 保持 **`Proposed`**（S4 = 至少一条 A 后端真实 run 未闭，BL-19 未完成）。
- 本轮收口由 **builder** 角色完成（用户 2026-12-15 口令「切 builder 继续，S4/S5 修」）。
- 本轮改动文件（3）：`docs/adr/ADR-design-002-execution-backend.md`、`docs/adr/ADR-design-001-e2e-flow.md`、`docs/architecture/design-e2e-patch-protocol.md`；守卫 `compiler.tests.test_predicate_source` 27 OK。
- 已用轮次（本轮）：oracle **2**（1 轮 + 1 复审，**用尽**）；critic **2**（1 轮 + 1 复审，**用尽**）—— 均未超预算（critic 上限 2 轮 / oracle 1 轮 + 1 复审）。
