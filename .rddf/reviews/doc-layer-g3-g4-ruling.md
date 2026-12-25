# doc-layer-semantics · Gate G3 / G4 前置裁决（architect）

> **依据**：`objective-doc-governance-path` §9.2（G3 / G4）、`.rddf/improvements/doc-layer-semantics.md`（待 planner Gate G1 批准；本裁决只定边界，不代批准）。
> **落点**：`.rddf/reviews/`（architect 写集）。**不改任何文档正文**；后续由 `doc-layer-semantics` 实施批次执行。
> **审稿记录**：oracle 第 1 轮 `REJECT`（5 BLOCKER + 2 SHOULD_FIX）→ 本稿逐条修正（见 §审稿记录）。

## G3 · 词表边界与判定口径（定稿）

### G3.1 受管术语与限定写法

| 受管术语 | 歧义义项 | 限定写法（跨层引用点必须用） |
|---|---|---|
| `Gate` | research 七维处理深度门控向量 | `KT-Gate` |
| `Gate` | PoC 业务 Gate（`ADR-knowledge-002` 同文档内两种 Gate 义项） | `PoC-Gate` |
| `Gate` | design-e2e 人工审批闸门 | `E2E-G1` / `E2E-G2`（阶段名 `GATE1` / `GATE2` 为 schema 既有值，不改） |
| `G1` / `G2` | design-e2e 人工审批闸门 | `E2E-G1` / `E2E-G2` |
| `G1` / `G2` | `ADR-knowledge-003` 纯函数测试组编号 | `KT-test-G1` / `KT-test-G2` |
| `K<n>`（K1–K94） | research 不变量编号（**含 K1–K3**） | `KT-K<n>` |
| `K1`–`K3` | prompt 制品层分层块 | `Prompt-K1` / `Prompt-K2` / `Prompt-K3` |
| `KG0`–`KG5` | knowledge 域接地性谓词 | `KG0`–`KG5`（自带层前缀，不另加） |
| `UL1`–`UL6` | Unified Layer PoC 跨域谓词 | `UL1`–`UL6`（自带层前缀，不另加） |
| `投影` | ① artifact 投影器 ② prompt 上下文投影器 ③ KT 视图投影 | `artifact 投影` / `prompt 上下文投影` / `KT 视图投影` |
| `证书` | ① research K68 支持证书 ② PoC 双叶证书 | `KT 支持证书` / `PoC 双叶证书` |
| `created_at` | artifact 顶层字段（ADR-design-004 哈希域） | 散文限定：「`created_at`（哈希域）」/「artifact 的 `created_at`」；**不得**写点号路径（易误作嵌套键） |

**K 编号消歧优先级（消除 `K1–K3` 与 K1–K94 重叠）**：research 不变量一律 `KT-K<n>`（`n ∈ 1..94`，含 K1–K3）；prompt 分层块一律 `Prompt-K1/2/3`；跨层引用点里的裸 `K<n>` 判红，不得以「上下文可推」豁免。
**`Gate` 三义**：research 七维门控 → `KT-Gate`；PoC 业务门 → `PoC-Gate`；design E2E 闸门 → `E2E-G1/G2`（或阶段名 `GATE1`/`GATE2`）；**跨层引用点里**的裸 `Gate` 判红（豁免区除外）。

### G3.2 「裸写」与「跨层引用点」判定（可机检口径）

**「裸写」判定算法（唯一，须幂等自测）**：

1. 先按豁免区剔除（围栏 / 行内代码、枚举 / 规范串 / 文件名、豁免文件章节、删除线历史行）；
2. 再按 G3.1 白名单**逐字剔除合法限定形**（`E2E-G1` / `E2E-G2` / `KT-Gate` / `PoC-Gate` / `KT-test-G1` / `KT-test-G2` / `Prompt-K1`–`Prompt-K3` / `KT-K<n>` / `artifact 投影` / `prompt 上下文投影` / `KT 视图投影` / `KT 支持证书` / `PoC 双叶证书` / `created_at`（哈希域）/ artifact 的 `created_at`；反引号包裹与裸写视为同形）；
3. 在剩余文本中按词元边界 `(?<![A-Za-z0-9_-])<token>(?![A-Za-z0-9_])` 搜裸写（`投影` / `证书` 等中文词以「未被白名单剔除的剩余出现」为裸写）；
4. **幂等自测**：对已按 G3.1 限定后的文本复跑 ⇒ 命中 0；白名单形不得被裸写正则误命中（反例自检）。

**豁免区 / 豁免形态（机判，不靠散文）**：

1. 围栏代码块（```` ``` ````）与行内代码（反引号 span）整体不判；
2. 枚举 / 规范串 / 文件名（含 `/`、`.`、`=`、`(`、`→` 等代码形态）不判；
3. 豁免文件 / 章节：`docs/architecture/doc-terminology.md`、`docs/research/README.md` 的术语对照章节与编号映射台账章节、`docs/README.md` 的规则节（示例枚举段）；
4. 历史说明（`~~…~~` 删除线行）不判。

**适用文档与分层**：`docs/adr/*.md`、`docs/architecture/*.md`（`docs/research/**` 不参与批量收敛，见 G3.4）。文档按目录分层：

- **design / compiler 层**：`docs/adr/ADR-design-*`、`ADR-compiler-*`、`docs/architecture/design-e2e-*`、`docs/architecture/prompt-artifact-layer.md`（prompt 制品层同属 compiler 域）、`compiler-*`；
- **knowledge / PoC 层**：`docs/adr/ADR-knowledge-*`、`docs/architecture/knowledge-e2e-*`、`unified-layer-poc-predicates.md`；
- **research 层**：`docs/research/**`（不在扫描范围）。

**跨层引用点（通用判据）** = 同一行（或同一列表项）的**非代码文本**里，受管术语裸写 **且** 出现**非本层**指针：

- design / compiler 层文档的他层指针 = `ADR-knowledge-*` / `KG\d+` / `UL\d+` / `docs/research/` / `research` / `KT`；
- knowledge / PoC 层文档的他层指针 = `ADR-design-*` / `ADR-compiler-*` / `docs/architecture/design-e2e-*` / `P1`–`P10` / `docs/research/` / `research` / `KT`；
- **本层标识不算他层指针**（如 design 文档里的 `P1`–`P10`、`E2E`、自文档 ADR 编号）。

仅命中的行要求限定写法；**同层叙述性用法不判**（如 `ADR-design-009` 内讲 G1/G2 流程）。

**knowledge 族 `G1`/`G2` 的专项单一规则**：`docs/adr/ADR-knowledge-*.md` 的实测真撞名（`ADR-knowledge-003` 测试组 / `ADR-knowledge-005` E2E 闸门）⇒ 对 `G1` / `G2` **不依赖同行指针**，词表裸写一律判红；限定按该文档含义：`ADR-knowledge-003`（测试组语境）→ `KT-test-G1/G2`；`ADR-knowledge-005` 等提到 E2E 闸门 → `E2E-G1/G2`。此为通用判据的**唯一例外**，不另立第二套判据。

**守卫约束**：单一判据，不扩为通用文档风格检查器；须带反例自检（裸写即红、豁免形态不红、限定形态不红、幂等）。

### G3.3 落点与写权

| 交付 | 落点 | 写者 | 说明 |
|---|---|---|---|
| 三层文档地位声明 + 冲突裁决顺序 + 允许引用方向 | `docs/README.md`（新建） | **builder**（`docs/README.md` 不在 `arch_paths`，architect 写集不含；不违 `arch_paths` 与冻结） | docs/ 跨层总纲；其规则节为 G3.2 豁免区 |
| 跨层引用规则 + research→ADR 编号映射台账 | `docs/README.md` 规则节**链接到** `docs/research/README.md` 的编号映射台账（**单一副本**） | builder（`docs/research/README.md` 为导航层、非快照正文） | 对齐 objective §3 `:59`「台账写在导航层（`docs/research/README.md`），不写进快照」；不在两处维护副本 |
| 术语对照表升格 | `docs/architecture/doc-terminology.md` | builder | 受 `arch_paths` 管辖；`docs/research/README.md` §4 改链接 |
| research 开放项台账（#9） | `docs/research/README.md`（或独立台账） | builder | 多租户 / checkpoint / MRI / 结构化+代码摄入 / 本体路线；导航层 |

### G3.4 research 快照冻结与解冻

- **冻结依据**：`ADR-knowledge-002`「`docs/research` 原导入快照冻结不改（U3=A）」+ `docs/research/README.md` §5 纪律 5「不擅自修改快照文件（U3=A）；要改 research，先走 ADR 流程并同步更新 §3 的失效信号」。
- **守卫只覆盖部分**：`compiler/tests/test_research_snapshot_integrity.py` 锁 `specs/*.md` 12 份字节 + 主文档附录指纹表与 `SHA256SUMS.txt` 一致；**主文档正文与其余 6 份 `.md` 未受字节守卫** ⇒ 不得声称「全快照由机器锁死」。
- **解冻唯一通道**：用户明确批准 + 修订 / 豁免 ADR（经 oracle → critic）+ 同步 `docs/research/README.md` §3 失效信号 / §5 纪律；`specs/*.md` 变化同批更新 `SHA256SUMS.txt` 与主文档指纹表；非 specs 字节无守卫，须在报告显式声明。
- `doc-layer-semantics` #7 的术语收敛**不修改 `docs/research` 快照正文**（只改引用方）；引用方使用 `KT-` 限定。

## G4 · 限定前缀是否改变决策语义（确认）+ 分批裁决

**确认：不改变。** 前缀 / 限定语只消除指代歧义：不改任何判定式、条件、阈值、字段名、枚举值、AC 判据。

**分批（按 objective §9.2 G4 的拆批分支，消除与 G4.1 / G4.2 的冲突）**：

- **批 1（先做）**：`adr-governance-debt` #7（偏离表职责收缩）；D 条目细节**迁入机制文档**（**不新建 ADR**——与 `doc-layer-semantics` Out of Scope「不新建 ADR」一致）；`compiler/tests/test_predicate_source.py` 的 `D_TABLE` 锚点同批迁移，否则守卫红；
- **批 2（后做）**：`doc-layer-semantics` #7（限定前缀收敛）；**纯前缀批，不含 #7 的结构性迁移**。
- ⇒ **不再要求两提案同批合并**（同批必撞 G4 自证条件）；批序：`adr-governance-debt` #6（已完成，`02714a0`）→ 批 1 → 批 2。

**批 2 自证（可机判）**：

1. 将 `docs/adr/*.md`、`docs/architecture/*.md` 的 diff 按 G3.1 白名单**剥去限定前缀**（`E2E-` / `KT-` / `KT-test-` / `Prompt-` / `PoC-` 及固定限定语）后，与改前文本**字节相等** ⇒ 非前缀改动为 0；
2. 围栏 / 行内代码、`graph.schema.json`、代码与夹具字节零 diff；
3. 既有回归与守卫全绿（G5）。

**评审**：批 1（结构性迁移）与批 2（ADR 正文措辞）均按 arch 档走 oracle → critic。本裁决不替代 planner 的 Gate G1 批准（两份 improvement 的批准与 metis 复审仍归 planner）。

## 审稿记录

- **oracle 第 1 轮 `REJECT`**（5 BLOCKER + 2 SHOULD_FIX）→ 逐条处置：

| finding | 处置 |
|---|---|
| BLOCKER-1 判据误伤同层/代码字面量、撞守卫（`P1–P10`/`KT` 本层标识他层化；`gate_decision(gate=G2)` / `G1` / `S3→S4→G2` / I12 规范串） | **已修**：他层指针按文档分层判定（本层标识不算他层）；豁免围栏/行内代码、枚举/规范串/文件名；裸写正则带 lookbehind + 幂等自测 |
| BLOCKER-2 knowledge `G1/G2` 规则互斥且漏真撞名（`ADR-knowledge-003:164` / `ADR-knowledge-005:24`） | **已修**：改为 knowledge 族 `G1/G2` 无条件专项单一规则（按文件/语境映射 `KT-test-G1/G2` 或 `E2E-G1/G2`），不依赖同行指针；作为唯一例外 |
| BLOCKER-3 词表非幂等、义项不全（PoC 业务 Gate / K1–K3 与 K1–K94 重叠 / `created_at` 点号路径） | **已修**：补 `PoC-Gate`；定 K 编号消歧优先级；`created_at` 改散文限定；裸写正则 + 幂等自测 |
| BLOCKER-4 G4 自证与同批 #7 矛盾（D 锚点迁移 ↔ 非术语 token 0 / 代码不变）、#7 独立 ADR 与否未裁 | **已修**：按 objective G4 拆批分支——批 1 只做 #7（迁入机制文档、不新建 ADR；D 锚点同批迁）；批 2 纯前缀；自证改「剥白名单前缀后字节相等 + 回归绿」 |
| BLOCKER-5 冻结口径失实（守卫只锁 `specs/*.md`）、解冻漏 U3=A 流程 | **已修**：§G3.4 写明守卫覆盖面与未覆盖；解冻 = 用户批准 + 修订/豁免 ADR + 同步 README §3 / §5；非 specs 字节无守卫须声明 |
| SHOULD_FIX-1 | 已随 BLOCKER-1/3 处理（拆批 / 排除代码枚举 / 裸写唯一正则幂等） |
| SHOULD_FIX-2 | **已修**：`docs/README.md` 写者归 builder 并列为豁免区；台账落点对齐 objective:59（`docs/research/README.md`，`docs/README.md` 链接）；批序写全「`adr-governance-debt` #6」 |

- **oracle 第 2 轮 `REJECT`（仅 3 处残留）** → 已修：① `docs/architecture/prompt-artifact-layer.md` 归 design / compiler 层；② 裸写判定改「先剔除白名单限定形再搜裸写」算法（`artifact 投影` / `KT 支持证书` 等中文限定形不再被自身正则命中；幂等自测可过）；③ `Gate` 三义行的「裸 `Gate` 判红」补「跨层引用点里」限定（对齐通用判据与 knowledge `G1/G2` 唯一例外）。
- **oracle 第 3 轮（定向复核）`APPROVE`**——原文：「3 处均闭合，未引入新 BLOCKER。实测：10 篇 `docs/architecture/*.md` 分层映射无遗漏；按『先豁免、再逐字剔白名单、后搜裸写』复跑，全部 18 种限定形（含 5 种中文限定形与 `created_at` 两种散文形）幂等命中 0，6 个合成裸写样本 6/6 检出；`Gate` 行已限定『跨层引用点里』，与通用判据及 knowledge `G1/G2` 唯一例外一致。…… G3 词表边界与 G4 拆批口径可作为 #6–#8 实施依据；实施仍须通过裁决自身的守卫幂等/反例自测与 G5 回归。…… 交 planner 推进 Gate G1 及后续实施排期；本裁决不替代 Gate G1 批准。」
