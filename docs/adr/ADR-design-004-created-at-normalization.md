# ADR-design-004 · `created_at` 的规范化与哈希域边界

## 元数据

| 项 | 值 |
|---|---|
| Status | **`Accepted`**（2026-12-22 转 Accepted；**落地 change `design-created-at-normalization` 已实施并归档（2026-12-22）**；change Acceptance AC1–AC9 = 9/9 pass（`.rddf/reviews/design-created-at-normalization-verify.md`）；依「AC 映射」覆盖本文 Verification AC1–AC7（**本文复选框未勾**）；转正批次 oracle → critic 双审见 `.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`。原起草审稿：2026-12-21 起草；oracle 首轮 REJECT → 复审 APPROVE；critic 第 1 轮 REJECT → 第 2 轮 APPROVE，无 BLOCKER；审稿报告 `.rddf/reviews/ADR-design-004-created-at-normalization.md`。✅ 决策 7 对 `ADR-design-011` AC8 第 2/6 条的修订**已获用户批准**（2026-12-22），并已落盘至 `ADR-design-011`（见该文档「用户裁决」2026-12-22 条与 AC8 第 2/6 条）） |
| Date | 2026-12-21 |
| Author | architect session（本仓库） |
| Parent | `ADR-design-001`（AC6 / 风险条「`created_at` 污染下游 `inputs.hash`」）、`ADR-design-003`（§4 时钟强制、AC4） |
| 关联 change | `openspec/changes/archive/2026-12-22-design-created-at-normalization/`（**已立项、已实施、已归档**；实现提交 `fa3df6d` / `fec76b1`，关闭提交 `5dd20a0`（master 对应提交 `f5ede24`），归档提交 `222348a`，记录同步 `39b0f62`；improvement `.rddf/improvements/design-created-at-normalization.md`） |
| AC 映射 | 本文 Verification **AC1→change AC1；AC2→change AC1+AC2；AC3–AC7→change 同号 AC3–AC7**（主映射 + AC2 交叉覆盖；change 额外 AC8 守卫与回归 / AC9 遗留清扫属实现级契约，不映射本文 Verification） |
| 审稿报告 | 起草：`.rddf/reviews/ADR-design-004-created-at-normalization.md`；转正：`.rddf/reviews/ADR-design-004-005-007-acceptance-review.md`；后续闭合（原 critic BLOCKER 的 AC8 修订）：`.rddf/reviews/ADR-design-011-ac8-revision-review.md`；验收：`.rddf/reviews/design-created-at-normalization-verify.md` |
| 机制真源 | `docs/architecture/design-e2e-projections.md` §3/§4 |

## 背景与问题

`ADR-design-003` §4 已裁决**强制时钟**（`PROJECT_CLOCK` / `run_clock`，不得回退 `datetime.now()`），并把**格式 / 时区 / 精度规范化**与「`created_at` 是否移出哈希域」留给本 ADR。未决期间：

- `ADR-design-001` AC6 的「同图重投影（规范化后逐字节）」只能按「规范化后的近似重放」验收，**不得声称逐字节一致**；
- `h(obj)` 把 `created_at` 计入内容哈希 ⇒ 不同时间值会改 `inputs[].hash` 与整条下游哈希链（ADR-001 风险条）；
- `common.schema.json` 只要求 `created_at` 为 `string` / `format: date-time`（**不**约束 UTC/秒精度/大写 Z）；`check_artifacts.py` 无规范形式/跨 artifact 同值校验；
- `compiler/kernel/ledger.py` 的 `EVENT_NAMES` **不含 `run_clock`**（写它会 `ValueError`）；knowledge 域沿用本 ADR 的规范化/哈希域归属（`docs/architecture/knowledge-e2e-projections.md`），但其 `run_clock` 载体偏离仍登记为另案。

### 实测前提（落地前）

| 事实 | 证据 |
|---|---|
| `h(obj) = "sha256:" + sha256(canon(obj))[:16]`（`sort_keys` 紧凑 JSON）；`inputs[].hash = h(upstream)` | `project.py:25-30,181,…`；`check_artifacts.py:31-36,115-138` |
| `resolve_clock` 现值原样透传（`clock` 真值判断）、缺注入 fail-closed；不回退挂钟 | `project.py:48-61`；`tests/test_projection.py` |
| `created_at` 参与 `h(obj)` ⇒ 改它即改下游 `inputs[].hash` | 同上 |
| artifacts 的 `created_at` 实测 = `1970-01-01T00:00:00Z` | `sample/artifacts/spec.json:12` |
| `EVENT_NAMES` 无 `run_clock` ⇒ 设计域/知识域的 run_clock 台账载体均未实现 | `compiler/kernel/ledger.py`；`knowledge-e2e-projections.md` §3.1 |
| knowledge 域有独立 `project.py`（`resolve_clock` 与 `h`）与 `examples/knowledge-e2e/harness.py` 的 `DEFAULT_CLOCK` 回退 | `workflow-transformer/knowledge/project.py:40-46`；`examples/knowledge-e2e/harness.py:186-187` |
| `check_artifacts` 只校验部分 `inputs[]` 边（非全量按 `artifact_id` 复算） | `check_artifacts.py:112-138` |

## 决策

**规范时钟 = RFC 3339 UTC 秒精度 `YYYY-MM-DDTHH:MM:SSZ`；「归一化」与「规范串校验」拆成两个职责（注入值归一走 `resolve_clock`，恢复/写入/产物检查只做严格校验、不归一）；`created_at` 移出内容哈希域（`h(obj)` 剔顶层 `created_at`），并以「规范串 + 跨 artifact 同值 + 与 run_clock 相等 + 全量 inputs 复算」补回完整性。**

1. **规范形式**：`YYYY-MM-DDTHH:MM:SSZ`（UTC、秒精度、大写 `Z`、无小数秒、无 `±HH:MM` 后缀）。`created_at` 一律写规范串。
2. **两个职责分开**：
   - **`resolve_clock()`（注入值唯一归一化入口，仅用于显式值 / `PROJECT_CLOCK`）**：接受**受限 RFC 3339 子集**输入 → 归一到规范串。子集边界：`YYYY-MM-DDTHH:MM:SS` + 可选小数秒（`.` 后 1–9 位）+ 时区（`Z` 或 `±HH:MM`）；**强制**校验真实日期（闰年/月长）；**拒绝**小写 `t`/`z`、闰秒 `:60`、`-00:00`、缺时区、空串、非字符串。归一：先转 UTC 再**向下截断**小数秒（截断发生于 UTC 转换之后）。
   - **`is_canonical_clock(s)`（严格规范串校验器，共享）**：只判「是否恰好是规范串」，**不归一**。供 `run_clock` 写入、录像恢复、artifact 检查使用。
3. **来源优先级与冲突（fail-closed，不得回退）**：
   - 显式 `clock` 与 `PROJECT_CLOCK`：显式值优先；**`None`/未设置才算缺**；空串 `""`、或「显式值非法而 env 合法」⇒ `INVALID_CLOCK`（**不得**因真值判断回退 env）。
   - 录像恢复（`run_clock`）**绕过归一化入口**：先 `is_canonical_clock`；非规范 ⇒ `INVALID_CLOCK`；**重复 `run_clock`** ⇒ `INVALID_CLOCK`；**恢复值与显式注入同时存在且不等 ⇒ `INVALID_CLOCK`（一致才继续）**——此处「显式注入」= 调用方传入的 `clock` 参数；**`PROJECT_CLOCK` 若在重放模式下已设置且与恢复值不等也判 `INVALID_CLOCK`**（一致可继续；未设置不参与比较）。
   - 无 `run_clock` 且无注入 ⇒ `MISSING_CLOCK`（承 003 §4）。
4. **`created_at` 移出内容哈希域**：`h(obj)` 计算前**非变异**地剔除**顶层** `created_at` 键（`project.py` 与 `check_artifacts.py` 的 `h` 按同一算法实现，以**黄金向量对照**保证一致；`graph_hash = h(g)` 不变——图无该键）。**`handoff.py` 的第三份 `h` 只作用于图（图无 `created_at` 键）⇒ 本规则对它是 no-op，不纳入剔除规则与黄金向量对照对**（它也是「handoff 字节不变」承诺的机制载体）。`created_at` 仍按 `common.schema.json` 写入 artifact（**不改 schema**、不新增 `.meta.json` 落点）。
5. **完整性补偿（移出哈希域后）**：
   - 发布检查（`check_artifacts`）校验：① 每份 artifact 的 `created_at` 均为规范串；② 同次投影全部 artifact 的 `created_at` 同值——**② 的范围 = 单次 `check_artifacts` 调用对应图目录内的全部终态 artifact；跨 case 的同一性由固定注入串保证（交付包基线）**；③ 若 ledger 存在 `run_clock`，该值必须等于全部 artifact 的 `created_at`；
   - **全量 `inputs[]` 校验**：按 `artifact_id` 通用复算每一份 artifact 的每条 `inputs[].hash`（不只现有几条边）；
   - 明确声明：`inputs[].hash` **不再证明 `created_at` 未被篡改**；其一致性由 ①②③ + `run_clock`/固定时钟重投影保证。
6. **逐字节承诺的边界**：同图 + **同一规范时钟串**（注入同串，或录像重放从 `run_clock` 恢复同一规范串）⇒ artifact 文件**逐字节一致**；不同规范时钟串 ⇒ 仅 `created_at` 字段字节不同，其余字节与全部哈希（含 `inputs[].hash`）一致。**不得**声称「不同时钟也逐字节一致」；**历史边界**：逐字节承诺只适用于本 ADR 落地后产生/迁移的产物——旧 run 用旧实现/旧哈希域才可复现原字节；重投影旧 run 视为新一代产物，不称「恢复原字节」。
7. **落地责任（同一 change，按 ADR-011 分提交）**：
   - 代码提交：`workflow-transformer/design/project.py`（`resolve_clock` 归一 + `h` 剔 created_at）、`check_artifacts.py`（`h` + §5 检查）、`compiler/kernel/ledger.py`（`EVENT_NAMES` 增 `run_clock`）、runner 写/恢复路径、`workflow-transformer/knowledge/project.py`（同规范化/同 `h` 规则）与 `examples/knowledge-e2e/harness.py`（`DEFAULT_CLOCK` 静默回退改为 fail-closed/测试固定值显式注入）、测试（`test_injected_value_is_written_verbatim` 改为规范归一断言）；
   - **交付包刷新提交（独立、不得混入代码提交）**：重投影已提交 artifacts（11×5 等）；**`handoff.json` 与五个 `graph_hash` 字节不变**（不为制造 `M` 状态伪改 handoff）；
   - **显式修订 `ADR-design-011` AC8 第 2 / 6 条**（关闭提交路径集判据；**非静默偏离**）：① 第 2 条的路径集判据改为「**字节实际发生变化的交付包文件全集、状态全 M**」（不再是 `artifacts ∪ handoff` 全集）；② 第 6 条补「**`handoff.json` 字节变化时并入同一次关闭提交；字节不变时不得为凑 `M` 伪改（可不入该提交）**」（⚠️ 按已落盘的 `ADR-design-011` AC8 第 6 条，**「可不入」实为「不得入」** —— 关闭提交路径集恰为机判变化集 `E`，不属于 `E` 的文件既不得内容伪改、也不得以仅改文件模式制造 `M`）。推导：`handoff.py` 的 `h(g)` 只作用于图、图无 `created_at` ⇒ 本域变更对 `handoff.json` 为 no-op（刷新提交只含 55 份 artifacts，全 M）。按 `ADR-design-011:154` 的先例（AC8 修订须用户批准开轮），**本修订作为 ADR-design-004 的连带修订，已获用户批准（2026-12-22），并已落盘至 `ADR-design-011` AC8 第 2 / 6 条**（该文档「用户裁决」2026-12-22 条）。
   - knowledge 域：**纳入本 ADR 的规范化与哈希域规则**；其 `run_clock` 载体偏离（`knowledge-e2e-projections.md` §3.1）**保持另案**，不在本 ADR 落地范围（修复需改 kernel，与 `ADR-knowledge-001` AC1 冲突 ⇒ 另立 change）。
8. **修订 `ADR-design-003` AC4**：其「注入值原样写入」子句改为「注入值经 `resolve_clock` 归一为规范串后写入；规范化后同串 ⇒ 同字节」（003 为 Draft 且 §4 已委任本 ADR）；同步其 verbatim 测试。

## 选项对比表

| 选项 | 结论 | 理由 |
|---|---|---|
| **A. 规范 RFC 3339 UTC 秒精度 + 归一/严格校验分离 + `created_at` 只移出哈希域（字段留在 artifact）+ §5 完整性补偿** | **采纳** | 满足 AC6 同规范时钟逐字节；哈希链对时钟不敏感；不改 schema、不新增落点；补回篡改检查 |
| B. 规范化但仍留 `created_at` 在哈希域 | 否决 | 不同时钟 ⇒ `h` 与下游 `inputs[].hash` 全链变（ADR-001 风险条未闭合） |
| C. 移出哈希域并搬到伴随 `.meta.json` | 否决 | 需改 `common.schema.json` + 目录枚举 + 迁移协议；收益仅「不同时钟文件字节相同」，验收只要同规范时钟逐字节 |
| D. 维持现状（原样透传 + created_at 在哈希域） | 否决 | AC6 永久近似；`inputs.hash` 漂移未解 |
| E. 时钟改 Unix epoch 整数 | 否决 | schema `created_at` 要求 `date-time` 字符串；需改 schema 与全部 artifact |
| F. 恢复路径也把非规范 `run_clock` 静默归一 | 否决 | 会改变原始输入语义并掩盖台账损坏；与 fail-closed 冲突 |

## 后果 / 代价

**正面**：内容哈希与 `inputs[].hash` 不再随 `created_at` 漂移；规范形式唯一（可逐字节比对）；`run_clock` 写入/恢复/检查职责清晰；完整性检查补齐（规范串/同值/对 run_clock/全量 inputs）。
**负面**：`resolve_clock` 从原样透传改为解析+归一（改 003 AC4 措辞与 `test_injected_value_is_written_verbatim`）；落地需两提交（代码 + 交付包重投影），`inputs[].hash` 变；设计/知识两域同步改；`ledger.EventNames` 增 `run_clock`（kernel 改动）。
**风险**：
- 归一化只用 UTC 运算、不依赖 locale/本地时区；小数秒截断使不同亚秒输入归一为同串（接受并注明）。
- 旧 run 的 `run_clock` 若为非规范串 ⇒ 重放 `INVALID_CLOCK` fail-closed（不臆造规范化）。
- 落地前「同规范时钟 ⇒ 逐字节」仍不可声称（004 未决口径不变）。
- `[未落地]` `inputs[].hash` 已不覆盖 created_at ⇒ 若 §5 检查没实现就发布，会留下篡改面（AC 必验）。

## Verification（前瞻判据）

- [ ] **AC1 规范形式与归一**：`resolve_clock("2030-01-02T03:04:05+00:00")` → `"2030-01-02T03:04:05Z"`；`"2030-01-02T03:04:05.999Z"` → `"2030-01-02T03:04:05Z"`；`"2024-02-29T23:59:59-01:00"` → `"2024-03-01T00:59:59Z"`（跨日/跨月进位）；`is_canonical_clock("2030-01-02T03:04:05Z")` 真、`"2030-01-02T03:04:05+00:00"` 假。
- [ ] **AC2 非法/缺失/无回退**：未设且无 `run_clock` ⇒ `MISSING_CLOCK`；**空串**、显式非法而 env 合法 ⇒ `INVALID_CLOCK`（不回退 env）；小写 `t`/`z`、闰秒 `:60`、`-00:00`、缺时区、非法日期（`2024-02-30`）、非字符串 ⇒ `INVALID_CLOCK`（结构化错误、零写出）。
- [ ] **AC3 哈希域与阴性对照**：同图两个不同**规范**时钟投影 ⇒ 每份 artifact 的 `inputs[].hash` 与 `h(artifact)` 全等、`created_at` 不同；同一规范时钟两次投影 ⇒ 逐字节一致；**阴性对照**：改任一非时钟字段 ⇒ `h` 必须变（防恒定哈希恒真）。
- [ ] **AC4 `inputs[].hash` 不随 `created_at` 变**：仅改 upstream artifact 的 `created_at` ⇒ `h(upstream)` 不变、下游 `inputs[].hash` 不变；**篡改反例**：把已提交 artifact 的 `created_at` 改成另一合法 RFC 3339 串 ⇒ `check_artifacts` 检出不通过（非规范/不同值/与 `run_clock` 不符任一）。
- [ ] **AC5 重放与冲突**：`run_clock` 恢复同一规范串 ⇒ 投影逐字节一致；`run_clock` 非规范 ⇒ `INVALID_CLOCK`；**重复 `run_clock`** ⇒ `INVALID_CLOCK`；恢复值与显式注入不等 ⇒ `INVALID_CLOCK`（相等才继续）。
- [ ] **AC6 落地迁移与检查**：`project.py` / `check_artifacts.py` 的 `h` 算法一致（黄金向量对照；`handoff.py` 的 `h` 不纳入——只作用于图）；`check_artifacts` 按 `artifact_id` 校验**每一条** `inputs[]`；已提交 artifacts 重投影后全绿；`graph.schema.json` 与五份主夹具、五份 `handoff.json`、五个 `graph_hash` 字节不变；代码提交与交付包刷新提交分开；**按修订后的 ADR-011 AC8 第 2 条**，刷新提交路径集 = 字节实际发生变化的交付包文件全集（预期 55 份 artifacts 全 M，`handoff.json` 不变不入），不得为凑 `M` 伪改 handoff。
- [ ] **AC7 knowledge 与历史边界**：knowledge 域 `project.py`/`examples/knowledge-e2e/harness.py` 纳入同一规范/哈希规则（`DEFAULT_CLOCK` 不作生产回退）；其 `run_clock` 载体偏离保持另案；文档明确旧 run 只能用旧实现/旧哈希域复现原字节（重投影 = 新一代产物）。

## 已知限制 / 同步项

- 不裁决时间来源（由 `ADR-design-003` §4 强制注入）；不承诺「不同规范时钟下文件逐字节一致」（仅 `created_at` 字段不同）。
- 收口时同批同步：`ADR-design-003` AC4 措辞；`docs/architecture/design-e2e-projections.md` §3/§4；`docs/architecture/knowledge-e2e-projections.md`（§3 未决注 / §4 投影重放行 / §3.1 注）；`ADR-design-001` 风险条（`created_at` 污染 → 已由 004 闭合）与 AC6 的未决口径；`ADR-design-011` AC8 第 2/6 条（修订**已获用户批准**并已落盘，2026-12-22）。
- 同步文档里的「已裁决」口径**随本 ADR Status 转 Proposed 生效**（Draft 期间为待签批）。
