# live-e2e-evidence-hardening

**ac_sharing**: full
**source_improvement**: live-e2e-evidence-hardening
**siblings**: []

## Why

2026-12-19 的真实端到端记录暴露了「结果能跑通，但证据链不完整」的具体缺口：

- **knowledge `run.json` 无法独立证明模型来源**：`examples/knowledge-e2e/evidence/live-20261219-llm-doc-single/run.json` 的 `environment` 只有 `clock`；`model_calls` 只有 `sessions`。必须另行翻 `raw/llm-*.jsonl` 的 `model_called` payload 才能看到 provider/model；design 的 `run.json` 则自带完整环境指纹与耗时。
- **knowledge 未保存 prompt 与模型原始输出**：首次 live 尝试（模板缺失）连续 3 次 `patch_invalid`，记录里只有 `Expecting value: line 1 column 1` 与 `unsupported op`，无法回看模型实际返回了什么；补齐 role/task 输出契约模板后重跑，三个用例全部 `ok`（sessions 2/1/1）。这说明 prompt 与原始输出留存必须**先于解析**（失败路径也要留）才有排障与取证价值。
- **缺少耗时字段**：design 的 3 次调用耗时约 71.7s（8.3s / 31.8s / 31.6s），knowledge 记录里没有耗时字段。
- **两类证据约定并行**：design 在 `run.json.raw_files` 内嵌清单，knowledge 另写 `raw_manifest.json`（旧 schema `knowledge-evidence-raw-manifest-v1`）；共享层已有 `promote_evidence`，但口径尚未收敛。

不修这些缺口，未来新增示例时仍会各自长出一套证据格式，且真实模型运行失败时缺少可审计的原始输入/输出，违背本仓「证据可复算、失败可分类」的主张。

| 依据 | 取什么 |
|---|---|
| `ADR-design-001` | E2E 的确定性 runner / 可插拔角色执行 / 三层重放边界；证据与重放口径不改变 |
| `ADR-compiler-001` | Prompt 制品层：prompt manifest/版本/哈希与 `prompt_ref`；本改进要求每次真实调用可回指这些制品 |
| `ADR-knowledge-001` | knowledge 为第二域，`examples/knowledge-e2e/` 与 design 示例同形；证据须带输入快照 |
| `examples/design-e2e/README.md` §证据（L112-121）与 `docs/architecture/knowledge-e2e-projections.md` §7（L99-103） | 现有证据提升政策：`raw/` 本体留 run 目录，evidence 记哈希与大小（**不**把 raw 复制进 evidence） |
| `examples/live_common.py`（已落地的共享层，未提交基线） | 凭据配置、`llm-api` 调用、模型 JSON 解析、prompt 制品装载、哈希、证据提升的当前基线 |

**不构成开工前置**：以上 ADR 均为既有决策，本改进**不修改**其 Decision / AC；无需 oracle/critic 架构审稿，验证以离线测试 + 一次 live 证据校验为准。

## What Changes

**In Scope**:

- **`examples/live_common.py`（共享基础设施增强，仅两示例实际用到的 helper）**：
   - 固定 8 字段环境指纹 helper `environment_fingerprint(cfg, *, clock)`（`backend` 取 `"llm-api"`、`backend_source` 取 `"explicit"`，其余取自 cfg）；**绝不包含 `api_key`**；
   - `call_llm_api` 返回 `duration_ms`（单次模型调用耗时；失败路径可为 `None`）+ `prompt_hash`/`raw_hash`（或由调用方按落盘文件计算）；
   - `save_call_artifacts(raw_dir, label, prompt, raw_text)`：返回 `{prompt_path, prompt_sha256, raw_path, raw_sha256}`；
   - `promote_evidence` 的 raw 清单产出统一为规范文件 `raw_manifest.json`（`schema="raw-manifest-v1"`，条目 `{"name","sha256","size"}`，按 name 排序）。
- **`examples/design-e2e/harness.py`**：
   - `run.json.environment` 复用共享环境指纹（字段值保持既有）；`started_at` / `finished_at` 用共享 `now_utc`；
   - `_call_model` 复用 `save_call_artifacts` 落盘 prompt/raw，保留既有 attempt 级 `duration_ms` 语义（**不改窄**），模型调用耗时另记 `llm_duration_ms`；
   - 新增规范 `raw_manifest.json`；`run.json.raw_files` 保留为兼容/deprecated 字段（**不删除**），两者同源；
   - 新增测试落点 `compiler/tests/test_design_example_harness.py`（见测试条）。
- **`examples/knowledge-e2e/harness.py`**：
   - `run_case` 增加可选 `environment`（或无 `cfg` 时由调用方传入的指纹 dict；**现有离线测试调用保持兼容**：缺省时 `run.json.environment` 仍只含 `clock`）；
   - `run_live.py` 将 `environment_fingerprint(cfg, clock=resolve_clock())` 传入 `run_case`，live `run.json` 才写完整指纹 + `started_at` / `finished_at`；
   - 每次 live 调用**先落盘 prompt/raw 再解析 JSON**：`raw/llm-<qid>-a<n>.prompt.txt` 与 `raw/llm-<qid>-a<n>.txt`（与现存 `<doc_id>.txt`、`llm-<qid>-a<n>.jsonl` 不冲突）；
   - `events.jsonl` 的 `s2_attempt` 增加 `prompt_hash`、`raw_hash`（成功时）、`llm_duration_ms`、`prompt_ref`（至少 `scenario_id` / `version` / `content_hash`，对应 `compiler/domains/knowledge/prompts/manifest.json`）；失败/`patch_invalid`/`backend_error` 路径同样记录已有字段与 `error`（`raw_hash` 可为 `null`）；
   - 证据提升统一走共享 `promote_evidence` 的 `raw_manifest.json` 结构（沿用 `name`/`sha256`/`size` 条目）。
- **离线测试**：
   - `compiler/tests/test_live_common.py`：环境指纹（含 `api_key` 不出现在任何序列化结果的负向断言）、产物落盘/哈希、manifest 结构；
   - `compiler/tests/test_knowledge_example_harness.py`：live 成功 + `patch_invalid`（mock 非法 JSON，断言先落盘）+ `LiveBackendError`（prompt 落盘、raw 缺席）三条路径；事件字段映射；`prompt_ref` 与 manifest 一致；raw 不与 `raw/<doc_id>.txt` 冲突且 `replay_recording` 仍通过；
   - `compiler/tests/test_design_example_harness.py`（新增）：环境指纹、`raw_manifest.json` + `raw_files` 兼容、`llm_duration_ms` 与 attempt 级 `duration_ms` 分离、manifest 与磁盘文件哈希一致。
- **文档同步**：
   - `examples/README.md`、两个示例 README 补证据字段与「run + evidence 并读」口径；
   - 明确列出 `docs/architecture/knowledge-e2e-projections.md` §7 与 `docs/architecture/knowledge-e2e-stage-validation.md` §5 表需要同步的事项（属 arch_paths；由 architect 执行或在验收记录登记 follow-up 负责人）。

**Out of Scope**:

- 运行时守卫（`backend_error` 分类、session 预算、`run_dir` 防覆盖、`--timeout`/`--max-sessions` CLI 对齐）→ 见独立提案 `live-e2e-runtime-guards`；
- `compiler/kernel/**` 任何改动（含 `llm-api` adapter 采集 `usage`/token —— 需另立机制面决策，本改进只记录耗时，不碰内核）；
- `workflow-transformer/**` 与 `compiler/domains/**` 的判定逻辑、prompt 内容；
- 把 raw 原文复制进 evidence 目录（现行政策：raw 留 run 目录，evidence 只记清单；若要改该政策须另行登记 architect 决策）；
- `design-e2e-vertical-slice` 拟建的 `compiler/live/` 套件；本提案只服务 `examples/`，共享 helper 设计为可被 `compiler/live/` 复用，其证据 schema 是否对齐由该 change 决策；
- CI 依赖真实 LLM 凭据；live 运行仍为显式动作。

## Capabilities

- **C1 证据可审计**：只读 run 目录 + evidence 清单即可定位 prompt/raw 原文并哈希对账，看到真实模型指纹与可复算结果（evidence 本身仍只记清单，不复制 raw 本体）。
- **C2 共享基础设施可复用**：后续新增示例直接复用 `examples/live_common.py` 的配置/调用/证据能力，不再复制逻辑；helper 设计可供 `compiler/live/` 复用。
- **C3 向后兼容**：`run.json` / evidence 只做字段新增（不删除既有字段）；旧证据目录与旧 manifest schema 保持可读。

## Impact

- **触及文件**：`examples/live_common.py`、`examples/design-e2e/{harness.py,README.md}`、`examples/knowledge-e2e/{harness.py,run_live.py,README.md}`、`compiler/tests/test_live_common.py`、`compiler/tests/test_knowledge_example_harness.py`、`compiler/tests/test_design_example_harness.py`、`examples/README.md`；证据产物为运行产物（已由 `examples/*/runs/` 与 `examples/*/evidence/` 忽略）。
- **不改**：`compiler/kernel/**`、`compiler/domains/**`、`workflow-transformer/**` 的判定与实现；既有 ADR 决策内容与 Status；domain patch/prompt 语义。
- **兼容性**：`run.json` / evidence 只做**字段新增**（不删除既有字段）；旧证据目录保持原样可读；新 run 才带新字段；`raw_manifest.json` 为规范文件，设计侧 `run.json.raw_files` 保留为 deprecated 兼容字段。
- **风险**：① 两示例字段若不同步会再次分叉 ⇒ 由共享 helper + 离线测试共同约束；② prompt/raw 留存会增加 run 目录体积（示例为合成文档，可接受）；③ `docs/architecture/*-projections.md` 与 `knowledge-e2e-stage-validation.md` §5 表需 architect 同步（已在文档同步项登记）；④ 与 `design-e2e-vertical-slice` 的 `compiler/live/` 并存时，helper 可复用但证据 schema 需该 change 对齐。
- **回滚**：回退共享层 helper 与两个 harness 的调用点即可恢复现有证据格式；已生成的旧 evidence 目录不受影响。

## Acceptance

- [ ] **V1（统一环境指纹 + 安全）** live 产生的两个示例 `run.json.environment` 均含固定 8 字段（`backend`/`backend_source`/`provider`/`model`/`endpoint`/`timeout_s`/`python`/`clock`）及 `started_at`/`finished_at`；离线调用缺省 `environment` 行为保持兼容（仅 `clock` 或显式传入的假指纹）；负向断言 `api_key` 不出现在 `run.json`/`events.jsonl`/`raw/*` 等任何序列化结果。
- [ ] **V2（prompt/raw 保存先于解析 + 哈希映射）** 每次 live 调用（含非法 JSON → `patch_invalid`）都在 `raw/llm-<qid>-a<n>.prompt.txt` / `raw/llm-<qid>-a<n>.txt` 落盘；`prompt_sha256 == s2_attempt.prompt_hash == raw_manifest 条目 sha256`、`raw_sha256 == s2_attempt.raw_hash == raw_manifest 条目 sha256`（design 同理在 run.json attempt / manifest 对账）；`LiveBackendError` 时 prompt 必已落盘、raw 缺席时 manifest 只列实际文件且事件保留 `error`/`prompt_hash`；新增文件不覆盖 `<doc_id>.txt` 且 `replay_recording` 仍通过。
- [ ] **V3（knowledge 事件可追溯 + prompt 制品回指）** knowledge 的 `s2_attempt` 带 `prompt_hash`、`raw_hash`、`llm_duration_ms`、`prompt_ref`（`scenario_id`/`version`/`content_hash`），且 `prompt_ref` 与 `compiler/domains/knowledge/prompts/manifest.json` 一致；`prompt_hash` 与保存的 prompt 文件复算一致；`llm_duration_ms` 与 design 既有 attempt 级 `duration_ms` 语义分离（design 值不变）。
- [ ] **V4（证据清单规范统一）** 两个示例新 evidence 均通过共享 `promote_evidence` 产出 `raw_manifest.json`（`schema=raw-manifest-v1`，条目键集合 `{name,sha256,size}`，按 name 排序）；所有条目 sha256/size 与磁盘文件一致；design `run.json.raw_files` 保留且与新 manifest 同源（兼容字段）；旧 `knowledge-evidence-raw-manifest-v1` 证据仍可读。
- [ ] **V5（离线测试 + design 落点）** 上述 V1–V4 均有离线测试覆盖，含新增 `compiler/tests/test_design_example_harness.py`（不依赖真实凭据）；`test_live_common.py` 覆盖 api_key 负向断言与 manifest 结构。
- [ ] **V6（live 验收可留痕）** 在真实 LLM 凭据下固定执行：
  `python3 examples/knowledge-e2e/run_live.py --all --run-id live-evidence-hardening-20261219 --promote-evidence`（可附 design 单例 `notes-offline`），新 run/evidence 满足 V1–V4 且 classification/outcome 为 ok/converged；执行命令与关键字段摘要写入评审/验收记录（evidence 仍按 `.gitignore` 为运行产物，不强制入 git）；缺任一 `E2E_LLM_*` 仍 fail（exit 2）。
- [ ] **V7（回归与边界）** `compiler/tests` 全绿、`workflow-transformer/knowledge/tests` 61、design 164、plan 21、exec 16 全绿、`sha256sum -c compiler/fixtures/SHA256SUMS` 全 OK；无新增 skip；基线口径 = 合并后当前实际用例数（含已提交的 `test_live_common.py` 等，不写死数字），本 change 不减少既有用例；旧证据/旧 run.json 字段保持可读。

