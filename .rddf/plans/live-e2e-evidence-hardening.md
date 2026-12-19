# live-e2e-evidence-hardening · 实施计划（TDD 5 步）

> 配套：`openspec/changes/live-e2e-evidence-hardening/{proposal,design,tasks}.md`
> 范围纪律：只改 `examples/live_common.py`、`examples/design-e2e/{harness.py,README.md}`、
> `examples/knowledge-e2e/{harness.py,run_live.py,README.md}`、`examples/README.md`、
> `compiler/tests/{test_live_common.py,test_knowledge_example_harness.py,test_design_example_harness.py}`。
> **不得**触碰 `compiler/kernel/**`、`compiler/domains/**`、`workflow-transformer/**`、`docs/architecture/**`（arch_paths 归 architect）。

## 步 1 · 测试先行（红）

- **1a** `compiler/tests/test_live_common.py`：补 `environment_fingerprint` 8 字段与 `api_key` 负向断言、`save_call_artifacts`（含 prompt-only 无 raw）、`promote_evidence` 的 `raw_manifest.json` 结构/排序/键集合、`call_llm_api` 返回 `duration_ms`。
- **1b** `compiler/tests/test_knowledge_example_harness.py`：live 成功路径（mock `call_llm_api`）验证 `raw/llm-<qid>-a<n>.prompt.txt` / `.txt` 落盘、`s2_attempt` 的 `prompt_hash`/`raw_hash`/`llm_duration_ms`/`prompt_ref`、manifest 对账、`prompt_ref` 对齐 domain manifest、raw 不与 `<doc_id>.txt` 冲突且 `replay_recording` 仍通过；`patch_invalid` 路径先落盘；`LiveBackendError` 路径 prompt 有/raw 缺席；CLI 透传 `environment`。
- **1c** `compiler/tests/test_design_example_harness.py`：环境指纹、`_call_model` 产物落盘 + `llm_duration_ms`、`llm_duration_ms` 与 attempt 级 `duration_ms` 分离、`raw_manifest.json` 与 `raw_files` 同源且哈希一致、`api_key` 负向断言。
- **1d** 跑相关测试确认红。

## 步 2 · 共享层实现（`examples/live_common.py`）

- **2a** 新增 `environment_fingerprint(cfg, *, clock)`（固定 8 字段：`backend`/`backend_source`/`provider`/`model`/`endpoint`/`timeout_s`/`python`/`clock`，绝不含 `api_key`）。
- **2b** `call_llm_api` 返回 `duration_ms`（失败异常带 `duration_ms` 属性，可为 None/已测值）。
- **2c** 新增 `save_call_artifacts(raw_dir, label, prompt, raw_text=None)` 返回 `{prompt_path, prompt_sha256, raw_path, raw_sha256}`；`raw_text=None` 时只落 prompt。
- **2d** 新增 `raw_manifest_entries(raw_dir)`，`promote_evidence` 使用它产出按 name 排序的 `{name,sha256,size}` 条目（schema 默认 `raw-manifest-v1`）。

## 步 3 · 两个 harness 接线（design / knowledge）

- **3a** `examples/design-e2e/harness.py`：`run.json.environment` 复用共享指纹；`_call_model` 复用 `save_call_artifacts`（保留既有落盘命名），返回 `llm_duration_ms`（attempt 级 `duration_ms` 语义不变）；`_run_phase` attempt 记录写入 `llm_duration_ms`；`raw_files` 由共享 `raw_manifest_entries` 生成（同源，保留兼容字段）；`promote_evidence` 产出 `raw_manifest.json`。
- **3b** `examples/knowledge-e2e/harness.py`：`run_case(..., environment=None)`（缺省仍只写 `{"clock": ...}`）并写 `started_at`/`finished_at`；`make_live_answerer` 先落 prompt、再调用、再落 raw、再解析 JSON；经返回/异常携带 evidence 使各路径 `s2_attempt` 带 `prompt_hash`/`raw_hash`/`llm_duration_ms`/`prompt_ref`；`promote_evidence` 改用 `raw-manifest-v1`。
- **3c** `examples/knowledge-e2e/run_live.py` 将 `environment_fingerprint(cfg, clock=resolve_clock())` 传入 `run_case`；`resolve_clock` 无 `PROJECT_CLOCK` 时回落默认时钟（保持既有 run_case 行为）。

## 步 4 · 文档同步

- **4a** `examples/README.md`、`examples/design-e2e/README.md`、`examples/knowledge-e2e/README.md` 补证据字段、`raw_manifest.json` 口径与「run + evidence 并读」说明；标注 design `raw_files` 为 deprecated 兼容字段。
- **4b** tasks.md 登记 architect follow-up：`docs/architecture/knowledge-e2e-projections.md` §7 与 `docs/architecture/knowledge-e2e-stage-validation.md` §5 表同步（arch_paths 不归 builder）。

## 步 5 · 回归 + live 验收

- **5a** `python3 -m unittest discover -s compiler/tests`、`workflow-transformer/{knowledge,design,plan,exec}/tests`、`sha256sum -c compiler/fixtures/SHA256SUMS` 全绿；无新增 skip；无 kernel/workflow-transformer/domains diff。
- **5b** 有真实凭据时执行 V6：`python3 examples/knowledge-e2e/run_live.py --all --run-id live-evidence-hardening-20261219 --promote-evidence`（可附 design `notes-offline`），把命令与关键字段摘要写入验收记录；缺 `E2E_LLM_*` 时确认 exit 2 并如实记录未执行 live。
- **5c** 遗留清扫 + commit（经工具层 commit gate）。

### Task 1: 共享层证据 helper（examples/live_common.py）

### Task 2: design harness 证据字段与 manifest 对齐

### Task 3: knowledge harness + run_live 证据字段与 manifest 对齐

### Task 4: 离线测试（live_common / knowledge / design）

### Task 5: 文档同步、全量回归与 live 验收记录
