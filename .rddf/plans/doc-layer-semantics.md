# doc-layer-semantics Implementation Plan

> **For agentic workers:** Implement this plan task-by-task, following the TDD 5-step structure below. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把三份文档体系（调研参考 / 决策 / 机制真源）的层级地位、唯一冲突裁决顺序、跨层引用规则与编号映射台账、跨层术语词表、research 开放项台账显式写下来，并修正 `docs/research/README.md` 的两条过期现状陈述。

**Architecture:** 全部为文档层改动，不动任何 ADR 决策内容、不动 research 快照字节、不动代码。新增两份文档（`docs/README.md`、`docs/architecture/doc-terminology.md`），修改 `docs/research/README.md`（§2 映射台账 / §3 R1·R4 现状 / §4 改链接 / 新 §7 开放项台账）。

**Tech Stack:** Markdown；验证走既有文档守卫（`test_predicate_source.py` 的禁写集与表格列一致）与 `sha256sum -c`。

---

## File Structure

### 文档（本 change 的「生产代码」）

| File | Responsibility |
|---|---|
| `docs/README.md`（**新建**） | 三层文档地位 + 唯一冲突裁决顺序 + 允许的引用方向 + 指向台账/术语表的链接（#4） |
| `docs/architecture/doc-terminology.md`（**新建**） | 受管术语对照表（10 组 + 限定写法）+ 裸写判定口径摘要 + 豁免区（#6） |
| `docs/research/README.md`（**修改**） | 头部定位行对齐唯一冲突顺序；§4 改链接 doc-terminology；新增 §7 编号映射台账（#5）+ §8 开放项台账（#9）；§3 的 R1/R4 补「已修」注（#10） |

### 守卫（不新增）

| File | Responsibility |
|---|---|
| `compiler/tests/test_predicate_source.py` | 既有守卫：`docs/**` 不得出现谓词定义式副本；表格列数一致（新文档须过） |
| `compiler/tests/test_research_snapshot_integrity.py` | 既有守卫：research 快照字节（本 change 不改快照） |

---

### Task 1: `docs/README.md` 三层文档地位与唯一冲突裁决顺序（#4）

**Files:**
- Create: `docs/README.md`

- [ ] **Step 1: Write the failing check**

Run: `test -f docs/README.md && grep -q "^## 冲突裁决顺序" docs/README.md`
Expected: FAIL（文件尚不存在，exit 1）。

- [ ] **Step 2: Write the document**

`docs/README.md` 必须含：

- 标题 + 一句话定位（`docs/` 三层总纲，不是决策文档）；
- 「三层地位」表：`docs/research/`（调研参考，**非权威**，须经 ADR 吸收方生效）／`docs/adr/`（决策真源）／`docs/architecture/`（机制真源，判定式与字段契约的唯一落点）；
- **唯一冲突裁决顺序**：`docs/adr` > `docs/architecture` > `docs/research`（下游不得反向覆盖上游；机制文档与 ADR 冲突 ⇒ 视为机制文档漂移，须修机制文档或走 ADR 修订）；
- 允许的引用方向：`research → ADR`（唯一通道 `ADR-knowledge-002..005`）、`ADR → 机制真源`（用编号/链接，不复述定义式）、`机制真源 → ADR`（用编号）；
- 链接（不复制）：跨层引用台账与开放项台账在 `docs/research/README.md`；术语表在 `docs/architecture/doc-terminology.md`；
- 规则节可作豁免区（**不得**出现谓词定义式字面量）。

- [ ] **Step 3: Run guards to verify it passes**

Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_predicate_source.py -q`
Expected: PASS（新文档不含禁写定义式、表格列数一致）。
Run: `test -f docs/README.md && grep -q "^## 冲突裁决顺序" docs/README.md && echo OK`
Expected: OK。

- [ ] **Step 4: Cross-check 与 `docs/research/README.md` 无矛盾**

Run: `grep -n "冲突" docs/research/README.md | head -3`
Expected: 头部定位行已改为「冲突裁决顺序：`docs/adr` > `docs/architecture` > `docs/research`」（与 `docs/README.md` 一致，不再写「以 ADR + 机制文档为准」的并列式）。

- [ ] **Step 5: Defer commit**

按仓库约定，execute 阶段不逐任务 commit。

---

### Task 2: 跨层引用规则 + research→ADRs 编号映射台账（#5）

**Files:**
- Modify: `docs/research/README.md`（新增 §7 编号映射台账；头部定位行对齐）

- [ ] **Step 1: Write the failing check**

Run: `grep -n "^## 7" docs/research/README.md | head -2`
Expected: FAIL（尚无 §7）。

- [ ] **Step 2: Write the ledger section**

在 `docs/research/README.md` 末尾新增：

`## 7. 编号映射台账（research 条款 → 已吸收它的 ADR）`

表头：`| research 条款 | 吸收它的 ADR / 决策 | 吸收方式 | 状态 |`

至少覆盖（每条都来自 `docs/research/README.md` §2 的既有陈述，**单一副本**）：

| research 条款 | 吸收它的 ADR | 吸收方式 |
|---|---|---|
| K68 支持证书（`certificate_leaves`） | `ADR-knowledge-003` §一 | PoC 特化：双叶 sum type 按叶类型分派 |
| `world_conflict` 强度派生 | `ADR-knowledge-003` §二 | PoC 内不实现，只做 run 内治理登记 |
| K48（C1–C12 归类） | `ADR-knowledge-002` §三 | PoC 特化：双平面枚举（知识平面 `C1/C2/C5/C6/C10` + 设计平面 `D-SPEC/D-EVAL/D-AUTH`） |
| K1–K94 不变量 / L0–L6 层栈 / 七维 Gate | `ADR-knowledge-002`～`005` 整体（Unified Layer Stack PoC 合同） | 语义来源，PoC 内按 `UL1–UL6` 落地 |
| 其余（未吸收项） | — | 见 §8 开放项台账 |

并在 `docs/README.md` 只放**链接**到本节（不复制台账）。

- [ ] **Step 3: Run checks to verify it passes**

Run: `grep -n "^## 7. 编号映射台账" docs/research/README.md`
Expected: 命中。
Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_predicate_source.py -q`
Expected: PASS。

- [ ] **Step 4: Verify single-copy（台账只在 research README）**

Run: `grep -rn "编号映射台账" docs/README.md docs/research/README.md`
Expected: `docs/README.md` 只出现链接行，无表格副本。

- [ ] **Step 5: Defer commit**

---

### Task 3: 术语对照表升格 `docs/architecture/doc-terminology.md`（#6）

**Files:**
- Create: `docs/architecture/doc-terminology.md`
- Modify: `docs/research/README.md`（§4 改为链接）

- [ ] **Step 1: Write the failing check**

Run: `test -f docs/architecture/doc-terminology.md`
Expected: FAIL（文件不存在）。

- [ ] **Step 2: Move the terminology table**

`docs/architecture/doc-terminology.md` 含（对齐 G3.1 受管术语 10 组 + 限定写法）：

| 受管术语 | 歧义义项 | 跨层引用点的限定写法 |
|---|---|---|
| `Gate` | research 七维处理深度门控向量 | `KT-Gate` |
| `Gate` | PoC 业务 Gate | `PoC-Gate` |
| `Gate` / `G1`/`G2` | design-e2e 人工审批闸门 | `E2E-G1` / `E2E-G2`（阶段名 `GATE1`/`GATE2` 为 schema 既有值，不改） |
| `G1`/`G2` | `ADR-knowledge-003` 纯函数测试组编号 | `KT-test-G1` / `KT-test-G2` |
| `K<n>`（K1–K94） | research 不变量编号（含 K1–K3） | `KT-K<n>` |
| `K1`–`K3` | prompt 制品层分层块 | `Prompt-K1` / `Prompt-K2` / `Prompt-K3` |
| `KG0`–`KG5` | knowledge 域接地性谓词 | 自带层前缀，不另加 |
| `UL1`–`UL6` | Unified Layer PoC 跨域谓词 | 自带层前缀，不另加 |
| `投影` | ① artifact 投影器 ② prompt 上下文投影器 ③ KT 视图投影 | `artifact 投影` / `prompt 上下文投影` / `KT 视图投影` |
| `证书` | ① research K68 支持证书 ② PoC 双叶证书 | `KT 支持证书` / `PoC 双叶证书` |
| `created_at` | artifact 顶层字段（ADR-design-004 哈希域） | 散文限定「`created_at`（哈希域）」/「artifact 的 `created_at`」；不得写点号路径 |

+ 短节「裸写判定口径（G3.2 摘要）」「豁免区与例外（G3.2 摘要）」「本表是唯一副本；`docs/research/README.md` §4 只放链接」。

同时把 `docs/research/README.md` §4 的整张表删掉，替换为：

```
## 4. 术语对照（跨体系同名异义）

参见 [`docs/architecture/doc-terminology.md`](../architecture/doc-terminology.md)（**唯一副本**）。
```

- [ ] **Step 3: Run guards to verify it passes**

Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_predicate_source.py -q`
Expected: PASS（新文档不得含禁写定义式；表格列数一致）。
Run: `grep -c "Gate" docs/research/README.md` → 仅剩跨层说明/链接引用，不再是表格副本。

- [ ] **Step 4: Verify 单一副本**

Run: `grep -rln "跨层引用点的限定写法" docs/`
Expected: 只有 `docs/architecture/doc-terminology.md`。

- [ ] **Step 5: Defer commit**

---

### Task 4: research 开放项台账（#9）

**Files:**
- Modify: `docs/research/README.md`（新增 §8）

- [ ] **Step 1: Write the failing check**

Run: `grep -n "^## 8" docs/research/README.md | head -2`
Expected: FAIL。

- [ ] **Step 2: Write the open-items ledger**

`## 8. 开放项台账（未被 ADR 吸收的 research 结论）`

表头：`| 开放项 | 当前状态 | 待决口径（谁定、按什么流程） |`

逐项五行，每行含「当前状态」与「待决口径」（**只登记未决，不代做吸收决策**）：

| 开放项 | 当前状态 | 待决口径 |
|---|---|---|
| 多租户 base/overlay | 仅规格（`specs/multi_tenant_spec.md`），无 ADR、无实现 | 是否吸收由 architect 立 ADR 决定；吸收须走 research→ADR 通道 |
| checkpoint / 恢复 | 仅草案规格（`specs/checkpoint_recovery_spec.md`） | 同上 |
| MRI 多维检索 | 仅草案规格（`specs/dag_retrieval_spec.md`） | 同上 |
| 结构化 / 代码摄入 | 仅草案规格（`specs/structured_intake_spec.md`、`code_intake_spec.md`） | 同上 |
| 本体 / KG 扩展轴（A/B/C 路线） | 讨论稿（`KT_ontology_KG_design_space.md`），未采纳为决策 | 同上 |

- [ ] **Step 3: Run checks to verify it passes**

Run: `grep -n "^## 8" docs/research/README.md && grep -c "^| " docs/research/README.md`
Expected: §8 存在；表格列数一致（`test_predicate_source.py` 通过）。

- [ ] **Step 4: Verify 不写决策**

Run: `grep -n "值得吸收\|应该吸收\|建议吸收" docs/research/README.md`
Expected: 无命中（只登记未决，不代裁）。

- [ ] **Step 5: Defer commit**

---

### Task 5: §3 的 R1 / R4 现状表述修正（#10）

**Files:**
- Modify: `docs/research/README.md`（§3 表格 R1 / R4 两行）

- [ ] **Step 1: Write the failing check**

Run: `grep -n "R1 " docs/research/README.md | head -2`
Expected: 仍写着「12/12 全部失配」且「SHA256SUMS.txt 不存在」→ 这是 2026-12-25 之前的状态（与 #2 已完成矛盾）。

- [ ] **Step 2: Fix R1 / R4 rows**

- R1 行补：「**2026-12-25 已修**：`docs/research/specs/SHA256SUMS.txt` 已补齐、主文档指纹表已校正（当日 `49efd93`），并由 `compiler/tests/test_research_snapshot_integrity.py` 守卫（锁 `specs/*.md` 12 份 + 主文档指纹表；主文档正文与其余 6 份 `.md` **无**字节守卫）」。
- R4 行补：「**2026-12-25 已修**：`docs/research/` 已纳入版本控制（`49efd93`）」。
- 保留原现象（R1/R4 是历史记录，不删）。

- [ ] **Step 3: Run guards to verify it passes**

Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_research_snapshot_integrity.py -q`
Expected: PASS。
Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_predicate_source.py -q`
Expected: PASS。

- [ ] **Step 4: Verify 了无矛盾**

Run: `grep -n "已修" docs/research/README.md | head -5`
Expected: R1、R4 两行均带「已修」。

- [ ] **Step 5: Defer commit**

---

## 阻塞项（不列入本计划的任务）

### Task 6: 跨层术语限定前缀收敛（#7；G4 批 2 纯前缀）

- [x] 按 G3.1 全词表 + G3.2 算法，对 knowledge 层文档跨层引用点插入限定前缀（`KT-Gate`/`KT-K<n>`/`E2E-G1`/`E2E-G2`/`KT-test-G1`/`KT-test-G2`/`Prompt-K2`/`KT 视图投影`/`artifact 投影`/`KT 支持证书`/`PoC 双叶证书`）。
- [x] G4 批 2 自证：`docs/adr` + `docs/architecture` diff 剥限定前缀后与改前字节相等；`docs/research/**` 与代码/夹具/schema 零 diff。

### Task 7: 跨层术语限定前缀守卫（#8）

- [x] 新增 `compiler/tests/test_doc_terminology.py`：G3.2 算法 + 正例/负例/幂等/空集自检；knowledge 层 `G1`/`G2` 唯一例外。

---

## 说明

- 全部改动为文档层，**不改** research 快照字节（`test_research_snapshot_integrity.py` 全绿）。
- 回归命令（Task 全部完成后）：
  - `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests -q`（除既有的环境依赖 live LLM 测试外全绿）
  - `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest workflow-transformer/design/tests workflow-transformer/knowledge/tests -q`
  - `sha256sum -c compiler/fixtures/SHA256SUMS` 与 research 侧 `sha256sum -c`（`docs/research/specs/SHA256SUMS.txt`）
