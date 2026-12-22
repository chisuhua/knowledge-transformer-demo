---
name: design-created-at-normalization
priority: P1
phase: phase-1
category: core-impl
type: feature
状态: "✅ **已完成并归档**（2026-12-22 归档） · 原记录：pending"
优先级: P1
主题: design-e2e
依赖: ADR-design-001, ADR-design-003, ADR-design-004, ADR-design-011
来源: ADR-design-004（`created_at` 规范化与哈希域边界，Accepted 2026-12-22；关联 backlog design-e2e-flow）+
  roadmap 外部待决
生成时间: 2026-12-22
roadmap_ref:
  project_id: design-e2e
  phase: phase-1
---

# design-created-at-normalization

**主题**: design-e2e

## 架构依据

- **ADR-design-004**（`Accepted`，2026-12-22）：`created_at` 规范形式 RFC 3339 UTC 秒精度 `YYYY-MM-DDTHH:MM:SSZ`；归一口 `resolve_clock` 与严格校验 `is_canonical_clock` 拆责；`created_at` 移出内容哈希域（`h(obj)` 剔顶层 `created_at`）+ §5 完整性补偿；落地责任见决策 7，Verification AC1–AC7。审稿：`.rddf/reviews/ADR-design-004-created-at-normalization.md`；转正：`.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`。
- **ADR-design-003**（§4 强制时钟 / AC4）：`PROJECT_CLOCK` / 注入 `clock` 强制；注入值经 `resolve_clock` 归一为规范串后写入；`is_canonical_clock` 严格校验；逐字节重放与 `created_at` 哈希域口径见 `ADR-design-004`。
- **ADR-design-011**（`Accepted`）：域实现留 `workflow-transformer/design/`；`compiler/kernel/**` 不得含 design 词汇且不得 import `workflow-transformer`（AC2(i)）；**AC8（2026-12-22 修订）** 交付包新鲜度：关闭提交路径集 = 机判变化集 `E`（`U` 中 `C^` 字节 ≠ `fresh_C`），`E=∅` 不产关闭提交、仍须 HEAD 重投影；断言已由 `compiler/tests/test_landing_order.py::DeliveryFreshnessTest` 同步（`ebc1bbd`）。
- **ADR-design-001**（AC6 / 风险条）：`created_at` 污染 `inputs[].hash` 的风险条由 `ADR-design-004` 闭合；同规范时钟逐字节承诺。
- **共享真源**（只引用不复制）：`docs/architecture/design-e2e-projections.md` §3/§4；`docs/architecture/knowledge-e2e-projections.md` §3/§4。

## 固定输入（D 决策）

> 2026-12-22 planner 起草（依据 `ADR-design-004` 已 `Accepted` 全文），用户批准设计；metis 1 轮复审后按处置收紧（见「metis 结论」「复审处置」）。实施方按此表执行，不再另议。

| # | 决策 | 定案 |
|---|---|---|
| **D1** | 规范形式与两个职责 | 规范串 = `YYYY-MM-DDTHH:MM:SSZ`（UTC、秒精度、大写 `Z`、无小数秒、无 `±HH:MM`）。`resolve_clock()`（仅显式值 / `PROJECT_CLOCK` 的归一入口）：受限 RFC 3339 子集（`YYYY-MM-DDTHH:MM:SS` + 可选 `.` 后 1–9 位小数 + `Z\|±HH:MM`），强制真实日期（闰年 / 月长），拒绝小写 `t`/`z`、闰秒 `:60`、`-00:00`、缺时区、空串、非字符串；先转 UTC 再**向下截断**小数秒（截断发生于 UTC 转换之后；pre-1970 同样向下）。`is_canonical_clock(s)` = 共享严格校验器（只判是否恰好为规范串，**不归一**），供 `run_clock` 写入 / 恢复 / artifact 检查使用 |
| **D2** | 来源优先级与冲突（fail-closed，不回退） | 显式 `clock` 优先于 `PROJECT_CLOCK`；`None` / 未设置才算缺；空串 `""`（含 `PROJECT_CLOCK=""`）、或「显式值非法而 env 合法」⇒ `INVALID_CLOCK`（**不得**真值判断回退 env）；无 `run_clock` 且无注入 ⇒ `MISSING_CLOCK`。录像恢复（`run_clock`）**绕过**归一化：先 `is_canonical_clock`；非规范 ⇒ `INVALID_CLOCK`；**重复 `run_clock` 的作用域 = 同一 `run_id`**（同一 run 多条 ⇒ `INVALID_CLOCK`；同一 ledger 下不同 `run_id` 各一条不冲突）；恢复值与显式注入同时存在时：**显式注入先经 `resolve_clock` 归一为规范串再与 `restored` 比较**（不等 ⇒ `INVALID_CLOCK`，相等才继续）；重放模式下 `PROJECT_CLOCK` 已设置且与恢复值不等 ⇒ `INVALID_CLOCK`（未设置不参与比较；空串按前述 ⇒ `INVALID_CLOCK`） |
| **D3** | 哈希域与完整性补偿 | `h(obj) = "sha256:" + sha256(canon(obj))[:16]` 计算前**非变异**剔除**顶层** `created_at`（嵌套 `created_at` 仍参与哈希）；`graph_hash = h(g)` 不变。**`h` 副本分类（不写「第三份」）**：**纳入剔除规则 + 黄金向量对照** = `workflow-transformer/design/project.py`、`workflow-transformer/design/check_artifacts.py`、`workflow-transformer/knowledge/project.py`（knowledge 当前产物**无** `created_at`，规则为防御性 no-op，用合成对象验证）；**不纳入**（只作用于图，图无 `created_at`）= `handoff.py`、`check_handoff.py`、`check_ledgers.py`、`examples/design-e2e/harness.py::canon_hash` 等任何仅哈希图的副本。`created_at` 仍按 `common.schema.json` 写入 artifact（不改 schema、不新增 `.meta.json`、**不给 knowledge 产物加字段**）。`check_artifacts` 校验：① 每份 artifact `created_at` 为规范串；② 单次调用对应图目录内全部终态 artifact 同值（跨 case 的同一性由固定注入串保证）；③ 若 ledger 存在 `run_clock` 则该值必须等于全部 artifact 的 `created_at`；并按 `artifact_id` **全量**复算每条 `inputs[].hash` + 断言期望 `inputs` 边集合（清空/删项即 FAIL，不得只对已有项复算）。黄金向量含：固定对象（顶层 `created_at` / 嵌套 `created_at` / 其他字段）→ 硬编码摘要；断言顶层被剔除、嵌套仍参与、输入对象不被变异 |
| **D4** | 落地落点与 kernel 白名单 | 代码提交：`workflow-transformer/design/project.py`（`resolve_clock` 归一 + 共享 `is_canonical_clock` + `h` 剔 `created_at`）、`workflow-transformer/design/check_artifacts.py`（`h` + §5 检查 + 全量 `inputs[]`）、`compiler/kernel/ledger.py`（`EVENT_NAMES` 增 `run_clock`）+ `compiler/kernel/runner.py`（clock 选项与写/恢复路径；**kernel 允许改动文件白名单 = 这两个文件**，不新增 kernel 文件）、`workflow-transformer/knowledge/project.py`（同规范化/同 `h` 规则）、`examples/knowledge-e2e/harness.py`（`resolve_clock` 委托单一实现 + `DEFAULT_CLOCK` 静默回退改 fail-closed）、`examples/knowledge-e2e/run_live.py`（显式注入）、`examples/knowledge-e2e/README.md` 旧口径行、测试。**共享策略**：domain 内共享 `is_canonical_clock`（design `project.py` 导出、`check_artifacts.py` 引用）；**kernel 不 import domain** ⇒ 如需自带副本则用黄金向量固定；knowledge 同规则同向量 |
| **D5** | 交付包刷新提交（独立） | 独立提交、**不得**混入代码提交；重投影已提交 artifacts，**判据以 `U`/`E` 机判为准，不写死数量**（按当前结构预计 `E` ≈ 50 份 artifacts 全 `M` —— 5 份 `spec.json` 自哈希不在自身信封 ⇒ 字节不变；`handoff.json` 与五个 `graph_hash` 字节不变）。重投影命令固定注入串 `PROJECT_CLOCK=1970-01-01T00:00:00Z PYTHONDONTWRITEBYTECODE=1`，在临时树/沙箱产出后再落入工作树（禁止在仓库树内直接跑测试产出 `.pyc`/临时文件）；5 份 `handoff.json` 不入提交、不得伪改 / 仅改模式；`graph.schema.json` 与五份 `graph.json` 字节不变。代码提交后、刷新提交前 `DeliveryFreshnessTest` 的 HEAD 判据暂时红属预期，**最终 HEAD 必须全绿** |
| **D6** | 边界 | 不改时间来源（`ADR-design-003` §4）；**不声称**「不同规范时钟也逐字节一致」（仅 `created_at` 字段不同）；旧 run 只可用旧实现/旧哈希域复现原字节，重投影旧 run 视为新一代产物（真源 `docs/architecture/design-e2e-projections.md:53`，不另改）；knowledge 的 `run_clock` 载体偏离（`knowledge-e2e-projections.md` §3.1）保持另案；不改 `docs/adr/**` 与 `docs/architecture/**`；不改 schema / 五份主夹具（除交付包刷新）；**7 份 `spec.json` 不含自身哈希 ⇒ 不变** |
| **D7** | 验收映射 | 逐条映射 `ADR-design-004` Verification AC1–AC7（本文 Acceptance AC1–AC7）；另加 AC8 守卫与回归、AC9 遗留清扫；AC 复选框在 verifier 验收前保持未勾 |
| **D8** | 恢复 / 写入契约（metis P0 补齐） | **事件形状**：沿用 `Ledger.append` 现有 envelope `{"run_id","event":"run_clock","payload":{"clock":"<规范串>","source":"injected\|restored"}}`；读取时兼容 `payload.clock` 与顶层 `clock`（协议文档示例）。**写入者/时机**：runner 每次非重放 run 写恰一条（相对既有事件的位置由 design.md 定稿，不改 `run_started`/`capability_probe` 语义；受影响既有测试显式更新）。**恢复入口**：`project.resolve_clock(clock=None, *, restored=None)`；恢复判定见 D2；`project()` / CLI 透传 `restored`（ledger 读取由 runner/调用方完成）。**runner**：`RunOptions.clock: str \| None = None` + CLI `--clock`；优先级 显式 `--clock` > `PROJECT_CLOCK` > ledger 恢复值；无值且非重放 ⇒ `MISSING_CLOCK`。**check_artifacts**：ledger 取 `<graph_dir>/events.jsonl`（缺失 ⇒ 跳过 run_clock 比对、不失败；存在但无 `run_clock` ⇒ 不比对；同 run 多条 / 非规范 ⇒ FAIL 带 `INVALID_CLOCK` 标识；坏 JSON 行按既有台账错误处理）；终态 artifact 过滤 = `artifacts/*.json` 中已知 `type` 的终态 artifact（排除 `stage_view`/诊断/非 JSON），空目录/缺文件不得 KeyError 或平凡全绿；报告输出稳定 FAIL 标识（测试断言文本 + rc） |
| **D9** | 既有守卫兼容改造（metis P0） | `test_projection.py::test_no_wall_clock_fallback` 从「源码不含 `datetime` 子串」改为**挂钟调用点级**断言（禁用 `datetime.now/utcnow/today` 等，AST 或等价可红判定）+ 自检能红；`test_injected_value_is_written_verbatim` 改为规范归一断言（非规范输入 ⇒ 写规范串；同规范串 ⇒ 逐字节一致）；`compiler/tests/test_knowledge_example_harness.py` 约 20 处 `run_case` 调用与 `examples/knowledge-e2e/run_live.py` 显式注入固定时钟（setUp/env 或 `clock` 参数），保留无 env 失败正反例 |

## 范围

**In Scope**：

1. **design 域**：`project.py` 时钟归一 + `is_canonical_clock` + `h` 剔 `created_at` + 恢复/冲突（D2/D8）；`check_artifacts.py` 同 `h` + §5 检查 + 全量 `inputs[]` + 期望边集合 + 稳定 FAIL 标识；测试（AC1–AC7）。
2. **kernel**：`compiler/kernel/ledger.py` `EVENT_NAMES` 增 `run_clock`；`compiler/kernel/runner.py` clock 选项 + 写/恢复路径（D8）。
3. **knowledge 域**：`workflow-transformer/knowledge/project.py` 同规范化/同 `h` 规则（防御性 no-op）；`examples/knowledge-e2e/harness.py` `DEFAULT_CLOCK` 去静默回退 + 委托单一 `resolve_clock`；`examples/knowledge-e2e/run_live.py` 显式注入；`examples/knowledge-e2e/README.md` 旧口径行；相关测试显式固定时钟。
4. **交付包刷新提交**（独立、按 D5）。
5. **守卫与回归**（含 D9 既有守卫兼容改造）。

**Out of Scope**：

- 时间来源裁决（`ADR-design-003` §4 已定强制注入；不改）。
- knowledge `run_clock` 载体偏离修复（另案，`knowledge-e2e-projections.md` §3.1）。
- schema 改动 / 五份主夹具改动 / 五份 `handoff.json` 改动 / 给 knowledge 产物增加 `created_at` 或 envelope；新增落点（`.meta.json` 等）。
- `docs/adr/**` 与 `docs/architecture/**` 的同步（architect 已落）。
- 其他 BL 项（BL-7 / BL-6 历史口径等）只记录。

## Why

`ADR-design-004` 已 `Accepted`，但其落地实施尚不存在：现状 `resolve_clock` 原样透传（不解析、不规范化），`created_at` 仍参与 `h(obj)` ⇒ 不同时钟值会改 `inputs[].hash` 与整条下游哈希链（`ADR-design-001` 风险条），`ADR-design-001` AC6 的「同图重投影逐字节」无法成立；`check_artifacts.py` 只校验部分 `inputs[]` 边、无规范形式 / 跨 artifact 同值校验；`EVENT_NAMES` 无 `run_clock`、`project()` 无恢复入口；knowledge 域 `harness.py` 仍有 `DEFAULT_CLOCK` 静默回退；`test_projection.py::test_no_wall_clock_fallback` 以「源码不含 `datetime` 子串」为判据，会与规范时钟解析实现冲突。

补充事实（metis 核对）：knowledge 域 artifacts **当前没有 `created_at` 字段**（`knowledge/project.py` `project_all` 输出；`compiler/tests/test_knowledge_example_harness.py` 断言不存在）⇒ 其「同规则」是**防御性 no-op**，不得为它扩 schema/产物形态；且 `h(spec)` 不在 `spec.json` 自身信封 ⇒ 按当前结构重投影预计 `E` ≈ 50 份 artifacts（5 份 `spec.json` 字节不变），**不得写死 55**。

不做本 change 的后果：`created_at` 污染 `inputs[].hash` 的风险条保持开启；规范串/同值/全量 inputs 完整性补偿缺席；`run_clock` 写入/恢复/冲突 fail-closed 无载体；`ADR-design-004` 的 Verification AC1–AC7 无法验收。

## What Changes

1. **design 域时钟**（`workflow-transformer/design/project.py`）：`resolve_clock` 按 D1 归一到规范串（受限 RFC 3339 子集、真实日期校验、UTC 转换后向下截断小数秒、拒项列表）；新增共享 `is_canonical_clock`（严格校验不归一）；按 D2/D8 实现来源优先级、恢复入口与冲突 fail-closed（`INVALID_CLOCK` / `MISSING_CLOCK`，空串 / 显式非法不回退 env；恢复路径绕过归一化并做重复/不等冲突校验）。
2. **哈希域**（`project.py` 与 `check_artifacts.py`）：`h(obj)` 非变异剔顶层 `created_at`（同算法 + 黄金向量对照；`handoff.py` 等仅图副本不纳入）；`graph_hash = h(g)` 不变；`created_at` 仍写入 artifact。
3. **完整性补偿**（`check_artifacts.py`）：每份 artifact `created_at` 为规范串；同次调用目录内全部终态 artifact 同值；ledger 有 `run_clock` 时相等；按 `artifact_id` 全量复算每条 `inputs[].hash` + 期望 `inputs` 边集合；稳定 FAIL 标识；终态 artifact 过滤与空目录不空转。
4. **kernel + runner**（`compiler/kernel/ledger.py` + `runner.py`）：`EVENT_NAMES` 增 `run_clock`；runner `RunOptions.clock` / CLI `--clock` 写恰一条、恢复严格校验（非规范 / 同 run 重复 / 与注入或重放模式 `PROJECT_CLOCK` 不等 ⇒ `INVALID_CLOCK`）。
5. **knowledge 域**（`workflow-transformer/knowledge/project.py` + `examples/knowledge-e2e/harness.py` + `run_live.py`）：同规范化/同 `h` 规则（防御性 no-op，不新增字段）；`DEFAULT_CLOCK` 静默回退改 fail-closed（测试改显式固定注入）；`README.md` 旧口径行同步。
6. **测试与守卫**：更新 `test_injected_value_is_written_verbatim`、`test_no_wall_clock_fallback`；补 AC1–AC7 正反例（含阴性对照、篡改反例、重放冲突、黄金向量、全量 inputs）。
7. **交付包刷新提交**（独立、按 D5 / `ADR-design-011` AC8 修订判据）：重投影 artifacts，`E` 机判（预计 ≈50 份 artifacts 全 `M`，5 份 `spec.json` 不变）；5 份 `handoff.json` 字节不变不入；`graph.schema.json`、五份 `graph.json`、五个 `graph_hash` 字节不变。

## Capabilities

- **C1** 规范时钟**归一与严格校验**：`resolve_clock` 输出唯一规范串；`is_canonical_clock` 只判不改；非法输入结构化错误（`INVALID_CLOCK` / `MISSING_CLOCK`）且零写出。
- **C2** 时钟无关的**内容哈希**：`h(obj)` 剔顶层 `created_at`，不同规范时钟下 `h` 与 `inputs[].hash` 不变；`graph_hash` 不变。
- **C3** **完整性补偿**：规范串 + 同次投影同值 + 对 `run_clock` + 全量 `inputs[]` 复算 + 期望边集合，补回移出哈希域后的篡改面。
- **C4** **knowledge 域同规则 + fail-closed**：knowledge `project.py` 同规范化/同 `h`（防御性 no-op）；`DEFAULT_CLOCK` 不再静默回退。
- **C5** **交付包按 E 刷新可机判**：独立关闭提交路径集恰为机判变化集 `E`（`handoff.json` 字节不变不入）。

## Impact

- **代码**：`workflow-transformer/design/{project.py,check_artifacts.py}`、`workflow-transformer/knowledge/project.py`、`examples/knowledge-e2e/{harness.py,run_live.py,README.md}`、`compiler/kernel/{ledger.py,runner.py}`、相应测试；交付包刷新提交（预期 ≈50 份 artifacts）。
- **不改**：时间来源（`ADR-design-003` §4）；schema / 五份主夹具 / 五份 `handoff.json` 字节；`docs/adr/**` 与 `docs/architecture/**`；仅哈希图的 `h` 副本；不新增 `.meta.json` 等落点；不给 knowledge 产物加 `created_at`。
- **风险**：① 小秒截断使不同亚秒输入归一为同串（接受并注明）；② 旧 run 的 `run_clock` 若为非规范串 ⇒ 重放 `INVALID_CLOCK` fail-closed（不臆造归一）；③ `inputs[].hash` 不再证明 `created_at` 未篡改 ⇒ 依赖 AC4 的 §5 检查落地，检查未实现就发布即留篡改面；④ 落地前「同规范时钟 ⇒ 逐字节」仍不可声称；⑤ 代码提交与刷新提交之间 `DeliveryFreshnessTest` HEAD 判据暂时红（预期，最终 HEAD 全绿）。
- **基线**：实施基线 = 当前 HEAD（含 `ADR-design-004/005/007` 转正 `cbf72d4`、`ADR-design-011` AC8 修订 `3d91d15`、断言同步 `ebc1bbd`）；实施影响评估记录在 change 的 `design.md`。

## Acceptance

> **总则**：① 反例必须断言具体 `code`/字段/字节（`check_artifacts` 断言稳定 FAIL 标识 + rc）；② 每项新判据须有「正例 + 反例 + 自检能红」，空输入不得平凡全绿；③ 断言对象 = 函数返回值/错误码/artifact 字节/`check_artifacts` 结果/提交路径集，不对 ADR 文本做朴素 grep。

- [ ] **AC1 规范形式与归一**：`resolve_clock("2030-01-02T03:04:05+00:00")` → `"2030-01-02T03:04:05Z"`；`"2030-01-02T03:04:05.999Z"` → `"2030-01-02T03:04:05Z"`；`"2024-02-29T23:59:59-01:00"` → `"2024-03-01T00:59:59Z"`（跨日/跨月进位）；`is_canonical_clock("2030-01-02T03:04:05Z")` 真、`"2030-01-02T03:04:05+00:00"` 假。**边界向量**：小数秒 1–9 位（含 7–9 位）、小数秒 + 负时区跨日截断、pre-1970 向下截断、转换溢出（`0001-01-01T00:00:00+01:00` 拒）、闰年（2000 合法 / 1900 非法 / `2024-02-30` 非法）、`24:00`、`+24:00`/`+00:60`、小写 `t`/`z`、`:60`、`-00:00`、缺时区、首尾空白、非字符串（bool/int 拒）。
- [ ] **AC2 非法/缺失/无回退**：未设且无 `run_clock` ⇒ `MISSING_CLOCK`；空串（含 `PROJECT_CLOCK=""`）、显式非法而 env 合法 ⇒ `INVALID_CLOCK`（不回退 env）；显式合法而 env 非法 ⇒ 用显式值（不回退）；`resolve_clock(clock=None)` 与 env 未设置/空串/非法组合各有断言（结构化错误、零写出）。
- [ ] **AC3 哈希域与阴性对照**：同图两个不同**规范**时钟投影 ⇒ 每份 artifact 的 `inputs[].hash` 与 `h(artifact)` 全等、`created_at` 不同；同一规范时钟两次投影 ⇒ 逐字节一致；**阴性对照**：改任一非时钟字段 ⇒ `h` 必须变（防恒定哈希恒真）；**黄金向量**：固定对象（顶层 `created_at` / 嵌套 `created_at` / 其他字段）→ 硬编码摘要，断言顶层被剔除、嵌套仍参与、输入对象不被变异；副本清单（D3）逐个覆盖。
- [ ] **AC4 `inputs[].hash` 不随 `created_at` 变（三条独立反例）**：仅改 upstream artifact 的 `created_at` ⇒ `h(upstream)` 不变、下游 `inputs[].hash` 不变；`check_artifacts` 对以下三类篡改**各自独立**断言 FAIL：① `created_at` 改为非规范串；② 改合法规范串但与其他 artifact 不同值；③ 改合法规范串且同值但与 ledger `run_clock` 不符；并含 `inputs` 单条篡改 / 引用不存在 `artifact_id` / `inputs` 清空或删项（期望边集合）反例，断言稳定 FAIL 标识 + rc。
- [ ] **AC5 重放与冲突**：`run_clock` 恢复同一规范串 ⇒ 投影逐字节一致（restored 单独成功；restored + 显式归一后相等成功；restored + `PROJECT_CLOCK` 未设置 / 相等成功）；`run_clock` 非规范 ⇒ `INVALID_CLOCK`；**同 `run_id` 重复 `run_clock`** ⇒ `INVALID_CLOCK`；**同 ledger 不同 `run_id` 各有 `run_clock` 不误判**；恢复值与显式注入不等（归一后）⇒ `INVALID_CLOCK`；重放模式下 `PROJECT_CLOCK` 已设置且不等（含空串）⇒ `INVALID_CLOCK`；runner 写恰一条 `run_clock` 与无时钟失败断言。
- [ ] **AC6 落地迁移与检查**：`project.py` / `check_artifacts.py` 的 `h` 算法一致（黄金向量对照；仅图副本不纳入清单）；`check_artifacts` 按 `artifact_id` 校验**每一条** `inputs[]` + 期望边集合；已提交 artifacts 重投影后全绿；`graph.schema.json` 与五份主夹具、五份 `handoff.json`、五个 `graph_hash` 字节不变；代码提交与交付包刷新提交分开；**按修订后的 ADR-011 AC8 第 2 条**，刷新提交路径集 = 机判变化集 `E`（**不写死数量；按当前结构预计 ≈50 份 artifacts 全 `M`，5 份 `spec.json` 字节不变**，`handoff.json` 不变不入），不得为凑 `M` 伪改 handoff；重投影用固定注入串 + 临时树/沙箱（`PYTHONDONTWRITEBYTECODE=1`）。
- [ ] **AC7 knowledge 与历史边界**：knowledge 域 `project.py` / `examples/knowledge-e2e/harness.py` / `run_live.py` 纳入同一规范/哈希规则（`DEFAULT_CLOCK` 不作生产回退；无 env ⇒ fail-closed；已有约 20 处 `run_case` 调用显式注入固定时钟；`resolve_clock` 委托单一实现）；**不新增 `created_at` 字段/schema**（`h` 剔除为防御性 no-op，合成对象测试）；其 `run_clock` 载体偏离保持另案；历史边界指向既有真源 `design-e2e-projections.md:53`；`examples/knowledge-e2e/README.md` 旧口径行同步。
- [ ] **AC8 守卫与回归**：`test_single_impl` / `test_predicate_source` / `test_landing_order` 全绿（含已同步的 `DeliveryFreshnessTest`）；`compiler/tests` / design / knowledge / plan / exec 回归全绿（写实测数）；`sha256sum -c compiler/fixtures/SHA256SUMS` 7/7（仓库根执行）；`compiler/kernel/**` 改动仅限白名单 `ledger.py` + `runner.py`；`test_no_wall_clock_fallback` 改为挂钟调用点级断言（自检能红）；`test_injected_value_is_written_verbatim` 改规范归一断言；实现窗口内 `docs/adr/**`、`docs/architecture/**` 零 diff。
- [ ] **AC9 遗留清扫**：本 change 范围内无 TODO / 半截实现 / 注释掉的代码 / 临时调试日志 / 被 skip 的测试 / 未替换的 mock / 临时 fallback；范围外既存登记项只记录不清理。

## metis 结论

> metis 独立复审（2026-12-22，1 轮，session `ses_d64239c06ffe3k16SKoXhoZPuS`）。逐条处置见「复审处置」段。

- **隐藏意图**：让 `ADR-design-004` AC1–AC7 与 `ADR-design-001` AC6/风险条首次可机判验收，不只看实现步骤；交付包刷新按当前结构预计 `E` ≈ **50 份** artifacts（5 份 `spec.json` 不变），不是 55；knowledge artifacts 当前**无 `created_at`**（规则应是防御性 no-op，不扩 schema/产物）；`run_clock` 真正缺口是写入者/读取者/恢复入口未定义；`test_no_wall_clock_fallback` 的「源码不含 `datetime`」守卫会与解析实现冲突；`EVENT_NAMES` 只是最小动作。
- **歧义**：恢复 API 缺失（`project()`/`resolve_clock` 无 `restored`/ledger 参数；「重放模式」未定义）；`run_clock` 行形状不一致（协议示例顶层 `clock/source` vs `Ledger.append` 的 `payload` envelope）；重复 `run_clock` 作用域（须限同 `run_id`，否则误伤同 ledger 多 run）；显式注入与恢复值比较是否先归一；`is_canonical_clock`「共享」边界（kernel 不得 import domain）；`h` 副本不止「第三份」；`check_artifacts` 终态 artifact 过滤 / ledger 定位 / 无 ledger / `inputs` 清空绕过 / 无 code 错误结构；D5 预期变化集勿写死；knowledge `resolve_clock` 归属与 harness 委托；AC7 文档要求与 docs 边界矛盾。
- **AI slop 风险**：clock abstraction / shared 模块 / 新 kernel 文件（撞 ADR-011 AC2(i) 与 kernel 白名单）；给 knowledge 产物补 `created_at`/envelope（无授权扩面，撞既有断言）；用「全量 inputs 复算」代替期望边集合（删空即可假绿）；AC4 三条篡改任一命中即红（掩盖判别力）；`check_artifacts` 只打印字符串靠 `assertNotIn`/rc；在仓库工作树直接重投影（`.pyc`/污染）。
- **缺失的验收标准**：恢复/冲突正反例全组合（restored 单独、+显式相等/不等、+env 未设/相等/不等、非规范、同 run 重复、不同 run 不误判、归一后比较）；runner 写入/恢复契约（`RunOptions.clock`/CLI/优先级/事件形状/时序/无时钟失败/多 run）；`test_no_wall_clock_fallback` 改为调用点级并自检能红；`test_injected_value_is_written_verbatim` 归一断言；时钟边界向量（小数秒 1–9、pre-1970、溢出、闰年、24:00、时区）；`h` 黄金向量（顶层剔/嵌套保留/不变异）；`check_artifacts` 独立反例（非规范/跨 artifact 不同/对 run_clock 不符/run_clock 非规范重复/inputs 单条篡改/引用不存在/清空/空目录/非终态文件）；knowledge fail-closed 落地（约 20 处 `run_case` + `run_live.py` 注入）；交付包实测 `E` + 5 handoff 不变不入 + 无仅改模式；AC8/9 补充（kernel 白名单、`sha256sum` 工作目录、旧口径文档处理）。
- **边界情况**：空 `artifacts/`/缺字段/非 JSON/`stage_view` 残留；时钟字符串边界（空白/Unicode 数字/负年/超范围时区/大小写/闰秒/小数秒 10 位/`24:00`/溢出/pre-epoch 截断方向）；env 与参数组合（空串/非法/`None`/bool）；台账边界（无/空/半截 JSON/多 run/两种形状/缺字段/不同目录）；artifact 篡改与结构（缺/非串/inputs 删项/重复 id/诊断文件）；写盘与并发（校验失败前不得 mkdir；`.pyc` 不入提交）；提交序列（代码提交→刷新提交之间 HEAD 判据暂红，最终全绿；历史 `09f3f40` 仍满足新判据）。
- **建议修改**：**P0** ① 修正 D5/AC6 预期 `E`（约 50）且不写死 + 重投影命令/沙箱；② 补恢复/写入契约（D8）+ 受影响的既有测试/调用点清单；③ 明确共享副本策略 + `h` 副本纳/排表 + 黄金向量；④ 修既有守卫兼容（`test_no_wall_clock_fallback`、`test_injected_value_is_written_verbatim`、knowledge ~20 处 + `run_live.py`）；⑤ knowledge 去歧义（无 `created_at` / 防御性 no-op / README 旧口径）。**P1** ⑥ `check_artifacts` 判据与错误结构 + 期望 inputs 边集合 + FAIL 标识；⑦ AC4/AC5 反例拆分与 AC1/AC2 边界向量；⑧ 提交/守卫顺序 + kernel 白名单 + `.pyc` 禁令。**P2** ⑨ 不分拆（ADR-004 决策 7 同一 change + AC7 同框），change 内按 kernel→design→knowledge→测试/守卫→独立刷新提交分提交；⑩ 措辞/测试卫生。

## 复审处置（metis → 草稿）

- **P0-1 → 已定**：D5/AC6 改为「以 `U`/`E` 机判为准，不写死数量；按当前结构预计 `E` ≈ 50 份 artifacts（5 份 `spec.json` 不变），5 份 `handoff.json` 不变不入」；写明重投影固定注入串 + 临时树/沙箱 + `PYTHONDONTWRITEBYTECODE=1`。
- **P0-2 → 已定**：新增 **D8**（恢复/写入契约）——`run_clock` 行形状（沿用 `Ledger.append` envelope，读兼容两形状）、同 `run_id` 去重作用域、`resolve_clock(clock=None, *, restored=None)`、显式注入先归一再与 `restored` 比较、`RunOptions.clock`/CLI `--clock`/优先级、runner 写恰一条、`check_artifacts` ledger 定位与缺失处理、终态 artifact 过滤、稳定 FAIL 标识；并列出受影响调用点（`test_kernel_runner.py`、`test_prompt_retry_e2e.py`、`test_knowledge_example_harness.py`、`run_live.py`、`examples/design-e2e/harness.py` 是否需要写 run_clock 由 design.md 定稿）。
- **P0-3 → 已定**：D3 写入 `h` 副本纳/排表（纳入 = `design/project.py`、`check_artifacts.py`、`knowledge/project.py`；不纳入 = 仅图副本 `handoff.py` / `check_handoff.py` / `check_ledgers.py` / `examples/design-e2e/harness.py::canon_hash`）；D4 写明 kernel 不 import domain、副本用黄金向量固定；AC3 补嵌套保留/输入非变异断言。
- **P0-4 → 已定**：新增 **D9**；AC7/AC8 写明 `test_no_wall_clock_fallback` 改挂钟调用点级（自检能红）、`test_injected_value_is_written_verbatim` 改规范归一断言、knowledge ~20 处 `run_case` + `run_live.py` 显式固定注入。
- **P0-5 → 已定**：D3/D6/AC7 写明 knowledge artifacts 当前无 `created_at`、不新增字段/schema（防御性 no-op + 合成对象测试）、`harness.resolve_clock` 委托单一实现、`examples/knowledge-e2e/README.md` 旧口径行同步。
- **P1-6 → 已定**：D3/D8/AC4 补 `check_artifacts` 期望 `inputs` 边集合、稳定 FAIL 标识 + rc、终态 artifact 过滤、空目录不空转、坏 JSON/重复 `run_clock` 处理。
- **P1-7 → 已定**：AC4 三条篡改反例拆为独立断言；AC5 补全部正例/边界（不同 `run_id` 不误判、归一后比较、`PROJECT_CLOCK=""`）；AC1/AC2 增边界向量（小数秒 1–9、pre-1970、溢出、闰年、`24:00`、时区）。
- **P1-8 → 已定**：D4 写 kernel 改动白名单仅 `ledger.py` + `runner.py`（不新增 kernel 文件）；AC6 记「代码提交→刷新提交之间 HEAD 判据暂红属预期，最终全绿」；AC8 注明 `sha256sum -c` 在仓库根执行。
- **P2-9 → 采纳**：**不分拆**（`ADR-design-004` 决策 7 同一 change + AC7 两域同框）；change 内按「kernel 支持 → design 域 → knowledge 域 → 测试/守卫 → 独立交付包刷新提交」分提交。
- **P2-10 → 采纳**：`h` 表达式切片写清；AC7 历史边界指向既有真源 `design-e2e-projections.md:53`；测试不得直接写仓库树（临时树/沙箱）。
