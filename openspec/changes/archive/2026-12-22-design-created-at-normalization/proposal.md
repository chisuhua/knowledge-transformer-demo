# design-created-at-normalization

**ac_sharing**: full
**source_improvement**: design-created-at-normalization
**siblings**: []

## Why

`ADR-design-004` 已 `Accepted`，但其落地实施尚不存在：现状 `resolve_clock` 原样透传（不解析、不规范化），`created_at` 仍参与 `h(obj)` ⇒ 不同时钟值会改 `inputs[].hash` 与整条下游哈希链（`ADR-design-001` 风险条），`ADR-design-001` AC6 的「同图重投影逐字节」无法成立；`check_artifacts.py` 只校验部分 `inputs[]` 边、无规范形式 / 跨 artifact 同值校验；`EVENT_NAMES` 无 `run_clock`、`project()` 无恢复入口；knowledge 域 `harness.py` 仍有 `DEFAULT_CLOCK` 静默回退；`test_projection.py::test_no_wall_clock_fallback` 以「源码不含 `datetime` 子串」为判据，会与规范时钟解析实现冲突。

补充事实（metis 核对）：knowledge 域 artifacts **当前没有 `created_at` 字段**（`knowledge/project.py` `project_all` 输出；`compiler/tests/test_knowledge_example_harness.py` 断言不存在）⇒ 其「同规则」是**防御性 no-op**，不得为它扩 schema/产物形态；且 `h(spec)` 不在 `spec.json` 自身信封 ⇒ 按当前结构重投影预计 `E` ≈ 50 份 artifacts（5 份 `spec.json` 字节不变），**不得写死 55**。

不做本 change 的后果：`created_at` 污染 `inputs[].hash` 的风险条保持开启；规范串/同值/全量 inputs 完整性补偿缺席；`run_clock` 写入/恢复/冲突 fail-closed 无载体；`ADR-design-004` 的 Verification AC1–AC7 无法验收。

- **ADR-design-004**（`Accepted`，2026-12-22）：`created_at` 规范形式 RFC 3339 UTC 秒精度 `YYYY-MM-DDTHH:MM:SSZ`；归一口 `resolve_clock` 与严格校验 `is_canonical_clock` 拆责；`created_at` 移出内容哈希域（`h(obj)` 剔顶层 `created_at`）+ §5 完整性补偿；落地责任见决策 7，Verification AC1–AC7。审稿：`.rddf/reviews/ADR-design-004-created-at-normalization.md`；转正：`.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`。
- **ADR-design-003**（§4 强制时钟 / AC4）：`PROJECT_CLOCK` / 注入 `clock` 强制；注入值经 `resolve_clock` 归一为规范串后写入；`is_canonical_clock` 严格校验；逐字节重放与 `created_at` 哈希域口径见 `ADR-design-004`。
- **ADR-design-011**（`Accepted`）：域实现留 `workflow-transformer/design/`；`compiler/kernel/**` 不得含 design 词汇且不得 import `workflow-transformer`（AC2(i)）；**AC8（2026-12-22 修订）** 交付包新鲜度：关闭提交路径集 = 机判变化集 `E`（`U` 中 `C^` 字节 ≠ `fresh_C`），`E=∅` 不产关闭提交、仍须 HEAD 重投影；断言已由 `compiler/tests/test_landing_order.py::DeliveryFreshnessTest` 同步（`ebc1bbd`）。
- **ADR-design-001**（AC6 / 风险条）：`created_at` 污染 `inputs[].hash` 的风险条由 `ADR-design-004` 闭合；同规范时钟逐字节承诺。
- **共享真源**（只引用不复制）：`docs/architecture/design-e2e-projections.md` §3/§4；`docs/architecture/knowledge-e2e-projections.md` §3/§4。

## What Changes

**In Scope**:

- **design 域**：`project.py` 时钟归一 + `is_canonical_clock` + `h` 剔 `created_at` + 恢复/冲突（D2/D8）；`check_artifacts.py` 同 `h` + §5 检查 + 全量 `inputs[]` + 期望边集合 + 稳定 FAIL 标识；测试（AC1–AC7）。
- **kernel**：`compiler/kernel/ledger.py` `EVENT_NAMES` 增 `run_clock`；`compiler/kernel/runner.py` clock 选项 + 写/恢复路径（D8）。
- **knowledge 域**：`workflow-transformer/knowledge/project.py` 同规范化/同 `h` 规则（防御性 no-op）；`examples/knowledge-e2e/harness.py` `DEFAULT_CLOCK` 去静默回退 + 委托单一 `resolve_clock`；`examples/knowledge-e2e/run_live.py` 显式注入；`examples/knowledge-e2e/README.md` 旧口径行；相关测试显式固定时钟。
- **交付包刷新提交**（独立、按 D5）。
- **守卫与回归**（含 D9 既有守卫兼容改造）。

**Out of Scope**:

- 时间来源裁决（`ADR-design-003` §4 已定强制注入；不改）。
- knowledge `run_clock` 载体偏离修复（另案，`knowledge-e2e-projections.md` §3.1）。
- schema 改动 / 五份主夹具改动 / 五份 `handoff.json` 改动 / 给 knowledge 产物增加 `created_at` 或 envelope；新增落点（`.meta.json` 等）。
- `docs/adr/**` 与 `docs/architecture/**` 的同步（architect 已落）。
- 其他 BL 项（BL-7 / BL-6 历史口径等）只记录。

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

