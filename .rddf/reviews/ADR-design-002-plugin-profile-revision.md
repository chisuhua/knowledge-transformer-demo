# ADR-design-002 · 2026-12-23 profile-scoped 默认修订（插件形态裁决 ②+③）· 审稿报告

> **对象**：`docs/adr/ADR-design-002-execution-backend.md` 的 **2026-12-23 scope 修订**（元数据 / §1 执行 profile 表 / §2 / §5 状态矩阵 / 选项表 A、B、C / 翻转条件① / 负面段 / §4.6 注 / AC-B1、B2、B4、B9 / S4 / 同批同步清单 / 已知限制）+ **同批跨文件同步**：`docs/adr/ADR-design-001-e2e-flow.md`（`:28` / `:190` 摘要）、`docs/architecture/design-e2e-patch-protocol.md`（§4 `run_started` 增 `profile` / `backend_resolution` + 唯一推导式）。
> **批次性质**：对 ADR-002 的 scope revision（决策面变更）—— 落实用户 2026-12-23 接受的 oracle 建议 **②+③**；非转正批次（Status 仍 `Proposed`，S4 硬前置不变）。
> **审稿链**：oracle 第 1 轮 `REJECT`（3 类阻断）→ 逐条修 → oracle 复审 `REJECT`（AC-B4 / AC-B9 / 协议推导式）→ 修 → oracle 二次闭合复审 `APPROVE` → critic 第 1 轮 `REJECT`（1 BLOCKER：§5 矩阵「显式 A 探测不过」行与推导式矛盾）→ 修 → critic 闭合复审 `APPROVE` / `mergeable: yes` / `scope_exceeded: false` / 无新 BLOCKER。
> **落盘状态**：工作树（与 ADR / 同步文档同一提交）。

## 意图检查点处置

| 项 | 处置 |
|---|---|
| 意图（可判定） | ADR-002 负面段登记为「待用户裁决（本篇不自行裁定）」的分歧：`plugin` 形态下 runner 通常无改 uid 权限 ⇒ P-2 不可判定 ⇒ 默认 A 在插件形态不可用。**oracle 2026-12-23 咨询建议：②+③ 组合**（`plugin` profile 无隔离执行器时默认 B；`standalone`/`host-isolated` 仍默认 A；暂不翻转全局默认 A；① 普通权限钩子否决、仅 ①′ 宿主隔离执行启动器值得继续验证）。**用户 2026-12-23 明确接受该建议**，要求写进 ADR-002 并继续推进。 |
| 是否问用户 | **是** —— 用户口令「接受oracle的建议 ② profile 默认 B + ③ 说明 A 适用域」。 |
| metis 是否先行 | **否** —— oracle 咨询已穷举候选与代价、用户已裁决，剩余只是「如何准确落成 ADR 决策 + AC」；边界已由 oracle 审查逐轮指出。 |
| oracle 判定行原文 | 第 1 轮 `判定: REJECT`（3 类阻断）→ 复审 `判定: REJECT`（AC-B4 / AC-B9 / 协议推导式）→ 二次闭合复审 `判定: APPROVE`（无 BLOCKER） |
| critic 判定行原文 | `判定: APPROVE（复审：上一轮 BLOCKER 闭合——§5 矩阵「显式 A 探测不过」行改为「不落 run_started」并与 AC-B4 / patch 协议 :108 三处对齐；未引入新 BLOCKER；遗留 NITS 1 条：「每个 run 各一条」措辞与启动失败例外对齐）`；第 1 轮 `REJECT`（1 BLOCKER）→ 修 → 复审 `APPROVE` / `mergeable: yes` / `scope_exceeded: false` |

## oracle 第 1 轮（REJECT）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **BLOCKER-1** | 合法 B 被 AC-B4 判红：旧谓词「无 `capability_probe` 而 `backend != host-session` ⇒ 红」同时命中 plugin 默认 B 与显式 B | **已修**：AC-B4 限定「降级路径 = 仅限默认解析为 A 的 profile 实际尝试 A 后探测不过」；`profile-default` 仅两格合法（默认 A 通过 / plugin 默认 B）；**合法组合以 §5 状态矩阵为唯一穷举，其余组合 FAIL**；`degraded=true` 仅 `probe-fallback` | ADR-002 :231 + §5 矩阵 |
| **BLOCKER-2** | AC-B9 引入第二套 A 准入标准（「P-1…P-6 可过」与 §4 致命集合矛盾：P-4/P-6 非致命、P-3 仅条件致命） | **已修**：`A_admission(e)` = §4 致命集合满足（P-1/P-2/P-5；声称异构时 P-3）；P-4/P-6 只记录；coverage 公式 + 有效性（A 默认解析 run 窗口，含 probe-fallback 分母、排除 plugin 默认 B）+ 合取 + `T` 非空 / `M≥N>0` | ADR-002 :236 |
| **BLOCKER-3** | profile 非互斥完备（standalone / host-isolated 合写；plugin 混部署与能力维度；①′ 归属未定；profile 必填/缺省未定） | **已修**：三 profile 按**部署拓扑**分别定义（standalone 独立进程 / host-isolated 经隔离执行启动器 ①′ / plugin 宿主单命令 spawn 且无隔离启动器）；**profile 必填**（缺失/非法 ⇒ 启动即失败）；带 ①′ 归 `host-isolated`；A 准入只由 §4 探测判定 | ADR-002 :72-84 |
| SHOULD_FIX | 旧全局 A 文案未收敛（§2 标题「非默认实现」、选项 B「否决为默认」、正面段零基础设施、负面段「plugin ⇒ 显式降级 B」、AC-B2 反例「必须显式降级或 fail」与 §5 冲突） | **已修**：§2 标题「非全局默认实现」；选项 B「不作全局默认（plugin 默认）」；正面段「A 路径零新增基础设施 + plugin 默认 B 需 provider/密钥/网络」；负面段改「该环境即 plugin profile ⇒ 默认 B（profile-default，非降级）」；§4.6 注 / §5 句 / 选项 C 加 profile 限定；AC-B2 反例改「显式声明 ⇒ fail；未声明默认 A 探测不过 ⇒ 显式降级 B（见 AC-B4）」 | ADR-002 多处 |
| SHOULD_FIX | §5 状态矩阵缺失（五类选择路径未穷举） | **已修**：§5 新增穷举状态矩阵（默认 A 通过 / 默认 A 探测不过→降级 B / plugin 默认 B / 显式 A 通过 / 显式 A 探测不过→fail / 显式 B），逐行 profile / backend / source / resolution / probe / degraded / run | ADR-002 :181-194 |
| SHOULD_FIX | patch 协议字段与推导式未固定（「实现时定」；run_started 无 profile） | **已修**：`run_started` 增 `profile`（必填）与 `backend_resolution`（三值）；给唯一合法组合判定式（explicit ⇒ explicit；probe-fallback 仅 A 默认 profile + llm-api + default + A probe fail/undecidable；profile-default 仅两格）；`degraded=true` 仅 probe-fallback | patch 协议 §4 :83/:108 |
| SHOULD_FIX | BL-19 同步项未含 profile 限定 | **已修**：ADR-002 BL-19 行追加「真实 run 须在 A 适用 profile 以默认 A 取证；plugin 默认 B 不充抵 AC-B2/S4」 | ADR-002 :255 |
| 已排除的替代方案 | 直接翻转全局默认 B / 把 plugin 默认 B 当隐式 probe-fallback / 重采普通权限钩子 ① | **采纳其排除结论** | 本报告 |

## oracle 复审（只验闭合）与二次复审

- **复审 1**：`判定: REJECT` —— AC-B4 仍只查「标了 probe-fallback 却无 probe」（`standalone` + default + llm-api + profile-default + 无 probe 未被判红）；AC-B9 有效性窗口写成「最近 M 个所有默认解析 run」（plugin B 进了有效性分母）；协议推导式「其余 default ⇒ profile-default」会把 standalone 无 probe 静默回退合法化。其余点（profile 定义 / 状态矩阵 / AC-B2 / 旧文案 / patch 字段 / BL-19 / ADR-001）已闭合；无新 BLOCKER。
  - **已修**：AC-B4 与协议推导式改为合法组合穷举（其余 FAIL，特别 `standalone`/`host-isolated` + default + llm-api + profile-default + 无 probe ⇒ 红）；AC-B9 有效性窗口限 `profile ∈ {standalone, host-isolated}` 且 `backend_source=default`（含 probe-fallback 分母，排除 plugin 默认 B）。
- **二次闭合复审**：`判定: APPROVE`（无 BLOCKER；两点均闭合）。

## critic 第 1 轮（arch 档）+ 闭合复审

**第 1 轮：`REJECT` / `mergeable: no` / `scope_exceeded: false`，1 BLOCKER（同批文档内对同一决策二义）**：
- §5 状态矩阵第 5 行「显式 A 探测不过」写 `backend_source=explicit` 但 `backend_resolution=—`，与 AC-B4（:231）/ patch 协议（:108）「`backend_source=explicit` ⇒ `backend_resolution=explicit`」矛盾；台账形状不可判（fail run 是否发 `run_started`、三字段取值不明）。
- **处置（与现行 `runner.py:205-218` probe → run_clock → run_started、explicit fatal 早返回一致）**：矩阵该行改为「—（**不落 `run_started`**）」并在 §5 矩阵后新增专条 —— 显式 A 探测不过 ⇒ 启动失败（在 `run_started` 之前失败，台账只落 `capability_probe{result ∈ fail|undecidable, probed_backend: host-session}`，**不落 `run_started`**；推导式「explicit ⇒ explicit」**仅适用于落盘的 `run_started`**）；patch 协议 §4 :108 同文同步。
- **同轮 SHOULD_FIX/NIT 已修**：§1 标题与首段加 profile 限定（默认 = `standalone`/`host-isolated`）；选项 D「默认暂定 A」加 profile 限定；选项 B 改「不作全局默认」；patch 协议 §4 `capability_probe` 示例行补 `probed_backend`。
- **闭合复审**：`判定: APPROVE` / `mergeable: yes` / `scope_exceeded: false` / 无新 BLOCKER —— 三处（矩阵 / AC-B4 推导式 / 协议）口径一致且与 runner 行为吻合；AC-B2 反例可判（`capability_probe{fail|undecidable, probed_backend: host-session}` 存在且无 `run_started`）。
- **NIT**：patch 协议 :108 「`run_started` 每个 run 各一条」与同条末尾「启动失败 run 不落 `run_started`」有字面张力 → **已修**（改「每个**开工**的 run 各一条」）。

## 改动范围（本批）

| 文件 | 改动 |
|---|---|
| `docs/adr/ADR-design-002-execution-backend.md` | 元数据（Status / Date / 审稿报告 / 用户裁决 2026-12-23）；§1 执行 profile 表（三 profile 部署拓扑 + 必填 + ②+③）；§2 非全局默认；§5 新增穷举状态矩阵 + profile-default vs probe-fallback + 声明机制按 profile；选项表 A/B/C；翻转条件① 注；§4.6 注；负面段裁决结果；AC-B1（字段）/ AC-B2 / AC-B4 / AC-B9 重写；S4 加 A 适用 profile；同批同步清单 ⑤（ADR-001 / patch 协议）与 BL-19 追加；已知限制（旧载体条已解除 / P-2 ③ 已裁决 / 新增 profile 实现未落） |
| `docs/adr/ADR-design-001-e2e-flow.md` | `:28` / `:190` 默认后端摘要加 2026-12-23 profile-scoped 默认注 |
| `docs/architecture/design-e2e-patch-protocol.md` | §4 `run_started` 例增 `profile` / `backend_resolution`；文本给唯一推导式与非法组合 FAIL 规则 |
| `.rddf/reviews/ADR-design-002-plugin-profile-revision.md`（新建） | 本报告 |

## 遗留（移交项）

- **builder（实现未落）**：`compiler/kernel/backends/registry.py` 仍 `DEFAULT_BACKEND = "host-session"`、`runner.py` 无 profile 概念；profile-aware 默认 / 状态矩阵六类组合的判定 / `run_started` 字段 / `backend_resolution` 推导 / profile 必填 fail-fast / AC-B4 反例矩阵 / AC-B9 集合与 M/N 登记。
- **planner**：`.rddf/roadmap.md` BL-19（旧载体措辞 + A 适用 profile 限定）、读侧开放项登记（仍未进 roadmap）；目标环境集合 `T` 与 M/N 的登记（属 runtime 交付物）。
- **Verification 复选框仍全部未勾**（本篇 Status 仍 `Proposed`，S4 硬前置未变）。
- **已知限制**：AC-B5 宿主符号/端点清单属 runtime 交付物（既有）；`profile` 的实现依赖尚未存在。

## 验证

| 项 | 结果 |
|---|---|
| 守卫 `test_single_impl` / `test_predicate_source` | **44 passed** |
| 守卫 `test_landing_order` | 1 failed = 既有历史遗留（`f5ede24` 混入 `.rddf/improvement-suggestions.md`），与本批无关 |
| 改动范围 | 见上表；未改决策下其余条款 / 后继实现代码 / roadmap |
| 提交形态 | ADR + 同步文档 + 本报告同一提交 |
