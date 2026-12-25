# doc-terminology · 跨层术语对照表（受管）

> 性质：**文档治理约定**（不是技术决策、不是判据真源）；受 `arch_paths` 管辖（`docs/architecture/`）。
> 依据：Gate G3/G4 裁决（`.rddf/reviews/doc-layer-g3-g4-ruling.md`，commit `67585f8`）。
> **单一副本**：本表是术语对照的唯一副本；`docs/research/README.md` §4 只放链接。

## 1. 受管术语与限定写法

| 受管术语 | 歧义义项 | 跨层引用点的限定写法 |
|---|---|---|
| `Gate` | research 七维处理深度门控向量 | `KT-Gate` |
| `Gate` | PoC 业务 Gate（`ADR-knowledge-002` 同文档内两种 `Gate` 义项） | `PoC-Gate` |
| `Gate` / `G1`·`G2` | design-e2e 人工审批闸门 | `E2E-G1` / `E2E-G2`（阶段名 `GATE1` / `GATE2` 为 schema 既有值，**不改**） |
| `G1` / `G2` | `ADR-knowledge-003` 纯函数测试组编号 | `KT-test-G1` / `KT-test-G2` |
| `K<n>`（K1–K94） | research 不变量编号（**含 K1–K3**） | `KT-K<n>` |
| `K1`–`K3` | prompt 制品层分层块 | `Prompt-K1` / `Prompt-K2` / `Prompt-K3` |
| `KG0`–`KG5` | knowledge 域接地性谓词 | `KG0`–`KG5`（自带层前缀，不另加） |
| `UL1`–`UL6` | Unified Layer PoC 跨域谓词 | `UL1`–`UL6`（自带层前缀，不另加） |
| `投影` | ① artifact 投影器 ② prompt 上下文投影器 ③ KT 视图投影 | `artifact 投影` / `prompt 上下文投影` / `KT 视图投影` |
| `证书` | ① research K68 支持证书 ② PoC 双叶证书 | `KT 支持证书` / `PoC 双叶证书` |
| `created_at` | artifact 顶层字段（ADR-design-004 哈希域） | 散文限定：「`created_at`（哈希域）」/「artifact 的 `created_at`」；**不得**写点号路径（易误作嵌套键） |

**K 编号消歧优先级**：research 不变量一律 `KT-K<n>`（`n ∈ 1..94`，含 K1–K3）；prompt 分层块一律 `Prompt-K1` / `Prompt-K2` / `Prompt-K3`；跨层引用点里的裸 `K<n>` 判红，不得以「上下文可推」豁免。

**`Gate` 三义**：research 七维门控 → `KT-Gate`；PoC 业务门 → `PoC-Gate`；design E2E 闸门 → `E2E-G1` / `E2E-G2`（或阶段名 `GATE1` / `GATE2`）；跨层引用点里的裸 `Gate` 判红（豁免区除外）。

## 2. 「裸写」与「跨层引用点」（机检口径摘要，全文见 G3 裁决）

**跨层引用点（通用判据）** = 同一行（或同一列表项）的**非代码文本**里，受管术语裸写 **且** 出现**非本层**指针：

- design / compiler 层文档的他层指针 = `ADR-knowledge-*` / `KG\d+` / `UL\d+` / `docs/research/` / `research` / `KT`；
- knowledge / PoC 层文档的他层指针 = `ADR-design-*` / `ADR-compiler-*` / `docs/architecture/design-e2e-*` / `P1`–`P10` / `docs/research/` / `research` / `KT`；
- **本层标识不算他层指针**（如 design 文档里的 `P1`–`P10`、`E2E`、自文档 ADR 编号）；同层叙述性用法不判。

**knowledge 族 `G1`/`G2` 的专项单一规则（唯一例外）**：`docs/adr/ADR-knowledge-*.md` 里 `G1` / `G2` 不依赖同行指针，裸写一律判红；按文档含义限定：`ADR-knowledge-003`（测试组语境）→ `KT-test-G1` / `KT-test-G2`；`ADR-knowledge-005` 等提到 E2E 闸门 → `E2E-G1` / `E2E-G2`。

**裸写判定算法（唯一，须幂等自测）**：

1. 先按豁免区剔除（围栏 / 行内代码、枚举 / 规范串 / 文件名、豁免文件章节、删除线历史行）；
2. 再按 §1 白名单**逐字剔除合法限定形**（反引号包裹与裸写视为同形）；
3. 在剩余文本中按词元边界搜裸写（`投影` / `证书` 等中文词以「未被白名单剔除的剩余出现」为裸写）；
4. **幂等自测**：对已按 §1 限定后的文本复跑 ⇒ 命中 0；白名单形不得被裸写正则误命中（反例自检）。

## 3. 豁免区（机判，不靠散文）

1. 围栏代码块与行内代码整体不判；
2. 枚举 / 规范串 / 文件名（含 `/`、`.`、`=`、`(`、`→` 等代码形态）不判；
3. 豁免文件 / 章节：`docs/architecture/doc-terminology.md`（本表）、`docs/research/README.md` 的术语对照章节与编号映射台账章节、`docs/README.md` 的规则节（示例枚举段）；
4. 历史说明（`~~…~~` 删除线行）不判。

## 4. 适用文档与分层

- **扫描范围**：`docs/adr/*.md`、`docs/architecture/*.md`（`docs/research/**` 不参与批量收敛 —— 快照冻结）。
- **分层**：design / compiler 层 = `ADR-design-*`、`ADR-compiler-*`、`docs/architecture/design-e2e-*`、`prompt-artifact-layer.md`；knowledge / PoC 层 = `ADR-knowledge-*`、`docs/architecture/knowledge-e2e-*`、`unified-layer-poc-predicates.md`；research 层不扫。

> 说明：当前状态 = 词表已定稿（#6）；跨层引用点的**批量收敛**（#7）与**守卫**（#8）另按 `doc-layer-semantics` 的实施顺序落地。
