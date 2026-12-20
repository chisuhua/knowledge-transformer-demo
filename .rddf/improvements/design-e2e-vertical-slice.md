---
name: design-e2e-vertical-slice
priority: P1
phase: phase-1
category: core-impl
type: feature
状态: "✅ **已完成并归档**（2026-12-20 归档） · 原记录：pending"
主题: design-e2e
依赖: ADR-design-001, ADR-design-002, ADR-compiler-001, ADR-design-011
来源: design-e2e-flow E 阶段规划（2026-12-18 用户裁决 D1/D2；2026-12-20 复议 D1/D3/D6 改判 A）
生成时间: 2026-12-18
roadmap_ref:
  project_id: design-e2e
  phase: phase-1
revision_count: 1
last_feedback_id: feedback-20261220-001
last_feedback_at: '2026-12-20T03:10:44+00:00'
feedback_status: needs-revision
---

# design-e2e-vertical-slice

> **状态：已复审定稿（2026-12-20，planner + metis 1 轮）**——用户 2026-12-20 裁决 D1 / D3 / D6 均选 A（改 examples 路线 / 证据沿用现行 `.gitignore` 口径 + 验收记录一次性 `git add -f` / 阶段间沿用现状口径），范围已按裁决重写，见「固定输入」与「metis 结论」。
> **范围裁决（2026-12-20 改判）**：D1 落点 = `examples/design-e2e/`（撤回 2026-12-18 的 `compiler/live/`）；D2 仍为 **llm-api 真模型主干**，host-session / P-2 隔离改造另立 change。
> **来源**：`design-e2e-flow` 的 E 阶段规划（C=`design-gate-machine` 与 D=`design-doc-projection` 仍 backlog，不纳入本 change）。
> **前序**：`design-e2e-runtime`（已归档）→ `compiler-prompt-layer`（已归档）→ `compiler-prompt-domain-rollout`（已归档）→ `compiler-prompt-retry-e2e`（已归档）→ `live-e2e-runtime-guards`（已归档 2026-12-20）→ `live-e2e-evidence-hardening`（已归档 2026-12-20）。

## metis 结论

> metis 独立复审（2026-12-20，1 轮，session `ses_d6f2a0eccffevFAvZPxHbpF6Y3`）。P0/P1 结论已折进本稿；用户 2026-12-20 对 D1/D3/D6 全部裁决 **A**：

- **D1=A**：撤回 `compiler/live/`，落点改 `examples/design-e2e/`——`live-e2e-runtime-guards` / `live-e2e-evidence-hardening` 已在 `examples/design-e2e/` + `examples/live_common.py` 实现 3 例 cases / harness（阶段契约 + 终态全量 validate + K3 两层过滤）/ `run_live.py` / `--promote-evidence` / `raw-manifest-v1` / 8 字段指纹 / session 预算 / `backend_error` 分类；新建 `compiler/live/` 会与 examples 双重实现并撞 `compiler/tests/test_single_impl.py` 的 AST 守卫（拒 `import validate`、`sys.path`、读 domains 数据判 bool 等）。
- **D6=A**：阶段间校验沿用现状「`validate_structure` + 阶段契约 `_phase_contract_items` + 终态全量 `validate.py`」，**不**给 `validate.py` 新增 stage 参数、不改域实现；README 已写明「阶段间不做全量 validate（未来节点未产生 ⇒ 恒 FAIL）」。
- **D3=A**：证据沿用现行 `.gitignore` 运行产物口径；验收记录里对固定目录**一次性 `git add -f`** 并记 commit 号；raw 本体不入库、只留 `raw_manifest.json`（`raw-manifest-v1`，`{name,sha256,size}` 按 name 排序）；`api_key` 不得出现在 `evidence/**`；`run.json.run_dir` 入库前须脱敏（不含本机绝对路径）。
- **字段口径对齐** `examples/live_common.py`：attempt 级字段在 `run.json.phases[].attempts[]`（`prompt_hash`/`context_hash`/`prompt_file_sha256`/`raw_sha256`/`llm_duration_ms`/`duration_ms`）；K3 在 `raw/<label>.prompt.txt`（非模型输出 `.txt`）；`--promote-evidence` 目标已存在 ⇒ `FileExistsError` → exit 2。
- **V9 兼顾既有测试**：`compiler/tests/test_prompt_retry_gate.py::test_legacy_test_only_harness_is_declared` 断言 `live_e2e_test.py` 源码含 `"legacy test-only"`；`test_prompt_render.py::test_live_e2e_has_no_inline_prompt_fstring` 也读该文件 ⇒ 若改/删 `_structure_failures` 须同步处置该两条测试。
- **陈旧数字/引用已刷新**：实测 `compiler/tests` **399**、`design/tests` **164**、`plan/tests` 21、`exec/tests` **16**、`knowledge/tests` **61**、`sha256sum -c compiler/fixtures/SHA256SUMS` **7/7**；头部失效的 `_sync_note` 引用已删。

## Why

design 编译器的真实模型垂直切片能力已在 `examples/design-e2e/`（harness / 3 例 cases / run_live / evidence 提升）与 `examples/live_common.py` 落地并 live 跑通（`live-e2e-runtime-guards`、`live-e2e-evidence-hardening` 于 2026-12-20 归档）。**剩余的不是实现缺口，而是三件收口**：

- **① 验收证据不在版本库**：`examples/*/evidence/` 被 `.gitignore` 忽略；`live-e2e-evidence-hardening` V6 明确「evidence 仍为运行产物，不强制入 git」⇒ roadmap **BL-19** 取证项缺可审计的入库证据包。
- **② 遗留未闭合**：`compiler/tests/live_e2e_test.py::_structure_failures` 仍产 `field=""` 的 kernel 级失败项（`compiler-prompt-retry-e2e` R8 登记为 test-only 遗留），违反域侧四键契约。
- **③ 文档口径陈旧**：`roadmap.md` 把两个已归档 change 仍写成待开工；`compiler/README.md:32` 与 `examples/design-e2e/README.md:8-10` 仍指向 `compiler/live/`（已撤回的落点）。

不做这个 change，BL-19 仍无入库证据、遗留 `field=""` 仍在、文档继续误导下一次开工。

## What Changes

**In Scope**：

- **live 验收 + 证据一次性入库**：用 `examples/design-e2e/` 既有 harness / CLI 在真实凭据下跑 3 例（`notes-offline` 正常 / `budget-multi-option` 多解 / `conflicting-constraints` 对抗），把证据按固定目录 `examples/design-e2e/evidence/vertical-slice-<date>/`（稳定名，非时间戳 run_id）经 `git add -f` **一次性**提交并在验收记录写 commit 号；`compiler/live/` **不存在**。
- **遗留闭合**：`compiler/tests/live_e2e_test.py::_structure_failures` 不再产出 `field=""`（保留入口改调域侧 `workflow-transformer/design/failure_items.py` 生产器，或删除该路径）；同步处置受影响的既有测试（见 V9）。
- **文档同步**：`roadmap` 的 BL-19 措辞（V10）、已归档 change 不再标待开工；`compiler/README.md:32`、`examples/design-e2e/README.md:8-10` 的 `compiler/live/` 陈旧指向。
- **ADR-002 状态诚实化**：见 V10（roadmap BL-19 更新，不宣称 AC-B2 已满足）。

**Out of Scope**：

- **P-2 隔离改造 / host-session 默认路径 / ADR-002 AC-B2 取证形态**（D2 用户裁决另立）。
- **新造第二套 E2E 实现 / `compiler/live/` 目录**（D1 用户 2026-12-20 裁决 A 撤回）。
- **改 `workflow-transformer/design/validate.py`（含新增 stage 参数）**（D6 用户裁决 A 沿用现状）。
- **改 `.gitignore`**（D3 用户裁决 A 沿用现行口径，仅验收记录一次性 `git add -f`）。
- **G1/G2 状态机**（`design-gate-machine`）、**ADR/架构文档 Markdown 投影**（`design-doc-projection`）。
- **六类对抗全集**（A8）—— 仅做与切片直接相关的一类。
- **`check_e2e` CLI**；**ADR Status 变更**（architect）；**模型效果 / 语义评分断言**；**`compiler/kernel/**` 任何改动**（kernel 零 diff）；**`compiler/domains/**` 判定逻辑**；**五份 `graph.json` 与 `graph.schema.json` 字节**。

## 固定输入（D 决策）

| # | 决策 | 裁决 | 依据 / 影响面 |
|---|---|---|---|
| **D1** | 端到端套件落点 | **`examples/design-e2e/`**（2026-12-20 用户裁决 A：撤回 `compiler/live/`） | 12-19/20 两个已归档 change 已在该处实现 cases / harness / run_live / live_common；`compiler/live/` 会与 examples 双重实现并撞 `test_single_impl.py` AST 守卫 |
| **D2** | 范围边界 | **llm-api 真模型主干**；P-2 / host-session 默认路径另立 | 用户裁决 2026-12-18；P-2 需 architect 决策 + 大量工程量 |
| **D3** | 证据落点与入库策略 | 沿用现行 `.gitignore` 口径：evidence 为运行产物；验收记录里对**固定目录**一次性 `git add -f` 并记 commit 号；raw 本体不入库、只留 `raw_manifest.json`（`raw-manifest-v1`）；`api_key` 不得出现在 `evidence/**`；`run.json.run_dir` 入库前须脱敏 | 2026-12-20 用户裁决 A；与 `live-e2e-evidence-hardening` V6 口径一致 |
| **D4** | 用例集 | 复用 `examples/design-e2e/cases/` 3 例：`notes-offline`（正常）/ `budget-multi-option`（多解）/ `conflicting-constraints`（对抗）；每例含 requirement + expect + 失败分类；**不读答案图** | 已于 12-19 落地；不新增用例集目录 |
| **D5** | 后端选择 | **`llm-api` 显式声明**（`backend_source=explicit`），provider/model 取自环境变量，**不得为 fake/unknown** | 缺 `E2E_LLM_*` ⇒ **fail 不得 skip**（exit 2）；符合 ADR-002 §5 |
| **D6** | 阶段间校验真源 | **沿用现状**：`validate_structure` + 阶段契约 `_phase_contract_items`（校验 `expected_nodes/edges/fields`）+ 终态全量 `validate.py`；**不**改 `validate.py`、不新增 stage 参数 | 2026-12-20 用户裁决 A；examples README 已写明「阶段间不做全量 validate」 |
| **D7** | 重试与终止 | attempt 上限 **3**（`DEFAULT_MAX_ATTEMPTS=3`）；session 上限默认 **9**（`E2E_MAX_SESSIONS`，`--max-sessions` 可覆盖）；3×3=9 打满默认预算 ⇒ 预算耗尽分类 `budget_exceeded`（固定 failure_items `BUDGET_EXCEEDED/run/sessions`）优先于 attempt 用尽 | 与 `live-e2e-runtime-guards` 已定义口径一致 |

## Acceptance

> 判据锚点 = `design-e2e-flow` E 阶段 **A1**（真实性）/ **A21**（成本上限）/ **A22**（基线冻结）/ **A23**（落点边界）+ ADR-002 §4.1（session 计数口径）/ ADR-011 §1（目录边界）/ ADR-design-001 patch 协议 §4 / §6。

- [ ] **V1（真实性 · A1）** 真实 LLM 凭据下只把 `raw_requirement` 注入**空运行目录**，不读任何人工答案图；`examples/design-e2e/runs/<run_id>/raw/<role>-a<n>.prompt.txt` / `.txt` 存在且非空；`run.json.phases[].attempts[]` 的 `prompt_hash` / `context_hash` / `prompt_file_sha256` 与 raw prompt 复算一致；`run.json.environment.provider` / `model` 非空、非 `fake`、非 `unknown`；缺 `E2E_LLM_*` ⇒ fail（exit 2），不得 skip 算绿。
- [ ] **V2（阶段间校验接线 · D6）** 阶段间沿用 `validate_structure` + 阶段契约 `_phase_contract_items`；漏产节点（如 `O-002` / `C-001`）被判 `phase_contract_missing` 并作 K3 回喂（**字节级断言**：下一轮 `raw/<label>.prompt.txt` 内 K3 块含过滤后的条目集合）；**负向 mutation 反例**：离线临时副本移除阶段契约/终态全量校验接线 ⇒ 用例/断言 RED，留运行命令与输出到验收记录；不改 `workflow-transformer/design/validate.py`。
- [ ] **V3（端到端产物）** 单次切片产出 **8 + N 份 artifact**（固定 8 份：`spec` / `driver-set` / `intent-brief` / `decision-matrix` / `adr` / `design` / `arch-doc` / `work-breakdown`；加 `option-<instance>` 动态枚举 N = OPTION 实例数 —— sample 图 3 个 OPTION ⇒ 11，live 模型产 2 个 OPTION ⇒ 10；0 个 OPTION 时按失败分类记录）+ **2 份用户台账**（`台账-需求.md` / `台账-决策.md`）+ `DesignHandoff`（`handoff.json`：`design_hash == canon_hash(graph)` 且 `elements` 非空）；产物与模型 patch 逐字段一致（至少：`spec.voices[0].text` == 原始需求、`spec.goal`、`spec.needs[0].statement`、`spec.reqs[0].statement`、`adr.adrs[0].decision`、`decision-matrix.recommendation.option`、`arch-doc.graph_hash` == `canon_hash(graph)`、`arch-doc.elements` 含 `E-001`、`work-breakdown.milestones` 含 `M-001`）；域校验 + `check_artifacts.py` 双绿（rc=0）。
- [ ] **V4（用例集 · D4）** `examples/design-e2e/cases/` ≥ **3 例**（现有 `notes-offline` / `budget-multi-option` / `conflicting-constraints`，每例含 requirement + expect + 失败分类）；正常例必须全绿收敛；多解例须证明「检出 + 反馈 + 重试」链路可机判（attempt 序列连续、K3 字节断言）；对抗例若 `outcome == "unconverged"` ⇒ 证据内必须有**非空 `failure_classification`**（取值对齐 examples README 8 值：`patch_invalid` / `phase_contract_missing` / `validation_failure` / `budget_exceeded` / `backend_error` / `verification_failed` / `config_error` / `internal_error`）；**不得**出现「未收敛但看起来成功」。
- [ ] **V5（证据可审计 · D3）** 证据经**一次性 `git add -f`** 进入 git（固定目录 `examples/design-e2e/evidence/vertical-slice-<date>/`，验收记录写 commit 号）；`git ls-files <evidence>` 非空；含 `run.json`（8 字段环境指纹、`started_at`/`finished_at`、`phases[].attempts[]`）、`events.jsonl`、`graph.json`、`artifacts/`、`validation.json`、2 份台账、`handoff.json`、`raw_manifest.json`（`schema="raw-manifest-v1"`，条目 `{name,sha256,size}` 按 name 排序，sha256/size 与磁盘一致）；第三方只读该目录可复算 `graph_hash`、产物清单与 manifest 条目哈希；raw 本体**不入库**（只记 sha256）；**`api_key` 不出现在 `evidence/**`**；`run.json.run_dir` 不含本机绝对路径（脱敏/相对）；`--promote-evidence` 目标已存在 ⇒ harness 抛 `FileExistsError`、CLI 捕获取消该 case 通过 ⇒ **exit 1**（不覆盖旧证据）；exit 2 仅用于 run 目录已存在 / 参数非法。
- [ ] **V6（成本上限 · A21）** 单 slice 的模型调用 **session 数 ≤ 上限**（默认 9 / `E2E_MAX_SESSIONS` 或 `--max-sessions`；超限 ⇒ `budget_exceeded` 并记录 `BUDGET_EXCEEDED/run/sessions`）；`prompt_hash` 相同的重复调用**复用 raw 缓存**（断言 `cache_reuses` 增、`sessions` 不增）；计数单位 = **session**（非 turn，重试计入，ADR-002 §4.1）。
- [ ] **V7（落点边界 · A23）** **`compiler/live/` 不存在**（无第二套 E2E / 投影 / 不变量实现）；`compiler/domains/**` 下无任何 `.py`；可执行的 I0–I11 判定只在 `workflow-transformer/design/`（`compiler/tests/test_single_impl.py` AST 断言验证）；`compiler/kernel/**` 零 diff（`git diff --name-only <base>...HEAD -- compiler/kernel` 为空）。
- [ ] **V8（回归不破）** `compiler/tests` **399** 项 OK（= 合并后实测基线，既有测试名不减、**skips == 0**）、`workflow-transformer/design/tests` **164** 项 OK、`plan/tests` **21** 项 OK、`exec/tests` **16** 项 OK、`knowledge/tests` **61** 项 OK、`sha256sum -c compiler/fixtures/SHA256SUMS` **7/7** OK；五份 `graph.json` 与 `graph.schema.json` 字节不变。
- [ ] **V9（遗留闭合）** `live_e2e_test.py::_structure_failures` 不再产出 `field=""` 的失败项（保留入口改调域侧 `failure_items.py` 生产器，或删除该路径）；全仓**生产代码点** grep 无 `field=""`（排除 docstring/注释字面量，如 `test_prompt_retry_gate.py:85` 的说明文字）；若改/删 `live_e2e_test.py`，须**同步处置** `test_prompt_retry_gate.py::test_legacy_test_only_harness_is_declared` 与 `test_prompt_render.py::test_live_e2e_has_no_inline_prompt_fstring`；`compiler-prompt-retry-e2e` R8 登记的该项标为**已闭合**（写回本 change 的 design.md 或归档产物，**不**改已归档 ADR/决策内容）。
- [ ] **V10（ADR-002 诚实化 + 文档同步）** roadmap **BL-19** 更新为：「llm-api 真模型主干已通（证据路径 = `examples/design-e2e/evidence/...`）；`backend == "host-session"` + `backend_source == "default"` 取证形态**仍未闭合**，归另立 change + architect 开放项」；`roadmap` 不再把已归档 change 标成「待开工」；`compiler/README.md:32`、`examples/design-e2e/README.md:8-10` 的 `compiler/live/` 陈旧指向改正；**不得**出现「ADR-002 AC-B2 已满足」或「可转 `Accepted`」的表述。

## Capabilities

- **C1 真实模型必调**：本切片的成功判据**必须**由真实 provider/model 产生；stub / fake / 回显一律不算绿（A1）。
- **C2 判定权仍在域实现**：模型只产内容，「这份图自洽吗」全部由 `workflow-transformer/design/` 回答；端到端套件**不得**自建不变量副本（A23）。
- **C3 失败必被检出**：任何阶段失败（含漏产节点）都必须被**检出并反馈**，不得延后为断言崩溃、不得静默通过。
- **C4 证据自足可审计**：验收证据经显式一次性 `git add -f` 入库，第三方只读证据目录即可复算关键结论（V5）。
- **C5 成本可判**：每次切片的模型调用 session 数与 token 花费有上限并被断言（V6）。

## Impact

- **可能触及**：`examples/design-e2e/evidence/vertical-slice-<date>/**`（一次性 `git add -f` 入库）、`compiler/tests/live_e2e_test.py`（遗留收敛或删除）、`compiler/tests/test_prompt_retry_gate.py` / `compiler/tests/test_prompt_render.py`（若 V9 需要）、`.rddf/roadmap.md`（BL-19 / 状态）、`examples/design-e2e/README.md`、`compiler/README.md`、`openspec/changes/design-e2e-vertical-slice/**`、`.rddf/reviews/**`。
- **不改**：`compiler/kernel/**`（**kernel 零 diff**）、`compiler/domains/**` 判定逻辑、`workflow-transformer/design/` 的投影与不变量**实现**、`compiler/fixtures/**` 基线语义、五份 `graph.json` 与 `graph.schema.json`、`docs/adr/**` 的决策内容与 Status、`.gitignore`、patch 协议 §1 信封语义与协议级 op 动词集。
- **依赖**：`design-e2e-runtime`、`compiler-prompt-layer`、`compiler-prompt-domain-rollout`、`compiler-prompt-retry-e2e`、`live-e2e-runtime-guards`、`live-e2e-evidence-hardening`（均已归档）；`ADR-design-001`；`ADR-design-002` §4.1 / §5；`ADR-design-011` §1；`design-e2e-patch-protocol.md` §4 / §6。
- **风险与边界**：
  - **模型行为不可完全预测** ⇒ 用例期望只写结构性断言（收敛 / 检出 / 失败被记录），不写「模型必然产出 X」。
  - **真模型 E2E 天然有波动** ⇒ 用例集需容忍重试收敛；重试上限 3 与 session 上限 9 重叠时按 `budget_exceeded` 分类（D7）。
  - **凭据依赖**：`E2E_LLM_*` 缺失 ⇒ fail（不 skip）⇒ 套件不进默认 `unittest discover`（`examples/` 独立 CLI，物理隔离）。
  - **证据入库口径**：沿用 `.gitignore`；仅验收记录一次性 `git add -f` 固定目录；**不入库 raw 本体**；`run_dir` 脱敏；`api_key` 负向断言。
  - **P-2 未闭合 ⇒ 默认后端不可用**：本 change 用 `llm-api` 显式声明（D5）；不得据此声称 ADR-002 AC-B2 满足（V10）。
  - **单实现边界**：不得新增 `compiler/live/` 或在 `compiler/` 内复制不变量判定（`test_single_impl.py` AST 断言）。
- **基线**（2026-12-20 实测，`live-e2e-evidence-hardening` 归档后）：compiler/tests **399**、design/tests **164**、plan/tests **21**、exec/tests **16**、knowledge/tests **61**；`sha256sum -c compiler/fixtures/SHA256SUMS` **7/7** OK。

## 边界口径（机判写死，实现期不得当 bug 临时加行为）

| 场景 | 口径 |
|---|---|
| 缺 `E2E_LLM_*` 凭据 | **fail**（exit 2，不 skip）；套件不进默认 `unittest discover` |
| `provider` / `model` 为空 / `fake` / `unknown` | fail（不得视为通过） |
| 阶段产出漏节点 | 阶段契约判 `phase_contract_missing` ⇒ 两层过滤 ⇒ 作 K3 ⇒ 重试；**不**放行、**不**延后为断言崩溃 |
| attempt 达上限 3 仍未收敛 | 在证据内记录失败分类；不静默通过 |
| 对抗用例最终未收敛 | 合法结果，但必须有非空 `failure_classification` |
| session 耗尽 | 落 `budget_exceeded` + `BUDGET_EXCEEDED/run/sessions`；保留已完成图的产物 |
| `prompt_hash` 相同 | 复用 raw 缓存（`cache_reuses` 增、`sessions` 不增） |
| 模型调用计数单位 | **session**（非 turn）；重试 = 新 session ⇒ 计入 |
| 证据入库 | 现行 `.gitignore` 口径；验收记录一次性 `git add -f` 固定目录；raw 本体不入库 |
| `compiler/live/` | **不存在**（不得新建第二套 E2E） |
| `compiler/kernel/**` | **零 diff** |
| `workflow-transformer/` | 不新增 E2E 运行时代码 / fixture 目录 / run 产物 |
| ADR-002 AC-B2 / S4 | 本 change **不**闭合；BL-19 保持未闭合状态并注明归因 |

## Feedback

### feedback-20261220-001

- **source**: rdd-builder
- **kind**: needs-revision
- **created_at**: 2026-12-20T03:10:44+00:00
- **resolution**: resolved

#### Body

实施期发现 AC 与现行 examples/design-e2e 实现事实不符 2 处（需 planner 修订 proposal/improvement 的 V3、V5 后方可继续 P2）：(1) V3 写「11 份 artifact（= 固定 8 份 + option-<instance> 动态枚举；2 个 OPTION 实例时 = 11）」——实测固定集 8 份（spec/driver-set/intent-brief/decision-matrix/adr/design/arch-doc/work-breakdown）+ option-<instance> N 份 = 8+N；sample 图 3 个 OPTION 才是 11；本次 live run 模型产 2 个 OPTION ⇒ artifacts=10（run.json.artifacts 10 项，_assert_product 的 artifact_set 断言亦为 fixed + option-<instance> 动态）。建议改为「8 + N（N=OPTION 实例数；sample 3→11；live 2→10）」。(2) V5 写「--promote-evidence 目标已存在 ⇒ FileExistsError → exit 2」——实测 examples/design-e2e/run_live.py（及 knowledge）捕获 FileExistsError 后仅置 all_ok=False ⇒ exit 1；exit 2 只用于 run 目录已存在/参数非法。建议改措辞（或明确要 CLI 改 exit 2）。其余 V1/V2/V4/V6–V10 预期无需改。
- **resolved_at**: 2026-12-20T09:48:21+00:00
- **resolved_by**: human