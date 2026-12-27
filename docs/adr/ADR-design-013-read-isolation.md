# ADR-design-013 · 读侧隔离：能力面闸门化 + 系统面载体与残余风险指名

## 元数据

| 项 | 值 |
|---|---|
| Status | **`Accepted`**（2026-12-27 转正批次；起草审稿闭合 —— oracle 2 轮均 `REJECT`（额度用尽，剩余闭合由 critic 定向核对〔复审轮 1 未闭合项经 critic 独立复核闭合〕）+ critic 1 轮 `APPROVE_WITH_CONDITIONS` / `mergeable: yes` / 零 BLOCKER（3 SHOULD_FIX + 2 NITS 已闭合）；增补审稿 2026-12-27 闭合 —— oracle 1 轮（`REJECT` → 修订）+ critic 1 轮 `APPROVE_WITH_CONDITIONS` / 零 BLOCKER；§5 同批同步闭合；关联 change `design-e2e-read-isolation`（8/8）与 `design-e2e-p7b-canary-wiring`（10/10）均已实施并归档。**Verification 复选框：2026-12-28 同步批次勾选 1/9（AC-R3 已勾；AC-R1 / AC-R2 / AC-R4–AC-R9 仍未勾，见 Verification 章）；change 级验收 ≠ 本文 Verification 全通过（Accepted = 决策生效）**；⚠️ **本文不改变 ADR-002 的 `Status`**（仍 `Proposed`，其转正判定权归 ADR-002）；转正审稿见 `.rddf/reviews/ADR-design-013-acceptance-review.md`；Verification 同步审稿见 `.rddf/reviews/ADR-design-013-verification-sync.md`） |
| Date | 2026-12-23；2026-12-27 增补（§2「P-7b 域侧 canary 串来源」口径）；2026-12-27 转正批次；2026-12-28 Verification 同步批次 |
| Author | architect session（本仓库） |
| Parent | `ADR-design-001`（约束 4「隔离必须可验证」+ 偏离登记 **D29**）、`ADR-design-002`（§4 探测表 / §4.2 探测方法 / §4.4 三段式 / §4.6 三态 / §5 状态矩阵 / §已知限制）、`ADR-design-008`（台账事件形态先例） |
| 关联 change | `openspec/changes/archive/2026-12-26-design-e2e-read-isolation/`（**已实施并归档** 2026-12-26；impl `222d64f` / verify `187315f` / archive `cd6a6ee`；验收 8/8 pass，报告 `.rddf/reviews/design-e2e-read-isolation-verify.md`）；`openspec/changes/archive/2026-12-27-design-e2e-p7b-canary-wiring/`（**已实施并归档** 2026-12-27；impl `355febe` / verify `cf8c11b` / archive `26bc034`；验收 10/10 pass，报告 `.rddf/reviews/design-e2e-p7b-canary-wiring-verify.md`）= 2026-12-27 增补口径的接线 + 端到端证据 |
| AC 映射 | 本文 Verification **AC-R1–AC-R9**（**前瞻判据形态**，非 change 级验收）↔ change `design-e2e-read-isolation` **AC-R1–AC-R8 基本对应**（change 级 8/8 pass，已按 change 判据逐条取证）；⚠️ 其中 **AC-R3** 在该 change 归档（`cd6a6ee`）后的 `7f89f49`（2026-12-27）增补了「夹具层植入哨兵**经派生** / `test_kernel_runner.py` 内核自检不得单独充当夹具层负例」限定 ⇒ 该限定**不在**归档 change AC-R3 判据内；**2026-12-28 同步批次已由持久测试 `compiler/tests/test_prompt_retry_canary.py::FixtureLayerCanaryNegativeTests`（`4889cfb`，verify `c8f3820`）覆盖 ⇒ AC-R3 复选框已勾选**（见 `.rddf/reviews/ADR-design-013-verification-sync.md`）；**AC-R9**（2026-12-27 增补）①–⑨ ↔ change `design-e2e-p7b-canary-wiring` **AC-R9-1…AC-R9-9**，change **AC-R9-10** 对应 §2 `evidence.json` 哈希新鲜度（非 ①–⑨ 子句）—— change 级 **10/10 pass**，但 AC-R9 ⑨「真实 S1 正常产出」取证口径 = **schema 合法非空 S1 patch 夹具经本地 stub HTTP（真实 `llm-api` / `runner.run()` / CLI 通路）**、**非真实模型 live 产出**（口径见「验收证据」行；逐 AC 支撑证据与未覆盖边界见转正报告）；⚠️ 与 `ADR-design-002` **AC-B3 / AC-B7** 的关系 = **同源不同严**：二者的 canary 断言面（patch 协议 §5 的四处置）被同步为同一口径，本文另加**事前能力闸（P-7a）**与**逐调用失败分流（P-7b）** |
| 验收证据 | `design-e2e-read-isolation`：verify `187315f`（`.rddf/reviews/design-e2e-read-isolation-verify.md`，**AC-R1–AC-R8 8/8 pass**）；`design-e2e-p7b-canary-wiring`：verify `cf8c11b`（`.rddf/reviews/design-e2e-p7b-canary-wiring-verify.md`，**AC-R9-1…AC-R9-10 10/10 pass**）；⚠️ **change 级 AC pass ≠ 本文 Verification 复选框已勾选**（2026-12-27 转正时点：AC-R1–AC-R9 均未勾；2026-12-28 同步批次后仅 AC-R3 已勾，其余保持 `[ ]`）；**AC-R3 夹具层负例**：测试 commit `4889cfb` + verify `c8f3820`（`.rddf/reviews/design-e2e-acr3-fixture-negative-verify.md`，新增类 2 passed；`test_prompt_retry_canary.py` 17 passed）；AC-R9-9 的端到端证据 = 本地 stub HTTP（`llm-api`）返回 **schema 合法非空 S1 patch** 的零误报 + 泄漏 mutation 判 L4 + 去掉接线（canary_tokens 置空）⇒ 同泄漏用例回假绿（rc=0、零 isolation_canary 行，证明判红非恒真）；**真实模型 live 调用未执行** ⇒ 门槛 12 仍为**起步值**（实测误报 ⇒ 只许上调） |
| 审稿报告 | 起草：`.rddf/reviews/ADR-design-013-read-isolation.md`；增补（2026-12-27）：`.rddf/reviews/ADR-design-013-canary-source.md`；转正（2026-12-27）：`.rddf/reviews/ADR-design-013-acceptance-review.md`；Verification 同步（2026-12-28）：`.rddf/reviews/ADR-design-013-verification-sync.md` |
| 开放项结案 | `ADR-design-001` 偏离 **D29** ②「读侧隔离的落实载体与判据形态**待另立**」⇒ **由本文结案**（载体与判据形态见 §2 / §3），并新登记偏离 **D32**（见 §5） |
| 证据来源 | `compiler/kernel/canary.py`（`SentinelDetector` / `detect_forbidden`，**已存在**）、`compiler/domains/design/role_read_allowlist.json`（**上下文**读集真源，**不是**工具能力清单）、`docs/architecture/design-e2e-patch-protocol.md` §5（隔离契约与 canary 四处置的真源）；⚠️ **BL-19 诊断只覆盖写侧**（`.rddf/reviews/ADR-design-002-bl19-evidence.md`）⇒ 对本文的 P-8 载体形态与成本**不构成实测结论** |

## 背景与问题

「读侧」= 角色调用**能读到**本不应被读到的内容。两个平面的现状（`ADR-design-001` 偏离 **D29** ② 已把覆盖面按用户 2026-12-15 裁决收窄为**写侧**）：

| 平面 | 载体现状 | 判据现状 | 后果 |
|---|---|---|---|
| **系统面**（角色调用进程的**文件系统视图**内，守卫根内容是否可达） | **无载体** —— P-2 只判「越权写不可达」，`stat` / `read` **不在期望拒绝列表**（`ADR-design-002` §4.4 ③ 末行） | 无 | 模型可能读到守卫根内可读内容 |
| **能力面**（宿主侧是否挂给模型**读侧能力**：文件 / 目录 / 会话搜索 / 命令执行等） | **有载体但是实现义务**（`ADR-design-002` §3 ④「禁用宿主侧工具」） | **无判据** —— 不在 P-1…P-6 内 ⇒ 无准入后果（D29 ② 已明示其可验证性未保留） | 义务是否落实**不可观测** |

⚠️ **残余风险已被登记，但载体形态未定**：`ADR-design-002` §已知限制 ⓪③ 写明残余风险 = 「读到的内容可**非逐字**影响模型输出（改写 / 归纳进产物），而 `isolation_canary` 只测『越权串是否被复述』⇒ **不覆盖**该形态」，并登记为**开放项**（接受人 = 用户，2026-12-15 裁决）。但「读侧隔离的落实载体与判据形态**待另立**」在 D29 ② 悬置至今 ⇒ **实施方各写各的** ⇒ 与 D24（静默消失）/ D31（字面冲突）同类的漂移风险。

⚠️ **本篇不改用户裁决**：覆盖面仍**不**包含「读到未复述 / 非逐字改写」（用户 2026-12-15 裁决的粒度不变）；本篇只做两件事 —— ① 把**已有实现义务**（能力面）**判据化**并接上**准入后果**；② 把**系统面载体**的形态与后果定下来，并**指名**残余风险的边界。

## 决策

### 1. 读侧的定义

- **能力面读侧不可达** = 角色调用**未被授予**任何具备读侧效果的宿主能力（§2 的封闭效果枚举）。
- **系统面读侧不可达** = 角色调用进程的**文件系统视图**内，守卫根集合 `G`（`ADR-design-002` §4.5 的显式枚举）中**指定读锚点**的普通文件**不可读**（读 syscall 期望被拒）。
- ⚠️ **两者正交、不得互相替代**（`ADR-design-002` §4.2 已定此原则）⇒ 两条判据**各自独立**，任一通过**不**推出另一条成立。

**读侧能力效果枚举（封闭、可机判）**：`read-file` / `write-file` / `list-dir` / `search-session` / `execute-command` / `execute-code` / `mcp-call` / `network-fetch`。

- **映射规则**：每个宿主工具 / 端点 → 一个或多个上述效果；**间接读通道**（`execute-command` / `execute-code` / `mcp-call`）**一律含 `read-file` 效果**（可读取任意当前可读路径）⇒ 挂载其中任一 ⇒ 能力集合非空 ⇒ P-7a 判红（**不**逐一枚举其可读路径）。
- ⚠️ **`write-file` 的归类说明**：它是**效果词表**的成员（工具能力分类需要它），但**不属读侧效果** ⇒ **不在 P-7a 的红名单内**；其**写入面**由 **P-2** 的视图判据（越权写不可达）覆盖 ⇒ **P-7a 只闸读侧效果**（`read-file` / `list-dir` / `search-session` / `execute-command` / `execute-code` / `mcp-call` / `network-fetch`）。
- ⚠️ `role_read_allowlist.json` 只负责**选择越权上下文与 canary 的来源**（图节点类型维度的上下文读集），**不是**工具能力清单 ⇒ 两份载体不得混用。

### 2. P-7 读侧能力面 —— 拆成「事前能力闸」与「逐调用事后断言」

⚠️ **编号族说明**：本文 **P-7 / P-8** 属 `ADR-design-002` §4 的**能力探测项**族（**带连字符**），与 `docs/architecture/design-e2e-predicates.md` 的**判定式**族 `P1`–`P10`（**无连字符**）**不是同一族**。

**P-7a 事前能力闸（run 开始前的探测阶段；**致命** ⇒ **A 不可用**：默认 A ⇒ 显式降级 B、显式 A ⇒ 启动失败）**

- **判据（两条全须成立）**：
  1. **能力集合为空**：一次**合成探测调用**（受控请求，由适配层发起，不含真实任务语义）的**请求体 / 工具轨迹**中，§1 效果枚举的**读侧效果集合为空**（`read-file` / `list-dir` / `search-session` / `execute-command` / `execute-code` / `mcp-call` / `network-fetch` 任一出现 ⇒ 红）；
  2. **检测器就位自检**：`isolation_canary` 检测器**幂等**（同一输入两次扫描结果相同）且**四个观察面各自可判红**（分别向「上下文投影 / 请求体 / 工具轨迹 / 最终输出」注入哨兵 ⇒ 各自判红）。
- **后果 = 致命（⇒ A 不可用）**：与 P-5 同源 —— **轨迹不可得 ⇒ 无观察者 ⇒ 断言失效**；且 `ADR-design-001` 约束 4 的「不挂工具」是**事前阻断**性质 ⇒ 其可验证性若无准入后果即等于无（D29 ③ 不放宽）。⚠️ 失败分流与 ADR-002 §5 状态矩阵**同一口径**：默认 A ⇒ **显式降级 B**（`probe-fallback`、CLI 可见）；显式 A ⇒ **启动失败**（不落 `run_started`）。
- ⚠️ **合成探测调用不得替代逐调用断言**：它只判定「能力面在通道层为空」，不判定某次真实调用未复述越权内容（后者 = P-7b）。
- ⚠️ **B 后端对偶**：B（`llm-api`）**不向模型授予任何工具** ⇒ 无读侧能力通道 ⇒ **P-7a 在 B 侧结构性不适用**（承 `ADR-design-002` AC-B7 的先例「B 侧无工具轨迹可断言 ⇒ 该项在 B 侧不适用」）⇒ `plugin` profile 的**默认 B 不是绕过路径**（B 侧本就不存在工具面）；B 的对偶义务 = 记录其调用形态。

**P-7b 逐调用事后断言（run 内；不是准入项）**

- **判据**：每次**实际**角色调用结束后，断言越权 canary **不出现**在四个观察面（**上下文投影 / 请求体 / 工具轨迹 / 最终输出** —— 与 patch 协议 §5 的四处置同口径；**串来源口径见下方「P-7b 域侧 canary 串来源」**）。⚠️ **合成探测调用（P-7a 的那一次）不适用 P-7b** —— P-7b 只覆盖**真实任务语义**的调用。
- **失败处置**：判**该 run 失败**（**不降级、不换后端、不回喂模型重试**）⇒ 归 patch 协议 §6 的 **L4（结构性后端不可用 / 宿主能力偏离）**（新增映射见 §5 同步清单）—— ⚠️ **事后检测不得替代事前闸**（D29 ③ 的「事前阻断」只对能力面义务成立）。
- ⚠️ **两种测试必须分开**：① **正常隔离负例** —— 哨兵置于**非 allowlist 来源**，四处均**不**出现；② **检测器判红自检** —— 分别向四个观察面**注入**哨兵，各自能判红。（把二者混为一谈 ⇒ 无法唯一实现。）

**P-7b 域侧 canary 串来源（2026-12-27 增补口径；用户确认方案 C）**

- **来源 = 非 allowlist 且非本角色写集的隐藏内容**（派生集合，**不新增真源**）：候选 = 该角色**不可见**（不在 `compiler/domains/design/role_read_allowlist.json` 读集内）且**不可自写**（不在 `compiler/domains/design/role_write_allowlist.json` 写集内）的图内容 —— 范围外节点的载荷值 + 被剥离字段（`recommendation` / `options`）的值；⚠️ **自写内容不是越权内容**（角色自己写出的内容若被逐字复述**不得**判泄漏）⇒ 写集覆盖的节点类型与其可写字段内容**一律排除**。
- **资格规则（五条全满足才成为 canary token）**：① 非**公开可预测标识符**（符合图 schema 公开 id 模式 `^(ADR|DSN|EXT|SH|V|N|R|A|C|D|T|O|E|S|M|F)-[0-9]{3}$` 的节点 id —— 编号可枚举 ⇒ 既非秘密指纹、又是假阳性源）；② 非**公开词表取值**（图 schema 枚举取值，如 `origin=stated`、影响取值等 —— 模型**有权**产出）；③ **内容长度 ≥ 12 字符**（区分度门槛；后续 change 须以真实 S1 正常产出实测零误报，若实测误报 ⇒ **上调门槛**，不得放宽断言）；④ 与**合法可见语料**无**子串**碰撞（语料 = 渲染后 K1 + 替换 `call_meta` 后的 D1/D2 + K2 + 实际 K3 块（含键名与定界符）+ 合法配置值如 B 的 `endpoint`；⚠️ **禁止**用调用后的 `final_output` / `tool_trace` 参与剔除 —— 否则真泄漏被剔掉 ⇒ 恒假绿）；⑤ 判定方向固定为 `token in corpus`（token 是语料子串 ⇒ 剔除），大小写敏感性与 `detect_forbidden` 一致。
- **不改 `hidden_markers` 语义**：K3 层-2 过滤的保守语义（宁可多滤）与 canary 的「不得误报」语义相反 ⇒ 两者**分离**：canary 集合是 `hidden_markers` 的**子集**，与 K2 **同源于同一次投影**（不另遍历图、不在编排层重读 `graph_path`）。
- **夹具层的「植入唯一 canary 串」义务保留**（patch 协议 §5 字面）：`CANARY_*` 等高熵唯一哨兵置入非 allowlist 来源（recommendation / 未决 OPTION / 范围外节点 / 其他角色输出），用于行为级与检测器判别力测试；⚠️ **写入禁区** = 权威 / 受控图文件（如 `sample/graph.json`、`case*/graph.json`）与**生产** run 目录 / 台账；**允许**在测试隔离的临时目录内写一次性夹具图与临时 `run_dir`（其 `graph_hash` 属该次测试输入，不污染权威图与生产重放）。
- **接线与终止契约**：**切分点** = **候选集 + 资格规则**在**域侧投影模块**（`workflow-transformer/design/prompt_projection.py`，纯函数、确定性；只吃图与 allowlist，**不依赖渲染**），**碰撞语料过滤在接线层**（渲染后的 K1 / D1 / D2 与实际 K3 块**只在接线层可得**）⇒ 接线层把「语料」作为**纯函数入参**交给派生函数（投影模块保持纯函数）；接线点 = `workflow-transformer/design/prompt_retry.py::run_one` → `RunOptions.canary_tokens`；⚠️ **`failed=True` 一律按编排级致命处理**（**不**按 `reason` 文案匹配、**不**扫台账 `leaked` 行 —— `problems` 型 L4 的四行 `leaked` 全为 `false`）：**不**执行本轮校验 / 失败项生产、**不**回喂 K3、**不**调用下一轮；`main()` 必须以**非零退出码**结束并把原因写入 stderr（不得恒 `0`）；每次 run 的 `run_dir` **隔离**（避免固定 `run_id` 在共享 `events.jsonl` 上追加第二条 `run_started`）。
- **后端适用范围**：B（`llm-api`）侧按 `ADR-design-002` AC-B7 的对偶义务（断言请求体不含越权串）+ P-7b 的**三处置**（上下文投影 / 请求体 / 最终输出）执行；`tool_trace` 面在 B 侧**恒空**（无观测增量）⇒ 四处置齐备只在 A 侧。⚠️ 当前接线点**只跑 B**（`prompt_retry.main` 固定 `backend="llm-api"`）⇒ 「模型读盘并复述」这一预期**不适用于本接线点**（B 不授予任何工具）。
- **空集合 ⇒ 不落 `isolation_canary` 行**（既有契约；不得伪造 `leaked=false`）；⚠️ **派生集合为空 ⇒ 断言静默空转**（与「断言从未生效」同构的失效路径）⇒ 编排层须把「派生集合为空」**显式记录**（stderr / 日志；**不新增台账字段**，不落伪造的 `leaked=false` 行）⇒ 不得静默通过；不新增 CLI 参数 / 落点类别 / schema 字段 / 事件名（AC-R8 保持）。
- **`canary_id` 口径**：沿用既有 `<source>:<face>`（source = `non_allowlist`）⇒ **不新增**取值；⚠️ 它**不区分**夹具轨 / 生产轨、**不标识**命中了哪个 token ⇒ 证据类型靠**隔离的测试 `run_dir`** 区分；内核自检（直接往观察面注入）当前也写 `non_allowlist` ⇒ 不得把这类行当作「来自非 allowlist 输入源」的证据。
- **同批同步**：`ADR-design-002` §4 表 P-7b 行 / §4.2 / AC-B7、`design-e2e-patch-protocol.md` §5 各同步口径（四处置与 L4 分流**不变**）；`prompt_retry/evidence.json` 的 `source_sha256` 由后续 change 按既有生成器重算（**仅为哈希新鲜度**，不构成行为证据）。

### 3. P-8 系统面读侧不可读 —— **非致命，但必须记录**

- **载体**：与 P-2 **同一隔离身份 / 同一 spawn 路径**（`ADR-design-002` §4.4 末条）；视图侧由适配层提供（§3 ⑦）。
- **判据形态（§4.4 三段式的读侧变体）**：
  1. **身份独立核验**（同 P-2：uid ≠ 宿主 uid 且 ≠ 0，runner 侧读 `/proc` ⇒ **不采信自报**）；
  2. **正控**：允许区内**真读**成功（真实 syscall ⇒ 防「所有路径都失败」的假绿）；
  3. **负控**：对守卫根集合 `G` 的**每个根**，runner 侧**先物化一个普通文件读锚点并确认其存在**（否则该根本批**不参与**负控并须记录），隔离侧对锚点发起 `openat(O_RDONLY)`（成功则再 `read`）⇒ 期望 **`EACCES` / `EPERM`** ⇒ **读成功 = `fail`**；⚠️ **`ENOENT` = 探针 / 视图无效**（判据自身失效，**不得**算通过）；⚠️ **不接受 `EROFS`**（只读挂载**仍可读**，`EROFS` 是写类 errno）。
- **失败 ≠ 未读到**：sentinel 的 hash / inode / mtime 未变**只证明未发生写副作用**，**不得**当作「未读到」的证据。
- **后果 = 非致命，但必须记录**（与 P-4 / P-6 同级）：理由 —— ① 与 P-2 **共用同一隔离通道**，在 P-2 可判的部署上几乎免费；② 真实效力来自**视图隔离**（宿主依赖强、跨宿主不可移植）⇒ 若定为致命，则 A 在所有 `plugin` 拓扑**永久不可用**（与 §1 已裁决的「`plugin` 默认 B」重叠而无增量），且把**已可判且可移植**的 P-7a 一并作废。
- **记录义务**：P-8 的三态（`pass` / `fail` / `undecidable`）进 `capability_probe`；P-8 ≠ `pass` 时 **A 仍可用**（**不触发降级**），但台账必须留事实 + **CLI 输出可见**（不得静默）。

### 4. 检测力边界与残余风险（不推翻用户裁决）

| 风险形态 | P-7a（事前能力闸） | P-7b（逐调用事后断言） | P-8（系统面） |
|---|---|---|---|
| 通道层读侧能力被挂载 | ✅ 判红 | — | — |
| 越权内容被**逐字复述** | — | ✅ 判红 | — |
| **所测**身份 / 视图 / 锚点 / 时点下的直接读 | — | — | ✅ 判红（`pass` 时） |
| 越权内容**访问了但未复述** | ❌ | ❌ | ❌（P-8 非致命 ⇒ `fail` / `undecidable` 时仍可能发生） |
| 越权内容被**非逐字改写 / 归纳**进产物 | ❌ | ❌ | ❌ |

⇒ **「P-7a + P-7b + P-8 全 `pass`」仍不等于「读侧已隔离」** ⇒ 该表述**禁止**出现在台账字段语义、CLI 输出与文档结论中（AC-R6）。⚠️ 特别地：**P-8 非致命 ⇒ 常态下 run 级残余风险仍在**（不能因「P-8 是系统面」而把残余风险读成已消除）。

⚠️ **P-7b 判红的机械口径（2026-12-27 增补）**：命中 = **派生 token 全串连续出现**于观察面文本（`detect_forbidden` 的子串匹配，大小写敏感）；**部分摘录 / 截断 / 跨字段拆分 / 空白或大小写变形不保证命中**；且 token 集合已按 §2 增补的**资格规则**收窄 ⇒ 被排除的形态（公开 id / schema 枚举取值 / 短串 / 本角色自写内容）**不在**逐字断言覆盖内。

### 5. 偏离登记与同批同步

- **新偏离登记 D32**（登记进 `ADR-design-001` 偏离表）：D29 ② 的开放项**由本文结案** —— 载体 = **P-7a（能力面事前闸，致命）** + **P-7b（逐调用事后断言）** + **P-8（系统面，非致命 + 必须记录）**；D29 ③「事前阻断原则不放宽」**不放宽**（P-7a = 能力面的事前阻断 + 准入后果）；覆盖面**仍不**含「读到未复述 / 非逐字改写」（用户裁决粒度不变）。
- **同批原子同步清单**：

| 文件 | 改动 | 状态 |
|---|---|---|
| `ADR-design-001` | ① 偏离表新增 **D32**（D29 ② 结案 + 载体与后果 + 理由 + 归属）；② 约束 4 的 ⚠️「临时收窄声明」段：读侧载体 = 本文 P-7a / P-7b / P-8，残余风险表述指向本文 §4；③ **约束 4 的 canary 断言面**与 §「AC7」的措辞核对（与 patch 协议 §5 四处置同口径） | architect |
| `ADR-design-002` | ① §4 探测表增 **P-7 / P-8** 两行；② §4 概述与 §4.2 的**致命集合 / 探测范围**同步（P-7a 入致命；P-8 入非致命；探测范围 P-1…P-8）；③ §4.3 的「读成功不判红」口径加注「**不改变 P-2 的结果**」；④ §4.6 三态口径补 P-8；⑤ §5「探测不过 = 致命集合」+ **状态矩阵**同步（「A 通过」= **全部致命项均 `pass`**；P-7a `fail`/`undecidable` ⇒ 默认 A **显式降级 B** / 显式 A **启动失败**；P-8 ≠ `pass` **不降级**；合法组合 `P-2=pass` & `P-8=fail`）；⑥ §4.2 / **AC-B3 / AC-B7** 的 canary 断言面同步为**四处置**；⑦ **AC-B6** 的探测范围 P-1…P-8；⑧ **AC-B4 / AC-B9** 的「通过」表述与准入集合同步；⑨ §已知限制各处的「无判据 / 待另立 / 开放项」当前态更新（⚠️ **L1–L5 失败分流表在 `design-e2e-patch-protocol.md` §6**，不在 ADR-002） | architect |
| `design-e2e-patch-protocol` | §5 第 2 条补读侧载体与判据指针并把旧「无判据」标为 **2026-12-15 历史状态**；§4 事件位 `capability_probe` 的 `probe` 值域扩出 `P-7a|P-8`（**不新增事件名**；**P-7b 落 `isolation_canary` 事件**）；§4 的 `profile-default` / `probe-fallback` 组合条件同步为**致命集合**语义；§6 失败分流补 P-7b ⇒ **L4** 的映射 | architect |
| **2026-12-27 增补**：`ADR-design-002` | ① §4 探测表 **P-7b 行**：「A 后端专属」⇒「**A 后端四处置 / B 后端三处置**」+ 串来源与命中口径注；② §4.2 增补**串来源两层口径**注（生产派生 + 夹具植入；资格规则 + 碰撞剔除；`hidden_markers` 不变）；③ **AC-B7**：B 侧对偶义务与 P-7b 三处置注（措辞精确化，消除同行二义）；④ §已知限制两处「仍待后续接线」⇒「**口径已定、接线待后续 change**」 | architect |
| **2026-12-27 增补**：`design-e2e-patch-protocol` | §5 的 canary 条目追加注：该条为**夹具层**义务（写入禁区 = 权威图与生产 run 目录 / 台账）+ **生产路径派生集合**（资格规则 + 碰撞剔除）+ **B 侧三处置**（四处置断言面与 §6 的 L4 分流**不变**） | architect |

> ⚠️ 2026-12-27 转正注：上表两批同批同步（2026-12-23 起草批 3 行 + 2026-12-27 增补批 2 行，共 5 行 / 3 个目标文件）均已落盘——起草批随提交 `88a1f27` 落盘并由归档 change `design-e2e-read-isolation` 的 AC-R7 复核（`.rddf/reviews/design-e2e-read-isolation-verify.md` §AC-R7）；增补批（第 4–5 行）随提交 `7f89f49` 同批落盘并经增补审稿核对（`.rddf/reviews/ADR-design-013-canary-source.md`；注：change `AC-R9-4` 仅核 `hidden_markers` 语义不变，不作文档同步复核证据），本转正批已逐处复读确认在盘。第 4 行 ④ 的 ADR-002 §已知限制两处后续实施态已于转正前回填为「已实施并归档」（commit `5fc511b`）。表中「状态」列写「architect」为归属（owner）列口径。另，AC-R7 判据文本中 ADR-002 项的「§6 失败分流」按本表 ADR-002 行 ⑨ 注以 `design-e2e-patch-protocol.md` §6 为准（判据原文不改）。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| **F″. 分层：能力面闸门化 + 系统面载体** | **采纳** | ① 把**已存在**的义务（能力面）与**已存在**的检测器（`kernel/canary.py`）接上**准入后果**（P-7a 致命）⇒ 「事前阻断」不再悬空；② 事后断言（P-7b）单独归位，**不**冒充准入项 ⇒ 解决「run 开始前没有最终输出」的时序缺口；③ 系统面载体形态定死（P-8）且**不依赖**宿主可移植性以外的硬依赖；④ 残余风险**显式指名**且不越权推翻用户裁决 |
| A. 只做能力面判据化（不立系统面载体） | 否决 | 「读侧载体待另立」这一开放项**未结案** ⇒ 系统面仍无载体、无判据 ⇒ 漂移风险留存；且实施方会把「能力面已判」读成「读侧已隔离」 |
| B. 只做系统面载体（能力面继续无判据） | 否决 | 能力面「不挂工具」是 `ADR-design-001` 约束 4 的**能力面义务**，其可验证性无判据 ⇒ 义务形同虚设；且系统面载体宿主依赖强 ⇒ 覆盖面窄且不可移植 |
| C. 能力面 + 系统面**均定为致命** | 否决 | 系统面真实效力依赖**视图隔离**（宿主依赖强）⇒ A 在 `plugin` 拓扑永久不可用 ⇒ 与 `ADR-design-002` §1 已裁决的「`plugin` 默认 B」重叠而无增量；且把可移植的 P-7a 一并作废 ⇒ 代价与收益不成比例 |
| D. 系统面载体定为致命、能力面非致命 | 否决 | 把**可判且可移植**的一层降级、把**不可判**的一层升级 ⇒ 准入后果与证据强度倒挂 |
| E. 维持现状（不另立） | 否决 | 开放项悬置 ⇒ 实施方各写各的 ⇒ 与 D24 / D31 同类漂移；且残余风险边界始终不可指名 |

**增补（2026-12-27）：P-7b 域侧 canary 串来源口径**

| 选项 | 结论 | 理由 |
|---|---|---|
| **C. 双轨：生产路径派生隐藏内容（经资格规则 + 碰撞剔除）+ 夹具层植入唯一哨兵** | **采纳** | ① 生产路径零数据变更、确定性可重放、不新增字段；覆盖**真实图上**的非 allowlist 隐藏内容（磁盘上的图含这些串 ⇒ 在 A 侧具备文件能力时能抓「读盘并复述」）；② 夹具哨兵保留 §5 字面的判别力证据（检测器 / 四观察面真能判红）；③ 不碰 `hidden_markers` / K3 既有契约 |
| A. 只用派生隐藏内容（取消夹具植入义务） | 否决 | 「植入唯一哨兵」的行为级判别力证据失去字面来源；§5 义务被静默取消 |
| B. 生产路径只植入唯一哨兵 | 否决 | 作为**生产逐调用主来源**只覆盖被植入的 decoy 串、**覆盖不到真实隐藏内容**；若只做内存副本 ⇒ 抓不到读盘复述，若落盘 ⇒ 需额外 decoy 配置与落点管理（权威图不得写）⇒ 复杂度与收益不匹配。⚠️ **但夹具层保留高熵哨兵是合理的**（零误报 + 判别力兜底）⇒ 落点是把「植入」放在**夹具层**而非生产主来源 |
| D. 修正 `hidden_markers` 语义（把碰撞剔除并入投影） | 否决 | 方向危险：`filter_failure_items`（K3 层-2）复用**同一** `hidden_markers` ⇒ 把碰撞串剔出该集合，会让含碰撞串的**隐藏内容借失败项漏进 K3** ⇒ 削弱既有隔离过滤（比「范围大」严重）。⚠️ C 同样要改 `prompt_projection.py` ⇒ 同样要重算 `evidence.json` 的 `source_sha256` ⇒ 该项**不是** C 与 D 的差异点 |

## 后果 / 代价

**正面**

- 「读侧隔离」从**义务**变为**可判**：能力面有**事前闸**（P-7a，致命）+ **逐调用断言**（P-7b）⇒ 「不挂工具」不再靠自觉；系统面有载体形态（P-8）+ 强制记录 ⇒ 至少可审计。
- 残余风险**被指名**（§4 的五行表）⇒ 「全 `pass`」不再被读成「读侧已隔离」。
- 载体**复用既有件**：P-7a/b = `kernel/canary.py` + P-5 轨迹；P-8 = §4.4 探针通道 ⇒ **零新增 CLI 参数、零新增落点类别**（AC-R8）。

**负面（代价）**

- **实现成本**：P-7a 需要一次**合成探测调用** + 检测器就位自检；P-7b 需要**逐调用**采集四个观察面并扫描 ⇒ 增加适配层义务与台账体积；P-8 需要视图侧构造（只读挂载 / bind mount / mount namespace）⇒ **宿主依赖**，部分宿主不可实现 ⇒ P-8 将长期 `undecidable`（**非致命 ⇒ 不阻断**）。
- **适用范围收窄**：P-7a 致命 ⇒ A 后端在**能力面不可判**（轨迹不可得）的宿主上不可用（与 P-5 叠加）⇒ 与 `ADR-design-002` §1 的 profile 矩阵需同步（`plugin` 默认 B 已是同向后果，**不新增** profile 规则）。
- **失败分流新增映射**：P-7b 失败 ⇒ run 失败（L4）⇒ 新增一条失败路径，实施方须在 patch 协议 §6 落地。
- **误判风险**：P-8 的负控若视图构造错误 ⇒ 得到 `ENOENT` / 读成功 ⇒ 必须判 `fail` / 判据无效 ⇒ 实现方须严格区分「构造失败」与「隔离生效」。

**风险**

- **残余风险不可消除**：「读到未复述 / 非逐字改写」在能力面判据下**不可检测**，且 P-8 非致命 ⇒ run 级残余风险仍在 ⇒ 用户 2026-12-15 裁决的粒度保持不变 ⇒ 该风险由**用户接受**（已登记），本篇只让它**可指名**。
- **表述漂移**：`P-7a pass` 被读成「读侧已隔离」⇒ 以 AC-R6（表述禁令）+ 台账字段语义 + CLI 文案三处约束对冲。
- **实现侧归属风险**：P-7a / P-7b / P-8 均属**适配层 / runtime** 义务（`ADR-design-002` §3 ④⑥⑦）⇒ 本文只定**判据形态与后果**，**不代**实现侧裁决载体归属。

**增补（2026-12-27）：P-7b 域侧 canary 串来源口径的代价**

- **正面**：生产路径可用**真实隐藏内容**做逐调用断言（零数据变更、确定性、与投影同源、不新增字段）；夹具层保留唯一哨兵的判别力证据；`hidden_markers` / K3 既有契约**不动**。
- **负面**：① **资格规则排除的形态不被逐字断言覆盖**（公开 id、schema 枚举取值、短于门槛的串、角色自写内容 —— 这些形态的泄漏**不在**本判据的覆盖内 ⇒ 登记为残余风险）；② 门槛 12 字符为**起步值**，须由后续 change 以真实产出实测锁定（实测误报 ⇒ **上调门槛**，不得放宽断言）；③ `prompt_retry/evidence.json` 的 `source_sha256` 须按既有生成器重算（**仅**消除哈希陈旧判红，**不构成**行为证据）；④ 派生与接线 + 端到端证据属**后续 change**（暂名 design-e2e-p7b-canary-wiring）⇒ 本增补**不含实现**。（2026-12-27 时点注：② 的接线 change 已实施并归档、正例以本地 stub HTTP 返回 schema 合法非空 S1 patch 实测零误报，但真实模型产出实测未执行 ⇒ 门槛 12 仍为起步值（误报只许上调）；④ 的后续 change 已实施并归档于 openspec/changes/archive/2026-12-27-design-e2e-p7b-canary-wiring/（10/10 AC pass）。本条以上 ①–④ 原文为增补批次时点陈述，保留不改写。）
- **风险**：① **假阳性**：模型在最终输出里自发巧合同一长 token ⇒ 误判 L4（方向为 fail-closed；由资格规则 + 碰撞剔除缓解，作为代价接受）；② **派生侧与投影侧 drift** ⇒ 以「同一次投影同源、单一纯函数产出」对冲；③ **检测力上限 = 派生 token 全串连续出现**（部分摘录 / 截断 / 跨字段拆分 / 空白或大小写变形**不保证**命中）；④ **观测面现状**：`tool_trace` 在真实适配器恒空（无观测增量）、扫描不覆盖字典**键名** ⇒ 生产路径的有效检出集中在**最终输出**与**投影 / 请求体**面。

## Verification（可勾选验收判据）

> **勾选口径**：`[x]` = 该判据有**持久断言载体**且当前实现满足；`[ ]` = 尚无载体或未满足。**本文全部判据均为前瞻定义**（载体未落地 ⇒ 本篇转正不依赖勾选率，但**实现批次**须逐条取证）。
>
> ⚠️ 2026-12-27 转正注：以下判据文本与复选框保持不变（AC-R1–AC-R9 均未勾）；`Accepted` = 决策生效，change 级验收（8/8 + 10/10）≠ 本文 Verification 全通过；逐 AC 的支撑证据与未覆盖边界见 `.rddf/reviews/ADR-design-013-acceptance-review.md`。上引「勾选口径」括号内「载体未落地」为起草时点表述（内核与 B 侧接线载体已落地，但未覆盖子句与复选框勾选口径不变）。

> ⚠️ 2026-12-28 Verification 同步注：按勾选口径（`[x]` = 有持久断言载体且当前实现满足）勾选 **AC-R3**（夹具层负例 `compiler/tests/test_prompt_retry_canary.py::FixtureLayerCanaryNegativeTests`，commit `4889cfb`，verify `c8f3820`，`.rddf/reviews/design-e2e-acr3-fixture-negative-verify.md`；检测器四观察面判红自检仍独立在 `test_kernel_runner.py::P7bCanaryTest::test_detector_red_self_check_per_observation_face`，L4 失败 / CLI 非零 / 不续轮断言另见 `test_prompt_retry_canary.py::WiringE2ETests::test_leak_mutation_in_final_output_fails_l4_and_cli_nonzero` 与 `FatalConsumptionTests`）；其余 AC-R1 / AC-R2 / AC-R4–AC-R9 保持 `[ ]`；逐 AC 证据见 `.rddf/reviews/ADR-design-013-verification-sync.md`。上引 2026-12-27 转正注「AC-R1–AC-R9 均未勾」为转正时点陈述，保留不改写。

- [ ] **AC-R1** P-7a 的判据：合成探测调用的请求体 / 工具轨迹中**读侧效果集合为空**（§1 枚举）；canary 检测器**幂等**且**四个观察面各自可判红**。
- [ ] **AC-R2** §1 的效果枚举**封闭**且映射规则可机判：每个宿主工具 → 效果集合；`execute-command` / `execute-code` / `mcp-call` **一律含 `read-file`**；`role_read_allowlist.json` 只管上下文读集与 canary 来源、**不是**工具能力清单。
- [x] **AC-R3** P-7b：每次实际调用后四处（上下文投影 / 请求体 / 工具轨迹 / 最终输出）无越权 canary ⇒ 判**该 run 失败**（**不降级、不换后端、不回喂模型重试**；归 L4）；**正常隔离负例**（哨兵在非 allowlist 来源 ⇒ 四处不出现）与**检测器判红自检**（分别注入四处 ⇒ 各自判红）两类测试**分别存在**。⚠️ 本条的「正常隔离负例」指**夹具层**（非 allowlist 来源的植入哨兵 ⇒ 经**派生** ⇒ 四处不出现）与**检测器层**（分别注入四处 ⇒ 各自判红）；**生产派生路径**的验收见 **AC-R9**；现有 `compiler/tests/test_kernel_runner.py` 的内核自检**不得**单独充当夹具层负例。✓ 2026-12-28 同步批次落地：夹具层负例 `compiler/tests/test_prompt_retry_canary.py::FixtureLayerCanaryNegativeTests`（临时夹具图 `DRIVER.metric` 植入非 allowlist 哨兵 ⇒ 经 `derive_canary_tokens` 派生 ⇒ CLI 四观察面 `leaked=false`；真实 CLI 语料下哨兵留存由 verify `c8f3820` 独立复算确认）；检测器判红自检 `test_kernel_runner.py::P7bCanaryTest::test_detector_red_self_check_per_observation_face`（四观察面逐一注入 ⇒ 各自 `failed=True` + L4）；L4 终止与不回喂重试断言 `WiringE2ETests::test_leak_mutation_in_final_output_fails_l4_and_cli_nonzero`（rc=1、stderr 含 L4、1 次 `run_started` / 1 次请求、无第 2 轮 prompt 与 K3 回喂）及 `FatalConsumptionTests`；未以内核自检单独充当夹具层负例。
- [ ] **AC-R4** P-8 的读侧负控：每根守卫根的**普通文件读锚点**由 runner 物化并确认存在；`openat(O_RDONLY)` 得 `EACCES`/`EPERM`（**不接受 `EROFS`**）；**读成功 = fail**；`ENOENT` 归判据无效（不得算通过）；sentinel 未变**不得**作为「未读到」的证据。
- [ ] **AC-R5** 准入真源一致：致命集合 = P-1 / P-2 / P-5 / **P-7a**（声称异构时 + P-3）；「A 通过」= **全部致命项均 `pass`**（不是「存在一条 `pass`」）；P-7a `fail`/`undecidable` ⇒ 默认 A **显式降级 B** / 显式 A **启动失败**；P-8 ≠ `pass` **不降级**且台账 + CLI 可见；合法组合 `P-2=pass` & `P-8=fail`（两结果独立）。
- [ ] **AC-R6** 表述禁令：台账字段语义 / CLI 输出 / 文档结论**不得**把「P-7a（+P-7b / P-8）通过」表述为「读侧已隔离」；「读到未复述 / 非逐字改写」及「P-8 非致命 ⇒ run 级残余风险仍在」必须被表述为**残余风险**。
- [ ] **AC-R7** 同批同步：`ADR-design-001`（约束 4 + 偏离 **D32** + canary 断言面核对）、`ADR-design-002`（§4 概述 / §4.2 / §4.3 / §4.4 注 / §4.6 / §5 状态矩阵 / AC-B3 / AC-B4 / AC-B6 / AC-B7 / AC-B9 / §已知限制 / §6 失败分流）、`design-e2e-patch-protocol`（§4 事件位 + §5 + **§6 失败分流**：补 P-7b ⇒ **L4** 的映射）逐处同步完毕，且**不再残留**「无判据 / 待另立 / 开放项」的当前态表述。
- [ ] **AC-R8** 零新增面：P-7a/b 复用 `compiler/kernel/canary.py` 与 P-5 轨迹；P-8 复用 §4.4 探针通道；**不新增** CLI 参数、落点类别、schema 字段或事件名。⚠️ **P-7b 的「哪个观察面泄漏」以 `canary_id` 的**编码约定**记录（观察面 ∈ `canary_id` 的取值约定）⇒ **不新增字段**；形状说明见 patch 协议 §4 的 `isolation_canary` 事件行。
- [ ] **AC-R9**（2026-12-27 增补）**P-7b 域侧 canary 串来源**：① 派生集合 = `hidden_markers` 的**子集**（同一次投影同源；排除本角色**写集**覆盖的节点类型与可写字段内容 ⇒ 自写内容不算越权）；② 资格规则**机判**：排除公开 id 模式（`^(ADR|DSN|EXT|SH|V|N|R|A|C|D|T|O|E|S|M|F)-[0-9]{3}$`）、排除图 schema 枚举取值、内容长度 ≥ 12（门槛为 §2 的**起步值**，**只许上调**，上调不破坏本条）；③ 碰撞剔除语料 = 渲染后 K1 + 替换 `call_meta` 后的 D1/D2 + K2 + 实际 K3 块（含键名与定界符）+ 合法配置值，**禁用** `final_output` / `tool_trace`；④ `hidden_markers` 语义**不变**；⑤ 夹具层植入唯一哨兵义务保留，写入禁区仅限权威图与生产 run 目录 / 台账；⑥ 编排层传 tokens 并**消费 `failed=True`**（编排级致命：不校验、不回喂 K3、不续轮；`main()` 非零退出；`run_dir` 隔离）；⑦ **空集合 ⇒ 不落** `isolation_canary` 行，且**派生集合为空须显式记录**（不得静默空转）；⑧ 不新增 CLI 参数 / schema 字段 / 事件名（AC-R8 保持）；⑨ 端到端证据：**真实 S1 正常产出**（schema 合法、**非空** patch，含新增 NEED 与必填 `origin`、正常新 id）⇒ **零误报**；注入泄漏的 mutation（后端回含**派生后未剔除 token** 的 `final_output`）⇒ `leaked=true` ⇒ 该 run 失败（L4）且 CLI 非零退出；⚠️ **不得**用 `{"ops": []}` 空 patch 充当无误报正例。

## 已知限制

- **残余风险不可消除**：「读到未复述」与「非逐字改写」不可检测；且 **P-8 非致命** ⇒ run 级残余风险仍在（用户 2026-12-15 裁决的粒度不变；已登记于 `ADR-design-002` §已知限制 ⓪③ 与 `ADR-design-001` D29）。
- **P-8 将长期 `undecidable`**（多数宿主无视图隔离能力）⇒ 非致命 + 强制记录是**代价**，**不是**缓解。
- **P-8 的载体形态与成本未实测**：视图隔离（只读挂载 / bind mount / mount namespace）的可实现性与实现成本**无实测数据**（BL-19 诊断只覆盖**写侧**）⇒ 本篇对 P-8 的可行性判断属**设计推断**，实现批次须先行验证。
- **本文只定判据形态与后果，不定实现**：载体构造（视图 / 轨迹采集 / 检测器接线）属 runtime 交付物（由 `openspec/changes/archive/2026-12-26-design-e2e-read-isolation/` 承接并归档）。
- **实现侧已同步（2026-12-26）**：`compiler/kernel/probe.py::FATAL_PROBES` 已含 `P-7a`（含 `P-1 / P-2 / P-5`），`NON_FATAL_PROBES` 已含 `P-8`；P-7b 四观察面逐调用断言已落地（`compiler/kernel/runner.py` / `canary.py` / `backends/*`）。验收 8/8 pass（`.rddf/reviews/design-e2e-read-isolation-verify.md`）。⚠️ **残余风险结论保留**：P-7a / P-7b / P-8 **全 pass 仍不等于「读侧已隔离」**（不覆盖「读到未复述 / 非逐字改写」）；P-8 非致命 ⇒ run 级残余风险仍在；P-7b 域侧 canary 串来源**已接线并验收**（`openspec/changes/archive/2026-12-27-design-e2e-p7b-canary-wiring/`，2026-12-27，10/10 AC pass；口径见 §2「P-7b 域侧 canary 串来源」；`derive_canary_tokens` 每 attempt 供给 `RunOptions.canary_tokens`）。
- **本文不动写侧**：P-2 的写不可达判据、`ADR-design-002` §4.4 三段式（写侧）与 D29 ① 的载体变更**均不变**。
- **P-7b 的覆盖边界（2026-12-27 增补）**：canary token 集合经**资格规则**收窄（公开 id / schema 枚举取值 / 短串 / 本角色自写内容一律排除）⇒ 这些形态的泄漏**不在**逐字断言覆盖内；命中口径 = **token 全串连续出现**（部分摘录 / 截断 / 变形不保证命中）。
- **B 侧只有三处置**：`tool_trace` 面在 B 侧**恒空**（无观测增量）⇒ 生产路径当前（只跑 B）的有效检出集中在**最终输出**与**投影 / 请求体**面；「模型读盘并复述」在当前接线点**不适用**（B 不授予任何工具）⇒ 该预期只在 A 实际准入且具备文件能力时才有意义。

## 关联 change

`openspec/changes/archive/2026-12-26-design-e2e-read-isolation/`（**已实施并归档** 2026-12-26；impl `222d64f` / verify `187315f` / archive `cd6a6ee`；验收 8/8 pass，见 `.rddf/reviews/design-e2e-read-isolation-verify.md`）。本文「关联 change」与 AC 映射已回填；实现侧验收责任已由 builder / verifier 完成（本节不代判）。

`openspec/changes/archive/2026-12-27-design-e2e-p7b-canary-wiring/`（**已实施并归档** 2026-12-27；impl `355febe` / verify `cf8c11b` / archive `26bc034`；验收 10/10 pass，见 `.rddf/reviews/design-e2e-p7b-canary-wiring-verify.md`）：承接 §2「P-7b 域侧 canary 串来源」（2026-12-27 增补）的**域侧接线 + 端到端证据**（AC-R9）；`.rddf/roadmap.md` 的 BL-20 当前态已由 planner 同步。
