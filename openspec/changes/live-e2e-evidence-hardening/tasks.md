## Tasks

- [x] ### Task 1: 共享层证据 helper（examples/live_common.py）
- [x] ### Task 2: design harness 证据字段与 manifest 对齐
- [x] ### Task 3: knowledge harness + run_live 证据字段与 manifest 对齐
- [x] ### Task 4: 离线测试（live_common / knowledge / design）
- [x] ### Task 5: 文档同步、全量回归与 live 验收记录

> Follow-up（architect，arch_paths 不归 builder）：同步 `docs/architecture/knowledge-e2e-projections.md` §7 的证据字段口径（`run.json.environment` 8 字段 / `started_at` / `finished_at`、`s2_attempt` 的 `prompt_hash` / `raw_hash` / `llm_duration_ms` / `prompt_ref`、`raw_manifest.json` schema=`raw-manifest-v1`、run + evidence 并读）；`docs/architecture/knowledge-e2e-stage-validation.md` §5 表触发行同步已随 `live-e2e-runtime-guards` 提案登记（若尚未同步，由 architect 一并补）。

> 备注（builder）：文档同步与全量回归已完成（`compiler/tests` 399 OK、knowledge 61 / design 164 / plan 21 / exec 16 OK、`sha256sum -c compiler/fixtures/SHA256SUMS` 全 OK；缺 `E2E_LLM_*` fail-not-skip exit 2 已验证）。V6 live 验收已执行（provider/model 取自 `~/.config/opencode` 配置，见 `.rddf/reviews/live-e2e-evidence-hardening-live-run.md`）：knowledge `--all` 三用例 `classification=ok`（doc-multi sessions=2；doc-single/sessions=1；doc-unanswerable/sessions=1），design `notes-offline` `outcome=converged`（sessions=3，artifacts=10）。
