# knowledge-qa-e2e · tasks

> plan: `.rddf/plans/knowledge-qa-e2e.md`
> proposal: `openspec/changes/knowledge-qa-e2e/proposal.md`

## V2a 谓词反例表（定向反例：同基线图 + 一处定向变异 + 公开入口 + 精确 code + 非目标谓词不红）

| KG | 正例（绿） | 定向反例（同基线图上一处变异） | 期望 code | 非目标谓词保持绿（断言） |
|---|---|---|---|---|
| KG0 | DOC/PASSAGE/contains 一致，sha256=sha256(DOC.text UTF-8) | 把一个 PASSAGE.end +1（偏移越界/文本不一致） | `KG0_INGEST` | KG1–KG5 在该图对应阶段不因此误报（结构仍可解析处） |
| KG0 | 同上 | 同一 PASSAGE 挂两条 contains 入边 | `KG0_INGEST_AMBIGUOUS` | 不进入模型阶段；不归 KG2/KG4 |
| KG1 | answered 且 citations>=1,text非空,refusal_reason="" | answered 但 citations=[] | `KG1_CLOSURE` | KG2/KG3/KG4 对空引用不报错（空域不触发） |
| KG2 | citation.passage_id 存在且归属唯一 | passage_id 指向不存在 PASSAGE | `KG_CITATION_UNRESOLVED` | KG1 仍绿；KG3/KG4 不误报为其他码 |
| KG3 | quote 为 p.text 的精确码点子串 | quote 改一个字符（同 passage_id） | `KG_CITATION_NOT_VERBATIM` | KG2/KG4 绿 |
| KG4 | passage_id 在 C_q 内 | passage_id 指向存在但不在 C_q 的片段（quote 逐字取自该片段） | `KG_CITATION_OUT_OF_SCOPE` | KG2 绿、KG3 绿 |
| KG5 | 一题一答一入边 | 同一 QUESTION 挂两条 ANSWER/两条 answered_by | `KG5_BIJECTION` | KG1–KG4 对各答案自身仍按实际判定 |

## V2b 专属反例

| case | 构造 | 期望 | 不得误报 |
|---|---|---|---|
| KG4 专属 | p1 在 C_q，p2 不在 C_q；引用 passage_id=p2，quote 逐字取自 p2.text | 只有 KG4 红，code=`KG_CITATION_OUT_OF_SCOPE` | KG2 绿、KG3 绿 |
| 文本包含判定对抗 | quote 逐字取自候选集外文档原文，但 passage_id 指向候选集内另一片段 | KG3 红，code=`KG_CITATION_NOT_VERBATIM` | 不得因“输入文档里出现过该串”放行 |

## V10 坐标口径表

| 样本 | 期望 | 说明 |
|---|---:|---|
| CRLF 原文 + 引用保留 CRLF | 绿 | 不归一化 |
| 行尾空格保留 | 绿 | 精确码点 |
| 全角空格 vs 半角空格 | 红 KG3 | 码点不同 |
| NFC vs NFD | 红 KG3 | 码点不同 |
| 组合字符 | 按码点比较（样本钉死） | 反例覆盖 |
| emoji surrogate pair（Python str 码点） | 绿/红按实际码点钉死 | 不用 UTF-16 索引 |
| JSON `\uXXXX` 转义 | 绿 | 解析后比较 |
| 空 quote | 红 KG3 | 非空非纯空白 |
| 单字符 quote | 绿 | 合法 |
| 纯标点 quote | 绿 | 合法（非空白） |
| quote == 整个 PASSAGE.text | 绿 | 子串/全等 |
| quote 跨两个 PASSAGE | 红 KG3 | 必须拆 citations |
| 同文多处出现（同 doc） | 绿 | passage_id 消歧 |
| 两文档同文 | 绿 | passage_id/doc 归属消歧 |
| 重叠 PASSAGE / 覆盖不全 | 绿 | KG0 不要求互斥/全覆盖 |

## Tasks

- [ ] ### Task 1: Schema + failure code foundation
- [ ] ### Task 2: KG0–KG5 validator + stage subsets
- [ ] ### Task 3: Deterministic retrieval
- [ ] ### Task 4: Prompt projection (K2/K3 visibility)
- [ ] ### Task 5: Projection artifacts + hash chain + fail-closed
- [ ] ### Task 6: Knowledge domain declarative package
- [ ] ### Task 7: Register knowledge in parameterized gate table
- [ ] ### Task 8: V13 predicate-source uniqueness guard
- [ ] ### Task 9: V14 schema byte guard
- [ ] ### Task 10: Example cases + synthetic docs
- [ ] ### Task 11: Example harness (orchestrator, phases, retries)
- [ ] ### Task 12: Live runner CLI + README
- [ ] ### Task 13: V3/V6 canary & mechanical guard
- [ ] ### Task 14: V9 replay & out-of-graph reconciliation tests
- [ ] ### Task 15: Full regression + V1 diff guard
- [ ] ### Task 16: Verification report + handoff
