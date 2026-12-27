# ADR-design-013 增补（2026-12-27）· P-7b 域侧 canary 串来源口径 · 审稿报告

| 项 | 值 |
|---|---|
| 对象 | `docs/adr/ADR-design-013-read-isolation.md`（§2 增补「P-7b 域侧 canary 串来源」+ 选项表增补 + 后果增补 + **AC-R9** + 元数据 / 已知限制 / 关联 change 段），同批同步 `docs/adr/ADR-design-002-execution-backend.md`（§4 表 P-7b 行 / §4.2 / AC-B7 / §已知限制两处）、`docs/architecture/design-e2e-patch-protocol.md`（§5 canary 条目） |
| 档位 | `arch`（产物路径 = `docs/adr/**` ∪ `docs/architecture/**`，与 `.rddf/config/arch-docs.json` 的 `arch_paths` 一致） |
| 审查顺序 | oracle → critic（顺序不可颠倒；oracle 先判「会怎么坏」，critic 再判「与既有 ADR / 契约是否冲突」） |
| 轮次 | oracle 1 轮（REJECT → 修订）+ critic 1 轮（APPROVE_WITH_CONDITIONS，**零 BLOCKER**）⇒ 无复审轮 |
| 最终结论 | **通过**：oracle 的全部条目已逐条处置；critic 零 BLOCKER，3 条 SHOULD_FIX 与 3 条 NITS 已全部落文档或登记为移交项 |
| 用户裁决 | 2026-12-27 用户确认**方案 C 双轨**（生产路径派生 + 夹具层植入唯一哨兵）与 5 条条款（① 派生 + 碰撞剔除；② 不改 `hidden_markers` 语义；③ 夹具义务保留、不写真实图 / 磁盘；④ 落点 + 消费 `failed`(L4) + 空集合不落行 + 零新增面；⑤ 契约同步落点 = ADR-013 增补 + ADR-002 §4.2 + patch 协议 §5） |

## 1. 意图检查点处置（oracle 前置）

- **意图已定**：要解决的问题 = P-7b 缺越权 canary 串来源 ⇒ `RunOptions.canary_tokens` 在生产路径恒空 ⇒ 断言从未生效；范围边界 = 只定口径，不含实现、不改 `hidden_markers` / K3 语义、不改 P-7a / P-8、不改四观察面与 L4 分流、不覆盖用户 2026-12-15 排除的「读到未复述 / 非逐字改写」。
- **歧义枚举**：用户在裁决前已就方案 A/B/C/D 与 5 条条款给出明确选择 ⇒ 不存在 ≥2 种合理解读 ⇒ **未单独调用 metis**（metis 的「隐藏意图」是模型猜测，不构成决策依据）。
- **审查域声明**：`审查域: 其他审查`（本批对象 = 项目内 ADR / 架构文档，非 `~/.config/opencode/**` 治理面）。

## 2. oracle 审查（REJECT）· 逐条应答

oracle 判定 `判定: REJECT`（其他审查词表），指出本增补在目标场景会产生**确定性误报**与**编排层漏消费**。逐条处置如下（**全部已改**）：

| # | oracle finding | 处置 | 落点 |
|---|---|---|---|
| 1 | **必然假阳性**：`origin=stated`（schema 枚举，6 字符）、`support`（影响取值）、`N-001`（模型自己会产出的公开编号 id）会被判成越权串 ⇒ 正常 S1 run 必踩 L4 | 新增**资格规则五条**：排除**本角色写集**覆盖的节点类型与可写字段内容（自写内容不是越权内容）、排除**公开 id 模式**（`^(ADR\|DSN\|EXT\|SH\|V\|N\|R\|A\|C\|D\|T\|O\|E\|S\|M\|F)-[0-9]{3}$`）、排除 **schema 枚举取值**、内容长度 **≥ 12**、再经**子串碰撞剔除** | ADR-013 §2 资格规则条；AC-R9 ①② |
| 2 | **碰撞语料过窄**（只算 K2 + 静态模板 ⇒ 漏 `call_meta` 替换值、K3 块键名、`endpoint`） | 语料扩为：渲染后 **K1 + 替换 `call_meta` 后的 D1/D2 + K2 + 实际 K3 块（含键名与定界符）+ 合法配置值**；**禁用** `final_output` / `tool_trace` 参与剔除（防恒假绿）；判定方向固定 `token in corpus`、大小写敏感 | ADR-013 §2 资格规则④⑤；AC-R9 ③ |
| 3 | **L4 终止契约不足**：`run_one` 丢弃 `run()` 返回值 ⇒ L4 会被回喂 K3；`main()` 恒 `return 0` ⇒ L4 假绿；`reason` 文案匹配与扫台账 `leaked` 行都不可靠（`problems` 型 L4 四行 `leaked` 全 `false`） | 写死：**`failed=True` 一律按编排级致命处理**（不校验 / 不回喂 K3 / 不续轮 / `main()` 非零退出 / `run_dir` 隔离 / 不按 reason 文案、不扫台账） | ADR-013 §2 接线与终止契约条；AC-R9 ⑥ |
| 4 | **后端适用范围矛盾**（§4 表写「A 后端专属」、AC-B7 写「B 侧不适用」，而接线点只跑 B） | §4 表 P-7b 行改为「**A 后端四处置 / B 后端三处置**」；AC-B7 措辞精确化（B 侧为对偶义务 + P-7b 三处置，`tool_trace` 恒空）；并如实登记「『模型读盘并复述』在当前接线点**不适用**（B 不授予工具）」 | ADR-002 §4 表 / AC-B7 / §4.2；ADR-013 §2 后端条 + 已知限制 |
| 5 | **「任何磁盘落点」写过头**（与夹具测试在 tmpdir 写图的现状互斥） | 改为**禁区枚举**：禁写权威 / 受控图文件与**生产** run 目录 / 台账；**允许**测试隔离临时目录内的一次性夹具图与临时 `run_dir` | ADR-013 §2 夹具条；patch 协议 §5 注 |
| 6 | **双轨语义混同**：`canary_id` 不区分夹具轨 / 生产轨；内核自检也写 `non_allowlist` | 写明 `canary_id` 沿用 `<source>:<face>`（**不新增**取值）、**不区分**两轨、**不标识**命中 token ⇒ 证据类型靠隔离的测试 `run_dir` 区分；内核自检行不得当作「来自非 allowlist 输入源」的证据 | ADR-013 §2 `canary_id` 条 |
| 7 | **元数据守卫会红**：`` `backlog: design-e2e-p7b-canary-wiring` `` 触发 `compiler/tests/test_adr_metadata.py::test_associated_change_names_exist` | 「关联 change」行改为**不带反引号**的「后续 change（待 planner 立项；暂名 design-e2e-p7b-canary-wiring）」；其余位置同样去反引号；**实测该守卫 7 项全绿** | ADR-013 元数据行 / 已知限制 / 关联 change 段；ADR-002 §已知限制两处 |
| 8 | **B / D 否决理由含事实误判** | D 的理由改为真实风险（`filter_failure_items` 复用同一 `hidden_markers` ⇒ 把碰撞串剔出会**削弱 K3 层-2 过滤**），并删掉「`evidence.json` 哈希是 C 与 D 的差异点」这条伪差异（C 同样改 `prompt_projection.py`）；B 的理由改为真实取舍（只覆盖 decoy 串、覆盖不到真实隐藏内容、落盘需 decoy 落点管理），并注明「夹具层保留高熵哨兵是合理的」 | ADR-013 选项对比表增补段 |
| 9 | **检测力表述过满**（「逐字复述」）、**观测面现状**未登记（`tool_trace` 恒空、`flatten` 不扫字典键） | §4 表后新增「**P-7b 判红的机械口径**」注（命中 = **派生 token 全串连续出现**；部分摘录 / 截断 / 跨字段拆分 / 空白或大小写变形不保证命中）；已知限制登记观测面现状与 B 侧三处置 | ADR-013 §4 注 + 已知限制两条 |
| 10 | **决策落点**（Q5）：增补 ADR-013 而非另立 ADR 是否违反「一文档一决策」 | 保留增补（ADR-013 仍 `Proposed`，canary 串来源是 P-7b 判据的**缺失输入参数**；「不改 `hidden_markers`」是**非目标边界**而非第二轮 K3 裁决）⇒ 已在 §2 与选项表 D 行写明边界 | ADR-013 §2「不改 `hidden_markers` 语义」条 |

**oracle 的三处分歧点处置**：A（后端范围）⇒ 采「B 侧三处置」读法并同步 ADR-002；B（磁盘禁令边界）⇒ 改为禁区枚举；C（4/6 阈值是否硬裁决）⇒ **4/6 是 architect 自拟的措辞、不是用户裁决**（用户条款只写「派生隐藏内容 + 子串碰撞剔除」）⇒ 本次以**资格规则**替换（写集排除 + 公开 id 排除 + 枚举值排除 + 长度门槛 12，且门槛**只许上调**）。

## 3. critic 审查（APPROVE_WITH_CONDITIONS）· 逐条应答

critic 结论：`profile: arch` / `审查结论: APPROVE_WITH_CONDITIONS` / `mergeable: yes` / `scope_exceeded: false` / **BLOCKERS：无**。逐条处置：

| # | critic 条目 | 处置 | 落点 |
|---|---|---|---|
| S1 | **SHOULD_FIX** `ADR-design-002:242` AC-B7 同行限定语与增补注自相矛盾（「该项在 B 侧不适用」vs「B 侧三处置」） | 措辞精确化：AC-B7 主体标「**A 后端专属**（四处置 + 幂等）」+「B 后端：**本条整项不适用**，其对偶义务 = 断言请求体不含越权串」；P-7b 在 B 侧的三处置另在增补注明写 | ADR-002 AC-B7 |
| S2 | **SHOULD_FIX** `ADR-design-013:71` 「派生集合为空 ⇒ 断言静默空转」的失效路径未登记 | 补：空集合仍**不落** `isolation_canary` 行（不得伪造 `leaked=false`），但编排层须把「派生集合为空」**显式记录**（stderr / 日志，不新增台账字段）⇒ 不得静默通过 | ADR-013 §2 空集合条；AC-R9 ⑦ |
| S3 | **SHOULD_FIX** `ADR-013:66,69` 派生落点与碰撞语料可得位置跨层（渲染制品只在接线层可得） | 写明**切分点**：候选集 + 资格规则在投影模块（纯函数、不依赖渲染），**碰撞语料过滤在接线层**，语料以**纯函数入参**传入 | ADR-013 §2 接线与终止契约条 |
| N1 | **NITS** AC-R9 ② 硬编码「≥ 12」与 §2「只许上调的起步值」可能歧读 | AC-R9 ② 加「门槛为 §2 的**起步值**，**只许上调**，上调不破坏本条」 | ADR-013 AC-R9 ② |
| N2 | **NITS** §5 同批同步清单表未记录本次增补同步（转正前置写「§5 同批同步闭合」） | §5 表增两行（`ADR-design-002` 增补 4 处 / `design-e2e-patch-protocol` 增补 1 处） | ADR-013 §5 表 |
| N3 | **NITS** 资格规则① 的 id 模式只排除 3 位编号（未来 `N-1000` 不匹配） | 归**后续 change 实现细节**（以 schema 的 id 正则为准），本轮不写进 ADR 正文 | 本报告 §4 移交项 |

## 4. 移交项与遗留

- **planner（owner）**：① 立项后续 change（暂名 `design-e2e-p7b-canary-wiring`）承接 AC-R9；② 同步 `.rddf/roadmap.md` BL-20 当前态（「P-7b 域侧 canary 串来源仍待后续接线」⇒「口径已定、接线待立项」）。
- **后续 change 实现细节**：① 资格规则① 的 id 排除以 schema id 正则为准（3 位编号之外的形态需覆盖）；② 门槛 12 为起步值，须以真实 S1 产出实测锁定（误报 ⇒ **只许上调**）；③ `prompt_retry/evidence.json` 的 `source_sha256` 须按既有生成器重算（**仅**消除哈希陈旧判红，**不构成**行为证据）；④ `prompt_retry.py:45` docstring 仍写 `run_one(attempt, k3)`（实际 3 参）——实现时顺手修正。
- **未变更的既有残余风险**（用户 2026-12-15 裁决粒度不变）：「读到未复述 / 非逐字改写」不覆盖；P-8 非致命 ⇒ run 级残余风险仍在；「P-7a / P-7b / P-8 全 pass ≠ 读侧已隔离」的表述禁令继续有效。

## 5. 证据（本次评审的可复核基线）

| 证据 | 命令 / 位置 | 结果 |
|---|---|---|
| 派生集合复算（资格规则 + 门槛 12） | `/tmp/opencode/canary_qualification_probe.py`（非仓库文件）复算 `workflow-transformer/design/sample/graph.json` × `compiler/domains/design/role_read_allowlist.json` × `role_write_allowlist.json` | 剩余 token：specifier 47 / driver 72 / architect 57 / evaluator 47 / author 41 / auditor 103；`stated` / `support` / `N-001` 三源**全部门槛下均被排除** |
| 元数据守卫 | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_adr_metadata.py -q` | 7 passed（`test_associated_change_names_exist` 不再被 `` `backlog: …` `` 触发） |
| 谓词源守卫 | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_predicate_source.py compiler/tests/test_adr_metadata.py -q` | 40 passed |
| 文档形态 | `wc -l docs/adr/ADR-design-013-read-isolation.md` | 189 行（≤ 250 行上限；四要素齐备：元数据 / 选项对比表 / 独立后果章 / Verification 章） |
