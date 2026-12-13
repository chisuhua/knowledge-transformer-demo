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

## oracle 第 3 轮（BL-4 定向裁决 · **用户批准**的预算例外）

> **授权**：2026-12-13 用户口令「按你建议做下一步」⇒ 批准切 architect 并开一轮审稿解 BL-4。**只审 AC8 与本轮增量**，AC1–AC7 的松紧不动。
> **意图陈述**（可判定）：**问题** = AC8 把「交付包新鲜度」写成一个**阶段动作**（挂在 change A、锚定「与时钟注入同批」），而它实际是**状态/内容性质** ⇒ 在 change A 处退化成「存在一个刷新动作」，而该动作在 change A 处**不可能有产物** ⇒ 失败形态是「提交为空 / 步骤悄悄消失」，**没有任何判据先红**。**范围边界** = 不重开 011 的其它判据；不改 ADR-003 / 009 / 010 / 012 的决策内容；不裁决 BL-5（三份反例图判别力为零，与 AC8 无因果关系）。

**oracle 判定：`APPROVE`**（归属取候选 (a)「载体落地之后的独立提交」，但**单纯采用 (a) 的字面不足以修掉静默失效** ⇒ 必须以**内容判据**与之绑定；(b) 驳回）。

### oracle 给出的 11 条事实（取证）

| # | 事实 |
|---|---|
| 1 | AC8 原文把重投影挂在 change A 且要求「与时钟注入同批」（`ADR-design-011:188`） |
| 2 | 投影缺推荐源时**整次中止、零 artifact 写出**（`ADR-003:49` 决策正文 + `:130` AC3；现行粒度同形于 `project.py:62-65`） |
| 3 | change A 的验收前提正是「夹具里还没有载体」⇒ 投影必然命中 #2（`ADR-003:134` AC7） |
| 4 | **artifact 之间构成依赖链**：ADR / design / arch-doc / work-breakdown 的 `inputs[].hash` 引用 DecisionMatrix 哈希（`project.py:207-208/229-230/245-246/280-281`）⇒ 「只拦 DM、其余照写」**结构上不成立** |
| 5 | 今天投影**会成功**（正是被明令删除的 `alive[0]` 兜底）⇒ 「写不出」尚未显形，change A 落地当天才显形（`project.py:188`；`ADR-003:46`） |
| 6 | **stale 窗口此刻已经开着**：产物最后改动停在 `b274e5a`，源图在 `66befd0` 被改 ⇒ 已提交的 11 份仍带旧 `graph_hash` |
| 7 | 为什么 #6 从来不变红：`check_artifacts` 的 `graph_hash` 断言只在**就地投影之后**跑（自证），回归也是就地写盘只看 returncode（`check_artifacts.py:107-108`；`run_all.sh:7-8`；`test_regression.py:73-77`） |
| 8 | AC8 的「与时钟注入同批」与**已存在的可执行守卫直接冲突**（该守卫断言 change A 的 diff 不得含任何 artifact 路径） |
| 9 | 「步骤被静默跳过」无判据兜住：前缀性质只检查「后面已落地 ⇒ 前面必须落地」，**没有任何东西要求最后一步必须落地** |
| 10 | 同一类静默失效还漏了 5 份已提交 `handoff.json`（`design_hash` 与源图脱节，且不在 AC8 的「11 份」内 ⇒ 无 owner） |
| 11 | 仓库自己已把「重投影排在 change 0 之前」定性为**静默失效**，却没有对应判据 |

### 逐条应答（oracle 的 Q1–Q4 + 下一步）

| oracle 条目 | 处置 |
|---|---|
| **Q1** 归属取 (a)，且时机**不写副本**（真源 = `ADR-design-012` §5 第 5 步 + 其 AC1；可执行断言在 `test_landing_order.py`） | ✅ 已应用：AC8 第 4 条只留指针 |
| **Q2** 给出可直接落地的 AC8 措辞（状态性质 / 窗口关闭义务 / 禁止手改 / 时序指针 / 数量口径） | ✅ 已应用（AC8 第 1–5 条），措辞按 oracle 原文 |
| **Q3** 需要**内容判据**（固定注入串重跑投影 → 逐字节比对），挂在 **AC8 自身**；且须补**存在性断言**「change 0 已落地 ⇒ 重投影提交必须存在」 | ⏳ **判据落 `compiler/tests/test_landing_order.py`**（builder 批次）：内容判据 + 存在性断言 + **反例自检**（沿用该文件 `CheckerSelfTest` 体例）。判据**不挂** ADR-003 AC3（语义不同：那是投影侧行为），**不新增**独立 AC（011 的判据面不在额度耗尽后再扩一格）。⚠️ **本条的实现状态 = 未落地**（critic 第 4 轮实测：该文件只有顺序 / 路径集 / 级联 / 反例自检四组断言，**无**内容（逐字节）判据、**无**存在性断言 ⇒ 「步骤消失」这类静默失效**目前无任何可执行判据**）⇒ 本条是 builder 批次的**硬交付物**，不是可选项 |
| **Q4** 无比 (a) 更优的替代；两条实质改善应并入 AC8 措辞（内容判据 + `handoff.json` 入路径集） | ✅ 并入（AC8 第 6 条）。**已排除**的替代方案与理由：把 fail-closed 粒度收窄到「只拦 DM」（与 ADR-003:49 正面冲突且**结构上不可行**，见事实 #4；且把「响亮的失败」变成「安静的部分成功」）/ 拆成两次重投影（投影逐图全或无，没有第二个粒度）/ 产物改运行时生成不入库（推翻 011 §5 / AC1 / AC3 的「基线必须来自已提交清单」与 ADR-012 AC1；净收益近零、blast radius 最大）/ 把关闭提交并入 change 0（撞 AC-C0-8 的冻结路径集）/ 在 change A 补载体（撞 AC7 与 change A 的零夹具约束）/ 删掉 artifacts 直到载体落地（让交付包在窗口内不可消费，且「刷新了什么都没了」）/ 只判路径集或只判条数（路径集不证明内容对；条数在 `git commit` 默认拒绝空提交下近乎恒真，且写死数字会在新增案例时静默少检）/ 把重投影包成新 change（只增仪式与 AC 副本，不增判别力） |
| **子裁决**：`handoff.json` 是否进 AC8 的关闭路径集 | ✅ **裁决 = 并入**（oracle 的默认建议亦为并入）。理由：与 artifacts **同因**（`h(g)` 变）且 `handoff.py` **不读挂钟**（确定性）⇒ 可纳入同一次逐字节判据；不并入则必须在 roadmap 给 X3 指定 owner 与判据，否则等于承认交付包里有一半派生文件不受本 AC 管 |
| **下一步 1** 替换 AC8 文本 + 在审稿注记处补「BL-4 经用户批准纳入本轮；『不再开第 4 轮』不构成阻断」 | ✅ 已应用（AC8 重写 + §137 例外声明） |
| **下一步 2** 未定前不要写死路径集 | ✅ 路径集按 `git ls-files` 的 **glob 全集**表达，**不写死 55/60 数字**（AC8 第 2、5 条） |
| **下一步 3** builder 同批补「0 已落地 ⇒ reproj 必须存在」+ 内容判据 + 反例自检 | ⏳ 归 builder 批次（`compiler/tests/test_landing_order.py`） |
| **下一步 4** planner 同步 roadmap 的落地顺序段与 BL-4；**作废 BL-3 的「与时钟注入同批」表述** | ⏳ 归 planner 批次（`.rddf/roadmap.md`） |
| **下一步 5** 登记 **BL-6**：stale 窗口的起点 = `66befd0`、终点 = 重投影提交 | ✅ 已登记（见下方 BL-6 行） |
| **下一步 6** 不做 BL-5；`ADR-design-012` §5 的 X6 回改**可确认**（顺序与本体判据现在分工，不再冲突） | ✅ 已确认（ADR-012 §5 与 AC1 **不再改**）；BL-5 维持独立，不在本轮 |

### 本轮新登记

| # | 登记内容 | owner | 触发条件 | 回滚 / 回退路径 |
|---|---|---|---|---|
| **BL-6** | **stale 窗口当前处于开启态**：产物停在 `b274e5a`，源图在 `66befd0` 被改 ⇒ HEAD 的 artifacts / handoff 已失配；既有判据自证 ⇒ 从未先红。窗口**起点** = `66befd0`，**终点** = 重投影提交 | builder（窗口登记）+ planner（台账） | 载体落地（change 0）之后 | 窗口登记以文字形式落在 `.rddf/roadmap.md` 的落地顺序段；**是否造机器可读的「窗口开启/关闭」载体属另一次决策，本轮不裁** |
| **BL-7** | **`ADR-design-012` 有三处须与本文 AC8 第 6 条同步**：§5 第 5 步的「五案例 × 11 份 = **55 份** `artifacts/*.json`」、§后果风险与 §已知限制中「`handoff.json` 的重导出**当前无 owner**（ADR-011 AC8 的「11 份 artifact」不含它）」及其 owner 登记（change 0 或 change A）。⇒ 本轮以 **AC8 第 6 条的优先级声明**消解冲突（实施方以 AC8 为准：60 份、`handoff.json` 归**独立关闭提交**），但 **ADR-012 的文本仍与 AC8 不一致** ⇒ 须在其下一次修订时改齐 | architect（改 ADR-012 的文本） | ADR-012 下次修订时 | 若不改：实施方以 AC8 的优先级声明为准（已写入正文）⇒ **可执行**，但仓内留一处**已知的文本漂移** ⇒ 由 BL-7 挂账，不得静默 |

## critic 第 4 轮（BL-4 定向复审 · **用户批准**的预算例外）

> **范围**：只审 AC8 全文与 §6 处的例外声明 + 本轮台账增量；ADR-011 第 1–3 轮已闭合项不重开。
> **结论**：`REJECT` / `mergeable: no` / `scope_exceeded: false`。

### BLOCKER（1 条 · 必须修复）

| # | critic 的问题 | 处置 |
|---|---|---|
| **B-1** | **AC8 第 6 条与 ADR-012 冲突**（且本轮明确不改 ADR-012）：AC8 第 6 条把 `handoff.json` 并入 ⇒ 关闭提交 = **60** 个文件；而 ADR-012 §5 第 5 步仍写「55 份」，其 §后果风险与 §已知限制两处明写「`handoff.json` 的重导出**当前无 owner**」并把 owner 指定为 change 0 / change A。⇒ **同一提交出现两个互斥答案**（55 vs 60；owner = 独立关闭提交 vs change 0/A），实施方无法判断；且既有守卫自称「真源 = ADR-012 §5」⇒ builder 下批按 012 实现即判红，目标场景（关闭 stale 窗口）直接失败 | ✅ **采纳 critic 的修法 (a)**（最小改动且在本轮范围内）：在 **AC8 第 6 条**加入**优先级声明** ——「本文第 2 条优先于 ADR-012 §5 第 5 步的『55 份』描述与其 §后果风险 / §已知限制的 owner 登记；`handoff.json` 的重导出归本文第 2 条的独立关闭提交，**不得**并入 change 0 / change A」；并把 **ADR-012 三处同步**登记为 **BL-7**（不改 ADR-012 的决策内容，避免越出本轮范围）。**未采纳 (b)**（撤回并入）：那会让「交付包里一半派生文件无 owner」的静默失配原样留下；**未采纳 (c)**（同批改 ADR-012 三处）：触及 012 的决策内容，需用户确认扩展范围。⚠️ 同时修正台账里「ADR-012 §5 与 AC1 **不再改** ⇒ 不再冲突」的错误断言（该断言在 handoff 归属上**不成立**）→ 改为「§5 的**时机**不再改；**归属**由 AC8 第 6 条的优先级声明裁定，三处文本同步挂 BL-7」 |

### SHOULD_FIX（6 条 · 全部已处理）

| # | critic 的问题 | 处置 |
|---|---|---|
| **S-1** | 第 2 条「投影恢复成功后的**第一个提交点**」二义：读法 (i) 任何提交 ⇒ 中间夹一个 doc 提交即**永久不可满足**；读法 (ii) 第一个**触及交付包路径**的提交 ⇒ 可满足且与既有守卫的 reproj 识别一致 | ✅ 改为读法 (ii) 的字面：「在投影恢复成功之后、**第一个触及交付包路径（artifacts / handoff）的提交**上」 |
| **S-2** | 第 1 条「运行终态 `project()` 的输出」**对 `handoff.json` 无所指**（`project()` 只写 `artifacts/*.json`；`handoff.json` 由 `handoff.py` 产生） | ✅ 第 1 条改为「运行终态投影（**两个入口**：`project.py` 与 `handoff.py`）」 |
| **S-3** | 第 2 条「状态全为 `M`」「不得增删条目」与第 5 条的「新增案例」场景未衔接（新案例产物首次入库必为 `A`） | ✅ 第 2 条补一句：「**新案例的产物在其引入提交入库**；关闭提交只改**已入库**的产物」 |
| **S-4** | 第 1 条量化「**对任意提交 C**」，第 2 条却只以「改动源图」触发 ⇒ 投影器实现变更同样使「已提交 == 重跑」不成立，但无关闭义务 ⇒ **判据红而无义务可闭** | ✅ ① 第 1 条的检查对象收窄为「**关闭提交**（第 2 条定义）与 **HEAD**」（否则任何历史坏提交永久红）；② 第 2 条触发源补为「**源图或投影器实现**的变更（以产物字节是否变化为准）」 |
| **S-5** | 第 7 条是**状态快照**（含 commit sha），随关闭提交而过期；放在 AC 的编号子项里会被读成「第 7 条判据」，而它没有可勾选判据 | ✅ **移出 AC8**，改写进 §已知限制（保留 BL-6 指针）；AC8 只留 6 条编号子项 |
| **S-6** | 台账自相矛盾：Q3 行标 ✅ 而「下一步 3」同批标 ⏳；实测该文件无内容判据与存在性断言 | ✅ Q3 行改为 ⏳ 并写明「**实现状态 = 未落地**」+「『步骤消失』目前**无任何可执行判据**」⇒ 该存在性断言是 builder 批次的**硬交付物** |

### NIT（4 条 · 全部已处理）

| # | critic 的建议 | 处置 |
|---|---|---|
| **N-1** | 第 2 条 `git diff --name-status` 未给 rev ⇒ 不带 rev 是「工作树 vs 索引」⇒ **恒空 ⇒ 判据恒假** | ✅ 改为 `git diff-tree --no-commit-id --name-status -r <sha>`（与既有守卫同一写法） |
| **N-2** | 「不得 `--allow-empty`」不可从历史取证（git 不记录该 flag） | ✅ 改为「**不得产生空提交**」 |
| **N-3** | 第 6 条混写两个文件的字段（`handoff.json` 内是 `design_hash`，`graph_hash` 在 artifact 信封内） | ✅ 改为「artifact 信封内的 `graph_hash` 与 `handoff.json` 内的 `design_hash` 分别失配」 |
| **N-4** | §6 例外声明保留轮次细节（属台账）；台账「第 4 轮结论见下节」无对应小节 | ✅ 例外声明改为「本次 **AC8** 修订经用户批准纳入本轮，并取代本文 §6 处的预算声明」（去轮次细节）；台账补上本节（第 4 轮结论） |

### critic 的验证建议（本轮采纳的项）

- ✅ 「关闭提交必须晚于 change A（强制时钟）」⇒ 已写进 **AC8 第 1 条的依赖句**（强制时钟未落地前第 1 条**不可判定**，因已提交产物的 `created_at` 是真实挂钟）。
- ✅ 「新增守卫须自建路径集（既有 `is_artifact_path` **不含** `handoff.json` ⇒ 单独的 handoff 提交会绕过识别器）」⇒ 记为 builder 批次的实现约束（连同存在性断言、内容判据、三条反例自检）。
- ⚠️ critic 标注其核验结论「**推断、未验证**」（只读审稿，未跑测试）⇒ builder 批次按其建议实跑并留证。

### 复审（只验 B-1 闭合）

- **B-1 闭合证据**：AC8 第 6 条已加优先级声明（本文第 2 条优先于 ADR-012 的「55 份」描述与其 owner 登记；`handoff.json` 归独立关闭提交；不得并入 change 0 / change A）⇒ **同一提交不再有两个互斥答案**（唯一答案：60 份 / 独立关闭提交 / 不得并入其它 change）；ADR-012 的三处文本同步已挂 **BL-7**（不改 012 的决策内容）。
- 本轮新增 diff = 上述 AC8 第 1/2/6 条的措辞修正 + 第 7 条移入 §已知限制 + §6 例外声明去轮次细节 + 本台账第 4 轮记录与 BL-7。
- **复审范围**：**只验 B-1 是否闭合**；S-1…S-6、N-1…N-4 已在本轮逐条处置，不重开。

## critic 复审结论（第 4 轮后的复审 · 用户批准的预算例外）

**结论**：`APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: true` ⇒ **B-1 已闭合，本轮新增 diff 未引入新 BLOCKER**。

### critic 的闭合论证（要点留痕）

| # | 论证 |
|---|---|
| 1 | **唯一答案落在规范面**：AC8 第 6 条明文裁定 `handoff.json` 归独立关闭提交、不得并入 change 0 / change A，并**逐处点名**被覆盖文本（ADR-012 §5 第 5 步「55 份」+ §后果风险 + §已知限制的 owner 登记）⇒ 不存在「整篇 ADR 笼统优先」的歧义 |
| 2 | **数量口径可核**：实测 `git ls-files 'workflow-transformer/design/*/artifacts/*.json' 'workflow-transformer/design/*/handoff.json' \| wc -l` → **60**（artifacts 55 + handoff 5）⇒ 与 AC8 第 5/6 条一致，与被覆盖的「55 份」不再并存为两个答案 |
| 3 | **owner 覆盖完整**：ADR-012 §已知限制的 owner = change 0 或 change A ⇒ **恰是** AC8 第 6 条禁止的两个候选，无第三个未覆盖 owner |
| 4 | **优先方向不与既有立场对立**：ADR-012 §5 早已把归属冲突登记为 BL-4 并**让位**给 ADR-011 AC8 ⇒ 本轮是兑现让位，不是新立冲突规则；AC8 第 4 条只留时序指针 ⇒ 只覆盖「归属/数量」，不动「时机」 |
| 5 | **残余漂移非静默**：BL-7 登记三处文本同步（含 owner / 触发条件 / 回退路径：不改则以 AC8 为准 ⇒ 可执行） |
| 6 | **误读有可执行判据先红**：既有守卫的硬约束 `("0","reproj")` + 「改夹具的提交不得同时改产物」⇒ 若实施方按 ADR-012 旧文本把重投影并进 change 0 / change A，既有守卫**判红**；仅「只刷 handoff」的窄误用在**旧**守卫里不红（正因 `is_artifact_path` 不含 handoff）⇒ 已在 builder 批次以**自建含 handoff 的路径集**补上 |

### 复审提出的 SHOULD_FIX（`scope_exceeded: true` ⇒ 归 planner 批次）

| # | 问题 | 处置 |
|---|---|---|
| **SF-1** | **同一处 `handoff.json` 归属冲突在 builder-facing 的「进入路径」文件里仍有残留**：`.rddf/improvements/design-e2e-flow.md:36` 仍写「五案例 × 11 份 = **55 份**」、`:150` 仍写「`handoff.json` 登记为 backlog（owner = change 0 或 change A）」；按 ADR-011 自己的原则（「blocked 必须落进『进入路径』文件」），只写在 ADR 里的优先级声明**尚未落到 builder 侧入口文件** | ⏳ 归 **planner 批次**：`.rddf/improvements/design-e2e-flow.md` 的 `:36` / `:150` 与 `.rddf/roadmap.md` 的 BL-4 行一并同步（与 BL-7 同一件事）。**不阻断**（ADR 决策面唯一 + 显式优先 + BL-7 挂账 + 另两个入口文件已一致 + 误读有守卫兜底） |

### 复审提出的 NIT（2 条 · 已处理）

| # | 建议 | 处置 |
|---|---|---|
| **N-A** | AC8 第 6 条的「给 **X3** 指定 owner」指针在 roadmap 内无对应项（roadmap 用 `BL-*` 编号），且「若不并入」分支已判为「并入」⇒ 指针惰性 | ✅ 改为「为『`handoff.json` 的重导出』指定 owner 与判据（**不得**指向 `ADR-012` 审稿台账里的 `X3` —— roadmap 用 `BL-*` 编号，无对应项）」 |
| **N-B** | §6 例外声明仍含日期与「本轮」等台账语汇 | ✅ 改为「✅ **AC8 修订经用户批准**：本次 AC8 修订取代本文 §6 处的预算声明……」（去日期与「本轮」） |

### 复审的两条「并发观察」（builder 侧处置）

| # | 观察 | 处置 |
|---|---|---|
| **O-1（成立）** | 内容判据只取**关闭提交**的字节，未覆盖 AC8 第 1 条写明的 **HEAD** ⇒ 关闭提交之后再改源图而不刷新时，路径集 / 存在性判据都不红 ⇒ **判别力缺口** | ✅ **已在 builder 批次修复**：内容判据现在对**关闭提交与 HEAD 两个**引用各跑一次「固定注入串重跑 → 逐字节比对」；HEAD 侧投影跑不出 artifact（载体未落地）时显式 `skipTest`（不可判定 ≠ 通过），关闭提交侧跑不出则**判红**（关闭提交不可能由投影产生） |
| **O-2（不成立）** | 观察称「存在性断言在**当前 HEAD 就是红的**（change 0 = `66befd0` 已落地，关闭提交尚不存在）」 | ⚠️ **该判断不成立**：critic 自述「只读审稿，未实跑测试」；builder 实测 `identify_steps()` ⇒ `012 = 66befd0`、`0 = None`（识别器把 012 的提交**排除**在 change 0 之外，否则 012 自身会被误判为 change 0）⇒ 存在性断言当前**不触发**（绿且非恒真：违规 B 实测会红）。**记录该分歧**（critic 的推断基于未读排除逻辑的实现） |

## 预算与状态

- 已用：oracle 2 轮（尽）；critic **3 轮**（第 3 轮经用户批准）。
- **追加（2026-12-13 用户批准）**：oracle **第 3 轮**（BL-4 定向裁决，判定 `APPROVE`）→ critic **第 4 轮**（定向复审，判定 **`REJECT` / `mergeable: no`**，1 BLOCKER + 6 SHOULD_FIX + 4 NIT）→ **复审 1 轮**（判定 **`APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: true`** ⇒ **B-1 已闭合，零 BLOCKER**）。**只审 AC8 与本轮增量**；AC1–AC7 的松紧不动。
- 结论：第 3 轮 `APPROVE_WITH_CONDITIONS`；第 4 轮 `REJECT`（BLOCKER 已闭合并经复审确认）；**复审 `APPROVE_WITH_CONDITIONS` / `mergeable: yes`**。
- §6 状态（**10 项**）：architect 侧 6 项完成；planner 3 项完成；**builder 1 项完成**（`.gitignore`，commit `5fd5b3a`）⇒ **全部完成**。
- **ADR Status：`Accepted`**（2026-12-13）—— 四要素齐 ✅；oracle + critic 双审完成且 critic 报过的 BLOCKER 已闭合并经 1 次复审确认 ✅；关联 change `design-projection-hardening` 已落库 ✅；审稿报告落盘且 ADR 元数据有指针 ✅。
  - ⚠️ **不适用「真实模型垂直切片」**：该条出自 `ADR-001` §「**本文档自身的签批判据**」（**自指**），且 oracle 的裁定范围是 **ADR-001/003/009**；若读成全局规则，则 `design-projection-hardening` → 垂直切片 → `Accepted` → `design-projection-hardening` **成环** ⇒ 整条链无法启动 ⇒ 故 011 按其**自身**的前置（§6 十项完成 + 审稿闭合）转换。**记录该判断**，供下一轮 review 复核。
- `design-projection-hardening`：**门禁已解**（§6 十项完成 + 本 ADR 转 `Accepted`）⇒ 可开工（落地顺序仍受 `ADR-012` §5 约束：change A 必须早于 change 0）。
- **未随本轮落地的硬交付物**（builder 批次，`compiler/tests/test_landing_order.py`）：① 存在性断言「change 0 已落地 ⇒ 关闭提交必须存在」；② 内容判据（固定注入串重跑 `project.py` + `handoff.py` ⇒ 与提交内容逐字节相等）；③ 路径集判据（关闭提交的 `diff-tree` 路径集 == 60 文件 glob 全集、状态全为 `M`）；④ 三条反例自检（空提交 / 只刷子集 / 步骤消失各须判红）。⚠️ 既有 `identify_steps()` 的 `is_artifact_path` **不含** `handoff.json` ⇒ 新断言须**自建路径集**，否则「handoff 单独一个提交」会绕过识别器。
