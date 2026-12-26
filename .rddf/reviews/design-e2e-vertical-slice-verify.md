# 验收报告 · design-e2e-vertical-slice（第 1 轮 · 通过）

> **判据来源**：`openspec/changes/design-e2e-vertical-slice/proposal.md` § Acceptance（V1–V10）。
> **验收对象**：worktree `/workspace/main/knowledge-tranformer/.rddf/wt/design-e2e-vertical-slice`，分支 `openspec/design-e2e-vertical-slice`，**HEAD = `9d0fbbfa7b899fbdb94212659d1176d479c73bab`**（基线 `f04d4a0`；实现提交 `ed95105` / `1257add` / `611470c` / `9d0fbbf`）。
> **分流判定**：走 `rdd-verifier` skill；`run_verification.sh` 已 stage context（10 条 AC）。
> **判定**：**通过（ac-pass）** —— 无阻塞项。
> **已用轮次**：**1 / 3**。

---

## 1. 逐条判定（AC-1 – AC-10）

| AC | 判定 | 证据摘要 |
|---|---|---|
| **AC-1（V1 真实性）** | ✅ **pass** | 3 例 live run 的 `environment` 精确 8 字段、provider=`commandcode` / model=`deepseek/deepseek-v4.1-flash`（非 fake/unknown）、`started_at`/`finished_at` 非空；`phases[].attempts[]` 的 `prompt_hash == prompt_file_sha256` 且与 raw prompt 文件复算一致、`context_hash` 从 prompt 的 `<<<CONTEXT_DATA>>>` 块复算一致；93 字节 api key 在 evidence 目录 0 命中；`run_case` 只把 `case['requirement']` 注入空图；缺 `E2E_LLM_*` 时 design/knowledge `run_live.py` 均 **exit 2**（fail-not-skip） |
| **AC-2（V2 阶段间校验接线）** | ✅ **pass** | 离线探针（mock `_call_model` 返回只新增 D-001 的 patch，漏产 O-001/O-002/C-001）：attempt1 `failure_items=11`（含 `PHASE_NODE_MISSING` × O-001/O-002/C-001）；attempt2 prompt 的 `<<<RETRY_FEEDBACK>>>` 块 == `_expected_k3(attempt1 items)`（8 条，limit=8）字节一致；`classification=phase_contract_missing`；attempts=3；exit 0。**mutation**：临时副本删 `items.extend(_phase_contract_items(candidate, phase))` 后同探针 → `classification=validation_failure` + 缺 `PHASE_NODE_MISSING` → exit 1（RED）。`git diff f04d4a0...HEAD -- workflow-transformer/design/validate.py` = 0 |
| **AC-3（V3 端到端产物）** | ✅ **pass** | 3 例 evidence 均为 `artifacts` = 8 固定（spec/driver-set/intent-brief/decision-matrix/adr/design/arch-doc/work-breakdown）+ 2 `option-<instance>` = **10**；`arch-doc.graph_hash == canon_hash(graph)`；`arch-doc.elements` 含 E-001；`work-breakdown.milestones` 含 M-001；`handoff.design_hash == canon_hash(graph)` 且 `elements` 非空；`validation.json counts.FAIL == 0`；2 份台账非空；`git ls-files evidence` = 54 文件（3×18） |
| **AC-4（V4 用例集）** | ✅ **pass** | `examples/design-e2e/cases/` 3 例齐（`notes-offline` 正常 / `budget-multi-option` 多解 / `conflicting-constraints` 对抗），每例含 requirement + expect；3 例 live 均 `outcome=converged`（对抗例 `accept_unconverged=true`，converged 合法）；converged 时 `failure_classification=null`；分类枚举对齐 examples README 8 值 |
| **AC-5（V5 证据可审计）** | ✅ **pass** | `git ls-files examples/design-e2e/evidence/vertical-slice-20261220` = 54 文件（提交 `ed95105`，`git add -f` 一次性入库）；`raw_manifest.json` schema=`raw-manifest-v1`、条目精确 `{name,sha256,size}` 按 name 排序、sha256/size 与 runs raw 文件一致；`run.json.raw_files` 同源；无 `api_key`；无 `/workspace` 绝对路径；`run.json.run_dir` 为相对路径；evidence 含 run/events/graph/artifacts/validation/2 ledgers/handoff/raw_manifest；重复 `promote_evidence` → `FileExistsError`（CLI 捕获取消 case → exit 1；exit 2 仅用于 run 目录已存在/参数非法） |
| **AC-6（V6 成本上限）** | ✅ **pass** | 3 例 `model_calls = {sessions: 3, cache_reuses: 0, max_sessions: 9}`（≤9）；离线探针同 `prompt_hash` 二次调用 → `calls=1, sessions=1, cache_reuses=1, cached=False/True`（复用来自 specifier-a1）；预算/session 计数测试在 `compiler/tests` 399 OK 内通过 |
| **AC-7（V7 落点边界）** | ✅ **pass** | `compiler/live/` 不存在；`git diff f04d4a0...HEAD -- compiler/kernel` = 0 文件；`compiler/domains/**` 无 `.py`；`compiler/fixtures` diff 0（`sha256sum -c compiler/fixtures/SHA256SUMS` 7/7 OK：5 graph + 2 schema 字节不变） |
| **AC-8（V8 回归不破）** | ✅ **pass** | `compiler/tests` **Ran 399 tests OK**（skips=0）；design 164 / plan 21 / exec 16 / knowledge 61 OK；`sha256sum -c` 7/7 OK；skip 标记 0；对比基线无删除的测试定义 |
| **AC-9（V9 遗留闭合）** | ✅ **pass** | `compiler/tests/live_e2e_test.py::_structure_failures` 改调 `failure_items.produce_failure_items`（L196-222，四键非空）；全仓 `field=""` 仅剩 docstring（`live_e2e_test.py:214`、`test_prompt_retry_gate.py:86`）与 design 反例夹具（`workflow-transformer/design/tests/**`），无生产代码点；`test_prompt_retry_gate.py::test_legacy_test_only_harness_is_declared` 断言已改为闭合状态（NotIn `"field": ""` + In `produce_failure_items`）；R8 闭合登记写在 `openspec/changes/design-e2e-vertical-slice/design.md` |
| **AC-10（V10 ADR-002 诚实化 + 文档同步）** | ✅ **pass** | `.rddf/roadmap.md:133` BL-19 已写明「llm-api 真模型主干已通（证据路径 = `examples/design-e2e/evidence/vertical-slice-20261220/`）；host-session + backend_source=default 取证形态仍未闭合，归另立 change + architect 开放项」；`待开工` 计数 0；`compiler/README.md:32` 与 `examples/design-e2e/README.md:8-10` 的旧 `compiler/live/` 指向已改正；grep 无「AC-B2 已满足 / 可转 Accepted」表述 |

---

## 2. 执行证据（关键命令）

- 分支 tip：`git rev-parse --verify openspec/design-e2e-vertical-slice` → `9d0fbbfa7b899fbdb94212659d1176d479c73bab`
- `python3 -m unittest discover -s compiler/tests`（worktree）：`Ran 399 tests in 113.916s — OK`
- `workflow-transformer/design/tests` 164 OK；`plan/tests` 21 OK；`exec/tests` 16 OK；`knowledge/tests` 61 OK
- `sha256sum -c compiler/fixtures/SHA256SUMS`：7 OK / 0 FAILED
- V2 探针：`python3 /tmp/opencode/vslice_probe.py examples/design-e2e/harness.py` → `classification=phase_contract_missing attempts=3 k3_bytes_ok=True` exit 0；mutant 副本 → `validation_failure` + exit 1（RED）
- V6 探针：`calls=1 sessions=1 cache_reuses=1 cached=False/True`；duplicate promote `FileExistsError OK`
- V1 缺凭据：`env -u E2E_LLM_* python3 examples/{design-e2e,knowledge-e2e}/run_live.py …` → 均 exit 2
- `rddf rdd-verify`：`1 change(s) in queue` → `aggregate exit 0 (states: ['passed'])`
- verdict cache：`.rddf/state/verifier/.ac-verdict-design-e2e-vertical-slice.json`（10 条 verdict，`verification_state=passed`，`codebase_commit=9d0fbbf…`，`failed_acs=[]`）
- loop state：`.rddf/state/verifier/design-e2e-vertical-slice.json`（`route=archive-ready`, `verification_state=passed`, `loop_count=0`）
- `.ac-verification.jsonl` 已追加；`design-e2e-vertical-slice.audit.jsonl` 记录 `archive-ready`

---

## 3. 遗留清扫复核

| 项 | 结果 |
|---|---|
| 新增范围 TODO / FIXME / 临时日志 / 注释代码 | 无（本轮实现提交只含证据入库 + V9 闭合 + 文档同步） |
| 被 skip 的测试 | 无（`compiler/tests` skips=0；skip 标记 0） |
| 未替换的 mock | 无（离线探针/单测 mock 仅用于离线断言；live 3 例走真实 LLM） |
| 临时/探针文件 | 探针在 `/tmp/opencode/vslice_probe.py` 与 `/tmp/opencode/vslice-mutant/`（不入库）；worktree `git status` 干净 |
| `compiler-prompt-retry-e2e` R8 遗留 | 已在 `openspec/changes/design-e2e-vertical-slice/design.md` 记「已闭合」 |
| 备注 | `iteration.json` 不存在（仓库既有状态）⇒ `rddf rdd-verify` 跳过 verification 回写；记账在 `.rddf/state/verifier/`。architect follow-up（knowledge-e2e 文档）已在此前 `0e307de` 完成，无新增文档欠账 |

---

## 4. 结论与下一步

**第 1 轮验收：通过（ac-pass）**，`route=archive-ready`。下一步切回 builder 执行 P3 归档（`phase3_archive.sh design-e2e-vertical-slice`）；merge 预检前需先处理主仓 2 个未跟踪同名副本（`.rddf/plans/design-e2e-vertical-slice.md`、`openspec/changes/design-e2e-vertical-slice/tasks.md`）。
