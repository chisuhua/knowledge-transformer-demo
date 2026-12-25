# ADR-design-001 偏离表拆分 · G4 批 1 落点裁决（architect）

> **依据**：Gate G4 裁决（`67585f8`，`.rddf/reviews/doc-layer-g3-g4-ruling.md`）—— 批 1 = `adr-governance-debt` #7：D 条目细节**迁入机制文档**（不新建 ADR），`D_TABLE` 锚点同批核验。
> **性质**：architect 裁决（落点钉死 + 迁移形态硬约束）。**不实施迁移**——迁移文本与守卫改动归 builder 的 `adr-governance-debt` change（批次 1）。
> **审稿**：oracle 第 1 轮 `REJECT`（B1–B6）→ 本稿逐条修订（见 §5「审稿记录」）；定向复核见该段。

## 1. 受管 D 编号（穷举）

### 1.1 判定口径

- **单位 = Unicode 字符数**，即 Python `len(line)`（与守卫实现同口径）。
- **阈值**：D 数据行（由 `compiler/tests/test_predicate_source.py:229` 的 `D_ROW_RE = ^\|\s*(?:\*\*)?D(\d+)(?:\*\*)?\s*\|` 匹配的行）**单行 > 500 字符** ⇒ 受管，必须迁出 ADR-001 偏离表。
- **未超阈值的行留表**（原样保留：`源方案条目` / `本文取舍` / `理由` / `归属` 四列语义不变）。
- **口径收敛声明**：已批准 improvement #7 原文的规则为「> 500 字符 **或** 承载独立决策推导」；本裁决把受管判定**收敛为纯行宽**（字符 > 500），不再用第二析取支。理由：第二支不可机判（阈值不可点数），且留表行本身仍是偏离登记；objective §2 D2 的可机检判据 =「行宽上限断言」。⇒ **须由 planner 同步 improvement 注记**（见 §4）。

### 1.2 字节 vs 字符（解释 improvement 的「16 候选」）

improvement 里记的「2026-12-25 实测候选 16 行」是按 **UTF-8 字节数**（`awk length`）统计；本裁决统一为字符数后，**恰好 10 行超阈**，另有 6 行字节超阈而字符未超阈 ⇒ 留表：

| D 编号 | 字符数 (`len`) | UTF-8 字节 | 去留 | 理由 |
|---|---|---|---|---|
| D27 | 449 | 827 | **留表** | 字符未超阈（最长留表行） |
| D28 | 377 | 725 | **留表** | 字符未超阈 |
| D11 | 385 | 720 | **留表** | 字符未超阈（且已由 ADR-012 闭合的历史登记） |
| D19 | 315 | 576 | **留表** | 字符未超阈 |
| D10 | 298 | 545 | **留表** | 字符未超阈 |
| D17 | 312 | 540 | **留表** | 字符未超阈 |

其余留表行（`D1–D9、D12–D16、D20、D22`，16 行；与上表 6 行并为 §1.4 的 22 个留表行）字符均 ≤ 500 ⇒ 留表。

### 1.3 受管清单（穷举 = 10 行）与逐 D 落点

| D 编号 | 字符数 | 落点文件 | 目标小节（精确） |
|---|---|---|---|
| D18 | 550 | `docs/architecture/design-e2e-patch-protocol.md` | §4（并入「关键约束」列表、紧邻 `.pyc` 抑制条；**不新增 `##` 节**） |
| D21 | 631 | `docs/architecture/design-e2e-patch-protocol.md` | §3（三步序列与 `"待派生"` 段，合并） |
| D23 | 556 | `docs/architecture/design-e2e-predicates.md` | §10（P9） |
| D24 | 824 | `docs/architecture/design-e2e-predicates.md` | §3（P2 / P2c） |
| D25 | 1494 | `docs/architecture/design-e2e-patch-protocol.md` | §3（鉴权矩阵落点；与既有三步序列合并） |
| D26 | 1133 | `docs/architecture/design-e2e-patch-protocol.md` | §3（与 D25 同批、互为前置） |
| D29 | 1326 | `docs/architecture/design-e2e-patch-protocol.md` | §5（隔离契约） |
| D30 | 854 | `docs/architecture/design-e2e-predicates.md` | §10b（P10；D30③ 以 P10 表一行补入，行内指针引 patch-protocol §4） |
| D31 | 2345 | `docs/architecture/design-e2e-patch-protocol.md` | §1 / §2（键集与 runner 回填）+ **§3 末尾**（D31④：域侧落点 / 局部偏离 / 接线点；普通段落或列表条，**不新增 `##` 节**） |
| D32 | 1093 | `docs/architecture/design-e2e-patch-protocol.md` | §5（隔离契约 读侧） |

**落点理由（一句，按「该文档自述用途 + 内容主题」就近）**：

- **predicates**（自述：全部机判谓词的唯一真源；判定式与查表）：D23 → P9（三维析取/集合相等/`data_ownership` 必填）、D24 → P2/P2c（求值图与快照锚定）、D30 → P10（`Invalidated(c)` 范围）。
- **patch-protocol**（自述：角色输出 = 结构化 patch；提交规则；鉴权矩阵落点；事件台账；隔离契约）：D18（参考树零写入/沙箱回归）、D21（内核派生与三步序列）、D25 + D26（写权与取值口径，互为前置 **不得分家**）、D29（写侧隔离）、D31（信封键集与 `g2_rev`）、D32（读侧隔离）。
- **不落 `design-e2e-stage-validation.md`**：该文档自述只定「每阶段允许创建什么、允许跑哪些不变量、GATE 卡什么」，不含运行/沙箱约定（第 1 轮 oracle 指认的错配已纠）。
- **不落 ADR**（G4：不新建 ADR；迁回原归属 ADR 亦属越界，排除）。

### 1.4 未迁行（留表，穷举）

`D1`–`D17`、`D19`、`D20`、`D22`、`D27`、`D28`（均 ≤ 500 字符）。复算最大者 = D27（449）。

## 2. 迁移形态（硬约束，builder 须逐条满足）

### 2.1 指针行模板（ADR-001 表保持 5 列原样）

ADR-001 偏离表 5 列 = `# | 源方案条目 | 本文取舍 | 理由 | 归属`。受管 D 行**缩为一行指针**（保留 D 编号，不重排、不复用）：

```
| D<n> | <源方案条目：保留或压缩> | <一句偏离事实>；细节见 `<机制文档路径>` §<精确小节> | <一句核心理由（不含展开推导）> | <原归属 ADR / 文档> |
```

- 必须保留：**D 编号**、**一句偏离事实**（`本文取舍` 列）、**归属**（原归属 ADR/文档）；
- `len(line) ≤ 500`（字符数）；剥离行内代码后**恰 6 个 `|`**（过 `test_doc_tables_column_consistent`）；
- 迁移后 `D<n>` 仍可由 ADR-001 单跳解析（满足 ADR-001「只读 ADR 即知归属」与转正签批判据「每条有归属」）；
- 指针行 `§<精确小节>`：多小节者写全部（如 D31 → `§1 / §2 / §3`）。

### 2.2 「合并补缺」而非整行追加（逐 D 细则）

**总则**：

1. 目标小节**已覆盖**的条款**不重复写正文**（只补出处/来源注或核对一致）；只补该小节尚未覆盖的条款。
2. **历史状态/已作废陈述不迁入现行规定区**（如 D29 归属列里「读侧开放项 待另立」已被 `ADR-design-013` 结案）⇒ 由 ADR-001 指针行一句交代（「历史状态，已由 `ADR-design-013` / D32 结案」）。
3. **不得**改动目标文档既有规则措辞去迎合 D 行旧摘要（各自以归属 ADR 为准）；相同段落已有更严口径时**保留更严者**。
4. 迁入文本里指向 ADR-001 旧行号的相对表述（如「本文 `:105`」）改为非行号表述（如「`ADR-design-001` 约束 4（现见 patch-protocol §5）」）——属定位修复，不算改语义。
5. **禁止新增、删除或重排 `design-e2e-patch-protocol.md` 的 `## 1.`–`## 7.` 编号章节**（保 `ADR-design-001` 约束 4 / AC7 / D27 与 `ADR-design-002` / `ADR-design-013` 的 §4/§5/§6 引用不变）；所有「新增一条落点」一律写为对应既有 `##` 小节内部的列表条目或独立段落，**不用 `##` 级新标题**。

**逐 D**：

- **D18** → `patch-protocol` **§4**（并入 `:107` 起的「关键约束」列表、紧邻 `:111` `.pyc` 抑制条同列表内，作列表条目或段首加粗标题，**不另立 `##` 编号章节**）。`.pyc` 口径沿用 `:111`、不另写第二份；沙箱规则须与 `ADR-design-011` §4 一致：**必须**带「先满足 `git diff --quiet`，否则改用 `tar` 变体」的前置——**不得**迁入比归属 ADR 更松的无前置 `git write-tree` 命令变体。
- **D25 + D26** → `patch-protocol` §3（与既有三步序列合并）。两者**不得分拆到两份文档**（互为前置）；`id` 分配 / `set_field` / `status=defaulted` 口径留在 §3；`predicates` §5（P4）如需同步，只补一行指针（「架构选型题 `status=defaulted` 的 `basis` 限制见 patch-protocol §3（D26）」）。**禁止**顺手抹平 `patch-protocol:61`（回 S4 EVALUATE）与 `ADR-design-010`（回 S1/G1）的既有措辞差异——该差异**不属本迁移裁决范围**，若确有冲突须另立裁决。D25③ 的 I12⑦ 图侧判据（主体准入 / `proxy_note` id 引用）**不在 §3 鉴权矩阵展开定义副本**（判据出处为 `ADR-design-010` §4 I12⑦）；§3 只合并写权（`conditional_grants`）条款 + 指向 `ADR-design-010` §4 I12⑦ 的指针；逐 D 对照表（§2.6）的「既有已覆盖位置」允许登记该 ADR 条款。
- **D21** → `patch-protocol` §3（与 `"待派生"`、三步序列、`costs` 空处置合并；规范化细节指向 `ADR-design-010` §2，不另造副本）；核对 `ADR-design-010` 既有错误码（如 `MISSING_OPTION_COSTS`）与「不 reopen G2 / 不消耗用户额度」口径**不丢**。
- **D23 / D24 / D30** → `predicates` §10（P9）/ §3（P2·P2c）/ §10b（P10）。该三节已覆盖的条款只补缺项 + 出处注（**不新增重复表行**）；`predicates` 只收「判定式与查表」，**理由/代价/历史否决推导不进 `predicates`**（守其自述分工）——压缩后留在 ADR-001 指针行的「理由」列或指向归属 ADR 既有段落。D30③（I13 事件定位）作为 §10b P10 表的一行（或并入既有基线行）补入，行内以指针引 `design-e2e-patch-protocol.md` **§4**（`:118` 已有 `c.info_snapshot_hash` 定位口径，不整段复制）；D30 唯一主落点仍是 `predicates` §10b。所有 `predicates` 改动后按该文档 §12.2 同步 §1 总表「决策出处 / 真源小节 / 主要引用方」三列。
- **D29 / D32** → `patch-protocol` §5（合并入既有 2026-12-23 追加段；细节引 `ADR-design-002` §4.4 / `ADR-design-013`，不整段双写）。
- **D31** → `patch-protocol` §1 / §2（键集封闭并集、正整数、拒绝集、runner 回填、不回喂 K3、`patch_applied` 不追加）**合并补缺**；**必须新增一条落点 = §3 末尾**（普通段落/列表条，不新增 `##` 节）承载 D31④：域侧纯函数落点 `workflow-transformer/design/`、`kernel/**` 零 design 词汇、对 `ADR-design-011` §1「patch 鉴权归 kernel」的局部偏离、`examples/design-e2e/harness.py` 的 `_run_phase` 接线点；该指针行「细节见」写 `§1 / §2 / §3`。

### 2.3 定义式禁写集与既有守卫（点名完整集，别只测 `GUARDED_FORMS`）

- 迁入文本**不得**复制谓词定义式 ⇒ 用谓词编号指针；但禁写集**不止** `GUARDED_FORMS`（G-a…G-h + G-l）：还包括
  - **G-i**（I12 激活口径规范串同形：`test_i12_activation_wording_is_single_sourced`，四处落点含 `ADR-design-010` / `ADR-design-009` / `predicates` P5.2 / `stage-validation` S4 行）；
  - **G-j**（`options[chosen]` / `options[c.chosen]` 旧式，`INDEX_STYLE_FORMS`；`test_no_index_style_option_lookup_outside_truth_source` 与 `..._in_code`）；
  - **G-k**（P7 代码侧单实现 AST 守卫，`test_p7_*` 系列）。
- 迁入 `predicates` 会触碰该文档表格：`test_doc_tables_column_consistent` 要求表格列数一致 —— 不要把 5 列的 D 行形态带进去。
- 10 行原行文本身实测不含 `GUARDED_FORMS` / `INDEX_STYLE_FORMS` / `I12_STALE` 子串（oracle 复核），但迁移后须重跑。

### 2.4 `D_TABLE` 锚点：**不许改路径**（对 G4 该句的 architect 解释）

- `D_TABLE = ADR_DIR / "ADR-design-001-e2e-flow.md"`（`compiler/tests/test_predicate_source.py:228`）**保持不变**；`registered_d_numbers()`（`:261-264`）仍只从 ADR-001 读取；
- 指针行以 `| D<n> |` 开头 ⇒ `D_ROW_RE` 原样匹配 ⇒ `registered_d_numbers()` 仍为 D1–D32（`test_d_table_non_empty`、`test_referenced_d_numbers_are_registered` 不需改判据即绿）；
- **G4 的「`D_TABLE` 锚点同批迁移」在本形态下解释为**：同批核验「`D_ROW_RE` 对指针行仍匹配、注册集仍完整、守卫全绿」（同步守卫注释/说明），**不改 `D_TABLE` 指向、不改读取范围、不做多文件并集**；
- 明确排除：把 `D_TABLE` 改指机制文档（会掉 D1–D17 等全部注册号 ⇒ 当日必红）；在机制文档里重造 `| D<n> |` 表（回到「重排版 D 表」，且违背 ADR-001 偏离登记唯一真源）；物理删除 D 行。

### 2.5 行宽守卫规格

- **落点**：`compiler/tests/test_predicate_source.py` 内新增独立纯函数（复用 `D_TABLE` / `D_ROW_RE`）+ 测试方法；**不分配 G-x 编号、不改 `predicates.md` §11 表、不改 `implemented_guard_ids()`**。
- **选择器**：只认 `D_ROW_RE` 匹配的 D 数据行 —— ADR-001 元数据表行（`| 关联 change | … |`，实测 516 字符）与非表格长行不在受检范围。
- **边界**：`len(line) ≤ 500` ⇒ 绿；`= 501` ⇒ 红。
- **反例自检**：合成 501 字符 D 行 ⇒ 报出；合成 500 字符 ⇒ 通过；受检集非空断言（防恒绿）。

### 2.6 语义保真证据

builder 在 `.rddf/reviews/` 交**逐 D 条款对照表**（每受管 D 的每个子句 ↔ 落点 `文件:小节` / 既有已覆盖位置 / 「不迁」理由），作为「不改任何决策内容」（G4 已确认）的可审证据。

### 2.7 change 文档同步

builder 同批重写 `openspec/changes/adr-governance-debt/design.md`（去掉 #7 的「阻塞」表述、落穷举去留表与逐 D 落点小节）并在 `openspec/changes/adr-governance-debt/tasks.md` 增加 #7 Task。

### 2.8 分支合并顺序与守卫全绿清单

- 若 `2a2da40`（`openspec/adr-governance-debt` 的 #11/#12）与 `8c9effc`（`openspec/doc-layer-semantics` 的 #4/#5/#6/#9/#10）先合入，则批 1 须在**最新目标分支**上实施并全量回归（守卫以新版 `test_adr_metadata.py` + 新建 `docs/README.md` / `docs/architecture/doc-terminology.md` 为准）。
- 迁入 `docs/architecture/**` 的文本仍受 `docs/README.md` 的唯一冲突顺序约束（`docs/adr` > `docs/architecture`）：D 行旧摘要与归属 ADR 不一致时，**以归属 ADR 为准**。
- **全绿清单（点名，不笼统写「全量」）**：
  - `test_predicate_source.py`：`test_no_definition_copies_outside_truth_source`（G-a…G-h、G-l）、`test_g_l_reverse_selfcheck`、`test_all_guarded_forms_actually_present_in_truth_source`、`test_i12_activation_wording_is_single_sourced`（G-i）、`test_no_index_style_option_lookup_outside_truth_source` / `..._in_code`（G-j）、`test_p7_*` 系列（G-k）、`test_doc_tables_column_consistent`、`test_d_table_non_empty`、`test_referenced_d_numbers_are_registered`、`test_section_11_guard_ids_equal_implemented_ids`、新增行宽守卫与其自检；
  - `test_adr_metadata.py`（含 `2a2da40` 新增的 #11 判据与 #12 必备章）、`test_research_snapshot_integrity.py`、`test_knowledge_predicate_source.py`；
  - 全量回归：`compiler/tests`、`design/knowledge/plan/exec/tests`、`poc/unified-layer-stack/tests`、`sha256sum -c`（fixtures 7/7；research 侧 12/12）。

## 3. 非目标

- 不新建 ADR、不新造文档层（G4 明文）。
- 不重写 D 编号、不触碰 D 表之外的 ADR-001 正文。
- 不处理 `doc-layer-semantics` #7（限定前缀收敛，G4 批 2）。
- 不顺手修正机制文档既有措辞差异（如 `patch-protocol:61` 与 `ADR-design-010` 的回退措辞）——若疑冲突另立裁决。

## 4. 交 planner 同步的事项（architect 不越权改 `.rddf/improvements/`）

1. improvement #7 规格的「行宽阈值」单位=字符（与 §1.2 的 16→10 差异说明）；
2. 受管判定收敛为纯行宽（放弃「或承载独立决策推导」第二析取支）；
3. AC「剩余行均为偏离事实且单行长度不再超过可读阈值」补注：受管 D 行缩为**一行指针**，保留一句偏离事实 + 归属 + 细节指针；
4. 更新 §What Changes #7 的状态与落点表述（机制文档 = `design-e2e-predicates.md` / `design-e2e-patch-protocol.md`，不含 stage-validation）；
5. improvement AC「`D_TABLE` 锚点随之更新 / 同批迁移」与 objective D2「`D_TABLE` 锚点随迁」补注：指针行留表形态下 **`D_TABLE` 路径不变**，按本裁决 §2.4 同批核验（防 AC 字面歧义）。

## 5. 审稿记录

### oracle 第 1 轮 `REJECT`（2026-12-26）→ 逐条处置

| finding | 处置 |
|---|---|
| **B1** `D_TABLE` 迁移与指针行自相矛盾（改指单文件必红 / 多文件并集无定义） | **已修**：§2.4 钉死 `D_TABLE` 路径不动 + `D_ROW_RE` 对指针行仍匹配 + 对 G4 该句给 architect 解释；明确排除改指 / 并集 / 重造 D 表 / 物理删行 |
| **B2** 口径偷换（第二析取支被弃未声明）、16 候选字节/字符差异未交代、病句、`design.md` 未要求重写 | **已修**：§1.1 显式声明收敛并列入 §4 交 planner；§1.2 逐行去留表（6 个字节超阈行 + 字符数/字节数）；§1.4 穷举留表行（修掉「中的未列入者」病句）；§2.7 要求同批重写 `design.md` / 加 Task |
| **B3** 「写进对应小节并标来源」是纯追加，目标文档已有同文 ⇒ 双写/复活作废口径（D30/D31/D18/D29） | **已修**：§2.2 总则（合并补缺 / 不迁历史状态 / 不动既有措辞 / 改相对行号）+ 逐 D 细则（D30 只补缺；D31 ④ 新增落点；D18 对齐 ADR-011 §4 带 `git diff --quiet`；D29 历史状态只在指针行交代） |
| **B4** 逐 D 落点错配（D18→stage-validation；D25+D26 强拆；D21 混杂；D25③ 判据塞鉴权矩阵） | **已修**：§1.3 改为「predicates = D23/D24/D30；patch-protocol = D18/D21/D25/D26/D29/D31/D32」，并精确到小节；D25+D26 同居 §3、D21 整体落 §3、D18 落 patch-protocol §5；`stage-validation` 不再作为落点（并在 §1.3 说明） |
| **B5** 守卫规格不全（选择器误伤元数据表 516 字符行、漏反例自检、G-x 编号边界、G-a…G-l 非全集、表格列数/I12 守卫未点名、未覆盖 `2a2da40`/`8c9effc` 守卫） | **已修**：§2.5 选择器只认 `D_ROW_RE` 行 + 边界 500/501 + 反例自检 + 受检集非空 + 不占 G-x 编号、不改 §11/`implemented_guard_ids()`；§2.3 点名 G-i / G-j / G-k；§2.8 给点名全绿清单与分支合并顺序 |
| **B6** 指针行过窄 ⇒ 丢掉偏离事实与归属 ADR（违反 ADR-001「只读 ADR 即知归属」） | **已修**：§2.1 给 5 列硬模板（D 编号 + 一句偏离事实 + 细节指针 + 一句核心理由 + 原归属），并保留 6 个 `|` 与 ≤ 500 约束 |

**其他**：oracle 披露其在复核中尝试只读命令 `git branch -a --contains 2a2da40` 被权限拒绝（未绕过），据此仅以 `git log --all` / `git show` 确认 `2a2da40` / `8c9effc` 不在当前工作树 HEAD（`ae19492`）上，具体分支名交由本会话核对：`2a2da40` 在 `openspec/adr-governance-debt`，`8c9effc` 在 `openspec/doc-layer-semantics`（worktree `.rddf/wt/doc-layer-semantics`）。

### 定向复核 · 第 2 轮 `REJECT`（2026-12-26）

B1/B2/B5/B6 已闭合；B3/B4 残留 3 处落点未定 + 新引入 1 个节号/重排风险 → 本轮 4 处定点修改：

| finding | 处置 |
|---|---|
| 新 BLOCKER：D18 钉 `§5` 与 `.pyc` 条（`§4`）互斥；「新增小节」未禁 `##` 编号节 ⇒ 可静默打断 `§5`/`§6` 真源锚点 | **已修**：§1.3 D18 改 `§4`（并入关键约束列表）；§2.2 D18 同步；§2.2 总则 +第 5 条「冻结 `## 1.`–`## 7.` 编号章节、新增落点只用列表条/段落」 |
| B3/B4 残留：D31④ 仍写「§2 或 §3 末尾」 | **已修**：钉死 **§3 末尾**；§1.3 与 §2.2 D31 同步；§2.1 补「多小节写全部（D31 → §1 / §2 / §3）」 |
| B3/B4 残留：D30③ 保留「若不适合 P10 表」自由分支 | **已修**：固定为「§10b P10 表一行补入（或并入既有基线行），行内指针引 patch-protocol §4（`:118`）」 |
| B4 残留：D25③ 的 I12⑦ 判据去向漏写 | **已修**：§2.2 D25+D26 条末补「I12⑦ 图侧判据不在 §3 展开定义副本；出处 = `ADR-design-010` §4 I12⑦；§2.6 对照表允许登记该 ADR 条款」 |

（低优先项一并采纳：§1.2 删汇总行改表下注；§4 增第 5 条 `D_TABLE` 注记请求。）

### 定向复核 · 第 3 轮 `APPROVE`（2026-12-26）

oracle 第 3 轮只核第 2 轮 4 处定点修改 + 2 处低优先：**4 处均已落字、相互一致，无新矛盾 / 无未闭合 BLOCKER** ——

- D18 落 `§4`（并入「关键约束」列表、紧邻 `.pyc` 条；与 `design-e2e-patch-protocol.md:107/111/128` 实际结构吻合）+ §2.2 总则第 5 条「`## 1.`–`## 7.` 编号冻结」三处口径一致；
- D31④ 钉死 `§3 末尾`、§2.1 多小节指针约定与 §2.2 D31 的 `§1 / §2 / §3` 逐字一致；
- D30③ 固定为 `§10b` P10 表一行（或并入既有基线行）+ 行内指针引 patch-protocol §4（`:118`）；
- D25③ 的 I12⑦ 判据去向已补（不在 §3 展开定义副本；出处 `ADR-design-010` §4 I12⑦；§2.6 对照表允许登记该 ADR 条款）；
- 低优先：§1.2 表下注已收紧为 `D1–D9、D12–D16、D20、D22`（16 行）与 6 行表并为 22 个留表行；§4 增第 5 条 `D_TABLE` 注记请求。

**裁定**：受管 D 编号清单、逐 D 落点与迁移形态硬约束已具备交 builder 实施的条件。按 G4（`doc-layer-g3-g4-ruling.md:95`）下一步走 arch 档 critic；planner 同步 §4 清单与 builder 开工均在 critic 之后。

### critic（arch 档，2026-12-26）`APPROVE`

- `mergeable: yes` / `scope_exceeded: false` / 无 BLOCKER / 无 SHOULD_FIX；
- 逐条核：与 G4 裁决一致、落点与三份机制文档实际结构一致（patch-protocol §1–§7 编号、predicates §3/§5/§10/§10b、stage-validation 自述）、守卫口径与 `test_predicate_source.py` 现状一致、§4 交接 5 项覆盖 improvement 全部需同步原文；
- 2 条 NITS 已顺手修：文内 `ADR-010` 统一为 `ADR-design-010`（4 处）；`:87` 叠字「出处出处注」→「出处注」；
- 验证建议（交 verifier）：独立复算 `len(line)` 字符数与 10/22 去留；迁移后按 §2.8 全绿清单回归；§2.6 对照表抽 D25+D26 与 D31④ 核对。
