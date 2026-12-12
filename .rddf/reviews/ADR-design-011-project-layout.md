# ADR-design-011 审稿报告

## 意图检查点

- 意图来源：用户主动提出「是否把 `workflow-transformer` 作为参考目录、后续 E2E 代码另建新目录结构」，并授权按「ADR-011 → 回填 003/001 → planner 重写 change A → builder 开工」的顺序推进。目标场景与范围边界均由用户给定，无 ≥2 种合理解读，未单独调 metis。
- 审查域：其他审查（项目内架构文档，非 `~/.config/opencode/**` 治理面）。

## 起草过程中的取证（均为只读实测）

| 结论 | 证据 |
|---|---|
| 参考模块的输出位置**由输入路径推导**，故零侵入隔离成立 | `project.py:291`（`dirname(graph_path)/artifacts`）、`handoff.py:95`、`ledger.py:27`（已支持 `dest` 参数）、`exec_kernel.archive(dest)`（显式参数） |
| 参考树被自身测试污染 | `test_regression.py:23-24,74-75` 以参考树内 `gpath(c)` 调用 `project.py`/`ledger.py` |
| 55 文件脏化的根因 | `project.py:47` 的 `datetime.now()`；本轮已实测还原一次 |
| 顶层目录名可用 | `find_spec` 对 `compiler/kernel/gates/fixtures/runs` 全部无命中，无 import 遮蔽 |

## 自我更正（写入正式文档前已修正）

| 我原先写的 | 错在哪 | 已改为 |
|---|---|---|
| 选项 5 的理由：「目录改名会让 34 项测试的 `cwd=ROOT` 假设失效」 | `ROOT = dirname(DESIGN)`，而 `DESIGN = dirname(HERE)`，全部由 `__file__` 自相对推导 → 整体改名**不会**打断测试 | 改名安全；真实代价是 `docs/adr`、`docs/architecture`、improvement、openspec 中十余处 `workflow-transformer/...` 路径引用集体失效 |
| 已知限制：「包名 `compiler` 是否与既有工具冲突未定」 | 已实测可查 | 改为已核对结论：无同名已安装包、无遮蔽风险；打包形态仍待定 |

## oracle 第 1 轮

判定：`REJECT`。核心结论：**「可复现的 E2E」与「冻结 buggy 投影器 + 外部兜底」在机制上互斥。**

| # | finding | 处置 |
|---|---|---|
| 1 | **前置 gate 拦不住投影器内部缺陷**：P1（`how` 已由 schema 必填，`project.py:156` 却读 `note`）、P4（`:47` 硬编码挂钟，无注入口）、P5（`:189` 无 ADR 时 `IndexError`、`:201` 补套话）。合法图进、坏字节出；后置修需重算 `created_at` 与 7 级派生 `inputs.hash` ⇒ 正是 ADR-003:93 否决的「隐性第二投影器」，且比显式 fork 更难被 grep 发现 | **撤回「缺陷原样冻结 + gate 兜底」路线**，改选「域实现留在原处并按 ADR-003 修正」；该路线写入选项表并标为**选项 4 否决（即上一版本文自身）** |
| 2 | **`validate.py` 漏在冻结清单**：`:127` 单函数跑全量、无 stage 参数。冻结 ⇒ 新树要么中间态恒红，要么把 12 条不变量复制进 `compiler/`，比复制投影更严重 | 决策明确：`validate_stage` 的拆分在 `workflow-transformer/design/validate.py` 内完成（ADR-003 已授权），`compiler/` 只调用 |
| 3 | 复用参考 `check_artifacts.py` 做后置检查**必然放行**脏 artifact（`:97-98` 数格子、`:129-130` 只比 `need_id`、`:100-102` 用 `recommendation` 代理归属）；且「检查历史 artifact」是后置动作，与我写的「调用之前执行」自相矛盾 | 一致性判定的修正归 ADR-003 的 `check_artifacts.py` 两条独立判定（由修正后的参考实现承担），不由外部重建；AC 措辞去掉「后置修正产物」含义 |
| 4 | **`git checkout --` 方案本身坏**：无 `.gitignore` ⇒ `__pycache__` 属未跟踪，checkout 不还原且 `project.py:19-21` 的 import 会重生成 `.pyc`；`run_all_system.sh:2` 有 `set -euo pipefail`，失败时还原不执行；无条件还原会冲掉合法未提交工作；且参考测试**依赖**就地污染（`:215`、`LedgerGuards` 读刚写的台账），checkout 只是把污染藏起来 | 改为**临时沙箱运行**：`git archive HEAD workflow-transformer \| tar -x -C $tmp` + `PYTHONDONTWRITEBYTECODE=1`；新增 AC5 禁止自动化 checkout/clean；AC1 改为含 `--untracked-files=all` |
| 5 | AC3 把「拷贝瞬间相等」当成可持续断言（live 中图被 patch 演进，终态必不等）；`h()` 是 16 位截断 canonical hash，与字节守卫不同口径；workspace 落点自相矛盾（§1 放 `fixtures/<case>/`，`runs/` 下无 graph/artifacts，破坏 A5b 重放前提）；`baseline.json` 按文件系统遍历会含 `__pycache__` | §3 改为 `fixtures/` 只读入 git + `runs/<run_id>/` 自包含并 gitignore；§5 拆三类哈希口径；基线改用 git tree object |
| 6 | 这是**决策反转**而非措辞调整（取消了 ADR-003 选项 A 的实施手段）；「后续修订」留下双轨开工窗口（`proposal.md:5` 仍写「可立即开工」、roadmap 仍 `proposed`） | 决策收窄为「冻结新增代码的位置，不冻结缺陷」，保留 ADR-003 选项 A；§6 升级为**同批原子切换清单**（六文件、标注执行角色），并规定清单完成前 change A 为 `blocked` |
| 7 | 两处判据误读：`:79` 称修参考违反 AC-A8（实际 AC-A8 只守 `graph.schema.json` 与五份 `graph.json`，artifact 重投影 diff 已在 `proposal.md:44` 规划单独提交）；`:53` 把 A22 说成参考树 hash（A22 实为三份 ADR 文件 hash） | 两处误读已删除；基线只保留 git tree object 表述，不再冒充 A22 |
| 8 | 选项 1/2/5 的否决理由含事实错误：55 脏文件是 P4 缺陷（注入时钟即零 diff）、测试污染是卫生问题（该文件已 import `tempfile`）、seam 无处放是假两难；选项 2 其实比选项 4 更可行；选项 5 的正确理由是「目录位置与缺陷正交」 | 选项表全部重写，并按 oracle 复核修正每条理由 |
| 9 | G-1 出处标注错误：来自 `设计编译器架构方案.md:696`，非 ADR-001 条款 | 已改为正确出处，并去掉「ADR-001 G-1」写法 |
| 10 | 中等项：design 专属门禁应下沉 `domains/design/gates/`；`exec_kernel.archive` 属 exec 域，仅作路径推导佐证 | 已写入 §1 与 AC6；表格中该项标注为佐证用途 |

## oracle 第 2 轮（定向复审，额度用尽）

判定：`REJECT`。**第 1 轮 1–10 全部闭合**，但重写引入 2 个新 BLOCKER + 2 处残留。oracle 明示「改完即可送 critic，无需再来一轮 oracle」。

| # | finding | 处置 |
|---|---|---|
| **NB-1** | AC4 要求「终态子进程投影逐字节一致」，但 ADR-003 规定无同空间推荐载体时投影必须整次中止、零写出，且禁止自行设计载体 ⇒ **AC4 与 ADR-003 不可能同时成立**；为凑绿 AC4 极易私设载体或绕过 P3（正是被否决的过渡降级路线） | AC4 拆为 **(a) change A 当前可验**（纯 builder / `project_diagnose("S3")` 两次逐字节一致 + 终态对无载体合法图必须返回 `MISSING_ARCH_RECOMMENDATION` 且零写出）与 **(b) 被 ADR-010 阻塞**（载体落地后的终态 CLI 逐字节 + 哨兵）；并显式禁止为凑 (b) 私设载体 |
| **NB-2** | §4 与 ADR-001 D18 用 `git archive HEAD` 打沙箱 ⇒ 沙箱是**上次提交**的旧代码，而 `compiler/` 子进程调用的是**工作树**新代码 ⇒ 新旧各测一半 / 假绿 | 改为工作树快照（`tar --exclude=__pycache__` 或 `git archive "$(git write-tree)"`），并写明**禁止用 HEAD 代替工作树**；D18 同步 |
| R-1 | 决策段把允许修改范围写成三个字面文件，字面读会排除 ADR-003 明确要求的调用点（`run_all.sh` / `run_regression.sh` / `test_regression.py` 时钟注入）与已登记域内接缝（`ledger.py` 的 falsifier 列） | 允许范围改为三类列举（实现文件 / 已登记调用点 / 已登记域内接缝），并保留「冻结新增代码位置，不冻结缺陷」的一句话边界 |
| R-2 | §6 improvement 行漏列：本批改了 ADR-001/003 并新增 011，而 improvement A22 仍写「以**三份** ADR 的文件 hash 为基线」 | §6 该行补「A22 基线更新为四份（含 011）+ 补登本批修订的实现影响评估」 |
| 低 | `input_snapshot == fixture_hash` 只适用于 fixture 驱动 run；AC1 只证明零外泄、不证明交付包旧 artifact 已刷新；`apply_patch` 写集与受保护根字段须由 `domains/design/` 注入 | AC3 该行加适用条件；新增 **AC8** 要求 change A 落实独立的 11 份 artifact 重投影迁移提交；AC6 补注入要求；AC 计数更新为 AC1–AC8 |

## critic 第 1 轮（arch 档）

判定：`REJECT`，`mergeable: no`，`scope_exceeded: false`。3 BLOCKER + 7 SHOULD_FIX + 2 NITS。

| # | finding | 处置 |
|---|---|---|
| **B1** | 落点路径前缀未统一：`patch-protocol:56/:79` 仍是裸 `runs/<run_id>/`；`projections:59` 与同文件 `:19` 自相矛盾；ADR-001:96 同段混用；ADR-003 的 `diagnostics/<stage>/` 未标基目录。后果：事件台账与 artifact 落两个根，§3「只读该目录即可重建」与 AC3 的 hash 链前提同时失效 | 四处路径全部加 `compiler/` 前缀；§6 清单**补列 `design-e2e-patch-protocol.md`**（原本漏在该批同步之外） |
| **B2** | `compiler/` 内容边界三处互斥：决策枚举无 gates、§1 树写「`domains/design/` 含 P1–P5 输入门禁(gates)」、ADR-003 说 compiler 只承载运行时；而 §背景又论证「前置 gate 对 P1/P4/P5 无从判断」。事实是 P1/P2/P5 的判定实体在域实现，把它做成 `compiler/.../gates/` 的可执行判定 ⇒ 必然第二份判定，直接撞 AC2 | **取消 `gates/` 目录名**；§1 改为「唯一清单」并新增边界裁决表：`domains/design/` **只放声明式数据**（激活表/allowlist/哨兵/错误码/受保护字段），一切可执行判定在域实现，`kernel/` 只做通用协议解释 |
| **B3** | AC1 当前即为假：仓库无 `.gitignore`，实测参考树内已有 8 个未跟踪 `.pyc`；§4 的 `PYTHONDONTWRITEBYTECODE=1` 只写在沙箱那条，未覆盖新树经 CLI 调域实现派生的子进程；`:72`「取消 import 白名单顺带消除 `.pyc`」因果不成立；且补 `.gitignore` 后绝对值断言会被平凡满足（假绿）。另 `runs/` 要求 gitignore 却无载体 | AC1 改为**差分判据**（前后 `git status --porcelain --untracked-files=all` 集合相同且无新增 `__pycache__`）；§4 明确该环境变量覆盖**所有加载域实现的进程**；`:72` 因果改写并指明唯一有效手段是环境变量；§6 增列 `.gitignore`（builder 执行） |
| SF1 | blocked 只写在 ADR 内，未落进 builder 实际读的 roadmap/proposal/improvement | §6 补「转 Accepted 的前置 = 六项完成」，并规定 planner 侧未落地前三处一律标 `blocked` |
| SF2 | A22 基线次序未声明（会把未生效决策记成基线） | §6 补：011 生效后（Accepted）才计入基线集合 |
| SF3 | AC2「语义检查不做 grep」无判别方法，可被空断言满足 | AC2 改为三条 AST 级可执行判据（禁 import 域判定符号、禁同语义判定函数、`domains/**` 仅声明数据），落 `compiler/tests/test_single_impl.py` |
| SF4 | §5 静态守卫无基线载体，运行时现算 hash 则恒真 | §1/§5 增 `compiler/fixtures/SHA256SUMS` 入 git；AC3 写明期望值取自该清单 |
| SF5 | 选项 3 备选缺迁入落点边界，当前不可直接执行 | 已知限制补：只能落 `domains/design/`、§1 未定义该形态 ⇒ 需另行裁决后才可执行 |
| SF6 | `git write-tree` 变体仍以索引为准，与「禁用 HEAD」同类风险 | §4 加前置 `git diff --quiet`，不满足则改用 tar 变体 |
| SF7 | §背景把两轮审稿过程写进决策正文（过程日志混入） | 改写为「为什么不能冻结投影 + 外部兜底」的实质论证，去掉审稿框架 |
| NIT1 | `set -euo pipefail` 实际在 `workflow-transformer/run_all_system.sh:3`（非 `:2`），且脚本在包根不在 `design/` | 已校正（ADR-001 D18 同源引用一并改） |
| NIT2 | §5 一行用 `runs/<id>/`、同表其余用 `compiler/runs/<run_id>/` | 已统一 |

## critic 第 2 轮（定向复审，预算末轮）

判定：`REJECT`，`mergeable: no`，`scope_exceeded: false`。

闭合情况：**B1 已闭合**；SF1/SF2/SF5/SF6/SF7、NIT1/NIT2 已闭合；**B2 未闭合**、**B3 部分未闭合**，SF3/SF4 判为「部分闭合→SHOULD_FIX」。

### critic 指出的两处「我修出来的新矛盾」

| # | 问题 | 处置 |
|---|---|---|
| **B2** | §1 刚宣布「取消 `gates/` 目录名」，**AC6 却仍写「design 专属门禁位于 `compiler/domains/design/gates/`」**。实施方正是照 Verification 章建目录 ⇒ AC2(iii) 与 AC6 不可能同时为真 | AC6 改为「可执行门禁一律在域实现 `workflow-transformer/design/`，`domains/design/` 只提供声明式输入，**不存在 `gates/` 目录或等价可执行判定物**」，与 §1 边界表逐条对齐 |
| **B3** | AC1 的差分仍用 `--untracked-files=all`，但**该参数不含被 `.gitignore` 忽略的路径**（纳入 ignored 必须显式 `--ignored`）。§6 又要求 `.gitignore` 收录 `__pycache__/` ⇒ 落地后前后集合恒等相同，**AC1 对 `.pyc` 污染这一唯一目标恒真**（修订把「绝对值假」换成了「差分也假」） | AC1 改为 `--untracked-files=all --ignored=traditional` 联用，写明「该口径在 `.gitignore` 存在与不存在两种状态下均成立」，并给等价备选口径（`find` 枚举）；§6 的 `.gitignore` 行同步注明因果 |
| SF3 | AC2 三条判据对**数据驱动的第二份判定**有逃逸口（从 `domains/*.json` 读阈值再返回布尔，(i)(ii)(iii) 全不命中）；(iii)「不得存在 `.py` **判定模块**」措辞二义 | AC2 增第 (iv) 条堵逃逸口（`domains/` 数据只允许配置注入，不得据其返回判定；白名单化）；(iii) 改平铺规则「`compiler/domains/**` 下不得存在任何 `.py`」 |
| SF4 | §5/AC3 未写死 schema 路径与清单基准 ⇒ 可能把 `graph.schema.json` **复制**进 `compiler/fixtures/`，守卫只覆盖副本、权威文件改了不红 | §5 与 AC3 写死 `workflow-transformer/design/schema/graph.schema.json`（权威原件、禁止副本）；规定 `SHA256SUMS` 条目一律相对仓库根 |
| SF-补 | §1「唯一清单」缺 critic 第 2 轮指出的两项：边界表引用的「阈值与清单」、ADR-003 的「投影能力矩阵」 | 两项补进 §1 枚举；§6 的 improvement 行要求 capability 归类与之对齐 |
| §6 行 | improvement 行未点名 A1 的裸 `runs/<id>/raw/*.txt`；patch-protocol 的 `:79` 指针因本轮新增条目下移到 `:80` | 两处均已补点名与校正行号 |
| NIT | ADR-001 D18 只写「配 `PYTHONDONTWRITEBYTECODE=1`」，未复述覆盖范围 ⇒ 实施方可能只给沙箱设置 | D18 补「范围同 ADR-011 §4：所有加载域实现的进程，含新树 CLI 派生子进程」 |
| 自纠 | §6 表实际已扩到 8 行，但正文与 AC7 仍写「六项/六个文件」 | 两处统一为「全部条目（当前 8 项）」；顺带修正 AC 编号顺序（AC7 先于 AC8） |

### 已排除（critic 本轮确认不重开）

- ADR-011 与 ADR-003 选项 A「依赖而非取代」成立、无冲突；AC4 拆分后与 ADR-003 无新冲突；`git archive HEAD` 问题已闭合。
- AC2 **不会**误判 kernel 自带的 `canon/h` 副本（已读源码确认无域字面量、返回字符串）。
- planner 三项与 builder `.gitignore` 未完成属 §6 已声明门禁，不算新 finding。

## critic 第 3 轮（用户批准的预算例外，定向复审）

判定：`APPROVE_WITH_CONDITIONS`，`mergeable: yes`，`scope_exceeded: true`。

**B2 已闭合 / B3 已闭合 / SF3 已闭合 / SF4 已闭合，无新 BLOCKER。**

| 项 | critic 的闭合依据 |
|---|---|
| B2 | §1 树、边界裁决、边界表三行、风险段、已知限制、选项 4（明示否决）六处一致；AC2(iii)（`compiler/domains/**` 无任何 `.py`）**强于** AC6（无 `gates/` 或等价可执行物），二者为包含关系而非冲突，可同真 |
| B3 | critic 在**两个真实仓库上只读实测**：本仓（无 `.gitignore`，输出 10 条 `?? *.pyc`）与 `/workspace/main/rdd-workflow`（含 `__pycache__/`，输出 `!!` 逐文件条目）。两态下新增 `.pyc` 都会成为新条目 ⇒ **非恒真** |

### 第 3 轮 SHOULD_FIX 处置

| # | finding | 处置 |
|---|---|---|
| SF-新1 | 已知限制称「迁入的域实现只能落在 `compiler/domains/design/`」，但本轮把 AC2(iii) 改成「`domains/**` 不得有任何 `.py`」后，**这句话的结论已被本文自身判假**（迁入实现正是可执行判定） | 改为：在该约束下**在 `compiler/` 内没有合法落点**；改选该备选必须先修订 AC2(iii)/AC6/ADR-003:30，本文不为它预设布局 |
| SF-新2 | §5/AC3 的守卫集合只有 `compiler/fixtures/**` 与 schema，但实测五份夹具在 `workflow-transformer/design/<case>/graph.json`，**不在 fixtures 下**；`compiler/fixtures/**` 当前匹配为空 ⇒  glob 平凡满足，风险段所称「五份 graph.json 受字节守卫」落空 | §5 与 AC3 显式列出三类来源（五份夹具 / 权威 schema / `compiler/fixtures/**`），并注明「只写 fixtures 会平凡满足」；风险段改为指向 §5 的 `SHA256SUMS` 单一口径，不再另列路径 |
| SF-新3 | AC2(iv) 白名单只写「kernel 的鉴权与状态机模块」，未钉路径 ⇒ 实施方可任意放宽；且一个不含域字面量、读 `domains/**` 阈值返回布尔的判定可落进白名单逃逸 | 白名单钉成 `compiler/kernel/patch_auth.py` + `compiler/kernel/gate_machine.py` 两文件（新增须改本 ADR）；补「阈值与能力矩阵只允许透传为域实现 CLI 参数，不得被 kernel 函数直接读取」；说明白名单是防止 AC2(iv) 与 AC6 反咬所必需 |
| SF-新4（`scope_exceeded`） | `stage-validation:42`「draft 校验只在 runner 内生效」可被读成实现位置，与 §1 边界表冲突 | 按 critic 建议：§6 **增该行**并规定措辞改为「只在 runner 流程内被调用，实现仍在 `validate.py`」；因涉及本 change 声明范围外的文件，记入同步清单由 architect 在本批处理 |
| NIT1 | AC1 两个 flag 是载荷关键但未写因果：去掉 `--untracked-files=all` 后，`--ignored=traditional` 会把目录折叠成一行 `!! __pycache__/`，**新增 `.pyc` 对差分不可见 ⇒ AC1 静默失明** | AC1 补「两个 flag 必须成对使用」及折叠/展开的实测差异 |
| NIT2 | `find` 备选称「等价」不精确（它更严：额外列目录本身、不依赖 ignore 状态） | 改为「比 git 口径更严」，并注明适用条件 |
| NIT3 | §6 两行状态陈旧（projections 已完成却仍列剩余项；ADR-003 未标已完成）；§6 增行后「当前 8 项」计数过期 | 标「已完成」；§6 行数经 `sed` 精确核对为 **9 行**，两处计数同步更新 |
| NIT4 | 审稿台账仍写「critic 2 轮（尽）／第 3 轮需批准」 | 本章节即为第 3 轮记录，已更新 |
| NIT5 | 两次快照的 ignore 状态一致性未写 | AC1 补：`.gitignore` 的创建不得夹在两次快照之间 |

## 预算与状态

- 已用：oracle 2 轮（尽）；critic **3 轮**（第 3 轮经用户批准）。
- 结论：`APPROVE_WITH_CONDITIONS` / `mergeable: yes`。**不再申请第 4 轮**；剩余项均为文档内小修，已处置。
- §6 状态（9 项）：architect 侧 6 项完成；**planner 3 项未完成**（improvement / roadmap / proposal）；**builder 1 项未完成**（`.gitignore`）。
- ADR Status: `Draft` —— 按本文 §6 与 AC7，转 `Accepted` 前置 = 9 项全部完成。`design-projection-hardening` 维持 `blocked`。
