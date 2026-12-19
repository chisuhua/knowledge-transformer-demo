# knowledge-qa-e2e · 实施计划（TDD 5 步）

> 配套：`openspec/changes/knowledge-qa-e2e/{proposal,design,tasks}.md`
> 范围纪律：只新增 `workflow-transformer/knowledge/`、`compiler/domains/knowledge/`、`examples/knowledge-e2e/`；仅允许改 `compiler/tests/**`、`compiler/fixtures/{README.md,SHA256SUMS}`、`README.md`（§3）。**禁止**改 `compiler/kernel/**`、`workflow-transformer/design/**`、`compiler/domains/design/**`、`docs/adr/**`、`docs/architecture/**`（架构文档由 architect 维护；本 change 在 design.md 记录 deferral）。

## 步 1 · 写失败的测试（红）

- 先落地会红的守卫/契约测试（V7/V12/V13/V14 的测试骨架、knowledge 包契约、registry 行缺失检测、schema 字节守卫反向测试）。
- 为 knowledge 域核心模块写单测（KG0–KG5 正/反例、坐标口径、failure code 冻结、projection fail-closed、retrieval 确定性、prompt_projection 可见性）。
- 运行目标测试确认红在预期断言（ImportError / 缺文件 / 未登记 / 行为不符），记录红点。

## 步 2 · 写最小实现（绿）

- 按任务顺序最小落地：schema + validate + failure_codes/items + retrieval + project + prompt_projection + domain package + example + guards/registry。
- 每完成一个簇跑对应单测转绿，不跨簇堆积。

## 步 3 · 回归

- `python3 -m unittest discover -s workflow-transformer/knowledge/tests -v`
- `python3 -m unittest discover -s compiler/tests`
- `python3 -m unittest discover -s workflow-transformer/design/tests`
- `python3 -m unittest discover -s workflow-transformer/plan/tests`
- `python3 -m unittest discover -s workflow-transformer/exec/tests`
- `sha256sum -c compiler/fixtures/SHA256SUMS`
- V1 差分守卫（tracked + untracked）

## 步 4 · 提交

- 只暂存本 change 相关文件（分批 add，commit 单独调用，workdir 指向 worktree）。
- 提交信息不带 emoji。

## 步 5 · 验收

- 对照 V1–V15 逐条取证，写 `.rddf/reviews/knowledge-qa-e2e-verify.md`（含判据来源/证据/遗留清扫/已用轮次）。
- 回填 tasks.md checkbox。

---
## 步 1 · 写失败的测试（红）

**Files:**
- Create: `workflow-transformer/knowledge/tests/__init__.py`
- Create: `workflow-transformer/knowledge/tests/test_validate.py`
- Create: `workflow-transformer/knowledge/tests/test_failure_codes.py`
- Create: `workflow-transformer/knowledge/tests/test_retrieval.py`
- Create: `workflow-transformer/knowledge/tests/test_project.py`
- Create: `workflow-transformer/knowledge/tests/test_prompt_projection.py`
- Create: `compiler/tests/test_knowledge_domain_contract.py`
- Create: `compiler/tests/test_knowledge_predicate_source.py`
- Create: `compiler/tests/test_knowledge_schema_guard.py`
- Modify: `compiler/tests/test_domain_gate_registry.py`
- Modify: `compiler/tests/test_prompt_rollout_gate.py`
- Modify: `compiler/tests/test_data_ownership.py` (only if needed for knowledge schema ownership; prefer no-touch unless V1 requires)

- **1a** 写 `workflow-transformer/knowledge/tests/test_validate.py`：覆盖 KG0–KG5 正例 + V2a/V2b/V2c 定向反例（同基线图 + 一处定向变异、公开入口 `validate_graph`/`validate_stage`、精确 code、非目标谓词集合不变）；含 V10 坐标口径红/绿矩阵用例（CRLF/尾随空格/全半角空格/NFC-NFD/组合字符/emoji/JSON转义/空摘录/单字符摘录/全文摘录/跨片段摘录/同文多处/两文同文/重叠覆盖不全）；含 KG5 单题/全图 scope 误跑用例（V11）。
- **1b** 写 `test_failure_codes.py`：冻结码表、未登记 section 抛 `ValueError`（fail-closed）、code ASCII 稳定。
- **1c** 写 `test_retrieval.py`：固定切片策略、稳定排序、显式 tie-break、无分数语义、零第三方依赖（仅 stdlib）。
- **1d** 写 `test_project.py`：逐题哈希链、`documents_digest` 覆盖、上游变化标 stale、投影 fail-closed（缺 citations/refusal_reason/区间）、接缝消费者矩阵字段透传、图外对账输入快照要求。
- **1e** 写 `test_prompt_projection.py`：K2 候选集收窄到 `C_q`（`⊆` 断言）、K3 两层可见性过滤（visible ∪ written + hidden 守卫）、failure item 四键非空。
- **1f** 写 `compiler/tests/test_knowledge_domain_contract.py`：V12 域包 4 项集合、无 `conditional_grants`/`kernel_only_fields`、manifest 经 `load_runtime_manifest` 校验（路径在运行时根内、domain==目录名、lockfile 等式链）、write/read/protected 字段断言（V3）、lockfile 已提交守卫（`git cat-file -e HEAD:<lock>`）。
- **1g** 写 `compiler/tests/test_knowledge_predicate_source.py`：V13 文档侧定义副本扫描（排除真源本身，含合成副本反向自检 + 真源非空断言）、实现侧 KG* 编号集合与真源总表一致；扫描范围不含代码。
- **1h** 写 `compiler/tests/test_knowledge_schema_guard.py`：V14 schema 字节守卫落点（`compiler/fixtures/SHA256SUMS` 含 `workflow-transformer/knowledge/schema/graph.schema.json`）、反向测试（示例/夹具目录出现 schema 副本则红）。
- **1i** 改 `test_domain_gate_registry.py` / `test_prompt_rollout_gate.py`：增加 knowledge 行存在性与“只登记 manifest、domain_matrix 全 N/A、active⇒violation”断言（先红：knowledge 未登记）。
- **1j** 跑红：`python3 -m unittest discover -s workflow-transformer/knowledge/tests -v`（ImportError/失败）；`python3 -m unittest compiler.tests.test_knowledge_domain_contract compiler.tests.test_knowledge_predicate_source compiler.tests.test_knowledge_schema_guard compiler.tests.test_domain_gate_registry compiler.tests.test_prompt_rollout_gate`（按新增用例红）。

## 步 2 · 写最小实现（绿）

**Files:**
- Create: `workflow-transformer/knowledge/__init__.py`
- Create: `workflow-transformer/knowledge/schema/graph.schema.json`
- Create: `workflow-transformer/knowledge/failure_codes.py`
- Create: `workflow-transformer/knowledge/failure_items.py`
- Create: `workflow-transformer/knowledge/validate.py`
- Create: `workflow-transformer/knowledge/retrieval.py`
- Create: `workflow-transformer/knowledge/project.py`
- Create: `workflow-transformer/knowledge/prompt_projection.py`
- Create: `workflow-transformer/knowledge/tests/__init__.py` (if not exists)

- **2a** 实现 `failure_codes.py`：冻结 `SECTION_CODES`（KG0摄取保真/KG1答案形态闭包/KG2引用可达/KG3引用逐字保真/KG4候选集闭包/KG5题答一一对应/Schema/引用完整性）+ `code_for_section` 未登记抛 `ValueError`；暴露 `KG0_INGEST`/`KG0_INGEST_AMBIGUOUS`/`KG1_CLOSURE`/`KG_CITATION_UNRESOLVED`/`KG_CITATION_NOT_VERBATIM`/`KG_CITATION_OUT_OF_SCOPE`/`KG5_BIJECTION`。
- **2b** 实现 `schema/graph.schema.json`：根字段 version/project/nodes/edges/documents_digest；节点 DOC/PASSAGE/QUESTION/ANSWER；边 contains/answered_by；ANSWER.citations 两键（passage_id,quote）；status 枚举；refusal_reason 必填；坐标整数约束（start>=0,end>start）；不允许额外字段按需收紧。
- **2c** 实现 `validate.py`：`Report`/结构校验/引用完整性/`validate_graph`/`validate_stage`（stage 子集：S0=KG0；S1=KG0+candidates存在性；S2=KG1,KG2,KG3,KG4,KG5(single-q)；S3=KG0,KG1,KG2,KG3,KG4,KG5(whole-graph)）；KG0 含 sha256 原文校验与归属唯一性（歧义=>KG0_INGEST_AMBIGUOUS）；KG4/KG2 分码；scope 参数显式；阶段契约违规由编排层映射 `phase_contract_missing`（validate 提供原语）。
- **2d** 实现 `failure_items.py`：`produce_failure_items(report, level="L2")` 四键规范化，未登记 section 不静默跳过为放行（与 code_for_section fail-closed 一致）；无靶向条目按规则处理。
- **2e** 实现 `retrieval.py`：确定性切片（固定规则）、稳定排序+显式 tie-break、无分数语义；输出 PASSAGE 列表与 QUESTION.candidates（冻结）；零第三方依赖。
- **2f** 实现 `prompt_projection.py`：`project_role_scope` 只投影 `q.text + C_q` 对应 PASSAGE/DOC 片段；`filter_failure_items` 两层可见性过滤（visible ∪ written + hidden 守卫），对齐 design 语义。
- **2g** 实现 `project.py`：`canon/h/resolve_clock`（PROJECT_CLOCK 注入优先；无则 `MISSING_CLOCK`）；产物 answers.json/grounding-report.json/qa-index.json/台账-问答.md；逐题 hash chain；`documents_digest` 计算；projection fail-closed（缺 citations/refusal_reason/start/end 直接 `ProjectionError`）；grounding-report 含候选集-已用引用差集（审计）与失败码分布。
- **2h** 跑 knowledge 单测簇转绿。

### Task 1: Schema + failure code foundation

**Files:**
- Create: `workflow-transformer/knowledge/__init__.py`
- Create: `workflow-transformer/knowledge/schema/graph.schema.json`
- Create: `workflow-transformer/knowledge/failure_codes.py`
- Test: `workflow-transformer/knowledge/tests/test_failure_codes.py`

- **Step 1:** 写 `test_failure_codes.py`（未登记 section 抛 ValueError、KG4/KG2 分码、码值冻结）。
- **Step 2:** 跑 `python3 -m unittest workflow-transformer.knowledge.tests.test_failure_codes -v`，确认红（模块不存在）。
- **Step 3:** 最小实现 `__init__.py` + `failure_codes.py`。
- **Step 4:** 重跑同命令，确认绿。
- **Step 5:** `git add` 这 3 个文件（分批）后不提交（留到后续批次/或本任务提交由执行时机决定）。

### Task 2: KG0–KG5 validator + stage subsets

**Files:**
- Create: `workflow-transformer/knowledge/validate.py`
- Create: `workflow-transformer/knowledge/failure_items.py`
- Test: `workflow-transformer/knowledge/tests/test_validate.py`

- **Step 1:** 写 `test_validate.py`（V2a fixture table 驱动、V2b 两条、V2c 三条、V10 坐标矩阵、V11 scope/phase-contract 原语）。
- **Step 2:** 跑 `python3 -m unittest workflow-transformer.knowledge.tests.test_validate -v`，确认红。
- **Step 3:** 实现 `validate.py` + `failure_items.py`（Report 同形、KG0–KG5、stage 子集、scope）。
- **Step 4:** 重跑转绿。
- **Step 5:** 记录反向自检（故意破坏 KG3/KG4 判定让对应反例抓住）。

### Task 3: Deterministic retrieval

**Files:**
- Create: `workflow-transformer/knowledge/retrieval.py`
- Test: `workflow-transformer/knowledge/tests/test_retrieval.py`

- **Step 1:** 写 `test_retrieval.py`（固定切片、稳定排序、tie-break、无分数字段、空文档/空白文档/0问题配置错误）。
- **Step 2:** 跑红。
- **Step 3:** 实现 `retrieval.py`（纯 stdlib）。
- **Step 4:** 跑绿。

### Task 4: Prompt projection (K2/K3 visibility)

**Files:**
- Create: `workflow-transformer/knowledge/prompt_projection.py`
- Test: `workflow-transformer/knowledge/tests/test_prompt_projection.py`

- **Step 1:** 写 `test_prompt_projection.py`（C_q 收窄、K3 hidden 守卫、四键失败项）。
- **Step 2:** 跑红。
- **Step 3:** 实现 `prompt_projection.py`。
- **Step 4:** 跑绿。

### Task 5: Projection artifacts + hash chain + fail-closed

**Files:**
- Create: `workflow-transformer/knowledge/project.py`
- Test: `workflow-transformer/knowledge/tests/test_project.py`

- **Step 1:** 写 `test_project.py`（hash chain/stale/fail-closed/接缝消费者矩阵/qa-index 非 handoff）。
- **Step 2:** 跑红。
- **Step 3:** 实现 `project.py`。
- **Step 4:** 跑绿。

### Task 6: Knowledge domain declarative package

**Files:**
- Create: `compiler/domains/knowledge/role_read_allowlist.json`
- Create: `compiler/domains/knowledge/role_write_allowlist.json`
- Create: `compiler/domains/knowledge/protected_root_fields.json`
- Create: `compiler/domains/knowledge/prompts/manifest.json`
- Create: `compiler/domains/knowledge/prompts/versions.lock.json`
- Create: `compiler/domains/knowledge/prompts/templates/role.md`
- Create: `compiler/domains/knowledge/prompts/templates/task.md`
- Test: `compiler/tests/test_knowledge_domain_contract.py`

- **Step 1:** 写契约测试（4项集合、无 design 专属键、read/write/protected 语义、manifest 走 `load_runtime_manifest`、lockfile 等式链、lockfile HEAD 基线）。
- **Step 2:** 跑红。
- **Step 3:** 最小落地 4 项数据文件（draft 场景、content_hash/sha256 真实计算）。
- **Step 4:** 跑绿。

### Task 7: Register knowledge in parameterized gate table

**Files:**
- Modify: `compiler/tests/domain_gate_registry.py`
- Modify: `compiler/tests/test_domain_gate_registry.py`
- Modify: `compiler/tests/test_prompt_rollout_gate.py`
- Test: `compiler/tests/test_domain_gate_registry.py`, `compiler/tests/test_prompt_rollout_gate.py`

- **Step 1:** 在测试中加 knowledge 行断言（只登记 manifest；`domain_matrix` 5 项 N/A 且理由含“未声明 go-live”；active⇒violation；硬编码域集合测试仍绿）。
- **Step 2:** 跑红。
- **Step 3:** 在 `DOMAIN_TABLE` 加 `knowledge` 只含 `manifest`；不加 projector/allowlist/retry_*（保持未声明 go-live）。
- **Step 4:** 跑绿。

### Task 8: V13 predicate-source uniqueness guard

**Files:**
- Create: `compiler/tests/test_knowledge_predicate_source.py`
- Test: `compiler/tests/test_knowledge_predicate_source.py`

- **Step 1:** 写守卫（真源非空、真源外无 KG* 定义副本、合成副本反向自检；实现侧编号集合与真源总表一致；扫描排除代码）。
- **Step 2:** 跑红（实现未就绪时的编号集合缺失可先以期望形态编写）。
- **Step 3:** 对齐实现导出/编号声明（仅引用不改判定式）。
- **Step 4:** 跑绿。

### Task 9: V14 schema byte guard

**Files:**
- Modify: `compiler/fixtures/SHA256SUMS`
- Modify: `compiler/fixtures/README.md`
- Create: `compiler/tests/test_knowledge_schema_guard.py`
- Test: `compiler/tests/test_knowledge_schema_guard.py`

- **Step 1:** 写守卫测试（SHA256SUMS 含 knowledge schema 原件；反向：示例/夹具目录出现 schema 副本必红）。
- **Step 2:** 跑红。
- **Step 3:** 追加 `workflow-transformer/knowledge/schema/graph.schema.json` 条目到 SHA256SUMS；更新 README 三类来源说明纳入 knowledge schema 原件（显式登记）。
- **Step 4:** `sha256sum -c compiler/fixtures/SHA256SUMS` 绿；守卫测试绿。

### Task 10: Example cases + synthetic docs

**Files:**
- Create: `examples/knowledge-e2e/docs/doc-a.txt`
- Create: `examples/knowledge-e2e/docs/doc-b.txt`
- Create: `examples/knowledge-e2e/cases/doc-single/case.json`
- Create: `examples/knowledge-e2e/cases/doc-multi/case.json`
- Create: `examples/knowledge-e2e/cases/doc-unanswerable/case.json`
- Test: `workflow-transformer/knowledge/tests/test_validate.py` (fixtures引用), `compiler/tests/test_knowledge_schema_guard.py`

- **Step 1:** 构造合成文档与 case（含可回答、跨文档、无答案/空候选场景）；case 含 question/candidates 期望结构。
- **Step 2:** 用 validate/project 单测消费 fixtures（红转绿）。
- **Step 3:** 确认不含真实用户数据。

### Task 11: Example harness (orchestrator, phases, retries)

**Files:**
- Create: `examples/knowledge-e2e/harness.py`
- Create: `examples/knowledge-e2e/prompts/manifest.json` (if needed by harness)
- Test: `workflow-transformer/knowledge/tests/test_project.py`, `workflow-transformer/knowledge/tests/test_validate.py`

- **Step 1:** 写 harness 失败路径单测/夹具断言（phase contract、预算耗尽、KG0_AMBIGUOUS internal_error、config_error）。
- **Step 2:** 跑红。
- **Step 3:** 实现 harness：S0/S1 确定性、S2 按题调用模型、S3 全量复核；K3 回喂四键；failure classification 非空；failure-code 分布保留；`PROJECT_CLOCK`+`run.json.environment.clock`；证据目录含 `input_snapshot.json`。
- **Step 4:** 跑绿。

### Task 12: Live runner CLI + README

**Files:**
- Create: `examples/knowledge-e2e/run_live.py`
- Create: `examples/knowledge-e2e/README.md`
- Modify: `README.md`

- **Step 1:** 写 README 契约（凭据缺失 fail 不 skip；三类重放边界；不声称答案正确）。
- **Step 2:** 实现 `run_live.py`（缺凭据直接 fail/exit 2；`--list/--case/--all/--promote-evidence`）。
- **Step 3:** 更新根 `README.md` §3 目录地图加入 knowledge 条目（builder 可写）。
- **Step 4:** 冒烟 `python3 examples/knowledge-e2e/run_live.py --list`。

### Task 13: V3/V6 canary & mechanical guard

**Files:**
- Modify: `compiler/tests/test_knowledge_domain_contract.py`
- Create: `workflow-transformer/knowledge/tests/test_prompt_projection.py` (补充)
- Create: `compiler/tests/test_knowledge_no_proxy_metrics.py`
- Test: `compiler/tests/test_knowledge_domain_contract.py`, `compiler/tests/test_knowledge_no_proxy_metrics.py`

- **Step 1:** 写 V3 反例（模型输出含 DOC/PASSAGE/QUESTION/contains 被拒）；V6 词表+AST 守卫（`workflow-transformer/knowledge/**` 与 `examples/knowledge-e2e/harness.py` 无语义支持/拒答恰当代理指标；反向自检）。
- **Step 2:** 跑红。
- **Step 3:** 补实现/守卫使其绿。
- **Step 4:** 跑绿。

### Task 14: V9 replay & out-of-graph reconciliation tests

**Files:**
- Modify: `workflow-transformer/knowledge/tests/test_project.py`
- Modify: `examples/knowledge-e2e/harness.py` (as needed)
- Test: `workflow-transformer/knowledge/tests/test_project.py`

- **Step 1:** 写 V9 三类重放边界测试（recording replay excl created_at；projection replay 无字节承诺；live rerun 仅 KG0–KG5 结果一致）与图外对账红测。
- **Step 2:** 跑红。
- **Step 3:** 实现/调整。
- **Step 4:** 跑绿。

### Task 15: Full regression + V1 diff guard

**Files:**
- Modify: `openspec/changes/knowledge-qa-e2e/tasks.md`
- Modify: `openspec/changes/knowledge-qa-e2e/design.md` (deferral notes)

- **Step 1:** 跑全套回归（compiler/design/plan/exec/knowledge tests + sha256sum）。
- **Step 2:** 跑 V1 diff 守卫：`git diff --name-only <BASE>...HEAD -- compiler/kernel workflow-transformer/design compiler/domains/design` 与 untracked 同路径检查为空；确认新增目录仅三处。
- **Step 3:** 记录测试计数不低于基线（compiler>=309, design>=164, plan>=21, exec>=16）。
- **Step 4:** 更新 tasks/design 证据与 deferral。

### Task 16: Verification report + handoff

**Files:**
- Create: `.rddf/reviews/knowledge-qa-e2e-verify.md` (when verification runs)
- Modify: `openspec/changes/knowledge-qa-e2e/tasks.md`

- **Step 1:** 逐条 V1–V15 取证（命令+输出摘要）。
- **Step 2:** 记录遗留清扫（TODO/skip/mock/debug/临时分支）。
- **Step 3:** 标注 architect-owned deferral（ADR AC 映射回填、真源 §12 KG4 反例补齐）已在 design.md 登记。
- **Step 4:** 报告通过/阻塞项。
