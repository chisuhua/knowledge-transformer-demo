# `docs/` · 文档三层总纲

> 本文件是 `docs/` 的**导航与层级总纲**，不是决策文档；它**不复述**任何判定式、字段契约或术语定义（每类内容各有唯一副本，见 §4）。
> 唯一冲突裁决顺序：`docs/adr` > `docs/architecture` > `docs/research`（见 §3）。

## 1. 三层文档的地位

| 层 | 目录 | 职责 | 权威性 | 备注 |
|---|---|---|---|---|
| 调研参考 | `docs/research/` | 调研结论、参考规格、候选架构（KT 知识编译系统） | **非权威**：不得作为实时约束，须经 ADR 吸收方生效 | 快照冻结（`specs/*.md` 12 份 + 主文档指纹表受字节守卫；其余正文无字节守卫）；导航层是 `docs/research/README.md` |
| 决策 | `docs/adr/` | 决策真源：裁了什么、放弃了什么、代价是什么 | **决策真源** | 每篇 ADR 自身即唯一副本 |
| 机制真源 | `docs/architecture/` | 机制真源：判定式、字段契约、阶段矩阵、协议与术语表 | **机制真源**（决策之下的实施口径） | 各主题文档按主题唯一落点 |

## 2. 允许的引用方向

| 方向 | 允许形态 | 不允许 |
|---|---|---|
| research → 决策 | **唯一通道** = `ADR-knowledge-002`～`005`（Unified Layer Stack PoC 组），且该组 ADR 须显式登记 PoC 特化 | 其它 ADR（`ADR-design-*` / `ADR-compiler-*` / `ADR-knowledge-001`）直接引 research 作决策依据 |
| 决策 → 机制真源 | 用编号或链接（如「见 `docs/architecture/design-e2e-predicates.md` P1」） | 复述定义式 / 抄一份契约副本 |
| 机制真源 → 决策 | 用编号（如 `ADR-design-009` 决策二） | 以机制文档覆盖 ADR 决策 |
| 任意层 → research | 引用须带出处（文件 + 章节；见 `docs/research/README.md` §5） | 把 research 文本当实现依据 |

## 3. 冲突裁决顺序（唯一）

`docs/adr` > `docs/architecture` > `docs/research`

- 下游**不得**反向覆盖上游；
- 机制文档与 ADR 冲突 ⇒ 视为**机制文档漂移**（修机制文档，或走 ADR 修订流程）；
- `docs/research` 永不作为实时约束（须经 ADR 吸收）。

**例外**（不构成第二套顺序）：`docs/research/` 内部「规格冲突时以总纲为准」（`docs/research/README.md` §1），只约束 research 目录**内部**的两份快照，不改变层间顺序。

## 4. 单一副本与台账（只链接，不复制）

- 术语对照表（受管术语 + 跨层引用点的限定写法 + 豁免区）：[`docs/architecture/doc-terminology.md`](architecture/doc-terminology.md)
- research → ADR 编号映射台账：`docs/research/README.md` §7
- research 开放项台账：`docs/research/README.md` §8
- research 使用纪律：`docs/research/README.md` §5
- 谓词定义式唯一真源：`docs/architecture/design-e2e-predicates.md`（design-e2e）与 `docs/architecture/knowledge-e2e-predicates.md`（knowledge）——本文件不复述任何定义式

## 5. 本文件的角色

本文件只做三层定位与引用方向的总纲；受管术语词表、裸写判定口径与豁免区以 `docs/architecture/doc-terminology.md` 为准（本文件不复制词表）。本文件的规则节属跨层术语守卫的豁免区（示例与规则枚举段）。
