# examples/

可独立运行的示例目录。

| 示例 | 说明 |
|---|---|
| [`design-e2e/`](design-e2e/README.md) | design 域端到端示例：原始需求 → 真实 LLM（`llm-api`）→ 域侧校验 + 重试 → artifact（2 方案 → 10 份）+ 2 份台账 + `DesignHandoff` + 可审计证据 |
| [`knowledge-e2e/`](knowledge-e2e/README.md) | knowledge 域端到端示例：确定性摄取/检索/校验/投影 + 模型只产 ANSWER 与引用（KG0–KG5 谓词） |
| [`live_common.py`](live_common.py) | 真实 LLM 端到端共享基础设施：`E2E_LLM_*` 配置、内核 `llm-api` 调用、模型 JSON 解析、prompt 制品装载、哈希、证据提升 |

## 证据字段（run + evidence 并读）

两个示例的 `run.json` / `events.jsonl`（run 目录）与显式提升的 `evidence/<run_id>/`
（`--promote-evidence`）需并读：

- `run.json.environment`：固定 8 字段指纹（`backend` / `backend_source` / `provider` /
  `model` / `endpoint` / `timeout_s` / `python` / `clock`），**不含 `api_key`**；
  `started_at` / `finished_at` 记录运行起止（UTC）。离线调用缺省 `environment` 仍只含 `clock`。
- `events.jsonl` 的 `s2_attempt`（knowledge live）：带 `prompt_hash` / `raw_hash`
  （raw 缺席时可为 `null`）/ `llm_duration_ms` / `prompt_ref`
  （`scenario_id` / `version` / `content_hash`，与 domain prompt manifest 一致）；
  成功、`patch_invalid`、`backend_error` 路径都保留已有字段与 `error`。
- `raw/` 本体留在 run 目录：knowledge live 每次调用保存
  `llm-<qid>-a<n>.prompt.txt` 与 `llm-<qid>-a<n>.txt`（先落盘 prompt/raw 再解析 JSON，
  后端失败时 prompt 仍在、raw 缺席）；design 保存 `<role>-a<n>.prompt.txt` 与
  `<role>-a<n>.txt`，并在 attempt 里分离 `llm_duration_ms`（模型调用耗时）与
  `duration_ms`（attempt 总耗时）。
- `evidence/<run_id>/raw_manifest.json`：统一 `schema="raw-manifest-v1"`，条目
  `{name, sha256, size}` 按 `name` 排序；sha256/size 可与 run 目录 raw 文件复算对账
  （raw 本体不复制进 evidence）。旧 `knowledge-evidence-raw-manifest-v1` 证据保持可读，
  不迁移。
- design `run.json.raw_files` 保留为 **deprecated** 兼容字段（与 `raw_manifest.json`
  同源）；新消费者请读 `raw_manifest.json`。
