# knowledge-qa-e2e · design

> 关联：`openspec/changes/knowledge-qa-e2e/proposal.md` / `.rddf/plans/knowledge-qa-e2e.md`
> 依据（只引编号/章节，不复制判定式）：`ADR-knowledge-001` AC1–AC6；`ADR-compiler-002` 决策四/五 + AC3/AC5；`docs/architecture/knowledge-e2e-{predicates,patch-protocol,stage-validation,projections}.md`。

## 1. 目标与边界

- 交付 knowledge 第二域的可运行证据链：确定性摄取/检索/校验/投影 + 模型只产答案+引用 + 可分类失败 + 可复算证据。
- 边界（硬）：不改 `compiler/kernel/**`、`workflow-transformer/design/**`、`compiler/domains/design/**`；不把 knowledge 提升为 go-live（manifest draft，门禁 N/A）；不加 embedding/向量库/第三方检索依赖；不新增跨文档单答案禁止（O4 未裁决）。

## 2. 实现形状

### 2.1 `workflow-transformer/knowledge/`（唯一实现）

- `schema/graph.schema.json`：唯一权威 schema（节点 DOC/PASSAGE/QUESTION/ANSWER；边 contains/answered_by；ANSWER.citations 两键；status 枚举；refusal_reason 必填；documents_digest 必填）。
- `failure_codes.py`：冻结机码表（KG0_INGEST/KG0_INGEST_AMBIGUOUS/KG1_CLOSURE/KG_CITATION_UNRESOLVED/KG_CITATION_NOT_VERBATIM/KG_CITATION_OUT_OF_SCOPE/KG5_BIJECTION/SCHEMA/REF_INTEGRITY）；未登记 section 抛 `ValueError`（fail-closed）。不复用 design 的“未登记跳过”。
- `failure_items.py`：从 `Report` 产四键 item（code/target/field/reason 全非空）；L2 默认；无靶向按规则；不静默放行未登记段。
- `validate.py`：`Report` 同形（items+details）；`validate_graph(graph)` 全量 KG0–KG5(全图) + 结构/schema/引用完整性；`validate_stage(graph, stage, *, question_id=None)` 子集：
  - S0: KG0 only
  - S1: KG0 + candidates id 存在性（不跑 KG1–KG5）
  - S2: KG1,KG2,KG3,KG4,KG5(single-q scope)（不跑 KG5 全图）
  - S3: KG0,KG1,KG2,KG3,KG4,KG5(whole-graph)
  KG0 含 DOC.sha256==sha256(DOC.text UTF-8 bytes)、PASSAGE 区间/文本一致、contains 归属唯一（多入边 => KG0_INGEST_AMBIGUOUS）；KG2/KG4 分码；KG3 精确码点子串且非空非纯空白；KG5 scope 参数化。
- `retrieval.py`：确定性切片（固定规则，按文档顺序+固定窗口/段落规则实现为纯函数）+ 稳定排序 + 显式 tie-break（doc_id, start, end, passage_id）；无分数语义；无第三方依赖；输出 PASSAGE 节点与 QUESTION.candidates 冻结列表。
- `prompt_projection.py`：`project_role_scope(graph, question_id)` 返回 K2 输入（仅 q.text + `C_q` 中 PASSAGE 的必要字段/原文片段）；`filter_failure_items(items, *, visible_targets, written_fields)` 镜像 design 两层可见性语义；`build_retry_feedback(...)` 生成四键 K3 块。
- `project.py`：`resolve_clock`（clock arg > PROJECT_CLOCK env > MISSING_CLOCK）；`canon/h`；产物 `answers.json`、`grounding-report.json`、`qa-index.json`、`台账-问答.md`；逐题 hash chain（graph_hash -> answers.inputs[].hash -> grounding-report.inputs[].hash -> 台账.inputs[].hash -> qa-index.inputs[].hash）；qa-index 含 documents_digest；projection fail-closed 抛 `ProjectionError`（缺 citations/refusal_reason/start/end/非法状态）；grounding-report 含 per-question 候选集、已用引用、差集（审计）与失败码分布。

### 2.2 `compiler/domains/knowledge/`（纯数据，4 项）

- `role_read_allowlist.json`：`read_scopes.answerer` 仅声明候选集+题干所需类型/字段（收窄表达 C_q）；带 `_meta`。
- `role_write_allowlist.json`：`roles.answerer` = `{stage:"S2_ANSWER", node_types:["ANSWER"], fields:[...], edges:["answered_by"]}`；无 `conditional_grants` / `kernel_only_fields`。
- `protected_root_fields.json`：列 DOC.text/title/sha256、PASSAGE.*、QUESTION.text/candidates、contains 边保护项（reason+enforced_by）。
- `prompts/manifest.json` + `prompts/templates/{role,task}.md` + `prompts/versions.lock.json`：schema `prompt-domain-manifest-v1` / `prompt-domain-lock-v1`；scenario draft/version 1；content_hash 由 kernel `compute_content_hash` 计算。

### 2.3 `examples/knowledge-e2e/`

- `cases/{doc-single,doc-multi,doc-unanswerable}/case.json`：合成夹具（问题、期望路径、分类）。
- `docs/*.txt`：合成文档（UTF-8，含可控坐标样本；不含真实用户数据）。
- `harness.py`：编排 S0–S3；S0 建 DOC/PASSAGE/contains + KG0；S1 建 QUESTION+candidates（冻结）；S2 按题调用模型（llm-api），阶段契约=恰好1 ANSWER + 1 answered_by from q；重试<=2（同题，K3 四键）；S3 全量 KG0–KG5；证据目录写 `graph.json/events.jsonl/raw/input_snapshot.json/run.json/artifacts/*/台账-问答.md/qa-index.json`；`run.json.environment.clock` 记录 PROJECT_CLOCK；失败分类非空，保留 failure-code 分布；config/internal error 不进模型阶段/不耗预算。
- `run_live.py`：CLI（--list/--case/--all/--promote-evidence）；缺凭据 fail（exit 2），不 skip。
- `README.md`：运行方式、凭据、三类重放边界（不声称答案正确/逐字节除录像重放）、证据提升。

## 3. 关键判据落点

- V1：仅改 allowlist 路径 + 新增三目录；用 tracked/untracked diff 守卫测试/命令。
- V2a–V2c/V10/V11：knowledge 单测中固定 fixture 表（同基线图+一处定向变异）；公开入口 `validate_graph`/`validate_stage`。
- V3：写集/受保护字段契约测试 + harness canary（模型输出含 DOC/PASSAGE/QUESTION/contains => 拒绝）。
- V4a/V4b：harness 测试构造模型桩返回错误摘录/持续错误/摄取缺陷；断言 K3 四键、attempt 递增、budget/session 计数、classification。
- V5：可判形态断言 + 盲区登记测试/文档检查（不写“证明拒答正确”）。
- V6：AST+词表守卫（`workflow-transformer/knowledge/**`, `examples/knowledge-e2e/harness.py`）禁止语义支持/拒答恰当代理指标；反向自检。
- V7：`DOMAIN_TABLE` 加 knowledge 仅 manifest；`domain_matrix` 全 N/A；active gate violation；既有 hardcoded-domain 测试保持绿。
- V8：project 单测复算 hash chain、stale、fail-closed、字段透传。
- V9：project/harness 测试覆盖 input_snapshot 对账、三类重放边界。
- V12：domain contract 测试（4 项集合、无 design 专属键、load_runtime_manifest、lockfile HEAD 基线）。
- V13：predicate-source 守卫（docs 无副本、反向自检、真源非空；impl 编号集合==真源总表；不扫代码）。
- V14：`compiler/fixtures/SHA256SUMS` 追加 knowledge schema 原件哈希；README 更新；反向测试。
- V15：全套回归计数>=基线且无新增 skip；live 缺凭据 fail。

## 4. 风险与处置

- **schema 守卫改动会触碰 `compiler/fixtures/SHA256SUMS`**：只追加 knowledge schema 行，不改既有 6 行顺序/值；同步更新 `compiler/fixtures/README.md` 来源说明。
- **gate registry 现有测试对白名单域名硬编码**：需同步扩展“已登记域集合”断言以纳入 knowledge（否则注册行导致测试红）。
- **harness 真实 LLM 路径不可 CI**：离线测试用桩后端/纯函数；live CLI 明确 fail-not-skip。
- **坐标/Unicode 细节**：所有比较基于 Python Unicode codepoint（`str` index/slice），不做 normalize。

## 5. Architect-owned deferral（本 change 不实施）

> `docs/adr/**`、`docs/architecture/**` 在 arch_paths 下，builder 不编辑。以下事项在本 change 记录并交接。

| 事项 | 责任人 | 落点 | 原因 | 状态 |
|---|---|---|---|---|
| ADR-knowledge-001 “关联 change / AC 编号映射”回填 | architect | `docs/adr/ADR-knowledge-001-deterministic-grounding.md` 元数据区 | ADR 在 arch_paths；本 change 实现完成后补 `knowledge-qa-e2e` AC->V* 映射 | **已闭合**（BASE `50a04f4` 已含第 12–13 行映射） |
| ADR-compiler-002 “关联 change / AC 编号映射”回填 | architect | `docs/adr/ADR-compiler-002-domain-parametrized-golive-gate.md` 元数据区 | 同上（涉及 AC3/AC5） | **已闭合**（BASE `50a04f4` 已含第 12–13 行映射） |
| 真源 §12 补 KG4 专属反例文字（V2b 要求） | architect | `docs/architecture/knowledge-e2e-predicates.md` §12 | 真源在 arch_paths；V2b 实现/测试会落地反例并在 reviews 记录“真源文字待 architect 回填” | **已闭合**（architect 提交 `545e943`，oracle+critic APPROVE；经 `4f502c0` 合入本分支） |

验收报告需显式记录上述 deferral（不是静默缺口）。
