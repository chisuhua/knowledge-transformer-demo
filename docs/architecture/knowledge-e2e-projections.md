# knowledge E2E · 投影、哈希链与重放

> 配套决策：`docs/adr/ADR-knowledge-001-deterministic-grounding.md`
> 谓词真源：`docs/architecture/knowledge-e2e-predicates.md`
> 阶段口径：`docs/architecture/knowledge-e2e-stage-validation.md`
> 通用规则（哈希链口径、时钟裁决、三类重放、artifact 投影器硬约束）：`docs/architecture/design-e2e-projections.md` —— 本文**只写 knowledge 域的差异与增量**，通用条款一律指针引用。

## 1. 事实源与产物

唯一事实源：`graph.json`。一切产物都是它的投影，**永不回写图**。

| 产物 | 去向 | 说明 |
|---|---|---|
| 追溯图 | `examples/knowledge-e2e/runs/<run_id>/graph.json` | 事实源本体；入 run 目录 ⇒ 投影产物自然隔离在该目录 |
| 答案集 | `.../artifacts/answers.json` | 逐题：问题、状态、回答文本、拒答理由、引用（含片段定位信息） |
| 接地报告 | `.../artifacts/grounding-report.json` | 逐题逐谓词判定结果 + 失败码分布（审计用） |
| 用户台账 | `.../台账-问答.md` | 面向用户的一问一答 + 引用清单 + 拒答标注（**唯一面向人的产物**） |
| 知识索引 | `.../qa-index.json` | 文档 → 片段索引 + 片段在原文中的区间 + `documents_digest`。**下游消费者的交接物** |
| 运行台账 | `.../events.jsonl`、`.../raw/` | 重放唯一输入源；目录整体 gitignore |
| 输入快照 | `.../input_snapshot.json` | **原始文档字节 + 问题原文**的快照（重放可复现的前提） |
| 只读输入 | `examples/knowledge-e2e/docs/`（夹具文档）、`examples/knowledge-e2e/cases/`（用例） | 入 git；⚠️ **合成数据**，非真实用户文档 |
| **权威 schema 原件** | `workflow-transformer/knowledge/schema/graph.schema.json` | 入 git，受**同一份** SHA-256 字节守卫覆盖；**禁止复制副本**到示例目录（理由见 `ADR-design-011` AC3：副本会让守卫只覆盖副本） |

⚠️ **`qa-index.json` 不是 design 域的 `handoff.json`**：后者是「设计交接给实施计划」的结构化交接物，前者是「文档集合索引，供下游引用回溯与二次检索」。两者语义不同，**不得**把 design 的 `handoff.json` 语义套用到 knowledge 域。

## 2. 哈希链

```
graph_hash → answers.json.inputs[].hash → grounding-report.json.inputs[].hash
           → 台账-问答.md.inputs[].hash → qa-index.json.inputs[].hash
```

规则沿用 `design-e2e-projections.md` §2（每份产物头部写 `graph_hash`，投影器复算，不一致即报「手改漂移」；上游变化 ⇒ 下游整条标 `stale`；只重算受影响子图）。knowledge 域的**差异**：

- 本域的产物是**逐题**的 ⇒ 哈希链以**题**为粒度：`answers.json` 内每个题条目带自己的 `inputs[].hash`（= 该题相关子图的内容哈希），而非整图一个哈希。理由：整图哈希无法回答「这一题的答案是否与其引用同步」。
- `qa-index.json` 的哈希覆盖 `documents_digest`（域契约 §3.5）= 图内 `DOC.id` + `DOC.sha256` 的规范哈希。⚠️ **文档字节变更不会自动让索引变 `stale`**：若变更后**未重摄取**，图未变 ⇒ 哈希未变。⇒ 检测点是**图外对账**（`input_snapshot.json` 的原始字节哈希 vs 图内 `DOC.sha256`，见 `knowledge-e2e-stage-validation.md` §3.5），不是哈希链本身。

## 3. `created_at` 与纯函数的冲突（沿用既有裁决，本文不重开）

通用裁决见 `design-e2e-projections.md` §3 与 `ADR-design-003` §4：**固定时钟 + 强制注入**（注入名 `PROJECT_CLOCK`，run 级载体为 `events.jsonl` 的 `run_clock` 事件）；代码路径**不得回退**挂钟；既无注入又无 `run_clock` 记录 ⇒ 直接失败。

knowledge 域**沿用** `ADR-design-004` 的裁决（2026-12-21）：规范形式 `YYYY-MM-DDTHH:MM:SSZ`；`resolve_clock()` 归一（注入值）/ `is_canonical_clock()` 严格校验（`run_clock` 写入/恢复/产物检查）；`created_at` 移出内容哈希域（`h` 剔顶层 `created_at`，字段仍在 artifact）；knowledge 域纳入同一规范化/哈希规则。其 `run_clock` 载体偏离（§3.1）已由 change `knowledge-run-clock-wiring` 消除（2026-12-28），不影响本域时钟规范化口径（无 `run_clock` 旧台账的恢复边界见 §3.1）。knowledge 域同规范时钟下可声称「同图重放逐字节一致」（旧 run 边界同 `ADR-design-004`）。

### 3.1 偏离登记（已消除：knowledge 域已接线 `run_clock`，2026-12-28）

| 项 | 结论 |
|---|---|
| 通用口径要求 | run 级时钟载体 = `events.jsonl` 的 `run_clock` 事件（`design-e2e-patch-protocol.md` §4） |
| 现状内核事实 | `compiler/kernel/ledger.py` 的 `EVENT_NAMES` 自 `design-created-at-normalization`（2026-12-22）起**已含** `run_clock`；design 域 runner 已写/恢复 `run_clock`（`compiler/kernel/runner.py`） |
| **本域实际口径（2026-12-28 起）** | `examples/knowledge-e2e/harness.py` 的 `run_case` 在 `events.jsonl` **首行**写恰一条 `run_clock`（`Ledger.append` envelope：`{"run_id","event":"run_clock","payload":{"clock","source":"injected"}}`）；AC-1 所列六类终止路径均含（其余 `_finalize` 分支亦含）；`clock_from_events()` 仅凭 `events.jsonl` 恢复规范时钟串，`resolve_clock(..., restored=...)` 委托 `kg_project.resolve_clock` |
| **录像重放校验** | `replay_recording` 对含 `run_clock` 的台账校验（恰一条 / canonical / `run_id` 匹配 / 若存在带 `clock` 的 `run_finished` 则须一致），旧 run（无 `run_clock`）保持可重放（legacy，不恢复时钟） |
| **兼容** | `run.json.environment.clock` 与 `run_finished.clock` **保留**；（`environment` 为 `None` 或含 `clock` 时）三载体同值：`run_clock.payload.clock == run.json.environment.clock == run_finished.clock`；`PROJECT_CLOCK` 注入仍为 `run_case` 的时钟来源（无 env ⇒ fail-closed，`MISSING_CLOCK`） |
| 历史偏离（已消除） | 2026-12-22 `design-created-at-normalization` 按 AC7 保持本域 `run_clock` 载体偏离另案；此前本域以 `PROJECT_CLOCK` 注入 + `run.json.environment.clock` 记录时钟，「仅凭 `events.jsonl` 重放」须并读 `run.json` ⇒ 与 design 域载体不同。2026-12-28 change `knowledge-run-clock-wiring`（impl `fc4220a`，verify `.rddf/reviews/knowledge-run-clock-wiring-verify.md` 8/8 AC pass，归档 `openspec/changes/archive/2026-12-28-knowledge-run-clock-wiring/`）已接线 ⇒ 偏离消除 |

⚠️ 2026-12-28 时点注：原偏离登记「knowledge 域不写 `run_clock` 台账事件 / 须另立 change 实施」已由 change `knowledge-run-clock-wiring` 消除；`EVENT_NAMES` 的内核支持仍来自 `design-created-at-normalization`（ADR-design-004 决策 7），本 change 未改 `compiler/kernel/**`。

⚠️ `ADR-knowledge-001` 中「`EVENT_NAMES` 不含 `run_clock`」的表述为其切片落地前的**历史前提**（该 ADR 冻结的是该切片的 kernel diff，不禁止后续独立 change）；其 ADR 文本已在 2026-12-28 时点注中同步（见 `docs/adr/ADR-knowledge-001-deterministic-grounding.md` §已知限制「偏离登记（内核接缝）」）。

## 4. 三种重放，分别验收

| 重放类型 | 依赖 | 可承诺 |
|---|---|---|
| artifact 投影重放 | 同一 `graph.json` | 同图 + 同一规范时钟串 ⇒ 逐字节一致；不同规范时钟仅 `created_at` 字段不同（`ADR-design-004`） |
| 录像重放 | `events.jsonl`（含完整 ops）+ `raw/` | 无 LLM，确定性重放 patch；结果逐字节一致（不含 `created_at` 派生字段） |
| live 重跑 | 重新调用模型 | **不承诺**逐字节；仅比对**谓词全量判定结果**与结构 |

⚠️ **live 重跑的判别力有限**：若两次 live 重跑**都收敛**，则「谓词判定结果一致」只是「两次都过了同一组谓词」，**不能**区分「模型稳定地答对」与「模型稳定地答错但没触发任何谓词」（典型：两次都误拒 ⇒ 全部谓词全绿 ⇒ 结果一致）。⇒ live 重跑的一致性结论**不得**表述为「答案正确」。

⚠️ 本域的 live 重跑比对项与 design 域不同：design 比对「产物内容来自模型 patch」，knowledge 比对「**KG0–KG5 全量判定结果一致**」（逐条列名，不比区间）。**理由**：接地性是本域的判据面；产物字节会随投影器演化而变，谓词判定结果才是稳定契约。

⚠️ 把三类重放混为一谈是最常见的验收造假（通用文档同此告诫，本文不重复论证）。

## 5. 投影器的硬约束

沿用 `design-e2e-projections.md` §5，并追加本域特有的三条：

1. **投影前必须先过校验**，否则是 fail-open（终态 KG0–KG5 全绿是投影的前置）。
2. **产物是投影，永不回写事实源**。
3. **下游程序不读 Markdown**，读结构化投影（`artifacts/*.json`、`qa-index.json`）；台账 Markdown 只面向人。
4. **不得用默认值兜底缺失字段**（本域具体化）：`ANSWER.citations[]` 缺失 ⇒ **不得**补空数组；`refusal_reason` 违反 schema（缺失 / 该空时非空 / 该非空时为空）⇒ **不得**补「未说明」或空串；`PASSAGE.start` / `PASSAGE.end` 缺失 ⇒ **不得**补 `0`。缺失即**投影失败**，交回角色补齐。
   - ⚠️ `refusal_reason` 在本域是 **schema 必填**（域契约 §3.4）⇒ 它的「缺失」是 **schema 层失败**，不是投影层的兜底场景。
   - ⚠️ 这条直接对应 design 域踩过的坑（`project.py` 读 `note` 兜底 `how`、缺评补 `neutral`、推荐取首个存活候选）：兜底会把「模型没产出」变成「看起来合法」⇒ 接地性判定名存实亡。

## 6. 接缝消费者矩阵（字段级传输契约）

「上游最有用字段是否下发」不能只靠 AC 提及，必须有确定的数据流：

| 上游字段 | 必须到达 | 投影载体 | 断言方式 |
|---|---|---|---|
| `ANSWER.citations[].quote` | 用户（台账）、下游（经 `passage_id` 在 `qa-index.json` 回溯到原文区间） | 台账「引用」列 + `answers.json` citations[] | 唯一哨兵逐跳断言；台账缺该列即失败 |
| `ANSWER.citations[].passage_id` | 下游回溯（摘录 → 片段 → 原文区间） | `answers.json` + `qa-index.json` passages[] | 逐字段透传；`passage_id` 必须能在 `qa-index.json` 找到 |
| `PASSAGE.start` / `PASSAGE.end` | 下游定位（摘录在原文中的确切位置） | `qa-index.json` passages[].`start` / passages[].`end` | 哨兵断言原值透传（**不得**用 0 或缺省值代替）；并断言 `passage.text == doc.text[start:end]` |
| `ANSWER.refusal_reason` | 用户（拒答必须说明理由，否则无法判断是「确实没有」还是「模型偷懒」） | 台账「拒答理由」列 | `unanswerable` 时**非空**；`answered` 时**为空串**。该字段 schema 必填 ⇒ 缺失是 **schema 红**，不是投影层兜底场景 |
| `QUESTION.candidates` | 审计（模型当时**有权看到**什么） | `grounding-report.json` per-question `candidates` | 集合相等断言（与图内 `QUESTION.candidates` 逐项相等）。⚠️ 该断言只证明**产物自洽**；「发给模型的 K2 内容确实 ⊆ 候选集」须由**示例层 canary 断言**独立证明（见域契约 §4.2） |
| `DOC.sha256` / `documents_digest` | 陈旧检测（文档变了 ⇒ 旧引用失效） | `qa-index.json` | 逐字段透传；与 `input_snapshot.json` 的**原始字节哈希**对账（图外对账点，见 `knowledge-e2e-stage-validation.md` §3.5） |

**硬规则**：投影器**不得**用默认值替代缺失字段（如上）；缺失即投影失败，交回角色补齐。这是 fail-closed 在投影侧的落点。

## 7. 证据提升（示例层）

与 design-e2e 示例同形（`harness.promote_evidence`）：显式动作，**默认不自动写入**；提升内容 = `run.json` / `events.jsonl` / `graph.json` / `artifacts/` / `台账-问答.md` / `qa-index.json` / `grounding-report.json`；原始 `raw/` 本体留在 run 目录，证据只记其 `sha256` 与大小。

**证据字段口径（live；run + evidence 并读）**：

- `run.json.environment`：live 运行写固定 8 字段指纹（`backend` / `backend_source` / `provider` / `model` / `endpoint` / `timeout_s` / `python` / `clock`），**不含 `api_key`**；`started_at` / `finished_at` 记录运行起止（UTC）。离线调用缺省 `environment` 仍只含 `clock`。
- `events.jsonl` 的 `s2_attempt`（live）：带 `prompt_hash`、`raw_hash`（raw 缺席时为 `null`）、`llm_duration_ms`、`prompt_ref`（`scenario_id` / `version` / `content_hash`，与 `compiler/domains/knowledge/prompts/manifest.json` 一致）；成功、`patch_invalid`、`backend_error` 三条路径均保留已有字段，失败路径另带 `error`。
- `raw/` 本体留在 run 目录：每次 live 调用先落盘 `raw/llm-<qid>-a<n>.prompt.txt`、再落盘 `raw/llm-<qid>-a<n>.txt`，然后才解析 JSON（`backend_error` 时 prompt 必已落盘、raw 缺席；`patch_invalid` 两者都有）；不覆盖 `<doc_id>.txt`，录像重放不受影响。
- `evidence/<run_id>/raw_manifest.json`：统一 `schema="raw-manifest-v1"`，条目 `{name, sha256, size}` 按 `name` 排序；sha256/size 可与 run 目录 raw 文件复算对账（raw 本体不复制进 evidence）。旧 `knowledge-evidence-raw-manifest-v1` 证据保持可读（不迁移）。
- 同源说明：design 示例的 `run.json.raw_files` 保留为 **deprecated** 兼容字段（与 `raw_manifest.json` 同源）；新消费者请读 `raw_manifest.json`。
- **run + evidence 并读**：run 目录看 `raw/` 本体与 `events.jsonl`，evidence 目录看 `run.json` / `events.jsonl` / `raw_manifest.json` 与产物；两者并读才可复算 prompt/raw 哈希与证据清单。

⚠️ **本域证据的特殊要求**：接地性判定的可复算性依赖**输入文档字节**。⇒ 证据目录必须包含 `input_snapshot.json`（或其内容哈希 + 与 `qa-index.json` 的 `documents_digest` 对账入口），否则第三方拿到证据**无法复算 KG0–KG5**（切片偏移失配 ⇒ 全盘不可判）。

⚠️ **与 design 域的差异不在「有无快照」**：design 域**同样**有输入快照载体（`compiler/runs/<run_id>/input_snapshot.json`，见 `ADR-design-011` §3 与 AC3）。差异在于**粒度**：design 的输入是「一句话需求」（快照≈图），knowledge 的输入是**多份文档 + 多个问题**（快照与图是两份不同的东西：快照=原始字节，图=归一化后的切片结构）⇒ knowledge 的证据**必须**带快照，否则坐标空间不可重建。

## 8. 已知缺口（投影侧，须在实施中显式处理）

| 缺口 | 影响 | 处置 |
|---|---|---|
| 拒答文本不受接地约束 | 台账上的拒答理由可能含无据内容 | 显式盲区（真源 §10）；台账**不得**把拒答渲染成「已核实」的语气 |
| 候选集与最终引用的差集未进产物 | 无法从产物看出「模型没用的召回片段」 | 落地时把差集写入 `grounding-report.json`（审计用），不得进台账（噪声） |
| `qa-index.json` 无消费者 | 索引投影出来无人用 ⇒ 形同自娱 | 切片 2 明确：索引是**为下游预留的交接面**，其**验收判据是结构与哈希一致**，不是「已被消费」 |
| 证据不含输入字节则 KG0 不可复算 | 第三方无法独立复算接地性 | §7 已要求（**必须**项，不是可选项） |
