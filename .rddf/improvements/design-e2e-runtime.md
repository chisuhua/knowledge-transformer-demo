---
name: design-e2e-runtime
priority: P1
phase: runtime
category: core-impl
type: feature
状态: "✅ **已完成并归档**（2026-12-15 归档） · 原记录：pending"
优先级: P1
主题: design-e2e-runtime
依赖: ADR-design-001, ADR-design-002, ADR-design-008, ADR-design-010, ADR-design-011
来源: roadmap（`design-e2e-runtime` 行）+ ADR-002
生成时间: 2026-12-15
---

# design-e2e-runtime

**主题**: design-e2e-runtime

## 架构依据

- **ADR-design-001**（E2E 流程主线）：信封字段集已冻结（`:104`，⇒ 后端标识**不得进信封**）；隔离契约与 fresh session 粒度（`:105`，偏离 **D27** 收紧为「每次角色调用一次 fresh session」）；G-1 适用范围收窄为协议层（**D28**）。
- **ADR-design-002**（默认执行后端，Status=`Proposed`）：默认后端 = **宿主 OpenCode 会话**；runner 直调 LLM API 保留为非默认实现；`capability_probe`（P-1…P-6）与 `isolation_canary`；台账事件位；失败分流两级（协议 §6 的 **L4 / L5**）。
- **ADR-design-010**（架构选型载体）：§1 三步序列（① 建骨架写哨兵占位串 → ③ 回填 `difference` 与 `default_if_silent`）；§2 规则 ⑥–⑩ + Unicode 码位序；判据 **AC5**（派生确定性）/ **AC9**（可重建）/ **AC11**（C 类形态）。
- **ADR-design-008**（披露）：I12 / I13 的期望集；取被选选项按 `option_id == chosen`。
- **ADR-design-011**（项目布局）：`compiler/kernel/backends/<backend_id>/` 的目录边界；「宿主适配层只放适配、不放协议」的职责分工。
- **共享真源** `docs/architecture/design-e2e-predicates.md`：**P1**（按 `option_id` 取被选选项）、**P2 / P2c**（期望集求值口径）、**P7**（架构选型题识别函数）。
- **patch 协议** `docs/architecture/design-e2e-patch-protocol.md`：§3 三步序列与 **op 寻址约定**；§4 事件位；§5 鉴权；§6 失败分流（L4 / L5）。

## 范围

**In Scope**:

1. **内核物化**：`add_node` 按 ADR-010 §1 ① 建 CHOICE 骨架（`difference` 先写哨兵占位串 `"待派生"`），③ 按 §2 规则一次性回填全部 `options[].difference` 与 `default_if_silent`。
2. **条件化写集域实现 + op 寻址**：内核写集按「`writer=kernel` ∧ 节点满足 **P7**」条件化；③ 的写入用 `field: "options[<option_id>].difference"`，鉴权按**去下标的路径模板**匹配 `options[].difference`。
3. **执行后端适配层**：`compiler/kernel/backends/host-session/`（A，默认）与 `compiler/kernel/backends/llm-api/`（B，保留）；`capability_probe` / `isolation_canary`。
4. **事件台账**：`run_started` / `model_called` / `model_retry` / `capability_probe` / `isolation_canary`；`backend` **run 级不可变**。
5. **失败分流两级落地**：L4（结构性后端不可用 ⇒ run 失败）/ L5（瞬态宿主失败 ⇒ 同后端重试、新 session、计入 A21 预算）。
6. **读集 allowlist 真源**：补 `compiler/domains/design/` 下的**读集**文件（当前只有写集 `role_write_allowlist.json`）。
7. **本批遗留闭合**：真源机械守卫 **G-j** 的实现；`design/tests/test_projection.py` 两条不遵守新规则的 `difference` 测试替身串；`openspec/changes/design-adr010-carrier/tasks.md:68` 与 `.rddf/handoffs/2026-12-14-change0-implementation.md:107` 的 BL-12 待修行。
**Out Scope**:

- （**登记项**）以下条目**只登记、不在本 change 裁决**。
- 插件 / 技能包的**交付规格**（另案（backlog：交付规格 ADR））；**异构口径与 run 级聚合口径**（另案（backlog：ADR-006））；`created_at` 与派生哈希的**规范化重放规则**（另案（backlog：ADR-004））；**落盘命名空间**（另案（backlog：ADR-007））。
- **BL-17**（值层题 `chosen ∉ options[].option_id` ⇒ P1 恒空且无判据拦）与 **BL-18**（① 的空串占位清单含内核无权写的三字段）：**只登记，不裁决**。
- ADR-002 自身从 `Proposed` 转 `Accepted` 的**判定权**：本 change **不代判**；其转 `Accepted` 的硬前置（至少一条 A 后端真实 run）已按用户 2026-12-15 裁决**拆出为独立取证项**（roadmap **BL-19**），不在本 change 的 AC 上。
- `design-gate-machine`（G1/G2 状态机）与 `design-e2e-vertical-slice`：下游 change。

## Why

夹具里的架构选型 CHOICE 现在**只有数据、没有物化**：五份主夹具各有一道合规的架构选型题，其 `options[]` 是该图 `OPTION` 全集，`difference` 是 **15 个手写值** ⇒ ADR-010 的 **AC5**（派生确定性）至今**无机器载体**，**AC9**（仅凭事件台账可重建该节点）与 **AC11**（C 类形态）同样没有可执行断言。在 ADR-001 的流程里，「物化」目前只是一个尚未落地的步骤。

另一半缺口在执行侧：ADR-002 已把默认执行后端定为宿主 OpenCode 会话（Status=`Proposed`，转 `Accepted` 的硬前置是「至少一条 A 后端真实 run」），但仓内**没有后端适配层、没有能力探测、没有哨兵、没有台账的 `backend` 字段** ⇒ 这条决策同样只有文档、没有载体。

两者合起来的后果是：**ADR-001 的 E2E 流程跑不出一次真实 run**，而 `design-gate-machine`（G1/G2 状态机）与 `design-e2e-vertical-slice` 全部卡在同一个前置上。

## What Changes

1. **内核物化**（`compiler/kernel/**`）：`add_node` 按 ADR-010 §1 ① 建 CHOICE 骨架（`difference` 先写哨兵占位串 `"待派生"`），③ 按 §2 ⑥–⑩ 一次性回填**全部** `options[].difference` 与 `default_if_silent`；派生结果对 **45 个黄金样例**逐字节相等（AC5）。
2. **条件化写集域实现 + op 寻址**：内核写集按「`writer=kernel` ∧ 节点满足 **P7**」条件化（值层题维持原写集，偏离 **D25** 第一项）；③ 的写入用 `field: "options[<option_id>].difference"`（一个信封内 N 个 op），鉴权按**去下标的路径模板**匹配 `options[].difference`；⚠️ **不得**用整数组替换形态（那会触及未授权的 `options` 路径 ⇒ 整包拒绝）。
3. **执行后端适配层**（`compiler/kernel/backends/{host-session,llm-api}/`）：A = 宿主 OpenCode 会话（**默认**），B = runner 直调 LLM API（保留为「无宿主 / 批量重放」路径）；`capability_probe` 的 P-1…P-6 每项由**真实调用**证明（自证式探测 / 恒真通过 ⇒ 红）；`isolation_canary` 的哨兵串进输入、断言请求体与工具轨迹**不含**越权串、检测器**幂等**；**每次角色调用一次 fresh session**（含重试 ⇒ 重试是新 call ⇒ 新 session）。
4. **事件台账**：`run_started{backend, backend_source}`、`model_called{backend, session_id, provider, model}`、`model_retry{backend, session_id, cause}`、`capability_probe{...}`、`isolation_canary{...}`；`backend` **run 级不可变**；⚠️ `backend` / `backend_source` **只落台账、不得进信封**（信封字段集已冻结）⇒ 跨后端比较**必须经台账**。
5. **失败分流两级落地**：**L4** 结构性后端不可用（探测已过但宿主能力消失 / 并发上限打满 ⇒ 判 run 失败）/ **L5** 瞬态宿主失败（限流 / 会话被回收 ⇒ 同后端重试、新 session、计入 A21 预算）。
6. **读集 allowlist 真源**：补 `compiler/domains/design/` 下的**读集**文件 ⇒ AC-B3 的「只收 allowlist 上下文」有真源（当前该条被显式标为「真源待落地」）。
7. **本批遗留闭合**：真源机械守卫 **G-j** 落地（禁 `options[c.chosen]` 与引用方旧记法 `options[chosen]`；⚠️ 真源内三处**说明性提及**须列入白名单，否则守卫先在真源自身红）；两条测试替身 `difference` 串按新规则改写；BL-12 的两处待修行（`tasks.md:68`、handoff `:107`）闭合。

## Capabilities

- **C1** 内核能把一道架构选型题**物化**成合法 CHOICE 节点；`difference` 与 `default_if_silent` 由**规则派生**而非手写 ⇒ 夹具与实现不再漂移。
- **C2** 一次角色调用可被**完整观测**：fresh `session_id`、provider、model、探测结论、哨兵结论、投喂上下文清单全部落台账。
- **C3** 后端**可替换**：A / B 共用 patch 协议，换后端不动内核；后端选择本身是**可重放的事实**。
- **C4** 失败**可分流**：结构性不可用与瞬态失败走两条不同路径（失败 / 重试），瞬态计入成本预算。
- **C5** 真源规则有**机器守卫**：旧式取选项写法在仓内不可再出现。

## Impact

- **新增目录** `compiler/kernel/backends/<backend_id>/`（A / B 各一实例）；`compiler/kernel/` 从「只有 README」变为有实现。⇒ ADR-011 的目录清单与职责表已预留该条目（架构面已同步，本 change 只落地代码）。
- **触及** patch 鉴权（条件化写集域实现）与台账写入路径；**不改信封字段集**（ADR-001:104 冻结）。
- **成本面**：`fresh session` 收紧到「每次调用」⇒ 调用次数与成本上升；A21 的「调用次数」口径澄清为「**计 session，不计 turn**」。
- **风险**：① 宿主会话行为漂移 ⇒ 哨兵失效（须做成**可重跑**门禁，而非一次性检查）；② 插件形态下的「会话外能力泄漏」—— 隔离契约是最后一道可观测防线（其后还有字段级写集鉴权与阶段鉴权），一旦放宽探测义务，patch 鉴权即失去意义；③ 宿主 SDK / 会话 API 的**版本**成为本仓的外部依赖面。
- **用户裁决（2026-12-15）**：「**会话内容对用户可见**」（角色输入含 allowlist 上下文与 canary 哨兵串，会出现在宿主 UI / 会话历史里）**接受为已知限制**，**不阻断**本 change；ADR-002「已知限制」章的措辞同步属 architect 侧（已登记，owner=architect）。
- **判据边界**：ADR-002 转 `Accepted` 的硬前置（至少一条 A 后端真实 run）**不由本 change 承载**（已拆出为独立取证项，roadmap **BL-19**）；**判定权在 ADR-002**，本 change 不代判。

## Acceptance

- [ ] **R1** 内核对 **45 个黄金样例**的 `difference` **逐字节相等**（ADR-010 **AC5**）；哨兵占位串 `"待派生"` 在 S5 / S7 之前已消（否则 §6 发布门 FAIL ⇒ 回 S4 物化）。
- [ ] **R2** 仅凭 `events.jsonl` + `raw/` 可**重建**该 CHOICE（含 B 类 `chosen` / `status` 与 C 类语义字段）⇒ ADR-010 **AC9 / AC11**。
- [ ] **R3** `capability_probe` 的 P-1…P-6 每项由**真实调用**证明，且反例自检能判红（自证式探测 / 恒真通过 / 负控调用被禁工具必须失败）⇒ ADR-002 **AC-B6**。
- [ ] **R4** `isolation_canary` **判幂等**：哨兵串进输入 ⇒ 请求体与工具轨迹**不含**越权串；同一输入两次扫描结果相同 ⇒ **AC-B7**。
- [ ] **R5** `backend` 为 **run 级不可变**；负控注入（适配器抛异常）必**同时**出现 `capability_probe{result:fail}` 与 `run_started{backend:llm-api}` 两条记录 ⇒ **AC-B4 / AC-B11**。
- [ ] **R6** 重放三形态：① 篡改台账 `backend` 后重放，输出**逐字节相同**；② **原地替换**为非法值仍重放成功；③ 源码级断言重放路径**不读** `backend` ⇒ **AC-B10**。
- [ ] **R8** 宿主无关性可判：`compiler/**` 中对宿主的调用**只允许**出现在 `compiler/kernel/backends/**`；白名单外注入一行宿主 SDK import 或用 `subprocess` 调宿主 ⇒ **红** ⇒ **AC-B5**。
- [ ] **R9** 本批遗留清扫全绿：真源守卫 **G-j** 落地并能判红（真源内三处说明性提及列入白名单）；两条测试替身 `difference` 串已改写；`tasks.md:68` 与 handoff `:107` 的 BL-12 待修行已闭合。
- [ ] **R10** 既有守卫**不回退**：compiler/tests 87 绿、design/tests 88 绿、plan/tests 21 绿、exec/tests 16 绿、`sha256sum -c` 6/6，且 `test_landing_order.py` 的路径集相等 / 解析级内容判据仍绿。
> 原 **R7**（真实宿主环境的 A 后端 run）已按用户 2026-12-15 裁决**拆出**为 ADR-002 转 `Accepted` 的**独立取证项**（roadmap **BL-19**），不再挂在本 change 的 AC 上。
