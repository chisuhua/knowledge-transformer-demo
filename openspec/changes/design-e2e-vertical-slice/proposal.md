# design-e2e-vertical-slice

**ac_sharing**: full
**source_improvement**: design-e2e-vertical-slice
**siblings**: []

## Why

design 编译器的真实模型垂直切片能力已在 `examples/design-e2e/`（harness / 3 例 cases / `run_live.py` / `--promote-evidence`）与 `examples/live_common.py` 落地并 live 跑通（`live-e2e-runtime-guards`、`live-e2e-evidence-hardening` 于 2026-12-20 归档）。剩余的不是实现缺口，而是三件收口：

- **① 验收证据不在版本库**：`examples/*/evidence/` 被 `.gitignore` 忽略（`live-e2e-evidence-hardening` V6 明确「evidence 仍为运行产物，不强制入 git」）⇒ roadmap **BL-19** 取证项缺可审计的入库证据包。
- **② 遗留未闭合**：`compiler/tests/live_e2e_test.py::_structure_failures` 仍产 `field=""` 的 kernel 级失败项（`compiler-prompt-retry-e2e` R8 登记为 test-only 遗留），违反域侧四键契约。
- **③ 文档口径陈旧**：`roadmap.md` 把两个已归档 change 仍写成待开工；`compiler/README.md:32` 与 `examples/design-e2e/README.md:8-10` 仍指向 `compiler/live/`（已撤回的落点）。

**2026-12-20 用户裁决**：D1 落点 = `examples/design-e2e/`（撤回 2026-12-18 的 `compiler/live/`）；D3 证据沿用 `.gitignore` 口径 + 验收记录一次性 `git add -f`；D6 阶段间校验沿用现状（不改 `validate.py`）。

**不构成开工前置**：以上均不改 ADR 决策；`live-e2e-runtime-guards` / `live-e2e-evidence-hardening` 已归档提供实现基线。

## What Changes

**In Scope**:

- **live 验收 + 证据一次性入库**：用 `examples/design-e2e/` 既有 harness / CLI 在真实凭据下跑 3 例（`notes-offline` 正常 / `budget-multi-option` 多解 / `conflicting-constraints` 对抗），把证据按固定目录 `examples/design-e2e/evidence/vertical-slice-<date>/` 经 `git add -f` **一次性**提交并在验收记录写 commit 号；**`compiler/live/` 不存在**。
- **遗留闭合**：`compiler/tests/live_e2e_test.py::_structure_failures` 不再产出 `field=""`（保留入口改调域侧 `workflow-transformer/design/failure_items.py` 生产器，或删除该路径）；同步处置受影响的既有测试（见 V9）。
- **文档同步**：`roadmap` BL-19 措辞（V10）、已归档 change 不再标待开工；`compiler/README.md:32`、`examples/design-e2e/README.md:8-10` 的 `compiler/live/` 陈旧指向改正。
- **ADR-002 状态诚实化**：V10。

**Out of Scope**:

- **P-2 隔离改造 / host-session 默认路径 / ADR-002 AC-B2 取证形态**（D2 用户裁决另立）；
- **新造第二套 E2E 实现 / `compiler/live/` 目录**（D1 撤回）；**改 `workflow-transformer/design/validate.py`**（D6）；**改 `.gitignore`**（D3）；
- **G1/G2 状态机**（`design-gate-machine`）、**ADR/架构文档 Markdown 投影**（`design-doc-projection`）；
- **六类对抗全集**（A8）—— 只做与切片直接相关的一类；
- **`check_e2e` CLI**；**ADR Status 变更**（architect）；**模型效果 / 语义评分断言**；**`compiler/kernel/**` 任何改动**（kernel 零 diff）；**`compiler/domains/**` 判定逻辑**；**五份 `graph.json` 与 `graph.schema.json` 字节**。

## Capabilities

- **C1 真实模型必调**：成功判据必须由真实 provider/model 产生；stub / fake / 回显一律不算绿（A1）。
- **C2 判定权仍在域实现**：模型只产内容，图自洽由 `workflow-transformer/design/` 回答；端到端套件不得自建不变量副本（A23）。
- **C3 失败必被检出**：任何阶段失败（含漏产节点）都必须被检出并反馈，不得延后为断言崩溃、不得静默通过。
- **C4 证据自足可审计**：验收证据经显式一次性 `git add -f` 入库，第三方只读证据目录即可复算关键结论（V5）。
- **C5 成本可判**：每次切片的模型调用 session 数与 token 花费有上限并被断言（V6）。

## Impact

- **可能触及**：`examples/design-e2e/evidence/vertical-slice-<date>/**`（一次性 `git add -f`）、`compiler/tests/live_e2e_test.py`、`compiler/tests/test_prompt_retry_gate.py` / `test_prompt_render.py`（若 V9 需要）、`.rddf/roadmap.md`、`examples/design-e2e/README.md`、`compiler/README.md`、`openspec/changes/design-e2e-vertical-slice/**`、`.rddf/reviews/**`。
- **不改**：`compiler/kernel/**`（**kernel 零 diff**）、`compiler/domains/**` 判定逻辑、`workflow-transformer/design/` 投影与不变量实现、`compiler/fixtures/**`、五份 `graph.json` 与 `graph.schema.json`、`docs/adr/**` 决策内容与 Status、`.gitignore`。
- **依赖**：已归档 change `design-e2e-runtime` / `compiler-prompt-layer` / `compiler-prompt-domain-rollout` / `compiler-prompt-retry-e2e` / `live-e2e-runtime-guards` / `live-e2e-evidence-hardening`；`ADR-design-001`、`ADR-design-002` §4.1 / §5、`ADR-design-011` §1、`design-e2e-patch-protocol.md` §4 / §6。
- **风险与边界**：模型行为不可预测 ⇒ 只写结构性断言；真模型有波动 ⇒ 容忍重试收敛，重试 3 × session 9 时按 `budget_exceeded` 分类；凭据缺失 ⇒ fail（不 skip），套件不进默认 `unittest discover`；证据按 `.gitignore` 口径 + 一次性 `git add -f`，raw 本体不入库，`run_dir` 脱敏，`api_key` 负向断言；`compiler/live/` 不存在；`compiler/kernel/**` 零 diff。
- **基线**（2026-12-20 实测）：`compiler/tests` **399**、`design/tests` **164**、`plan/tests` 21、`exec/tests` 16、`knowledge/tests` 61；`sha256sum -c compiler/fixtures/SHA256SUMS` **7/7** OK。

## Acceptance

> 判据锚点 = `design-e2e-flow` E 阶段 **A1** / **A21** / **A22** / **A23** + ADR-002 §4.1 / ADR-011 §1 / ADR-design-001 patch 协议 §4 / §6。

- [ ] **V1（真实性 · A1）** 真实 LLM 凭据下只把 `raw_requirement` 注入**空运行目录**，不读任何人工答案图；`examples/design-e2e/runs/<run_id>/raw/<role>-a<n>.prompt.txt` / `.txt` 存在且非空；`run.json.phases[].attempts[]` 的 `prompt_hash` / `context_hash` / `prompt_file_sha256` 与 raw prompt 复算一致；`run.json.environment.provider` / `model` 非空、非 `fake`、非 `unknown`；缺 `E2E_LLM_*` ⇒ fail（exit 2），不得 skip 算绿。
- [ ] **V2（阶段间校验接线 · D6）** 阶段间沿用 `validate_structure` + 阶段契约 `_phase_contract_items`；漏产节点（如 `O-002` / `C-001`）被判 `phase_contract_missing` 并作 K3 回喂（**字节级断言**：下一轮 `raw/<label>.prompt.txt` 内 K3 块含过滤后的条目集合）；**负向 mutation 反例**：离线临时副本移除阶段契约/终态全量校验接线 ⇒ 用例/断言 RED，留运行命令与输出到验收记录；不改 `workflow-transformer/design/validate.py`。
- [ ] **V3（端到端产物）** 单次切片产出 **8 + N 份 artifact**（固定 8 份：`spec` / `driver-set` / `intent-brief` / `decision-matrix` / `adr` / `design` / `arch-doc` / `work-breakdown`；加 `option-<instance>` 动态枚举 N = OPTION 实例数 —— sample 图 3 个 OPTION ⇒ 11，live 模型产 2 个 OPTION ⇒ 10；0 个 OPTION 时按失败分类记录）+ **2 份用户台账**（`台账-需求.md` / `台账-决策.md`）+ `DesignHandoff`（`handoff.json`：`design_hash == canon_hash(graph)` 且 `elements` 非空）；产物与模型 patch 逐字段一致（至少：`spec.voices[0].text` == 原始需求、`spec.goal`、`spec.needs[0].statement`、`spec.reqs[0].statement`、`adr.adrs[0].decision`、`decision-matrix.recommendation.option`、`arch-doc.graph_hash` == `canon_hash(graph)`、`arch-doc.elements` 含 `E-001`、`work-breakdown.milestones` 含 `M-001`）；域校验 + `check_artifacts.py` 双绿（rc=0）。
- [ ] **V4（用例集 · D4）** `examples/design-e2e/cases/` ≥ **3 例**（现有 `notes-offline` / `budget-multi-option` / `conflicting-constraints`，每例含 requirement + expect + 失败分类）；正常例必须全绿收敛；多解例须证明「检出 + 反馈 + 重试」链路可机判（attempt 序列连续、K3 字节断言）；对抗例若 `outcome == "unconverged"` ⇒ 证据内必须有**非空 `failure_classification`**（对齐 examples README 8 值：`patch_invalid` / `phase_contract_missing` / `validation_failure` / `budget_exceeded` / `backend_error` / `verification_failed` / `config_error` / `internal_error`）；**不得**出现「未收敛但看起来成功」。
- [ ] **V5（证据可审计 · D3）** 证据经**一次性 `git add -f`** 进入 git（固定目录 `examples/design-e2e/evidence/vertical-slice-<date>/`，验收记录写 commit 号）；`git ls-files <evidence>` 非空；含 `run.json`（8 字段环境指纹、`started_at`/`finished_at`、`phases[].attempts[]`）、`events.jsonl`、`graph.json`、`artifacts/`、`validation.json`、2 份台账、`handoff.json`、`raw_manifest.json`（`schema="raw-manifest-v1"`，条目 `{name,sha256,size}` 按 name 排序，sha256/size 与磁盘一致）；第三方只读该目录可复算 `graph_hash`、产物清单与 manifest 条目哈希；raw 本体**不入库**（只记 sha256）；**`api_key` 不出现在 `evidence/**`**；`run.json.run_dir` 不含本机绝对路径（脱敏/相对）；`--promote-evidence` 目标已存在 ⇒ harness 抛 `FileExistsError`、CLI 捕获取消该 case 通过 ⇒ **exit 1**（不覆盖旧证据）；exit 2 仅用于 run 目录已存在 / 参数非法。
- [ ] **V6（成本上限 · A21）** 单 slice 的模型调用 **session 数 ≤ 上限**（默认 9 / `E2E_MAX_SESSIONS` 或 `--max-sessions`；超限 ⇒ `budget_exceeded` 并记录 `BUDGET_EXCEEDED/run/sessions`）；`prompt_hash` 相同的重复调用**复用 raw 缓存**（断言 `cache_reuses` 增、`sessions` 不增）；计数单位 = **session**（非 turn，重试计入，ADR-002 §4.1）。
- [ ] **V7（落点边界 · A23）** **`compiler/live/` 不存在**（无第二套 E2E / 投影 / 不变量实现）；`compiler/domains/**` 下无任何 `.py`；可执行的 I0–I11 判定只在 `workflow-transformer/design/`（`compiler/tests/test_single_impl.py` AST 断言验证）；`compiler/kernel/**` 零 diff（`git diff --name-only <base>...HEAD -- compiler/kernel` 为空）。
- [ ] **V8（回归不破）** `compiler/tests` **399** 项 OK（= 合并后实测基线，既有测试名不减、**skips == 0**）、`workflow-transformer/design/tests` **164** 项 OK、`plan/tests` **21** 项 OK、`exec/tests` **16** 项 OK、`knowledge/tests` **61** 项 OK、`sha256sum -c compiler/fixtures/SHA256SUMS` **7/7** OK；五份 `graph.json` 与 `graph.schema.json` 字节不变。
- [ ] **V9（遗留闭合）** `live_e2e_test.py::_structure_failures` 不再产出 `field=""` 的失败项（保留入口改调域侧 `failure_items.py` 生产器，或删除该路径）；全仓**生产代码点** grep 无 `field=""`（排除 docstring/注释字面量，如 `test_prompt_retry_gate.py:85` 的说明文字）；若改/删 `live_e2e_test.py`，须**同步处置** `test_prompt_retry_gate.py::test_legacy_test_only_harness_is_declared` 与 `test_prompt_render.py::test_live_e2e_has_no_inline_prompt_fstring`；`compiler-prompt-retry-e2e` R8 登记的该项标为**已闭合**（写回本 change 的 design.md 或归档产物，**不**改已归档 ADR/决策内容）。
- [ ] **V10（ADR-002 诚实化 + 文档同步）** roadmap **BL-19** 更新为：「llm-api 真模型主干已通（证据路径 = `examples/design-e2e/evidence/...`）；`backend == "host-session"` + `backend_source == "default"` 取证形态**仍未闭合**，归另立 change + architect 开放项」；`roadmap` 不再把已归档 change 标成「待开工」；`compiler/README.md:32`、`examples/design-e2e/README.md:8-10` 的 `compiler/live/` 陈旧指向改正；**不得**出现「ADR-002 AC-B2 已满足」或「可转 `Accepted`」的表述。
