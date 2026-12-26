# doc-layer-semantics · AC 验收报告（verifier）

- **Change**：`doc-layer-semantics`（`openspec/changes/doc-layer-semantics/`）
- **实现分支 / commit**：`openspec/doc-layer-semantics` @ **`bd12b40`**（`8c9effc` #4/#5/#6/#9/#10 → `cf09e10` merge master → `f7ccfa5` #7/#8 → `bd12b40` 守卫口径收紧）
- **判据来源**：`openspec/changes/doc-layer-semantics/proposal.md` `## Acceptance`（AC-1…AC-11；ac_fingerprint `d01f24afcf57be2398c239ab6074f99c1089a5671d57439f6f0d17705f70622f`）；补充依据 Gate G3/G4 裁决 `.rddf/reviews/doc-layer-g3-g4-ruling.md`（`67585f8`）。
- **日期**：2026-12-26
- **已用轮次**：1（本轮为首次验收）

## 1. 逐条判定 + 证据

| AC | 描述（摘要） | 判定 | 证据（工具调用） |
|---|---|---|---|
| AC-1 | `docs/README.md` 声明三层地位、唯一冲突裁决顺序、允许引用方向，且与 `docs/research/README.md` §2 无矛盾 | pass | `Read docs/README.md:6–31` → 三层表（调研参考非权威 / 决策真源 / 机制真源）＋唯一顺序 `docs/adr > docs/architecture > docs/research`＋引用方向表（research→决策唯一通道 `ADR-knowledge-002`～`005`）；`Read docs/research/README.md:8–9,48–68` → 同序同通道、明确 research 非权威与冻结，无矛盾 |
| AC-2 | 跨层引用规则成文；research→ADR 编号映射台账单一副本在 `docs/research/README.md`，`docs/README.md` 只链接 | pass | `Read docs/README.md:14–21,33–39` → 引用规则表 + §4 只链接（无台账副本）；`Read docs/research/README.md:113–123` → §7 单一台账表（K68 / `world_conflict` / K48 / K1–K94·L0–L6·七维 Gate → `ADR-knowledge-002`～`005`） |
| AC-3 | 术语表升格 `docs/architecture/doc-terminology.md`（`arch_paths` 管辖、过 `iter_doc_files`/表格列数/禁写集守卫）；research README §4 改链接；G3.2 豁免描述同步 | pass | `.rddf/config/arch-docs.json` → `arch_paths: ["docs/architecture","docs/adr"]`；`python -c 'iter_doc_files()'` → 51 文件且 `docs/architecture/doc-terminology.md` 在列（`True`）；`pytest compiler/tests/test_predicate_source.py ...` 全绿（含 `test_no_definition_copies_outside_truth_source`、`test_doc_tables_column_consistent`）；`Read docs/research/README.md:83–86` → §4 仅链接「唯一副本…本文件不再维护副本」；`Read doc-terminology.md:37–49` → G3.2 裸写算法与豁免区描述在场，`docs/README.md:35,43` / research README:86 均指向该唯一副本 |
| AC-4 | 术语表覆盖并显式消解 G3.1 全 10 组 + 限定写法（Gate 三义 / G1·G2 / K1–K3 vs K1–K94 / KG / UL / 投影三义 / 证书两义 / created_at 散文限定不写点号路径） | pass | `Read docs/architecture/doc-terminology.md:7–25` → 表含 11 行覆盖全部 10 组（Gate 三行、G1/G2 两行、K<n>/K1–K3、KG0–KG5、UL1–UL6、投影三义、证书两义、`created_at` 散文限定「不得写点号路径」）＋ K 消歧优先级与 Gate 三义说明 |
| AC-5 | 跨层裸写受管术语已按 G3.1/G3.2 收敛；`docs/research/**` 未改；G4 批 2 自证：diff 剥白名单前缀后与改前字节相等，代码/夹具/schema 零 diff | pass | `git diff --name-only cf09e10 bd12b40 -- docs/adr docs/architecture` → 8 文件 28 行（28 insertions/28 deletions）；剥离 `KT-Gate`/`KT-K<n>`/`E2E-G1/G2`/`KT-test-G1/G2`/`Prompt-K*`/`artifact 投影`/`KT 视图投影`/`KT 支持证书`/`PoC 双叶证书` 后与 `cf09e10` 逐文件**字节相等**（`True`）；`git diff --name-only cf09e10 bd12b40 -- docs/research` 空；`git diff --name-only 5af3272 bd12b40 -- compiler/kernel workflow-transformer poc examples '*.json' compiler/fixtures` 空；`docs/research` 改动仅 `README.md`（导航层，见 AC-10 说明） |
| AC-6 | `compiler/tests/` 新增跨层术语限定守卫（G3.2 算法；knowledge 族 G1/G2 无条件；仅扫 `docs/adr`+`docs/architecture`；正例/负例/幂等/空集自检；不扩通用风格检查器） | pass | `Read compiler/tests/test_doc_terminology.py:1–358` → `doc_files()` 仅两目录；`clean_line` 豁免围栏/行内代码/删除线/代码形态；`bare_terms` 先 `strip_qualified_forms` 再词边界搜裸写；`line_violations` 对 knowledge 层 G1/G2 不依赖指针；10 个自检方法覆盖红/绿/幂等/豁免/指针在行内代码/空集（`assertGreater(len(files),0)` + `assertGreater(qualified_form_hits(),0)`）；`pytest ... test_doc_terminology.py ...` → 54 passed（含本文件 10 项）；毒牙验证：改前 8 文件旧行 **28/28 判红**，当前全量 **0 违规** |
| AC-7 | research 开放项台账登记 5 项，每项含「当前状态 + 待决口径」，只登记未决 | pass | `Read docs/research/README.md:127–137` → §8 表 5 行（多租户 / checkpoint 恢复 / MRI / 结构化+代码摄入 / 本体 A/B/C 路线），列头 `开放项 / 当前状态 / 待决口径`，每行齐备且注明「只登记未决…不代做决策」 |
| AC-8 | `docs/research/README.md` §3 的 R1 / R4 补「已修」注，与 #2 已完成自洽 | pass | `Read docs/research/README.md:71–79` → R1 行含「2026-12-25 已修（commit `49efd93`）…`SHA256SUMS.txt` 已补齐…由 `test_research_snapshot_integrity.py` 守卫（锁 `specs/*.md` 12 份 + 主文档指纹表；其余无字节守卫）」；R4 行含「已修：`docs/research/` 已纳入版本控制」；`git cat-file -t 49efd93` → `commit`；`git ls-files docs/research` → 21 文件（disk 21） |
| AC-9 | 既有全部守卫与回归仍全绿：`compiler/tests`、`design/knowledge/plan/exec/tests`、`poc/unified-layer-stack/tests`、两处 checksum（fixtures 7 / research specs 12 + 主文档指纹表） | pass | verifier 独立重跑：`pytest compiler/tests -q` → **481 passed, 2 subtests passed, 1 failed**；唯一失败为 `live_e2e_test.py::LiveLlmApiE2ETest::test_real_llm_run_end_to_end`（缺 `E2E_LLM_ENDPOINT/API_KEY/PROVIDER/MODEL`，该文件与 master 零 diff、主仓基线同命令同样失败 1 failed，属既有环境依赖非本批引入）；`pytest workflow-transformer/{design,knowledge,plan,exec}/tests` → **537 passed, 50 subtests**；`pytest poc/unified-layer-stack/tests` → **119 passed, 61 subtests**；`sha256sum -c compiler/fixtures/SHA256SUMS` → **7/7 OK**；`(cd docs/research && sha256sum -c specs/SHA256SUMS.txt)` → **12/12 OK**；`pytest test_research_snapshot_integrity.py test_predicate_source.py test_adr_metadata.py test_doc_terminology.py` → **54 passed**（主文档指纹表守卫含其中） |
| AC-10 | `docs/research/` 快照字节未变（限定：`specs/*.md` 12 份 + 主文档指纹表受守卫；主文档正文与其余 6 份 .md 无字节守卫）；#5/#9/#10 只写 `docs/research/README.md` | pass | `git diff --stat 5af3272 bd12b40 -- docs/research` → 仅 `docs/research/README.md`（35+/16-）；`git diff --name-only ... | grep -v README` → 空；`pytest test_research_snapshot_integrity.py` → PASS（锁 12 specs + 主文档指纹表）；`Read docs/README.md:10` 与 research README:75 明示「主文档正文与其余 6 份 .md 无字节守卫」，未宣称全快照机器锁死；research README 头部/末尾声明导航层不改快照 |
| AC-11 | 每条 AC 在 `.rddf/reviews/` 留工具证据，并逐条绑定 AC ↔ 报告 ↔ commit 三元组 | pass | 本报告 `.rddf/reviews/doc-layer-semantics-verify.md` §1 证据表 + §4 三元组表；verdict cache `.rddf/state/verifier/.ac-verdict-doc-layer-semantics.json` 与审计行绑定 `ac_fingerprint=d01f24af…`、`codebase_commit=bd12b40…` |

## 2. AC-5 / AC-6 专项核验（G4 批 2 自证 + 守卫毒牙）

- **#7 收敛范围**：`git diff cf09e10 bd12b40 -- docs/adr docs/architecture` → 8 文件（`ADR-knowledge-001..005`、`knowledge-e2e-patch-protocol.md`、`knowledge-e2e-projections.md`、`unified-layer-poc-predicates.md`），28 行前缀插入。
- **纯前缀自证**：对 8 文件新版文本按 G3.1 白名单剥离限定形（`KT 支持证书`/`PoC 双叶证书`/`artifact 投影`/`prompt 上下文投影`/`KT 视图投影`/`KT-test-G1/G2`/`E2E-G1/G2`/`KT-Gate`/`Prompt-K1..K3`/`KT-K<n>`）后与 `cf09e10` 旧版逐文件比对 → **8/8 字节相等**（非前缀改动 0）。
- **隔离性**：`docs/research/**` 在 `cf09e10..bd12b40` 零 diff；对 master `5af3272..bd12b40` 的 production 代码 / schema / fixtures 零 diff（仅新增测试文件 `compiler/tests/test_doc_terminology.py` 与文档/change/plan）。
- **守卫毒牙**：以 `test_doc_terminology.line_violations` 回放 `cf09e10` 旧版 8 文件 → 命中 **28 行**，与 diff 改动的 28 行一一对应；当前 `bd12b40` 全量扫描 → **0 违规**（扫描集 `docs/adr` + `docs/architecture` 非空，白名单形命中 >0）。
- **扫描口径**：`doc_files()` 仅 `docs/adr/*.md` + `docs/architecture/*.md`；`doc-terminology.md` 豁免文件；knowledge 层 `G1`/`G2` 无条件例在外；无通用文档风格检查器/无其他判据。

## 3. 回归实测（verifier 独立重跑）

- `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests -q` → **481 passed, 2 subtests passed, 1 failed**（356.32s）
  - 唯一失败 = `compiler/tests/live_e2e_test.py::LiveLlmApiE2ETest::test_real_llm_run_end_to_end`：`AssertionError: 真 E2E 需要真实 provider 配置（缺失环境变量：E2E_LLM_ENDPOINT, E2E_LLM_API_KEY, E2E_LLM_PROVIDER, E2E_LLM_MODEL）；provider 不可用 ⇒ fail，不得 skip`。
  - 基线对照：`git diff --name-only 5af3272 bd12b40 -- compiler/tests/live_e2e_test.py` 为空；在主仓 master 上单跑该用例同样 `1 failed in 0.67s`（相同缺省 env 断言）⇒ 既有环境依赖，非本 change 引入。
- `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest workflow-transformer/design/tests workflow-transformer/knowledge/tests workflow-transformer/plan/tests workflow-transformer/exec/tests -q` → **537 passed, 50 subtests passed**（109.57s）
- `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest poc/unified-layer-stack/tests -q` → **119 passed, 61 subtests passed**（114.24s）
- `sha256sum -c compiler/fixtures/SHA256SUMS` → **7/7 OK**
- `(cd docs/research && sha256sum -c specs/SHA256SUMS.txt)` → **12/12 OK**
- 定向：`pytest compiler/tests/test_research_snapshot_integrity.py compiler/tests/test_predicate_source.py compiler/tests/test_adr_metadata.py compiler/tests/test_doc_terminology.py -q` → **54 passed**

## 4. AC ↔ 报告 ↔ commit 三元组

| AC | 报告 | commit |
|---|---|---|
| AC-1 | 本报告 + `docs/README.md` | `8c9effc` |
| AC-2 | 本报告 + `docs/research/README.md` §7 | `8c9effc` |
| AC-3 | 本报告 + `docs/architecture/doc-terminology.md` + `docs/research/README.md` §4 | `8c9effc` |
| AC-4 | 本报告 + `docs/architecture/doc-terminology.md` §1 | `8c9effc` |
| AC-5 | 本报告 §2 + G4 自证 | `f7ccfa5`（分支经 `cf09e10` 合入 master） |
| AC-6 | 本报告 §2 + `compiler/tests/test_doc_terminology.py` | `f7ccfa5`（`bd12b40` 收紧口径） |
| AC-7 | 本报告 + `docs/research/README.md` §8 | `8c9effc` |
| AC-8 | 本报告 + `docs/research/README.md` §3 R1/R4 | `8c9effc` |
| AC-9 | 本报告 §3 + 独立回归 | `bd12b40`（branch tip） |
| AC-10 | 本报告 + `test_research_snapshot_integrity.py` | `8c9effc` / `bd12b40` |
| AC-11 | 本报告 + `.rddf/state/verifier/.ac-verdict-doc-layer-semantics.json` | `bd12b40` |

## 5. 失败项 / 路由建议 / 遗留清扫

- **无 AC 失败**（11/11 pass，0 fail / 0 partial）。AC-9 注记的 `live_e2e_test` 为既有环境依赖红（缺 `E2E_LLM_*`），不计为本 change 回归。
- **遗留清扫（本 change 范围）**：对 `5af3272..bd12b40` 全部改动文件 grep `TODO|FIXME|XXX|@unittest.skip|pytest.mark.skip|skipTest|breakpoint(|pdb.set_trace|print(` → 0 命中；无 `.bak`/`.tmp`/scratch；worktree `git status --short` 干净；`tasks.md` 7/7 `[x]`；无被 skip 测试与未替换 mock。
- **建议**：verdict = passed，`route=archive-ready`，可进入归档（archive）流程；归档后由 planner 回填 objective §9.2/§10/§11 与 improvement/approved 账本。
