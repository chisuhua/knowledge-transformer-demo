# design-e2e-vertical-slice · design

> 配套：`proposal.md`、`tasks.md`、`.rddf/plans/design-e2e-vertical-slice.md`

## 范围与决策依据

- **D1 落点** = `examples/design-e2e/`（用户 2026-12-20 裁决 A，撤回原 `compiler/live/`）；该目录 + `examples/live_common.py` 已提供 harness / 3 例 cases / `run_live.py` / 证据提升。
- **D3 证据**：沿用现行 `.gitignore` 口径（`examples/*/evidence/` 忽略）；本 change 的 live 验收证据按固定目录 `examples/design-e2e/evidence/vertical-slice-20261220/<case>/` 一次性 `git add -f` 入库；raw 本体不入库（只留 `raw_manifest.json`）；`run.json.run_dir` 入库前脱敏为相对路径；`api_key` 不出现在证据任何文件。
- **D6 阶段间校验**：沿用现状 `validate_structure` + 阶段契约 `_phase_contract_items` + 终态全量 `validate.py`；不新增 `validate.py` stage 参数、不改域实现。
- **D7**：attempt 上限 3、session 上限默认 9（`E2E_MAX_SESSIONS` 或 `--max-sessions`）；预算耗尽落 `budget_exceeded` + `BUDGET_EXCEEDED/run/sessions`。

## 证据字段（与已归档 change 对齐）

- `run.json.environment` 8 字段（`backend` / `backend_source` / `provider` / `model` / `endpoint` / `timeout_s` / `python` / `clock`，不含 `api_key`）+ `started_at` / `finished_at`；
- `phases[].attempts[]` 带 `prompt_hash` / `context_hash` / `prompt_file_sha256` / `raw_sha256` / `llm_duration_ms` / `duration_ms`；
- `raw_manifest.json` `schema="raw-manifest-v1"`，条目 `{name,sha256,size}` 按 name 排序；design `run.json.raw_files` 为 deprecated 兼容字段（与 manifest 同源）。

## 遗留闭合（V9）

- `compiler/tests/live_e2e_test.py::_structure_failures` 改走域侧 `workflow-transformer/design/failure_items.py::produce_failure_items` 生产器（`{code,target,field,reason}` 四键、值均非空），不再产 `field=""` 的 kernel 级形状。
- 同步更新 `compiler/tests/test_prompt_retry_gate.py::test_legacy_test_only_harness_is_declared` 的断言（旧 `legacy test-only` 登记已闭合）。
- `compiler-prompt-retry-e2e` **R8** 登记的该项**已闭合**（本条即登记回写；不改已归档 ADR/决策内容）。
- `compiler/tests/test_prompt_render.py::test_live_e2e_has_no_inline_prompt_fstring` 仍通过（未新增行内 prompt 字符串）。

## 验收（V1–V10）

见 `proposal.md` § Acceptance。V2 的离线 mutation 反例、V1/V3/V4/V5/V6 的核对结果记录在 `.rddf/reviews/design-e2e-vertical-slice-live-run.md`。
