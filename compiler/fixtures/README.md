# compiler/fixtures/ · 只读输入图 + 字节守卫基线

> 配套决策：`docs/adr/ADR-design-011-project-layout.md` §5（哈希语义拆分）

## 本目录装什么

- **只读输入图** `compiler/fixtures/<case>/graph.json`（当前为空）；
- **`SHA256SUMS`**：静态字节守卫基线，**条目一律相对仓库根**。

## `SHA256SUMS` 必须覆盖的三类来源（缺一则守卫平凡满足）

| # | 来源 | 路径 |
|---|---|---|
| 1 | 五份**域内**夹具 | `workflow-transformer/design/{sample,case,case2,case3,case4}/graph.json` |
| 2 | **权威 schema 原件** | `workflow-transformer/design/schema/graph.schema.json`（**禁止**复制副本进本目录——副本会让守卫只覆盖副本、权威文件改了不红） |
| 3 | knowledge 域 schema 原件 | `workflow-transformer/knowledge/schema/graph.schema.json`（同样禁止副本；V14 显式登记） |
| 4 | 本目录自有输入 | `compiler/fixtures/**`（当前 0 条） |

## 状态

**基线尚不存在** —— `compiler/` 目录在本仓库此前并不存在 ⇒ 无基线可比。
首个建立者是 change **`design-adr012-data-ownership`**（该 change 首次建立本清单，见其提案 D6）。
在此之前，任何「五份夹具受字节守卫」的说法都**不成立**（glob 匹配为空会平凡满足）。

## 纪律

- 清单**不含自身**（否则永远无法自洽）⇒ 校验时必须显式排除本文件；
- 哈希必须由**同一提交的 git blob** 复算，**不得**读工作树；
- 「0 条是合法值，但**不得**用 glob 在检查时现算」。
