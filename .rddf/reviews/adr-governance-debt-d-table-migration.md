# adr-governance-debt #7 · ADR-001 偏离表迁移逐 D 条款对照表（builder 证据）

> 依据：`.rddf/reviews/ADR-design-001-d-table-split-ruling.md`（architect 落点裁决，oracle 3 轮 + critic arch 档 `APPROVE`）。
> 分支：`openspec/adr-governance-debt`（本 commit 含 #11/#12 前置提交 `2a2da40` 与 master 合并 `d2d83ef`…`d19313c`）。
> 用途：§2.6 语义保真证据 —— 每条受管 D 的每个子句 ↔ 落点 `文件:小节` / 既有已覆盖位置 / 「不迁」理由。

## 1. 受管清单与迁移结果

- **判定口径**：`D_ROW_RE` 匹配的 D 数据行，单行 `len(line) > 500` Unicode 字符 ⇒ 受管。
- **受管 = 10 行**：D18 / D21 / D23 / D24 / D25 / D26 / D29 / D30 / D31 / D32。
- **留表 = 22 行**：D1–D17、D19、D20、D22、D27、D28（未改动）。
- **ADR-001 迁移后**：10 行缩为 5 列指针行（`# | 源方案条目 | 本文取舍 | 理由 | 归属`），均 ≤ 500 字符、剥离行内代码后恰 6 个 `|`；保留 D 编号与原文归属。
- **未新建 ADR、未新增文档层、未新增/删除/重排 `patch-protocol` `## 1.`–`## 7.` 编号章节**；`D_TABLE` 路径不变（`test_predicate_source.py` 仍读 `ADR-design-001-e2e-flow.md`）。

## 2. 逐 D 条款对照

| D | 原 D 行子句（摘要） | 落点 / 既有覆盖 | 不迁或改写说明 |
|---|---|---|---|
| **D18** | 参考树回归须在临时沙箱运行 | **`design-e2e-patch-protocol.md` §4「关键约束」新增「参考树回归沙箱」条** | — |
| | 沙箱取自当前工作树而非 `HEAD`（`tar` / 暂存态 `git write-tree`） | 同上（含 `tar --exclude='__pycache__'` 命令；`git write-tree` 变体须先满足 `git diff --quiet`，否则改用 `tar`） | 与 `ADR-design-011` §4 对齐；不迁入比归属 ADR 更松的无前置变体 |
| | `PYTHONDONTWRITEBYTECODE=1` 适用范围同 ADR-011 §4（所有加载 `.py` 进程含子进程） | 既有 `design-e2e-patch-protocol.md` §4「`.pyc` 抑制范围」条（不双写） | 已有更完整现文，保留不重复；指针行指向 §4 覆盖两口径 |
| | 禁止自动化脚本对 `workflow-transformer/` 执行 `git checkout` / `git clean` | §4 新增条末句 | — |
| | 理由（checkout 非 pristine / HEAD 假绿） | ADR-001 指针行「理由」列压缩；详文见 `ADR-design-011` §4 | 理由不迁机制文档（机制文档记义务） |
| **D21** | 架构选型题是 `options[].consequence` 归 Driver / `options[].impact[]` 归 Specifier 的例外，由内核 S4 派生 | 既有 `patch-protocol` §3 三步序列 ①②③（已有） | 既有已覆盖，不重复写正文 |
| | `label` 含 `OPTION.id`、`difference` 按 Unicode 码位序规范化、`consequence` 按 `costs` 原序拼接 | **`patch-protocol` §3 新增「派生细则与空 `costs`」条** | 细则指向 `ADR-design-010` §2，不另造副本 |
| | `costs` 为空数组 ⇒ 整次物化 FAIL 回 S3 补，不得占位 / 跳过候选 | 同上（含 `MISSING_OPTION_COSTS`、不 reopen G2、不消耗用户额度） | 「不得跳过候选」与 D24 去过滤形态一致 |
| | 理由（时点已过、强行补写＝冒充用户价值后果） | ADR-001 指针行「理由」列 | 决策理由留指针行 / 归属 ADR |
| **D23** | G2 条件 1 升为三维析取（`decomposition` ∨ `mechanisms` ∨ `data_ownership`） | 既有 `design-e2e-predicates.md` §10 P9 定义块（已有） | 既有已覆盖；本轮加「出处」注（偏离 D23 / ADR-012） |
| | 第三维载体 = `OPTION.data_ownership`（必填、`minItems ≥ 1`） | `predicates` §10 表「三个维度」「空值」行（已有） | 既有已覆盖 |
| | 三维同一判定口径：集合相等比较，禁语义分类式比较；规范化（顺序/重复不影响，大小写/空白不归一） | `predicates` §10 表「判定口径」行（已有；亦在 `GUARDED_FORMS` G-g 守卫） | 既有已覆盖；不复制到 ADR 指针行 |
| | 理由（源方案在 OPTION 行 / DESIGN 行无字段 ⇒ 本仓选载体登记） | ADR-001 指针行「理由」列 | 决策理由不进 predicates（其自述分工） |
| **D24** | 废「物化时过滤违反候选」；改全候选入题 + 选择期阻断 + 快照锚定披露 | 既有 `predicates` §3 P2（求值图 `G` 表 + §1 总表 P2 行）；§3「与 ADR-010 §1 的关系」行 | 既有已覆盖；本轮给 P2 表加「出处」注（偏离 D24） |
| | `options[]` = `OPTION` 全集；阻断集 = P2c（当前图）；披露/条件 4 期望集 = P2（事件绑定快照图） | `predicates` §3 P2c 定义 + §1 总表 P2/P2c 行（已有） | 既有已覆盖 |
| | P2 增加「求值图」参数；旧无参写法作废 | `predicates` §3 P2「求值图 `G`（必填）」行 + 文下 ⚠️（已有；守卫 G-b） | 既有已覆盖 |
| | 配套（`graph.schema.json`、P7、P2b、I14 真空等推导） | `ADR-design-010` §1（决策真源）与指针行「理由」列摘要 | 推导/理由不进 predicates；不复制到机制文档 |
| **D25** | ① allowlist 条件化写集（`writer=kernel` ∧ P7 ⇒ 内核可写 `id` / `options[]` 子字段 / 节点级字段）；值层题同名不变 | **`patch-protocol` §3 新增「写权分类与条件化写集（偏离 D25）」条**；完整分类指向 `ADR-design-010` §2.1 | 机制文档只留写权落点与指针，不造第二份字段分类表 |
| | ② 显式覆写 S1 归属（`question`/`deadline_stage`/`default_if_silent` 原判给 S1 specifier） | 同上（含「原判给 S1 specifier ⇒ 对架构题时序倒置」） | — |
| | ③ 主体（`decider`/`beneficiary`/`proxy_note`）归 S4 作者写；三条图侧判据（主体 ∈ SH.id、decider 的 SH `can_express=true`、`proxy_note` 非空且只引受益人 `V-*`/`N-*` id） | **`patch-protocol` §3 新增「主体准入（偏离 D25③）」条**，但判据真源仍 `ADR-design-010` §4 I12⑦ | 按裁决：§3 不展开 I12⑦ 定义副本，只留指针；逐 D 对照表登记归属 ADR 条款 |
| | ④ 新增错误码 `ARCH_SUBJECT_UNDERIVABLE`（图级：无 `can_express=true` 的 SH） | `patch-protocol` §3 新增主体准入条末句（并已在 §3 重评触发点提及） | — |
| | 理由（七字段无写者/无判据；派生路均否） | ADR-001 指针行「理由」列 + `ADR-design-010` §2.1 | 理由留归属 ADR |
| **D26** | ① `default_if_silent` := `recommendation.option`（定义式） | 既有 `patch-protocol` §3 三步序列 ③（已有）；新增条不重写 | 既有已覆盖 |
| | ② 架构题 `status=defaulted` 仅当 G2 事件 `basis=self_approved`（`silent_default` 不适用；`--events` 缺失记 `skipped`） | **`patch-protocol` §3 新增「`status` 与 `id` 口径（偏离 D26）」条** | — |
| | ③ `id` 重开按 P7 复用既有题 id，否则从 `C-001` 起取未占用最小号（不得 `C-000`）；覆写用 `set_field`（无 `remove_node`）⇒ pending 期 I12③ 不激活 | 同上 | — |
| | 理由（默认=推荐 语料、图内不可区分两档、无 remove op） | ADR-001 指针行「理由」列 | 理由留归属 ADR |
| **D29** | ① P-2 载体扩展为「调用进程文件系统视图内越权目标不可写」（拒绝证据须 OS errno） | **`patch-protocol` §5 新增「写侧系统面判据的拒绝证据」条**（`EACCES`/`EPERM`，只读挂载另接受 `EROFS`；引 `ADR-design-002` §4.4） | 既有 §5 只写载体与粒度，缺拒绝证据口径 → 补缺 |
| | ② 粒度 = 只管写不可达；读侧不由 P-2 承担（原开放项已由 `ADR-design-013` 结案） | 既有 `patch-protocol` §5 第 2 条（已有：只管写不可达 + 2026-12-23 读侧追加）；指针行注「见 D32」 | 历史状态不迁入现行区（指针行一句交代） |
| | ③「事前阻断」原则不放宽；旧载体「按会话禁工具」作废理由 | §5 新增写侧条（含不得以事后检测替代事前阻断 + 旧载体作废原因摘要，详文引 ADR-002 §4.4） | 理由压缩；机制文档留原则与指针 |
| **D30** | 「决策冲突 reopen ⇒ 旧 `confirmed_conflicts` 全部作废」收窄为仅 `Invalidated(c)`（P10）的 CHOICE 作废并重确认 | 既有 `predicates` §10b P10 定义式与表（已有；§1 总表 P10 行记偏离 D30） | 既有已覆盖 |
| | ① 本闸绑定集 = 写 `chosen/status` 的 CHOICE ∪ `Invalidated(c)` 旧闸 CHOICE；② 未受影响者保留旧确认；③ I13 按 `c.info_snapshot_hash` 定位当前有效 G1/G2 事件；④ B2 一致性按事件签发时校验 | `predicates` §10b 表「本闸绑定集」「生效范围」「B2-一致性时点」行（已有）；③ 由本轮新增「I13 的当前有效 `g2_rev` 定位」行补入，并指向 `patch-protocol` §4 | ③ 原只在 patch-protocol §4 有；按裁决在 P10 表补一行指针 |
| | 理由（全部作废与 ADR-008 §5 冲突、状态机不收敛） | ADR-001 指针行「理由」列；`ADR-design-009`/`008` 原文 | 理由不进 predicates |
| **D31** | 冲突裁决：以 `ADR-design-010` §6 为准（基础 12 项 ∪ {`g2_rev`}） | 既有 `patch-protocol` §1 信封键集「封闭并集」bullet（已有，含 12/13 键、条件必填、正整数、`None`/bool 等拒、自报剥离、未知键拒、`backend`/`prompt_ref` 禁入、新增字段须 ADR + D + 升 `protocol_version`） | 既有已覆盖 |
| | ② 写入者 = runner（取台账 `gate_decision(gate=G2).rev`，须等于当前代次；无有效事件 fail-closed；被校验对象 = 最终信封；域侧纯函数入参/结构化错误） | 既有 `patch-protocol` §1 第 2、3 bullet 与 §2「`relaxes` 批的 G2 代次引用」行（已有） | 既有已覆盖 |
| | ③ 错误分流（不回喂 K3；仅 ops 结构错误走 L1；回退按 ADR-009 决策三 reopen） | 既有 `patch-protocol` §4「信封规则」bullet（已有：不回喂 K3 / L1 / 回退去向） | 既有已覆盖 |
| | ④ 落点：域侧纯校验函数 `workflow-transformer/design/`；对 `ADR-design-011` §1「patch 鉴权归 kernel」局部偏离；接线点 `examples/design-e2e/harness.py::_run_phase`；`patch_applied` 不追加 `g2_rev`；已知缺口与声称口径 | **`patch-protocol` §3 末尾新增「校验函数落点（偏离 D31④）」段**（含 kernel 零 diff、design 词汇守卫、接线点、指向 §4 已知缺口/声称口径） | 唯一未在机制文档落地的条款 → 新增落点（无新 `##` 节） |
| | 理由（冲突不登记即漂移、封闭并集防夹带、模型自报不可信、状态失败不回喂 K3） | ADR-001 指针行「理由」列 | 理由留归属 ADR |
| **D32** | 读侧无载体/无判据开放项由 `ADR-design-013` 结案；载体与判据 = P-7a（致命）/ P-7b（逐调用事后）/ P-8（非致命 + 必须记录） | 既有 `patch-protocol` §5 第 2 条 2026-12-23 追加段（已有）；§6 L4 行 P-7b 后果（已有） | 既有已覆盖；指针行注「D29 ② 开放项」 |
| | P-8 判据：身份独立核验 + 正控真读 + 负控 syscall `EACCES`/`EPERM`（不接受 `EROFS`）；读成功 = fail；`ENOENT` 判无效 | **`patch-protocol` §5 新增「读侧 P-8 判据」条** | 既有 §5 只列载体名，未列判据细节 → 补缺 |
| | 事后检测不得替代事前闸（P-7a 承担准入，P-7b 仅逐调用） | §5 新增 P-8 条末句；§5 既有 2026-10-23 追加「读侧」表述保留 | — |
| | 覆盖范围不扩大（只管写不可达 + 残余风险） | 既有 `patch-protocol` §5「读到未复述 / 非逐字改写仍是残余风险」句（已有） | 既有已覆盖；本轮不扩范围 |
| | 理由（P-8 取非致命；plugin 拓扑） | ADR-001 指针行「理由」列 | 理由留归属 ADR |

## 3. 守卫与验证

- 行宽守卫：`compiler/tests/test_predicate_source.py` 新增 `d_row_width_violations(text, limit=500)`、`test_d_table_rows_within_width_limit`、`test_d_row_width_guard_has_teeth`（500 绿 / 501 红 / 非 D 长元数据行不误伤 / 受检行集非空）。
- `D_TABLE` 未改路径；`registered_d_numbers()` 仍为 D1–D32；`test_d_table_non_empty`、`test_referenced_d_numbers_are_registered` 绿；`## 1.`–`## 7.` 编号未变。
- 回归结果：
  - `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_predicate_source.py compiler/tests/test_adr_metadata.py compiler/tests/test_research_snapshot_integrity.py -q` → 44 passed
  - `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests -q` → **471 passed, 2 subtests passed, 1 failed**（既有 `live_e2e_test.py::LiveLlmApiE2ETest::test_real_llm_run_end_to_end`：缺 `E2E_LLM_*` 环境依赖，与本次改动无关）
  - `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest workflow-transformer/design/tests workflow-transformer/knowledge/tests workflow-transformer/plan/tests workflow-transformer/exec/tests -q` → 537 passed, 50 subtests passed
  - `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest poc/unified-layer-stack/tests -q` → 提交前 118 passed + 2 失败（`zero_diff_outside_poc` / `boundary_diff_zero` 因本次改动尚未提交导致工作树 diff 非空）；**提交后复跑：119 passed, 61 subtests passed**
  - `sha256sum -c compiler/fixtures/SHA256SUMS` → 7/7 OK
  - `sha256sum -c specs/SHA256SUMS.txt`（`docs/research`）→ 12/12 OK
- 未触碰：`docs/adr` 其他 ADR、`docs/architecture/design-e2e-stage-validation.md`、`predicates.md` §11 表与 `implemented_guard_ids()`、`docs/research/` 内容。
