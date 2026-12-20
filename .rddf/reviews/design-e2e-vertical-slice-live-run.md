# design-e2e-vertical-slice · live 验收与验证记录（builder 自查）

- 日期：2026-12-20（UTC）
- 分支：`openspec/design-e2e-vertical-slice`
- provider / model：`commandcode` / `deepseek/deepseek-v4.1-flash`（E2E_LLM_* 由 `.rddf/state/live-llm/live-run.sh` 从 `~/.config/opencode` 配置注入，api key 未落盘）
- 基线（对比）：`f04d4a0`（master；plan 修订 `10389db` 在 master 上，本分支另含实现提交）
- 证据入库提交：`ed95105`（`feat(design-e2e): archive live vertical slice evidence`）

## 1. live 验收（V1 / V3 / V4 / V5）

执行（worktree 根）：

```bash
/workspace/main/knowledge-tranformer/.rddf/state/live-llm/live-run.sh \
  python3 examples/design-e2e/run_live.py --all \
  --run-id vertical-slice-20261220 --promote-evidence
```

结果（3 例全部 `outcome=converged`、`failure_classification=null`、`sessions=3`、`artifacts=10`、`max_sessions=9`）：

| case | outcome | sessions | artifacts | graph_hash |
|---|---|---|---|---|
| notes-offline（正常） | converged | 3 | 10 | sha256:2e148e3d6df09580 |
| budget-multi-option（多解） | converged | 3 | 10 | sha256:77a645ba2ca26654 |
| conflicting-constraints（对抗） | converged | 3 | 10 | sha256:bd2246606d68b5cc |

入库布局：`examples/design-e2e/evidence/vertical-slice-20261220/<case>/`，每例含
`run.json` / `events.jsonl` / `graph.json` / `artifacts/`（8 固定 + 2 `option-<instance>` = 10）/
`validation.json` / 2 份台账 / `handoff.json` / `raw_manifest.json`。
入库前已脱敏 `run.json.run_dir` = `examples/design-e2e/runs/<run_id>`（相对路径，证据目录无 `/workspace` 绝对路径）。

逐条核对（离线脚本，全部 `ALL OK`）：

- V1：`run.json.environment` 精确 8 字段；`provider`/`model` 非空且非 fake/unknown；`started_at`/`finished_at` 非空；`phases[].attempts[]` 的 `prompt_hash` / `prompt_file_sha256` / `raw_sha256` 与 raw 文件复算一致；`context_hash` 从 prompt 内 `<<<CONTEXT_DATA>>>` 块复算一致（`sha256_text(k2)`）。
- V2：见 §2（离线独立验证，无需真凭据）。
- V3：`artifacts` = 8 固定（spec / driver-set / intent-brief / decision-matrix / adr / design / arch-doc / work-breakdown）+ N 个 `option-<instance>`；本次 N=2 ⇒ 10。`arch-doc.graph_hash == canon_hash(graph)`、`arch-doc.elements` 含 `E-001`、`work-breakdown.milestones` 含 `M-001`、`handoff.design_hash == canon_hash(graph)` 且 `elements` 非空、`validation.json` `counts.FAIL == 0`。
- V4：`examples/design-e2e/cases/` 3 例齐备（requirement + expect）；对抗例允许 `unconverged`（本次实际 converged）；失败分类枚举沿用 examples README 8 值。
- V5：`raw_manifest.json` schema=`raw-manifest-v1`，条目 `{name,sha256,size}` 按 name 排序，sha256/size 与 run 目录 raw 文件一致（raw 本体未入库）；`run.json.raw_files` 与 manifest 同源；证据无 `api_key` 泄漏；`--promote-evidence` 目标已存在 ⇒ `harness.promote_evidence` 抛 `FileExistsError`（CLI 捕获后该 case 计失败 → exit 1；exit 2 仅用于 run 目录已存在/参数非法）。

## 2. V2 阶段契约 + K3 回喂（离线探针 + mutation 反例）

正常探针（临时脚本 `/tmp/opencode/vslice_probe.py`，不属仓库）：

```
cwd = worktree 根
python3 /tmp/opencode/vslice_probe.py examples/design-e2e/harness.py
→ attempt1 failure_items=11; attempt2 K3 sent=8 (limit=8); codes=['PHASE_EDGE_MISSING', 'PHASE_NODE_MISSING']
→ classification=phase_contract_missing attempts=3 k3_bytes_ok=True
→ exit=0
```

说明：用真实 live run 的 `raw/specifier-a1.txt` ops 重建 specifier 后图，对 architect（evaluator）阶段注入 mock `_call_model` 返回只新增 `D-001` 的 patch（漏产 `O-001`/`O-002`/`C-001`）：attempt1 的 `failure_items` 含 `PHASE_NODE_MISSING` × O-001/O-002/C-001；attempt2 的 prompt 内 `<<<RETRY_FEEDBACK>>>` 块与 `_expected_k3(attempt1 failure_items)`（排序 + `K3_LIMIT=8` 截断）逐字节一致。

mutation 反例（离线临时副本）：

```
cp examples/design-e2e/harness.py /tmp/opencode/vslice-mutant/examples/design-e2e/harness.py
# 删掉 `items.extend(_phase_contract_items(candidate, phase))`（改为 pass）
# 其余 examples/live_common.py、prompts/、cases/、compiler/、workflow-transformer/ 以 symlink 指向 worktree
cd /tmp/opencode/vslice-mutant && python3 /tmp/opencode/vslice_probe.py examples/design-e2e/harness.py
→ FAIL classification: validation_failure
→ FAIL: attempt1 failure_items lacks ('PHASE_NODE_MISSING', 'O-001') / O-002 / C-001
→ classification=validation_failure attempts=3 k3_bytes_ok=False
→ mutant_exit=1
```

⇒ 去掉阶段契约接线即 RED（不是只测过滤函数本身）；主仓 `workflow-transformer/design/validate.py` 未改动（`git diff f04d4a0...HEAD -- workflow-transformer/design/validate.py` 为空）。

## 3. V6 成本上限 + 缓存复用（离线探针）

```
python3 - <<'PY'  (worktree 根；见下方内联脚本)
PY
→ call_llm_api invocations: 1 | budget.sessions: 1 | cache_reuses: 1
→ cached flags: False True | reused_from: specifier-a1
→ duplicate promote -> FileExistsError: 证据目录已存在：…
```

- `_call_model` 相同 `prompt_hash` 第二次命中缓存：`cache_reuses` +1、`sessions` 不变（调用 1 次）；
- `promote_evidence` 重复目标 → `FileExistsError`（不覆盖旧证据）；
- 每例 `model_calls = {sessions: 3, cache_reuses: 0, max_sessions: 9}`（≤ 上限 9，计数单位 = session）。

## 4. V9 遗留闭合

- `compiler/tests/live_e2e_test.py::_structure_failures` 改走域侧 `workflow-transformer/design/failure_items.py::produce_failure_items`（`{code,target,field,reason}` 四键、值均非空）；不再产 `field=""`。
- `compiler/tests/test_prompt_retry_gate.py::test_legacy_test_only_harness_is_declared` 断言改为「闭合」：`assertNotIn('"field": ""', src)` + `assertIn("produce_failure_items", src)`。
- 全仓生产代码点 grep `field=""` / `"field": ""`：仅 `compiler/tests/test_prompt_retry_gate.py:85` docstring 与 `workflow-transformer/design/tests/` 反例夹具（非生产点）。
- `compiler-prompt-retry-e2e` R8 该项已闭合：登记见 `openspec/changes/design-e2e-vertical-slice/design.md`「遗留闭合（V9）」。
- `test_prompt_render.py::test_live_e2e_has_no_inline_prompt_fstring` 仍通过。

## 5. V8 回归

| 套件 | 结果 |
|---|---|
| `python3 -m unittest discover -s compiler/tests` | Ran **399** tests OK（skips=0） |
| `workflow-transformer/design/tests` | Ran **164** tests OK |
| `workflow-transformer/plan/tests` | Ran **21** tests OK |
| `workflow-transformer/exec/tests` | Ran **16** tests OK |
| `workflow-transformer/knowledge/tests` | Ran **61** tests OK |
| `sha256sum -c compiler/fixtures/SHA256SUMS` | 7/7 OK |
| kernel 零 diff / domains 无 .py / fixtures 无 diff | `0` / `0` / `0` |
| `compiler/live/` | 不存在 |

## 6. V10 文档同步

- `.rddf/roadmap.md`：BL-19 更新为「llm-api 真模型主干已通（证据路径 = `examples/design-e2e/evidence/vertical-slice-20261220/`）；host-session + `backend_source=default` 取证形态仍未闭合，归另立 change + architect 开放项」；4 个已归档 change（compiler-gate-domain-param / knowledge-qa-e2e / live-e2e-runtime-guards / live-e2e-evidence-hardening）不再标「待开工」；`design-e2e-vertical-slice` 行标「进行中（2026-12-20 立项…）」。
- `compiler/README.md:32`：移除「真实宿主会话的一次 E2E run 归 change design-e2e-vertical-slice」旧指向；改写为 BL-19 开放项 + `examples/design-e2e/` 落点。
- `examples/design-e2e/README.md:8-10`：`design-e2e-vertical-slice` 落点改 `examples/design-e2e/`（原 `compiler/live/` 已撤回）。
- 未出现「ADR-002 AC-B2 已满足」或「可转 `Accepted`」的表述。
