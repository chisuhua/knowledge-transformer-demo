# `docs/research/` · 调研参考库说明

> **本文件是后加的导航/说明层，不修改任何调研快照文件本身。**
> 调研快照（`knowledge_transformer_architecture_v3.md` + `specs/*`）按 `ADR-knowledge-002`
> §背景「`docs/research` 原导入快照冻结不改（U3=A）」保持冻结；本 README 只是入口、索引、
> 关系说明与使用纪律，不改写快照内容。
>
> **定位**：本目录是**参考调研文档**，供后续项目演进查证"当初为什么这样设计"，**不是决策真源**。
> 决策真源是 `docs/adr/`（决策）+ `docs/architecture/`（机制真源）；三者冲突时以 ADR + 机制文档为准。

---

## 1. 这个目录里有什么

KT（Knowledge Transformer）**知识编译系统**的架构总纲、附属规格、候选架构与实验问题集。
它与本仓主线（`compiler/` + `workflow-transformer/` 的 design / knowledge / plan / exec 编译链）
**是两个不同的对象**：research 讲的是"知识怎么被编译成可审计的论证图"，
主线讲的是"编译器运行时与门禁协议"。二者的唯一交点是 Unified Layer Stack PoC（见 §4）。

| 层 | 文件 | 主题 | 版本 / 状态 |
|---|---|---|---|
| 总纲 | `knowledge_transformer_architecture_v3.md` | L0–L6 统一层栈、七维 Gate、`assess()` 论证图、世界知识层 W、多租户、检索/恢复/摄入 | **v3.15**；K1–K94 不变量清单（K83–K94 为草案） |
| 附属规格（正式 8 份） | `specs/knowledge_store_spec.md` | 存储目录 / 记录 / 视图投影 / 治理事件 | v3.15.3 |
| | `specs/argument_graph_spec.md` | 论证图节点边、`assess()`、六档档位、缺口与措辞 | v3.15.0 |
| | `specs/query_runtime_spec.md` | 查询分支、渐进检索、controller、停机/档位/回答资格分离 | v3.15.3 |
| | `specs/routing_controller_spec.md` | Router 信号、Path A–G 门控模板、LLM 调用白名单 | v3.15.2 |
| | `specs/session_and_intake_spec.md` | 会话临时态、`intake_inbox`、两条入知通道 | v3.15.2 |
| | `specs/evaluation_spec.md` | A/B/C 分层校准、对抗输入、指标口径 | v3.15.4 |
| | `specs/world_knowledge_spec.md` | 世界知识注册表、W1–W3、`external_premise`、冲突登记 | v3.15.0 |
| | `specs/multi_tenant_spec.md` | base / overlay 双层 Store、隔离与提升审核 | v3.15.1 |
| 附属规格（草案 4 份） | `specs/dag_retrieval_spec.md` | MRI 多维检索索引层 | v3.15.1-draft |
| | `specs/checkpoint_recovery_spec.md` | Checkpoint 与恢复机制 | v3.15.3-draft |
| | `specs/code_intake_spec.md` | 代码摄入与静态分析（结构化摄入的代码实例） | v3.16.0-draft |
| | `specs/structured_intake_spec.md` | 结构化内容统一摄入公共契约（代码/表格） | v3.16.4-draft |
| 候选收敛 | `KT_candidate_architecture_baseline.md` | A 路线三接缝 E1/E2/E3 的候选基线 | **CB-0.1-draft**（2026-12-18），未经 PoC 验证 |
| | `KT_mvp_candidate_architecture.md` | MVP 最小闭环与 B0/B1/B2 对照验证计划 | **MVP-0.2-draft**（2026-12-18，2026-12-23 修订） |
| | `mvp_problem_set.md` | 设备检定场景 5 份文档 + 10 道评测题 | 无版本号；全虚构夹具 |
| 概念 / 对比 | `three_layer_cognitive_framework.md` | 边界 / 路径 / 源 三层认知视角 | **1.1-draft**（2026-12-18，2026-12-23 修订） |
| | `KT_ontology_KG_design_space.md` | 引入本体论 / KG 的四条正交扩展轴与 A/B/C 路线 | 讨论建议，**未采纳为决策** |
| | `KT_vs_Ontology_KG_research.md` | 与本体论 / KG 的深度对比、可借鉴清单 | 调研报告（2026-12-18），非决策 |

**依赖方向（单向）**：
`ontology/KG 对比 → 设计空间 → 候选基线 CB → MVP 协议 → 问题集`；
`v3 总纲 → 12 份附属规格`（规格冲突时以总纲为准）。概念框架被 MVP 文档引用。

---

## 2. 与 `docs/adr/` / `docs/architecture/` 的关系

```
docs/research/  ──语义来源──▶  ADR-knowledge-002..005（PoC 合同）  ──▶  docs/architecture/unified-layer-poc-predicates.md
   (冻结快照)                    (唯一把 research 变成决策的地方)        (UL1–UL6 判定式唯一真源)
        │
        └──✗── 不被 ADR-design-* / ADR-compiler-* / ADR-knowledge-001 直接引用
```

- **research → 决策的唯一通道是 ADR-knowledge-002～005**（Unified Layer Stack PoC 组）。
  这组 ADR **显式登记了对 research 的 PoC 特化**，不静默改写：
  - `ADR-knowledge-003` §一：K68 的 `certificate_leaves` 校验在 PoC 内**按叶类型分派**（双叶 sum type）；
  - `ADR-knowledge-003` §二：`world_conflict` 强度派生在 PoC 内**不实现**，冲突只做 run 内治理登记；
  - `ADR-knowledge-002` §三：research K48 的 `C1–C12` 容纳不了 design `author`，PoC 改用双平面枚举
    （知识平面 `C1/C2/C5/C6/C10` + 设计平面 `D-SPEC/D-EVAL/D-AUTH`），**不谎称原 K48 字面未变**。
- **主线 ADR（`ADR-design-*` / `ADR-compiler-*` / `ADR-knowledge-001`）与 research 无引用关系**
  （`docs/adr` 中仅 `ADR-knowledge-002` 一处提到本目录）。这是**有意的分层隔离**，不是遗漏。
- **仍未被 ADR 吸收的 research 结论**（停留在调研/规格阶段，无对应 ADR、无实现）：
  多租户 base/overlay、checkpoint/恢复、MRI 多维检索、统一结构化摄入与代码摄入、
  本体/KG 扩展轴（A 轻量语义接口 / B 受限证明型推理 / C 层栈重构）、E1/E2/E3 与 B0–B2 实验协议。

---

## 3. 已知漂移与失效信号（引用前必读）

| # | 现象 | 证据 | 影响 |
|---|---|---|---|
| R1 | **规格 SHA-256 指纹表 12/12 全部失配**，且其声明的 `specs/SHA256SUMS.txt` **不存在** | `knowledge_transformer_architecture_v3.md:1778–1794` 的指纹表 vs 磁盘实际哈希；`ls docs/research/specs/SHA256SUMS.txt` → 无此文件 | research 声明的完整性机制**从未生效**。规格内容可被无声改动而不被发现 |
| R2 | **规格版本线与总纲不一致**：总纲 v3.15 声明"所有附属规格 core_version 对齐 v3.15"，但 `code_intake_spec` = v3.16.0-draft、`structured_intake_spec` = v3.16.4-draft；总纲正文又说"统一摄入为 v3.15.0-draft" | `knowledge_transformer_architecture_v3.md:1733` vs 各 spec 头部"当前版本"行 vs `specs/structured_intake_spec.md:5` | 引用规格时**不能凭版本号判断新旧**，须按文件名 + 头部版本行逐份读 |
| R3 | **总纲缺 v3.14**（"从 v3.13 直接整合 v3.14.0-draft，未单独发布主文档 v3.14"） | `knowledge_transformer_architecture_v3.md:5` | 找 v3.14 主文档会落空 |
| R4 | **本目录整体未纳入版本控制**（`git ls-files docs/research` 返回空；`git status` 显示为未跟踪） | 版本控制状态观测（2026-12-25） | 入库时应同时处理 R1，否则等于把一个**无完整性守护**的快照写进主干 |
| R5 | **同名异义术语跨体系并存** | 见 §4 | 跨文档引用时极易误读 |

---

## 4. 术语对照（跨体系同名异义，误读高发区）

| 词 | 在 research（KT） | 在本仓主线 / PoC | 备注 |
|---|---|---|---|
| **Gate** | 七维处理深度门控向量（数值 0–1，L0 恒 1.0、L1 ≥ 0.3） | — | `ADR-knowledge-002` §一沿用此义 |
| **G1 / G2** | 快照中**不出现** G1/G2 | ① design-e2e 的**人工审批闸门**（`ADR-design-009`）；② `ADR-knowledge-003` 的**纯函数测试组编号** G1–G8 | ⚠️ 同族 ADR 内即有两种含义：`ADR-knowledge-005` 的 G1/G2 指 design 闸门，`ADR-knowledge-003` 的 G1/G2 指测试组 |
| **K1 / K2 / K3** | — | prompt 制品层的**分层块**（协议块 / 上下文块 / 重试反馈块） | ⚠️ 与 research 的 **K1–K94 不变量编号**同号不同义。`knowledge-e2e-*` 已声明 KG\* 与 K1/K2/K3 无关，但**没有**任何文档声明 prompt K1/K2/K3 与 research K1–K94 无关 |
| **K48 / K68 / K72** | 不变量编号（LLM 调用治理 / 答案级证据 / 世界冲突） | — | `ADR-knowledge-002/003` 引用时用全名（"research K48"），可追溯 |
| **KG0–KG5** | — | knowledge 域接地性谓词 | 与 research 无关 |
| **UL1–UL6** | — | PoC 跨域机判谓词 | 判定式唯一真源 `docs/architecture/unified-layer-poc-predicates.md` |
| **证书** | K68「selected support certificate」（论证支持证明） | `ADR-knowledge-003`「双叶 SupportCertificate」（PoC 特化） | 两者**不是**同一对象，见 §2 |
| **投影** | 视图投影 / MRI 物理投影索引 | ① artifact 投影器（`ADR-design-003`）② prompt K2 上下文投影器 | 三种"投影"，对象不同 |
| **GatePolicy** | — | PoC 分级发布门禁（纯函数） | research 无此物 |

---

## 5. 使用纪律

1. **引用调研结论时必须带出处**：`文件路径:行号`（如同 `ADR-knowledge-003` 引 `knowledge_transformer_architecture_v3.md:1279`）。research 内部行号会随修订漂移，**优先引章节号 + 标题**。
2. **不得把 research 文本当作实现依据**。任何要落进 `compiler/`、`workflow-transformer/` 的判定式，必须先有 ADR 决策 + `docs/architecture/` 的机制真源 + 对应谓词编号；research 只提供"为什么"。
3. **不得从 research 直接抄判定式到代码或机制文档**。仓库已用机械守卫强制"谓词定义只写一遍"（`compiler/tests/test_predicate_source.py`、`test_knowledge_predicate_source.py`）；research 的 `assess()` 语义若要进主线，须先经 ADR 转写为具名谓词。
4. **PoC 特化不得回灌 research**。research 是冻结快照；PoC 的偏离（双叶证书、`world_conflict` 收窄、双平面枚举）只存在于 `ADR-knowledge-002..005`。
5. **不擅自修改快照文件**（U3=A）。要改 research，先走 ADR 流程并同步更新 §3 的失效信号。
6. **引用前先查 §3 的 R1–R5**。特别是：规格版本号不可信（R2），指纹不可信（R1）。

---

## 6. 后续演进时的入口

| 你要做的事 | 从哪读起 |
|---|---|
| 理解"为什么这样分层 / 为什么这条不变量存在" | `knowledge_transformer_architecture_v3.md` §0–§3（设计原则、层栈、Gate）+ §10（K1–K94） |
| 查某个数据结构的字段与生命周期 | 对应 `specs/*.md`（**逐份读头部版本行**，见 R2） |
| 判断某条研究结论是否已变成决策 | §2 的"仍未被 ADR 吸收"清单 + `docs/adr/` 的 `Status` 与"关联 change" |
| 查 PoC 实际怎么判的 | `docs/architecture/unified-layer-poc-predicates.md`（UL1–UL6 唯一真源）→ `docs/adr/ADR-knowledge-002..005` |
| 想在 KT 方向继续推进 | `KT_ontology_KG_design_space.md`（A/B/C 路线）→ `KT_candidate_architecture_baseline.md`（CB）→ `KT_mvp_candidate_architecture.md`（MVP）→ `mvp_problem_set.md`（问题集） |

---

*说明层版本：2026-12-25 初版。research 快照内容本身未被本文件修改。*
