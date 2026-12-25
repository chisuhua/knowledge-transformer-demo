# ADR-design-011 · 目录边界：E2E 运行时另立 `compiler/`，域实现仍可修

## 元数据

| 项 | 值 |
|---|---|
| Status | **Accepted**（§6 同步清单 **10 项全部完成**（architect 6 / planner 3 / builder 1 ✅）；审稿：oracle 2 轮 + critic 3 轮（第 3 轮经用户批准）**已尽**，另有**用户批准的预算例外**：oracle 第 3 轮（BL-4 定向裁决，`APPROVE`）+ critic 第 4 轮（`REJECT`，1 BLOCKER）+ 复审 1 轮（**`APPROVE_WITH_CONDITIONS` / `mergeable: yes`**，B-1 闭合、零 BLOCKER）。⚠️ **转 Accepted 的前置**：本文 §6 与 AC7（十项全部完成 ✅）+ 审稿闭合 ✅ + 关联 change 已落库 ✅；**不**受「真实模型垂直切片」约束 —— 该条是 `ADR-001` **自身**的签批判据（其 §「本文档自身的签批判据」明写自指），且 oracle 的裁定范围为 **ADR-001/003/009**；若读成全局规则则 `design-projection-hardening` → 垂直切片 → `Accepted` → `design-projection-hardening` **成环**，整条链无法启动 |
| Date | 2026-12-12（2026-12-13 按 oracle 第 1 轮重写；2026-12-13 按 BL-4 定向裁决改写 AC8） |
| Author | architect session（本仓库） |
| Parent | `ADR-design-001`（约束 8 落点）、`ADR-design-003`（选项 A 的实施手段） |
| 与既有决策的关系 | **不取代** ADR-003 选项 A；反而**依赖**它——投影与不变量的唯一实现仍是 `workflow-transformer/design/`，并按 ADR-003 修正 |
| 关联 change | `design-projection-hardening`（**§6 同步清单已全部完成 ⇒ 门禁已解，可开工**；落地顺序见 `ADR-design-012` §5 与 `.rddf/roadmap.md`） |
| AC 映射 | 本文 Verification 章 AC1–AC8 |
| 审稿报告 | `.rddf/reviews/ADR-design-011-project-layout.md`；**本次 AC8 修订**（2026-12-22）：`.rddf/reviews/ADR-design-011-ac8-revision-review.md` |
| 用户裁决 | 2026-12-16：批准为 `ADR-compiler-001`（Prompt 制品层）落地对本文的窄修订——§1 目录清单/职责表增补 `compiler/kernel/prompt/` 与 `compiler/domains/<domain>/prompts/`；AC2(iii) 允许 `prompts/` 下 `.md`/`.txt` 纯文本模板；AC2(iv) 增补 prompt 模块装载期配置校验窄例外；AC6 明确词表口径与扫描面。不改本文其他条款 |
| 用户裁决 | 2026-12-22：批准按 `ADR-design-004` 决策 7 修订本文 **AC8 第 2 / 6 条**——① 第 2 条的关闭提交路径集判据由「`git ls-files` 全集」改为「**字节实际发生变化的交付包文件全集、状态全 `M`**」；② 第 6 条补「`handoff.json` 字节变化时并入同一次关闭提交；字节不变时不得为凑 `M` 伪改（可不入该提交）」。**不改本文其他条款**（决策条目 / 选项对比表 / 后果章 / AC1–AC7 / Status 行均不动） |

## 背景与问题

把 E2E 实施直接写进 `workflow-transformer/` 暴露了三个症状，但**逐一复盘后，它们没有一个是「冻结代码」能解决的**：

| 症状 | 真实成因 | 正解 |
|---|---|---|
| 每次回归 55 个 artifact 变脏 | `project.py:47` 的 `datetime.now()` —— 是 P4 缺陷 | 按 ADR-003 强制注入 `PROJECT_CLOCK`；冻结反而让缺陷永生 |
| 参考目录被测试自我污染 | `test_regression.py:74,215` 就地重写 artifacts 与 `handoff.json`；`LedgerGuards` 读刚被覆盖的台账 —— 是**测试卫生问题** | 回归在临时沙箱中跑（§4），与被测代码放哪无关 |
| `e2e-kernel-seam` 的维度无关层无处安放 | 目录规划问题 | 放进新顶层 `compiler/`；但**从未要求**域实现必须搬走 |

**为什么不能「冻结参考投影 + 外部 gate 兜底」**（该路线已在本文选项表列为选项 4 并否决）：这条路线对**输入图缺陷**（缺 `assesses`、缺推荐载体）成立，对**投影器内部缺陷**不成立——

- `serves.how` 已由 schema 必填（`graph.schema.json:944-948`），而 `project.py:156` 仍读 `note` 兜底套话 ⇒ 输入完全合法，产出仍然是错字节，前置 gate 无从判断；
- `project.py:47` 硬编码挂钟，**没有注入口** ⇒ 前置 gate 无法替它决定时间；
- `project.py:189` 在无 ADR 时直接 `IndexError`，`:201` 补通用套话；
- 要事后修正这些产物，就得重算 `created_at` 与整条派生 `inputs.hash`（7 级），那正是 ADR-003:93 否决选项 C 时说的「外部检查完整重建语义，实际又写了一套投影器」，而且比显式 fork 更隐蔽；
- 同理 `validate.py:127` 是单函数跑全量 I0–I11，无 stage 参数 ⇒ 冻结它，新树要么对中间态跑全量（恒红），要么把 12 条不变量复制进 `compiler/`，比复制投影更严重的双实现。

**结论：「可复现的 E2E」与「冻结 buggy 投影器 + 外部兜底」在机制上互斥。**

## 决策

**唯一决策**：新建顶层 `compiler/` 承载**维度无关的 E2E 运行时**（runner、patch 信封、事件台账与重放、GATE 状态机骨架、编排测试、run 产物）；`workflow-transformer/` 定位为**域实现 + 交付包目录**——**禁止在其中新增 E2E 运行时代码、新 fixture 目录或 run 产物**，但**允许并要求**修正其域缺陷，范围包括：

- 实现文件：`design/{validate,project,check_artifacts}.py`（按 `ADR-design-003`）；
- **已在 ADR-003/001 登记的调用点改动**：`run_all.sh`、`run_regression.sh`、`design/tests/test_regression.py` 的 `PROJECT_CLOCK` 注入；
- **已在 ADR-001/机制文档登记的域内接缝修复**：如 `ledger.py` 的 `falsifier` 列、`handoff.py` 的字段下发。

投影与不变量的实现**全局只有一份，仍在原处**。

一句话边界：**搬走的是 E2E 运行时，不是域实现；冻结的是「新增代码的位置」，不是「缺陷」。**

### 1. 目录职责与内容边界（唯一清单）

```
workflow-transformer/          域实现（design/plan/exec）+ 各自回归；按 ADR-003 修 P1–P5
  └ 禁止：新增 E2E 运行时代码 / 新 fixture 目录 / run 产物
compiler/
  kernel/                      维度无关：runner、RolePatchEnvelope、apply_patch、
                               events.jsonl 与重放、GATE 状态机骨架、stale 计算、
                               结构化错误码信封、纯函数(canonical hash 等，自带副本)
    prompt/                    Prompt 制品层内核部分（`ADR-compiler-001`）：固定块模板、
                               确定性渲染器、manifest 装载与版本校验（manifest.json /
                               versions.lock.json）；域无关，不含域语义词
    backends/<backend_id>/     宿主适配层（`ADR-design-002` §3）：**只放宿主相关调用**
                              （开会话 / 投喂上下文 / 取回 patch / 禁工具 / 观测 provider-model /
                              提供请求体与工具轨迹），协议与状态机仍留 `kernel/`；
                              宿主 SDK 类型**不得**出现在 `kernel/` 其余部分
  domains/design/              design 域专属：不变量激活表、角色可见范围、
                               prompt 约束来源、哨兵约定、错误码目录、受保护根字段清单、
                                门禁阈值与清单、投影能力矩阵（阶段/允许缺失/仍强制字段/可发布）
                                【只放声明式数据，判定逻辑一律在域实现；无 gates/ 目录】
  domains/<domain>/prompts/    各域 Prompt 声明式包（`ADR-compiler-001`）：manifest.json、
                               `.md`/`.txt` 纯文本模板、versions.lock.json；只放声明式数据
                               （无 `.py`/执行逻辑），判定逻辑仍在域实现
  fixtures/                    只读输入图（入 git，字节守卫）
  runs/<run_id>/               单个 run 的自包含产物（gitignore）：
                               input_snapshot.json · graph.json · artifacts/ ·
                               handoff.json · 台账 · raw/ · events.jsonl · diagnostics/
                                （diagnostics/ 内含 renders/ 渲染缓存子路径——复用已登记的第三类落点，
                                **不新增顶层落点类别**，见 ADR-design-008 §8）
  tests/                       e2e 编排测试、check_e2e、六类对抗场景
docs/adr/ docs/architecture/ openspec/ .rddf/    治理与规划层（生成文档落 docs/generated/，见 ADR-design-007）
```

维度无关性落点与**内容边界裁决**（消除上一版三处清单互斥）：`kernel/` 只留**通用协议的解释与执行**（读 allowlist、执行 patch 鉴权、写台账、跑状态机、错误码信封）；`domains/design/` **只承载声明式数据**；一切可执行判定留在域实现。本文**不再使用 `gates/` 目录名**。

| 判定 | 执行实体 | 数据来自 |
|---|---|---|
| I0–I11 / `validate_stage` | `workflow-transformer/design/validate.py`（按 ADR-003 拆分） | `compiler/domains/design/` 激活表 |
| P1/P2/P3/P5 fail-closed（缺边、缺 `how`、缺推荐载体、`costs` 空） | `workflow-transformer/design/project.py`（修正后**自身**中止，不由外部判） | `compiler/domains/design/` 阈值与清单 |
| patch 鉴权、可见范围裁剪、台账与重放、状态机 | `compiler/kernel/` | `compiler/domains/design/` allowlist 与受保护字段清单 |
| 宿主适配（会话创建 / 上下文投喂 / patch 取回 / 禁工具 / provider-model 观测 / 轨迹提供） | `compiler/kernel/backends/<backend_id>/`（**白名单目录**，见 `ADR-design-002` §3 与 AC-B5） | 读 allowlist 属**配置注入**（读 `compiler/domains/design/` 的可见范围清单并注入上下文）⇒ **属 AC2(iv) 允许的读侧**，**不构成**「新增固定白名单」（输出判定仍全在 `kernel/` 与域实现） |
| Prompt 固定块渲染、manifest 装载与版本校验 | `compiler/kernel/prompt/`（`ADR-compiler-001`） | `compiler/domains/<domain>/prompts/manifest.json` 与 `versions.lock.json`（配置注入；校验属装载期 schema/完整性，不产出域不变量/门禁判定） |
| 域 prompt 模板内容（D1 角色契约 / D2 场景任务） | 域拥有的声明式数据 `compiler/domains/<domain>/prompts/`（`.md`/`.txt`，无逻辑） | 域 prompt 包（非判定；措辞与角色任务内容属域 change） |

由此不存在第二份 P1–P5 判定，也不存在「`gates/` 是数据还是代码」的二义。

### 2. 跨目录交互

- 只经 **CLI/stdio + JSON** 调用域实现（依据 `workflow-transformer/设计编译器架构方案.md:696` 的 G-1，非 ADR-001 条款）。
- **取消** 上一版的 `import canon/h` 白名单：这类纯函数约 10 行，在 `compiler/kernel/` 自带副本即可，使新树**不必为了 hash 而去 import 参考模块**。
  ⚠ 但这**不能**消除参考树内的 `.pyc`：只要子进程跑 `project.py`，其自身 `:19-21` 的 `import validate` 就会在参考树生成 `__pycache__`。唯一有效手段是 §4 的 `PYTHONDONTWRITEBYTECODE=1`，且它必须覆盖**所有**调用域实现的进程（沙箱回归 **与** 新树 E2E 的子进程）。

### 3. workspace 与产物布局

- `compiler/fixtures/` 只放**输入图**，入 git 并做字节守卫。
- 一次 run 的所有产物集中在 `compiler/runs/<run_id>/`（含输入快照），使 ADR 的录像重放判据成立：**只读该目录的 `events.jsonl` + `raw/`** 即可重建，不需要外部状态。
- 隔离机制沿用已核实的事实：`project.py:291`、`handoff.py:95` 从输入路径推导输出位置，`ledger.py:27` 接受 `dest` 参数 —— 把图放进 run 目录，产物自然落在 run 目录，**无需修改域实现**。

### 4. 参考回归的运行方式（取代 `git checkout`）

- 在临时沙箱中跑，**沙箱必须来自当前工作树，不是 `HEAD`**（`git archive HEAD` 只含已提交内容，会让沙箱回归测到旧代码、工作树调用测到新代码，形成假绿或新旧各测一半）：
  - 首选：`tar --exclude='__pycache__' -cf - workflow-transformer | tar -xf - -C "$tmp"`；
  - 或（已暂存场景）`git archive "$(git write-tree)" workflow-transformer | tar -x -C "$tmp"`；
  - 配 `PYTHONDONTWRITEBYTECODE=1`，在 `TemporaryDirectory` 内执行 `run_all_system.sh`；**该环境变量必须覆盖每一个会加载 `workflow-transformer/**/*.py` 的进程**——包括新树 E2E 经 CLI 调用域实现时派生的子进程，而不只是沙箱回归。
  - 若采用 `git write-tree` 变体，**必须先满足 `git diff --quiet`**（工作树与索引无差异），否则它仍以索引为准、与「不得用 `HEAD` 代替工作树」是同一类新旧各测一半的风险；不满足时改用 `tar` 变体。
  - **禁止**用 `HEAD` 代替工作树快照。
- **禁止**任何自动化脚本对 `workflow-transformer/` 执行 `git checkout --` 或 `git clean`：它会静默冲掉合法的未提交工作（如夹具改造 change、手改漂移测试现场），且 `set -euo pipefail`（`workflow-transformer/run_all_system.sh:3`，注意该脚本在 `workflow-transformer/` 根而非 `design/`）下中途失败时根本不会执行。
- 若需记录域实现基线，用 **git tree object**（`git rev-parse HEAD:workflow-transformer`），不用文件系统遍历（会把 `__pycache__` 算进去导致漂移）。

### 5. 哈希语义拆分（不同口径不得混用）

| 场景 | 断言 | 口径 |
|---|---|---|
| 静态夹具守卫 | `SHA256SUMS`（位于 `compiler/fixtures/`，条目相对仓库根）必须**显式列出**三类来源：(1) `workflow-transformer/design/{sample,case,case2,case3,case4}/graph.json` 五份**在域树内**的夹具；(2) **`workflow-transformer/design/schema/graph.schema.json`**（权威原件，禁止复制副本进 fixtures）；(3) `compiler/fixtures/**`（新树自有输入，当前可为空）。理由：五份夹具**不在** `compiler/fixtures/` 下，若只写该 glob 会匹配为空而平凡满足，使「夹具零改动」的承诺失去守卫 | 完整 SHA-256 |
| run 输入快照 | **仅 fixture 驱动的 run**：`sha256(compiler/runs/<run_id>/input_snapshot.json) == SHA256SUMS 中的对应值`。从空目录 + `raw_requirement` 起手的 live E2E（ADR-001 AC1 / improvement A1）无输入夹具，不做此断言 | 完整 SHA-256 |
| live E2E 演进 | 每步由 `events.jsonl` 的 `graph_hash_before/after` 成链；终态 `graph_hash` 与各 artifact 信封一致 | canonical `h()`（16 位截断，`project.py:28-29`），**不要求**终态等于输入 hash |

### 6. 同批原子切换清单（不留「后续修订」尾巴）

本文生效**要求下列文件在同一批变更内同步**，否则出现两条互斥路线同时合法的开工窗口：

| 文件 | 需要的改动 | 执行角色 |
|---|---|---|
| `docs/adr/ADR-design-003-projector.md` | 决策首段声明实施落点仍在 `workflow-transformer/design/`；`check_artifacts.py` 两条判定由**修正后的参考实现**承担；`project_diagnose` 落点加 run 前缀（**已完成**）。本批另按 `ADR-design-010` §8 补：§2 载体指向 010 与 P7、两个 `costs` 错误码的分工（**本批已完成**） | architect |
| `docs/adr/ADR-design-001-e2e-flow.md` | 约束 8 落点补 `compiler/runs/`；新增偏离登记（E2E 运行时与域实现分目录）（**已完成**）。本批另按 `ADR-design-008` §9 补：渲染缓存子路径、`info_snapshot_hash` 内核可写、D1 归属改写、未决项过期表述（**本批已完成**） | architect |
| `docs/architecture/design-e2e-projections.md` | §1 产物去向表改指 `compiler/runs/<run_id>/`、`:59` 已统一（**已完成**）；剩余：§1 补一行 schema 字节守卫（与 §5 的三类来源一致，避免只记夹具）（**本批已完成**） | architect |
| `docs/architecture/design-e2e-stage-validation.md` | `:42`「draft 校验**只在 runner 内生效**」易被读成实现位置。改为：「draft 校验只在 runner 流程内**被调用**，其实现仍在 `workflow-transformer/design/validate.py`（见本文 §1 边界表）」；S4/G2 行补内核物化 CHOICE 与派生；§3.5/§3.6/§4 的判定式改为引用共享谓词真源（**本批已完成**） | architect |
| `docs/architecture/design-e2e-patch-protocol.md` | 全部 `runs/<run_id>/…` 路径统一加 `compiler/` 前缀（`:56` 的 `events.jsonl`、`:80` 的 `raw/*`；行号因本轮新增 `.pyc` 抑制条目而后移）；`run_clock` 适用范围写明「所有加载域实现的进程」（**本批已完成**）。本批另按 `ADR-design-008` §9 / `ADR-design-010` §8 补：`gate_decision` 事件结构、`snapshot_reanchored`、`kernel_writes` 的 `add_node` 形态、「含 `relaxes` 的提交批必须带 `g2_rev`」（**本批已完成**；D31 修订：`gate_decision` 事件只写 `rev`、无独立 `g2_rev` 事件字段；信封 `g2_rev` 为条件键，见 `ADR-design-001` **D31**） | architect |
| `docs/architecture/design-e2e-predicates.md` | **本批新增**：共享谓词真源（编号 P1–P8）。本表登记它以避免两种误读：① 它是**文档**、不是运行时代码 ⇒ **不违反** AC2(iii)（`compiler/domains/**` 不得有任何 `.py`）与 AC6（无 `gates/` 或等价可执行判定物）；② 谓词**定义**不得被复制进 `compiler/**` 的任何可执行判定物——判定逻辑仍在域实现（**本批已完成**） | architect |
| `.gitignore`（仓库根，**已存在** — 2026-12-13 commit `5fd5b3a`） | 新增 `__pycache__/`、`*.pyc`、`compiler/runs/`。**注意**：该文件一旦落地，`--untracked-files=all` 就看不到 `.pyc`，因此 AC1 的差分必须带 `--ignored=traditional`；该文件创建属 builder 动作 | builder |
| `.rddf/improvements/design-e2e-flow.md` | Change A 范围、A2/A13/A16/A22、Capabilities、Impact 的落点表述；**全文裸 `runs/<…>` 统一加 `compiler/` 前缀（含 A1 的 `runs/<id>/raw/*.txt`）**；**A22 的实施基线集合由「三份 ADR」更新为四份（含 ADR-design-011，且仅在其 `Accepted` 后计入）**，并补登本批 ADR-001/003 修订的「实现影响评估」条目；`:97` 的 capability 归类需与 §1 边界表一致（投影能力矩阵属 design 声明数据，不得归入维度无关 seam） | planner |
| `.rddf/roadmap.md` | `design-projection-hardening` → `blocked`（直到本清单完成） | planner |
| `openspec/changes/archive/2026-12-15-design-projection-hardening/proposal.md` | 「可立即开工」改为依赖本清单；文件落点与 Out of Scope 更新 | planner |

**同步未完成前，`design-projection-hardening` 视为 `blocked`**，不得按旧 proposal 改参考树，也不得按旧 ADR-011 建外部 gate 兜底。

**blocked 必须落进「进入路径」文件**：builder 实际读的是 `roadmap.md`、`proposal.md`、`improvement` 三处，只在 ADR 内写一句不算生效。因此**本文转 `Accepted` 的前置条件 = §6 表中全部条目（当前 10 项，已按表行数核对）完成**；planner 侧未落地前，change A 在上述三份文件中一律标 `blocked`。

> **⚠️ 计数冲突的处置（必须留痕，不得静默取一个数）**：`ADR-design-008` §9 记「§6/AC7 计数不变」，`ADR-design-010` §8 记「AC7 计数增补（010 条目）」——**两者不可同时成立**。本批的实际结果是**计数由 9 增至 10**，增项是「共享谓词真源」一行（`docs/architecture/design-e2e-predicates.md`）——它是 011 起草之后新增的架构文档，必须在本文的边界口径下被登记，否则它会落在「既不在 `arch_paths` 的受管目录、也不在 `compiler/` 的边界表内」的盲区。008 §9 的「计数不变」按**其起草时点**（008 起草时本表仍为 9 行）理解，不与本批结果矛盾。

> **⚠️ 「同一批」的执行口径（不改判据）**：AC7 的「同一批变更内完成」**按字面执行，不放宽**——本批把 §6 全部条目作为**一次交付批次**落地（architect 侧已完成；planner 3 项与 builder 1 项在本批后续完成），落地顺序与完成度登记在 `.rddf/roadmap.md` 的「开工门禁」段。**若任一项未能落在本批内，change 保持 `blocked`**（判据不变、门槛不降）。
>
> ⚠️ **本文的审稿预算已耗尽**（oracle 2 轮尽、critic 3 轮，第 3 轮经用户批准，结论 `APPROVE_WITH_CONDITIONS` / `mergeable: yes`，且明示不再申请第 4 轮）⇒ 本批对 011 的改动**只做事实性更正**（§6 表行数与增行、AC7 计数、§1 渲染缓存子路径、冲突留痕），**不触碰任何判据的松紧**；若日后确需改判据，须另获用户批准开新一轮审稿。
>
> ✅ **AC8 修订经用户批准**：本次 AC8 修订取代本文 §6 处的预算声明（「不再申请新轮」指不再**自行**开轮，不排除经用户批准的开轮）。本例外**只覆盖 AC8**；AC1–AC7 的松紧**不动**。

**A22 基线次序**：`ADR-design-011` **生效后**才计入实施基线集合；在 `Accepted` 之前，improvement 的 A22 基线仍是原三份 ADR，避免把未生效决策记成实施依据。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| 1. E2E 代码与产物就地写进 `workflow-transformer/` | 否决 | 交付包目录被 E2E 运行时侵入；`e2e-kernel-seam` 无处安放；产物与夹具混放 |
| 2. **`compiler/` 承载 E2E 运行时，域实现留在原处并按 ADR-003 修**（选定） | 采纳 | 投影与不变量各只有一份；可复现性靠注入时钟达成；污染靠沙箱运行解决；冻结范围收窄为「不新增代码」，不为缺陷背书 |
| 3. 字节级冻结参考包，把投影/校验**单点迁移**进 `compiler/` 作为唯一活实现 | **未采纳但记为可行备选** | 与选项 2 同样能保证单实现；代价是需显式 `Supersedes ADR-003 选项 A`、参考树回归历史与新树测试分家、`docs/*` 内十余处路径引用重排。若将来要求「交付包永不再变」，走此路 |
| 4. 冻结参考投影 + `compiler/gates/` 后置修正产物 | **否决（上一版本文的路线）** | 对投影内部缺陷无效（P1 读 `note`、P4 无注入口、P5 读 `ADR[0]`）；后置修需重算 `created_at` 与 7 级派生哈希 ⇒ 隐性第二投影器，比显式 fork 更难发现；且「跑不通」时才成立 |
| 5. fork 一份投影/校验到新树 | 否决 | 双实现 + 等价测试 + 漂移，与 ADR-003 对选项 B 的否决一致 |
| 6. 把参考目录改名搬入 `reference/` | 延后 | 目录位置与 P1–P5 缺陷正交，搬到哪都改变不了 `:47` 读挂钟；改名代价是十余处路径引用重排，收益不足 |

## 后果 / 代价

**正面**：单实现得以保留（投影 + 12 条不变量各一份）；可复现性有真实机制（注入时钟 + 沙箱运行）而非靠还原命令掩盖；E2E 运行时与维度无关层有明确归属；交付包目录不再被新代码侵入。

**负面**：仍存在「两个顶层代码目录」的认知负担；`compiler/` 自带 canonical hash 副本，需与 `project.py:28-29` 的口径保持声明一致（否则两侧 hash 值不同）；参考树与 `compiler/` 的测试职责需靠 §6 清单讲清。

**风险**：
- 若有人把「允许按 ADR-003 修」读成「随便改参考包」，交付包语义就破了。缓解：修复必须走 ADR-003 的 AC 与一次性迁移提交；字节守卫的**唯一权威清单是 §5 的 `SHA256SUMS`（含五份夹具与权威 schema）**，本段不再另列一套路径口径，避免两处不一致。
- `compiler/kernel` 与 `compiler/domains/design` 的职责一旦混淆，plan/exec 泛化时会把 design 专有逻辑带进通用层。缓解：AC6 要求 kernel 层不得出现 `assesses`/`CHOICE` 等 design 域词汇。

## Verification（可勾选验收判据）

- [ ] **AC1（差分判据，且口径必须能看见 ignored 文件）**：E2E 运行**前后**各取一次 `git status --porcelain --untracked-files=all --ignored=traditional workflow-transformer`，比较两次的**未跟踪 + 被忽略**条目集合：必须**完全相同**，且第二次不含新增 `__pycache__/` 或 `*.pyc` 条目。
  - 为什么必须带 `--ignored=traditional`：`--untracked-files=all` 只展开未跟踪目录内的单个文件，**不包含被 `.gitignore` 忽略的路径**；纳入 ignored 必须显式 `--ignored`。§6 已要求 `.gitignore` 收录 `__pycache__/`，若沿用不带 `--ignored` 的差分，`.gitignore` 一落地两侧集合就恒等相同 ⇒ **AC1 变假绿**。
  - **两个 flag 必须成对使用，不得为「简洁」删掉其一**（实测语义）：`--ignored=traditional` 默认配合 `-untracked-files=normal` 会把被忽略的目录**折叠**成一行 `!! __pycache__/`；只有叠加 `--untracked-files=all` 才展开为逐文件 `!! __pycache__/validate.cpython-312.pyc`。**若去掉 `all`，已存在的 `__pycache__/` 内新增 `.pyc` 对差分不可见 ⇒ AC1 静默失明。**
  - 该口径在「`.gitignore` 存在」与「不存在」两种状态下均成立：不存在时条目以 `??` 出现，存在时以 `!!` 出现，两者都会被列出。
  - 备选口径（**比 git 口径更严**，非「等价」）：`find workflow-transformer -name '__pycache__' -o -name '*.pyc'` 前后对比——它会额外列出 `__pycache__` 目录本身，且不依赖 ignore 状态。git 版本行为存疑时改用它。
  - **两次快照必须在同一 ignore 状态下采集**：`.gitignore` 的创建不得夹在两次快照之间，否则 `??`→`!!` 的前缀变化会被误判为差异。
- [ ] **AC2 单实现（可机械执行的 AST 判据，不用文本 grep）**：对 `compiler/**/*.py` 做 AST 级检查，四项均由 `compiler/tests/test_single_impl.py` 断言：
  - **(i)** 不得 import 域实现符号：禁止 `from project import …`、`import validate`，以及任何指向 `workflow-transformer/**` 的 import / `sys.path` 注入。
  - **(ii)** 不得定义与 I0–I11 同语义的判定函数：函数体内同时出现 `NEED`/`REQ`/`OPTION` 等域字面量 **且** 返回布尔判定 ⇒ 违规。（已核实 `project.py:24-29` 的 `canon()/h()` 无域字面量且返回字符串，kernel 自带副本不会误判。）
  - **(iii) 平铺规则**：`compiler/domains/**` 下**不得存在任何 `.py` 文件**；声明数据为 `.json` / `.yaml`，另按 `ADR-compiler-001`（用户 2026-12-16 批准的窄修订）允许 `compiler/domains/<domain>/prompts/` 下的 `.md` / `.txt` 纯文本模板（仍为声明式数据、无执行逻辑；不得其他扩展名）。（不使用「判定模块」这一需要判定的措辞。）
  - **(iv) 堵数据驱动逃逸口**：`compiler/` 读取 `domains/**` 的数据**只允许用于配置注入**（allowlist、受保护字段、错误码目录、阈值透传给域实现的 CLI 参数）；**不得据其返回不变量/门禁判定结果**。判据：允许「读 `domains/**` 并输出判定/抛违规」的模块**必须逐路径列入白名单**，清单固定为 `compiler/kernel/patch_auth.py` 与 `compiler/kernel/gate_machine.py` 两个文件（新增须改本 ADR）；其余任何 `compiler/**` 文件出现该模式即为违规。**窄例外（`ADR-compiler-001`，用户 2026-12-16 批准）**：`compiler/kernel/prompt/` 对 `domains/<domain>/prompts/manifest.json` 的装载期 schema / 哈希 / 路径完整性校验属配置注入的装载校验，不产出域不变量或门禁判定；校验失败为配置错误（fail-closed 拒载），不得判断域图/产物合法性。
    - 配套：`domains/**` 中的**阈值与投影能力矩阵只允许透传为域实现 CLI 参数**，不得被 `kernel/` 任一函数直接读取用于判定——与首句「只允许用于配置注入」对齐。
    - 白名单是**必需**的：没有它，本条会误伤 AC6 明确要求的「`apply_patch` 角色写集与受保护根字段由 `domains/design/` 注入」，两条 AC 反咬。
- [ ] **AC3** §5 的三类哈希断言分别可执行，且**基线来源是已提交的清单而非运行时现算**：
  - 基线清单固定为 `compiler/fixtures/SHA256SUMS`（入 git），其**条目一律相对仓库根**；
  - 被守护的三条路径写死，不得省略前缀、不得复制副本：五份夹具 `workflow-transformer/design/{sample,case,case2,case3,case4}/graph.json`、权威 schema **`workflow-transformer/design/schema/graph.schema.json`**（它**不在** `compiler/fixtures/` 下；把 schema 复制进 fixtures 会让守卫只覆盖副本、权威文件改了不红）、以及 `compiler/fixtures/**`；
  - 若改为运行时现算期望值，该断言恒真、无判别力。live 链路的 `graph_hash_before/after` 成链必须从 `compiler/runs/<run_id>/events.jsonl` 复原，不引用外部状态。
- [ ] **AC4 正向可复现（拆两段，与 ADR-003 对齐）**：
  - **(a) change A 当前可验**：固定 `PROJECT_CLOCK` 下，纯 builder 或 `project_diagnose("S3")` 诊断通道连续两次构造 ⇒ 输出逐字节一致，且唯一哨兵文本原样出现在 `serves[].how`；同时终态 `project()` 对**无同空间推荐载体**的合法图必须返回 `MISSING_ARCH_RECOMMENDATION` 且 `artifacts/` **零写出**。
  - **(b) 被 ADR-design-010 阻塞**：载体落地后，终态 `project()` 以子进程连续两次投影同一合法图 ⇒ 逐字节一致，且哨兵文本出现在 `option-*.json` 的 `serves[].how`。
  - **禁止**为凑绿 (b) 而私设载体或绕过 P3 fail-closed（这正是 ADR-003 第 2 轮否决的过渡降级路线）。
- [ ] **AC5** 无任何自动化脚本对 `workflow-transformer/` 执行 `git checkout` / `git clean`（CI 与 E2E 入口静态检查）。
- [ ] **AC6** `compiler/kernel/` 不含 design 域词汇；**design 专属的可执行门禁一律在域实现 `workflow-transformer/design/`**（与 §1 边界裁决表逐条对齐），`compiler/domains/design/` **只提供其声明式输入**（激活表、阈值与清单、能力矩阵），**不存在 `gates/` 目录或等价的可执行判定物**。**且 `apply_patch` 的角色写集与受保护根字段（`raw_requirement` / `VOICE` / `SH`）必须由 `domains/design/` 以配置注入**，不得硬编码进 `kernel/`——否则泛化到 plan/exec 时通用层会带走 design 语义。**词表口径（`ADR-compiler-001`，用户 2026-12-16 批准的窄修订）**：既有 `test_single_impl.py::DESIGN_TOKENS` 对既有 `compiler/kernel/**/*.py` 的口径不变（不含纯角色名 token、通用字段名如 `status`、或 `domains/...` 路径字面量）；新增语义词表守卫仅扫 `compiler/kernel/prompt/**`（模块 + 内核固定块模板资产），词表载体在 `compiler/tests/` 侧，词表 = 域专属语义标识符 + 域角色名，按标识符/整词匹配，排除通用词、裸目录名与路径字面量，并带阳性与阴性对照（详见 `docs/architecture/prompt-artifact-layer.md` §5）。**残余风险**：既有 `kernel/**/*.py` 内的域角色名（如 `writer=evaluator`）不在机判覆盖内，后续清理另案。
- [ ] **AC7** §6 同步清单的**全部条目（当前 10 项，与表行数一致）**在同一批变更内完成；未完成时 `design-projection-hardening` 保持 `blocked`。
- [ ] **AC8（交付包新鲜度；判据对象 = 提交内容，不是「某阶段做过一件刷新的事」）** AC1 只证明「E2E 不外泄写入」，不证明交付包内**已提交**的旧 artifact 已刷新；本 AC 判后者。
  1. **状态性质（本体）**：对**关闭提交**（第 2 条定义）与 **HEAD**，以固定注入串 `PROJECT_CLOCK=1970-01-01T00:00:00Z` 在其源图上运行终态投影（**两个入口**：`project.py` 与 `handoff.py`）**成功**时，已提交的 `workflow-transformer/design/*/artifacts/*.json` 与 `workflow-transformer/design/*/handoff.json` 必须**逐字节等于**该次运行的输出。该结论**只在同一注入串下成立**，不得外推为「同图重放逐字节一致」（ADR-003 AC4；ADR-004 未决）。⚠️ **依赖**：强制时钟（ADR-003 P4 / 本文 AC4(a)）须**先于**关闭提交落地 ⇒ 关闭提交**晚于** change A（顺序由 ADR-012 §5 保证）；在强制时钟落地前第 1 条**不可判定**（已提交产物的 `created_at` 是真实挂钟）。
  2. **窗口关闭义务**：由**首次改动源图或投影器实现**（以产物字节是否变化为准）的提交开启的 stale 窗口，必须在投影恢复成功之后、**第一个触及交付包路径（artifacts / handoff）的提交**上，由**恰好一个**独立提交关闭；该提交的 `git diff-tree --no-commit-id --name-status -r <sha>` 的路径集**恰为**「**机判定义所得的变化集 `E`**」（即 `U` 中「其 `C^` 版本字节 ≠ `fresh_C[p]`」者，见本条子项「机判定义」；`U` = `workflow-transformer/design/*/artifacts/*.json` 与 `workflow-transformer/design/*/handoff.json` 的已跟踪路径集），状态全为 `M`；**不得产生空提交**、**不得漏刷**任一字节实际变化的交付包文件、不得增删条目、不得与夹具或代码改动同批。（**新案例的产物在其引入提交入库**；关闭提交只改**已入库**的产物。）⚠️ **与原判据的差异（2026-12-22 修订，见「用户裁决」）**：原判据要求路径集**恰为** `git ls-files 'workflow-transformer/design/*/artifacts/*.json' 'workflow-transformer/design/*/handoff.json'` 的**全集**（含字节未变的 `handoff.json`）⇒ 现改为**以字节实际变化为准**。**字节未变化者不要求入提交**，且**不得为凑 `M` 伪改**（见第 6 条）。
     - **机判定义（2026-12-22 修订新增）**：对第一个触及交付包路径的候选关闭提交 `C`，令 `U` 为 `C^` 中已跟踪且匹配 `workflow-transformer/design/*/artifacts/*.json` 与 `workflow-transformer/design/*/handoff.json` 的路径集（= 第 5 条的 glob 全集）。按第 1 条固定注入串，在 `C` 的源图与投影器上重跑 `project.py` 与 `handoff.py`，得到 `fresh_C[p]`；**两个入口均须成功且输出覆盖 `U`**，否则判红。令 `E` = `U` 中「其 `C^` 版本字节 ≠ `fresh_C[p]`」者。`C` 的 `diff-tree` 路径集必须**恰为 `E`**、状态全为 `M`。**不得以 `C` 自身的 diff 反推 `E`**（否则期望集与实际集恒等，漏刷的文件在两侧都不可见 ⇒ 判据失去判别力）。
     - **零变化分支**：`E ≠ ∅` 时适用「恰好一个独立关闭提交」；`E = ∅` 时**不产生**关闭提交。**无新关闭提交时仍须对 HEAD 执行第 1 条重投影**：只有 HEAD 中 `U` 内每份已提交文件均逐字节等于 `fresh_HEAD`，才允许判定本窗口零变化；投影失败、输出缺失或任一字节不等**均判红**，不得以「无变化」为由跳过 HEAD 校验。
     - **落地断言同步**（builder 实施面，**不在本次 architect 修订范围**，登记为后续 task）：`compiler/tests/test_landing_order.py::DeliveryFreshnessTest` 的判据须随本条同步，范围至少包括：① 按 stale 窗口定位候选关闭提交 `C`（**不得**只检查仓库史上首个交付包修改提交）；② `U`/`E` 的机判（`fresh_C` 重投影 + 逐字节比较）；③ 无新关闭提交时的 HEAD 内容校验；④ 「真实零变化」与「谎称零变化」的正反例。**不得仅修改路径集比较函数**。⚠️ 后续 **BL-7** 的同步口径按 `U`/`E` 表述：候选全集 `U` 当前为 60 份；关闭提交路径集为机判变化子集 `E`，**数量不写死**为 55 或 60（ADR-004 落地预期 `E` 为 55 份 artifacts，五份 handoff 字节不变、不进入提交）。
  3. **禁止手改**：内容必须由运行投影器产生。手写 `graph_hash` 会跳过 7 级 `inputs[].hash` 派生链，属本文选项 4 已否决的「外部后置修正产物」；判别方式 = 重跑投影逐字节相等。
  4. **时序不写副本**：「关闭提交晚于载体落地」的顺序事实，真源是 `ADR-design-012` §5 第 5 步与 **AC1**，可执行断言在 `compiler/tests/test_landing_order.py`；本条只留指针。
  5. **数量口径**：每图 **11 份** artifact（`design/<case>/artifacts/*.json`）+ **1 份** `handoff.json`；当前五案例 = 55 份 + 5 份 = **60 份**。判据**以 glob 全集为准，不写死数字**（否则新增案例或 OPTION 数变化时判据静默少检）。⚠️ **口径澄清（2026-12-22 修订）**：此处 glob 全集指**候选全集 `U`** 与第 1 条的内容校验范围；**关闭提交的路径集为机判变化子集 `E`**（见第 2 条），`U` 中字节未变者**不要求**进入关闭提交。
  6. **`handoff.json` 的归属（本轮显式裁决 = 并入；2026-12-22 修订：按字节实际变化判定）**：它与 artifacts **同因**（`h(g)` 变 ⇒ artifact 信封内的 `graph_hash` 与 `handoff.json` 内的 `design_hash` 分别失配），且 `handoff.py` **不读挂钟**（给定图 ⇒ 确定性）⇒ 纳入同一次逐字节判据。**优先级声明**：**本文第 2 条优先于** `ADR-design-012` §5 第 5 步的「55 份」描述、其 §后果风险与 §已知限制中「`handoff.json` 的重导出**当前无 owner**」及其 owner 登记 ⇒ **`handoff.json` 的重导出归本文第 2 条的独立关闭提交**，**不得**并入 change 0 / change A（那与第 2 条「不得与夹具或代码改动同批」互斥）。**若将来改为不并入**，必须在 `.rddf/roadmap.md` 为「`handoff.json` 的重导出」指定 owner 与判据（**不得**指向 `ADR-012` 审稿台账里的 `X3` —— roadmap 用 `BL-*` 编号，无对应项）。⚠️ **并入条件（2026-12-22 修订，见「用户裁决」）**：本条的「并入」按**字节实际变化**判定 —— **`handoff.json` 字节实际变化时并入同一次关闭提交；字节不变时不得为凑 `M` 伪改，可不入该提交**。⚠️ **在第 2 条「路径集恰为 `E`」的强约束下，「可不入」实为「不得入」**：不属于 `E` 的文件（含字节未变的 `handoff.json`）既不得以内容伪改、也不得以**仅改文件模式**（如仅改权限位）制造 `M` 状态进入关闭提交。⚠️ **ADR-012 的三处同步**（「55 份」描述、§后果风险、§已知限制的 owner 登记）登记为 **BL-7**，待其下一次修订时一并改齐。

## 已知限制

- 本文不裁决 `docs/adr`、`docs/architecture` 作为生成物落点的命名空间问题（ADR-design-007），也不裁决 `compiler/` 的打包形态（已核对 `compiler`、`kernel`、`fixtures`、`runs` 在当前环境不与已安装包同名，无 import 遮蔽；`gates` 已随边界裁决取消，不再需要）。
- 选项 3（单点迁移）作为可行备选保留：若将来「交付包永不再变」的优先级高于「零迁移成本」，应改选它并显式 supersede ADR-003 选项 A。**其边界当前不完整**：在现行 AC2(iii)（`compiler/domains/**` 不得有任何 `.py`）、AC6（无 `gates/` 或等价可执行判定物）与 ADR-003:30（`compiler/` 不得另写投影或不变量实现）之下，迁入的域实现（`validate.py` / `project.py` 本质就是可执行判定）**在 `compiler/` 内没有合法落点**。因此该备选**当前不可执行**：若将来改选它，必须先修订上述三条约束（允许 `compiler/domains/**` 存在可执行域实现）再另行裁决落点目录；本文不为它预设布局。
- **stale 窗口当前处于开启态（2026-12-13 实测）**：产物最后一次改动停在 `b274e5a`，而源图在 `66befd0`（新增 `data_ownership`）被改 ⇒ **HEAD 的 artifacts / handoff 已失配**（五案例实测：artifact 信封内的 `graph_hash` 与 `handoff.json` 内的 `design_hash` 全部与当前 `h(g)` 不等）。既有判据（`check_artifacts` 的 `graph_hash` 断言只在**就地投影之后**跑；回归只判 returncode）**自证** ⇒ 该失配从未先红。⇒ 窗口的**起点** = `66befd0`，**终点** = AC8 第 2 条的关闭提交（登记为 **BL-6**）。
- 参考树自身的测试卫生（`test_regression.py` 就地写盘）不在本文修复范围，由 §4 的沙箱运行方式在外部规避；若要根治，应另立 improvement。
