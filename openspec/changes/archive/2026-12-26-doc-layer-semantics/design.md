# doc-layer-semantics · design

> 配套：`openspec/changes/doc-layer-semantics/{proposal,tasks}.md` · `.rddf/plans/doc-layer-semantics.md`
> 依据：`.rddf/improvements/doc-layer-semantics.md`（已批准，planner Gate G1）+ Gate G3/G4 裁决（`67585f8`，`.rddf/reviews/doc-layer-g3-g4-ruling.md`）
> 前置：G3（词表边界定稿）与 G4（限定前缀不改决策语义 + 拆两批）已出。

## 范围（本次实施）

| 项 | 内容 | 状态 |
|---|---|---|
| #4 | `docs/README.md`：三层地位 + 唯一冲突裁决顺序 + 引用方向 | 可实施 |
| #5 | 跨层引用规则 + research→ADR 编号映射台账（单一副本 `docs/research/README.md`） | 可实施 |
| #6 | 术语对照表升格 `docs/architecture/doc-terminology.md`；§4 改链接 | 可实施 |
| #9 | research 开放项台账（5 类） | 可实施 |
| #10 | `docs/research/README.md` §3 的 R1 / R4 现状表述修正 | 可实施 |
| #7 | 跨层术语限定前缀收敛（G4 批 2 纯前缀） | **已实施**：按 G3.1 全词表 + G3.2 算法收敛（仅插入限定前缀；批 1 已归档，前置解除） |
| #8 | 跨层术语限定前缀守卫 | **已实施**：新增 `compiler/tests/test_doc_terminology.py`（G3.2 算法 + 四类自检） |

## 1. 模块边界

| 文件 | 职责 |
|---|---|
| `docs/README.md`（新建） | 三层文档总纲：地位 / 冲突裁决顺序（唯一）/ 引用方向 / 指向台账与术语表 |
| `docs/architecture/doc-terminology.md`（新建） | 受管术语 10 组 + 限定写法 + 裸写判定口径摘要 + 豁免区（G3.1/G3.2） |
| `docs/research/README.md`（改） | 头部定位行对齐唯一顺序；§3 R1/R4 补已修注；§4 改链接；新增 §7 编号映射台账、§8 开放项台账 |

**不改**：`docs/research/**`（快照冻结；`specs/*.md` 12 份 + 主文档指纹表受字节守卫）、`docs/architecture/doc-terminology.md`（豁免表）、任何生产代码与 schema/夹具。

### #7 收敛落点（G3.1/G3.2 口径）

- 扫描范围：`docs/adr/*.md` + `docs/architecture/*.md`；`docs/research/**` 不扫。
- 说明：`docs/adr/ADR-knowledge-001..005`、`docs/architecture/{knowledge-e2e-patch-protocol,knowledge-e2e-projections,unified-layer-poc-predicates}.md` 的跨层引用点按白名单加限定前缀（`KT-Gate` / `KT-K<n>` / `E2E-G1` / `E2E-G2` / `KT-test-G1` / `KT-test-G2` / `Prompt-K2` / `KT 视图投影` / `artifact 投影` / `KT 支持证书` / `PoC 双叶证书`）；只插入前缀，不改任何判定式/字段/决策语义。
- G4 批 2 自证：对上述两目录 diff 按 G3.1 白名单剥去限定前缀后与改前文本**字节相等**；`graph.schema.json` / 代码 / 夹具零 diff。

### #8 守卫落点

- 新文件 `compiler/tests/test_doc_terminology.py`：纯函数 `bare_terms` / `has_cross_layer_pointer` / `line_violations` / `doc_terminology_violations` + 全量断言（扫描集非空 + 白名单形命中非空）+ 正例/负例/幂等/豁免自检；knowledge 层 `G1`/`G2` 为唯一无条件例外；不扩为通用文档风格检查器。
- 判定口径：受管术语先剔围栏/行内代码、删除线、代码形态 ASCII 段（枚举 / 规范串 / 文件名）；他层指针取同行原文（行内代码中的 `ADR-design-*` 等仍算跨层引用点）；剥白名单限定形后搜裸写。自证：改前 8 文件 28 处旧行 28/28 判红，当前全量 0 违规。

## 2. 口径（与 G3/G4 一致）

- **冲突裁决顺序（唯一）**：`docs/adr` > `docs/architecture` > `docs/research`。下游不得反向覆盖上游；机制文档与 ADR 冲突 ⇒ 视为机制文档漂移（修机制文档或走 ADR 修订）；research 永不作为实时约束（须经 ADR 吸收方生效）。
- **允许的引用方向**：research → ADR（唯一通道 `ADR-knowledge-002..005`）；ADR → 机制真源（用编号/链接，不复述定义式）；机制真源 → ADR（用编号）。
- **单一副本**：术语表只在 `docs/architecture/doc-terminology.md`；编号映射台账与开放项台账只在 `docs/research/README.md`；`docs/README.md` 只链接。
- **术语表覆盖**：G3.1 的 10 组受管术语（`Gate` 三义 / `G1`·`G2` 两义 / `K<n>` 与 `K1–K3` / `KG0–KG5` / `UL1–UL6` / `投影` 三义 / `证书` 两义 / `created_at`）与限定写法；**不**写谓词定义式字面量（避免撞 `test_predicate_source.py` 禁写集）。
- **豁免区（摘要，全文见 G3.2 / 裁决文档）**：围栏 / 行内代码、枚举 / 规范串 / 文件名、豁免文件章节、删除线历史行；knowledge 族 `G1`/`G2` 无条件专项规则（唯一例外）。
- **research 快照冻结**：本 change 不修改快照正文；`docs/research/README.md` 是导航层，可改。

## 3. 风险与代价

- `docs/README.md` / `doc-terminology.md` 会被既有守卫（`iter_doc_files` / 表格列数 / 禁写集）扫描 ⇒ 写作时避开谓词定义式字面量与列数不一致。
- 与 `docs/research/README.md` 现状可能有措辞重复：以「单副本 + 链接」处置，不在两处维护同一张表。
- #7/#8 已实施；此前阻塞已由批 1 归档（`adr-governance-debt` `77df60a`）解除。

## 4. 实现记录（#7 / #8）

- 前置：G4 批 1（`adr-governance-debt`）已实施 `5fdd905` / 归档 `77df60a`（planner 同步 `5af3272`）。
- **#7**：按 `doc-layer-g3-g4-ruling.md` §G3.1 全词表 + §G3.2 算法，对 `docs/adr/ADR-knowledge-001..005` 与 `docs/architecture/{knowledge-e2e-patch-protocol,knowledge-e2e-projections,unified-layer-poc-predicates}.md` 的跨层引用点插入白名单限定前缀；`docs/research/**`、`doc-terminology.md` 未改；规范形式仍以 `doc-terminology.md` 为单一副本。
- **#8**：`compiler/tests/test_doc_terminology.py` 实现 G3.2 判据（先豁免围栏/行内代码/删除线/代码形态 token/豁免文件 → 逐字剥白名单限定形 → 搜裸写；非代码文本里受管术语裸写且同行出现非本层指针才判，指针可在行内代码中；knowledge 层 `G1`/`G2` 为唯一例外）+ 幂等/正例/负例/空集自检。

## 5. 验证（对应提案 AC）

| 命令 | 期望 |
|---|---|
| `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_predicate_source.py -q` | PASS（新增/改动文档不含禁写定义式、表格列一致） |
| `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_doc_terminology.py -q` | PASS（#8 守卫全绿 + 四类自检） |
| `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_research_snapshot_integrity.py -q` | PASS（快照字节未改） |
| `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests -q` | 除既有的环境依赖 live LLM 测试外全绿 |
| `sha256sum -c compiler/fixtures/SHA256SUMS` | 7/7 OK |
| research `sha256sum -c docs/research/specs/SHA256SUMS.txt`（在 `docs/research` workdir） | 12/12 OK |
