# adr-governance-debt · design

> 配套：`openspec/changes/adr-governance-debt/{proposal,tasks}.md` · `.rddf/plans/adr-governance-debt.md`
> 依据：`.rddf/improvements/adr-governance-debt.md`（已批准，planner Gate G1；metis 独立复审已折入）
> 前置：Gate G2 已裁决（`02714a0`：`ADR-design-001` / `ADR-design-009` 转 `Accepted`）⇒ #11 的语义输入已定；批次 A 已闭合 #8/#9/#10（`e287eba` / `c39d206`）。

## 范围（本次实施）

| 项 | 内容 | 状态 |
|---|---|---|
| #12 | `test_adr_metadata.py` 必备章断言扩至 `## 后果 / 代价` | 可实施 |
| #11 | 新增「`Status` ↔ 下游权威引用一致性」判据 | 可实施（G2 已裁决，口径见 §2） |
| #7 | `ADR-design-001` 偏离表收缩（G4 批 1） | **已实施**：落点裁决 `d2d83ef`；10 行受管 D 迁入机制文档 + 行宽守卫（见 §5） |

## 1. 模块边界

| 文件 | 职责 |
|---|---|
| `compiler/tests/test_adr_metadata.py`（**唯一改动文件**） | 既有 ADR 元数据守卫：补 `## 后果 / 代价` 必备章；新增 #11 判据 + 纯函数辅助 + 反例自检 |

**不改**：`docs/adr/**`（除 #7 后续批次）、`docs/architecture/**`、任何生产代码、`compiler/tests/test_predicate_source.py`（#7 同批才动）。

## 2. #11 的口径（intent → 可机检）

| 维度 | 定案 |
|---|---|
| 触发短语（白名单） | `权威定义` / `权威真源` / `唯一权威` / `权威归属` / `以…为准`（regex `以[^\n。]{0,24}为准`） |
| 刻意**不收** | `唯一通道`（`docs/research/README.md` §2 讲 research→决策的转写通道）、`唯一真源`（本仓多指机制文档 `docs/architecture/**`）—— 二者都不是「把该 ADR 的内容当判定依据」⇒ 不算权威引用、不判红（与改进提案「合法中间态」条一致） |
| 关联判据 | 触发短语与 ADR id **同一行且距触发短语 ≤ 24 字符** ⇒ 才算引用（长行里别处的触发短语不误伤；纯共现不判） |
| ADR id 形态 | 只认**全名** `ADR-<family>-<nnn>`（短名 `ADR-009` 在本仓跨族有歧义：design vs knowledge，故不用） |
| `Status` 解析 | 只读元数据表 `Status` 行**首个状态 token**（`Accepted｜Proposed｜Draft｜Rejected｜Superseded｜Deprecated`），不在全文搜索 |
| 判红条件 | `Status` token == `Draft` **且**命中权威引用 |
| 合法中间态 | `Proposed` 被引**不判红**（objective §9.1 容错口径）；`Accepted` 被引正常 |
| 扫描范围 | `docs/**/*.md`（含 `docs/adr` 他篇、`docs/architecture`、`docs/research/README.md` 导航层）；排除被引 ADR 自身文件 |
| 空集防护 | 断言全库至少 1 条权威引用命中（防恒绿/退化） |

**2026-12-25 实测（口径校验）**：19 篇 ADR 中 `Draft` = `ADR-knowledge-002..005`，此口径下命中 **0**；`Accepted` 的 `ADR-design-009` 命中 2 处（`design-e2e-stage-validation.md:71` / `:109` 的「权威定义」），扫描集非空。⇒ 判据落地当天全绿，且非恒真。

## 3. #12 的口径

- 必备章第 5 项 = `^##\s+后果\s*/\s*代价`（19/19 篇现有写法均为 `## 后果 / 代价`；2026-12-25 实测）。
- 把既有 4 项判定与第 5 项抽成**纯函数** `_missing_required_sections(text)`（不读盘）⇒ 真实仓库断言与合成反例共用同一判据（不写两份）。

## 4. 风险与代价

- **窗口口径误伤**：24 字符窗若过窄会漏（如「权威见 XXX 的 … 是 `ADR-x`」跨句），过宽会误伤长行共现。取 24 且只认全名 id；实测语料 0 误报。若未来真出现 Draft 命中 ⇒ 属「要么转正、要么改述引用」的裁决问题，交回而不是就地改词。
- **Short-id 未覆盖**：`ADR-009` 这类短名引用不在本判据内（跨族有歧义 ⇒ 宁漏不误）；如需覆盖另立判据（scope 外）。
- **#7 未做**：`adr-governance-debt` 的 AC 中「偏离表收缩」那条在本 change 未完成 ⇒ 不得宣称 change 完成/归档；待 architect 钉死落点后另批次。

## 5. #7 迁移记录（G4 批 1；architect 落点裁决 `d2d83ef`）

- **落点裁决**：`.rddf/reviews/ADR-design-001-d-table-split-ruling.md`（oracle 3 轮：`REJECT` → `REJECT` → `APPROVE`；critic arch 档 `APPROVE`）。
- **受管 D 判定**：`D_ROW_RE` 匹配的 D 数据行、单行 `len(line) > 500` Unicode 字符；**受管 10 行** = D18 / D21 / D23 / D24 / D25 / D26 / D29 / D30 / D31 / D32；其余 22 行留表（原 16 候选为 UTF-8 字节口径，D27/D28/D11/D19/D10/D17 字符未超阈 ⇒ 留表）。
- **逐 D 落点（见裁决 §1.3）**：
  - `docs/architecture/design-e2e-predicates.md`：D23（§10 P9 出处注）、D24（§3 P2 出处注）、D30（§10b P10 补 I13 定位行；出处既有）；
  - `docs/architecture/design-e2e-patch-protocol.md`：D18（§4「关键约束」新增参考树回归沙箱条，`.pyc` 口径沿用上条）、D21（§3 派生细则与空 `costs`）、D25 + D26（§3 写权分类与条件化写集 / 主体准入 / `status` 与 `id` 口径）、D29 + D32（§5 写侧拒绝证据 / P-8 判据）、D31（§1/§2 既有 + §3 末尾 D31④ 校验函数落点）；
  - `docs/architecture/design-e2e-stage-validation.md`：**不作落点**（按裁决 §1.3）。
- **迁移形态**：ADR-001 10 行缩为 5 列指针行（≤500 字符、剥离行内代码后恰 6 个 `|`；保留 D 编号 / 一句偏离事实 / 细节指针 / 一句理由 / 原归属）；**合并补缺**（不整行追加、不迁历史状态、不删不重排 D 编号）；`patch-protocol` `## 1.`–`## 7.` 编号冻结（未新增/删除/重排 `##` 节）。
- **`D_TABLE` 锚点**：路径不变（`compiler/tests/test_predicate_source.py` 仍读 `ADR-design-001-e2e-flow.md`）；指针行仍以 `| D<n> |` 开头 ⇒ `D_ROW_RE` 匹配、`registered_d_numbers()` 仍为 D1–D32。
- **行宽守卫**：`compiler/tests/test_predicate_source.py` 新增纯函数 `d_row_width_violations()` 与测试 `test_d_table_rows_within_width_limit` / `test_d_row_width_guard_has_teeth`（501 红 / 500 绿 / 非 D 长元数据行不误伤 / 受检集非空）；不占 G-x 编号、不改 `predicates.md` §11 与 `implemented_guard_ids()`。
- **逐 D 条款对照表**：`.rddf/reviews/adr-governance-debt-d-table-migration.md`。

## 6. 验证（对应提案 AC）

| 命令 | 期望 |
|---|---|
| `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_predicate_source.py -q` | 32 passed（含新增行宽守卫 2 项） |
| `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_adr_metadata.py -q` | 7 passed（原 4 + 新增 3） |
| `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests -q` | 全绿 |
| `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest workflow-transformer/design/tests workflow-transformer/knowledge/tests -q` | 全绿 |
| `sha256sum -c compiler/fixtures/SHA256SUMS` | 7/7 OK |
