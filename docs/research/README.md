# `docs/research/` · 调研参考库说明

> **本文件是后加的导航/说明层，不修改任何调研快照文件本身。**
> 调研快照（`knowledge_transformer_architecture_v3.md` + `specs/*`）按 `ADR-knowledge-002`
> §背景「`docs/research` 原导入快照冻结不改（U3=A）」保持冻结；本 README 只是入口、索引、
> 关系说明与使用纪律，不改写快照内容。
>
> **定位**：本目录是**参考调研文档**，供后续项目演进查证"当初为什么这样设计"，**不是决策真源**。
> 冲突裁决顺序（唯一）：`docs/adr`（决策）> `docs/architecture`（机制真源）> `docs/research`（调研参考，非权威）；总纲见 [`docs/README.md`](../README.md)。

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
| 笔记 / 开放提问 | `learning_from_knowledge.md` | 新知识习得：新知识入库后是否需 FFN 层训练才能被「掌握」 | 单行提问笔记（2026-12-25）；**无规格、无决策** |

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
| R1 | **规格 SHA-256 指纹表 12/12 全部失配**，且其声明的 `specs/SHA256SUMS.txt` **不存在** | `knowledge_transformer_architecture_v3.md:1778–1794` 的指纹表 vs 磁盘实际哈希；`ls docs/research/specs/SHA256SUMS.txt` → 无此文件 | research 声明的完整性机制**从未生效**。规格内容可被无声改动而不被发现。⚠️ **2026-12-25 已修**（commit `49efd93`）：`docs/research/specs/SHA256SUMS.txt` 已补齐、主文档指纹表已校正，并由 `compiler/tests/test_research_snapshot_integrity.py` 守卫（锁 `specs/*.md` 12 份 + 主文档指纹表；主文档正文与其余 6 份 `.md` **无**字节守卫） |
| R2 | **规格版本线与总纲不一致**：总纲 v3.15 声明"所有附属规格 core_version 对齐 v3.15"，但 `code_intake_spec` = v3.16.0-draft、`structured_intake_spec` = v3.16.4-draft；总纲正文又说"统一摄入为 v3.15.0-draft" | `knowledge_transformer_architecture_v3.md:1733` vs 各 spec 头部"当前版本"行 vs `specs/structured_intake_spec.md:5` | 引用规格时**不能凭版本号判断新旧**，须按文件名 + 头部版本行逐份读 |
| R3 | **总纲缺 v3.14**（"从 v3.13 直接整合 v3.14.0-draft，未单独发布主文档 v3.14"） | `knowledge_transformer_architecture_v3.md:5` | 找 v3.14 主文档会落空 |
| R4 | **本目录整体未纳入版本控制**（`git ls-files docs/research` 返回空；`git status` 显示为未跟踪） | 版本控制状态观测（2026-12-25） | 入库时应同时处理 R1，否则等于把一个**无完整性守护**的快照写进主干。⚠️ **2026-12-25 已修**（commit `49efd93`）：`docs/research/` 已纳入版本控制，R1 同批处理 |
| R5 | **同名异义术语跨体系并存** | 见 §4 | 跨文档引用时极易误读 |

---

## 4. 术语对照（跨体系同名异义）

术语对照表已升格为受管文档：[`docs/architecture/doc-terminology.md`](../architecture/doc-terminology.md)
（**唯一副本**，含受管术语 10 组、跨层引用点的限定写法、裸写判定口径与豁免区）。本文件不再维护副本。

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

## 7. 编号映射台账（research 条款 → 已吸收它的 ADR）

> **单一副本**在本节（`docs/README.md` 只链接）。吸收定义：research 条款被某条 ADR 决策显式吸收，并注明是否发生 PoC 特化。

| research 条款 | 吸收它的 ADR / 决策 | 吸收方式 | 状态 |
|---|---|---|---|
| K68 支持证书（`certificate_leaves`） | `ADR-knowledge-003` §一 | PoC 特化：双叶 sum type，按叶类型分派 | 已吸收 |
| `world_conflict` 强度派生 | `ADR-knowledge-003` §二 | PoC 内不实现；冲突只做 run 内治理登记 | 已吸收 |
| K48（C1–C12 归类） | `ADR-knowledge-002` §三 | PoC 特化：双平面枚举（知识平面 C1/C2/C5/C6/C10 + 设计平面 D-SPEC/D-EVAL/D-AUTH） | 已吸收 |
| K1–K94 不变量 / L0–L6 层栈 / 七维 Gate | `ADR-knowledge-002`～`005`（Unified Layer Stack PoC 合同） | 语义来源；PoC 内按 `UL1–UL6` 落地 | 已吸收（PoC 范围） |
| 其余 research 结论（多租户 / 恢复 / MRI / 摄入 / 本体轴） | — | 未吸收 | 见 §8 |

---

## 8. 开放项台账（未被 ADR 吸收的 research 结论）

> 本台账只登记**未决**；「是否值得吸收」由 architect 立 ADR 决定（走 research → ADR 通道），此处不代做决策。

| 开放项 | 当前状态 | 待决口径 |
|---|---|---|
| 多租户 base/overlay | 仅规格（`specs/multi_tenant_spec.md`），无 ADR、无实现 | 是否吸收由 architect 立 ADR 决定（research → ADR 通道） |
| checkpoint / 恢复 | 仅草案规格（`specs/checkpoint_recovery_spec.md`） | 同上 |
| MRI 多维检索 | 仅草案规格（`specs/dag_retrieval_spec.md`） | 同上 |
| 结构化 / 代码摄入 | 仅草案规格（`specs/structured_intake_spec.md`、`specs/code_intake_spec.md`） | 同上 |
| 本体 / KG 扩展轴（A/B/C 路线） | 讨论稿（`KT_ontology_KG_design_space.md`），未采纳为决策 | 同上 |
| 新知识习得 / FFN 再训练 | 仅提问笔记（`learning_from_knowledge.md`，2026-12-25），无规格、无决策 | 同上 |

---

*说明层版本：2026-12-25 初版；2026-12-25 补 §7 / §8、§3 的 R1·R4 已修注、§4 改链接（`doc-layer-semantics` #5/#6/#9/#10）；2026-12-26 登记 `learning_from_knowledge.md`（§1 表 + §8 开放项台账）。research 快照内容本身未被本文件修改。*
