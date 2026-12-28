# knowledge-e2e

knowledge 域最小端到端示例（确定性摄取/检索/校验/投影 + 模型只产 ANSWER+引用）。

## 运行

```bash
python3 examples/knowledge-e2e/run_live.py --list
python3 examples/knowledge-e2e/run_live.py --case doc-single
python3 examples/knowledge-e2e/run_live.py --all --promote-evidence
python3 examples/knowledge-e2e/run_live.py --case doc-single --timeout 120 --max-sessions 9
```

选项：`--timeout`（单次模型调用超时秒数，默认 `E2E_LLM_TIMEOUT` 或 120）、
`--max-sessions`（单用例 session 上限，默认 `E2E_MAX_SESSIONS` 或 9，CLI 优先于 env）；
`--list` 不需要凭据。未指定 `--run-id` 时自动生成唯一 run_id；重复指定已存在的
run_id 会被拒绝（exit 2）。退出码：`0` 全部用例满足期望；`1` 有用例未满足；
`2` 配置/参数错误（含非法 `--timeout`/`--max-sessions`/run_id、run 目录已存在）。

## 失败分类

| 值 | 含义 |
|---|---|
| `patch_invalid` | 模型输出不是合法 JSON / ops 无法应用 |
| `phase_contract_missing` | 阶段契约不符（答案节点/归属边不符合要求） |
| `validation_failure` | KG 校验失败且重试耗尽 |
| `budget_exceeded` | session 预算耗尽（发起即计，达到上限即停止） |
| `backend_error` | 真实后端/调用失败（非模型输出格式问题；终止整个 run） |
| `config_error` / `internal_error` | 配置/输入错误或示例自身异常 |

## 凭据（live）

需要环境变量（缺任一 **fail**，不得 skip）：

- `E2E_LLM_ENDPOINT`
- `E2E_LLM_API_KEY`
- `E2E_LLM_PROVIDER`
- `E2E_LLM_MODEL`

本目录离线测试使用 fake answerer；live 调用不作为 CI 依赖。
凭据加载、`llm-api` 调用、模型 JSON 解析与证据提升由共享基础设施 `examples/live_common.py` 提供。

## 三类重放边界（V9）

- 录像重放：依赖 `events.jsonl` + `raw/` + 输入快照；`events.jsonl` 首行恰一条 `run_clock`（`{"run_id","event":"run_clock","payload":{"clock","source"}}`，与 `run.json.environment.clock`、`run_finished.clock` 同值）；从 `run_clock` 恢复同一规范时钟串 ⇒ 逐字节一致（`ADR-design-004`）；旧 run 无 `run_clock`（仅 `run_finished.clock`）保持可重放（不重写旧产物）。
- 投影重放：同一 `graph.json` + 同一规范时钟串重投影 ⇒ 逐字节一致（不同规范时钟仅 `created_at` 字段不同）；旧 run 重投影视为新一代产物（`ADR-design-004`）。
- live 重跑：仅比较 KG0–KG5 谓词判定结果一致；**不**承诺“答案正确”。

## 证据

`runs/<run_id>/` 含 `graph.json`、`events.jsonl`、`raw/`、`input_snapshot.json`、`run.json`、`artifacts/`、`台账-问答.md`、`qa-index.json`。
证据提升为显式动作；证据必须包含输入快照。

「run + evidence 并读」：

- `run.json.environment`：live 运行写固定 8 字段指纹（`backend` / `backend_source` /
  `provider` / `model` / `endpoint` / `timeout_s` / `python` / `clock`，**不含 `api_key`**）；
  离线调用载入缺省 `environment` 时仍只含 `clock`；`run.json` 的 `started_at` / `finished_at`
  记录运行起止（UTC）。
- `events.jsonl` 的 `s2_attempt`（live）带 `prompt_hash`、`raw_hash`（raw 缺席时为 `null`）、
  `llm_duration_ms`、`prompt_ref`（`scenario_id` / `version` / `content_hash`，对应
  `compiler/domains/knowledge/prompts/manifest.json`）；成功、`patch_invalid`、
  `backend_error` 路径都保留已有字段与 `error`。
- `raw/` 本体留在 run 目录：每次 live 调用先落盘
  `raw/llm-<qid>-a<n>.prompt.txt`，再落盘 `raw/llm-<qid>-a<n>.txt`，然后才解析 JSON
  （`backend_error` 时 prompt 必已落盘、raw 缺席；`patch_invalid` 两者都有）；
  与 `<doc_id>.txt`、`llm-<qid>-a<n>.jsonl` 不冲突，录像重放不受影响。
- `evidence/<run_id>/raw_manifest.json`：统一 `schema="raw-manifest-v1"`，条目
  `{name, sha256, size}` 按 `name` 排序；sha256/size 可与 run 目录 raw 文件复算对账。
  旧 `knowledge-evidence-raw-manifest-v1` 证据保持可读（不迁移旧目录）。
